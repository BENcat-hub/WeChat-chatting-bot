from pathlib import Path

p = Path(r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\scripts\_start_astrbot_hidden.ps1")
s = p.read_text(encoding="utf-8-sig")
if "ASTRBOT_TMP" not in s:
    anchor = "$env:ASTRBOT_RELOAD = '1'"
    add = anchor + "\n" + '$__tmp = Join-Path $astrbotRoot "tmp"\n' \
        + 'if (-not (Test-Path $__tmp)) { New-Item -ItemType Directory -Path $__tmp -Force | Out-Null }\n' \
        + '$env:TEMP = $__tmp\n$env:TMP = $__tmp\n$env:SQLITE_TMPDIR = $__tmp\n$env:ASTRBOT_TMP = $__tmp'
    assert anchor in s
    s = s.replace(anchor, add, 1)
    p.write_text(s, encoding="utf-8-sig")
    print("patched")
else:
    print("already")
