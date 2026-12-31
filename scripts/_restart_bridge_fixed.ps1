# 2026-11-17：重启 akasha-bridge（入口是 akasha-bridge\main.py），顺带清掉 8766 上的所有残留监听。
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$killed = @()
for ($i = 0; $i -lt 3; $i++) {
    $owners = @(Get-NetTCPConnection -LocalPort 8766 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique)
    if (-not $owners) { break }
    foreach ($procId in $owners) {
        if ($procId -eq 0) { continue }
        try { Stop-Process -Id $procId -Force -ErrorAction Stop; $killed += $procId } catch { }
    }
    Start-Sleep -Seconds 2
}
Write-Output ("killed: " + ($killed -join ','))

$bridgeDir = Join-Path $root 'akasha-bridge'
$py = Join-Path $bridgeDir '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) { $py = (Get-Command python).Source }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$out = Join-Path $root "logs\bridge-$stamp.log"
$err = Join-Path $root "logs\bridge-$stamp.err.log"
$env:PYTHONIOENCODING = 'utf-8'
$proc = Start-Process -FilePath $py -ArgumentList '-X', 'utf8', 'main.py' -WorkingDirectory $bridgeDir `
    -RedirectStandardOutput $out -RedirectStandardError $err -WindowStyle Hidden -PassThru
Write-Output "bridge pid=$($proc.Id) log=$out"

for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    $owner = @(Get-NetTCPConnection -LocalPort 8766 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique)
    if ($owner) { Write-Output ("8766 listening pid=" + ($owner -join ',')); exit 0 }
}
Write-Output "8766 没起来，看 $err"
exit 1
