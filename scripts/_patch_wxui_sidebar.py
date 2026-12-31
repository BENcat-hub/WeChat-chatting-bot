from pathlib import Path

p = Path(__file__).resolve().parent / "wxui.py"
s = p.read_text("utf-8")

old = '''def _find_sidebar_row(cfg, hwnd, rect, keys):
    reg = _regions(cfg, rect)["sidebar"]
    lines, _meta = ocr_region(cfg, hwnd, rect, reg, "sidebar")
    rows = _rows_from_lines(lines)
    row = _best_row(rows, keys)
    if row:
        xs = [ln["x"] for ln in row["lines"]]
        return {"y": row["y"], "x": sum(xs) / len(xs), "text": row["text"], "rows": rows}
    return {"row": None, "rows": rows}
'''
new = '''def _find_sidebar_row(cfg, hwnd, rect, keys):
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
'''
if old in s:
    s = s.replace(old, new)
else:
    print("sidebar patch anchor not found (already patched?)")

old2 = '''        if row is None and rows and cfg.get("search_first_row", True):'''
new2 = '''        if row is None and rows and cfg.get("search_first_row", False):'''
s = s.replace(old2, new2)

old3 = '''        time.sleep(float(cfg.get("search_panel_retry_wait_s", 0.5)))
    return False
'''
new3 = '''        time.sleep(float(cfg.get("search_panel_retry_wait_s", 0.5)))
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
'''
if old3 in s:
    s = s.replace(old3, new3, 1)
else:
    print("search-clear anchor not found")

p.write_text(s, "utf-8")
import py_compile
py_compile.compile(str(p), doraise=True)
print("patched ok")
