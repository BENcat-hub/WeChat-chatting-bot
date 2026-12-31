# 2026-11-17：本脚本以中完整性启动 bridge，微信是 High，UIPI 会挡掉鼠标/键盘投递，
# 结果是「消息发不出去、回读也失败」。统一改走提权启动器。
& (Join-Path $PSScriptRoot "_start_bridge_elevated.ps1") -Restart
exit $LASTEXITCODE
# 2026-11-17：彻底清掉所有 akasha-bridge 实例，只留一个（否则旧实例还握着 WS，代码补丁不生效）。
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot

Write-Output '--- 现存 bridge 相关进程 ---'
$targets = @()
foreach ($p in (Get-Process python* -ErrorAction SilentlyContinue)) {
    $path = ''
    try { $path = $p.Path } catch { $path = '' }
    if ($path -like '*akasha-bridge*') {
        $targets += [pscustomobject]@{ Id = $p.Id; Path = $path }
    }
}
$owners = @(Get-NetTCPConnection -LocalPort 8766 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique)
foreach ($o in $owners) { if ($o -and $o -ne 0) { $targets += [pscustomobject]@{ Id = $o; Path = 'port8766' } } }
$targets = $targets | Sort-Object Id -Unique
$targets | Format-Table -AutoSize | Out-String | Write-Output

foreach ($t in $targets) {
    try { Stop-Process -Id $t.Id -Force -ErrorAction Stop; Write-Output "killed $($t.Id)" }
    catch { Write-Output "failed $($t.Id): $($_.Exception.Message)" }
}
Start-Sleep -Seconds 3

$left = @(Get-NetTCPConnection -LocalPort 8766 -State Listen -ErrorAction SilentlyContinue)
Write-Output ("8766 still listening: " + $left.Count)

$bridgeDir = Join-Path $root 'akasha-bridge'
$py = Join-Path $bridgeDir '.venv\Scripts\python.exe'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$log = Join-Path $root "logs\bridge-$stamp.log"
$err = Join-Path $root "logs\bridge-$stamp.err.log"
$env:PYTHONIOENCODING = 'utf-8'
$proc = Start-Process -FilePath $py -ArgumentList '-X','utf8','main.py' -WorkingDirectory $bridgeDir `
    -RedirectStandardOutput $log -RedirectStandardError $err -WindowStyle Hidden -PassThru
Write-Output "new bridge pid=$($proc.Id)"
Write-Output "log=$log"

for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Seconds 1
    if (Get-NetTCPConnection -LocalPort 8766 -State Listen -ErrorAction SilentlyContinue) {
        Write-Output '8766 up'
        break
    }
}
Start-Sleep -Seconds 4
if (Test-Path $log) { Get-Content $log -Tail 6 | Write-Output }
