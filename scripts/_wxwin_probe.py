import ctypes, ctypes.wintypes as wt
u = ctypes.windll.user32
def info(h):
    cls = ctypes.create_unicode_buffer(256); ttl = ctypes.create_unicode_buffer(256)
    u.GetClassNameW(h, cls, 256); u.GetWindowTextW(h, ttl, 256)
    pid = wt.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    return cls.value, ttl.value, pid.value
h = u.WindowFromPoint(wt.POINT(1363, 357))
print('POINT(1363,357):', info(h))
rows = []
@ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(hwnd, lp):
    c, t, p = info(hwnd)
    if c.startswith('Qt') or '微信' in t or 'Weixin' in t or 'WeChat' in t:
        rows.append((hwnd, c, t, p, bool(u.IsWindowVisible(hwnd)), bool(u.IsIconic(hwnd))))
    return True
u.EnumWindows(cb, 0)
for r in rows[:10]:
    print('WIN', r)
