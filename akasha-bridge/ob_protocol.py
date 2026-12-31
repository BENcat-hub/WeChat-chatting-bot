"""
OneBot v11 协议处理模块。

包括：
- make_message_event() — 构造 OneBot 消息事件 JSON
- push_event() — 通过 WebSocket 推送事件给 AstrBot
- _handle_ob_api() — 处理 AstrBot 发来的 API 请求（send_msg 等）
- _extract_text() — 从 OneBot message 段提取纯文本
"""

import asyncio
import base64
import json
import os
import re
import tempfile
import threading
import time
import logging

import requests

import state
import config

log = logging.getLogger("ob11-bridge")

# 同一条翻唱插件既发 record 又发 file 时，内容相同只投递一次（record 可能被转成
# 临时文件，路径不同但字节一样），窗口内按内容指纹去重。
_FILE_DEDUPE_WINDOW = 20.0
_recent_file_sends: dict[str, float] = {}
_file_dedupe_lock = threading.Lock()


def _note_voice_failure(contact: str, path: str, reason: str = "") -> None:
    """气泡没发出去时记一条，供下一轮/人工补发（不发文件卡片，不重试）。"""
    rec = {
        "ts": int(time.time()),
        "at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "contact": contact,
        "file": os.path.basename(path),
        "path": path,
        "bytes": os.path.getsize(path) if os.path.exists(path) else None,
        "reason": reason or "voice bubble not verified",
    }
    try:
        os.makedirs(os.path.dirname(config.VOICE_FAILURE_LOG), exist_ok=True)
        with open(config.VOICE_FAILURE_LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except Exception as exc:  # noqa: BLE001
        log.warning(f"[OB11] 语音失败记录写不进去: {exc}")
    log.warning(f"[OB11] 语音没发出去（不落文件卡片）: {rec['file']} → {contact}")


def _queue_note(contact: str) -> str:
    """发送失败时，日志里「到底有没有进重发队列」的事实。

    2026-10-28：原来无条件写「已交重发队列」，而用户F别名那 4 条其实被
    _retryable() 判成不可重发、当场丢弃，日志把排查引向了错误方向。
    """
    try:
        n = state.sender_instance.pending_for(contact)
    except Exception:  # noqa: BLE001
        return "（队列状态未知）"
    if n > 0:
        return "已进入重发队列（待发 %d 条）" % n
    if n == 0:
        return "未进入重发队列（见 [wxui] 日志确认是否为不可重试错误）"
    return "（队列状态未知）"


def _file_fingerprint(path: str) -> str:
    import hashlib

    digest = hashlib.sha1()
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        digest.update(fh.read(256 * 1024))
    return f"{size}:{digest.hexdigest()}"


_FFMPEG = os.path.join(config.STACK_ROOT, "tools", "ffmpeg", "ffmpeg.exe")


def _audio_duration_sec(path: str) -> float:
    """尽力估算音频时长（秒）；认不出返回 0.0。

    wav 直接读头（最准，TTS 产物基本都是 wav）；其他格式让 ffmpeg 打印信息后从
    「Duration: hh:mm:ss.xx」抠出来。这个值只用来决定「走语音气泡还是走文件」。
    """
    try:
        if os.path.splitext(path)[1].lower() == ".wav":
            import wave

            with wave.open(path, "rb") as wf:
                rate = wf.getframerate() or 1
                return float(wf.getnframes()) / float(rate)
    except Exception:
        pass
    if not os.path.isfile(_FFMPEG):
        return 0.0
    try:
        import re
        import subprocess

        proc = subprocess.run(
            [_FFMPEG, "-hide_banner", "-i", path],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=20,
        )
        head = (proc.stderr or "") + (proc.stdout or "")
        m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", head)
        if m:
            h, mi, s = m.groups()
            return int(h) * 3600 + int(mi) * 60 + float(s)
    except Exception:
        pass
    return 0.0


def _voice_bubble_ok(path: str) -> bool:
    """短到能塞进微信语音（≤60s）才走气泡，长音频（整首歌）仍按文件发。"""
    if not config.VOICE_BUBBLE_ENABLED:
        return False
    if os.path.splitext(path)[1].lower() not in (".wav", ".mp3", ".m4a", ".ogg"):
        return False
    dur = _audio_duration_sec(path)
    if dur <= 0:
        return False
    return dur <= config.VOICE_BUBBLE_MAX_SEC


def _send_voice_bubble_sync(contact: str, path: str, tag: str) -> dict:
    """调 scripts\\voice_send.py 把一个本地音频发成微信语音气泡。

    voice_send.py 会自己切默认麦克风到 CABLE Output、点微信录音条、播放、点发送，
    再从 WeFlow 回读确认（localType=34），最后还原默认麦克风。
    """
    import subprocess

    cmd = [
        config.VOICE_BUBBLE_PYTHON, "-X", "utf8",
        config.VOICE_BUBBLE_SCRIPT,
        "--wav", path,
        "--target", contact,
        "--tag", tag,
    ]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
        cwd=config.STACK_ROOT, timeout=config.VOICE_BUBBLE_TIMEOUT,
    )
    payload = ""
    for line in (proc.stdout or "").splitlines():
        if line.strip().startswith("{"):
            payload = line.strip()
    if not payload:
        raise RuntimeError(
            "voice_send 无输出: " + ((proc.stderr or proc.stdout or "")[-400:]))
    return json.loads(payload)


# 2026-10-22: 语音气泡是一次「点麦克风→播放→点发送」的连续 UI 录制（约 6–12 秒）。
# 期间如果别的事件往同一个微信窗口打字/点发送，会把录制打断或把内容打进输入框
# （实测 08:00 那次：TTS 语音正在录，AstrBot 同时补发 5 段文字 → 气泡没出来，
# 只剩回落文件卡片）。所以所有微信发送动作共用一把异步锁串行化。
_SEND_LOCK = asyncio.Lock()


async def _send_voice_bubble(contact: str, path: str) -> dict | None:
    """发语音气泡；返回 voice_send 的结果（含 verify），失败返回 None 由调用方回落文件。"""
    tag = time.strftime("%H%M%S")
    try:
        async with _SEND_LOCK:
            info = await asyncio.to_thread(_send_voice_bubble_sync, contact, path, tag)
    except Exception as exc:
        log.warning(f"[OB11] 语音气泡发送失败（回落文件投递）: {exc}")
        return None
    ver = info.get("verify") or {}
    if info.get("ok") and ver.get("ok"):
        log.info(
            f"[OB11] 语音气泡已发送至 {contact}: localId={ver.get('localId')} "
            f"{ver.get('voicelength_ms')}ms")
        return info
    log.warning(f"[OB11] 语音气泡未确认送达（回落文件投递）: {json.dumps(info, ensure_ascii=False)[:300]}")
    return None

# 分段回复：AstrBot 把一条回复按标点切成多段、整条链一次性发过来，我们逐段发到微信。
# 每段都是一次 UI 自动化（约 7–15 秒，期间占用鼠标键盘），所以段数要封顶。
# 短段（「哈？」「在呢」）是模型自己换行写出来的，保留原样，不合并。
SEGMENT_MAX_SENDS = 4   # 一次回复最多拆成几条微信消息


def _merge_text_segments(message: list) -> list:
    """只做一件事：文本段超过 SEGMENT_MAX_SENDS 时，把多出来的并进最后一段。"""
    text_idx = [
        i for i, seg in enumerate(message)
        if isinstance(seg, dict) and seg.get("type") == "text"
    ]
    if len(text_idx) <= SEGMENT_MAX_SENDS:
        return message

    pieces = [str(message[i].get("data", {}).get("text", "")) for i in text_idx]
    merged = pieces[:SEGMENT_MAX_SENDS - 1] + ["".join(pieces[SEGMENT_MAX_SENDS - 1:])]

    out, mi = [], 0
    for i, seg in enumerate(message):
        if i in text_idx:
            if mi < len(merged):
                data = dict(seg.get("data") or {})
                data["text"] = merged[mi]
                out.append({**seg, "data": data})
                mi += 1
            # 多余的段：内容已并进上一段，这里丢掉
        else:
            out.append(seg)
    log.info(f"[OB11] 分段合并: {len(pieces)} 段 -> {len(merged)} 段（上限 {SEGMENT_MAX_SENDS}）")
    return out


async def _send_ob_response(payload: dict) -> bool:
    """把一条 OneBot API 响应发回 AstrBot；WS 暂时断连时等一会重试。"""
    for retry in range(10):
        try:
            if state._ob_ws:
                await state._ob_ws.send(json.dumps(payload, ensure_ascii=False))
                return True
            if retry < 9:
                await asyncio.sleep(0.5)
        except Exception as e:
            log.warning(f"[OB11] 回响应失败 (重试 {retry}/10): {e}")
            if retry < 9:
                await asyncio.sleep(0.5)
    return False


# 这些 action 的响应要带「真实结果」才有意义（文件到底发出去没有、file_id 是什么），
# 所以必须等投递完成再回，不能像 send_msg 那样先回一个空 data。空 data 的后果已经踩过：
# 翻唱插件 upload_group_file 拿到 {}，以为群文件上传成功，其实微信里什么都没发，
# 于是「命中缓存 + 已上传群文件」两条都报成功、音频却永远收不到。
def _defer_response(action: str) -> bool:
    return action in ("upload_group_file", "upload_private_file",
                      "get_group_root_files", "get_group_file_url")


async def _deliver_upload(params: dict, is_group: bool) -> dict:
    """upload_group_file / upload_private_file —— 落到当前发送后端（wxui 文件发送）。

    微信没有「群文件」概念，这里统一按**文件消息**投递到会话，行为对插件透明。
    """
    target_id = params.get("group_id" if is_group else "user_id", 0)
    contact = state._ob_id_to_contact.get(target_id, str(target_id))
    file_val = str(params.get("file") or params.get("path") or "")
    name_val = str(params.get("name") or os.path.basename(file_val) or "")
    fpath = await asyncio.to_thread(_resolve_local_file, file_val, name_val)
    if not fpath:
        log.warning(f"[OB11] 上传请求的文件不存在: contact={contact} file={file_val[:120]}")
        return {"status": "failed", "retcode": 1200, "data": {},
                "wording": f"file not found: {file_val[:120]}"}
    try:
        size = os.path.getsize(fpath)
    except OSError:
        size = 0
    try:
        ok = await asyncio.to_thread(state.sender_instance.send_file, contact, fpath)
    except NotImplementedError:
        log.error(f"[OB11] 当前发送后端不支持文件发送: {fpath}")
        return {"status": "failed", "retcode": 1404, "data": {}, "wording": "file sending unsupported"}
    except Exception as e:  # 后端异常也不能让插件以为成功
        log.error(f"[OB11] 文件投递异常: {contact} {os.path.basename(fpath)}: {e}")
        return {"status": "failed", "retcode": 1201, "data": {}, "wording": str(e)[:200]}
    # send_file 返回 False = 已交给后台重发队列，最终会送达，所以仍报成功（否则插件会
    # 再发一遍 File 段，造成重复文件）。
    if ok:
        log.info(f"[OB11] 上传请求已投递为文件消息: {contact} {os.path.basename(fpath)} ({size} B)")
    else:
        log.warning("[OB11] 文件未即时验证送达（%s）: %s %s",
                    _queue_note(contact), contact, os.path.basename(fpath))
    return {"status": "ok", "retcode": 0,
            "data": {"file_id": os.path.basename(fpath), "file_name": name_val or os.path.basename(fpath),
                     "file_size": size}}


async def _handle_ob_api(data: dict):
    """处理 AstrBot 发来的 API 请求。"""
    action = data.get("action", "")
    params = data.get("params", {})
    echo = data.get("echo", "")
    log.info(f"[OB11] API: {action} echo={echo}")

    defer = _defer_response(action)
    resp_data = {"status": "ok", "retcode": 0, "data": {}}
    if echo:
        resp_data["echo"] = echo
    if not defer:
        # 消息类请求先回响应（必须在处理消息前回，否则 AstrBot 超时）
        if await _send_ob_response(resp_data):
            log.info(f"[OB11] 已回响应: {action}")
        else:
            log.warning(f"[OB11] 无法回响应（WS 未连接），消息仍尝试本地处理: {action}")

    if action in ("send_msg", "send_private_msg", "send_group_msg"):
        is_group = action == "send_group_msg"
        target_id = params.get("group_id" if is_group else "user_id", 0)
        message = params.get("message", [])
        if isinstance(message, list):
            message = _merge_text_segments(message)
        contact = state._ob_id_to_contact.get(target_id, str(target_id))

        # 逐段处理：文字和图片分别发送
        for seg in message:
            if not isinstance(seg, dict):
                continue
            seg_type = seg.get("type", "")
            seg_data = seg.get("data", {})

            if seg_type == "text":
                text = _scrub_internal_markers(seg_data.get("text", ""))
                if text:
                    async with _SEND_LOCK:
                        ok = await asyncio.to_thread(state.sender_instance.send_text, contact, text)
                    if ok:
                        log.info(f"[OB11] 文字已发送至 {contact}: {text[:50]}")
                    else:
                        log.warning(
                            "[OB11] ⚠ 文字未验证送达（%s）%s: %s", _queue_note(contact), contact, text[:50]
                        )

            elif seg_type == "image":
                file_val = seg_data.get("file", "")
                if not file_val:
                    continue

                img_path = None

                # AstrBot 通过 aiocqhttp 发图片时用 base64:// 格式
                if file_val.startswith("base64://"):
                    try:
                        # 解码 + 写文件在线程池执行，避免大图卡死事件循环
                        b64_data = file_val[9:]
                        img_path = await asyncio.to_thread(_decode_base64_image, b64_data)
                        if img_path:
                            log.info(f"[OB11] 图片已解码: {os.path.basename(img_path)}")
                    except Exception as e:
                        log.warning(f"[OB11] base64 图片解码失败: {e}")
                else:
                    # 文件名模式：先认绝对路径（插件常用），再到附件目录找
                    raw = file_val[7:] if file_val.startswith("file://") else file_val
                    if os.path.isabs(raw) and os.path.exists(raw):
                        img_path = raw
                    elif config.ASTRBOT_ATTACHMENTS:
                        candidates = [
                            os.path.join(config.ASTRBOT_ATTACHMENTS, file_val),
                            os.path.join(config.ASTRBOT_ATTACHMENTS, "wechat_images", file_val),
                        ]
                        for p in candidates:
                            if os.path.exists(p):
                                img_path = p
                                break
                        if not img_path:
                            log.warning(f"[OB11] 图片文件未找到: {file_val}")

                if img_path:
                    normalized = img_path
                    try:
                        # 使用线程池执行同步的 UIA 发送，避免阻塞事件循环
                        normalized = await asyncio.to_thread(_normalize_image_for_wechat, img_path)
                        async with _SEND_LOCK:
                            ok = await asyncio.to_thread(state.sender_instance.send_image, contact, normalized)
                        if ok:
                            log.info(f"[OB11] 图片已发送至 {contact}")
                        else:
                            log.warning("[OB11] ⚠ 图片未验证送达（%s）%s", _queue_note(contact), contact)
                    finally:
                        if normalized != img_path and "tmp" in os.path.basename(normalized or ""):
                            try:
                                os.unlink(normalized)
                            except Exception:
                                pass
                        # 临时文件用完删除
                        if img_path and "tmp" in img_path:
                            try:
                                os.unlink(img_path)
                            except Exception:
                                pass

            elif seg_type == "face":
                async with _SEND_LOCK:
                    await asyncio.to_thread(state.sender_instance.send_text, contact, "[表情]")
                log.info(f"[OB11] 表情已发送至 {contact}")

            elif seg_type in ("file", "record"):
                # 2026-10-20: AI 点歌的翻唱是整首歌（3~5 分钟 mp3）——微信语音消息上限 60s，
                # 当 record 发根本发不出去，所以 record 也按**文件**投递（appmsg 文件卡片）。
                file_val = seg_data.get("file", "") or seg_data.get("path", "")
                name_val = seg_data.get("name", "") or os.path.basename(str(file_val))
                fpath = await asyncio.to_thread(_resolve_local_file, file_val, name_val)
                if not fpath:
                    log.warning(f"[OB11] {seg_type} 段未找到本地文件: {file_val}")
                    continue
                # 微信语音格式（silk/amr）当文件发出去对方打不开；整首歌也不该走语音，
                # 所以这类只记一条日志，真正的音频由随后的 file 段（mp3）投递。
                if os.path.splitext(fpath)[1].lower() in (".silk", ".slk", ".amr"):
                    log.info(f"[OB11] 跳过语音格式文件（改由音频文件段投递）: {os.path.basename(fpath)}")
                    continue
                # 2026-10-22: record 段里的短音频（AstrBot TTS / 知更鸟音色）优先发成
                # 真语音气泡；失败或太长（整首歌）才回落成下面的文件卡片投递。
                if seg_type == "record" and await asyncio.to_thread(_voice_bubble_ok, fpath):
                    bubble = await _send_voice_bubble(contact, fpath)
                    if bubble:
                        continue
                    # 2026-10-30：气泡两次都没成（voice_send 失败 / 回读不到）时不再回落成
                    # 文件卡片 ——「语音又变成文件发了」用户按故障算，wav 卡片对方点开还得
                    # 找播放器。默认只记账（logs/voice-bubble-failures.jsonl），要旧的降级
                    # 行为就把 config.json 的 voice_fallback_to_file 设成 true。
                    if not config.VOICE_FALLBACK_TO_FILE:
                        _note_voice_failure(contact, fpath)
                        continue
                try:
                    fingerprint = await asyncio.to_thread(_file_fingerprint, fpath)
                except Exception:
                    fingerprint = ""
                if fingerprint:
                    now = time.time()
                    with _file_dedupe_lock:
                        for stale in [k for k, ts in _recent_file_sends.items() if now - ts > _FILE_DEDUPE_WINDOW]:
                            _recent_file_sends.pop(stale, None)
                        last_sent = _recent_file_sends.get(fingerprint)
                        if last_sent is not None and now - last_sent < _FILE_DEDUPE_WINDOW:
                            log.info(f"[OB11] 跳过重复文件（{seg_type} 段，同一内容刚发过）: {os.path.basename(fpath)}")
                            continue
                        _recent_file_sends[fingerprint] = now
                # 2026-11-17：插件已经给翻唱文件起了「《晴天》-孙燕姿.wav」这种名字，别再盖成「语音回复_时间」。
                if seg_type == "record":
                    # 语音回复在微信里显示成「tmpXXXX.wav」很难认，复制成带时间的中文名再发
                    _ext = os.path.splitext(fpath)[1].lower()
                    _stem_now = os.path.splitext(os.path.basename(fpath))[0]
                    _looks_generic = (
                        _stem_now.lower().startswith(("tmp", "cover-", "voice_", "record", "audio"))
                        or len(_stem_now) < 4
                    )
                    if _looks_generic and _ext in (".wav", ".mp3", ".m4a", ".ogg"):
                        try:
                            import shutil
                            import tempfile
                            # 2026-11-17：优先用插件给的显示名（歌名），拿不到才退回「语音回复_时间」。
                            _hint_stem, _hint_ext = '', ''
                            try:
                                import json as _json
                                import time as _time
                                _hint_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "cover_display_hint.json")
                                if os.path.exists(_hint_file):
                                    with open(_hint_file, "r", encoding="utf-8") as _hf:
                                        _hint = _json.load(_hf)
                                    if _time.time() - float(_hint.get("ts") or 0) < 180:
                                        _hint_stem = str(_hint.get("stem") or "")
                                        _hint_ext = str(_hint.get("ext") or "")
                            except Exception:
                                _hint_stem = ''
                            _display_stem = _hint_stem or f"语音回复_{time.strftime('%m%d-%H%M%S')}"
                            _display_ext = _hint_ext or _ext
                            _nice = os.path.join(
                                tempfile.gettempdir(),
                                f"{_display_stem}{_display_ext}")
                            shutil.copyfile(fpath, _nice)
                            fpath = _nice
                        except Exception as _e:
                            log.debug(f"[OB11] 语音段改名失败（不影响投递）: {_e}")
                try:
                    async with _SEND_LOCK:
                        ok = await asyncio.to_thread(state.sender_instance.send_file, contact, fpath)
                    if ok:
                        log.info(
                            f"[OB11] 文件已发送至 {contact}: {os.path.basename(fpath)}"
                            + ("（语音段按文件投递）" if seg_type == "record" else "")
                        )
                    else:
                        log.warning(
                            f"[OB11] ⚠ 文件未验证送达（已交重发队列，稍后自动补发）"
                            f"{contact}: {os.path.basename(fpath)}"
                        )
                except NotImplementedError:
                    log.error(f"[OB11] 当前发送后端不支持文件发送: {fpath}")
                finally:
                    # base64 解出来的临时文件用完删除；原路径（后端 output 目录）保留
                    if fpath and "tmp" in fpath and file_val.startswith("base64://"):
                        try:
                            os.unlink(fpath)
                        except Exception:
                            pass

            # 其他类型（video 等）忽略

    elif action in ("upload_group_file", "upload_private_file"):
        result = await _deliver_upload(params, is_group=(action == "upload_group_file"))
        resp_data.update(result)

    elif action == "get_group_root_files":
        # 微信侧没有可枚举的「群文件」，插件只在上传异常时才用它核验，返回空列表即可。
        resp_data["data"] = {"files": []}

    elif action == "get_group_file_url":
        resp_data["data"] = {"url": ""}

    else:
        log.debug(f"[OB11] 未处理 API: {action}")

    if defer:
        if await _send_ob_response(resp_data):
            log.info(f"[OB11] 已回响应（含投递结果）: {action} {resp_data.get('status')}")
        else:
            log.warning(f"[OB11] 无法回响应（WS 未连接）: {action}")



_INTERNAL_TAG_RE = re.compile(r"</?(?:pc_[a-z0-9_]+|tts|TTS)\b[^<>]*>", re.IGNORECASE)
_PCTTS_SENTINEL_RE = re.compile(r"\[\[PCTTS:[^\]]*\]\]", re.IGNORECASE)
_LITERAL_MARKER_RE = re.compile(
    r"(?:[A-Za-z]{1,4}\s*[下_][划_]?线?\s*(?:TTS|tts))|(?:_?(?:pc|PC)_tts)|(?:tc_tts)|</?pc_tts>|</?tts>",
    re.IGNORECASE,
)
_SPACE_RUN_RE = re.compile(r"[ \t]{2,}")
_LEAD_NOISE_RE = re.compile(r"^[ \t,，、。；;:：\-]+")


def _scrub_internal_markers(text: str) -> str:
    """把内部协议标记从可见正文里剥掉。

    - `<pc_tts>…</pc_tts>` / `<tts>` / 其它 `pc_*` 标签：只去标签，保留里面的话
    - `[[PCTTS:…]]` 哨兵、以及模型把标签拼成的字面词（"PC下划线TTS"）：整段去掉
    - 去完再收敛空白与行首标点，避免出现「，」开头的句子
    """
    source = str(text or "")
    if not source:
        return ""
    if not (
        _INTERNAL_TAG_RE.search(source)
        or _PCTTS_SENTINEL_RE.search(source)
        or _LITERAL_MARKER_RE.search(source)
    ):
        return source
    cleaned = _PCTTS_SENTINEL_RE.sub("", source)
    cleaned = _LITERAL_MARKER_RE.sub("", cleaned)
    cleaned = _INTERNAL_TAG_RE.sub("", cleaned)
    cleaned = _SPACE_RUN_RE.sub(" ", cleaned)
    cleaned = _LEAD_NOISE_RE.sub("", cleaned)
    cleaned = re.sub(r"\[\]|<>|【】", "", cleaned)
    cleaned = re.sub(r"(?:\r?\n){3,}", "\n\n", cleaned)
    log.info("[OB11] 已剥离内部标记: %r -> %r", source[:60], cleaned[:60])
    return cleaned.strip()


def _extract_text(message: list) -> str:
    """从 OneBot message 段中提取可发送的文本。"""
    text_parts = []
    for seg in message:
        if isinstance(seg, dict):
            t = seg.get("type", "")
            d = seg.get("data", {})
            if t == "text":
                text_parts.append(d.get("text", ""))
            elif t == "image":
                text_parts.append("[图片]")
            elif t == "face":
                text_parts.append("[表情]")
            elif t == "record":
                text_parts.append("[语音]")
            elif t == "video":
                text_parts.append("[视频]")
            elif t == "reply":
                if d.get("text"):
                    text_parts.append(f'"{d["text"]}"')
            elif t == "at":
                text_parts.append(f"@{d.get('qq', d.get('name', ''))}")
            else:
                # 其他未知类型也尝试提取文本
                text_parts.append(d.get("text", ""))
    return _scrub_internal_markers("".join(text_parts).strip())


# ============ OneBot 协议处理 ============


ONEBOT_INT32_MAX = 2147483647


def onebot_message_id(rawid: str) -> int:
    """把 WeFlow 的 rawid（19 位十进制串）压进 OneBot v11 的 int32 message_id。

    同一个 rawid 永远映射到同一个值，所以 AstrBot/插件能按 message_id 正确去重；
    不同 rawid 只有相差 2147483647 的整数倍时才会撞车（实际不可能）。
    **不能省略**：没有 message_id 时，AstrBot 的 aiocqhttp 会把 message_id 写成字符串
    "None"，插件的防抖就会用同一个 id 键把 60 秒内同一人的后续消息全部当成重复丢掉。
    """
    digits = "".join(ch for ch in str(rawid or "") if ch.isdigit())
    if digits:
        return int(digits) % ONEBOT_INT32_MAX
    return int(time.time() * 1000) % ONEBOT_INT32_MAX


def make_message_event(message_type: str, user_id: int, message: list,
                       group_id: int = 0, group_name: str = "",
                       nickname: str = "", message_id: int | None = None) -> dict:
    """构造 OneBot v11 消息事件"""
    event = {
        "time": int(time.time()),
        "self_id": state._self_id_int,
        "post_type": "message",
    }
    if message_id is not None:
        event["message_id"] = message_id
    if message_type == "group":
        event["message_type"] = "group"
        event["group_id"] = group_id
        event["user_id"] = user_id
        event["message"] = message
        event["raw_message"] = "".join(
            seg.get("data", {}).get("text", "") for seg in message
            if seg.get("type") == "text"
        )
        event["sender"] = {"user_id": user_id, "nickname": nickname or str(user_id)}
        event["group_name"] = group_name or str(group_id)
    else:
        event["message_type"] = "private"
        event["user_id"] = user_id
        event["message"] = message
        event["raw_message"] = "".join(
            seg.get("data", {}).get("text", "") for seg in message
            if seg.get("type") == "text"
        )
        event["sender"] = {"user_id": user_id, "nickname": nickname or str(user_id)}
    return event


# 离线补发：AstrBot 重启或被网络断开时，bridge 仍在收微信消息。以前这些事件
# 直接丢掉，人物记忆里就留下一个空洞（用户说了话，Bot 完全不知道）。
# 这里缓存一小段窗口内的事件，重连后按序补发。
_OFFLINE_QUEUE: list[tuple[float, dict]] = []
_OFFLINE_QUEUE_LOCK = threading.Lock()
_OFFLINE_QUEUE_MAX = 30          # 最多缓存 30 条
_OFFLINE_QUEUE_TTL = 600.0       # 超过 10 分钟不再补发（太旧的话补发反而突兀）


def queue_offline_event(event: dict) -> None:
    """AstrBot 不在线时缓存事件，等待重连补发。"""

    now = time.time()
    with _OFFLINE_QUEUE_LOCK:
        _OFFLINE_QUEUE[:] = [
            (ts, item) for ts, item in _OFFLINE_QUEUE if now - ts <= _OFFLINE_QUEUE_TTL
        ]
        _OFFLINE_QUEUE.append((now, event))
        if len(_OFFLINE_QUEUE) > _OFFLINE_QUEUE_MAX:
            dropped = len(_OFFLINE_QUEUE) - _OFFLINE_QUEUE_MAX
            del _OFFLINE_QUEUE[:dropped]
            log.warning(f"[OB11] 离线队列已满，丢弃最旧的 {dropped} 条事件")
        size = len(_OFFLINE_QUEUE)
    log.warning(f"⚠️ AstrBot 不在线，事件已缓存待补发（队列 {size} 条）")


async def _send_event(ws, event: dict) -> bool:
    try:
        await ws.send(json.dumps(event, ensure_ascii=False))
        return True
    except Exception as e:
        log.warning(f"[OB11] 推送事件失败: {e}")
        return False


def push_event(event: dict) -> bool:
    """通过 WebSocket 客户端连接向 AstrBot 推送事件（失败则入离线队列）。"""
    if not state._ob_ws or not state._ob_ws_loop:
        queue_offline_event(event)
        return False
    try:
        future = asyncio.run_coroutine_threadsafe(
            _send_event(state._ob_ws, event),
            state._ob_ws_loop,
        )
        if future.result(timeout=5):
            return True
        queue_offline_event(event)
        return False
    except Exception as e:
        log.warning(f"[OB11] 推送事件失败: {e}")
        queue_offline_event(event)
        return False


async def flush_offline_events(ws=None) -> int:
    """AstrBot 重连后补发离线期间缓存的事件。

    必须在 ``ob_client`` 自己的事件循环里 await，不能用 push_event 的
    run_coroutine_threadsafe 路径（同循环内阻塞等待会死锁）。
    """

    target = ws if ws is not None else state._ob_ws
    now = time.time()
    with _OFFLINE_QUEUE_LOCK:
        pending = list(_OFFLINE_QUEUE)
        _OFFLINE_QUEUE.clear()
    if not pending or target is None:
        if pending and target is None:
            for _ts, item in pending:
                queue_offline_event(item)
        return 0
    sent = 0
    expired = 0
    for index, (ts, item) in enumerate(pending):
        if now - ts > _OFFLINE_QUEUE_TTL:
            expired += 1
            continue
        if await _send_event(target, item):
            sent += 1
            continue
        # 发送失败说明连接又断了：这条和剩下的都放回队列，等下次重连
        for _ts, rest in pending[index:]:
            queue_offline_event(rest)
        break
    if expired:
        log.warning(f"[OB11] 离线队列有 {expired} 条超过 {int(_OFFLINE_QUEUE_TTL)}s，未补发")
    if sent:
        log.info(f"[OB11] ✅ 已补发离线期间缓存的 {sent} 条事件")
    return sent



def _normalize_image_for_wechat(path: str) -> str:
    """兼容旧调用点：真正的实现在 imgutil（两条发送路径共用）。"""
    from imgutil import normalize_image_for_wechat
    return normalize_image_for_wechat(path)

def _guess_image_suffix(data: bytes) -> str:
    """按魔数判断图片真实格式，用于给临时文件取正确后缀。

    历史上这里硬编码 ".png"，导致 GIF 动图被写成 xxx.png：
    AstrBot 侧是无损透传（media_utils 不重编码），但下游按后缀/格式分支时
    会把动图当静态图处理（见 docs/PLUGINS.zh-CN.md 的动图问题）。
    """
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:2] == b"BM":
        return ".bmp"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ".png"


def _decode_base64_image(b64_data: str) -> str | None:
    """在线程池中执行：解码 base64 图片并保存为临时文件（后缀按魔数嗅探）。"""
    import tempfile
    img_data = base64.b64decode(b64_data)
    suffix = _guess_image_suffix(img_data)
    tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    tmp.write(img_data)
    tmp.close()
    return tmp.name


def _guess_media_suffix(raw: bytes) -> str:
    """按文件头猜扩展名：AstrBot 的 record 段只给 base64，没有文件名。"""
    head = raw[:16]
    if head[:3] == b"ID3" or head[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
        return ".mp3"
    if head[:4] == b"fLaC":
        return ".flac"
    if head[:4] == b"RIFF" and raw[8:12] == b"WAVE":
        return ".wav"
    if head[:4] == b"OggS":
        return ".ogg"
    if head[:4] in (b"#!AM",) or head[:5] == b"#!AMR":
        return ".amr"
    if head[:2] == b"\x02#" or head[:4] == b"SILK":
        return ".silk"
    if head[:4] == b"\x89PNG":
        return ".png"
    if head[:2] == b"\xff\xd8":
        return ".jpg"
    return ".dat"


def _resolve_local_file(file_val: str, name: str = "") -> str | None:
    """把 OneBot 的 file 段（base64:// / file:// / 绝对路径 / 附件目录文件名）落成真实路径。

    AstrBot 的 aiocqhttp 在私聊里发 File 时给的是本地绝对路径或 file://；群文件/临时
    文件有时给 base64:// 或只有文件名。三种都接住，否则文件会被静默丢掉。
    """
    import tempfile

    val = str(file_val or "").strip()
    if not val:
        return None
    if val.startswith("base64://"):
        try:
            raw = base64.b64decode(val[9:])
        except Exception as e:
            log.warning(f"[OB11] 文件 base64 解码失败: {e}")
            return None
        suffix = os.path.splitext(name or "")[1] or _guess_media_suffix(raw)
        tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        tmp.write(raw)
        tmp.close()
        return tmp.name
    raw = val[7:] if val.startswith("file://") else val
    # 2026-11-17：AstrBot 发 File 时会把非 ASCII 文件名百分号编码（`%E3%80%8A晴天...`），
    # 不 unquote 就 os.path.isfile 失败，mp3 成品会被当成「本地文件不存在」静默丢掉。
    if "%" in raw:
        try:
            from urllib.parse import unquote
            raw = unquote(raw)
        except Exception:
            pass
    # CQ 里常见的写法是 `file:///C:/x/y.mp3`（三个斜杠）：去掉 scheme 后是 `/C:/...`，
    # 在 Windows 上直接判别失败。这里把「/盘符:/」还原成 `C:/`。
    if len(raw) >= 3 and raw[0] == "/" and raw[1].isalpha() and raw[2] == ":":
        raw = raw[1:]
    if os.path.isabs(raw) and os.path.isfile(raw):
        return raw
    if os.path.isfile(raw):
        return raw
    # 附件目录兜底：name 为空时 join 出来的就是目录本身，会被 isfile 过滤掉，
    # 不会再出现「把目录当文件去发」的怪异报错。
    if config.ASTRBOT_ATTACHMENTS and name:
        for cand in (
            os.path.join(config.ASTRBOT_ATTACHMENTS, raw),
            os.path.join(config.ASTRBOT_ATTACHMENTS, name),
        ):
            if os.path.isfile(cand):
                return cand
    return None
