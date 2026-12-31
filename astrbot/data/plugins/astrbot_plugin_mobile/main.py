import asyncio
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import stat
import tempfile
import time
import uuid
import zlib
from collections import deque
from contextlib import suppress
from pathlib import Path
from urllib.parse import quote, urlsplit

import aiosqlite
from aiohttp import ClientError, ClientSession, ClientTimeout, WSMsgType, web
from PIL import Image as PillowImage, UnidentifiedImageError

from astrbot.api import logger
from astrbot.api.event import MessageChain, filter
from astrbot.api.platform import (
    AstrBotMessage,
    AstrMessageEvent,
    MessageMember,
    MessageType,
    Platform,
    PlatformMetadata,
    register_platform_adapter,
)
from astrbot.api.star import Star
from astrbot.core.message.components import At, File, Image, Plain, Record, Reply, Video
from astrbot.core.platform.message_session import MessageSession
from astrbot.core.platform.platform import PlatformStatus
from astrbot.core.utils.astrbot_path import get_astrbot_plugin_data_path

NAME = "astrbot_plugin_mobile"
VERSION = "0.2.0"
DESCRIPTION = "手机 App 桥接（学习版）"
SESSION = "local-study-session"
DEFAULT_CONFIG = {
    "live_bus":True,
    "id": "mobile", "enable": False, "host": "127.0.0.1", "port": 8443,
    "public_url": "", "platform_name": "lark", "canonical_session_id": SESSION,
    "canonical_user_id": "", "user_nickname": "示例用户", "bot_self_id": "study_bot",
    "pair_code_ttl": 300, "token_ttl_days": 90, "max_upload_mb": 20,
    "history_days": 30, "media_days": 7, "allowed_origins": [],
    "push_bark_url": "", "push_ntfy_topic": "", "log_message_bodies": False,
    "enable_photo_gallery": False,
}
WEB_ROOT = Path(__file__).with_name("web")
MEDIA_TTL = 600
MAX_TEXT = 16000
MAX_ATTACHMENTS = 5
MAX_PIXELS = 32_000_000
PANEL_COMMANDS = {
    "world": ("astrbot_plugin_world", "world_status", "世界"),
    "wardrobe": ("astrbot_plugin_world", "wardrobe", "衣柜"),
    "desire": ("astrbot_plugin_desire", "desire_status", "欲望"),
    "emotion": ("astrbot_plugin_emotion_core", "emotion_cmd", "情绪"),
}
FILE_ID = re.compile(r"f_[a-f0-9]{32}")
CLIENT_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
IMAGE_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp", "GIF": "image/gif"}
SUFFIXES = {
    "image/jpeg": (".jpg", ".jpeg"), "image/png": (".png",),
    "image/webp": (".webp",), "image/gif": (".gif",),
    "audio/mpeg": (".mp3",), "audio/mp4": (".m4a", ".mp4"),
    "audio/wav": (".wav",), "audio/ogg": (".ogg", ".opus"),
    "video/mp4": (".mp4",), "video/webm": (".webm",),
    "application/octet-stream": (".bin",),
}
UPLOAD_TYPES = set(IMAGE_TYPES.values()) | {"audio/mpeg", "audio/mp4", "audio/wav"}
MIME_ALIASES = {"audio/x-wav": "audio/wav", "audio/wave": "audio/wav", "audio/x-m4a": "audio/mp4"}
# 私密图库：desire 插件把出图存在自己的目录里，手机面板只读不写。
PHOTO_ID = re.compile(r"[a-f0-9]{8,40}")
PHOTO_NAME = re.compile(r"[A-Za-z0-9_.-]{1,80}\.(?:png|jpe?g|webp|gif)")
PHOTO_SUFFIX = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                ".webp": "image/webp", ".gif": "image/gif"}
PHOTO_TTL = 12 * 3600
CSP = (
    "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; "
    "connect-src 'self' ws: wss:; script-src 'self'; style-src 'self'; "
    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS devices (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, token_hash TEXT NOT NULL UNIQUE,
    created_at REAL NOT NULL, last_seen_at REAL, revoked_at REAL
);
CREATE TABLE IF NOT EXISTS pair_codes (
    code_hash TEXT PRIMARY KEY, device_name TEXT, created_at REAL NOT NULL,
    expires_at REAL NOT NULL, used_at REAL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT, umo TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('user', 'assistant', 'system')),
    client_msg_id TEXT, turn_id TEXT, seq INTEGER NOT NULL DEFAULT 1,
    parts_json TEXT NOT NULL, created_at REAL NOT NULL, delivered_at REAL,
    attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT,
    proactive INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_messages_client
    ON messages(umo, direction, client_msg_id) WHERE client_msg_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_messages_umo_id ON messages(umo, id);
CREATE INDEX IF NOT EXISTS idx_messages_undelivered ON messages(umo, delivered_at, id);
CREATE TABLE IF NOT EXISTS media (
    id TEXT PRIMARY KEY, owner TEXT, mime TEXT NOT NULL, name TEXT NOT NULL,
    width INTEGER, height INTEGER, thumbnail INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_media_created ON media(created_at);
"""


def _float(value, default):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return number if math.isfinite(number) else default


def _int(value, default, low, high):
    return min(high, max(low, int(_float(value, default))))


def _bool(value, default):
    value = str(value).strip().lower()
    if value in ("true", "1", "yes", "on"):
        return True
    if value in ("false", "0", "no", "off"):
        return False
    return default


def _hash(secret):
    return hashlib.sha256(secret.encode()).hexdigest()


def _origin(value):
    if not isinstance(value, str):
        return ""
    try:
        url = urlsplit(value.rstrip("/"))
        if (url.scheme in ("http", "https") and url.hostname and not url.username
                and not url.password and not url.path and not url.query and not url.fragment):
            return f"{url.scheme}://{url.netloc.lower()}"
    except ValueError:
        pass
    return ""


class MobileStore:
    def __init__(self, root):
        self.root = root
        self.db = None
        self.lock = asyncio.Lock()
        self.signing_key = b""

    async def open(self):
        for path in (self.root, self.root / "media", self.root / "uploads"):
            path.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.chmod(0o700)
        path = self.root / "mobile.db"
        path.touch(mode=0o600, exist_ok=True)
        path.chmod(0o600)
        self.db = await aiosqlite.connect(path, isolation_level=None)
        self.db.row_factory = aiosqlite.Row
        await self.db.executescript("PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000;" + SCHEMA)
        await self.write("INSERT OR IGNORE INTO settings VALUES ('signing_key', ?)", (secrets.token_hex(32),))
        key = await self.one("SELECT value FROM settings WHERE key='signing_key'")
        self.signing_key = bytes.fromhex(key["value"])

    async def close(self):
        if self.db is not None:
            await self.db.close()
            self.db = None

    async def one(self, sql, args=()):
        async with self.lock:
            async with self.db.execute(sql, args) as cursor:
                return await cursor.fetchone()

    async def all(self, sql, args=()):
        async with self.lock:
            return await self.db.execute_fetchall(sql, args)

    async def write(self, sql, args=()):
        async with self.lock:
            async with self.db.execute(sql, args) as cursor:
                return cursor.lastrowid

    async def issue_code(self, ttl):
        # Key the six-digit digest so a copied pair-code table alone is insufficient.
        code = f"{secrets.randbelow(1_000_000):06d}"
        now = time.time()
        digest = hmac.digest(self.signing_key, code.encode(), "sha256").hex()
        await self.write("DELETE FROM pair_codes WHERE used_at IS NULL")
        await self.write("INSERT INTO pair_codes (code_hash, created_at, expires_at) VALUES (?, ?, ?)",
                         (digest, now, now + ttl))
        with tempfile.NamedTemporaryFile(mode="w", dir=self.root, prefix=".pair-", delete=False) as handle:
            handle.write(code + "\n")
        Path(handle.name).replace(self.root / "pair_code.txt")

    async def pair(self, code, name):
        now = time.time()
        digest = hmac.digest(self.signing_key, code.encode(), "sha256").hex()
        device_id, token = uuid.uuid4().hex, secrets.token_urlsafe(32)
        async with self.lock:
            await self.db.execute("BEGIN IMMEDIATE")
            try:
                async with self.db.execute(
                    "UPDATE pair_codes SET used_at=?, device_name=? WHERE code_hash=? "
                    "AND expires_at>? AND used_at IS NULL", (now, name, digest, now),
                ) as cursor:
                    if not cursor.rowcount:
                        await self.db.rollback()
                        return None
                await self.db.execute("UPDATE devices SET revoked_at=? WHERE revoked_at IS NULL", (now,))
                await self.db.execute("INSERT INTO devices (id,name,token_hash,created_at,last_seen_at) VALUES (?,?,?,?,?)",
                                      (device_id, name, _hash(token), now, now))
                await self.db.commit()
            except BaseException:
                await self.db.rollback()
                raise
        (self.root / "pair_code.txt").unlink(missing_ok=True)
        return {"device_id": device_id, "token": token}

    async def authenticate(self, token, ttl):
        if not isinstance(token, str) or not TOKEN.fullmatch(token):
            return None
        digest = _hash(token)
        device = await self.one("SELECT * FROM devices WHERE token_hash=? AND revoked_at IS NULL", (digest,))
        if device and device["created_at"] + ttl > time.time() and hmac.compare_digest(device["token_hash"], digest):
            return device
        return None

    async def add_message(self, umo, direction, turn_id, seq, parts, *, client_id=None, proactive=False):
        return await self.write(
            "INSERT INTO messages (umo,direction,client_msg_id,turn_id,seq,parts_json,created_at,proactive) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (umo, direction, client_id, turn_id, seq, json.dumps(parts, ensure_ascii=False), time.time(), proactive),
        )

    async def mark_delivered(self, umo, message_id):
        await self.write("UPDATE messages SET delivered_at=? WHERE umo=? AND id=? AND delivered_at IS NULL",
                         (time.time(), umo, message_id))

    async def clean(self, history_days, media_days):
        now = time.time()
        await self.write("DELETE FROM messages WHERE created_at < ?", (now - history_days * 86400,))
        await self.write("DELETE FROM pair_codes WHERE expires_at < ?", (now,))
        cutoff = now - media_days * 86400
        rows = await self.all("SELECT * FROM media WHERE created_at < ?", (cutoff,))
        for row in rows:
            media_path(self.root, row).unlink(missing_ok=True)
            media_path(self.root, row, True).unlink(missing_ok=True)
        await self.write("DELETE FROM media WHERE created_at < ?", (cutoff,))


class RateLimit:
    def __init__(self, limit):
        self.limit = limit
        self.hits = {}
        self.sweep_at = 0

    def allow(self, key):
        now = time.monotonic()
        cutoff = now - 60
        if now >= self.sweep_at:
            self.hits = {k: timestamps for k, timestamps in self.hits.items() if timestamps[-1] > cutoff}
            self.sweep_at = now + 60
        timestamps = self.hits.setdefault(key, deque())
        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()
        if len(timestamps) >= self.limit:
            return False
        timestamps.append(now)
        return True


def media_path(root, row, thumbnail=False):
    if not FILE_ID.fullmatch(row["id"]):
        raise ValueError("Invalid media ID")
    suffix = ".thumb.jpg" if thumbnail else SUFFIXES[row["mime"]][0]
    return root / ("uploads" if row["owner"] else "media") / (row["id"] + suffix)


def inspect_media(path, kind):
    with path.open("rb") as handle:
        header = handle.read(64)
    if kind == "image":
        with PillowImage.open(path, formats=list(IMAGE_TYPES)) as image:
            width, height = image.size
            if width * height > MAX_PIXELS:
                raise ValueError("Image dimensions too large")
            mime = IMAGE_TYPES[image.format]
            image.verify()
        return mime, width, height
    if kind == "audio":
        if header.startswith(b"RIFF") and header[8:12] == b"WAVE":
            return "audio/wav", None, None
        if header.startswith(b"ID3") or (len(header) > 2 and header[0] == 255 and header[1] & 224 == 224):
            return "audio/mpeg", None, None
        if header.startswith(b"OggS"):
            return "audio/ogg", None, None
    if kind in ("audio", "video") and header[4:8] == b"ftyp":
        return f"{kind}/mp4", None, None
    if kind == "video" and header.startswith(b"\x1a\x45\xdf\xa3"):
        return "video/webm", None, None
    if kind == "file" and header:
        return "application/octet-stream", None, None
    raise ValueError("Unsupported media format")


def save_media(source, target, row, limit):
    info = source.stat()
    if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
        raise ValueError("Attachment too large or invalid")
    with source.open("rb") as src, os.fdopen(
        os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
    ) as dest:
        data_left = limit
        while chunk := src.read(64 * 1024):
            data_left -= len(chunk)
            if data_left < 0:
                raise ValueError("Attachment too large")
            dest.write(chunk)
    if row["thumbnail"]:
        thumb = target.with_suffix(".thumb.jpg")
        with PillowImage.open(target) as image:
            image.thumbnail((480, 480))
            with os.fdopen(os.open(thumb, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as handle:
                image.convert("RGB").save(handle, format="JPEG", quality=84)


def json_error(code, status, message=None):
    return web.json_response({"code": code, "message": message or code}, status=status)


def signed_url(key, file_id, thumbnail=False):
    exp = int(time.time()) + MEDIA_TTL
    variant = int(thumbnail)
    signature = hmac.digest(key, f"{file_id}:{exp}:{variant}".encode(), "sha256").hex()
    return f"/api/media/{file_id}?exp={exp}&sig={signature}&thumb={variant}"


def photo_root() -> Path:
    return Path(get_astrbot_plugin_data_path()) / "astrbot_plugin_desire"


def photo_records(umo=None) -> list[dict]:
    """读 desire 的私密图库清单。只认文件真的在的那些，坏的整条丢掉。"""
    root = photo_root()
    try:
        data = json.loads((root / "private_photos.json").read_text("utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, dict):
        return []
    buckets = [data.get("_all")] if isinstance(data.get("_all"), list) else []
    buckets += [value for key, value in data.items() if key != "_all" and isinstance(value, list)]
    found: dict[str, dict] = {}
    for bucket in buckets:
        for item in bucket:
            if not isinstance(item, dict):
                continue
            meta=item.get("meta") if isinstance(item.get("meta"),dict) else {}
            if meta.get("kind")=="local-life" and meta.get("audience")!=hashlib.sha256(str(umo).encode()).hexdigest():continue
            photo_id = str(item.get("id") or "")
            name = str(item.get("file") or "")
            if not PHOTO_ID.fullmatch(photo_id) or not PHOTO_NAME.fullmatch(name):
                continue
            path = root / "private_photos" / name
            if not path.is_file() or path.is_symlink():
                continue
            found.setdefault(photo_id, {
                "id": photo_id, "file": name,
                "title": str(item.get("title") or "私密照")[:80],
                "created": float(item.get("created") or 0),
            })
    return sorted(found.values(), key=lambda row: row["created"], reverse=True)


def photo_signature(key, photo_id, exp):
    return hmac.digest(key, f"photo:{photo_id}:{exp}".encode(), "sha256").hex()


def photo_url(key, photo_id):
    exp = int(time.time()) + PHOTO_TTL
    return f"/api/photos/{photo_id}?exp={exp}&sig={photo_signature(key, photo_id, exp)}"


class MobileMessageEvent(AstrMessageEvent):
    def __init__(self, message, adapter):
        super().__init__(message.message_str, message, adapter.meta(), message.session_id)
        self.adapter = adapter
        self.turn_id = message.message_id
        self._seq = 0

    def next_seq(self):
        self._seq += 1
        return self._seq

    async def send(self, message):
        await super().send(message)
        await self.adapter.deliver(message, self.turn_id, self.next_seq())

    async def send_streaming(self, generator, use_fallback=False):
        await super().send_streaming(generator, use_fallback)
        await self.adapter.deliver_stream(generator, self)

    async def send_typing(self):
        await self.adapter.server.broadcast({"type": "typing", "on": True, "turn_id": self.turn_id})

    async def stop_typing(self):
        await self.adapter.server.broadcast({"type": "typing", "on": False, "turn_id": self.turn_id})


@register_platform_adapter(
    adapter_name="mobile", desc=DESCRIPTION, adapter_display_name="手机 App",
    support_streaming_message=True, default_config_tmpl=dict(DEFAULT_CONFIG),
)
class MobilePlatform(Platform):
    def __init__(self, platform_config, platform_settings, event_queue):
        super().__init__({**DEFAULT_CONFIG, **platform_config}, event_queue)
        self._meta = PlatformMetadata(
            name=str(self.config.get("platform_name") or "lark"), description=DESCRIPTION,
            id=str(self.config.get("id") or "mobile"), adapter_display_name="手机 App",
            support_streaming_message=True, support_proactive_message=True,
        )
        self.session_id = str(self.config.get("canonical_session_id") or SESSION)
        self.user_id = str(platform_config.get("canonical_user_id") or self.session_id)
        self.umo = str(MessageSession(self._meta.id, MessageType.FRIEND_MESSAGE, self.session_id))
        self.port = _int(self.config["port"], 8443, 1024, 65535)
        self.pair_ttl = _int(self.config["pair_code_ttl"], 300, 1, 600)
        self.token_ttl = 86400 * _int(self.config["token_ttl_days"], 90, 1, 365)
        self.upload_limit = 1024 * 1024 * _int(self.config["max_upload_mb"], 20, 1, 100)
        self.history_days = _int(self.config["history_days"], 30, 1, 365)
        self.media_days = _int(self.config["media_days"], 7, 1, 365)
        self.public_url = _origin(self.config["public_url"])
        self.log_message_bodies = _bool(self.config["log_message_bodies"], False)
        self.read_panel = None
        self.read_live = None
        self.store = MobileStore(Path(get_astrbot_plugin_data_path()) / NAME)
        self.server = MobileServer(self)
        self._stop = asyncio.Event()
        self._pair_lock = asyncio.Lock()
        self._message_lock = asyncio.Lock()

    def meta(self):
        return self._meta

    def create_event(self, message):
        return MobileMessageEvent(message, self)

    def build_message(self, message_id, text, components, payload=None):
        message = AstrBotMessage()
        message.type = MessageType.FRIEND_MESSAGE
        message.self_id = str(self.config.get("bot_self_id") or "study_bot")
        message.session_id = self.session_id
        message.message_id = message_id
        message.sender = MessageMember(self.user_id, str(self.config.get("user_nickname") or "示例用户"))
        message.message = components
        message.message_str = text
        message.raw_message = payload
        message.timestamp = int(time.time())
        return message

    async def run(self):
        try:
            await self.store.open()
            await self.store.clean(self.history_days, self.media_days)
            if not await self.store.one("SELECT id FROM devices WHERE revoked_at IS NULL AND created_at > ?",
                                        (time.time() - self.token_ttl,)):
                await self.new_pair_code()
            await self.server.start()
            self.status = PlatformStatus.RUNNING
            logger.info(f"Mobile bridge listening on 127.0.0.1:{self.port} ({self.meta().id})")
            while not self._stop.is_set():
                try:
                    await asyncio.wait_for(self._stop.wait(), 3600)
                except TimeoutError:
                    await self.store.clean(self.history_days, self.media_days)
        finally:
            try:
                await self.server.stop()
            finally:
                await self.store.close()
            self.status = PlatformStatus.STOPPED

    async def terminate(self):
        self._stop.set()

    async def new_pair_code(self):
        async with self._pair_lock:
            await self.store.issue_code(self.pair_ttl)
        logger.info("Mobile bridge: a new pairing code is available in pair_code.txt")

    async def receive(self, device_id, payload):
        client_id, text = payload.get("client_msg_id"), payload.get("text", "")
        attachments = payload.get("attachments", [])
        if (not isinstance(client_id, str) or not CLIENT_ID.fullmatch(client_id)
                or not isinstance(text, str) or len(text) > MAX_TEXT
                or not isinstance(attachments, list) or len(attachments) > MAX_ATTACHMENTS):
            return {"type": "error", "code": "bad_message"}
        try:
            text.encode("utf-8")
        except UnicodeEncodeError:
            return {"type": "error", "code": "bad_message"}
        async with self._message_lock:
            old = await self.store.one("SELECT * FROM messages WHERE umo=? AND direction='user' AND client_msg_id=?",
                                       (self.umo, client_id))
            if old:
                return self.server.message_frame(old, "message_ack")
            text = text.strip()
            if not text and not attachments:
                return {"type": "error", "code": "empty_message"}
            if not self.server.message_limit.allow(device_id):
                return {"type": "error", "code": "rate_limited", "message": "慢一点"}
            parts = [{"type": "text", "text": text}] if text else []
            components = [Plain(text)] if text else []
            for attachment in attachments:
                file_id = attachment.get("file_id") if isinstance(attachment, dict) else None
                if not isinstance(file_id, str) or not FILE_ID.fullmatch(file_id):
                    return {"type": "error", "code": "bad_attachment"}
                row = await self.store.one("SELECT * FROM media WHERE id=? AND owner=?", (file_id, device_id))
                if row is None or not media_path(self.store.root, row).is_file():
                    return {"type": "error", "code": "bad_attachment"}
                kind = row["mime"].split("/", 1)[0]
                if attachment.get("type") != kind or kind not in ("image", "audio"):
                    return {"type": "error", "code": "bad_attachment"}
                factory = Image if kind == "image" else Record
                components.append(factory.fromFileSystem(str(media_path(self.store.root, row))))
                parts.append(self.server.media_part(row, kind))
            outline = text or ("[图片]" if any(isinstance(c, Image) for c in components) else "[语音]")
            message = self.build_message(client_id, outline, components, payload)
            event = self.create_event(message)
            message_id = await self.store.add_message(self.umo, "user", client_id, 1, parts, client_id=client_id)
            try:
                self.commit_event(event)
            except asyncio.QueueFull:
                await self.store.write("DELETE FROM messages WHERE id=?", (message_id,))
                return {"type": "error", "code": "busy", "message": "机器人暂时繁忙"}
            if self.log_message_bodies:
                logger.debug(f"Mobile bridge message {message_id}: {text!r}")
            row = await self.store.one("SELECT * FROM messages WHERE id=?", (message_id,))
            return self.server.message_frame(row, "message_ack")

    async def chain_parts(self, chain):
        parts = []
        for component in chain.chain:
            if isinstance(component, Plain):
                if component.text:
                    parts.append({"type": "text", "text": component.text})
            elif isinstance(component, At):
                parts.append({"type": "text", "text": f"@{component.name or component.qq}"})
            elif isinstance(component, Reply):
                parts.append({"type": "quote", "message_id": str(component.id),
                              "text": component.message_str or component.text or ""})
            elif isinstance(component, (Image, Record, Video, File)):
                kind = {Image: "image", Record: "audio", Video: "video", File: "file"}
                kind = next(k for cls, k in kind.items() if isinstance(component, cls))
                try:
                    async with asyncio.timeout(20):
                        source = await (component.get_file() if isinstance(component, File) else component.convert_to_file_path())
                    name = component.name if isinstance(component, File) else None
                    row = await self.server.add_media(Path(source), kind, name=name)
                    parts.append(self.server.media_part(row, kind))
                except (OSError, ValueError, TimeoutError, ClientError, PillowImage.DecompressionBombError) as exc:
                    logger.warning(f"Mobile bridge: could not attach {kind} ({type(exc).__name__})")
                    parts.append({"type": "text", "text": "附件无法显示，可能超过大小限制或格式不受支持。"})
            else:
                logger.debug(f"Mobile bridge: ignored {type(component).__name__}")
        return parts

    async def deliver(self, chain, turn_id, seq, proactive=False):
        parts = await self.chain_parts(chain)
        if parts:
            await self.post_parts(parts, turn_id, seq, "assistant_message", proactive=proactive)

    async def post_parts(self, parts, turn_id, seq, frame_type, *, proactive=False):
        message_id = await self.store.add_message(self.umo, "assistant", turn_id, seq, parts, proactive=proactive)
        row = await self.store.one("SELECT * FROM messages WHERE id=?", (message_id,))
        sent = await self.server.broadcast(self.server.message_frame(row, frame_type))
        if sent:
            await self.store.mark_delivered(self.umo, message_id)
        elif proactive:
            await self.maybe_push(parts)

    async def deliver_stream(self, generator, event):
        seq = event.next_seq()
        turn_id = event.turn_id
        await self.server.broadcast({"type": "assistant_start", "turn_id": turn_id, "seq": seq})
        parts = []
        try:
            async for chain in generator:
                if not isinstance(chain, MessageChain):
                    continue
                if chain.type == "break":
                    if parts:
                        await self.post_parts(parts, turn_id, seq, "assistant_done")
                    else:
                        await self.server.broadcast({"type": "assistant_done", "turn_id": turn_id, "seq": seq, "parts": []})
                    seq = event.next_seq()
                    await self.server.broadcast({"type": "assistant_break", "turn_id": turn_id, "seq": seq})
                    parts = []
                    continue
                # AstrBot 4.29.4 yields deltas. The phone receives snapshots.
                for part in await self.chain_parts(chain):
                    if part["type"] == "text" and parts and parts[-1]["type"] == "text":
                        parts[-1]["text"] += part["text"]
                    else:
                        parts.append(part)
                await self.server.broadcast({"type": "assistant_delta", "turn_id": turn_id, "seq": seq,
                                             "parts": self.server.sign_parts(parts), "replace": True})
            if parts:
                await self.post_parts(parts, turn_id, seq, "assistant_done")
            else:
                await self.server.broadcast({"type": "assistant_done", "turn_id": turn_id, "seq": seq, "parts": []})
        except Exception as exc:
            logger.warning(f"Mobile bridge: streaming interrupted ({type(exc).__name__})")
            await self.server.broadcast({"type": "assistant_error", "turn_id": turn_id, "seq": seq,
                                         "message": "这条消息没发完，请重试。"})

    async def send_by_session(self, session, message_chain):
        if str(session) != self.umo:
            raise ValueError("Mobile bridge only serves its configured private session")
        await super().send_by_session(session, message_chain)
        await self.deliver(message_chain, uuid.uuid4().hex, 1, proactive=True)

    async def maybe_push(self, parts):
        bark = self.config.get("push_bark_url")
        ntfy = self.config.get("push_ntfy_topic")
        body = "你收到了一条消息"  # OS and push providers never receive the private contents.
        for url, is_bark in ((bark, True), (ntfy, False)):
            if not isinstance(url, str) or not url.startswith("https://"):
                continue
            try:
                async with ClientSession(timeout=ClientTimeout(total=5)) as client:
                    if is_bark:
                        request = client.post(url, json={"title": "移动助手", "body": body}, allow_redirects=False)
                    else:
                        request = client.post(url, data=body.encode(), allow_redirects=False)
                    async with request as response:
                        if response.status >= 300:
                            logger.warning(f"Mobile bridge: push returned HTTP {response.status}")
            except (ClientError, TimeoutError, ValueError) as exc:
                logger.warning(f"Mobile bridge: push failed ({type(exc).__name__})")


class MobileServer:
    def __init__(self, platform):
        self.platform = platform
        self.store = platform.store
        self.touch_limit=RateLimit(6)
        self.pair_limit = RateLimit(5)
        self.message_limit = RateLimit(30)
        self.upload_limit = RateLimit(5)
        self.panel_limit = RateLimit(30)
        self.connections = {}
        self._live_task = None
        self._live_cache = None
        self._live_lock = asyncio.Lock()
        self._live_subscribers = {}
        self._sent_rev = None
        self.runner = None
        origins = platform.config.get("allowed_origins")
        self.origins = {_origin(v) for v in origins} - {""} if isinstance(origins, list) else set()
        if platform.public_url:
            self.origins.add(platform.public_url)

    def app(self):
        app = web.Application(client_max_size=self.platform.upload_limit + 64 * 1024, middlewares=[self.check_origin])
        app.on_response_prepare.append(self.set_headers)
        app.add_routes([
            web.get("/api/live", self.live), web.get("/api/health", self.health), web.post("/api/pair", self.pair),
            web.get("/api/day",self.day), web.get("/api/agenda",self.agenda,allow_head=False),
            web.post("/api/touch",self.touch), web.post("/api/push/subscribe",self.push_status),
            web.get("/api/history", self.history), web.post("/api/upload", self.upload),
            web.get("/api/panels/{name}", self.panel),
            web.get("/api/photos", self.photos), web.get("/api/photos/{photo_id}", self.photo),
            web.get("/api/media/{file_id}", self.media), web.get("/api/devices", self.devices),
            web.delete("/api/devices/{device_id}", self.revoke), web.get("/ws", self.websocket),
            web.get("/{asset:room[.]js|room[.]css}", self.static),
            web.get("/", self.static), web.get("/{asset:app\\.js|history\\.js|extras\\.js|live\\.js|live\\.css|panels\\.js|style\\.css|sw\\.js|manifest\\.webmanifest}", self.static),
            web.get("/stickers/{sticker:grumpy|sleepy|hug|hungry|shy|proud|smirk|sad}.svg",self.static),
            web.get("/icons/{icon:icon-192\\.png|icon-512\\.png|maskable-512\\.png}", self.static),
            web.get("/art/{art:avatar\\.png|fish-avatar\\.png|controls\\.png|world-cover\\.png|world-cover\\.webp}", self.static),
        ])
        return app

    async def start(self):
        self.runner = web.AppRunner(self.app(), access_log=None, shutdown_timeout=5)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", self.platform.port).start()

    async def stop(self):
        if self._live_task:
            self._live_task.cancel()
            with suppress(asyncio.CancelledError): await self._live_task
            self._live_task = None
        for device_id in tuple(self.connections):
            await self.disconnect(device_id, 1001)
        if self.runner is not None:
            await self.runner.cleanup()
            self.runner = None

    @web.middleware
    async def check_origin(self, request, handler):
        origin = request.headers.get("Origin")
        if origin is not None:
            same_origin = {f"{scheme}://{request.host.lower()}" for scheme in ("http", "https")}
            if origin not in same_origin and origin not in self.origins:
                return json_error("bad_origin", 403)
        return await handler(request)

    async def set_headers(self, request, response):
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"

    async def static(self, request):
        path = WEB_ROOT / request.match_info.get("asset", "index.html")
        if icon := request.match_info.get("icon"):
            path = WEB_ROOT / "icons" / icon
        if sticker := request.match_info.get("sticker"):
            path=WEB_ROOT/"stickers"/(sticker+".svg")
        if artwork := request.match_info.get("art"):
            path = WEB_ROOT / "art" / artwork
        mime = {".webmanifest": "application/manifest+json", ".webp": "image/webp"}.get(path.suffix)
        headers = {"Content-Type": mime} if mime else None
        return web.FileResponse(path, headers=headers)

    def _live_enabled(self):
        return _bool(self.platform.config.get("live_bus", True), True)

    async def snapshot(self):
        now=time.monotonic()
        async with self._live_lock:
            if self._live_cache and now-self._live_cache[0]<.2: return self._live_cache[1]
            reader=getattr(self.platform,"read_live",None)
            parts=await reader(self.platform) if reader else {k:None for k in ("world","desire","purge")}
            def clean(v):
                if isinstance(v,dict): return {k:clean(x) for k,x in v.items() if k.lower() not in ("session","umo","token","api_key","apikey","authorization","secret","subscription","endpoint","password","recent","thoughts")}
                if isinstance(v,list): return [clean(x) for x in v[:5]]
                if isinstance(v,str):
                    if self.platform.umo in v or re.search(r"om_[\w-]+|(?:token|session|Bearer)\b|[A-Za-z0-9_-]{24,}",v,re.I): return ""
                    return v[:40]
                if isinstance(v,(int,float)) and not math.isfinite(v): return None
                return v if isinstance(v,(bool,int,float,type(None))) else None
            # The mobile envelope never contains transcripts, free-form reasons or thoughts.
            raw=parts.get("emotion_core") or {}
            if raw:
                parts["emotion_core"]={k:raw[k] for k,choices in (("mood",("calm","soft","shy","proud","tease","sulk","needy")),
                    ("mode",("calm","wronged","afraid","shut"))) if raw.get(k) in choices}
            parts=clean(parts); w=parts.get("world") or {};d=parts.get("desire") or {};p=parts.get("purge") or {}
            phase=p.get("phase") if p.get("phase") not in ("idle",None) else w.get("phase","idle")
            if w.get("phase")=="away":phase="away"
            if phase not in ("idle","activity"):
                w["activity"]={}
                if p.get("phase") not in ("idle",None) and phase!="away":w["phase"]="aftercare" if phase=="aftercare" else "intimate"
            if parts.get("emotion_core") and d:d["mood"]=parts["emotion_core"].get("mood",d.get("mood"))
            ar=d.get("arousal"); ar=ar if isinstance(ar,(int,float)) else None
            parts["derived"]={"phase":phase,"heartbeat":round(62+ar*.6) if ar is not None else None,
                "heat":round(ar/100,2) if ar is not None else None,"wetness":round(min(1,ar*.008+(.15 if d.get("in_scene") else 0)),2) if ar is not None else None}
            enc=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
            # Reserve room for timestamp, revision and the WS envelope.
            for section,key in (("world","place_tags"),("purge","guard_notes"),("world","place_note"),("world","outfit"),("purge","directives"),("world","wearing")):
                if len(enc(parts))<1880:break
                if parts.get(section): parts[section].pop(key,None)
            rev=zlib.crc32(enc(parts)); out={"t":int(time.time()),"rev":rev,**parts}
            # Exact wire envelope; keep required sections even for maximum-sized strings.
            while len(enc({"type":"live","rev":rev,"data":out}))>2048:
                candidates=[(len(enc(v)),section,k) for section in ("world","purge","desire")
                    for k,v in (parts.get(section) or {}).items() if k not in ("phase","autonomy","arousal","mood")]
                if not candidates: break
                _,section,k=max(candidates);parts[section].pop(k)
                rev=zlib.crc32(enc(parts));out={"t":int(time.time()),"rev":rev,**parts}
            self._live_cache=(time.monotonic(),out);return out

    async def day(self,request):
        await self.require_device(request)
        if not self._live_enabled():raise web.HTTPNotFound()
        cb=getattr(self.platform,"read_day",None)
        return web.json_response({"items":cb(self.platform) if cb else []})

    async def agenda(self, request):
        device = await self.require_device(request)
        if request.query:
            raise web.HTTPBadRequest()
        if not self._live_enabled():
            raise web.HTTPNotFound()
        if not self.panel_limit.allow(device["id"]):
            return json_error("rate_limited", 429, "读取太频繁，请稍后再试。")
        reader = getattr(self.platform, "read_agenda", None)
        try:
            items = reader(self.platform) if callable(reader) else None
            if items is not None and (type(items) is not list or len(items) > 3):
                raise ValueError("invalid agenda projection")
        except Exception:
            return json_error("agenda_error", 503, "约定暂时无法读取。")
        if items is None:
            raise web.HTTPNotFound()
        return web.json_response({"items": items})

    async def touch(self,request):
        device=await self.require_device(request)
        if not self._live_enabled():raise web.HTTPNotFound()
        if not self.touch_limit.allow(device["id"]):raise web.HTTPTooManyRequests()
        # No client-chosen UMO, event name, amounts or text. No messages are sent.
        cb=getattr(self.platform,"touch_actor",None)
        return web.json_response({"applied":bool(cb and cb(self.platform))})

    async def push_status(self,request):
        await self.require_device(request)
        return json_error("web_push_not_configured",503,"未配置 VAPID，未保存订阅。")

    async def live(self,request):
        await self.require_device(request)
        if not self._live_enabled(): raise web.HTTPNotFound()
        return web.json_response(await self.snapshot(),dumps=lambda x:json.dumps(x,ensure_ascii=False,separators=(",",":")))

    async def _live_loop(self):
        while self._live_subscribers and self._live_enabled():
            try:
                snap=await self.snapshot()
                await self.broadcast({"type":"live","rev":snap["rev"],"data":snap})
            except Exception as exc:
                logger.warning("Mobile live frame skipped: %s",type(exc).__name__)
            await asyncio.sleep(.5)

    async def health(self, request):
        return web.json_response({"ok": True, "version": VERSION, "ws": 1})

    async def pair(self, request):
        if not self.pair_limit.allow(request.remote):
            return json_error("rate_limited", 429, "尝试次数过多，请稍后再试。")
        try:
            async with asyncio.timeout(5):
                body = json.loads(await request.content.readexactly(request.content_length)) if (
                    request.content_length is not None and 0 < request.content_length <= 1024
                ) else None
        except (ValueError, RecursionError, asyncio.IncompleteReadError, TimeoutError):
            body = None
        code = body.get("code") if isinstance(body, dict) else None
        if not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code):
            return json_error("invalid_code", 400, "请输入六位配对码。")
        name = body.get("device_name")
        name = name.encode("utf-8", errors="replace").decode().strip()[:80] if isinstance(name, str) else "手机"
        async with self.platform._pair_lock:
            result = await self.store.pair(code, name or "手机")
            if result:
                for device_id in tuple(self.connections):
                    if device_id != result["device_id"]:
                        await self.disconnect(device_id, 4001)
        if result is None:
            return json_error("invalid_code", 401, "配对码错误或已过期。")
        return web.json_response(result)

    async def require_device(self, request):
        scheme, _, token = request.headers.get("Authorization", "").partition(" ")
        if scheme.lower() == "bearer":
            device = await self.store.authenticate(token, self.platform.token_ttl)
            if device is not None:
                return device
        raise web.HTTPUnauthorized(headers={"WWW-Authenticate": "Bearer"})

    async def devices(self, request):
        await self.require_device(request)
        rows = await self.store.all("SELECT id,name,created_at,last_seen_at,revoked_at FROM devices ORDER BY created_at DESC")
        return web.json_response({"devices": [dict(row) for row in rows]})

    async def revoke(self, request):
        async with self.platform._pair_lock:
            await self.require_device(request)
            device_id = request.match_info["device_id"]
            await self.store.write("UPDATE devices SET revoked_at=? WHERE id=? AND revoked_at IS NULL", (time.time(), device_id))
            await self.disconnect(device_id, 4001)
        return web.Response(status=204)

    async def history(self, request):
        await self.require_device(request)
        before = _int(request.query.get("before"), 0, 0, 2**63 - 1)
        limit = _int(request.query.get("limit"), 50, 1, 200)
        where = "umo=? AND id<?" if before else "umo=?"
        params = (self.platform.umo, before) if before else (self.platform.umo,)
        rows = await self.store.all(f"SELECT * FROM messages WHERE {where} ORDER BY id DESC LIMIT ?", (*params, limit + 1))
        return web.json_response({"messages": [self.message_frame(row) for row in rows[:limit]], "more": len(rows) > limit})

    async def panel(self, request):
        device = await self.require_device(request)
        name = request.match_info["name"]
        if name not in PANEL_COMMANDS:
            raise web.HTTPNotFound()
        if not self.panel_limit.allow(device["id"]):
            return json_error("rate_limited", 429, "刷新太频繁，请稍后再试。")
        try:
            reader = self.platform.read_panel
            async with asyncio.timeout(5):
                text = await reader(self.platform, name) if reader else ""
        except Exception as exc:
            logger.warning(f"Mobile bridge: panel {name} unavailable ({type(exc).__name__})")
            return json_error("panel_error", 503, "读取失败，请稍后刷新。")
        if not text:
            return json_error("panel_unavailable", 404, "当前会话中此面板不可用。")
        return web.json_response({"text": text, "updated_at": time.time()})

    async def photos(self, request):
        if not _bool(self.platform.config.get("enable_photo_gallery"), False):
            raise web.HTTPNotFound()
        device = await self.require_device(request)
        if not self.panel_limit.allow(device["id"]):
            return json_error("rate_limited", 429, "刷新太频繁，请稍后再试。")
        key = self.store.signing_key
        items = [{"id": row["id"], "title": row["title"], "created": row["created"],
                  "url": photo_url(key, row["id"])} for row in photo_records(self.platform.umo)]
        return web.json_response({"items": items, "updated_at": time.time()})

    async def photo(self, request):
        """签名 URL 直接给 <img> 用：这里只认签名，不再要 device token。"""
        if not _bool(self.platform.config.get("enable_photo_gallery"), False):
            raise web.HTTPNotFound()
        photo_id = request.match_info["photo_id"]
        if not PHOTO_ID.fullmatch(photo_id):
            raise web.HTTPNotFound()
        exp = request.query.get("exp", "")
        signature = request.query.get("sig", "")
        if not re.fullmatch(r"[0-9]{1,12}", exp) or not re.fullmatch(r"[a-f0-9]{64}", signature):
            raise web.HTTPForbidden()
        if not time.time() < int(exp) <= time.time() + PHOTO_TTL + 300:
            raise web.HTTPForbidden()
        expected = photo_signature(self.store.signing_key, photo_id, exp)
        if not hmac.compare_digest(signature, expected):
            raise web.HTTPForbidden()
        row = next((item for item in photo_records(self.platform.umo) if item["id"] == photo_id), None)
        if row is None:
            raise web.HTTPNotFound()
        path = photo_root() / "private_photos" / row["file"]
        if not path.is_file() or path.is_symlink():
            raise web.HTTPNotFound()
        return web.FileResponse(path, headers={
            "Content-Type": PHOTO_SUFFIX.get(path.suffix.lower(), "application/octet-stream"),
            "Cache-Control": "private, max-age=3600",
        })

    def sign_parts(self, parts):
        result = []
        for part in parts:
            if "file_id" in part:
                part = {**part, "url": signed_url(self.store.signing_key, part["file_id"])}
                if part.pop("thumbnail", False):
                    part["thumbnail_url"] = signed_url(self.store.signing_key, part["file_id"], True)
            result.append(part)
        return result

    def message_frame(self, row, frame_type=None):
        frame = {key: row[key] for key in ("id", "direction", "client_msg_id", "turn_id", "seq", "created_at")}
        frame.update(parts=self.sign_parts(json.loads(row["parts_json"])), proactive=bool(row["proactive"]))
        if row["direction"]=="assistant" and any(p.get("type")=="text" and re.match(r"^(?:【便签】|[（(]便签[）)]|她留(?:下|了)(?:一)?张(?:便签|纸条)[：:])",str(p.get("text",""))[:40]) for p in frame["parts"]):
            frame["kind"]="note"
        if frame_type:
            frame["type"] = frame_type
        return frame

    def media_part(self, row, kind):
        part = {"type": kind, "file_id": row["id"]}
        if kind == "image":
            part.update(width=row["width"], height=row["height"], thumbnail=bool(row["thumbnail"]))
        if kind == "file":
            part["name"] = row["name"]
        return part

    async def add_media(self, source, kind, *, owner=None, name=None, declared=None):
        if not source.is_file() or source.stat().st_size > self.platform.upload_limit:
            raise ValueError("Attachment too large or invalid")
        mime, width, height = await asyncio.to_thread(inspect_media, source, kind)
        if declared is not None and (mime != declared or Path(name).suffix.lower() not in SUFFIXES[mime]):
            raise ValueError("Attachment type does not match extension")
        row = {"id": "f_" + uuid.uuid4().hex, "owner": owner, "mime": mime,
               "name": (name or source.name).replace("\\", "/").split("/")[-1][:160],
               "width": width, "height": height,
               "thumbnail": int(kind == "image" and max(width, height) > 480), "created_at": time.time()}
        target = media_path(self.store.root, row)
        try:
            await asyncio.to_thread(save_media, source, target, row, self.platform.upload_limit)
            await self.store.write(
                "INSERT INTO media (id,owner,mime,name,width,height,thumbnail,created_at) "
                "VALUES (:id,:owner,:mime,:name,:width,:height,:thumbnail,:created_at)", row,
            )
        except Exception:
            target.unlink(missing_ok=True)
            media_path(self.store.root, row, True).unlink(missing_ok=True)
            raise
        return row

    async def upload(self, request):
        device = await self.require_device(request)
        if not self.upload_limit.allow(device["id"]):
            return json_error("rate_limited", 429, "上传太频繁，请稍后再试。")
        if request.content_length is not None and request.content_length > self.platform.upload_limit + 65536:
            return json_error("too_large", 413, "文件超过大小限制。")
        try:
            multipart = await request.multipart()
            field = await multipart.next()
            if field is None or field.name != "file" or not field.filename:
                return json_error("bad_upload", 400)
            name = field.filename
            declared = field.headers.get("Content-Type", "").partition(";")[0].strip().lower()
            declared = MIME_ALIASES.get(declared, declared)
            if declared not in UPLOAD_TYPES or "/" in name or "\\" in name or len(name) > 255:
                return json_error("bad_media_type", 415, "此格式不受支持。")
            with tempfile.NamedTemporaryFile(dir=self.store.root / "uploads", prefix=".incoming-") as temp:
                size = 0
                async with asyncio.timeout(60):
                    while chunk := await field.read_chunk(64 * 1024):
                        size += len(chunk)
                        if size > self.platform.upload_limit:
                            return json_error("too_large", 413, "文件超过大小限制。")
                        temp.write(chunk)
                temp.flush()
                kind = declared.split("/", 1)[0]
                row = await self.add_media(Path(temp.name), kind, owner=device["id"], name=name, declared=declared)
            return web.json_response(self.sign_parts([self.media_part(row, kind)])[0], status=201)
        except TimeoutError:
            return json_error("upload_timeout", 408, "上传超时。")
        except (ValueError, UnidentifiedImageError, PillowImage.DecompressionBombError, SyntaxError):
            return json_error("bad_media_type", 415, "文件内容、格式和扩展名须一致。")

    async def media(self, request):
        file_id = request.match_info["file_id"]
        if not FILE_ID.fullmatch(file_id):
            raise web.HTTPNotFound()
        exp, sig, variant = (request.query.get(key, default) for key, default in (("exp", ""), ("sig", ""), ("thumb", "0")))
        if (not re.fullmatch(r"[0-9]{1,12}", exp) or not re.fullmatch(r"[a-f0-9]{64}", sig)
                or variant not in ("0", "1") or not time.time() < int(exp) <= time.time() + MEDIA_TTL):
            raise web.HTTPForbidden()
        expected = hmac.digest(self.store.signing_key, f"{file_id}:{exp}:{variant}".encode(), "sha256").hex()
        if not hmac.compare_digest(sig, expected):
            raise web.HTTPForbidden()
        thumbnail = variant == "1"
        row = await self.store.one("SELECT * FROM media WHERE id=?", (file_id,))
        if row is None or thumbnail and not row["thumbnail"]:
            raise web.HTTPNotFound()
        path = media_path(self.store.root, row, thumbnail)
        if not path.is_file() or path.is_symlink():
            raise web.HTTPNotFound()
        headers = {"Content-Type": "image/jpeg" if thumbnail else row["mime"]}
        if row["mime"] == "application/octet-stream":
            headers["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(row['name'], safe='')}"
        return web.FileResponse(path, headers=headers)

    async def websocket(self, request):
        ws = web.WebSocketResponse(heartbeat=25, max_msg_size=128 * 1024)
        await ws.prepare(request)
        try:
            async with asyncio.timeout(10):
                for _ in range(3):
                    message = await ws.receive()
                    if message.type != WSMsgType.TEXT:
                        return ws
                    payload = self.parse_frame(message.data)
                    device = await self.store.authenticate(payload.get("token"), self.platform.token_ttl) if payload.get("type") == "auth" else None
                    if device:
                        break
                    await ws.send_json({"type": "auth_error", "code": "bad_token"})
                else:
                    logger.warning("Mobile bridge: WebSocket authentication failed")
                    await ws.close(code=4001)
                    return ws
        except TimeoutError:
            await ws.close(code=4001)
            return ws
        device_id = device["id"]
        lock = asyncio.Lock()
        connection = (ws, lock, device["created_at"] + self.platform.token_ttl)
        try:
            async with self.platform._pair_lock, lock:
                if not await self.store.authenticate(payload["token"], self.platform.token_ttl):
                    await ws.close(code=4001)
                    return ws
                await self.disconnect(device_id, 4000)
                await self.store.write("UPDATE devices SET last_seen_at=? WHERE id=?", (time.time(), device_id))
                last = await self.store.one("SELECT MAX(id) AS last_id FROM messages WHERE umo=?", (self.platform.umo,))
                await ws.send_json({"type": "auth_ok", "umo": self.platform.umo, "server_time": time.time(),
                                    "last_message_id": last["last_id"] or 0})
                self.connections[device_id] = connection
            if self._live_enabled() and payload.get("live") is True:
                snap = await self.snapshot()
                if await self.send_frame(connection,{"type":"live","rev":snap["rev"],"data":snap}) and self.connections.get(device_id) is connection:
                    self._live_subscribers[device_id] = (connection,snap["rev"])
                    if self._live_task is None or self._live_task.done():
                        self._live_task=asyncio.create_task(self._live_loop())
            async for message in ws:
                if message.type != WSMsgType.TEXT:
                    continue
                if time.time() >= connection[2]:
                    await ws.close(code=4001)
                    break
                frame = await self.handle_frame(device_id, self.parse_frame(message.data))
                if frame:
                    await self.send_frame(connection, frame)
        except ConnectionError:
            pass
        finally:
            if self.connections.get(device_id) is connection:
                self.connections.pop(device_id)
                self._live_subscribers.pop(device_id,None)
        return ws

    def parse_frame(self, data):
        try:
            frame = json.loads(data)
        except (ValueError, RecursionError):
            return {}
        return frame if isinstance(frame, dict) else {}

    async def handle_frame(self, device_id, frame):
        match frame.get("type"):
            case "message":
                result = await self.platform.receive(device_id, frame)
                if result["type"] == "error" and isinstance(frame.get("client_msg_id"), str):
                    result["client_msg_id"] = frame["client_msg_id"][:80]
                return result
            case "sync":
                after = _int(frame.get("after_id"), 0, 0, 2**63 - 1)
                limit = _int(frame.get("limit"), 200, 1, 200)
                rows = await self.store.all("SELECT * FROM messages WHERE umo=? AND id>? ORDER BY id LIMIT ?",
                                            (self.platform.umo, after, limit + 1))
                return {"type": "sync_result", "messages": [self.message_frame(row) for row in rows[:limit]],
                        "more": len(rows) > limit, "after_id": after}
            case "ack":
                await self.store.mark_delivered(self.platform.umo, _int(frame.get("id"), 0, 0, 2**63 - 1))
            case "ping":
                return {"type": "pong", "t": _float(frame.get("t"), 0)}
            case _:
                return {"type": "error", "code": "bad_frame"}
        return None

    async def send_frame(self, connection, frame):
        ws, lock, expires = connection
        if ws.closed or time.time() >= expires:
            return False
        try:
            async with asyncio.timeout(2), lock:
                if frame.get("type") == "live":
                    await ws.send_json(frame,dumps=lambda x:json.dumps(x,ensure_ascii=False,separators=(",",":")))
                else:
                    await ws.send_json(frame)
            return True
        except (ConnectionError, RuntimeError, TimeoutError):
            return False

    async def broadcast(self, frame):
        items = tuple(self.connections.items())
        live=frame.get("type") == "live"
        if live:
            items=tuple((k,c) for k,c in items if (sub:=self._live_subscribers.get(k)) and sub[0] is c and sub[1]!=frame.get("rev"))
        outcomes = await asyncio.gather(*(self.send_frame(c,frame) for _,c in items),return_exceptions=True)
        sent=0
        for (key,old),outcome in zip(items,outcomes):
            if outcome is True:
                sent+=1
                if live and self.connections.get(key) is old: self._live_subscribers[key]=(old,frame["rev"])
            elif self.connections.get(key) is old:
                self.connections.pop(key,None)
                self._live_subscribers.pop(key,None)
                with suppress(Exception):
                    async with asyncio.timeout(.5): await old[0].close(code=1001)
        return sent

    async def disconnect(self, device_id, code):
        connection = self.connections.pop(device_id, None)
        self._live_subscribers.pop(device_id,None)
        if connection:
            with suppress(ConnectionError, TimeoutError):
                async with asyncio.timeout(2):
                    await connection[0].close(code=code)


class MobilePlugin(Star):
    @filter.on_platform_loaded()
    async def bind_panels(self):
        for platform in self.context.platform_manager.platform_insts:
            if isinstance(platform, MobilePlatform):
                platform.read_panel = self.read_panel
                platform.read_live = self.read_live
                platform.read_day=self.read_day
                platform.read_agenda=self.read_agenda
                platform.touch_actor=self.touch_actor

    def _scoped(self,platform,key):
        name="astrbot_plugin_"+key
        enabled=self.context.get_config(platform.umo).get("plugin_set",["*"])
        if enabled!=["*"] and name not in enabled:return None
        star=self.context.get_registered_star(name)
        if not star or not star.activated:return None
        return star.star_cls

    def touch_actor(self,platform):
        obj=self._scoped(platform,"emotion_core")
        return bool(obj and obj.apply("touch",platform.umo))

    def read_day(self,platform):
        obj=self._scoped(platform,"world")
        return obj.day_entries(platform.umo) if obj and hasattr(obj,"day_entries") else []

    def read_agenda(self, platform):
        """Resolve only the paired platform's fixed UMO; never run a command/tick."""
        name = "astrbot_plugin_desire"
        umo = platform.umo
        settings = self.context.get_config(umo)
        selected = settings.get("plugin_set", ["*"]) if isinstance(settings, dict) else None
        if (not isinstance(selected, list) or any(not isinstance(n, str) or not n.strip() for n in selected)
                or (selected != ["*"] and name not in selected)):
            return None
        star = self.context.get_registered_star(name)
        obj = star.star_cls if star and star.activated else None
        allowed = getattr(obj, "_allowed", None)
        reader = getattr(obj, "plan_agenda", None)
        if not callable(allowed) or not callable(reader) or not allowed(umo):
            return None
        return reader(umo)

    async def read_live(self, platform):
        enabled=self.context.get_config(platform.umo).get("plugin_set",["*"])
        result={}
        for key in ("world","desire","purge","emotion_core"):
            name="astrbot_plugin_"+key; result[key]=None
            if enabled!=["*"] and name not in enabled: continue
            try:
                star=self.context.get_registered_star(name)
                if not star or not star.activated or not star.star_cls: continue
                obj=star.star_cls
                if hasattr(obj,"_allowed") and not obj._allowed(platform.umo): continue
                if hasattr(obj,"_in_scope") and not obj._in_scope(platform.umo):continue
                reader=getattr(obj,"live_state",None)
                if reader:
                    value=reader(platform.umo)
                    if isinstance(value,dict) and value: result[key]=value
            except Exception as exc:
                logger.debug("Mobile live %s unavailable: %s",key,type(exc).__name__)
        return result

    async def read_panel(self, platform, name):
        plugin_name, handler_name, command = PANEL_COMMANDS[name]
        enabled = self.context.get_config(platform.umo).get("plugin_set", ["*"])
        if enabled != ["*"] and plugin_name not in enabled:
            return ""
        star = self.context.get_registered_star(plugin_name)
        if not star or not star.activated or star.star_cls is None:
            return ""
        handler = getattr(star.star_cls, handler_name, None)
        if handler is None:
            return ""
        text = f"/{command}"
        message = platform.build_message(uuid.uuid4().hex, text, [Plain(text)])
        event = AstrMessageEvent(text, message, platform.meta(), platform.session_id)
        parts = []
        async for result in handler(event):
            if isinstance(result, MessageChain):
                parts.extend(part.text for part in result.chain if isinstance(part, Plain))
        return "\n".join(parts).strip()

    @filter.permission_type(filter.PermissionType.ADMIN)
    @filter.command("手机配对")
    async def mobile_pair(self, event):
        for platform in self.context.platform_manager.platform_insts:
            if isinstance(platform, MobilePlatform) and platform.status == PlatformStatus.RUNNING:
                await platform.new_pair_code()
                yield event.plain_result("已刷新配对码，请在 Mac 的手机桥接数据目录查看 pair_code.txt。")
                return
        yield event.plain_result("手机桥接尚未启动。")
