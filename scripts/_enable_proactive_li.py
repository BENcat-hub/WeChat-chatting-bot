import json, time, urllib.request, urllib.error, ssl
try:
    import jwt
except Exception as e:
    print("no jwt:", e); raise SystemExit(1)
cfg = json.load(open(r"astrbot\data\cmd_config.json", encoding="utf-8-sig"))
d = cfg["dashboard"]
secret = d["jwt_secret"]; username = d["username"]
tok = jwt.encode({"username": username, "exp": int(time.time()) + 3600}, secret, algorithm="HS256")
base = "http://127.0.0.1:6185/api/plug/astrbot_plugin_private_companion/page"
def call(path, payload=None, method="POST"):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(base + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + tok)
    req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8", "replace")
            return r.status, body[:600]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:400]
st, body = call("/user?user_id=1094879320", method="GET")
print("GET user:", st, body[:300])
st, body = call("/user/update", {"user_id": "1094879320", "proactive_private_enabled": True})
print("UPDATE:", st, body[:600])
st, body = call("/user?user_id=1094879320", method="GET")
print("GET after:", st, body[:400])
