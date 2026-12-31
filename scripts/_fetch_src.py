#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""取一首歌的原唱 mp3（走插件自己的 QQ 音乐 VIP 凭据），落到 rvc-backend/temp/src-<歌>.mp3。

用法（在 wechat-ai-stack 目录下）：
    astrbot/.venv/Scripts/python.exe -X utf8 scripts/_fetch_src.py 愿与愁 晴天
"""
import asyncio
import importlib
import os
import ssl
import sys
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "astrbot", "data", "plugins"))

api = importlib.import_module("astrbot_plugin_matsuko_cover.api")

OUT_DIR = os.path.join(HERE, "rvc-backend", "temp")


async def grab(name: str) -> str | None:
    cli = api.QQMusicAPI()
    try:
        songs = await cli.fetch_data(name, limit=6)
        if not songs:
            print(f"[{name}] 搜不到")
            return None
        # 优先选歌名完全一致的
        pick = next((s for s in songs if s["name"].strip() == name), songs[0])
        print(f"[{name}] 选中: {pick['name']} - {pick['artists']} mid={pick['songmid']}")
        url = await cli.fetch_song_url(pick["songmid"], pick["name"], quality="320")
        if not url:
            print(f"[{name}] 取链失败")
            return None
        os.makedirs(OUT_DIR, exist_ok=True)
        dst = os.path.join(OUT_DIR, f"src-{name}.mp3")
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60, context=ctx) as resp, open(dst, "wb") as fh:
            fh.write(resp.read())
        size = os.path.getsize(dst)
        print(f"[{name}] 下载完成 {size} bytes -> {dst}")
        if size < 500_000:
            print(f"[{name}] ⚠ 文件偏小，可能不是整首")
        return dst
    finally:
        try:
            await cli.close()
        except Exception:
            pass


async def main():
    names = sys.argv[1:] or ["愿与愁"]
    for n in names:
        await grab(n)


if __name__ == "__main__":
    asyncio.run(main())
