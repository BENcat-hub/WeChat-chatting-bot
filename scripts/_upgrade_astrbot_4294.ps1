$ErrorActionPreference = 'Continue'
$Root = 'C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack'
$Py = Join-Path $Root 'astrbot\.venv\Scripts\python.exe'
$Wheel = Join-Path $Root 'astrbot\.tmp-wheels\astrbot-4.29.4-py3-none-any.whl'

# 1) stop the running AstrBot (owner of 6185 + its venv parent)
$owner = (Get-NetTCPConnection -LocalPort 6185 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess
if ($owner) {
    $parent = (Get-CimInstance Win32_Process -Filter "ProcessId=$owner").ParentProcessId
    Stop-Process -Id $owner -Force -ErrorAction SilentlyContinue
    Start-Sleep -Milliseconds 600
    if ($parent) { Stop-Process -Id $parent -Force -ErrorAction SilentlyContinue }
    Write-Output "stopped owner=$owner parent=$parent"
} else {
    Write-Output "no listener on 6185"
}

# 2) install the pre-downloaded wheel (deps already satisfied -> --no-deps for a short window)
& $Py -m pip install --no-deps --upgrade $Wheel
Write-Output "pip exit=$LASTEXITCODE"

# 3) print resolved version
& $Py -m pip show astrbot | Select-String -Pattern '^Version'
