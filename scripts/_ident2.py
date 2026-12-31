import sqlite3
db = r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
cur = con.cursor()
rows = cur.execute("select * from identities where entity_id='1094879320' or display_name like '%黎栀%' limit 5").fetchall()
for r in rows: print(dict(r))
print("--- timeline")
for r in cur.execute("select * from timeline where content like '%黎栀%' limit 2"): print(dict(r))
print("--- sample fts")
for r in cur.execute("select memory_id, search_text from memory_fts where search_text like '%黎栀%' limit 2"): print(dict(r))
