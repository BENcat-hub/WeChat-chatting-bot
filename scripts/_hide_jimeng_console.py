"""隐藏即梦服务控制台窗口：改启动脚本用 pythonw + 隐藏当前已在跑的窗口。"""

from __future__ import annotations

import ctypes
import shutil
import subprocess
import ctypes.wintypes as w
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
START_ALL = ROOT / "scripts/start-all.ps1"
OLD = "$jimengPy = Join-Path $root 'astrbot\\.venv\\Scripts\\python.exe'"
NEW = (
    "# 2026-11-26：用 pythonw（GUI 子系统）启动，否则 python.exe 必带一个黑色控制台窗口\n"
    "$jimengPy = Join-Path $root 'astrbot\\.venv\\Scripts\\pythonw.exe'\n"
    "if (-not (Test-Path $jimengPy)) { $jimengPy = Join-Path $root 'astrbot\\.venv\\Scripts\\python.exe' }"
)


def hide_console_of(title_part: str) -> list[int]:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    EnumProc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user32.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    user32.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
    user32.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
    hidden: list[int] = []

    def _cb(hwnd: int, _l: int) -> bool:
        buf = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(hwnd, buf, 512)
        if title_part.lower() in buf.value.lower():
            pid = w.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            user32.ShowWindow(hwnd, 0)  # SW_HIDE
            hidden.append(pid.value)
            print(f"已隐藏 hwnd={hwnd} pid={pid.value}")
            print(f"  title={buf.value[:100]}")
        return True

    user32.EnumWindows(EnumProc(_cb), 0)
    return hidden


def main() -> int:
    src = START_ALL.read_text("utf-8")
    if "pythonw.exe'" in src and "jimengPy" in src and "GUI 子系统" in src:
        print("start-all.ps1 已是 pythonw，跳过")
    else:
        if OLD not in src:
            print("找不到 $jimengPy 定义，需手工确认：")
            for line in src.splitlines():
                if "jimengPy" in line:
                    print("   ", line.strip())
        else:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            shutil.copyfile(START_ALL, START_ALL.with_suffix(f".ps1.bak-jimengw-{stamp}"))
            START_ALL.write_text(src.replace(OLD, NEW, 1), "utf-8")
            print("已改 start-all.ps1 → pythonw")
    hidden = hide_console_of("jimeng_image_server")
    if not hidden:
        hidden = hide_console_of("astrbot\\.venv\\Scripts\\python.exe")
    if not hidden:
        print("没有找到需要隐藏的窗口（可能已经关闭）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
