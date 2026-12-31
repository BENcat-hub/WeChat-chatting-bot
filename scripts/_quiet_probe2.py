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
    return (h, buf.value)


def enum_children(hwnd):
    out = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, l):
        out.append(int(h))
        return True

    user32.EnumChildWindows(ctypes.c_void_p(hwnd), cb, 0)
    return out


def rect_of(hwnd):
    r = ctypes.wintypes
    rc = (ctypes.c_long * 4)()
    user32.GetWindowRect(ctypes.c_void_p(hwnd), rc)
    return list(rc)


def main():
    cfg = wxui.config()
    hwnd = int(winmsg.find_root(cfg.get("window_title", "微信"), cfg.get("window_class_prefix")) or 0)
    print("root", hwnd, rect_of(hwnd), flush=True)
    kids = enum_children(hwnd)
    for k in kids:
        print(" child", k, winmsg.win_class(k), rect_of(k), "visible", bool(user32.IsWindowVisible(k)), flush=True)

    # 1) restore focus to the DSH window if we stole it
    prev = 199030
    try:
        user32.ShowWindow(prev, 9)
        user32.SetForegroundWindow(prev)
    except Exception as exc:
        print("restore err", exc, flush=True)
    time.sleep(0.4)
    print("after restore fg", fg(), flush=True)

    # 2) post click to the render child instead of root
    target = 0
    for k in kids:
        if "MMUIRender" in winmsg.win_class(k):
            target = k
            break
    if not target:
        target = hwnd
    rc = rect_of(hwnd)
    sb = wxui._search_box_point(cfg, rc)
    print("click via child", target, "at", sb, "fg before", fg(), "cursor", cursor(), flush=True)
    ok = winmsg.post_click(target, int(sb[0]), int(sb[1]))
    time.sleep(0.4)
    print("post_click", ok, "fg after", fg(), "cursor", cursor(), flush=True)
    time.sleep(0.6)
    print("fg later", fg(), flush=True)


main()
