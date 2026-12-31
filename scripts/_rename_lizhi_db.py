import sqlite3, shutil, time
p = r"astrbot\data\plugin_data\astrbot_plugin_memory_companion\memory_companion.db"
bak = p + ".bak-rename-" + time.strftime("%Y%m%d-%H%M%S")
# sqlite online backup
src = sqlite3.connect(p); dst = sqlite3.connect(bak); src.backup(dst); dst.close(); src.close()
print("backup", bak)
con = sqlite3.connect(p); cur = con.cursor()
tabs = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
skip_prefix = ("memory_fts_", "knowledge_label_trgm_", "timeline_source_fts_", "sqlite_")
virtual = ("memory_fts", "knowledge_label_trgm", "timeline_source_fts")
total = 0
for t in tabs:
    if t.startswith(skip_prefix) or t.startswith("memory_fts_") or t.startswith("knowledge_label_trgm_"):
        continue
    cols = [c[1] for c in cur.execute(f"pragma table_info({t})")]
    for c in cols:
        try:
            n = cur.execute(f"select count(*) from {t} where cast({c} as text) like '%黎栀%'").fetchone()[0]
        except Exception:
            continue
        if n:
            cur.execute(f"update {t} set {c}=replace(cast({c} as text),'黎栀','李嘉颖') where cast({c} as text) like '%黎栀%'")
            print(f"{t}.{c}: {n}")
            total += n
con.commit()
print("rows-updated", total)
# verify residual
left = 0
for t in ("memories","identities","timeline","knowledge_nodes","knowledge_edges","injection_logs","summary_batches","memory_fts","knowledge_label_trgm","timeline_source_fts"):
    cols = [c[1] for c in cur.execute(f"pragma table_info({t})")]
    for c in cols:
        try:
            n = cur.execute(f"select count(*) from {t} where cast({c} as text) like '%黎栀%'").fetchone()[0]
        except Exception: continue
        if n:
            print("LEFT", t, c, n); left += n
print("residual", left)
con.close()
