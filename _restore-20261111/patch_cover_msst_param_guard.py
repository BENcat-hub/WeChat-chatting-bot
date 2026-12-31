# -*- coding: utf-8 -*-
"""修「msst_model 不是合法关键字参数」（2026-11-11）

现象：插件提交 /convert 时报
  TypeError: Parameter `msst_model` is not a valid key-word argument
根因：main.py::_get_optional_msst_kwargs 只看后端有没有 /show_msst_models 这个端点，
      有就无脑塞 msst_model/msst_use_tta；而重写后的 rvc-backend/server.py 的
      convert() 根本没这两个参数（只有 msst_batch_size/num_overlap/normalize）。
      SVCVC 分支的 _get_svcvc_msst_kwargs 早就用 /convert 的参数白名单校验过，
      rvc 分支漏了这一步。

修法：让 rvc 分支也拿 _client_api_parameter_names(client, "/convert") 做白名单交叉，
      缺哪个就整组不发（沿用后端默认分离模型）。
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugins\astrbot_plugin_matsuko_cover")
MAIN = ROOT / "main.py"

OLD = '''        supports = self._client_supports_api(client, "/show_msst_models")
        if supports is True:
            return {
                "msst_model": self.msst_default_model,
                "msst_use_tta": self.msst_use_tta,
            }
        if supports is False:
            logger.info(f"后端 {base_url} 未提供 MSST 模型接口，按 RVCSVC-API-amd 兼容模式调用")
            return {}

        try:
            await self._get_msst_models_from_client(client)
            return {
                "msst_model": self.msst_default_model,
                "msst_use_tta": self.msst_use_tta,
            }
        except Exception:
            logger.info(f"后端 {base_url} 无法确认 MSST 能力，省略 msst_model 参数")
            return {}
'''

NEW = '''        supports = self._client_supports_api(client, "/show_msst_models")
        if supports is False:
            logger.info(f"后端 {base_url} 未提供 MSST 模型接口，按 RVCSVC-API-amd 兼容模式调用")
            return {}

        values = {
            "msst_model": self.msst_default_model,
            "msst_use_tta": self.msst_use_tta,
        }
        # 2026-11-11：光有 /show_msst_models 不代表 /convert 收这两个参数。重写后的
        # rvc-backend 暴露了 show_msst_models，但 convert() 签名里没有 msst_model /
        # msst_use_tta，gradio_client 会直接 TypeError 掉整个请求。这里按 /convert
        # 实际声明的参数名做交叉校验（和 SVCVC 分支同一套规矩）。
        parameter_names = self._client_api_parameter_names(client, "/convert")
        if parameter_names is None:
            logger.info(f"后端 {base_url} 读不到 /convert 参数列表；为兼容旧后端，省略 MSST 请求级参数")
            return {}
        missing = sorted(set(values) - parameter_names)
        if missing:
            logger.info(
                f"后端 {base_url} 的 /convert 未声明 {', '.join(missing)}；"
                "本次沿用后端默认分离模型"
            )
            return {}

        if supports is None:
            try:
                await self._get_msst_models_from_client(client)
            except Exception:
                logger.info(f"后端 {base_url} 无法确认 MSST 能力，省略 msst_model 参数")
                return {}
        return values
'''

src = MAIN.read_text(encoding="utf-8")
if OLD not in src:
    print("FAIL: 未找到 _get_optional_msst_kwargs 原体")
    sys.exit(1)
src = src.replace(OLD, NEW, 1)
bak = ROOT / "_bak"
bak.mkdir(exist_ok=True)
shutil.copy2(MAIN, bak / "main.py.bak-msstparam-20261111")
MAIN.write_text(src, encoding="utf-8")
print("OK main.py::_get_optional_msst_kwargs 已加入 /convert 参数白名单校验")
