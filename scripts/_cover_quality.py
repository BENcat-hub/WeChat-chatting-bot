# -*- coding: utf-8 -*-
"""对比两个翻唱成品的「动态/气息」指标。

用法：python -X utf8 scripts/_cover_quality.py A.mp3 B.mp3
指标：
  rms_db        整体 RMS
  p95-p10       帧 RMS 的动态范围（dB），越大越有起伏（情感）
  quiet_frac    帧能量落在 p95-45dB 以下的帧占比（换气/尾音保留度）
  hf_ratio      4k 以上能量占比（空气感/齿音）
  crest         峰值/有效值比
"""
from __future__ import annotations

import sys

import numpy as np
import soundfile as sf


def load(path):
    y, sr = sf.read(path, always_2d=False)
    if y.ndim > 1:
        y = y.mean(axis=1)
    return y.astype(np.float64), sr


def metrics(path):
    y, sr = load(path)
    if y.size == 0:
        return {}
    hop = int(sr * 0.02)
    n = y.size // hop
    fr = y[: n * hop].reshape(n, hop)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
    p95, p10 = np.percentile(db, 95), np.percentile(db, 10)
    rms = 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
    spec = np.abs(np.fft.rfft(y[: sr * 20]))
    freqs = np.fft.rfftfreq(min(y.size, sr * 20), 1 / sr)
    hf = float(spec[freqs > 4000].sum() / (spec.sum() + 1e-9))
    return {
        "file": path.split("\\")[-1],
        "dur_s": round(y.size / sr, 1),
        "rms_db": round(float(rms), 2),
        "peak_db": round(float(20 * np.log10(np.abs(y).max() + 1e-9)), 2),
        "dyn_p95_p10": round(float(p95 - p10), 2),
        "quiet_frac": round(float((db < p95 - 45).mean()), 4),
        "hf_ratio": round(hf, 4),
        "crest": round(float(np.abs(y).max() / (np.sqrt((y ** 2).mean()) + 1e-9)), 2),
    }


def main():
    rows = [metrics(p) for p in sys.argv[1:]]
    keys = [k for k in rows[0] if k != "file"]
    w = max(len(k) for k in keys) + 2
    print("metric".ljust(w) + "".join(r["file"][-28:].rjust(32) for r in rows))
    for k in keys:
        print(k.ljust(w) + "".join(str(r[k]).rjust(32) for r in rows))


if __name__ == "__main__":
    main()
