import ctypes
import ctypes.wintypes as wt
import time
import json
from pathlib import Path

u = ctypes.windll.user32
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

HWND = 854620
OUT = Path(__file__).resolve().parent.parent / "logs" / "_probe_search_popup.json"


def rect_of(h):
    r = wt.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    return [r.left, r.top, r.right, r.bottom]


def cls_of(h):
    c = ctypes.create_unicode_buffer(128)
    u.GetClassNameW(h, c, 128)
    return c.value


def title_of(h):
    c = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(h, c, 256)
    return c.value


def all_windows(pid):
    tops = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def cb(win, lp):
        p = wt.DWORD()
        u.GetWindowThreadProcessId(win, ctypes.byref(p))
        if p.value == pid:
            tops.append([win, cls_of(win), title_of(win), bool(u.IsWindowVisible(win)), rect_of(win)])
        return True

    u.EnumWindows(cb, 0)
    return tops


pid = wt.DWORD()
u.GetWindowThreadProcessId(HWND, ctypes.byref(pid))
pid = pid.value
log = {"pid": pid, "main": rect_of(HWND), "before": all_windows(pid)}

x, y = 813, 222
lp = (y << 16) | (x & 0xFFFF)
u.PostMessageW(HWND, 0x0201, 1, lp)
u.PostMessageW(HWND, 0x0202, 0, lp)
time.sleep(0.25)
for ch in "文件传输助手":
    u.PostMessageW(HWND, 0x0102, ord(ch), 1)
log["poll"] = []
for i in range(10):
    time.sleep(0.25)
    log["poll"].append([i, len(all_windows(pid)), all_windows(pid) if i in (0, 4, 9) else []])

# clear search box
u.PostMessageW(HWND, 0x0201, 1, lp)
u.PostMessageW(HWND, 0x0202, 0, lp)
time.sleep(0.15)
u.PostMessageW(HWND, 0x0100, 0x23, 0)
u.PostMessageW(HWND, 0x0101, 0x23, 0)
for _ in range(12):
    u.PostMessageW(HWND, 0x0100, 0x08, 0)
    u.PostMessageW(HWND, 0x0101, 0x08, 0)
    time.sleep(0.02)
OUT.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
print("done")
