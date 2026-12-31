import ctypes
import time
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))

import winmsg  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "logs" / "wgc-probe2.png"

u32 = ctypes.windll.user32
tid = ctypes.windll.kernel32.GetCurrentThreadId()
fg_window = u32.GetForegroundWindow()
fg_proc = None

hwnd = None
def enum(h, lparam):
    global hwnd
    buf = ctypes.create_unicode_buffer(256)
    u32.GetWindowTextW(h, buf, 256)
    if buf.value == "微信":
        hwnd = h
        return False
    return True

CB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
u32.EnumWindows(CB(enum), 0)

lines = []

def out(s):
    lines.append(str(s))

out("fg_before=%s" % fg_window)
out("wechat_hwnd=%s" % hwnd)
if not hwnd:
    out("no wechat")
else:
    try:
        t0 = time.time()
        r = winmsg.capture_wgc(hwnd, str(OUT))
        out("wgc=%s elapsed=%.2f" % (r, time.time() - t0))
    except Exception as exc:
        out("wgc_failed=%r" % (exc,))
    out("fg_after=%s" % u32.GetForegroundWindow())

(ROOT / "logs" / "wgc-probe2.txt").write_text("\n".join(lines), "utf-8")
