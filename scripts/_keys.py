import json
d = json.load(open(r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json", encoding="utf-8"))
u = d["users"]["1094879320"]
print(len(u), "keys")
for k,v in u.items():
    s = json.dumps(v, ensure_ascii=False)
    if k in ("dialogue_episodes","observed_activities","window_snapshots","display_name_events"): s = f"<{len(v)} items>"
    print(k, "=", s[:100])
