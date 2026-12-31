import os
root = r"astrbot\data"
hits = []
for dp, dn, fns in os.walk(root):
    if any(x in dp.lower() for x in ("\\logs", "\\cache", "\\node_modules")): continue
    for fn in fns:
        if fn.lower().endswith((".db",".db-wal",".db-shm",".bin",".pt",".pth")): continue
        p = os.path.join(dp, fn)
        try:
            with open(p, "rb") as f: b = f.read()
            if "黎栀".encode("utf-8") in b or "黎栀".encode("utf-8-sig") in b:
                hits.append((os.path.getsize(p), p))
        except Exception: pass
for sz, p in sorted(hits, reverse=True)[:40]:
    print(sz, p)
