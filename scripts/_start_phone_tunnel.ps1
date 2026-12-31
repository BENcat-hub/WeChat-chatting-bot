# 起 cloudflared quick tunnel，把 AstrBot WebUI 暴露成 https://<随机>.trycloudflare.com
# 手机「大肥鱼」App 只认 https + 受信任证书，局域网自签会被 onReceivedSslError 拦下，所以走隧道。
# 用法: powershell -File scripts\_start_phone_tunnel.ps1 [-Target http://127.0.0.1:6185]
param(
    [string]$Target = "http://127.0.0.1:6185",
    [string]$Exe = "C:\Program Files (x86)\cloudflared\cloudflared.exe"
)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$logDir = Join-Path $root "logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir "cloudflared.log"

if (-not (Test-Path $Exe)) { throw "找不到 cloudflared: $Exe" }

# 1) 先清掉旧的 cloudflared 进程，避免两条隧道抢同一个 quick tunnel 配额
Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe'" -ErrorAction SilentlyContinue | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    Write-Output "已停止旧 cloudflared PID $($_.ProcessId)"
}
Start-Sleep -Milliseconds 600

# 2) 起新的
Remove-Item $log, "$log.out" -ErrorAction SilentlyContinue
$proc = Start-Process -FilePath $Exe `
    -ArgumentList 'tunnel', '--url', $Target, '--no-autoupdate' `
    -RedirectStandardError $log -RedirectStandardOutput "$log.out" `
    -PassThru -WindowStyle Hidden
Write-Output "cloudflared PID $($proc.Id) -> $Target"

# 3) 轮询日志抓分配到的域名
$url = $null
for ($i = 0; $i -lt 50; $i++) {
    Start-Sleep -Milliseconds 800
    if (Test-Path $log) {
        $m = Select-String -Path $log -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' -AllMatches -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($m) { $url = $m.Matches[0].Value; break }
    }
    if ($proc.HasExited) { break }
}

# 4) 写状态文件，便于别的脚本/看门狗读
$state = [ordered]@{
    url     = $url
    pid     = $proc.Id
    target  = $Target
    started = (Get-Date).ToString("yyyy-MM-ddTHH:mm:sszzz")
}
$statePath = Join-Path $root "data\phone_tunnel.json"
New-Item -ItemType Directory -Force -Path (Split-Path $statePath) | Out-Null
$state | ConvertTo-Json | Set-Content -Path $statePath -Encoding utf8

if ($url) {
    Write-Output "==============================================="
    Write-Output " 手机 App 填这个: $url"
    Write-Output "==============================================="
} else {
    Write-Output "!! 没抓到 trycloudflare 域名，看日志: $log"
    if (Test-Path $log) { Get-Content $log | Select-Object -Last 15 }
}
