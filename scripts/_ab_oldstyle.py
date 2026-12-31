"""老派复刻对照：用 2026-10-27 那版落叶归根的参数组合跑两首歌。

老版参数（从会话历史挖出）：f0=harvest, cluster 0.30(本模型无 cluster 模型→归0),
reverb_intensity=4, 无谱减降噪, 320k stereo, 链 gate→dynamics→clean。
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "rvc-backend"))
DESK = Path.home() / "Desktop" / "翻唱A-B试听"
FF = ROOT / "tools" / "ffmpeg.exe"

from gradio_client import Client  # noqa: E402

BASE = dict(key_shift=0, vocal_vol=0, inst_vol=0, model_dropdown="孙燕姿",
            delay_intensity=0, uvr5_agg=10, uvr5_tta=0, uvr5_postprocess=False,
            uvr5_window_size=512, uvr5_high_end_process=False, msst_batch_size=1,
            msst_num_overlap=0.25, msst_normalize=True, vocal_postprocess=False,
            shift_accompaniment=False, f0_method="harvest", index_rate=0.75,
            filter_radius=3, msst_model=False)


def run(src: Path, out_name: str, *, f0: str, denoise: str, reverb: int) -> None:
    c = Client("http://127.0.0.1:3333/", verbose=False)
    kw = dict(BASE, svc_f0_method=f0, denoise=denoise, reverb_intensity=reverb)
    out = c.predict(song_name_src=str(src), api_name="/convert", **kw)
    wav = Path(str(out[0] if isinstance(out, (list, tuple)) else out))
    mp3 = DESK / out_name
    subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(wav),
                    "-b:a", "320k", str(mp3)], check=True)
    print(f"[done] {out_name}  wav={wav.name}  {mp3.stat().st_size} bytes", flush=True)


if __name__ == "__main__":
    jobs = [
        ("src-愿与愁-old3.mp3", "老派复刻_愿与愁_harvest_混响4_无降噪.mp3", "harvest", "0", 4),
        ("src-落叶归根.mp3", "老派复刻_落叶归根_harvest_混响4_无降噪.mp3", "harvest", "0", 4),
        ("src-落叶归根.mp3", "现参数_落叶归根_crepe_降噪0.6_无混响.mp3", "crepe", "0.6", 0),
    ]
    for src_name, out_name, f0, dn, rev in jobs:
        src = ROOT / "rvc-backend" / "temp" / src_name
        if not src.is_file():
            print(f"[skip] 缺源 {src_name}", flush=True)
            continue
        try:
            run(src, out_name, f0=f0, denoise=dn, reverb=rev)
        except Exception as exc:  # noqa: BLE001
            print(f"[fail] {out_name}: {exc}", flush=True)
