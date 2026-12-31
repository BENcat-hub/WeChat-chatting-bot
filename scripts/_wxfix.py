import ctypes, ctypes.wintypes as wt, time
u = ctypes.windll.user32
GA_ROOT = 2
def rect(h):
    r = wt.RECT(); u.GetWindowRect(h, ctypes.byref(r)); return (r.left, r.top, r.right, r.bottom)
def info(h):
    cls = ctypes.create_unicode_buffer(256); ttl = ctypes.create_unicode_buffer(256)
    u.GetClassNameW(h, cls, 256); u.GetWindowTextW(h, ttl, 256)
    pid = wt.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    return cls.value, ttl.value, pid.value
def probe(x, y):
    h = u.WindowFromPoint(wt.POINT(x, y))
    root = u.GetAncestor(h, GA_ROOT)
    return (h, info(h), root, info(root), rect(root) if root else None)
WX = 1442290
print('wx rect before:', rect(WX), info(WX))
p = probe(1363, 357); print('cover before:', p[1], 'root=', p[3], p[4])
# 1) try keeping WeChat topmost
u.SetWindowPos(WX, ctypes.c_void_p(-1), 0,0,0,0, 0x0001 | 0x0002 | 0x0040)  # SWP_NOSIZE|SWP_NOMOVE|SWP_SHOWWINDOW
time.sleep(0.6)
p2 = probe(1363, 357); print('cover after topmost:', p2[1], p2[3])
ok = p2[3][2] == 42532
if not ok:
    # 2) move WeChat left/down to a place the Chromium window does not cover
    cr = p[4] or (0,0,1920,1080)
    wr = rect(WX); w, hgt = wr[2]-wr[0], wr[3]-wr[1]
    cand = [(cr[2], cr[1]), (0, cr[3]), (0, 0)]
    for x, y in cand:
        u.SetWindowPos(WX, ctypes.c_void_p(-1), x, y, w, hgt, 0x0002 | 0x0040)
        time.sleep(0.5)
        q = probe(x + 400, y + 120)
        print('moved to', (x, y), '-> probe', q[1], q[3])
        if q[3][2] == 42532:
            ok = True; break
print('FINAL ok=', ok, 'wx rect now:', rect(WX))
