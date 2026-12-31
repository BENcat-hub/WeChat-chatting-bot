import json, urllib.request
d = json.load(open(r"akasha-bridge\config.json", encoding="utf-8-sig"))
base, tok = d["weflow_base_url"], d["access_token"]
for path in ("/api/v1/sessions", "/api/v1/contacts"):
    try:
        with urllib.request.urlopen(f"{base}{path}?access_token={tok}", timeout=15) as r:
            raw = r.read().decode("utf-8")
        print("==", path, raw[:500])
    except Exception as e:
        print(path, "ERR", e)
