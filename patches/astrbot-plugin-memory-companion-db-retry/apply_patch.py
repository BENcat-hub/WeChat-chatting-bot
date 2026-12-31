#!/usr/bin/env python3
"""给 astrbot_plugin_memory_companion 的写路径补上数据库连接重建重试。

背景：插件自带的 `_run_with_database_recovery_sync` 只在 2 个入口用上了，
其余 4 条写路径是裸调 `_guard_operation_sync`。Windows 上 Defender 实时扫描
/ 搜索索引会短暂持有 .db 文件，SQLite 打开失败抛 `unable to open database file`
(SQLITE_CANTOPEN)，插件本来有能力自愈，却因为这些路径没包重试，直接把异常
抛给 AstrBot —— 用户在微信里就收到"调用插件时出现异常"。

本补丁把这 4 条写路径也包进 `_run_with_database_recovery_sync`，失败后按插件
自带的退避序列重开连接再试一次，不再把偶发的文件锁竞争漏到用户面前。

幂等：已打过就跳过。插件升级后需重跑本脚本。
用法：astrbot\\.venv\\Scripts\\python.exe patches\\astrbot-plugin-memory-companion-db-retry\\apply_patch.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

STORE = (
    Path(__file__).resolve().parents[2]
    / "astrbot"
    / "data"
    / "plugins"
    / "astrbot_plugin_memory_companion"
    / "core"
    / "store.py"
)

# (说明, 原文, 替换后)
PATCHES: list[tuple[str, str, str]] = [
    (
        "upsert_identities",
        """        return await asyncio.to_thread(
            self._guard_operation_sync,
            self._upsert_identities_sync,
            identities,
        )""",
        """        return await asyncio.to_thread(
            self._run_with_database_recovery_sync,
            self._guard_operation_sync,
            self._upsert_identities_sync,
            identities,
        )""",
    ),
    (
        "capture_write_batch",
        """        return await asyncio.to_thread(
            self._guard_operation_sync,
            self._capture_write_batch_sync,
            ops,
        )""",
        """        return await asyncio.to_thread(
            self._run_with_database_recovery_sync,
            self._guard_operation_sync,
            self._capture_write_batch_sync,
            ops,
        )""",
    ),
    (
        "add_timeline_event",
        """        return await asyncio.to_thread(
            self._guard_operation_sync,
            self._add_timeline_event_sync,
            event_type,""",
        """        return await asyncio.to_thread(
            self._run_with_database_recovery_sync,
            self._guard_operation_sync,
            self._add_timeline_event_sync,
            event_type,""",
    ),
    (
        "archive_stale_pending_memories",
        """        return await asyncio.to_thread(
            self._archive_stale_pending_memories_sync, cutoff_at, limit
        )""",
        """        return await asyncio.to_thread(
            self._run_with_database_recovery_sync,
            self._archive_stale_pending_memories_sync,
            cutoff_at,
            limit,
        )""",
    ),
]


def main() -> int:
    if not STORE.is_file():
        print(f"[FAIL] 找不到 {STORE}")
        return 1

    with open(STORE, encoding="utf-8", newline="") as fh:
        text = fh.read()
    original = text
    applied: list[str] = []
    skipped: list[str] = []
    missed: list[str] = []

    for name, old, new in PATCHES:
        if "@@memory-companion-db-retry@@" in text and new in text:
            skipped.append(name)
            continue
        if text.count(old) != 1:
            missed.append(f"{name}（匹配 {text.count(old)} 次）")
            continue
        text = text.replace(old, new, 1)
        applied.append(name)

    if missed:
        print("[FAIL] 以下位置没能精确定位，插件源码可能已变更：")
        for item in missed:
            print(f"  - {item}")
        print("未写入任何改动。")
        return 1

    if not applied:
        print("[SKIP] 补丁已经是打好的状态，无需重复应用。")
        return 0

    backup = STORE.with_suffix(".py.bak-db-retry")
    if not backup.exists():
        shutil.copy2(STORE, backup)

    marker = '# @@memory-companion-db-retry@@ 写路径已包 _run_with_database_recovery_sync\n'
    if "@@memory-companion-db-retry@@" not in text:
        text = marker + text

    with open(STORE, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)

    print("[OK] 已补上数据库重建重试：")
    for name in applied:
        print(f"  - {name}")
    if skipped:
        print("已存在（跳过）：" + "、".join(skipped))
    print(f"备份：{backup}")
    if len(text) <= len(original):
        print(f"[WARN] 文件长度没有增长（{len(original)} -> {len(text)}），请人工复核。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
