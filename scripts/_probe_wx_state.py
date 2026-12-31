import ctypes
import ctypes.wintypes as wt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402

u32 = ctypes.windll.user32
dwm = ctypes.windll.dwmapi
cfg = wxui.config()
h = wxui.find_wechat(cfg)
out = {"hwnd": h}
if h:
    rc = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(rc))
    cloaked = ctypes.c_int(0)
    hr = dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(cloaked), 4)  # DWMWA_CLOAKED
    wp = ctypes.create_string_buffer(64)
    u32.GetWindowPlacement(h, wp)
    showCmd = int.from_bytes(wp[8:12], "little")
    out.update({
        "rect": [rc.left, rc.top, rc.right, rc.bottom],
        "visible": bool(u32.IsWindowVisible(h)),
        "iconic": bool(u32.IsIconic(h)),
        "enabled": bool(u32.IsWindowEnabled(h)),
        "cloaked_hr": hr, "cloaked": cloaked.value,
        "style": hex(u32.GetWindowLongW(h, -16) & 0xFFFFFFFF),
        "exstyle": hex(u32.GetWindowLongW(h, -20) & 0xFFFFFFFF),
        "show_cmd": showCmd,
        "fg": int(u32.GetForegroundWindow()),
        "dpi": u32.GetDpiForWindow(h),
    })
(ROOT / "logs" / "wx_state.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
