import sqlite3, json, sys, os
from pathlib import Path
db = Path(r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db")
con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
row = con.execute("select id,memory_type,scope,session_id,platform,visibility,lifecycle,review_status,content,metadata from memories where id like 'mem_7a9fca2b%'").fetchone()
print("row:", row[:7] if row else None)
if row:
    md = json.loads(row[9] or "{}")
    print("meta:", {k: md.get(k) for k in ("core_memory","core_label","core_kind","core_scope","core_priority","core_enabled","target_id","persona_id","owner_bot_id")})
    print("content:", row[8])
con.close()
print("=== visibility")
sys.path.insert(0, str(Path.cwd() / "astrbot" / "data" / "plugins" / "astrbot_plugin_memory_companion"))
os.environ.setdefault("TEMP", str(Path.cwd() / "scripts" / "_tmp"))
from core.store import MemoryStore
from core.models import SessionContext
from core.visibility import VisibilityPolicy
st = MemoryStore(str(db))
import asyncio
async def main():
    recs = await st.list_core_memories(limit=50)
    mine = [r for r in recs if r.id.startswith("mem_7a9fca2b")]
    print("core count:", len(recs), "mine:", len(mine))
    for r in recs:
        md = r.metadata or {}
        print(" -", r.id[:14], md.get("core_label"), "enabled=", md.get("core_enabled"), "scope=", md.get("core_scope"), "target=", md.get("target_id"))
    if mine:
        pol = VisibilityPolicy()
        ctx = SessionContext(session_id="wechat-ob11:FriendMessage:1094879320", scope="private", platform="wechat-ob11", user_id="1094879320", user_name="李嘉颖", bot_id="self")
        ok, why = pol.is_visible(mine[0], ctx)
        print("visible:", ok, why)
        ctx2 = SessionContext(session_id="wechat-ob11:FriendMessage:999", scope="private", platform="wechat-ob11", user_id="999", user_name="别人", bot_id="self")
        print("other user:", pol.is_visible(mine[0], ctx2))
    st.close()
asyncio.run(main())

