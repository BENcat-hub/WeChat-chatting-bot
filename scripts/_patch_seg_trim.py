"""分段消息去掉每段结尾标点（不依赖配置，直接改分段返回处）。

背景：`enable_segmented_proactive_content_cleanup` 在 schema 里是 legacy invisible 字段，
每次插件加载都会被重置回默认（false / ['\\n']），所以改 config.json 无效。
用户要的是「分条后每条不带尾巴标点」（真人打字不打句末标点）。

做法：在 `_segment_*` 的最终返回处，对每个分段 rstrip 中文/英文句末标点，
并丢掉因此变空的分段（整段只有标点时）。
"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "astrbot/data/plugins/astrbot_plugin_private_companion/event_dispatch.py"

OLD = """        segments = _merge_segments(segments)
        segments = [restore_markdown(segment) for segment in segments]
        return segments if segments and (len(segments) > 1 or cleanup_enabled) else [restore_markdown(normalized)]"""

NEW = """        segments = _merge_segments(segments)
        segments = [restore_markdown(segment) for segment in segments]
        # 2026-11-26：分条后去掉每段结尾标点（真人发消息不打句末标点）。
        # 配置项 enable_segmented_proactive_content_cleanup 是 legacy invisible 字段，
        # 每次加载都会被 schema 默认值重置，改 config.json 无效，故在此直接处理。
        _TAIL_PUNCT = "，。！？、；：~…,.!?;:"
        _trimmed = []
        for _seg in segments:
            _t = _seg.rstrip(_TAIL_PUNCT + " \\t")
            if _t.strip():
                _trimmed.append(_t)
        segments = _trimmed or segments
        return segments if segments and (len(segments) > 1 or cleanup_enabled) else [restore_markdown(normalized)]"""


def main() -> int:
    src = TARGET.read_text("utf-8")
    if "_TAIL_PUNCT" in src:
        print("补丁已存在")
        return 0
    if OLD not in src:
        print("未匹配到返回处，需人工检查")
        return 1
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copyfile(TARGET, TARGET.with_suffix(f".py.bak-trimpunct-{stamp}"))
    TARGET.write_text(src.replace(OLD, NEW, 1), "utf-8")
    print("已打补丁：分段返回处去尾标点")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
