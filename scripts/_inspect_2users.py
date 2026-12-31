import json
d = json.load(open(r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json", encoding="utf-8"))
for uid in ("2119307100", "1094879320"):
    u = d["users"][uid]
    print("==", uid, u.get("nickname"), "role:", u.get("relationship_role"), "mode:", u.get("relationship_mode"))
    print(" proactive_private_enabled:", u.get("proactive_private_enabled"), "limit:", u.get("proactive_daily_limit"), "manual:", u.get("manual_enabled"), "manual_disabled:", u.get("manual_disabled"), "auto:", u.get("auto_enabled"), "enabled:", u.get("enabled"))
    print(" cap:", json.dumps(u.get("unified_profile_capabilities"), ensure_ascii=False))
    print(" audit:", json.dumps((u.get("unified_profile_capability_audit") or [])[-3:], ensure_ascii=False)[:600])
    print(" last_proactive:", u.get("last_proactive_message"), "|", u.get("last_proactive_reason"), "|", u.get("last_proactive_sent_at"))
