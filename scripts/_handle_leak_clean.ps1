# 句柄泄漏清理器：WpnUserService（注册表键句柄慢性累积）+ taskhostw（appcompat 清单同步的僵尸线程句柄）
# 用法：
#   powershell -NoProfile -ExecutionPolicy Bypass -File _handle_leak_clean.ps1            # 只体检
#   powershell -NoProfile -ExecutionPolicy Bypass -File _handle_leak_clean.ps1 -Fix       # 体检并清理
#   ... -WpnThreshold 3000 -TaskhostThreshold 3000                                        # 自定义阈值
param(
  [switch]$Fix,
  [int]$WpnThreshold = 3000,
  [int]$TaskhostThreshold = 3000
)
$ErrorActionPreference = 'Continue'

function Get-TotalHandles { (Get-Process | Measure-Object Handles -Sum).Sum }

$h0 = Get-TotalHandles
Write-Output "=== 全局句柄: $h0 ==="

# ---------- 1. WpnUserService ----------
$wpnSvc = Get-CimInstance Win32_Service -Filter "Name LIKE 'WpnUserService%'" -ErrorAction SilentlyContinue
$wpnHit = @()
foreach ($s in $wpnSvc) {
  $p = Get-Process -Id $s.ProcessId -ErrorAction SilentlyContinue
  if (-not $p) { continue }
  $flag = if ($p.Handles -gt $WpnThreshold) { 'LEAK' } else { 'ok' }
  Write-Output ("[Wpn] {0} pid={1} handles={2} threads={3} -> {4}" -f $s.Name, $p.Id, $p.Handles, $p.Threads.Count, $flag)
  if ($p.Handles -gt $WpnThreshold) { $wpnHit += $s.Name }
}

# ---------- 2. taskhostw ----------
$thAll = Get-Process -Name taskhostw -ErrorAction SilentlyContinue
$thHit = @()
$thBase = ($thAll | Measure-Object Handles -Minimum).Minimum
if (-not $thBase) { $thBase = 0 }
foreach ($p in $thAll) {
  $flag = if ($p.Handles -gt $TaskhostThreshold) { 'LEAK' } else { 'ok' }
  Write-Output ("[thw] pid={0} handles={1} threads={2} -> {3}" -f $p.Id, $p.Handles, $p.Threads.Count, $flag)
  if ($p.Handles -gt $TaskhostThreshold) { $thHit += $p.Id }
}
Write-Output "[thw] 正常基线参考值（本机最小实例）: $thBase"

# ---------- 3. 处理 ----------
if (-not $Fix) {
  Write-Output "`n(只体检模式。加 -Fix 执行清理。)"
  exit 0
}
if ($wpnHit.Count -eq 0 -and $thHit.Count -eq 0) {
  Write-Output "`n没有超过阈值的泄漏实例，无需清理。"
  exit 0
}

foreach ($name in $wpnHit) {
  Write-Output "`n重启 $name ..."
  try {
    Restart-Service -Name $name -Force -ErrorAction Stop
    Write-Output "  成功"
  } catch {
    Write-Output "  Restart-Service 失败（$($_.Exception.Message)），改用 sc.exe"
    & sc.exe stop $name | Out-Null
    Start-Sleep -Seconds 3
    & sc.exe start $name | Out-Null
  }
}

foreach ($id in $thHit) {
  Write-Output "`n结束 taskhostw pid=$id ..."
  $p = Get-Process -Id $id -ErrorAction SilentlyContinue
  if ($p) {
    try { $p.Kill(); Write-Output "  已请求结束" } catch { Write-Output "  失败: $($_.Exception.Message)" }
  }
}

Start-Sleep -Seconds 4
$h1 = Get-TotalHandles
Write-Output "`n=== 清理后全局句柄: $h1   （减少 $($h0 - $h1)） ==="
Write-Output "=== 复查 ==="
foreach ($s in (Get-CimInstance Win32_Service -Filter "Name LIKE 'WpnUserService%'" -ErrorAction SilentlyContinue)) {
  $p = Get-Process -Id $s.ProcessId -ErrorAction SilentlyContinue
  if ($p) { Write-Output ("[Wpn] 新 pid={0} handles={1}" -f $p.Id, $p.Handles) }
}
foreach ($p in (Get-Process -Name taskhostw -ErrorAction SilentlyContinue)) {
  Write-Output ("[thw] pid={0} handles={1}" -f $p.Id, $p.Handles)
}
