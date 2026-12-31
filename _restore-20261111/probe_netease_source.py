# -*- coding: utf-8 -*-
"""独立验证网易音源：搜索 + outer 直链下载（不依赖 AstrBot 运行时）"""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugins\astrbot_plugin_matsuko_cover")

from api import NetEaseMusicAPI  # noqa: E402

OUT = r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\_restore-20261111\netease_probe.txt"
lines = []


async def main():
    api = NetEaseMusicAPI()
    songs = await api.fetch_data(keyword="小幸运", limit=5)
    lines.append(f"search -> {len(songs)} songs")
    for s in songs:
        lines.append(f"  id={s.get('id')} name={s.get('name')} artists={s.get('artists')}")

    # 逐个候选试 outer 直链（复刻 main.py::_download_netease_audio 的判定）
    import aiohttp

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Referer": "http://music.163.com/",
    }
    temp_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_audio")
    os.makedirs(temp_dir, exist_ok=True)
    got = None
    for s in songs[:3]:
        sid = str(s.get("id"))
        url = f"https://music.163.com/song/media/outer/url?id={sid}.mp3"
        try:
            async with aiohttp.ClientSession(headers=headers, timeout=aiohttp.ClientTimeout(total=120)) as sess:
                async with sess.get(url) as resp:
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    head = await resp.content.read(4)
                    ok = resp.status == 200 and "html" not in ctype and head.startswith(
                        (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"fLaC", b"OggS")
                    )
                    lines.append(f"  outer id={sid} status={resp.status} ctype={ctype} head={head!r} ok={ok}")
                    if ok:
                        dest = os.path.join(temp_dir, f"ne_{uuid.uuid4().hex[:8]}.mp3")
                        written = len(head)
                        with open(dest, "wb") as f:
                            f.write(head)
                            async for chunk in resp.content.iter_chunked(16384):
                                written += len(chunk)
                                f.write(chunk)
                        lines.append(f"  DOWNLOADED {dest} {written/1024/1024:.2f}MiB")
                        got = dest
                        break
        except Exception as e:  # noqa: BLE001
            lines.append(f"  outer id={sid} EXC {type(e).__name__}: {e}")
    lines.append(f"RESULT={got}")
    await api.close()


try:
    asyncio.run(main())
except Exception as e:  # noqa: BLE001
    lines.append(f"FATAL {type(e).__name__}: {e}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("written", OUT)
