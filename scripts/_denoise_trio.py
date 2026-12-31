"""降噪三档对比：同一首《愿与愁》用 fcpe，denoise=0.4 / 0.6 / 1.0 各出一版到桌面。

用法：rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_denoise_trio.py
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from gradio_client import Client

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "rvc-backend" / "temp" / "src-愿与愁.mp3"
DESK = Path.home() / "Desktop" / "翻唱A-B试听"
FFMPEG = ROOT / "tools" / "ffmpeg.exe"
if not FFMPEG.is_file():
    FFMPEG = ROOT / "tools" / "ffmpeg" / "ffmpeg.exe"
MODEL = "孙燕姿"
ALGO = "fcpe"
VARIANTS = [0.4, 0.6, 1.0]

BASE = dict(
    key_shift=0, vocal_vol=0, inst_vol=0, model_dropdown=MODEL,
    reverb_intensity=0, delay_intensity=0,
    uvr5_agg=10, uvr5_tta=0, uvr5_postprocess=False, uvr5_window_size=512,
    uvr5_high_end_process=False,
    msst_batch_size=1, msst_num_overlap=0.25, msst_normalize=True,
    vocal_postprocess=False, shift_accompaniment=False,
    f0_method="harvest", index_rate=0.75, filter_radius=3,
    svc_f0_method=ALGO, msst_model=False,
)


def run_one(client: Client, den: float) -> dict:
    out = client.predict(song_name_src=str(SRC), denoise=str(den), api_name="/convert", **BASE)
    wav, cache = (out if isinstance(out, (list, tuple)) else (out, None))
    wav = Path(str(wav))
    if not wav.is_file():
        return {"denoise": den, "err": f"没有成品: {wav}"}
    tag = str(den).replace(".", "")
    mp3 = DESK / f"降噪对比_愿与愁_孙燕姿_den{tag}.mp3"
    if FFMPEG.is_file():
        subprocess.run([str(FFMPEG), "-y", "-loglevel", "error", "-i", str(wav),
                        "-b:a", "192k", str(mp3)], check=True)
    else:
        shutil.copy2(wav, mp3)
    return {"denoise": den, "wav": str(wav), "mp3": str(mp3),
            "mp3_mb": round(mp3.stat().st_size / 1048576, 2), "cache": cache}


def main() -> int:
    if not SRC.is_file():
        print(f"缺源音频: {SRC}", file=sys.stderr)
        return 2
    DESK.mkdir(parents=True, exist_ok=True)
    client = Client("http://127.0.0.1:3333/", verbose=False)
    rows = []
    for den in VARIANTS:
        print(f"=== denoise {den} ===", flush=True)
        try:
            r = run_one(client, den)
        except Exception as exc:  # noqa: BLE001
            r = {"denoise": den, "err": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(r, ensure_ascii=False), flush=True)
        rows.append(r)
    (ROOT / "logs" / "denoise_trio.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
