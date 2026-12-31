import sqlite3, os
p = r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
print("exists", os.path.exists(p), os.path.getsize(p))
try:
    con = sqlite3.connect(p, timeout=20)
    cur = con.cursor()
    print("journal_mode", cur.execute("PRAGMA journal_mode").fetchone())
    print("count", cur.execute("select count(*) from memories").fetchone())
    con.close()
    print("plain open ok")
except Exception as e:
    import traceback; traceback.print_exc()
