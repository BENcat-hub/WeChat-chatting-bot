# Lower priority + limit CPU affinity for the training process tree.
# ASCII only (PS 5.1 reads ANSI when no BOM).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/_sv_nice.ps1 [-Mask 0xFF00] [-Priority BelowNormal]
param(
  [string]$Mask = "0xFF00",
  [string]$Priority = "BelowNormal",
  [int]$RootPid = 0
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$pidf = Join-Path $root "rvc-backend\sv_train.pid"

if ($RootPid -eq 0) {
  if (-not (Test-Path $pidf)) { Write-Output "no pid file"; exit 1 }
  $RootPid = [int]((Get-Content $pidf | Select-Object -First 1))
}

function Get-Tree([int]$p) {
  $out = @($p)
  $queue = @($p)
  while ($queue.Count -gt 0) {
    $cur = $queue[0]; $queue = @($queue | Select-Object -Skip 1)
    $kids = Get-CimInstance Win32_Process -Filter "ParentProcessId=$cur" -ErrorAction SilentlyContinue
    foreach ($k in $kids) { if ($out -notcontains [int]$k.ProcessId) { $out += [int]$k.ProcessId; $queue += [int]$k.ProcessId } }
  }
  return $out
}

$all = Get-Tree $RootPid
$aff = [IntPtr][Convert]::ToInt64($Mask, 16)
foreach ($p in $all) {
  $proc = Get-Process -Id $p -ErrorAction SilentlyContinue
  if (-not $proc) { continue }
  try {
    $proc.PriorityClass = [System.Diagnostics.ProcessPriorityClass]::$Priority
    $proc.ProcessorAffinity = $aff
    Write-Output ("pid {0,-7} prio {1,-12} affinity {2}" -f $p, $Priority, $Mask)
  } catch {
    Write-Output ("pid {0,-7} failed: {1}" -f $p, $_.Exception.Message)
  }
}
Write-Output ("total {0} processes touched" -f $all.Count)
