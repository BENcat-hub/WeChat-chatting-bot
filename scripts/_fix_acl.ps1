$root = "C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack"
$log = "$root\logs\_fix_acl.log"
"=== whoami ===" | Out-File -Encoding UTF8 $log
(whoami /groups) -join "
" | Out-File -Append -Encoding UTF8 $log
& icacls "$root\astrbot\data\plugin_data\astrbot_plugin_mobile\mobile.db*" /grant "Administrator:(F)" /q *>> $log
& icacls "$root\astrbot\data\plugin_data\astrbot_plugin_mobile\mobile.db*" /setintegritylevel "(OI)(CI)M" /q *>> $log
"=== after ===" | Out-File -Append -Encoding UTF8 $log
(& icacls "$root\astrbot\data\plugin_data\astrbot_plugin_mobile\mobile.db") -join "
" | Out-File -Append -Encoding UTF8 $log
"LES done" | Out-File -Append -Encoding UTF8 $log
