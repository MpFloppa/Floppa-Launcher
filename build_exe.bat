@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title FloppaLauncher EXE Builder + Code Signer

echo ==========================================
echo   FloppaLauncher EXE Builder
echo ==========================================
echo.

if not exist "FloppaLauncher.py" (
    echo [ERROR] FloppaLauncher.py not found in this folder!
    pause
    exit /b 1
)

set "PY_CMD="
python --version >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"
if "%PY_CMD%"=="" (
    py --version >nul 2>&1
    if not errorlevel 1 set "PY_CMD=py"
)
if "%PY_CMD%"=="" (
    echo [ERROR] Python is not installed or not in PATH!
    pause
    exit /b 1
)

echo [1/4] Checking PyInstaller...
%PY_CMD% -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    %PY_CMD% -m pip install pyinstaller
)

set "DATA_ARGS=--collect-all customtkinter --collect-all minecraft_launcher_lib"
if exist "backround.jpg" (
    set "DATA_ARGS=!DATA_ARGS! --add-data backround.jpg;."
) else (
    echo [WARN] backround.jpg not found, building without background image.
)

set "ICON_ARG="
if exist "icon.ico" (
    set "DATA_ARGS=!DATA_ARGS! --add-data icon.ico;."
    set "ICON_ARG=--icon icon.ico"
) else (
    echo [WARN] icon.ico not found, building without icon.
)

echo.
echo [2/4] Building FloppaLauncher.exe (please wait 1-2 minutes)...
%PY_CMD% -m PyInstaller --noconfirm --onefile --windowed --name "FloppaLauncher" !ICON_ARG! !DATA_ARGS! "FloppaLauncher.py"
if errorlevel 1 (
    echo.
    echo [ERROR] PyInstaller failed!
    pause
    exit /b 1
)

echo.
echo [3/4] Moving EXE and cleaning temp files...
if exist "dist\FloppaLauncher.exe" (
    move /y "dist\FloppaLauncher.exe" "FloppaLauncher.exe" >nul
)
rmdir /s /q "build" 2>nul
rmdir /s /q "dist" 2>nul
del /q "FloppaLauncher.spec" 2>nul

echo.
echo [4/4] Applying Self-Signed Digital Signature (Authenticode)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$cert = Get-ChildItem Cert:\CurrentUser\My -CodeSigningCert | Where-Object { $_.Subject -eq 'CN=FloppaStudio' } | Select-Object -First 1; if (-not $cert) { $cert = New-SelfSignedCertificate -Type CodeSigningCert -Subject 'CN=FloppaStudio' -CertStoreLocation 'Cert:\CurrentUser\My' }; Set-AuthenticodeSignature -FilePath 'FloppaLauncher.exe' -Certificate $cert | Out-Null"

echo.
echo ==========================================
echo   DONE! FloppaLauncher.exe is ready!
echo ==========================================
pause
