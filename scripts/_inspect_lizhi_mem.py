import sqlite3
db = r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
cur = con.cursor()
print([c[1] for c in cur.execute("pragma table_info(memories)")])
rows = cur.execute("select id, memory_type, subject_name, content from memories where content like '%黎栀%' or subject_name like '%黎栀%' limit 12").fetchall()
for r in rows:
    print(r["id"], "|", r["memory_type"], "|", r["subject_name"], "|", str(r["content"])[:100].replace("\n"," "))
print("total:", cur.execute("select count(*) from memories where content like '%黎栀%' or subject_name like '%黎栀%'").fetchone()[0])
