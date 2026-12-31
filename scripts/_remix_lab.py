"""低音"颗粒感"归因实验台。

输入：svc 出来的人声 wav + demucs 的伴奏 wav，本地重混，快速做单变量对照。
每个变体输出：成品 mp3 + 低频纯净度指标。

指标（都只看 60~320Hz 的低音区）：
  mod_idx      短时能量包络的调制指数 std/mean —— 越高越"抖/咕噜"
  flatness     谱平坦度（几何均/算术均）—— 越高越像噪声（颗粒）
  hnr_db       谐波噪声比（自相关峰值）—— 越低越沙哑
  peakiness    低频谱峰尖锐度（峰值/邻域均值）—— 越低越糊

用法：
  python _remix_lab.py <vocal.wav> <inst.wav> <out_tag> [--hpf 110] [--bass-db -2] [--inst-db 0]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

ROOT = Path(__file__).resolve().parents[1]
FFMPEG = ROOT / "tools" / "ffmpeg.exe"
DESK = Path.home() / "Desktop" / "翻唱A-B试听"


def load(p: Path) -> tuple[np.ndarray, int]:
    y, sr = sf.read(str(p), always_2d=True, dtype="float32")
    return y, sr


def highpass(y: np.ndarray, sr: int, hz: float, order: int = 2) -> np.ndarray:
    if hz <= 0:
        return y
    sos = butter(order, hz / (sr / 2), btype="highpass", output="sos")
    return sosfilt(sos, y, axis=0).astype(np.float32)


def low_shelf(y: np.ndarray, sr: int, gain_db: float, corner: float = 180.0) -> np.ndarray:
    """对 corner 以下的低频做整体增益（负=减），一阶低通取出的分量再缩放。"""
    if abs(gain_db) < 0.05:
        return y
    sos = butter(2, corner / (sr / 2), btype="lowpass", output="sos")
    low = sosfilt(sos, y, axis=0).astype(np.float32)
    return (y + (10 ** (gain_db / 20.0) - 1.0) * low).astype(np.float32)


def metrics(path: Path) -> dict:
    y, sr = load(path)
    x = y.mean(axis=1).astype(np.float64)
    win = int(0.02 * sr)          # 20ms
    hop = win // 2
    n = max(1, (x.size - win) // hop)
    frames = np.stack([x[i * hop:i * hop + win] for i in range(n)])
    w = np.hanning(win)
    mag = np.abs(np.fft.rfft(frames * w, axis=1))
    freqs = np.fft.rfftfreq(win, 1 / sr)
    band = (freqs >= 60) & (freqs <= 320)
    mb = mag[:, band] + 1e-12
    e = (mb ** 2).sum(axis=1)
    e = e[e > np.percentile(e, 30)]          # 只去掉近静音帧
    mod_idx = float(np.std(e) / (np.mean(e) + 1e-12))
    flat = float(np.mean(np.exp(np.mean(np.log(mb), axis=1)) / (np.mean(mb, axis=1) + 1e-12)))
    # HNR：低频带通后的自相关峰值（帧均）
    sos = butter(2, [60 / (sr / 2), 320 / (sr / 2)], btype="bandpass", output="sos")
    xb = sosfilt(sos, x)
    hnrs = []
    for i in range(0, xb.size - win, hop * 2):
        seg = xb[i:i + win]
        if seg.size < win:
            break
        seg = seg - seg.mean()
        ac = np.correlate(seg, seg, mode="full")[win - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        lo = int(sr / 400)
        hi = min(int(sr / 60), ac.size - 1)
        if hi <= lo:
            continue
        r = float(ac[lo:hi].max())
        if r > 0.01:
            hnrs.append(10 * np.log10(r / (1 - r)))
    hnr = float(np.median(hnrs)) if hnrs else float("nan")
    # 低频谱峰尖锐度：峰值 / 邻域均值
    prof = mb.mean(axis=0)
    peaks = []
    for i in range(2, prof.size - 2):
        nb = np.mean(np.r_[prof[i - 2:i], prof[i + 1:i + 3]])
        peaks.append(prof[i] / (nb + 1e-12))
    peakiness = float(np.median(peaks)) if peaks else float("nan")
    rms = 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-12)
    return {"file": path.name, "rms_db": round(float(rms), 1),
            "mod_idx": round(mod_idx, 3), "flatness": round(flat, 4),
            "hnr_db": round(hnr, 1), "peakiness": round(peakiness, 2)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("vocal")
    ap.add_argument("inst")
    ap.add_argument("tag")
    ap.add_argument("--hpf", type=float, default=0.0)
    ap.add_argument("--bass-db", type=float, default=0.0)
    ap.add_argument("--inst-db", type=float, default=0.0)
    ap.add_argument("--vocal-db", type=float, default=0.0)
    args = ap.parse_args()

    v, sr = load(Path(args.vocal))
    i, sr2 = load(Path(args.inst))
    if sr != sr2:
        print(f"采样率不一致 {sr} vs {sr2}", file=sys.stderr)
        return 2
    v = highpass(v, sr, args.hpf)
    v = low_shelf(v, sr, args.bass_db)
    if abs(args.vocal_db) > 0.05:
        v = v * (10 ** (args.vocal_db / 20.0))
    if abs(args.inst_db) > 0.05:
        i = i * (10 ** (args.inst_db / 20.0))
    if v.shape[1] < i.shape[1]:
        v = np.repeat(v, i.shape[1], axis=1)
    n = max(len(v), len(i))
    v = np.pad(v, ((0, n - len(v)), (0, 0)))
    i = np.pad(i, ((0, n - len(i)), (0, 0)))
    mix = v + i
    peak = float(np.abs(mix).max())
    if peak > 0.891:
        mix *= 0.891 / peak
    wav = ROOT / "rvc-backend" / "cache" / f"lab-{args.tag}.wav"
    sf.write(str(wav), mix, sr)
    DESK.mkdir(parents=True, exist_ok=True)
    mp3 = DESK / f"低音对照_{args.tag}.mp3"
    subprocess.run([str(FFMPEG), "-y", "-loglevel", "error", "-i", str(wav),
                    "-b:a", "320k", str(mp3)], check=True)
    m = metrics(mp3)
    print(f"[{args.tag}] hpf={args.hpf} bass={args.bass_db} inst={args.inst_db} "
          f"→ {mp3.name} " + " ".join(f"{k}={v}" for k, v in m.items() if k != "file"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
