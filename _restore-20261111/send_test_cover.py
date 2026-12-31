# -*- coding: utf-8 -*-
import json
import urllib.request

body = {
    "target": "文件传输助手",
    "nickname": "文件传输助手",
    "text": "用网易云音乐的《小幸运》，用孙燕姿的声音翻唱",
}
data = json.dumps(body, ensure_ascii=False).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8766/test_cmd",
    data=data,
    headers={"Content-Type": "application/json; charset=utf-8"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print(r.status, r.read().decode("utf-8", "replace")[:500])
except Exception as e:  # noqa: BLE001
    print("ERR", type(e).__name__, e)
