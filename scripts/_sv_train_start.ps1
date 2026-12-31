# Start so-vits-svc training for speaker SunYanZi3 in a detached process.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/_sv_train_start.ps1 [-Restart]
param([switch]$Restart)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$rb   = Join-Path $root "rvc-backend"
$py   = Join-Path $rb ".venv\Scripts\python.exe"
$cfg  = "configs\sy3.json"
$out  = "logs\sy3"
$log  = Join-Path $root "logs\sv_train_sy3.log"
$err  = Join-Path $root "logs\sv_train_sy3.err.log"
$pidf = Join-Path $rb "sv_train.pid"

if (Test-Path $pidf) {
  $old = (Get-Content $pidf -ErrorAction SilentlyContinue | Select-Object -First 1)
  if ($old) {
    $p = Get-Process -Id ([int]$old) -ErrorAction SilentlyContinue
    if ($p) {
      if (-not $Restart) { Write-Output "already running pid=$old"; exit 0 }
      Write-Output "stopping old pid=$old"
      Stop-Process -Id ([int]$old) -Force -ErrorAction SilentlyContinue
      Start-Sleep -Seconds 3
    }
  }
}

New-Item -ItemType Directory -Force -Path (Join-Path $rb $out) | Out-Null
$env:HF_ENDPOINT = "https://hf-mirror.com"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
$env:OMP_NUM_THREADS = "2"
$env:MKL_NUM_THREADS = "2"
$env:OPENBLAS_NUM_THREADS = "2"

$argList = @("-X", "utf8", "-m", "so_vits_svc_fork", "train", "-c", $cfg, "-m", $out, "-nt")
$proc = Start-Process -FilePath $py -ArgumentList $argList -WorkingDirectory $rb `
     -RedirectStandardOutput $log -RedirectStandardError $err `
     -WindowStyle Hidden -PassThru
$proc.Id | Set-Content -Path $pidf -Encoding ascii
Write-Output "started pid=$($proc.Id) log=$log"
