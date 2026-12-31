# -*- coding: utf-8 -*-
"""孙燕姿2 训练进度一览：步数 / 速度 / ETA / 最新 checkpoint。"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "logs/sv_train_sy2.log"
ERR = ROOT / "logs/sv_train_sy2.err.log"
OUT = ROOT / "rvc-backend/logs/sy2"
PIDF = ROOT / "rvc-backend/sv_train.pid"
TOTAL = 200000


def tail(path: Path, n: int = 4000) -> str:
    if not path.is_file():
        return ""
    data = path.read_bytes()[-400_000:]
    data = data.replace(b"\x00", b"")
    return data.decode("utf-8", errors="replace")[-n:]


def main() -> int:
    txt = tail(LOG)
    steps = [int(m) for m in re.findall(r"\bstep[=:\s]+(\d+)", txt, re.I)]
    losses = re.findall(r"loss[=:\s]+([\d.]+)", txt, re.I)
    # 进度条风格 e.g. "[01:23<45:00, 3.2s/it]"
    bars = re.findall(r"(\d[\d,]*)/200,?000", txt)
    print("== 训练进程 ==")
    pid = PIDF.read_text("ascii").strip() if PIDF.is_file() else ""
    alive = False
    if pid:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"(Get-Process -Id {pid} -ErrorAction SilentlyContinue).Id"],
                           capture_output=True, text=True)
        alive = bool(r.stdout.strip())
    print(f"pid={pid or 'n/a'} alive={alive}")
    print("== 日志尾部 ==")
    print(txt.strip()[-1200:] if txt.strip() else "(空)")
    if steps:
        cur = max(steps)
        print(f"step={cur} / {TOTAL} ({cur / TOTAL * 100:.2f}%)")
    if bars:
        print("bar:", bars[-1])
    if losses:
        print("loss tail:", losses[-3:])
    print("== checkpoints ==")
    if OUT.is_dir():
        cks = sorted(OUT.glob("G_*.pth"), key=lambda p: p.stat().st_mtime)[-6:]
        for c in cks:
            print(f"  {c.name}  {c.stat().st_size/1e6:.0f}MB")
    if ERR.is_file() and ERR.stat().st_size:
        e = tail(ERR, 800).strip()
        if e:
            print("== stderr 尾部 ==\n" + e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
