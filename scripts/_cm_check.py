import sqlite3, json
p = r'astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db'
con = sqlite3.connect(p, timeout=20)
con.row_factory = sqlite3.Row
rows = con.execute("select id,memory_type,scope,content,metadata,created_at,updated_at from memories where memory_type='core_memory'").fetchall()
print("N", len(rows))
for r in rows:
    print(r["id"], r["scope"], (r["content"] or "")[:80], "|", (r["metadata"] or "")[:200])
