"""给人声轨加空气感 + 微量高频噪声，再混回伴奏，输出降电音版成品。

用法: python -X utf8 scripts/_de_robotize.py <人声pp.wav> <输出mp3名>
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path.cwd()
T = ROOT / "rvc-backend" / "temp"
DESK = Path.home() / "Desktop" / "翻唱A-B试听"


def to_mono(y):
    return y.mean(1) if y.ndim == 2 else y


def air_and_dither(v, sr, shelf_db=3.0, nz_db=-46.0, seed=7, mid_cut_db=0.0):
    n = len(v)
    fr = np.fft.rfftfreq(n, 1 / sr)
    Y = np.fft.rfft(v)
    shelf = 1.0 + (10 ** (shelf_db / 20) - 1.0) * np.clip((fr - 4000) / 4000, 0, 1)
    if mid_cut_db:
        # 2.0k–5.0k 中高的金属感/鼻音带，做平滑下压
        w = np.clip((fr - 2000) / 500, 0, 1) * np.clip((5000 - fr) / 500, 0, 1)
        shelf = shelf * (1.0 - (1.0 - 10 ** (-abs(mid_cut_db) / 20)) * w)
    out = np.fft.irfft(Y * shelf, n)
    rng = np.random.default_rng(seed)
    nz = rng.normal(0, 1, n)
    Nz = np.fft.rfft(nz)
    Nz[fr < 4000] = 0
    nz = np.fft.irfft(Nz, n)
    vr = np.sqrt((out ** 2).mean()) + 1e-9
    nz *= (10 ** (nz_db / 20)) * vr / (np.sqrt((nz ** 2).mean()) + 1e-9)
    return (out + nz).astype(np.float32)


def hf_ratio(x, sr):
    W = 2048
    m = len(x) // W
    S = np.abs(np.fft.rfft(x[: m * W].reshape(m, W) * np.hanning(W), axis=1))
    fr = np.fft.rfftfreq(W, 1 / sr)
    return float(S[:, (fr > 6000) & (fr < 16000)].sum() / (S.sum() + 1e-9))


def main():
    vocal = Path(sys.argv[1]) if len(sys.argv) > 1 else T / "p_lead_pp2.wav"
    name = sys.argv[2] if len(sys.argv) > 2 else "愿与愁_R_降电音.mp3"
    mid_cut = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    y, sr = sf.read(str(vocal), dtype="float32", always_2d=True)
    v = to_mono(y)
    v = air_and_dither(v, sr, mid_cut_db=mid_cut)

    inst = sorted((ROOT / "rvc-backend/cache").glob("stems-*/inst_sum.wav"), key=lambda p: p.stat().st_mtime)[-1]
    kar = sorted((T / "karaoke_full").glob("*_(Instrumental)_*.wav"))[-1]
    a, _ = sf.read(str(inst), dtype="float32", always_2d=True)
    b, _ = sf.read(str(kar), dtype="float32", always_2d=True)
    a = a.mean(1) if a.shape[1] > 1 else a[:, 0]
    b = b.mean(1) if b.shape[1] > 1 else b[:, 0]
    m = min(len(v), len(a), len(b))
    v, a, b = v[:m], a[:m], b[:m] * 0.5
    mix = v + a + b
    mix = np.tanh(mix / 0.85) * 0.95
    cur = 20 * np.log10(np.sqrt((mix ** 2).mean()) + 1e-9)
    mix = mix * (10 ** ((-15.3 - cur) / 20))
    mix *= min(1.0, 0.90 / max(float(np.abs(mix).max()), 1e-9))
    sf.write(str(T / "p_mix_R.wav"), mix, sr)
    mp3 = DESK / name
    subprocess.run(
        [str(ROOT / "tools/ffmpeg.exe"), "-y", "-loglevel", "error", "-i", str(T / "p_mix_R.wav"), "-b:a", "320k", str(mp3)],
        check=True,
    )
    lead = sorted((T / "karaoke_full").glob("*_(Vocals)_*.wav"))[-1]
    l, _ = sf.read(str(lead), dtype="float32", always_2d=True)
    l = to_mono(l)
    print(
        f"R: rms {20*np.log10(np.sqrt((mix**2).mean())+1e-9):.1f}dB peak {float(np.abs(mix).max()):.3f} "
        f"clip {int((np.abs(mix) >= 0.999).sum())} HF {hf_ratio(mix, sr):.4f} (原唱 {hf_ratio(l, sr):.4f}) "
        f"size {mp3.stat().st_size/1e6:.1f}MB"
    )


if __name__ == "__main__":
    main()
