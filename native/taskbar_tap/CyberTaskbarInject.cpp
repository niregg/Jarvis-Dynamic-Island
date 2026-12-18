#define NOMINMAX
#include <windows.h>
#include <xamlOM.h>
#include <cstdio>
#include <string>

// {7D4E3B91-8A2C-4F1E-9C3A-5E7B2D1F4A89}
static const CLSID CLSID_CyberTaskbarTap = {
    0x7d4e3b91, 0x8a2c, 0x4f1e, { 0x9c, 0x3a, 0x5e, 0x7b, 0x2d, 0x1f, 0x4a, 0x89 }
};

using PfnInitializeXamlDiagnosticsEx = HRESULT(WINAPI*)(
    LPCWSTR endPointName,
    DWORD pid,
    LPCWSTR wszDllXamlDiagnostics,
    LPCWSTR wszTAPDllName,
    CLSID tapClsid,
    LPCWSTR wszInitializationData);

int wmain(int argc, wchar_t* argv[]) {
    CoInitializeEx(nullptr, COINIT_MULTITHREADED);

    HWND trayHwnd = FindWindowW(L"Shell_TrayWnd", nullptr);
    if (!trayHwnd) {
        std::printf("{\"ok\":false,\"error\":\"Shell_TrayWnd not found\"}\n");
        CoUninitialize();
        return 1;
    }

    DWORD explorerPid = 0;
    GetWindowThreadProcessId(trayHwnd, &explorerPid);
    if (!explorerPid) {
        std::printf("{\"ok\":false,\"error\":\"Explorer PID not found\"}\n");
        CoUninitialize();
        return 1;
    }

    wchar_t exeDir[MAX_PATH]{};
    GetModuleFileNameW(nullptr, exeDir, MAX_PATH);
    std::wstring dir(exeDir);
    size_t slash = dir.find_last_of(L"\\/");
    if (slash != std::wstring::npos) dir = dir.substr(0, slash + 1);
    std::wstring dllPath = (argc > 1) ? std::wstring(argv[1]) : (dir + L"CyberTaskbarTAP.dll");

    HMODULE hXaml = LoadLibraryW(L"C:\\Windows\\System32\\Windows.UI.Xaml.dll");
    if (!hXaml) {
        std::printf("{\"ok\":false,\"error\":\"LoadLibrary Windows.UI.Xaml.dll failed\"}\n");
        CoUninitialize();
        return 1;
    }

    auto initDiag = reinterpret_cast<PfnInitializeXamlDiagnosticsEx>(
        GetProcAddress(hXaml, "InitializeXamlDiagnosticsEx"));
    if (!initDiag) {
        std::printf("{\"ok\":false,\"error\":\"InitializeXamlDiagnosticsEx export missing\"}\n");
        FreeLibrary(hXaml);
        CoUninitialize();
        return 1;
    }

    HRESULT hr = E_FAIL;
    const wchar_t* endpoints[] = { L"VisualDiagConnection1", L"VisualDiagConnection2", L"VisualDiagConnection3" };
    for (const wchar_t* ep : endpoints) {
        hr = initDiag(
            ep,
            explorerPid,
            L"Windows.UI.Xaml.dll",
            dllPath.c_str(),
            CLSID_CyberTaskbarTap,
            L"");
        if (SUCCEEDED(hr)) {
            std::printf("{\"ok\":true,\"pid\":%lu,\"hr\":0}\n", explorerPid);
            FreeLibrary(hXaml);
            CoUninitialize();
            return 0;
        }
    }

    std::printf("{\"ok\":false,\"pid\":%lu,\"hr\":\"0x%08lX\"}\n", explorerPid, static_cast<unsigned long>(hr));
    FreeLibrary(hXaml);
    CoUninitialize();
    return 1;
}
