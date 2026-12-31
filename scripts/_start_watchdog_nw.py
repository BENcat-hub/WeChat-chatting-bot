"""以无窗口方式后台启动 _bridge_watchdog.py（幂等：已在跑就跳过）。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYW = ROOT / "akasha-bridge" / ".venv" / "Scripts" / "pythonw.exe"
SCRIPT = ROOT / "scripts" / "_bridge_watchdog.py"
OUT = ROOT / "logs" / "_watchdog.out.log"
ERR = ROOT / "logs" / "_watchdog.err.log"


def running() -> list[int]:
    try:
        out = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*_bridge_watchdog.py*' }).ProcessId",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        ).stdout
    except Exception:
        return []
    return [int(x) for x in out.split() if x.strip().isdigit()]


def main() -> int:
    exist = running()
    if exist:
        print("watchdog 已在运行:", exist)
        return 0
    if not PYW.is_file():
        print("缺 pythonw:", PYW)
        return 1
    flags = (
        getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    )
    with OUT.open("ab") as fo, ERR.open("ab") as fe:
        p = subprocess.Popen(
            [str(PYW), "-X", "utf8", str(SCRIPT)],
            cwd=str(ROOT),
            stdout=fo,
            stderr=fe,
            stdin=subprocess.DEVNULL,
            creationflags=flags,
            close_fds=True,
        )
    print("已启动 watchdog pid=", p.pid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
