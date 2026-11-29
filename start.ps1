$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$FrontendDir = Join-Path $ScriptDir "frontend"
$ElectronExe = Join-Path $FrontendDir "node_modules\electron\dist\electron.exe"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   CYBER ISLAND - LIVING DYNAMIC ISLAND " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

if (-not (Test-Path $ElectronExe)) {
    Write-Host "Mengunduh runtime Electron..." -ForegroundColor Yellow
    node (Join-Path $FrontendDir "node_modules\electron\install.js")
}

Write-Host "Menyalakan Cyber Island (Backend otomatis berjalan di background)..." -ForegroundColor Green
Start-Process -FilePath $ElectronExe -ArgumentList "`"$FrontendDir`"" -WorkingDirectory $FrontendDir

Write-Host "`nCyber Island aktif di atas tengah layar!" -ForegroundColor Cyan
Write-Host "  • Alt+Space       : Buka Jarvis AI" -ForegroundColor White
Write-Host "  • Alt+Shift+Space : Buka Voice Mode (Mic)" -ForegroundColor White
Write-Host "  • System Tray     : Klik ikon di pojok kanan bawah untuk Show/Hide, Auto-start, atau Quit." -ForegroundColor Gray
