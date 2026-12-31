import json
p=r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json"
c=json.load(open(p,encoding="utf-8"))
for uid,u in c.get("users",{}).items():
    keys=[k for k in u if "segment" in k.lower() or "split" in k.lower()]
    seg={k:u.get(k) for k in keys}
    print(uid, u.get("nickname"), u.get("relationship_role"), seg)
    # show more context for segmentation global settings
print("top-level keys with seg/split:", {k:v for k,v in c.items() if ("seg" in k.lower() or "split" in k.lower())})
