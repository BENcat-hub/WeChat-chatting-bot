# 2026-11-18: 以 High 完整性重启 rvc 后端（3333），继承当前 shell 的 token
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root 'rvc-backend\.venv\Scripts\python.exe'
$srv = Join-Path $root 'rvc-backend\server.py'
$models = Join-Path $root 'rvc-backend\models'
$log = Join-Path $root 'logs\cover-backend.log'

$conn = Get-NetTCPConnection -LocalPort 3333 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($conn) {
  $oldPid = $conn.OwningProcess
  Write-Output "stop old pid=$oldPid"
  Stop-Process -Id $oldPid -Force -ErrorAction SilentlyContinue
  Start-Sleep -Seconds 3
}

$p = Start-Process -FilePath $py `
  -ArgumentList '-X','utf8', $srv, '--port','3333','--models', $models `
  -WorkingDirectory (Join-Path $root 'rvc-backend') `
  -RedirectStandardOutput $log -RedirectStandardError (Join-Path $root 'logs\cover-backend.err.log') `
  -PassThru -WindowStyle Hidden
Write-Output "started pid=$($p.Id)"

for ($i = 0; $i -lt 90; $i++) {
  Start-Sleep -Seconds 2
  $c = Get-NetTCPConnection -LocalPort 3333 -State Listen -ErrorAction SilentlyContinue
  if ($c) { Write-Output "listening after $($i*2)s"; break }
}
