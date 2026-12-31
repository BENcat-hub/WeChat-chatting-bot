import ctypes
import ctypes.wintypes as wt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
u32 = ctypes.windll.user32
out = []


@ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(h, lp):
    n = u32.GetWindowTextLengthW(h)
    if n <= 0:
        return True
    buf = ctypes.create_unicode_buffer(n + 1)
    u32.GetWindowTextW(h, buf, n + 1)
    t = buf.value
    if "微信" in t or "Weixin" in t or "WeChat" in t:
        cn = ctypes.create_unicode_buffer(256)
        u32.GetClassNameW(h, cn, 256)
        rc = wt.RECT()
        u32.GetWindowRect(h, ctypes.byref(rc))
        pid = wt.DWORD(0)
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        out.append({"hwnd": int(h), "pid": pid.value, "class": cn.value, "title": t,
                    "visible": bool(u32.IsWindowVisible(h)), "iconic": bool(u32.IsIconic(h)),
                    "rect": [rc.left, rc.top, rc.right, rc.bottom]})
    return True


u32.EnumWindows(cb, 0)
(ROOT / "logs" / "win_probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print(json.dumps(out, ensure_ascii=False))
