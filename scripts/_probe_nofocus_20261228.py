"""Probe: can we type into WeChat's input box with PostMessage only (no focus_attached)?"""
import ctypes
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402
import winmsg  # noqa: E402

out = {}
u32 = ctypes.windll.user32
cfg = wxui.config()
h = wxui.find_wechat(cfg)
out["hwnd"] = h
out["rect"] = list(wxui.window_rect(h)) if h else None
out["fg_before"] = u32.GetForegroundWindow()
if h:
    rect = wxui.window_rect(h)
    ibx, iby = wxui.input_box_point(cfg, rect)
    out["input_pt"] = [ibx, iby]
    winmsg.post_click(h, ibx, iby)
    time.sleep(0.25)
    out["fg_after_click"] = u32.GetForegroundWindow()
    # clear anything left from earlier attempts
    winmsg.post_key(h, 0x23)
    for _ in range(40):
        winmsg.post_key(h, 0x08)
    time.sleep(0.4)
    winmsg.post_chars(h, "测试abc123")
    time.sleep(1.0)
    out["fg_after_chars"] = u32.GetForegroundWindow()
    png = str(ROOT / "logs" / "probe_nofocus.png")
    try:
        cap = winmsg.capture_wgc(h, png)
        out["capture"] = {k: cap.get(k) for k in ("w", "h", "std")}
        res = wxui.ocr_lines(png)
        out["ocr_ok"] = bool(res.get("ok"))
        lines = res.get("lines") or []
        out["lines_near_input"] = [
            {"text": l.get("text"), "x": l.get("x"), "y": l.get("y"), "w": l.get("w"), "h": l.get("h")}
            for l in lines if (l.get("y") or 0) > 900
        ][:20]
        out["typed_found"] = any("测试abc123" in str(l.get("text")) for l in lines)
    except Exception as exc:  # noqa: BLE001
        out["ocr_err"] = repr(exc)
    winmsg.post_key(h, 0x23)
    for _ in range(40):
        winmsg.post_key(h, 0x08)
    time.sleep(0.5)
    out["fg_after_clear"] = u32.GetForegroundWindow()
    try:
        winmsg.capture_wgc(h, png + ".2.png")
        res2 = wxui.ocr_lines(png + ".2.png")
        out["typed_found_after_clear"] = any(
            "测试abc123" in str(l.get("text")) for l in (res2.get("lines") or []))
    except Exception as exc:  # noqa: BLE001
        out["clear_err"] = repr(exc)
    out["fg_after"] = u32.GetForegroundWindow()

(ROOT / "logs" / "probe_nofocus.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
