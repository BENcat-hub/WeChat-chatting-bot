# -*- coding: utf-8 -*-
"""训练数据变调增广：每段生成 -3/-2/+2/+3 半音副本，变调不变速。

为什么：模型只在训练集覆盖的音高内能好好发音（孙燕姿2 训练集 p1 160Hz / p99 575Hz）。
《愿与愁》0:57–1:11 这类极低音段整段落在分布外，怎么调后处理都破音。把数据做变调增广后
模型分布能铺到约 100–1000Hz。

用法:
  python -X utf8 scripts/_sv_augment.py --src rvc-backend/train/raw/孙燕姿2 \
      --dst rvc-backend/train/raw/孙燕姿3 --steps -3,-2,2,3
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FFMPEG = ROOT / "tools" / "ffmpeg.exe"


def shift_file(src: Path, dst: Path, semitones: float) -> bool:
    """用 ffmpeg 做变调不变速：asetrate 改采样率（音高），atempo 拉回时长。"""
    rate = 2 ** (semitones / 12)
    af = f"asetrate=44100*{rate:.6f},aresample=44100,atempo={1/rate:.6f}"
    cmd = [str(FFMPEG), "-y", "-loglevel", "error", "-i", str(src), "-af", af,
           "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(dst)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        print(f"[fail] {src.name} {semitones}: {r.stderr.decode('utf-8', 'replace')[:200]}", flush=True)
        return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    ap.add_argument("--steps", default="-3,-2,2,3")
    ap.add_argument("--include-original", action="store_true", default=True)
    args = ap.parse_args()
    src_dir = (ROOT / args.src).resolve() if not Path(args.src).is_absolute() else Path(args.src)
    dst_dir = (ROOT / args.dst).resolve() if not Path(args.dst).is_absolute() else Path(args.dst)
    dst_dir.mkdir(parents=True, exist_ok=True)
    steps = [float(x) for x in args.steps.split(",") if x.strip()]
    wavs = sorted(src_dir.glob("*.wav"))
    if not wavs:
        print(f"没有源片段: {src_dir}")
        return 1
    done = 0
    for i, w in enumerate(wavs, 1):
        base = dst_dir / w.name
        if not base.is_file():
            subprocess.run([str(FFMPEG), "-y", "-loglevel", "error", "-i", str(w),
                            "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(base)], check=False)
        done += 1
        for s in steps:
            tag = f"{int(s):+d}".replace("+", "p").replace("-", "m")
            out = dst_dir / f"{w.stem}_{tag}.wav"
            if out.is_file() and out.stat().st_size > 1024:
                continue
            if shift_file(w, out, s):
                done += 1
        if i % 100 == 0:
            print(f"进度 {i}/{len(wavs)} 段，已产出 {done} 个文件", flush=True)
    print(f"完成：{len(wavs)} 段 -> {done} 个文件 @ {dst_dir}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
