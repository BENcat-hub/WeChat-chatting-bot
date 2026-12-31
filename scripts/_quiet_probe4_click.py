import sys, os, time, ctypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(str(HERE.parent))

import wxui  # noqa: E402
import winmsg  # noqa: E402

user32 = ctypes.windll.user32


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def cursor():
    p = POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def fg():
    h = int(user32.GetForegroundWindow() or 0)
    b = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, b, 256)
    return h, b.value


def main():
    x = int(sys.argv[1]); y = int(sys.argv[2]); mode = sys.argv[3] if len(sys.argv) > 3 else "child"
    hwnd = int(winmsg.find_root("微信", None) or 0)
    kid = 11668974
    target = kid if mode == "child" else hwnd
    print("fg before", fg(), "cursor", cursor(), "target", target, "at", x, y, flush=True)
    ok = winmsg.post_click(target, x, y)
    time.sleep(0.6)
    print("post_click", ok, "fg after", fg(), "cursor", cursor(), flush=True)


main()
