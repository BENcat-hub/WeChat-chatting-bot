import ctypes, sys
from ctypes import wintypes as W

u = ctypes.windll.user32
u.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
u.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
u.IsWindowVisible.argtypes = [W.HWND]
u.GetWindowRect.argtypes = [W.HWND, ctypes.POINTER(W.RECT)]

CLASSES = {}


@ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)
def cb(h, l):
    cls = ctypes.create_unicode_buffer(200)
    u.GetClassNameW(h, cls, 200)
    CLASSES.setdefault(cls.value, 0)
    CLASSES[cls.value] += 1
    return True


root = 7278236
pid = W.DWORD()
u.GetWindowThreadProcessId(root, ctypes.byref(pid))
print("wechat pid", pid.value, flush=True)
out = []


@ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)
def cb2(h, l):
    p2 = W.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(p2))
    if p2.value == pid.value:
        cls = ctypes.create_unicode_buffer(200)
        t = ctypes.create_unicode_buffer(200)
        u.GetClassNameW(h, cls, 200)
        u.GetWindowTextW(h, t, 200)
        rc = W.RECT()
        u.GetWindowRect(h, ctypes.byref(rc))
        out.append((int(h), cls.value, t.value, bool(u.IsWindowVisible(h)), (rc.left, rc.top, rc.right, rc.bottom)))
    return True


u.EnumWindows(cb2, 0)
for o in out:
    print(o, flush=True)
