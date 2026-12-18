#define NOMINMAX
#include <windows.h>
#include <d3d11.h>
#include <dxgi1_2.h>
#include <d2d1.h>
#include <wincodec.h>
#include <mfapi.h>
#include <mfmediaengine.h>
#include <wrl/client.h>

#include <atomic>
#include <cmath>
#include <string>

#pragma comment(lib, "user32.lib")
#pragma comment(lib, "gdi32.lib")
#pragma comment(lib, "ole32.lib")
#pragma comment(lib, "oleaut32.lib")
#pragma comment(lib, "advapi32.lib")
#pragma comment(lib, "d3d11.lib")
#pragma comment(lib, "dxgi.lib")
#pragma comment(lib, "d2d1.lib")
#pragma comment(lib, "windowscodecs.lib")
#pragma comment(lib, "mfplat.lib")
#pragma comment(lib, "mfuuid.lib")

using Microsoft::WRL::ComPtr;

namespace {

constexpr const wchar_t* kRegSubKey = L"Software\\CyberIsland\\Wallpaper";
constexpr const wchar_t* kAliveMutexName = L"Local\\CyberIslandWallpaperAlive";
constexpr const wchar_t* kSyncEventName = L"Local\\CyberIslandWallpaperSync";
constexpr const wchar_t* kQuitEventName = L"Local\\CyberIslandWallpaperQuit";
constexpr UINT kWmConfigSync = WM_APP + 1;

struct WallpaperConfig {
    bool enabled = true;
    bool paused = false;
    bool muted = true;
    int volume = 35;
    int speedX100 = 70;
    int fit = 0; // 0=cover, 1=contain, 2=fill
    int posX = 50;
    int posY = 50;
    int dim = 0;
    std::wstring mediaPath;
};

WallpaperConfig ReadConfigFromRegistry() {
    WallpaperConfig cfg{};
    HKEY hKey = nullptr;
    if (RegOpenKeyExW(HKEY_CURRENT_USER, kRegSubKey, 0, KEY_READ, &hKey) != ERROR_SUCCESS) {
        return cfg;
    }

    auto readDword = [&](const wchar_t* name, DWORD fallback) -> DWORD {
        DWORD val = fallback;
        DWORD size = sizeof(DWORD);
        DWORD type = 0;
        if (RegQueryValueExW(hKey, name, nullptr, &type, reinterpret_cast<LPBYTE>(&val), &size) == ERROR_SUCCESS &&
            type == REG_DWORD) {
            return val;
        }
        return fallback;
    };

    cfg.enabled = readDword(L"Enabled", 1) != 0;
    cfg.paused = readDword(L"Paused", 0) != 0;
    cfg.muted = readDword(L"Muted", 1) != 0;
    cfg.volume = static_cast<int>(readDword(L"Volume", 35));
    cfg.speedX100 = static_cast<int>(readDword(L"SpeedX100", 70));
    cfg.fit = static_cast<int>(readDword(L"Fit", 0));
    cfg.posX = static_cast<int>(readDword(L"PosX", 50));
    cfg.posY = static_cast<int>(readDword(L"PosY", 50));
    cfg.dim = static_cast<int>(readDword(L"Dim", 0));

    wchar_t pathBuf[1024]{};
    DWORD pathBytes = sizeof(pathBuf);
    DWORD type = 0;
    if (RegQueryValueExW(hKey, L"MediaPath", nullptr, &type, reinterpret_cast<LPBYTE>(pathBuf), &pathBytes) == ERROR_SUCCESS &&
        (type == REG_SZ || type == REG_EXPAND_SZ)) {
        cfg.mediaPath = pathBuf;
    }
    RegCloseKey(hKey);
    return cfg;
}

bool IsImageFile(const std::wstring& path) {
    size_t dot = path.find_last_of(L'.');
    if (dot == std::wstring::npos) return false;
    std::wstring ext = path.substr(dot);
    for (wchar_t& ch : ext) ch = static_cast<wchar_t>(towlower(ch));
    return ext == L".jpg" || ext == L".jpeg" || ext == L".png" || ext == L".webp" || ext == L".bmp" || ext == L".gif";
}

void RestoreSystemWallpaper() {
    wchar_t wp[MAX_PATH]{};
    if (SystemParametersInfoW(SPI_GETDESKWALLPAPER, MAX_PATH, wp, 0) && wp[0] != L'\0') {
        SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, wp, SPIF_SENDCHANGE);
    }
    HWND progman = FindWindowW(L"Progman", nullptr);
    if (progman) InvalidateRect(progman, nullptr, TRUE);
}

HWND FindDesktopWorkerW() {
    HWND progman = FindWindowW(L"Progman", nullptr);
    if (!progman) return nullptr;
    DWORD_PTR res = 0;
    SendMessageTimeoutW(progman, 0x052C, 0x0000000D, 0x00000001, SMTO_NORMAL, 1000, &res);

    HWND workerw = nullptr;
    EnumWindows([](HWND top, LPARAM lp) -> BOOL {
        if (FindWindowExW(top, nullptr, L"SHELLDLL_DefView", nullptr)) {
            HWND cand = FindWindowExW(nullptr, top, L"WorkerW", nullptr);
            if (cand) {
                *reinterpret_cast<HWND*>(lp) = cand;
                return FALSE;
            }
        }
        return TRUE;
    }, reinterpret_cast<LPARAM>(&workerw));

    if (!workerw) {
        workerw = FindWindowExW(progman, nullptr, L"WorkerW", nullptr);
    }
    return workerw;
}

class MediaEngineNotify final : public IMFMediaEngineNotify {
public:
    explicit MediaEngineNotify(HWND hwnd) : m_hwnd(hwnd) {}

    IFACEMETHODIMP QueryInterface(REFIID riid, void** ppv) override {
        if (!ppv) return E_POINTER;
        *ppv = nullptr;
        if (riid == __uuidof(IUnknown) || riid == __uuidof(IMFMediaEngineNotify)) {
            *ppv = static_cast<IMFMediaEngineNotify*>(this);
            AddRef();
            return S_OK;
        }
        return E_NOINTERFACE;
    }

    IFACEMETHODIMP_(ULONG) AddRef() override {
        return static_cast<ULONG>(m_refCount.fetch_add(1, std::memory_order_relaxed) + 1);
    }

    IFACEMETHODIMP_(ULONG) Release() override {
        long res = m_refCount.fetch_sub(1, std::memory_order_acq_rel) - 1;
        if (res == 0) delete this;
        return static_cast<ULONG>(res);
    }

    IFACEMETHODIMP EventNotify(DWORD event, DWORD_PTR /*param1*/, DWORD /*param2*/) override {
        if (event == MF_MEDIA_ENGINE_EVENT_LOADEDMETADATA ||
            event == MF_MEDIA_ENGINE_EVENT_CANPLAY) {
            PostMessageW(m_hwnd, kWmConfigSync, 0, 0);
        } else if (event == MF_MEDIA_ENGINE_EVENT_TIMEUPDATE) {
            PostMessageW(m_hwnd, kWmConfigSync + 1, static_cast<WPARAM>(m_slot), 0);
        }
        return S_OK;
    }

private:
    std::atomic<long> m_refCount{ 1 };
    HWND m_hwnd = nullptr;
    int m_slot = 0;
public:
    MediaEngineNotify(HWND hwnd, int slot) : m_hwnd(hwnd), m_slot(slot) {}
};

class WallpaperApp {
public:
    bool Init(HINSTANCE hInst) {
        m_hInst = hInst;
        m_workerW = FindDesktopWorkerW();
        if (!m_workerW) return false;

        RECT wrc{};
        GetWindowRect(m_workerW, &wrc);
        HMONITOR mon = MonitorFromPoint(POINT{ 0, 0 }, MONITOR_DEFAULTTOPRIMARY);
        MONITORINFO mi{};
        mi.cbSize = sizeof(mi);
        if (GetMonitorInfoW(mon, &mi)) {
            m_x = mi.rcMonitor.left - wrc.left;
            m_y = mi.rcMonitor.top - wrc.top;
            m_w = mi.rcMonitor.right - mi.rcMonitor.left;
            m_h = mi.rcMonitor.bottom - mi.rcMonitor.top;
        } else {
            m_w = wrc.right - wrc.left;
            m_h = wrc.bottom - wrc.top;
        }

        WNDCLASSW wc{};
        wc.lpfnWndProc = StaticWndProc;
        wc.hInstance = hInst;
        wc.lpszClassName = L"CyberIslandNativeWallpaper";
        wc.hbrBackground = CreateSolidBrush(RGB(0, 0, 0));
        RegisterClassW(&wc);

        m_hwnd = CreateWindowExW(
            WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            wc.lpszClassName,
            L"Cyber Island Native Wallpaper",
            WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS | WS_CLIPCHILDREN,
            m_x, m_y, m_w, m_h,
            m_workerW,
            nullptr,
            hInst,
            this);
        if (!m_hwnd) return false;

        WNDCLASSW vwc{};
        vwc.lpfnWndProc = [](HWND h, UINT m, WPARAM w, LPARAM l) -> LRESULT {
            if (m == WM_ERASEBKGND) return 1;
            return DefWindowProcW(h, m, w, l);
        };
        vwc.hInstance = hInst;
        vwc.lpszClassName = L"CyberIslandVideoSlot";
        vwc.hbrBackground = nullptr;
        RegisterClassW(&vwc);

        for (int i = 0; i < 2; ++i) {
            m_videoHwnd[i] = CreateWindowExW(
                0,
                vwc.lpszClassName,
                L"",
                WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS,
                0, 0, m_w, m_h,
                m_hwnd,
                nullptr,
                hInst,
                nullptr);
        }

        InitD3D();
        InitMediaEngines();
        ApplyConfig(ReadConfigFromRegistry());
        return true;
    }

    void Shutdown() {
        for (int i = 0; i < 2; ++i) {
            if (m_mediaEngine[i]) {
                m_mediaEngine[i]->Shutdown();
                m_mediaEngine[i].Reset();
            }
            m_mediaEngineEx[i].Reset();
            m_notify[i].Reset();
            if (m_videoHwnd[i]) {
                DestroyWindow(m_videoHwnd[i]);
                m_videoHwnd[i] = nullptr;
            }
        }
        m_imageBitmap.Reset();
        m_d2dTarget.Reset();
        m_d2dFactory.Reset();
        m_wicFactory.Reset();
        m_dxgiManager.Reset();
        m_d3dCtx.Reset();
        m_d3dDevice.Reset();
        if (m_hwnd) {
            DestroyWindow(m_hwnd);
            m_hwnd = nullptr;
        }
        RestoreSystemWallpaper();
    }

    void ApplyConfig(const WallpaperConfig& cfg) {
        if (!cfg.enabled || cfg.mediaPath.empty()) {
            ShowWindow(m_hwnd, SW_HIDE);
            for (int i = 0; i < 2; ++i) {
                if (m_mediaEngine[i]) m_mediaEngine[i]->Pause();
            }
            return;
        }
        ShowWindow(m_hwnd, SW_SHOWNA);

        bool pathChanged = (_wcsicmp(cfg.mediaPath.c_str(), m_currentPath.c_str()) != 0);
        m_cfg = cfg;
        m_isImage = IsImageFile(cfg.mediaPath);

        if (m_isImage) {
            for (int i = 0; i < 2; ++i) {
                if (m_mediaEngine[i]) m_mediaEngine[i]->Pause();
                if (m_videoHwnd[i]) ShowWindow(m_videoHwnd[i], SW_HIDE);
            }
            if (pathChanged) {
                m_currentPath = cfg.mediaPath;
                LoadImageBitmap(cfg.mediaPath);
            }
            InvalidateRect(m_hwnd, nullptr, FALSE);
            return;
        }

        m_imageBitmap.Reset();
        for (int i = 0; i < 2; ++i) {
            if (m_videoHwnd[i]) ShowWindow(m_videoHwnd[i], SW_SHOWNA);
        }
        if (pathChanged) {
            m_currentPath = cfg.mediaPath;
            m_activeSlot = 0;
            m_preRolling = false;
            BSTR url = SysAllocString(cfg.mediaPath.c_str());
            if (url) {
                for (int i = 0; i < 2; ++i) {
                    if (m_mediaEngine[i]) {
                        m_mediaEngine[i]->SetSource(url);
                        m_mediaEngine[i]->SetLoop(TRUE);
                    }
                }
                SysFreeString(url);
            }
            if (m_videoHwnd[0]) SetWindowPos(m_videoHwnd[0], HWND_TOP, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
        }

        for (int i = 0; i < 2; ++i) {
            if (m_mediaEngineEx[i]) {
                RECT rc{};
                GetClientRect(m_hwnd, &rc);
                DWORD vw = 0, vh = 0;
                if (SUCCEEDED(m_mediaEngineEx[i]->GetNativeVideoSize(&vw, &vh)) && vw > 0 && vh > 0 && rc.right > 0 && rc.bottom > 0) {
                    float winRatio = static_cast<float>(rc.right) / static_cast<float>(rc.bottom);
                    float vidRatio = static_cast<float>(vw) / static_cast<float>(vh);
                    MFVideoNormalizedRect src{ 0.0f, 0.0f, 1.0f, 1.0f };
                    if (m_cfg.fit == 0) {
                        if (vidRatio > winRatio) {
                            float keep = winRatio / vidRatio;
                            float margin = 1.0f - keep;
                            src.left = margin * (m_cfg.posX / 100.0f);
                            src.right = src.left + keep;
                        } else if (vidRatio < winRatio) {
                            float keep = vidRatio / winRatio;
                            float margin = 1.0f - keep;
                            src.top = margin * (m_cfg.posY / 100.0f);
                            src.bottom = src.top + keep;
                        }
                        m_mediaEngineEx[i]->UpdateVideoStream(&src, &rc, nullptr);
                    } else {
                        m_mediaEngineEx[i]->UpdateVideoStream(nullptr, &rc, nullptr);
                    }
                } else {
                    m_mediaEngineEx[i]->UpdateVideoStream(nullptr, &rc, nullptr);
                }
            }
            if (m_mediaEngine[i]) {
                m_mediaEngine[i]->SetLoop(TRUE);
                m_mediaEngine[i]->SetMuted(cfg.muted ? TRUE : FALSE);
                double vol = std::max(0.0, std::min(1.0, cfg.volume / 100.0));
                m_mediaEngine[i]->SetVolume(vol);
                double rate = std::max(0.25, std::min(2.0, cfg.speedX100 / 100.0));
                m_mediaEngine[i]->SetPlaybackRate(rate);

                if (cfg.paused || i != m_activeSlot) {
                    m_mediaEngine[i]->Pause();
                } else {
                    m_mediaEngine[i]->Play();
                }
            }
        }
    }

    HWND GetHwnd() const { return m_hwnd; }

private:
    static LRESULT CALLBACK StaticWndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
        WallpaperApp* self = nullptr;
        if (msg == WM_NCCREATE) {
            auto* cs = reinterpret_cast<CREATESTRUCTW*>(lp);
            self = static_cast<WallpaperApp*>(cs->lpCreateParams);
            SetWindowLongPtrW(hwnd, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(self));
        } else {
            self = reinterpret_cast<WallpaperApp*>(GetWindowLongPtrW(hwnd, GWLP_USERDATA));
        }
        if (self) return self->WndProc(hwnd, msg, wp, lp);
        return DefWindowProcW(hwnd, msg, wp, lp);
    }

    LRESULT WndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
        switch (msg) {
            case WM_ERASEBKGND: {
                if (!m_isImage) return 1;
                return DefWindowProcW(hwnd, msg, wp, lp);
            }
            case WM_PAINT: {
                PAINTSTRUCT ps{};
                BeginPaint(hwnd, &ps);
                if (m_isImage) RenderImage();
                EndPaint(hwnd, &ps);
                return 0;
            }
            case WM_SIZE: {
                for (int i = 0; i < 2; ++i) {
                    if (m_videoHwnd[i]) {
                        SetWindowPos(m_videoHwnd[i], nullptr, 0, 0, LOWORD(lp), HIWORD(lp), SWP_NOZORDER | SWP_NOACTIVATE);
                    }
                }
                ApplyConfig(m_cfg);
                if (m_d2dTarget) {
                    D2D1_SIZE_U sz = D2D1::SizeU(LOWORD(lp), HIWORD(lp));
                    m_d2dTarget->Resize(sz);
                }
                return 0;
            }
            case kWmConfigSync: {
                ApplyConfig(ReadConfigFromRegistry());
                return 0;
            }
            case kWmConfigSync + 1: {
                int slot = static_cast<int>(wp);
                if (!m_isImage && !m_cfg.paused && slot == m_activeSlot && m_mediaEngine[slot]) {
                    double dur = m_mediaEngine[slot]->GetDuration();
                    double cur = m_mediaEngine[slot]->GetCurrentTime();
                    int nextSlot = 1 - m_activeSlot;
                    if (dur > 0.8 && !m_preRolling && cur >= dur - 0.35) {
                        m_preRolling = true;
                        if (m_mediaEngine[nextSlot]) {
                            m_mediaEngine[nextSlot]->SetCurrentTime(0.0);
                            m_mediaEngine[nextSlot]->Play();
                        }
                    } else if (dur > 0.8 && m_preRolling && cur >= dur - 0.06) {
                        if (m_videoHwnd[nextSlot]) {
                            SetWindowPos(m_videoHwnd[nextSlot], HWND_TOP, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE);
                        }
                        m_mediaEngine[slot]->Pause();
                        m_mediaEngine[slot]->SetCurrentTime(0.0);
                        m_activeSlot = nextSlot;
                        m_preRolling = false;
                    }
                }
                return 0;
            }
            default:
                return DefWindowProcW(hwnd, msg, wp, lp);
        }
    }

    void InitD3D() {
        D3D_FEATURE_LEVEL levels[] = { D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0 };
        UINT flags = D3D11_CREATE_DEVICE_BGRA_SUPPORT | D3D11_CREATE_DEVICE_VIDEO_SUPPORT;
        D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, flags, levels, 2,
                          D3D11_SDK_VERSION, &m_d3dDevice, nullptr, &m_d3dCtx);
        if (m_d3dDevice) {
            ComPtr<ID3D10Multithread> mt;
            if (SUCCEEDED(m_d3dDevice.As(&mt)) && mt) {
                mt->SetMultithreadProtected(TRUE);
            }
            UINT token = 0;
            if (SUCCEEDED(MFCreateDXGIDeviceManager(&token, &m_dxgiManager)) && m_dxgiManager) {
                m_dxgiManager->ResetDevice(m_d3dDevice.Get(), token);
            }
        }
    }

    void InitMediaEngines() {
        ComPtr<IMFMediaEngineClassFactory> factory;
        if (FAILED(CoCreateInstance(CLSID_MFMediaEngineClassFactory, nullptr, CLSCTX_INPROC_SERVER,
                                    IID_PPV_ARGS(&factory))) || !factory) {
            return;
        }
        for (int i = 0; i < 2; ++i) {
            ComPtr<IMFAttributes> attrs;
            if (FAILED(MFCreateAttributes(&attrs, 4)) || !attrs) continue;

            m_notify[i].Attach(new MediaEngineNotify(m_hwnd, i));
            attrs->SetUnknown(MF_MEDIA_ENGINE_CALLBACK, m_notify[i].Get());
            attrs->SetUINT64(MF_MEDIA_ENGINE_PLAYBACK_HWND, reinterpret_cast<UINT64>(m_videoHwnd[i]));
            attrs->SetUINT32(MF_MEDIA_ENGINE_VIDEO_OUTPUT_FORMAT, DXGI_FORMAT_B8G8R8A8_UNORM);
            if (m_dxgiManager) {
                attrs->SetUnknown(MF_MEDIA_ENGINE_DXGI_MANAGER, m_dxgiManager.Get());
            }

            if (SUCCEEDED(factory->CreateInstance(0, attrs.Get(), &m_mediaEngine[i])) && m_mediaEngine[i]) {
                m_mediaEngine[i].As(&m_mediaEngineEx[i]);
            }
        }
    }

    void LoadImageBitmap(const std::wstring& path) {
        m_imageBitmap.Reset();
        if (!m_d2dFactory) {
            D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, IID_PPV_ARGS(&m_d2dFactory));
        }
        if (!m_wicFactory) {
            CoCreateInstance(CLSID_WICImagingFactory, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&m_wicFactory));
        }
        if (!m_d2dTarget && m_d2dFactory) {
            RECT rc{};
            GetClientRect(m_hwnd, &rc);
            m_d2dFactory->CreateHwndRenderTarget(
                D2D1::RenderTargetProperties(),
                D2D1::HwndRenderTargetProperties(m_hwnd, D2D1::SizeU(rc.right, rc.bottom)),
                &m_d2dTarget);
        }
        if (!m_wicFactory || !m_d2dTarget) return;

        ComPtr<IWICBitmapDecoder> decoder;
        if (FAILED(m_wicFactory->CreateDecoderFromFilename(path.c_str(), nullptr, GENERIC_READ,
                                                           WICDecodeMetadataCacheOnDemand, &decoder))) {
            return;
        }
        ComPtr<IWICBitmapFrameDecode> frame;
        if (FAILED(decoder->GetFrame(0, &frame))) return;
        ComPtr<IWICFormatConverter> conv;
        if (FAILED(m_wicFactory->CreateFormatConverter(&conv))) return;
        if (FAILED(conv->Initialize(frame.Get(), GUID_WICPixelFormat32bppPBGRA,
                                    WICBitmapDitherTypeNone, nullptr, 0.0f, WICBitmapPaletteTypeCustom))) {
            return;
        }
        m_d2dTarget->CreateBitmapFromWicBitmap(conv.Get(), nullptr, &m_imageBitmap);
    }

    void RenderImage() {
        if (!m_d2dTarget) return;
        m_d2dTarget->BeginDraw();
        m_d2dTarget->Clear(D2D1::ColorF(D2D1::ColorF::Black));
        if (m_imageBitmap) {
            D2D1_SIZE_F rtSize = m_d2dTarget->GetSize();
            D2D1_SIZE_F imgSize = m_imageBitmap->GetSize();
            float sx = rtSize.width / std::max(1.0f, imgSize.width);
            float sy = rtSize.height / std::max(1.0f, imgSize.height);
            D2D1_RECT_F dst = D2D1::RectF(0, 0, rtSize.width, rtSize.height);
            if (m_cfg.fit == 0) {
                float s = std::max(sx, sy);
                float dw = imgSize.width * s;
                float dh = imgSize.height * s;
                float ox = (rtSize.width - dw) * (m_cfg.posX / 100.0f);
                float oy = (rtSize.height - dh) * (m_cfg.posY / 100.0f);
                dst = D2D1::RectF(ox, oy, ox + dw, oy + dh);
            } else if (m_cfg.fit == 1) {
                float s = std::min(sx, sy);
                float dw = imgSize.width * s;
                float dh = imgSize.height * s;
                float ox = (rtSize.width - dw) * 0.5f;
                float oy = (rtSize.height - dh) * 0.5f;
                dst = D2D1::RectF(ox, oy, ox + dw, oy + dh);
            }
            m_d2dTarget->DrawBitmap(m_imageBitmap.Get(), dst);
            if (m_cfg.dim > 0) {
                ComPtr<ID2D1SolidColorBrush> dimBrush;
                m_d2dTarget->CreateSolidColorBrush(
                    D2D1::ColorF(0.0f, 0.0f, 0.0f, std::min(0.8f, m_cfg.dim / 100.0f)), &dimBrush);
                if (dimBrush) {
                    m_d2dTarget->FillRectangle(D2D1::RectF(0, 0, rtSize.width, rtSize.height), dimBrush.Get());
                }
            }
        }
        m_d2dTarget->EndDraw();
    }

    HINSTANCE m_hInst = nullptr;
    HWND m_workerW = nullptr;
    HWND m_hwnd = nullptr;
    int m_x = 0, m_y = 0, m_w = 1920, m_h = 1080;

    WallpaperConfig m_cfg{};
    std::wstring m_currentPath;
    bool m_isImage = false;

    ComPtr<ID3D11Device> m_d3dDevice;
    ComPtr<ID3D11DeviceContext> m_d3dCtx;
    ComPtr<IMFDXGIDeviceManager> m_dxgiManager;
    HWND m_videoHwnd[2]{ nullptr, nullptr };
    ComPtr<IMFMediaEngine> m_mediaEngine[2];
    ComPtr<IMFMediaEngineEx> m_mediaEngineEx[2];
    ComPtr<MediaEngineNotify> m_notify[2];
    int m_activeSlot = 0;
    bool m_preRolling = false;

    ComPtr<ID2D1Factory> m_d2dFactory;
    ComPtr<ID2D1HwndRenderTarget> m_d2dTarget;
    ComPtr<IWICImagingFactory> m_wicFactory;
    ComPtr<ID2D1Bitmap> m_imageBitmap;
};

} // namespace

int WINAPI wWinMain(HINSTANCE hInst, HINSTANCE, PWSTR, int) {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);

    HANDLE aliveMutex = CreateMutexW(nullptr, TRUE, kAliveMutexName);
    if (GetLastError() == ERROR_ALREADY_EXISTS) {
        if (aliveMutex) CloseHandle(aliveMutex);
        HANDLE syncEv = OpenEventW(EVENT_MODIFY_STATE, FALSE, kSyncEventName);
        if (syncEv) { SetEvent(syncEv); CloseHandle(syncEv); }
        return 0;
    }

    CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED);
    MFStartup(MF_VERSION);

    HANDLE syncEvent = CreateEventW(nullptr, FALSE, FALSE, kSyncEventName);
    HANDLE quitEvent = CreateEventW(nullptr, TRUE, FALSE, kQuitEventName);

    WallpaperApp app;
    if (app.Init(hInst)) {
        HANDLE waits[2] = { quitEvent, syncEvent };
        bool running = true;
        while (running) {
            DWORD res = MsgWaitForMultipleObjects(2, waits, FALSE, INFINITE, QS_ALLINPUT);
            if (res == WAIT_OBJECT_0) {
                running = false;
                break;
            }
            if (res == WAIT_OBJECT_0 + 1) {
                app.ApplyConfig(ReadConfigFromRegistry());
            } else if (res == WAIT_OBJECT_0 + 2) {
                MSG msg{};
                while (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE)) {
                    if (msg.message == WM_QUIT) {
                        running = false;
                        break;
                    }
                    TranslateMessage(&msg);
                    DispatchMessageW(&msg);
                }
            } else {
                break;
            }
        }
        app.Shutdown();
    }

    if (syncEvent) CloseHandle(syncEvent);
    if (quitEvent) CloseHandle(quitEvent);
    if (aliveMutex) {
        ReleaseMutex(aliveMutex);
        CloseHandle(aliveMutex);
    }

    MFShutdown();
    CoUninitialize();
    return 0;
}
