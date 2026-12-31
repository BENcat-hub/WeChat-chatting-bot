# -*- coding: utf-8 -*-
"""2026-11-17：把翻唱播报里的机器味文案改成正常人说话；
另外把「连续未回应达到配置阈值」这条每 3 秒刷屏的 INFO 降成 DEBUG（状态没变，没必要反复喊）。"""
import pathlib
import shutil
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
COV = ROOT / "astrbot/data/plugins/astrbot_plugin_matsuko_cover/main.py"
PRIV = ROOT / "astrbot/data/plugins/astrbot_plugin_private_companion/proactive.py"


def load(p):
    raw = p.open("rb").read()
    return raw, raw.decode("utf-8-sig").splitlines(keepends=True)


def save(p, raw, lines, tag):
    bak = p.with_suffix(p.suffix + f".bak-{tag}-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(p, bak)
    bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
    p.write_bytes(bom + "".join(lines).encode("utf-8"))
    return bak.name


out = []


def sub_line(path, marker, repl_lines, tag, out):
    raw, lines = load(path)
    for i, line in enumerate(lines):
        if marker in line:
            indent = line[: len(line) - len(line.lstrip())]
            lines[i] = "".join(indent + r + "\n" for r in repl_lines)
            out.append(f"HIT {path.name}:{i + 1} {marker[:46]}")
            break
    else:
        out.append(f"MISS {path.name} {marker[:52]}")
        return
    out.append(f"  saved -> {save(path, raw, lines, tag)}")


sub_line(
    COV,
    'result_msg = f"⚡ 命中缓存！已成功使用',
    [
        '# 2026-11-17：原来是「已成功使用 RVC 音色【X】生成《Y》的翻唱版本！音频文件已发送。」',
        '# 纯机器播报。改成正常人说话，且不带 emoji（微信里会显示成方框）。',
        'result_msg = f"《{selected_song[\'name\']}》之前用 {selected_model} 的声音唱过，这次直接发你"',
    ],
    "nat1",
    out,
)
sub_line(
    COV,
    'result_msg = f"已成功使用 {self._engine_display_name(api_type)} 音色【{selected_model}】生成',
    ['result_msg = f"《{selected_song[\'name\']}》唱好了，{selected_model} 的声音"'],
    "nat2",
    out,
)
sub_line(
    COV,
    'result_msg += f"\\n🎵 自动升降调：',
    [
        '# 2026-11-17：升降调细节不再往聊天里播报，只写日志排障用。',
        'logger.info(',
        '    "自动升降调: %s(%s) -> %s(%s), %+d -> %+d",',
        '    song_artist, gender_label(artist_gender, "?"),',
        '    model_display, gender_label(model_gender, "?"),',
        '    original_key_shift, key_shift,',
        ')',
    ],
    "nat3",
    out,
)
sub_line(
    COV,
    'result += f"\\n\\n📊 本次配置：',
    [
        '# 2026-11-17：配置播报属于机器味，聊天里不再追加；排障看日志。',
        'logger.info(',
        '    "本次配置: 类型=%s 模型=%s 调音=%+d%s",',
        '    self._engine_display_name(api_type), model_display, report_shift, source_info,',
        ')',
    ],
    "nat4",
    out,
)

# proactive.py：刷屏那条降级
raw, lines = load(PRIV)
done = False
for i, line in enumerate(lines):
    if '"连续未回应达到配置阈值,暂停普通主动: user=%s unanswered=%s threshold=%s",' in line:
        j = i
        while j > 0 and "logger.info(" not in lines[j]:
            j -= 1
        if "logger.info(" in lines[j]:
            indent = lines[j][: len(lines[j]) - len(lines[j].lstrip())]
            lines[j] = (
                indent
                + "# 2026-11-17：调度器每 ~3 秒重算一次，状态没变也照喊，日志被这一条刷满。降成 DEBUG。\n"
                + indent
                + "logger.debug(\n"
            )
            done = True
            out.append(f"HIT proactive.py:{j + 1} 刷屏日志降级")
        break
if not done:
    out.append("MISS proactive 刷屏日志")
else:
    out.append(f"  saved -> {save(PRIV, raw, lines, 'pauselog')}")

(ROOT / "logs/_patch_out.txt").write_text("\n".join(out), encoding="utf-8")
print("ok")
