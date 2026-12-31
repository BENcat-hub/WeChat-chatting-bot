import sqlite3, json
db = r"astrbot\data\plugin_data\astrbot_plugin_private_companion\memory_companion.db"
con = sqlite3.connect(db)
hit = 0
for (t,) in con.execute("select name from sqlite_master where type='table'"):
    cols = [r[1] for r in con.execute(f"pragma table_info({t})")]
    for c in cols:
        try:
            n = con.execute(f"select count(*) from {t} where cast({c} as text) like '%黎栀%'").fetchone()[0]
            hit += n
        except Exception: pass
print("residual 黎栀 in memory_companion.db:", hit)
c = json.load(open(r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json", encoding="utf-8"))
s = json.dumps(c, ensure_ascii=False)
print("companions 黎栀:", s.count("黎栀"), "嘉颖:", s.count("李嘉颖"))
u = c.get("users", {}).get("1094879320", {})
print({k: u.get(k) for k in ("nickname","last_display_name","observed_display_names","relationship_role","proactive_private_enabled")})
