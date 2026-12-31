$root = 'C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack'
Set-Location $root
$py = Join-Path $root 'akasha-bridge\.venv\Scripts\python.exe'
& $py -X utf8 'scripts/voice_send.py' --engine svc --target '文件传输助手' --text '语音链路自检 零点半' *> (Join-Path $root 'logs\_voice_probe.out')
