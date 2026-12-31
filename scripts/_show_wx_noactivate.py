import ctypes
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402

u32 = ctypes.windll.user32
cfg = wxui.config()
h = wxui.find_wechat(cfg)
out = {"hwnd": h}
out["fg_before"] = int(u32.GetForegroundWindow())
flags = 0x0001 | 0x0002 | 0x0010 | 0x0040  # NOSIZE|NOMOVE|NOACTIVATE|SHOWWINDOW
u32.SetWindowPos(h, 0, 0, 0, 0, 0, flags)   # HWND_TOP, no activate
time.sleep(0.5)
out["fg_after"] = int(u32.GetForegroundWindow())
out["visible"] = bool(u32.IsWindowVisible(h))
out["iconic"] = bool(u32.IsIconic(h))
(ROOT / "logs" / "show_wx.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
