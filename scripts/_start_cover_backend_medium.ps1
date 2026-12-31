# 以「中完整性」身份重启点歌后端（不弹 UAC）。
# 2026-11-16：桌面输出目录带 High 完整性标签 → 中等进程写不了；
# server.py 已加可写探针并回落到 rvc-backend\outputs，所以不再需要提权实例。
# 用法：pwsh -NoProfile -File scripts\_start_cover_backend_medium.ps1 [-Port 3333]
param([int]$Port = 3333)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $repo 'rvc-backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
$server = Join-Path $backend 'server.py'
$models = Join-Path $backend 'models'
$logDir = Join-Path $repo 'logs'
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Force -Path $logDir | Out-Null }
$log = Join-Path $logDir 'cover-backend.log'
$err = Join-Path $logDir 'cover-backend.err.log'

if (-not (Test-Path $python)) { throw "找不到后端 venv: $python" }

# 1) 停掉旧实例（按端口属主，必要时连同父进程）
$conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
foreach ($c in $conn) {
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$($c.OwningProcess)" -ErrorAction SilentlyContinue
    if ($proc) {
        Write-Output "  → 停止旧实例 pid=$($proc.ProcessId) $($proc.Name)"
        Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
        if ($proc.ParentProcessId) {
            $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.ParentProcessId)" -ErrorAction SilentlyContinue
            if ($parent -and $parent.Name -like 'python*') {
                Stop-Process -Id $parent.ProcessId -Force -ErrorAction SilentlyContinue
            }
        }
    }
}
Start-Sleep -Seconds 2

# 2) 起新实例（不提权）
$args = @('-X', 'utf8', $server, '--port', "$Port", '--models', $models)
$p = Start-Process -FilePath $python -ArgumentList $args -WorkingDirectory $backend `
    -WindowStyle Hidden -RedirectStandardOutput $log -RedirectStandardError $err -PassThru
Write-Output "  → 新实例 pid=$($p.Id)，日志 $log"

# 3) 等端口
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Seconds 2
    if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {
        Write-Output "  → 端口 $Port 已监听（等了 $($i * 2 + 2) 秒）"
        exit 0
    }
}
Write-Output "  ✖ 端口 $Port 30 秒内没起来，看 $err"
exit 1
