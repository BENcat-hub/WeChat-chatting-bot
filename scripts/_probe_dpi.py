import ctypes
import ctypes.wintypes as wt

u32 = ctypes.windll.user32
shcore = ctypes.windll.shcore
print("before awareness")
try:
    v = ctypes.c_int(0)
    shcore.GetProcessDpiAwareness(None, ctypes.byref(v))
    print("  GetProcessDpiAwareness:", v.value)
except Exception as e:
    print("  err", e)
print("  screen", u32.GetSystemMetrics(0), u32.GetSystemMetrics(1))
try:
    hr = shcore.SetProcessDpiAwareness(2)
    print("  SetProcessDpiAwareness(2) hr", hr)
except Exception as e:
    print("  set err", e)
try:
    v = ctypes.c_int(0)
    shcore.GetProcessDpiAwareness(None, ctypes.byref(v))
    print("  after:", v.value)
except Exception as e:
    print("  err2", e)
print("  screen", u32.GetSystemMetrics(0), u32.GetSystemMetrics(1))
h = 854620
rc = wt.RECT()
u32.GetWindowRect(h, ctypes.byref(rc))
print("  rect", rc.left, rc.top, rc.right, rc.bottom)
