#!/usr/bin/env python3
"""验证 memory_companion 写路径的数据库重建重试真的生效。

跑法（必须用 astrbot 的 venv）：
    astrbot\\.venv\\Scripts\\python.exe -X utf8 patches\\astrbot-plugin-memory-companion-db-retry\\verify.py

做的事：
1. 把真实记忆库复制到临时目录（绝不动线上库）。
2. 正常调一次 add_timeline_event，确认功能没被补丁改坏。
3. 人为让底层写操作先抛一次 "unable to open database file"，
   确认补丁会重建连接后重试成功，而不是把异常漏出去。
"""

from __future__ import annotations

import asyncio
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGINS = ROOT / "astrbot" / "data" / "plugins"
LIVE_DB = (
    ROOT
    / "astrbot"
    / "data"
    / "plugin_data"
    / "astrbot_plugin_memory_companion"
    / "memory_companion.db"
)

sys.path.insert(0, str(PLUGINS))
from astrbot_plugin_memory_companion.core.store import MemoryStore  # noqa: E402


async def main() -> int:
    if not LIVE_DB.is_file():
        print(f"[FAIL] 找不到线上库 {LIVE_DB}")
        return 1

    tmpdir = Path(tempfile.mkdtemp(prefix="memcdb-verify-"))
    tmp_db = tmpdir / "memory_companion.db"
    shutil.copy2(LIVE_DB, tmp_db)
    for suffix in ("-wal", "-shm"):
        side = Path(str(LIVE_DB) + suffix)
        if side.is_file():
            shutil.copy2(side, Path(str(tmp_db) + suffix))

    store = MemoryStore(tmp_db)
    failures: list[str] = []
    try:
        # --- 1. 正常路径 ---
        event_id = await store.add_timeline_event(
            event_type="verify_probe",
            session_id="verify:FriendMessage:0",
            scope="private",
            subject_id="verify_user",
            object_id="",
            content="补丁自检：正常写入",
        )
        if not event_id:
            failures.append("正常写入没返回事件 id")
        else:
            print(f"[PASS] 正常写入成功 event_id={event_id}")

        # --- 2. 模拟一次文件被占用（CANTOPEN），期望自动重试 ---
        real_impl = store._add_timeline_event_sync
        calls = {"n": 0}

        def flaky(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] == 1:
                raise sqlite3.OperationalError("unable to open database file")
            return real_impl(*args, **kwargs)

        store._add_timeline_event_sync = flaky
        try:
            event_id2 = await store.add_timeline_event(
                event_type="verify_probe",
                session_id="verify:FriendMessage:0",
                scope="private",
                subject_id="verify_user",
                object_id="",
                content="补丁自检：首次打开失败后重试",
            )
        except BaseException as error:  # noqa: BLE001
            failures.append(f"注入一次 CANTOPEN 后仍然抛异常：{type(error).__name__}: {error}")
        else:
            if calls["n"] < 2:
                failures.append(f"底层只被调用 {calls['n']} 次，重试没有发生")
            elif not event_id2:
                failures.append("重试成功但没有返回事件 id")
            else:
                print(
                    f"[PASS] 首次 CANTOPEN 后自动重试成功 "
                    f"event_id={event_id2}（底层调用 {calls['n']} 次）"
                )
                print(
                    f"[INFO] 重建统计 attempts={store._database_recovery_attempts} "
                    f"successes={store._database_recovery_successes}"
                )
    finally:
        try:
            store.close()
        except Exception:
            pass
        shutil.rmtree(tmpdir, ignore_errors=True)

    if failures:
        print("\n[FAIL]")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("\n[OK] 两条验证都过：写路径既没坏，也能自愈。")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
