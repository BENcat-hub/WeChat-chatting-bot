#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""wxui.py — 微信 UI 自动化（纯后台重写版）。

设计铁律（用户 2026-12-28 要求）：
  * 零前台/焦点入侵：不调用 SetForegroundWindow / SetActiveWindow / BringWindowToTop /
    SetFocus / AttachThreadInput / SendInput / mouse_event / SetCursorPos / 剪贴板 /
    闪拍 / 置顶。不改 z-order。
  * 所有 UI 交互走 PostMessage（点击 / WM_CHAR / 回车）；截图走 WGC（被遮挡也能截）；
    回读走 WeFlow HTTP API。
  * 窗口被最小化或移到屏幕外时，只允许 ShowWindow(SW_SHOWNOACTIVATE) +
    SetWindowPos(NOZORDER|NOACTIVATE) 放回屏幕，再操作。

子命令：
  send | send-image | send-file | verify | worker | info | rows | sessions
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import difflib
import hashlib
import json
import logging
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
LOG_DIR = os.path.join(ROOT, "logs")
CONFIG_PATH = os.path.join(HERE, "wxui-config.json")

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:  # noqa: BLE001
    pass

sys.path.insert(0, HERE)
import winmsg  # noqa: E402

try:
    winmsg.dpi_aware()
except Exception:  # noqa: BLE001
    pass

if not logging.getLogger().handlers:
    _handlers = [logging.StreamHandler()]
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        _handlers.append(logging.FileHandler(
            os.path.join(LOG_DIR, "wxui-%s.log" % time.strftime("%Y%m%d")),
            encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        pass
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s",
                        handlers=_handlers)
log = logging.getLogger("wxui")

u32 = ctypes.windll.user32
u32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
u32.PostMessageW.restype = wt.BOOL
u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
u32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
u32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
u32.IsWindowVisible.argtypes = [wt.HWND]
u32.IsIconic.argtypes = [wt.HWND]

SW_SHOWNOACTIVATE = 4


class _WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [("length", wt.UINT), ("flags", wt.UINT), ("showCmd", wt.UINT),
                ("ptMinPosition", wt.POINT), ("ptMaxPosition", wt.POINT),
                ("rcNormalPosition", wt.RECT)]


u32.GetWindowPlacement.argtypes = [wt.HWND, ctypes.POINTER(_WINDOWPLACEMENT)]
u32.SetWindowPlacement.argtypes = [wt.HWND, ctypes.POINTER(_WINDOWPLACEMENT)]
u32.SetWindowPlacement.restype = wt.BOOL

SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
WM_DROPFILES = 0x0233
VK_RETURN = 0x0D
VK_BACK = 0x08
VK_END = 0x23
VK_TAB = 0x09
VK_CONTROL = 0x11
VK_V = 0x56

_OCR_AUTHKEY = b"wxui-ocr-v1"
_OCR_STATE = {"spawn_at": 0.0, "spawns": 0, "pid": None, "last_error": ""}


# ---------------------------------------------------------------------------
# config / api
# ---------------------------------------------------------------------------
def config():
    with open(CONFIG_PATH, encoding="utf-8-sig") as fh:
        return json.load(fh)


def token(cfg):
    with open(os.path.join(ROOT, cfg["token_file"]), encoding="utf-8-sig") as fh:
        return fh.read().strip()


def api(cfg, path, **params):
    _last = None
    for _i in range(2):
        try:
            return _api_once(cfg, path, **params)
        except Exception as _e:  # noqa: BLE001
            _last = _e
            time.sleep(0.25 + 0.25 * _i)
    raise _last


def _api_once(cfg, path, **params):
    params["access_token"] = token(cfg)
    url = cfg["weflow_base_url"] + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------------------------------------------------------------------------
# text / name helpers
# ---------------------------------------------------------------------------
def norm(text):
    return re.sub(r"[\s,，.。、!！?？~～…\"'“”‘’()（）【】\[\]:：;；<>《》\-—_*|]+",
                  "", (text or "")).lower()


def fit(text):
    return re.sub(r"\s+", "", text or "").strip()


def name_key(text):
    return norm(text)


def _alias_pairs(cfg):
    pairs = {}

    def add(a, b):
        if not a or not b or name_key(a) == name_key(b):
            return
        for src, dst in ((a, b), (b, a)):
            bucket = pairs.setdefault(name_key(src), [])
            if name_key(dst) not in {name_key(x) for x in bucket}:
                bucket.append(dst)

    for primary, others in (cfg.get("contact_aliases") or {}).items():
        for other in ([others] if isinstance(others, str) else (others or [])):
            add(primary, other)
    try:
        path = cfg.get("alias_learn_file") or os.path.join(ROOT, "logs", "wxui-aliases.json")
        if not os.path.isabs(path):
            path = os.path.join(ROOT, path)
        with open(path, encoding="utf-8-sig") as fh:
            learned = json.load(fh)
    except Exception:  # noqa: BLE001
        learned = {}
    if isinstance(learned, dict):
        for primary, others in learned.items():
            for other in ([others] if isinstance(others, str) else (others or [])):
                add(primary, other)
    return pairs


def alias_names(cfg, target):
    return list(_alias_pairs(cfg).get(name_key(target), []))


def target_keys(cfg, target):
    return [target] + alias_names(cfg, target)


def _score(text, keys):
    t = norm(text)
    if not t:
        return 0.0
    best = 0.0
    for k in keys:
        kk = norm(k)
        if not kk:
            continue
        if t == kk:
            return 1.0
        if kk in t or t in kk:
            best = max(best, 0.9)
        best = max(best, difflib.SequenceMatcher(None, kk, t).ratio())
    return best


def name_match(key, text):
    return _score(text, [key])


NAME_MATCH_CLEAR = 0.85


def name_matches_any(target, texts):
    keys = target if isinstance(target, (list, tuple)) else [target]
    return any(_score(t, keys) >= NAME_MATCH_CLEAR for t in (texts or []) if t)


def header_names_target(key, texts):
    keys = [k for k in (key if isinstance(key, (list, tuple)) else [key]) if k]
    lines = [t for t in (texts or []) if t]
    return any(_score(t, keys) >= 0.85 for t in lines)


# ---------------------------------------------------------------------------
# window geometry (never activates)
# ---------------------------------------------------------------------------
def find_window(cfg, title, fuzzy=False):
    if not title:
        return None
    class_prefix = str(cfg.get("window_class_prefix") or "Qt")
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _lp):
        try:
            if not u32.IsWindowVisible(h):
                return True
            n = u32.GetWindowTextLengthW(h)
            if n <= 0:
                return True
            buf = ctypes.create_unicode_buffer(n + 1)
            u32.GetWindowTextW(h, buf, n + 1)
            t = buf.value
            ok = (title in t) if fuzzy else (t == title)
            if not ok:
                return True
            cn = ctypes.create_unicode_buffer(256)
            u32.GetClassNameW(h, cn, 256)
            if class_prefix and not cn.value.startswith(class_prefix):
                return True
            found.append(int(h))
        except Exception:  # noqa: BLE001
            pass
        return True

    try:
        u32.EnumWindows(cb, 0)
    except Exception:  # noqa: BLE001
        pass
    return found[0] if found else None


def find_wechat(cfg):
    return find_window(cfg, cfg.get("window_title") or "微信")


def window_rect(hwnd):
    rc = wt.RECT()
    if not u32.GetWindowRect(hwnd, ctypes.byref(rc)):
        return None
    return [int(rc.left), int(rc.top), int(rc.right), int(rc.bottom)]


def rect_usable(rect):
    if not rect:
        return False
    l, t, r, b = rect
    if r - l < 300 or b - t < 300:
        return False
    if l < -1000 or t < -1000:
        return False
    sw, sh = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
    if r <= 0 or b <= 0 or l >= sw or t >= sh:
        return False
    return True


def _restore_nofocus(h):
    """Bring a minimized / off-screen window back on screen without activating it.

    WeChat 4.x minimized-to-tray keeps the window iconic at (-18286,-18286) and
    ShowWindow(SW_SHOWNOACTIVATE) does nothing; SetWindowPlacement with showCmd =
    SW_SHOWNOACTIVATE restores it and leaves the foreground window untouched.
    """
    wp = _WINDOWPLACEMENT()
    wp.length = ctypes.sizeof(wp)
    if not u32.GetWindowPlacement(h, ctypes.byref(wp)):
        return False
    n = wp.rcNormalPosition
    if not rect_usable([n.left, n.top, n.right, n.bottom]):
        sw, sh = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
        w = max(600, min(int(n.right - n.left) if (n.right - n.left) >= 600 else 1544,
                         max(600, sw)))
        hh = max(400, min(int(n.bottom - n.top) if (n.bottom - n.top) >= 400 else 1122,
                          max(400, sh)))
        left = max(0, (sw - w) // 2)
        top = max(0, (sh - hh) // 3)
        n.left, n.top, n.right, n.bottom = left, top, left + w, top + hh
        wp.rcNormalPosition = n
    if wp.showCmd == 2:  # SW_SHOWMINIMIZED → restore without activating
        wp.showCmd = SW_SHOWNOACTIVATE
    return bool(u32.SetWindowPlacement(h, ctypes.byref(wp)))


def ensure_window_nofocus(cfg):
    """Locate WeChat and make sure its rect is on-screen — without activating it."""
    h = find_wechat(cfg)
    if not h:
        return None, None, "wechat main window not found (tray only / closed?)"
    rect = window_rect(h)
    if u32.IsIconic(h) or not rect_usable(rect):
        _restore_nofocus(h)
        time.sleep(0.35)
        rect = window_rect(h)
    if not rect_usable(rect):
        # one retry: a maximized window needs showCmd=3 kept; SetWindowPlacement already
        # preserved it, so a second failure means another process (or UIPI) blocked us.
        _restore_nofocus(h)
        time.sleep(0.25)
        rect = window_rect(h)
    if not rect_usable(rect):
        return None, None, ("wechat window rect unusable (offscreen/minimized) after "
                            "no-activate restore (need elevated bridge for UIPI)")
    return h, rect, None


def restored_rect(hwnd_or_cfg=None, tries=1):
    """Compatibility helper: usable rect (restoring without activation if needed)."""
    if isinstance(hwnd_or_cfg, dict):
        cfg = hwnd_or_cfg
        h = find_wechat(cfg)
    else:
        h = hwnd_or_cfg
        cfg = config()
    if not h:
        return None
    if u32.IsIconic(h) or not rect_usable(window_rect(h)):
        _restore_nofocus(h)
        time.sleep(0.35)
    r = window_rect(h)
    return r if rect_usable(r) else None


def input_box_point(cfg, rect):
    l, t, r, b = rect
    return (int(l + 0.72 * (r - l)), int(b - int(cfg.get("input_box_y_from_bottom_px", 110))))


def clamp_region(region, rect, margin=0):
    l, t, r, b = rect
    return (max(l + margin, min(region[0], r - 1)), max(t + margin, min(region[1], b - 1)),
            max(l + margin, min(region[2], r - 1)), max(t + margin, min(region[3], b - 1)))


def _regions(cfg, rect):
    l, t, r, b = rect
    w, h = r - l, b - t
    side_x1 = l + int(cfg.get("sidebar_capture_x_offset", 90))
    side_y1 = t + int(cfg.get("sidebar_capture_y_offset", 150))
    side_x2 = min(r, l + int(cfg.get("sidebar_capture_x2_offset", 560)))
    side_y2 = max(side_y1 + 50, b - int(cfg.get("sidebar_capture_bottom_margin", 30)))
    hx1 = min(r, l + int(cfg.get("chat_header_x_offset_px", 520)))
    hy1 = t + int(cfg.get("chat_header_y_offset_px", 55))
    hx2 = min(r, l + int(cfg.get("chat_header_x2_offset_px", 1150)))
    hy2 = min(b, t + int(cfg.get("chat_header_y2_offset_px", 145)))
    srch = (l, t + int(cfg.get("search_results_y_offset_px", 100)),
            min(r, l + int(cfg.get("search_panel_width_px", 640))),
            min(b, t + int(cfg.get("search_panel_height_px", 900))))
    bottom = (l, b - min(300, h // 2), r, b)
    return {"sidebar": (side_x1, side_y1, side_x2, side_y2),
            "header": (hx1, hy1, hx2, hy2),
            "search": srch, "bottom": bottom}


# ---------------------------------------------------------------------------
# OCR (RapidOCR daemon over named pipe, Windows OCR fallback)
# ---------------------------------------------------------------------------
def _ocr_python(cfg=None):
    env = os.environ.get("WXUI_OCR_PYTHON")
    if env and os.path.exists(env):
        return env
    scripts = os.path.join(ROOT, ".venv-ocr", "Scripts")
    for name in ("pythonw.exe", "python.exe"):
        p = os.path.abspath(os.path.join(scripts, name))
        if os.path.exists(p):
            return p
    return None


def _ocr_pipe_name(cfg):
    return str((cfg or {}).get("ocr_pipe") or r"\\.\pipe\wxui-ocr")


def _ocr_connect(cfg):
    from multiprocessing.connection import Client
    return Client(_ocr_pipe_name(cfg), family="AF_PIPE", authkey=_OCR_AUTHKEY)


def _ocr_spawn(cfg):
    py = _ocr_python(cfg)
    if not py:
        return False
    script = os.path.join(HERE, "ocr_server.py")
    if not os.path.exists(script):
        return False
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    try:
        proc = subprocess.Popen(
            [py, script, "--serve", "--pipe", _ocr_pipe_name(cfg),
             "--idle", str(int((cfg or {}).get("ocr_idle_s", 1800) or 1800))],
            cwd=HERE, creationflags=0x00000008, startupinfo=si,
            stdin=subprocess.DEVNULL,
            stdout=open(os.path.join(LOG_DIR, "ocr_server.log"), "a", encoding="utf-8"),
            stderr=subprocess.STDOUT, close_fds=True)
    except Exception as exc:  # noqa: BLE001
        _OCR_STATE["last_error"] = "spawn failed: %s" % exc
        return False
    _OCR_STATE.update(spawn_at=time.time(), spawns=_OCR_STATE["spawns"] + 1, pid=proc.pid)
    log.info("[wxui] OCR 服务已拉起 pid=%s pipe=%s", proc.pid, _ocr_pipe_name(cfg))
    return True


def _ocr_server_conn(cfg, wait_s=None):
    try:
        return _ocr_connect(cfg)
    except OSError:
        pass
    wait_s = float(wait_s if wait_s is not None else (cfg or {}).get("ocr_spawn_wait_s", 10))
    if time.time() - _OCR_STATE["spawn_at"] > 6:
        _ocr_spawn(cfg)
    deadline = time.time() + wait_s
    while time.time() < deadline:
        try:
            return _ocr_connect(cfg)
        except OSError:
            time.sleep(0.25)
    return None


def ocr_pipe_probe(cfg, timeout_s=2.5):
    try:
        conn = _ocr_connect(cfg)
    except Exception:  # noqa: BLE001
        return False
    try:
        conn.send({"id": -1, "path": ""})
        if not conn.poll(float(timeout_s)):
            return False
        conn.recv()
        return True
    except Exception:  # noqa: BLE001
        return False
    finally:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass


def _ocr_rapid(path, cfg):
    try:
        conn = _ocr_server_conn(cfg)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "engine": "rapidocr", "error": "connect failed: %s" % exc}
    if conn is None:
        _OCR_STATE["last_error"] = "ocr server did not come up"
        return {"ok": False, "engine": "rapidocr",
                "error": "ocr server unavailable (pipe %s)" % _ocr_pipe_name(cfg)}
    try:
        conn.send({"id": int(time.time() * 1000), "path": os.path.abspath(path)})
        if not conn.poll(float((cfg or {}).get("ocr_timeout_s", 20))):
            _OCR_STATE["last_error"] = "timeout"
            return {"ok": False, "engine": "rapidocr", "error": "ocr request timed out"}
        res = conn.recv()
        if isinstance(res, dict):
            return res
        return {"ok": False, "engine": "rapidocr", "error": "bad ocr response"}
    except Exception as exc:  # noqa: BLE001
        _OCR_STATE["last_error"] = "%s: %s" % (type(exc).__name__, exc)
        return {"ok": False, "engine": "rapidocr", "error": _OCR_STATE["last_error"]}
    finally:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass


def ocr_lines(path):
    cfg = config()
    res = _ocr_rapid(path, cfg)
    if res.get("ok"):
        return res
    log.warning("[wxui] RapidOCR 不可用（%s），退回 Windows OCR", res.get("error"))
    try:
        import asyncio
        import ocr as _wocr
        return asyncio.run(_wocr.run(path))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "engine": "none", "error": res.get("error") or str(exc),
                "lines": []}


def ocr_engine_name():
    return str(config().get("ocr_engine") or "auto")


def image_size(path):
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.size
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------------------
# WGC screenshot + crop + OCR → screen coordinates
# ---------------------------------------------------------------------------
def _shot_crop(hwnd, rect, region, tag="shot"):
    """Grab the window via WGC, crop `region` (screen coords), return (path, meta)."""
    from PIL import Image
    wm = os.path.join(LOG_DIR, "wmcp")
    os.makedirs(wm, exist_ok=True)
    full = os.path.join(wm, "wxui-%d-%s.wgc.png" % (int(time.time() * 1000), tag))
    try:
        winmsg.capture_wgc(hwnd, full, timeout_s=8.0)
    except Exception as exc:  # noqa: BLE001
        log.warning("[wxui] WGC 失败: %s", exc)
        return None, {"error": "wgc failed: %s" % exc}
    if not os.path.exists(full):
        return None, {"error": "wgc produced no file"}
    with Image.open(full) as im:
        iw, ih = im.size
        l, t, r, b = rect
        w, h = max(1, r - l), max(1, b - t)
        sx, sy = iw / float(w), ih / float(h)
        x0 = int(round((region[0] - l) * sx))
        y0 = int(round((region[1] - t) * sy))
        x1 = int(round((region[2] - l) * sx))
        y1 = int(round((region[3] - t) * sy))
        x0 = max(0, min(iw - 1, x0))
        y0 = max(0, min(ih - 1, y0))
        x1 = max(x0 + 1, min(iw, x1))
        y1 = max(y0 + 1, min(ih, y1))
        crop = im.crop((x0, y0, x1, y1))
        crop_path = full[:-4] + ".crop.png"
        crop.save(crop_path)
    meta = {"full": full, "path": crop_path, "L": l, "T": t, "sx": sx, "sy": sy,
            "x0": x0, "y0": y0, "region": list(region)}
    return crop_path, meta


def ocr_region(cfg, hwnd, rect, region, tag="region"):
    """OCR a screen-coord region by WGC capture; returns lines with screen-coord centres."""
    path, meta = _shot_crop(hwnd, rect, region, tag)
    if not path:
        return [], meta
    res = ocr_lines(path)
    out = []
    for ln in (res.get("lines") or []):
        txt = (ln.get("text") or "").strip()
        if not txt:
            continue
        x = float(ln.get("x", 0) or 0)
        y = float(ln.get("y", 0) or 0)
        w = float(ln.get("w", 0) or 0)
        h = float(ln.get("h", 0) or 0)
        cx = meta["L"] + (meta["x0"] + x + w / 2.0) / meta["sx"]
        cy = meta["T"] + (meta["y0"] + y + h / 2.0) / meta["sy"]
        out.append({"text": txt, "x": cx, "y": cy, "w": w / meta["sx"], "h": h / meta["sy"]})
    return out, meta


def _rows_from_lines(lines, gap=45):
    rows = []
    for ln in sorted(lines, key=lambda d: d["y"]):
        if rows and abs(ln["y"] - rows[-1]["y"]) <= gap:
            rows[-1]["lines"].append(ln)
            rows[-1]["y"] = sum(x["y"] for x in rows[-1]["lines"]) / len(rows[-1]["lines"])
        else:
            rows.append({"y": ln["y"], "lines": [ln]})
    for r in rows:
        r["text"] = " ".join(x["text"] for x in r["lines"])
    return rows


def _best_row(rows, keys, threshold=0.85):
    best, score = None, 0.0
    for r in rows:
        s = _score(r["text"], keys)
        if s > score:
            best, score = r, s
    if best is not None and score >= threshold:
        return best
    return None


# ---------------------------------------------------------------------------
# message open / identity
# ---------------------------------------------------------------------------
def header_is_target(cfg, hwnd, rect, keys, polls=2):
    texts = []
    reg = _regions(cfg, rect)["header"]
    for i in range(max(1, polls)):
        lines, _meta = ocr_region(cfg, hwnd, rect, reg, "header")
        texts = [l["text"] for l in lines]
        if header_names_target(keys, texts):
            return True, texts
        if i + 1 < polls:
            time.sleep(float(cfg.get("header_verify_wait_s", 0.7)))
    return False, texts


def _find_sidebar_row(cfg, hwnd, rect, keys):
    reg = _regions(cfg, rect)["sidebar"]
    cx = (reg[0] + reg[2]) // 2
    cy = (reg[1] + reg[3]) // 2

    def scan(tag):
        lines, _meta = ocr_region(cfg, hwnd, rect, reg, tag)
        rows = _rows_from_lines(lines)
        row = _best_row(rows, keys)
        if row:
            xs = [ln["x"] for ln in row["lines"]]
            return {"row": {"y": row["y"], "x": sum(xs) / len(xs),
                            "text": row["text"]}, "rows": rows}
        return {"row": None, "rows": rows}

    res = scan("sidebar")
    if res["row"] is not None:
        return res
    # 不在可见页：滚到顶，再逐页往下翻（不点任何不确定的行）
    try:
        winmsg.post_wheel(hwnd, cx, cy, int(cfg.get("sidebar_reset_notches", 12)) * 2, settle=0.2)
        time.sleep(float(cfg.get("sidebar_settle_timeout_s", 0.25)))
        res = scan("sidebar-top")
        if res["row"] is not None:
            return res
        down = int(cfg.get("sidebar_scroll_wheel_times", 6))
        pages = min(int(cfg.get("sidebar_scroll_pages", 6) or 0), 12)
        for page in range(pages):
            winmsg.post_wheel(hwnd, cx, cy, -down, settle=0.15)
            time.sleep(float(cfg.get("sidebar_wheel_wait_s", 0.15)))
            res = scan("sidebar-p%d" % page)
            if res["row"] is not None:
                return res
    except Exception as exc:  # noqa: BLE001
        log.warning("[wxui] sidebar scroll failed: %s", exc)
    return res


def _click_point(hwnd, x, y, wait=0.9):
    winmsg.post_click(hwnd, x, y)
    time.sleep(wait)


def _search_open(cfg, hwnd, rect, keys, target, plan):
    """Type the name into the search box by PostMessage and click the result row."""
    sx = int(rect[0] + int(cfg.get("search_box_x_px", 300)))
    sy = int(rect[1] + int(cfg.get("search_box_y_px", 105)))
    plan["search_box"] = [sx, sy]
    winmsg.post_click(hwnd, sx, sy)
    time.sleep(float(cfg.get("search_focus_wait_s", 0.12)))
    winmsg.post_key(hwnd, VK_END)
    for _ in range(int(cfg.get("search_clear_backs", 40))):
        winmsg.post_key(hwnd, VK_BACK)
    winmsg.post_chars(hwnd, target)
    time.sleep(float(cfg.get("search_panel_wait_s", 1.2)))
    reg = _regions(cfg, rect)["search"]
    for attempt in range(int(cfg.get("search_panel_tries", 3))):
        lines, _meta = ocr_region(cfg, hwnd, rect, reg, "search")
        rows = _rows_from_lines(lines)
        plan.setdefault("search_ocr", []).append(
            [r["text"][:60] for r in rows[:8]])
        row = _best_row(rows, keys)
        if row is None and rows and cfg.get("search_first_row", False):
            # 搜索下拉第一行可能被截断/OCR 噪声：把“第一个非标题行”作为候选，
            # 但只有 header 校验通过之后才会继续发送。
            row = {"y": rows[0]["y"], "lines": rows[0]["lines"],
                   "text": rows[0]["text"]}
        if row is not None:
            xs = [ln["x"] for ln in row["lines"]]
            _click_point(hwnd, sum(xs) / len(xs), row["y"], wait=1.0)
            plan["claimed"] = "search"
            return True
        time.sleep(float(cfg.get("search_panel_retry_wait_s", 0.5)))
    # 搜索框有字时会过滤侧栏，用完必须清干净（否则后续侧栏 OCR 找不到人）
    try:
        winmsg.post_click(hwnd, sx, sy)
        time.sleep(0.12)
        winmsg.post_key(hwnd, VK_END)
        for _ in range(int(cfg.get("search_clear_backs", 40))):
            winmsg.post_key(hwnd, VK_BACK)
    except Exception:  # noqa: BLE001
        pass
    return False


def open_chat(cfg, hwnd, rect, target, plan=None, assume_current=False):
    """Make `target`'s chat the active chat in the WeChat main window (no focus steal)."""
    plan = plan if plan is not None else {}
    keys = target_keys(cfg, target)
    ok, texts = header_is_target(cfg, hwnd, rect, keys, polls=1 if assume_current else 2)
    if ok:
        plan["claimed"] = "header"
        return True
    # 2) sidebar rows
    res = _find_sidebar_row(cfg, hwnd, rect, keys)
    row = res.get("row")
    if row is not None:
        _click_point(hwnd, row["x"], row["y"], wait=0.9)
        ok, texts = header_is_target(cfg, hwnd, rect, keys, polls=3)
        if ok:
            plan["claimed"] = "sidebar"
            return True
    # 3) search box fallback
    try:
        if _search_open(cfg, hwnd, rect, keys, target, plan):
            ok, texts = header_is_target(cfg, hwnd, rect, keys, polls=3)
            if ok:
                return True
    except Exception as exc:  # noqa: BLE001
        plan["search_error"] = "%s: %s" % (type(exc).__name__, exc)
    plan["error"] = ("could not open chat for target %r (header OCR=%r)"
                     % (target, texts[:3] if texts else []))
    plan["retryable"] = True
    return False


# ---------------------------------------------------------------------------
# WeFlow read-back
# ---------------------------------------------------------------------------
def talker_for(cfg, target, sessions):
    keys = target_keys(cfg, target)
    keyset = {norm(k) for k in keys}
    if norm(target).startswith("wxid_") or norm(target).startswith("gh_"):
        for s in sessions:
            if norm(s.get("username")) == norm(target):
                return s.get("username")
    best_score, best_user = 0.0, None
    for s in sessions:
        nm = norm(s.get("displayName"))
        if nm in keyset:
            return s.get("username")
        sc = _score(s.get("displayName"), keys)
        if sc > best_score:
            best_score, best_user = sc, s.get("username")
    if best_user and best_score >= 0.8:
        return best_user
    try:
        contacts = api(cfg, "/api/v1/contacts", keyword=target, limit=20).get("contacts", [])
    except Exception:  # noqa: BLE001
        contacts = []
    for c in contacts:
        nm = c.get("displayName") or c.get("nickname") or c.get("name")
        if nm and (norm(nm) in keyset or _score(nm, keys) >= 0.8):
            return c.get("username")
    return None


def last_message(cfg, talker):
    msgs = api(cfg, "/api/v1/messages", talker=talker, limit=1).get("messages", [])
    return msgs[-1] if msgs else None


class VerifyUnknown:
    """WeFlow read-back failed (talker unresolved / API 5xx / timeout)."""

    def __init__(self, error):
        self.error = str(error)[:300]

    def __bool__(self):
        return False

    def get(self, *_a, **_k):
        return None


def verify(cfg, talker, text, deadline, since_local_id=0, since_time=None):
    key = norm(text)
    if not key:
        return None
    if not talker:
        return VerifyUnknown("talker 未解析，无法回读")
    while time.time() < deadline:
        try:
            msgs = api(cfg, "/api/v1/messages", talker=talker, limit=10).get("messages", [])
        except Exception as exc:  # noqa: BLE001
            log.warning("[wxui] 回读接口失败 talker=%s: %s: %s → 判定为未知，不重发",
                        talker, type(exc).__name__, exc)
            return VerifyUnknown(exc)
        for m in reversed(msgs):
            if m.get("isSend") != 1:
                continue
            # 新鲜度：localId 变新即可；只有拿不到 localId 时才退回时间窗口（createTime 是整秒，
            # 又可能比实际发送早几秒，必须留 2 秒余量，否则同秒/早零点几秒的消息会被永久跳过）
            if since_local_id:
                fresh = (m.get("localId") or 0) > since_local_id
                if not fresh and since_time:
                    fresh = (m.get("createTime") or 0) >= since_time - 2
            else:
                fresh = (not since_time) or ((m.get("createTime") or 0) >= since_time - 2)
            if not fresh:
                continue
            body = norm(m.get("content"))
            if key in body:
                return m
            if len(key) >= 16 and key[:40] and key[:40] in body:
                return m
        time.sleep(0.6)
    return None


def file_md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


IMAGE_LOCAL_TYPES = (3, 47)
IMAGE_MEDIA_TYPES = ("image", "emoji", "sticker")
APPMSG_LOCAL_TYPE = 49


def classify_outgoing(m, expect_name=None, expect_md5=None):
    if m.get("isSend") != 1:
        return None
    local_type = m.get("localType")
    media_type = str(m.get("mediaType") or "")
    content = str(m.get("content") or "")
    if local_type == 3 or (media_type in IMAGE_MEDIA_TYPES and local_type != 47):
        return "image" if local_type == 3 else "sticker"
    if local_type == 47:
        return "sticker"
    if not (isinstance(local_type, int) and (local_type & 0xFF) == APPMSG_LOCAL_TYPE):
        return None
    if "<appmsg" not in content and "<appattach" not in content:
        return None
    md5_hit = bool(expect_md5) and (expect_md5 in content)
    name_hit = False
    if expect_name:
        stem = os.path.splitext(os.path.basename(expect_name))[0]
        name_hit = bool(stem) and (stem in content)
    if not (md5_hit or name_hit):
        return None
    appmsg_type = re.search(r"<type>(\d+)</type>", content)
    if appmsg_type and appmsg_type.group(1) == "8":
        return "emoticon"
    return "file"


def verify_image(cfg, talker, deadline, since_local_id, expect_name=None, expect_md5=None,
                 since_time=None):
    ext = os.path.splitext(str(expect_name or ""))[1].lower()
    while time.time() < deadline:
        try:
            msgs = api(cfg, "/api/v1/messages", talker=talker, limit=10).get("messages", [])
        except Exception as exc:  # noqa: BLE001
            return VerifyUnknown(exc)
        for m in reversed(msgs):
            fresh = True
            if since_local_id and (m.get("localId") or 0) <= since_local_id:
                fresh = bool(since_time and (m.get("createTime") or 0) >= since_time)
            if not fresh:
                continue
            if classify_outgoing(m, expect_name, expect_md5):
                return m
            if since_time and ext and (m.get("createTime") or 0) >= since_time:
                if m.get("isSend") == 1 and ext in (m.get("content") or "").lower():
                    return m
        time.sleep(0.8)
    return None


# ---------------------------------------------------------------------------
# local dedupe ledger (same semantics as old)
# ---------------------------------------------------------------------------
def _gate_path():
    return os.path.join(LOG_DIR, "wxui_sent_recent.json")


def _gate_load():
    try:
        with open(_gate_path(), encoding="utf-8-sig") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            now = time.time()
            return {k: v for k, v in data.items()
                    if isinstance(v, dict) and now - float(v.get("ts", 0)) < 7200}
    except Exception:  # noqa: BLE001
        pass
    return {}


def _gate_save(data):
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        tmp = _gate_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        os.replace(tmp, _gate_path())
    except Exception:  # noqa: BLE001
        pass


def _gate_hit(cfg, target, text):
    key = norm(target) + "|" + norm(text)
    data = _gate_load()
    rec = data.get(key)
    if not rec:
        return None
    win = float(cfg.get("dedupe_window_s", 600))
    if len(re.sub(r"\s+", "", text or "")) < 8:
        win = min(win, 30.0)
    if time.time() - float(rec.get("ts", 0)) < win:
        return rec
    return None


def _gate_mark(cfg, target, text, local_id=None, attempts=1):
    key = norm(target) + "|" + norm(text)
    data = _gate_load()
    now = time.time()
    data = {k: v for k, v in data.items() if now - float(v.get("ts", 0)) < 7200}
    data[key] = {"ts": now, "localId": local_id, "attempts": attempts}
    if len(data) > 400:
        items = sorted(data.items(), key=lambda kv: kv[1].get("ts", 0))
        data = dict(items[-400:])
    _gate_save(data)


def _scrub_internal_markers(text):
    return text


# ---------------------------------------------------------------------------
# typing helpers (PostMessage only)
# ---------------------------------------------------------------------------
def _clear_input(hwnd, n):
    winmsg.post_key(hwnd, VK_END)
    for _ in range(max(1, int(n))):
        winmsg.post_key(hwnd, VK_BACK)


def _assemble(plan, attempt_log, found, kind, cfg, talker, text=None):
    plan["attempts"] = len(attempt_log)
    plan["attempt_log"] = attempt_log
    plan["verified"] = bool(found)
    plan["ok"] = bool(found)
    if found:
        plan.pop("error", None)
        plan.pop("retryable", None)
        plan["localId"] = found.get("localId")
        plan["createTime"] = found.get("createTime")
        if kind == "image":
            plan["localType"] = found.get("localType")
        return plan
    if text:
        try:
            late = verify(cfg, talker, text, time.time() + float(cfg.get("late_verify_s", 20)), 0,
                          time.time() - 150)
        except Exception:  # noqa: BLE001
            late = None
        if late and not isinstance(late, VerifyUnknown):
            plan.update(verified=True, ok=True, localId=late.get("localId"),
                        createTime=late.get("createTime"), late_verified=True)
            plan.pop("error", None)
            plan.pop("retryable", None)
            log.info("[wxui] ✅ 补验证成功（晚到回读）%s localId=%s", talker, late.get("localId"))
            return plan
    if not plan.get("error"):
        plan["error"] = ("%s not read back from WeChat DB within timeout"
                         % ("message" if kind == "text" else kind))
    plan["retryable"] = True
    if talker:
        try:
            tail = api(cfg, "/api/v1/messages", talker=talker, limit=5).get("messages", [])
            plan["recent"] = [{"isSend": m.get("isSend"), "content": (m.get("content") or "")[:60]}
                              for m in tail]
        except Exception:  # noqa: BLE001
            pass
    return plan


# ---------------------------------------------------------------------------
# text send
# ---------------------------------------------------------------------------
def send(cfg, target, text, commit=False, assume_current=False):
    plan = {"target": target, "kind": "text", "ok": False, "verified": False,
            "attempt_log": [], "attempts": 0}
    if not isinstance(text, str):
        if text is None:
            plan.update(error="empty text: caller passed None", retryable=False)
            return plan
        text = str(text)
    if not text.strip():
        plan.update(error="empty text: nothing to send", retryable=False)
        return plan
    try:
        rows = api(cfg, "/api/v1/sessions", limit=200).get("sessions", [])
    except Exception as exc:  # noqa: BLE001
        rows = []
        plan["sessions_error"] = str(exc)
    talker = talker_for(cfg, target, rows)
    plan["talker"] = talker
    if not talker:
        plan.update(error="target not found in WeFlow session list / contacts",
                    retryable=False)
        return plan
    hit = _gate_hit(cfg, target, text)
    if hit:
        log.info("[wxui] ↺ 本地台账命中，跳过重复发送 %s（localId=%s）", target, hit.get("localId"))
        plan.update(ok=True, verified=True, localId=hit.get("localId"),
                    dedup_local=True, attempts=0)
        return plan
    hwnd, rect, why = ensure_window_nofocus(cfg)
    if not hwnd:
        plan.update(error=why or "wechat window unavailable", retryable=True)
        return plan
    plan["window_rect"] = list(rect)
    if cfg.get("dry_run", True) and not commit:
        if open_chat(cfg, hwnd, rect, target, plan, assume_current=assume_current):
            plan.update(ok=True, dry_run=True)
        return plan
    attempts_max = max(1, int(cfg.get("send_attempts", 1)))
    verify_timeout = float(cfg.get("verify_timeout_s", 25))
    attempt_log = plan["attempt_log"]
    found = None
    t_start = time.time()
    for attempt in range(1, attempts_max + 1):
        if attempt > 1:
            try:
                already = verify(cfg, talker, text,
                                 time.time() + float(cfg.get("precheck_timeout_s", 20)), 0,
                                 t_start - 3)
            except Exception:  # noqa: BLE001
                already = None
            if isinstance(already, VerifyUnknown):
                attempt_log.append({"attempt": attempt, "stage": "precheck_unknown",
                                    "error": already.error})
                break
            if already:
                found = already
                attempt_log.append({"attempt": attempt, "stage": "precheck_delivered",
                                    "localId": already.get("localId")})
                break
        if not open_chat(cfg, hwnd, rect, target, plan, assume_current=assume_current):
            attempt_log.append({"attempt": attempt, "stage": "open_chat",
                                "error": plan.get("error")})
            if not plan.get("retryable"):
                break
            time.sleep(float(cfg.get("retry_wait_s", 1.5)))
            continue
        try:
            before = last_message(cfg, talker)
        except Exception:  # noqa: BLE001
            before = None
        since = (before or {}).get("localId") or 0
        t_enter = time.time()
        ix, iy = input_box_point(cfg, rect)
        winmsg.post_click(hwnd, ix, iy)
        time.sleep(float(cfg.get("msg_click_settle_s", 0.08)))
        _clear_input(hwnd, len(text) + 8)
        time.sleep(0.05)
        typed = winmsg.post_chars(hwnd, text)
        time.sleep(float(cfg.get("msg_type_settle_s", 0.30)))
        ok_id, hdr = header_is_target(cfg, hwnd, rect, target_keys(cfg, target), polls=1)
        if not ok_id:
            _clear_input(hwnd, len(text) + 4)
            attempt_log.append({"attempt": attempt, "stage": "identity_recheck",
                                "header": hdr[:3]})
            plan.update(error="chat switched mid-send; input cleared",
                        retryable=False, no_requeue=True)
            break
        winmsg.post_key(hwnd, VK_RETURN)
        time.sleep(float(cfg.get("msg_enter_settle_s", 0.5)))
        # 回车没送出去（文字还在输入框里）→ 改点“发送”按钮（PostMessage，不抢焦点）
        try:
            blines, _bm = ocr_region(cfg, hwnd, rect, _regions(cfg, rect)["bottom"], "bottom")
            want = norm(text)
            still = any(want and want in norm(l["text"]) for l in blines)
            if still and cfg.get("send_button_fallback", True):
                btn = next((l for l in blines if "发送" in l["text"]), None)
                if btn is not None:
                    winmsg.post_click(hwnd, int(btn["x"]), int(btn["y"]))
                    attempt_log.append({"attempt": attempt, "stage": "send_button_fallback",
                                        "x": int(btn["x"]), "y": int(btn["y"])})
                    time.sleep(float(cfg.get("msg_enter_settle_s", 0.5)))
        except Exception as exc:  # noqa: BLE001
            log.warning("[wxui] send-button fallback check failed: %s", exc)
        found = verify(cfg, talker, text, time.time() + verify_timeout, since, t_enter - 2)
        if isinstance(found, VerifyUnknown):
            attempt_log.append({"attempt": attempt, "stage": "verify_unknown",
                                "error": found.error})
            found = None
            break
        if found:
            attempt_log.append({"attempt": attempt, "stage": "verify_ok",
                                "localId": found.get("localId"), "typed": typed})
            break
        attempt_log.append({"attempt": attempt, "stage": "verify_miss", "typed": typed})
    plan = _assemble(plan, attempt_log, found, "text", cfg, talker, text)
    if plan.get("verified"):
        _gate_mark(cfg, target, text, plan.get("localId"), len(attempt_log))
    return plan


# ---------------------------------------------------------------------------
# attachments via clipboard + posted Ctrl+V (no foreground, no focus steal)
# ---------------------------------------------------------------------------
def is_animated_image(path):
    """True when the file is (or may be) an animated image: GIF/WebP.

    When undecidable, treat as animated: a file drop list works for still images
    too, while SetImage on an animated image always keeps only the first frame.
    """
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".gif", ".webp"):
        return False
    try:
        from PIL import Image as _PILImage  # optional dependency
        with _PILImage.open(path) as im:
            return int(getattr(im, "n_frames", 1) or 1) > 1
    except Exception:  # noqa: BLE001
        return True


def set_clipboard_image(path, animated=None, as_files=False):
    """Put an image file on the Windows clipboard (WeChat turns Ctrl+V into an image).

    Static images use Clipboard::SetImage (bitmap). Animated images must use
    Clipboard::SetFileDropList, otherwise only the first frame is pasted (GIF comes
    out still). `as_files=True` forces the file drop list (used for files and to
    keep animation). The path is passed via WXUI_CLIP_PATH env var, never interpolated.
    """
    abs_path = os.path.abspath(path)
    if animated is None:
        animated = is_animated_image(abs_path)
    use_files = bool(as_files or animated)
    # Retry inside one PowerShell process: another process (WeFlow, previous paste,
    # clipboard history) can briefly hold the clipboard -> CLIPBRD_E_CANT_OPEN.
    _retry = ("$ok=$false; for($i=0; $i -lt 15 -and -not $ok; $i++){ try { %s; $ok=$true } "
              "catch { Start-Sleep -Milliseconds 200 } }; if(-not $ok){ throw 'clipboard busy (15 tries)' }")
    if use_files:
        ps = ("Add-Type -AssemblyName System.Windows.Forms; "
              "$files = New-Object System.Collections.Specialized.StringCollection; "
              "[void]$files.Add($env:WXUI_CLIP_PATH); " +
              (_retry % "[System.Windows.Forms.Clipboard]::SetFileDropList($files)"))
    else:
        ps = ("Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
              "$img=[System.Drawing.Image]::FromFile($env:WXUI_CLIP_PATH); " +
              (_retry % "[System.Windows.Forms.Clipboard]::SetImage($img)") +
              "; $img.Dispose()")
    env = dict(os.environ)
    env["WXUI_CLIP_PATH"] = abs_path
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True, text=True, env=env,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode == 0, (r.stderr or "").strip()[:200]


def paste_ctrl_v(hwnd):
    """Post Ctrl+V to a background WeChat window without stealing focus.

    Verified 2026-12-31: AttachThreadInput + SetKeyboardState marks Ctrl down for the
    target thread's input queue while VK_V keydown/keyup is posted, then the old
    keyboard state is restored. WeChat (Qt) handles the WM_KEY events even though the
    window is not foreground; no window is activated and the cursor does not move.
    """
    k32 = ctypes.windll.kernel32
    u = ctypes.windll.user32
    k32.GetCurrentThreadId.restype = wt.DWORD
    u.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
    u.GetWindowThreadProcessId.restype = wt.DWORD
    u.AttachThreadInput.argtypes = [wt.DWORD, wt.DWORD, wt.BOOL]
    u.AttachThreadInput.restype = wt.BOOL
    tid = u.GetWindowThreadProcessId(hwnd, None)
    cur = k32.GetCurrentThreadId()
    attached = False
    try:
        if tid and tid != cur:
            attached = bool(u.AttachThreadInput(cur, tid, True))
        kb = (ctypes.c_ubyte * 256)()
        if not u.GetKeyboardState(kb):
            return False
        saved = bytes(kb)
        kb[VK_CONTROL] = 0x80
        kb[0xA2] = 0x80  # VK_LCONTROL
        try:
            u.SetKeyboardState(kb)
            winmsg.post_key(hwnd, VK_V)
            # PostMessage is async: the target thread must handle WM_KEYDOWN while
            # Ctrl is still marked down in the shared input queue. Restoring the
            # state immediately made WeChat see a bare "v" (had to sleep).
            time.sleep(0.15)
        finally:
            try:
                restore = (ctypes.c_ubyte * 256).from_buffer_copy(saved)
                u.SetKeyboardState(restore)
            except Exception:  # noqa: BLE001
                pass
        return True
    finally:
        if attached:
            u.AttachThreadInput(cur, tid, False)


def send_image(cfg, target, image_path, commit=False, assume_current=False):
    return _send_attachment(cfg, target, image_path, "image", commit, assume_current)


def send_file(cfg, target, file_path, commit=False, assume_current=False):
    return _send_attachment(cfg, target, file_path, "file", commit, assume_current)


def _send_attachment(cfg, target, path, kind, commit=False, assume_current=False):
    plan = {"target": target, "kind": kind, "ok": False, "verified": False,
            "attempt_log": [], "attempts": 0}
    if not path or not os.path.exists(path):
        plan.update(error="file not found: %r" % (path,), retryable=False)
        return plan
    try:
        rows = api(cfg, "/api/v1/sessions", limit=200).get("sessions", [])
    except Exception:  # noqa: BLE001
        rows = []
    talker = talker_for(cfg, target, rows)
    plan["talker"] = talker
    if not talker:
        plan.update(error="target not found in WeFlow session list / contacts", retryable=False)
        return plan
    hwnd, rect, why = ensure_window_nofocus(cfg)
    if not hwnd:
        plan.update(error=why or "wechat window unavailable", retryable=True)
        return plan
    plan["window_rect"] = list(rect)
    if cfg.get("dry_run", True) and not commit:
        if open_chat(cfg, hwnd, rect, target, plan, assume_current=assume_current):
            plan.update(ok=True, dry_run=True)
        return plan
    if not open_chat(cfg, hwnd, rect, target, plan, assume_current=assume_current):
        plan["retryable"] = True
        return plan
    try:
        before = last_message(cfg, talker)
    except Exception:  # noqa: BLE001
        before = None
    since = (before or {}).get("localId") or 0
    t_start = time.time()
    ix, iy = input_box_point(cfg, rect)
    winmsg.post_click(hwnd, ix, iy)
    time.sleep(float(cfg.get("msg_click_settle_s", 0.08)))
    _clear_input(hwnd, int(cfg.get("clear_input_chars_attachment", 40)))
    time.sleep(0.05)
    ok_cb, err_cb = set_clipboard_image(path, as_files=(kind == "file"))
    plan["clipboard"] = bool(ok_cb)
    if not ok_cb:
        plan.update(error="could not put file on the clipboard: %s" % (err_cb or "unknown"),
                    retryable=True)
        return plan
    pasted = paste_ctrl_v(hwnd)
    plan["clipboard_paste"] = bool(pasted)
    if not pasted:
        plan.update(error="Ctrl+V post into input failed", retryable=True)
        return plan
    time.sleep(float(cfg.get("after_paste_wait_image", 0.8)) + 0.4)
    winmsg.post_key(hwnd, VK_RETURN)
    time.sleep(0.6)
    deadline = time.time() + float(cfg.get("verify_timeout_image_s", 90))
    md5 = None
    try:
        md5 = file_md5(path)
    except Exception:  # noqa: BLE001
        pass
    found = verify_image(cfg, talker, deadline, since, expect_name=os.path.basename(path),
                         expect_md5=md5, since_time=t_start - 2)
    plan["attempt_log"].append({"attempt": 1, "stage": "clipboard_paste",
                                "verified": bool(found)})
    plan = _assemble(plan, plan["attempt_log"], found if not isinstance(found, VerifyUnknown) else None,
                     kind, cfg, talker, None)
    if plan.get("verified"):
        _gate_mark(cfg, target, "file:" + os.path.abspath(path), plan.get("localId"), 1)
    return plan


# ---------------------------------------------------------------------------
# verify / info / rows / sessions / worker / main
# ---------------------------------------------------------------------------
def verify_delivered(cfg, spec):
    target = spec.get("target")
    try:
        rows = api(cfg, "/api/v1/sessions", limit=200).get("sessions", [])
    except Exception:  # noqa: BLE001
        rows = []
    talker = talker_for(cfg, target, rows)
    plan = {"target": target, "talker": talker, "ok": True, "verified": False}
    if not talker:
        return {**plan, "ok": False, "error": "target not found in WeFlow session list / contacts"}
    since = int(spec.get("since_local_id") or 0)
    since_time = float(spec.get("since_time") or 0) or None
    deadline = time.time() + float(spec.get("timeout", 3))
    if spec.get("text"):
        m = verify(cfg, talker, spec["text"], deadline, since, since_time)
    elif spec.get("path"):
        if not since and not since_time:
            return {**plan, "error": "since_local_id is required to check an image"}
        _p = str(spec.get("path") or "")
        m = verify_image(cfg, talker, deadline, since,
                         expect_name=os.path.basename(_p),
                         expect_md5=file_md5(_p) if os.path.exists(_p) else None,
                         since_time=since_time)
    else:
        return {**plan, "ok": False, "error": "spec needs text or path"}
    if isinstance(m, VerifyUnknown):
        return {**plan, "ok": False, "verified": False, "error": m.error,
                "retryable": True}
    return {**plan, "verified": bool(m), "localId": (m or {}).get("localId"),
            "createTime": (m or {}).get("createTime")}


def info(cfg=None):
    cfg = cfg or config()
    h = find_wechat(cfg)
    rect = window_rect(h) if h else None
    return {"ok": bool(h), "hwnd": h, "rect": rect, "rect_usable": rect_usable(rect),
            "ocr_pipe": _ocr_pipe_name(cfg), "ocr_pipe_ok": ocr_pipe_probe(cfg, 2.0),
            "foreground": int(u32.GetForegroundWindow())}


def sidebar_rows(cfg=None):
    cfg = cfg or config()
    hwnd, rect, why = ensure_window_nofocus(cfg)
    if not hwnd:
        return {"ok": False, "error": why}
    reg = _regions(cfg, rect)["sidebar"]
    lines, _meta = ocr_region(cfg, hwnd, rect, reg, "sidebar")
    rows = _rows_from_lines(lines)
    return {"ok": True, "rows": [{"text": r["text"], "y": r["y"]} for r in rows]}


def sessions_list(cfg=None):
    cfg = cfg or config()
    try:
        rows = api(cfg, "/api/v1/sessions", limit=200).get("sessions", [])
        return {"ok": True, "sessions": [{"displayName": s.get("displayName"),
                                          "username": s.get("username")} for s in rows]}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def _dispatch(cfg, subcmd, spec):
    spec = dict(spec or {})
    commit = bool(spec.get("commit", False))
    assume_current = bool(spec.get("assume_current", False))
    if subcmd == "send":
        return send(cfg, spec.get("target"), spec.get("text"), commit=commit,
                    assume_current=assume_current)
    if subcmd == "send-image":
        return send_image(cfg, spec.get("target"), spec.get("path"), commit=commit,
                          assume_current=assume_current)
    if subcmd == "send-file":
        return send_file(cfg, spec.get("target"), spec.get("path"), commit=commit,
                         assume_current=assume_current)
    if subcmd == "verify":
        return verify_delivered(cfg, spec)
    if subcmd == "rows":
        return sidebar_rows(cfg)
    if subcmd == "sessions":
        return sessions_list(cfg)
    return {"ok": False, "error": "unknown command: %s" % subcmd}


def worker_loop(cfg=None):
    cfg = cfg or config()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception:  # noqa: BLE001
            continue
        rid = req.get("id")
        cmd = req.get("cmd")
        spec = req.get("spec") or {}
        try:
            data = _dispatch(cfg, cmd, spec)
        except Exception as exc:  # noqa: BLE001
            log.exception("[wxui] worker 处理异常 cmd=%s", cmd)
            data = {"ok": False, "retryable": True,
                    "error": "%s: %s" % (type(exc).__name__, exc)}
        try:
            sys.stdout.write(json.dumps({"id": rid, "data": data}, ensure_ascii=False) + "\n")
            sys.stdout.flush()
        except Exception:  # noqa: BLE001
            pass


def main(argv=None):
    ap = argparse.ArgumentParser(description="WeChat UI automation (background, no focus steal)")
    sub = ap.add_subparsers(dest="cmd")

    def add_spec(p):
        p.add_argument("--spec", default="")
        p.add_argument("--target", default="")
        p.add_argument("--text", default="")
        p.add_argument("--path", default="")
        p.add_argument("--timeout", type=float, default=0)
        p.add_argument("--since-time", type=float, default=0)
        p.add_argument("--since-local-id", type=int, default=0)
        p.add_argument("--assume-current", action="store_true")
        p.add_argument("--commit", action="store_true")

    for c in ("send", "send-image", "send-file", "verify"):
        add_spec(sub.add_parser(c))
    sub.add_parser("worker")
    sub.add_parser("info")
    sub.add_parser("rows")
    sub.add_parser("sessions")

    args = ap.parse_args(argv)
    cfg = config()
    cmd = args.cmd or "info"
    if cmd == "worker":
        worker_loop(cfg)
        return 0
    if cmd == "info":
        res = info(cfg)
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if cmd == "rows":
        res = sidebar_rows(cfg)
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    if cmd == "sessions":
        res = sessions_list(cfg)
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1
    spec = {}
    if getattr(args, "spec", ""):
        with open(args.spec, encoding="utf-8-sig") as fh:
            spec = json.load(fh)
    if getattr(args, "target", ""):
        spec.setdefault("target", args.target)
    if getattr(args, "text", ""):
        spec.setdefault("text", args.text)
    if getattr(args, "path", ""):
        spec.setdefault("path", args.path)
    if getattr(args, "commit", False):
        spec["commit"] = True
    if getattr(args, "assume_current", False):
        spec["assume_current"] = True
    if getattr(args, "timeout", 0):
        spec["timeout"] = args.timeout
    if getattr(args, "since_time", 0):
        spec["since_time"] = args.since_time
    if getattr(args, "since_local_id", 0):
        spec["since_local_id"] = args.since_local_id
    res = _dispatch(cfg, cmd, spec)
    try:
        print(json.dumps(res, ensure_ascii=False))
    except UnicodeEncodeError:
        sys.stdout.buffer.write((json.dumps(res, ensure_ascii=False) + "\n").encode("utf-8"))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
