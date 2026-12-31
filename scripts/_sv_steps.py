# -*- coding: utf-8 -*-
"""打印 so-vits 训练的真实步数（tensorboard loss/g/total 的最后一步）。

给 _sv_finish_watch.ps1 用：输出一个整数，读不到就输出 -1。
"""
from __future__ import annotations

import sys
from pathlib import Path

LOGS = Path(__file__).resolve().parent.parent / "rvc-backend/logs/sy2"


def main() -> int:
    try:
        from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
    except Exception:
        print(-1)
        return 0
    runs = sorted((LOGS / "lightning_logs").glob("version_*/events.out.tfevents.*"))
    if not runs:
        print(-1)
        return 0
    try:
        acc = EventAccumulator(str(runs[-1].parent), size_guidance={"scalars": 0})
        acc.Reload()
        print(int(acc.Scalars("loss/g/total")[-1].step))
    except Exception:
        print(-1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
