# -*- coding: utf-8 -*-
"""端到端触发翻唱：python send_cover_test.py "用QQ音乐的《晴天》，用孙燕姿的声音翻唱" """
import json
import sys
import urllib.request

text = sys.argv[1]
body = {"target": "文件传输助手", "nickname": "文件传输助手", "text": text}
req = urllib.request.Request(
    "http://127.0.0.1:8766/test_cmd",
    data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
    headers={"Content-Type": "application/json; charset=utf-8"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print(r.status, r.read().decode("utf-8", "replace")[:300])
except Exception as e:  # noqa: BLE001
    print("ERR", type(e).__name__, e)
