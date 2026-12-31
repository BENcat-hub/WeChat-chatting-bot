import io
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAMP = time.strftime("%Y%m%d-%H%M%S")

# ---------------- winmsg.py: add capture_wgc ----------------
wm = ROOT / "scripts" / "winmsg.py"
src = wm.read_text("utf-8")
if "def capture_wgc(" in src:
    print("winmsg.py already has capture_wgc")
else:
    shutil.copyfile(wm, wm.with_name("winmsg.py.bak-wgc-" + STAMP))
    add = '''

def capture_wgc(hwnd, path, timeout_s=10.0):
    """Windows Graphics Capture —— 被别的窗口盖住/窗口在后台也能截，且**不抬窗口、不抢焦点**。

    2026-12-28 实测：本机微信 4.x（Qt 渲染子窗 MMUIRenderSubWindowHW）对 PrintWindow 一律返回 0；
    屏幕 BitBlt 只能拿到盖在它上面的窗口（MuMu / 浏览器 / 游戏），旧做法只能把微信闪到最上层
    （`capture_flash`）再抓 —— 用户看到的就是「闪一下 / 抢焦点」。WGC 由 DWM 合成器直接给窗口内容，
    不需要窗口可见在最上层。要求同在 High 完整性（Medium 进程子窗口调用会 Failed to convert item）。

    返回 dict：{path, w, h, mean, std}，与 capture() 同形。
    """
    from PIL import Image
    import numpy as np
    try:
        from windows_capture import WindowsCapture
    except Exception as exc:  # noqa: BLE001
        raise OSError("windows_capture unavailable: %s" % exc)

    state = {"got": False, "err": None}
    cap = WindowsCapture(window_hwnd=int(hwnd), cursor_capture=False, draw_border=False)

    @cap.event
    def on_frame_arrived(frame, control):
        if state["got"]:
            try:
                control.stop()
            except Exception:  # noqa: BLE001
                pass
            return
        try:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            frame.save_as_image(str(path))
            state["got"] = True
        except Exception as exc:  # noqa: BLE001
            state["err"] = str(exc)
        try:
            control.stop()
        except Exception:  # noqa: BLE001
            pass

    @cap.event
    def on_closed():
        pass

    started = time.time()
    try:
        cap.start()
    except Exception as exc:  # noqa: BLE001
        raise OSError("WGC start failed: %s" % exc)
    if not state["got"] or not os.path.exists(path):
        raise OSError("WGC gave no frame (%s)" % (state["err"] or "timeout"))
    if time.time() - started > timeout_s:
        raise OSError("WGC too slow")
    img = Image.open(path).convert("RGB")
    arr = np.asarray(img.convert("L"), dtype=np.float32)
    return {"path": path, "w": img.width, "h": img.height,
            "mean": round(float(arr.mean()), 2), "std": round(float(arr.std()), 2)}
'''
    src = src + add
    wm.write_text(src, "utf-8")
    print("winmsg.py: capture_wgc added")

# ---------------- wxui.py: try WGC before flash ----------------
wx = ROOT / "scripts" / "wxui.py"
src = wx.read_text("utf-8")
anchor = '''            # 2026-11-07：微信被别的窗口盖住时，PrintWindow 与屏幕抓图都拿不到像素。'''
insert = '''            # 2026-12-28：WGC（Windows Graphics Capture）——被遮挡/在后台也能拿到窗口内容，
            # 且**不抬窗口、不抢焦点**。优先于闪拍；失败才退回闪拍。
            try:
                _p0 = os.path.join(keep_dir, "wxui-%d.wgc.png" % time.time())
                _full0 = _p0 + ".full.png"
                _r0 = winmsg.capture_wgc(_h, _full0)
                if float(_r0.get("std") or 0) >= 1.0:
                    _c0 = _crop_from_window(_full0, window_rect(_h), region, _p0)
                    if _c0:
                        return _c0
                _SHOT_ERR[0] = (_SHOT_ERR[0] + "; WGC frame blank (std=%s)" % _r0.get("std")).strip("; ")
            except Exception as _exc:                          # noqa: BLE001
                _SHOT_ERR[0] = (_SHOT_ERR[0] + "; WGC failed: %s" % _brief(_exc)).strip("; ")
'''
if "WGC（Windows Graphics Capture）" in src:
    print("wxui.py already patched")
elif anchor not in src:
    raise SystemExit("anchor not found in wxui.py")
else:
    shutil.copyfile(wx, wx.with_name("wxui.py.bak-wgc-" + STAMP))
    src = src.replace(anchor, insert + anchor, 1)
    wx.write_text(src, "utf-8")
    print("wxui.py: WGC path inserted before flash")
