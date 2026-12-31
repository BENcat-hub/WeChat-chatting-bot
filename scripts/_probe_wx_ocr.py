import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402

cfg = wxui.config()
hwnd, rect, why = wxui.ensure_window_nofocus(cfg)
out = {"hwnd": hwnd, "rect": rect, "why": why}
if hwnd:
    lines, meta = wxui.ocr_region(cfg, hwnd, rect, tuple(rect), "full")
    out["meta"] = {k: v for k, v in meta.items() if k != "full"}
    out["lines"] = [{"text": l["text"], "x": round(l["x"]), "y": round(l["y"]),
                     "w": round(l["w"]), "h": round(l["h"])} for l in lines]
(ROOT / "logs" / "wx_ocr_probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
