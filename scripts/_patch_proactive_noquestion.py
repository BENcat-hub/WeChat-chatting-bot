"""主动消息 prompt：禁止问句收尾（「什么都不想干？」那种）。

只在主动消息链上约束，不改正常对话回复。
字符串内一律用中文引号，避免破坏 Python 源码。
"""

from __future__ import annotations

import time
from pathlib import Path

P = Path("astrbot/data/plugins/astrbot_plugin_private_companion/task_prompt_registry.py")

NOQ = (
    "不收问句：整条不要出现问号，不许用「什么都不想干？」「要不要一起？」这类反问或提问收尾；"
    "想表达关心就用陈述句（「吃饱了就想赖着不动吧」）。"
)

PAIRS: list[tuple[str, str]] = [
    (
        '"不要写成汇报、提醒清单、任务说明或功能演示；不编造动作结果，不在没有依据时追问隐私。"',
        '"不要写成汇报、提醒清单、任务说明或功能演示；不编造动作结果，不在没有依据时追问隐私。"\n'
        '        "' + NOQ + '"',
    ),
    (
        '"在主动主链不可用时保守转写候选；保持低压力和事实边界，不编造动作结果。"',
        '"在主动主链不可用时保守转写候选；保持低压力和事实边界，不编造动作结果。"\n'
        '        "' + NOQ + '"',
    ),
    (
        '"proactive_message": "只输出一两句低压力开场或调用方约定结构；只选一个真实切口，不写汇报、提醒清单或任务说明。"',
        '"proactive_message": "只输出一两句低压力开场或调用方约定结构；只选一个真实切口，不写汇报、提醒清单或任务说明；'
        '整条不要出现问号，不许反问收尾。"',
    ),
]


def main() -> int:
    src = P.read_text("utf-8")
    bak = P.with_suffix(f".py.bak-noq2-{time.strftime('%Y%m%d-%H%M%S')}")
    bak.write_text(src, "utf-8")
    hits = 0
    for old, new in PAIRS:
        if old in src:
            src = src.replace(old, new, 1)
            hits += 1
        else:
            print("miss:", old[:48])
    P.write_text(src, "utf-8")
    print(f"改 {hits}/{len(PAIRS)}  备份 {bak.name}")
    return 0 if hits == len(PAIRS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
