@echo off
rem Chay cac buoc da toi gio trong ngay. Khong dang len TikTok.
setlocal
cd /d "%~dp0.."
if not exist "%CD%\.venv\Scripts\python.exe" (
  echo Khong tim thay .venv. Xem README.md.
  exit /b 1
)
set PYTHONUTF8=1
"%CD%\.venv\Scripts\python.exe" -m tiktok_affiliate run-daily
exit /b %ERRORLEVEL%
