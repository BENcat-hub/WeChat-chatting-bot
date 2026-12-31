import json
d=json.load(open(r"astrbot\data\cmd_config.json",encoding="utf-8-sig"))
print(json.dumps(d.get("platform_settings",{}).get("segmented_reply"), ensure_ascii=False, indent=2))
