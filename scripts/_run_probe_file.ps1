# Elevated probe: send one FILE (mp3) via wxui to verify clipboard file_drop. ASCII only.
[CmdletBinding()]
param([switch]$Elevated)

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
$logDir = Join-Path $root 'logs'
$out = Join-Path $logDir '_probe_file.out.txt'

function Test-High {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    $p = New-Object Security.Principal.WindowsPrincipal($id)
    return $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if (-not (Test-High)) {
    $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath, '-Elevated')
    Start-Process powershell -ArgumentList $argList -Verb RunAs -WindowStyle Hidden | Out-Null
    Write-Host ' handoff to elevated process'
    exit 0
}

Set-Location $root
"probe start $(Get-Date -Format 'HH:mm:ss')" | Out-File -FilePath $out -Encoding utf8
$py = Join-Path $root 'akasha-bridge\.venv\Scripts\python.exe'
$spec = Join-Path $root 'scripts\_probe_file.json'
& $py -X utf8 (Join-Path $root 'scripts\wxui.py') send-file --spec $spec *>> $out
"probe exit=$LASTEXITCODE $(Get-Date -Format 'HH:mm:ss')" | Out-File -FilePath $out -Append -Encoding utf8
