import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402

cfg = wxui.config()
cfg["locate_sidebar_fallback"] = True
out = {}
try:
    hwnd, rect, why = wxui.ensure_window_nofocus(cfg)
    out["hwnd"] = hwnd
    out["rect"] = rect
    out["why"] = why
    plan = {}
    t0 = time.time()
    ok = wxui.open_chat(cfg, hwnd, rect, "文件传输助手", plan)
    out["ok"] = bool(ok)
    out["secs"] = round(time.time() - t0, 2)
    out["plan"] = plan
    # sidebar OCR rows for diagnosis
    reg = wxui._regions(cfg, rect)["sidebar"]
    lines, meta = wxui.ocr_region(cfg, hwnd, rect, reg, "sidebar")
    rows = wxui._rows_from_lines(lines)
    out["sidebar_region"] = list(reg)
    out["sidebar_rows"] = [r["text"][:40] for r in rows[:20]]
    out["best"] = (wxui._best_row(rows, wxui.target_keys(cfg, "文件传输助手")) or {}).get("text")
except Exception as exc:
    import traceback
    out["error"] = traceback.format_exc()
(ROOT / "logs" / "_probe_open.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print("done")
