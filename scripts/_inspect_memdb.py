import sqlite3

DB = r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
names = [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")]
print("TABLES:", names)
print("memories cols:", [r[1] for r in c.execute("PRAGMA table_info(memories)")])
print("total memories:", c.execute("select count(*) from memories").fetchone()[0])
for t in names:
    if "memory" not in t.lower() and "profile" not in t.lower():
        continue
    try:
        n = c.execute(f"select count(*) from [{t}]").fetchone()[0]
        print(f"{t}: {n}")
    except Exception as e:
        print(t, e)
print("--- latest memories for 李嘉颖")
cols = [r[1] for r in c.execute("PRAGMA table_info(memories)")]
sel = [x for x in ("id","content","scope","session_id","validity_status","created_at","updated_at","memory_type","subject_name","importance","durability") if x in cols]
sql = "select " + ",".join(sel) + " from memories where content like '%李嘉颖%' or content like '%黎栀%' or subject_name like '%李嘉颖%' or subject_name like '%黎栀%' order by rowid desc limit 15"
for r in c.execute(sql):
    print(dict(zip(sel, r)))
