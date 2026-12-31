# -*- coding: utf-8 -*-
"""让请求级 svc_f0_method 真正生效（原来 o 分支只认 f0_method，svc_f0_method 被丢弃）。"""
import shutil
import time
from pathlib import Path

P = Path("rvc-backend/server.py")
bak = P.with_suffix(".py.bak-svcf0-%s" % time.strftime("%Y%m%d-%H%M%S"))
shutil.copy2(P, bak)
s = P.read_text(encoding="utf-8")

old = '        _svc_infer(vdn, picked, converted, int(key_shift or 0), str(f0_method or "harvest"))'
new = ('        _svc_f0 = str(svc_f0_method or "").strip().lower() or str(f0_method or "").strip().lower()\n'
       '        if _svc_f0 not in ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest"):\n'
       '            _svc_f0 = "harvest"\n'
       '        _svc_infer(vdn, picked, converted, int(key_shift or 0), _svc_f0)')

if old not in s:
    print("NOT FOUND: _svc_infer 调用行")
else:
    s = s.replace(old, new, 1)
    P.write_text(s, encoding="utf-8")
    print("patched, backup:", bak.name)
