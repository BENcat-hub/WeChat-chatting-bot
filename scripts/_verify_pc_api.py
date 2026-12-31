import json, time, urllib.request
import jwt
cfg = json.load(open(r"astrbot\data\cmd_config.json", encoding="utf-8-sig"))["dashboard"]
tok = jwt.encode({"username": cfg["username"], "exp": int(time.time()) + 3600}, cfg["jwt_secret"], algorithm="HS256")
req = urllib.request.Request("http://127.0.0.1:6185/api/plug/astrbot_plugin_private_companion/page/user?user_id=1094879320")
req.add_header("Authorization", "Bearer " + tok)
u = json.load(urllib.request.urlopen(req, timeout=30))["data"]
print("capability_summary:", json.dumps(u.get("capability_summary"), ensure_ascii=False))
print("proactive_private_enabled:", u.get("proactive_private_enabled"))
print("display_name:", u.get("display_name"), "umo:", u.get("umo"))
