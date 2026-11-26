@echo off
setlocal enabledelayedexpansion
title AETHER-X Android Emulator - Build & Installer Pipeline

echo ============================================================
echo   AETHER-X ANDROID EMULATOR - COMPILACION AUTOMATICA v1.0
echo ============================================================
echo.

echo [1/4] Instalando dependencias de Python y PyInstaller...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo [ERROR] Fallo la instalacion de dependencias.
    pause
    exit /b 1
)

echo.
echo [2/4] Preparando carpetas, LICENSE.txt e icono assets\aetherx.ico...
python setup_project.py
if errorlevel 1 (
    echo [ERROR] Fallo setup_project.py.
    pause
    exit /b 1
)

echo.
echo [3/4] Compilando ejecutable con PyInstaller (dist\AETHER-X.exe)...
python -m PyInstaller --noconfirm --clean --noconsole --onefile ^
    --icon=assets\aetherx.ico ^
    --name AETHER-X ^
    --add-data "LICENSE.txt;." ^
    --add-data "assets;assets" ^
    --hidden-import=PySide6.QtSvg ^
    --hidden-import=psutil ^
    --hidden-import=PIL ^
    main.py

if errorlevel 1 (
    echo [ERROR] Fallo PyInstaller.
    pause
    exit /b 1
)

echo.
echo [4/4] Compilando instalador con Inno Setup (release\Setup_AetherX_v1.0.exe)...
set "ISCC_PATH="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC_PATH=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC_PATH=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if "%ISCC_PATH%"=="" (
    for %%i in (ISCC.exe) do set "ISCC_PATH=%%~$PATH:i"
)

if "%ISCC_PATH%"=="" (
    echo [AVISO] No se encontro Inno Setup 6. Ejecutable disponible en dist\AETHER-X.exe
    pause
    exit /b 0
)

"%ISCC_PATH%" "installer\AetherX_Setup.iss"
if errorlevel 1 (
    echo [ERROR] Fallo Inno Setup Compiler.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   COMPILACION COMPLETADA CON EXITO
echo   Ejecutable : dist\AETHER-X.exe
echo   Instalador : release\Setup_AetherX_v1.0.exe
echo ============================================================
pause
