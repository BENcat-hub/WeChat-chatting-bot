import sys, os, ctypes, time, json
sys.path.insert(0, r"scripts")
import wxui, winmsg
cfg = wxui.config()
h, rect, why = wxui.ensure_window_nofocus(cfg)
print("fg before", ctypes.windll.user32.GetForegroundWindow(), flush=True)
print("enter", bool(winmsg.post_key(h, 0x0D)), flush=True)
time.sleep(1.5)
m = wxui.last_message(cfg, "filehelper")
print("latest", json.dumps({k:m.get(k) for k in ("localId","localType","isSend","createTime","content")}, ensure_ascii=False)[:300] if m else None, flush=True)
print("fg after", ctypes.windll.user32.GetForegroundWindow(), flush=True)
print("DONE", flush=True)
