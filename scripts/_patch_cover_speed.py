# -*- coding: utf-8 -*-
"""关掉 101 秒的整轨 WORLD 音高对齐、修音质参数、给流水线加分段计时。"""
import shutil
import time
from pathlib import Path

P = Path("rvc-backend/server.py")
bak = P.with_suffix(".py.bak-speed-%s" % time.strftime("%Y%m%d-%H%M%S"))
shutil.copy2(P, bak)
s = P.read_text(encoding="utf-8")
orig = s

pairs = [
    # 1) 音质：noise_scale 0.30 -> 0.667（so-vits-svc 官方默认）
    ('noise = float(os.environ.get("BACKEND_NOISE_SCALE", "0.30"))',
     'noise = float(os.environ.get("BACKEND_NOISE_SCALE", "0.667"))'),
    # 2) 音高对齐默认关闭（它就是那 101 秒 + 电音元凶）
    ('if inst is not None and os.environ.get("BACKEND_PITCH_ALIGN", "1") != "0":',
     'if inst is not None and os.environ.get("BACKEND_PITCH_ALIGN", "0") != "0":'),
    # 3) 分段计时：demucs
    ('        vocals, inst = _demucs_separate(src)',
     '        _t_dm = time.monotonic()\n'
     '        vocals, inst = _demucs_separate(src)\n'
     '        log(f"[计时] demucs {time.monotonic() - _t_dm:.1f}s")'),
    # 4) 分段计时：svc
    ('        _svc_infer(vdn, picked, converted, int(key_shift or 0), str(f0_method or "harvest"))',
     '        _t_svc = time.monotonic()\n'
     '        _svc_infer(vdn, picked, converted, int(key_shift or 0), str(f0_method or "harvest"))\n'
     '        log(f"[计时] svc {time.monotonic() - _t_svc:.1f}s")'),
    # 5) 分段计时：音高对齐
    ('                rep = pitch_align.align(converted, vdn, aligned)',
     '                _t_al = time.monotonic()\n'
     '                rep = pitch_align.align(converted, vdn, aligned)\n'
     '                log(f"[计时] 音高对齐 {time.monotonic() - _t_al:.1f}s")'),
    # 6) 分段计时：后处理
    ('        processed = postproc.run_chain(vdn, converted, CACHE_DIR / f"pp-{tag}.wav", CACHE_DIR)',
     '        _t_pp = time.monotonic()\n'
     '        processed = postproc.run_chain(vdn, converted, CACHE_DIR / f"pp-{tag}.wav", CACHE_DIR)\n'
     '        log(f"[计时] 后处理 {time.monotonic() - _t_pp:.1f}s")'),
    # 7) 分段计时：混音
    ('        _mix(processed, inst, final_out, vocal_vol, inst_vol)',
     '        _t_mx = time.monotonic()\n'
     '        _mix(processed, inst, final_out, vocal_vol, inst_vol)\n'
     '        log(f"[计时] 混音 {time.monotonic() - _t_mx:.1f}s")'),
    # 8) 该 fork 支持的音质旋钮（cluster_infer_ratio / absolute_thresh）
    ('            noise_scale=noise,\n            f0_method=f0,',
     '            noise_scale=noise,\n'
     '            cluster_infer_ratio=float(os.environ.get("BACKEND_CLUSTER_RATIO", "0.0")),\n'
     '            absolute_thresh=os.environ.get("BACKEND_ABS_THRESH", "0") not in ("0", "", "false", "False"),\n'
     '            f0_method=f0,'),
    # 9) 日志里带上 cluster 比例，方便回看
    ('        log(f"svc 进程内推理: f0={f0} t={transpose} n={noise} db={db_thresh} ch={chunk} len={len(audio)/svc.target_sample:.1f}s")',
     '        log(f"svc 进程内推理: f0={f0} t={transpose} n={noise} cl={os.environ.get(chr(66)+chr(65)+chr(67)+chr(75)+chr(69)+chr(78)+chr(68)+chr(95)+chr(67)+chr(76)+chr(85)+chr(83)+chr(84)+chr(69)+chr(82)+chr(95)+chr(82)+chr(65)+chr(84)+chr(73)+chr(79), chr(48)+chr(46)+chr(48))} db={db_thresh} ch={chunk} len={len(audio)/svc.target_sample:.1f}s")'),
]

miss = []
for old, new in pairs:
    if old not in s:
        miss.append(old[:60])
        continue
    s = s.replace(old, new, 1)

if miss:
    print("NOT FOUND:")
    for m in miss:
        print("  ", m)
if s == orig:
    print("nothing changed")
else:
    P.write_text(s, encoding="utf-8")
    print("patched ->", P, "backup:", bak.name)
