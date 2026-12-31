import json, urllib.request, urllib.parse
cfg=json.load(open("akasha-bridge/config.json",encoding="utf-8"))
url=cfg["weflow_base_url"].rstrip("/")+"/api/v1/messages?"+urllib.parse.urlencode({"access_token":cfg["access_token"],"talker":"1094879320","limit":"30"})
try:
    d=json.load(urllib.request.urlopen(url, timeout=15))
    print("TOP", type(d), list(d)[:8] if isinstance(d,dict) else len(d))
    msgs = d
    if isinstance(d,dict):
        msgs = d.get("data") or d.get("messages") or d.get("list") or d.get("items") or d
    if isinstance(msgs,dict): msgs = msgs.get("messages") or msgs.get("list") or msgs.get("items") or []
    print("N", len(msgs))
    for m in msgs[-30:]:
        print(m.get("createTime"), m.get("isSend"), m.get("localType"), (str(m.get("content") or ""))[:80])
except Exception as e:
    print("ERR", repr(e))
