# -*- coding: utf-8 -*-
"""把 train_src/vocals/*.wav 切成 8~14s 训练片段（44.1k mono 16bit）。

按静音切分后合并/再切，保证每段 8~14s；太短的丢弃，太长的二次切。
输出：rvc-backend/dataset/44k/<speaker>/seg-<mid>-<idx>.wav
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
SR = 44100


def load_mono(path: Path) -> np.ndarray:
    data, sr = sf.read(str(path), always_2d=True, dtype="float32")
    mono = data.mean(axis=1)
    if sr != SR:
        # 简单线性重采样（librosa 在 rvc venv 里未必装）
        try:
            import librosa

            mono = librosa.resample(mono, orig_sr=sr, target_sr=SR)
        except Exception:
            n = int(round(len(mono) * SR / sr))
            idx = np.linspace(0, len(mono) - 1, n)
            mono = np.interp(idx, np.arange(len(mono)), mono).astype("float32")
    return np.ascontiguousarray(mono, dtype="float32")


def split_silence(x: np.ndarray, top_db: float = 35.0) -> list[np.ndarray]:
    try:
        import librosa

        intervals = librosa.effects.split(x, top_db=top_db, frame_length=2048, hop_length=512)
    except Exception:
        # 兜底：按 0.05s 帧能量阈值切
        fl, hop = 2048, 512
        if len(x) < fl:
            return [x]
        frames = np.lib.stride_tricks.sliding_window_view(x, fl)[::hop]
        energy = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
        thr = energy.max() * (10 ** (-top_db / 20))
        mask = energy > thr
        intervals = []
        start = None
        for i, m in enumerate(mask):
            if m and start is None:
                start = i
            elif not m and start is not None:
                intervals.append([start * hop, min(i * hop + fl, len(x))])
                start = None
        if start is not None:
            intervals.append([start * hop, len(x)])
    return [x[a:b] for a, b in intervals if b - a > int(0.25 * SR)]


def pack(parts: list[np.ndarray], lo: float, hi: float) -> list[np.ndarray]:
    """把语音片断合并成 [lo, hi] 秒的块；超过 hi 就硬切。"""
    lo_n, hi_n = int(lo * SR), int(hi * SR)
    out: list[np.ndarray] = []
    buf = np.zeros(0, dtype="float32")
    for p in parts:
        if len(p) >= hi_n:
            # 单片就超长：先处理已有 buf，再切它
            if len(buf) >= lo_n:
                out.append(buf)
            buf = np.zeros(0, dtype="float32")
            pos = 0
            while len(p) - pos >= lo_n:
                take = min(hi_n, len(p) - pos)
                out.append(p[pos:pos + take])
                pos += take
            rest = p[pos:]
            if len(rest) > 0:
                buf = rest
            continue
        if len(buf) + len(p) <= hi_n:
            buf = np.concatenate([buf, p]) if len(buf) else p.copy()
        else:
            if len(buf) >= lo_n:
                out.append(buf)
            buf = p.copy()
        if len(buf) >= hi_n:
            out.append(buf)
            buf = np.zeros(0, dtype="float32")
    if len(buf) >= lo_n:
        out.append(buf)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--speaker", default="孙燕姿2")
    ap.add_argument("--src", default="rvc-backend/train_src/vocals")
    ap.add_argument("--out", default="rvc-backend/dataset/44k")
    ap.add_argument("--lo", type=float, default=8.0)
    ap.add_argument("--hi", type=float, default=14.0)
    ap.add_argument("--top-db", type=float, default=35.0)
    ap.add_argument("--gain", action="store_true", default=True)
    args = ap.parse_args()

    src = ROOT / args.src
    out_dir = ROOT / args.out / args.speaker
    out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(src.glob("*.wav"))
    if not files:
        print(f"no wav under {src}")
        return 1

    total = 0
    secs = 0.0
    for i, f in enumerate(files, 1):
        try:
            x = load_mono(f)
        except Exception as exc:  # noqa: BLE001
            print(f"[skip] {f.name}: {exc}", flush=True)
            continue
        parts = split_silence(x, args.top_db)
        chunks = pack(parts, args.lo, args.hi)
        mid = f.stem
        for j, c in enumerate(chunks):
            if args.gain:
                peak = float(np.abs(c).max())
                if peak > 1e-6:
                    c = c * min(1.0, 0.95 / peak)
            dst = out_dir / f"seg-{mid}-{j:03d}.wav"
            sf.write(str(dst), c, SR, subtype="PCM_16")
            total += 1
            secs += len(c) / SR
        if i % 10 == 0 or i == len(files):
            print(f"[{i}/{len(files)}] segs={total} mins={secs/60:.1f}", flush=True)

    meta = {"speaker": args.speaker, "files": len(files), "segments": total, "minutes": round(secs / 60, 1)}
    (ROOT / "rvc-backend/train_meta/slice.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), "utf-8")
    print("DONE", json.dumps(meta, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
