import json
p = r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json"
d = json.load(open(p, encoding="utf-8"))
u = d["users"]["1094879320"]
for k in ("capabilities","proactive_private_enabled","proactive_daily_limit","proactive_idle_minutes","proactive_min_interval_minutes","manual_enabled","manual_disabled","auto_enabled","enabled","target_user","umo","nickname","proactive_boundary_note","last_proactive_sent_at","last_proactive_reason","next_proactive_at","relationship_role"):
    print(k, "=", json.dumps(u.get(k), ensure_ascii=False) if isinstance(u.get(k),(dict,list)) else u.get(k))
print("--- has capability keys?")
for k in u:
    if "capab" in k.lower() or "grant" in k.lower() or "private_companion" in k.lower():
        print(" ", k, "=", json.dumps(u[k], ensure_ascii=False)[:400] if isinstance(u[k],(dict,list)) else u[k])
