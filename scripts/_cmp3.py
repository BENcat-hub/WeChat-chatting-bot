"""三版《愿与愁》0:57–1:11 片段的客观对比（响度起伏 / 音高跃变）。"""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
FF = str(ROOT / "tools" / "ffmpeg.exe")
DESK = Path.home() / "Desktop" / "翻唱A-B试听"

FILES = [
    ("片段57-71_BSR_孙燕姿2.mp3", "BSR+孙燕姿2"),
    ("片段57-71_BSR分离_孙燕姿.mp3", "BSR+孙燕姿"),
    ("片段57-71_孙燕姿2.mp3", "demucs+孙燕姿2"),
]


def load(p: Path, sr: int = 44100) -> tuple[np.ndarray, int]:
    raw = subprocess.run(
        [FF, "-v", "error", "-i", str(p), "-f", "wav", "-ac", "1", "-ar", str(sr), "-"],
        capture_output=True,
    ).stdout
    y, got = sf.read(io.BytesIO(raw), dtype="float64")
    return y, got


def main() -> int:
    import pyworld as pw

    print("pyworld ok", flush=True)
    for fn, label in FILES:
        p = DESK / fn
        if not p.exists():
            print(f"{label}: 缺文件 {fn}", flush=True)
            continue
        y, sr = load(p)
        print(f"{label}: 载入 {len(y)/sr:.1f}s sr={sr}", flush=True)
        hop = int(sr * 0.02)
        n = len(y) // hop
        rms = np.array([np.sqrt(np.mean(y[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
        db = 20 * np.log10(rms + 1e-9)
        act = db[db > -60]
        f0, _ = pw.dio(np.ascontiguousarray(y), sr, f0_floor=60, f0_ceil=900, frame_period=10.0)
        v = f0 > 0
        cents = 1200 * np.log2(np.maximum(f0[1:], 1e-6) / np.maximum(f0[:-1], 1e-6))
        ok = np.isfinite(cents) & (f0[1:] > 0) & (f0[:-1] > 0)
        j = np.abs(cents[ok])
        print(
            f"  {label:14s} 起伏={np.percentile(act, 95) - np.percentile(act, 10):5.1f}dB "
            f"跃变>200c={(j > 200).mean() * 100:5.2f}% "
            f"<160Hz={(f0[v] < 160).mean() * 100:4.1f}%",
            flush=True,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
