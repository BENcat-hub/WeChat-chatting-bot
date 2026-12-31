# -*- coding: utf-8 -*-
"""后端 f0 提取器兜底（2026-11-11）

现象：svc infer 失败 rc=2 / 进程内 svc 失败：
  type must be dio, crepe, crepe-tiny, harvest or parselmouth
  Invalid value for '-fm'/'--f0-method': 'rmvpe' is not one of ...
根因：插件配置 f0_method=rmvpe（这是 RVC 生态的提取器名），so-vits-svc-fork 只认
      crepe/crepe-tiny/parselmouth/dio/harvest。骨架重写时 _svc_infer 只把
      parselmouth/pm 折成 harvest，其它未知值原样透传，于是进程内和 CLI 两条路都炸。
修法：白名单外的任何值统一折成 harvest，并记一行日志（插件侧配置也已改成 harvest）。
"""
import shutil
import sys
from pathlib import Path

BACKEND = Path(r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\rvc-backend\server.py")

OLD = '''    f0 = (f0_method or "harvest").lower()
    env_f0 = os.environ.get("BACKEND_SVC_F0", "").strip().lower()
    if env_f0 and env_f0 != "caller":
        f0 = env_f0
    elif f0 in ("parselmouth", "pm"):
        log("f0 提取器: 请求 parselmouth → 使用 harvest（parselmouth 实测整体偏低 ≈238 音分）")
        f0 = "harvest"
'''

NEW = '''    f0 = (f0_method or "harvest").lower()
    env_f0 = os.environ.get("BACKEND_SVC_F0", "").strip().lower()
    if env_f0 and env_f0 != "caller":
        f0 = env_f0
    elif f0 in ("parselmouth", "pm"):
        log("f0 提取器: 请求 parselmouth → 使用 harvest（parselmouth 实测整体偏低 ≈238 音分）")
        f0 = "harvest"
    # 2026-11-11：so-vits-svc-fork 只认 crepe/crepe-tiny/parselmouth/dio/harvest。
    # 插件侧配置默认写的是 rmvpe / fcpe（RVC 生态的名字），原样透传会让进程内和
    # svc.exe 两条路同时报错。白名单外一律折成 harvest，别再让整次翻唱崩掉。
    SVC_F0_ALLOWED = ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest")
    if f0 not in SVC_F0_ALLOWED:
        log(f"f0 提取器: 请求 {f0} 不被 so-vits-svc 支持 → 使用 harvest")
        f0 = "harvest"
'''

src = BACKEND.read_text(encoding="utf-8")
if OLD not in src:
    print("FAIL: 未找到 f0 归一化锚点")
    sys.exit(1)
src = src.replace(OLD, NEW, 1)
bak = BACKEND.parent / "_bak"
bak.mkdir(exist_ok=True)
shutil.copy2(BACKEND, bak / "server.py.bak-f0guard-20261111")
BACKEND.write_text(src, encoding="utf-8")
print("OK _svc_infer 已加 f0 白名单兜底")
