# -*- coding: utf-8 -*-
"""修 rvc 翻唱的音源链路（2026-11-11）

1) api.py::QQMusicAPI.fetch_song_url —— qqmusic_api 0.8.2 的 get_song_urls 只吃
   SongFileInfo 列表，原来传 [songmid] 字符串会 AttributeError('str' has no 'mid')。
2) api.py::NetEaseMusicAPI.fetch_extra —— hhlqilongzhu 证书过期；改用官方
   outer 直链（music.163.com/song/media/outer/url?id=N.mp3）优先，探测失败再回退。
3) main.py —— 后端 server.py::convert 只认本地文件，但插件给网易源传的是歌曲 ID
   （str(selected_song["id"])），必然 "找不到源音频"。新增 _download_netease_audio，
   在提交后端前把 outer 直链下到本地，并跳过 VIP/版权曲（返回 HTML 的候选）。
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugins\astrbot_plugin_matsuko_cover")
API = ROOT / "api.py"
MAIN = ROOT / "main.py"

LOG: list[str] = []


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def patch_api():
    src = API.read_text(encoding="utf-8")
    orig = src

    # --- 1) QQ 官方取链 ---
    old_q = "            result = await client.song.get_song_urls([songmid])\n"
    new_q = (
        "            from qqmusic_api.modules.song import SongFileInfo, SongFileType\n"
        "            # 2026-11-11：qqmusic_api 0.8.2 只接受 SongFileInfo 列表，传字符串会 AttributeError\n"
        "            result = await client.song.get_song_urls(\n"
        "                [SongFileInfo(mid=str(songmid))], file_type=SongFileType.MP3_128\n"
        "            )\n"
    )
    if old_q not in src:
        fail("api.py: 未找到 get_song_urls([songmid]) 锚点")
    src = src.replace(old_q, new_q, 1)

    # --- 2) 网易 fetch_extra ---
    old_ne = '''    async def fetch_extra(self, song_id: str | int) -> dict[str, str]:
        """
        获取额外信息
        """
        url = f"https://www.hhlqilongzhu.cn/api/dg_wyymusic.php?id={song_id}&br=7&type=json"
        result = await self._request(url)
        return {
            "title": result.get("title"),
            "author": result.get("singer"),
            "cover_url": result.get("cover"),
            "audio_url": result.get("music_url"),
        }
'''
    new_ne = '''    async def fetch_extra(self, song_id: str | int) -> dict[str, str]:
        """
        获取额外信息

        2026-11-11：hhlqilongzhu 的证书已过期，优先用官方 outer 直链；
        直链对 VIP/版权曲会落到 /404 返回 HTML，这里用 Content-Type 探测挡掉。
        """
        sid = str(song_id)
        if sid.isdigit():
            outer = f"https://music.163.com/song/media/outer/url?id={sid}.mp3"
            try:
                async with self.session.get(
                    outer,
                    headers={**self.headers, "User-Agent": self.header["User-Agent"]},
                    allow_redirects=True,
                ) as resp:
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    if resp.status == 200 and "html" not in ctype:
                        return {
                            "title": "",
                            "author": "",
                            "cover_url": "",
                            "audio_url": outer,
                        }
                    logger.warning(f"网易 outer 直链不可用 id={sid} status={resp.status} ctype={ctype}")
            except Exception as e:  # noqa: BLE001
                logger.warning(f"网易 outer 直链探测失败 id={sid}: {e}")

        url = f"https://www.hhlqilongzhu.cn/api/dg_wyymusic.php?id={song_id}&br=7&type=json"
        try:
            result = await self._request(url)
        except Exception as e:  # noqa: BLE001
            logger.warning(f"hhlqilongzhu 取链失败 id={song_id}: {e}")
            return {"title": None, "author": None, "cover_url": None, "audio_url": None}
        return {
            "title": result.get("title"),
            "author": result.get("singer"),
            "cover_url": result.get("cover"),
            "audio_url": result.get("music_url"),
        }
'''
    if old_ne not in src:
        fail("api.py: 未找到 NetEaseMusicAPI.fetch_extra 锚点")
    src = src.replace(old_ne, new_ne, 1)

    if src == orig:
        fail("api.py: 没有任何改动")
    API.write_text(src, encoding="utf-8")
    print("OK api.py 已打 2 处补丁")


def patch_main():
    src = MAIN.read_text(encoding="utf-8")
    orig = src

    # --- 3a) 插入 helper（放在 _download_audio 之前） ---
    anchor_def = "    async def _download_audio(self, url: str, suffix: str = \".mp3\") -> Optional[str]:\n"
    if anchor_def not in src:
        fail("main.py: 未找到 _download_audio 定义锚点")
    helper = '''    async def _download_netease_audio(self, songs: list, primary_id: str) -> Optional[str]:
        """网易云音源：把 outer 直链下到本地，返回本地路径。

        2026-11-11：rvc-backend/server.py 的 convert() 第一行就要求 src.is_file()，
        而插件过去给网易源传的是歌曲 ID，必然报「找不到源音频」。这里提前落盘。
        VIP/版权曲的 outer 直链会落到 /404 返回 HTML，用 Content-Type + 首字节挡掉，
        再依次尝试搜索结果里的其它候选。
        """
        import aiohttp

        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Referer": "http://music.163.com/",
        }
        candidate_ids: list[str] = []
        for sid in [primary_id] + [str(s.get("id")) for s in (songs or [])[1:5]]:
            if sid and str(sid).isdigit() and str(sid) not in candidate_ids:
                candidate_ids.append(str(sid))

        temp_dir = os.path.join(os.path.dirname(__file__), "temp_audio")
        os.makedirs(temp_dir, exist_ok=True)
        max_bytes = int(float(self.max_local_audio_size_mb) * 1024 * 1024)

        for sid in candidate_ids:
            url = f"https://music.163.com/song/media/outer/url?id={sid}.mp3"
            try:
                async with aiohttp.ClientSession(
                    headers=headers, timeout=aiohttp.ClientTimeout(total=120)
                ) as session:
                    async with session.get(url) as resp:
                        if resp.status != 200:
                            logger.warning(f"[网易音源] id={sid} HTTP {resp.status}，跳过候选")
                            continue
                        ctype = (resp.headers.get("Content-Type") or "").lower()
                        head = await resp.content.read(4)
                        if "html" in ctype or not head.startswith(
                            (b"ID3", b"\\xff\\xfb", b"\\xff\\xf3", b"\\xff\\xf2", b"fLaC", b"OggS")
                        ):
                            logger.warning(
                                f"[网易音源] id={sid} 非音频响应(ctype={ctype})，跳过候选"
                            )
                            continue
                        dest = os.path.join(temp_dir, f"ne_{uuid.uuid4().hex[:8]}.mp3")
                        written = len(head)
                        with open(dest, "wb") as f:
                            f.write(head)
                            async for chunk in resp.content.iter_chunked(16384):
                                written += len(chunk)
                                if written > max_bytes:
                                    raise ValueError(
                                        f"下载的音频超过 {self.max_local_audio_size_mb}MB 限制"
                                    )
                                f.write(chunk)
                        logger.info(
                            f"[网易音源] id={sid} 下载完成 "
                            f"{os.path.getsize(dest) / 1024 / 1024:.2f}MiB -> {dest}"
                        )
                        return dest
            except Exception as e:  # noqa: BLE001
                logger.warning(f"[网易音源] id={sid} 下载失败: {e}")
        return None

'''
    src = src.replace(anchor_def, helper + anchor_def, 1)

    # --- 3b) 提交后端前，非 QQ 源先下载到本地 ---
    anchor_call = "            base_url = self._get_engine_base_url(api_type)\n"
    if src.count(anchor_call) != 1:
        fail(f"main.py: base_url 锚点出现 {src.count(anchor_call)} 次，无法唯一定位")
    inject = '''            # === 网易云等非 QQ 源：后端只认本地文件，必须先在这里落盘 ===
            if actual_music_source != "qqmusic" and str(song_input_for_api).isdigit():
                downloaded_src = await self._download_netease_audio(
                    songs, str(song_input_for_api)
                )
                if not downloaded_src:
                    logger.error(
                        f"[CoverFlow:{flow_id}] stage=netease_download_failed 全部候选无可用直链"
                    )
                    return (
                        f"❌ 网易云音源获取失败: 《{song_name}》没有可播放的直链"
                        "（大概率是 VIP/版权曲）。换一首或改用 music_source='qqmusic' 再试。"
                    )
                song_input_for_api = downloaded_src
                logger.info(
                    f"[CoverFlow:{flow_id}] stage=netease_download_done file={downloaded_src}"
                )

'''
    src = src.replace(anchor_call, inject + anchor_call, 1)

    if src == orig:
        fail("main.py: 没有任何改动")
    MAIN.write_text(src, encoding="utf-8")
    print("OK main.py 已打 2 处补丁")


if __name__ == "__main__":
    bak = ROOT / "_bak"
    bak.mkdir(exist_ok=True)
    for f in (API, MAIN):
        shutil.copy2(f, bak / (f.name + ".bak-audiosrc-20261111"))
    print("备份 -> " + str(bak))
    patch_api()
    patch_main()
    print("DONE")
