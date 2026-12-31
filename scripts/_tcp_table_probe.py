# -*- coding: utf-8 -*-
"""验证：用 ctypes 直接读内核 TCP 表，替代 netstat 子进程。

目的：netstat 是控制台程序，每次 spawn 都会被系统默认终端（Windows Terminal）
拦截、拉起一个 OpenConsole.exe -Embedding 宿主；如果那个宿主不进回收，就会变成
孤儿。2026-11-20 实测 12578 个孤儿 / 24GB。

本脚本只做对照验证：ctypes 读出来的 (port, pid, state) 必须和 netstat 一致。
"""
from __future__ import annotations

import ctypes
import socket
import struct
import subprocess
import sys
from ctypes import wintypes

AF_INET = 2
AF_INET6 = 23
TCP_TABLE_OWNER_PID_ALL = 5
ERROR_INSUFFICIENT_BUFFER = 122
MIB_TCP_STATE_LISTEN = 2
MIB_TCP_STATE_ESTAB = 5


class MIB_TCPROW_OWNER_PID(ctypes.Structure):
    _fields_ = [
        ("dwState", wintypes.DWORD),
        ("dwLocalAddr", wintypes.DWORD),
        ("dwLocalPort", wintypes.DWORD),
        ("dwRemoteAddr", wintypes.DWORD),
        ("dwRemotePort", wintypes.DWORD),
        ("dwOwningPid", wintypes.DWORD),
    ]


class MIB_TCP6ROW_OWNER_PID(ctypes.Structure):
    _fields_ = [
        ("ucLocalAddr", ctypes.c_ubyte * 16),
        ("dwLocalScopeId", wintypes.DWORD),
        ("dwLocalPort", wintypes.DWORD),
        ("ucRemoteAddr", ctypes.c_ubyte * 16),
        ("dwRemoteScopeId", wintypes.DWORD),
        ("dwRemotePort", wintypes.DWORD),
        ("dwState", wintypes.DWORD),
        ("dwOwningPid", wintypes.DWORD),
    ]


def _read(family: int, row_struct):
    iphlp = ctypes.WinDLL("iphlpapi.dll")
    size = wintypes.DWORD(0)
    ret = iphlp.GetExtendedTcpTable(
        None, ctypes.byref(size), False, family,
        TCP_TABLE_OWNER_PID_ALL, 0)
    if ret not in (0, ERROR_INSUFFICIENT_BUFFER):
        raise OSError(f"GetExtendedTcpTable size query failed: {ret}")
    buf = ctypes.create_string_buffer(size.value)
    ret = iphlp.GetExtendedTcpTable(
        buf, ctypes.byref(size), False, family,
        TCP_TABLE_OWNER_PID_ALL, 0)
    if ret != 0:
        raise OSError(f"GetExtendedTcpTable failed: {ret}")
    count = ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD)).contents.value
    offset = ctypes.sizeof(wintypes.DWORD)
    arr = (row_struct * count).from_buffer(buf, offset)
    return list(arr)


def tcp_rows():
    """[(local_port, remote_port, state, pid), ...]"""
    out = []
    for r in _read(AF_INET, MIB_TCPROW_OWNER_PID):
        out.append((
            socket.ntohs(r.dwLocalPort & 0xFFFF),
            socket.ntohs(r.dwRemotePort & 0xFFFF),
            r.dwState,
            r.dwOwningPid,
        ))
    try:
        for r in _read(AF_INET6, MIB_TCP6ROW_OWNER_PID):
            out.append((
                socket.ntohs(r.dwLocalPort & 0xFFFF),
                socket.ntohs(r.dwRemotePort & 0xFFFF),
                r.dwState,
                r.dwOwningPid,
            ))
    except OSError:
        pass
    return out


def main() -> int:
    rows = tcp_rows()
    print(f"ctypes 读到 {len(rows)} 条 TCP 行")

    listen = {(p, pid) for (p, _rp, st, pid) in rows if st == MIB_TCP_STATE_LISTEN}
    est_remote = {rp for (_lp, rp, st, _pid) in rows if st == MIB_TCP_STATE_ESTAB}
    print(f"LISTENING 端口数: {len(listen)}")
    for want in (11229, 8766, 8790, 8795, 3333):
        hit = [pid for (p, pid) in listen if p == want]
        print(f"  port {want}: {'LISTEN pid=' + str(hit) if hit else '不在听'}")

    # 对照 netstat（这一次 spawn 是为了验证，验证完就修掉它）
    print("\n--- 与 netstat 对照 ---")
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True,
                         text=True, encoding="utf-8", errors="replace", timeout=20).stdout
    ns_listen = set()
    ns_est = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].upper() == "TCP":
            local, remote, state, pid = parts[1], parts[2], parts[3], parts[4]
            try:
                lp = int(local.rsplit(":", 1)[-1])
                rp = int(remote.rsplit(":", 1)[-1]) if remote != "*:*" else 0
                pidi = int(pid)
            except ValueError:
                continue
            if state.upper() == "LISTENING":
                ns_listen.add((lp, pidi))
            elif state.upper() == "ESTABLISHED":
                ns_est.add(rp)

    only_ct = listen - ns_listen
    only_ns = ns_listen - {(p, pid) for (p, pid) in listen if pid}
    print(f"netstat LISTENING 数量: {len(ns_listen)}  ctypes: {len(listen)}")
    print(f"ctypes 独有(IPv6 或瞬态): {len(only_ct)}")
    print(f"ctypes 里 ESTABLISHED 的远端端口数: {len(est_remote)}  netstat: {len(ns_est)}")

    # 关键判定：几个业务端口两个来源必须一致
    ok = True
    for want in (11229, 8766, 8790, 8795, 3333):
        a = {pid for (p, pid) in listen if p == want}
        b = {pid for (p, pid) in ns_listen if p == want}
        flag = "OK" if a == b else "DIFF"
        if a != b:
            ok = False
        print(f"  port {want}: ctypes={sorted(a)} netstat={sorted(b)}  [{flag}]")
    print("\n结论:", "一致，可以替换" if ok else "有差异，需检查")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
