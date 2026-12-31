# -*- coding: utf-8 -*-
"""QQ 取链之后那一段：字段名 + 真下载能不能成"""
import asyncio
import os
import sys

sys.path.insert(0, r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugins\astrbot_plugin_matsuko_cover")

import aiohttp  # noqa: E402
from api import QQMusicAPI  # noqa: E402

OUT = r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\_restore-20261111\qq_stage2_probe.txt"
lines = []


async def main():
    api = QQMusicAPI(api_key="")
    songs = await api.fetch_data(keyword="晴天", limit=3)
    if songs:
        lines.append("fetch_data 第一条原始字段：")
        for k, v in songs[0].items():
            lines.append(f"   {k!r} = {str(v)[:80]!r}")
    # 找一个能出链的
    target = None
    for s in songs:
        sid = s.get("mid") or s.get("songmid") or s.get("id")
        u = await api.fetch_song_url(str(sid), s.get("name", ""))
        if u:
            target = (s, u)
            break
    if not target:
        lines.append("没有拿到任何直链")
        await api.close()
        return
    s, url = target
    lines.append(f"\n选中: {s.get('name')} / {s.get('artists')}  url={url[:100]}")

    # 复刻 _download_audio：无 UA / 无 Referer，跟插件一模一样
    for label, headers in (
        ("裸下（与 _download_audio 一致）", None),
        ("带 UA+Referer", {"User-Agent": "Mozilla/5.0", "Referer": "https://y.qq.com/"}),
    ):
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as sess:
                kw = {"headers": headers} if headers else {}
                async with sess.get(url, **kw) as resp:
                    ctype = resp.headers.get("Content-Type")
                    n = 0
                    head = b""
                    async for chunk in resp.content.iter_chunked(65536):
                        if not head:
                            head = chunk[:16]
                        n += len(chunk)
                        if n > 3 * 1024 * 1024:
                            break
                    lines.append(
                        f"[{label}] status={resp.status} ctype={ctype} bytes={n} head={head[:8]!r}"
                    )
        except Exception as e:  # noqa: BLE001
            lines.append(f"[{label}] EXC {type(e).__name__}: {e}")
    await api.close()


try:
    asyncio.run(main())
except Exception as e:  # noqa: BLE001
    lines.append(f"FATAL {type(e).__name__}: {e}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("done")
