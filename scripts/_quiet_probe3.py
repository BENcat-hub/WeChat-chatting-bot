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
    return (p.x, p.y)


def fg():
    h = int(user32.GetForegroundWindow() or 0)
    buf = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, buf, 256)
    return h, buf.value


def rect_of(hwnd):
    rc = (ctypes.c_long * 4)()
    user32.GetWindowRect(ctypes.c_void_p(hwnd), rc)
    return list(rc)


def main():
    cfg = wxui.config()
    hwnd = int(winmsg.find_root(cfg.get("window_title", "微信"), cfg.get("window_class_prefix")) or 0)
    rc = rect_of(hwnd)
    sb = wxui._search_box_point(cfg, rc)
    print("fg before", fg(), "cursor", cursor(), flush=True)
    print("popup before", wxui._find_search_popup(hwnd), flush=True)

    # 1) click vào render child
    child = 11668974
    winmsg.post_click(child, int(sb[0]), int(sb[1]))
    time.sleep(0.35)
    print("after click(child) fg", fg(), "cursor", cursor(), flush=True)

    # 2) post chars to root (Qt routes them to the focused widget)
    winmsg.post_chars(hwnd, "文件传输助手")
    time.sleep(0.9)
    print("after chars(root) fg", fg(), "cursor", cursor(), flush=True)
    p = wxui._find_search_popup(hwnd)
    print("popup after chars(root)", p, flush=True)

    # 3) if no popup yet, try chars to the child
    if not p[0]:
        winmsg.post_chars(child, "文件传输助手")
        time.sleep(0.9)
        p = wxui._find_search_popup(hwnd)
        print("popup after chars(child)", p, flush=True)
        print("fg", fg(), "cursor", cursor(), flush=True)

    # 4) report all top-level WeChat windows for diagnosis
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
    wins = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(w, l):
        p2 = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(w, ctypes.byref(p2))
        if p2.value == pid.value and user32.IsWindowVisible(w):
            buf = ctypes.create_unicode_buffer(128)
            cls = ctypes.create_unicode_buffer(128)
            user32.GetWindowTextW(w, buf, 128)
            user32.GetClassNameW(w, cls, 128)
            wins.append((int(w), buf.value, cls.value, rect_of(w)))
        return True

    user32.EnumWindows(cb, 0)
    for w in wins:
        print(" win", w, flush=True)


main()
