$root = "C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack"
$log = "$root\logs\_fix_acl2.log"
foreach ($f in @("mobile.db-wal","mobile.db-shm","mobile.db-journal")) {
  $p = "$root\astrbot\data\plugin_data\astrbot_plugin_mobile\$f"
  if (Test-Path $p) { & icacls $p /grant "Administrator:(F)" /q *>> $log; "done $f" | Out-File -Append -Encoding UTF8 $log }
}
