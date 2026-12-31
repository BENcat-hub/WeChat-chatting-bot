# -*- coding: utf-8 -*-
"""训练跑满后的一键收尾：训专属 kmeans → 装配 models/孙燕姿2 → 打印就绪信息。

用法（cd rvc-backend 或任意目录）：
    rvc-backend/.venv/Scripts/python.exe -X utf8 scripts/_sv_finish.py [--skip-cluster]

步骤：
1) 找 logs/sy2 里最新 G_*.pth，确认 epoch >= 目标（默认取 configs/sy2.json 的 train.epochs）
2) train-cluster（partial-fit，省内存）→ logs/sy2/kmeans.pt
   - 若已存在 models/孙燕姿2/kmeans_10000.pt 则跳过
3) 装配 models/孙燕姿2/：G_<epoch>.pth + config.json + kmeans_10000.pt
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RB = ROOT / "rvc-backend"
PY = RB / ".venv/Scripts/python.exe"
LOGS = RB / "logs/sy3"
CFG = RB / "configs/sy3.json"
DEST = RB / "models/孙燕姿3"
FILELIST = RB / "filelists/44k3/train.txt"
DATASET = RB / "dataset/aug"


def latest_ckpt(d: Path) -> tuple[int, Path] | tuple[int, None]:
    best: tuple[int, Path] | tuple[int, None] = (0, None)
    for p in d.glob("G_*.pth"):
        m = re.match(r"G_(\d+)$", p.stem)
        if m:
            ep = int(m.group(1))
            if ep > best[0]:
                best = (ep, p)
    return best


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-cluster", action="store_true")
    ap.add_argument("--clusters", type=int, default=10000)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--target-steps", type=int, default=200000)
    ap.add_argument("--stop", dest="stop", action="store_true", default=True,
                    help="收尾前先停训练与看门狗（默认开）")
    ap.add_argument("--keep-running", dest="stop", action="store_false")
    args = ap.parse_args()

    # the fork counts train.epochs in full passes over the filelist, while the
    # user's target (and the loss log) count optimizer steps: convert.
    cfg = {}
    if CFG.is_file():
        cfg = json.loads(CFG.read_text("utf-8"))
    batch = int(cfg.get("train", {}).get("batch_size", 4) or 4)
    n = sum(1 for _ in FILELIST.open("r", encoding="utf-8"))
    per_epoch = max(1, -(-n // batch))
    target = max(1, -(-args.target_steps // per_epoch))
    print(f"目标 {args.target_steps} 步 = {per_epoch} 步/轮 -> epoch {target}")

    if args.stop:
        for name, path in (("trainer", RB / "sv_train.pid"), ("watchdog", RB / "sv_watchdog.lock")):
            if path.is_file():
                try:
                    pid = int(path.read_text("utf-8").strip().split()[0])
                except Exception:
                    continue
                subprocess.call(["taskkill", "/PID", str(pid), "/T", "/F"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print(f"已停 {name} pid={pid}")
        (RB / "sv_watchdog.lock").unlink(missing_ok=True)
        time.sleep(4)

    ep, ckpt = latest_ckpt(LOGS)

    # 以 tensorboard 的 loss/g/total 最后一步为准（它才是 step 语义，
    # epoch 号只是 ckpt 名字；keep_ckpts 会删旧档，末轮可能被跳过）。
    done_steps = None
    try:
        from tensorboard.backend.event_processing.event_accumulator import EventAccumulator
        runs = sorted((LOGS / "lightning_logs").glob("version_*/events.out.tfevents.*"))
        if runs:
            acc = EventAccumulator(str(runs[-1].parent), size_guidance={"scalars": 0})
            acc.Reload()
            done_steps = acc.Scalars("loss/g/total")[-1].step
    except Exception as exc:  # tensorboard 缺失/损坏不阻塞收尾
        print("读 tensorboard 失败:", exc)
    print(f"最新 checkpoint: {ckpt.name if ckpt else '无'} (epoch={ep}) / 目标 {target}")
    if not ckpt:
        print("还没开始存 checkpoint，先等着")
        return 1
    if done_steps is not None:
        print(f"tensorboard 实测 {done_steps} 步")
    if (done_steps is not None and done_steps >= args.target_steps) or        (ep >= target - 1) or args.force:
        pass
    else:
        print(f"还没跑满（epoch {ep}/{target}，{done_steps} 步），先把训练跑完再收尾")
        return 2

    km = LOGS / "kmeans.pt"
    if not args.skip_cluster and (args.force or not km.is_file()):
        cmd = [str(PY), "-X", "utf8", "-m", "so_vits_svc_fork", "train-cluster",
               "-i", "dataset/aug", "-o", str(km), "-n", str(args.clusters),
               "-m", "-p", "-b", "4096"]
        print("训 kmeans:", " ".join(cmd), flush=True)
        rc = subprocess.call(cmd, cwd=str(RB))
        if rc != 0:
            print(f"train-cluster 失败 rc={rc}", flush=True)
            return 3

    DEST.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ckpt, DEST / f"G_{ep}.pth")
    shutil.copy2(CFG, DEST / "config.json")
    if km.is_file():
        shutil.copy2(km, DEST / f"kmeans_{args.clusters}.pt")
    print("装配完成:", DEST)
    for f in sorted(DEST.iterdir()):
        print(f"  {f.name}  {f.stat().st_size/1e6:.0f}MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
