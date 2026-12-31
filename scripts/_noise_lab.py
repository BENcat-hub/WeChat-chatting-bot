"""noise_scale 单变量对比：同一 source、同 f0、同后处理，只改声码器噪声。

用法: rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_noise_lab.py
产出: Desktop/翻唱A-B试听/噪声对照_<歌>_ns<值>.mp3 + 指标打印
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
VALS = [0.30, 0.45, 0.667, 0.90]


def newest_svc(before: set[str]) -> Path | None:
    now = {p.name: p for p in CACHE.glob("svc-*.wav")}
    new = [p for n, p in now.items() if n not in before]
    return max(new, key=lambda p: p.stat().st_mtime) if new else None


def main() -> int:
    import server as srv  # noqa: WPS433

    if not SRC.is_file():
        print("missing src", SRC)
        return 2
    results = []
    for ns in VALS:
        variant = TEMP / f"src-落叶归根-ns{ns}.mp3"
        shutil.copyfile(SRC, variant)
        os.environ["BACKEND_NOISE_SCALE"] = str(ns)
        before = {p.name for p in CACHE.glob("svc-*.wav")}
        try:
            out, cached = srv.convert(
                song_name_src=str(variant),
                key_shift=0,
                vocal_vol=0,
                inst_vol=0,
                model_dropdown="孙燕姿",
                reverb_intensity=0,
                delay_intensity=0,
                f0_method="harvest",
                denoise=0,
                msst_model="",
            )
        except Exception as exc:  # noqa: BLE001
            print(f"ns={ns} FAIL {type(exc).__name__}: {exc}", flush=True)
            continue
        svc_wav = newest_svc(before)
        mp3 = DESK / f"噪声对照_落叶归根_ns{ns}.mp3"
        subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(out),
                        "-b:a", "320k", str(mp3)], check=True)
        print(f"ns={ns} done cached={cached} svc={svc_wav.name if svc_wav else '?'} -> {mp3.name}", flush=True)
        results.append((ns, str(svc_wav) if svc_wav else "", mp3.name))
    print("RESULTS", results, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
