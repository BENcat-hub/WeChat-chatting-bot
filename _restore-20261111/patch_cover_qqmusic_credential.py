#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""给 matsudo_cover 的 QQMusicAPI 加「用本人 VIP 凭据取链」能力。

改动点（api.py）：
1. 新增 _credential_path / _load_credential / _save_credential / _maybe_refresh_credential
2. _get_client() 改为带凭据构造 QMClient(credential)
3. fetch_song_url 的官方 API 段改用 _song_urls_with_cred()，凭据过期时刷新一次再重试

凭据文件查找顺序：
  $QQMUSIC_CREDENTIAL_FILE
  -> 从插件目录向上找 secrets/qqmusic_credential.json
  -> 插件目录下 qqmusic_credential.json
"""

from __future__ import annotations

import py_compile
import shutil
import sys
import time
from pathlib import Path

API = Path(__file__).resolve().parents[1] / "astrbot/data/plugins/astrbot_plugin_matsuko_cover/api.py"
BAK_DIR = API.parent / "_bak"

OLD_GET_CLIENT = '''    async def _get_client(self):
        """获取或创建客户端"""
        if self._client is None:
            self._client = QMClient()
            await self._client.__aenter__()
        return self._client
'''

NEW_GET_CLIENT = '''    # ---- 2026-11-16：用本人 QQ 音乐 VIP 凭据取链（扫码登录脚本 scripts/qqmusic_login.py） ----
    def _credential_path(self):
        """定位凭据文件；找不到就返回 None（此时退化为匿名取链）。"""
        import os
        env = os.environ.get("QQMUSIC_CREDENTIAL_FILE", "").strip()
        if env:
            p = Path(env)
            return p if p.is_file() else None
        here = Path(__file__).resolve().parent
        for base in [here, *here.parents][:6]:
            cand = base / "secrets" / "qqmusic_credential.json"
            if cand.is_file():
                return cand
        cand = here / "qqmusic_credential.json"
        return cand if cand.is_file() else None

    def _load_credential(self):
        path = self._credential_path()
        if not path:
            return None
        try:
            from qqmusic_api import Credential
            data = json.loads(path.read_text(encoding="utf-8"))
            cred = Credential(**data)
            if not getattr(cred, "musicid", 0) or not getattr(cred, "musickey", ""):
                logger.warning(f"QQ凭据不完整，忽略: {path}")
                return None
            logger.info(f"QQ凭据已加载: musicid={cred.musicid} file={path}")
            return cred
        except Exception as e:
            logger.warning(f"QQ凭据加载失败({path}): {e}")
            return None

    def _save_credential(self, cred) -> None:
        path = self._credential_path()
        if not path:
            return
        try:
            path.write_text(json.dumps(cred.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
            logger.info(f"QQ凭据已刷新并保存: {path}")
        except Exception as e:
            logger.warning(f"QQ凭据保存失败: {e}")

    @staticmethod
    def _cred_expired_soon(cred, within: int = 600) -> bool:
        ts = int(getattr(cred, "expired_at", 0) or 0)
        if ts <= 0:
            return False
        now_ms = time.time() * 1000
        # expired_at 可能是秒也可能是毫秒
        target = ts if ts > 10 ** 12 else ts * 1000
        return (target - now_ms) < within * 1000

    async def _maybe_refresh_credential(self, client, cred):
        """凭据快过期就刷新一次；失败保持原样。"""
        if cred is None or not self._cred_expired_soon(cred):
            return cred
        try:
            new_cred = await client.login.refresh_credential(cred)
            if new_cred:
                self._save_credential(new_cred)
                logger.info("QQ凭据已刷新")
                return new_cred
        except Exception as e:
            logger.warning(f"QQ凭据刷新失败（继续用旧凭据）: {e}")
        return cred

    async def _get_client(self):
        """获取或创建客户端（带 vip 凭据时自动登录态取链）"""
        if self._client is None:
            cred = self._load_credential()
            self._client = QMClient(cred) if cred else QMClient()
            await self._client.__aenter__()
            self._credential = cred
            cred2 = await self._maybe_refresh_credential(self._client, cred)
            if cred2 is not cred and cred2 is not None:
                self._credential = cred2
        return self._client

    async def _song_urls_with_cred(self, songmid: str, file_type):
        """取链：凭据失效时刷新一次再重试。"""
        from qqmusic_api.modules.song import SongFileInfo
        client = await self._get_client()
        try:
            return await client.song.get_song_urls(
                [SongFileInfo(mid=str(songmid))], file_type=file_type
            )
        except Exception as e:
            logger.warning(f"官方API取链异常({type(e).__name__}: {e})，刷新凭据后重试")
            cred = getattr(self, "_credential", None)
            if cred is None:
                raise
            try:
                new_cred = await client.login.refresh_credential(cred)
                if not new_cred:
                    raise
                self._save_credential(new_cred)
                self._credential = new_cred
                await client.close()
                self._client = QMClient(new_cred)
                await self._client.__aenter__()
                return await self._client.song.get_song_urls(
                    [SongFileInfo(mid=str(songmid))], file_type=file_type
                )
            except Exception as e2:
                logger.warning(f"刷新凭据后仍失败: {e2}")
                raise e
'''

OLD_CALL = '''            client = await self._get_client()
            from qqmusic_api.modules.song import SongFileInfo, SongFileType
            # 2026-11-11：qqmusic_api 0.8.2 只接受 SongFileInfo 列表，传字符串会 AttributeError
            result = await client.song.get_song_urls(
                [SongFileInfo(mid=str(songmid))], file_type=SongFileType.MP3_128
            )
'''

NEW_CALL = '''            client = await self._get_client()
            from qqmusic_api.modules.song import SongFileType
            # 2026-11-11：qqmusic_api 0.8.2 只接受 SongFileInfo 列表，传字符串会 AttributeError
            # 2026-11-16：走 _song_urls_with_cred，凭据失效时自动刷新一次
            file_type = SongFileType.MP3_128
            q = (quality or "").lower()
            if q in ("320", "320k", "hq"):
                file_type = SongFileType.MP3_320
            elif q in ("flac", "lossless"):
                file_type = SongFileType.FLAC
            result = await self._song_urls_with_cred(songmid, file_type)
'''


def patch_text(src: str) -> str:
    if "async def _song_urls_with_cred" in src:
        return src  # 已打过
    if src.count(OLD_GET_CLIENT) != 1:
        raise SystemExit(f"锚点 _get_client 命中 {src.count(OLD_GET_CLIENT)} 次，放弃")
    if src.count(OLD_CALL) != 1:
        raise SystemExit(f"锚点 get_song_urls 命中 {src.count(OLD_CALL)} 次，放弃")
    src = src.replace(OLD_GET_CLIENT, NEW_GET_CLIENT)
    src = src.replace(OLD_CALL, NEW_CALL)
    if not src.startswith("import time"):
        src = "import time\n" + src
    if "from pathlib import Path" not in src.split("class ")[0]:
        src = src.replace("import time\n", "import time\nfrom pathlib import Path\n", 1)
    return src


def main() -> int:
    src = API.read_text(encoding="utf-8")
    out = patch_text(src)
    if out == src:
        print("api.py 已是新版本，无需改动")
        return 0
    BAK_DIR.mkdir(exist_ok=True)
    bak = BAK_DIR / f"api.py.bak-qqvip-{time.strftime('%Y%m%d-%H%M%S')}"
    shutil.copy2(API, bak)
    API.write_text(out, encoding="utf-8")
    py_compile.compile(str(API), doraise=True)
    print(f"patched: {API}\nbackup: {bak}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
