import sqlite3, os, tempfile
print("TEMP", os.environ.get("TEMP"), "TMP", os.environ.get("TMP"), "SQLITE_TMPDIR", os.environ.get("SQLITE_TMPDIR"))
print("tempdir", tempfile.gettempdir(), os.access(tempfile.gettempdir(), os.W_OK))
p = r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
con = sqlite3.connect(p, timeout=20)
con.row_factory = sqlite3.Row
print("fts tables", [r[0] for r in con.execute("select name from sqlite_master where type='table' and name like '%fts%'")])
try:
    con.execute("BEGIN IMMEDIATE")
    con.execute("UPDATE memories SET updated_at=updated_at WHERE id=(select id from memories limit 1)")
    con.execute("ROLLBACK")
    print("write tx ok")
except Exception as e:
    import traceback; traceback.print_exc()
try:
    row = con.execute("select * from memories limit 1").fetchone()
    print("row keys", len(row.keys()))
except Exception as e:
    traceback.print_exc()
