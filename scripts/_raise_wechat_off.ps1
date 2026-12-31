$root = 'C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack'
Start-Process -FilePath (Join-Path $root 'akasha-bridge\.venv\Scripts\python.exe') -ArgumentList '-X','utf8','scripts/_wx_topmost.py','--off' -WorkingDirectory $root -Verb RunAs -WindowStyle Hidden
