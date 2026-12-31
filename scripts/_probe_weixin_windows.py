import ctypes
import ctypes.wintypes as wt
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out = subprocess.run(["tasklist", "/fi", "imagename eq Weixin.exe", "/fo", "csv", "/nh"],
                     capture_output=True, text=True, errors="replace").stdout
pids = set()
for line in out.splitlines():
    parts = [p.strip('"') for p in line.split('","')]
    if len(parts) > 1 and parts[1].strip().isdigit():
        pids.add(int(parts[1]))
u32 = ctypes.windll.user32
res = []

@ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
def cb(h, lp):
    pid = wt.DWORD(0)
    u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
    if pid.value in pids:
        n = u32.GetWindowTextLengthW(h)
        buf = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(h, buf, n + 1)
        cn = ctypes.create_unicode_buffer(256)
        u32.GetClassNameW(h, cn, 256)
        rc = wt.RECT()
        u32.GetWindowRect(h, ctypes.byref(rc))
        res.append({"hwnd": int(h), "pid": pid.value, "cls": cn.value, "title": buf.value[:30],
                    "visible": bool(u32.IsWindowVisible(h)), "iconic": bool(u32.IsIconic(h)),
                    "rect": [rc.left, rc.top, rc.right, rc.bottom]})
    return True

u32.EnumWindows(cb, 0)
data = {"pids": sorted(pids), "windows": res}
(ROOT / "logs" / "weixin_windows.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
print(len(res), "windows")
