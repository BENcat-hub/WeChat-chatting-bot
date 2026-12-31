import sqlite3, os
for p in (r"astrbot\data\data_v4.db",):
    con = sqlite3.connect(p); cur = con.cursor()
    tabs = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
    print(p, len(tabs), "tables")
    for t in tabs:
        cols = [c[1] for c in cur.execute(f"pragma table_info({t})")]
        for c in cols:
            try:
                n = cur.execute(f"select count(*) from {t} where cast({c} as text) like '%黎栀%'").fetchone()[0]
            except Exception: continue
            if n: print("  ", t, c, n)
    con.close()
