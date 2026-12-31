import json
cfg = json.load(open(r"astrbot\data\config\astrbot_plugin_private_companion_config.json", encoding="utf-8-sig"))
for k in ("proactive_reach_config","proactive_generation_config","proactive_dedup_config","group_wakeup_config"):
    v = cfg.get(k)
    print("==", k, type(v).__name__, len(v) if hasattr(v,"__len__") else "")
    if isinstance(v, list):
        for x in v[:10]:
            print("  ", json.dumps(x, ensure_ascii=False)[:400])
    elif isinstance(v, dict):
        for kk, vv in list(v.items())[:10]:
            print("  ", kk, json.dumps(vv, ensure_ascii=False)[:200])
print("== user-like keys")
for k in cfg:
    if any(t in k.lower() for t in ("user","target","person","id_map","white","black","enable_list","proactive_users")):
        print("  ", k, type(cfg[k]).__name__)
