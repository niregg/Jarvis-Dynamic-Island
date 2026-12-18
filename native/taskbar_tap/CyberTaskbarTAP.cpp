#define NOMINMAX
#include <windows.h>
#include <unknwn.h>
#include <ocidl.h>
#include <xamlOM.h>
#include <wrl/client.h>

#ifdef GetCurrentTime
#undef GetCurrentTime
#endif
#include <winrt/base.h>
#include <winrt/Windows.Foundation.h>
#include <winrt/Windows.UI.Core.h>
#include <winrt/Windows.UI.Xaml.h>

#include <atomic>
#include <cstdio>
#include <mutex>
#include <string>
#include <unordered_set>

using Microsoft::WRL::ComPtr;

// {7D4E3B91-8A2C-4F1E-9C3A-5E7B2D1F4A89}
static const CLSID CLSID_CyberTaskbarTap = {
    0x7d4e3b91, 0x8a2c, 0x4f1e, { 0x9c, 0x3a, 0x5e, 0x7b, 0x2d, 0x1f, 0x4a, 0x89 }
};

static const wchar_t* kRegSubKey = L"Software\\CyberIsland\\Taskbar";
static const wchar_t* kSyncEventName = L"Local\\CyberIslandTaskbarSync";
static const wchar_t* kQuitEventName = L"Local\\CyberIslandTaskbarQuit";
static const wchar_t* kAliveMutexName = L"Local\\CyberIslandTaskbarTapAlive";

static std::atomic<long> g_moduleRefCount{ 0 };
static HMODULE g_hModule = nullptr;

namespace {

struct TaskbarConfig {
    bool enabled = true;
    int accent = 2; // 0=normal, 1=opaque, 2=clear, 3=blur, 4=acrylic
    uint32_t abgr = 0x00000000;
    bool showLine = false;
};

void SafeLog(const wchar_t* msg) {
    wchar_t dllPath[MAX_PATH]{};
    if (!g_hModule || GetModuleFileNameW(g_hModule, dllPath, MAX_PATH) == 0) return;
    std::wstring path(dllPath);
    size_t pos = path.find_last_of(L"\\/");
    if (pos == std::wstring::npos) return;
    path = path.substr(0, pos + 1) + L"tap_debug.log";

    HANDLE hFile = CreateFileW(path.c_str(), FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE,
                               nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (hFile == INVALID_HANDLE_VALUE) return;
    int utf8Len = WideCharToMultiByte(CP_UTF8, 0, msg, -1, nullptr, 0, nullptr, nullptr);
    if (utf8Len > 1) {
        std::string buf(static_cast<size_t>(utf8Len), '\0');
        WideCharToMultiByte(CP_UTF8, 0, msg, -1, buf.data(), utf8Len, nullptr, nullptr);
        buf.back() = '\n';
        DWORD written = 0;
        WriteFile(hFile, buf.data(), static_cast<DWORD>(buf.size()), &written, nullptr);
    }
    CloseHandle(hFile);
}

TaskbarConfig ReadConfigFromRegistry() {
    TaskbarConfig cfg{};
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
    cfg.accent = static_cast<int>(readDword(L"Accent", 2));
    cfg.abgr = static_cast<uint32_t>(readDword(L"ColorABGR", 0x00000000));
    cfg.showLine = readDword(L"ShowLine", 0) != 0;
    RegCloseKey(hKey);
    return cfg;
}

struct ACCENT_POLICY {
    int AccentState;
    int AccentFlags;
    DWORD GradientColor;
    int AnimationId;
};

struct WINDOWCOMPOSITIONATTRIBDATA {
    int Attribute;
    PVOID Data;
    SIZE_T SizeOfData;
};

using PfnSetWindowCompositionAttribute = BOOL(WINAPI*)(HWND, WINDOWCOMPOSITIONATTRIBDATA*);

void ApplyWin32AccentToTaskbars(const TaskbarConfig& cfg) {
    HMODULE hUser32 = GetModuleHandleW(L"user32.dll");
    if (!hUser32) return;
    auto setWca = reinterpret_cast<PfnSetWindowCompositionAttribute>(
        GetProcAddress(hUser32, "SetWindowCompositionAttribute"));
    if (!setWca) return;

    ACCENT_POLICY pol{};
    if (!cfg.enabled || cfg.accent == 0) {
        pol.AccentState = 0;
        pol.AccentFlags = 0;
        pol.GradientColor = 0;
    } else {
        pol.AccentState = cfg.accent;
        pol.AccentFlags = 2;
        DWORD color = cfg.abgr;
        if (cfg.accent == 4 && (color & 0xFF000000) == 0) {
            color |= 0x01000000;
        }
        pol.GradientColor = color;
    }

    WINDOWCOMPOSITIONATTRIBDATA data{ 19, &pol, sizeof(pol) };

    HWND primary = FindWindowW(L"Shell_TrayWnd", nullptr);
    if (primary) {
        setWca(primary, &data);
    }

    HWND secondary = nullptr;
    while ((secondary = FindWindowExW(nullptr, secondary, L"Shell_SecondaryTrayWnd", nullptr)) != nullptr) {
        setWca(secondary, &data);
    }
}

} // namespace

class CyberTaskbarTap final : public IObjectWithSite, public IVisualTreeServiceCallback2 {
public:
    CyberTaskbarTap() {
        g_moduleRefCount.fetch_add(1, std::memory_order_relaxed);
    }

    ~CyberTaskbarTap() {
        CleanupWorker();
        g_moduleRefCount.fetch_sub(1, std::memory_order_relaxed);
    }

    IFACEMETHODIMP QueryInterface(REFIID riid, void** ppv) override {
        if (!ppv) return E_POINTER;
        *ppv = nullptr;
        if (riid == __uuidof(IUnknown) || riid == __uuidof(IObjectWithSite)) {
            *ppv = static_cast<IObjectWithSite*>(this);
        } else if (riid == __uuidof(IVisualTreeServiceCallback) || riid == __uuidof(IVisualTreeServiceCallback2)) {
            *ppv = static_cast<IVisualTreeServiceCallback2*>(this);
        } else {
            return E_NOINTERFACE;
        }
        AddRef();
        return S_OK;
    }

    IFACEMETHODIMP_(ULONG) AddRef() override {
        return static_cast<ULONG>(m_refCount.fetch_add(1, std::memory_order_relaxed) + 1);
    }

    IFACEMETHODIMP_(ULONG) Release() override {
        long res = m_refCount.fetch_sub(1, std::memory_order_acq_rel) - 1;
        if (res == 0) {
            delete this;
        }
        return static_cast<ULONG>(res);
    }

    IFACEMETHODIMP SetSite(IUnknown* pUnkSite) override {
        if (!pUnkSite) {
            CleanupWorker();
            if (m_visualTree) {
                m_visualTree->UnadviseVisualTreeChange(this);
            }
            m_visualTree.Reset();
            m_xamlDiag.Reset();
            m_site.Reset();
            return S_OK;
        }

        m_site = pUnkSite;
        if (FAILED(pUnkSite->QueryInterface(IID_PPV_ARGS(&m_xamlDiag))) ||
            FAILED(pUnkSite->QueryInterface(IID_PPV_ARGS(&m_visualTree)))) {
            return E_FAIL;
        }

        m_aliveMutex = CreateMutexW(nullptr, FALSE, kAliveMutexName);
        m_syncEvent = CreateEventW(nullptr, FALSE, FALSE, kSyncEventName);
        m_quitEvent = CreateEventW(nullptr, TRUE, FALSE, kQuitEventName);

        StartSyncWorker();
        return S_OK;
    }

    IFACEMETHODIMP GetSite(REFIID riid, void** ppvSite) override {
        if (!ppvSite) return E_POINTER;
        *ppvSite = nullptr;
        if (!m_site) return E_FAIL;
        return m_site.Get()->QueryInterface(riid, ppvSite);
    }

    IFACEMETHODIMP OnVisualTreeChange(
        ParentChildRelation /*relation*/,
        VisualElement element,
        VisualMutationType mutationType) override {
        try {
            HandleVisualTreeChange(element, mutationType);
        } catch (...) {
        }
        return S_OK;
    }

    IFACEMETHODIMP OnElementStateChanged(
        InstanceHandle /*element*/,
        VisualElementState /*elementState*/,
        LPCWSTR /*context*/) override {
        return S_OK;
    }

private:
    void HandleVisualTreeChange(const VisualElement& element, VisualMutationType mutationType) {
        if (!element.Name) return;

        bool isFill = (_wcsicmp(element.Name, L"BackgroundFill") == 0);
        bool isStroke = (_wcsicmp(element.Name, L"BackgroundStroke") == 0);
        if (!isFill && !isStroke) return;

        if (mutationType == Add) {
            {
                std::lock_guard<std::mutex> lock(m_handlesMutex);
                if (isFill) m_fillHandles.insert(element.Handle);
                if (isStroke) m_strokeHandles.insert(element.Handle);
            }
            TaskbarConfig cfg = ReadConfigFromRegistry();
            ApplyElementOpacityOnUiThread(element.Handle, isStroke, cfg);
            ApplyWin32AccentToTaskbars(cfg);
        } else if (mutationType == Remove) {
            std::lock_guard<std::mutex> lock(m_handlesMutex);
            m_fillHandles.erase(element.Handle);
            m_strokeHandles.erase(element.Handle);
        }
    }

    void ApplyElementOpacityOnUiThread(InstanceHandle handle, bool isStroke, const TaskbarConfig& cfg) {
        if (!m_xamlDiag) return;
        ComPtr<IInspectable> spInsp;
        if (FAILED(m_xamlDiag->GetIInspectableFromHandle(handle, &spInsp)) || !spInsp) {
            return;
        }

        try {
            winrt::Windows::Foundation::IInspectable insp{ nullptr };
            winrt::copy_from_abi(insp, spInsp.Get());
            if (!insp) return;

            auto uiElem = insp.try_as<winrt::Windows::UI::Xaml::UIElement>();
            if (!uiElem) {
                SafeLog(L"try_as<UIElement> returned null");
                return;
            }

            bool hideElement = false;
            if (cfg.enabled && cfg.accent != 0) {
                hideElement = isStroke ? !cfg.showLine : true;
            }
            uiElem.Opacity(hideElement ? 0.0 : 1.0);
            SafeLog(hideElement ? L"Applied Opacity=0.0" : L"Applied Opacity=1.0");
        } catch (...) {
            SafeLog(L"Exception in ApplyElementOpacityOnUiThread");
        }
    }

    void DispatchApplyAll(const TaskbarConfig& cfg) {
        ApplyWin32AccentToTaskbars(cfg);
        if (!m_xamlDiag) return;

        std::unordered_set<InstanceHandle> fills;
        std::unordered_set<InstanceHandle> strokes;
        {
            std::lock_guard<std::mutex> lock(m_handlesMutex);
            fills = m_fillHandles;
            strokes = m_strokeHandles;
        }
        if (fills.empty() && strokes.empty()) return;

        ComPtr<IInspectable> spDisp;
        if (FAILED(m_xamlDiag->GetDispatcher(&spDisp)) || !spDisp) {
            return;
        }

        try {
            winrt::Windows::Foundation::IInspectable dispInsp{ nullptr };
            winrt::copy_from_abi(dispInsp, spDisp.Get());
            auto disp = dispInsp.try_as<winrt::Windows::UI::Core::CoreDispatcher>();
            if (!disp) return;

            ComPtr<CyberTaskbarTap> selfRef(this);
            disp.RunAsync(
                winrt::Windows::UI::Core::CoreDispatcherPriority::Normal,
                [selfRef, fills = std::move(fills), strokes = std::move(strokes), cfg]() {
                    try {
                        for (InstanceHandle h : fills) {
                            selfRef->ApplyElementOpacityOnUiThread(h, false, cfg);
                        }
                        for (InstanceHandle h : strokes) {
                            selfRef->ApplyElementOpacityOnUiThread(h, true, cfg);
                        }
                    } catch (...) {
                    }
                });
        } catch (...) {
            SafeLog(L"Exception in DispatchApplyAll");
        }
    }

    void StartSyncWorker() {
        if (m_workerThread) return;
        AddRef();
        m_workerThread = CreateThread(
            nullptr,
            0,
            [](LPVOID param) -> DWORD {
                auto* self = static_cast<CyberTaskbarTap*>(param);
                self->WorkerLoop();
                self->Release();
                return 0;
            },
            this,
            0,
            nullptr);
    }

    void WorkerLoop() {
        Sleep(60);
        if (m_visualTree) {
            HRESULT hr = m_visualTree->AdviseVisualTreeChange(this);
            wchar_t msg[96]{};
            std::swprintf(msg, 96, L"AdviseVisualTreeChange hr=0x%08lX", hr);
            SafeLog(msg);
        }

        DispatchApplyAll(ReadConfigFromRegistry());

        HANDLE handles[2] = { m_quitEvent, m_syncEvent };
        while (true) {
            DWORD wait = WaitForMultipleObjects(2, handles, FALSE, 1200);
            if (wait == WAIT_OBJECT_0) {
                TaskbarConfig restoreCfg{};
                restoreCfg.enabled = false;
                restoreCfg.accent = 0;
                DispatchApplyAll(restoreCfg);
                if (m_visualTree) {
                    m_visualTree->UnadviseVisualTreeChange(this);
                }
                break;
            }
            if (wait == WAIT_OBJECT_0 + 1) {
                DispatchApplyAll(ReadConfigFromRegistry());
            } else if (wait == WAIT_TIMEOUT) {
                ApplyWin32AccentToTaskbars(ReadConfigFromRegistry());
            } else {
                break;
            }
        }
    }

    void CleanupWorker() {
        if (m_quitEvent) SetEvent(m_quitEvent);
        if (m_workerThread) {
            WaitForSingleObject(m_workerThread, 1500);
            CloseHandle(m_workerThread);
            m_workerThread = nullptr;
        }
        if (m_syncEvent) { CloseHandle(m_syncEvent); m_syncEvent = nullptr; }
        if (m_quitEvent) { CloseHandle(m_quitEvent); m_quitEvent = nullptr; }
        if (m_aliveMutex) { CloseHandle(m_aliveMutex); m_aliveMutex = nullptr; }
    }

    std::atomic<long> m_refCount{ 1 };
    ComPtr<IUnknown> m_site;
    ComPtr<IXamlDiagnostics> m_xamlDiag;
    ComPtr<IVisualTreeService> m_visualTree;
    std::mutex m_handlesMutex;
    std::unordered_set<InstanceHandle> m_fillHandles;
    std::unordered_set<InstanceHandle> m_strokeHandles;
    HANDLE m_workerThread = nullptr;
    HANDLE m_syncEvent = nullptr;
    HANDLE m_quitEvent = nullptr;
    HANDLE m_aliveMutex = nullptr;
};

class CyberTaskbarTapFactory final : public IClassFactory {
public:
    CyberTaskbarTapFactory() { g_moduleRefCount.fetch_add(1, std::memory_order_relaxed); }
    ~CyberTaskbarTapFactory() { g_moduleRefCount.fetch_sub(1, std::memory_order_relaxed); }

    IFACEMETHODIMP QueryInterface(REFIID riid, void** ppv) override {
        if (!ppv) return E_POINTER;
        *ppv = nullptr;
        if (riid == __uuidof(IUnknown) || riid == __uuidof(IClassFactory)) {
            *ppv = static_cast<IClassFactory*>(this);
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

    IFACEMETHODIMP CreateInstance(IUnknown* pUnkOuter, REFIID riid, void** ppv) override {
        if (pUnkOuter) return CLASS_E_NOAGGREGATION;
        if (!ppv) return E_POINTER;
        auto* tap = new (std::nothrow) CyberTaskbarTap();
        if (!tap) return E_OUTOFMEMORY;
        HRESULT hr = tap->QueryInterface(riid, ppv);
        tap->Release();
        return hr;
    }

    IFACEMETHODIMP LockServer(BOOL fLock) override {
        if (fLock) g_moduleRefCount.fetch_add(1, std::memory_order_relaxed);
        else g_moduleRefCount.fetch_sub(1, std::memory_order_relaxed);
        return S_OK;
    }

private:
    std::atomic<long> m_refCount{ 1 };
};

STDAPI DllGetClassObject(REFCLSID rclsid, REFIID riid, void** ppv) {
    if (!ppv) return E_POINTER;
    *ppv = nullptr;
    if (rclsid != CLSID_CyberTaskbarTap) return CLASS_E_CLASSNOTAVAILABLE;
    auto* factory = new (std::nothrow) CyberTaskbarTapFactory();
    if (!factory) return E_OUTOFMEMORY;
    HRESULT hr = factory->QueryInterface(riid, ppv);
    factory->Release();
    return hr;
}

STDAPI DllCanUnloadNow() {
    return g_moduleRefCount.load(std::memory_order_acquire) == 0 ? S_OK : S_FALSE;
}

BOOL APIENTRY DllMain(HMODULE hModule, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        g_hModule = hModule;
        DisableThreadLibraryCalls(hModule);
    }
    return TRUE;
}
