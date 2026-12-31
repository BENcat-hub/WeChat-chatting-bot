"""把 db_thresh / noise_scale 默认值改回老链路，并修正 cl= 日志（原来打的是 env 默认值 0.0，
不是真正传给 infer 的 cluster 比例，会误导排查）。

老链路（10-23~10-28 会话快照）：db_thresh=-40、noise_scale=0.4、cluster_infer_ratio=0.30~0.45
"""
from __future__ import annotations

import re
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRV = ROOT / "rvc-backend" / "server.py"


def main() -> int:
    s = SRV.read_text("utf-8")
    bak = SRV.with_suffix(f".py.bak-dbthresh-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copyfile(SRV, bak)
    n = 0

    # 1) db_thresh 默认 -20 → -45（实测浊音帧 65.5% → 73.5% 区间，越宽越接近原唱）
    old = 'db_thresh = float(os.environ.get("BACKEND_DB_THRESH", "-20"))'
    new = 'db_thresh = float(os.environ.get("BACKEND_DB_THRESH", "-45"))'
    if old in s:
        s = s.replace(old, new)
        n += 1

    # 2) noise_scale 默认 0.667 → 0.4（老链路值；实测 0.3~0.9 客观几乎无差，贴老版）
    old = 'noise = float(os.environ.get("BACKEND_NOISE_SCALE", "0.667"))'
    new = 'noise = float(os.environ.get("BACKEND_NOISE_SCALE", "0.4"))'
    if old in s:
        s = s.replace(old, new)
        n += 1

    # 3) 日志里的 cl= 打真实值（原来打的是 env 默认 "0.0"，看着像 cluster 没生效）
    pat = re.compile(r'cl=\{os\.environ\.get\([^}]*\)\}')
    if pat.search(s):
        s = pat.sub('cl={_cluster_ratio()}', s, count=1)
        n += 1

    if n:
        SRV.write_text(s, "utf-8")
    print(f"patched {n} 处；备份 {bak.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
