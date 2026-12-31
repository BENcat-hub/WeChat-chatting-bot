import json, time, urllib.request
cfg = json.load(open(r"astrbot\data\cmd_config.json", encoding="utf-8-sig"))
sec = cfg["dashboard"]["jwt_secret"]
try:
    import jwt
except Exception:
    import importlib, sys
    jwt = None
if jwt is None:
    raise SystemExit("no pyjwt")
tok = jwt.encode({"username": "astrbot", "exp": int(time.time()) + 3600}, sec, algorithm="HS256")
url = "http://127.0.0.1:6185/api/plug/astrbot_plugin_private_companion/page/user/update"
body = json.dumps({"user_id": "1094879320", "nickname": "李嘉颖"}).encode("utf-8")
req = urllib.request.Request(url, data=body, method="POST", headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print("status", r.status, r.read().decode("utf-8")[:500])
except Exception as e:
    print("ERR", e)
# verify
req = urllib.request.Request("http://127.0.0.1:6185/api/plug/astrbot_plugin_private_companion/page/user?user_id=1094879320", headers={"Authorization": "Bearer " + tok})
with urllib.request.urlopen(req, timeout=30) as r:
    d = json.loads(r.read().decode("utf-8"))
print("nickname now:", d.get("user", {}).get("nickname") if isinstance(d, dict) else d)

