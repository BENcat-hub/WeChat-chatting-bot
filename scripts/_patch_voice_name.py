# -*- coding: utf-8 -*-
"""2026-11-17：翻唱语音在微信里显示成「语音回复_MMDD-HHMMSS.wav」——
改成歌名（《晴天》-孙燕姿.wav），顺带让 bridge 别再把有意义的名字替换掉。"""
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


# ---------- 1. 插件：签名加 model_name ----------
raw, lines = load(COV)
for i, line in enumerate(lines):
    if "async def _send_cover_result(self, event: AstrMessageEvent, result_path: str, song_name: str = " in line:
        lines[i] = line.replace(
            'song_name: str = "翻唱", cache_hit: bool = False)',
            'song_name: str = "翻唱", cache_hit: bool = False, model_name: str = "")',
        )
        out.append(f"HIT cover:{i + 1} 签名加 model_name")
        break
else:
    out.append("MISS cover 签名")

# ---------- 2. 插件：发语音前先复制成歌名 ----------
for i, line in enumerate(lines):
    if "await event.send(event.chain_result([Record(file=result_path)]))" in line:
        indent = line[: len(line) - len(line.lstrip())]
        block = [
            "# 2026-11-17：微信里会显示文件名，原来叫「语音回复_日期.wav」认不出是谁唱的。",
            "# 先复制成「《歌名》-模型.wav」再发（原文件保留，缓存/重发还要用）。",
            'pretty_path = result_path',
            'try:',
            '    import re as _re',
            '    _song = _re.sub(r\'[\\\\/:*?"<>|]\', "", str(song_name or "")).strip() or "翻唱"',
            '    _model = _re.sub(r\'[\\\\/:*?"<>|]\', "", str(model_name or "")).strip()',
            '    _stem = f"《{_song}》" + (f"-{_model}" if _model else "")',
            '    _ext = os.path.splitext(result_path)[1] or ".wav"',
            '    pretty_path = os.path.join(os.path.dirname(result_path), f"{_stem}{_ext}")',
            '    shutil.copyfile(result_path, pretty_path)',
            'except Exception as _pretty_error:',
            '    logger.debug(f"语音文件改名失败，仍用原路径: {_pretty_error}")',
            '    pretty_path = result_path',
        ]
        lines[i] = "".join(indent + b + "\n" for b in block) + line.replace("result_path)", "pretty_path)")
        out.append(f"HIT cover:{i + 1} 语音改歌名")
        break
else:
    out.append("MISS cover Record 发送")

# 确保 shutil 已 import
if not any(l.strip() == "import shutil" for l in lines):
    for i, line in enumerate(lines):
        if line.startswith("import os"):
            lines.insert(i + 1, "import shutil\n")
            out.append("补充 import shutil")
            break

# ---------- 3. 调用点传 selected_model ----------
for i, line in enumerate(lines):
    if "_send_cover_result(event, result_path, song_name=selected_song.get('name', song_name), cache_hit=cache_hit)" in line:
        lines[i] = line.replace(
            "cache_hit=cache_hit)",
            "cache_hit=cache_hit, model_name=selected_model)",
        )
        out.append(f"HIT cover:{i + 1} 调用点传 model_name")
        break
else:
    out.append("MISS cover 调用点")

out.append(f"save cover -> {save(COV, raw, lines, 'voicepretty')}")

# ---------- 4. bridge：有意义的名字不要被替换掉 ----------
raw, lines = load(BRIDGE)
for i, line in enumerate(lines):
    if 'if seg_type == "record":' in line:
        indent = line[: len(line) - len(line.lstrip())]
        ins = [
            "# 2026-11-17：插件已经给翻唱文件起了「《晴天》-孙燕姿.wav」这种名字，别再盖成「语音回复_时间」。",
        ]
        lines[i:i + 1] = ["".join(indent + b + "\n" for b in ins) + line]
        # 在 _ext 判断后插入「已有意义就不改名」
        for j in range(i, min(i + 14, len(lines))):
            if 'if _ext in (".wav", ".mp3", ".m4a", ".ogg"):' in lines[j]:
                ind2 = lines[j][: len(lines[j]) - len(lines[j].lstrip())]
                guard = [
                    "_stem_now = os.path.splitext(os.path.basename(fpath))[0]",
                    '_looks_generic = (',
                    '    _stem_now.lower().startswith(("tmp", "cover-", "voice_", "record", "audio"))',
                    '    or len(_stem_now) < 4',
                    ')',
                ]
                lines[j:j] = ["".join(ind2 + g + "\n" for g in guard)]
                # 把 if 改成 「generic 才改名」
                lines[j + len(guard)] = lines[j + len(guard)].replace(
                    'if _ext in (".wav", ".mp3", ".m4a", ".ogg"):',
                    'if _looks_generic and _ext in (".wav", ".mp3", ".m4a", ".ogg"):',
                )
                out.append(f"HIT bridge:{j + 1} 有意义的名字保留")
                break
        break
else:
    out.append("MISS bridge record 分支")

out.append(f"save bridge -> {save(BRIDGE, raw, lines, 'voicename')}")

(ROOT / "logs/_patch_out2.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
