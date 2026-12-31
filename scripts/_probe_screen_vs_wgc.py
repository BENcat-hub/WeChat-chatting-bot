import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402
import winio  # noqa: E402
import winmsg  # noqa: E402

cfg = wxui.config()
h = wxui.find_wechat(cfg)
out = {"hwnd": h}
rect = wxui.window_rect(h)
out["rect"] = list(rect)
wgc = ROOT / "logs" / "probe_wgc_now.png"
scr = ROOT / "logs" / "probe_screen_now.png"
try:
    r1 = winmsg.capture_wgc(h, str(wgc))
    out["wgc"] = {k: r1.get(k) for k in ("w", "h", "mean", "std")}
except Exception as exc:  # noqa: BLE001
    out["wgc_err"] = repr(exc)
try:
    r2 = winio.grab(list(rect), str(scr))
    out["screen"] = {k: r2.get(k) for k in ("w", "h", "mean", "std")} if isinstance(r2, dict) else str(r2)
except Exception as exc:  # noqa: BLE001
    out["screen_err"] = repr(exc)
(ROOT / "logs" / "screen_vs_wgc.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
