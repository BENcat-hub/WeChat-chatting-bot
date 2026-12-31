import ctypes
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32

def proc_name(h):
    pid = ctypes.c_ulong()
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    hp = k32.OpenProcess(0x1000, False, pid.value)
    if not hp:
        return ""
    buf = ctypes.create_unicode_buffer(600)
    n = ctypes.c_ulong(600)
    k32.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(n))
    k32.CloseHandle(hp)
    return buf.value.rsplit("\\", 1)[-1]

rows = []
CB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
def cb(h, lp):
    name = proc_name(h)
    if name.lower() == "weixin.exe":
        cls = ctypes.create_unicode_buffer(256); u32.GetClassNameW(h, cls, 256)
        t = ctypes.create_unicode_buffer(256); u32.GetWindowTextW(h, t, 256)
        rc = ctypes.wintypes.RECT() if hasattr(ctypes, "wintypes") else None
        import ctypes.wintypes as wt
        rc = wt.RECT(); u32.GetWindowRect(h, ctypes.byref(rc))
        rows.append({
            "hwnd": int(h), "class": cls.value, "title": t.value,
            "visible": bool(u32.IsWindowVisible(h)), "iconic": bool(u32.IsIconic(h)),
            "rect": [rc.left, rc.top, rc.right, rc.bottom],
            "style": hex(u32.GetWindowLongW(h, -16) & 0xFFFFFFFF),
        })
    return True
u32.EnumWindows(CB(cb), 0)
(ROOT / "logs" / "wx_windows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")
