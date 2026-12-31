"""用 BS-RoFormer 分离的人声直接跑 SVC，验证低音段破音是否减轻。

绕过 /convert（它内部固定用 demucs），直接调后端函数：
  _svc_infer(src, model_dir, out, transpose, f0_method)
  postproc.run_chain(vocals=<参考原唱>, converted=<SVC 输出>, out, workdir, denoise=None)
  server._mix(<人声>, <伴奏>, <输出>)
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "rvc-backend"))

import server  # noqa: E402
import postproc  # noqa: E402

RB = ROOT / "rvc-backend"
SRC_DIR = RB / "temp" / "bsr_sep"
DESK = Path.home() / "Desktop" / "翻唱A-B试听"
FF = ROOT / "tools" / "ffmpeg.exe"

MODEL = "孙燕姿2"          # 用户实测：孙燕姿2 动态与电音都优于默认
KEY = 3
F0 = "harvest"


def find(pat: str) -> Path:
    hits = list(SRC_DIR.glob(f"*({pat})*.wav"))
    if not hits:
        raise SystemExit(f"找不到 {pat}: {SRC_DIR}")
    return hits[0]


def main() -> int:
    voc = find("Vocals")          # 参考原唱（也作为 SVC 输入）
    inst = find("Instrumental")   # 伴奏
    model_dir = RB / "models" / MODEL
    work = RB / "temp" / "bsr_work"
    work.mkdir(parents=True, exist_ok=True)

    svc_out = work / "svc.wav"
    print(f"[1/4] SVC: model={MODEL} key={KEY} f0={F0}")
    server._svc_infer(voc, model_dir, svc_out, KEY, F0)

    pp_out = work / "pp.wav"
    print("[2/4] 后处理（参考原唱=BS-RoFormer vocals）")
    postproc.run_chain(voc, svc_out, pp_out, work, denoise=None)

    mix_out = work / "mix.wav"
    print("[3/4] 混音（伴奏=BS-RoFormer Instrumental）")
    server._mix(pp_out, inst, mix_out, 0, 0)

    DESK.mkdir(parents=True, exist_ok=True)
    mp3 = DESK / f"愿与愁_BSR_{MODEL}_key{KEY}.mp3"
    seg = DESK / f"片段57-71_BSR_{MODEL}.mp3"
    print("[4/4] 导出")
    subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(mix_out), "-b:a", "320k", str(mp3)], check=True)
    subprocess.run([str(FF), "-y", "-loglevel", "error", "-ss", "57", "-to", "71", "-i", str(mp3),
                    "-b:a", "320k", str(seg)], check=True)
    print("done ->", mp3.name, "|", seg.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
