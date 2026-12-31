import sys, os, time, ctypes, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(str(HERE.parent))

import wxui  # noqa: E402
import winmsg  # noqa: E402
import winio  # noqa: E402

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


def main():
    cfg = wxui.config()
    hwnd = int(winmsg.find_root(cfg.get("window_title", "微信"), cfg.get("window_class_prefix")) or 0)
    rect = winmsg.window_rect(hwnd) if hasattr(winmsg, "window_rect") else None
    if not rect:
        rect = ctypes.wintypes
        rect = wxui.window_rect(hwnd)
    rect = list(rect)
    print("hwnd", hwnd, "rect", rect, flush=True)
    print("before fg", fg(), "cursor", cursor(), flush=True)

    sb = wxui._search_box_point(cfg, rect)
    print("search point", sb, flush=True)
    ok = winmsg.post_click(hwnd, int(sb[0]), int(sb[1]))
    print("post_click ->", ok, flush=True)
    time.sleep(0.35)
    print("after click fg", fg(), "cursor", cursor(), flush=True)
    winmsg.post_chars(hwnd, "文件传输助手")
    time.sleep(0.9)
    print("after chars fg", fg(), "cursor", cursor(), flush=True)

    # capture: same route as wxui shot (flash allowed for this probe)
    region = [rect[0] + int(cfg.get("sidebar_capture_x_offset", 90)),
              rect[1] + int(cfg.get("search_results_y_offset_px", 100)),
              rect[0] + int(cfg.get("sidebar_capture_x2_offset", 560)),
              rect[1] + 700]
    png = os.path.join("logs", "wmcp", "quiet-probe-%d.png" % time.time())
    os.makedirs(os.path.dirname(png), exist_ok=True)
    _okv, _rv = wxui._ensure_visible_no_focus(hwnd)
    got = None
    try:
        res = winmsg.capture(hwnd, png + ".full.png", None)
        print("printwindow", res, flush=True)
    except Exception as exc:
        print("printwindow failed:", exc, flush=True)
    try:
        got = winio.grab(region, png)
    except Exception as exc:
        print("grab failed:", exc, flush=True)
    print("grab ->", got, flush=True)
    if got:
        r = wxui.ocr_lines(got)
        texts = [l["text"] for l in (r.get("lines") or [])][:25]
        print("ocr texts:", texts, flush=True)
    print("after fg", fg(), "cursor", cursor(), flush=True)


main()
