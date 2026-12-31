# -*- coding: utf-8 -*-
"""同一份 SVC 输出 / 同一份伴奏，用不同后处理配置出对照成品。

用法: python -X utf8 scripts/_ab_post.py <tag> [输出名]
env 由调用方设置（BACKEND_DYN_MAX_DB / BACKEND_DENOISE_STRENGTH 等）。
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
import postproc  # noqa: E402


def newest(pattern, root=C):
    items = sorted(root.glob(pattern), key=lambda p: p.stat().st_mtime)
    return items[-1] if items else None


def main():
    tag = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else f"愿与愁_{tag}.mp3"
    svc = newest("svc-bbe3920b*.wav")
    lead = None
    for d in sorted(C.glob("kara-*/"), key=lambda p: p.stat().st_mtime, reverse=True):
        v = list(d.glob("*_(Vocals)_*.wav"))
        if v:
            lead = v[0]
            break
    inst = newest("inst-mix-*.wav")
    pp = C / f"pp-ab-{tag}.wav"
    postproc.run_chain(lead, svc, pp, C / f"ppabw-{tag}", denoise=None)
    v, sr = sf.read(str(pp), dtype="float32", always_2d=True)
    a, _ = sf.read(str(inst), dtype="float32", always_2d=True)
    n = min(len(v), len(a))
    v, a = v[:n], a[:n]
    ch = max(v.shape[1], a.shape[1])
    v = np.repeat(v, ch, axis=1) if v.shape[1] < ch else v
    a = np.repeat(a, ch, axis=1) if a.shape[1] < ch else a
    mix = v + a
    mix = np.tanh(mix / 0.85) * 0.95
    cur = 20 * np.log10(np.sqrt((mix ** 2).mean()) + 1e-9)
    mix = mix * (10 ** ((-15.3 - cur) / 20))
    pk = float(np.abs(mix).max())
    if pk > 0.90:
        mix = mix * (0.90 / pk)
    out = T / f"ab-{tag}.wav"
    sf.write(str(out), mix, sr)
    mp3 = DESK / name
    subprocess.run([str(ROOT / "tools/ffmpeg.exe"), "-y", "-loglevel", "error", "-i", str(out), "-b:a", "320k", str(mp3)], check=True)
    pp_pk = float(np.abs(v).max())
    print(f"{tag}: pp_peak {pp_pk:.3f} mix_peak {float(np.abs(mix).max()):.3f} "
          f"rms {20*np.log10(np.sqrt((mix**2).mean())+1e-9):.1f}dB clip {int((np.abs(mix)>=0.999).sum())} -> {mp3.name}")


if __name__ == "__main__":
    main()
