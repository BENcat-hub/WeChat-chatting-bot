import json, hashlib
p = r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json"
d = json.load(open(p, encoding="utf-8"))
def canon(v): return json.dumps(v, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
def dig(v): return hashlib.sha256(canon(v).encode("utf-8")).hexdigest()
root = d.get("_req041_private_memory")
print("root keys", list(root)[:5] if root else None)
n = 0
for pid, rec in (root or {}).get("records", {}).items():
    rec = rec if isinstance(rec, dict) else {}
    content = rec.get("content")
    if isinstance(content, dict):
        h = dig(content)
        if rec.get("content_hash") != h:
            print(pid, "old", str(rec.get("content_hash"))[:12], "new", h[:12])
            rec["content_hash"] = h
            n += 1
print("updated", n)
with open(p, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
