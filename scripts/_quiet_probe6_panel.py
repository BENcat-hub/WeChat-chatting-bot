import sys, os, time, ctypes
from pathlib import Path
from ctypes import wintypes as W

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(str(HERE.parent))

import wxui  # noqa: E402
import winmsg  # noqa: E402

user32 = ctypes.windll.user32


def fg():
    h = int(user32.GetForegroundWindow() or 0)
    b = ctypes.create_unicode_buffer(256)
    user32.GetWindowTextW(h, b, 256)
    return h, b.value


def watch_panel(hwnd, n=12, step=0.25):
    seen = []
    for i in range(n):
        p = wxui._find_search_popup(hwnd)
        if p[0]:
            seen.append((round(i * step, 2), p))
        time.sleep(step)
    return seen


def main():
    cfg = wxui.config()
    hwnd = int(winmsg.find_root("微信", None) or 0)
    rc = list(wxui.window_rect(hwnd))
    sb = wxui._search_box_point(cfg, rc)
    print("fg", fg(), "search pt", sb, flush=True)
    # clear old text first: select all + delete via WM_CHAR path is hard; just click the X?
    winmsg.post_click(hwnd, int(sb[0]), int(sb[1]))
    time.sleep(0.3)
    print("fg after click", fg(), flush=True)
    winmsg.post_chars(hwnd, "文件传输助手")
    print("chars posted", flush=True)
    seen = watch_panel(hwnd, 12, 0.25)
    print("panel seen:", seen, flush=True)
    print("fg end", fg(), flush=True)

    # try pressing Down arrow then check panel
    winmsg.post_key(hwnd, 0x28)  # VK_DOWN
    time.sleep(0.4)
    print("after down panel:", wxui._find_search_popup(hwnd), flush=True)


main()
