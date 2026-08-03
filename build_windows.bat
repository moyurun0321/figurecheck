@echo off
setlocal
cd /d "%~dp0"

powershell -NoProfile -ExecutionPolicy Bypass -File scripts\build_windows.ps1 %*
if errorlevel 1 (
  echo.
  echo FigureCheck release build failed.
  pause
  exit /b 1
)

echo.
echo FigureCheck release build completed.
pause
