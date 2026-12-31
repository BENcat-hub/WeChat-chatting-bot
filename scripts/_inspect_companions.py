import json
p = r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json"
d = json.load(open(p, encoding="utf-8"))
u = d["users"]["1094879320"]
for k in sorted(u):
    if any(t in k.lower() for t in ("proactive","initiat","reach","wake","allow","permit","enable","enabled","boundary","limit","paused","pause","mute","muted","schedule")):
        v = u[k]
        print(k, "=", json.dumps(v, ensure_ascii=False)[:200] if isinstance(v,(dict,list)) else str(v)[:200])
print("all keys count", len(u))
# Check other users for proactive enabled-style flags
for uid, v in d["users"].items():
    ks = [k for k in v if "proactive" in k.lower() and isinstance(v[k], (bool, str))]
    print(uid, v.get("nickname"), {k: v[k] for k in ks})
