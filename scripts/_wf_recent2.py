import json, urllib.request
d = json.load(open(r"akasha-bridge\config.json", encoding="utf-8-sig"))
base, tok = d["weflow_base_url"], d["access_token"]
for talker, name in (("wxid_ml4l1e98nlyn22","陈奥琦"), ("wxid_n4ljpzuu3zxh22","李嘉颖")):
    url = f"{base}/api/v1/messages?access_token={tok}&talker={talker}&limit=30"
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        msgs = data.get("messages") or data.get("data") or []
        print("==", name, "count", len(msgs))
        for m in msgs[-16:]:
            print("  ", m.get("createTime") or m.get("create_time"), m.get("isSend"), str(m.get("content") or m.get("text"))[:150].replace("\n"," "), "|", m.get("localType") or m.get("local_type"))
    except Exception as e:
        print(name, "ERR", e)
