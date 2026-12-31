# -*- coding: utf-8 -*-
"""QQ 源拿不到链接时，自动借网易云同名音源（2026-11-11）

背景：QQ 官方取链对原唱普遍返回 result=104003（无版权/需会员），换 MP3_128/320/FLAC
      三档都一样；备选链 jkapi 缺 key、lolimi 域名已死，于是整单必失败。
      而网易云这条路有候选循环（VIP 曲落 /404 返回 HTML → 跳过下一条），实测能兜住。
      所以：QQ 失败不再直接报错，回落网易云重跑一次。

插入点：QQ 分支里两处 `return error_msg`（重试耗尽 / 未开启重试），都改成走回落。
安全：回落只把 music_source 换成 netease 递归调一次 _do_cover；netease 分支不会回跳 QQ，
      不会死循环。qq_api.close() 仍在 try/finally 里执行。
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugins\astrbot_plugin_matsuko_cover")
MAIN = ROOT / "main.py"

# 1) 重试耗尽那处（缩进 28）
OLD_RETRY = '''                            logger.error(error_msg)
                            return error_msg
                    else:
                        audio_url = await qq_api.fetch_song_url(songmid, song_display_name)
'''
NEW_RETRY = '''                            logger.error(error_msg)
                            return await self._qq_source_fallback(
                                event, song_name, api_type, model_index, key_shift,
                                song_display_name, error_msg,
                            )
                    else:
                        audio_url = await qq_api.fetch_song_url(songmid, song_display_name)
'''

# 2) 未开启重试时的兜底那处（缩进 24）
OLD_PLAIN = '''                        error_msg = f"❌ QQ音乐源获取失败: 无法获取《{song_display_name}》的播放链接。可能原因：1) 该歌曲是VIP专享 2) QQ音乐API限制 3) 网络问题。建议换一首歌或稍后再试。"
                        logger.error(error_msg)
                        return error_msg
'''
NEW_PLAIN = '''                        error_msg = f"❌ QQ音乐源获取失败: 无法获取《{song_display_name}》的播放链接。可能原因：1) 该歌曲是VIP专享 2) QQ音乐API限制 3) 网络问题。建议换一首歌或稍后再试。"
                        logger.error(error_msg)
                        return await self._qq_source_fallback(
                            event, song_name, api_type, model_index, key_shift,
                            song_display_name, error_msg,
                        )
'''

# 3) 新方法：放在 _download_netease_audio 之前
ANCHOR = "    async def _download_netease_audio(self, songs: list, primary_id: str) -> Optional[str]:\n"
HELPER = '''    async def _qq_source_fallback(
        self,
        event: AstrMessageEvent,
        song_name: str,
        api_type: str,
        model_index: int,
        key_shift,
        song_display_name: str,
        error_msg: str,
    ) -> str:
        """QQ 拿不到播放链接时，借网易云同名音源重跑一次。

        2026-11-11：QQ 官方取链对原唱普遍 result=104003（无版权/会员），三档音质都一样；
        备选链 jkapi 缺 key、lolimi 域名已死。网易云这条有候选循环，能跳过 VIP 曲落到
        可播版本，所以不再让整单失败。netease 分支不会回跳这里，不会循环。
        """
        logger.warning(f"QQ音乐无可用链接（{song_display_name}），回落网易云重试：{error_msg}")
        try:
            await self._send_progress_notice(
                event,
                f"ℹ️ QQ音乐《{song_display_name}》拿不到版权播放链接，"
                "已自动改用网易云同名音源重试...",
            )
        except Exception:
            pass
        try:
            return await self._do_cover(
                event, song_name, api_type, model_index, key_shift, "netease"
            )
        except Exception as e:  # noqa: BLE001
            logger.error(f"QQ → 网易云回落失败: {e}")
            return error_msg

'''

src = MAIN.read_text(encoding="utf-8")
for label, old, new in (
    ("重试耗尽分支", OLD_RETRY, NEW_RETRY),
    ("未开重试分支", OLD_PLAIN, NEW_PLAIN),
    ("回落方法插入点", ANCHOR, HELPER + ANCHOR),
):
    if src.count(old) != 1:
        print(f"FAIL: 锚点 {label} 命中 {src.count(old)} 次")
        sys.exit(1)
    src = src.replace(old, new, 1)

bak = ROOT / "_bak"
bak.mkdir(exist_ok=True)
shutil.copy2(MAIN, bak / "main.py.bak-qqfallback-20261111")
MAIN.write_text(src, encoding="utf-8")
print("OK QQ→网易云回落已接入（2 处 return + 1 个新方法）")
