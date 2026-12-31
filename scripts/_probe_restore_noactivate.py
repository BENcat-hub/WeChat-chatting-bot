import ctypes
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402

u32 = ctypes.windll.user32
cfg = wxui.config()
h = wxui.find_wechat(cfg)
out = {"hwnd": h}
if h:
    def state():
        return {
            "iconic": bool(u32.IsIconic(h)),
            "visible": bool(u32.IsWindowVisible(h)),
            "fg": int(u32.GetForegroundWindow()),
            "rect": list(wxui.window_rect(h)),
        }
    out["before"] = state()
    if u32.IsIconic(h):
        u32.ShowWindow(h, 4)  # SW_SHOWNOACTIVATE
        time.sleep(0.8)
    out["after_restore_noactivate"] = state()
(ROOT / "logs" / "probe_restore.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
