@echo off
rem 微信被别的窗口（Edge/DSH 等）盖住时，wxui 的覆盖守卫会拒绝盲点：文字与语音都会失败。
rem 本脚本用提权把微信临时钉到最上层（跨进程改 z-order 需要 High，中完整性会被 UIPI 拦）。
powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath '%~dp0..\akasha-bridge\.venv\Scripts\python.exe' -ArgumentList '-X','utf8','scripts/_wx_topmost.py' -WorkingDirectory '%~dp0..' -Verb RunAs -WindowStyle Hidden"
timeout /t 6 >nul
type "%~dp0..\logs\_wx_topmost.out"
