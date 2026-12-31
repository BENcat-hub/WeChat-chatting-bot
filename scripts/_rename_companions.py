import json, os, time
p = r"astrbot\data\plugin_data\astrbot_plugin_private_companion\companions.json"
raw = open(p, "rb").read()
print("bom:", raw[:3] == b"\xef\xbb\xbf", "size:", len(raw), "count:", raw.count("黎栀".encode("utf-8")))
bak = p + ".bak-rename-" + time.strftime("%Y%m%d-%H%M%S")
open(bak, "wb").write(raw)
new = raw.replace("黎栀".encode("utf-8"), "李嘉颖".encode("utf-8"))
# validate
json.loads(new.decode("utf-8-sig"))
open(p, "wb").write(new)
print("backup:", bak, "count after:", new.count("黎栀".encode("utf-8")))
