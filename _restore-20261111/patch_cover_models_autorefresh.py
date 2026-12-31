# -*- coding: utf-8 -*-
"""让 astrbot_plugin_matsuko_cover 在加载时自愈模型列表。

背景：插件把模型列表缓存在配置键 rvc_models_keywords / svc_models_keywords /
svcvc_models_keywords 里，只有手敲 /刷新rvc模型 才会去后端 /show_model 拉一次。
市场自动更新把配置重建成默认值（三个键都成了 []）之后，翻唱会直接返回
「当前没有可用的 RVC 模型/音色」——后端其实是好的。

本补丁在 initialize() 里补一次「空才拉」的自愈，失败只记 warn。
"""
import ast
import io
import shutil
import time
from pathlib import Path

TARGET = Path("astrbot/data/plugins/astrbot_plugin_matsuko_cover/main.py")
OLD = '''    async def initialize(self):
        """Bind QQ callback handlers to platform clients already loaded."""
        self.selection_ui.bind_platforms(self.context.platform_manager.platform_insts)
'''

NEW = '''    async def initialize(self):
        """Bind QQ callback handlers to platform clients already loaded."""
        self.selection_ui.bind_platforms(self.context.platform_manager.platform_insts)
        await self._auto_refresh_empty_models()

    async def _auto_refresh_empty_models(self) -> None:
        """配置里的模型列表只是缓存，空了就去后端补一次。

        市场更新会把这个缓存重置成 []，而后端 /show_model 其实是好的；
        只靠手敲 /刷新模型 太容易掉进「模型列表为空」。
        """
        if getattr(self, "_models_autorefresh_done", False):
            return
        self._models_autorefresh_done = True
        for api_type in ("rvc", "svc", "svcvc"):
            try:
                if not self._is_engine_enabled(api_type):
                    continue
                if self._get_engine_models(api_type):
                    continue
                await self._update_models_from_api(api_type=api_type)
                logger.info(
                    f"[模型自愈] {api_type} 列表已补齐: "
                    f"{self._get_engine_models(api_type)}"
                )
            except Exception as exc:  # noqa: BLE001 —— 后端没起也不能拦加载
                logger.warning(f"[模型自愈] {api_type} 列表刷新失败: {exc}")
'''


def main() -> int:
    src = TARGET.read_text(encoding="utf-8")
    if "_auto_refresh_empty_models" in src:
        print("already patched")
        return 0
    if OLD not in src:
        raise SystemExit("anchor not found")
    before = ast.parse(src)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(TARGET, TARGET.with_suffix(f".py.bak-covmodels-{stamp}"))
    out = src.replace(OLD, NEW, 1)
    tree = ast.parse(out)
    cls_before = [n for n in before.body if isinstance(n, ast.ClassDef)]
    cls_after = [n for n in tree.body if isinstance(n, ast.ClassDef)]
    assert len(cls_before) == len(cls_after) == 1, "class count changed"
    names_after = {n.name for n in cls_after[0].body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for need in ("initialize", "_auto_refresh_empty_models", "_update_models_from_api", "_do_cover"):
        assert need in names_after, f"missing {need}"
    print("class methods:", len(names_after))
    TARGET.write_text(out, encoding="utf-8", newline="")
    print("patched", TARGET)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
