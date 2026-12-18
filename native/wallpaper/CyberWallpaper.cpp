#define NOMINMAX
#include <windows.h>
#include <d3d11.h>
#include <dxgi1_2.h>
#include <d2d1.h>
#include <wincodec.h>
#include <mfapi.h>
#include <mfmediaengine.h>
#include <wrl/client.h>

#include <algorithm>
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
constexpr UINT kWmMediaReady = WM_APP + 2;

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
    MediaEngineNotify(HWND hwnd, int slot) : m_hwnd(hwnd), m_slot(slot) {}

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
            event == MF_MEDIA_ENGINE_EVENT_CANPLAY ||
            event == MF_MEDIA_ENGINE_EVENT_FIRSTFRAMEREADY) {
            PostMessageW(m_hwnd, kWmMediaReady, static_cast<WPARAM>(m_slot), event);
        }
        return S_OK;
    }

private:
    std::atomic<long> m_refCount{ 1 };
    HWND m_hwnd = nullptr;
    int m_slot = 0;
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
            m_w = std::max<int>(64, mi.rcMonitor.right - mi.rcMonitor.left);
            m_h = std::max<int>(64, mi.rcMonitor.bottom - mi.rcMonitor.top);
        } else {
            m_w = std::max<int>(64, wrc.right - wrc.left);
            m_h = std::max<int>(64, wrc.bottom - wrc.top);
        }

        WNDCLASSW wc{};
        wc.lpfnWndProc = StaticWndProc;
        wc.hInstance = hInst;
        wc.lpszClassName = L"CyberIslandNativeWallpaper";
        wc.hbrBackground = nullptr;
        RegisterClassW(&wc);

        // WS_EX_NOREDIRECTIONBITMAP ensures DWM presents ONLY the opaque DXGI Flip SwapChain (no GDI flash).
        m_hwnd = CreateWindowExW(
            WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_NOREDIRECTIONBITMAP,
            wc.lpszClassName,
            L"Cyber Island Native Wallpaper",
            WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS,
            m_x, m_y, m_w, m_h,
            m_workerW,
            nullptr,
            hInst,
            this);
        if (!m_hwnd) {
            m_hwnd = CreateWindowExW(
                WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
                wc.lpszClassName,
                L"Cyber Island Native Wallpaper",
                WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS,
                m_x, m_y, m_w, m_h,
                m_workerW,
                nullptr,
                hInst,
                this);
        }
        if (!m_hwnd) return false;

        if (!InitD3D()) return false;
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
            m_notify[i].Reset();
        }
        m_imageBitmap.Reset();
        m_d2dTarget.Reset();
        m_d2dFactory.Reset();
        m_wicFactory.Reset();
        m_backBuffer.Reset();
        m_swapChain.Reset();
        m_dxgiManager.Reset();
        m_d3dCtx.Reset();
        m_d3dDevice.Reset();
        if (m_hwnd) {
            DestroyWindow(m_hwnd);
            m_hwnd = nullptr;
        }
        RestoreSystemWallpaper();
    }

    bool ShouldTickVideo() const {
        return m_cfg.enabled && !m_cfg.paused && !m_isImage && !m_cfg.mediaPath.empty();
    }

    void ApplyConfig(const WallpaperConfig& cfg) {
        if (!cfg.enabled || cfg.mediaPath.empty()) {
            ShowWindow(m_hwnd, SW_HIDE);
            for (int i = 0; i < 2; ++i) {
                if (m_mediaEngine[i]) m_mediaEngine[i]->Pause();
            }
            m_cfg = cfg;
            return;
        }
        ShowWindow(m_hwnd, SW_SHOWNA);

        bool pathChanged = (_wcsicmp(cfg.mediaPath.c_str(), m_currentPath.c_str()) != 0);
        m_cfg = cfg;
        m_isImage = IsImageFile(cfg.mediaPath);

        if (m_isImage) {
            for (int i = 0; i < 2; ++i) {
                if (m_mediaEngine[i]) m_mediaEngine[i]->Pause();
            }
            if (pathChanged) {
                m_currentPath = cfg.mediaPath;
                LoadImageBitmap(cfg.mediaPath);
            }
            RenderImage();
            return;
        }

        m_imageBitmap.Reset();
        if (pathChanged) {
            m_currentPath = cfg.mediaPath;
            m_activeSlot = 0;
            m_preRolling = false;
            m_backupPrimed = false;
            m_hasPresentedFrame = false;
            BSTR url = SysAllocString(cfg.mediaPath.c_str());
            if (url) {
                for (int i = 0; i < 2; ++i) {
                    if (m_mediaEngine[i]) {
                        m_mediaEngine[i]->SetSource(url);
                        m_mediaEngine[i]->SetLoop(FALSE);
                    }
                }
                SysFreeString(url);
            }
        }

        for (int i = 0; i < 2; ++i) {
            if (!m_mediaEngine[i]) continue;
            m_mediaEngine[i]->SetLoop(FALSE);
            m_mediaEngine[i]->SetMuted((cfg.muted || i != m_activeSlot) ? TRUE : FALSE);
            double vol = std::max(0.0, std::min(1.0, cfg.volume / 100.0));
            m_mediaEngine[i]->SetVolume(vol);
            double rate = std::max(0.25, std::min(2.0, cfg.speedX100 / 100.0));
            m_mediaEngine[i]->SetPlaybackRate(rate);

            if (cfg.paused) {
                m_mediaEngine[i]->Pause();
            } else if (i == m_activeSlot) {
                m_mediaEngine[i]->Play();
            } else if (!m_preRolling) {
                m_mediaEngine[i]->Pause();
            }
        }
    }

    void TickVideoFrame() {
        if (!ShouldTickVideo() || !m_swapChain || !m_backBuffer) return;
        IMFMediaEngine* active = m_mediaEngine[m_activeSlot].Get();
        if (!active) return;

        int nextSlot = 1 - m_activeSlot;
        IMFMediaEngine* backup = m_mediaEngine[nextSlot].Get();

        double dur = active->GetDuration();
        double cur = active->GetCurrentTime();
        bool ended = (active->IsEnded() == TRUE);

        // Pre-roll backup slot 0.40s before EOF with SetLoop(FALSE) so single-engine seek never happens internally
        if (backup && dur > 0.8) {
            if (!m_preRolling && (cur >= dur - 0.40 || ended)) {
                m_preRolling = true;
                m_backupPrimed = false;
                backup->SetLoop(FALSE);
                backup->SetMuted(TRUE);
                backup->SetCurrentTime(0.0);
                backup->Play();
            }

            if (m_preRolling) {
                LONGLONG dummyPts = 0;
                if (backup->HasVideo() && backup->OnVideoStreamTick(&dummyPts) == S_OK && dummyPts >= 0) {
                    m_backupPrimed = true;
                }
            }

            if (m_preRolling && (cur >= dur - 0.05 || ended)) {
                LONGLONG bPts = 0;
                bool ready = backup->HasVideo() &&
                             (m_backupPrimed || (backup->OnVideoStreamTick(&bPts) == S_OK && bPts >= 0));
                if (ready && TransferAndPresent(backup)) {
                    active->Pause();
                    active->SetMuted(TRUE);
                    active->SetCurrentTime(0.0);
                    backup->SetMuted(m_cfg.muted ? TRUE : FALSE);
                    m_activeSlot = nextSlot;
                    m_preRolling = false;
                    m_backupPrimed = false;
                    return;
                }
                if (ended) {
                    // Hold last presented frame in Flip swapchain while backup finishes priming
                    return;
                }
            }
        } else if (dur > 0.0 && dur <= 0.8) {
            active->SetLoop(TRUE);
        }

        if (!active->HasVideo()) return;
        LONGLONG pts = 0;
        if (active->OnVideoStreamTick(&pts) == S_OK && pts >= 0) {
            TransferAndPresent(active);
        } else if (!m_hasPresentedFrame) {
            // Paint initial frame as soon as loaded
            TransferAndPresent(active);
        }
    }

private:
    bool TransferAndPresent(IMFMediaEngine* engine) {
        if (!engine || !m_backBuffer || !m_swapChain) return false;
        MFVideoNormalizedRect src{ 0.0f, 0.0f, 1.0f, 1.0f };
        RECT dst{ 0, 0, m_w, m_h };

        DWORD vw = 0, vh = 0;
        if (SUCCEEDED(engine->GetNativeVideoSize(&vw, &vh)) && vw > 0 && vh > 0 && m_w > 0 && m_h > 0) {
            float winRatio = static_cast<float>(m_w) / static_cast<float>(m_h);
            float vidRatio = static_cast<float>(vw) / static_cast<float>(vh);
            if (m_cfg.fit == 0) { // cover
                if (vidRatio > winRatio) {
                    float keep = winRatio / vidRatio;
                    src.left = (1.0f - keep) * (m_cfg.posX / 100.0f);
                    src.right = src.left + keep;
                } else if (vidRatio < winRatio) {
                    float keep = vidRatio / winRatio;
                    src.top = (1.0f - keep) * (m_cfg.posY / 100.0f);
                    src.bottom = src.top + keep;
                }
            } else if (m_cfg.fit == 1) { // contain
                if (vidRatio > winRatio) {
                    int dh = static_cast<int>(m_w / vidRatio);
                    dst.top = (m_h - dh) / 2;
                    dst.bottom = dst.top + dh;
                } else if (vidRatio < winRatio) {
                    int dw = static_cast<int>(m_h * vidRatio);
                    dst.left = (m_w - dw) / 2;
                    dst.right = dst.left + dw;
                }
            }
        }

        MFARGB border{ 0, 0, 0, 255 };
        HRESULT hr = engine->TransferVideoFrame(m_backBuffer.Get(), &src, &dst, &border);
        if (FAILED(hr)) return false;

        m_hasPresentedFrame = true;
        m_swapChain->Present(1, 0);
        return true;
    }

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
            case WM_ERASEBKGND:
                return 1;
            case WM_PAINT: {
                PAINTSTRUCT ps{};
                BeginPaint(hwnd, &ps);
                if (m_isImage) RenderImage();
                EndPaint(hwnd, &ps);
                return 0;
            }
            case WM_SIZE: {
                int nw = std::max<int>(64, LOWORD(lp));
                int nh = std::max<int>(64, HIWORD(lp));
                if (nw != m_w || nh != m_h) {
                    m_w = nw;
                    m_h = nh;
                    if (m_swapChain) {
                        m_d2dTarget.Reset();
                        m_backBuffer.Reset();
                        m_swapChain->ResizeBuffers(2, m_w, m_h, DXGI_FORMAT_B8G8R8A8_UNORM, 0);
                        m_swapChain->GetBuffer(0, IID_PPV_ARGS(&m_backBuffer));
                    }
                    if (m_isImage) RenderImage();
                }
                return 0;
            }
            case kWmMediaReady: {
                int slot = static_cast<int>(wp);
                if (!m_isImage && m_mediaEngine[slot]) {
                    if (slot == m_activeSlot && !m_cfg.paused && m_cfg.enabled) {
                        m_mediaEngine[slot]->Play();
                        TickVideoFrame();
                    } else if (!m_preRolling && slot != m_activeSlot) {
                        m_mediaEngine[slot]->Pause();
                    }
                }
                return 0;
            }
            default:
                return DefWindowProcW(hwnd, msg, wp, lp);
        }
    }

    bool InitD3D() {
        D3D_FEATURE_LEVEL levels[] = { D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0 };
        UINT flags = D3D11_CREATE_DEVICE_BGRA_SUPPORT | D3D11_CREATE_DEVICE_VIDEO_SUPPORT;
        if (FAILED(D3D11CreateDevice(nullptr, D3D_DRIVER_TYPE_HARDWARE, nullptr, flags, levels, 2,
                                     D3D11_SDK_VERSION, &m_d3dDevice, nullptr, &m_d3dCtx)) || !m_d3dDevice) {
            return false;
        }

        ComPtr<ID3D10Multithread> mt;
        if (SUCCEEDED(m_d3dDevice.As(&mt)) && mt) {
            mt->SetMultithreadProtected(TRUE);
        }
        UINT token = 0;
        if (SUCCEEDED(MFCreateDXGIDeviceManager(&token, &m_dxgiManager)) && m_dxgiManager) {
            m_dxgiManager->ResetDevice(m_d3dDevice.Get(), token);
        }

        ComPtr<IDXGIDevice> dxgiDev;
        ComPtr<IDXGIAdapter> adapter;
        ComPtr<IDXGIFactory2> dxgiFactory;
        if (FAILED(m_d3dDevice.As(&dxgiDev)) ||
            FAILED(dxgiDev->GetAdapter(&adapter)) ||
            FAILED(adapter->GetParent(IID_PPV_ARGS(&dxgiFactory)))) {
            return false;
        }

        DXGI_SWAP_CHAIN_DESC1 desc{};
        desc.Width = m_w;
        desc.Height = m_h;
        desc.Format = DXGI_FORMAT_B8G8R8A8_UNORM;
        desc.SampleDesc.Count = 1;
        desc.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
        desc.BufferCount = 2;
        desc.Scaling = DXGI_SCALING_STRETCH;
        desc.SwapEffect = DXGI_SWAP_EFFECT_FLIP_SEQUENTIAL;
        desc.AlphaMode = DXGI_ALPHA_MODE_IGNORE;

        if (FAILED(dxgiFactory->CreateSwapChainForHwnd(m_d3dDevice.Get(), m_hwnd, &desc, nullptr, nullptr, &m_swapChain)) ||
            !m_swapChain) {
            return false;
        }
        m_swapChain->GetBuffer(0, IID_PPV_ARGS(&m_backBuffer));
        return m_backBuffer != nullptr;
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
            attrs->SetUINT32(MF_MEDIA_ENGINE_VIDEO_OUTPUT_FORMAT, DXGI_FORMAT_B8G8R8A8_UNORM);
            if (m_dxgiManager) {
                attrs->SetUnknown(MF_MEDIA_ENGINE_DXGI_MANAGER, m_dxgiManager.Get());
            }

            factory->CreateInstance(0, attrs.Get(), &m_mediaEngine[i]);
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
        if (!m_d2dTarget && m_d2dFactory && m_swapChain) {
            ComPtr<IDXGISurface> surf;
            if (SUCCEEDED(m_swapChain->GetBuffer(0, IID_PPV_ARGS(&surf))) && surf) {
                D2D1_RENDER_TARGET_PROPERTIES props = D2D1::RenderTargetProperties(
                    D2D1_RENDER_TARGET_TYPE_DEFAULT,
                    D2D1::PixelFormat(DXGI_FORMAT_B8G8R8A8_UNORM, D2D1_ALPHA_MODE_PREMULTIPLIED));
                m_d2dFactory->CreateDxgiSurfaceRenderTarget(surf.Get(), &props, &m_d2dTarget);
            }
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
        if (!m_d2dTarget || !m_swapChain) return;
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
        m_swapChain->Present(1, 0);
    }

    HINSTANCE m_hInst = nullptr;
    HWND m_workerW = nullptr;
    HWND m_hwnd = nullptr;
    int m_x = 0, m_y = 0, m_w = 1920, m_h = 1080;

    WallpaperConfig m_cfg{};
    std::wstring m_currentPath;
    bool m_isImage = false;
    bool m_hasPresentedFrame = false;

    ComPtr<ID3D11Device> m_d3dDevice;
    ComPtr<ID3D11DeviceContext> m_d3dCtx;
    ComPtr<IMFDXGIDeviceManager> m_dxgiManager;
    ComPtr<IDXGISwapChain1> m_swapChain;
    ComPtr<ID3D11Texture2D> m_backBuffer;

    ComPtr<IMFMediaEngine> m_mediaEngine[2];
    ComPtr<MediaEngineNotify> m_notify[2];
    int m_activeSlot = 0;
    bool m_preRolling = false;
    bool m_backupPrimed = false;

    ComPtr<ID2D1Factory> m_d2dFactory;
    ComPtr<ID2D1RenderTarget> m_d2dTarget;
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
        ULONGLONG lastTickMs = 0;
        bool running = true;
        while (running) {
            DWORD timeoutMs = INFINITE;
            if (app.ShouldTickVideo()) {
                ULONGLONG now = GetTickCount64();
                ULONGLONG elapsed = (lastTickMs == 0) ? 14 : (now - lastTickMs);
                timeoutMs = (elapsed >= 14) ? 0 : static_cast<DWORD>(14 - elapsed);
            }
            DWORD res = MsgWaitForMultipleObjects(2, waits, FALSE, timeoutMs, QS_ALLINPUT);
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
            } else if (res != WAIT_TIMEOUT) {
                break;
            }

            if (running && app.ShouldTickVideo()) {
                ULONGLONG now = GetTickCount64();
                if (now - lastTickMs >= 14) {
                    lastTickMs = now;
                    app.TickVideoFrame();
                }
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
