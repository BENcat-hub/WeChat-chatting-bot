import json, urllib.request, urllib.parse
cfg=json.load(open("akasha-bridge/config.json",encoding="utf-8"))
url=cfg["weflow_base_url"].rstrip("/")+"/api/v1/messages?"+urllib.parse.urlencode({"access_token":cfg["access_token"],"talker":"wxid_n4ljpzuu3zxh22","limit":"40"})
try:
    d=json.load(urllib.request.urlopen(url, timeout=15))
    msgs = d
    if isinstance(d,dict):
        msgs = d.get("messages") or d.get("data") or d.get("list") or d.get("items") or d
    if isinstance(msgs,dict): msgs = msgs.get("messages") or msgs.get("list") or msgs.get("items") or []
    print("N", len(msgs))
    for m in msgs[-30:]:
        print(m.get("createTime"), m.get("isSend"), m.get("localType"), (str(m.get("content") or ""))[:90])
except Exception as e:
    print("ERR", repr(e))
