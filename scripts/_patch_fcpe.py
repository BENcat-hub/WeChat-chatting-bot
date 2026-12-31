#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""D 步：给 so-vits-svc-fork 注入 fcpe f0 提取器，并让缓存指纹区分 svc_f0。

问题：fork 4.2.30 的 compute_f0 只认 crepe/crepe-tiny/parselmouth/dio/harvest，
`fcpe` 会被 _svc_infer 的白名单折成 harvest（等于换了名字没换算法），
而且 `_fingerprint(src, size, model, key_shift, f0_method)` 不含 svc_f0 ——
同一首歌换 svc 算法会命中旧缓存，矩阵全是假数据。

做法：
1) monkeypatch `so_vits_svc_fork.f0.compute_f0`：method == "fcpe" 时走 torchfcpe
   （spawn_bundled_infer_model()，自带权重），**断言帧数 == p_len**，不符直接抛错。
2) `_svc_infer` 白名单加 "fcpe"。
3) `tag = _fingerprint(..., f0_method, _svc_f0)`。
"""
import io
import os
import shutil
import time

SERVER = os.path.join("rvc-backend", "server.py")

FCPE_BLOCK = '''
# === fcpe f0 提取器（2026-11-18 注入）===
# so-vits-svc-fork 4.2.30 只认 crepe/crepe-tiny/parselmouth/dio/harvest。
# torchfcpe 自带权重（spawn_bundled_infer_model），把 compute_f0 的 "fcpe" 分支补上，
# 这样后端白名单里加 fcpe 才是真的换算法，而不是被折成 harvest。
_FCPE_MODEL = None


def _get_fcpe():
    global _FCPE_MODEL
    if _FCPE_MODEL is None:
        from torchfcpe import spawn_bundled_infer_model

        _FCPE_MODEL = spawn_bundled_infer_model()
        log("[fcpe] torchfcpe 模型已载入（bundled infer model）")
    return _FCPE_MODEL


def _install_fcpe() -> bool:
    """把 fcpe 分支挂到 so_vits_svc_fork.f0.compute_f0 上（幂等）。"""
    try:
        import types

        import numpy as np
        import torch
        from so_vits_svc_fork import f0 as svc_f0_mod
    except Exception as exc:  # noqa: BLE001
        log(f"[fcpe] 注入失败（缺依赖）: {exc}")
        return False
    if getattr(svc_f0_mod.compute_f0, "_dsh_fcpe", False):
        return True

    orig = svc_f0_mod.compute_f0

    def compute_f0(wav_numpy, p_len=None, sampling_rate=44100, hop_length=512, method="dio", **kwargs):
        if str(method).strip().lower() != "fcpe":
            return orig(wav_numpy, p_len=p_len, sampling_rate=sampling_rate,
                        hop_length=hop_length, method=method, **kwargs)
        import time as _time

        t0 = _time.time()
        wav = np.asarray(wav_numpy, dtype=np.float32).copy()
        q = float(np.quantile(np.abs(wav), 0.999)) or 1.0
        wav = wav / q
        target_len = int(p_len or (wav.shape[0] // hop_length))
        model = _get_fcpe()
        audio = torch.from_numpy(wav).unsqueeze(0)
        with torch.no_grad():
            out = model.infer(
                audio,
                sr=int(sampling_rate),
                decoder_mode="local_argmax",
                threshold=0.006,
                interp_uv=True,
                output_interp_target_length=target_len,
            )
        f0 = out.detach().cpu().numpy().reshape(-1).astype(np.float32)
        if f0.shape[0] != target_len:
            raise RuntimeError(
                f"[fcpe] 帧数不符：{f0.shape[0]} != {target_len}（不静默回落）"
            )
        log(f"[fcpe] F0 inference time: {_time.time() - t0:.3f}s len={target_len}")
        return f0

    compute_f0._dsh_fcpe = True
    svc_f0_mod.compute_f0 = compute_f0
    # inference.core 里可能是 from ... import compute_f0 的直引，两边都换掉
    try:
        from so_vits_svc_fork.inference import core as svc_core

        if getattr(svc_core, "compute_f0", None) is orig:
            svc_core.compute_f0 = compute_f0
    except Exception:  # noqa: BLE001
        pass
    log("[fcpe] compute_f0 补丁已生效（method=fcpe 走 torchfcpe）")
    return True


_FCPE_OK = _install_fcpe()
# === fcpe 注入结束 ===
'''


def main():
    with io.open(SERVER, encoding="utf-8") as fh:
        src = fh.read()
    if "_dsh_fcpe" in src:
        raise SystemExit("already patched")

    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(SERVER, SERVER + ".bak-fcpe-" + stamp)

    # 1) fcpe 块插在 OUTPUT_DIR 定义之后（log() 已定义、常量都在）
    anchor = "OUTPUT_DIR = _resolve_output_dir()\n"
    assert anchor in src, "找不到 OUTPUT_DIR 锚点"
    src = src.replace(anchor, anchor + FCPE_BLOCK, 1)

    # 2) 白名单加 fcpe
    old_wl = '    SVC_F0_ALLOWED = ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest")'
    new_wl = ('    # 2026-11-18：fcpe 由本文件的 _install_fcpe() 注入（torchfcpe 自带权重）\n'
              '    SVC_F0_ALLOWED = ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest", "fcpe")')
    assert old_wl in src, "找不到白名单锚点"
    src = src.replace(old_wl, new_wl, 1)

    # 3) 请求侧白名单（svc_f0_method 归一化处）
    old_req = '        if _svc_f0 not in ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest"):'
    new_req = '        if _svc_f0 not in ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest", "fcpe"):'
    assert old_req in src, "找不到 svc_f0 归一化锚点"
    src = src.replace(old_req, new_req, 1)

    # 4) 指纹带上 svc_f0（_svc_f0 原本在 tag 之后才算，这里提前算一份，值完全相同）
    old_tag = '    tag = _fingerprint(src.name, src.stat().st_size, picked.name, key_shift, f0_method)'
    pre = ('    # 2026-11-18：svc_f0 必须进缓存指纹，否则换算法会命中旧缓存（矩阵全是假数据）\n'
           '    _svc_f0 = str(svc_f0_method or "").strip().lower()\n'
           '    if not _svc_f0:\n'
           '        _svc_f0 = os.environ.get("BACKEND_SVC_F0_DEFAULT", "dio").strip().lower()\n'
           '    if _svc_f0 not in ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest", "fcpe"):\n'
           '        _svc_f0 = "dio"\n')
    new_tag = (pre +
               '    tag = _fingerprint(src.name, src.stat().st_size, picked.name, key_shift, f0_method, _svc_f0)')
    assert old_tag in src, "找不到指纹锚点"
    src = src.replace(old_tag, new_tag, 1)

    with io.open(SERVER, "w", encoding="utf-8", newline="") as fh:
        fh.write(src)
    print("patched", SERVER, "backup .bak-fcpe-" + stamp)


if __name__ == "__main__":
    main()
