#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""后处理减负：人声门控不再按帧能量衰减，只做「非人声帧静音」。

用户 2026-11-18 反馈「气息和情感出不来」。当前 apply_vocal_gate 里
    gate = np.maximum(energy_gate, 0.5) * allowed
energy_gate 会按帧能量把轻声/换气/字尾整体压下去（最多压到 GATE_FLOOR=0.12），
气声就是这么没的。新模式只保留 allowed（长静音 + 无音高帧的掩码），
不再按能量衰减。

BACKEND_PP_GATE_MODE：off / voicing(默认) / full
"""
import io
import os
import shutil
import time

PATH = os.path.join("rvc-backend", "postproc.py")

OLD_CONST = 'GATE_FLOOR = float(os.environ.get("BACKEND_GATE_FLOOR", 0.12))'
NEW_CONST = ('GATE_FLOOR = float(os.environ.get("BACKEND_GATE_FLOOR", 0.12))\n'
             '# 2026-11-18：门控模式。full=按帧能量衰减（旧行为，会把气声压掉）；\n'
             '# voicing=只静音长间隙/无音高帧，不按能量衰减（保气息）；off=不门控。\n'
             'PP_GATE_MODE = os.environ.get("BACKEND_PP_GATE_MODE", "voicing").strip().lower()')

OLD_GATE = """    gate = np.maximum(energy_gate, 0.5) * allowed
    y2 = y * _resample_gate(gate, len(y))
    return _write(dst, y2, sr)"""

NEW_GATE = """    if PP_GATE_MODE == "off":
        return _write(dst, y, sr)
    if PP_GATE_MODE == "full":
        gate = np.maximum(energy_gate, 0.5) * allowed
    else:  # voicing（默认）：不按能量衰减，保住换气与字尾
        gate = allowed
    y2 = y * _resample_gate(gate, len(y))
    return _write(dst, y2, sr)"""


def main():
    with io.open(PATH, encoding="utf-8") as fh:
        src = fh.read()
    if "PP_GATE_MODE" in src:
        raise SystemExit("already patched")
    if OLD_CONST not in src or OLD_GATE not in src:
        raise SystemExit("anchor not found — 先重新看 postproc.py 的 apply_vocal_gate")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(PATH, PATH + ".bak-gatemode-" + stamp)
    src = src.replace(OLD_CONST, NEW_CONST, 1).replace(OLD_GATE, NEW_GATE, 1)
    with io.open(PATH, "w", encoding="utf-8", newline="") as fh:
        fh.write(src)
    print("patched", PATH, "backup .bak-gatemode-" + stamp)


if __name__ == "__main__":
    main()
