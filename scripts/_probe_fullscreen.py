import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import winio  # noqa: E402
import wxui  # noqa: E402

out = {}
p = str(ROOT / "logs" / "fullscreen_now.png")
try:
    winio.grab([0, 0, 3840, 2160], p)
    out["grabbed"] = p
    res = wxui.ocr_lines(p)
    out["ocr_ok"] = bool(res.get("ok"))
    out["lines"] = [l.get("text") for l in (res.get("lines") or [])][:40]
except Exception as exc:  # noqa: BLE001
    out["err"] = repr(exc)
(ROOT / "logs" / "fullscreen_now.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
