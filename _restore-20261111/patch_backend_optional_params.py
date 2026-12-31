# -*- coding: utf-8 -*-
"""让 rvc-backend 的 /convert 吸收插件会发的可选参数（2026-11-11）

背景：重写后的 330 行骨架 convert() 少声明了 msst_model / msst_use_tta / svc_f0_method，
插件一传就 TypeError 整个请求失败。这里把三个参数补进签名（仅记录，不改分离流程），
并在 Gradio 界面上接线，保证 parameters_info 里有名字 —— 但插件侧已加白名单校验，
即使不重启后端也能跑（当前实例是提权启动的，重启需要 UAC）。
"""
import shutil
import sys
from pathlib import Path

BACKEND = Path(r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\rvc-backend\server.py")

OLD_SIG = '''            f0_method: str = "harvest",
            index_rate: float = 0.75,
            filter_radius: int = 3):
'''
NEW_SIG = '''            f0_method: str = "harvest",
            index_rate: float = 0.75,
            filter_radius: int = 3,
            # 2026-11-11：matsuko_cover 插件会随请求带上这三个参数（它在 /convert 参数
            # 白名单里查到才会发）。骨架重写时漏声明，gradio_client 会直接 TypeError，
            # 整个翻唱请求崩掉。这里接收但只记录，不改变分离流程。
            svc_f0_method: str = "",
            msst_model: str = "",
            msst_use_tta: bool = False):
'''

OLD_LOG = '''    started = time.monotonic()
    src = Path(str(song_name_src)).expanduser()
'''
NEW_LOG = '''    started = time.monotonic()
    if msst_model or msst_use_tta or svc_f0_method:
        log(
            f"请求级分离参数（本后端骨架不切换，仅记录）: "
            f"msst_model={msst_model or '-'} msst_use_tta={msst_use_tta} "
            f"svc_f0_method={svc_f0_method or '-'}"
        )
    src = Path(str(song_name_src)).expanduser()
'''

OLD_UI = '''            v_pp = gr.Checkbox(value=False, label="vocal_postprocess")
            s_acc = gr.Checkbox(value=False, label="shift_accompaniment")
'''
NEW_UI = '''            v_pp = gr.Checkbox(value=False, label="vocal_postprocess")
            s_acc = gr.Checkbox(value=False, label="shift_accompaniment")
        with gr.Row():
            s_f0 = gr.Textbox(value="", label="svc_f0_method")
            m_md = gr.Textbox(value="", label="msst_model")
            m_tta = gr.Checkbox(value=False, label="msst_use_tta")
'''

OLD_INPUTS = '''                    m_bs, m_ov, m_nm, v_pp, s_acc, f0, ir, fr],'''
NEW_INPUTS = '''                    m_bs, m_ov, m_nm, v_pp, s_acc, f0, ir, fr,
                    s_f0, m_md, m_tta],'''

src = BACKEND.read_text(encoding="utf-8")
for label, old, new in (
    ("convert 签名", OLD_SIG, NEW_SIG),
    ("convert 日志", OLD_LOG, NEW_LOG),
    ("Gradio 组件", OLD_UI, NEW_UI),
    ("Gradio inputs", OLD_INPUTS, NEW_INPUTS),
):
    if old not in src:
        print(f"FAIL: 未找到锚点 -> {label}")
        sys.exit(1)
    src = src.replace(old, new, 1)

bak = BACKEND.parent / "_bak"
bak.mkdir(exist_ok=True)
shutil.copy2(BACKEND, bak / "server.py.bak-msstparam-20261111")
BACKEND.write_text(src, encoding="utf-8")
print("OK rvc-backend/server.py 已吸收 svc_f0_method / msst_model / msst_use_tta")
