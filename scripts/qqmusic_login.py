#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""QQ 音乐扫码登录：把本人 VIP 凭据存到本地，供曲库取链使用。

用法（必须用 astrbot 的 venv，里面装了 qqmusic_api 0.8.2）：

    astrbot\\.venv\\Scripts\\python.exe -X utf8 scripts\\qqmusic_login.py --minutes 10

行为：
  1. 出一张二维码，固定写到 logs/qqmusic_qr/latest.png（并放大版 latest-big.png）
  2. 每 2 秒轮询；二维码过期就**自动换一张新的**（继续写同一个文件名）
  3. 扫码并在手机上确认后，把凭据写入 secrets/qqmusic_credential.json
  4. 顺手用 VIP 凭据验一次取链（周杰伦《晴天》MP3_320），打印 result/purl

凭据只落本机磁盘，不上传任何地方；删掉那个 json 就等于退出登录。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SECRETS = REPO / "secrets"
OUT_FILE = SECRETS / "qqmusic_credential.json"
QR_DIR = REPO / "logs" / "qqmusic_qr"
LATEST = QR_DIR / "latest.png"
LATEST_BIG = QR_DIR / "latest-big.png"
TRIGGER = QR_DIR / "refresh.trigger"


def _write_qr(qr) -> None:
    """每张码写独立文件名（避免被 GUI 预览句柄占用时写失败），并尽力维护 latest 副本。"""
    QR_DIR.mkdir(parents=True, exist_ok=True)
    qr_path = qr.save(QR_DIR)
    if not (qr_path and qr_path.is_file()):
        return
    ts = time.strftime("%H%M%S")
    raw = QR_DIR / f"qr-{ts}.png"
    big = QR_DIR / f"qr-{ts}-big.png"
    try:
        raw.write_bytes(qr_path.read_bytes())
    except Exception as exc:  # noqa: BLE001
        print(f"[login] 保存原图失败：{exc}", flush=True)
    try:
        from PIL import Image

        im = Image.open(qr_path).convert("L")
        scale = max(1, 555 // max(im.size))
        im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(big)
    except Exception as exc:  # noqa: BLE001
        print(f"[login] 生成放大码失败：{exc}", flush=True)
    # latest 副本尽力更新，失败不影响扫码（GUI 预览有时会占着旧文件）
    for src, dst in ((raw, LATEST), (big, LATEST_BIG)):
        if not src.is_file():
            continue
        for _ in range(3):
            try:
                dst.write_bytes(src.read_bytes())
                break
            except Exception:  # noqa: BLE001
                time.sleep(0.3)
    print(f"[login] 二维码就绪 {ts}：{big if big.is_file() else raw}", flush=True)


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=10.0)
    args = ap.parse_args()

    try:
        from qqmusic_api import Client
        from qqmusic_api.models.login import QRCodeLoginEvents, QRLoginType
    except Exception as exc:  # noqa: BLE001
        print(f"[login] 缺少 qqmusic_api：{exc}")
        return 2

    SECRETS.mkdir(parents=True, exist_ok=True)
    client = Client()
    await client.__aenter__()
    try:
        deadline = time.time() + args.minutes * 60
        credential = None
        rounds = 0
        while time.time() < deadline and credential is None:
            rounds += 1
            qr = await client.login.get_qrcode(QRLoginType.QQ)
            if not qr or not qr.data:
                print("[login] 取二维码失败，3 秒后重试", flush=True)
                await asyncio.sleep(3)
                continue
            _write_qr(qr)
            print(f"[login] 第 {rounds} 张二维码，请在手机上扫码并确认", flush=True)

            last = None
            while time.time() < deadline:
                if TRIGGER.exists():
                    try:
                        TRIGGER.unlink()
                    except Exception:
                        pass
                    print("[login] 收到刷新请求，换新码", flush=True)
                    break
                try:
                    res = await client.login.check_qrcode(qr)
                except Exception as exc:  # noqa: BLE001
                    print(f"[login] 轮询异常：{type(exc).__name__}: {exc}", flush=True)
                    await asyncio.sleep(3)
                    continue
                name = getattr(res.event, "name", str(res.event))
                if name != last:
                    print(f"[login] 状态：{name}", flush=True)
                    last = name
                if res.event == QRCodeLoginEvents.DONE and res.credential:
                    credential = res.credential
                    break
                if res.event in (QRCodeLoginEvents.TIMEOUT, QRCodeLoginEvents.REFUSE):
                    print("[login] 这张过期/被拒，自动换一张", flush=True)
                    break
                await asyncio.sleep(2)

        if credential is None:
            print("[login] 到点了还没扫码成功，退出（重跑本脚本即可）", flush=True)
            return 5

        payload = credential.model_dump()
        OUT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[login] 登录成功，凭据已写入 {OUT_FILE}", flush=True)
        print(f"[login] musicid={payload.get('musicid')} expired_at={payload.get('expired_at')}", flush=True)

        try:
            from qqmusic_api.modules.song import SongFileInfo, SongFileType

            vip = Client(credential)
            await vip.__aenter__()
            try:
                r = await vip.song.get_song_urls(
                    [SongFileInfo(mid="0039MnYb0qxYhV")], file_type=SongFileType.MP3_320
                )
                item = r.data[0] if r.data else None
                print(
                    f"[login] VIP 验证取链（晴天 320）：result={getattr(item, 'result', None)} "
                    f"purl={'有' if getattr(item, 'purl', '') else '空'}",
                    flush=True,
                )
            finally:
                await vip.close()
        except Exception as exc:  # noqa: BLE001
            print(f"[login] 验证取链失败（不影响登录）：{type(exc).__name__}: {exc}", flush=True)
        return 0
    finally:
        await client.close()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
