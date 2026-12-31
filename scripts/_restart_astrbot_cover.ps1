$ErrorActionPreference = 'Continue'
$root = 'C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack'
$logs = Join-Path $root 'logs'

# 1) 停掉旧的 AstrBot（父子两个 pythonw）
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -like '*_astrbot_entry.py*' } |
    ForEach-Object {
        Write-Output ("stopping {0}" -f $_.ProcessId)
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
    }
Start-Sleep -Seconds 3

# 2) 确认端口释放
foreach ($p in 6185, 11229) {
    $t = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
    if ($t) { Write-Output ("port {0} still listening pid {1}, killing" -f $p, $t.OwningProcess); Stop-Process -Id $t.OwningProcess -Force -ErrorAction SilentlyContinue }
    else { Write-Output ("port {0} free" -f $p) }
}
Start-Sleep -Seconds 2

# 3) 启动（必须带 Redirect*，否则进程秒退）
$exe = Join-Path $root 'astrbot\.venv\Scripts\pythonw.exe'
$entry = Join-Path $root 'scripts\_astrbot_entry.py'
$args = @('-X', 'utf8', $entry, 'run')
$p = Start-Process -FilePath $exe -ArgumentList $args -WorkingDirectory (Join-Path $root 'astrbot') -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $logs 'astrbot.out.log') `
    -RedirectStandardError (Join-Path $logs 'astrbot.err.log') -PassThru
Write-Output ("started pid {0}" -f $p.Id)

# 4) 等端口
$deadline = (Get-Date).AddSeconds(150)
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 5
    $ok = Get-NetTCPConnection -LocalPort 11229 -State Listen -ErrorAction SilentlyContinue
    if ($ok) { Write-Output ("port 11229 up after wait, pid {0}" -f $ok.OwningProcess); break }
}
$final = Get-NetTCPConnection -LocalPort 11229 -State Listen -ErrorAction SilentlyContinue
if ($final) { Write-Output ("READY pid {0}" -f $final.OwningProcess) } else { Write-Output 'TIMEOUT: 11229 not listening' }
