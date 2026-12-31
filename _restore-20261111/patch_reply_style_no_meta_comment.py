# -*- coding: utf-8 -*-
"""给 reply_style_prompt 补第 11 条：不许自评式收尾、不许用问号给自己找台阶。

配置是带 BOM 的 JSON，读写必须 utf-8-sig。
"""
from __future__ import annotations

import io
import json
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "astrbot" / "data" / "config" / "astrbot_plugin_private_companion_config.json"

RULE = "11. 不评价自己刚说的话（「这句写得…」「我先得意了两秒」「挺像那么回事」这类都不要），也不要用问号给自己找台阶。"


def main() -> int:
    raw = CONFIG.read_text(encoding="utf-8-sig")
    data = json.loads(raw)
    style = str(data.get("reply_style_prompt") or "")
    if not style:
        print("FAIL: reply_style_prompt 为空，先确认配置")
        return 1
    if RULE in style:
        print("SKIP: 已存在第 11 条")
        return 0
    anchor = "10. "
    idx = style.find(anchor)
    if idx < 0:
        print("FAIL: 找不到第 10 条锚点")
        return 1
    line_end = style.find("\n", idx)
    if line_end < 0:
        line_end = len(style)
    new_style = style[:line_end] + "\n" + RULE + style[line_end:]
    backup = CONFIG.with_suffix(CONFIG.suffix + f".bak-stylemeta-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(CONFIG, backup)
    data["reply_style_prompt"] = new_style
    CONFIG.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8-sig")
    print(f"OK: 已插入第 11 条，备份 {backup.name}")
    print("片段:", new_style[idx:line_end + len(RULE) + 2][:200])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
