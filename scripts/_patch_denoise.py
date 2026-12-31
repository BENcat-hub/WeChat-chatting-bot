#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""E 步：降噪默认开到 0.6，并允许单次请求覆盖（denoise 参数）。

背景（2026-11-18 用户：「人声颗粒感还是比较重，加点降噪」）：
- postproc.DENOISE_STRENGTH 原默认 0.0（谱减彻底关掉，因为 1.6 会把气声削成音乐噪声）。
- 现在默认 0.6：谱减强度只有 1.6 的 37.5%，掩蔽仍沿时间轴平滑，保气声但压住沙粒。
- run_chain 支持 denoise=<float> 覆盖（>=0 生效；<0 用模块默认），
  server 侧暴露 denoise 参数（-1 = 用默认），方便 0.4/0.6/1.0 三版对照。
"""
import io
import os
import shutil
import time

PP = os.path.join("rvc-backend", "postproc.py")
SRV = os.path.join("rvc-backend", "server.py")


def patch_postproc():
    with io.open(PP, encoding="utf-8") as fh:
        src = fh.read()
    if 'BACKEND_DENOISE_STRENGTH", 0.6' in src:
        print("postproc: already patched")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(PP, PP + ".bak-denoise-" + stamp)

    old = 'DENOISE_STRENGTH = float(os.environ.get("BACKEND_DENOISE_STRENGTH", 0.0))'
    new = ('# 2026-11-18：默认 0.6（原 0）。0 完全不降噪 → svc 的沙粒全留着；1.6 曾把气声\n'
           '# 削成音乐噪声。0.6 = 谱减强度约为 1.6 的 37.5%，压颗粒但留换气。\n'
           'DENOISE_STRENGTH = float(os.environ.get("BACKEND_DENOISE_STRENGTH", 0.6))')
    assert old in src, "找不到 DENOISE_STRENGTH 默认值"
    src = src.replace(old, new, 1)

    old_rc = ('def run_chain(vocals: Path, converted: Path, out: Path, workdir: Path) -> Path:\n'
              '    """把后处理串起来：converted 是 svc 的输出，vocals 是参考人声。"""\n'
              '    workdir.mkdir(parents=True, exist_ok=True)')
    new_rc = ('def run_chain(vocals: Path, converted: Path, out: Path, workdir: Path,\n'
              '              denoise: float | None = None) -> Path:\n'
              '    """把后处理串起来：converted 是 svc 的输出，vocals 是参考人声。\n\n'
              '    denoise: 本次的谱减强度；None 或 <0 用模块默认 DENOISE_STRENGTH。\n'
              '    """\n'
              '    workdir.mkdir(parents=True, exist_ok=True)\n'
              '    _strength = DENOISE_STRENGTH if denoise is None or float(denoise) < 0 else float(denoise)')
    assert old_rc in src, "找不到 run_chain 定义"
    src = src.replace(old_rc, new_rc, 1)

    old_body = ('    if DENOISE_STRENGTH > 0:\n'
                '        # 谱减只在显式要求时做（默认 0）：1.6 的强度会把气声削成音乐噪声，\n'
                '        # 听感就是「颗粒感重、不通透」。\n'
                '        den = workdir / "pp-denoise.wav"\n'
                '        denoise_vocals(converted, den, DENOISE_STRENGTH)')
    new_body = ('    if _strength > 0:\n'
                '        den = workdir / "pp-denoise.wav"\n'
                '        denoise_vocals(converted, den, _strength)')
    assert old_body in src, "找不到谱减调用块"
    src = src.replace(old_body, new_body, 1)

    with io.open(PP, "w", encoding="utf-8", newline="") as fh:
        fh.write(src)
    print("patched postproc.py backup .bak-denoise-" + stamp)


def patch_server():
    with io.open(SRV, encoding="utf-8") as fh:
        src = fh.read()
    if "denoise: float = -1" in src:
        print("server: already patched")
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(SRV, SRV + ".bak-denoise-" + stamp)

    old_sig = '            svc_f0_method: str = "",'
    assert old_sig in src, "找不到 convert 签名锚点"
    new_sig = ('            svc_f0_method: str = "",\n'
               '            denoise: float = -1,   # 谱减强度；-1 = 用后端默认（BACKEND_DENOISE_STRENGTH）')
    src = src.replace(old_sig, new_sig, 1)

    old_call = "        processed = postproc.run_chain(vdn, converted, CACHE_DIR / f\"pp-{tag}.wav\", CACHE_DIR)"
    if old_call not in src:
        raise SystemExit("找不到 run_chain 调用")
    new_call = ("        processed = postproc.run_chain(vdn, converted, CACHE_DIR / f\"pp-{tag}.wav\", CACHE_DIR,\n"
                "                                     denoise=float(denoise))")
    src = src.replace(old_call, new_call, 1)

    old_ui = '            s_f0 = gr.Textbox(value="", label="svc_f0_method")'
    if old_ui in src:
        src = src.replace(old_ui, old_ui + '\n            s_denoise = gr.Number(value=-1, label="denoise(-1=默认)")', 1)

    with io.open(SRV, "w", encoding="utf-8", newline="") as fh:
        fh.write(src)
    print("patched server.py backup .bak-denoise-" + stamp)


if __name__ == "__main__":
    patch_postproc()
    patch_server()
