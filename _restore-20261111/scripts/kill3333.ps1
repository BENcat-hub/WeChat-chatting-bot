$ErrorActionPreference='Continue'
$log='C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\logs\kill3333.log'
"start $(Get-Date -Format o)" | Out-File $log -Encoding utf8
$c = Get-NetTCPConnection -LocalPort 3333 -State Listen -ErrorAction SilentlyContinue
if ($c) {
  $targetPid = ($c | Select-Object -First 1).OwningProcess
  "killing $targetPid" | Out-File $log -Append -Encoding utf8
  $pr = Get-CimInstance Win32_Process -Filter "ProcessId=$targetPid"
  if ($pr) {
    "cmd=$($pr.CommandLine)" | Out-File $log -Append -Encoding utf8
    Stop-Process -Id $targetPid -Force -ErrorAction SilentlyContinue
    if ($pr.ParentProcessId) { Stop-Process -Id $pr.ParentProcessId -Force -ErrorAction SilentlyContinue }
  } else { "process object not found" | Out-File $log -Append -Encoding utf8 }
  Start-Sleep -Seconds 3
} else { "no listener" | Out-File $log -Append -Encoding utf8 }
$still = Get-NetTCPConnection -LocalPort 3333 -State Listen -ErrorAction SilentlyContinue
"after: $([bool]$still)" | Out-File $log -Append -Encoding utf8
