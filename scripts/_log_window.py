import re
lines = open("logs/astrbot.out.log", encoding="utf-8", errors="replace").read().splitlines()
out=[]
for l in lines:
    m = re.match(r"\[(\d{2}):(\d{2}):", l)
    if not m: continue
    hh, mm = int(m.group(1)), int(m.group(2))
    if (hh==23 and mm>=58) or (hh==0 and mm<=30):
        if any(t in l for t in ("主动", "insomnia", "陈奥琦", "李嘉颖", "2119307100", "1094879320", "schedule", "日程")):
            out.append(l)
for l in out[-80:]:
    print(l[:250])
