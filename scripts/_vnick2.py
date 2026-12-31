import json
d = json.load(open(r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json", encoding="utf-8"))
u = d["users"]["1094879320"]
print("nickname:", u.get("nickname"), "| last_display:", u.get("last_display_name"))
print("observed:", u.get("observed_display_names")[:3])
