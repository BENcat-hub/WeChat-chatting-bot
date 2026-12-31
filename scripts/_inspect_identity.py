import json
import sqlite3

DB = r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
c = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
c.row_factory = sqlite3.Row
print("identities cols:", [r[1] for r in c.execute("PRAGMA table_info(identities)")])
for r in c.execute("select * from identities limit 40"):
    d = dict(r)
    s = json.dumps(d, ensure_ascii=False)
    if "1094879320" in s or "李嘉颖" in s or "黎栀" in s:
        print(s[:700])
print("--- subject_id values in memories for this session")
for r in c.execute("select distinct subject_kind, subject_id, subject_name, subject_person_id, platform, owner_bot_id, metadata from memories where session_id='wechat-ob11:FriendMessage:1094879320' order by updated_at desc limit 8"):
    d = dict(r)
    print({k: (v if k != 'metadata' else (v or '')[:200]) for k, v in d.items()})
