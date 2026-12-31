import sqlite3
p = r"astrbot\data\data_v4.db"
con = sqlite3.connect(p); cur = con.cursor()
print("before:", cur.execute("select * from umo_aliases where auto_name like '%黎栀%'").fetchall())
cur.execute("update umo_aliases set auto_name=replace(auto_name,'黎栀','李嘉颖') where auto_name like '%黎栀%'")
con.commit(); con.close()
print("updated")
