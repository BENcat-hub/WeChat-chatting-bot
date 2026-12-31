"""情欲/熟练度/独处：让她有自己的欲望曲线，不必等他开口。"""

from __future__ import annotations

import asyncio
import json
import random
from copy import deepcopy
from math import isfinite
import re
import shutil
import time
import uuid
from datetime import datetime
from pathlib import Path

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.star import Context, Star, StarTools, register

try:
    from .plan_calendar import SHANGHAI, Schedule, parse as parse_plan_schedule
except ImportError:  
    from plan_calendar import SHANGHAI, Schedule, parse as parse_plan_schedule


INT_STRONG = re.compile(
    r"(爱爱|做爱|性爱|做一次|来一次|睡你|睡我|上你|干你|干我|"
    r"口交|口活|足交|插进来|插进|插我|舔我|含住|射在|射进|内射|"
    r"奶子|乳头|乳房|阴(唇|道|蒂)|小穴|龟头|鸡巴|肉棒|精液|淫水|"
    r"(?:下面|里面|腿间|我)湿了|(?:我|下面|下面那)硬了|脱光|光着身子)"
)



ACT_NOW = re.compile(
    r"(插|顶|抽|舔|含|吮|吸|摸|揉|捏|蹭|磨|夹|脱|掀|撩|撕|射|做|操|干|要你|骑|"
    r"坐上来|压|抱|亲|吻|进|湿了|硬了)"
)

BODY_ACHE = re.compile(r"(?:腿|腰|脖子|耳朵?|脚|肩)(?:有点|很|好)?(?:酸|疼|痛|累|冷|麻|僵)")

EUPH_RE = re.compile(r"(要不要那个|那个(事|吗|吧)|来一次|做一次|做点别的|熟练|上次那样|挑一件|穿给我看|穿给你看|回家看)")


INT_SOFT = re.compile(
    r"(抱(?!歉)|亲(?!自|戚)|吻|摸|舔|床上|床边|被窝|腿间|腰上|胸口|脖子|耳根|耳边|"
    r"贴着(?!墙)|压着|蹭|丝袜|白丝|黑丝|内裤|胸罩|裸)"
)
ACTS = {
    "fellatio": re.compile(r"(口交|口活|给我口|含(住|进|着)|用嘴|吞吐)"),
    "cunnilingus": re.compile(r"(舔(我|她|下面|穴)|口她|吃她)"),
    "cowgirl": re.compile(r"(骑|女上|跨坐)"),
    "missionary": re.compile(r"(传教士|正常位|正面插)"),
    "from_behind": re.compile(r"(后入|从后面|背对着)"),
    "handjob": re.compile(r"(手活|手撸|撸管|用手(帮|弄|撸)|帮我撸|撸(一|两|几)?(下|次|发|把)|撸出来)"),
    "footjob": re.compile(r"(足交|脚心|脚趾|用脚|脚上(弄|夹|蹭))"),
    "anal": re.compile(r"(肛交|走后门|插后面|弄后面|后面那|屁股里|后庭)"),
    "titjob": re.compile(r"(乳交|胸交|用胸|夹在胸|乳推|胸推|胸前夹)"),
    "thighjob": re.compile(r"(腿交|大腿根|大腿内侧|腿缝|腿间|用腿(夹|磨|蹭)|夹着腿)"),
    "kiss": re.compile(r"(亲|吻)"),
}

ACT_CN = {
    "fellatio": "口交",
    "cunnilingus": "舔穴",
    "cowgirl": "女上",
    "missionary": "传教士",
    "from_behind": "后入",
    "handjob": "手活",
    "footjob": "足交",
    "anal": "肛交",
    "titjob": "乳交",
    "thighjob": "腿交",
    "kiss": "亲吻",
}





SEX_KNOWLEDGE = {
    "fellatio": [
        ("别一上来就猛", "先用手扶着柱身，嘴唇只包住前端，舌尖绕着冠状沟打圈，等它自己涨起来再往里含。"),
        ("牙齿是最大的错", "嘴唇盖住牙齿，舌头垫在下侧；含到深处时下巴往前送，别用牙蹭。"),
        ("节奏比深度重要", "含到一半退出来，用舌尖顶那个小孔，再整根吞回去——快慢交替，他才会有反应。"),
        ("手和嘴一起用", "吞咽时手在根部转着撸，嘴够不到的地方交给手，两头同时给。"),
    ],
    "cunnilingus": [
        ("先别碰最敏感的地方", "从大腿内侧往上舔，隔着一段距离吹气，让她自己往前凑。"),
        ("舌头要平", "整片舌面压上去慢慢碾，比用舌尖戳更能堆起来。"),
        ("找到那颗再固定", "找到阴蒂后用舌尖小幅度快速拨，别换位置——换了就得重新堆。"),
        ("手指可以在里面", "指腹贴着前壁轻轻按压，和舌头的节奏错开半拍。"),
    ],
    "cowgirl": [
        ("她自己掌握深浅", "让她跪坐着往下沉，脚掌踩稳，用手撑着他的胸口控制角度。"),
        ("前后磨比上下稳", "上下容易滑出来，改成贴着前后磨，敏感点一直蹭得到。"),
        ("上半身别僵着", "腰塌下去、胸往前送，角度会更贴，也更好看。"),
    ],
    "missionary": [
        ("垫个枕头", "腰下垫高一点，进入的角度会往上，更容易碰到里面那处。"),
        ("腿别只是张开", "一条腿架上他肩膀、另一条放下，错开的角度更深。"),
        ("贴着不动也有用", "整根埋进去，只小幅度碾磨，比抽出来再插进去更磨人。"),
    ],
    "from_behind": [
        ("腰要塌下去", "上半身压低、腰塌下去，屁股抬高，角度才是往上挑的。"),
        ("抓的地方有讲究", "一手扶腰一手按住肩，别只抓着头发——腰更好借力。"),
        ("慢进快出", "进去的时候慢，退出来的时候快，节奏反着来更容易到。"),
    ],
    "handjob": [
        ("润滑不能省", "干的会疼，用指腹蘸着润滑贴着柱身滑，别攥太紧。"),
        ("手心包住头部", "整个手心盖住前端打圈，比上下撸更快。"),
        ("快到时放慢", "他要到的时候停一下，用拇指压住根部，缓两秒再继续。"),
    ],
    "footjob": [
        ("脚心比脚趾好用", "两只脚心夹住柱身上下磨，脚趾轻轻蜷起来勾住。"),
        ("涂点东西", "丝袜或者润滑都行，干磨会涩。"),
        ("让他看着", "腿抬起来、脚背绷直，视觉上比触感更快。"),
    ],
    "anal": [
        ("慢是唯一的办法", "先用手指和润滑一点点开，等她自己放松了再进。"),
        ("方向朝肚脐", "不是直着往里，是稍微往前上方压。"),
        ("别急着动", "整根进去之后先停住，等她呼吸匀了再小幅动。"),
    ],
    "titjob": [
        ("先涂润滑", "乳沟里涂开，两只手从外侧往中间挤，别只顾着夹。"),
        ("舌头能帮上忙", "含到前端的时候舌头顺着顶一下，比单纯夹着更有效。"),
        ("让她低头看", "下巴收起来看着，视觉和触感一起给。"),
    ],
    "thighjob": [
        ("腿根比膝盖软", "让他贴着大腿根部蹭，两条腿并紧，用手按住。"),
        ("走神的那一下最磨人", "蹭到最里面时腿会不自觉收紧，别忍着。"),
        ("配点润滑", "皮肤干磨会红，抹一点顺很多。"),
    ],
    "kiss": [
        ("别急着伸舌头", "先只用嘴唇碰，等他先动。"),
        ("手要放着", "一只手搭在颈侧，拇指蹭耳后，比乱摸有用。"),
        ("停一下再继续", "退开半寸看他一眼，再贴回去——节奏就出来了。"),
    ],
}


def act_level(count: int, study: int = 0) -> int:
    """更多说明见学习包 README。"""
    return max(1, min(10, 1 + (int(count or 0) + int(study or 0) // 2) // 3))
JEALOUS_RE = re.compile(
    r"(别的女生|其他女生|前任|前女友|相亲|加微信|"
    r"她穿(?:得|的(?:裙子|衣服|衬衫|那件))|她长得|"
    r"(?:女)?同事.{0,12}(好看|漂亮|短裙|裙子|身材|可爱|化妆|香|穿得))"
)
SOLO_TRACE = "纸巾团在床头、床单上一小块深色、屋里还没散的味道"
try:
    from data.plugins.astrbot_plugin_emotion_core.prompt_mood import capture as _prompt_mood, emitted as _mood_emitted, mark_emitted as _mark_mood_emitted
except ImportError:
    def _prompt_mood(*args, **kwargs): return None
    def _mood_emitted(*args): return False
    def _mark_mood_emitted(*args): pass

MOODS = ("shy", "bold", "tease", "tender", "sulk")
MOOD_CN = {"calm":"平静","soft":"放松","needy":"黏人","proud":"得意","shy": "有点害羞", "bold": "很主动", "tease": "想逗你", "tender": "黏人", "sulk": "有点吃醋"}

def skill_tier(skill: int) -> str:
    """熟练度翻成能执行的行为——光给数字模型不会照做。"""
    if skill <= 2:
        return "还生涩：需要他引，自己不太敢先动；被问到会先小声确认，动作偏笨、会停顿。"
    if skill <= 4:
        return "刚上手：知道该怎么配合了，他给个方向就能跟上，但还不会自己变花样。"
    if skill <= 6:
        return "熟练：能自己找角度、知道他要多久、会在中途换节奏；嘴上还会留一点慌。"
    if skill <= 8:
        return "很熟：会主动提要求、会撩、会把他按住不放；知道哪一下他会抖，会故意停在那里。"
    return "彻底熟透：能预判他的反应，先一步做到；该慢的时候慢、该狠的时候狠，不问他也能对上。"


DESIRE_BLOCK = """【她自己的状态】
欲望：{arousal}/100（{arousal_cn}）。高潮进度：{climax}/100（{climax_cn}）。{legacy_mood}熟练度：{skill}/10。
{current_mood}{extra}"""

PAIN_RE = re.compile(
    r"((?:好|有(?:点)?|很|太|弄|插|碰|顶)疼|疼(?:吗|了|死)|痛(?:吗|了)|不舒服|"
    r"别碰那|裂了|受不了了?[，,]?\s*停)"
)

INITIATE_PROMPT = """他没说话，你在家里，想他了。

写一条你主动发给他的消息：1-2 句，第一人称，像平常打字那样。
可以提你正在做什么、身上什么感觉、想要他做什么——但不要写成旁白，不要括号动作，不要解释。
"""

SOLO_PROMPT = """你在自己的房间里，他不在家。
按你现在的状态写一段独处：可以是想起他、可以是自己动手，2-4 句，第一人称，具体一点，
不要解释，不要提模型、设定、程序，也不要问问题。"""


def _number(value, default=0.0):
    if isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return number if isfinite(number) and abs(number) <= 2**53 else default


def _rows(value):
    return value if isinstance(value, list) else []


def _label(value, limit=64):
    text = " ".join(value.split()) if isinstance(value, str) else ""
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _bar10(v: float, width: int = 10) -> str:
    n = round(max(0, min(100, _number(v))) * width / 100)
    return "█" * n + "░" * (width - n)


def _cn_arousal(v: float) -> str:
    if v < 20:
        return "没什么想法"
    if v < 45:
        return "有点想他"
    if v < 70:
        return "身上发烫"
    if v < 88:
        return "忍不太住"
    return "快撑不住了"


def _cn_climax(v: float) -> str:
    """高潮进度不是欲望：它只在真的被碰到时往上走，所以刻度要更具体。"""
    if v < 20:
        return "还早"
    if v < 50:
        return "有点感觉"
    if v < 75:
        return "堆起来了"
    if v < 90:
        return "快到边上"
    return "再碰一下就要到了"


def _ago_text(stamp: float) -> str:
    """更多说明见学习包 README。"""
    if stamp <= 0:
        return "还没有过"
    gap = max(0.0, time.time() - stamp)
    if gap < 90:
        return "刚刚"
    if gap < 3600:
        return f"{int(gap // 60)} 分钟前"
    if gap < 86400:
        return f"{gap / 3600:.1f} 小时前"
    return f"{int(gap // 86400)} 天前"


@register("astrbot_plugin_desire", "移动助手", "欲望曲线、熟练度、独处", "0.3.0")
class Desire(Star):
    def __init__(self, context: Context, config: dict | None = None):
        super().__init__(context)
        self.config = config or {}
        self.state_path = Path(StarTools.get_data_dir()) / "state.json"
        self.world_path = Path(StarTools.get_data_dir("astrbot_plugin_world")) / "state.json"
        self.state: dict[str, dict] = self._load()
        self.private_dir = self.state_path.parent / "private_photos"
        self.private_index_path = self.state_path.parent / "private_photos.json"
        self._world_cache: tuple[float, dict] = (0.0, {})
        self._task: asyncio.Task | None = None
        self._plan_task: asyncio.Task | None = None

    
    def _load(self) -> dict:
        try:
            data = json.loads(self.state_path.read_text("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save(self) -> bool:
        try:
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.state_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=1), "utf-8")
            tmp.replace(self.state_path)
            try:
                self._mt = self.state_path.stat().st_mtime
            except OSError:
                pass
        except Exception as exc:  # noqa: BLE001
            logger.warning("Desire save failed: %s", exc)
            return False
        return True

    
    def _load_private(self) -> dict:
        try:
            data = json.loads(self.private_index_path.read_text("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:  # noqa: BLE001
            return {}

    def _save_private(self, data: dict) -> None:
        self.private_index_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.private_index_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
        tmp.replace(self.private_index_path)

    def add_private_photo(self, umo: str, image_path: str, title: str, meta: dict | None = None) -> dict | None:
        """由 purge 出图后调用：复制进 desire 的私密图库，返回记录。"""
        src = Path(image_path)
        if not src.exists() or not src.is_file():
            logger.warning("Desire private photo missing: %s", image_path)
            return None
        self.private_dir.mkdir(parents=True, exist_ok=True)
        suffix = src.suffix.lower() if src.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") else ".png"
        name = f"{int(time.time())}_{uuid.uuid4().hex[:6]}{suffix}"
        dst = self.private_dir / name
        shutil.copy2(src, dst)
        data = self._load_private()
        items = data.get(umo)
        if not isinstance(items, list):
            items = []
        rec = {
            "id": uuid.uuid4().hex[:8],
            "title": str(title or "私密照")[:80],
            "file": name,
            "created": time.time(),
            "meta": meta if isinstance(meta, dict) else {},
        }
        items.append(rec)
        data[umo] = items[-200:]
        all_items = data.get("_all")
        if not isinstance(all_items, list):
            all_items = []
        all_items.append(rec)
        data["_all"] = all_items[-200:]
        self._save_private(data)
        return rec

    def private_items(self, umo: str) -> list[dict]:
        data = self._load_private()
        
        return [rec for rec in reversed(_rows(data.get(umo))) if isinstance(rec, dict)]

    def private_path(self, rec: dict) -> Path | None:
        filename = rec.get("file")
        if not isinstance(filename, str) or not filename or Path(filename).name != filename:
            return None
        try:
            root = self.private_dir.resolve()
            path = (root / filename).resolve()
            return path if path.parent == root and path.is_file() else None
        except (OSError, ValueError, RuntimeError):
            return None

    def _maybe_reload(self) -> None:
        """我手工改 state.json、或者别的进程写了，都能读到新值。"""
        try:
            mtime = self.state_path.stat().st_mtime
        except OSError:
            return
        if mtime <= float(getattr(self, "_mt", 0.0)) + 1e-6:
            return
        try:
            data = json.loads(self.state_path.read_text("utf-8"))
            if not isinstance(data, dict):
                return
            self.state = data
            self._mt = mtime
        except Exception:  # noqa: BLE001
            pass

    
    PLAN_ACTION = re.compile(
        r"^(?:[#＃]?(\d+)\s*改到\s*(.+)|"
        r"(确认|取消|继续|开始|完成)\s*[#＃]?(\d+)|给约定\s*[#＃]?(\d+)\s*拍一张)[。！]?$"
    )
    PLAN_DRAFT = re.compile(
        r"^(?:约定[：:\s]|(?:等|待)我(?:回家|回来|到家)(?:再|之后|以后)|"
        r"(?:今晚|今天|明晚|明天|后天)(?![^。！？]{0,25}(?:我跟|我和|同事|他们|她们))"
        r"[^。！？]{0,90}(?:一起|拍(?:张|一张)?照|碰面|见面))"
    )
    PLAN_ROOMS = ("卧室", "客厅", "厨房", "浴室", "阳台", "玄关")
    PLAN_STATUS = {
        "draft": "待确认", "pending": "待准备", "blocked": "阻塞",
        "ready": "可开始", "missed": "已错过", "cancelled": "已取消", "done": "已完成",
    }

    PLAN_RETURN = re.compile(r"(?:等|待)我(?:回家|回来|到家)")
    PLAN_CLOCK = re.compile(
        r"(后天|明天|明晚|今天|今晚)?\s*(上午|早上|中午|下午|晚上)?\s*"
        r"([0-9]{1,2}|[零〇一二两三四五六七八九十]{1,3})(?:[:：]([0-9]{2})|点(半|[0-9]{1,2}分?)?)"
    )

    @classmethod
    def _plan_schedule(cls, text: str, now: float, *, whole: bool = False) -> Schedule:
        schedule = parse_plan_schedule(text, now, whole=whole)
        if schedule.trigger == "time" and cls._agenda_stamp(schedule.due) is None:
            return Schedule(issue="invalid")
        return schedule

    @classmethod
    def _plan_trigger(cls, text: str, now: float) -> tuple[str, float]:
        schedule = cls._plan_schedule(text, now)
        return schedule.trigger, schedule.due

    @staticmethod
    def _plan_time_tip(issue: str) -> str:
        prefix = "这个时间已经过去。" if issue == "past" else "还不能确定唯一的时间。"
        return prefix + "请写一个未来时间（北京时间，格式为 YYYY-MM-DD HH:MM），或单独写「等我回家」。"

    def _plans(self, st: dict) -> list[dict]:
        rows = st.setdefault("promises", [])
        for item in _rows(rows):
            if not isinstance(item, dict) or "status" in item:
                continue
            item.update(status="done" if item.get("done") else "draft", trigger="time",
                        reminder="", legacy=True)
        return [item for item in _rows(rows) if isinstance(item, dict)]

    def _plan_when(self, item: dict) -> str:
        due = _number(item.get("due"))
        if due:
            try:
                target = datetime.fromtimestamp(due, SHANGHAI)
                year = datetime.fromtimestamp(time.time(), SHANGHAI).year
                when = target.strftime("%m-%d %H:%M" if target.year == year else "%Y-%m-%d %H:%M")
                return f"回家后（{when}）" if item.get("trigger") == "return" else when
            except (OSError, OverflowError, ValueError):
                pass
        return "回家后" if item.get("trigger") == "return" else "待定"

    @staticmethod
    def _plan_activity(item: dict) -> str:
        raw = item.get("text")
        if not isinstance(raw, str):
            return "约定事项"
        safe = re.sub(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", " ", raw)
        safe = _label(safe, 160).replace("｜", "∣").replace("「", "『").replace("」", "』")
        if not safe:
            return "约定事项"
        
        
        clock = Desire.PLAN_CLOCK.match(safe)
        returned = Desire.PLAN_RETURN.match(safe)
        if returned:
            detail = re.sub(r"^(?:再|之后|以后)", "", safe[returned.end():]).lstrip(" ，,；;：:")
        elif clock and (
            clock[1] or clock[2] or re.match(r"(?:[ ，,；;：:]|在|到|去|一起|再|就)", safe[clock.end():])
        ):
            detail = safe[clock.end():].lstrip(" ，,；;：:")
        else:
            detail = ""
        if detail:
            return f"事项：「{_label(detail, 106)}」"
        return f"原约内容（时间以当前安排为准）：「{_label(safe, 106)}」"

    @staticmethod
    def _plan_revision(item: dict) -> int:
        value = item.get("plan_revision")
        return value if type(value) is int and 0 <= value < 2**53 else 0

    def _retime_plan(self, item: dict, trigger: str, due: float, now: float) -> bool:
        """True when accepted, including an exact repeated edit. Failed write rolls back."""
        if (item.get("trigger"), _number(item.get("due"))) == (trigger, due):
            return True
        previous = item.copy()
        item.update(trigger=trigger, due=due, plan_revision=self._plan_revision(item)+1,
                    prepared=False, blocked="", started=False, reminder="",
                    confirmed_at=now, status="draft" if item.get("status") == "draft" else "pending")
        item.pop("reminder_attempt", None)
        if self._save():
            return True
        item.clear()
        item.update(previous)
        return False

    def _plan_description(self, item: dict) -> str:
        status = _label(item.get("status"))
        phase = "已开始" if status == "ready" and item.get("started") else self.PLAN_STATUS.get(status, "状态未知")
        fields = [f"当前安排：{self._plan_when(item)}", phase, self._plan_activity(item),
                  item.get("room"), item.get("outfit"), item.get("blocked")]
        reminder = {"sent": "已提醒", "failed": "提醒失败", "attempted": "提醒结果未知"}.get(_label(item.get("reminder")))
        number = item.get("id")
        ident = str(number) if type(number) is int and 0 < number <= 2**53 else _label(number, 20)
        return f'#{ident or "?"} ' + "｜".join(t for x in (*fields, reminder) if (t := _label(x, 160)))

    def _plan_command(self, umo: str, text: str) -> tuple[str, int | None]:
        now = time.time()
        action = self.PLAN_ACTION.fullmatch(text)
        bad_action = re.match(r"^(?:(?:确认|取消|继续|开始|完成|给约定)\s*|[#＃]?\d+\s*改到)", text)
        body = ""
        schedule = Schedule()
        is_clear = text in ("清", "清空", "clear")
        if action and action[1] is not None:
            schedule = self._plan_schedule(action[2], now, whole=True)
        elif not action and bad_action:
            return "请带上约定编号。用 /承诺 查看。改期示例：「1 改到明晚八点」。", None
        elif text and not action and not is_clear:
            body = re.sub(r"^(?:约定[：:\s]*|加\s*|add\s+)", "", text).strip()
            if not body:
                return "说清楚约定内容和时间，例如「约定：明晚八点在客厅拍照」。", None
            schedule = self._plan_schedule(body, now)
        if schedule.issue:
            return self._plan_time_tip(schedule.issue), None

        self._maybe_reload()
        st = self._st(umo)
        items = self._plans(st)
        if not text:
            return self._promise_status(st), None
        if is_clear:
            for item in items:
                if item["status"] not in ("done", "cancelled"):
                    item.update(status="cancelled", blocked="")
            self._save()
            return "未完成的约定已取消。", None
        if action:
            move_id, _, verb, action_id, photo_id = action.groups()
            item = next((p for p in items if str(p.get("id")) == (move_id or action_id or photo_id)), None)
            if not item:
                return "没找到这条约定。用 /承诺 查看编号。", None
            status = item["status"]
            if photo_id:
                return ("", int(photo_id)) if status == "ready" else ("约定还未到可开始状态。", None)
            if status in ("done", "cancelled"):
                return self._plan_description(item), None
            if move_id:
                if not self._retime_plan(item, schedule.trigger, schedule.due, now):
                    return "改期没保存，原约定仍有效。", None
                return self._plan_description(item), None
            elif verb == "确认" and status == "draft":
                if not item.get("trigger") or (item["trigger"] == "time" and float(item.get("due") or 0) <= now):
                    return f'这条约定需要新时间。用「{item["id"]} 改到明晚八点」。', None
                item.update(status="pending", confirmed_at=now)
            elif verb == "取消":
                item.update(status="cancelled", blocked="")
            elif verb == "继续" and status in ("missed", "blocked"):
                if not self._retime_plan(item, "time", now, now):
                    return "改期没保存，原约定仍有效。", None
                return self._plan_description(item), None
            elif verb in ("开始", "继续") and status == "ready":
                item["started"] = True
            elif verb == "完成" and status == "ready":
                item.update(status="done", done=True, done_at=now)
            self._save()
            return self._plan_description(item), None

        trigger, due = schedule.trigger, schedule.due
        room = next((room for room in self.PLAN_ROOMS if f"在{room}" in body or f"去{room}" in body), "")
        clothes = re.search(r"(?:穿上|换上|穿)([^，。！？；、\n]{1,24})", body)
        outfit = clothes.group(1).strip(" \t「」『』“”") if clothes else ""
        duplicate = next((p for p in items if p["status"] == "draft" and p.get("text") == body[:160]), None)
        if duplicate:
            return self._plan_description(duplicate), None
        next_id = max(int(st.get("next_plan_id") or 1), max((int(p.get("id") or 0) for p in items if not p.get("legacy")), default=0) + 1)
        st["next_plan_id"] = next_id + 1
        item = dict(id=next_id, text=body[:160], label=body[:30], made=now,
                    room=room, outfit=outfit, due=due, trigger=trigger, status="draft", reminder="", plan_revision=0)
        st.setdefault("promises", []).append(item)
        self._save()
        tip = f"回复「确认 {next_id}」。" if trigger else f"什么时候开始？回复「{next_id} 改到明晚八点」。"
        return f"{self._plan_description(item)}\n{tip}", None

    def _plan_plugin(self, name: str):
        star = self.context.get_registered_star(name)
        return star.star_cls if star and star.activated else None

    def _plan_peer(self, umo: str, name: str):
        try:
            if hasattr(self.context, "get_config"):
                settings = self.context.get_config(umo)
                names = settings.get("plugin_set", ["*"]) if isinstance(settings, dict) else None
                if (not isinstance(names, list) or any(not isinstance(n, str) or not n.strip() for n in names)
                        or (names != ["*"] and name not in names)):
                    return None
            peer = self._plan_plugin(name)
            return None if getattr(peer, "config", {}).get("enabled", True) is False else peer
        except Exception:
            return None

    @staticmethod
    def _plan_issue(world, umo, plan, *, for_photo=False):
        
        readiness = getattr(world, "plan_readiness", None)
        if not callable(readiness):
            return "世界插件暂不可用"
        try:
            issue = readiness(umo, plan.get("room", ""), plan.get("outfit", ""), for_photo=for_photo)
            return issue if isinstance(issue, str) else "世界状态暂不可用"
        except Exception:
            return "世界状态暂不可用"

    def _advance_plans(self, umo: str, st: dict, now: float) -> None:
        relevant = [p for p in self._plans(st) if p["status"] in ("pending", "blocked", "ready")]
        if not relevant:
            return
        world = self._plan_peer(umo, "astrbot_plugin_world")
        presence = {}
        if any(p.get("trigger") == "return" and not p.get("due") for p in relevant):
            try:
                presence = world.plan_return_presence(umo)
            except Exception:
                pass
        if not isinstance(presence, dict):
            presence = {}
        changed = False
        for plan in relevant:
            due = _number(plan.get("due"))
            if plan.get("trigger") == "return" and not due:
                returned = _number(presence.get("since"))
                if presence.get("at_home") is not True or not _number(plan.get("confirmed_at")) < returned <= now:
                    continue
                plan["due"] = due = returned
                changed = True
            if not due or now < due - 600:
                continue
            previous = plan.copy()
            if plan.get("trigger") == "time" and now >= due + 1800 and not plan.get("started"):
                plan.update(status="missed", blocked="")
            elif (not plan.get("prepared") or (
                    not plan.get("started") and now >= due
                    and (plan["status"] != "ready" or now < due + 1800))):
                
                
                issue = self._plan_issue(world, umo, plan)
                plan.update(prepared=not issue, blocked=issue,
                            status="blocked" if issue else ("ready" if now >= due else "pending"))
            elif now >= due:
                plan["status"] = "ready"
            changed |= plan != previous
        if changed:
            self._save()

    @staticmethod
    def _agenda_stamp(value):
        
        if type(value) in (int, float) and 946684800 <= value <= 4102444800:
            return value
        return None

    def plan_agenda(self, umo: str, *, now: float | None = None) -> list[dict] | None:
        """Compact, read-only view of this session's already recorded plan transitions."""
        if not self._allowed(umo):
            return None
        clock = self._agenda_stamp(time.time() if now is None else now)
        if clock is None:
            raise ValueError("agenda clock unavailable")
        if not isinstance(self.state, dict):
            raise ValueError("agenda state unavailable")
        if umo not in self.state:
            return []
        record = self.state[umo]
        if not isinstance(record, dict):
            raise ValueError("agenda state unavailable")
        raw = record.get("promises", [])
        if not isinstance(raw, list):
            raise ValueError("agenda state unavailable")

        
        seen, duplicates = set(), set()
        for row in raw:
            pid = row.get("id") if isinstance(row, dict) else None
            if type(pid) is int and 0 < pid < 2**53:
                if pid in seen:
                    duplicates.add(pid)
                seen.add(pid)
        choices = {}
        for row in raw:
            if not isinstance(row, dict) or row.get("legacy"):
                continue
            pid, status, trigger = (row.get(k) for k in ("id", "status", "trigger"))
            if type(pid) is not int or pid not in seen or pid in duplicates or trigger not in ("time", "return"):
                continue
            made = self._agenda_stamp(row.get("made"))
            confirmed = self._agenda_stamp(row.get("confirmed_at"))
            if made is None or confirmed is None or not made <= confirmed <= clock:
                continue

            raw_due = row.get("due")
            due = self._agenda_stamp(raw_due)
            bucket = state = ""
            if (status == "ready" and row.get("prepared") is True and not row.get("blocked")
                and due is not None and confirmed <= due <= clock):
                
                
                age = clock - due
                started = row.get("started", False)
                if started is True and age < 86400:
                    bucket, state, rank = "current", "active", (0, -due)
                elif started is False and age < 1800:
                    bucket, state, rank = "current", "ready", (1, -due)
            elif status == "pending" and not row.get("blocked") and row.get("started", False) is False:
                if trigger == "time" and due is not None and due > clock:
                    bucket, state, rank = "future", "upcoming", (0, due)
                elif trigger == "return" and (raw_due is None or (
                        type(raw_due) in (int, float) and raw_due == 0)):
                    bucket, state, rank = "future", "upcoming", (1, confirmed)
            elif status == "done" and row.get("done") is True and due is not None:
                completed = self._agenda_stamp(row.get("done_at"))
                if completed is not None and confirmed <= due <= completed <= clock and clock-completed < 7*86400:
                    bucket, state, rank = "done", "done", (-completed,)

            if not bucket:
                continue
            room = row.get("room")
            item = {"id": pid, "state": state, "trigger": trigger, "due": due,
                    "room": room if room in self.PLAN_ROOMS else None}
            key = (*rank, pid)
            if bucket not in choices or key < choices[bucket][0]:
                choices[bucket] = (key, item)
        return [choices[key][1] for key in ("current", "future", "done") if key in choices]

    def _plan_scheduler_enabled(self) -> bool:
        config = getattr(self, "config", None)
        return isinstance(config, dict) and config.get("enabled", True) is True

    def _plan_scheduler_admitted(self, umo: str) -> bool:
        """Background work requires current, exact-session admission."""
        if not self._plan_scheduler_enabled() or not isinstance(umo, str) or not umo.strip():
            return False
        try:
            if self._allowed(umo) is not True:
                return False
            settings = self.context.get_config(umo)
            names = settings.get("plugin_set") if isinstance(settings, dict) else None
            return (isinstance(names, list)
                    and all(isinstance(name, str) and name and name == name.strip() for name in names)
                    and (names == ["*"] or "*" not in names and "astrbot_plugin_desire" in names))
        except Exception:
            return False

    def plan_reminder(self, umo: str, now: float, *, authorize=None) -> tuple[int, str, str] | None:
        if not self._plan_scheduler_admitted(umo) or self._in_quiet_hours(now):
            return None
        self._maybe_reload()
        st = self.state.get(umo)
        if not isinstance(st, dict):
            return None
        
        
        for plan in _rows(st.get("promises")):
            if not isinstance(plan, dict):
                continue
            due = _number(plan.get("due"))
            pid = plan.get("id")
            if type(pid) is not int or not 0 < pid <= 2**53:
                continue
            if due <= 0 or plan.get("trigger") not in ("return","time") or plan.get("status") != "ready" or plan.get("started") or plan.get("reminder") or not 0 <= now - due < 1800:
                continue
            if now - _number(st.get("last_active")) < 60:
                return None
            if not self._plan_scheduler_admitted(umo) or (authorize is not None and authorize() is not True):
                return None
            previous = plan.copy()
            ticket = uuid.uuid4().hex
            plan.update(reminder="attempted", reminder_attempt={
                "ticket": ticket, "revision": self._plan_revision(plan),
                "trigger": plan.get("trigger"), "due": due,
            })
            if self._save():
                return pid, ticket, f"当前安排：{self._plan_when(plan)} · {self._plan_activity(plan)}"
            plan.clear()
            plan.update(previous)
            return None
        return None

    def plan_reminder_result(self, umo: str, plan_id: int, sent: bool, *, ticket: str = "") -> bool:
        if type(plan_id) is not int or not isinstance(ticket, str) or len(ticket) != 32 or not self._allowed(umo):
            return False
        self._maybe_reload()
        state = self.state.get(umo)
        if not isinstance(state, dict):
            return False
        for plan in _rows(state.get("promises")):
            if not isinstance(plan, dict) or plan.get("id") != plan_id or plan.get("status") != "ready":
                continue
            attempt = plan.get("reminder_attempt")
            if (plan.get("reminder") != "attempted" or not isinstance(attempt, dict)
                    or attempt.get("ticket") != ticket or attempt.get("revision") != self._plan_revision(plan)
                    or attempt.get("trigger") != plan.get("trigger") or attempt.get("due") != _number(plan.get("due"))):
                return False
            plan["reminder"] = "sent" if sent else "failed"
            if self._save():
                return True
            plan["reminder"] = "attempted"
            return False
        return False

    def mark_plan_started(self, umo: str, plan_id: int) -> None:
        for plan in self._plans(self._st(umo)):
            if plan.get("id") == plan_id and plan["status"] == "ready":
                plan["started"] = True
                self._save()
                break

    async def _plan_reply(self, event: AstrMessageEvent, raw: str) -> str:
        umo = event.unified_msg_origin
        result, photo = self._plan_command(umo, raw)
        if photo is None:
            return result
        purge = self._plan_peer(umo, "astrbot_plugin_purge")
        if not callable(getattr(purge, "request_plan_photo", None)):
            return "拍照插件暂不可用。"
        plan = next(p for p in self._plans(self._st(umo)) if p["id"] == photo)
        world = self._plan_peer(umo, "astrbot_plugin_world")
        issue = self._plan_issue(world, umo, plan, for_photo=True)
        if issue:
            return issue
        result = purge.request_plan_photo(event)
        if result is None:
            return "当前会话无法排队拍照。"
        self.mark_plan_started(umo, photo)
        return f"约定 #{photo} 的照片已排队，任务 #{result}。"

    def _promise_line(self, st: dict) -> str:
        ready = [p for p in self._plans(st) if p["status"] in ("ready", "pending") and p.get("prepared")]
        if not ready:
            return ""
        return "\n【已确认的约定】" + "；".join(self._plan_description(p) for p in ready[:3])

    def _purge_scene_on(self, umo: str) -> bool:
        """purge 判过这一轮是 explicit 且还没过多久。"""
        try:
            path = Path(StarTools.get_data_dir("astrbot_plugin_purge")) / "intent_state.json"
            d = json.loads(path.read_text("utf-8"))
            if not isinstance(d, dict):
                return False
            st = d.get(umo) or d
            scene = str(st.get("scene") or "")
            ts = float(st.get("ts") or 0)
            if scene != "explicit":
                return False
            return (time.time() - ts) <= self._fnum("scene_fresh_seconds", 900)
        except Exception:  # noqa: BLE001
            return False

    def _scene_fresh(self, umo: str) -> bool:
        path = self.world_path.parent.parent / "astrbot_plugin_purge" / "scene_log.json"
        try:
            data = json.loads(path.read_text("utf-8"))
        except Exception:  # noqa: BLE001
            return False
        rows = data.get(umo) if isinstance(data, dict) else None
        if not isinstance(rows, list) or not rows:
            return False
        try:
            ts = float(rows[-1].get("ts") or 0)
        except (TypeError, ValueError, AttributeError, OverflowError):
            return False
        window = self._fnum("scene_window_minutes", 360) * 60
        return 0 <= time.time() - ts <= window

    def _world(self) -> dict:
        try:
            mtime = self.world_path.stat().st_mtime
        except OSError:
            return {}
        if mtime != self._world_cache[0]:
            try:
                self._world_cache = (mtime, json.loads(self.world_path.read_text("utf-8")))
            except Exception:
                return {}
        return self._world_cache[1]

    def _fnum(self, key: str, default: float) -> float:
        return _number(self.config.get(key), default)

    def _allowed(self, umo: str) -> bool:
        if not self.config.get("enabled", True):
            return False
        pats = self.config.get("sessions") or []
        if not pats:
            return True
        from fnmatch import fnmatch

        return any(umo == p or fnmatch(umo, p) for p in pats)

    def _st(self, umo: str, *, snapshot: bool = False) -> dict:
        st = self.state.get(umo)
        if not isinstance(st, dict):
            st = {}
        elif snapshot:
            st = deepcopy(st)
        st.setdefault("arousal", self._fnum("base_arousal", 18))
        st.setdefault("xp", {})
        st.setdefault("study", {})
        st.setdefault("total", 0)
        st.setdefault("mood", "tender")
        st.setdefault("mood_at", 0.0)
        st.setdefault("last_intimate", 0.0)
        st.setdefault("solo", [])
        st.setdefault("last_solo", 0.0)
        st.setdefault("updated", time.time())
        st.setdefault("at_home", True)
        st.setdefault("shyness", 55.0)
        st.setdefault("boldness", 35.0)
        st.setdefault("jealousy", 0.0)
        st.setdefault("aftercare_until", 0.0)
        st.setdefault("traces", [])
        st.setdefault("climaxes", 0)
        st.setdefault("last_climax_at", 0.0)
        st.setdefault("initiates", [])
        st.setdefault("last_initiate", 0.0)
        st.setdefault("last_active", 0.0)
        
        st.setdefault("climax_progress", 0.0)
        st.setdefault("climax_progress_at", 0.0)
        if not snapshot:
            today = time.strftime("%Y-%m-%d")
            daily = st.get("daily")
            if not isinstance(daily,dict): daily = st["daily"] = {}
            daily.setdefault(today,0)
            self.state[umo] = st
        return st

    
    def _tick_state(self, umo: str, text: str = "", persist: bool = True, round_id: str = "", *, unified=...) -> dict:
        previous=self.state.get(umo)
        saved={k:previous[k] for k in ("mood","mood_at") if isinstance(previous,dict) and k in previous}
        if unified is ...:unified=self._emotion_view(umo)
        if not unified:return self._tick_legacy_state(umo,text,persist,round_id)
        value=self._tick_legacy_state(umo,text,False,round_id) if not persist else self._tick_legacy_state(umo,text,True,round_id,keep_mood=saved)
        return dict(value,mood=unified["mood"],mood_at=unified["mood_at"]) if not persist else value

    def _save_mood_safe(self,st,saved):
        if saved is not None:
            for k in ("mood","mood_at"):
                if k in saved:st[k]=saved[k]
                else:st.pop(k,None)
        self._save()

    def _tick_legacy_state(self, umo: str, text: str = "", persist: bool = True, round_id: str = "", keep_mood=None) -> dict:
        self._maybe_reload()
        st = self._st(umo, snapshot=not persist)
        text = (text or "").strip()
        now = time.time()
        worlds = self._world()
        world = worlds.get(umo) if isinstance(worlds, dict) else {}
        world = world if isinstance(world, dict) else {}
        presence = world.get("presence")
        at_home = bool(presence.get("at_home", True)) if isinstance(presence, dict) else True
        hours = max(0.0, (now - _number(st.get("updated") or now, now)) / 3600)
        arousal = _number(st.get("arousal"), self._fnum("base_arousal", 18))
        prev_active = _number(st.get("last_active"))
        ends=_number(st.get("care_v2_until"))
        if ends and now>=ends:
            if _number(st.get("last_intimate"))<ends:arousal=20
            st.pop("care_v2_until",None)

        gain = self._fnum("away_gain_per_hour", 1.6)
        decay = self._fnum("home_decay_per_hour", 1.2)
        v2=bool(self.config.get("curve_v2",True) and world.get("phase"))
        if v2 and at_home: decay=36*(.3 if world.get("phase") in ("intimate","aftercare") else 1.)
        arousal += hours * (gain if not at_home else -decay)
        
        
        if hours > 0 and not v2 and not self._scene_fresh(umo):
            arousal -= hours * self._fnum("post_scene_decay_per_hour", 3.0)
        jd = self._fnum("jealousy_decay_per_hour", 8)
        st["jealousy"] = max(0.0, _number(st.get("jealousy")) - hours * jd)
        
        gift = world.get("last_gift") or {}
        if isinstance(gift, dict) and gift.get("intimate"):
            gat = _number(gift.get("at"))
            window = self._fnum("gift_intimate_window_minutes", 15) * 60
            if 0 < now - gat <= window and st.get("last_gift_at") != gat:
                arousal += self._fnum("gift_arousal", 8)
                
                shy = _number(st.get("shyness"), 55)
                bold = _number(st.get("boldness"), 35)
                st["shyness"] = min(100.0, shy + 3)
                st["boldness"] = min(100.0, bold + 1)
                st["last_gift_at"] = gat
                st["gift_line"] = f"他刚送了件很露的{str(gift.get('name') or '衣服')}"
                st["gift_at"] = now
                if st.get("mood") not in ("sulk", "bold"):
                    st["mood"] = "shy"
                    st["mood_at"] = now
                logger.info("Desire intimate gift umo=%s item=%s", umo, gift.get("name"))
        if text and JEALOUS_RE.search(text):
            st["jealousy"] = min(100.0, _number(st.get("jealousy")) + 22)
            st["mood"] = "sulk"
            st["mood_at"] = now
        if text:
            st["last_active"] = now
            if re.search(r"(?:我|这会|现在|今天).{0,4}忙|^忙[。！! ]*$",text): st["mute_day"]=time.strftime("%Y-%m-%d",time.localtime(now))
        boundary=bool(text and re.search(r"不要|停|疼|不行|等等|等一下|慢点|慢一点|轻点|轻一点|受不了|别动",re.sub(r"不要停(?:下)?|别停(?:下)?|不停(?:地)?|停不下来","",text)))
        if boundary and (world.get("phase") in ("intimate","aftercare") or self._purge_scene_on(umo) or self._scene_fresh(umo)):
            st.update(arousal=max(0,min(100,arousal)-30),mood="tender",mood_at=now,updated=now,consent_until=now+240)
            if persist:self._save_mood_safe(st,keep_mood)
            return st
        if text and PAIN_RE.search(text):
            
            st["arousal"] = max(0.0, min(100.0, arousal - self._fnum("pain_relief", 4)))
            st["pain_at"] = now
            if st.get("mood") not in ("tender", "sulk"):
                st["mood"] = "tender"
                st["mood_at"] = now
            st["updated"] = now
            if persist:
                self._save_mood_safe(st,keep_mood)
            return st
        scene_on = self._scene_fresh(umo)
        
        
        scene_now = scene_on and (now - _number(st.get("last_intimate"))) < 1800
        strong = bool(text and INT_STRONG.search(text))
        
        
        
        
        
        act_hit = bool(text) and any(p.search(text) for p in ACTS.values())
        mention_only = bool(strong) and not (ACT_NOW.search(text) or scene_now or act_hit)
        if mention_only:
            
            strong = False
            cap = 100.0 if scene_now else self._fnum("daily_chat_cap", 65.0)
            if arousal < cap:
                arousal = min(cap, arousal + 1.5)
        soft = bool(text and (INT_SOFT.search(text) or EUPH_RE.search(text))) and not (
            BODY_ACHE.search(text) and not (text and INT_STRONG.search(text))
        )
        want_scene = bool(self.config.get("soft_requires_scene", True))
        
        
        intimate = (not mention_only) and (
            strong or (soft and (not want_scene or self._scene_fresh(umo))))
        if text and not intimate and not mention_only and self._purge_scene_on(umo):
            
            
            intimate = True
        cooldown = self._fnum("intimate_cooldown_seconds", 60)
        too_soon = (now - _number(st.get("last_intimate"))) < cooldown
        refractory = self._fnum("climax_refractory_seconds", 120)
        if (now - _number(st.get("last_climax_at"))) < refractory:
            too_soon = True
        if intimate and too_soon and (now - _number(st.get("last_climax_at"))) > refractory:
            
            arousal += self._fnum("per_intimate", 7) * 0.5 * (max(0,1-arousal/120)*(.5 if arousal>80 else 1) if v2 else 1)
        
        
        
        acts = [name for name, pat in ACTS.items() if text and pat.search(text)] if intimate else []
        if round_id:
            self._merge_actions(st, round_id, acts)
        else:
            xp = st["xp"]
            for act in acts:
                xp[act] = int(xp.get(act) or 0) + 1
        if intimate and not too_soon:
            arousal += self._fnum("per_intimate", 7) * (max(0,1-arousal/120)*(.5 if arousal>80 else 1) if v2 else 1)
            st["last_intimate"] = now
            st["total"] = int(st.get("total") or 0) + 1
            day = time.strftime("%Y-%m-%d")
            daily = st.setdefault("daily", {})
            daily[day] = int(daily.get(day) or 0) + 1
            cutoff = time.strftime("%Y-%m-%d", time.localtime(now - 30 * 86400))
            for k in [k for k in daily if k < cutoff]:
                daily.pop(k, None)
            act = acts[0] if acts else ""
            _bold = _number(st.get("boldness"), 35)
            _shy = _number(st.get("shyness"), 55)
            st["boldness"] = min(100.0, _bold + 2)
            st["shyness"] = max(0.0, _shy - 1)
            
            
            
        
        
        if (
            text
            and not intimate
            and not mention_only
            and (now - _number(st.get("last_intimate"))) > 2
            and ((scene_on and (now - _number(st.get("last_intimate"))) < 1800)
                 or float(st.get("arousal") or 0) >= 45)
            and (now - _number(st.get("last_climax_at"))) > refractory
        ):
            step = self._fnum("per_turn_in_scene", 5.5)
            if len(re.sub(r"\s", "", text or "")) <= 6:
                step *= 0.75          
            if prev_active and now - prev_active < 25:
                step *= 0.7           
            if arousal >= 90:
                step *= 0.15          
            elif arousal >= 80:
                step *= 0.4
            
            
            
            if not scene_now:
                cap = self._fnum("daily_chat_cap", 65.0)
                step = 0.0 if arousal >= cap else min(step, cap - arousal)
            arousal += step
            st["last_in_scene"] = now
        if v2 and text and not intimate and not mention_only and scene_on and len(text)>5:
            arousal=max(0,arousal-8)
        
        switch = self._fnum("mood_switch_minutes", 25) * 60
        switch=max(360,switch)
        if v2 and 0<now-_number(st.get("last_climax_at"))<600:
            st["mood"]="needy";st["mood_at"]=now
        elif v2 and text and now-_number(st.get("mood_at"))>=switch and re.search(r"真棒|真漂亮|做得好|真好看",text):
            st["mood"]="shy" if random.random()<.3 else "proud";st["mood_at"]=now
        elif _number(st.get("jealousy")) >= 50:
            st["mood"] = "sulk"
        elif now - _number(st.get("mood_at")) > switch:
            weights = [1.0, 1.0, 1.0, 1.0, 0.2]
            if arousal >= 70:
                weights = [0.6, 2.2, 2.0, 0.8, 0.2]
            elif arousal <= 25:
                weights = [1.2, 0.6, 0.8, 1.6, 0.2]
            st["mood"] = random.choices(MOODS, weights=weights, k=1)[0]
            st["mood_at"] = now
        
        
        
        just_done = (now - _number(st.get("last_intimate"))) < 1800
        if text and not scene_now and not intimate and not mention_only and not just_done:
            cap = self._fnum("daily_chat_cap", 65.0)
            if arousal > cap:
                arousal -= (arousal - cap) * self._fnum("daily_cap_relax", 0.25)
        st["arousal"] = max(0.0, min(100.0, arousal))
        
        progress = _number(st.get("climax_progress"))
        
        if not persist:
            st["climax_progress"] = self._progress_value(st, now)
            st["climax_progress_at"] = now
        if float(st["arousal"]) < 22 and st.get("mood") != "sulk":
            st["mood"] = "tender"
        st["at_home"] = at_home
        st["updated"] = now
        solo = [at for t in _rows(st.get("solo")) if 0 <= now - (at := _number(t)) <= 14 * 86400]
        st["solo"] = solo[-40:]
        hours = self._fnum("trace_hours", 24) * 3600
        st["traces"] = [
            t for t in _rows(st.get("traces"))
            if isinstance(t, dict) and 0 <= now - _number(t.get("at")) <= hours
        ][-5:]
        if persist:
            self._save_mood_safe(st,keep_mood)
        else:
            
            snap = dict(st)
            snap["arousal"] = st["arousal"]
            return snap
        return st

    def _enabled(self, key: str, default: bool = True) -> bool:
        try:
            return bool(self.config.get(key, default))
        except AttributeError:
            return default

    def _dice_state(self) -> dict:
        """读另一个插件的数据（可选联动，比如骰子插件）。

        只在配置了 dice_state_dir 时才读：填目录就读它下面的 state.json，
        填文件就直接读这个文件。留空 = 不联动，直接跳过。
        """
        raw = str(self.config.get("dice_state_dir") or "").strip()
        if not raw:
            return {}
        path = Path(raw).expanduser()
        if path.is_dir():
            path = path / "state.json"
        try:
            if not path.is_file():
                return {}
            data = json.loads(path.read_text("utf-8"))
        except Exception:  # noqa: BLE001
            return {}
        return data if isinstance(data, dict) else {}

    
    ACT_ALIAS = {
        "thigh_job": "thighjob", "thighjob": "thighjob", "foot_job": "footjob",
        "hand_job": "handjob", "doggy": "from_behind", "doggy_style": "from_behind",
        "rear": "from_behind", "riding": "cowgirl", "girl_on_top": "cowgirl",
        "blowjob": "fellatio", "oral": "fellatio", "tit_job": "titjob",
        "titfuck": "titjob", "missionary_sex": "missionary",
    }

    def _merge_actions(self, st: dict, round_id: str, actions: list[str]) -> bool:
        if not round_id:
            return False
        valid = {self.ACT_ALIAS.get(act, act) for act in actions}
        valid.intersection_update(ACT_CN)
        if not valid:
            return False
        rounds = st.setdefault("action_rounds", {})
        previous = set(rounds.get(round_id, ()))
        fresh = valid - previous
        if not fresh:
            return False
        xp = st.setdefault("xp", {})
        for act in fresh:
            xp[act] = int(xp.get(act) or 0) + 1
        rounds[round_id] = sorted(previous | fresh)
        while len(rounds) > 512:
            del rounds[next(iter(rounds))]
        return True

    def record_actions(self, umo: str, round_id: str, actions: list[str]) -> None:
        if self._allowed(umo):
            self._maybe_reload()
            if self._merge_actions(self._st(umo), round_id, actions):
                self._save()

    def _progress_value(self, st: dict, now: float | None = None) -> float:
        """读进度时先按停手时间折算，别把一小时前的 60 当成现在。"""
        progress = _number(st.get("climax_progress"))
        if progress <= 0:
            return 0.0
        now = time.time() if now is None else now
        touch = _number(st.get("climax_progress_at"))
        if touch <= 0 or touch > now + 60:
            return 0.0
        idle = max(0.0, now - touch)
        if progress >= self.climax_threshold() and idle < 180: return min(100.,progress)
        if progress >= self.climax_threshold() and idle >= 180:
            return max(0.0,min(60.0,progress) - max(0.0,idle-180-(progress-60)/2) / 60 * self._fnum("climax_decay_per_minute",10)) if idle >= 180+(progress-60)/2 else max(60.0,progress-(idle-180)*2)
        hold = max(0.0, self._fnum("climax_hold_seconds", 120.0))
        if idle > hold:
            progress -= (idle - hold) / 60.0 * max(
                0.0, self._fnum("climax_decay_per_minute", 10.0)
            )
        return max(0.0, min(100.0, progress))

    def climax_threshold(self) -> float:
        """更多说明见学习包 README。"""
        return max(1.0, min(100.0, self._fnum("climax_threshold", 94.0)))

    def climax_progress(self, umo: str) -> float:
        st = self.state.get(umo)
        return self._progress_value(st) if isinstance(st, dict) else 0.0

    def _emotion_v3(self,umo):
        """Only consult an enabled, registered sibling for this same session."""
        try:
            name="astrbot_plugin_emotion_core"
            c=self.context
            if hasattr(c,"get_config"):
                configured=c.get_config(umo).get("plugin_set",["*"])
                if configured!=["*"] and name not in configured:return None
            star=c.get_registered_star(name)
            return star.star_cls if star and star.activated else None
        except Exception:return None

    def _emotion_event(self,umo,name):
        try:
            obj=self._emotion_v3(umo)
            return bool(obj and obj.apply(name,umo))
        except Exception:return False

    def _emotion_view(self,umo):
        try:
            obj=self._emotion_v3(umo)
            return obj.live_state(umo) if obj else {}
        except Exception:return {}

    def live_state(self, umo: str, *, mood=...) -> dict:
        try:
            if not self._allowed(umo): return {}
            st = self.state.get(umo)
            if not isinstance(st,dict): return {}
            if mood is ...:mood=_prompt_mood(getattr(self,"context",None),umo)
            now=time.time()
            ar=max(0,min(100,_number(st.get("arousal"))))
            active=0<now-_number(st.get("last_intimate"))<180
            after=_number(st.get("aftercare_until"))>now
            return {"arousal":round(ar,1),"boldness":_number(st.get("boldness")),"shyness":_number(st.get("shyness")),
              "jealousy":_number(st.get("jealousy")),"mood":str(mood.code if mood else st.get("mood") or "calm")[:18],"mood_at":int(_number(mood.changed_at if mood else st.get("mood_at"))),
              "climax_progress":round(self._progress_value(st,now),1),"climax_threshold":self.climax_threshold(),
              "heat":round(ar/100,2),"wetness":round(min(1,ar*.008+(.15 if active else 0)),2),"heartbeat":round(62+ar*.6),
              "in_scene":active,"scene_kind":"intimate" if active else "idle","aftercare":after,
              "climaxes":int(_number(st.get("climaxes"))),"total":int(_number(st.get("total"))),"last_climax_at":int(_number(st.get("last_climax_at")))}
        except Exception as exc:
            logger.debug("Desire live unavailable: %s", type(exc).__name__)
            return {}

    def record_stimulation(self, umo: str, amount: float | None = None) -> float:
        """更多说明见学习包 README。"""
        if not self._allowed(umo):
            return 0.0
        self._maybe_reload()
        st = self.state.get(umo)
        if not isinstance(st, dict):
            st = self._st(umo)
        now = time.time()
        by_arousal = max(0.0, min(100.0, _number(st.get("arousal"), self._fnum("base_arousal", 18)))) * 0.1
        base = self._fnum("climax_gain", 22.0) if amount is None else _number(amount, 22.0)
        gain = max(0.0, base) + (by_arousal if amount is None else 0.0)
        progress = min(100.0, self._progress_value(st, now) + gain)
        st["climax_progress"] = progress
        st["climax_progress_at"] = now
        st["updated"] = now
        self._save()
        logger.info("Desire climax progress umo=%s value=%.1f base=%.1f gain=%.1f", umo, progress, base, gain)
        return progress

    def record_release(self, umo: str, minimum: float, drop: float) -> None:
        if not self._allowed(umo):
            return
        self._maybe_reload()
        st = self.state.get(umo)
        if not isinstance(st, dict):
            return
        now = time.time()
        arousal = _number(st.get("arousal"))
        if now - _number(st.get("last_climax_at")) < 90 or arousal < minimum:
            return
        st.update(arousal=max(0.0, arousal - drop), climaxes=int(st.get("climaxes") or 0) + 1,
                  last_climax_at=now, aftercare_until=now + 20 * 60, mood="tender",
                  climax_progress=0.0, climax_progress_at=now)
        if (self._world().get(umo) or {}).get("phase") and self.config.get("curve_v2",True):
            st.update(care_v2_until=now+240,aftercare_until=now+240,mood="needy",mood_at=now)
        self._save()

    def _study_tick(self, umo: str, st: dict) -> str:
        """更多说明见学习包 README。"""
        if not self._enabled("study_enabled", True):
            return ""
        state = self._dice_state()
        hist = state.get("history") if isinstance(state.get("history"), list) else []
        last = None
        for item in reversed(hist[-12:]):
            if not isinstance(item, dict):
                continue
            if str(item.get("action") or "") in ("browse", "learn", "search", "read"):
                last = item
                break
        if not last:
            
            
            fc = state.get("face_counts") if isinstance(state.get("face_counts"), dict) else {}
            fl = fc.get("last") if isinstance(fc.get("last"), dict) else {}
            if str(fl.get("key") or "") in ("browse", "learn", "search", "read"):
                last = {"at": fl.get("at"), "action": fl.get("key"), "detail": ""}
        if not last:
            return ""
        at = float(last.get("at") or 0)
        if at <= float(st.get("study_seen_at") or 0):
            return ""                                   
        window = self._fnum("study_window_minutes", 15) * 60
        if not at or (time.time() - at) > window:
            st["study_seen_at"] = at                     
            return ""
        day = time.strftime("%Y-%m-%d")
        if st.get("study_day") != day:
            st["study_day"] = day
            st["study_count"] = 0
        cap = int(self._fnum("study_per_day", 3))
        if int(st.get("study_count") or 0) >= cap:
            st["study_seen_at"] = at
            return ""
        xp = st.get("xp") if isinstance(st.get("xp"), dict) else {}
        study = st.get("study") if isinstance(st.get("study"), dict) else {}
        want = 2 if str(last.get("action")) == "learn" else 1
        
        order = sorted(ACT_CN, key=lambda n: (int(xp.get(n) or 0) + int(study.get(n) or 0) // 2,
                                              int(xp.get(n) or 0), n))
        picked = order[:want]
        known_all = st.get("knowledge") if isinstance(st.get("knowledge"), dict) else {}
        learned = []
        for name in picked:
            study[name] = int(study.get(name) or 0) + 1
            kb = SEX_KNOWLEDGE.get(name) or []
            got = known_all.get(name) if isinstance(known_all.get(name), list) else []
            used = {int(x.get("i")) for x in got if isinstance(x, dict) and str(x.get("i", "")).isdigit()}
            avail = [(i, t, d) for i, (t, d) in enumerate(kb) if i not in used]
            if not avail:
                learned.append({"act": name, "title": "又看了一遍", "detail": "之前看过的那些，重新过了一遍。"})
                continue
            i, title, detail = avail[0]
            got.append({"i": i, "title": title, "detail": detail})
            known_all[name] = got[-6:]
            learned.append({"act": name, "title": title, "detail": detail})
        st["knowledge"] = known_all
        if learned:
            st["last_study"] = {**learned[0], "at": time.time()}
            self._emotion_event(umo,"study")
        st["study"] = study
        st["study_seen_at"] = at
        st["study_count"] = int(st.get("study_count") or 0) + 1
        arousal = min(100.0, float(st.get("arousal") or 0) + self._fnum("study_arousal", 2))
        st["arousal"] = arousal
        traces = st.get("traces")
        if isinstance(traces, list):
            
            
            traces.append({"at": time.time(), "note": "刷到点新东西，看了两眼，记在心里"})
            del traces[:-20]
        names = "、".join(ACT_CN[n] for n in picked)
        _first = learned[0] if learned else {}
        logger.info("[欲望] 骰子=%s，学到：%s｜%s：%s（今日第 %d 次）",
                    last.get("action"), names,
                    ACT_CN.get(str(_first.get("act")), _first.get("act")), _first.get("title"),
                    st["study_count"])
        return names

    @staticmethod
    def _knowledge_line(st: dict) -> str:
        """更多说明见学习包 README。"""
        known = st.get("knowledge") if isinstance(st.get("knowledge"), dict) else {}
        items: list[tuple[float, str, str, str]] = []
        for act, arr in known.items():
            if not isinstance(arr, list):
                continue
            for rec in arr:
                if not isinstance(rec, dict):
                    continue
                items.append((float(rec.get("at") or 0), act, str(rec.get("title") or ""),
                              str(rec.get("detail") or "")))
        last = st.get("last_study") if isinstance(st.get("last_study"), dict) else {}
        if not items and not last:
            return ""
        lines = ["你最近自己上网看过、记在心里的东西（做的时候会用上，别念给他听）："]
        if last:
            lines.append(f"- {ACT_CN.get(str(last.get('act')), last.get('act'))}·{last.get('title')}：{last.get('detail')}")
        for _, act, title, detail in items[-3:]:
            if last and title == last.get("title") and act == last.get("act"):
                continue
            lines.append(f"- {ACT_CN.get(act, act)}·{title}：{detail}")
        return "\n".join(lines[:4])

    @staticmethod
    def _skill_line(st: dict) -> str:
        """把各体位的次数翻成这一轮能演的东西，光给数字模型不会照做。"""
        xp = st.get("xp") if isinstance(st.get("xp"), dict) else {}
        study = st.get("study") if isinstance(st.get("study"), dict) else {}
        rows = [(n, int(xp.get(n) or 0), int(study.get(n) or 0)) for n in ACT_CN]
        rows = [(n, c, s2) for n, c, s2 in rows if c > 0 or s2 > 0]
        rows.sort(key=lambda x: (-(x[1] + x[2] // 2), ACT_CN[x[0]]))
        if not rows:
            return "各体位都还没练过：什么都生，得他一步步带着做。"
        top = "、".join(
            f"{ACT_CN[n]}{act_level(c, s2)}级（{c}次" + (f"，学过{s2}回）" if s2 else "）")
            for n, c, s2 in rows[:4]
        )
        untried = [ACT_CN[n] for n in ACT_CN
                   if int(xp.get(n) or 0) == 0 and int(study.get(n) or 0) == 0]
        line = f"各体位熟练度（1-10，每 3 次 +1 级；上网学到的算半次）：{top}。"
        if untried:
            line += "还没试过：" + "、".join(untried[:5]) + "，被带到的时候会生、会问。"
        best, best_n, best_s = rows[0]
        _lv = act_level(best_n, best_s)
        line += f"这一轮如果落到{ACT_CN[best]}，按{_lv}级演：{skill_tier(_lv)}"
        return line

    @staticmethod
    def _axes_line(shy: float, bold: float) -> str:
        if shy >= 60 and bold >= 60:
            return "嘴上还不太敢说，身体却很主动——这种反差你自己也知道。"
        if shy >= 60:
            return "有点放不开，得他先动你才敢接。"
        if bold >= 60:
            return "不太遮着掩着，想做什么就直接来。"
        return "半推半就，他哄一句就顺着走。"

    def block(self, umo: str, *, mood=..., include_mood=True) -> str:
        st = self._st(umo)
        now = time.time()
        skill = min(10, 1 + int(st.get("total") or 0) // 8)
        extras = [self._axes_line(float(st.get("shyness") or 55), float(st.get("boldness") or 35))]
        if not st.get("at_home", True):
            if st.get("last_solo"):
                gap = (now - float(st["last_solo"])) / 3600
                if gap <= 8:
                    extras.append(f"他不在家；{gap:.1f} 小时前你自己来过一次，还没缓过来。")
            else:
                extras.append("他不在家，屋里只有你。")
        if float(st.get("aftercare_until") or 0) > now:
            extras.append("刚做完不久，身上还软着，想被抱着，不想他马上起身走开。")
        traces = [t for t in (st.get("traces") or []) if now - float(t.get("at") or 0) <= self._fnum("trace_hours", 24) * 3600]
        if traces:
            extras.append(
                "屋里留着痕迹：" + str(traces[-1].get("note") or SOLO_TRACE)
                + "。他没看见。如果他闻出味道、或者问起床上/纸巾/你刚才在做什么，"
                "你会先心虚、耳朵发烫，想遮掩或抵赖一句——别说成吃饭，别提别的事。"
            )
        gift_at = float(st.get("gift_at") or 0)
        if gift_at and now - gift_at <= self._fnum("gift_intimate_window_minutes", 15) * 60 and st.get("gift_line"):
            extras.append(
                f"{st['gift_line']}，脸还有点热。别装没事，也别急着穿给他看——嘴上会推他两句，"
                "但心里其实在想要不要试。"
            )
        pledge = self._promise_line(st)
        if pledge:
            extras.append(pledge)
        if float(st.get("jealousy") or 0) >= 30:
            extras.append("你心里有点酸——他刚才提到了别人，你说话会带点刺。")
        extras.append(skill_tier(skill))
        _kn = self._knowledge_line(st)
        if _kn:
            extras.append(_kn)
        extras.append(self._skill_line(st))
        raw_progress = st.get("climax_progress")
        progress = 0.0 if raw_progress is None else max(0.0, min(100.0, _number(raw_progress)))
        if mood is ...:mood=_prompt_mood(getattr(self,"context",None),umo)
        legacy=MOOD_CN.get(_label(st.get("mood","tender")),"黏人")
        body = DESIRE_BLOCK.format(
            arousal=int(st["arousal"]),
            arousal_cn=_cn_arousal(float(st["arousal"])),
            climax=int(round(progress)),
            climax_cn=_cn_climax(progress) if raw_progress is not None else "未记录",
            legacy_mood=f"心情：{legacy}。" if include_mood and not mood else "",
            current_mood=f"此刻的心情：{mood.label}。\n" if include_mood and mood else "",
            skill=skill,
            extra="".join(extras),
        )
        
        return body + self._beat_line(float(st["arousal"]), now, st)

    def _beat_line(self, a: float, now: float, st: dict) -> str:
        """把 0-100 的欲望翻成可执行的行为指令：节奏、声音、主动性、长度。"""
        if float(st.get("aftercare_until") or 0) > now or (
            now - float(st.get("last_climax_at") or 0) < 240
        ):
            return (
                "\n【这一轮的节拍·余韵】慢下来，落在余韵里；气还没匀，句子短、中间停顿；"
                "要贴着、要抱着，不想他起身；里面还在轻轻缩，腿发软。"
                "篇幅：200-300 字。"
            )
        raw = st.get("climax_progress")
        p = float(a) if raw is None else max(0.0, min(100.0, _number(raw)))
        threshold = self.climax_threshold()
        if p >= threshold:
            return (
                "\n【这一轮的节拍·边上】高潮进度已经堆到边上：身体先绷紧、里面一阵阵缩、声音散掉；"
                "这一轮只要小穴还被直接刺激，就写她到；没有被碰到，就只写她绷着、发抖、求他别停。"
                "篇幅：200-280 字。"
            )
        if a >= 92:
            return (
                "\n【这一轮的节拍】欲望顶到头了，但高潮进度还没到边上：动作是乱的、重的，"
                "说不成整句，只剩短词和喘；只写她绷着、发热、催他，不许写她到。"
                "篇幅：200-280 字，不许用长段落拖节奏。"
            )
        if a >= 80:
            return (
                "\n【这一轮的节拍】快而重，几次呼吸就换一个动作；话是断句，尾音散掉；"
                "主动往上迎，自己找角度；湿得厉害，里面绞着，手指抓得很紧——"
                "但进度还没到边上，别写她到。篇幅：250-380 字。"
            )
        if a >= 65:
            return (
                "\n【这一轮的节拍】稳中加快，有来有回；句子变短，偶尔漏出声音；"
                "半推半就地要，嘴上还留半分；呼吸浅，皮肤烫，腰自己动——"
                "进度还差一截，别写她到。篇幅：280-400 字。"
            )
        if a >= 45:
            return (
                "\n【这一轮的节拍】慢慢磨，重点是贴着和看着；说完整句子，语气软；"
                "等他先动，自己只用眼神和手；有点湿，心跳快，耳朵热。篇幅：280-420 字。"
            )
        if a >= 25:
            return (
                "\n【这一轮的节拍】不急，主要在前戏和说话；正常语速，会绕弯；"
                "嘴上推，身体不太躲；脸热，被碰到会缩一下。篇幅：250-350 字。"
            )
        return "\n【这一轮的节拍】闲常节奏，平常说话。篇幅：200-300 字。"

    def _active_prompt_scene(self, event: AstrMessageEvent, now: float) -> bool:
        """Do not infer an active Director beat from historical text or a legacy scalar."""
        name = "astrbot_plugin_purge"
        try:
            settings = self.context.get_config(event.unified_msg_origin)
            if not isinstance(settings, dict):
                return False
            selected = settings.get("plugin_set", ["*"])
            if (not isinstance(selected, list) or any(not isinstance(item, str) or not item.strip() for item in selected)
                or selected != ["*"] and name not in selected):
                return False
            star = self.context.get_registered_star(name)
            director = star.star_cls if star and star.activated else None
            if director is None or director._scope_status(event) is not None:
                return False

            
            
            from data.plugins.astrbot_plugin_purge.director import Beat, current

            states = getattr(director, "_director", None)
            entry = states.get(event.unified_msg_origin) if isinstance(states, dict) else None
            if not isinstance(entry, dict):
                return False
            beat, updated = entry.get("beat"), entry.get("updated_at")
            if (not isinstance(beat, Beat) or beat.blocked is not False
                or beat.phase not in ("foreplay", "penetration", "peak", "climax")
                or type(updated) not in (int, float) or not isfinite(updated)
                or type(beat.since) not in (int, float) or not isfinite(beat.since)
                or not 0 < beat.since <= updated <= now):
                return False
            return current(entry, now=now) is beat
        except Exception:
            return False

    def _routine_plan_context(self, st: dict, now: float) -> str:
        """Only the current structured plan status may accompany ordinary chat."""
        lines = []
        for item in _rows(st.get("promises")):
            if not isinstance(item, dict) or item.get("status") not in ("pending", "ready"):
                continue
            ident, trigger, due = item.get("id"), item.get("trigger"), item.get("due")
            if type(ident) is not int or not 0 < ident <= 2**53 or trigger not in ("time", "return"):
                continue
            if due and (type(due) not in (int, float) or not isfinite(due) or due < now - 1800):
                continue
            if trigger == "time" and not due:
                continue
            when = self._plan_when(item)
            if when == "待定":
                continue
            prep = "已准备" if item.get("prepared") is True else "未准备"
            lines.append(f"#{ident}｜{when}｜{prep}")
            if len(lines) == 3:
                break
        return "【接下来的约定】" + "；".join(lines) if lines else ""

    
    @filter.on_llm_request(priority=-40)
    async def inject_desire(self, event: AstrMessageEvent, req):  # noqa: ANN001
        umo = event.unified_msg_origin
        if not self._allowed(umo):
            return
        try:
            message = getattr(event, "message_obj", None)
            original = getattr(message, "message_str", None)
            
            
            if not isinstance(original, str):
                original = getattr(event, "message_str", "")
            heard = original.strip() if isinstance(original, str) else ""
            if getattr(event, "is_private_chat", lambda: False)() and (self.PLAN_ACTION.fullmatch(heard) or self.PLAN_DRAFT.match(heard)):
                result = await self._plan_reply(event, heard)
                event.stop_event()
                await event.send(MessageChain().message(result))
                return
            message_id = getattr(message, "message_id", "")
            if not message_id and hasattr(event, "get_extra"):
                message_id = event.get_extra("purge_round_id")
                if not message_id:
                    message_id = uuid.uuid4().hex
                    event.set_extra("purge_round_id", message_id)
            unified = self._emotion_view(umo)
            st = self._tick_state(umo, heard, round_id=str(message_id or ""), unified=unified)
            
            try:
                self._study_tick(umo, st)
            except Exception as exc:  # noqa: BLE001
                logger.debug("Desire study tick failed: %s", exc)
            base = req.system_prompt or ""
            now = time.time()
            if INT_STRONG.search(heard) or self._active_prompt_scene(event, now):
                if "【她自己的状态】" not in base:
                    mood = _prompt_mood(getattr(self,"context",None), umo, req, raw=unified)
                    include_mood = not _mood_emitted(req,umo)
                    block = self.block(umo, mood=mood, include_mood=include_mood)
                    req.system_prompt = f"{base}\n\n{block}".strip()
                    if mood and include_mood:_mark_mood_emitted(req,umo,mood)
                return
            appointments = self._routine_plan_context(st, now)
            if appointments and "【接下来的约定】" not in base:
                req.system_prompt = f"{base}\n\n{appointments}".strip()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Desire inject failed: %s", exc)

    @filter.command("私密照")
    async def private_gallery(self, event: AstrMessageEvent):
        umo = event.unified_msg_origin
        if not self._allowed(umo):
            return
        raw = re.sub(r"^\s*/?私密照\s*", "", event.message_str or "").strip()
        items = self.private_items(umo)
        if not items:
            yield event.plain_result("私密图库里还没有照片。让她拍一张，我会存进来。")
            return
        m = re.search(r"(\d{1,3})", raw)
        if m:
            idx = int(m.group(1))
            if 1 <= idx <= len(items):
                rec = items[idx - 1]
                path = self.private_path(rec)
                if path:
                    yield event.plain_result(f"第 {idx} 张：{_label(rec.get('title'), 80) or '私密照'}")
                    yield event.image_result(str(path))
                    return
            yield event.plain_result(f"没有第 {idx} 张。发 /私密照 看列表。")
            return
        lines = []
        for i, rec in enumerate(items[:50], 1):
            try:
                created = _number(rec.get("created"))
                stamp = datetime.fromtimestamp(created).strftime("%m-%d %H:%M") if created > 0 else ""
            except (ValueError, OSError, OverflowError):
                stamp = ""
            lines.append(f"{i}. {_label(rec.get('title'), 80) or '私密照'}" + (f"  {stamp}" if stamp else ""))
        yield event.plain_result(
            "私密图库：\n" + "\n".join(lines) + "\n\n发 /私密照 编号 取图。"
        )

    @filter.command("欲望")
    async def desire_status(self, event: AstrMessageEvent):
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        raw = re.sub(r"^\s*/?\S+\s*", "", event.message_str or "").strip()
        m = re.match(r"(?:set|设定|设)\s*(\d{1,3})", raw)
        if m:
            st = self._tick_state(umo)  
            st["arousal"] = max(0.0, min(100.0, float(m.group(1))))
            st["updated"] = time.time()
            self._save()
            yield event.plain_result(f"欲望已设为 {int(st['arousal'])}/100")
            return
        mood = _prompt_mood(getattr(self,"context",None),umo)
        st = self._tick_state(umo,persist=False,unified=mood.tick_view() if mood else {})
        view = self.live_state(umo,mood=mood)
        for k in ("arousal","mood","climax_progress","total"):
            if k in view:st[k]=view[k]
        yield event.plain_result(self._desire_panel(st,mood_label=mood.label if mood else None))

    @staticmethod
    def _skill_panel(st: dict) -> str:
        xp = st.get("xp") if isinstance(st.get("xp"), dict) else {}
        study = st.get("study") if isinstance(st.get("study"), dict) else {}
        cells = []
        for name, cn in ACT_CN.items():
            n = max(0, int(_number(xp.get(name))))
            s2 = max(0, int(_number(study.get(name))))
            if n or s2:
                tag = f"{n}次" + (f"·学{s2}" if s2 else "")
                cells.append(f"{cn} {act_level(n, s2)}级({tag})")
            else:
                cells.append(f"{cn} 未试")
        lines = ["各体位："]
        for i in range(0, len(cells), 4):
            lines.append("  " + "｜".join(cells[i:i + 4]))
        last = st.get("last_study") if isinstance(st.get("last_study"), dict) else {}
        title = _label(last.get("title"))
        if title:
            act = _label(last.get("act"))
            lines.append(f"最近学的：{ACT_CN.get(act, act or '未分类')}·{title}")
        return "\n".join(lines)

    def _desire_panel(self, st: dict, *, skill: int | None = None,
                      traces: int | None = None, care: str | None = None, mood_label: str | None = None) -> str:
        """命令面板：把一长串状态拆成能一眼扫完的几块。"""
        total = max(0, int(_number(st.get("total"))))
        arousal = max(0, min(100, _number(st.get("arousal"))))
        if skill is None:
            skill = min(10, 1 + total // 8)
        if traces is None:
            now = time.time()
            traces = sum(1 for t in _rows(st.get("traces"))
                         if isinstance(t, dict) and 0 <= now - _number(t.get("at")) <= 86400)
        if care is None:
            care = "是" if _number(st.get("aftercare_until")) > time.time() else "否"
        shy = max(0, min(100, _number(st.get("shyness"), 55)))
        bold = max(0, min(100, _number(st.get("boldness"), 35)))
        jealousy = max(0, min(100, int(_number(st.get("jealousy")))))
        initiates = sum(1 for t in _rows(st.get("initiates")) if _number(t) > 0)
        raw_progress = st.get("climax_progress")
        progress = None if raw_progress is None else max(0.0, min(100.0, _number(raw_progress)))
        last_climax = _number(st.get("last_climax_at"))
        lines = [
            f"💗 欲望 · {arousal:.0f}/100",
            f"{_bar10(arousal)} {_cn_arousal(arousal)}",
            (f"🔥 高潮进度 · {progress:.0f}/100（{self.climax_threshold():.0f} 到边上）"
             if progress is not None else "🔥 高潮进度 · 未记录"),
            (f"{_bar10(progress)} {_cn_climax(progress)}（只有直接刺激小穴才涨）"
             if progress is not None else "（只有直接刺激小穴才涨）"),
            (f"⏱ 上次高潮：{time.strftime('%m-%d %H:%M', time.localtime(last_climax))}"
             f"（{_ago_text(last_climax)}）" if last_climax > 0 else "⏱ 上次高潮：还没有过"),
            f"心情：{mood_label or MOOD_CN.get(_label(st.get('mood')), '黏人')}｜吃醋 {jealousy}",
            f"害羞 {int(shy)} {_bar10(shy)}｜主动 {int(bold)} {_bar10(bold)}",
            self._axes_line(shy, bold),
            f"熟练度 {skill}/10 {_bar10(skill * 10)}（累计 {total} 次，每 8 次 +1 级）",
            f"她自己到过 {max(0, int(_number(st.get('climaxes'))))} 次（做的时候，不是独处）",
            self._skill_panel(st),
            f"🫧 事后照顾：{care}",
            f"🌙 独处 {len(_rows(st.get('solo')))} 次｜🏠 屋里痕迹 {traces} 处｜💌 她主动找过 {initiates} 次",
            f"📅 近七天：{self._week_line(st)}",
            "",
            "📌 约定",
            self._promise_status(st),
        ]
        return "\n".join(lines)

    @staticmethod
    def _week_line(st: dict) -> str:
        daily = st.get("daily") if isinstance(st.get("daily"), dict) else {}
        now = time.time()
        cells = []
        for i in range(6, -1, -1):
            day = time.strftime("%Y-%m-%d", time.localtime(now - i * 86400))
            cells.append(f"{day[5:]} {max(0, int(_number(daily.get(day))))}")
        return "｜".join(cells)

    def _promise_status(self, st: dict) -> str:
        items = self._plans(st)
        if not items:
            return "暂时没有约定。可以说「约定：明晚八点在客厅拍照」。"
        return "\n".join(self._plan_description(p) for p in items[-20:]) + "\n可回复：确认、改期、取消、继续或完成，带上约定编号。"

    @filter.command("承诺")
    async def pledge_cmd(self, event: AstrMessageEvent):
        if not event.is_private_chat() or not self._allowed(event.unified_msg_origin):
            return
        raw = re.sub(r"^\s*/?承诺\s*", "", event.message_str or "").strip()
        yield event.plain_result(await self._plan_reply(event, raw))

    @filter.command("独处")
    async def solo_now(self, event: AstrMessageEvent):
        umo = event.unified_msg_origin
        if not self._allowed(umo):
            return
        world = self._world().get(umo) or {}
        if bool((world.get("presence") or {}).get("at_home", True)) and not self.config.get(
            "solo_when_home", False
        ):
            yield event.plain_result("他在家呢——要找你身边那个人，别自己跟自己较劲。")
            return
        text = await self._solo_text(event, umo)
        if not text:
            yield event.plain_result("这会儿没写出来。")
            return
        event.stop_event()
        try:
            await self.context.send_message(umo, MessageChain().message(text))
        except Exception:  # noqa: BLE001
            yield event.plain_result(text)

    async def _solo_text(self, event: AstrMessageEvent, umo: str) -> str:
        st = self._tick_state(umo)
        try:
            pid = await self.context.get_current_chat_provider_id(umo)
            persona = ""
            try:
                pm = self.context.persona_manager
                resolved = await pm.resolve_selected_persona(
                    umo=umo, conversation_persona_id=None,
                    platform_name=event.get_platform_name(),
                )
                p = resolved[1] if isinstance(resolved, tuple) and len(resolved) > 1 else resolved
                persona = getattr(p, "system_prompt", "") or ""
            except Exception:  # noqa: BLE001
                persona = ""
            system = "\n\n".join(x for x in (persona, self.block(umo), SOLO_PROMPT) if x)
            resp = await asyncio.wait_for(
                self.context.llm_generate(
                    chat_provider_id=pid,
                    prompt="现在，你自己在屋里。",
                    system_prompt=system,
                    contexts=[],
                ),
                timeout=self._fnum("model_timeout", 90),
            )
            text = (getattr(resp, "completion_text", "") or "").strip()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Desire solo gen failed: %s", exc)
            return ""
        if not text:
            return ""
        st = self._st(umo)  
        now = time.time()
        st.setdefault("solo", []).append(now)
        st["last_solo"] = now
        st.setdefault("traces", []).append({"kind": "solo", "at": now, "note": SOLO_TRACE})
        st["traces"] = st["traces"][-5:]
        st["arousal"] = max(0.0, float(st["arousal"]) - 12)
        st["updated"] = now
        self._save()
        logger.info("Desire solo sent umo=%s chars=%d", umo, len(text))
        return text

    async def _loop(self) -> None:
        await asyncio.sleep(120)
        while True:
            try:
                now = time.time()
                if self.config.get("solo_enabled", True):
                    cooldown = self._fnum("solo_cooldown_hours", 10) * 3600
                    cap = int(self.config.get("solo_per_day", 2) or 2)
                    for umo in list(self.state.keys()):
                        if not self._allowed(umo):
                            continue
                        world = self._world().get(umo) or {}
                        if (world.get("presence") or {}).get("at_home", True):
                            continue
                        st = self._tick_state(umo)
                        
                        
                        if time.time() - float(st.get("last_active") or 0) < self._fnum("solo_idle_minutes", 30) * 60:
                            continue
                        if self._scene_fresh(umo):
                            continue
                        if float(st["arousal"]) < self._fnum("solo_threshold", 72):
                            continue
                        if now - float(st.get("last_solo") or 0) < cooldown:
                            continue
                        today = [t for t in st.get("solo") or [] if now - float(t) < 86400]
                        if len(today) >= cap:
                            continue
                        text = await self._solo_text_from_state(umo, st)
                        if not text:
                            continue
                        await self.context.send_message(umo, MessageChain().message(text))
                        st = self._st(umo)
                        st.setdefault("solo", []).append(now)
                        st["last_solo"] = now
                        st.setdefault("traces", []).append(
                            {"kind": "solo", "at": now, "note": SOLO_TRACE}
                        )
                        st["arousal"] = max(0.0, float(st["arousal"]) - 12)
                        st["updated"] = now
                        self._save()
                        logger.info("Desire auto solo umo=%s chars=%d", umo, len(text))
                if self.config.get("initiate_enabled", True):
                    cooldown_i = self._fnum("initiate_cooldown_hours", 6) * 3600
                    cap_i = int(self.config.get("initiate_per_day", 2) or 2)
                    thresh = self._fnum("initiate_threshold", 78)
                    idle_s = self._fnum("initiate_idle_minutes", 45) * 60
                    for umo in list(self.state.keys()):
                        if not self._allowed(umo):
                            continue
                        world = self._world().get(umo) or {}
                        if not (world.get("presence") or {}).get("at_home", True):
                            continue
                        st = self._tick_state(umo)
                        hour = time.localtime(now).tm_hour
                        if not 8 <= hour < 23 or st.get("mute_day") == time.strftime("%Y-%m-%d",time.localtime(now)):
                            continue
                        effective_cooldown=max(5400,cooldown_i); effective_idle=max(600,idle_s)
                        stage=(world.get("relation") or {}).get("stage","初识") if isinstance(world.get("relation"),dict) else "初识"
                        effective_cap=min(1 if stage=="初识" else 6,cap_i)
                        if _number(st.get("consent_until"))>now:continue
                        if float(st["arousal"]) < thresh:
                            continue
                        if now - float(st.get("last_initiate") or 0) < effective_cooldown:
                            continue
                        if now - float(st.get("last_active") or 0) < effective_idle:
                            continue
                        if self._in_quiet_hours(now):
                            continue
                        today = [t for t in st.get("initiates") or [] if now - float(t) < 86400]
                        if len(today) >= effective_cap:
                            continue
                        picture = await self._life_photo(umo,st,now)
                        text = "" if picture else await self._initiate_text(umo, st)
                        if not picture and not text:continue
                        latest=self._st(umo);t=time.time();day=time.strftime("%Y-%m-%d",time.localtime(t))
                        latest_world=self._world().get(umo) or {}
                        if (_number(latest.get("last_active"))>now or latest.get("mute_day")==day or _number(latest.get("consent_until"))>t
                                or self._in_quiet_hours(t) or not 8<=time.localtime(t).tm_hour<23 or (latest_world.get("presence") or {}).get("at_home") is False):continue
                        st=latest
                        await self.context.send_message(umo, picture if picture else MessageChain().message(text))
                        st["initiates"].append(now)
                        st["last_initiate"] = now
                        st["arousal"] = max(0.0, float(st["arousal"]) - 6)
                        st["updated"] = now
                        self._save()
                        logger.info("Desire initiate sent umo=%s chars=%d", umo, len(text))
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001
                logger.warning("Desire loop error: %s", exc)
            await asyncio.sleep(self._fnum("tick_minutes", 30) * 60)

    def _in_quiet_hours(self, now: float) -> bool:
        spec = str(self.config.get("initiate_quiet_hours", "1-8") or "").strip()
        if not spec or "-" not in spec:
            return False
        try:
            start, end = [int(x) for x in spec.split("-", 1)]
        except (TypeError, ValueError):
            return False
        hour = time.localtime(now).tm_hour
        if start <= end:
            return start <= hour < end
        return hour >= start or hour < end

    async def _life_photo(self,umo,st,now):
        
        if not self.config.get("life_photos",False):return None
        attempts=[t for t in st.get("life_photo_attempts",[]) if isinstance(t,(float,int)) and 0<=now-t<86400]
        if len(attempts)>=2 or random.random()>=.22:return None
        renderer=self._plan_plugin("astrbot_plugin_purge")
        if not renderer or not hasattr(renderer,"life_still"):return None
        topic,caption=random.choice((("rain","窗上的雨珠还没干。"),("tea","热茶和书，都在桌上。"),("meal","今天给自己煮了碗面。")))
        st["life_photo_attempts"]=attempts+[now];self._save()
        try:
            path=await renderer.life_still(umo,topic)
            latest=self._st(umo);t=time.time();day=time.strftime("%Y-%m-%d",time.localtime(t))
            if not path or latest.get("mute_day")==day or _number(latest.get("consent_until"))>t or _number(latest.get("last_active"))>now or self._in_quiet_hours(t):return None
            import hashlib
            self.add_private_photo(umo,str(path),caption,{"kind":"local-life","audience":hashlib.sha256(str(umo).encode()).hexdigest()})
            return MessageChain().message(caption).file_image(str(path))
        except Exception as exc:
            logger.warning("Life photo unavailable: %s",type(exc).__name__);return None

    async def _initiate_text(self, umo: str, st: dict) -> str:
        """她主动发一条消息（后台没有 event）。"""
        try:
            pid = await self.context.get_current_chat_provider_id(umo)
            persona = ""
            try:
                pm = self.context.persona_manager
                p = await pm.get_persona(getattr(pm, "default_persona", "") or "default")
                persona = getattr(p, "system_prompt", "") or ""
            except Exception:  # noqa: BLE001
                persona = ""
            world = self._world().get(umo) or {}
            wprompt = str(world.get("prompt") or "").strip()
            system = "\n\n".join(
                x for x in (persona, wprompt, self.block(umo), INITIATE_PROMPT) if x
            )
            resp = await asyncio.wait_for(
                self.context.llm_generate(
                    chat_provider_id=pid,
                    prompt="现在，他没说话。",
                    system_prompt=system,
                    contexts=[],
                ),
                timeout=self._fnum("model_timeout", 90),
            )
            raw = (getattr(resp, "completion_text", "") or "").strip()
            return self._initiate_clean(raw)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Desire initiate gen failed: %s", exc)
            return ""

    @staticmethod
    def _initiate_clean(text: str) -> str:
        """主动消息只留说话：去掉括号旁白与 markdown 记号。"""
        body = (text or "").strip()
        body = re.sub(r"^\s*[（(][^）)]{0,80}[）)]\s*", "", body)
        body = re.sub(r"[*_`>#]", "", body)
        body = body.split("\n\n")[0].strip()
        body = re.sub(r"\s+", " ", body)
        return body[:160]

    async def _solo_text_from_state(self, umo: str, st: dict) -> str:
        """后台没有 event：直接用 umo 里的 provider 与默认人设。"""
        try:
            pid = await self.context.get_current_chat_provider_id(umo)
            persona = ""
            try:
                pm = self.context.persona_manager
                p = await pm.get_persona(getattr(pm, "default_persona", "") or "default")
                persona = getattr(p, "system_prompt", "") or ""
            except Exception:  # noqa: BLE001
                persona = ""
            system = "\n\n".join(x for x in (persona, self.block(umo), SOLO_PROMPT) if x)
            resp = await asyncio.wait_for(
                self.context.llm_generate(
                    chat_provider_id=pid, prompt="现在，你自己在屋里。",
                    system_prompt=system, contexts=[],
                ),
                timeout=self._fnum("model_timeout", 90),
            )
            return (getattr(resp, "completion_text", "") or "").strip()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Desire auto solo gen failed: %s", exc)
            return ""

    async def _plan_loop(self) -> None:
        while True:
            await asyncio.sleep(10)
            try:
                if not self._plan_scheduler_enabled():
                    continue
                self._maybe_reload()
                now = time.time()
                for umo, st in list(self.state.items()):
                    if isinstance(st, dict) and self._plan_scheduler_admitted(umo):
                        self._advance_plans(umo, st, now)
            except (OSError, ValueError, TypeError) as exc:
                logger.warning("Desire plan tick failed: %s", exc)

    async def initialize(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._loop())
        if self._plan_task is None:
            self._plan_task = asyncio.create_task(self._plan_loop())

    async def terminate(self) -> None:
        tasks = [task for task in (self._task, self._plan_task) if task]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._task = self._plan_task = None
