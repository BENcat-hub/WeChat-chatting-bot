import json
import sqlite3

DB = r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
c.row_factory = sqlite3.Row
rows = c.execute(
    "select id, content, scope, session_id, subject_id, subject_name, platform, metadata, validity_status, updated_at "
    "from memories where memory_type='core_memory' order by updated_at desc limit 20"
).fetchall()
for r in rows:
    md = {}
    try:
        md = json.loads(r["metadata"] or "{}")
    except Exception:
        pass
    print("ID", r["id"], "scope", r["scope"], "subj", r["subject_id"], r["subject_name"], "sess", r["session_id"])
    print("   label", md.get("core_label"), "kind", md.get("core_kind"), "cscope", md.get("core_scope"), "target", md.get("target_id"), "prio", md.get("core_priority"), "en", md.get("core_enabled"))
    print("   content", (r["content"] or "")[:120].replace("\n", " "))
