import json, os
cfg = json.load(open(r"astrbot\data\config\astrbot_plugin_private_companion_config.json", encoding="utf-8-sig"))
print("target_user_ids:", cfg.get("target_user_ids"))
print("default_enable_configured_targets:", cfg.get("default_enable_configured_targets"))
print("default_proactive_enabled:", cfg.get("default_proactive_enabled"))
print("default_proactive_daily_limit:", cfg.get("default_proactive_daily_limit"))
for k,v in cfg.items():
    if "proactive" in k.lower() and isinstance(v,(bool,int,float,str)):
        print(" ", k, "=", str(v)[:120])
d = r"astrbot\data\plugin_data\astrbot_plugin_private_companion"
for root, dirs, files in os.walk(d):
    for f in files:
        p = os.path.join(root, f)
        print(len(open(p,"rb").read()), p.replace(d,""))
