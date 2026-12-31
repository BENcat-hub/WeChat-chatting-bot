import shutil
import time
from pathlib import Path

p = Path(__file__).resolve().parent / "wxui.py"
src = p.read_text("utf-8")
start = src.find("            # 2026-12-28：WGC（Windows Graphics Capture）")
if start < 0:
    raise SystemExit("WGC block not found")
end_marker = "            # 2026-11-07：微信被别的窗口盖住时，PrintWindow 与屏幕抓图都拿不到像素。"
end = src.find(end_marker)
if end < 0 or end < start:
    raise SystemExit("end marker not found")
block = src[start:end]
rest = src[:start] + src[end:]

ins_marker = "            # 2026-11-07 实测：微信 4.x 的 Qt 渲染面（MMUIRenderSubWindowHW）经常让"
pos = rest.find(ins_marker)
if pos < 0:
    raise SystemExit("insert marker not found")
new = rest[:pos] + block + rest[pos:]
shutil.copyfile(p, p.with_name("wxui.py.bak-wgcorder-" + time.strftime("%Y%m%d-%H%M%S")))
p.write_text(new, "utf-8")
print("WGC block moved ahead of screen fallback")
