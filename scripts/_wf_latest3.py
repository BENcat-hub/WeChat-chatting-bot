import json, urllib.request, urllib.parse, datetime
cfg=json.load(open("akasha-bridge/config.json",encoding="utf-8"))
def get(path, **params):
    params["access_token"]=cfg["access_token"]
    url=cfg["weflow_base_url"].rstrip("/")+path+"?"+urllib.parse.urlencode(params)
    return json.load(urllib.request.urlopen(url, timeout=15))
d=get("/api/v1/sessions", limit="200")
sess=d.get("sessions") if isinstance(d,dict) else d
if isinstance(sess,dict): sess=sess.get("data") or sess.get("list") or []
for s in sess:
    if "李嘉颖" in str(s.get("displayName")) or s.get("username")=="wxid_n4ljpzuu3zxh22":
        print("SESSION", json.dumps(s, ensure_ascii=False)[:600])
d2=get("/api/v1/messages", talker="wxid_n4ljpzuu3zxh22", limit="200")
msgs = d2.get("messages") if isinstance(d2,dict) else d2
if isinstance(msgs,dict): msgs = msgs.get("data") or msgs.get("list") or msgs.get("items") or []
print("N", len(msgs))
msgs=sorted(msgs, key=lambda m: m.get("createTime") or 0)
for m in msgs[-12:]:
    t=m.get("createTime") or 0
    ts=datetime.datetime.fromtimestamp(t).strftime("%m-%d %H:%M:%S") if t else "?"
    print(ts, m.get("isSend"), m.get("localType"), (str(m.get("content") or ""))[:100])
