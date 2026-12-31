$ErrorActionPreference = "Continue"
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class FG {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool GetCursorPos(out POINT p);
  public struct POINT { public int X; public int Y; }
}
"@
$root = "C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack"
$log = Join-Path $root "logs\probe_fg_send.out.txt"
Set-Location $root
$p = New-Object FG+POINT; [void][FG]::GetCursorPos([ref]$p)
$fg1 = [int64][FG]::GetForegroundWindow()
"start fg=$fg1 cursor=$($p.X),$($p.Y)" | Out-File -FilePath $log -Encoding utf8
& (Join-Path $root "akasha-bridge\.venv\Scripts\python.exe") -X utf8 (Join-Path $root "scripts\wxui.py") send-image --spec (Join-Path $root "scripts\_probe_img_send.json") *>> $log
$p2 = New-Object FG+POINT; [void][FG]::GetCursorPos([ref]$p2)
$fg2 = [int64][FG]::GetForegroundWindow()
"end fg=$fg2 cursor=$($p2.X),$($p2.Y) changed=$([int]($fg1 -ne $fg2))" | Out-File -FilePath $log -Append -Encoding utf8
