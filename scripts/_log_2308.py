import re
lines=open("logs/astrbot.out.log",encoding="utf-8",errors="replace").read().splitlines()
for l in lines:
    m=re.match(r"\[(\d{2}):(\d{2}):",l)
    if not m: continue
    hh,mm=int(m.group(1)),int(m.group(2))
    if hh==23 and 4<=mm<=9:
        print(l[:220])
