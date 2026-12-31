# Move large training artifacts from C: to D: and leave junctions behind.
# ASCII only (PS 5.1 reads ANSI when no BOM).
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$rb = Join-Path $root "rvc-backend"
$dst = "D:\rvc-train"
New-Item -ItemType Directory -Force -Path $dst | Out-Null
Write-Output "src=$rb"
Write-Output "dst=$dst"

function Move-Dir([string]$rel) {
  $s = Join-Path $rb $rel
  if (-not (Test-Path $s)) { Write-Output "skip $rel (absent)"; return }
  $item = Get-Item $s
  if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { Write-Output "skip $rel (already a link)"; return }
  $d = Join-Path $dst $rel
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $d) | Out-Null
  Write-Output "moving $rel ..."
  robocopy $s $d /MOVE /E /NFL /NDL /NJH /NJS /MT:8 /R:1 /W:1 | Out-Null
  if (Test-Path $s) {
    $left = @(Get-ChildItem -LiteralPath $s -Force -ErrorAction SilentlyContinue)
    if ($left.Count -gt 0) { Write-Output ("  WARN leftover " + $left.Count + " entries in " + $rel); return }
    Remove-Item -LiteralPath $s -Force -Recurse -ErrorAction SilentlyContinue
  }
  cmd /c mklink /J "`"$s`"" "`"$d`"" | Out-Null
  Write-Output ("  linked " + $rel + " -> " + $d)
}

Move-Dir "dataset"
Move-Dir "train_src"
Move-Dir "models_backup"
Move-Dir "logs\sy2"
Move-Dir "logs\sy3"
Write-Output "--- done ---"
Get-ChildItem $rb -Force | Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint } |
  Select-Object Name, @{n = "Target"; e = { $_.Target } } | Format-Table -AutoSize
