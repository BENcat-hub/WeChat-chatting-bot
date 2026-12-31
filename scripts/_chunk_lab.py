"""chunk_seconds 对照：老链路按 20s 切片 + 等功率交叉淡化，我们骨架用 0.5s。

猜测：0.5s 分块边界太多 → 相位不连续 → 颗粒/毛刺。这里只改 chunk 看指标。

用法: rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_chunk_lab.py
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "rvc-backend"))

DESK = Path.home() / "Desktop" / "翻唱A-B试听"
FF = ROOT / "tools" / "ffmpeg.exe"
CACHE = ROOT / "rvc-backend" / "cache"
TEMP = ROOT / "rvc-backend" / "temp"
SRC = TEMP / "src-落叶归根.mp3"
VALS = [0.5, 5.0, 20.0]


def newest_svc(before: set[str]) -> Path | None:
    now = {p.name: p for p in CACHE.glob("svc-*.wav")}
    new = [p for n, p in now.items() if n not in before]
    return max(new, key=lambda p: p.stat().st_mtime) if new else None


def main() -> int:
    import server as srv

    rows = []
    for ch in VALS:
        variant = TEMP / f"src-落叶归根-ch{str(ch).replace('.', 'p')}.mp3"
        shutil.copyfile(SRC, variant)
        # 老链路参数：db -40 / noise 0.4 / cluster 0.45 / harvest
        os.environ["BACKEND_DB_THRESH"] = "-40"
        os.environ["BACKEND_NOISE_SCALE"] = "0.4"
        os.environ["BACKEND_CLUSTER_RATIO"] = "0.45"
        os.environ["BACKEND_SVC_F0_DEFAULT"] = "harvest"
        os.environ["BACKEND_CHUNK_SECONDS"] = str(ch)
        before = {p.name for p in CACHE.glob("svc-*.wav")}
        try:
            out, cached = srv.convert(
                song_name_src=str(variant),
                key_shift=0, vocal_vol=0, inst_vol=0, model_dropdown="孙燕姿",
                reverb_intensity=4, delay_intensity=0, f0_method="harvest",
                denoise=0.6, msst_model="",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"chunk={ch} FAIL {type(exc).__name__}: {exc}", flush=True)
            continue
        svc_wav = newest_svc(before)
        mp3 = DESK / f"分块对照_落叶归根_ch{str(ch).replace('.', 'p')}s.mp3"
        subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(out),
                        "-b:a", "320k", str(mp3)], check=True)
        print(f"chunk={ch} cached={cached} svc={svc_wav.name if svc_wav else '?'} -> {mp3.name}", flush=True)
        rows.append((ch, str(svc_wav) if svc_wav else ""))
    print("ROWS", rows, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
