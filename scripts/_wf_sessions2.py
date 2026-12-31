import json, urllib.request
d = json.load(open(r"akasha-bridge\config.json", encoding="utf-8-sig"))
base, tok = d["weflow_base_url"], d["access_token"]
with urllib.request.urlopen(f"{base}/api/v1/sessions?access_token={tok}", timeout=15) as r:
    data = json.loads(r.read().decode("utf-8"))
for s in data.get("sessions", []):
    print(s.get("username"), "|", s.get("displayName") or s.get("nickname") or s.get("name") or "", "|", str(s.get("lastMessage") or "")[:60])
