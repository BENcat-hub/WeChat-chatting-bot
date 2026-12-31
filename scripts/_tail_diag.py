# -*- coding: utf-8 -*-
"""句末（有声段尾部）诊断：量 SVC 的 f0 跳变、后处理的增益变化、2-6k 金属感。

用法: python -X utf8 scripts/_tail_diag.py <svc.wav> <pp.wav> <lead.wav>
"""
import sys

import librosa
import numpy as np
import pyworld as pw
import soundfile as sf


def mono(p):
    y, sr = sf.read(str(p), dtype="float32", always_2d=True)
    return y.mean(1), sr


def f0_of(x, sr, hop_ms=10.0):
    x16 = np.ascontiguousarray(librosa.resample(x, orig_sr=sr, target_sr=16000), dtype=np.float64)
    f0, t = pw.harvest(x16, 16000, frame_period=hop_ms)
    f0 = pw.stonemask(x16, f0, t, 16000)
    return f0, hop_ms / 1000.0


def rms_db_frames(x, sr, hop_s):
    hop = max(1, int(sr * hop_s))
    n = len(x) // hop
    if n == 0:
        return np.zeros(0)
    return 20 * np.log10(np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)


def band_frac(x, sr, lo, hi, hop_s):
    hop = max(256, int(sr * hop_s))
    n = len(x) // hop
    if n == 0:
        return np.zeros(0)
    S = np.abs(np.fft.rfft(x[: n * hop].reshape(n, hop) * np.hanning(hop), axis=1))
    fr = np.fft.rfftfreq(hop, 1 / sr)
    band = (fr >= lo) & (fr <= hi)
    return S[:, band].sum(1) / (S.sum(1) + 1e-9)


def main():
    svc_p, pp_p, lead_p = sys.argv[1:4]
    s, sr = mono(svc_p)
    p, _ = mono(pp_p)
    l, _ = mono(lead_p)
    n = min(len(s), len(p), len(l))
    s, p, l = s[:n], p[:n], l[:n]
    f0l, hop = f0_of(l, sr)
    hop = hop or 0.01
    m = min(len(f0l), int(n / (sr * hop)))
    f0l = f0l[:m]
    f0s, _ = f0_of(s, sr)
    f0s = f0s[:m]
    dbl = rms_db_frames(l, sr, hop)[:m]
    dbp = rms_db_frames(p, sr, hop)[:m]
    metal = band_frac(p, sr, 2000, 6000, hop)[:m]

    voiced = f0l > 0
    # 有声段：连续 voiced 的 run
    runs = []
    i = 0
    while i < m:
        if voiced[i]:
            j = i
            while j + 1 < m and voiced[j + 1]:
                j += 1
            if j - i >= 25:      # >=250ms 才算一句
                runs.append((i, j))
            i = j + 1
        else:
            i += 1
    tail_len = 30                # 句末 300ms
    tail_jump, mid_jump = [], []
    tail_dg, mid_dg = [], []
    tail_metal, mid_metal = [], []
    for a, b in runs:
        t0 = max(a, b - tail_len)
        ts = 12 * np.log2(np.maximum(f0s[t0 : b + 1], 1e-3) / 55.0)
        if ts.size > 2:
            tail_jump.append(float((np.abs(np.diff(ts)) > 2.0).mean()))
        ms = 12 * np.log2(np.maximum(f0s[a : a + tail_len], 1e-3) / 55.0)
        if ms.size > 2:
            mid_jump.append(float((np.abs(np.diff(ms)) > 2.0).mean()))
        tail_dg.append(float(np.median(dbp[t0 : b + 1] - dbl[t0 : b + 1])))
        mid_dg.append(float(np.median(dbp[a : a + tail_len] - dbl[a : a + tail_len])))
        tail_metal.append(float(np.median(metal[t0 : b + 1])))
        mid_metal.append(float(np.median(metal[a : a + tail_len])))
    f = lambda v: np.median(v) if v else float("nan")
    print(f"句子数 {len(runs)}")
    # 最差的 10 个句末（按电音占比）
    worst = sorted(((m_, a, b) for (a, b), m_ in zip(runs, tail_metal)), reverse=True)[:8]
    for m_, a, b in worst:
        print(f"  句末 {a*hop:6.1f}-{b*hop:6.1f}s  2-6k {m_:.3f}  dB差 {np.median(dbp[a:b+1]-dbl[a:b+1]):+.1f}")
    print(f"f0 跳变率  句末 {f(tail_jump):.3f}   句首 {f(mid_jump):.3f}")
    print(f"pp-原唱 dB 句末 {f(tail_dg):+.1f}   句首 {f(mid_dg):+.1f}")
    print(f"2-6k 占比  句末 {f(tail_metal):.3f}   句首 {f(mid_metal):.3f}")


if __name__ == "__main__":
    main()
