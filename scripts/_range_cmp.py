# -*- coding: utf-8 -*-
"""对比两个模型的音域边界：同一主唱轨在不同 key 下的发声质量。

指标：浊音帧占比（voiced%）、八度跳率（>200 音分）、2-6k 金属感、谐波失真代理。
音域更广的模型在极值处应保持更高的 voiced%、更少的跳变。
"""
import logging
import sys
from pathlib import Path

logging.disable(logging.CRITICAL)

import librosa
import numpy as np
import pyworld as pw
import soundfile as sf

ROOT = Path.cwd()
C = ROOT / "rvc-backend" / "cache"
T = ROOT / "rvc-backend" / "temp"
sys.path.insert(0, str((ROOT / "rvc-backend").resolve()))
import server  # noqa: E402


def stats(p):
    y, sr = sf.read(str(p), dtype="float32", always_2d=True)
    y = y.mean(1)
    x = np.ascontiguousarray(librosa.resample(y, orig_sr=sr, target_sr=16000), dtype=np.float64)
    f0, t = pw.harvest(x, 16000, frame_period=10.0)
    f0 = pw.stonemask(x, f0, t, 16000)
    voiced = float((f0 > 0).mean())
    v = f0 > 0
    if v.sum() < 50:
        return voiced, 0.0, 0.0, 0.0
    st = 12 * np.log2(np.maximum(f0[v], 1e-3) / 55.0)
    jump = float((np.abs(np.diff(st)) > 2.0).mean())
    W = 2048
    m = len(y) // W
    S = np.abs(np.fft.rfft(y[: m * W].reshape(m, W) * np.hanning(W), axis=1))
    fr = np.fft.rfftfreq(W, 1 / sr)
    metal = float(np.percentile(S[:, (fr > 2000) & (fr < 6000)].sum(1) / (S.sum(1) + 1e-9), 95))
    return voiced, jump, metal, float(np.percentile(f0[v], 95))


def main():
    lead = None
    for d in sorted(C.glob("kara-*/"), key=lambda p: p.stat().st_mtime, reverse=True):
        v = list(d.glob("*_(Vocals)_*.wav"))
        if v:
            lead = v[0]
            break
    models = {"老模型孙燕姿": ROOT / "rvc-backend/models/孙燕姿",
              "新模型孙燕姿2": ROOT / "rvc-backend/models/孙燕姿2"}
    for name, mdl in models.items():
        if not (mdl / "config.json").is_file():
            print(f"SKIP {name}: 模型目录不完整 {mdl}")
            continue
        for k in (0, 6, -6):
            out = T / f"range-{mdl.name}-{k}.wav"
            try:
                server._svc_infer(lead, mdl, out, k, "harvest")
                vv, jp, mt, p95 = stats(out)
                print(f"RANGE {name:12s} key{k:+d}  voiced {vv*100:5.1f}%  八度跳 {jp*100:5.2f}%  "
                      f"2-6k p95 {mt:.3f}  f0p95 {p95:5.0f}Hz", flush=True)
            except Exception as exc:
                print(f"RANGE {name:12s} key{k:+d}  fail {type(exc).__name__}: {exc}", flush=True)


if __name__ == "__main__":
    main()
