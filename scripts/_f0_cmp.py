# -*- coding: utf-8 -*-
"""比较各 f0 提取器产出（svc-*.wav 纯人声）与原唱人声的基频偏差。"""
import glob
import os
import sys

import numpy as np
import pyworld as pw
import soundfile as sf


def f0_of(path, sr=16000, fp=10.0):
    y, s = sf.read(path, dtype="float64", always_2d=True)
    y = y.mean(axis=1)
    if s != sr:
        import librosa
        y = librosa.resample(y, orig_sr=s, target_sr=sr).astype(np.float64)
    f0, _t = pw.dio(y, sr, frame_period=fp)
    return f0


stems = sorted(glob.glob("rvc-backend/cache/stems-*/vocals.wav"), key=os.path.getmtime)
ref_path = stems[-1]
ref = f0_of(ref_path)
print("ref:", ref_path)
for wav in sys.argv[1:]:
    cand = f0_of(wav)
    n = min(len(ref), len(cand))
    a, b = ref[:n], cand[:n]
    m = (a > 0) & (b > 0)
    cents = 1200 * np.log2(b[m] / a[m])
    abs_c = np.abs(cents)
    print("%-46s voiced=%d median=%.1fc  >100c=%.1f%%  >50c=%.1f%%"
          % (os.path.basename(wav), m.sum(), np.median(abs_c), 100 * (abs_c > 100).mean(), 100 * (abs_c > 50).mean()))
