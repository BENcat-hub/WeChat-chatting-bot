"""把微信窗口临时顶到最上层（发送救急），或用 --off 撤掉置顶。

跨进程改 z-order 需要 High（中完整性会被 UIPI 拦），所以由提权启动器调起。
"""
import ctypes
import ctypes.wintypes as wt
import io
import sys
import time

u = ctypes.windll.user32
WX_TITLE = "微信"


def rect(h):
    r = wt.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    return (r.left, r.top, r.right, r.bottom)


def rootinfo(h):
    cls = ctypes.create_unicode_buffer(256)
    ttl = ctypes.create_unicode_buffer(256)
    u.GetClassNameW(h, cls, 256)
    u.GetWindowTextW(h, ttl, 256)
    pid = wt.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    return cls.value, ttl.value, pid.value


def find_wechat():
    hits = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, lp):
        cls, ttl, pid = rootinfo(hwnd)
        if cls.startswith("Qt") and ttl == WX_TITLE and u.IsWindowVisible(hwnd):
            hits.append(hwnd)
        return True

    u.EnumWindows(cb, 0)
    return hits[0] if hits else 0


def is_topmost(h):
    GWL_EXSTYLE = -20
    WS_EX_TOPMOST = 0x00000008
    return bool(u.GetWindowLongW(h, GWL_EXSTYLE) & WS_EX_TOPMOST)


def main():
    off = "--off" in sys.argv
    h = find_wechat()
    out = ["elevated=%s" % bool(ctypes.windll.shell32.IsUserAnAdmin()), "hwnd=%s title=%s" % (h, WX_TITLE)]
    if not h:
        out.append("微信窗口未找到（可能收在托盘）")
    else:
        out.append("before: topmost=%s rect=%s" % (is_topmost(h), rect(h)))
        SWP_NOMOVE, SWP_NOSIZE, SWP_NOACTIVATE = 0x0002, 0x0001, 0x0010
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
        target = -2 if off else -1          # HWND_NOTOPMOST / HWND_TOPMOST
        ok = u.SetWindowPos(h, ctypes.c_void_p(target), 0, 0, 0, 0, flags)
        time.sleep(0.5)
        out.append("SetWindowPos(%s) -> %s  after: topmost=%s"
                   % ("NOTOPMOST" if off else "TOPMOST", ok, is_topmost(h)))
    io.open("logs/_wx_topmost.out", "w", encoding="utf-8").write("\n".join(out))


main()
