# Finish watcher: wait until the so-vits run reaches 200k steps, then assemble
# the model and render an A/B pair. Detached so it survives any shell exit.
# ASCII only (PS 5.1 reads .ps1 as ANSI without BOM).
param(
  [int]$TargetSteps = 200000,
  [int]$IntervalSec = 300
)

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$rb   = Join-Path $root "rvc-backend"
$py   = Join-Path $rb ".venv\Scripts\python.exe"
$wlog = Join-Path $root "logs\sv_finish_watch.log"
$lock = Join-Path $rb "sv_finish.lock"

function WLog([string]$m) {
  $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $m
  Add-Content -Path $wlog -Value $line -Encoding utf8
}

if (Test-Path $lock) {
  $other = Get-Content $lock -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($other -and (Get-Process -Id ([int]$other) -ErrorAction SilentlyContinue)) {
    Write-Output "finish watcher already running pid=$other"; exit 0
  }
}
$PID | Set-Content -Path $lock -Encoding ascii
WLog "watcher started pid=$PID target=$TargetSteps interval=${IntervalSec}s"

$steps = Join-Path $root "scripts\_sv_steps.py"
$fin   = Join-Path $root "scripts\_sv_finish.py"
$ab    = Join-Path $root "scripts\_sv_ab.py"

while ($true) {
  # cheap and lock-free: ckpt number * steps-per-epoch. tensorboard reloading a
  # file the trainer is appending to takes minutes, so only the finisher pays it.
  $perEpoch = 275
  $ck = Get-ChildItem -Path (Join-Path $rb "logs\sy2") -Filter "G_*.pth" -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
  $n = -1
  if ($ck -and $ck.BaseName -match "^G_(\d+)$") { $n = [int]$Matches[1] * $perEpoch }
  if ($n -lt 0) {
    try { $n = [int]((& $py -X utf8 $steps) | Select-Object -Last 1) } catch { $n = -1 }
  }
  WLog "steps=$n / $TargetSteps (ckpt $($ck.Name))"

  if ($n -ge $TargetSteps) {
    WLog "target reached; stopping trainer+watchdog via finisher"
    & $py -X utf8 $fin --target-steps $TargetSteps 2>&1 | ForEach-Object { WLog $_ }
    $rc = $LASTEXITCODE
    WLog "finisher rc=$rc"
    if ($rc -eq 0) {
      WLog "rendering A/B (fcpe, 落叶归根 + 愿与愁)"
      & $py -X utf8 $ab --models "孙燕姿,孙燕姿2" --songs "落叶归根,愿与愁" --algo fcpe 2>&1 |
        ForEach-Object { WLog $_ }
      WLog "A/B rc=$LASTEXITCODE"
    }
    break
  }

  # trainer gone for good? say so and keep waiting (watchdog should restart it)
  $tp = Join-Path $rb "sv_train.pid"
  if (Test-Path $tp) {
    $tpid = Get-Content $tp -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($tpid -and -not (Get-Process -Id ([int]$tpid) -ErrorAction SilentlyContinue)) {
      WLog "note: trainer pid $tpid not running"
    }
  }
  Start-Sleep -Seconds $IntervalSec
}

Remove-Item $lock -ErrorAction SilentlyContinue
WLog "watcher finished"
