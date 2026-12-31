"""把 astrbot_plugin_mobile 的手机平台写进 cmd_config.json（幂等）。

用法:
    python _patch_mobile_platform.py [--public-url URL] [--session-id ID] [--disable]

注意: AstrBot 运行时会覆盖 cmd_config.json，必须先停 AstrBot 再跑本脚本。
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import sys
import time
from pathlib import Path

CONFIG = Path(
    r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness"
    r"\default-workspace\wechat-ai-stack\astrbot\data\cmd_config.json"
)

PLATFORM_ID = "mobile"


def build(public_url: str, session_id: str, enabled: bool) -> dict:
    return {
        "id": PLATFORM_ID,
        "type": "mobile",
        "enable": enabled,
        "host": "127.0.0.1",
        "port": 8443,
        "public_url": public_url,
        "platform_name": "mobile",
        "canonical_session_id": session_id,
        "canonical_user_id": session_id,
        "user_nickname": "本人",
        "bot_self_id": "dafeiyu",
        "live_bus": True,
        "enable_photo_gallery": False,
        "pair_code_ttl": 600,
        "token_ttl_days": 90,
        "max_upload_mb": 20,
        "history_days": 30,
        "media_days": 7,
        "allowed_origins": [],
        "push_bark_url": "",
        "push_ntfy_topic": "",
        "log_message_bodies": False,
        "platform_settings": {},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--public-url", default="")
    ap.add_argument("--session-id", default="1093403020")
    ap.add_argument("--disable", action="store_true")
    args = ap.parse_args()

    if not CONFIG.is_file():
        print(f"[FAIL] 找不到 {CONFIG}")
        return 1

    with io.open(CONFIG, encoding="utf-8-sig") as fh:
        cfg = json.load(fh)

    platforms = cfg.setdefault("platform", [])
    entry = build(args.public_url.strip(), args.session_id.strip(), not args.disable)

    replaced = False
    for idx, item in enumerate(platforms):
        if isinstance(item, dict) and item.get("id") == PLATFORM_ID:
            platforms[idx] = {**item, **entry}
            replaced = True
            break
    if not replaced:
        platforms.append(entry)

    backup = CONFIG.with_suffix(f".json.bak-patch-{time.strftime('%H%M%S')}")
    shutil.copy2(CONFIG, backup)

    with io.open(CONFIG, "w", encoding="utf-8-sig") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=2)

    print(f"[OK] {'更新' if replaced else '新增'}平台 {PLATFORM_ID}  enable={entry['enable']}  port={entry['port']}")
    print(f"     public_url = {entry['public_url'] or '(空)'}")
    print(f"     umo 将是    mobile:FriendMessage:{entry['canonical_session_id']}")
    print(f"     备份        {backup.name}")
    print(f"     平台清单    {[p.get('id') for p in platforms if isinstance(p, dict)]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
