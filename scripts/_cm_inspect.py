import sqlite3
p = r'astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db'
con = sqlite3.connect(p, timeout=20)
con.row_factory = sqlite3.Row
cols = [r[1] for r in con.execute("PRAGMA table_info(memories)")]
print("COLS", cols)
rows = con.execute("select * from memories where memory_type='core_memory'").fetchall()
print("N", len(rows))
for r in rows:
    d = dict(r)
    for k, v in d.items():
        s = str(v)
        if len(s) > 400: s = s[:400] + '...'
        print(k, '=', s)
    print('-----')
