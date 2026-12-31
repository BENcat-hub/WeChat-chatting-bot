import sqlite3
db = r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
con = sqlite3.connect(db); cur = con.cursor()
print("subject_name dist:", cur.execute("select subject_name, count(*) from memories where subject_id='1094879320' group by subject_name").fetchall())
print("objects:", cur.execute("select object_name, count(*) from memories where object_id='1094879320' group by object_name").fetchall()[:5])
for r in cur.execute("select name, type, tbl_name, sql from sqlite_master where type in ('trigger','table') and (name like '%fts%' or type='trigger' or tbl_name like '%fts%') limit 30"):
    print(r[0], r[1], r[2], "|", (r[3] or "")[:160].replace("\n"," "))
