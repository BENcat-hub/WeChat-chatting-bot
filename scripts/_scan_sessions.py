"""在 DSH 会话历史里搜关键词（zstd 多帧解压后做纯文本匹配）。

用法：python -X utf8 scripts/_scan_sessions.py <关键词> [--since YYYY-MM-DD] [--max N]
输出：命中文件、修改时间、命中次数、前 N 条命中前后 300 字上下文。
"""
from __future__ import annotations

import argparse
import io
import os
import sys
from pathlib import Path

try:
    import zstandard as zstd
except Exception:  # noqa: BLE001
    print("需要 zstandard：rvc-backend/.venv 里有", file=sys.stderr)
    raise


def read_text(path: Path) -> str:
    dctx = zstd.ZstdDecompressor()
    with open(path, "rb") as fh:
        with dctx.stream_reader(fh, read_across_frames=True) as r:
            data = io.TextIOWrapper(r, encoding="utf-8", errors="replace").read()
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("keyword")
    ap.add_argument("--since", default="")
    ap.add_argument("--max", type=int, default=6)
    ap.add_argument("--ctx", type=int, default=260)
    args = ap.parse_args()

    root = Path(os.environ.get("DSH_HOME", "")) / "sessions"
    files = sorted(root.rglob("*.jsonl.zstd"))
    hits = []
    for f in files:
        if args.since:
            import datetime
            cutoff = datetime.datetime.fromisoformat(args.since).timestamp()
            if f.stat().st_mtime < cutoff:
                continue
        try:
            txt = read_text(f)
        except Exception as exc:  # noqa: BLE001
            print(f"skip {f.name}: {exc}", file=sys.stderr)
            continue
        n = txt.count(args.keyword)
        if n:
            hits.append((f, n, txt))
    hits.sort(key=lambda t: t[0].stat().st_mtime)
    print(f"命中 {len(hits)} 个会话文件（共扫 {len(files)}）")
    for f, n, txt in hits:
        import datetime
        mt = datetime.datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        print(f"\n=== {f.parent.name}/{f.name}  mtime={mt}  次数={n}")
        idx = -1
        for _ in range(min(args.max, n)):
            idx = txt.find(args.keyword, idx + 1)
            if idx < 0:
                break
            lo = max(0, idx - args.ctx)
            hi = min(len(txt), idx + args.ctx)
            seg = txt[lo:hi].replace("\\n", " ").replace("\n", " ")
            print("  …", seg, "…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
