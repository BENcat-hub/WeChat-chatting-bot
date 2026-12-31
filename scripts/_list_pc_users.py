import json
d = json.load(open(r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json", encoding="utf-8"))
for uid, u in d["users"].items():
    print(uid, u.get("nickname"), "| proactive:", u.get("proactive_private_enabled"), "| cap:", (u.get("unified_profile_capabilities") or {}).get("proactive_private_enabled"), "| limit:", u.get("proactive_daily_limit"), "| manual:", u.get("manual_enabled"), "| auto:", u.get("auto_enabled"), "| umo:", u.get("umo"), "| last_proactive:", u.get("last_proactive_sent_at"), u.get("last_proactive_reason"))
