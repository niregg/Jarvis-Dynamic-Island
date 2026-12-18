$ErrorActionPreference = "Stop"

$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$VcVars = "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat"
$SdkIncUm = "D:\Windows Kits\10\Include\10.0.26100.0\um"
$SdkIncShared = "D:\Windows Kits\10\Include\10.0.26100.0\shared"
$SdkIncWinrt = "D:\Windows Kits\10\Include\10.0.26100.0\winrt"
$SdkIncCppWinrt = "D:\Windows Kits\10\Include\10.0.26100.0\cppwinrt"
$SdkIncUcrt = "D:\Windows Kits\10\Include\10.0.26100.0\ucrt"
$SdkLibUm = "D:\Windows Kits\10\Lib\10.0.26100.0\um\x64"
$SdkLibUcrt = "D:\Windows Kits\10\Lib\10.0.26100.0\ucrt\x64"

$BuildCmd = @"
call "$VcVars" >nul
set "INCLUDE=$SdkIncUm;$SdkIncShared;$SdkIncWinrt;$SdkIncCppWinrt;$SdkIncUcrt;%INCLUDE%"
set "LIB=$SdkLibUm;$SdkLibUcrt;%LIB%"
cd /d "$Dir"
cl.exe /nologo /std:c++20 /O2 /EHsc /MD /DUNICODE /D_UNICODE /LD CyberTaskbarTAP.cpp /Fe:CyberTaskbarTAP.dll /link /DEF:CyberTaskbarTAP.def ole32.lib oleaut32.lib user32.lib advapi32.lib runtimeobject.lib
if errorlevel 1 exit /b 1
cl.exe /nologo /std:c++20 /O2 /EHsc /MD /DUNICODE /D_UNICODE CyberTaskbarInject.cpp /Fe:CyberTaskbarInject.exe /link ole32.lib user32.lib
if errorlevel 1 exit /b 1
"@

$DllPath = Join-Path $Dir "CyberTaskbarTAP.dll"
$OldDllPath = Join-Path $Dir "CyberTaskbarTAP.dll.old"
Remove-Item $OldDllPath -Force -ErrorAction SilentlyContinue
if (Test-Path $DllPath) {
    try {
        Remove-Item $DllPath -Force -ErrorAction Stop
    } catch {
        Move-Item $DllPath $OldDllPath -Force
    }
}

$BatPath = Join-Path $Dir "_build_tmp.cmd"
Set-Content -Path $BatPath -Value $BuildCmd -Encoding ASCII
try {
    cmd.exe /c "`"$BatPath`""
    if ($LASTEXITCODE -ne 0) {
        throw "MSVC build failed with exit code $LASTEXITCODE"
    }
} finally {
    Remove-Item $BatPath -Force -ErrorAction SilentlyContinue
}

# Grant Read & Execute to ALL APPLICATION PACKAGES so explorer/XAML host can load the TAP DLL cleanly
icacls (Join-Path $Dir "CyberTaskbarTAP.dll") /grant "*S-1-15-2-1:(RX)" | Out-Null
Write-Output "Build OK: CyberTaskbarTAP.dll + CyberTaskbarInject.exe"
