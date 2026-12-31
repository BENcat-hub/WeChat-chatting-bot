import ctypes
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402

u32 = ctypes.windll.user32
cfg = wxui.config()
h = wxui.find_wechat(cfg)
out = {"hwnd": h}
if h:
    sw, sh = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
    out["screen"] = [sw, sh]
    out["fg_before"] = int(u32.GetForegroundWindow())
    out["rect_before"] = list(wxui.window_rect(h))
    r = wxui.window_rect(h)
    w = max(900, min(1544, sw - 80))
    hh = max(600, min(1122, sh - 80))
    x = max(20, (sw - w) // 2)
    y = max(20, (sh - hh) // 2)
    # SWP_NOZORDER | SWP_NOACTIVATE
    u32.SetWindowPos(h, 0, int(x), int(y), int(w), int(hh), 0x0004 | 0x0010)
    out["rect_after"] = list(wxui.window_rect(h))
    out["fg_after"] = int(u32.GetForegroundWindow())
(ROOT / "logs" / "fix_wx_window.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
