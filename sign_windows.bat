@echo off
setlocal
cd /d "%~dp0"

if "%~1"=="" (
  powershell -ExecutionPolicy Bypass -File scripts\sign_windows.ps1
) else (
  powershell -ExecutionPolicy Bypass -File scripts\sign_windows.ps1 -PfxPath "%~1"
)

pause
