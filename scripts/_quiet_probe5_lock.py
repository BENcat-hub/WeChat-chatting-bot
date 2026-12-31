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
    cfg = wxui.config()
    hwnd = int(winmsg.find_root("微信", None) or 0)
    rc = list(wxui.window_rect(hwnd))
    sb = wxui._search_box_point(cfg, rc)
    print("fg before", fg(), "cursor", cursor(), flush=True)
    locked = bool(user32.LockSetForegroundWindow(1))
    print("LockSetForegroundWindow ->", locked, flush=True)
    winmsg.post_click(hwnd, int(sb[0]), int(sb[1]))
    time.sleep(0.4)
    print("after click fg", fg(), "cursor", cursor(), flush=True)
    winmsg.post_chars(hwnd, "文件传输助手")
    time.sleep(0.8)
    print("after chars fg", fg(), "cursor", cursor(), flush=True)
    p = wxui._find_search_popup(hwnd)
    print("popup", p, flush=True)
    if locked:
        user32.LockSetForegroundWindow(2)
        print("unlock sent", flush=True)


main()
