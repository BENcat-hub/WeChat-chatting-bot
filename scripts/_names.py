import json
d = json.load(open(r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json", encoding="utf-8"))
u = d["users"]["1094879320"]
for k in u:
    if any(t in k.lower() for t in ("name","nick","alias","display")):
        v = u[k]
        print(k, "=", json.dumps(v, ensure_ascii=False)[:300] if isinstance(v,(dict,list)) else v)
