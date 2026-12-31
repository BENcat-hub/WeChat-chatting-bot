"""db_thresh 对照：老链路默认 -40，我们骨架曾写死 -20。只改这一个变量看纯净度指标。

用法: rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_dbthresh_lab.py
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
VALS = [-40, -30, -20]


def newest_svc(before: set[str]) -> Path | None:
    now = {p.name: p for p in CACHE.glob("svc-*.wav")}
    new = [p for n, p in now.items() if n not in before]
    return max(new, key=lambda p: p.stat().st_mtime) if new else None


def main() -> int:
    import server as srv

    out_rows = []
    for db in VALS:
        variant = TEMP / f"src-落叶归根-db{abs(db)}.mp3"
        shutil.copyfile(SRC, variant)
        os.environ["BACKEND_DB_THRESH"] = str(db)
        os.environ["BACKEND_NOISE_SCALE"] = "0.4"      # 老链路默认
        os.environ["BACKEND_CHUNK_SECONDS"] = "0.5"
        before = {p.name for p in CACHE.glob("svc-*.wav")}
        try:
            out, cached = srv.convert(
                song_name_src=str(variant),
                key_shift=0, vocal_vol=0, inst_vol=0, model_dropdown="孙燕姿",
                reverb_intensity=4, delay_intensity=0, f0_method="harvest",
                denoise=0.6, msst_model="",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"db={db} FAIL {type(exc).__name__}: {exc}", flush=True)
            continue
        svc_wav = newest_svc(before)
        mp3 = DESK / f"db阈值对照_落叶归根_db{abs(db)}.mp3"
        subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(out),
                        "-b:a", "320k", str(mp3)], check=True)
        print(f"db={db} cached={cached} svc={svc_wav.name if svc_wav else '?'} -> {mp3.name}", flush=True)
        out_rows.append((db, str(svc_wav) if svc_wav else ""))
    print("ROWS", out_rows, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
