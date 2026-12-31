# -*- coding: powershell -*-
<#
  console-leak 体检（2026-11-20 之后）
  ---------------------------------------------------------------
  背景：机器上任何脚本只要用 subprocess 起一个**控制台**程序而不带
  CREATE_NO_WINDOW，Windows 11 默认终端（Windows Terminal）就会替它拉起一个
  OpenConsole.exe -Embedding 宿主；子进程秒退、宿主不退 ⇒ 孤儿。
  单例 ≈ 1.9 MB + 172 句柄。2026-11-20 实测堆到 12578 个 = 24 GB + 216 万句柄。

  用法：
    pwsh -NoProfile -File scripts\_check_console_leak.ps1           # 只体检
    pwsh -NoProfile -File scripts\_check_console_leak.ps1 -Clean    # 体检 + 清理孤儿
    pwsh -NoProfile -File scripts\_check_console_leak.ps1 -Watch 5  # 连续观察 5 分钟
#>
param(
  [switch]$Clean,
  [int]$Watch = 0,
  [int]$Threshold = 20
)
$ErrorActionPreference = 'Stop'

function Show-Snapshot {
  $os = Get-CimInstance Win32_OperatingSystem
  $totalMB = [math]::Round($os.TotalVisibleMemorySize / 1KB, 0)
  $freeMB = [math]::Round($os.FreePhysicalMemory / 1KB, 0)
  $oc = @(Get-Process -Name OpenConsole -ErrorAction SilentlyContinue)
  $wsMB = if ($oc.Count) { [math]::Round((($oc | Measure-Object WorkingSet64 -Sum).Sum) / 1MB, 1) } else { 0 }
  $hnd = if ($oc.Count) { ($oc | Measure-Object Handles -Sum).Sum } else { 0 }

  $pct = [math]::Round((($totalMB - $freeMB) / $totalMB) * 100, 1)
  $flag = if ($oc.Count -gt $Threshold) { 'LEAK' } else { 'ok' }

  '{0}  mem={1}%/{2}MB free  OpenConsole={3} ({4}MB, {5} handles)  [{6}]' -f `
    (Get-Date -Format 'HH:mm:ss'), $pct, $freeMB, $oc.Count, $wsMB, $hnd, $flag
}

function Get-Orphans {
  $oc = @(Get-CimInstance Win32_Process -Filter "Name='OpenConsole.exe'" -ErrorAction SilentlyContinue)
  if (-not $oc.Count) { return @() }
  $all = Get-CimInstance Win32_Process
  $ocPids = $oc.ProcessId
  $hasChild = ($all | Where-Object { $ocPids -contains $_.ParentProcessId }).ParentProcessId |
    Sort-Object -Unique
  return @($oc | Where-Object { $hasChild -notcontains $_.ProcessId })
}

Write-Host '=== OpenConsole 体检 ===' -ForegroundColor Cyan
Show-Snapshot

$orphans = Get-Orphans
if ($orphans.Count) {
  Write-Host "`n孤儿 OpenConsole: $($orphans.Count)（无任何子进程）" -ForegroundColor Yellow
  Write-Host '最常见来源（parent -> 数量）：'
  $orphans | Group-Object ParentProcessId | Sort-Object Count -Descending | Select-Object -First 5 | ForEach-Object {
    $ppid = [int]$_.Name
    $pp = try { Get-CimInstance Win32_Process -Filter "ProcessId=$ppid" -ErrorAction Stop } catch { $null }
    $name = if ($pp) { $pp.Name } else { 'DcomLaunch/已退出' }
    '  pid {0,-8} x{1,-6} {2}' -f $ppid, $_.Count, $name
  }
  if ($Clean) {
    $n = 0
    foreach ($o in $orphans) {
      try { Stop-Process -Id $o.ProcessId -Force -ErrorAction Stop; $n++ } catch { }
    }
    Write-Host "`n已清理 $n 个孤儿" -ForegroundColor Green
    Show-Snapshot
  } else {
    Write-Host '  加 -Clean 即可清理（只杀无子进程的孤儿，安全）' -ForegroundColor DarkGray
  }
} else {
  Write-Host '没有孤儿，正常。' -ForegroundColor Green
}

Write-Host "`n=== 句柄 Top 6 ===" -ForegroundColor Cyan
Get-Process | Sort-Object Handles -Descending | Select-Object -First 6 |
  Select-Object @{n = 'Name'; e = { $_.ProcessName } }, Id, Handles,
    @{n = 'WS_MB'; e = { [math]::Round($_.WorkingSet64 / 1MB, 1) } } | Format-Table -AutoSize

Write-Host '=== 内存 Top 6 ===' -ForegroundColor Cyan
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 6 |
  Select-Object @{n = 'Name'; e = { $_.ProcessName } }, Id,
    @{n = 'WS_MB'; e = { [math]::Round($_.WorkingSet64 / 1MB, 1) } }, Handles | Format-Table -AutoSize

if ($Watch -gt 0) {
  Write-Host "=== 连续观察 $Watch 分钟（每 30s 一次；增长就是还在漏） ===" -ForegroundColor Cyan
  $end = (Get-Date).AddMinutes($Watch)
  $first = (Get-Process -Name OpenConsole -ErrorAction SilentlyContinue).Count
  while ((Get-Date) -lt $end) {
    Start-Sleep -Seconds 30
    Show-Snapshot
  }
  $last = (Get-Process -Name OpenConsole -ErrorAction SilentlyContinue).Count
  $delta = $last - $first
  if ($delta -le 0) {
    Write-Host "`n✅ $Watch 分钟内 OpenConsole $first -> $last，没有新增" -ForegroundColor Green
  } else {
    Write-Host "`n⚠ $Watch 分钟内多了 $delta 个：还有别的地方在 spawn 控制台程序" -ForegroundColor Red
    Write-Host '  跑 -Watch 前先开一个采集器，抓新进程的 parent：'
    Write-Host '  Register-CimIndicationEvent -Query "SELECT * FROM Win32_ProcessStartTrace" -SourceIdentifier w'
  }
}
