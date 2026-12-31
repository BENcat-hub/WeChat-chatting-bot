import json
c=json.load(open(r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json",encoding="utf-8"))
def walk(o,p=""):
    if isinstance(o,dict):
        for k,v in o.items():
            if k=="route_disable_segmenting" and v is True:
                print(p+"/"+k)
            if isinstance(v,(dict,list)): walk(v,p+"/"+k)
    elif isinstance(o,list):
        for i,v in enumerate(o):
            if isinstance(v,(dict,list)): walk(v,f"{p}[{i}]")
walk(c)
