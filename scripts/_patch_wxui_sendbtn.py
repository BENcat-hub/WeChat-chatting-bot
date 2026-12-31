from pathlib import Path

p = Path(__file__).resolve().parent / "wxui.py"
s = p.read_text("utf-8")

old = '''        ix, iy = input_box_point(cfg, rect)
        winmsg.post_click(hwnd, ix, iy)
        time.sleep(float(cfg.get("msg_click_settle_s", 0.08)))
        typed = winmsg.post_chars(hwnd, text)
'''
new = '''        ix, iy = input_box_point(cfg, rect)
        winmsg.post_click(hwnd, ix, iy)
        time.sleep(float(cfg.get("msg_click_settle_s", 0.08)))
        _clear_input(hwnd, len(text) + 8)
        time.sleep(0.05)
        typed = winmsg.post_chars(hwnd, text)
'''
assert old in s
s = s.replace(old, new)

old2 = '''        winmsg.post_key(hwnd, VK_RETURN)
        time.sleep(float(cfg.get("msg_enter_settle_s", 0.5)))
        found = verify(cfg, talker, text, time.time() + verify_timeout, since, t_enter - 2)
'''
new2 = '''        winmsg.post_key(hwnd, VK_RETURN)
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
'''
assert old2 in s
s = s.replace(old2, new2)

p.write_text(s, "utf-8")
import py_compile
py_compile.compile(str(p), doraise=True)
print("patched send: clear-before-type + send-button fallback")
