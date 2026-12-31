#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""F 步：两首歌 × 多个 f0 提取器，各出一版，落桌面「翻唱A-B试听」，并算音准/耗时。

用法（wechat-ai-stack 目录下）：
    rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_f0_matrix.py \
        --songs 愿与愁,晴天 --algos harvest,dio,crepe-tiny,crepe,fcpe --denoise 0.6

产物：
    Desktop\翻唱A-B试听\f0对比_<歌>_<模型>_<algo>.mp3
    logs/f0_matrix.md  +  桌面\f0对比表.txt

说明：
- 每个算法用 svc_f0_method 指定；f0_method 固定 harvest（那是 RVC 分支的参数，本后端不用）。
- denoise 用字符串传（后端按 float 解析，-1 = 用默认 0.6）。
- 音准：参考 = rvc-backend/cache/stems-*/vocals.wav（最近一次 demucs 分离），
  cand = svc 输出（cache 里的 svc-*.wav，最近一次）；pyworld.dio 16k/10ms 比基频。
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "cover-backend.log")
DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop", "翻唱A-B试听")
FFMPEG = os.path.join(ROOT, "tools", "ffmpeg.exe")
if not os.path.isfile(FFMPEG):
    FFMPEG = os.path.join(ROOT, "tools", "ffmpeg", "ffmpeg.exe")

BASE_ARGS = dict(
    key_shift=0, vocal_vol=0, inst_vol=0, reverb_intensity=0, delay_intensity=0,
    uvr5_agg=10, uvr5_tta=0, uvr5_postprocess=False, uvr5_window_size=512,
    uvr5_high_end_process=False, msst_batch_size=1, msst_num_overlap=0.25,
    msst_normalize=True, vocal_postprocess=False, shift_accompaniment=False,
    f0_method="harvest", index_rate=0.75, filter_radius=3,
    msst_model=False,
)


def log_size():
    try:
        return os.path.getsize(LOG)
    except OSError:
        return 0


def tail_since(offset):
    try:
        with open(LOG, "rb") as fh:
            fh.seek(offset)
            raw = fh.read()
    except OSError:
        return []
    raw = raw.replace(b"\x00", b"")
    return raw.decode("utf-8", "replace").splitlines()


def f0_compare(ref_wav, cand_wav):
    import librosa
    import numpy as np
    import pyworld as pw
    import soundfile as sf

    def f0_of(path):
        y, sr = sf.read(path, dtype="float64", always_2d=True)
        y = y.mean(axis=1)
        if sr != 16000:
            y = librosa.resample(y, orig_sr=sr, target_sr=16000).astype(np.float64)
        f0, _ = pw.dio(y, 16000, frame_period=10.0)
        return f0

    ref = f0_of(ref_wav)
    cand = f0_of(cand_wav)
    n = min(len(ref), len(cand))
    a, b = ref[:n], cand[:n]
    m = (a > 0) & (b > 0)
    if m.sum() < 50:
        return None
    cents = np.abs(1200 * np.log2(b[m] / a[m]))
    return {
        "frames": int(m.sum()),
        "median_cents": float(np.median(cents)),
        "pct_over_100c": float((cents > 100).mean() * 100),
    }


def newest(pattern):
    hits = sorted(glob.glob(pattern), key=os.path.getmtime)
    return hits[-1] if hits else None


def to_mp3(wav, dst):
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", wav, "-b:a", "192k", dst],
                   check=True, capture_output=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--songs", default="愿与愁,晴天")
    ap.add_argument("--algos", default="harvest,dio,crepe-tiny,crepe,fcpe")
    ap.add_argument("--denoise", default="0.6")
    ap.add_argument("--model", default="孙燕姿")
    ap.add_argument("--outdir", default=DESKTOP)
    ap.add_argument("--srcs", default="", help="覆盖音源：愿与愁=C:\\path\\a.mp3,晴天=C:\\path\\b.mp3")
    args = ap.parse_args()

    from gradio_client import Client

    os.makedirs(args.outdir, exist_ok=True)
    src_map = {}
    for item in filter(None, [s.strip() for s in args.srcs.split(",")]):
        k, v = item.split("=", 1)
        src_map[k.strip()] = v.strip()
    for song in [s.strip() for s in args.songs.split(",") if s.strip()]:
        src_map.setdefault(song, os.path.join(ROOT, "rvc-backend", "temp", f"src-{song}.mp3"))

    client = Client("http://127.0.0.1:3333/")
    rows = []
    for song in [s.strip() for s in args.songs.split(",") if s.strip()]:
        src = src_map[song]
        if not os.path.isfile(src):
            print(f"!! 缺音源 {song}: {src}", flush=True)
            continue
        for algo in [a.strip() for a in args.algos.split(",") if a.strip()]:
            print(f"\n=== {song} / {algo} ===", flush=True)
            off = log_size()
            t0 = time.time()
            err = ""
            out_path = ""
            try:
                res = client.predict(song_name_src=src, model_dropdown=args.model,
                                     svc_f0_method=algo, denoise=str(args.denoise),
                                     api_name="/convert", **BASE_ARGS)
                out_path = res[0] if isinstance(res, (list, tuple)) else str(res)
                cached = bool(res[1]) if isinstance(res, (list, tuple)) and len(res) > 1 else False
            except Exception as exc:  # noqa: BLE001
                err = f"{type(exc).__name__}: {exc}"
                cached = False
            wall = time.time() - t0
            lines = tail_since(off)
            import re as _re
            stages = {}
            for ln in lines:
                if "[计时]" in ln:
                    m = _re.search(r"\[计时\]\s*(\S+?)\s+([\d.]+)s", ln)
                    if m:
                        stages[m.group(1)] = m.group(2)
            f0_times = [ln for ln in lines if "F0 inference time" in ln]
            row = {
                "song": song, "algo": algo, "wall_s": round(wall, 1),
                "svc_s": stages.get("svc"), "demucs_s": stages.get("demucs"),
                "post_s": stages.get("后处理"), "mix_s": stages.get("混音"),
                "f0_calls": len(f0_times), "cached": cached,
                "out": out_path, "err": err[:160],
            }
            if not err and out_path and os.path.isfile(out_path):
                dst = os.path.join(args.outdir, f"f0对比_{song}_{args.model}_{algo}.mp3")
                try:
                    to_mp3(out_path, dst)
                    row["mp3"] = dst
                    row["mp3_mb"] = round(os.path.getsize(dst) / 1048576, 1)
                except Exception as exc:  # noqa: BLE001
                    row["mp3_err"] = str(exc)[:120]
                ref = newest(os.path.join(ROOT, "rvc-backend", "cache", "stems-*", "vocals.wav"))
                cand = newest(os.path.join(ROOT, "rvc-backend", "cache", "svc-*.wav"))
                if ref and cand:
                    try:
                        row.update(f0_compare(ref, cand) or {})
                    except Exception as exc:  # noqa: BLE001
                        row["pitch_err"] = str(exc)[:120]
            print(json.dumps(row, ensure_ascii=False), flush=True)
            rows.append(row)

    md = ["# f0 算法对比（《愿与愁》《晴天》 × 孙燕姿）", "",
          "| 歌 | 算法 | 全链(s) | svc(s) | 后处理(s) | 中位音分偏差 | >100c 占比 | 大小(MB) |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append("| {song} | {algo} | {wall_s} | {svc_s} | {post_s} | {median_cents} | {pct_over_100c} | {mp3_mb} |".format(
            median_cents=("—" if r.get("median_cents") is None else f"{r['median_cents']:.1f}"),
            pct_over_100c=("—" if r.get("pct_over_100c") is None else f"{r['pct_over_100c']:.1f}%"),
            **{k: r.get(k, "—") for k in ("song", "algo", "wall_s", "svc_s", "post_s", "mp3_mb")}))
    text = "\n".join(md)
    with open(os.path.join(ROOT, "logs", "f0_matrix.md"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    with open(os.path.join(args.outdir, "f0对比表.txt"), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    with open(os.path.join(ROOT, "logs", "f0_matrix.json"), "w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    print("\n" + text)
    print(f"\n表: {os.path.join(ROOT, 'logs', 'f0_matrix.md')}")
    print(f"成品目录: {args.outdir}")


if __name__ == "__main__":
    main()
