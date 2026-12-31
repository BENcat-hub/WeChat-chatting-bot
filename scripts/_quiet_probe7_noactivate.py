import sys, os, time, ctypes
from pathlib import Path
from ctypes import wintypes as W

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(str(HERE.parent))

import wxui  # noqa: E402
import winmsg  # noqa: E402

user32 = ctypes.windll.user32
GetWindowLongPtr = user32.GetWindowLongPtrW
GetWindowLongPtr.argtypes = [W.HWND, ctypes.c_int]
GetWindowLongPtr.restype = ctypes.c_ssize_t
SetWindowLongPtr = user32.SetWindowLongPtrW
SetWindowLongPtr.argtypes = [W.HWND, ctypes.c_int, ctypes.c_ssize_t]
SetWindowLongPtr.restype = ctypes.c_ssize_t
GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000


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
    st = GetWindowLongPtr(hwnd, GWL_EXSTYLE)
    print("exstyle=%#x noactivate=%s" % (st, bool(st & WS_EX_NOACTIVATE)), flush=True)
    print("fg before", fg(), flush=True)

    # wait until idle so the Window's foreground lock has expired (simulating no user input)
    time.sleep(5.0)
    print("fg after idle", fg(), flush=True)

    SetWindowLongPtr(hwnd, GWL_EXSTYLE, st | WS_EX_NOACTIVATE)
    time.sleep(0.2)
    winmsg.post_click(hwnd, int(sb[0]), int(sb[1]))
    time.sleep(0.4)
    print("fg after click (NOACTIVATE)", fg(), flush=True)
    winmsg.post_chars(hwnd, "文件传输助手")
    time.sleep(0.9)
    print("fg after chars", fg(), flush=True)
    print("popup:", wxui._find_search_popup(hwnd), flush=True)
    SetWindowLongPtr(hwnd, GWL_EXSTYLE, st)
    print("exstyle restored to %#x" % GetWindowLongPtr(hwnd, GWL_EXSTYLE), flush=True)


main()
