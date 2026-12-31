import json
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402

OUT = ROOT / "logs" / "_probe_send.json"
out = {}
try:
    cfg = wxui.config()
    t0 = time.time()
    res = wxui.send(cfg, "文件传输助手", "后台重写自测-2122", commit=True)
    out = {"res": res, "secs": round(time.time() - t0, 2)}
except Exception:
    out = {"error": traceback.format_exc()}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), "utf-8")
print("done")

