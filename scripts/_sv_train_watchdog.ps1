# Watchdog for so-vits-svc training (speaker sy3, target 200k steps).
# Relaunches the trainer when the process dies or stops producing checkpoints.
# ASCII only: PS 5.1 reads .ps1 as ANSI when there is no BOM.
param(
  [int]$IntervalSec = 300,
  [int]$StaleMinutes = 75
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$rb   = Join-Path $root "rvc-backend"
$py   = Join-Path $rb ".venv\Scripts\python.exe"
$cfg  = "configs\sy3.json"
$out  = "logs\sy3"
$log  = Join-Path $root "logs\sv_train_sy3.log"
$err  = Join-Path $root "logs\sv_train_sy3.err.log"
$pidf = Join-Path $rb "sv_train.pid"
$wlog = Join-Path $root "logs\sv_watchdog.log"
$lock = Join-Path $rb "sv_watchdog.lock"

function WLog([string]$msg) {
  $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
  Add-Content -Path $wlog -Value $line -Encoding utf8
}

# single instance
if (Test-Path $lock) {
  $other = Get-Content $lock -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($other -and (Get-Process -Id ([int]$other) -ErrorAction SilentlyContinue)) {
    Write-Output "watchdog already running pid=$other"
    exit 0
  }
}
$PID | Set-Content -Path $lock -Encoding ascii
WLog "watchdog started pid=$PID interval=${IntervalSec}s stale=${StaleMinutes}m"

$targetEpochs = 200000
$cfgPath = Join-Path $rb $cfg
if (Test-Path $cfgPath) {
  try {
    $j = Get-Content $cfgPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($j.train.epochs) { $targetEpochs = [int]$j.train.epochs }
  } catch { WLog "config parse failed: $_" }
}
WLog "target epochs(steps)=$targetEpochs"

function Get-Prog {
  $dir = Join-Path $rb $out
  if (-not (Test-Path $dir)) { return @{ epoch = 0; mtime = $null } }
  $f = Get-ChildItem -Path $dir -Filter "G_*.pth" -ErrorAction SilentlyContinue |
       Sort-Object LastWriteTime -Descending | Select-Object -First 1
  if (-not $f) { return @{ epoch = 0; mtime = $null } }
  $ep = 0
  if ($f.BaseName -match "^G_(\d+)$") { $ep = [int]$Matches[1] }
  return @{ epoch = $ep; mtime = $f.LastWriteTime }
}

function Start-Trainer([string]$why) {
  $env:HF_ENDPOINT = "https://hf-mirror.com"
  $env:PYTHONIOENCODING = "utf-8"
  $env:PYTHONUTF8 = "1"
  $argList = @("-X", "utf8", "-m", "so_vits_svc_fork", "train", "-c", $cfg, "-m", $out, "-nt")
  $p = Start-Process -FilePath $py -ArgumentList $argList -WorkingDirectory $rb `
       -RedirectStandardOutput $log -RedirectStandardError $err `
       -WindowStyle Hidden -PassThru
  $p.Id | Set-Content -Path $pidf -Encoding ascii
  WLog "START trainer ($why) pid=$($p.Id)"
  Start-Sleep -Seconds 25
  $nice = Join-Path $PSScriptRoot "_sv_nice.ps1"
  if (Test-Path $nice) {
    & powershell -NoProfile -ExecutionPolicy Bypass -File $nice -Mask 0x0F00 -Priority Idle | Out-Null
    WLog "applied nice: Idle priority, affinity 0x0F00"
  }
}

while ($true) {
  $prog = Get-Prog
  $epoch = $prog.epoch
  if ($epoch -ge $targetEpochs) {
    WLog "target reached (epoch=$epoch >= $targetEpochs); watchdog exits"
    break
  }

  $pidVal = $null
  if (Test-Path $pidf) {
    $raw = Get-Content $pidf -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($raw) { $pidVal = [int]$raw }
  }
  $alive = $false
  if ($pidVal) { $alive = [bool](Get-Process -Id $pidVal -ErrorAction SilentlyContinue) }
  # the pid file may hold a launcher shim; a live worker with the module in its
  # command line also counts as alive (and is what we must kill as a tree).
  $worker = @(Get-CimInstance Win32_Process -Filter "Name='python.exe'" -ErrorAction SilentlyContinue |
              Where-Object { $_.CommandLine -like "*so_vits_svc_fork*" -and $_.ProcessId -ne $pidVal })
  if (-not $alive -and $worker.Count -gt 0) { $alive = $true; $pidVal = $worker[0].ProcessId }

  if (-not $alive) {
    Start-Trainer "process not running (epoch=$epoch)"
    Start-Sleep -Seconds 90
    continue
  }

  if ($prog.mtime) {
    $age = ((Get-Date) - $prog.mtime).TotalMinutes
    $logFresh = $false
    if (Test-Path $log) { $logFresh = (((Get-Date) - (Get-Item $log).LastWriteTime).TotalMinutes -lt 45) }
    if ($logFresh -and $age -gt $StaleMinutes) {
      WLog "checkpoint ${age}m old but log active ${logFresh}; not stale"
    }
    if (-not $logFresh -and $age -gt $StaleMinutes) {
      WLog "stale ${age}m (epoch=$epoch); killing pid=$pidVal and restarting"
      & taskkill /PID $pidVal /T /F 2>&1 | Out-Null
      Start-Sleep -Seconds 5
      Start-Trainer "stale checkpoint ${age}m"
      Start-Sleep -Seconds 90
      continue
    }
  }

  Start-Sleep -Seconds $IntervalSec
}

Remove-Item $lock -ErrorAction SilentlyContinue
WLog "watchdog finished"
