import json, io
from pathlib import Path
import zstandard as zstd

p = Path(r"C:\Users\Administrator.DESKTOP-LD9CS9H\.dsh\sessions\--C-Users-Administrator.DESKTOP-LD9CS9H-Documents-deepseek-harness-default-workspace--\session-d8e8c598-438f-4c5e-a5a9-02de378be6e9\session.v4.jsonl.zstd")
dctx = zstd.ZstdDecompressor()
with open(p, "rb") as fh:
    with dctx.stream_reader(fh, read_across_frames=True) as r:
        txt = io.TextIOWrapper(r, encoding="utf-8", errors="replace").read()

def walk(o, out):
    if isinstance(o, dict):
        role = o.get("role")
        if role is None and isinstance(o.get("message"), dict):
            role = o["message"].get("role")
        if role in ("user", "assistant"):
            c = o.get("content")
            if c is None and isinstance(o.get("message"), dict):
                c = o["message"].get("content")
            if isinstance(c, list):
                c = " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
            if c:
                out.append((role, str(c).strip()))
        for v in o.values():
            if isinstance(v, (dict, list)):
                walk(v, out)
    elif isinstance(o, list):
        for v in o:
            walk(v, out)

msgs = []
for ln in txt.splitlines():
    try:
        o = json.loads(ln)
    except Exception:
        continue
    walk(o, msgs)
seen = set()
uniq = []
for role, s in msgs:
    k = (role, s[:80])
    if k in seen:
        continue
    seen.add(k)
    uniq.append((role, s))
print("total", len(uniq))
for role, s in uniq[-10:]:
    print("==", role, s[:400].replace("\n", " "))
