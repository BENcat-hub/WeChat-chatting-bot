"""离线重新生成手机配对码（不用重启 AstrBot）。

复现 astrbot_plugin_mobile 的 issue_code：code 是 6 位随机数，
库里只存 HMAC-SHA256(signing_key, code)，明文写到 pair_code.txt。

AstrBot 运行中也可以跑（WAL 允许一写多读）。配对码有效期最长 600 秒。

用法:
    python _new_pair_code.py            # 生成并打印新码
    python _new_pair_code.py --ttl 600  # 指定有效期（1..600 秒）
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import os
import secrets
import sqlite3
import sys
import time
from pathlib import Path

BASE = Path(
    r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness"
    r"\default-workspace\wechat-ai-stack\astrbot\data\plugin_data\astrbot_plugin_mobile"
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ttl", type=int, default=600)
    args = ap.parse_args()
    ttl = max(1, min(600, args.ttl))

    db_path = BASE / "mobile.db"
    if not db_path.is_file():
        print(f"[FAIL] 找不到 {db_path}（手机插件还没跑过）")
        return 1

    conn = sqlite3.connect(str(db_path), timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA busy_timeout=10000")
        row = conn.execute("SELECT value FROM settings WHERE key='signing_key'").fetchone()
        if row is None:
            print("[FAIL] settings 表里没有 signing_key")
            return 1
        key = bytes.fromhex(row["value"])

        code = f"{secrets.randbelow(1_000_000):06d}"
        digest = hmac.digest(key, code.encode(), "sha256").hex()
        now = time.time()

        conn.execute("BEGIN IMMEDIATE")
        conn.execute("DELETE FROM pair_codes WHERE used_at IS NULL")
        conn.execute(
            "INSERT INTO pair_codes (code_hash, created_at, expires_at) VALUES (?, ?, ?)",
            (digest, now, now + ttl),
        )
        conn.commit()
    finally:
        conn.close()

    target = BASE / "pair_code.txt"
    tmp = BASE / ".pair-tmp"
    tmp.write_text(code + "\n", encoding="utf-8")
    os.replace(tmp, target)

    live = [r[0] for r in sqlite3.connect(str(db_path)).execute(
        "SELECT name FROM devices WHERE revoked_at IS NULL").fetchall()]
    print(f"[OK] 新配对码: {code}")
    print(f"     有效期  : {ttl} 秒（到 {time.strftime('%H:%M:%S', time.localtime(now + ttl))}）")
    print(f"     已写在  : {target}")
    print(f"     现存设备: {live or '(无)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
