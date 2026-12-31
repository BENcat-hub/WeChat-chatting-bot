# -*- coding: utf-8 -*-
"""诊断：命名管道能不能建、ocr_server 能不能被连上。

2026-11-17：wxui 一直报 `ocr server unavailable (pipe \\.\pipe\wxui-ocr)`，
前台跑 ocr_server 报 `WinError 123 文件名、目录名或卷标语法不正确` —— 但那是 bash
吃掉了反斜杠造成的假象。这里用代码拼名字，排除 shell 转义干扰。
"""
import os
import subprocess
import sys
import time
from multiprocessing.connection import Client, Listener

BS = "\\"
PIPE = BS * 2 + "." + BS + "pipe" + BS
NAME = PIPE + "wxui-ocr-t2"
print("pipe name =", repr(NAME))

# 1) 自己建一条监听，确认原生能力正常
try:
    lst = Listener(NAME, family="AF_PIPE", authkey=b"wxui-ocr-v1")
    print("listener OK")
    lst.close()
except Exception as e:  # noqa: BLE001
    print("listener FAIL", type(e).__name__, e)

# 2) 真跑一次 ocr_server，看它能活多久
py = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".venv-ocr", "Scripts", "python.exe")
srv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr_server.py")
proc = subprocess.Popen(
    [py, "-X", "utf8", srv, "--serve", "--pipe", NAME, "--idle", "60"],
    cwd=os.path.dirname(srv),
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
)
print("spawned pid", proc.pid)

deadline = time.time() + 25
connected = False
while time.time() < deadline:
    if proc.poll() is not None:
        print("server exited rc=", proc.returncode)
        print((proc.stdout.read() or "")[-1500:])
        break
    try:
        c = Client(NAME, family="AF_PIPE", authkey=b"wxui-ocr-v1")
        connected = True
        print("connected OK after %.1fs" % (25 - (deadline - time.time())))
        c.close()
        break
    except OSError as e:
        last = e
        time.sleep(0.3)
else:
    print("connect timeout; last err:", last if "last" in dir() else "n/a")

if proc.poll() is None:
    proc.terminate()
    try:
        out = proc.stdout.read() or ""
    except Exception:  # noqa: BLE001
        out = ""
    print("server tail:", out[-800:])
print("RESULT connected=", connected)
