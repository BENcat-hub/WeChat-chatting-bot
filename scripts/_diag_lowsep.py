"""诊断 karaoke 分离在低音段（0:57–1:11）的质量。

问题假设：mel_band_roformer_karaoke 在 <160Hz 分不开主唱与和声，
两轨互相串音 → SVC 只转主唱轨时把和声当主唱转 → 低音段破音/跑调。
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyworld as pw
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
RB = ROOT / "rvc-backend"
TOOLS = ROOT / "tools"

VOCALS = RB / "cache" / "stems-1795622447643" / "vocals.wav"
OUT = RB / "temp" / "diag_kara"
SEG = (57.0, 71.0)


def separate(src: Path, out: Path) -> tuple[Path, Path]:
    from audio_separator.separator import Separator

    if out.is_dir():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    sep = Separator(
        model_file_dir=str(RB / "models_sep" / "soulx"),
        output_dir=str(out),
        use_autocast=True,
    )
    sep.load_model(model_filename="mel_band_roformer_karaoke_becruily.ckpt")
    files = sep.separate(str(src))
    lead = next((out / f for f in files if "Vocals" in f or "vocal" in f.lower()), None)
    harm = next((out / f for f in files if "Instrumental" in f or "inst" in f.lower()), None)
    if lead is None or harm is None:
        raise RuntimeError(f"分离输出异常: {files}")
    return lead, harm


def analyze(path: Path) -> dict:
    y, sr = sf.read(str(path), dtype="float64")
    if y.ndim > 1:
        y = y.mean(axis=1)
    a, b = int(SEG[0] * sr), int(SEG[1] * sr)
    seg = y[a:b]
    f0, t = pw.dio(seg, sr, frame_period=10.0)
    f0 = pw.stft_f0_fine(f0) if hasattr(pw, "stft_f0_fine") else f0
    voiced = f0 > 0
    # 20ms 帧能量
    hop = int(sr * 0.01)
    env = np.array([np.sqrt(np.mean(seg[i:i + hop] ** 2)) for i in range(0, len(seg) - hop, hop)])
    db = 20 * np.log10(env + 1e-9)
    # f0 帧与能量帧对齐（10ms 一帧）
    n = min(len(f0), len(db))
    return {
        "path": path.name,
        "dur": len(seg) / sr,
        "voiced_ratio": float(voiced.mean()),
        "f0_med": float(np.median(f0[voiced])) if voiced.any() else 0.0,
        "f0_p10": float(np.percentile(f0[voiced], 10)) if voiced.any() else 0.0,
        "f0_p90": float(np.percentile(f0[voiced], 90)) if voiced.any() else 0.0,
        "low_ratio": float((f0[voiced] < 160).mean()) if voiced.any() else 0.0,
        "db_med": float(np.median(db)),
        "_f0": f0[:n],
        "_db": db[:n],
    }


def overlap(a: dict, b: dict) -> dict:
    f0a, dba = a["_f0"], a["_db"]
    f0b, dbb = b["_f0"], b["_db"]
    n = min(len(f0a), len(f0b))
    f0a, dba, f0b, dbb = f0a[:n], dba[:n], f0b[:n], dbb[:n]
    both = (f0a > 0) & (f0b > 0)
    cents = np.abs(1200 * np.log2(np.maximum(f0a, 1e-6) / np.maximum(f0b, 1e-6)))
    same = both & (cents < 50)
    # 能量都不小（>-50dB）的帧里，两条人声同时发声的比例
    loud = (dba > -50) & (dbb > -50)
    return {
        "both_voiced": float(both.mean()),
        "same_pitch_lt50c": float(same.sum() / max(both.sum(), 1)),
        "both_loud": float(loud.mean()),
        "dba_med": float(np.median(dba)),
        "dbb_med": float(np.median(dbb)),
        "energy_gap_db": float(np.median(dba) - np.median(dbb)),
    }


def main() -> int:
    if not VOCALS.is_file():
        print("缺 vocals:", VOCALS)
        return 1
    print("输入:", VOCALS.name, "段:", SEG)
    lead, harm = separate(VOCALS, OUT)
    a = analyze(lead)
    b = analyze(harm)
    print(f"\n【主唱轨】{a['path']}  voiced={a['voiced_ratio']*100:.1f}%  "
          f"f0 中位={a['f0_med']:.0f}Hz (p10 {a['f0_p10']:.0f} / p90 {a['f0_p90']:.0f})  "
          f"<160Hz 占比={a['low_ratio']*100:.1f}%  中位电平={a['db_med']:.1f}dB")
    print(f"【和声轨】{b['path']}  voiced={b['voiced_ratio']*100:.1f}%  "
          f"f0 中位={b['f0_med']:.0f}Hz (p10 {b['f0_p10']:.0f} / p90 {b['f0_p90']:.0f})  "
          f"<160Hz 占比={b['low_ratio']*100:.1f}%  中位电平={b['db_med']:.1f}dB")
    ov = overlap(a, b)
    print(f"\n【串音】两轨同时有声={ov['both_voiced']*100:.1f}%  "
          f"其中音高差<50音分={ov['same_pitch_lt50c']*100:.1f}%  "
          f"两轨同时>-50dB={ov['both_loud']*100:.1f}%  "
          f"能量差={ov['energy_gap_db']:.1f}dB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
