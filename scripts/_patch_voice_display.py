# -*- coding: utf-8 -*-
"""2026-11-17：翻唱语音在微信里显示成「语音回复_日期.wav」。
AstrBot 的 Record 段交给 bridge 时已经是临时文件名，原文件名丢了，
所以插件额外写一个「显示名提示」sidecar，bridge 改名时优先用它。"""
import pathlib
import shutil
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
COV = ROOT / "astrbot/data/plugins/astrbot_plugin_matsuko_cover/main.py"
BRIDGE = ROOT / "akasha-bridge/ob_protocol.py"
out = []


def load(p):
    raw = p.open("rb").read()
    return raw, raw.decode("utf-8-sig").splitlines(keepends=True)


def save(p, raw, lines, tag):
    bak = p.with_suffix(p.suffix + f".bak-{tag}-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(p, bak)
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    p.write_bytes(bom + "".join(lines).encode("utf-8"))
    return bak.name


# 1) 插件：复制成歌名后，写显示名提示
raw, lines = load(COV)
for i, line in enumerate(lines):
    if "shutil.copyfile(result_path, pretty_path)" in line:
        indent = line[: len(line) - len(line.lstrip())]
        extra = [
            "# 2026-11-17：Record 段到 bridge 时文件名会被换成临时名，这里留一个显示名提示，",
            "# bridge 需要改名时优先用它（logs/cover_display_hint.json，180 秒内有效）。",
            "try:",
            "    import json as _json",
            "    _hint_path = os.path.join(",
            "        os.path.dirname(os.path.dirname(os.path.dirname(result_path))),",
            '        "logs", "cover_display_hint.json")',
            '    os.makedirs(os.path.dirname(_hint_path), exist_ok=True)',
            "    with open(_hint_path, \"w\", encoding=\"utf-8\") as _hf:",
            '        _json.dump({"stem": _stem, "ext": _ext, "ts": time.time()}, _hf)',
            "except Exception as _hint_error:",
            '    logger.debug(f"显示名提示写入失败: {_hint_error}")',
        ]
        lines[i + 1:i + 1] = ["".join(indent + e + "\n" for e in extra)]
        out.append(f"HIT cover:{i + 1} 写显示名提示")
        break
else:
    out.append("MISS cover 复制行")

out.append(f"save cover -> {save(COV, raw, lines, 'namesid')}")

# 2) bridge：改名时优先用提示里的名字
raw, lines = load(BRIDGE)
for i, line in enumerate(lines):
    if '_nice = os.path.join(' in line:
        indent = line[: len(line) - len(line.lstrip())]
        block = [
            "# 2026-11-17：优先用插件给的显示名（歌名），拿不到才退回「语音回复_时间」。",
            "_hint_stem, _hint_ext = '', ''",
            "try:",
            "    import json as _json",
            "    import time as _time",
            '    _hint_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "cover_display_hint.json")',
            "    if os.path.exists(_hint_file):",
            '        with open(_hint_file, "r", encoding="utf-8") as _hf:',
            "            _hint = _json.load(_hf)",
            "        if _time.time() - float(_hint.get(\"ts\") or 0) < 180:",
            '            _hint_stem = str(_hint.get("stem") or "")',
            '            _hint_ext = str(_hint.get("ext") or "")',
            "except Exception:",
            "    _hint_stem = ''",
            "_display_stem = _hint_stem or f\"语音回复_{time.strftime('%m%d-%H%M%S')}\"",
            "_display_ext = _hint_ext or _ext",
        ]
        lines[i:i] = ["".join(indent + b + "\n" for b in block)]
        # 把 _nice 拼装改成用显示名
        for j in range(i + len(block), min(i + len(block) + 8, len(lines))):
            if 'f"语音回复_{time.strftime' in lines[j]:
                ind2 = lines[j][: len(lines[j]) - len(lines[j].lstrip())]
                lines[j] = ind2 + "f\"{_display_stem}{_display_ext}\")\n"
                out.append(f"HIT bridge:{j + 1} 用显示名拼装")
                break
        break
else:
    out.append("MISS bridge _nice")

out.append(f"save bridge -> {save(BRIDGE, raw, lines, 'namesid')}")

(ROOT / "logs/_patch_out3.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
