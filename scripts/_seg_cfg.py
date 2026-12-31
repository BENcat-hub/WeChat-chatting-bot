import json,glob
for p in glob.glob(r"astrbot\data\config\*.json"):
    try: d=json.load(open(p,encoding="utf-8-sig"))
    except Exception: continue
    def find(o,prefix=""):
        if isinstance(o,dict):
            for k,v in o.items():
                if "segment" in k.lower() or "split" in k.lower():
                    print(p.split("\\")[-1], prefix+k, "=", v if not isinstance(v,(dict,list)) else type(v).__name__)
                if isinstance(v,dict): find(v,prefix+k+".")
    find(d)
