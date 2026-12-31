# -*- coding: utf-8 -*-
"""对着 wxui 真正用的管道名（\\.\pipe\wxui-ocr）试一次 CreateNamedPipe。

2026-11-17：ocr_server 报 `PermissionError: [WinError 5] 拒绝访问`（CreateNamedPipe），
而换个名字（-t2）就能建。这里把真实名字和几个变体都试一遍，并列出当前
占着这个管道的进程（如果系统允许查询）。
"""
import os
import subprocess
import sys
from multiprocessing.connection import Client, Listener

BS = "\\"
PREFIX = BS * 2 + "." + BS + "pipe" + BS

NAMES = [
    PREFIX + "wxui-ocr",
    PREFIX + "wxui-ocr-t9",
]

AUTH = b"wxui-ocr-v1"

for name in NAMES:
    print("--- try", repr(name))
    try:
        lst = Listener(name, family="AF_PIPE", authkey=AUTH)
        print("    listener OK (能建)")
        lst.close()
    except Exception as e:  # noqa: BLE001
        print("    listener FAIL", type(e).__name__, e)
    try:
        c = Client(name, family="AF_PIPE", authkey=AUTH)
        print("    client CONNECT OK（已有服务在听）")
        c.close()
    except Exception as e:  # noqa: BLE001
        print("    client fail", type(e).__name__, e)

# 谁在听？用 PowerShell 列 pipe（Get-ChildItem \\.\pipe\ 有时能看名字）
try:
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-ChildItem \\\\.\\pipe\\ | Where-Object { $_.Name -like '*wxui*' } | Select-Object -ExpandProperty Name"],
        capture_output=True, text=True, timeout=25)
    print("pipes:", [x for x in (out.stdout or "").splitlines() if x.strip()])
except Exception as e:  # noqa: BLE001
    print("pipe list fail", e)
