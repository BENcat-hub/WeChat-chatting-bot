import re
for fn in ("logs/astrbot.out.log", "logs/bridge.err.log"):
    print("====", fn)
    try:
        lines = open(fn, encoding="utf-8", errors="replace").read().splitlines()
    except Exception as e:
        print(e); continue
    hits = [l for l in lines if ("2119307100" in l or "陈奥琦" in l or "主人要我告诉" in l) and ("主动" in l or "发送" in l or "准备" in l or "发送完成" in l)]
    for l in hits[-25:]:
        print(l[:300])
