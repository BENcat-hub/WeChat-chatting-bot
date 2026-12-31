"""把手机通道的 umo 加进 world/desire/purge 的会话白名单，并清空手机设备以便重新发配对码。

必须先停 AstrBot 再跑（配置和 SQLite 都会被运行中的进程覆盖）。

用法:
    python _enable_mobile_sessions.py [--umo mobile:FriendMessage:1093403020] [--reset-devices]
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(
    r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness"
    r"\default-workspace\wechat-ai-stack\astrbot"
)
CONFIG_DIR = ROOT / "data" / "config"
MOBILE_DB = ROOT / "data" / "plugin_data" / "astrbot_plugin_mobile" / "mobile.db"

TARGETS = {
    "astrbot_plugin_world": ["world_sessions"],
    "astrbot_plugin_desire": ["sessions"],
    "astrbot_plugin_purge": [
        "allowed_sessions",
        "persona_preserving_sessions",
        "creative_command_sessions",
        "rewrite_sessions",
    ],
}


def patch_configs(umo: str) -> None:
    for plugin, keys in TARGETS.items():
        path = CONFIG_DIR / f"{plugin}_config.json"
        if not path.is_file():
            print(f"  [skip] {plugin}: 没有配置文件")
            continue
        with io.open(path, encoding="utf-8-sig") as fh:
            cfg = json.load(fh)
        changed = []
        for key in keys:
            current = cfg.get(key)
            if not isinstance(current, list):
                current = []
            if umo in current:
                continue
            current.append(umo)
            cfg[key] = current
            changed.append(key)
        if not changed:
            print(f"  [keep] {plugin}: 已包含 {umo}")
            continue
        backup = path.with_suffix(f".json.bak-mobile-{time.strftime('%H%M%S')}")
        shutil.copy2(path, backup)
        with io.open(path, "w", encoding="utf-8-sig") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)
        print(f"  [ok]   {plugin}: 已加入 {', '.join(changed)}")


def reset_devices() -> None:
    if not MOBILE_DB.is_file():
        print("  [skip] 手机库还不存在")
        return
    conn = sqlite3.connect(str(MOBILE_DB), timeout=5)
    try:
        conn.execute("DELETE FROM pair_codes")
        conn.execute("DELETE FROM devices")
        conn.commit()
        print("  [ok]   已清空手机设备与配对码，重启后会自动生成新码")
    finally:
        conn.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--umo", default="mobile:FriendMessage:1093403020")
    ap.add_argument("--reset-devices", action="store_true")
    args = ap.parse_args()

    print(f"== 白名单加入 {args.umo} ==")
    patch_configs(args.umo)
    if args.reset_devices:
        print("== 重置手机设备 ==")
        reset_devices()
    return 0


if __name__ == "__main__":
    sys.exit(main())
