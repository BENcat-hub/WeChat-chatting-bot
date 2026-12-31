# -*- coding: utf-8 -*-
"""验证 QQ 官方取链补丁（SongFileInfo）是否还能拿到 purl"""
import asyncio
import sys

sys.path.insert(0, r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugins\astrbot_plugin_matsuko_cover")

from api import QQMusicAPI  # noqa: E402

OUT = r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\_restore-20261111\qq_probe.txt"
lines = []


async def main():
    api = QQMusicAPI(api_key="")
    for kw in ["小幸运", "晴天"]:
        songs = await api.fetch_data(keyword=kw, limit=3)
        lines.append(f"[{kw}] search -> {len(songs)}")
        for s in songs[:2]:
            sid = s.get("mid") or s.get("songmid") or s.get("id")
            lines.append(f"   {s.get('name')} / {s.get('artists')} mid={sid}")
            url = await api.fetch_song_url(str(sid), s.get("name", ""))
            lines.append(f"     url={url[:110] if url else '(空)'}")
    await api.close()


try:
    asyncio.run(main())
except Exception as e:  # noqa: BLE001
    lines.append(f"FATAL {type(e).__name__}: {e}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("written")
