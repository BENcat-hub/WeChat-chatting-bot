# -*- coding: utf-8 -*-
"""分段升调实验：主段落用基准 key，指定区间用更高 key，拼接处交叉淡化。

用法: python -X utf8 scripts/_seg_key.py <基准key> <区间key> <起> <止> [输出名]
例:   python -X utf8 scripts/_seg_key.py 3 9 57 71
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
    base_k = int(sys.argv[1]); seg_k = int(sys.argv[2])
    t0 = float(sys.argv[3]); t1 = float(sys.argv[4])
    name = sys.argv[5] if len(sys.argv) > 5 else f"愿与愁_分段_{base_k}key_内_{seg_k}key.mp3"
    lead = None
    for d in sorted(C.glob("kara-*/"), key=lambda p: p.stat().st_mtime, reverse=True):
        v = list(d.glob("*_(Vocals)_*.wav"))
        if v:
            lead = v[0]
            break
    inst = newest("inst-mix-*.wav")
    model = ROOT / "rvc-backend" / "models" / "孙燕姿2"

    def pp_for(k):
        cached = T / f"segpp-{k}.wav"
        if cached.is_file():
            return cached
        svc = T / f"segsvc-{k}.wav"
        server._svc_infer(lead, model, svc, k, "harvest")
        out = T / f"segpp-{k}.wav"
        postproc.run_chain(lead, svc, out, T / f"segw-{k}", denoise=None)
        return out

    p_base = pp_for(base_k)
    p_seg = pp_for(seg_k)
    v, sr = sf.read(str(p_base), dtype="float32", always_2d=True)
    s, _ = sf.read(str(p_seg), dtype="float32", always_2d=True)
    ch = min(v.shape[1], s.shape[1])
    v, s = v[:, :ch], s[:, :ch]
    n = min(len(v), len(s))
    v, s = v[:n].copy(), s[:n]
    i0, i1 = int(t0 * sr), int(t1 * sr)
    fade = int(0.15 * sr)
    gain = np.zeros(n)
    gain[i0:i1] = 1.0
    # 两端 150ms 余弦过渡
    for i in range(max(0, i0 - fade), min(n, i0 + fade)):
        gain[i] = 0.5 - 0.5 * np.cos(np.pi * (i - (i0 - fade)) / (2 * fade))
    for i in range(max(0, i1 - fade), min(n, i1 + fade)):
        gain[i] = 0.5 + 0.5 * np.cos(np.pi * (i - (i1 - fade)) / (2 * fade))
    gain = np.clip(gain, 0, 1)[:, None]
    vocal = v * (1 - gain) + s * gain
    a, _ = sf.read(str(inst), dtype="float32", always_2d=True)
    m = min(len(vocal), len(a))
    vocal, a = vocal[:m], a[:m, :ch]
    mix = np.tanh((vocal + a) / 0.85) * 0.95
    cur = 20 * np.log10(np.sqrt((mix ** 2).mean()) + 1e-9)
    mix = mix * (10 ** ((-15.3 - cur) / 20))
    pk = float(np.abs(mix).max())
    if pk > 0.90:
        mix = mix * (0.90 / pk)
    wav = T / f"segmix-{base_k}-{seg_k}.wav"
    sf.write(str(wav), mix, sr)
    mp3 = DESK / name
    subprocess.run([str(ROOT / "tools/ffmpeg.exe"), "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "320k", str(mp3)], check=True)
    print(f"分段版: base+{base_k} / {t0:.0f}-{t1:.0f}s 用 +{seg_k}  peak {float(np.abs(mix).max()):.3f} "
          f"rms {20*np.log10(np.sqrt((mix**2).mean())+1e-9):.1f}dB -> {mp3.name}")


if __name__ == "__main__":
    main()
