#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""C 步：验证 PostMessage（input_backend=message）能不能发出去且**不动鼠标**。

用法（必须提权跑，bridge 是 High）：
    python -X utf8 scripts/_probe_msgmode.py --text "探针-A" --target 文件传输助手

做三件事：
1) 记 GetCursorPos → 临时把 wxui-config.json 的 input_backend 改成 message
2) 调 scripts/wxui.py send --spec <临时 spec>（commit=true 真发）
3) 再记 GetCursorPos，输出 verified/localId/attempts + 光标位移
4) 按 --restore 决定是否把 input_backend 改回原值（默认改回）
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(ROOT, "scripts", "wxui-config.json")
WXUI = os.path.join(ROOT, "scripts", "wxui.py")
PY = os.path.join(ROOT, "scripts", ".venv-ocr", "Scripts", "python.exe")
if not os.path.isfile(PY):
    PY = sys.executable


def cursor_pos():
    import ctypes
    from ctypes import wintypes

    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return (pt.x, pt.y)


def set_backend(value):
    with open(CFG, encoding="utf-8-sig") as fh:
        raw = fh.read()
    data = json.loads(raw)
    data["input_backend"] = value
    with open(CFG, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", default="探针-PM-" + time.strftime("%H%M%S"))
    ap.add_argument("--target", default="文件传输助手")
    ap.add_argument("--restore", action="store_true", help="跑完把 input_backend 改回空（SendInput）")
    args = ap.parse_args()

    with open(CFG, encoding="utf-8-sig") as fh:
        orig = json.load(fh).get("input_backend", "")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(CFG, CFG + ".bak-msgprobe-" + stamp)

    spec = {
        "target": args.target,
        "nickname": args.target,
        "kind": "text",
        "text": args.text,
        "commit": True,
    }
    spec_path = os.path.join(ROOT, "scripts", "_probe_msgmode.json")
    with open(spec_path, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False)

    before = cursor_pos()
    set_backend("message")
    print(f"[探针] input_backend(message) cursor_before={before}")
    t0 = time.time()
    proc = subprocess.run(
        [PY, "-X", "utf8", WXUI, "send", "--spec", spec_path],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=ROOT, timeout=420,
    )
    after = cursor_pos()
    dt = time.time() - t0
    print(f"[探针] 耗时 {dt:.1f}s  rc={proc.returncode}  cursor_after={after}  "
          f"位移={abs(after[0]-before[0])+abs(after[1]-before[1])}px")
    out = (proc.stdout or "").strip()
    print("[stdout tail]", out[-1500:])
    if proc.stderr:
        print("[stderr tail]", (proc.stderr or "").strip()[-1200:])

    if args.restore:
        set_backend(orig)
        print(f"[探针] input_backend 已回原值 {orig!r}")


if __name__ == "__main__":
    main()
