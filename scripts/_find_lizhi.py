import json, re, os
for p in [r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json", r"astrbot\data\config\astrbot_plugin_private_companion_config.json"]:
    txt = open(p, encoding="utf-8-sig").read()
    print("==", p, "黎栀 count:", txt.count("黎栀"), "李嘉颖 count:", txt.count("李嘉颖"))
    d = json.loads(txt)
    def walk(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, path + "/" + str(k))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, path + f"[{i}]")
        elif isinstance(o, str) and "黎栀" in o:
            print("   ", path, "=", o[:120])
    walk(d)
