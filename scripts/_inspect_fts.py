import sqlite3

db = r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
c = sqlite3.connect("file:" + db + "?mode=ro", uri=True)
for r in c.execute("select type,name,sql from sqlite_master where type in ('trigger','view')"):
    print(r[0], r[1])
    print((r[2] or "")[:400])
print("--- memory_fts ddl")
for r in c.execute("select name,sql from sqlite_master where name like 'memory_fts%'"):
    print(r[0], (r[1] or "")[:300])
