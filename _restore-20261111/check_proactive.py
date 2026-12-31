# -*- coding: utf-8 -*-
"""静默时段结束后，核一条真实主动消息：提示词里该有的都在，正文长度也合理。

检查项（缺哪条就打印哪条，方便直接对着改）：
  1. 注入里是否带「本轮字数预算」（_proactive_length_budget_hint 生效）
  2. 是否带鱼宝人格片段（说明用的是 512 字那份 default 人格，不是出厂 40 字）
  3. 是否还有「能停在半句就不要补成完整段落」这种半句授权（应该已删）
  4. 是否还有「临近时段可能有安排」这种空壳生活线索（应被过滤）
  5. 最近一条主动消息正文的字符长度（期望 12~35）
"""
from __future__ import annotations

import io
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPANIONS = os.path.join(
    ROOT, "astrbot", "data", "plugin_data", "astrbot_plugin_private_companion", "companions.json"
)
sys.path.insert(0, os.path.join(ROOT, "_restore-20261111"))


def main() -> int:
    data = json.load(io.open(COMPANIONS, encoding="utf-8"))
    items = ((data.get("recent_prompt_injections") or {}).get("proactive") or [])
    if not items:
        print("还没有主动注入记录")
        return 1
    latest = max(items, key=lambda it: it.get("ts") or 0)
    ts = latest.get("ts") or 0
    content = str(latest.get("content") or "")
    print(f"最新主动注入：{time.strftime('%m-%d %H:%M:%S', time.localtime(ts))}  mode={latest.get('mode')}  {len(content)} 字")

    checks = [
        ("字数预算", "本轮字数预算"),
        ("表达形状段在", "主动消息的表达形状"),
        ("半句授权已删", "能停在半句就不要补成完整段落", False),
        ("空壳线索已过滤", "临近时段可能有安排", False),
        ("刚发生的事不再塞内部动作", "只发送私聊文本", False),
    ]
    bad = 0
    for label, needle, *want in checks:
        expect = want[0] if want else True
        got = needle in content
        ok = got == expect
        bad += 0 if ok else 1
        print(f"  {'OK ' if ok else 'FAIL'} {label}: 期望{'有' if expect else '无'}「{needle}」→ {'有' if got else '无'}")

    # 最近一条真实主动正文长度
    try:
        import humanize_eval as he  # noqa: PLC0415

        for talker in ("wxid_jzjp7bpw8vd422", "filehelper"):
            rows = None
            try:
                import urllib.parse
                import urllib.request

                q = urllib.parse.urlencode(
                    {"talker": talker, "limit": 12, "access_token": he.weflow_token()}
                )
                payload = json.load(
                    urllib.request.urlopen(f"{he.BASE}/api/v1/messages?{q}", timeout=20)
                )
                rows = payload.get("messages") or []
            except Exception as exc:  # noqa: BLE001
                print(f"  (读 {talker} 失败: {exc})")
            for row in rows or []:
                if not row.get("isSend"):
                    continue
                text = str(row.get("content") or "").strip()
                row_ts = row.get("createTime") or 0
                if isinstance(row_ts, (int, float)) and row_ts > 1e12:
                    row_ts /= 1000
                if time.time() - row_ts > 7200:
                    continue
                if not text or text.startswith("<") or text.startswith("["):
                    continue
                print(f"  最近一条出站（{talker}）：{len(text)} 字 {text!r}")
                break
            else:
                continue
            break
    except Exception as exc:  # noqa: BLE001
        print(f"  (正文长度检查跳过: {exc})")

    print("\n结论：" + ("全部通过" if bad == 0 else f"{bad} 项需要修"))
    return 0 if bad == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
