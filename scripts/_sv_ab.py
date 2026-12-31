# -*- coding: utf-8 -*-
r"""新老模型同参数 A/B：同一首歌、同一套参数，各出一版 mp3 落桌面。

用法：
    rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_sv_ab.py \
        --models 孙燕姿,孙燕姿2 --songs 落叶归根,愿与愁 --algo fcpe

约定：
- 参数一律取「当前后端默认」里我们定下来的那套（db_thresh -45、noise 0.4、
  cluster 0.45、reverb 0），这样两版唯一变量就是模型本身。
- 输出 Desktop\翻唱A-B试听\AB_<歌>_<模型>_<algo>.mp3（320k）。
- 只做转换与落盘；音准/粗糙度指标交给 _f0_cmp.py / _cover_quality.py。
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RB = ROOT / "rvc-backend"
DESK = Path.home() / "Desktop" / "翻唱A-B试听"
FF = ROOT / "tools" / "ffmpeg.exe"
API = "http://127.0.0.1:3333/"

BASE = dict(
    vocal_vol=0, inst_vol=0, reverb_intensity=0, delay_intensity=0,
    uvr5_agg=10, uvr5_tta=0, uvr5_postprocess=False, uvr5_window_size=512,
    uvr5_high_end_process=False, msst_batch_size=1, msst_num_overlap=0.25,
    msst_normalize=True, vocal_postprocess=False, shift_accompaniment=False,
    f0_method="harvest", index_rate=0.75, filter_radius=3, denoise="0",
    msst_model=False,
)


def convert(song: str, model: str, algo: str, key_shift: int) -> Path | None:
    from gradio_client import Client

    src = RB / "temp" / f"src-{song}.mp3"
    if not src.is_file():
        print(f"缺源: {src}", flush=True)
        return None
    c = Client(API, verbose=False)
    out = c.predict(
        song_name_src=str(src), api_name="/convert",
        key_shift=key_shift, model_dropdown=model, svc_f0_method=algo, **BASE,
    )
    wav = Path(str(out[0] if isinstance(out, (list, tuple)) else out))
    if not wav.is_file():
        print(f"转换没产物: {wav}", flush=True)
        return None
    DESK.mkdir(parents=True, exist_ok=True)
    mp3 = DESK / f"AB_{song}_{model}_{algo}.mp3"
    subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(wav),
                    "-b:a", "320k", str(mp3)], check=True)
    print(f"ok {mp3.name} {mp3.stat().st_size/1e6:.1f}MB", flush=True)
    return mp3


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="孙燕姿,孙燕姿2")
    ap.add_argument("--songs", default="落叶归根,愿与愁")
    ap.add_argument("--algo", default="fcpe")
    ap.add_argument("--key-shift", type=int, default=0)
    a = ap.parse_args()

    models = [m.strip() for m in a.models.split(",") if m.strip()]
    songs = [s.strip() for s in a.songs.split(",") if s.strip()]
    made = 0
    for song in songs:
        for model in models:
            if convert(song, model, a.algo, a.key_shift):
                made += 1
    print(f"共 {made} 版 -> {DESK}")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
