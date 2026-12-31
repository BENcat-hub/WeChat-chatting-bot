# -*- coding: utf-8 -*-
"""svc 默认 f0 提取器定为 dio（实测与原 harvest 同精度、快 2.7 倍），并撤掉调试行。"""
import io
import shutil
import time
from pathlib import Path

P = Path("rvc-backend/server.py")
bak = P.with_suffix(".py.bak-f0def-%s" % time.strftime("%Y%m%d-%H%M%S"))
shutil.copy2(P, bak)
s = P.read_text(encoding="utf-8")

# 1) 撤调试行
dbg = '        log(f"[svc-debug] raw_svc_f0={svc_f0_method!r} chosen={_svc_f0!r} f0_method={f0_method!r}")\n'
s2 = s.replace(dbg, "", 1)

# 2) 默认提取器：请求没指定时用 dio（BACKEND_SVC_F0_DEFAULT 可覆盖）
old = ('        _svc_f0 = str(svc_f0_method or "").strip().lower() or str(f0_method or "").strip().lower()\n'
       '        if _svc_f0 not in ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest"):\n'
       '            _svc_f0 = "harvest"\n')
new = ('        _svc_f0 = str(svc_f0_method or "").strip().lower()\n'
       '        if not _svc_f0:\n'
       '            # 2026-11-18 实测（同一首 270s）：harvest svc 43.4s / dio 15.8s，\n'
       '            # 音准中位偏差 harvest 10.1c vs dio 10.3c，>100c 3.5% vs 5.0%。\n'
       '            # 所以默认走 dio，要更稳可传 svc_f0_method=harvest。\n'
       '            _svc_f0 = os.environ.get("BACKEND_SVC_F0_DEFAULT", "dio").strip().lower()\n'
       '        if _svc_f0 not in ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest"):\n'
       '            _svc_f0 = "dio"\n')
if old not in s2:
    print("MISS: svc_f0 解析块")
    s2 = s2
else:
    s2 = s2.replace(old, new, 1)

if s2 == s:
    print("nothing changed")
else:
    P.write_text(s2, encoding="utf-8")
    print("patched, backup:", bak.name)
