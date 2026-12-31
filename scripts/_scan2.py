import re
lines = open("logs/astrbot.out.log", encoding="utf-8", errors="replace").read().splitlines()
for l in lines:
    if ("2119307100" in l or "陈奥琦" in l or "等她的消息" in l or "主人要我告诉" in l) and any(t in l for t in ("已注入当前轮记忆", "等她的消息", "主人", "主动发送完成", "准备主动发送", "人格判定", "计划")):
        print(l[:300])
