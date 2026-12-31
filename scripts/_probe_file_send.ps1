param([switch]$Elevated)
$ErrorActionPreference = "Continue"
$root = "C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack"
$log = Join-Path $root "logs\probe_file_send.out.txt"
if (-not $Elevated) {
    Start-Process powershell -ArgumentList @("-NoProfile","-ExecutionPolicy","Bypass","-File",$PSCommandPath,"-Elevated") -Verb RunAs -WindowStyle Hidden | Out-Null
    "handoff" | Out-File -FilePath $log -Encoding utf8
    exit 0
}
Set-Location $root
"elevated start $(Get-Date -Format o)" | Out-File -FilePath $log -Encoding utf8
$py = Join-Path $root "akasha-bridge\.venv\Scripts\python.exe"
$spec = Join-Path $root "scripts\_probe_file_send.json"
& $py -X utf8 (Join-Path $root "scripts\wxui.py") send-file --spec $spec *>> $log
"exit=$LASTEXITCODE $(Get-Date -Format o)" | Out-File -FilePath $log -Append -Encoding utf8
