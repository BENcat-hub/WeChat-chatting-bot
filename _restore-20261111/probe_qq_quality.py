# -*- coding: utf-8 -*-
"""原唱 104003 到底能不能靠换音质档/换接口绕过去"""
import asyncio
import sys

sys.path.insert(0, r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugins\astrbot_plugin_matsuko_cover")

from qqmusic_api import Client as QMClient  # noqa: E402
from qqmusic_api.modules.song import SongFileInfo, SongFileType  # noqa: E402

OUT = r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\_restore-20261111\qq_quality_probe.txt"
lines = []
CASES = [
    ("晴天/周杰伦(原唱)", "0039MnYb0qxYhV"),
    ("小幸运/田馥甄(原唱)", "001zgoLn3UZwoX"),
    ("晴天/Lucky小爱(可播)", "0042rlGx2WHBrG"),
]
TYPES = ["MP3_128", "MP3_320", "FLAC", "M4A"]


async def main():
    c = QMClient()
    for label, mid in CASES:
        lines.append(f"== {label} mid={mid}")
        for tname in TYPES:
            ft = getattr(SongFileType, tname, None)
            if ft is None:
                lines.append(f"   {tname}: 类型不存在")
                continue
            try:
                r = await c.song.get_song_urls([SongFileInfo(mid=mid)], file_type=ft)
                d = r.data[0]
                lines.append(f"   {tname}: result={d.result} purl={'有' if d.purl else '空'}")
            except Exception as e:  # noqa: BLE001
                lines.append(f"   {tname}: EXC {type(e).__name__}: {str(e)[:60]}")
    await c.close()


try:
    asyncio.run(main())
except Exception as e:  # noqa: BLE001
    lines.append(f"FATAL {type(e).__name__}: {e}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("done")
