@echo off
REM Script to build Svelte applications for ValTarobot in Windows environments
REM This script builds both the mini-app and admin-panel Svelte applications

echo [%date% %time%] Starting Svelte applications build process

REM Build mini-app
call :build_svelte_app "mini-app" "Telegram Mini App"
set mini_app_result=%errorlevel%

REM Build admin-panel
call :build_svelte_app "admin-panel" "Admin Panel"
set admin_panel_result=%errorlevel%

REM Check results
if %mini_app_result% EQU 0 (
    if %admin_panel_result% EQU 0 (
        echo [%date% %time%] All Svelte applications built successfully
        exit /b 0
    )
)
echo [%date% %time%] Error: Some applications failed to build
exit /b 1

:build_svelte_app
REM Function to build a Svelte application
REM %1 = app directory, %2 = app name
setlocal
set app_dir=%~1
set app_name=%~2

echo [%date% %time%] Building %app_name%...

REM Check if directory exists
if not exist "%app_dir%" (
    echo [%date% %time%] Error: Directory %app_dir% not found
    exit /b 1
)

REM Check if package.json exists
if not exist "%app_dir%\package.json" (
    echo [%date% %time%] Error: package.json not found in %app_dir%
    exit /b 1
)

REM Navigate to app directory
pushd "%app_dir%"

REM Install dependencies if node_modules doesn't exist
if not exist "node_modules" (
    echo [%date% %time%] Installing dependencies for %app_name%...
    call npm install
    if %errorlevel% NEQ 0 (
        echo [%date% %time%] Error: Failed to install dependencies for %app_name%
        popd
        exit /b 1
    )
    echo [%date% %time%] Dependencies installed successfully for %app_name%
)

REM Remove dist directory if it exists
if exist "dist" (
    echo [%date% %time%] Removing existing dist directory for %app_name%...
    rmdir /s /q dist
)

REM Build the application
echo [%date% %time%] Running build command for %app_name%...
call npm run build
if %errorlevel% NEQ 0 (
    echo [%date% %time%] Error: Failed to build %app_name%
    popd
    exit /b 1
)

REM Check if dist directory was created
if not exist "dist" (
    echo [%date% %time%] Error: dist directory not created after building %app_name%
    popd
    exit /b 1
)

echo [%date% %time%] %app_name% built successfully

REM Return to original directory
popd
exit /b 0