import sys, asyncio, hashlib, json
sys.path.insert(0, r"astrbot\data\plugins")
from pathlib import Path
from astrbot_plugin_memory_companion.core.models import MemoryRecord, EntityRef, clean_text
from astrbot_plugin_memory_companion.core.store import MemoryStore

DB = Path(r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db")
label = "主人转告"
content = "主人要我告诉李嘉颖：主人在等她的消息。"
core_scope = "private"
target_id = "1094879320"
bot_id = "self"
persona_id = ""
raw = "|".join(clean_text(p, 500) for p in ("core_memory", core_scope, target_id, bot_id, persona_id, label.casefold()) if p is not None)
memory_id = "mem_" + hashlib.sha1(raw.encode("utf-8", errors="ignore")).hexdigest()[:20]
print("id", memory_id)

metadata = {
    "core_memory": True,
    "core_label": label,
    "core_kind": "rule",
    "core_scope": core_scope,
    "core_priority": 95,
    "core_enabled": True,
    "target_id": target_id,
    "persona_id": persona_id,
    "owner_bot_id": bot_id,
    "managed_by": "memory_panel",
}
record = MemoryRecord(
    id=memory_id,
    memory_type="core_memory",
    subject=EntityRef(kind="user", id=target_id, name="李嘉颖", role="user"),
    object=EntityRef.bot_self(bot_id),
    scope="private",
    session_id="wechat-ob11:FriendMessage:1094879320",
    platform="wechat-ob11",
    group_id="",
    visibility="private_pair",
    sayability="indirect",
    reality_level="explicit_user_statement",
    lifecycle="stable_memory",
    content=content,
    evidence="由记忆管理端确认的核心记忆块",
    confidence=1.0,
    importance=max(0.5, 95 / 100.0),
    owner_bot_id=bot_id,
    validity_status="active",
    durability="pinned",
    sensitivity="private",
    review_status="manual",
    tags=["core_memory", "rule", f"core:{label}"],
    metadata=metadata,
    source_plugin="memory_companion_core",
)

async def main():
    store = MemoryStore(DB)
    try:
        res = await store.save_core_memory(record, expected_revision=0 if not memory_id else None)
        print("RESULT", res)
        rows = await store.list_core_memories(limit=1000)
        for r in rows:
            md = r.metadata if isinstance(r.metadata, dict) else {}
            print("CORE", r.id, md.get("core_label"), md.get("core_scope"), md.get("target_id"), (r.content or "")[:60])
    finally:
        store.close()

asyncio.run(main())
