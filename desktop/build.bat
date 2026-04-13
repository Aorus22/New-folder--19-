@echo off
echo ============================================
echo Building Desktop App to EXE
echo ============================================
echo.

echo [1/3] Building frontend...
cd ..\frontend
call npm run build
if errorlevel 1 (
    echo ERROR: Frontend build failed!
    pause
    exit /b 1
)
echo Frontend build successful!
echo.

echo [2/3] Installing PyInstaller...
cd ..\desktop
uv pip install pyinstaller
if errorlevel 1 (
    echo ERROR: Failed to install PyInstaller!
    pause
    exit /b 1
)
echo PyInstaller installed!
echo.

echo [3/3] Building EXE...
cd "%~dp0"
set FRONTEND_PATH=%~dp0..\frontend\dist
uv run pyinstaller --onefile --noconsole --name="desktop-app" --clean --add-data "%FRONTEND_PATH%;frontend/dist" main.py
if errorlevel 1 (
    echo ERROR: EXE build failed!
    pause
    exit /b 1
)
echo.

echo ============================================
echo Build Complete!
echo ============================================
echo Output: desktop\dist\desktop-app.exe
echo ============================================
pause
