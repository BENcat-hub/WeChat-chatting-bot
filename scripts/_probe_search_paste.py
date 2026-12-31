import ctypes
import sys
import time
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402
import winmsg  # noqa: E402

cf = ctypes.windll.kernel32
u = ctypes.windll.user32
u32 = ctypes.windll.user32


def set_clip(text):
    import ctypes.wintypes as wt
    cf.GlobalAlloc.argtypes = [wt.UINT, ctypes.c_size_t]
    cf.GlobalAlloc.restype = wt.HGLOBAL
    cf.GlobalLock.argtypes = [wt.HGLOBAL]
    cf.GlobalLock.restype = wt.LPVOID
    cf.GlobalUnlock.argtypes = [wt.HGLOBAL]
    u.SetClipboardData.argtypes = [wt.UINT, wt.HANDLE]
    u.SetClipboardData.restype = wt.HANDLE
    GMEM_MOVEABLE = 0x0002
    u.OpenClipboard(0)
    u.EmptyClipboard()
    data = ctypes.create_unicode_buffer(text)
    size = ctypes.sizeof(data)
    h = cf.GlobalAlloc(GMEM_MOVEABLE, size)
    p = cf.GlobalLock(h)
    ctypes.memmove(p, data, size)
    cf.GlobalUnlock(h)
    u.SetClipboardData(13, h)  # CF_UNICODETEXT
    u.CloseClipboard()


cfg = wxui.config()
out = {}
try:
    hwnd, rect, why = wxui.ensure_window_nofocus(cfg)
    out = {"hwnd": hwnd, "rect": rect, "why": why}
    x = int(rect[0] + cfg.get("search_box_x_px", 300))
    y = int(rect[1] + cfg.get("search_box_y_px", 105))

    set_clip("文件传输助手")
    winmsg.post_click(hwnd, x, y)
    time.sleep(0.25)
    winmsg.post_msg(hwnd, 0x0302, 0, 0)  # WM_PASTE
    time.sleep(1.2)
    lines, meta = wxui.ocr_region(cfg, hwnd, rect, tuple(rect), "full")
    out["lines"] = [{"text": l["text"], "x": round(l["x"]), "y": round(l["y"])} for l in lines]
    out["meta"] = {k: v for k, v in meta.items() if k != "full"}

    # cleanup: clear search box
    winmsg.post_click(hwnd, x, y)
    time.sleep(0.15)
    winmsg.post_key(hwnd, 0x23)  # VK_END
    for _ in range(12):
        winmsg.post_key(hwnd, 0x08)
        time.sleep(0.02)
except Exception as exc:
    import traceback
    out["error"] = traceback.format_exc()

(ROOT / "logs" / "_probe_search_paste.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print("done")
