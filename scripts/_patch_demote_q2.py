"""主动消息禁问句后处理补丁（v2）。"""

from __future__ import annotations

import re as _re
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "astrbot/data/plugins/astrbot_plugin_private_companion/daily_state_tick.py"

HELPER = '''


_QUESTION_TAIL_RE = re.compile(r"[？?]+(\\s*)$", re.MULTILINE)


def _demote_question_tail(text: object) -> str:
    """主动消息不该用问句钓回复：句尾问号改句号，句中问号保留。"""
    s = str(text or "")
    if "？" not in s and "?" not in s:
        return s
    return _QUESTION_TAIL_RE.sub("。\\1", s)
'''

ANCHOR = '            logger.info(\n                "准备主动发送给 %s'
CALL = "            text = _demote_question_tail(text)\n"


def main() -> int:
    if not TARGET.is_file():
        print("缺少目标文件:", TARGET)
        return 1
    src = TARGET.read_text("utf-8")
    if "_demote_question_tail" in src:
        print("补丁已存在")
    else:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        shutil.copyfile(TARGET, TARGET.with_suffix(f".py.bak-demoteq-{stamp}"))
        if ANCHOR not in src:
            print("找不到发送日志锚点")
            return 1
        src = src.replace(ANCHOR, CALL + ANCHOR, 1)
        src = src.rstrip("\n") + "\n" + HELPER
        TARGET.write_text(src, "utf-8")
        print("已打补丁:", TARGET.name)

    ns: dict[str, object] = {"re": _re}
    exec(compile(HELPER, "<helper>", "exec"), ns)  # noqa: S102
    fn = ns["_demote_question_tail"]
    cases = [
        ("下午就这么窝着，手边搁了块小蛋糕？", "下午就这么窝着，手边搁了块小蛋糕。"),
        ("什么都不想干？", "什么都不想干。"),
        ("吃饱了就想赖着不动吧。", "吃饱了就想赖着不动吧。"),
        ("你要不要一起？我等你。", "你要不要一起？我等你。"),
    ]
    ok = True
    for raw, want in cases:
        got = fn(raw)
        ok = ok and got == want
        print(f"  {'OK ' if got == want else 'BAD'} {raw!r} -> {got!r}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
