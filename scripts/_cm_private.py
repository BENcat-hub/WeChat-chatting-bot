import sqlite3, json
p = r'astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db'
con = sqlite3.connect(p, timeout=20)
con.row_factory = sqlite3.Row
rows = con.execute("select id,memory_type,subject_id,subject_name,scope,session_id,platform,owner_bot_id,visibility,content,metadata,tags,created_at from memories where session_id=? order by updated_at desc limit 5", ("wechat-ob11:FriendMessage:1094879320",)).fetchall()
print("N", len(rows))
for r in rows:
    d=dict(r)
    print({k:(str(v)[:120] if k!='content' else str(v)[:100]) for k,v in d.items()})
