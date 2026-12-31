"""找出标题含 astrbot\\.venv 的控制台窗口，报告其 pid 与进程状态。"""

from __future__ import annotations

import ctypes
import ctypes.wintypes as w

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

EnumWindowsProc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
user32.EnumWindows.argtypes = [EnumWindowsProc, w.LPARAM]
user32.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
user32.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
user32.IsWindowVisible.argtypes = [w.HWND]
user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]

found: list[tuple[int, str, str, int, bool]] = []


def _cb(hwnd: int, _lparam: int) -> bool:
    if not user32.IsWindowVisible(hwnd):
        return True
    buf = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(hwnd, buf, 512)
    title = buf.value
    cls = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, cls, 256)
    pid = w.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    low = title.lower()
    if "python" in low or "astrbot" in low:
        alive = False
        h = kernel32.OpenProcess(0x1000, False, pid.value)
        if h:
            alive = True
            kernel32.CloseHandle(h)
        found.append((hwnd, title, cls.value, pid.value, alive))
    return True


def main() -> int:
    user32.EnumWindows(EnumWindowsProc(_cb), 0)
    if not found:
        print("没有找到标题含 python/astrbot 的可见窗口")
        return 0
    for hwnd, title, cls, pid, alive in found:
        print(f"hwnd={hwnd} pid={pid} {'存活' if alive else '已退出'} class={cls}")
        print(f"  title={title[:110]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
