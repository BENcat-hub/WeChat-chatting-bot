# -*- coding: utf-8 -*-
"""同一首歌跑一遍 /convert，量墙钟时间（用于验证关掉 WORLD 对齐后的提速）。"""
import sys
import time
from pathlib import Path

from gradio_client import Client, handle_file

src = Path(r"rvc-backend/temp/speedtest-a.mp3").resolve()
t0 = time.time()
c = Client("http://127.0.0.1:3333/", verbose=False)
print("client ready %.1fs" % (time.time() - t0), flush=True)
kw = dict(
    song_name_src=handle_file(str(src)),
    key_shift=0,
    vocal_vol=0,
    inst_vol=0,
    model_dropdown=sys.argv[1] if len(sys.argv) > 1 else "孙燕姿",
    reverb_intensity=0.0,
    delay_intensity=0.0,
    uvr5_agg=10,
    uvr5_tta=False,
    uvr5_postprocess=False,
    uvr5_window_size=512,
    uvr5_high_end_process=False,
    msst_batch_size=1,
    msst_num_overlap=0.3,
    msst_normalize=False,
    vocal_postprocess=False,
    shift_accompaniment=False,
    f0_method="harvest",
    index_rate=0.75,
    filter_radius=3,
    svc_f0_method="harvest",
)
t1 = time.time()
res = c.predict(api_name="/convert", **kw)
print("DONE wall=%.1fs result=%s" % (time.time() - t1, res), flush=True)
