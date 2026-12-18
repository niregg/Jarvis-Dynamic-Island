$ErrorActionPreference = 'Stop'
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$vcvars = 'C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat'
if (-not (Test-Path $vcvars)) {
    throw "vcvars64.bat not found at $vcvars"
}

$exeOut = Join-Path $dir 'CyberWallpaper.exe'
$cmd = "call `"$vcvars`" >nul && cl.exe /nologo /std:c++20 /O2 /EHsc /DUNICODE /D_UNICODE /MD `"$dir\CyberWallpaper.cpp`" /Fe:`"$exeOut`" /link /SUBSYSTEM:WINDOWS"
cmd /c $cmd
if ($LASTEXITCODE -ne 0) {
    throw "Build failed with exit code $LASTEXITCODE"
}
Write-Output "Build OK: $exeOut"
