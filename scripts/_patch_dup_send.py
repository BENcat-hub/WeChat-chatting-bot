# -*- coding: utf-8 -*-
"""修「同一条消息发两遍/六遍」：
1) 本地已发台账（不依赖 WeFlow 回读）拦重复；
2) verify() 回读接口报错时返回 Unknown，不再被当成「没送到」触发重发。
"""
import shutil
import time
from pathlib import Path

P = Path("scripts/wxui.py")
bak = P.with_suffix(".py.bak-dupguard-%s" % time.strftime("%Y%m%d-%H%M%S"))
shutil.copy2(P, bak)
s = P.read_text(encoding="utf-8")
orig = s

# ---------- 1) verify 的 Unknown 语义 ----------
anchor_verify = "def verify(cfg, talker, text, deadline, since_local_id=0, since_time=None):"
cls = (
    'class VerifyUnknown:\n'
    '    """回读接口本身失败（talker 取错、WeFlow 5xx、超时）。\n\n'
    '    这种时候既不能判「已送达」也不能判「没送达」——旧代码把异常当失败，\n'
    '    直接重发，于是对方连收好几条同样的消息（2026-11-18 天文学家《我不难过》6 连发）。\n'
    '    这个对象是 falsy 的，所以 `if found:` 之类的写法不会误判成送达。\n'
    '    """\n\n'
    '    def __init__(self, error):\n'
    '        self.error = str(error)[:300]\n\n'
    '    def __bool__(self):\n'
    '        return False\n\n'
    '    def get(self, *_a, **_k):\n'
    '        return None\n\n\n'
)
if "class VerifyUnknown" not in s:
    s = s.replace(anchor_verify, cls + anchor_verify, 1)

old_head = ('    key = norm(text)\n    if not key:\n        return None\n'
            '    while time.time() < deadline:\n'
            '        msgs = api(cfg, "/api/v1/messages", talker=talker, limit=10).get("messages", [])\n')
new_head = ('    key = norm(text)\n    if not key:\n        return None\n'
            '    if not talker:\n'
            '        return VerifyUnknown("talker 未解析，无法回读")\n'
            '    while time.time() < deadline:\n'
            '        try:\n'
            '            msgs = api(cfg, "/api/v1/messages", talker=talker, limit=10).get("messages", [])\n'
            '        except Exception as exc:  # noqa: BLE001\n'
            '            log.warning("[wxui] 回读接口失败 talker=%s: %s: %s → 判定为未知，不重发",\n'
            '                        talker, type(exc).__name__, exc)\n'
            '            return VerifyUnknown(exc)\n')
if old_head in s:
    s = s.replace(old_head, new_head, 1)
else:
    print("MISS: verify 头部")

# 重试前的 precheck：Unknown 就停手，别再发一次
old_pre = ('                already = verify(cfg, talker, text, time.time() + cfg.get("precheck_timeout_s", 20),\n'
           '                                 since, t_start - 3)\n'
           '                if already:\n')
new_pre = ('                already = verify(cfg, talker, text, time.time() + cfg.get("precheck_timeout_s", 20),\n'
           '                                 since, t_start - 3)\n'
           '                if isinstance(already, VerifyUnknown):\n'
           '                    attempt_log.append({"attempt": attempt, "stage": "precheck_unknown",\n'
           '                                        "error": already.error})\n'
           '                    break\n'
           '                if already:\n')
n_pre = s.count(old_pre)
s = s.replace(old_pre, new_pre)

# ---------- 2) 本地台账 + send 包装 ----------
gate = '''def _gate_norm(text):
    return re.sub(r"\s+", "", (text or "")).lower()


def _gate_path():
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "logs", "wxui_sent_recent.json")


def _gate_load():
    try:
        with open(_gate_path(), encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def _gate_save(data):
    try:
        tmp = _gate_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, _gate_path())
    except Exception as exc:  # noqa: BLE001
        log.warning("[wxui] 去重台账写入失败: %s", exc)


def _gate_hit(cfg, target, text):
    body = _gate_norm(text)
    if not body:
        return None
    window = float(cfg.get("dedupe_window_s", 600))
    if len(body) < 8:
        window = min(window, 30.0)
    row = _gate_load().get("%s|%s" % (_gate_norm(target), body))
    if row and time.time() - float(row.get("ts") or 0) < window:
        return row
    return None


def _gate_mark(cfg, target, text, plan=None):
    body = _gate_norm(text)
    if not body:
        return
    now = time.time()
    data = _gate_load()
    data["%s|%s" % (_gate_norm(target), body)] = {
        "ts": now, "localId": (plan or {}).get("localId"), "target": target}
    data = {k: v for k, v in data.items() if now - float((v or {}).get("ts") or 0) < 7200}
    if len(data) > 400:
        for k in sorted(data, key=lambda k: float(data[k].get("ts") or 0))[:len(data) - 400]:
            data.pop(k, None)
    _gate_save(data)


def send(cfg, target, text, commit=False, do_ocr=True, assume_current=False, client=None):
    """发文字的对外入口：先过本地台账，再走 _send_impl。

    2026-11-18：回读一旦报错（talker 取错 / WeFlow 500），旧逻辑判「没送到」就重发，
    同一条「翻唱做好了」在对方那儿连收 6 条。台账不依赖回读，直接把重复拦在门外。
    """
    row = _gate_hit(cfg, target, text)
    if row:
        log.info("[wxui] ↺ 本地台账命中，跳过重复发送 %s（%.0fs 内已发过同样文本 localId=%s）",
                 target, time.time() - float(row.get("ts") or 0), row.get("localId"))
        return {"ok": True, "verified": True, "dedup_recent": True, "dedup_local": True,
                "localId": row.get("localId"), "attempts": []}
    plan = _send_impl(cfg, target, text, commit=commit, do_ocr=do_ocr,
                      assume_current=assume_current, client=client)
    try:
        if plan.get("ok") or plan.get("localId") or plan.get("attempts"):
            _gate_mark(cfg, target, text, plan)
    except Exception:  # noqa: BLE001
        pass
    return plan


'''
old_def = "def send(cfg, target, text, commit=False, do_ocr=True, assume_current=False, client=None):\n"
if old_def in s and "def _send_impl(" not in s:
    s = s.replace(old_def, gate + old_def.replace("def send(", "def _send_impl(", 1), 1)
else:
    print("MISS: send 定义（或已打过）")

if s == orig:
    print("nothing changed")
else:
    P.write_text(s, encoding="utf-8")
    print("patched: precheck=%d  backup=%s" % (n_pre, bak.name))
