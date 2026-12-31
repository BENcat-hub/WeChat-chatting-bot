$root = "C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack"
$out = "$root\logs\_scan_acl.txt"
$lines = @()
Get-ChildItem "$root\astrbot\data" -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '\.db(-wal|-shm|-journal)?$' } | ForEach-Object {
  try { $a = Get-Acl $_.FullName -ErrorAction Stop
    if ($a.AccessToString -notmatch 'Administrator') { $lines += "NOADMIN " + $_.FullName }
  } catch { $lines += "DENIED " + $_.FullName }
}
$lines | Out-File -Encoding UTF8 $out
