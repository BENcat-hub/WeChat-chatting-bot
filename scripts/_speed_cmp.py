# -*- coding: utf-8 -*-
"""对比不同 svc f0 方法的墙钟时间（热模型）。"""
import sys
import time
from pathlib import Path

from gradio_client import Client

c = Client("http://127.0.0.1:3333/", verbose=False)
base = dict(key_shift=0, vocal_vol=0, inst_vol=0, model_dropdown="孙燕姿",
            reverb_intensity=0.0, delay_intensity=0.0, uvr5_agg=10, uvr5_tta=False,
            uvr5_postprocess=False, uvr5_window_size=512, uvr5_high_end_process=False,
            msst_batch_size=1, msst_num_overlap=0.3, msst_normalize=False,
            vocal_postprocess=False, shift_accompaniment=False, index_rate=0.75,
            filter_radius=3, f0_method="harvest")
for tag, f0 in (("b", "parselmouth"), ("c", "harvest")):
    src = str(Path(f"rvc-backend/temp/speedtest-{tag}.mp3").resolve())
    t = time.time()
    try:
        out = c.predict(api_name="/convert", song_name_src=src, svc_f0_method=f0, **base)
        print(f"[{f0}] wall={time.time()-t:.1f}s out={Path(out[0]).name} cache={out[1]}", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"[{f0}] ERR {type(e).__name__} {str(e)[:200]} wall={time.time()-t:.1f}s", flush=True)
