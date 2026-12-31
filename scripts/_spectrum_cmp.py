"""频谱对比：老成品（3_harvest_f0.mp3 等）vs 现在的成品。

输出：每个文件的采样率/声道/时长，以及 1/3 倍频程带能量（相对总能量 dB），
外加 spectral centroid / rolloff85 / 12k 以上能量占比 / 60Hz 以下能量占比。
用法：rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_spectrum_cmp.py <file...>
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FFMPEG = ROOT / "tools" / "ffmpeg.exe"
if not FFMPEG.is_file():
    FFMPEG = ROOT / "tools" / "ffmpeg" / "ffmpeg.exe"

BANDS = [40, 60, 90, 125, 180, 250, 355, 500, 710, 1000, 1400, 2000,
         2800, 4000, 5600, 8000, 11000, 14000, 18000]


def decode(path: Path, sr: int = 44100) -> np.ndarray:
    cmd = [str(FFMPEG), "-v", "error", "-i", str(path), "-f", "f32le",
           "-ac", "1", "-ar", str(sr), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def probe(path: Path) -> str:
    r = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True)
    for ln in (r.stderr or "").splitlines():
        if "Duration" in ln or "Stream #" in ln:
            print("   ", ln.strip())
    return ""


def analyse(path: Path) -> dict:
    x = decode(path)
    if x.size < 4096:
        return {"file": path.name, "err": "too short"}
    sr = 44100
    # 长时平均谱（Welch，2^15 窗）
    win = 1 << 15
    hop = win // 2
    n = 1 + max(0, (x.size - win) // hop)
    acc = np.zeros(win // 2 + 1, dtype=np.float64)
    w = np.hanning(win)
    for i in range(n):
        seg = x[i * hop:i * hop + win]
        if seg.size < win:
            break
        acc += np.abs(np.fft.rfft(seg * w)) ** 2
    psd = acc / max(1, n)
    freqs = np.fft.rfftfreq(win, 1 / sr)
    total = psd.sum() + 1e-20

    def band_energy(lo, hi):
        m = (freqs >= lo) & (freqs < hi)
        return float(psd[m].sum())

    bands = {}
    for i in range(len(BANDS) - 1):
        lo, hi = BANDS[i], BANDS[i + 1]
        bands[f"{lo}-{hi}"] = round(10 * np.log10(band_energy(lo, hi) / total + 1e-20), 1)

    # 频谱重心与滚降
    centroid = float((freqs * psd).sum() / total)
    cum = np.cumsum(psd) / total
    roll85 = float(freqs[np.searchsorted(cum, 0.85)])
    hf12 = round(10 * np.log10(band_energy(12000, 22050) / total + 1e-20), 1)
    lf60 = round(10 * np.log10(band_energy(20, 60) / total + 1e-20), 1)
    hf16 = round(10 * np.log10(band_energy(16000, 22050) / total + 1e-20), 1)
    rms = 20 * np.log10(np.sqrt((x.astype(np.float64) ** 2).mean()) + 1e-12)
    return {"file": path.name, "dur_s": round(x.size / sr, 1),
            "rms_db": round(float(rms), 1), "centroid_hz": round(centroid),
            "rolloff85_hz": round(roll85), "hf12_db": hf12, "hf16_db": hf16,
            "lf60_db": lf60, "bands": bands}


def main(argv: list[str]) -> int:
    files = [Path(a) for a in argv] or []
    if not files:
        print("need file paths", file=sys.stderr)
        return 2
    rows = []
    for f in files:
        print(f"== {f.name}")
        probe(f)
        r = analyse(f)
        rows.append(r)
        print("   ", {k: v for k, v in r.items() if k not in ("bands", "file")})
    keys = list(rows[0].get("bands", {}).keys())
    print("\n| 频段(Hz) | " + " | ".join(r["file"][:26] for r in rows) + " |")
    print("|---|" + "---|" * len(rows))
    for k in keys:
        print(f"| {k} | " + " | ".join(str(r.get("bands", {}).get(k, "-")) for r in rows) + " |")
    print("\n（值为该频段能量占总能量的 dB，越接近 0 占比越大）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
