import sqlite3, json, os
db = r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
con = sqlite3.connect(db)
cur = con.cursor()
tabs = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
print("tables", len(tabs))
for t in tabs:
    cols = [c[1] for c in cur.execute(f"pragma table_info({t})")]
    textcols = [c for c in cols if c in ("content","summary","subject_name","name","value","text")]
    if not textcols: continue
    total = 0
    for c in textcols:
        try:
            n = cur.execute(f"select count(*) from {t} where {c} like '%黎栀%'").fetchone()[0]
        except Exception: n = 0
        total += n
    if total: print(t, "occurrences rows:", total)
