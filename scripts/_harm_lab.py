"""谐波掩蔽后处理实验：在浊音帧里把"谐波之间"的噪声压下去，保留谐波峰。

动机：现版 svc 输出 250-2000Hz 的谱平坦度 0.25，原唱只有 0.115 —— 谐波缝隙被噪声填满，
听感就是"颗粒/粗糙"。这里按 f0 谐波位置做软掩蔽，只衰减谐波谷，不动峰。

用法: rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_harm_lab.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
FF = ROOT / "tools" / "ffmpeg.exe"
DESK = Path.home() / "Desktop" / "翻唱A-B试听"
SRC = ROOT / "rvc-backend" / "cache" / "svc-c012d22f652ab4f8.wav"   # ns=0.667 cluster0.45 harvest
OUTDIR = ROOT / "rvc-backend" / "temp" / "harm"

N_FFT = 2048
HOP = 512
F_LO, F_HI = 200.0, 5200.0
GUARD_CENTS = 60.0        # 谐波峰 ±60 音分内不动


def harmonic_mask(f0_frame: float, freqs: np.ndarray, strength_db: float, bin_hz: float = 21.53) -> np.ndarray:
    """返回该帧每个频点的线性增益（1 = 不动）。"""
    if f0_frame <= 0:
        return np.ones_like(freqs)
    gain = np.ones_like(freqs)
    band = (freqs >= F_LO) & (freqs <= F_HI)
    if not band.any():
        return gain
    half = f0_frame * (2 ** (GUARD_CENTS / 1200.0) - 1.0)
    keep = np.zeros_like(freqs, dtype=bool)
    k = 1
    while k * f0_frame <= F_HI:
        fc = k * f0_frame
        keep |= np.abs(freqs - fc) <= max(half, 3.0 * bin_hz)
        k += 1
    floor = 10 ** (-strength_db / 20.0)
    gain[band & ~keep] = floor
    return gain


def process(path: Path, strength_db: float, out: Path) -> None:
    import pyworld as pw

    y, sr = sf.read(str(path), always_2d=True, dtype="float32")
    x = y.mean(axis=1).astype(np.float64)
    f0, t = pw.harvest(x, sr, f0_floor=60, f0_ceil=900, frame_period=10.0)
    f0 = pw.stonemask(x, f0, t, sr)

    freqs = np.fft.rfftfreq(N_FFT, 1.0 / sr)
    win = np.hanning(N_FFT)
    pad = N_FFT // 2
    xp = np.pad(x, (pad, pad))
    n_frames = 1 + (len(xp) - N_FFT) // HOP
    mask_cache: dict[int, np.ndarray] = {}
    out_sig = np.zeros(len(xp))
    wsum = np.zeros(len(xp))
    for i in range(n_frames):
        seg = xp[i * HOP: i * HOP + N_FFT] * win
        spec = np.fft.rfft(seg)
        fi = int(round(i * HOP / sr / 0.01))
        f0v = f0[fi] if 0 <= fi < len(f0) else 0.0
        key = int(round(f0v * 10)) if f0v > 0 else -1
        g = mask_cache.get(key)
        if g is None:
            g = harmonic_mask(f0v, freqs, strength_db, sr / N_FFT)
            mask_cache[key] = g
        rec = np.fft.irfft(spec * g, N_FFT) * win
        out_sig[i * HOP: i * HOP + N_FFT] += rec
        wsum[i * HOP: i * HOP + N_FFT] += win ** 2
    res = (out_sig / np.maximum(wsum, 1e-9))[pad: pad + len(x)]
    peak = np.max(np.abs(res)) or 1.0
    if peak > 0.98:
        res = res * (0.98 / peak)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    sf.write(str(out), res.astype(np.float32), sr)
    print("wrote", out.name, flush=True)


def main() -> int:
    if not SRC.is_file():
        print("missing svc wav", SRC)
        return 2
    for sdb in (3.0, 6.0, 9.0):
        out = OUTDIR / f"harm{sdb:g}.wav"
        process(SRC, sdb, out)
        mp3 = DESK / f"谐波净化_落叶归根_A{sdb:g}dB.mp3"
        import subprocess
        subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(out),
                        "-b:a", "320k", str(mp3)], check=True)
        print("mp3", mp3.name, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
