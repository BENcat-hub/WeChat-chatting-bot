import ctypes
import ctypes.wintypes as wt
import json

u32 = ctypes.windll.user32
dwm = ctypes.windll.dwmapi
hwnd = 854620


class WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [("length", wt.UINT), ("flags", wt.UINT), ("showCmd", wt.UINT),
                ("ptMinPosition", wt.POINT), ("ptMaxPosition", wt.POINT),
                ("rcNormalPosition", wt.RECT)]


def placement(h):
    wp = WINDOWPLACEMENT()
    wp.length = ctypes.sizeof(wp)
    u32.GetWindowPlacement(h, ctypes.byref(wp))
    return {"showCmd": wp.showCmd, "flags": wp.flags,
            "normal": [wp.rcNormalPosition.left, wp.rcNormalPosition.top,
                       wp.rcNormalPosition.right, wp.rcNormalPosition.bottom]}


def rect(h):
    rc = wt.RECT()
    u32.GetWindowRect(h, ctypes.byref(rc))
    return [rc.left, rc.top, rc.right, rc.bottom]


def cloaked(h):
    v = wt.DWORD(0)
    try:
        dwm.DwmGetWindowAttribute(wt.HWND(h), 14, ctypes.byref(v), 4)
    except Exception:
        pass
    return v.value


print("isIconic", bool(u32.IsIconic(hwnd)), "isVisible", bool(u32.IsWindowVisible(hwnd)))
print("style", hex(u32.GetWindowLongW(hwnd, -16) & 0xFFFFFFFF))
print("exstyle", hex(u32.GetWindowLongW(hwnd, -20) & 0xFFFFFFFF))
print("placement", placement(hwnd))
print("rect", rect(hwnd))
print("cloaked", cloaked(hwnd))

# try restoring via SetWindowPlacement with SW_SHOWNOACTIVATE
wp = WINDOWPLACEMENT()
wp.length = ctypes.sizeof(wp)
u32.GetWindowPlacement(hwnd, ctypes.byref(wp))
print("orig showCmd", wp.showCmd)
sw, sh = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
wp.rcNormalPosition.left = max(0, (sw - 1544) // 2)
wp.rcNormalPosition.top = max(0, (sh - 1122) // 3)
wp.rcNormalPosition.right = wp.rcNormalPosition.left + 1544
wp.rcNormalPosition.bottom = wp.rcNormalPosition.top + 1122
wp.showCmd = 4  # SW_SHOWNOACTIVATE
ok = u32.SetWindowPlacement(hwnd, ctypes.byref(wp))
print("SetWindowPlacement", ok, "err", ctypes.get_last_error())
import time
time.sleep(0.5)
print("after iconic", bool(u32.IsIconic(hwnd)), "rect", rect(hwnd), "cloaked", cloaked(hwnd))
print("fg", u32.GetForegroundWindow())
