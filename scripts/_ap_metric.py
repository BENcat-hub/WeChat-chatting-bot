"""度量一条 wav 的"电音/金属感"代理指标：非周期性 ap 均值、音高阶梯率、2-6k p95。"""
import sys
import librosa
import numpy as np
import pyworld as pw
import soundfile as sf


def metrics(path):
    y, sr = sf.read(path, dtype="float32", always_2d=True)
    y = y.mean(1)
    y16 = np.ascontiguousarray(librosa.resample(y, orig_sr=sr, target_sr=16000), dtype=np.float64)
    f0, t = pw.harvest(y16, 16000, frame_period=10.0)
    sp = pw.cheaptrick(y16, f0, t, 16000)
    ap = pw.d4c(y16, f0, t, 16000)
    v = f0 > 0
    ap_mean = float(ap[v].mean()) if v.any() else float("nan")
    st = 12 * np.log2(np.maximum(f0[v], 1e-3) / 55.0)
    ladder = float((np.abs(np.diff(st)) < 0.05).mean())
    n = len(y)
    W = 2048
    m = n // W
    S = np.abs(np.fft.rfft(y[: m * W].reshape(m, W) * np.hanning(W), axis=1))
    fr = np.fft.rfftfreq(W, 1 / sr)
    band = (fr > 2000) & (fr < 6000)
    frac = S[:, band].sum(1) / (S.sum(1) + 1e-9)
    return ap_mean, ladder, float(np.percentile(frac, 95))


if __name__ == "__main__":
    for p in sys.argv[1:]:
        a, l, h = metrics(p)
        print(f"AP {a:.3f} ladder {l:.3f} p95_2-6k {h:.3f}  {p}")
