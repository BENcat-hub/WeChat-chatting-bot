import json
p = r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json"
d = json.load(open(p, encoding="utf-8"))
u = d["users"]["1094879320"]
print("proactive_private_enabled:", u.get("proactive_private_enabled"))
print("unified_profile_capabilities:", json.dumps(u.get("unified_profile_capabilities"), ensure_ascii=False))
print("proactive_daily_limit:", u.get("proactive_daily_limit"))
print("manual_enabled:", u.get("manual_enabled"), "auto_enabled:", u.get("auto_enabled"))
print("boundary_note:", u.get("proactive_boundary_note"))
aud = u.get("unified_profile_capability_audit") or []
print("last audit:", json.dumps(aud[-1], ensure_ascii=False)[:300] if aud else None)
