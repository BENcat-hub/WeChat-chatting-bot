import ctypes
from ctypes import wintypes as W

u = ctypes.windll.user32
g = ctypes.windll.gdi32
u.GetDC.restype = W.HDC
u.GetDC.argtypes = [W.HWND]
g.CreateCompatibleDC.restype = W.HDC
g.CreateCompatibleDC.argtypes = [W.HDC]
g.CreateCompatibleBitmap.restype = W.HBITMAP
g.CreateCompatibleBitmap.argtypes = [W.HDC, ctypes.c_int, ctypes.c_int]
g.SelectObject.restype = W.HGDIOBJ
g.SelectObject.argtypes = [W.HDC, W.HGDIOBJ]
u.PrintWindow.argtypes = [W.HWND, W.HDC, ctypes.c_uint]
u.PrintWindow.restype = W.BOOL
u.GetWindowRect.argtypes = [W.HWND, ctypes.POINTER(W.RECT)]
g.GetDIBits.argtypes = [W.HDC, W.HBITMAP, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]
g.GetDIBits.restype = ctypes.c_int


class BMI(ctypes.Structure):
    _fields_ = [('biSize', W.DWORD), ('biWidth', W.LONG), ('biHeight', W.LONG),
                ('biPlanes', W.WORD), ('biBitCount', W.WORD), ('biCompression', W.DWORD),
                ('biSizeImage', W.DWORD), ('biXPelsPerMeter', W.LONG), ('biYPelsPerMeter', W.LONG),
                ('biClrUsed', W.DWORD), ('biClrImportant', W.DWORD)]


for hwnd in (7278236, 11668974):
    r = W.RECT()
    okr = u.GetWindowRect(hwnd, ctypes.byref(r))
    print('rect', okr, r.left, r.top, r.right, r.bottom, flush=True)
    w, h = r.right - r.left, r.bottom - r.top
    if w <= 0 or h <= 0:
        continue
    dc = u.GetDC(None)
    mdc = g.CreateCompatibleDC(dc)
    bmp = g.CreateCompatibleBitmap(dc, w, h)
    g.SelectObject(mdc, bmp)
    ok = u.PrintWindow(hwnd, mdc, 2)
    bmi = BMI()
    bmi.biSize = 40
    bmi.biWidth = w
    bmi.biHeight = -h
    bmi.biPlanes = 1
    bmi.biBitCount = 32
    buf = ctypes.create_string_buffer(w * h * 4)
    got = g.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bmi), 0)
    raw = buf.raw
    nz = sum(1 for i in range(0, min(len(raw), 400000), 4) if raw[i:i + 3] != b'\0\0\0')
    print(hwnd, 'w,h', w, h, 'PrintWindow->', ok, 'got', got, 'nonzero', nz, flush=True)
