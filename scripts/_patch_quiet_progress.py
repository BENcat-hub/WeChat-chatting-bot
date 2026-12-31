#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""进度提示不再进聊天，只写日志（用户 2026-11-18 要求「进度文字掐掉」）。

改 _send_progress_notice 一个封装：默认 logger.info，只有配置
progress_notice_enabled=true 才真的发聊天。7 个调用点都不用动。
"""
import io
import os
import shutil
import time

PATH = os.path.join("astrbot", "data", "plugins", "astrbot_plugin_matsuko_cover", "main.py")

OLD = '''    async def _send_progress_notice(self, event: AstrMessageEvent, message: str) -> None:
        """Best-effort progress notice; a failed notice must not abort inference."""
        try:
            await event.send(event.plain_result(message))
        except Exception as e:
            logger.debug(f"发送翻唱进度提示失败: {e}")'''

NEW = '''    async def _send_progress_notice(self, event: AstrMessageEvent, message: str) -> None:
        """进度提示：默认只写日志，不进聊天（2026-11-18 用户要求掐掉进度文字）。

        需要恢复聊天播报时，配置里开 progress_notice_enabled=true。
        """
        logger.info(f"[翻唱进度] {message}")
        if not getattr(self, "progress_notice_enabled", False):
            return
        try:
            await event.send(event.plain_result(message))
        except Exception as e:
            logger.debug(f"发送翻唱进度提示失败: {e}")'''


def main():
    with io.open(PATH, encoding="utf-8") as fh:
        src = fh.read()
    if "progress_notice_enabled" in src:
        raise SystemExit("already patched")
    if OLD not in src:
        raise SystemExit("anchor not found: _send_progress_notice 变了")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    shutil.copy2(PATH, PATH + ".bak-quietprogress-" + stamp)
    src = src.replace(OLD, NEW, 1)
    # 在 config 读取处挂一个开关，默认关
    anchor = 'self.svc_f0_method = config.get("svc_f0_method", "fcpe")'
    if anchor in src and "progress_notice_enabled\"" not in src:
        src = src.replace(
            anchor,
            anchor + '\n        # 2026-11-18：进度提示默认不进聊天，只写日志\n'
                     '        self.progress_notice_enabled = bool(config.get("progress_notice_enabled", False))',
            1,
        )
    with io.open(PATH, "w", encoding="utf-8", newline="") as fh:
        fh.write(src)
    print("patched", PATH, "backup .bak-quietprogress-" + stamp)


if __name__ == "__main__":
    main()
