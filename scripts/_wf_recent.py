import json, urllib.request, urllib.parse
d = json.load(open(r"akasha-bridge\config.json", encoding="utf-8-sig"))
base, tok = d["weflow_base_url"], d["access_token"]
for talker, name in (("2119307100","陈奥琦"), ("1094879320","李嘉颖")):
    url = f"{base}/api/v1/messages?access_token={tok}&talker={talker}&limit=20"
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        msgs = data.get("data") or data.get("messages") or data
        if isinstance(msgs, dict): msgs = msgs.get("messages") or msgs.get("list") or []
        print("==", name, len(msgs) if hasattr(msgs,"__len__") else type(msgs))
        for m in (msgs or [])[-12:]:
            t = m.get("createTime") or m.get("create_time") or ""
            print("  ", t, m.get("isSend"), str(m.get("content") or m.get("text"))[:120].replace("\n"," "), "|", m.get("localType") or m.get("local_type"))
    except Exception as e:
        print(name, "ERR", e)
