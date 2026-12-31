# -*- coding: utf-8 -*-
"""同一条主唱轨，不同 key_shift 出对照成品（验证高音区是否超出训练分布）。

用法: python -X utf8 scripts/_key_ab.py <key1> <key2> ...
"""
import logging
import subprocess
import sys
from pathlib import Path

logging.disable(logging.CRITICAL)

import numpy as np
import soundfile as sf

ROOT = Path.cwd()
C = ROOT / "rvc-backend" / "cache"
T = ROOT / "rvc-backend" / "temp"
DESK = Path.home() / "Desktop" / "翻唱A-B试听"
sys.path.insert(0, str((ROOT / "rvc-backend").resolve()))
import server  # noqa: E402
import postproc  # noqa: E402


def newest(pat, root=C):
    it = sorted(root.glob(pat), key=lambda p: p.stat().st_mtime)
    return it[-1] if it else None


def main():
    keys = [int(x) for x in sys.argv[1:]] or [8]
    lead = None
    for d in sorted(C.glob("kara-*/"), key=lambda p: p.stat().st_mtime, reverse=True):
        v = list(d.glob("*_(Vocals)_*.wav"))
        if v:
            lead = v[0]
            break
    inst = newest("inst-mix-*.wav")
    model = ROOT / "rvc-backend" / "models" / "孙燕姿2"
    for k in keys:
        svc = T / f"keyab-svc-{k}.wav"
        server._svc_infer(lead, model, svc, k, "harvest")
        pp = T / f"keyab-pp-{k}.wav"
        postproc.run_chain(lead, svc, pp, T / f"keyab-w-{k}", denoise=None)
        v, sr = sf.read(str(pp), dtype="float32", always_2d=True)
        a, _ = sf.read(str(inst), dtype="float32", always_2d=True)
        n = min(len(v), len(a))
        v, a = v[:n], a[:n]
        ch = max(v.shape[1], a.shape[1])
        v = np.repeat(v, ch, axis=1) if v.shape[1] < ch else v
        a = np.repeat(a, ch, axis=1) if a.shape[1] < ch else a
        mix = np.tanh((v + a) / 0.85) * 0.95
        cur = 20 * np.log10(np.sqrt((mix ** 2).mean()) + 1e-9)
        mix = mix * (10 ** ((-15.3 - cur) / 20))
        pk = float(np.abs(mix).max())
        if pk > 0.90:
            mix = mix * (0.90 / pk)
        wav = T / f"keyab-mix-{k}.wav"
        sf.write(str(wav), mix, sr)
        mp3 = DESK / f"愿与愁_key{k}_高音对照.mp3"
        subprocess.run([str(ROOT / "tools/ffmpeg.exe"), "-y", "-loglevel", "error", "-i", str(wav), "-b-a" if False else "-b:a", "320k", str(mp3)], check=True)
        import librosa
        import pyworld as pw
        y16 = np.ascontiguousarray(librosa.resample(v.mean(1), orig_sr=sr, target_sr=16000), dtype=np.float64)
        f0, _t = pw.harvest(y16, 16000, frame_period=10.0)
        vv = f0 > 0
        print(f"key+{k}: svc f0 p95 {np.percentile(f0[vv],95):.0f}Hz max {f0[vv].max():.0f}Hz "
              f"| mix peak {float(np.abs(mix).max()):.3f} rms {20*np.log10(np.sqrt((mix**2).mean())+1e-9):.1f}dB -> {mp3.name}")


if __name__ == "__main__":
    main()
