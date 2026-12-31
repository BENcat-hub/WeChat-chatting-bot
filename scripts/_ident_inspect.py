import sqlite3
db = r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
cur = con.cursor()
print("identities cols:", [c[1] for c in cur.execute("pragma table_info(identities)")])
for r in cur.execute("select * from identities where cast(content as text) like '%黎栀%' or cast(id as text) like '%黎栀%' limit 5"):
    print(dict(r))
print("identities all sample:", [dict(r) for r in cur.execute("select * from identities limit 3")])
print("timeline sample:", [dict(r) for r in cur.execute("select * from timeline where content like '%黎栀%' limit 2")])
