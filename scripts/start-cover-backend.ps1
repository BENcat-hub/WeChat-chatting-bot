# 启动 AI点歌（matsuko_cover）本地后端：Gradio 中间层 + so-vits-svc + Demucs
# 用法：pwsh -File scripts\start-cover-backend.ps1 [-Port 3333]
param(
    [int]$Port = 3333,
    [switch]$Foreground,
    # 2026-11-12：改了 server.py 后必须重载才生效，但探活健康就会跳过启动。
    # -Force = 强制停掉旧实例再起（提权实例才杀得掉提权后端，脚本会自动提权）。
    [switch]$Force,
    # 2026-11-06：桌面「翻唱A-B试听」只有 High 完整性进程写得进去（Medium 被沙箱拒），
    # 所以成品输出改由提权实例完成；-Elevated 表示「我已经是提权实例」。
    [switch]$Elevated
)

$ErrorActionPreference = 'Stop'

function Test-High {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    (New-Object Security.Principal.WindowsPrincipal($id)).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not $Elevated -and -not $Foreground -and -not (Test-High)) {
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden',
        '-File', $PSCommandPath, '-Port', $Port, '-Elevated')
    if ($Force) { $argList += '-Force' }
    Start-Process powershell -ArgumentList $argList -Verb RunAs | Out-Null
    Write-Output "  → cover backend 需要 High 完整性才能写桌面成品，已交给提权进程处理"
    exit 0
}
$repo = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $repo 'rvc-backend'
$python = Join-Path $backend '.venv\Scripts\python.exe'
$logDir = Join-Path $repo 'logs'
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Force -Path $logDir | Out-Null }
$log = Join-Path $logDir 'cover-backend.log'

if (-not (Test-Path $python)) { throw "找不到后端 venv: $python" }

$existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($existing) {
    # 2026-10-22：只判「端口在听」不够。点歌后端曾经在 23:40 启动后悄悄卡死，
    # 端口仍被占着但 Gradio 不再响应，于是 start-all 打印「已在监听」跳过，
    # 结果 /svc 报 `[WinError 10061] 由于目标计算机积极拒绝`。
    # 所以这里做一次真实 HTTP 探活：健康就跳过，不健康就把占位进程清掉重起。
    $healthy = $false
    try {
        $probe = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/" -TimeoutSec 4 -UseBasicParsing
        if ($probe.StatusCode -ge 200 -and $probe.StatusCode -lt 500) { $healthy = $true }
    } catch { $healthy = $false }
    if ($healthy -and -not $Force) {
        Write-Output "端口 $Port 已被 pid $($existing.OwningProcess) 占用且探活正常，跳过启动"
        exit 0
    }
    if ($healthy -and $Force) {
        Write-Output "端口 $Port 探活正常，但 -Force 要求重载代码：先停 pid $($existing.OwningProcess)"
    } else {
        Write-Output "端口 $Port 被 pid $($existing.OwningProcess) 占用但探活失败（卡死？），先清理再重启"
    }
    foreach ($owner in ($existing | Select-Object -ExpandProperty OwningProcess -Unique)) {
        try { Stop-Process -Id $owner -Force -ErrorAction Stop; Write-Output "  已停止 pid $owner" }
        catch { Write-Output "  停止 pid $owner 失败: $($_.Exception.Message)" }
    }
    for ($i = 0; $i -lt 10; $i++) {
        Start-Sleep -Milliseconds 500
        if (-not (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)) { break }
    }
}

$env:BACKEND_MODELS = Join-Path $backend 'models'
$args = @(
    (Join-Path $backend 'server.py'),
    '--port', $Port,
    '--models', $env:BACKEND_MODELS
)

if ($Foreground) {
    & $python -X utf8 @args
    exit $LASTEXITCODE
}

# 重定向时 python 默认块缓冲，看不到实时进度
$env:PYTHONUNBUFFERED = '1'
# 2026-11-06：`Start-Process -WindowStyle Hidden` 对 console 程序只是「把窗口藏起来」，
# 有些场合（提权/父进程是服务）窗口仍会闪出来。改用 ProcessStartInfo + CreateNoWindow，
# 让 python 进程从一开始就没有控制台（CREATE_NO_WINDOW），用户就看不到那个黑框了。
$logErr = $log -replace '\.log$', '.err.log'
$cmdLine = '/c ""{0}" -X utf8 {1} --port {2} --models "{3}" >> "{4}" 2>&1"' -f `
    $python, (Join-Path $backend 'server.py'), $Port, $env:BACKEND_MODELS, $log
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $env:ComSpec
$psi.Arguments = $cmdLine
$psi.WorkingDirectory = $backend
$psi.UseShellExecute = $false
$psi.CreateNoWindow = $true
$psi.WindowStyle = [System.Diagnostics.ProcessWindowStyle]::Hidden
$proc = [System.Diagnostics.Process]::Start($psi)
Write-Output "cover backend 已启动 pid=$($proc.Id) 端口=$Port 日志=$log（无控制台窗口）"
for ($i = 0; $i -lt 60; $i++) {
    Start-Sleep -Seconds 1
    $listen = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($listen) { Write-Output "端口 $Port 已就绪"; exit 0 }
}
Write-Output "60 秒内未监听 $Port，请查看 $log / $logErr"
exit 1
