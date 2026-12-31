# -*- coding: utf-8 -*-
"""翻唱链路体检：服务端口 / 引擎模型 / 后端代码是否已加载 / 最近一次翻唱结果。

用法（桌面两个 .cmd 收尾都会调它）：
    rvc-backend\\.venv\\Scripts\\python.exe -X utf8 scripts\\cover_health.py
退出码：0 = 一切正常；1 = 有需要处理的问题（仍然会把报告打全）。
"""
from __future__ import annotations

import ctypes
import json
import re
import socket
import sys
import time
import urllib.request
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "rvc-backend"
PLUGIN = ROOT / "astrbot" / "data" / "plugins" / "astrbot_plugin_matsuko_cover"
CONFIG = ROOT / "astrbot" / "data" / "config" / "astrbot_plugin_matsuko_cover_config.json"
ASTROBOT_LOG = ROOT / "logs" / "astrbot.out.log"
BACKEND_LOG = ROOT / "logs" / "cover-backend.log"

problems: list[str] = []
notes: list[str] = []
_NETSTAT: str | None = None


def line(s=""):
    print(s)


def pad(s: str, width: int) -> str:
    """按显示宽度补齐（中文占两格，否则端口表会歪）。"""
    w = sum(2 if ord(c) > 127 else 1 for c in s)
    return s + " " * max(0, width - w)


def port_state(port: int) -> tuple[bool, int]:
    """返回 (是否在监听, 持有该端口的 pid)。"""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1.5):
            pass
    except OSError:
        return False, 0
    pid = 0
    try:
        here = os_get_pid_owner(port)
        pid = here
    except Exception:
        pass
    return True, pid


def os_get_pid_owner(port: int) -> int:
    """用 GetExtendedTcpTable 太重，这里退化成 netstat 解析（整轮只跑一次）。"""
    global _NETSTAT
    if _NETSTAT is None:
        import subprocess

        # netstat 在这个控制台是 GBK 输出，text=True 默认 utf-8 会直接抛解码错
        _NETSTAT = subprocess.run(
            ["netstat", "-ano", "-p", "TCP"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=10,
        ).stdout
    for ln in _NETSTAT.splitlines():
        if f":{port} " in ln and "LISTENING" in ln:
            parts = ln.split()
            if parts:
                try:
                    return int(parts[-1])
                except ValueError:
                    return 0
    return 0


def proc_start_epoch(pid: int) -> float:
    """进程启动时间（epoch 秒）。提权进程也能查，只需 QUERY_LIMITED_INFORMATION。"""
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, wintypes.DWORD(pid))
    if not h:
        raise OSError(ctypes.get_last_error(), "OpenProcess failed")
    try:
        created, exited, kernel, user = (wintypes.FILETIME() for _ in range(4))
        if not k32.GetProcessTimes(
            h,
            ctypes.byref(created),
            ctypes.byref(exited),
            ctypes.byref(kernel),
            ctypes.byref(user),
        ):
            raise OSError(ctypes.get_last_error(), "GetProcessTimes failed")
        ticks = (created.dwHighDateTime << 32) | created.dwLowDateTime
        return ticks / 1e7 - 11644473600  # FILETIME(1601) -> Unix epoch
    finally:
        k32.CloseHandle(h)


def show_model() -> list[str]:
    """问后端要模型列表（Gradio 3/4/5 通用的 HTTP 调用，不依赖 gradio_client）。"""
    base = "http://127.0.0.1:3333"
    req = urllib.request.Request(
        base + "/gradio_api/call/show_model",
        data=json.dumps({"data": []}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=8) as r:
        event_id = json.loads(r.read().decode()).get("event_id")
    if not event_id:
        return []
    with urllib.request.urlopen(f"{base}/gradio_api/call/show_model/{event_id}", timeout=20) as r:
        raw = r.read().decode("utf-8", "replace")
    for chunk in raw.splitlines():
        if chunk.startswith("data:"):
            try:
                payload = json.loads(chunk[5:].strip())
            except json.JSONDecodeError:
                continue
            # Gradio 回的是 [["孙燕姿"]]，多包了一层
            if isinstance(payload, list) and payload and isinstance(payload[0], list):
                payload = payload[0]
            if isinstance(payload, list):
                return [m for m in payload if isinstance(m, str)]
    return []


def tail_text(path: Path, bytes_: int = 6_000_000) -> str:
    if not path.is_file():
        return ""
    with path.open("rb") as f:
        f.seek(0, 2)
        size = f.tell()
        f.seek(max(0, size - bytes_))
        raw = f.read().decode("utf-8", "replace")
    return re.sub(r"\x1b\[[0-9;]*m", "", raw)  # 日志带 ANSI 颜色，先剥掉再匹配


def main() -> int:
    line("=" * 62)
    line(" 翻唱链路体检  " + time.strftime("%Y-%m-%d %H:%M:%S"))
    line("=" * 62)

    # ---- 1. 端口
    line("\n[1] 服务端口")
    for port, name, expect in (
        (6185, "AstrBot 面板", True),
        (11229, "AstrBot OneBot WS", True),
        (8766, "bridge 面板", True),
        (3333, "点歌后端（翻唱）", True),
        (9999, "SVC-Fusion 网关", False),
        (6767, "SVCVC 网关", False),
    ):
        up, pid = port_state(port)
        if expect:
            mark = "在听" if up else "未监听"
            if not up:
                problems.append(f"{name} :{port} 没起来")
        else:
            mark = "在听（预期：设计上不启）" if up else "未启（预期）"
        line(f"  {port:<6} {pad(name, 22)} {mark}" + (f"  pid={pid}" if up and pid else ""))

    # ---- 2. 引擎与模型
    line("\n[2] 引擎与模型")
    models: list[str] = []
    if port_state(3333)[0]:
        try:
            models = show_model()
        except Exception as e:  # noqa: BLE001
            problems.append(f"/show_model 调用失败：{type(e).__name__}: {e}")
        if models:
            line(f"  后端模型：{', '.join(models)}")
        elif not problems:
            problems.append("后端 /show_model 返回空列表")
    keys: list[str] = []
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
        keys = [k for k in cfg.get("rvc_models_keywords", []) if k.strip()]
        line(f"  插件缓存：rvc={len(keys)} 条{('（' + ', '.join(keys) + '）') if keys else ''}")
        if not keys:
            problems.append("插件配置 rvc_models_keywords 为空 → 会报「当前没有可用的模型」")
    except Exception as e:  # noqa: BLE001
        problems.append(f"读插件配置失败：{type(e).__name__}: {e}")

    # ---- 3. 后端代码是否已加载（改完 server.py 不重启就不生效，今天踩过）
    line("\n[3] 后端代码新鲜度")
    server_py = BACKEND / "server.py"
    up, pid = port_state(3333)
    if not (up and pid):
        line("  后端没在跑，跳过")
    else:
        try:
            started = proc_start_epoch(pid)
            changed = server_py.stat().st_mtime
            line(f"  进程启动：{time.strftime('%m-%d %H:%M:%S', time.localtime(started))}")
            line(f"  server.py：{time.strftime('%m-%d %H:%M:%S', time.localtime(changed))}")
            if changed > started:
                problems.append(
                    "server.py 比进程新 → 补丁没加载，需要强制重启后端（start-cover-backend.ps1 探活健康会跳过）"
                )
                line("  ✗ 代码已改但没重载")
            else:
                line("  ✓ 进程里跑的就是当前代码")
        except Exception as e:  # noqa: BLE001
            notes.append(f"读进程启动时间失败：{e}")

    # ---- 4. 最近一次翻唱
    line("\n[4] 最近一次翻唱")
    tail = tail_text(ASTROBOT_LOG)
    starts = re.findall(r"stage=start \| song=(\S+) \| .*source=(\w+)", tail)
    if not starts:
        line("  日志里没有翻唱记录")
    else:
        song, source = starts[-1]
        line(f"  曲目：{song}   来源：{source}")
    for pat, label in (
        (r"stage=backend_done", "后端完成"),
        (r"已自动改用网易云同名音源|回落网易云重试", "QQ→网易回落"),
        (r"QQ语音发送成功: (.+\.wav)", "成品已发"),
    ):
        hits = re.findall(pat, tail)
        if hits:
            extra = f"  {hits[-1]}" if isinstance(hits[-1], str) and hits[-1] else ""
            line(f"  ✓ {label}{extra}")
    if re.search(r"stage=failed", tail):
        line("  ⚠ 日志里有 stage=failed（若在最近一条之后可能是本次失败）")

    # ---- 结论
    line("\n" + "-" * 62)
    if problems:
        line(f"结论：{len(problems)} 处需要处理")
        for p in problems:
            line("  ✗ " + p)
    else:
        line("结论：翻唱链路正常")
    for n in notes:
        line("  · " + n)
    line("-" * 62)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
