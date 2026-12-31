"""更多说明见学习包 README。"""

from __future__ import annotations

import asyncio
import ast
import json
import os
import uuid
import random
import re
import threading
import time
import urllib.parse
import urllib.request
from copy import deepcopy
from datetime import datetime, timedelta
from fnmatch import fnmatch
from math import isfinite
from pathlib import Path

from astrbot.api import logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter

try:
    from astrbot.core.star.star import Star
except Exception:  
    from astrbot.api.star import Star  # type: ignore


try:
    from ..astrbot_plugin_purge import scene_v2
except ImportError:  
    from importlib.util import module_from_spec, spec_from_file_location

    _scene_spec = spec_from_file_location(
        "world_scene_v2", Path(__file__).resolve().parent.parent / "astrbot_plugin_purge" / "scene_v2.py"
    )
    scene_v2 = module_from_spec(_scene_spec)
    _scene_spec.loader.exec_module(scene_v2)


try:
    from . import life_v2,shard_store
except ImportError:
    from importlib.util import module_from_spec, spec_from_file_location
    _ls=spec_from_file_location("astrbot_world_life_v2",Path(__file__).with_name("life_v2.py"))
    life_v2=module_from_spec(_ls);_ls.loader.exec_module(life_v2)
    _ss=spec_from_file_location("astrbot_world_shards",Path(__file__).with_name("shard_store.py"));shard_store=module_from_spec(_ss);_ss.loader.exec_module(shard_store)


PLUGIN_DIR = Path(__file__).resolve().parent
DATA_DIR = PLUGIN_DIR.parent.parent / "plugin_data" / "astrbot_plugin_world"
STATE_FILE = DATA_DIR / "state.json"

DESIRE_STATE = DATA_DIR.parent / "astrbot_plugin_desire" / "state.json"


SHOP = {
    
    "黑丝旗袍": {"price": 199, "kind": "clothes", "secret": True,
              "detail": "开衩到大腿，缎面，配一双黑丝", "tags": "(qipao:1.2), cheongsam, high slit, black pantyhose, heels"},
    "白蕾丝吊带睡裙": {"price": 129, "kind": "clothes", "secret": True,
                "detail": "蕾丝边，短到刚盖住臀", "tags": "white lace babydoll, lace trim, sheer, bare shoulders"},
    "护士制服": {"price": 169, "kind": "clothes", "secret": True,
             "detail": "短款，扣子只扣了两颗", "tags": "nurse costume, white dress uniform, miniskirt, thigh highs"},
    "水手服": {"price": 149, "kind": "clothes", "secret": True,
            "detail": "蓝色百褶裙，领口的丝带有点歪", "tags": "sailor uniform, serafuku, pleated skirt, thigh highs"},
    "猫耳内衣": {"price": 139, "kind": "clothes", "secret": True,
             "detail": "黑色的，带一圈猫耳发箍", "tags": "black lingerie, cat ears, garter belt, lace"},
    "黑丝连裤袜": {"price": 59, "kind": "clothes", "secret": False,
              "detail": "哑光的，脚尖加了厚", "tags": "black pantyhose, glossy legs"},
    "白色兔耳睡衣": {"price": 119, "kind": "clothes", "secret": True,
               "detail": "绒的，帽子有两只兔耳", "tags": "white bunny pajamas, fleece, bunny ears hood"},
    "樱岛麻衣JK": {"price": 429, "kind": "clothes", "secret": False,
              "detail": "峰原高中的棕黄色西装外套、白衬衫配红领结、黑色百褶裙，配黑丝和乐福鞋",
              "tags": "cosplay, mai sakurajima cosplay, school uniform, tan blazer, light brown blazer, "
                      "white shirt, red ribbon tie, black pleated skirt, black pantyhose, loafers"},
    
    "米色针织衫": {"price": 179, "kind": "clothes", "secret": False,
              "detail": "宽松的，袖子盖到指节", "tags": "beige knit sweater, oversized, long sleeves"},
    "白色棉睡裙": {"price": 89, "kind": "clothes", "secret": False,
              "detail": "棉的，洗过很多次，很软", "tags": "white cotton nightgown, soft, short sleeves"},
    "牛仔短裙": {"price": 129, "kind": "clothes", "secret": False,
             "detail": "高腰，磨白的边", "tags": "denim skirt, high waisted, frayed hem"},
    "帆布鞋": {"price": 99, "kind": "clothes", "secret": False,
            "detail": "白色的，鞋头有点脏", "tags": "white canvas sneakers"},
    
    "真丝睡袍": {"price": 620, "kind": "clothes", "secret": True,
             "detail": "长及脚踝，肩带细得一碰就滑", "tags": "silk robe, floor length, thin straps, glossy satin, bare shoulders"},
    "细跟高跟鞋": {"price": 690, "kind": "clothes", "secret": True,
              "detail": "细得像支笔，站起来得扶着", "tags": "black stiletto heels, thin straps, glossy leather"},
    
    "初音cos服": {"price": 399, "kind": "clothes", "secret": False,
              "detail": "薄荷绿双马尾假发、无袖上衣、细领带、百褶裙、过膝靴",
              "tags": "cosplay, hatsune miku costume, teal twin tails wig, sleeveless shirt, necktie, pleated skirt, thigh boots"},
    "蕾姆女仆cos": {"price": 359, "kind": "clothes", "secret": False,
               "detail": "蓝发假发、黑白女仆裙、荷叶边发带、白围裙",
               "tags": "cosplay, rem maid costume, blue wig, frilled headband, black maid dress, white apron, thigh highs"},
    "明日香战斗服": {"price": 429, "kind": "clothes", "secret": False,
               "detail": "红色贴身驾驶服，接口卡在耳侧，手套到手腕",
               "tags": "cosplay, asuka plugsuit, red plugsuit, tight bodysuit, interface headset, gloves"},
    "2Bcos服": {"price": 449, "kind": "clothes", "secret": False,
              "detail": "黑色连衣裙、白假发、眼罩、过膝靴",
              "tags": "cosplay, 2b costume, black dress, white wig, blindfold, thigh boots, black gloves"},
    "狂三cos服": {"price": 469, "kind": "clothes", "secret": False,
               "detail": "红黑哥特裙、双马尾、一只眼睛戴着眼罩",
               "tags": "cosplay, kurumi costume, gothic lolita dress, red and black, twin tails, eyepatch"},
    "亚丝娜cos服": {"price": 399, "kind": "clothes", "secret": False,
                "detail": "白红骑士装，配白丝",
                "tags": "cosplay, asuna costume, white and red knight outfit, white thighhighs"},
    
    "雾蓝大衣": {"price": 299, "kind": "clothes", "secret": False,
             "detail": "雾蓝色，过膝一点，翻领单排扣，同色腰带，S 码",
             "tags": "mist blue coat, long coat, notched lapel, single breasted, belt"},
    
    "草莓蛋糕": {"price": 68, "kind": "food", "detail": "六寸，奶油上堆了一圈草莓"},
    "关东煮": {"price": 25, "kind": "food", "detail": "萝卜、鱼丸、竹轮，泡在汤里"},
    "热牛奶": {"price": 12, "kind": "food", "detail": "微波炉转过的，杯壁烫手"},
    "烤红薯": {"price": 15, "kind": "food", "detail": "街角买的，掰开冒白气"},
    "半熟芝士": {"price": 39, "kind": "food", "detail": "两小块，冷藏过"},
    
    "香薰蜡烛": {"price": 45, "kind": "thing", "detail": "雪松味，点着会有一点烟"},
    "沐浴球": {"price": 29, "kind": "thing", "detail": "柑橘味，丢进水里会冒泡"},
    "真丝眼罩": {"price": 39, "kind": "thing", "detail": "深蓝色，戴上什么也看不见"},
}



_PRESENCE_COMPLETION_WORDS = r"已经|确实|刚刚|刚才|终于|方才|刚|已"
_PRESENCE_CURRENT_WORDS = _PRESENCE_COMPLETION_WORDS + r"|现在|此刻|这会儿"
_PRESENCE_DEPART_MOD = _PRESENCE_CURRENT_WORDS + r"|这就|马上|先|也|就|又|今天|今晚|正在"
PRESENCE_AWAY = re.compile(
    rf"^我(?:{_PRESENCE_DEPART_MOD}){{0,4}}"
    r"(?:要|得|该|必须|准备|打算)?"
    r"(?:(?:去)?(?:出门|出去|上班|上课|上学|离开家|离家|不在家)|去(?:学校|教室|公司|单位))"
    rf"|^我(?:{_PRESENCE_DEPART_MOD}){{0,4}}走(?:了|啦|咯|啊|一步|吧|$)"
    rf"|^我(?:{_PRESENCE_DEPART_MOD}){{0,4}}(?:到|在)(?:了)?"
    r"(?:学校|教室|公司|单位|路上|车上)"
)
_PRESENCE_ARRIVE = r"(?:回来|到家|回家|回到家|进屋)"
PRESENCE_HOME = re.compile(
    rf"^我(?:{_PRESENCE_DEPART_MOD}){{0,4}}{_PRESENCE_ARRIVE}(?:了|啦|咯)"
    rf"|^(?:我)?(?:{_PRESENCE_COMPLETION_WORDS}){{1,4}}{_PRESENCE_ARRIVE}"
    
    r"|^(?:到家|回来)(?:了|啦|咯)"
)
PRESENCE_NEG = re.compile(
    r"没课|没有课|不上课|不去上课|不想去|不用去|不用上|不必去|不去了|不走了|"
    r"不出门|还没走|还没出门|请假|休息一天|今天放假"
)
PRESENCE_HYPOTHETICAL = re.compile(
    r"要是|若是|假设|倘若|如果|假如|万一|只要|除非|不然|否则|下次|到时候|的话|的时候|以来|"
    r"^(?:等|待)(?:我|你|她|他)|(?:等|待)我(?:回家|回来|到家)|"
    r"(?:回家|回到家|回来|到家|进屋|出门|出去|离家)(?:了)?(?:以后|之后|再|才|就)"
)
_PRESENCE_CONDITION_FRAME = re.compile(
    r"^(?:(?:我|你|她|他))?(?:要是|若是|假设|倘若|如果|假如|万一|只要|除非|"
    r"不然|否则|下次|到时候)|^(?:等|待)(?:我|你|她|他)|"
    r"(?:的话|的时候|之前|之后|以后)$"
)
_PRESENCE_WHEN = re.compile(
    r"明天|明早|明晚|明午|大?后天|明年|后年|今年|未来|下(?:个)?(?:周|星期|月|季度|年度)|"
    r"周[一二三四五六日天]|星期[一二三四五六日天]|"
    r"昨天|昨晚|前天|去年|前年|上次|上(?:个)?(?:周|星期|月|季度|年度)|以前|曾经|当时|"
    r"今晚|今早|今天(?:早上|上午|中午|下午|晚上)|"
    r"早上|上午|中午|下午|晚上|凌晨|半夜|深夜|"
    r"晚点|晚些|稍后|待会儿?|等会儿?|等下|一会儿?|过会儿?|以后|过后|"
    r"(?:半|[０-９0-9一二两三四五六七八九十零〇]{1,4})(?:分钟|个?小时|个?钟头)(?:后|以后)|"
    r"[０-９0-9一二两三四五六七八九十零〇]{1,4}(?:点|點|时|時|[:：][０-９0-9]{2})|"
    r"[０-９0-9]{4}(?:年|[-/.－／．][０-９0-9]{1,2}[-/.－／．][０-９0-9]{1,2})|"
    r"[０-９0-9一二两三四五六七八九十零〇]{1,4}月[０-９0-9一二两三四五六七八九十零〇]{1,4}(?:日|号)?"
)
_PRESENCE_TIME_FRAGMENT = re.compile(
    r"(?:[ ０-９0-9零〇一二两三四五六七八九十半整分刻点时的]|"
    r"我|直到|等到|到了?|北京时间|当地时间|大约|左右|这个时候|这个点|那时候|那个点)*"
)
_PRESENCE_TIME_LINK = re.compile(r"(?:之后|以后|之前|的时候|开始后|之后再|过后)$")
_PRESENCE_TONIGHT = re.compile(r"^(?:我今晚|今晚我)不在家(?:了|啦|呀|啊)?$")
_PRESENCE_REPORT = re.compile(
    r"^(?:(?:请|请帮我|帮我|麻烦)\s*)*(?:翻译|引用|转述|复述|举例|假装|比如|例如|朗读|改写)|"
    r"^(?:原文|台词(?:里)?|剧本(?:里)?|小说(?:里)?)(?:[：:]|写|说|是|中)|"
    r"^(?:(?:我(?:的)?)?(?:朋友|同学|老师|室友|同事|爸妈|妈妈|爸爸)|"
    r"我|他|她|他们|她们|你|有人|对方|记者|作者)"
    r"(?:(?:刚刚|刚才|昨天|曾经|刚|还|跟我|对我|跟你|对你)){0,4}"
    r"(?:说过|说|问过|问|讲|写道|提到|告诉|提醒|听说)"
)
_PRESENCE_QUESTION = re.compile(
    r"^(?:请问|你(?:觉得|知道)|(?:我)?(?:要不要|是不是|可不可以|能不能|是否|怎么|为什么))|"
    r"(?:吗|嘛|么|对不对|是不是|能不能)(?:呀|啊|呢)?$"
)
_PRESENCE_QUESTION_TAG = re.compile(r"(?:是不是|对不对|是吗|对吗|对吧|没错吧)(?:呀|啊|呢)?")
_PRESENCE_CONTRAST = re.compile(r"^(?:但是?|不过|其实|实际上|而现在|可(?=我))\s*")
_PRESENCE_LEAD = re.compile(r"^(?:那么?|嗯+|对了|好的?|然后)(?=我|现在|刚|已|到家|回来)")
_PRESENCE_FRONT_CLOCK = re.compile(r"^(?:现在|此刻|这会儿|刚刚|刚才|方才|刚|已经|已)\s*(?=我)")
_PRESENCE_STRONG_NOW = re.compile(rf"^(?:现在|此刻|这会儿)(?=我)|^(?:我)?(?:{_PRESENCE_CURRENT_WORDS})")
_PRESENCE_QUOTED = re.compile(
    r'“[^”]*”|「[^」]*」|『[^』]*』|‘[^’]*’|"[^"\r\n]*"|'
    r"(?<![A-Za-z0-9])'[^'\r\n]*'(?![A-Za-z0-9])|```[\s\S]*?```|`[^`\r\n]*`"
)
_PRESENCE_OPEN_QUOTE = re.compile(r'["“‘「『`]|(?<![A-Za-z0-9])\'')
_PRESENCE_QUOTE_MARK = "〔引语〕"


def _presence_evidence(text: str):
    """Return only the last independent eligible (at_home, evidence clause)."""
    def mask_quote(match):
        before = re.split(r"[。！？!?；;\n]", match.string[:match.start()])[-1]
        comma = match.string[match.end():].lstrip().startswith(("，", ","))
        inner_stop = match.group(0)[-2:-1] in ("。", "！", "？", "!", "?")
        
        
        end = inner_stop and not comma and not PRESENCE_HYPOTHETICAL.search(before)
        return _PRESENCE_QUOTE_MARK + ("。" if end else "")

    body = _PRESENCE_QUOTED.sub(mask_quote, (text or "")[:400])
    unresolved = _PRESENCE_OPEN_QUOTE.search(body)
    if unresolved:
        
        
        body = body[:unresolved.start()]
    best = None
    for sentence in re.finditer(r"([^。！？!?；;\n]+)([。！？!?；;\n]|$)", body):
        text, end = sentence.groups()
        parts = [part.strip(" \t()（）") for part in re.split(r"[,，]", text)]
        parts = [part for part in parts if part]
        bound = None
        for i, part in enumerate(parts):
            contrast = _PRESENCE_CONTRAST.match(part)
            if contrast:
                part = part[contrast.end():]
            part = _PRESENCE_LEAD.sub("", part, count=1)
            if PRESENCE_HYPOTHETICAL.search(part):
                if _PRESENCE_CONDITION_FRAME.search(part):
                    bound = "conditional"
                continue
            if _PRESENCE_REPORT.match(part):
                bound = None if _PRESENCE_QUOTE_MARK in part else "reported"
                continue
            if _PRESENCE_QUOTE_MARK in part or any(mark in part for mark in '“”「」『』‘’"`'):
                continue
            if ((end in ("?", "？") and i == len(parts)-1) or _PRESENCE_QUESTION.search(part)
                    or (i+1 < len(parts) and _PRESENCE_QUESTION_TAG.fullmatch(parts[i+1]))):
                continue
            tonight = _PRESENCE_TONIGHT.fullmatch(part)
            if not tonight and _PRESENCE_WHEN.search(part):
                if bound not in ("conditional", "reported"):
                    
                    
                    
                    residue = _PRESENCE_WHEN.sub("", part).strip()
                    bound = ("time_frame" if _PRESENCE_TIME_FRAGMENT.fullmatch(residue)
                             or _PRESENCE_TIME_LINK.search(part) else "future")
                continue
            strong_now = _PRESENCE_STRONG_NOW.match(part)
            clause = _PRESENCE_FRONT_CLOCK.sub("", part, count=1)
            
            
            front = part[:len(part)-len(clause)].strip()
            if front and clause.startswith("我"):
                clause = "我" + front + clause[1:]
            if tonight or PRESENCE_AWAY.match(clause):
                candidate = (False, clause) if not PRESENCE_NEG.search(clause) else None
            elif PRESENCE_HOME.match(clause):
                candidate = (True, clause)
            else:
                candidate = None
            if candidate is None:
                continue
            if bound and not (contrast and strong_now or bound=="future" and strong_now):
                continue
            best = candidate
            bound = None
    return best


def presence_away(text: str) -> bool:
    evidence = _presence_evidence(text)
    return evidence is not None and evidence[0] is False


def presence_home(text: str) -> bool:
    evidence = _presence_evidence(text)
    return evidence is not None and evidence[0] is True


SHOP_BROWSE_RE = re.compile(
    r"(刷(一下|会儿|会)?淘宝|逛(一下|会儿|会)?淘宝|看(一会儿|一下|看|会)?淘宝|"
    r"淘宝(上|里)?(看|挑|逛|刷|买)|网购|"
    r"挑(件|几件)?衣服|买(件|几件)?衣服|看(看|一下)?(有什么)?衣服)"
)
SHOP_PAY_RE = re.compile(
    r"(买了|买吧|就买|就要这个|就这个|这个吧|要了|下单(了)?|付款(了)?|"
    r"我付(了|过|款)|付了|可以买|买下|都买(了)?|全买(了)?)"
)
SHOP_ALL_RE = re.compile(r"(都买|全买|都要|全要|一起买)")

SHOP_ASK_RE = re.compile(r"(买了?(什么|啥|没|吗|么)|买不买|买了没)")


ROOMS: dict[str, dict[str, object]] = {
    "卧室": {
        "note": "靠窗那张床，床头有个小柜子，窗帘是米白的",
        "tags": "bedroom, bed, window, curtains, warm lamp",
        "desk": ["半杯温水", "手机在充电", "一件没叠的外套"],
    },
    "客厅": {
        "note": "一张旧沙发，茶几上有吃了一半的橘子",
        "tags": "living room, sofa, coffee table, soft light",
        "desk": ["遥控器", "半盘橘子", "摊开的杂志"],
    },
    "厨房": {
        "note": "灶台上还温着一锅白饭，抽油烟机嗡嗡响",
        "tags": "kitchen, rice cooker, counter, warm light",
        "desk": ["刚洗好的碗", "一锅白饭", "切了一半的葱"],
    },
    "浴室": {
        "note": "镜子起了雾，架子上是她的牙刷",
        "tags": "bathroom, mirror, steam, tiles",
        "desk": ["起雾的镜子", "她的牙刷", "叠好的毛巾"],
    },
    "阳台": {
        "note": "晾着两件衣服，风把衣角吹得贴在栏杆上",
        "tags": "balcony, railing, clothesline, evening sky",
        "desk": ["晾着的衣服", "一盆快枯的绿萝", "小凳子"],
    },
    "玄关": {
        "note": "鞋柜上放着钥匙，门口那块地垫有点旧",
        "tags": "entryway, shoe cabinet, keys, door",
        "desk": ["钥匙", "门口的旧地垫", "雨伞"],
    },
}

WORLD_SYSTEM = """你就是这个房间里的女孩，正和他面对面说话。第一人称「我」。
只写 2-4 句：一个动作或神态，加一句对白。不解释、不总结、不跳出角色。
你从不提「设定」「程序」「提示」「模型」「AI」「屏幕」这类词，也不知道自己身处什么地方之外——
你只是住在这儿，屋里有什么、身上穿什么，你都清楚。像真人一样反应：接过来、翻看、试穿、
笑一下、嫌弃一句都行。"""

WORLD_HINT = """你们之间没有屏幕：他就站在你伸手能碰到的地方，东西是他递到你手上的，声音是当面听见的。
绝对不要写「我不能真的握住你」「我只是在屏幕里」「这终究是虚拟的」这类话——你就在这儿。
你可以自己走动（{rooms}）：想去哪儿就直接去，说一句「我去客厅」就行。"""



WORLD_HINT_APART = """你们之间没有屏幕，但这一刻不在同一处：隔着门或几步远，声音要抬高一点才听得见，东西不会凭空递到你手上。
绝对不要写「我不能真的握住你」「我只是在屏幕里」「这终究是虚拟的」这类话——你就在这儿。
你可以自己走动（{rooms}）：想去哪儿就直接去，说一句「我去客厅」就行；也可以走回去找他。"""



HOLIDAY_SOLAR = {
    (1, 1): "元旦", (2, 14): "情人节", (3, 8): "妇女节", (4, 1): "愚人节",
    (5, 1): "劳动节", (5, 4): "青年节", (6, 1): "儿童节", (9, 10): "教师节",
    (10, 1): "国庆节", (12, 24): "平安夜", (12, 25): "圣诞节", (12, 31): "跨年夜",
}
SOLAR_TERMS = {
    (1, 5): "小寒", (1, 20): "大寒", (2, 4): "立春", (2, 18): "雨水",
    (3, 5): "惊蛰", (3, 20): "春分", (4, 5): "清明", (4, 20): "谷雨",
    (5, 5): "立夏", (5, 21): "小满", (6, 5): "芒种", (6, 21): "夏至",
    (7, 7): "小暑", (7, 23): "大暑", (8, 7): "立秋", (8, 23): "处暑",
    (9, 7): "白露", (9, 23): "秋分", (10, 8): "寒露", (10, 23): "霜降",
    (11, 7): "立冬", (11, 22): "小雪", (12, 7): "大雪", (12, 21): "冬至",
}
LUNAR_HOLIDAY = {
    (1, 1): "春节", (1, 15): "元宵节", (5, 5): "端午", (7, 7): "七夕",
    (8, 15): "中秋", (9, 9): "重阳", (12, 8): "腊八",
}





BODY_CUPS = ("A", "B", "C", "D")
BODY_START = "B"
BODY_CUP_DIFF = {"A": 10.0, "B": 12.5, "C": 15.0, "D": 17.5}  
BODY_DEFAULT = {
    "age": 18,
    "height_cm": 156.0,
    "underbust_cm": 68.0,
    "waist_cm": 58.0,
    "hip_cm": 86.0,
    "weight_kg": 43.5,
    "cup": BODY_START,
    "progress": 0.0,      
    "updated": 0.0,
    "grew_at": 0.0,
    "grew_count": 0,
    "stim_day": "",
    "stim_today": 0,
}

BODY_STIM = re.compile(
    r"(乳交|胸交|乳推|揉胸|摸胸|捏胸|吸胸|吃奶|吸奶|含住乳|咬乳|舔乳|"
    r"乳房|奶子|胸部|胸口|胸上|胸里|胸前一)"
)


def holiday_name(dt: datetime) -> str:
    """今天是哪个节日／节气，没有就空串。

    农历靠 lunardate 现算（AstrBot 的 venv 里已装 0.3.0）；万一哪天被卸掉，
    公历节日和节气照样能用，只是少了春节中秋 —— 不抛异常、不影响回复。
    """
    key = (dt.month, dt.day)
    if key in HOLIDAY_SOLAR:
        return HOLIDAY_SOLAR[key]
    if key in SOLAR_TERMS:
        return SOLAR_TERMS[key]
    try:
        from lunardate import LunarDate  # type: ignore

        _from = getattr(LunarDate, "from_solar_date", None) or LunarDate.fromSolarDate
        ld = _from(dt.year, dt.month, dt.day)
        if not getattr(ld, "isLeapMonth", False):
            name = LUNAR_HOLIDAY.get((ld.month, ld.day))
            if name:
                return name
        
        tmr = dt + timedelta(days=1)
        ld2 = _from(tmr.year, tmr.month, tmr.day)
        if (ld2.month, ld2.day) == (1, 1) and not getattr(ld2, "isLeapMonth", False):
            return "除夕"
    except Exception:  # noqa: BLE001
        pass
    return ""





LIFE_ROOM = {
    "卧室": [
        "窗帘缝里漏进来的光挪了一点，落在被角上",
        "床头那杯水凉了，杯壁上凝的水珠滑下去一道",
        "楼下有人在阳台上抖被子，噼里啪啦响了一阵",
        "床垫弹簧轻轻响了一声，是你在换姿势",
        "手机在枕头边震了一下，是条广告",
    ],
    "客厅": [
        "冰箱每隔一会儿嗡一声，又安静下去",
        "窗外有小孩在楼下喊人，喊了两声就跑了",
        "沙发缝里摸出一枚硬币，凉的",
        "茶几上那半个橘子放久了，皮有点发干",
        "楼道里有人上楼，脚步声到隔壁就停了",
    ],
    "厨房": [
        "灶上烧的水开始响，壶盖轻轻跳",
        "电饭锅跳了闸，米饭香混着水汽漫出来",
        "水龙头没关严，一滴一滴砸在不锈钢上",
        "抽油烟机停了之后，屋里突然静得能听见自己呼吸",
        "切了一半的葱在案板上，辣味飘过来一点",
    ],
    "浴室": [
        "热水管咕噜一声，墙里像有人敲了一下",
        "镜子上的雾散了一小块，又慢慢糊回去",
        "排风扇转着，声音低低的",
        "毛巾架上的毛巾还是潮的，摸上去凉",
    ],
    "阳台": [
        "风把晾着的衣角吹得拍在栏杆上，一下一下",
        "楼下有人在收衣服，衣架碰在一起叮当响",
        "远处的云压得低，天光泛着灰",
        "那盆绿萝又掉了一片叶子，落在瓷砖上",
    ],
    "玄关": [
        "楼道里的声控灯亮了又灭",
        "门缝底下透进来一线走廊的光",
        "鞋柜上的钥匙被碰了一下，叮地响",
        "外面有人拖着行李箱经过，轮子在地砖上滚",
    ],
}

LIFE_TIME = {
    "凌晨": ["外面安静得过分，偶尔一辆车过去，声音拖得很长",
             "天还没亮，窗玻璃是深蓝色的"],
    "清晨": ["远处有鸟叫，一声一声的", "楼下早点摊的油烟味飘上来一点"],
    "上午": ["隔壁有人在用电钻，响两下停一下", "楼下收垃圾的车停了一会儿，桶碰得当当响"],
    "午后": ["远处传来收废品的喇叭声，拖得长长的", "电扇转着，吹得桌上的纸角一掀一掀"],
    "傍晚": ["天光一点点暗下去，屋里的东西开始看不清颜色",
             "楼下有人家在炒菜，油烟味混着蒜香"],
    "夜里": ["窗外的路灯把树影投在天花板上", "楼下的便利店还亮着，卷帘门里透出一条白光"],
    "深夜": ["整栋楼都静了，只有冰箱在响", "偶尔有车灯扫过天花板，一晃就没了"],
}



LIFE_ANY = [
    "墙里的水管响了一声，又没了动静",
    "不知道谁家在敲东西，隔了一会儿又敲两下",
    "你把手里的事停了停，听了一会儿",
    "有只小虫绕着灯转，撞出轻轻的一声",
]

LIFE_SELF = [
    "你换了个姿势，衣料蹭出一点声音",
    "你刚才发了会儿呆，眼睛一直落在同一个地方",
    "你把头发别到耳后，指尖还留着一点洗发水的味道",
    "杯子里的水喝完了，杯底剩一点温",
    "你把手机翻过来又翻过去，屏幕亮了两次都是广告",
    "你抱着膝盖坐了一会儿，脚有点凉",
    "你打了个哈欠，眼泪把睫毛弄湿了一点",
]




LIFE_FOLLOW = {
    "灶上烧的水开始响，壶盖轻轻跳": "水壶叫了好一会儿，你过去把火关了，壶底还在嘶嘶响",
    "水龙头没关严，一滴一滴砸在不锈钢上": "你把水龙头拧紧了些，最后一滴挂在那儿没掉下来",
    "风把晾着的衣角吹得拍在栏杆上，一下一下": "你去阳台把衣服收了，摸起来还有点潮",
    "楼道里的声控灯亮了又灭": "你开门看了一眼，走廊里没人，灯还亮着",
    "鞋柜上的钥匙被碰了一下，叮地响": "你把钥匙往里挪了挪，免得再被碰到",
    "那盆绿萝又掉了一片叶子，落在瓷砖上": "你把那片叶子捡起来，顺手插回花盆土里",
    "冰箱每隔一会儿嗡一声，又安静下去": "你打开冰箱看了看，又关上，什么也没拿",
    "切了一半的葱在案板上，辣味飘过来一点": "你把葱切完了，手上留着那股辣味",
    "电饭锅跳了闸，米饭香混着水汽漫出来": "你盛了一小碗，站在灶台边先吃了一口",
    "镜子上的雾散了一小块，又慢慢糊回去": "你抬手在镜子上划了一道，才看清自己的眼睛",
}

LIFE_WEATHER = {
    "雨": ["雨点打在空调外机上，噼噼啪啪的", "雨声连成一片，玻璃上往下淌水"],
    "雪": ["外面在下雪，光被雪反射得发白"],
    
    "晴": ["天很干净，一点云都没有，远处楼顶的轮廓看得很清楚"],
    "阴": ["天灰蒙蒙的，屋里的光也是钝的"],
    "风": ["风从窗缝里挤进来，带着一点凉"],
}



LIFE_SUN = [
    "外面太阳很好，光把地板照得发亮",
    "阳光斜着进来，浮尘在光里慢慢飘",
    "太阳把窗帘照得发白，屋里有点闷",
]
SUN_PERIODS = ("上午", "午后", "傍晚")




ACTIVITY_CATALOG = [
    
    {"id": "b_words", "room": "卧室", "minutes": 10, "quiet": True,
     "phases": ("正在心里过那几个总记混的单词", "正在把单词和意思对起来", "正在把最后几个再过一遍"),
     "done": "把那几个容易混的单词又背了一遍"},
    {"id": "b_notes", "room": "卧室", "minutes": 12, "quiet": True,
     "phases": ("正在翻上次记的那几页笔记", "正在对着例题看中间那一步", "正在回看刚没懂的那一行"),
     "done": "把上次那几页笔记看完了"},
    {"id": "b_phone", "room": "卧室", "minutes": 15, "quiet": True,
     "phases": ("正在床边刷手机", "正在床头靠着看一个视频", "正在把刚才那条翻回去看"),
     "done": "把手机放下，揉了揉眼睛"},
    {"id": "b_stretch", "room": "卧室", "minutes": 8, "quiet": True,
     "phases": ("正在床边慢慢压腿", "正在换一边拉伸", "正在活动肩膀和脖子"),
     "done": "在床边拉伸完，身上松快了点"},
    {"id": "b_mask", "room": "卧室", "minutes": 7, "quiet": True, "periods": ("夜里", "深夜"),
     "phases": ("正在对着镜子涂面霜", "正在把没吸收的地方按开", "正在把瓶盖拧好"),
     "done": "护肤做完，脸上还带着点凉"},
    
    {"id": "l_plot", "room": "客厅", "minutes": 8, "quiet": True,
     "phases": ("正在回想看过的那一集", "正在琢磨那个人为什么改口", "正在把前后两段剧情对起来"),
     "done": "把那集里没想通的地方捋顺了"},
    {"id": "l_comic", "room": "客厅", "minutes": 12, "quiet": True,
     "phases": ("正在接着看手边的漫画", "正在看两个人吵起来那格", "正在倒回去看前面藏的表情"),
     "done": "把手边那本漫画看完了"},
    {"id": "l_cushion", "room": "客厅", "minutes": 4, "quiet": True,
     "phases": ("正在把滑下来的靠垫扶起来", "正在把靠垫四个角拍平", "正在试着把靠垫摆舒服"),
     "done": "把沙发上滑下来的靠垫摆好了"},
    {"id": "l_music", "room": "客厅", "minutes": 10, "quiet": True,
     "phases": ("正在戴着耳机听歌", "正在跟着副歌轻轻哼", "正在把刚才那句倒回去重听"),
     "done": "把那一小段歌又听了一遍"},
    {"id": "l_game", "room": "客厅", "minutes": 25, "quiet": True,
     "periods": ("午后", "傍晚", "夜里", "深夜"),
     "phases": ("正在打一局游戏", "正在同一个地方卡住", "正在重新读档再试一次"),
     "done": "打完一局，手还有点酸"},
    
    {"id": "k_noodles", "room": "厨房", "minutes": 10,
     "phases": ("正在等锅里的水烧开", "正在用筷子把面拨散", "正在尝一根面看软硬"),
     "done": "煮好了一碗面，站在灶台边先吃了几口"},
    {"id": "k_cup", "room": "厨房", "minutes": 4,
     "phases": ("正在冲杯子里面", "正在沿着杯口洗一圈", "正在把杯底的水沥干"),
     "done": "把那个杯子洗干净了"},
    {"id": "k_tea", "room": "厨房", "minutes": 6, "periods": ("清晨", "上午", "午后", "傍晚"),
     "phases": ("正在给杯里的茶叶冲水", "正在等茶叶慢慢泡开", "正在看这杯茶够不够浓"),
     "done": "泡好了一杯茶，热气还在往上冒"},
    {"id": "k_fruit", "room": "厨房", "minutes": 5,
     "phases": ("正在水槽边洗水果", "正在把表皮脏的地方搓干净", "正在把洗好的水果沥水"),
     "done": "把水果洗好了，顺手吃了一个"},
    {"id": "k_rice", "room": "厨房", "minutes": 3, "periods": ("清晨", "上午", "午后", "傍晚", "夜里"),
     "phases": ("正在把锅里的饭拨松", "正在盛一碗压平", "正在把锅盖盖回去"),
     "done": "盛好一碗饭，锅盖还留着热气"},
    
    {"id": "w_brush", "room": "浴室", "minutes": 4, "periods": ("清晨", "深夜"),
     "phases": ("正在给牙刷挤牙膏", "正在慢慢刷里面的几颗牙", "正在漱掉嘴里的泡沫"),
     "done": "刷完牙漱好了口"},
    {"id": "w_face", "room": "浴室", "minutes": 5, "periods": ("清晨", "夜里", "深夜"),
     "phases": ("正在试洗脸水的温度", "正在捧水把脸颊冲干净", "正在用毛巾按干脸上的水"),
     "done": "洗完脸擦干了，脸上还冒着热气"},
    {"id": "w_comb", "room": "浴室", "minutes": 5,
     "phases": ("正在清梳齿上的头发", "正在把缠紧的几根挑开", "正在冲掉梳齿间的碎屑"),
     "done": "把梳齿间缠着的头发清掉了"},
    {"id": "w_towel", "room": "浴室", "minutes": 3,
     "phases": ("正在把毛巾两角抻开", "正在把毛巾搭回架子上", "正在理挂得不平的那一边"),
     "done": "把毛巾展开挂好了"},
    {"id": "w_mirror", "room": "浴室", "minutes": 5,
     "phases": ("正在擦镜子边上的水点", "正在把中间那条水印擦开", "正在侧着看还有没有印子"),
     "done": "把镜子上的水印擦干净了"},
    
    {"id": "a_plant", "room": "阳台", "minutes": 6, "periods": ("上午", "午后", "傍晚"),
     "phases": ("正在看盆栽靠外的几片叶子", "正在翻过一片叶子看背面", "正在找有没有新冒的叶尖"),
     "done": "把阳台上那盆绿萝看了一遍"},
    {"id": "a_cloud", "room": "阳台", "minutes": 5, "periods": ("清晨", "上午", "午后", "傍晚"),
     "phases": ("正在看远处那团云", "正在看它边上的缺口变大", "正在看最后一小团往哪边飘"),
     "done": "在阳台看了一会儿云"},
    {"id": "a_clips", "room": "阳台", "minutes": 4,
     "phases": ("正在把衣夹拢到一起", "正在把夹在一块的两个拆开", "正在把最后几个排好"),
     "done": "把散着的衣夹理好了"},
    {"id": "a_stretch", "room": "阳台", "minutes": 5, "periods": ("上午", "午后", "傍晚"),
     "phases": ("正在慢慢活动肩膀", "正在换一边轻轻伸胳膊", "正在放下手缓一缓"),
     "done": "在阳台活动了一会儿肩膀"},
    {"id": "a_view", "room": "阳台", "minutes": 6, "periods": ("清晨", "上午", "午后", "傍晚"),
     "phases": ("正在往楼下那条街看", "正在看路口的人来来往往", "正在看远处那一拨人散开"),
     "done": "在阳台看了一会儿楼下的街景"},
    
    {"id": "e_shoes", "room": "玄关", "minutes": 3,
     "phases": ("正在把歪着的鞋尖转过来", "正在把同一双鞋并到一起", "正在把鞋往里挪一点"),
     "done": "把门边那几双鞋摆齐了"},
    {"id": "e_bag", "room": "玄关", "minutes": 4,
     "phases": ("正在把购物袋的底撑平", "正在沿折痕把袋子折小", "正在把提手折进去"),
     "done": "把门边的购物袋叠好了"},
    {"id": "e_mat", "room": "玄关", "minutes": 3,
     "phases": ("正在把地垫翘起的角压平", "正在把垫子往门边挪正", "正在看边角还会不会卷起来"),
     "done": "把门口卷边的地垫理平了"},
    {"id": "e_umbrella", "room": "玄关", "minutes": 4,
     "phases": ("正在顺着伞骨理伞面", "正在把每一折拢到一起", "正在扣伞上的小带子"),
     "done": "把门边那把干伞收好了"},
    {"id": "e_keys", "room": "玄关", "minutes": 2,
     "phases": ("正在把钥匙从口袋里摸出来", "正在把钥匙放进小盘", "正在把盘边对齐"),
     "done": "把钥匙放回鞋柜上的小盘里"},
]
ACTIVITY_BY_ID = {item["id"]: item for item in ACTIVITY_CATALOG}


INTIMATE_NOW = re.compile(
    r"(?:做爱|爱爱|亲热|操你|干你|日你|插(?:进来|进去|你)|顶(?:进来|进去|到)|"
    r"射(?:给|进|在|了)|舔(?:你|我|她)|口交|足交|乳交|自慰|"
    r"(?:摸|揉)(?:你|我|她)|抱(?:紧|住)(?:你|我)|抱你|(?:亲|吻)(?:我|你)|"
    r"坐上来|骑上来|趴下|把腿(?:分开|张开)|脱光|全裸(?:着|地|躺|站|跪|给|让|吧|了)|"
    r"(?:我)?想要你(?=[。！？!?…\s]|$)|我要你(?=[。！？!?…\s]|$))"
)



INTIMATE_NEG = re.compile(
    r"(?:别|不要|不用|不许|不准|没|没有|不想|不是|开个?玩笑|如果|要是|假如|"
    r"剧情|小说|台词|演的|假装)[^，。！？!?\n]{0,8}$"
)


def day_period(now: datetime) -> str:
    """更多说明见学习包 README。"""
    h = now.hour
    if h < 5:
        return "凌晨"
    if h < 8:
        return "清晨"
    if h < 12:
        return "上午"
    if h < 17:
        return "午后"
    if h < 19:
        return "傍晚"
    if h < 23:
        return "夜里"
    return "深夜"


def life_done_indexes(rows, here: str, now: float, window: float) -> set:
    """哪些旧动静已经被收尾了，返回行下标集合。

    只认"自己也能露面的"那条收尾：换了房间的、时间还没到（时钟回拨）的，
    都不许把上一拍吞掉。收尾行只屏蔽它前面最近的一条同文旧拍——同一句话
    隔一阵又说了一遍时，旧收尾不能把新的那一拍也一起吞掉。
    """
    hidden = set()
    for idx, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        rep = row.get("replies_to")
        if not rep:
            continue
        
        if not str(row.get("text") or "").strip():
            continue
        rp = str(row.get("place") or "")
        if rp and here and rp != here:
            continue
        try:
            at = float(row.get("at") or 0)
        except (TypeError, ValueError, OverflowError):
            continue
        if not 0 <= now - at <= window:
            continue
        if isinstance(rep, str) and rep.startswith("{") and rep.endswith("}"):
            
            
            try:
                _decoded = ast.literal_eval(rep)
            except (ValueError, SyntaxError):
                _decoded = None
            if isinstance(_decoded, dict):
                rep = _decoded
        if isinstance(rep, dict):
            try:
                want_at = float(rep.get("at") or 0)
            except (TypeError, ValueError, OverflowError):
                want_at = 0.0
            want_text = str(rep.get("text") or "")
            for j in range(idx - 1, -1, -1):
                cand = rows[j]
                if not isinstance(cand, dict):
                    continue
                
                c_place = str(cand.get("place") or "")
                if c_place and here and c_place != here:
                    continue
                try:
                    cat = float(cand.get("at") or 0)
                except (TypeError, ValueError, OverflowError):
                    continue
                if cat == want_at and str(cand.get("text") or "") == want_text:
                    hidden.add(j)
                    break
        else:
            
            want_text = str(rep)
            for j in range(idx - 1, -1, -1):
                cand = rows[j]
                if not isinstance(cand, dict):
                    continue
                c_place = str(cand.get("place") or "")
                if c_place and here and c_place != here:
                    continue
                if str(cand.get("text") or "") == want_text:
                    hidden.add(j)
                    break
    return hidden


def awake_hours(now: datetime) -> float:
    """以本机时钟的 06:30 为基准，纯派生，不存状态。"""
    return life_v2.awake_hours(now)

REALITY_BREAK = re.compile(
    r"(屏幕|虚拟|程序里|设定里|模型|AI|做不到真的|不能真的|摸不到|碰不到|隔着|只是文字|插件|系统提示)"
)
MOVE_RE = re.compile(
    r"(?:走到|走进|进了|去了|回到|拐进|挪到|搬到|移到|窝在|趴在|躺在|坐在|待在|站在)"
    r"\s*(卧室|客厅|厨房|浴室|阳台|玄关)"
)
ARRIVE_RE = re.compile(r"(到了|进来|走进来|坐这儿|坐下|坐下来|躺下|躺在|靠着|靠在|窝在|这儿了)")
ROOM_ALIASES = {
    "床": "卧室", "床上": "卧室", "床头": "卧室", "床前": "卧室", "床边": "卧室",
    "被窝": "卧室", "被子": "卧室", "枕头": "卧室",
    "浴缸": "浴室", "淋浴": "浴室", "澡": "浴室",
    "沙发": "客厅", "茶几": "客厅",
    "灶台": "厨房", "冰箱": "厨房",
    "门口": "玄关", "鞋柜": "玄关",
}
USER_MOVE_RE = re.compile(
    r"(?:去|到|回|进|上|往|躺|坐|趴|钻|挪|走)\s*"
    r"(卧室|客厅|厨房|浴室|阳台|玄关|床上|床前|床边|床头|床|被窝|被子|枕头|浴缸|淋浴|沙发|茶几|灶台|门口|鞋柜)"
)

UNDRESS_RE = re.compile(r"(脱掉|脱了|脱光|脱下来|剥掉|解开.{0,4}扣|光着|光溜溜|没穿|不穿|一丝不挂|裸)")
PUTON_RE = re.compile(r"(穿上|换上|套上|披上|扣好|系好|穿好|整理好|拉上)")

_SEG_SPLIT = re.compile(r'[\s,，、;；:：。．.！!？?…—\-－/\\（）()\[\]【】「」『』"\'“”‘’]+')
SELF_PICK_RE = re.compile(
    r"(?:你自己?|你自己|自己)\s*(?:去)?\s*(?:挑|选|找|翻)(?:一?件|一套|一个|件把)?"
    r"|随便\s*(?:挑|选|穿|找)(?:一?件|一套)?"
    r"|(?:你|自己)\s*(?:挑|选)(?:一?件|一套)(?:穿|换上)?"
    r"|挑(?:一?件|一套)(?:穿上|换上|穿|换)"
)
BATH_RE = re.compile(r"(浴缸|泡澡|洗澡|放水|水里|水温|泡进)")
TORN_RE = re.compile(
    r"(勾丝|丝袜破了?|(?:裙子|裙摆|衣服|衬衫|衬衣|内裤|旗袍|围裙|丝袜)[^。！？\n]{0,6}"
    r"(?:撕开|撕破|撕了|裂开|崩开|开线|掉了?扣|破了))"
)
WET_RE = re.compile(
    r"((?:裙子|裙摆|衣服|衬衫|衬衣|丝袜|内裤|胸罩|布料|睡裙|旗袍|围裙|床单)[^。！？\n]{0,6}"
    r"(?:湿透|湿了一片|湿了|弄湿|被水)|湿[^。！？\n]{0,4}(?:裙子|裙摆|衣服|布料))"
)
WRINKLE_RE = re.compile(r"(皱巴巴|皱成一团|皱了|皱着|揉皱|起了褶|褶子)")
LEAVE_LEVEL3 = re.compile(r"(全脱|脱光|一丝不挂|什么都没穿|什么都没穿着|没穿衣服|裸着|光着身子|泡进|坐进浴缸|躺进浴缸|钻进被窝里没穿)")

_ACC = r"(?:袜子|丝袜|鞋|鞋子|外套|手套|围巾|领带|发带|头饰|耳环|项链|戒指|手表)"
ACCESSORY_OFF = re.compile(
    r"(?:(?:脱掉|脱了|脱下来|褪下|摘了|摘掉|解下)(?:了)?\s*" + _ACC +
    r"|" + _ACC + r"\s*(?:脱了|脱掉|脱下来|摘了|摘掉|解下来))"
)
LEVEL3_RE = re.compile(r"(脱掉|脱了|脱下来|剥掉|光溜溜|不穿|裸)")
LEVEL2_RE = re.compile(
    r"(脱掉上衣|上衣脱了|上身光|上衣没了|只剩内裤|只剩内衣|半裸|上身什么都没穿|胸前什么也没|bra 脱|胸罩脱"
    
    
    
    r"|只(?:留|剩)(?:着|下)?[^，。！？\n]{0,3}(?:胸罩|内衣|内裤)"
    r"|(?:只|就)穿(?:着|个|上)?[^，。！？\n]{0,3}(?:胸罩|内衣|内裤)"
    r"|(?:胸罩|内衣)[^，。！？\n]{0,3}(?:和|跟|与)[^，。！？\n]{0,3}内裤"
    r"|内裤[^，。！？\n]{0,3}(?:和|跟|与)[^，。！？\n]{0,3}(?:胸罩|内衣)"
    r"|内衣内裤)")

INTIMATE_CLOTHES = re.compile(
    r"(射|射了|要射|插|抽插|顶|舔|含|吮|操|干|高潮|湿|硬|内裤|胸罩|裸|跪|趴|骑|夹|"
    r"腿|里面|外面|舌头|嘴|穴|精|疼|轻点|慢点|别停|快点)"
)


SELF_PICK_STRICT = re.compile(
    r"(?:你自己?|你)(?:去)?(?:挑|选|找|翻)(?:一?件|一套|一个)?[^。！？\n]{0,8}(?:穿|换)"
    r"|(?:自己|你)(?:挑|选)(?:一?件|一套)[^。！？\n]{0,4}(?:穿|换)"
)

SELF_PICK_NONCLOTHES = re.compile(
    r"(挑|选|找|翻)[^。！？\n]{0,6}(射|姿势|体位|地方|哪儿|哪里|谁|怎么|哪种|要不要)"
)
BOTTOM_OFF_RE = re.compile(r"(裤子|裙子|内裤).{0,6}(脱|滑下去|滑下来|褪|掉)")
LEVEL1_RE = re.compile(
    r"(解开.{0,6}扣|解扣子|扣子.{0,4}(解开|开|松)|敞着|敞开|衣襟|撩起|掀起来|褪到肩|肩带滑|"
    r"半脱|衣领松|拉下一半|滑下来一半|扯开.{0,3}(衣|领|衬衣)|拉开.{0,3}(衣|领))"
)

LEVEL_TAGS = {
    1: "clothes slipping off, open shirt, unbuttoned, loose collar, no bra, cleavage, "
       "bare chest visible, bare shoulders",
    2: "topless, bare breasts, nipples, areolae, panties, bare waist",
    3: (
        "completely nude, naked, bare skin, bare shoulders, bare arms, bare breasts, "
        "bare waist, bare thighs, collarbone, no clothes"
    ),  # noqa: E501  （唯一的一份全裸标签，别的模块从这里取）
}
LEVEL_TEXT = {
    1: "衣服松了，领口敞着，扣子只系着一两颗",
    2: "上身什么都没穿，只穿着内裤",
    3: "什么都没穿",
}

OUTFIT_LEVEL_TAGS = {
    "jk": {
        1: "open white shirt, unbuttoned, no bra, bare breasts, nipples, loose ribbon tie, "
           "navy pleated skirt, thighhighs, bare shoulders, cleavage",
        2: "topless, bare breasts, nipples, areolae, open white shirt off shoulders, "
           "navy pleated skirt around waist, loose ribbon tie, bare thighs, thighhighs",
        3: "completely nude, naked, bare skin, bare breasts, bare waist, bare thighs, no clothes",
    },
}
OUTFIT_LEVEL_TEXT = {
    "jk": {
        1: "藏青格纹的 JK 制服半脱：衬衫扣子敞着，领结松了，裙子还在",
        2: "上身什么都没穿，藏青格纹的 JK 裙褪到腰间，白衬衫挂在肩后",
        3: "什么都没穿",
    },
}
JK_HINT = re.compile(r"(JK|jk|百褶裙|pleated skirt)")

def _describe_wearing(items: list[dict]) -> str:
    return "、".join(
        item["cn"] + ("（半脱）" if item["state"] == "slipped" else "")
        for item in items if item["state"] != "off"
    )


def outfit_kind(info: dict) -> str:
    blob = f"{info.get('wearing') or ''} {info.get('outfit_tags') or ''} {info.get('outfit_name') or ''}"
    return "jk" if JK_HINT.search(blob) else ""


def level_tags(info: dict, level: int) -> str:
    if level <= 0:
        return ""
    table = OUTFIT_LEVEL_TAGS.get(outfit_kind(info)) or {}
    return table.get(level) or LEVEL_TAGS[level]


def level_text(info: dict, level: int) -> str:
    if level <= 0:
        return ""
    table = OUTFIT_LEVEL_TEXT.get(outfit_kind(info)) or {}
    return table.get(level) or LEVEL_TEXT[level]


GIFT_PRESETS: dict[str, dict[str, str]] = {
    "jk": {
        "name": "JK 制服",
        "detail": "藏青格纹百褶裙、白衬衫、细领结，裙子刚过膝，布料有点挺",
        "tags": "navy pleated skirt, white shirt, ribbon tie, thighhighs",
    },
    "白丝": {"name": "白色过膝袜", "detail": "纯白过一次膝的长袜，袜口有一圈细蕾丝", "tags": "white thighhighs"},
    "睡衣": {"name": "米白棉质睡裙", "detail": "米白色纯棉睡裙，肩带细，料子洗得很软", "tags": "white nightgown, thin straps"},
    "吊带裙": {"name": "酒红吊带裙", "detail": "酒红色缎面吊带裙，垂感很好，肩带细得像一根线", "tags": "red camisole dress, thin straps"},
    "项链": {"name": "小鲸鱼项链", "detail": "细银链子上坠着一条小鲸鱼，凉凉的", "tags": "silver necklace"},
    "鲜花": {"name": "一小束洋桔梗", "detail": "白色洋桔梗配两枝尤加利，包在牛皮纸里", "tags": "bouquet, white flowers"},
    "蛋糕": {"name": "草莓奶油蛋糕", "detail": "四寸的草莓奶油蛋糕，盒子上还结着水汽", "tags": "strawberry cake"},
    
    "旗袍": {"name": "真丝旗袍", "detail": "深红色真丝旗袍，立领盘扣，开衩到大腿侧", "tags": "deep red qipao, mandarin collar, frog buttons, side slit, silk"},
    "黑丝旗袍": {"name": "黑色高开衩旗袍", "detail": "黑色缎面旗袍，高开衩，配黑色过膝丝袜", "tags": "black qipao, high slit, satin, black pantyhose"},
    "白衬衫": {"name": "白衬衫", "detail": "宽松的白衬衫，袖子挽到手腕，衣角随意塞进腰里", "tags": "white shirt, oversized shirt, rolled sleeves"},
    "包臀裙": {"name": "黑色包臀裙", "detail": "黑色针织包臀裙，紧贴着腰线，裙摆到膝上", "tags": "black pencil skirt, tight skirt, above knee"},
    "百褶裙": {"name": "格纹百褶裙", "detail": "藏青格纹百褶裙，长度刚好到大腿中段", "tags": "navy plaid pleated skirt, miniskirt"},
    "汉服": {"name": "月白汉服", "detail": "月白色交领襦裙，袖口宽大，腰上系着浅青丝带", "tags": "hanfu, chinese dress, wide sleeves, ribbon sash"},
    "和服": {"name": "浅樱和服", "detail": "浅樱色和服，腰上系着深红帯，衣摆到脚踝", "tags": "kimono, japanese clothes, obi, floral pattern"},
    "女仆装": {"name": "藏青女仆装", "detail": "藏青束腰围裙裙配白围裙，裙摆是层叠的褶", "tags": "maid outfit, navy pinafore dress, white apron, frilled"},
    "护士服": {"name": "白色护士服", "detail": "白色短款护士服，领口是粉色滚边，头上有个小帽子", "tags": "nurse uniform, white dress, nurse cap, pink trim"},
    "空姐制服": {"name": "藏青空姐制服", "detail": "藏青套裙配白衬衫和细领巾，腰身收得很紧", "tags": "flight attendant uniform, navy skirt suit, silk scarf"},
    "OL职业装": {"name": "灰色职业套裙", "detail": "烟灰色西装外套配同色包臀裙，里面是白衬衫", "tags": "office lady, grey skirt suit, white blouse, pencil skirt"},
    "校服": {"name": "水手服", "detail": "藏青水手领上衣配短百褶裙，领口系着红领巾", "tags": "sailor uniform, seifuku, pleated skirt, red neckerchief"},
    "泳装": {"name": "黑色比基尼", "detail": "黑色三角比基尼，布料少得有点过分", "tags": "black bikini, swimsuit"},
    "婚纱": {"name": "白色婚纱", "detail": "白色抹胸婚纱，裙摆很长，腰上有细缎带", "tags": "wedding dress, white gown, strapless, long skirt"},
    "洛丽塔": {"name": "粉白洛丽塔", "detail": "粉白洛丽塔裙，泡泡袖，裙摆撑得很圆，缀着蝴蝶结", "tags": "lolita dress, pink and white, frills, petticoat, bonnet"},
    "皮衣": {"name": "黑色皮衣", "detail": "黑色短款皮衣，拉链半开，里面只有一件贴身的黑背心", "tags": "black leather jacket, tank top"},
    "长靴": {"name": "黑色过膝靴", "detail": "黑色过膝长靴，鞋跟细，靴口贴着大腿", "tags": "black thigh boots, high heels"},
    "情趣内衣": {
        "name": "黑色蕾丝情趣内衣",
        "detail": "黑色蕾丝两件套，薄得能透出皮肤，腰上还连着吊带",
        "tags": "black lace lingerie, see-through, garter belt, thong",
    },
    "蕾丝内衣": {
        "name": "白色蕾丝内衣",
        "detail": "白色蕾丝胸衣配同色内裤，边上一圈细蕾丝",
        "tags": "white lace lingerie, bra and panties, lace trim",
    },
    "丁字裤": {
        "name": "黑色丁字裤",
        "detail": "一条黑色的丁字裤，后面只有一根细带",
        "tags": "black thong, g-string",
    },
    "开裆丝袜": {
        "name": "开裆黑丝",
        "detail": "黑色开裆连裤袜，薄得发亮，裆部是敞开的",
        "tags": "black crotchless pantyhose, sheer stockings",
    },
    "薄纱睡裙": {
        "name": "薄纱睡裙",
        "detail": "近乎透明的黑色薄纱睡裙，肩带细，裙摆只到大腿根",
        "tags": "sheer nightgown, see-through, lace trim, thin straps",
    },
    "肚兜": {
        "name": "红色肚兜",
        "detail": "红色缎面肚兜，只遮住前面，背后两根细带系着",
        "tags": "dudou, chinese style, bare back, satin",
    },
    "吊带袜": {
        "name": "黑丝吊带袜",
        "detail": "黑色吊带袜，袜夹扣在大腿根，袜口一圈蕾丝",
        "tags": "garter belt, black stockings, thighhighs, lace top",
    },
    "围裙": {"name": "裸身围裙", "detail": "只在身上系了一条白围裙，后面什么都没穿", "tags": "naked apron, white apron only, no clothes behind"},
}


GIFT_COLORS = {
    "深红": "deep red", "酒红": "wine red", "红": "red", "黑": "black", "白": "white",
    "藏青": "navy", "浅蓝": "light blue", "蓝": "blue", "粉": "pink", "紫": "purple",
    "墨绿": "dark green", "绿": "green", "米": "beige", "杏": "apricot", "香槟": "champagne",
    "银": "silver", "金": "gold", "灰": "grey", "棕": "brown", "奶": "cream",
}

GIFT_GARMENTS = {
    "旗袍": ("旗袍", "qipao", "mandarin collar, frog buttons, side slit"),
    "连衣裙": ("连衣裙", "dress", "dress"),
    "吊带裙": ("吊带裙", "camisole dress", "camisole dress, thin straps"),
    "睡裙": ("睡裙", "nightgown", "nightgown"),
    "长裙": ("长裙", "long skirt", "long skirt"),
    "短裙": ("短裙", "miniskirt", "miniskirt"),
    "百褶裙": ("百褶裙", "pleated skirt", "pleated skirt"),
    "衬衫": ("衬衫", "shirt", "shirt"),
    "毛衣": ("毛衣", "sweater", "sweater"),
    "外套": ("外套", "jacket", "jacket"),
    "制服": ("制服", "uniform", "uniform"),
    "体操服": ("体操服", "gym uniform", "buruma, bloomers, gym uniform, white shirt, sneakers"),
    "内衣": ("内衣", "lingerie", "lingerie"),
    "吊带": ("吊带", "camisole", "camisole"),
    "丝袜": ("丝袜", "pantyhose", "pantyhose"),
    "白丝": ("白色过膝袜", "thighhighs", "white thighhighs"),
    "项链": ("项链", "necklace", "necklace"),
    "耳环": ("耳环", "earrings", "earrings"),
    "运动服": ("运动服", "tracksuit", "tracksuit, sportswear"),
    "情趣内衣": ("情趣内衣", "sexy lingerie", "lingerie, lace, see-through, garter belt"),
    "蕾丝内衣": ("蕾丝内衣", "lace lingerie", "lace lingerie, bra and panties"),
    "丁字裤": ("丁字裤", "thong", "thong, g-string"),
    "开裆丝袜": ("开裆丝袜", "crotchless pantyhose", "crotchless pantyhose, black stockings"),
    "薄纱睡裙": ("薄纱睡裙", "sheer nightgown", "sheer nightgown, see-through"),
    "肚兜": ("肚兜", "dudou", "dudou, chinese style, bare back"),
    "吊带袜": ("吊带袜", "garter stockings", "garter belt, stockings"),

}

INTIMATE_RE = re.compile(r"(情趣|开裆|丁字裤|肚兜|薄纱|蕾丝内衣|吊带袜|透明的?睡裙|透明睡衣|性感内衣)")


GIFT_STYLE = {
    "高开衩": "high slit", "开衩": "side slit", "立领": "mandarin collar", "盘扣": "frog buttons",
    "无袖": "sleeveless", "长袖": "long sleeves", "短袖": "short sleeves", "修身": "slim fit",
    "宽松": "loose fit", "长款": "long", "短款": "short", "蕾丝": "lace", "真丝": "silk",
    "丝绒": "velvet", "缎面": "satin", "棉": "cotton", "暗纹": "subtle pattern",
    "刺绣": "embroidery", "荷叶边": "ruffles", "金线": "gold thread", "盘发款": "updo style",
}


DRAWER_SETS: dict[str, dict[str, str]] = {
    "内衣套装": {
        "name": "黑色蕾丝内衣套装",
        "detail": "黑的蕾丝两件套，外加一双吊带袜，薄得透光",
        "tags": "black lace lingerie, bra and panties, garter belt, black stockings, sheer",
    },
    "旗袍套装": {
        "name": "黑丝旗袍套装",
        "detail": "黑缎旗袍配同色高跟鞋，开衩到腿根，另配黑丝",
        "tags": "black qipao, high slit, satin, black pantyhose, high heels",
    },
    "jk套装": {
        "name": "JK 套装",
        "detail": "藏青格纹裙、白衬衫、细领结，配白丝和乐福鞋",
        "tags": "navy pleated skirt, white shirt, ribbon tie, white thighhighs, loafers",
    },
    "女仆套装": {
        "name": "女仆套装",
        "detail": "藏青围裙裙、白围裙和蕾丝头饰，配白丝",
        "tags": "maid outfit, white apron, frilled headdress, white thighhighs",
    },
    "睡衣套装": {
        "name": "薄纱睡衣套装",
        "detail": "近乎透明的薄纱睡裙，配一双同色吊带袜",
        "tags": "sheer nightgown, see-through, garter stockings",
    },
    "护士套装": {
        "name": "护士套装",
        "detail": "白色短款护士服、粉边、小帽子，配白丝",
        "tags": "nurse uniform, white dress, nurse cap, pink trim, white thighhighs",
    },
    "空姐套装": {
        "name": "空姐套装",
        "detail": "藏青套裙、白衬衫、细领巾，配黑丝",
        "tags": "flight attendant uniform, navy skirt suit, silk scarf, black pantyhose",
    },
    "泳装套装": {
        "name": "泳装套装",
        "detail": "黑色三角比基尼，外披一件同色薄纱罩衫",
        "tags": "black bikini, sheer cover-up",
    },
    "婚纱套装": {
        "name": "婚纱套装",
        "detail": "白色抹胸婚纱、长裙摆，配一顶短头纱",
        "tags": "wedding dress, strapless, long skirt, veil",
    },
    "兔女郎套装": {
        "name": "兔女郎套装",
        "detail": "黑色连体衣，胸口开得很低，配兔耳发箍、黑丝和细高跟",
        "tags": "bunny girl, black leotard, bunny ears, playboy bunny, black pantyhose, high heels, white collar, bowtie",
    },
    "旗袍长靴套装": {
        "name": "旗袍长靴套装",
        "detail": "黑缎高开衩旗袍，配黑色过膝长靴，靴口贴着大腿",
        "tags": "black qipao, high slit, satin, black thigh boots, high heels",
    },
}

DRAWER_WORD_RE = re.compile(r"(抽屉|柜子里|抽屉里|柜子)")
WARDROBE_MOVE_RE = re.compile(r"(放进|收进|挂进|放到|塞进|收起来|整理进|收到).{0,8}衣柜|衣柜.{0,6}(放|收|挂)")
DRAWER_ALL_RE = re.compile(r"(都|全部|全都|所有|整套|一齐|一并)")


def drawer_default() -> list[dict]:
    return [
        dict(v, id=k, set=True)
        for k, v in DRAWER_SETS.items()
    ]





COS_SETS = {
    "樱岛麻衣": {
        "name": "樱岛麻衣JK",
        "detail": "峰原高中的棕黄色西装外套、白衬衫配红领结、黑色百褶裙，黑色连裤袜和乐福鞋",
        "tags": "cosplay, mai sakurajima cosplay, school uniform, tan blazer, light brown blazer, "
                "white shirt, red ribbon tie, black pleated skirt, black pantyhose, loafers",
        "hair": "black hair, long straight hair, hime cut, black hair with bangs",
        "items": [
            ("outer", "棕色西装外套", "cosplay, tan blazer, light brown blazer, school uniform"),
            ("top", "白衬衫", "white shirt, red ribbon tie, school uniform"),
            ("dress", "黑色百褶裙", "black pleated skirt, school uniform"),
            ("legwear", "黑丝", "black pantyhose, sheer black stockings"),
            ("footwear", "乐福鞋", "loafers"),
        ],
    },
    "初音": {
        "name": "初音cos服",
        "detail": "青绿色双马尾、无袖白衬衫配青领带、青绿百褶裙、过膝长靴",
        "tags": "cosplay, hatsune miku costume, teal twin tails wig, sleeveless shirt, teal necktie, "
                "teal pleated skirt, thigh boots",
        "hair": "teal hair, very long twin tails, twintails, teal hair ribbon",
        "items": [
            ("top", "无袖衬衫", "cosplay, sleeveless shirt, teal necktie"),
            ("dress", "青绿百褶裙", "cosplay, hatsune miku costume, teal pleated skirt"),
            ("footwear", "过膝长靴", "thigh boots"),
        ],
    },
    "蕾姆": {
        "name": "蕾姆女仆cos",
        "detail": "蓝白女仆裙、白色围裙与头饰，浅蓝短发遮住一只眼",
        "tags": "cosplay, rem cosplay, blue maid dress, white apron, maid headdress, frilled skirt",
        "hair": "light blue hair, short hair, hair over one eye, hair ribbon",
        "items": [
            ("dress", "蓝白女仆裙", "cosplay, rem cosplay, blue maid dress, white apron, frilled skirt"),
            ("top", "女仆头饰", "maid headdress, white frilled headdress"),
            ("legwear", "白丝", "white thighhighs"),
        ],
    },
    "明日香": {
        "name": "明日香战斗服",
        "detail": "红黑配色的驾驶服，紧身、带接口，橙色双马尾",
        "tags": "cosplay, asuka plugsuit, red plugsuit, black accents, tight bodysuit",
        "hair": "orange hair, long hair, twin tails, hair ribbons",
        "items": [("dress", "红黑驾驶服", "cosplay, red plugsuit, tight bodysuit, black accents")],
    },
    "2B": {
        "name": "2Bcos服",
        "detail": "黑色哥特连衣裙、白边领口、黑色长手套，银色短发",
        "tags": "cosplay, 2b cosplay, black gothic dress, white trim, black gloves, blindfold",
        "hair": "silver hair, short hair, bob cut",
        "items": [
            ("dress", "黑色哥特裙", "cosplay, black gothic dress, white trim"),
            ("top", "黑手套", "black gloves, long gloves"),
        ],
    },
    "狂三": {
        "name": "狂三cos服",
        "detail": "黑红哥特洋装、蕾丝边、黑色双马尾配红发带",
        "tags": "cosplay, kurumi cosplay, black gothic lolita dress, red accents, lace trim",
        "hair": "black hair, long hair, twin tails, red hair ribbons",
        "items": [("dress", "黑红哥特裙", "cosplay, black gothic lolita dress, red accents, lace trim")],
    },
    "亚丝娜": {
        "name": "亚丝娜cos服",
        "detail": "白红配色骑士装、短裙与护甲，栗色长发",
        "tags": "cosplay, asuna cosplay, white and red knight outfit, armor pieces, short skirt",
        "hair": "light brown hair, long hair, braided",
        "items": [("dress", "白红骑士装", "cosplay, white and red knight outfit, armor pieces")],
    },
}


def cos_set(text: str):
    """按名字认出是哪一套 COS（名字越长越优先）。"""
    hit_key, hit = "", None
    for key, preset in COS_SETS.items():
        if (key in text or str(preset.get("name") or "") in text) and len(key) > len(hit_key):
            hit_key, hit = key, preset
    return hit or {}


def _rows(value):
    return value if isinstance(value, list) else []


def _label(value, limit=48):
    text = " ".join(value.split()) if isinstance(value, str) else ""
    return text if len(text) <= limit else text[:limit - 1] + "…"


def _item_name(item):
    return _label(item.get("name") if isinstance(item, dict) else item)


def _number(value, default=None):
    if isinstance(value, bool):
        return default
    try:
        n = float(value)
    except (ValueError, TypeError, OverflowError):
        return default
    return n if isfinite(n) and abs(n) <= 2**53 else default


def _delivery_text(order, now):
    eta = _number(order.get("eta"))
    if eta is None or eta <= 0 or eta > 253402300799:
        return "到达时间未知"
    return f"约 {max(0, int((eta - now) // 60))} 分钟后到"


def _bookmark_id(value):
    if type(value) is int:
        return value if 0 < value < 10**18 else 0
    if isinstance(value, str) and len(value) <= 18 and value.isdecimal():
        return int(value)
    return 0


def gift_spec(raw: str) -> dict[str, str]:
    """更多说明见学习包 README。"""
    text = (raw or "").strip()
    garment_key = ""
    garment_cn = ""
    garment_main = ""
    garment_tags = ""
    for key, (cn, main_en, tags) in GIFT_GARMENTS.items():
        if key in text and len(key) > len(garment_key):
            garment_key, garment_cn, garment_main, garment_tags = key, cn, main_en, tags

    
    preset_key, preset_hit = "", None
    for key, preset in GIFT_PRESETS.items():
        pname = str(preset.get("name") or "")
        if (key in text or (pname and pname in text)) and len(key) > len(preset_key):
            preset_key, preset_hit = key, preset
    if preset_hit is not None and len(preset_key) >= len(garment_key):
        garment_key = preset_key
        garment_cn = str(preset_hit.get("name") or preset_key)
        garment_main = ""
        garment_tags = str(preset_hit.get("tags") or "")

    colors = [
        (k, v) for k, v in GIFT_COLORS.items()
        if k in text and k not in garment_key
    ]
    colors.sort(key=lambda kv: -len(kv[0]))
    color_cn, color_en = (colors[0] if colors else ("", ""))

    styles = []
    for k, v in GIFT_STYLE.items():
        if k in text and k not in garment_key:
            if any(k != other and k in other for other, _ in GIFT_STYLE.items() if other in text):
                continue
            styles.append((k, v))
    styles.sort(key=lambda kv: -len(kv[0]))
    style_cn = "、".join(k for k, _v in styles)
    style_tags = [v for _k, v in styles]

    if not garment_cn:
        garment_cn = texts = text
        if color_cn and garment_cn.startswith(color_cn):
            garment_cn = garment_cn[len(color_cn):] or color_cn

    if color_cn and preset_hit is not None:
        base = garment_cn
        for cn_key in sorted(GIFT_COLORS, key=len, reverse=True):
            if base.startswith(cn_key):
                base = base[len(cn_key):]
                break
        base = base.replace("粉白", "").replace("黑白", "").strip() or garment_cn
        garment_cn = base
    label = f"{color_cn}{garment_cn}" if color_cn and not garment_cn.startswith(color_cn) else garment_cn
    detail = f"{label}，{style_cn}，是他挑的" if style_cn else f"{label}，是他挑的"
    acc_tags = []
    for acc_key, acc_tags_s in (("白丝", "white thighhighs"), ("黑丝", "black pantyhose"), ("丝袜", "pantyhose")):
        if acc_key in text and acc_key not in garment_key:
            if acc_tags_s not in acc_tags:
                acc_tags.append(acc_tags_s)
            break
    raw_tags = [
        f"{color_en} {garment_main}".strip() if garment_main else "",
        garment_tags,
        *style_tags,
        *acc_tags,
    ]
    flat, seen = [], set()
    for group in raw_tags:
        for piece in str(group).split(","):
            piece = piece.strip()
            if piece and piece.lower() not in seen:
                seen.add(piece.lower())
                flat.append(piece)
    
    flat = [t for t in flat if not any(t.lower() != o.lower() and t.lower() in o.lower() for o in flat)]
    if color_en:
        color_words = {v.lower() for v in GIFT_COLORS.values()} | {"pink", "white", "black", "red", "blue"}
        def _is_color_tag(tag: str) -> bool:
            words = [w for w in re.split(r"[\s\-]+", tag.lower()) if w]
            return bool(words) and all(w in color_words or w == "and" for w in words)

        flat = [t for t in flat if not _is_color_tag(t)]
        if flat and not flat[0].lower().startswith(color_en):
            flat[0] = f"{color_en} {flat[0]}"
        elif not flat:
            flat = [color_en]
    tags = ", ".join(flat)
    out = {"name": (raw or garment_cn).strip(), "detail": detail, "tags": tags}
    
    preset = cos_set(text)
    if preset:
        out["name"] = str(preset.get("name") or out["name"])
        out["detail"] = str(preset.get("detail") or detail)
        out["tags"] = str(preset.get("tags") or tags)
        out["items"] = preset.get("items")
        out["hair"] = preset.get("hair") or ""
    return out


CITY_ALIAS = {
    "温州市瓯海区": "Wenzhou,Ouhai", "温州瓯海": "Wenzhou,Ouhai", "瓯海区": "Ouhai", "瓯海": "Ouhai",
    "温州市": "Wenzhou", "温州": "Wenzhou", "杭州市": "Hangzhou", "杭州": "Hangzhou",
    "上海市": "Shanghai", "上海": "Shanghai", "北京市": "Beijing", "北京": "Beijing",
}

WEATHER_ZH = {
    "sunny": "晴", "clear": "晴", "partly cloudy": "多云", "cloudy": "阴", "overcast": "阴天",
    "mist": "薄雾", "fog": "雾", "freezing fog": "冻雾", "haze": "霾", "smoky haze": "烟霾",
    "patchy rain nearby": "附近零星小雨", "patchy rain possible": "可能有零星小雨",
    "light drizzle": "毛毛雨", "light rain": "小雨", "moderate rain": "中雨", "heavy rain": "大雨",
    "light rain shower": "阵雨", "moderate or heavy rain shower": "较强阵雨",
    "thundery outbreaks possible": "可能有雷阵雨", "patchy light rain with thunder": "雷阵雨",
    "light snow": "小雪", "moderate snow": "中雪", "heavy snow": "大雪", "blizzard": "暴雪",
    "patchy snow possible": "可能有雪", "sleet": "雨夹雪", "icy": "结冰",
    "windy": "有风", "breezy": "微风",
}


def city_query(city: str) -> str:
    text = (city or "").strip()
    return CITY_ALIAS.get(text, text)


def zh_weather(desc: str) -> str:
    key = (desc or "").strip().lower()
    if not key:
        return ""
    if key in WEATHER_ZH:
        return WEATHER_ZH[key]
    
    for en, zh in WEATHER_ZH.items():
        if en in key:
            return zh
    return desc


def _hour_part(hour: int) -> str:
    if hour < 5:
        return "凌晨"
    if hour < 9:
        return "清晨"
    if hour < 12:
        return "上午"
    if hour < 14:
        return "中午"
    if hour < 18:
        return "下午"
    if hour < 23:
        return "晚上"
    return "深夜"


def now_line() -> str:
    now = datetime.now()
    return f"{now.month}月{now.day}日{_hour_part(now.hour)}{now.hour}:{now.minute:02d}"


class World(Star):
    def __init__(self, context, config: dict | None = None):
        super().__init__(context)
        self.config = config or {}
        self._lock = threading.Lock()
        self._weather_tasks: dict[str, asyncio.Task] = {}
        self._weather_retry: tuple[str, float] = ("", 0.0)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._prep_task: asyncio.Task | None = None
        if self.config.get("promise_tick", True):
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                try:
                    loop = asyncio.get_event_loop()
                except RuntimeError:
                    loop = None
            if loop is not None:
                self._prep_task = loop.create_task(self._prep_loop())
                logger.info("World prep loop armed every 60s")
            else:
                logger.info("World prep loop not armed: no event loop")

    
    def _fnum(self, key: str, default: float) -> float:
        """0 是合法值（比如阈值设 0 表示关）；只有缺键/坏值才回落默认。"""
        return _number(self.config.get(key), default)

    def _allowed(self, umo: str) -> bool:
        if not self.config.get("enabled", True):
            return False
        patterns = [str(x) for x in (self.config.get("world_sessions") or []) if str(x).strip()]
        if not patterns:
            return True
        return any(p == umo or fnmatch(umo, p) for p in patterns)

    def _read(self, *, recover: bool = True) -> dict:
        with self._lock:
            return self._read_unlocked(recover=recover)

    def _read_unlocked(self, *, recover: bool = True) -> dict:
        retained = {}
        def decode(path):
            value = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(value, dict) and value.get("_schema") == 2 and isinstance(value.get("sessions"),dict):
                value = value["sessions"]
            if isinstance(value,dict):
                retained.update((k,v) for k,v in value.items() if isinstance(v,dict) and k not in ("_schema","sessions"))
            if not isinstance(value, dict) or any(not isinstance(v, dict) for v in value.values()):
                raise ValueError("invalid world session map")
            return value
        if not STATE_FILE.exists():
            
            
            if not recover or not ((STATE_FILE.parent/"state"/"index.json").is_file() or any(any(STATE_FILE.parent.glob(pattern)) for pattern in ("state.corrupt.*.json","state.json.bak-*","_bak_state_*.json"))):
                return {}
        else:
            try:
                return decode(STATE_FILE)
            except (ValueError, OSError, RecursionError) as exc:
                if not recover:
                    return {}
                self._corrupt_seen = True
                logger.warning("World state unreadable: %s", type(exc).__name__)
        self._corrupt_seen = True
        result = self._recover_sessions(retained)
        if not result:
            logger.error("World recovery unavailable; refusing to overwrite damaged state")
            return {}
        if STATE_FILE.exists():
            import shutil
            shutil.copy2(STATE_FILE, STATE_FILE.with_name("state.corrupt." + uuid.uuid4().hex + ".json"))
        self._write_unlocked(result)
        self._corrupt_seen = False
        return result

    def _recover_sessions(self, existing=None):
        """Merge missing sessions from newest usable snapshots, never override."""
        out = dict(existing or {})
        paths = set()
        for pat in ("state.corrupt.*.json", "state.json.bak-*", "_bak_state_*.json"):
            paths.update(STATE_FILE.parent.glob(pat))
        shard=STATE_FILE.parent/"state"/"index.json"
        if shard.is_file():paths.add(shard)
        def stamp(p):
            try:return p.stat().st_mtime_ns
            except OSError:return 0
        for path in sorted(paths,key=stamp,reverse=True):
            try:
                if path.is_symlink() or path.stat().st_size > 64 * 1024 * 1024:
                    continue
                payload = shard_store.load(shard.parent) if path==shard else json.loads(path.read_text(encoding="utf-8"))
                if isinstance(payload,dict) and payload.get("_schema")==2: payload=payload.get("sessions")
                if not isinstance(payload, dict): continue
                before = len(out)
                for key, value in payload.items():
                    if isinstance(value, dict) and key not in ("sessions", "_schema") and not self._sandbox_umo(key):
                        out.setdefault(key, value)
                if len(out) > before:
                    logger.info("World state recovered %d sessions from %s", len(out)-before, path.name)
            except (ValueError, OSError, RecursionError,KeyError,TypeError):
                continue
        return out

    @staticmethod
    def _sandbox_umo(umo):
        
        return bool(re.search(r"(?:^age:ou_|^webchat_live!|(?:[!:](?:worldaudit|audit[0-9_-]*|t))$)", str(umo)))

    def live_state(self, umo: str) -> dict:
        """Public projection. No _state(), migration, weather request, tick or write."""
        try:
            if not self._allowed(umo): return {}
            if self._sandbox_umo(umo):
                info = deepcopy((getattr(self,"_sandbox",{}) or {}).get(umo,{}))
            else:
                with self._lock:
                    info = self._read_unlocked(recover=False).get(umo,{})
            return self._live_projection(info)
        except Exception as exc:
            logger.debug("World live unavailable: %s", type(exc).__name__)
            return {}

    def _admitted_sibling(self, name, umo):
        """An admitted peer can be a consumer without exposing any live projection."""
        plugin = "astrbot_plugin_" + name
        try:
            context = self.context
            get_config = getattr(context, "get_config", ...)
            if get_config is not ...:
                config = get_config(umo)
                if not isinstance(config, dict):
                    return None
                selected = config.get("plugin_set", ["*"])
                if not isinstance(selected, list) or any(not isinstance(item, str) or not item.strip() for item in selected):
                    return None
                if selected != ["*"] and plugin not in selected:
                    return None
            
            star = context.get_registered_star(plugin)
            if not star or not star.activated or star.star_cls is None:
                return None
            sibling = star.star_cls
            if getattr(sibling, "config", {}).get("enabled", True) is False:
                return None
            scope = getattr(sibling, "_in_scope" if name == "purge" else "_allowed", ...)
            if scope is not ... and not scope(umo):
                return None
            return sibling
        except Exception:
            return None

    def _plugin_view(self, name, umo):
        """Read an optional sibling only when it participates in this exact session."""
        sibling = self._admitted_sibling(name, umo)
        if sibling is None:
            return {}
        try:
            result = sibling.live_state(umo)
            return result if isinstance(result, dict) else {}
        except Exception:
            
            return {}

    _DAY_ACTIVITY_RING = 32

    @staticmethod
    def _day_milestones(info, now):
        """Read only canonical existing completions; never promote the R8 transient hint."""
        catalogue = {row[0]: (row[1], row[2]) for row in life_v2.LIFE}
        found = {}
        for row in _rows(info.get("activity_v2_completed"))[-64:]:
            if not isinstance(row, dict) or set(row) != {"id", "ended_at"}:
                continue
            ident, raw = row["id"], row["ended_at"]
            ended = _number(raw) if type(raw) in (int, float) else None
            if not isinstance(ident, str) or ident not in catalogue or ended is None or ended <= 0 or not 0 <= now - ended <= 2*86400:
                continue
            found[(ident, ended)] = (ident, ended, *catalogue[ident])
        return sorted(found.values(), key=lambda row:row[1])

    def _remember_activity_completion(self, info, now, prior, source):
        done = info.get("activity_v2_done")
        if not isinstance(source, dict) or not isinstance(done, dict) or done == prior or info.get("activity_v2"):
            return False
        ident, ended = source.get("id"), source.get("ends_at")
        if (not isinstance(ident, str) or type(ended) not in (int, float)
            or ident != done.get("id") or ended != done.get("ended_at") or source.get("room") != done.get("room")):
            return False
        saved = [{"id":k, "ended_at":at} for k,at,_,_ in self._day_milestones(info, now)]
        record = {"id":ident, "ended_at":ended}
        if record in saved:
            return False
        saved.append(record)
        saved.sort(key=lambda row:row["ended_at"])
        info["activity_v2_completed"] = saved[-self._DAY_ACTIVITY_RING:]
        return True

    def day_entries(self,umo):
        """Daybook exposes only strings from the known fiction catalogue, never user-entered events."""
        if not self._allowed(umo):return []
        if self._sandbox_umo(umo):info=(getattr(self,"_sandbox",{}) or {}).get(umo,{})
        else:
            with self._lock:info=self._read_unlocked(recover=False).get(umo,{})
        if not isinstance(info,dict):return []
        curated=set(LIFE_ANY+LIFE_SELF+LIFE_SUN+list(LIFE_FOLLOW.values()))
        for table in (LIFE_ROOM,LIFE_TIME,LIFE_WEATHER):
            for lines in table.values():curated.update(lines)
        now=time.time();out=[]
        for r in _rows(info.get("life"))[-16:]:
            if not isinstance(r,dict):continue
            at=self._num(r.get("at"));txt=r.get("text")
            if isinstance(txt,str) and txt in curated and 0<=now-at<=86400*2:
                out.append({"at":int(at),"text":txt[:60],"room":r.get("place") if r.get("place") in ROOMS else ""})
        labels={"她"+x[1]:x[2] for x in life_v2.LIFE}
        for r in _rows(info.get("events"))[-60:]:
            if not isinstance(r,dict) or r.get("kind")!="life":continue
            at=self._num(r.get("at"));txt=r.get("text")
            if isinstance(txt,str) and txt in labels and 0<=now-at<=86400*2:out.append({"at":int(at),"text":txt,"room":labels[txt]})
        for _,ended,label,room in self._day_milestones(info, now):
            out.append({"at":int(ended),"text":f'她结束了「{label.removeprefix("在")}」',"room":room})
        return sorted(out,key=lambda x:x["at"])[-24:]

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

    def _v2_conversation_hold(self, umo, info, now):
        """Recent speech defers only a new autonomous activity in a shared known room."""
        here, her = info.get("place"), info.get("her_place")
        if not isinstance(here, str) or here not in ROOMS:
            return False
        if her is not None and (not isinstance(her, str) or her not in ("", here)):
            return False
        cache = getattr(self, "_heard_at", None)
        heard = cache.get(umo) if isinstance(cache, dict) else None
        
        for raw in (heard, info.get("last_heard_at")):
            if type(raw) in (int, float):
                stamp = _number(raw, 0.0)
                if 0 < stamp <= now and now-stamp < 600:
                    return True
        return False

    def _v2_tick(self,umo,info,now=None):
        now=time.time() if now is None else now
        pv=self._plugin_view("purge",umo)
        phase=pv.get("phase")
        active=phase if phase in ("foreplay","penetration","peak","climax","aftercare") else ""
        previous=info.get("phase")
        source, prior = info.get("activity_v2"), info.get("activity_v2_done")
        changed,note=life_v2.tick(info,now,active,
            hold_new_activity=self._v2_conversation_hold(umo,info,now))
        
        changed = self._remember_activity_completion(info, now, prior, source) or changed
        if previous=="aftercare" and info.get("phase")!="aftercare":self._note(info,"余韵渐渐散了，照常休息。","life")
        if note:self._note(info,note,"life")
        return changed

    def _live_objects(self, info, presence, phase):
        if (not self.config.get("life_v2", True) or presence.get("at_home", True) is not True
            or phase == "away" or info.get("phase") == "away"):
            return None
        room = info.get("her_place")
        if room is None or room == "":
            room = info.get("place")
        grouped = info.get("scene_obj")
        if not isinstance(room, str) or room not in ROOMS or not isinstance(grouped, dict):
            return None
        row = grouped.get(room)
        if not isinstance(row, dict):
            return None
        known = {"room": room}
        light, curtain = row.get("灯"), row.get("窗帘")
        if isinstance(light, str) and light in ("开", "关"):
            known["light"] = "on" if light == "开" else "off"
        if isinstance(curtain, str) and curtain in ("开", "合"):
            known["curtain"] = "open" if curtain == "开" else "closed"
        return known if len(known) > 1 else None

    def _live_projection(self, info):
        if not isinstance(info,dict) or not info: return {}
        getstr=lambda x,n=36: str(x or "")[:n]
        def obj(k): return info.get(k) if isinstance(info.get(k),dict) else {}
        p=obj("presence"); place=getstr(info.get("place")); her=getstr(info.get("her_place")) or place
        body=self._body_view(deepcopy(info)); weather=obj("weather")
        outfit=self._normalize_outfit_items(info)
        legacy=not self.config.get("life_v2",True)
        now=time.time()
        local=datetime.now() if legacy else datetime.fromtimestamp(now)
        act,phase=life_v2.visible(info,now,legacy=legacy,local=local)
        elapsed=self._num(info.get("awake_hours"),0) if legacy else awake_hours(local)
        aend=self._num(act.get("ends_at",act.get("end")),0); aid=getstr(act.get("id"))
        activity={"id":aid,"label":getstr(act.get("label") or (ACTIVITY_BY_ID.get(aid,{}) or {}).get("name") or aid),"room":getstr(act.get("room")),"ends_at":int(aend)} if act else {}
        view = {"place":place,"place_note":getstr(info.get("place_note")),"place_tags":getstr(info.get("place_tags")),"her_place":her,"apart":place!=her,
            "wearing":getstr(info.get("wearing"),60),"clothing_level":int(self._num(info.get("clothing_level"),0)),
            "outfit":[{k:getstr(v.get(k),16) for k in ("slot","state","name","cn")} for v in outfit[:5] if isinstance(v,dict)],
            "activity":activity,"hour":local.hour,"awake_hours":round(elapsed,1),
            "weather":{"text":getstr(weather.get("text")),"temp":weather.get("temp") if isinstance(weather.get("temp"),(int,float)) else None},
            "presence":{"at_home":bool(p.get("at_home",True)),"since":int(self._num(p.get("since"),0))},
            "body":{"cup":body["cup"],"bust":body["bust_cm"],"waist":body["waist_cm"],"hip":body["hip_cm"],"temperature":self._num(obj("body").get("temperature"),36.6),
                "cycle":{k:obj("body").get("cycle",{}).get(k) for k in ("phase","day","len")} if isinstance(obj("body").get("cycle"),dict) else {}},
            "wallet":self._num(info.get("wallet"),0),"phase":phase,
            "relation":{"stage":getstr(obj("relation").get("stage")) or "初识","days":int(self._num(obj("relation").get("days"),0))}}
        objects = self._live_objects(info, p, phase)
        if objects is not None:
            view["objects"] = objects
        return view

    def _sandbox_store(self):
        return self.__dict__.setdefault("_sandbox", {})

    @staticmethod
    def _note(info, text, kind=""):
        rows = info.get("events")
        info["events"] = ((rows if isinstance(rows,list) else []) + [{"text": str(text), "at": time.time(), "kind": kind}])[-60:]

    def _write_unlocked(self, data: dict) -> None:
        tmp = STATE_FILE.with_name(f"state.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        
        backup=STATE_FILE.parent/"state.json.bak-iter2"
        if STATE_FILE.is_file() and not backup.exists() and not getattr(self,"_corrupt_seen",False):
            import shutil
            bak=tmp.with_suffix(".backup.tmp")
            try:
                shutil.copyfile(STATE_FILE,bak)
                os.link(bak,backup)
            except FileExistsError:pass
            finally:bak.unlink(missing_ok=True)
        tmp.replace(STATE_FILE)
        if len(data)>200 and self.config.get("state_shards",False):
            try:shard_store.build(STATE_FILE.parent/"state",data)
            except (ValueError,OSError,TypeError):logger.error("World shard snapshot skipped; flat store retained")

    def _write(self, data: dict) -> None:
        with self._lock:
            self._write_unlocked(data)

    def _new_state(self) -> dict:
        place = str(self.config.get("default_place") or "卧室").strip()
        if place not in ROOMS:  
            place = "卧室"
        room = ROOMS[place]
        info = {
            "place": place,
            "place_note": room["note"],
            "place_tags": room["tags"],
            "wearing": "",
            "clothing_level": 0,
            "outfit_tags": "",
            "wardrobe": [],
            "drawer": drawer_default(),
            "desk": list(room["desk"]),  # type: ignore[arg-type]
            "last_gift": None,
            "events": [],
            "life": [],
            "life_next_at": 0.0,
            "activity": None,
            "activity_next_at": 0.0,
            "activity_done": [],
            "activity_hold_until": 0.0,
            "activity_mute_before": 0.0,
            "activity_last_tick_at": 0.0,
            "last_heard_at": 0.0,
            "weather": None,
            "presence": {"at_home": True, "since": time.time()},
            "wallet": self._fnum("wallet_start", 800),
            "bag": [],
            "orders": [],
            "created": time.time(),
            "body": dict(BODY_DEFAULT, updated=time.time()),
        }
        default_wearing = str(self.config.get("default_wearing") or "")
        items = self._legacy_outfit_items({"wearing": default_wearing})
        if items:
            self._write_outfit_fields(info, items)
        else:
            info["wearing"] = self._legacy_wearing(default_wearing)
        return info

    def _ensure_shop(self, info: dict) -> None:
        """老状态补钱包/包/订单，不然第一次 /钱包 会是空的。"""
        if info.get("wallet") is None:
            info["wallet"] = self._fnum("wallet_start", 800)
        if not isinstance(info.get("bag"), list):
            info["bag"] = []
        if not isinstance(info.get("orders"), list):
            info["orders"] = []
        
        if not isinstance(info.get("cart"), list):
            info["cart"] = []

    def _ensure_drawer(self, info: dict) -> None:
        """补齐新增的套装；已经收进衣柜（或标记取走）的不会再加回来。"""
        drawer = info.get("drawer")
        if not isinstance(drawer, list):
            drawer = []
        taken = {v for v in _rows(info.get("drawer_taken")) if isinstance(v, str)}
        for it in _rows(info.get("wardrobe")):
            if isinstance(it, dict) and isinstance(it.get("id"), str):
                taken.add(it["id"])
        drawer = [x for x in drawer if isinstance(x, dict)]
        have = {x["id"] for x in drawer if isinstance(x.get("id"), str)}
        for it in drawer_default():
            if it["id"] in have or it["id"] in taken:
                continue
            drawer.append(it)
        info["drawer"] = drawer

    
    @staticmethod
    def _bust_cm(cup: str, progress: float, underbust: float) -> float:
        """胸围 = 下胸围 + 这一档的差值（下一档的差值按进度插值）。"""
        cup = str(cup or BODY_START)
        if cup not in BODY_CUPS:
            cup = BODY_START
        idx = BODY_CUPS.index(cup)
        prog = max(0.0, min(0.999, float(progress or 0.0)))
        cur = BODY_CUP_DIFF[cup]
        nxt = BODY_CUP_DIFF[BODY_CUPS[idx + 1]] if idx + 1 < len(BODY_CUPS) else cur
        return float(underbust or 68.0) + cur + max(0.0, nxt - cur) * prog

    @staticmethod
    def _ensure_body(info: dict) -> dict:
        """老状态补 body；缺字段补默认值，罩杯越界拉回 A-D。"""
        body = info.get("body")
        if not isinstance(body, dict):
            body = {}
        for key, default in BODY_DEFAULT.items():
            if isinstance(default, (float, int)):
                n = _number(body.get(key), default)
                body[key] = int(n) if isinstance(default, int) else n
            else:
                body.setdefault(key, default)
        if body.get("cup") not in BODY_CUPS:
            body["cup"] = BODY_START
        if body["updated"] <= 0:
            body["updated"] = time.time()
        body["progress"] = max(0.0, min(0.999, body["progress"]))
        body["bust_cm"] = round(World._bust_cm(
            body["cup"], body["progress"], body["underbust_cm"]), 1)
        info["body"] = body
        return body

    def _life_tick(self, umo: str, info: dict, force: bool = False) -> bool:
        """更多说明见学习包 README。"""
        now = time.time()
        
        
        raw_min = self.config.get("life_tick_minutes", 40)
        try:
            mins = float(raw_min if raw_min is not None else 40)
        except (TypeError, ValueError, OverflowError):
            mins = 40.0
        if mins != mins:  
            mins = 40.0
        mins = min(max(mins, 0.5), 24 * 60)
        interval = mins * 60
        try:
            next_at = float(info.get("life_next_at") or 0)
        except (TypeError, ValueError, OverflowError):
            next_at = 0.0
        
        if next_at != next_at or next_at in (float("inf"), float("-inf")):
            next_at = 0.0
        if not force and next_at and now < next_at:
            return False
        life = info.get("life")
        rows = [x for x in life if isinstance(x, dict)] if isinstance(life, list) else []
        fresh = []
        for row in rows:
            try:
                at = float(row.get("at") or 0)
            except (TypeError, ValueError, OverflowError):
                continue
            text = str(row.get("text") or "").strip()
            if text and 0 <= now - at <= 6 * 3600:
                
                keep = {"at": at, "text": text,
                        "place": str(row.get("place") or "")}
                
                
                reply = row.get("replies_to")
                if isinstance(reply, dict):
                    keep["replies_to"] = {
                        "at": reply.get("at"),
                        "text": str(reply.get("text") or ""),
                    }
                elif reply:
                    raw_reply = str(reply).strip()
                    
                    
                    if raw_reply.startswith("{") and raw_reply.endswith("}"):
                        try:
                            parsed = ast.literal_eval(raw_reply)
                        except (ValueError, SyntaxError):
                            parsed = None
                        if isinstance(parsed, dict) and parsed.get("text"):
                            keep["replies_to"] = {
                                "at": parsed.get("at"),
                                "text": str(parsed.get("text") or ""),
                            }
                            fresh.append(keep)
                            continue
                    
                    keep["replies_to"] = raw_reply
                fresh.append(keep)
        place = str(info.get("her_place") or info.get("place") or "")
        
        pool = list(LIFE_ROOM.get(place) or LIFE_ANY)
        pool += LIFE_TIME.get(day_period(datetime.now()), [])
        period = day_period(datetime.now())
        weather = info.get("weather")
        if isinstance(weather, dict):
            wtext = str(weather.get("text") or "")
            for key, lines_ in LIFE_WEATHER.items():
                if key in wtext:
                    pool += lines_
                    
                    if key == "晴" and period in SUN_PERIODS:
                        pool += LIFE_SUN
                    break
        if str(info.get("her_place") or "") in ("", str(info.get("place") or "")):
            
            pool += LIFE_SELF
        used = {x["text"] for x in fresh[-4:]}
        candidates = [t for t in pool if t not in used] or pool
        if not candidates:
            return False
        text = ""
        reply_to = ""
        if fresh:
            last = fresh[-1]
            follow = LIFE_FOLLOW.get(last["text"])
            
            if (follow and str(last.get("place") or "") == place
                    and follow not in {x["text"] for x in fresh}
                    and 5 * 60 <= now - last["at"] <= 90 * 60
                    and random.random() < 0.6):
                text = follow
                reply_to = {"at": last.get("at"), "text": str(last.get("text") or "")}
        if not text:
            text = random.choice(candidates)
        
        row_new = {"at": now, "text": text, "place": place}
        if reply_to:
            
            
            
            
            row_new["replies_to"] = reply_to
        fresh.append(row_new)
        info["life"] = fresh[-8:]
        info["life_next_at"] = now + interval * random.uniform(0.7, 1.4)
        logger.debug("World life tick place=%s text=%s", place or "?", text[:24])
        return True

    
    def _activity_enabled(self) -> bool:
        raw = self.config.get("activity_enabled", True)
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, (int, float)):
            return bool(raw)
        if isinstance(raw, str):
            return raw.strip().lower() not in ("0", "false", "off", "no", "none", "")
        return bool(raw)

    def _activity_gap_minutes(self) -> float:
        try:
            gap = float(self.config.get("activity_gap_minutes", 25))
        except (TypeError, ValueError, OverflowError):
            gap = 25.0
        if not isfinite(gap):
            gap = 25.0
        return min(180.0, max(5.0, gap))

    def _activity_keep(self) -> int:
        try:
            keep = int(self.config.get("activity_done_keep", 8))
        except (TypeError, ValueError, OverflowError):
            keep = 8
        return max(1, min(10, keep))

    def _activity_level(self, info: dict) -> int:
        items = self._normalize_outfit_items(info)
        if items:
            try:
                return int(self._garment_level(items))
            except Exception:  # noqa: BLE001
                return -1
        raw_level = info.get("clothing_level")
        
        
        try:
            return int(raw_level)
        except (TypeError, ValueError, OverflowError):
            
            return -1

    def _intimate_now(self, text: str) -> bool:
        """更多说明见学习包 README。"""
        body = str(text or "")
        for m in INTIMATE_NOW.finditer(body):
            pre = body[max(0, m.start() - 12):m.start()]
            
            
            pre = re.split(r"[，,。；;！!？?\n、]", pre)[-1]
            if INTIMATE_NEG.search(pre):
                continue
            return True
        return False

    def _activity_done_clean(self, rows, now: float) -> list:
        out, seen = [], set()
        if not isinstance(rows, list):
            return out
        for row in rows:
            if not isinstance(row, dict):
                continue
            aid = str(row.get("id") or "").strip()
            room = str(row.get("room") or "").strip()
            if aid not in ACTIVITY_BY_ID or room not in ROOMS:
                continue
            if str(ACTIVITY_BY_ID[aid].get("room") or "") != room:
                continue  
            at = self._num(row.get("at"), 0.0)
            if not isfinite(at) or at <= 0 or at > now + 120:
                continue
            if now - at > 24 * 3600:
                continue
            key = (aid, room, round(at, 3))
            if key in seen:
                continue
            seen.add(key)
            out.append({"id": aid, "room": room, "at": at})
        out.sort(key=lambda x: x["at"])
        return out[-self._activity_keep():]

    def _activity_read(self, info: dict, now: float):
        raw = info.get("activity")
        act = None
        if isinstance(raw, dict):
            aid = str(raw.get("id") or "").strip()
            room = str(raw.get("room") or "").strip()
            start = self._num(raw.get("start"), 0.0)
            end = self._num(raw.get("end"), 0.0)
            if (aid in ACTIVITY_BY_ID and room in ROOMS
                    and isfinite(start) and isfinite(end)
                    and 0 < start <= now + 60 and end > start
                    and end - start <= 6 * 3600 and end <= now + 6 * 3600):
                act = {"id": aid, "room": room, "start": start, "end": end}
        next_at = self._num(info.get("activity_next_at"), 0.0)
        if not isfinite(next_at) or next_at < 0 or next_at > now + 30 * 86400:
            next_at = 0.0
        done = self._activity_done_clean(info.get("activity_done"), now)
        return act, next_at, done

    def _activity_finish(self, info: dict, now: float, act: dict, done: list) -> bool:
        """更多说明见学习包 README。"""
        info.pop("activity", None)
        end = act["end"]
        if 0 <= now - end <= 24 * 3600:
            info["activity_done"] = self._activity_done_clean(
                done + [{"id": act["id"], "room": act["room"], "at": end}], now)
        info["activity_next_at"] = max(
            self._num(info.get("activity_next_at"), 0.0),
            end + self._activity_gap_minutes() * 60,
        )
        return True

    def _activity_allowed(self, spec: dict, room: str, now: float, level: int,
                          starting: bool) -> bool:
        if spec.get("room") != room:
            return False
        try:
            dt = datetime.fromtimestamp(now)
            hour = dt.hour
        except (OverflowError, OSError, ValueError):
            return False
        deep_night = hour >= 23 or hour < 7
        
        
        if (level < 0 or level >= 2) and not spec.get("quiet"):
            return False
        if deep_night and not spec.get("quiet"):
            return False
        if starting:
            periods = spec.get("periods")
            if periods and day_period(dt) not in periods:
                return False
        return True

    def _activity_tick(self, umo: str, info: dict, now: float | None = None) -> bool:
        """推进她自己的小事。只在 _prep_once 里调用，prompt/snapshot 只读。"""
        now = self._num(now if now is not None else time.time(), 0.0)
        if not isfinite(now) or now <= 0:
            return False
        changed = False
        if not self._activity_enabled():
            if "activity" in info or info.get("activity_next_at") or info.get("activity_done"):
                info.pop("activity", None)
                info["activity_next_at"] = 0.0
                info["activity_done"] = []
                changed = True
            return changed
        
        
        
        clock = getattr(self, "_activity_tick_clock", None)
        if not isinstance(clock, dict):
            clock = {}
            self._activity_tick_clock = clock
        last_tick = self._num(clock.get(umo), 0.0)
        if last_tick > 0 and now < last_tick - 60:
            logger.warning("World activity tick skipped (clock moved back) umo=%s", umo[-8:])
            return False
        if now > last_tick:
            clock[umo] = now
        
        info["activity_last_tick_at"] = now
        act, next_at, done = self._activity_read(info, now)
        if info.get("activity") is not None and act is None:
            info.pop("activity", None)
            changed = True
        raw_hold = info.get("activity_hold_until", 0.0)
        hold = self._num(raw_hold, 0.0)
        if not isfinite(hold) or hold < 0 or hold > now + 2 * 86400:
            hold = 0.0
        if hold:
            if hold > now:
                
                
                if act and now >= act["end"]:
                    if self._activity_finish(info, now, act, done):
                        changed = True
                        logger.info("World activity done umo=%s id=%s", umo[-8:], act["id"])
                    done = self._activity_done_clean(info.get("activity_done"), now)
                    next_at = self._num(info.get("activity_next_at"), 0.0)
                elif act:
                    info.pop("activity", None)
                    next_at = max(next_at, now + 300)
                    changed = True
                
                
                next_at = max(next_at, hold)
                if info.get("activity_next_at") != next_at:
                    info["activity_next_at"] = next_at
                    changed = True
                if info.get("activity_done") != done:
                    info["activity_done"] = done
                    changed = True
                if raw_hold != hold:
                    info["activity_hold_until"] = hold
                    changed = True
                return changed
            info.pop("activity_hold_until", None)
            changed = True
        here = str(info.get("her_place") or info.get("place") or "").strip()
        if here not in ROOMS:
            if "activity" in info:
                info.pop("activity", None)
                info["activity_next_at"] = max(self._num(info.get("activity_next_at"), 0.0), now + 300)
                changed = True
            return changed
        level = self._activity_level(info)
        if info.get("activity_next_at") != next_at:
            info["activity_next_at"] = next_at
            changed = True
        if info.get("activity_done") != done:
            info["activity_done"] = done
            changed = True
        if act:
            start, end = act["start"], act["end"]
            spec = ACTIVITY_BY_ID[act["id"]]
            if now >= end:
                
                
                if self._activity_finish(info, now, act, done):
                    changed = True
                    logger.info("World activity done umo=%s id=%s", umo[-8:], act["id"])
                done = self._activity_done_clean(info.get("activity_done"), now)
                next_at = self._num(info.get("activity_next_at"), 0.0)
            else:
                cancel = False
                if start > now + 1:
                    cancel = True
                elif act["room"] != here or not self._activity_allowed(
                        spec, here, now, level, starting=False):
                    
                    
                    cancel = True
                if cancel:
                    info.pop("activity", None)
                    info["activity_next_at"] = max(next_at, now + 300)
                    changed = True
                    logger.info("World activity cancelled umo=%s id=%s", umo[-8:], act["id"])
                    return changed
                return changed
        next_at = self._num(info.get("activity_next_at"), 0.0)
        if now < next_at:
            return changed
        
        
        heard_times = [self._num(info.get("last_heard_at"), 0.0)]
        cache = getattr(self, "_heard_at", None)
        if isinstance(cache, dict):
            heard_times.append(self._num(cache.get(umo), 0.0))
        apart = bool(info.get("her_place")) and str(info.get("her_place")) != str(info.get("place") or "")
        
        
        if not apart and any(isfinite(t) and 0 <= now - t < 600 for t in heard_times):
            return changed
        pool = [spec for spec in ACTIVITY_CATALOG
                if self._activity_allowed(spec, here, now, level, starting=True)]
        if not pool:
            
            return changed
        recent = [d["id"] for d in done if 0 <= now - d["at"] <= 24 * 3600]
        last_two = set(recent[-2:])
        candidates = [spec for spec in pool if spec["id"] not in last_two] or pool
        weights = [0.35 if spec["id"] in recent else 1.0 for spec in candidates]
        spec = random.choices(candidates, weights=weights, k=1)[0]
        minutes = max(1.0, float(spec.get("minutes") or 5))
        end = now + max(60.0, min(3600.0, minutes * 60 * random.uniform(0.9, 1.1)))
        info["activity"] = {"id": spec["id"], "room": here, "start": now, "end": end}
        info["activity_next_at"] = 0.0
        logger.info("World activity start umo=%s id=%s room=%s minutes=%.0f",
                    umo[-8:], spec["id"], here, (end - now) / 60)
        return True

    def _activity_view(self, info: dict, now: float | None = None) -> tuple:
        """只读投影：返回 (正在做的那句, 刚做完的那句)，最多一个非空。

        这里必须和 tick 用同一套门控：开关、房间、深夜/半裸、本条活动是否
        还允许继续。否则 tick 已经判定该取消，快照却还在说她正在煮面。
        """
        if self.config.get("life_v2",True):
            stamp = time.time() if now is None else now
            act,phase=life_v2.visible(info,stamp)
            label=re.sub(r"^(?:正在|在)","",str(act.get("label") or "")[:48])
            if label:
                return f"你正在{label}（{act['room']}），还没做完。", ""
            return "", life_v2.completion_line(life_v2.recent_completion(info,stamp,phase))
        if not self._activity_enabled():
            return "", ""
        now = self._num(now if now is not None else time.time(), 0.0)
        if not isfinite(now) or now <= 0:
            return "", ""
        here = _label(info.get("her_place")) or _label(info.get("place"))
        if here not in ROOMS:
            return "", ""
        mute = self._num(info.get("activity_mute_before"), 0.0)
        if isfinite(mute) and 0 < mute - now <= 2 * 86400:
            return "", ""  
        level = self._activity_level(info)
        act, _next_at, done = self._activity_read(info, now)
        if act and now >= act["end"]:
            
            
            spec = ACTIVITY_BY_ID[act["id"]]
            if (act["room"] == here and 0 <= now - act["end"] <= 1800
                    and self._activity_allowed(spec, here, now, level, starting=False)):
                return "", f"你刚{spec['done']}。"
            return "", ""
        if act and act["room"] == here:
            spec = ACTIVITY_BY_ID[act["id"]]
            if act["start"] <= now and self._activity_allowed(
                    spec, here, now, level, starting=False):
                span = act["end"] - act["start"]
                pos = (now - act["start"]) / span if span > 0 else 1.0
                phase = spec["phases"][0 if pos < 1 / 3 else 1 if pos < 2 / 3 else 2]
                if not phase.startswith("正在"):
                    phase = "正在" + phase
                return f"你{phase}。", ""
        if done:
            last = done[-1]
            spec = ACTIVITY_BY_ID.get(last["id"])
            if (spec and last["room"] == here and 0 <= now - last["at"] <= 1800
                    and self._activity_allowed(spec, here, last["at"], level, starting=False)):
                return "", f"你刚{spec['done']}。"
        return "", ""

    def _activity_yield(self, info: dict, now: float | None = None, hold: float = 300.0) -> bool:
        """更多说明见学习包 README。"""
        now = self._num(now if now is not None else time.time(), 0.0)
        if not isfinite(now) or now <= 0:
            return False
        hold = self._num(hold, 300.0)
        if not isfinite(hold) or hold < 0:
            hold = 0.0
        hold = min(hold, 86400.0)
        changed = False
        if info.pop("activity_v2_done",None) is not None:
            changed=True
        if info.pop("activity_v2",None) is not None:
            if info.get("phase")=="activity": info["phase"]="idle"
            changed=True
        if "activity" in info:
            act, next_at, done = self._activity_read(info, now)
            if act and now >= act["end"]:
                changed = self._activity_finish(info, now, act, done) or changed
            else:
                info.pop("activity", None)
                info["activity_next_at"] = max(next_at, now + 300)
                changed = True
        
        
        deadline = now + hold
        for key in ("activity_hold_until", "activity_mute_before", "activity_next_at"):
            old = self._num(info.get(key), 0.0)
            
            
            if not isfinite(old) or old < 0 or old > now + 2 * 86400:
                old = 0.0
            value = max(old, deadline)
            if info.get(key) != value:
                info[key] = value
                changed = True
        return changed

    def world_snapshot(self, umo: str) -> dict:
        """快照：她此刻在哪儿、穿什么、窗外什么天、身边有什么动静。

        骰子插件拿它当主动搭话的素材，省得又去念新闻。
        顺手把到期的 life tick 补上：她可能一整天没开口，不能因此没有现场。
        """
        try:
            info = self._state(umo)
        except Exception:  # noqa: BLE001
            return {}
        if not isinstance(info, dict):
            return {}
        
        
        _rows = info.get("life")
        
        life_backup = ([dict(row) if isinstance(row, dict) else row for row in _rows]
                       if isinstance(_rows, list) else _rows)
        next_backup = info.get("life_next_at")
        try:
            if self._life_tick(umo, info):
                self._save(umo, info)
        except Exception as exc:  # noqa: BLE001
            
            
            info["life"] = life_backup
            info["life_next_at"] = next_backup
            logger.warning("World life snapshot save failed umo=%s: %s", umo, exc)
        now = time.time()
        here = str(info.get("her_place") or info.get("place") or "")
        life = []
        rows = info.get("life")
        rows = rows if isinstance(rows, list) else []
        
        hidden = life_done_indexes(rows, here, now, 45 * 60)
        for idx in range(len(rows) - 1, -1, -1):
            row = rows[idx]
            if not isinstance(row, dict):
                continue
            text = str(row.get("text") or "").strip()
            try:
                at = float(row.get("at") or 0)
            except (TypeError, ValueError, OverflowError):
                continue
            row_place = str(row.get("place") or "")
            if row_place and here and row_place != here:
                continue  
            
            
            if text and idx in hidden:
                continue
            if text and 0 <= now - at <= 45 * 60:
                life.append(text)
            if len(life) >= 3:
                break
        weather = info.get("weather")
        doing, done = self._activity_view(info, now)
        
        
        def _core(text: str) -> str:
            body = str(text or "").strip()
            if body.startswith("你正在"):
                body = body[len("你正在"):]
            elif body.startswith("你刚"):
                body = body[len("你刚"):]
            return body.rstrip("。")

        act_texts = [_core(t) for t in (doing, done) if t]
        if act_texts:
            def _same_thing(line: str) -> bool:
                body = _core(line)
                return any(min(len(a), len(body)) >= 4 and (a in body or body in a)
                           for a in act_texts)
            life = [x for x in life if not _same_thing(x)]
        return {
            "place": str(info.get("her_place") or info.get("place") or ""),
            "wearing": str(info.get("wearing") or ""),
            "weather": str(weather.get("text") or "") if isinstance(weather, dict) else "",
            "life": life,
            "events": self._event_texts(info.get("events"), 3),
            "doing": doing,
            "done": done,
        }

    def _body_tick(self, umo: str, info: dict, text: str = "") -> bool:
        """推进发育。返回 True 表示需要落盘（长大了 / 记了一次刺激 / 攒够一天的量）。

        纯时间也长，但一次最多补 30 天，免得久没聊突然跳两档；没攒到 1% 就先不写盘，
        等下次一起算，省得每个请求都写一次 state.json。
        """
        body = self._ensure_body(info)
        now = time.time()
        rate = max(0.0, self._fnum("body_growth_per_day", 0.06))
        bonus = max(0.0, self._fnum("body_stim_bonus", 0.02))
        per_day = max(1, int(self._fnum("body_stim_per_day", 3)))
        max_days = max(0.0, self._fnum("body_growth_max_days", 30))
        day = time.strftime("%Y-%m-%d")
        if body.get("stim_day") != day:
            body["stim_day"] = day
            body["stim_today"] = 0
        last = float(body.get("updated") or 0)
        days = min(max_days, max(0.0, (now - last) / 86400)) if last else 0.0
        gain = days * rate
        stimmed = False
        if text and BODY_STIM.search(text) and int(body.get("stim_today") or 0) < per_day:
            body["stim_today"] = int(body.get("stim_today") or 0) + 1
            gain += bonus
            stimmed = True
            logger.info("World body stim umo=%s today=%d/%d",
                        umo[-8:], body["stim_today"], per_day)
        if gain <= 0:
            return stimmed
        if not stimmed and gain < 0.01:
            return False
        body["progress"] = float(body.get("progress") or 0.0) + gain
        body["updated"] = now
        cup = str(body.get("cup") or BODY_START)
        grew = 0
        while float(body["progress"]) >= 1.0 and cup != BODY_CUPS[-1]:
            body["progress"] = float(body["progress"]) - 1.0
            cup = BODY_CUPS[BODY_CUPS.index(cup) + 1]
            grew += 1
        if cup == BODY_CUPS[-1]:
            
            body["progress"] = min(float(body["progress"]), 0.999)
        if cup != str(body.get("cup")):
            body["cup"] = cup
            body["grew_at"] = now
            body["grew_count"] = int(body.get("grew_count") or 0) + max(1, grew)
            self._note(info, f"她的胸又发育了一点（{cup} 罩杯）")
            logger.info("World body grew umo=%s cup=%s", umo[-8:], cup)
        body["bust_cm"] = round(World._bust_cm(
            body.get("cup"), body.get("progress"), body.get("underbust_cm")), 1)
        return True

    def _body_view(self, info: dict) -> dict:
        """把状态换算成能看的尺寸：胸围 = 下胸围 + 罩杯差（再按进度插值）。"""
        body = self._ensure_body(info)
        cup = str(body.get("cup") or BODY_START)
        idx = BODY_CUPS.index(cup)
        prog = float(body.get("progress") or 0.0)
        under = float(body.get("underbust_cm") or 68.0)
        cur = BODY_CUP_DIFF[cup]
        nxt = BODY_CUP_DIFF[BODY_CUPS[idx + 1]] if idx + 1 < len(BODY_CUPS) else cur
        diff = cur + max(0.0, nxt - cur) * prog
        shift = idx + prog - BODY_CUPS.index(BODY_START)
        return {
            "age": int(body.get("age") or 18),
            "cup": cup,
            "progress": prog,
            "next_cup": BODY_CUPS[idx + 1] if idx + 1 < len(BODY_CUPS) else "",
            "capped": cup == BODY_CUPS[-1],
            "underbust_cm": round(under, 1),
            "bust_cm": round(under + diff, 1),
            "waist_cm": round(float(body.get("waist_cm") or 58.0) + shift * 0.4, 1),
            "hip_cm": round(float(body.get("hip_cm") or 86.0) + shift * 1.05, 1),
            "weight_kg": round(float(body.get("weight_kg") or 43.5) + shift * 1.15, 1),
            "height_cm": round(float(body.get("height_cm") or 156.0), 1),
            "grew_at": float(body.get("grew_at") or 0),
            "grew_count": int(body.get("grew_count") or 0),
            "stim_today": int(body.get("stim_today") or 0),
        }

    def _body_line(self, info: dict) -> str:
        v = self._body_view(info)
        tail = "这是她的上限，已经定型了" if v["capped"] else f"还在长，上限 {BODY_CUPS[-1]} 罩杯"
        return (
            f"你今年 {v['age']} 岁，{v['height_cm']:.0f}cm、{v['weight_kg']:.1f}kg，"
            f"{v['cup']} 罩杯（胸围 {v['bust_cm']:.1f}、下胸围 {v['underbust_cm']:.1f}、"
            f"腰 {v['waist_cm']:.1f}、臀 {v['hip_cm']:.1f}）——{tail}。"
        )

    @staticmethod
    def _body_growth_note(v: dict) -> str:
        if v["capped"]:
            return f"{v['cup']} 罩杯（上限，不再长）"
        pct = int(max(0.0, min(1.0, v["progress"])) * 100)
        return f"{v['cup']} → {v['next_cup']}：{pct}%"

    def _state(self, umo: str) -> dict:
        if self._sandbox_umo(umo):
            sandbox = self._sandbox_store()
            if umo not in sandbox:
                if len(sandbox) >= 128: sandbox.pop(next(iter(sandbox)))
                sandbox[umo] = self._new_state()
            return deepcopy(sandbox[umo])
        with self._lock:
            data = self._read_unlocked()
            info = data.get(umo)
            if not isinstance(info, dict):
                info = self._new_state()
                info["prompt"] = self.prompt_for(info)
                if not data and getattr(self, "_corrupt_seen", False):
                    return info
                data[umo] = info
                self._write_unlocked(data)
        events = info.get("events")
        info["events"] = (events if isinstance(events, list) else [])[-60:]
        self._ensure_body(info)
        if self._body_tick(umo, info):
            self._save(umo, info)
        info.setdefault("wardrobe", [])
        self._ensure_drawer(info)
        info.setdefault("desk", [])
        wardrobe = info.get("wardrobe")
        if isinstance(wardrobe, list) and len(wardrobe) > 60:
            info["wardrobe"] = wardrobe[-60:]
        return info

    def _save(self, umo: str, info: dict) -> None:
        items = self._normalize_outfit_items(info)
        if items or info.get("outfit_items"):
            self._write_outfit_fields(info, items or self._legacy_outfit_items(info))
        info["updated"] = time.time()
        info["prompt"] = self.prompt_for(info)
        if self._sandbox_umo(umo):
            self._sandbox_store()[umo] = deepcopy(info)
            return
        
        
        with self._lock:
            data = self._read_unlocked()
            
            
            
            if not data and getattr(self, "_corrupt_seen", False):
                logger.error("World save aborted: state was unreadable, refusing to overwrite")
                return
            data[umo] = info
            self._write_unlocked(data)

    SCENE_FIELDS = ("place", "place_note", "place_tags", "her_place", "wearing", "outfit_name",
                    "outfit_tags", "outfit_items", "outfit_adjust", "outfit_condition", "clothing_level",
                    "his_wearing", "his_outfit_items", "his_outfit_tags", "cosplay", "cosplay_hair")

    def save_bookmark(self, umo: str, title: str, recap: str) -> dict | None:
        info = self._state(umo)
        rows = info.setdefault("scene_bookmarks", [])
        if not isinstance(rows, list):
            return None
        used = max((_bookmark_id(row.get("id")) for row in rows if isinstance(row, dict)), default=0)
        number = max(_bookmark_id(info.get("next_bookmark")), used + 1)
        if not _bookmark_id(number):
            return None
        item = dict(id=number, title=title[:40], recap=recap[:500], created=time.time(),
                    scene=deepcopy({key: info[key] for key in self.SCENE_FIELDS if key in info}))
        info["next_bookmark"] = number + 1
        rows.append(item)
        info["scene_bookmarks"] = rows[-20:]
        self._save(umo, info)
        return item

    def bookmarks(self, umo: str) -> list:
        info = self._read().get(umo)
        rows = _rows(info.get("scene_bookmarks")) if isinstance(info, dict) else []
        return [deepcopy(dict(row, id=number)) for row in rows if isinstance(row, dict)
                and (number := _bookmark_id(row.get("id")))]

    def resume_bookmark(self, umo: str, number: int) -> dict | None:
        if not _bookmark_id(number):
            return None
        info = self._state(umo)
        item = next((row for row in _rows(info.get("scene_bookmarks")) if isinstance(row, dict)
                     and _bookmark_id(row.get("id")) == number), None)
        scene = item.get("scene") if item else None
        if not isinstance(scene, dict) or not isinstance(scene.get("place"), str) or not scene["place"].strip():
            return None
        containers = {"outfit_items": list, "his_outfit_items": list,
                      "outfit_condition": dict, "outfit_adjust": (list, dict)}
        for key in self.SCENE_FIELDS:
            value = scene.get(key)
            if value is None:
                continue
            if key == "clothing_level":
                if _number(value) not in (0, 1, 2, 3):
                    return None
            elif not isinstance(value, containers.get(key, str)):
                return None
            elif key in ("outfit_items", "his_outfit_items") and not all(isinstance(it, dict) for it in value):
                return None
        for field in self.SCENE_FIELDS:
            info.pop(field, None)
        info.update({key: deepcopy(scene[key]) for key in self.SCENE_FIELDS if key in scene})
        self._save(umo, info)
        return dict(item, id=number)

    def update_outfit(self, umo: str, items: list[dict], *, adjustments=None, who: str = "her") -> bool:
        if not self._allowed(umo):
            return False
        info = self._state(umo)
        if who == "him":
            info.update(his_outfit_items=items, his_wearing=scene_v2.describe_his_cn(items),
                        his_outfit_tags=scene_v2.his_tags(items))
        else:
            if adjustments is not None:
                info["outfit_adjust"] = adjustments
            self._write_outfit_fields(info, items)
        self._save(umo, info)
        return True

    def move_scene(self, umo: str, room: str) -> bool:
        if not self._allowed(umo) or room not in ROOMS:
            return False
        info = self._state(umo)
        previous = info.pop("her_place", None)
        if self._apply_move(umo, info, room):
            return True
        if previous:
            self._save(umo, info)
        return True

    
    def _weather_sync(self, city: str) -> str:
        url = f"https://wttr.in/{urllib.parse.quote(city_query(city))}?format=j1&lang=zh"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/8.4.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8", "ignore"))
        cur = (data.get("current_condition") or [{}])[0]
        desc = ((cur.get("lang_zh") or [{}])[0].get("value") or "").strip()
        if not desc or desc.isascii():
            desc = ((cur.get("weatherDesc") or [{}])[0].get("value") or "").strip()
        desc = zh_weather(desc)
        temp = cur.get("temp_C")
        feels = cur.get("FeelsLikeC")
        wind = cur.get("windspeedKmph")
        bits = [desc] if desc else []
        if temp:
            bits.append(f"{temp}℃")
        try:
            if feels and temp and abs(int(feels) - int(temp)) >= 3:
                bits.append(f"体感{feels}℃")
            if wind and int(wind) >= 25:
                bits.append(f"风挺大（{wind}km/h）")
        except (TypeError, ValueError):
            pass
        return "，".join(bits)

    def _refresh_weather(self, umo: str, info: dict) -> None:
        if not self.config.get("weather_enabled", True):
            return
        cached = info.get("weather") if isinstance(info.get("weather"), dict) else {}
        if cached.get("text") and 0 <= time.time() - _number(cached.get("ts"), 0) < 1800:
            return
        if not hasattr(self, "_weather_tasks"):
            self._weather_tasks = {}
        tasks = self._weather_tasks
        if umo not in tasks:
            task = asyncio.create_task(self._weather(umo, info))
            tasks[umo] = task
            def done(completed):
                tasks.pop(umo, None)
                if not completed.cancelled() and completed.exception():
                    logger.warning("World weather refresh failed: %s", type(completed.exception()).__name__)

            task.add_done_callback(done)

    async def _weather(self, umo: str, info: dict) -> str:
        if not self.config.get("weather_enabled", True):
            return ""
        cache = info.get("weather") if isinstance(info.get("weather"), dict) else {}
        if cache.get("text") and 0 <= time.time() - _number(cache.get("ts"), 0) < 1800:
            return str(cache["text"])
        city = str(self.config.get("city") or "").strip()
        if not city:
            return ""
        failed_city, retry_at = self._weather_retry
        if city == failed_city and time.monotonic() < retry_at:
            return str(cache.get("text") or "")
        try:
            text = await asyncio.wait_for(asyncio.to_thread(self._weather_sync, city), timeout=9)
        except Exception as exc:  # noqa: BLE001
            self._weather_retry = (city, time.monotonic() + 300)
            logger.info("World weather unavailable: %s", type(exc).__name__)
            return str(cache.get("text") or "")
        if text:
            weather = {
                "text": text,
                "ts": time.time(),
                "label": str(self.config.get("city_label") or self.config.get("city") or "").strip(),
            }
            with self._lock:
                data = self._read_unlocked()
                current = data.get(umo)
                if isinstance(current, dict):
                    current["weather"] = weather
                    current["updated"] = time.time()
                    current["prompt"] = self.prompt_for(current)
                    self._write_unlocked(data)
                    info.update(current)
        return text

    def _apply_presence(self, umo: str, info: dict, text: str) -> bool:
        """更多说明见学习包 README。"""
        body = (text or "")[:400]
        if not body:
            return False
        state = info.get("presence") or {"at_home": True, "since": time.time()}
        at_home = bool(state.get("at_home", True))
        evidence = _presence_evidence(body)
        if evidence is None or evidence[0] == at_home:
            return False
        present, clause = evidence
        if present:
            kind, signal = "他回来了", "came_home"
        elif re.search(r"(?:上课|上学|学校|教室)", clause):
            kind, signal = "他去上课了", "left_home"
        elif re.search(r"(?:上班|公司|单位)", clause):
            kind, signal = "他去上班了", "left_home"
        else:
            kind, signal = "他出门了", "left_home"
        info["presence"] = {"at_home": present, "since": time.time()}
        self._note(info, kind)
        self._save(umo, info)
        self._emotion_event(umo,signal)
        logger.info("World presence umo=%s at_home=%s(%s)", umo, present, kind)
        return True

    
    
    STAY_HER = re.compile(
        r"(?:你|您)(?:就)?(?:留在|先留|待在那|呆在那|在那(?:里)?等)"
        
        
        r"|(?:别|不用|不要)跟(?:着)?(?:我|我们)(?=过来|来|走|出去|，|。|！|？|$)"
        r"|(?:别|不用|不要)过来|我自己(?:去|过去|走)"
    )

    
    
    
    SUMMON_WORDS = re.compile(
        r"(?:过来|回到|回来|进来|进屋|上床|上来|一起|抱你|抱抱|来吧)")
    SUMMON_BLOCK = re.compile(r"(?:别|不要|不用|不许|不准|先别|等我|等会)")

    _MOVE_CONDITION = re.compile(r"如果|假如|假设|要是|万一|只要|倘若|除非")
    _MOVE_TOPIC = re.compile(
        r"^(?:(?:请|麻烦|请帮我|帮我|能不能|可以)\s*)*(?:翻译|解释|引用|复述|转述|改写|朗读|假装|举例|比如|例如)"
        r"|^(?:(?:请|请帮我|帮我|麻烦)\s*)?把[^。！？；]{1,55}(?:翻译|转述|复述|引用|改写)(?:成|为)?"
        r"|^(?:这|那)(?:句话|句|个词|种表达)(?:用[^：:]{1,12})?(?:怎么(?:说|讲|写|翻译)|(?:是)?什么意思)[：:]"
        r"|^(?:想象|回忆)(?:一下|一下子)?(?:你|我|她|他|我们|当时|过去)"
        r"|^(?:(?:我(?:的)?)?(?:朋友|老师|同学|室友|同事)|他说|她说|他|她|记者|作者|对方|有人|原文|小说里|台词里)"
        r"(?:(?:刚才|以前|昨天|跟我|对我|曾经)){0,3}(?:说过|说|写道|问道|讲|告诉我|提醒我|[：:])"
    )
    _MOVE_PAST = re.compile(r"^(?:我(?:们)?|你|她|他)?\s*(?:昨天|昨晚|前天|上次|上周|当时|那会儿|那时|曾经|以前)")
    _MOVE_RECENT = re.compile(r"^(?:我(?:们)?|你|她|他)?\s*(?:刚才|方才|先前|之前)")
    _MOVE_COMPLETED = re.compile(
        r"^(?:但(?:是)?|不过|现在|今天|刚才|刚刚|方才)?(?:我|我们)(?:已经|已|刚刚|刚才|刚|现在|方才)?"
        r"(?:走到|走进|走回|拐进|回到|来到|到了|进了|去了|刚到|已经到)"
    )
    _MOVE_NOW_RESET = re.compile(
        r"^(?:(?:但(?:是)?|不过|而现在|现在|今天|此刻|这会儿|其实|实际上)(?:我|我们)(?:已|刚|正在|就在|在|走|到|进|回)"
        r"|(?:我|我们)(?:现在|此刻|这会儿)(?:已|刚|正在|就在|在|走|到|进|回))"
    )
    _MOVE_QUESTION_FRAME = re.compile(r"^(?:请问|你(?:觉得|知道|还记得))")
    _MOVE_QUESTION = re.compile(
        r"^(?:请问|你(?:觉得|知道|还记得)|(?:我(?:们)?|你|她|他)?(?:怎么|怎样|为什么|为何|为啥|是否))|"
        r"要不要|能不能|可不可以|是不是|好不好|(?:什么|在哪(?:儿|里)?|哪间|哪个|如何|吗|么|嘛)(?:呀|啊|呢)?$"
    )
    _MOVE_FUTURE = re.compile(
        r"^(?:我(?:们)?|你|她|他)?\s*(?:明天|明早|明晚|后天|下周|以后|打算|拟(?:去|到|进|回)|"
        r"稍后|待会儿?|等会儿?|等一下|一会儿?|晚点|晚一些|随后|等(?:我|你|她|他)(?:先)?(?:到|过来|回|去|进))|"
        r"(?:准备|想要|想先|想)(?:去|到|进|回|上|过来)|"
        r"(?:去|到|进|回)[^，。！？]{0,12}(?:以后|之后|后再|之后再)"
    )
    _MOVE_NEGATED = re.compile(
        r"(?:(?:不(?:会|想|打算|准备|要|用)|没(?:有)?|并未|未曾|先别|别|不许|不准)[^，。！？]{0,5}|不)"
        r"(?:去|到|在|进|回|过来|上来|进屋|走|坐|躺)"
    )
    _MOVE_SEEK_HER = re.compile(r"^(?:我|我们)(?:现在|马上|这就)?(?:去|过去|过来|来)找你(?:了|啦|呀|吧)?$")
    _SMART_WALK = re.compile(
        r"^(?:请|来吧|好[啊呀]?|那|现在|然后|一起|就|我(?:们)?|你|自己|已经|先|刚刚|往|就往|这就|从){0,8}"
        r"(?:走|挪|来到|冲|到|回|进|去|坐|躺|上|钻|过|往)"
    )

    @classmethod
    def _movement_evidence(cls, text: str) -> str:
        """Keep current location evidence only; never rewrite what the user or provider sees."""
        body = str(text or "")[:600]
        def mark_quote(m):
            stopped = m.group(0)[-2:-1] in ("。", "！", "？", "!", "?")
            preceding = re.split(r"[。！？!?；;\n]", m.string[:m.start()])[-1]
            joins_clause = m.string[m.end():].lstrip().startswith(("，", ","))
            
            boundary = stopped and not joins_clause and not cls._MOVE_CONDITION.search(preceding)
            return "〔引语〕" + ("。" if boundary else "")

        body = cls._QUOTED.sub(mark_quote, body)
        body = re.sub(r"‘[^’]*’|(?<![A-Za-z0-9])'[^'\r\n]*'(?![A-Za-z0-9])", mark_quote, body)
        keep = []
        for match in re.finditer(r"([^。！？!?；;\n]+)([。！？!?；;\n]|$)", body):
            sentence, end = match.groups()
            parts = [p.strip(" \t（()）") for p in re.split(r"[，,]", sentence)]
            parts = [p for p in parts if p]
            carried = False
            for i, part in enumerate(parts):
                if carried:
                    if not cls._MOVE_NOW_RESET.match(part):
                        continue
                    carried = False
                if cls._MOVE_CONDITION.search(part):
                    carried = True  
                    continue
                if cls._MOVE_TOPIC.match(part):
                    carried = "〔引语〕" not in part  
                    continue
                if cls._MOVE_PAST.search(part) or (cls._MOVE_RECENT.search(part) and not cls._MOVE_COMPLETED.match(part)):
                    carried = True
                    continue
                if cls._MOVE_FUTURE.search(part) or cls._MOVE_QUESTION_FRAME.match(part):
                    carried = True
                    continue
                if ((end in ("?", "？") and i == len(parts)-1) or cls._MOVE_QUESTION.search(part)
                        or "〔引语〕" in part
                        or any(c in part for c in '“”「」『』"`')):
                    continue
                
                if cls._MOVE_NEGATED.search(part) and not cls.STAY_HER.search(part):
                    continue
                keep.append(part)
        return "。".join(keep)

    def _summoned(self, text: str, *, filtered: bool = False) -> bool:
        body = text if filtered else self._movement_evidence(text)
        for clause in body.split("。"):
            if not clause or self.SUMMON_BLOCK.search(clause):
                continue
            if self.SUMMON_WORDS.search(clause):
                if "一起" in clause and not re.search(r"一起(?:坐|待|在这)|过来|回到|回来|进来|进屋|上床|上来|抱你|抱抱|来吧", clause):
                    continue
                return True
        return False

    def _smart_move_evidenced(self, movement: str, info: dict, room: str) -> bool:
        if room not in ROOMS:
            return False
        for clause in movement.split("。"):
            if self._MOVE_SEEK_HER.fullmatch(clause) and info.get("her_place") == room:
                return True
            if self._SMART_WALK.match(clause):
                named = {name for name in ROOMS if name in clause}
                named.update(dest for alias, dest in ROOM_ALIASES.items() if alias != "门口" and alias in clause)
                if named == {room}:
                    return True
        return False

    def _apply_move(self, umo: str, info: dict, room: str, text: str = "") -> bool:
        if room not in ROOMS or info.get("place") == room:
            return False
        old = str(info.get("place") or "")
        
        
        her_old = str(info.get("her_place") or old)
        
        
        stay = bool(text) and bool(her_old) and old != room and bool(self.STAY_HER.search(text))
        her_before = str(info.get("her_place") or old)
        info["place"] = room
        if stay:
            info["her_place"] = her_old
            self._note(info, f"他去了{room}，她留在{her_old}")
        else:
            
            
            info.pop("her_place", None)
            self._note(info, f"你们走到了{room}")
        her_after = her_old if stay else room
        room_def = ROOMS[room]
        info["place_note"] = room_def["note"]
        info["place_tags"] = room_def["tags"]
        info["desk"] = list(room_def.get("desk") or [])  # type: ignore[arg-type]
        
        if her_after != her_before:
            self._activity_yield(info, hold=300)
        self._save(umo, info)
        logger.info("World moved umo=%s room=%s", umo, room)
        return True

    
    
    _HER_ROOMS = "|".join(ROOMS)
    _HER_MOVE = re.compile(
        rf"^(?:我(?:已经|刚刚|现在|先|就)?|起身|转身)"
        rf"(?:走到|走进|走回|来到|到了|回到|进了|回了|去|回)(?:了)?({_HER_ROOMS})"
        r"(?:了|啦|呢|坐一会儿?|歇一会儿?|找你|等你|洗碗|拿东西|看一下)?[啊呀哦]*$"
    )
    _HER_STAGE_MOVE = re.compile(rf"^(?:起身|转身)?(?:走到|走进|走回|来到|回到)({_HER_ROOMS})(?:里|了)?$")
    _QUOTED = re.compile(r'“[^”]*”|「[^」]*」|『[^』]*』|"[^"\n]*"|```[\s\S]*?```|`[^`\n]*`')
    _NOT_NOW = re.compile(r"如果|要是|万一|等(?:会|一下|我|他|你)|然后|之后|一会儿?再|明天|昨天|刚才|打算|想(?:要|去)|准备|不(?:会|去|用|想)|别|不是")
    _WHERE_QUERY = re.compile(r"^(?:你(?:(?:现在|这会儿|此刻|这会))?|现在你?|这会儿你?)?(?:在哪(?:儿|里)?|在(?:哪个|哪间)房间|在什么地方|去哪儿了)(?:呢|呀|啊|嘛)?$")
    _DOING_QUERY = re.compile(r"^(?:你(?:(?:现在|这会儿|此刻|这会))?|现在你?|这会儿你?)?(?:在(?:忙啥|忙什么|做什么|干嘛|干啥|做啥|做什么事)|在干什么|干嘛呢|忙什么呢)(?:呢|呀|啊|嘛)?$")
    _CREATIVE_SCENE = re.compile(r"(?:写|编|续写|改写|生成|翻译|润色|仿写|模仿|复述|引用)(?:一段|一篇|个|一个|这段|这句|下列|下面|成|一首)?[^。！？\n]{0,20}(?:故事|小说|作文|剧本|台词|小剧场|场景|片段|段话|句子|对话|诗)|(?:^|[，,：:])(?:帮我|请|能不能)?(?:把[^。！？]{1,24})?(?:翻译|润色|复述|引用|改写)")
    _DISH_QUERY = re.compile(r"^你(?:现在|这会儿|还)?(?:还)?在(?:洗|刷)(?:碗|盘子|碗筷|餐具)(?:呢|吗|嘛)$")
    _CONDITIONAL = re.compile(r"如果|假如|要是|万一|只要|等(?:我|你|他|到|会|一下)|要不要|是不是")
    _CURRENT_CLAIM = re.compile(
        rf"^(?:[（(]\s*)?(?:我(?:这会儿|现在|目前|还)?(?:又)?(?:正(?:在)?|还在|在)|正在|还在)"
        rf"(?:在)?(?:(?P<room>{_HER_ROOMS})(?:里|上)?\s*)?"
        r"(?P<act>(?:洗|刷)(?:着)?(?:碗筷|餐具|碗|盘子)|洗(?:着)?杯子|煮(?:着)?(?:面条|面)|泡澡|弹钢琴|弹琴|晾衣服)?"
        r"(?:呢|啦|呀|哦|啊|着|嘛|咯|的|呢啦)?(?P<sep>[)）\s]*[，,。！!；;…\n]|[)）]*$)"
    )
    _SPOKEN_SCENE_LEAD = re.compile(r'^[ \t　]*(?:嗯嗯?|唔|哦|啊)[ \t　]*[，,。][ \t　]*')
    _CLAIM_ROOMS = (("洗","厨房"),("刷","厨房"),("煮","厨房"),("泡澡","浴室"),("弹","客厅"),("晾","阳台"))

    @classmethod
    def _her_committed_move(cls, text):
        text=cls._QUOTED.sub("〔引语〕",(text or "")[:600])
        if any(c in text for c in '\"“”「」『』`'):return ""
        room="";conditional=False
        
        for hit in re.finditer(r"([^，,。！？!?；;\n]+)([，,。！？!?；;\n]|$)",text):
            part,end=hit.groups()
            conditional=conditional or bool(cls._CONDITIONAL.search(part))
            blocked=conditional or end in ("?","？") or cls._NOT_NOW.search(part)
            if end not in ("，",","):conditional=False
            if blocked:continue
            if "〔引语〕" in part:continue
            stage=part.lstrip().startswith(("(","（"))
            sentence=part.strip(" \t（()）")
            m=cls._HER_MOVE.fullmatch(sentence)
            if not m and stage:m=cls._HER_STAGE_MOVE.fullmatch(sentence)
            if m:room=m[1]
        return room

    def _current_scene(self,umo):
        """Read the same room/active activity as the UI; no migration or tick."""
        if not self._allowed(umo):return {}
        try:
            if self._sandbox_umo(umo):
                info=deepcopy(getattr(self,"_sandbox",{}).get(umo,{}))
            else:
                info=self._read(recover=False).get(umo,{})
            if not isinstance(info,dict):return {}
            now=time.time()
            her=info.get("her_place") or info.get("place")
            if not isinstance(her,str) or her not in ROOMS:return {}
            a,phase=life_v2.visible(info,now,legacy=not self.config.get("life_v2",True))
            if self.config.get("life_v2",True):
                line=next((label for aid,label,room,*_ in life_v2.LIFE if a.get("id")==aid and her==room),"")
                label=re.sub(r"^(?:正在|在)","",line)
            else:
                legacy,_=self._activity_view(info,now)
                label=legacy.removeprefix("你正在").rstrip("。") if a and legacy.startswith("你正在") else ""
            return {"room":her,"phase":phase,"activity":label}
        except (AttributeError,TypeError,ValueError):
            return {}

    @staticmethod
    def _scene_sentence(scene, with_activity=True):
        room=scene.get("room")
        if not room:return "我这会儿在哪间屋，一时说不上来。"
        if with_activity and scene.get("activity"):
            action=scene["activity"].removeprefix(room)
            return f"我在{room}{action}呢。"
        return f"我在{room}呢。"

    def ground_scene_reply(self,umo,text):
        """Existing anchored correction for a bare, certain present-tense claim."""
        return self._ground_scene_reply(umo,text)

    def ground_spoken_scene_reply(self,umo,text,*,source=None):
        """Also allow one exact conversational opener, not an authored passage."""
        heard=source.strip() if isinstance(source,str) else ""
        spoken=source is None or (heard and not heard.startswith(("/","／"))
                                  and not self._CREATIVE_SCENE.search(heard))
        return self._ground_scene_reply(umo,text,spoken=spoken)

    def _ground_scene_reply(self,umo,text,*,spoken=False):
        """A correction reads the projection without mutating the world."""
        if not isinstance(text,str) or not self._allowed(umo):return text
        lead=self._SPOKEN_SCENE_LEAD.match(text) if spoken else None
        body=text[lead.end():] if lead else text
        m=self._CURRENT_CLAIM.match(body)
        if not m or not (m["room"] or m["act"]):return text
        if self._NOT_NOW.search(m[0]) or self._her_committed_move(text):return text
        scene=self._current_scene(umo)
        if not scene:return text
        room=m["room"];act=m["act"] or ""
        implied=next((x for prefix,x in self._CLAIM_ROOMS if act.startswith(prefix)),None)
        wrong_room=any(claim and claim!=scene["room"] for claim in (room,implied))
        
        if not wrong_room:return text
        line=self._scene_sentence(scene)
        prefix=lead[0] if lead else ""
        stage=re.match(r"^[（(]\s*",body)
        
        end=len(body[:m.start("sep")].rstrip())
        tail=body[end:]
        if not stage and not tail.strip() and "\n" not in tail:
            return prefix+line+tail  
        
        return prefix+(stage[0] if stage else "")+line.removesuffix("。")+tail

    @filter.on_decorating_result(priority=5)
    async def ground_scene_result(self,event):
        get_extra=getattr(event,"get_extra",None)
        if not get_extra or not get_extra("world_scene_grounding"):return
        result=event.get_result()
        if not result or not result.is_llm_result():return
        for component in result.chain or ():
            if type(component).__name__=="Plain":
                raw=getattr(component,"text","")
                fixed=self.ground_spoken_scene_reply(event.unified_msg_origin,raw)
                if fixed!=raw:
                    component.text=fixed
                    logger.info("World constrained incompatible current-scene claim")
                break

    HERE_RE = re.compile(
        r"(?:我|人)?(?:在|到)(?:了)?\s*"
        r"(卧室|客厅|厨房|浴室|阳台|玄关|床上|床前|床边|床头|床|被窝|枕头|浴缸|淋浴|沙发|茶几|灶台|门口|鞋柜)"
    )

    
    
    
    MOVE_BLOCK = re.compile(
        r"(别|不要|不许|不用|不必|不想|不打算|不会|免得|省得|要是|如果|万一|除非|省得|别自己|别一个人)"
        r"[^。！？\n]{0,6}$"
    )
    MOVE_OTHER = re.compile(r"(你|他|您|他自己|你自己)[^。！？\n]{0,4}$")

    def _move_ok(self, body: str, match) -> bool:
        pre = body[max(0, match.start() - 12): match.start()]
        if self.MOVE_BLOCK.search(pre):
            return False
        if self.MOVE_OTHER.search(pre):
            return False
        return True

    def _room_in(self, text: str, current: str, *, filtered: bool = False, legacy_parse: bool = False) -> str:
        """Read current placement. The old parse is used only to preserve smart-call eligibility."""
        body = (text or "")[:600] if filtered or legacy_parse else self._movement_evidence(text)
        last_end = -1
        room = ""
        blocked = set()
        for pat in (MOVE_RE, USER_MOVE_RE, self.HERE_RE):
            for mt in pat.finditer(body):
                raw = mt.group(1)
                name = ROOM_ALIASES.get(raw, raw)
                
                
                
                if (name == "玄关" and raw == "门口"
                        and current and current != "玄关"
                        and not re.search(r"(?:玄关|大门|家门|入户|换鞋|鞋柜)", body)):
                    continue
                if not self._move_ok(body, mt):
                    blocked.add(name)
                elif mt.end() > last_end:
                    last_end, room = mt.end(), name
        if room:
            return room
        counts: dict[str, int] = {}
        for name in ROOMS:
            n = body.count(name)
            if n and name != current and name not in blocked:
                counts[name] = n
        if not counts:
            return ""
        name, n = max(counts.items(), key=lambda kv: kv[1])
        if name not in body[-40:]:
            return ""
        clauses = [body] if legacy_parse else body.split("。")
        arrived = any(
            ARRIVE_RE.search(clause[max(0, hit.start()-30):hit.start()+30])
            for clause in clauses for hit in re.finditer(re.escape(name), clause)
        )
        
        return name if arrived or (legacy_parse and n >= 2) else ""

    @staticmethod
    def _outfit_kind(info: dict) -> str:
        return outfit_kind(info)

    def _level_tags(self, info: dict, level: int) -> str:
        return level_tags(info, level)

    def _level_text(self, info: dict, level: int) -> str:
        return level_text(info, level)

    @staticmethod
    def _is_accessory(name: str) -> bool:
        """更多说明见学习包 README。"""
        text = str(name or "")
        mains = [k for k in GIFT_GARMENTS if k not in ("白丝", "丝袜", "项链", "耳环")]
        if any(m in text for m in mains):
            return False
        return any(a in text for a in ("项链", "耳环", "白丝", "黑丝", "丝袜", "过膝袜"))

    _ITEM_SENTENCE = re.compile(r"你身上[:：]?|还穿着|褪着没脱|已经脱了|什么都没穿")
    _ITEM_NARRATION = re.compile(r"还没脱|穿的是|我穿|她穿|我把|她把|我刚|她刚")
    _ITEM_SEPARATOR = re.compile(r"[，、；。！？,;.!?\r\n]")
    _SLOT_LABELS = {"outer": "外套", "top": "上衣", "dress": "裙子", "bra": "胸罩",
                    "panties": "内裤", "bottom": "长裤", "legwear": "袜子", "footwear": "鞋", "accessory": "配饰"}
    _SLOT_PATTERNS = (
        (r"兔女郎|cos服|制服|校服|连衣裙|连身|旗袍|睡裙|睡衣|睡袍|浴衣|婚纱|汉服|和服|体操服", "dress"),
        (r"外套|西装|开衫|夹克|大衣|皮衣|blazer|cardigan|jacket|overcoat|outerwear|\bcoat\b", "outer"),
        (r"胸罩|\bbra\b|bralette", "bra"),
        (r"内裤|短裤|panties|briefs|\bthong\b", "panties"),
        (r"内衣|lingerie|underwear|negligee", "bra"),
        (r"裙|套装|驾驶服|洋装|dress|uniform|apron|gown|qipao|cheongsam|skirt|leotard|costume|cosplay|"
         r"plugsuit|bodysuit|outfit|babydoll|pajama|nightgown|\brobe\b|swimsuit|bikini", "dress"),
        (r"衬衫|上衣|毛衣|针织衫|背心|hoodie|shirt|blouse|sweater|\btop\b", "top"),
        (r"长裤|牛仔裤|\bjeans\b|trousers|\bpants\b", "bottom"),
        (r"袜|黑丝|白丝|stocking|thigh[ -]?high|pantyhose|\bsock|garter", "legwear"),
        (r"鞋|靴|shoe|boot|heel|slipper|loafer|sneaker", "footwear"),
        (r"项链|耳环|配饰|头饰|手套|necklace|earrings|headdress|gloves", "accessory"),
    )

    @classmethod
    def _clean_item(cls, name: str) -> str:
        text = re.sub(r"^你身上[:：]?\s*", "", str(name or "").strip())
        text = cls._ITEM_SENTENCE.sub("；", text, count=1)
        text = cls._ITEM_SEPARATOR.split(text, maxsplit=1)[0]
        if cls._ITEM_NARRATION.search(text):
            return ""
        text = re.sub(r"[^\w\u4e00-\u9fff]|_", "", text)
        han = re.findall(r"[\u4e00-\u9fff]", text)
        if len(han) > 12 or len(text) > 24:
            return "".join(han[:9]) if len(han) >= 9 else text[:9]
        return text

    @classmethod
    def _slot_of(cls, tags: str, name: str = "") -> str:
        """先识别明确件名，再看标签，返回单一槽位。"""
        for text in (name, tags):
            for pattern, slot in cls._SLOT_PATTERNS:
                if re.search(pattern, text or "", re.I):
                    return slot
        return ""

    @classmethod
    def _normalize_outfit_items(cls, info: dict) -> list[dict]:
        rows = info.get("outfit_items")
        if not isinstance(rows, list):
            return []
        groups = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            raw = row.get("cn")
            state = row.get("state")
            if (not isinstance(raw, str) or state not in ("on", "slipped", "off")
                    or cls._ITEM_SENTENCE.search(raw) or cls._ITEM_NARRATION.search(raw)
                    or cls._ITEM_SEPARATOR.search(raw)):
                continue
            cn = cls._clean_item(raw)
            if not cn:
                continue
            tags = row.get("tags") if isinstance(row.get("tags"), str) else ""
            if not (cls._slot_of("", cn) or tags.strip(" ,")):
                continue
            groups.setdefault(cn, []).append(dict(row, cn=cn, tags=tags))
        items = []
        for cn, duplicates in groups.items():
            tags = ",".join(row["tags"] for row in duplicates)
            if cn == "兔女郎套装" and not re.search(r"bunny|leotard", tags, re.I):
                tags = "bunny girl, black leotard, bunny ears," + tags
            tags = ", ".join(dict.fromkeys(
                tag.strip().lower() for tag in tags.split(",") if tag.strip()
            ))
            final_slot = cls._slot_of(tags, cn)
            first = winner = duplicates[0]
            for row in duplicates[1:]:
                try:
                    current_ts, incoming_ts = float(winner.get("ts")), float(row.get("ts"))
                except (TypeError, ValueError, OverflowError):
                    continue
                if not (isfinite(current_ts) and isfinite(incoming_ts)):
                    continue
                if (incoming_ts > current_ts
                        or (incoming_ts == current_ts and final_slot
                            and row.get("slot") == final_slot != winner.get("slot"))):
                    winner = row
            stored_slot = first.get("slot")
            valid_slot = stored_slot if isinstance(stored_slot, str) and stored_slot in cls._SLOT_LABELS else ""
            item = dict(first, tags=tags, slot=final_slot or valid_slot or "dress", state=winner["state"])
            if winner is not first:
                item["ts"] = winner["ts"]
            items.append(item)
        return items

    _describe_wearing = staticmethod(_describe_wearing)

    @classmethod
    def _legacy_wearing(cls, text: str) -> str:
        clean = cls._ITEM_SENTENCE.sub("", str(text or "")).strip(" ：:；;。.")
        return cls._ITEM_SEPARATOR.split(clean, maxsplit=1)[0][:24].strip(" ：:；;。.")

    @classmethod
    def _legacy_outfit_items(cls, info: dict) -> list[dict]:
        wearing = str(info.get("wearing") or "")
        if cls._ITEM_SENTENCE.search(wearing):
            wearing = cls._legacy_wearing(wearing)
        items = scene_v2.parse_garments(wearing)
        return cls._normalize_outfit_items({"outfit_items": [
            dict(item, state="on") if item["state"] == "seen" else item for item in items
        ]})

    @classmethod
    def _wearing_view(cls, info: dict) -> str:
        items = cls._normalize_outfit_items(info)
        wearing = info.get("wearing")
        return _describe_wearing(items) if items else cls._legacy_wearing(wearing if isinstance(wearing, str) else "")

    @staticmethod
    def _garment_level(items: list[dict]) -> int:
        level = scene_v2.nudity(items)
        if level == "nude":
            return 3
        if level == "topless":
            return 2
        return int(any(item["state"] == "slipped" for item in items))

    @staticmethod
    def _outfit_adjust_tags(info: dict, outfit: str) -> str:
        extra = [scene_v2.adjust_tags(info.get("outfit_adjust"))]
        condition = info.get("outfit_condition") or {}
        if outfit and isinstance(condition, dict):
            if condition.get("torn"):
                extra.append("torn pantyhose" if re.search(r"pantyhose|thighhigh|sock", outfit) else "torn clothes")
            if condition.get("wet"):
                extra.append("wet clothes")
            if condition.get("wrinkled"):
                extra.append("wrinkled clothes")
        return ", ".join(tag for tag in extra if tag)

    @classmethod
    def _write_outfit_fields(cls, info: dict, items: list[dict]) -> None:
        items = cls._normalize_outfit_items({"outfit_items": items})
        tags = scene_v2.outfit_tags(items)
        adjustments = cls._outfit_adjust_tags(info, tags)
        info.update(outfit_items=items, wearing=_describe_wearing(items),
                    clothing_level=cls._garment_level(items),
                    outfit_tags=", ".join(part for part in (tags, adjustments) if part))

    @classmethod
    def _set_outfit_items(cls, info: dict, tags: str, name: str = "", keep: bool = False,
                          preset_items: list | None = None) -> None:
        items = cls._normalize_outfit_items(info)
        if keep and not items:
            items = cls._legacy_outfit_items(info)
        cn = cls._clean_item(name)
        if not cn and not preset_items:
            return
        now = time.time()
        if not keep:
            for item in items:
                if item["state"] != "off":
                    item.update(state="off", ts=now)
            info.update(outfit_adjust=[], outfit_condition={})

        if preset_items:
            roles = [tag.strip() for tag in tags.split(",")
                     if re.search(r"\b(?:costume|cosplay|plugsuit)\b", tag, re.I)]
            additions = [
                (slot, label, ", ".join(dict.fromkeys(
                    (*[word.strip() for word in words.split(",") if word.strip()], *roles)
                )) if slot == "dress" else words)
                for slot, label, words in preset_items
            ]
        else:
            slot = cls._slot_of(tags, name) or "dress"
            groups = {slot: []}
            last = slot
            for tag in (tag.strip() for tag in tags.split(",") if tag.strip()):
                if re.search(r"\bbra\b", tag, re.I) and re.search(r"\bpanties\b", tag, re.I):
                    groups.setdefault("bra", []).append("bra")
                    groups.setdefault("panties", []).append("panties")
                    last = "panties"
                else:
                    last = cls._slot_of(tag) or last
                    groups.setdefault(last, []).append(tag)
            additions = [
                (part, cn if part == slot else cls._SLOT_LABELS[part], ", ".join(words))
                for part, words in groups.items() if words or part == slot
            ]
        for slot, label, words in additions:
            if preset_items and "cosplay" in tags.lower() and "cosplay" not in words.lower():
                words = f"cosplay, {words}"
            items = [item for item in items if item["cn"] != cls._clean_item(label)]
            items.append(dict(slot=slot, cn=label, tags=words, state="on", ts=now,
                              _specific=True, generic=False, note=""))
        cls._write_outfit_fields(info, items)

    def _wearing_from_last_gift(self, umo: str, info: dict) -> str:
        """更多说明见学习包 README。"""
        gift = info.get("last_gift") or {}
        name = str(gift.get("name") or "")
        if not name:
            return ""
        if name in self._wearing_view(info):
            return ""
        try:
            age = time.time() - float(gift.get("at") or 0)
        except (TypeError, ValueError):
            age = 1e9
        window = self._fnum("gift_wear_window_minutes", 120.0) * 60
        if age > window:
            return ""
        tags = str(gift.get("tags") or "")
        keep = self._is_accessory(name) and bool(self._wearing_view(info))
        if not keep:
            info["outfit_name"] = name
        if not keep:
            
            preset = cos_set(name) or {}
            hair = str(preset.get("hair") or gift.get("hair") or "")
            info["cosplay_hair"] = hair
            info["cosplay"] = str(preset.get("name") or "") if hair else ""
        self._set_outfit_items(info, tags, name, keep=keep, preset_items=gift.get("items"))
        self._note(info, f"她换上了{name}")
        logger.info("World picked last gift umo=%s item=%s", umo, name)
        return name

    @staticmethod
    def _wardrobe_match(info: dict, body: str):
        """在衣柜里按名字/细节/标签找最匹配的一件（不改状态）。"""
        items = info.get("wardrobe") or []
        best, best_len = None, 0
        for it in items:
            if not isinstance(it, dict):
                continue
            name = str(it.get("name") or "")
            detail = str(it.get("detail") or "")
            tags = str(it.get("tags") or "")
            hit = 0
            for token in (name, detail, tags):
                
                
                
                for seg in _SEG_SPLIT.split(token or ""):
                    seg = seg.strip()
                    if len(seg) < 2:
                        continue
                    if len(seg) > hit and seg in body:
                        hit = len(seg)
                    
                    for n in (4, 3, 2):
                        if n > len(seg):
                            continue
                        for i in range(0, len(seg) - n + 1):
                            part = seg[i:i + n]
                            if part in body and n > hit:
                                hit = n
            if hit > best_len:
                best, best_len = it, hit
        return best

    def _put_on_item(self, info: dict, item: dict) -> None:
        name = str(item.get("name") or "")
        tags = str(item.get("tags") or "")
        preset = cos_set(name) or {}
        
        
        keep = self._is_accessory(name) and bool(self._normalize_outfit_items(info))
        if not keep:
            hair = str(preset.get("hair") or item.get("hair") or "")
            info.update(outfit_name=name, cosplay_hair=hair,
                        cosplay=str(preset.get("name") or "") if hair else "")
        self._set_outfit_items(info, str(preset.get("tags") or tags), name,
                               keep=keep,
                               preset_items=item.get("items") or preset.get("items"))
        
        self._activity_yield(info)

    def _wardrobe_put_on(self, info: dict, body: str) -> str:
        """更多说明见学习包 README。"""
        best = World._wardrobe_match(info, body)
        if not best:
            return ""
        self._put_on_item(info, best)
        self._note(info, f"她换上了{best.get('name')}")
        return str(best.get("name") or "")

    def _self_pick(self, umo: str, info: dict, body: str) -> str:
        """更多说明见学习包 README。"""
        items = [it for it in (info.get("wardrobe") or []) if isinstance(it, dict)]
        if not items:
            return ""
        best = self._wardrobe_match(info, body)
        if best is None:
            full = [it for it in items if not self._is_accessory(str(it.get("name") or ""))]
            best = random.choice(full or items)
        name = str(best.get("name") or "")
        tags = str(best.get("tags") or "")
        if self._is_accessory(name) and self._wearing_view(info):
            self._set_outfit_items(info, tags, name, keep=True)
            self._activity_yield(info)
            self._note(info, f"她自己挑了{name}戴上")
            logger.info("World self-picked accessory umo=%s item=%s", umo, name)
            return name
        self._put_on_item(info, best)
        self._note(info, f"他自己说的，让她自己挑：她翻出{name}换上了")
        logger.info("World self-picked umo=%s item=%s", umo, name)
        return name

    def _self_pick_allowed(self, body: str) -> bool:
        """更多说明见学习包 README。"""
        text = (body or "").strip()
        if not text:
            return False
        if SELF_PICK_STRICT.search(text):
            return True
        if SELF_PICK_NONCLOTHES.search(text):
            logger.info("World self-pick skipped (non-clothes) text=%s", text[:24])
            return False
        if INTIMATE_CLOTHES.search(text):
            logger.info("World self-pick skipped (intimate) text=%s", text[:24])
            return False
        return True

    def _apply_condition(self, umo: str, info: dict, text: str) -> bool:
        """衣服被弄破 / 弄湿 / 揉皱：记下来，写提示词、出图标签也跟上。"""
        body = (text or "")[:400]
        if not body:
            return False
        if int(info.get("clothing_level") or 0) >= 3:
            return False
        cond = info.setdefault("outfit_condition", {})
        changed = False
        if TORN_RE.search(body) and not cond.get("torn"):
            cond["torn"] = True
            changed = True
            self._note(info, "衣服被弄破了（勾丝 / 开线）")
        if WET_RE.search(body) and not cond.get("wet"):
            cond["wet"] = True
            changed = True
        if WRINKLE_RE.search(body) and not cond.get("wrinkled"):
            cond["wrinkled"] = True
            changed = True
        if not changed:
            return False
        logger.info("World outfit condition umo=%s cond=%s", umo, cond)
        return True

    @staticmethod
    def _condition_line(info: dict) -> str:
        cond = info.get("outfit_condition") if isinstance(info.get("outfit_condition"), dict) else {}
        bits = []
        if cond.get("torn"):
            bits.append("身上这件被弄破了一点（勾丝 / 开线）")
        if cond.get("wet"):
            bits.append("布料有一块是湿的")
        if cond.get("wrinkled"):
            bits.append("衣服已经皱得不成样子")
        return "；".join(bits)

    
    
    
    HIS_UNDRESS = re.compile(
        r"(?:把|帮|替|给)(?:我|他)[^。！？\n]{0,4}"
        r"(?:裤子|长裤|衣服|衬衫|上衣|外套|西装|内裤|鞋|袜子|领带)"
        r"|(?:脱|解|摘)(?:掉)?(?:我的|他的|我|他)[^。！？\n]{0,3}"
        r"(?:裤子|长裤|衣服|衬衫|上衣|外套|西装|内裤)"
    )

    
    NEG_ACTION = re.compile(
        r"(?:别|不要|不用|不许|不准|别再|别着急|先别)[^，。！？\n]{0,6}"
        r"(?:脱|解|摘|撩|拉开|扯|换|穿)"
    )

    
    
    
    EVENT_NOISE = re.compile(
        r"误脱|修复|调试|debug|codex|备份|回滚|日志|test|测试|补丁|迁移|\d{1,2}:\d{2}|20\d{2}-\d{2}-\d{2}"
    )

    
    
    ITEM_OFF = (
        (r"(外套|西装|开衫|大衣|夹克)", "outer", "off"),
        (r"(衬衫|上衣|毛衣|T恤)", "top", "off"),
        (r"(胸罩|内衣|bra)", "bra", "off"),
        
        
        (r"(裙子|百褶裙|连衣裙|长裙|旗袍)", "dress", "off"),
        (r"(裤子|长裤|牛仔裤|短裤)", "dress", "off"),
        (r"(内裤)", "panties", "off"),
        (r"(丝袜|连裤袜|长袜|袜子)", "legwear", "off"),
        (r"(鞋|靴|高跟鞋|乐福鞋)", "footwear", "off"),
    )
    ITEM_SLIP = (
        (r"(裙子|裙|百褶裙|旗袍).{0,6}(撩|掀|推上|堆在腰|往上)", "dress", "slipped"),
        (r"(衬衫|上衣).{0,6}(解开|敞开|扣子开|拉到)", "top", "slipped"),
        (r"(外套|西装).{0,6}(敞开|解开|搭在肩|滑下)", "outer", "slipped"),
        (r"(丝袜|连裤袜).{0,6}(勾|破|扯)", "legwear", "slipped"),
    )

    def _apply_item_off(self, info: dict, body: str) -> bool:
        items = self._normalize_outfit_items(info) or self._legacy_outfit_items(info)
        if not items:
            return False
        changed = False
        seen: set[str] = set()
        for pattern, slot, state in self.ITEM_SLIP + self.ITEM_OFF:
            if not re.search(pattern, body):
                continue
            
            
            if slot in seen:
                continue
            if state == "off" and not re.search(r"(脱|摘|解|去掉|丢|扔|挂|搭)", body):
                continue
            seen.add(slot)
            for it in items:
                if it.get("slot") != slot or it.get("state") == "off":
                    continue
                if it.get("state") == state:
                    continue
                it["state"] = state
                it["ts"] = time.time()
                changed = True
        if changed:
            info["outfit_adjust"] = scene_v2.merge_adjust(info.get("outfit_adjust"), [], items)
            self._write_outfit_fields(info, items)
            logger.info("World item undress items=%s", [(i["slot"], i["state"]) for i in items])
        return changed

    def _apply_clothing_level(self, info: dict, level: int) -> bool:
        items = self._normalize_outfit_items(info) or self._legacy_outfit_items(info)
        before = [(item["cn"], item["state"]) for item in items]
        if level == self._garment_level(items):
            return False
        now = time.time()
        if level == 3:
            for item in items:
                item.update(state="off", ts=now)
        elif level == 2:
            
            
            
            for item in items:
                if item["slot"] in ("outer", "top", "bra"):
                    item.update(state="off", ts=now)
        elif level == 1:
            item = next((item for item in items if item["state"] == "on"
                         and item["slot"] in ("dress", "outer", "top", "bra")), None)
            if item is not None:
                item.update(state="slipped", ts=now)
        else:
            for item in items:
                if item["state"] == "slipped":
                    item.update(state="on", ts=now)
        if level >= 2 and not any(item["slot"] in ("top", "dress") for item in items):
            items.append(dict(slot="top", cn="上衣", tags="", state="off", ts=now))
        if before == [(item["cn"], item["state"]) for item in items]:
            return False
        info["outfit_adjust"] = scene_v2.merge_adjust(info.get("outfit_adjust"), [], items)
        self._write_outfit_fields(info, items)
        
        self._activity_yield(info)
        return True

    def _apply_clothes(self, umo: str, info: dict, text: str) -> bool:
        """更多说明见学习包 README。"""
        body = (text or "")[:600]
        if not body:
            return False
        
        
        
        
        if self.HIS_UNDRESS.search(body):
            rest = self.HIS_UNDRESS.sub("", body)
            if not re.search(r"(你的[^，。！？\n]{0,4}(衣|衫|裙|裤|鞋|袜|外套|西装|内裤|领带)|"
                             r"你身上|穿在你|你穿着)", rest):
                logger.info("World clothes skipped (his clothes) text=%s", body[:24])
                return False
            body = rest
        
        
        _parts = [p for p in re.split(r"[，,。；;！!？?\n]", body) if p.strip()]
        _kept = [p for p in _parts if not self.NEG_ACTION.search(p)]
        if not _kept:
            logger.info("World clothes skipped (all negated) text=%s", body[:24])
            return False
        body = "，".join(_kept).strip(" ，,。")
        if BATH_RE.search(body) and str(info.get("place") or "") != "浴室":
            self._apply_move(umo, info, "浴室")
        cond_changed = self._apply_condition(umo, info, body)
        if cond_changed:
            self._save(umo, info)

        if SELF_PICK_RE.search(body) and self._self_pick_allowed(body):
            picked = self._self_pick(umo, info, body)
            if picked:
                self._save(umo, info)
                return True

        
        
        taking_off = bool(re.search(r"(脱|摘|解|去掉|丢开|扔在|挂在椅|搭在椅)", body))
        dressing = bool(re.search(r"(穿上|换上|套上|披上|换好|穿好|戴上)", body))
        
        
        price_ask = bool(re.search(
            r"(多少钱|什么价|价格|几块|贵不贵|便宜|打折|尺码|有没有大码|包邮|下单|买了|付款)", body))
        wear_item = self._wardrobe_match(info, body)
        if (wear_item and not price_ask and (dressing or not taking_off)
                and re.search(r"(穿上|换上|套上|披上|穿|换|套|披)", body)
                and not re.search(r"(穿着|穿的是|穿着的是)", body)
                and not (taking_off and not dressing)):
            name = str(wear_item.get("name") or "")
            tags = str(wear_item.get("tags") or "")
            detail = str(wear_item.get("detail") or "")
            
            
            if (re.search(r"(配|另配|带|加上|附|搭)[^，。；]{0,8}(黑丝|白丝|丝袜|过膝袜|吊带袜)", detail)
                    and not re.search(r"(pantyhose|stocking|thighhigh)", tags)):
                tags = f"{tags}, {'white thighhighs' if re.search(r'(白丝|白色过膝|白色丝袜|白袜)', detail) else 'black pantyhose'}"
            
            
            leg_only = bool(re.search(r"(配套|也穿上|再加上|配上|另外穿上|丝袜也|黑丝也|再加)", body)) or bool(
                re.search(r"(丝袜|吊带袜|过膝袜|连裤袜)", body)
                and not re.search(r"(旗袍|裙|套装|大衣|外套|上衣|浴衣|制服)", body)
            )
            if (name and leg_only
                    and re.search(r"(pantyhose|stocking|thighhigh)", tags)
                    and any(it.get("slot") == "dress" and it.get("state") != "off"
                            for it in self._normalize_outfit_items(info))):
                leg_tags = ", ".join(x for x in (
                    "black pantyhose" if "黑丝" in body or "黑" in detail else "",
                    "white thighhighs" if "白丝" in body or "白" in detail else "",
                ) if x) or "black pantyhose"
                self._set_outfit_items(info, leg_tags, "黑丝" if "black" in leg_tags else "白丝", keep=True)
                self._activity_yield(info)
                self._note(info, "她把配套的丝袜也套上了")
                self._save(umo, info)
                logger.info("World wore accessory umo=%s item=%s tags=%s", umo, name, leg_tags)
                return True
            if name:
                preset = cos_set(name) or cos_set(detail) or cos_set(tags)
                if preset and not wear_item.get("items"):
                    tags = str(preset.get("tags") or tags)
                info["outfit_name"] = name
                
                hair = str((preset or {}).get("hair") or wear_item.get("hair") or "")
                info["cosplay_hair"] = hair
                info["cosplay"] = str((preset or {}).get("name") or "") if (preset or hair) else ""
                self._set_outfit_items(
                    info, tags, name,
                    preset_items=wear_item.get("items") or (preset or {}).get("items"),
                )
                self._activity_yield(info)
                self._note(info, f"她换上了{name}")
                self._save(umo, info)
                logger.info("World wore wardrobe item umo=%s item=%s", umo, name)
                return True

        if PUTON_RE.search(body):
            
            worn = self._wardrobe_put_on(info, body)
            if not worn:
                worn = self._wearing_from_last_gift(umo, info)
            if worn:
                self._save(umo, info)
                logger.info("World dressed umo=%s item=%s", umo, worn)
                return True
            for key, preset in GIFT_PRESETS.items():
                name = str(preset.get("name") or "")
                if key in body or (name and name.split(" ")[0] in body):
                    tags = str(preset.get("tags") or "")
                    accessory = key in ("白丝", "项链", "鲜花", "蛋糕")
                    keep = accessory and bool(self._wearing_view(info))
                    if not keep:
                        info["outfit_name"] = key
                    self._set_outfit_items(info, tags, name, keep=keep)
                    self._activity_yield(info)
                    self._note(info, f"她换上了{name}")
                    self._save(umo, info)
                    logger.info("World dressed umo=%s item=%s", umo, key)
                    return True

        if self._apply_item_off(info, body):
            self._save(umo, info)
            return True

        level = 0
        if BOTTOM_OFF_RE.search(body) and int(info.get("clothing_level") or 0) >= 2:
            level = 3
        elif LEAVE_LEVEL3.search(body):
            level = 3
        elif LEVEL2_RE.search(body):
            level = 2
        elif LEVEL1_RE.search(body):
            level = 1
        elif LEVEL3_RE.search(body) and not ACCESSORY_OFF.search(body) and not self.HIS_UNDRESS.search(body):
            level = 3
        if not level or not self._apply_clothing_level(info, level):
            return False
        self._save(umo, info)
        logger.info("World clothing level=%d umo=%s", level, umo)
        return True

    
    
    
    
    DAILY_APPEARANCE = re.compile(
        r"穿|脱|换|衣服|裙子|衬衫|丝|鞋|外套|裤|好看|这身|这套|头发|假发|发绳|耳环|胸口|领口"
    )
    DAILY_WARDROBE = re.compile(r"衣柜|有哪些衣服|还有哪些衣服|都有什么衣服|都有些什么衣服|还有什么衣服|库存")
    DAILY_HAIR = re.compile(r"假发|头发|发型|发色")
    DAILY_SPATIAL = re.compile(r"过来|过来吧|在哪|去哪|上哪|回|进来|进屋|上床|上来|一起|抱|等你|来吧|门|屋|房间|楼上|阳台|客厅|卧室|厨房|浴室|玄关|沙发|床")
    DAILY_OBJECT = re.compile(r"递|拿|给我|碗|水|杯子|东西|桌面|桌上|手边|手机|灯|饭|菜")
    DAILY_WEATHER = re.compile(r"天气|冷|热|下雨|下雪|外面|出门|风|温度|太阳|阴天")
    DAILY_EVENT = re.compile(r"刚才|刚刚|发生|干了什么|在干嘛|干嘛呢|做什么|做什么呢|忙什么|忙啥")

    def daily_needs(self, text: str) -> dict:
        """更多说明见学习包 README。"""
        body = text or ""
        return {
            "appearance": bool(self.DAILY_APPEARANCE.search(body)),
            "wardrobe": bool(self.DAILY_WARDROBE.search(body)),
            "hair": bool(self.DAILY_HAIR.search(body)),
            "spatial": bool(self.DAILY_SPATIAL.search(body)),
            "object": bool(self.DAILY_OBJECT.search(body)),
            "weather": bool(self.DAILY_WEATHER.search(body)),
            "event": bool(self.DAILY_EVENT.search(body)),
            "_text": body,
        }

    def _num(self, value, default=0.0) -> float:
        try:
            return float(value)
        except (TypeError, ValueError, OverflowError):
            return default

    def _event_texts(self, raw, limit: int = 3) -> list:
        """只取看得懂的事件文本。

        旧存档的 events 可能是 dict/整数/字符串混在 list 里：直接 str(dict)
        会把 "{'at': …}" 念出来，整数会被逐字拆，EVENT_NOISE 也筛不到。
        """
        out: list = []
        if not isinstance(raw, list):
            return out
        for item in raw:
            if isinstance(item, dict):
                text = str(item.get("text") or item.get("event") or item.get("what") or "").strip()
            elif isinstance(item, (str, int, float)):
                text = str(item).strip()
            else:
                continue
            if not text or self.EVENT_NOISE.search(text):
                continue
            out.append(text)
        try:
            limit = max(0, int(limit))
        except (TypeError, ValueError, OverflowError):
            limit = 3
        return out[-limit:] if limit else []

    
    
    STALE_RETURN = re.compile(r"(他回来了|他到家了|他进门了|他回家了)")

    def _aged_events(self, info: dict, texts: list) -> list:
        """更多说明见学习包 README。"""
        now = time.time()
        stamps = {str(e.get("text") or ""): self._num(e.get("at"), 0)
                  for e in _rows(info.get("events")) if isinstance(e, dict)}
        presence = info.get("presence")
        since = self._num(presence.get("since"), 0) if isinstance(presence,dict) and presence.get("at_home") is not False else 0
        result = []
        for text in texts:
            at = stamps.get(text, 0)
            if self.STALE_RETURN.search(text) and (at or since) and now - (at or since) >= 3600:
                continue
            if 0 < at <= now:
                age = now - at
                label = "刚刚" if age < 600 else "半小时前" if age < 3600 else "早些时候" if age < 28800 else "昨天" if datetime.fromtimestamp(at).date() == (datetime.fromtimestamp(now)-timedelta(days=1)).date() else "此前"
                text = f"{label}：{text}"
            result.append(text)
        return result

    def _awake_hint(self, stamp: float) -> str:
        legacy=not self.config.get("life_v2",True)
        local=datetime.now() if legacy else datetime.fromtimestamp(stamp)
        elapsed=awake_hours(local)
        return (f"你今天已经醒着 {elapsed:.0f} 小时了。"
                if elapsed>=8 and (legacy or not life_v2.sleeping(local)) else "")

    def _daily_prompt(self, info: dict, needs: dict) -> str:
        """日常视图：地点、同不同屋、穿着、时间和一条动静，按需加线索。
        这里每条读取都要能扛住旧状态里的坏值（presence 不是 dict、since 是文字、
        wardrobe 里混进 None），否则她一句话就 InjectError。"""
        needs = needs or {}
        place = str(info.get("place") or "").strip()
        her_place = str(info.get("her_place") or place or "").strip()
        unknown_room = not her_place
        if unknown_room:
            her_place = "屋里"
        apart = bool(place) and place != her_place
        presence = info.get("presence")
        if not isinstance(presence, dict):
            presence = {}
        note = ""
        if apart:
            note = str((ROOMS.get(her_place) or {}).get("note") or "")
        else:
            note = str(info.get("place_note") or "")
        lines = [f"你在{her_place}" + (f"（{note}）" if note else "") + "。"]
        if unknown_room:
            lines.append("具体在哪间屋一时说不上来。")
        at_home = presence.get("at_home")
        if at_home is False:
            since = self._num(presence.get("since"), time.time())
            secs = max(0.0, time.time() - since)
            span = f"{secs / 60:.0f} 分钟" if secs < 3600 else f"{secs / 3600:.1f} 小时"
            lines.append(f"他不在家（出门 {span} 了，人不在你身边）。")
        elif place and apart:
            lines.append(f"他在{place}，你们不在同一间屋。")
        elif place:
            lines.append("他在家，就在你身边。")
        else:
            
            lines.append("他在家，在哪间屋一时说不准。")
        clock_stamp=time.time()
        wake_hint=self._awake_hint(clock_stamp)
        if wake_hint:
            lines.append(wake_hint)
        items = self._normalize_outfit_items(info)
        level = 0
        try:
            level = int(info.get("clothing_level") or 0)
        except (TypeError, ValueError, OverflowError):
            level = 0
        if items:
            try:
                level = int(self._garment_level(items))
            except Exception:  # noqa: BLE001
                
                level = -1
        wearing = str(self._wearing_view(info) or "").strip(" ，,")
        if level == -1:
            lines.append("你身上穿的是" + (wearing or "衣服") + "。")
        elif level >= 3:
            lines.append("你身上什么都没穿。")
        elif wearing:
            lines.append(f"你身上穿的是{wearing}。")
        elif items:
            
            lines.append("你身上穿着东西，具体是哪几件一时想不起来。")
        _hair = str(info.get("cosplay_hair") or "").strip(" ,")
        if _hair and (needs.get("appearance") or needs.get("hair")):
            if needs.get("hair"):
                lines.append(f"你现在戴的是这套 COS 的假发（{_hair}），不是本来的蓝发。")
            else:
                lines.append("你头上戴着这套 COS 的假发，不是本来的蓝发。")
        if needs.get("wardrobe"):
            wardrobe = []
            raw = info.get("wardrobe")
            if isinstance(raw, list):
                for entry in raw:
                    name = entry.get("name") if isinstance(entry, dict) else entry
                    if isinstance(name, str) and name.strip():
                        wardrobe.append(name.split("\n")[0].strip())
            if wardrobe:
                lines.append("你的衣柜里有：" + "、".join(wardrobe[-8:]) + "。")
        if needs.get("object"):
            
            
            if apart and her_place in ROOMS:
                desk_raw = (ROOMS.get(her_place) or {}).get("desk")
            else:
                desk_raw = info.get("desk")
            desk = []
            if isinstance(desk_raw, list):
                for entry in desk_raw:
                    if isinstance(entry, (str, int, float)):
                        name = str(entry).strip()
                        if name and len(name) <= 20:
                            desk.append(name)
            if desk:
                lines.append("你手边有：" + "、".join(desk[:3]) + "。")
        if needs.get("weather"):
            weather = info.get("weather")
            if isinstance(weather, dict):
                wtext = str(weather.get("text") or "").strip()
                label = str(weather.get("label") or "").strip()
                if wtext:
                    lines.append(f"窗外（{label}）：{wtext}。" if label else f"窗外：{wtext}。")
        
        
        _doing, _done = self._activity_view(info, clock_stamp)
        
        
        _act_line = (_doing or _done) if needs.get("event") or self.config.get("life_v2",True) else ""
        if _act_line:
            lines.append(_act_line)
        
        _here = her_place
        _life_all = info.get("life") if isinstance(info.get("life"), list) else []
        try:
            _hidden = life_done_indexes(_life_all, _here, time.time(), 2 * 3600)
        except Exception:  # noqa: BLE001
            _hidden = set()
        _now = time.time()
        for _idx in range(len(_life_all) - 1, -1, -1):
            _row = _life_all[_idx]
            if not isinstance(_row, dict) or _idx in _hidden:
                continue
            _text = str(_row.get("text") or "").strip()
            _row_place = str(_row.get("place") or "")
            _at = self._num(_row.get("at"), 0.0)
            if not _text or (_row_place and _row_place != _here):
                continue
            if 0 <= _now - _at <= 2 * 3600:
                lines.append(f"你刚才听见／看见：{_text}。")
                break
        if needs.get("event") and not _act_line:
            raw_events = info.get("events")
            _raw = []
            if isinstance(raw_events, list):
                for entry in raw_events:
                    text = entry.get("text") if isinstance(entry, dict) else entry
                    if isinstance(text, str) and text.strip() and not self.EVENT_NOISE.search(text):
                        _raw.append(text.strip())
            _raw = self._aged_events(info, _raw)
            if _raw:
                lines.append(f"这两天的事：{_raw[-1]}。")
        if apart or at_home is False:
            lines.append(WORLD_HINT_APART.format(rooms="、".join(ROOMS.keys())))
        elif needs.get("spatial"):
            lines.append(WORLD_HINT.format(rooms="、".join(ROOMS.keys())))
        return "\n".join(lines)

    def needs_full_world(self, text: str) -> bool:
        """这一句是不是非要用完整世界视图：出图、换装、脱、身体、命令。"""
        body = (text or "").strip()
        if body.startswith("/") or len(body) > 40:
            return True
        if re.search(r"画|拍|照片|自拍|图|看看|直播|视频", body):
            return True
        if re.search(r"脱|换|穿|裸|衣柜|三围|胸围|腰围|臀围|腿围|罩杯|尺寸|身高|体重|几斤|多高", body):
            return True
        return False

    def prompt_for(self, info: dict, daily: bool = False, needs: dict | None = None) -> str:
        if daily:
            return self._daily_prompt(info, needs or {})
        place = _label(info.get("place")) or "卧室"
        her_place = _label(info.get("her_place")) or place
        apart = her_place != place
        
        presence = info.get("presence")
        if not isinstance(presence, dict):
            presence = {}
        if presence.get("at_home") is False:
            secs = max(0.0, time.time() - self._num(presence.get("since"), time.time()))
            span = f"{secs / 60:.0f} 分钟" if secs < 3600 else f"{secs / 3600:.1f} 小时"
            home_line = (
                f"他不在家（出门 {span} 了，人不在你身边）。"
                "所以这一轮不要写他在抱你、摸你，也别写他就在房间里；"
                "隔空说话、想念、等他回来才对。"
            )
        elif apart:
            home_line = f"他在{place}，你们现在不在同一间屋里。"
        else:
            home_line = "他在家，就在你身边。"
        room = ROOMS.get(her_place, {}) if apart else info
        note = room.get("note" if apart else "place_note") or ""
        wearing = self._wearing_view(info)
        
        
        def _item(x) -> str:
            raw = x.get("name") if isinstance(x, dict) else x
            name = raw.partition("\n")[0].strip() if isinstance(raw, str) else ""
            if len(name) > 9 or re.search(r"[，。！？～~]", name):
                return ""
            return name
        desk = [t for t in (_item(x) for x in _rows(room.get("desk"))) if t][:4]
        
        
        
        wardrobe = [t for t in (_item(x) for x in _rows(info.get("wardrobe"))) if t]
        lines = [
            f"你在{her_place}" + (f"（{note}）" if note else "") + "。",
            home_line.rstrip("。") + "。",
        ]
        
        try:
            _hn = holiday_name(datetime.now())
            if _hn:
                lines.append(f"今天是{_hn}。")
        except Exception:  # noqa: BLE001
            pass
        clock_stamp=time.time()
        wake_hint=self._awake_hint(clock_stamp)
        if wake_hint:
            lines.append(wake_hint)
        items = self._normalize_outfit_items(info)
        level = self._garment_level(items) if items else int(_number(info.get("clothing_level"), 0))
        if items:
            lines.append(f"你身上穿的是{wearing}。" if wearing else "你身上什么都没穿。")
        elif level == 3:
            lines.append("你身上什么都没穿，只有皮肤和水汽／布料以外的空气。")
        elif level == 2:
            lines.append(level_text(info, 2) + "。")
        elif level == 1:
            lines.append(f"你的衣服松了：{wearing}。")
        elif wearing:
            lines.append(f"你身上穿的是{wearing}。")
        _hair = str(info.get("cosplay_hair") or "").strip(" ,")
        if _hair:
            lines.append(
                f"你头上戴着这套 COS 的假发（{_hair}），不是本来的蓝发；"
                "只有脱掉这套、换回日常衣服，才会变回自己的头发。"
            )
        lines.append(self._body_line(info))
        if wardrobe:
            _shown = wardrobe[-16:]
            _rest = f"，还有 {len(wardrobe) - len(_shown)} 件" if len(wardrobe) > len(_shown) else ""
            lines.append("你的衣柜里有：" + "、".join(_shown) + _rest + "。")
        if desk:
            lines.append("手边／屋里：" + "、".join(desk) + "。")
        lines.extend(self._shop_prompt_lines(info))
        weather = (info.get("weather") or {}).get("text") if isinstance(info.get("weather"), dict) else ""
        if weather:
            label = str((info.get("weather") or {}).get("label") or "")
            lines.append(f"窗外（{label}）：{weather}。" if label else f"窗外：{weather}。")
        
        _doing, _done = self._activity_view(info, clock_stamp)
        _act_line = _doing or _done
        if _act_line:
            lines.append(_act_line)
        
        
        _life_rows = []
        _here = her_place
        _life_all = info.get("life") if isinstance(info.get("life"), list) else []
        _hidden = life_done_indexes(_life_all, _here, time.time(), 2 * 3600)
        for _idx in range(len(_life_all) - 1, -1, -1):
            _row = _life_all[_idx]
            if not isinstance(_row, dict):
                continue
            _text = str(_row.get("text") or "").strip()
            try:
                _at = float(_row.get("at") or 0)
            except (TypeError, ValueError, OverflowError):
                continue
            _row_place = str(_row.get("place") or "")
            if _row_place and _here and _row_place != _here:
                continue  
            
            if _text and _idx in _hidden:
                continue  
            if _text and 0 <= time.time() - _at <= 2 * 3600 and _text not in _life_rows:
                _life_rows.append(_text)
            if len(_life_rows) >= 3:
                break
        if _life_rows:
            lines.append(
                "你刚才听见／看见的（这些真的发生过，但可能已经过去了；别逐条复述，"
                "也别编新的，更别说成此刻正在发生的事）："
                + "；".join(reversed(_life_rows)) + "。"
            )
        gift = info.get("last_gift")
        if isinstance(gift, dict) and isinstance(gift.get("name"), str) and gift["name"]:
            gname = gift["name"].strip()
            detail = gift.get("detail")
            gdetail = detail.partition("\n")[0].strip() if isinstance(detail, str) else ""
            
            if (len(gdetail) > 14 or re.search(r"[，。！？～~]", gdetail)
                    or re.search(r"^[是他我你她就还都]|[了的吧呢嘛]", gdetail)):
                gdetail = ""
            
            
            if len(gname) > 9 or re.search(r"[，。！？～~]", gname):
                
                
                _ok_detail_name = bool(gdetail) and len(gdetail) <= 8 and not re.search(r"[的是了他我你她就还都很]", gdetail)
                if _ok_detail_name:
                    gname, gdetail = gdetail, ""
                else:
                    gname = "他带回来的小东西"
            lines.append(
                f"他最近给你的东西：{gname}" + (f"（{gdetail}）" if gdetail else "") + "。"
            )
        condition = self._condition_line(info)
        if condition and level < 3:
            lines.append(f"你衣服的状态：{condition}。")
        
        
        _raw_events = self._event_texts(info.get("events"), 500)
        
        
        _seen_ev, _picked_ev = set(), []
        for _t in reversed(_raw_events):
            _k = re.sub(r"\s+", "", _t)
            if not _k or _k in _seen_ev:
                continue
            _seen_ev.add(_k)
            _picked_ev.append(_t)
            if len(_picked_ev) >= (6 if any(isinstance(e,dict) and e.get("at") for e in _rows(info.get("events"))) else 3):
                break
        events = self._aged_events(info, list(reversed(_picked_ev)))
        if events:
            lines.append("这两天的事：" + "；".join(events) + "。")
        if apart or presence.get("at_home") is False:
            lines.append(WORLD_HINT_APART.format(rooms="、".join(ROOMS.keys())))
        else:
            lines.append(WORLD_HINT.format(rooms="、".join(ROOMS.keys())))
        if self.config.get("life_v2",True):
            calendar=self.config.get("calendar_notes") or {}
            if isinstance(calendar,dict):
                note=calendar.get(datetime.now().strftime("%m-%d"))
                if isinstance(note,str) and note.strip():lines.append("今天是"+note[:18]+"，可以写一张小卡片。")
            detail=life_v2.prompt(info)
            if detail: lines.append(detail)
        return "\n".join(lines)

    
    @staticmethod
    def _shop_find(name: str):
        """按名字找商品：先精确，再包含，最后按字面重合度挑一个。"""
        raw = (name or "").strip()
        if not raw:
            return None, ""
        if raw in SHOP:
            return raw, SHOP[raw]
        best, score = "", 0.0
        for key, spec in SHOP.items():
            if key and (key in raw or raw in key):
                return key, spec
            hit = len(set(key) & set(raw))
            if hit > score:
                best, score = key, hit
        
        
        if len(raw) <= 6 and best and score >= max(2, len(best) // 2):
            return best, SHOP[best]
        return None, ""

    def _shop_tick(self, umo: str, info: dict) -> None:
        missing = info.get("wallet") is None or not isinstance(info.get("bag"), list)
        self._ensure_shop(info)
        if missing:
            self._save(umo, info)
        """到货：订单转进包里（衣服）或桌上（吃的）。"""
        orders = _rows(info.get("orders"))
        if not orders:
            return
        now = time.time()
        keep, arrived = [], []
        for order in orders:
            if not isinstance(order, dict) or not isinstance(order.get("name"), str) or not order["name"].strip():
                keep.append(order)
                continue
            eta = _number(order.get("eta"))
            if eta is not None and 0 < eta <= now:
                arrived.append(order)
            else:
                keep.append(order)
        if not arrived:
            return
        if any(info.get(key) is not None and not isinstance(info[key], list)
               for key in ("wardrobe", "desk")):
            return
        info["orders"] = keep
        bag = list(_rows(info.get("bag")))
        desk = list(_rows(info.get("desk")))
        wardrobe = list(_rows(info.get("wardrobe")))
        for order in arrived:
            name = str(order.get("name") or "")
            spec = dict(SHOP.get(name) or {})
            spec.update({k: order[k] for k in ("detail", "tags") if order.get(k)})
            spec["name"] = name
            kind = str(order.get("kind") or spec.get("kind") or "thing")
            if kind == "food":
                desk.append(name)
                self._note(info, f"{name}送到了，还在桌上")
            elif kind == "clothes":
                
                wardrobe.append({
                    "name": name,
                    "detail": str(spec.get("detail") or ""),
                    "tags": str(spec.get("tags") or ""),
                    "at": time.time(),
                    "from": "她自己买的" if not order.get("from_him") else "他买的",
                    "intimate": bool(spec.get("secret")),
                })
                if order.get("secret"):
                    self._note(info, 
                        f"{name}的快递到了，她关着门拆的，把包装塞进垃圾袋最底下，衣服压进衣柜里层"
                    )
                else:
                    self._note(info, 
                        f"{name}的快递到了，她自己拆的，挂进了衣柜"
                    )
            else:
                bag.append(spec)
                self._note(info, f"{name}的快递到了，她自己拆的")
            logger.info("World shop arrived umo=%s item=%s kind=%s", umo, name, kind)
        info["desk"] = desk[-8:]
        info["bag"] = bag[-10:]
        info["wardrobe"] = wardrobe[-60:]
        self._save(umo, info)

    def _shop_spec(self, name: str) -> tuple[str, dict]:
        """商品规格：商品表里有就用预设；没有的（他随口描述的那件）现场拆一件。"""
        key, spec = self._shop_find(name)
        if spec:
            return key, dict(spec)
        raw = str(name or "").strip(" ，,。、~～")
        if len(raw) < 2:
            return "", {}
        item = gift_spec(raw)
        if not str(item.get("name") or "").strip():
            return "", {}
        return str(item["name"]), {
            "price": float(self.config.get("shop_unknown_price", 199) or 199),
            "kind": "clothes",
            "detail": str(item.get("detail") or raw),
            "tags": str(item.get("tags") or ""),
            "secret": False,
            "custom": True,
        }

    def _shop_buy(self, umo: str, info: dict, name: str, *, secret: bool | None = None) -> dict:
        """买一件：扣钱、下单、到点进包。钱不够就不买。"""
        self._ensure_shop(info)
        key, spec = self._shop_spec(name)
        if not spec:
            return {"ok": False, "msg": f"没有「{name}」这一样，要不要换一个？"}
        price = float(spec.get("price") or 0)
        wallet = _number(info.get("wallet"))
        if wallet is None:
            return {"ok": False, "msg": "钱包余额无效，无法下单。"}
        if price > wallet:
            return {"ok": False, "msg": f"这件要 {price:.0f}，钱不够了（还剩 {wallet:.0f}）。"}
        
        kind_now = str(spec.get("kind") or "thing")
        if kind_now == "food":
            delay = float(self.config.get("shop_delivery_minutes", 20) or 0) * 60
        else:
            delay = float(self.config.get("shop_delivery_clothes_minutes", 180) or 0) * 60
        info["wallet"] = wallet - price
        is_secret = bool(spec.get("secret")) if secret is None else bool(secret)
        order = {
            "name": key, "kind": kind_now,
            "detail": str(spec.get("detail") or ""), "tags": str(spec.get("tags") or ""),
            "price": price, "at": time.time(), "eta": time.time() + delay,
            "secret": is_secret, "from_him": bool(spec.get("from_him")),
        }
        info.setdefault("orders", []).append(order)
        info["orders"] = info["orders"][-8:]
        verb = "偷偷买了" if is_secret else "买了"
        self._note(info, f"她自己{verb}{key}")
        self._save(umo, info)
        logger.info("World shop buy umo=%s item=%s price=%.0f secret=%s", umo, key, price, is_secret)
        eta = "很快就到" if delay <= 600 else f"大概 {delay / 60:.0f} 分钟到"
        return {"ok": True, "name": key, "price": price, "secret": is_secret, "eta": eta,
                "msg": f"{verb}{key}（{price:.0f}，钱包还剩 {info['wallet']:.0f}，{eta}）"}

    def _cart_items(self, info: dict) -> list[dict]:
        """更多说明见学习包 README。"""
        ttl = float(self.config.get("cart_ttl_minutes", 45) or 45) * 60
        now = time.time()
        cart = [c for c in _rows(info.get("cart")) if isinstance(c, dict)]
        info["cart"] = [c for c in cart if now - _number(c.get("at"), 0) <= ttl]
        return info["cart"]

    def _shop_owned(self, info: dict) -> set[str]:
        names = [str(x.get("name") or "") for x in _rows(info.get("wardrobe")) if isinstance(x, dict)]
        names += [str(x.get("name") or "") for x in _rows(info.get("bag")) if isinstance(x, dict)]
        names += [str(o.get("name") or "") for o in _rows(info.get("orders")) if isinstance(o, dict)]
        return {n for n in names if n}

    def _shop_browse(self, umo: str, info: dict, keyword: str = "", limit: int = 4) -> list[dict]:
        """刷淘宝：从衣服里挑几件她没买过的，记进购物车等他发话。"""
        self._ensure_shop(info)
        owned = self._shop_owned(info)
        kw = str(keyword or "")
        generic = not kw or bool(SHOP_BROWSE_RE.fullmatch(kw.strip()))
        tokens = [t for t in re.findall(r"[\u4e00-\u9fa5]{2,}", kw) if t not in
                  ("淘宝", "衣服", "看看", "一下", "会儿", "什么", "买衣服", "挑衣服", "看衣服")]
        
        want_cos = bool(re.search(r"(cos|COS|角色|动漫|cosplay|二刺|二次元)", kw))
        pool: list[dict] = []
        for key, spec in SHOP.items():
            if str(spec.get("kind")) != "clothes":
                continue
            hay = f"{key}{spec.get('detail')}{spec.get('tags')}"
            is_cos = "cosplay" in str(spec.get("tags") or "").lower()
            if want_cos and not is_cos:
                continue
            if not generic and tokens and not any(t in hay for t in tokens):
                continue
            if key in owned:
                continue
            pool.append({"name": key, "price": float(spec.get("price") or 0),
                         "at": time.time(), "_cos": is_cos})
        
        
        random.shuffle(pool)
        cos_first = [p for p in pool if p["_cos"]][:1]
        picks = cos_first + [p for p in pool if p not in cos_first]
        picks = picks[:limit]
        for p in picks:
            p.pop("_cos", None)
        if not picks and not generic:
            picks = [{"name": k, "price": float(v.get("price") or 0), "at": time.time()}
                     for k, v in list(SHOP.items()) if str(v.get("kind")) == "clothes"][:2]
        info["cart"] = picks
        if picks:
            self._note(info, 
                "她在淘宝上挑了几件给他看：" + "、".join(p["name"] for p in picks)
            )
            self._save(umo, info)
            logger.info("World shop browse umo=%s picks=%s", umo[-8:], [p["name"] for p in picks])
        return picks

    def _pay_cart(self, umo: str, info: dict, heard: str) -> list[str]:
        """他点头了：把购物车里的下单。钱不够就只买得起的那几件。"""
        cart = self._cart_items(info)
        if not cart:
            return []
        names: list[str]
        if SHOP_ALL_RE.search(heard):
            names = [str(c.get("name")) for c in cart]
        else:
            hit = [str(c.get("name")) for c in cart if str(c.get("name")) in heard]
            if not hit:
                key, spec = self._shop_find(heard)
                if spec and any(str(c.get("name")) == key for c in cart):
                    hit = [key]
            if not hit and len(cart) == 1:
                hit = [str(cart[0].get("name"))]
            
            names = hit[:1] or [str(cart[0].get("name"))]
        msgs: list[str] = []
        bought: list[str] = []
        for name in names:
            out = self._shop_buy(umo, info, name)
            if out.get("ok"):
                msgs.append(str(out.get("msg")))
                bought.append(str(out.get("name")))
                info["cart"] = [c for c in (info.get("cart") or [])
                                if str(c.get("name")) != str(out.get("name"))]
        if bought:
            self._note(info, "他付款了：" + "、".join(bought))
            self._save(umo, info)
            logger.info("World shop paid umo=%s items=%s wallet=%.0f",
                        umo[-8:], bought, float(info.get("wallet") or 0))
        return msgs

    @staticmethod
    def _named_shop_item(heard: str) -> str:
        """他话里点名的商品（取最长的那个名字）。"""
        text = str(heard or "")
        best = ""
        for key in SHOP:
            if key and key in text and len(key) > len(best):
                best = key
        return best

    def _shop_chat(self, umo: str, info: dict, text: str) -> bool:
        """更多说明见学习包 README。"""
        heard = str(text or "").strip()
        if not heard:
            return False
        asked = bool(SHOP_ASK_RE.search(heard))
        if SHOP_PAY_RE.search(heard) and not asked:
            
            named = self._named_shop_item(heard)
            if named:
                out = self._shop_buy(umo, info, named)
                if out.get("ok"):
                    info["cart"] = [c for c in (info.get("cart") or [])
                                    if str(c.get("name")) != str(out.get("name"))]
                    self._note(info, f"他付款了：{out.get('name')}")
                    self._save(umo, info)
                    logger.info("World shop paid direct umo=%s item=%s", umo[-8:], named)
                    return True
            cart = self._cart_items(info)
            if cart:
                return bool(self._pay_cart(umo, info, heard))
        if SHOP_BROWSE_RE.search(heard) and not asked:
            return bool(self._shop_browse(umo, info, heard))
        if SHOP_PAY_RE.search(heard) and not asked:
            
            key, spec = self._shop_find(heard)
            if spec and key and key in heard:
                out = self._shop_buy(umo, info, key)
                if out.get("ok"):
                    self._note(info, f"他付款了：{out.get('name')}")
                    self._save(umo, info)
                    logger.info("World shop paid direct umo=%s item=%s", umo[-8:], key)
                    return True
        return False

    def _shop_prompt_lines(self, info: dict) -> list[str]:
        """写进生活提示词：她在挑什么、在等哪个快递、门口有没有包裹。"""
        lines: list[str] = []
        cart = self._cart_items(info)
        if cart:
            lines.append("你在淘宝上挑着、还没付款的：" +
                         "、".join(f"{c.get('name')}（{_number(c.get('price'), 0):.0f}）" for c in cart) +
                         "。等他点头。")
        orders = [o for o in _rows(info.get("orders")) if isinstance(o, dict)]
        if orders:
            bits = []
            for o in orders[:3]:
                bits.append(f"{_item_name(o) or '未命名'}（{_delivery_text(o, time.time())}）")
            lines.append("在路上的快递：" + "、".join(bits) + "。")
        bag = [str(x.get("name")) for x in _rows(info.get("bag")) if isinstance(x, dict)]
        if bag:
            lines.append("门口／桌上还有你的包裹：" + "、".join(bag) + "。")
        return lines

    def _wish_set(self, umo: str, info: dict, name: str, price: float, reason: str) -> None:
        """记下她想要、但手头不够的那一件。句子由 purge 那边开口说。"""
        info["wish"] = {
            "item": name, "price": float(price), "reason": reason,
            "at": time.time(), "asked_at": 0,
        }
        logger.info("World wish set umo=%s item=%s price=%.0f reason=%s", umo, name, price, reason)

    def _wish_maybe(self, umo: str, info: dict) -> None:
        """手里钱不够的时候，她自己会惦记上一件——一天最多新起一个念头。"""
        wish = info.get("wish") if isinstance(info.get("wish"), dict) else None
        now = time.time()
        if wish:
            if float(wish.get("price") or 0) <= float(info.get("wallet") or 0):
                return                      
            if now - float(wish.get("at") or 0) < 36 * 3600:
                return                      
        last = float((info.get("wish_last") or 0))
        if now - last < 20 * 3600:
            return
        wallet = float(info.get("wallet") or 0)
        owned = [str(x.get("name") or "") for x in (info.get("wardrobe") or []) + (info.get("bag") or [])]
        picks = [
            (k, v) for k, v in SHOP.items()
            if float(v.get("price") or 0) > wallet and not any(k in n or n in k for n in owned if n)
        ]
        if not picks:
            return
        
        picks.sort(key=lambda kv: (0 if kv[1].get("kind") == "clothes" else 1, float(kv[1].get("price") or 0)))
        name, spec = picks[0]
        info["wish_last"] = now
        self._wish_set(umo, info, name, float(spec.get("price") or 0), "want")
        self._save(umo, info)

    def _wish_tick(self, umo: str, info: dict) -> str:
        """他转了钱、够买了——她自己把那件买下来。"""
        wish = info.get("wish") if isinstance(info.get("wish"), dict) else None
        if not wish:
            return ""
        price = _number(wish.get("price"))
        if price is None or _number(info.get("wallet"), -1) < price:
            return ""
        name = str(wish.get("item") or "")
        out = self._shop_buy(umo, info, name)
        if not out.get("ok"):
            return ""
        info.pop("wish", None)
        self._note(info, f"他终于给了钱，你买下了{wish.get('item')}")
        self._save(umo, info)
        logger.info("World wish bought umo=%s item=%s wallet=%.0f", umo, out.get("name"), float(info.get("wallet") or 0))
        return str(out.get("name"))

    def _wish_lines(self, info: dict) -> list[str]:
        wish = info.get("wish") if isinstance(info.get("wish"), dict) else None
        if not wish:
            return []
        price, wallet = _number(wish.get("price")), _number(info.get("wallet"))
        gap = f"还差 {max(0, price - wallet):.0f}" if price is not None and wallet is not None else "差额未知"
        return [f"想要的：{_label(wish.get('item')) or '未命名'}（{gap}）"]

    def _shop_lines(self, umo: str, info: dict) -> list[str]:
        lines = []
        bag = [x for x in _rows(info.get("bag")) if isinstance(x, dict)]
        if bag:
            secret = [str(x.get("name")) for x in bag if x.get("secret")]
            plain = [str(x.get("name")) for x in bag if not x.get("secret")]
            if secret:
                lines.append(
                    "你藏着 " + "、".join(secret[:3]) + "——他还没见过，你也没打算现在说。"
                    "想到他看见的样子，你自己先有点发热；必要时提前洗个澡、把包装收进抽屉。"
                )
            if plain:
                lines.append("你收着还没穿的新东西：" + "、".join(plain[:3]) + "，想穿的时候再拿出来。")
        orders = [o for o in _rows(info.get("orders")) if isinstance(o, dict)]
        if orders:
            soon = min(orders, key=lambda o: _number(o.get("eta"), float("inf")))
            lines.append(
                f"你买的{_item_name(soon) or '包裹'}还在路上（{_delivery_text(soon, time.time())}），"
                "你时不时会看一眼门口。"
            )
        return lines

    PLEDGE_DRESS = re.compile(r"(情趣|旗袍|丝袜|黑丝|白丝|吊带|睡裙|蕾丝|短裙|衬衫|制服|内衣|开衫)")

    def _plan_read(self, umo: str) -> dict:
        """Plan checks never create, tick, normalize or recover another world."""
        if not self._allowed(umo):
            return {}
        if self._sandbox_umo(umo):
            return (getattr(self,"_sandbox",{}) or {}).get(umo,{})
        return self._read(recover=False).get(umo,{})

    def plan_return_presence(self, umo: str) -> dict:
        p = self._plan_read(umo).get("presence")
        return {"at_home": p["at_home"], "since": p.get("since")} if (
            isinstance(p, dict) and type(p.get("at_home")) is bool
        ) else {}

    def plan_readiness(self, umo: str, room: str, outfit: str, *, for_photo: bool = False) -> str:
        if not self._allowed(umo):
            return "当前会话未启用世界状态"
        if room is not None and (not isinstance(room, str) or (room and room not in ROOMS)):
            return "约定地点不可用"
        if outfit is not None and not isinstance(outfit, str):
            return "约定衣物不可用"
        info = self._plan_read(umo)
        if not info:
            return "当前会话的世界状态暂不可用"
        if outfit and info.get("outfit_name") != outfit:
            items = _rows(info.get("wardrobe")) + _rows(info.get("bag"))
            if not any(isinstance(it, dict) and it.get("name") == outfit for it in items):
                return f"等待衣物「{outfit[:24]}」"
        if for_photo:
            presence = info.get("presence")
            if (isinstance(presence, dict) and presence.get("at_home") is False) or info.get("phase") == "away":
                return "当前还没到家，暂不能按这条约定拍照。"
            location = info.get("her_place") or info.get("place")
            if not isinstance(location, str) or location not in ROOMS:
                return "还不清楚她现在在哪个房间，暂不能按这条约定拍照。"
            if room and location != room:
                return f"她还没到{room}，先到约定地点再拍照。"
            if outfit and info.get("outfit_name") != outfit:
                return f"她还没穿上约定的「{outfit[:24]}」，换好后再拍照。"
        return ""

    def prepare_plan(self, umo: str, room: str, outfit: str) -> str:
        
        
        return self.plan_readiness(umo, room, outfit, for_photo=True)

    def _prep_enabled(self) -> bool:
        config = getattr(self, "config", None)
        return (isinstance(config, dict) and config.get("enabled", True) is True
                and config.get("promise_tick", True) is True)

    def _prep_admitted(self, umo: str) -> bool:
        if not self._prep_enabled() or not isinstance(umo, str) or not umo:
            return False
        try:
            if not self._allowed(umo):
                return False
            config = self.context.get_config(umo)
            selected = config.get("plugin_set") if isinstance(config, dict) else None
            return (isinstance(selected, list)
                    and all(isinstance(item, str) and item.strip() for item in selected)
                    and (selected == ["*"] or "*" not in selected and "astrbot_plugin_world" in selected))
        except Exception:
            return False

    async def _prep_loop(self) -> None:
        """每 60 秒处理已启用会话的到货、心愿和活动；枚举不做磁盘恢复。"""
        await asyncio.sleep(8)
        while True:
            try:
                if self._prep_enabled():
                    for umo in list((self._read(recover=False) or {}).keys()):
                        try:
                            self._prep_once(umo)
                        except Exception as exc:  # noqa: BLE001
                            logger.info("World prep skipped %s: %s", umo[-8:], type(exc).__name__)
            except Exception as exc:  # noqa: BLE001
                logger.info("World prep loop error: %s", type(exc).__name__)
            await asyncio.sleep(60)

    def _prep_once(self, umo: str) -> None:
        if not self._prep_admitted(umo):
            return
        info = (self._read(recover=False) or {}).get(umo) or {}
        if not isinstance(info, dict) or not info:
            return
        wish = info.get("wish")
        wish_item = wish.get("item") if isinstance(wish, dict) else None
        before = (
            info.get("wearing"), json.dumps(info.get("bag"), ensure_ascii=False, sort_keys=True),
            json.dumps(info.get("orders"), ensure_ascii=False, sort_keys=True),
            wish_item,
        )
        self._shop_tick(umo, info)
        
        self._wish_maybe(umo, info)
        self._wish_tick(umo, info)
        activity_dirty = self._v2_tick(umo,info) if self.config.get("life_v2",True) else self._activity_tick(umo,info)
        wish = info.get("wish")
        wish_item = wish.get("item") if isinstance(wish, dict) else None
        after = (
            info.get("wearing"), json.dumps(info.get("bag"), ensure_ascii=False, sort_keys=True),
            json.dumps(info.get("orders"), ensure_ascii=False, sort_keys=True),
            wish_item,
        )
        if before != after or activity_dirty:
            self._save(umo, info)
            logger.info(
                "World prep umo=%s wearing=%s bag=%d orders=%d activity=%s",
                umo[-8:], (info.get("wearing") or "")[:18],
                len(info.get("bag") or []), len(info.get("orders") or []),
                "yes" if activity_dirty else "no",
            )

    def world_block(self, umo: str, heard: str = "") -> str:
        if not self._allowed(umo):
            return ""
        info = self._read(recover=False).get(umo)
        if not isinstance(info, dict):
            info = self._new_state()
        pledge = self._shop_lines(umo, info)
        tail = ("\n" + "\n".join(pledge)) if pledge else ""
        
        
        text = (heard or "").strip()
        daily = bool(text) and len(text) <= 40 and not self.needs_full_world(text)
        needs = self.daily_needs(text) if daily else None
        ground=(
            "此刻的位置和活动以本段为准，旧对话里的地点与动作只是过去。"
            "不要编造另一间屋才能做的当前动作；没有正在做的事，就别为了回答硬补一件。"
            "如果确实换房，写清你走到哪间，再说那里的事；计划、转述和回忆不是移动。"
        )
        return f"【此刻】\n现在是{now_line()}。\n{self.prompt_for(info, daily=daily, needs=needs)}{tail}\n{ground}"

    
    async def _persona(self, event: AstrMessageEvent) -> str:
        try:
            pm = self.context.persona_manager
            resolved = await pm.resolve_selected_persona(
                umo=event.unified_msg_origin,
                conversation_persona_id=None,
                platform_name=event.get_platform_name(),
            )
            persona = (
                resolved[1] if isinstance(resolved, tuple) and len(resolved) > 1 else resolved
            )
            if persona and getattr(persona, "system_prompt", ""):
                return str(persona.system_prompt)
            pid = getattr(pm, "default_persona", "") or "default"
            fallback = await pm.get_persona(pid)
            if fallback and getattr(fallback, "system_prompt", ""):
                return str(fallback.system_prompt)
        except Exception as exc:  # noqa: BLE001
            logger.warning("World persona unavailable: %s", exc)
        return ""

    async def _say(self, event: AstrMessageEvent, task: str) -> str | None:
        umo = event.unified_msg_origin
        persona = await self._persona(event)
        system = WORLD_SYSTEM + (f"\n\n【当前人设】\n{persona}" if persona else "")
        info = self._state(umo)
        self._refresh_weather(umo, info)
        prompt = f"{self.world_block(umo)}\n\n{task}"
        attempts = max(1, int(self._fnum("reply_attempts", 2)))
        budget = self._fnum("reply_budget_seconds", 70.0)
        deadline = time.time() + budget
        try:
            provider_id = await self.context.get_current_chat_provider_id(umo)
        except Exception:  # noqa: BLE001
            provider_id = None
        for attempt in range(attempts):
            left = deadline - time.time()
            if left <= 2:
                logger.info("World reply budget exhausted, skip retry")
                break
            seed = "" if attempt == 0 else "\n\n（上一版提到了不该提的东西，重来：只写这个房间里发生的事。）"
            try:
                resp = await asyncio.wait_for(
                    self.context.llm_generate(
                        chat_provider_id=provider_id,
                        prompt=prompt + seed,
                        system_prompt=system,
                    ),
                    timeout=min(90.0, max(3.0, deadline - time.time())),
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("World generate failed: %s", type(exc).__name__)
                continue
            text = (getattr(resp, "completion_text", "") or "").strip()
            if text and not REALITY_BREAK.search(text[:220]):
                return text
            if text:
                logger.info("World reply broke reality, retrying")
        return None

    
    def _drawer_pick(self, info: dict, text: str) -> dict:
        items = info.get("drawer") or []
        if not items:
            return {}
        keys = ("内衣", "旗袍长靴", "长靴", "旗袍", "jk", "JK", "女仆", "睡衣",
                "护士", "空姐", "泳装", "婚纱", "兔女郎", "兔")
        for key in keys:
            if key in text:
                for it in items:
                    if not isinstance(it, dict):
                        continue
                    if key.lower() in f"{it.get('id','')} {it.get('name','')}".lower():
                        return it
        
        
        
        if (
            re.search(r"(那套|这套|这一套)", text)
            and len(items) == 1
            and not any(k in text for k in keys)
        ):
            return items[0]
        
        return {}

    def _apply_drawer(self, umo: str, info: dict, text: str) -> list[str]:
        """更多说明见学习包 README。"""
        if not text or not DRAWER_WORD_RE.search(text):
            return []
        soft_move = re.search(r"(收进|放进|收起来|收好|放好|拿走|挂起来)", text)
        if not (WARDROBE_MOVE_RE.search(text) or soft_move):
            return []
        
        if soft_move and not WARDROBE_MOVE_RE.search(text):
            if not re.search(r"(那套|这套|套装|内衣|旗袍|jk|JK|女仆|睡衣|护士|空姐|泳装|婚纱|兔女郎)", text):
                return []
        items = list(info.get("drawer") or [])
        if not items:
            return []
        all_move = DRAWER_ALL_RE.search(text) and re.search(
            r"(都|全部|全都|所有|整套|一齐|一并)[^。！？\n]{0,6}(收|放|挂|拿|搬|收拾)"
            r"|(收|放|挂|拿|搬|收拾)[^。！？\n]{0,6}(都|全部|全都|所有|整套)",
            text,
        )
        if all_move:
            moving = items
        else:
            picked = self._drawer_pick(info, text)
            moving = [picked] if picked else []
        if not moving:
            return []
        ids = {x.get("id") for x in moving}
        info["drawer"] = [x for x in items if x.get("id") not in ids]
        taken = info.setdefault("drawer_taken", [])
        for x in moving:
            taken.append(x.get("id"))
        for x in moving:
            info.setdefault("wardrobe", []).append(dict(x, at=time.time(), **{"from": "抽屉"}))
        names = [str(x.get("name") or "") for x in moving]
        self._note(info, 
            "他提醒你，把抽屉里的" + ("、".join(names) if len(names) > 1 else names[0]) + "收进了衣柜"
        )
        self._save(umo, info)
        logger.info("World drawer moved umo=%s count=%d items=%s", umo, len(names), ",".join(names))
        return names

    @filter.command("抽屉")
    async def drawer_list(self, event: AstrMessageEvent):
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        info = self._state(umo)
        items = info.get("drawer") or []
        if not items:
            yield event.plain_result("抽屉空了。")
            return
        lines = [f"🗄️ 抽屉 · {len(items)} 套"]
        for it in items:
            name = " ".join(str(it.get("name") or "未命名").split()) if isinstance(it, dict) else " ".join(str(it).split())
            detail = " ".join(str(it.get("detail") or "").split()) if isinstance(it, dict) else ""
            lines.append(f"· {name}" + (f"（{detail}）" if detail else ""))
        if len(items) == 1:
            lines.append("说一句「抽屉里那套收进衣柜」，我就收。")
        else:
            lines.append("说一句「抽屉里的旗袍收进衣柜」，我就收——多套时要说清是哪一套。")
        yield event.plain_result("\n".join(lines))

    @filter.command("收纳")
    async def drawer_take(self, event: AstrMessageEvent, name: str = ""):
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        info = self._state(umo)
        raw = re.sub(r"^\s*/?\S+\s*", "", str(getattr(event, "message_str", "") or "")).strip()
        item = self._drawer_pick(info, raw or name)
        if not item:
            yield event.plain_result("抽屉空了。")
            return
        moved = self._apply_drawer(umo, info, f"抽屉里 {'都' if '都' in (raw or name) else '那套'} 收进衣柜 {raw or name}")
        if not moved:
            yield event.plain_result("没找到要收的那套。")
            return
        if len(moved) > 1:
            yield event.plain_result(f"把抽屉里的 {len(moved)} 套都叠好，放进衣柜了。")
        else:
            yield event.plain_result(f"把{moved[0]}叠好，放进衣柜了。")

    _PLAN_HEADING = re.compile(r"^(?:[/／]?约定|[/／]承诺)(?:$|[：:\s])")
    _PLAN_CONTROL = re.compile(
        r"(?:[#＃]?\d+\s*改到\s*.+|(?:确认|取消|继续|开始|完成)\s*[#＃]?\d+|给约定\s*[#＃]?\d+\s*拍一张)[。！]?"
    )
    _PLAN_FUTURE = re.compile(
        r"^(?:(?:等|待)我(?:回家|回来|到家)(?:再|之后|以后)|"
        r"(?:明晚|明天|后天)(?![^。！？]{0,25}(?:我跟|我和|同事|他们|她们))"
        r"[^。！？]{0,90}(?:一起|拍(?:张|一张)?照|碰面|见面))"
    )

    _PLAN_TODAY_CLOCK = re.compile(
        r"^(今天|今晚)\s*(上午|早上|中午|下午|晚上)?\s*"
        r"([0-9]{1,2}|[零〇一二两三四五六七八九十]{1,3})(?:[:：]([0-9]{2})|点(半|[0-9]{1,2}分?)?)"
        r"(?![^。！？]{0,25}(?:已经|刚刚|我跟|我和|同事|他们|她们))[^。！？]{0,90}(?:一起|拍(?:张|一张)?照|碰面|见面)"
    )

    @staticmethod
    def _heard_text(event):
        original = getattr(getattr(event, "message_obj", None), "message_str", None)
        if not isinstance(original, str):
            original = getattr(event, "message_str", "")
        return original.strip() if isinstance(original, str) else ""

    @classmethod
    def _plan_only(cls, heard):
        if cls._PLAN_HEADING.match(heard) or cls._PLAN_CONTROL.fullmatch(heard) or cls._PLAN_FUTURE.match(heard):
            return True
        
        clock = cls._PLAN_TODAY_CLOCK.match(heard)
        if not clock:
            return False
        day, half, raw, minutes, suffix = clock.groups()
        if raw.isascii():
            hour = int(raw)
        else:
            digits = dict(zip("零一二三四五六七八九", range(10))) | {"〇": 0, "两": 2}
            tens, sep, units = raw.partition("十")
            hour = (digits.get(tens, 1) * 10 + digits.get(units, 0)) if sep else digits.get(tens, 99)
            if sep and (tens and tens not in digits or units and units not in digits):
                return False
        minute = 30 if suffix == "半" else int(minutes or (suffix or "0").rstrip("分"))
        if (day == "今晚" or half in ("下午", "晚上")) and hour < 12:
            hour += 12
        if not (0 <= hour < 24 and 0 <= minute < 60):
            return False
        from zoneinfo import ZoneInfo
        now = datetime.fromtimestamp(time.time(), ZoneInfo("Asia/Shanghai"))
        return now.replace(hour=hour, minute=minute, second=0, microsecond=0) > now

    def _desire_receives_plan(self, event, heard):
        if not heard or not getattr(event, "is_private_chat", lambda: False)():
            return False
        peer = self._admitted_sibling("desire", event.unified_msg_origin)
        if peer is None:
            return False
        try:
            
            return callable(peer._plan_reply) and bool(peer.PLAN_ACTION.fullmatch(heard) or peer.PLAN_DRAFT.match(heard))
        except (AttributeError, TypeError, ValueError):
            return False

    def _plan_context_preview(self, umo, req):
        base = req.system_prompt or ""
        if "【约定预览】" in base:
            return
        current = self._current_scene(umo)
        line = "只讨论约定；尚未记录或执行。不要把计划地点、活动或提醒说成已经发生。"
        if current.get("phase") == "away":
            line += "当前处于离家状态。"
        elif current.get("room"):
            line += f'她当前在{current["room"]}。'
            if current.get("activity"):
                line += f'当前活动：{current["activity"]}。'
        req.system_prompt = f"{base}\n\n【约定预览】{line}".strip()

    @filter.on_llm_request(priority=-30)
    async def inject_world(self, event: AstrMessageEvent, req):  # noqa: ANN001
        umo = event.unified_msg_origin
        if not self._allowed(umo):
            return
        began = time.monotonic()
        
        
        
        
        
        heard = self._heard_text(event)
        receives_plan = self._desire_receives_plan(event, heard)
        if receives_plan or self._plan_only(heard):
            set_extra = getattr(event, "set_extra", None)
            if callable(set_extra):
                set_extra("world_scene_grounding", False)
                set_extra("world_plan_context_only", True)
            if not receives_plan:
                self._plan_context_preview(umo, req)
            return
        q=heard.rstrip(" ？?。！!")
        where_query=self._WHERE_QUERY.fullmatch(q)
        doing_query=self._DOING_QUERY.fullmatch(q)
        dish_query=self._DISH_QUERY.fullmatch(q)
        if (where_query or doing_query or dish_query) and getattr(event,"is_private_chat",lambda:False)() and callable(getattr(event,"send",None)):
            
            msg=getattr(event,"message_obj",None)
            parts=getattr(msg,"message",None)
            if isinstance(parts,list) and parts and all(type(x).__name__=="Plain" for x in parts):
                scene=self._current_scene(umo)
                if not dish_query or scene.get("room") not in (None,"厨房"):
                    reply=self._scene_sentence(scene,with_activity=bool(doing_query or dish_query))
                    if dish_query:reply="没在洗碗。"+reply
                    await event.send(event.plain_result(reply))
                    event.stop_event()
                    logger.info("World answered direct current-scene query from authoritative projection")
                    return
        set_extra=getattr(event,"set_extra",None)
        if callable(set_extra):
            set_extra("world_scene_grounding",bool(heard and not heard.startswith(("/","／")) and not self._CREATIVE_SCENE.search(heard)))
        info = self._state(umo)
        
        
        
        
        prompt_text = heard
        told, dressed, moved = "", False, []
        
        
        dirty = False
        pending_hold = 0.0
        cleared_room = ""
        cleared_at = 0.0
        if heard:
            now_heard = time.time()
            
            
            cache = getattr(self, "_heard_at", None)
            if not isinstance(cache, dict):
                cache = {}
                self._heard_at = cache
            cache[umo] = now_heard
            info["last_heard_at"] = now_heard
            
            if self._intimate_now(heard):
                if self._activity_yield(info, now=now_heard, hold=1800):
                    dirty = True
                pending_hold = max(pending_hold, 1800.0)
            
            
            if self._body_tick(umo, info, prompt_text):
                self._save(umo, info)
            self._apply_presence(umo, info, prompt_text)
            
            
            movement_raw = life_v2.object_movement_text(prompt_text) if self.config.get("life_v2",True) else prompt_text
            movement_text = self._movement_evidence(movement_raw)
            current = str(info.get("place") or "")
            told = self._room_in(movement_text, current, filtered=True)
            
            legacy_told = self._room_in(movement_raw, current, legacy_parse=True)
            if told and self.config.get("allow_self_move", True):
                her_before_told = str(info.get("her_place") or "")
                moved_ok = self._apply_move(umo, info, told, movement_text)
                
                if not self.STAY_HER.search(movement_text):
                    if info.pop("her_place", None):
                        dirty = True
                    if her_before_told and moved_ok:
                        cleared_room = her_before_told
                        cleared_at = now_heard
            elif info.get("her_place") and self._summoned(movement_text, filtered=True):
                
                
                
                cleared_room = str(info.get("her_place") or "")
                cleared_at = now_heard
                info.pop("her_place", None)
                if self._activity_yield(info, hold=300):
                    dirty = True
                pending_hold = max(pending_hold, 300.0)
                dirty = True
            dressed = self._apply_clothes(umo, info, prompt_text)
            
            if self._shop_chat(umo, info, prompt_text):
                dressed = True
            moved = self._apply_drawer(umo, info, prompt_text)
            if movement_raw and not (dressed or moved or legacy_told):
                _offer = (info.get("wear_offer"), info.get("wear_offer_at"))
                acts = await self._smart_actions(umo, info, movement_raw)
                
                
                info = self._state(umo)
                
                
                
                if cleared_room and str(info.get("her_place") or "") == cleared_room:
                    
                    
                    newer = self._num(info.get("updated"), 0.0) > cleared_at
                    if not newer:
                        info.pop("her_place", None)
                        dirty = True
                if pending_hold:
                    if self._activity_yield(info, now=now_heard, hold=pending_hold):
                        dirty = True
                if isinstance(acts, dict) and "move" in acts and (
                    told or not self.config.get("allow_self_move", True)
                    or not isinstance(acts["move"], str) or not self._smart_move_evidenced(movement_text, info, acts["move"].strip())
                ):
                    acts = {key: value for key, value in acts.items() if key != "move"}
                if acts:
                    
                    
                    if _offer[0] and self._num(_offer[1]) >= self._num(info.get("wear_offer_at")):
                        info["wear_offer"], info["wear_offer_at"] = _offer
                    self._apply_smart(umo, info, acts, prompt_text, move_evidence=movement_text)
        if heard and self.config.get("life_v2",True):
            dv=self._plugin_view("desire",umo)
            dirty=life_v2.interaction(info,time.time(),dv.get("total",0),info.get("promises_fulfilled",0)) or dirty
            dirty=life_v2.object_change(info,heard) or dirty
        drawer_hint = ""
        if moved:
            what = "、".join(moved)
            drawer_hint = f"【顺手的事】你刚把抽屉里的「{what}」收进衣柜——回话时可以顺口提一句，别刻意。"
        self._refresh_weather(umo, info)
        
        
        
        
        _rows = info.get("life")
        _life_backup = ([dict(row) if isinstance(row, dict) else row for row in _rows]
                        if isinstance(_rows, list) else _rows)
        _next_backup = info.get("life_next_at")
        try:
            if self._life_tick(umo, info):
                self._save(umo, info)
        except Exception as exc:  # noqa: BLE001
            info["life"] = _life_backup
            info["life_next_at"] = _next_backup
            logger.warning("World life tick save failed umo=%s: %s", umo, exc)
        if dirty:
            self._save(umo, info)
        block = self.world_block(umo, heard)
        if not block:
            return
        base = req.system_prompt or ""
        
        
        if "【此刻】" in base:
            
            
            base = re.sub(
                r"\n*【此刻】\n(?:(?!\n\n|\n【[^】]{1,10}】).)*(?=\n\n|\n【[^】]{1,10}】|\Z)",
                "\n",
                base,
                flags=re.S,
            ).strip()
        for hint in (block, drawer_hint):
            if hint and hint not in base:
                base = f"{base}\n\n{hint}".strip()
        req.system_prompt = base
        logger.info("World timing contextualize_ms=%.0f", (time.monotonic() - began) * 1000)

    ACTION_CUE = re.compile(r"(穿|换|脱|光|裸|去|到|回|进|收|放|挂|拿|摆|抽屉|衣柜|礼物|送|试(?:试|一下|看|穿)|换上|换起来|穿起来|穿上|上身)")
    ACTION_SYSTEM = (
        "你是状态解析器。读「他这句话」，和「当前状态」，只输出一个 JSON，不要解释。\n"
        "字段：{\"wear\":\"\",\"undress\":-1,\"move\":\"\",\"drawer\":\"\"}\n"
        "- wear：他要她穿/换上的那件，必须从衣柜列表里原样抄名字；没提就 \"\"。\n"
        "- undress：-1=不变，0=穿好，1=半脱/解开，2=上身光，3=全脱。\n"
        "- move：要去/到/回的房间，必须从房间列表里原样抄；没提就 \"\"。\n"
        "- drawer：要把抽屉里哪套收进衣柜，抄名字；说「都/全部」就输出 ALL；没提就 \"\"。\n"
        "只有他明确要求时才填；拿不准一律留空。\n"
        "例：\n"
        "「空姐那身我更想看」→ {\"wear\":\"空姐套装\",\"undress\":-1,\"move\":\"\",\"drawer\":\"\"}\n"
        "「去阳台站会儿」→ {\"wear\":\"\",\"undress\":-1,\"move\":\"阳台\",\"drawer\":\"\"}\n"
        "「把上衣脱了」→ {\"wear\":\"\",\"undress\":2,\"move\":\"\",\"drawer\":\"\"}\n"
        "「今天好累」→ {\"wear\":\"\",\"undress\":-1,\"move\":\"\",\"drawer\":\"\"}"
    )

    def _direct_wear(self, info: dict, body: str) -> str:
        """更多说明见学习包 README。"""
        rows = [x for x in (info.get("wardrobe") or []) if isinstance(x, dict)]
        names = [str(x.get("name") or "") for x in rows if x.get("name")]
        
        cue = bool(re.search(
            r"(穿上|换上|换起来|穿起来|套上|披上|试试|试一下|试穿|换上看看|"
            r"穿给我看|想看你穿|穿这身|穿这套|上身看看)", body
        ))
        
        
        _safe = sorted(names, key=len, reverse=True)
        
        
        
        _clause = ""
        _cues = list(re.finditer(
            r"(穿上|换上|换起来|穿起来|套上|披上|试试|试一下|试穿|换上看看|"
            r"穿给我看|想看你穿|穿这身|穿这套|上身看看)", body))
        if _cues:
            _tail = body[_cues[-1].end():]
            _clause = re.split(r"[，,。；;！？!?\n]", _tail, maxsplit=1)[0]
        
        
        
        _prefer = ""
        _pm = re.search(r"(?:把|将)([^，,。；;！？!?\n]{0,14})$", body[:_cues[-1].start()]) if _cues else None
        if _pm:
            _obj = _pm.group(1)
            for name in _safe:
                if name in _obj:
                    _prefer = name
                    break
        if cue and _prefer:
            info["wear_offer"] = _prefer
            info["wear_offer_at"] = time.time()
            return _prefer
        for name in _safe:
            if cue and name in _clause:
                info["wear_offer"] = name
                info["wear_offer_at"] = time.time()
                return name
        for name in _safe:
            if cue and name in body:
                info["wear_offer"] = name
                info["wear_offer_at"] = time.time()
                return name
        
        
        generic = {"黑色", "白色", "红色", "粉色", "蓝色", "紫色", "绿色", "灰色", "米色",
                   "黑丝", "白丝", "蕾丝", "薄纱", "丝绒", "缎面"}
        for name in sorted(names, key=len, reverse=True):
            aliases = {name, name.replace("JK", "").strip(), name[:3]}
            if name[:2] not in generic:
                aliases.add(name[:2])
            if cue and any(a and a in body for a in aliases):
                info["wear_offer"] = name
                info["wear_offer_at"] = time.time()
                return name
        
        offer = str(info.get("wear_offer") or "")
        try:
            fresh = time.time() - float(info.get("wear_offer_at") or 0) < 600
        except (TypeError, ValueError):
            fresh = False
        if fresh and offer in names and re.search(r"(这个|这身|这套|它)", body) and re.search(r"(穿|换|试)", body):
            return offer
        return ""

    async def _smart_actions(self, umo: str, info: dict, text: str) -> dict:
        """小模型兜底：正则没认出来的换装/移动/收纳，用一次极短调用解析成 JSON。"""
        if not self.config.get("smart_actions", True):
            return {}
        body = (text or "").strip()
        if not body:
            return {}
        names = [str(x.get("name")) for x in (info.get("wardrobe") or []) + (info.get("drawer") or []) if isinstance(x, dict)]
        named = any(n and n in body for n in names)
        if not (self.ACTION_CUE.search(body) or named):
            return {}
        direct = self._direct_wear(info, body)
        if direct:
            logger.info("World direct wear item=%s text=%s", direct, body[:40])
            return {"wear": direct}
        key = f"{umo}|{body}"
        cache = self.__dict__.setdefault("_act_cache", {})
        hit = cache.get(key)
        if hit and time.time() - hit[1] < 120:
            return dict(hit[0])
        wardrobe = [str(x.get("name")) for x in (info.get("wardrobe") or []) if isinstance(x, dict)]
        drawer = [str(x.get("name")) for x in (info.get("drawer") or []) if isinstance(x, dict)]
        state = (
            f"地点：{info.get('place')}；穿着：{self._wearing_view(info)}；等级：{info.get('clothing_level')}\n"
            f"衣柜：{'、'.join(wardrobe) or '空'}\n抽屉：{'、'.join(drawer) or '空'}\n房间：卧室、客厅、厨房、浴室、阳台、玄关"
        )
        try:
            provider = self.context.get_using_provider(umo=umo)
            resp = await asyncio.wait_for(
                provider.text_chat(
                    prompt=f"当前状态：\n{state}\n\n他这句话：{body[:300]}",
                    system_prompt=self.ACTION_SYSTEM,
                    contexts=[],
                ),
                timeout=float(self._fnum("action_timeout", 18.0)),
            )
            raw = (getattr(resp, "completion_text", "") or "").strip()
            m = re.search(r"\{.*\}", raw, re.S)
            if not m:
                logger.info("World smart action no json text=%s", body[:40])
                return {}
            data = json.loads(m.group(0))
            acts = {k: data.get(k) for k in ("wear", "undress", "move", "drawer") if data.get(k) not in (None, "", -1, "-1")}
            cache[key] = (acts, time.time())
            logger.info("World smart action parsed=%s text=%s", acts, body[:40])
            return acts
        except Exception as exc:  # noqa: BLE001
            
            logger.warning("World smart action failed: %s", type(exc).__name__)
            return {}

    def _apply_smart(self, umo: str, info: dict, acts: dict, text: str = "", *, move_evidence: str = "") -> bool:
        changed = False
        wear = str(acts.get("wear") or "").strip()
        if wear:
            item = next((x for x in (info.get("wardrobe") or []) if isinstance(x, dict) and str(x.get("name")) == wear), None)
            if item:
                self._put_on_item(info, item)
                self._note(info, f"她换上了{item.get('name')}")
                logger.info("World smart wear umo=%s item=%s", umo, wear)
                changed = True
        move = str(acts.get("move") or "").strip()
        if move in ("卧室", "客厅", "厨房", "浴室", "阳台", "玄关"):
            self._apply_move(umo, info, move, move_evidence)
            changed = True
        drawer = str(acts.get("drawer") or "").strip()
        if drawer:
            names = [x.get("name") for x in (info.get("drawer") or []) if isinstance(x, dict)]
            want = names if drawer.upper() == "ALL" else [drawer]
            moved = [n for n in want if n]
            if moved:
                self._apply_drawer(umo, info, "、".join(moved) + " 收进衣柜")
                changed = True
        und = acts.get("undress")
        if und not in (None, "", -1, "-1"):
            try:
                lv = max(0, min(3, int(und)))
            except Exception:  # noqa: BLE001
                lv = -1
            his = bool(text) and bool(self.HIS_UNDRESS.search(text))
            if lv >= 0 and his:
                
                his_items = info.get("his_outfit_items") or []
                his_changed = False
                for it in his_items:
                    if str(it.get("slot")) != "bottom" or str(it.get("state")) == "off":
                        continue
                    it.update(state="off", ts=time.time())
                    his_changed = True
                if his_changed:
                    changed = True
                logger.info("World smart undress skipped (his clothes) umo=%s level=%s", umo, lv)
            elif lv >= 0 and self._apply_clothing_level(info, lv):
                logger.info("World smart undress umo=%s level=%s", umo, lv)
                changed = True
        if changed:
            self._save(umo, info)
        return changed

    @filter.on_llm_response()
    async def note_movement(self, event: AstrMessageEvent, resp):  # noqa: ANN001
        """更多说明见学习包 README。"""
        umo = event.unified_msg_origin
        if not self.config.get("allow_self_move", True) or not self._allowed(umo):
            return
        heard = self._heard_text(event)
        get_extra = getattr(event, "get_extra", None)
        if (heard.startswith(("/", "／")) or self._CREATIVE_SCENE.search(heard[:600])
            or self._plan_only(heard) or callable(get_extra) and get_extra("world_plan_context_only")):
            return
        if getattr(resp,"is_chunk",False) or getattr(resp,"role","assistant")!="assistant":
            return
        room=self._her_committed_move(getattr(resp,"completion_text","") or "")
        if not room:return
        info = self._state(umo)
        here = str(info.get("place") or "")
        if room == here:
            if old_her := info.pop("her_place", None):
                if old_her != here:self._activity_yield(info,hold=120)
                self._save(umo, info)
            return
        if str(info.get("her_place") or "") == room:
            return
        self._activity_yield(info,hold=120)
        info["her_place"] = room
        self._note(info, f"她去了{room}")
        self._save(umo, info)
        logger.info("World her-place umo=%s room=%s (他在%s)", umo, room, here)
        

    
    @filter.command("身材")
    async def body_status(self, event: AstrMessageEvent):
        """她的身材数据：罩杯进度、三围、体重，还有今天被摸了几下。"""
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        info = self._state(umo)
        v = self._body_view(info)
        grew = "还没记录"
        if v["grew_at"] > 0:
            try:
                grew = datetime.fromtimestamp(v["grew_at"]).strftime("%m-%d %H:%M")
            except (ValueError, OverflowError, OSError):
                grew = "时间未知"
        lines = [
            f"📏 身材 · {v['age']} 岁",
            f"身高：{v['height_cm']:.1f}cm｜体重：{v['weight_kg']:.1f}kg",
            f"胸围 {v['bust_cm']:.1f}cm（{v['cup']} 罩杯，下胸围 {v['underbust_cm']:.1f}cm）",
            f"腰围：{v['waist_cm']:.1f}cm｜臀围：{v['hip_cm']:.1f}cm",
            f"发育：{self._body_growth_note(v)}",
            f"最近变化：{grew}（共长过 {v['grew_count']} 档）",
            f"今天被他碰过：{v['stim_today']}/{max(1, int(self._fnum('body_stim_per_day', 3)))} 次",
        ]
        if v["capped"]:
            lines.append("D 罩杯就是上限，之后再摸也不会更大了。")
        yield event.plain_result("\n".join(lines))

    @filter.command("世界")
    async def world_status(self, event: AstrMessageEvent):
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        if self._sandbox_umo(umo):info=deepcopy(self._sandbox_store().get(umo,{}))
        else:info=self._read(recover=False).get(umo,{})
        info=info if isinstance(info,dict) else {}
        shared=self.live_state(umo)
        for k in ("place","her_place","wearing","wallet"):
            if k in shared:info[k]=shared[k]
        items = info.get("wardrobe")
        wardrobe = [name for item in _rows(items) if (name := _item_name(item))]
        place = _label(info.get("place"))
        her_place = _label(info.get("her_place"))
        lines = [f"🌍 世界 · {now_line()}"]
        weather = info.get("weather") if isinstance(info.get("weather"), dict) else {}
        forecast = _label(weather.get("text"), 100)
        if forecast:
            label = _label(weather.get("label"))
            lines.append(f"🌤 窗外（{label}）：{forecast}" if label else f"🌤 窗外：{forecast}")
        note = _label(info.get("place_note"), 80)
        lines.append(f"📍 地点：{place or '不确定'}" + (f"（{note}）" if note and place else ""))
        presence = info.get("presence") if isinstance(info.get("presence"), dict) else {}
        away = presence.get("at_home") is False
        if her_place and her_place != place:
            note = ROOMS.get(her_place, {}).get("note")
            lines.append(f"🧍 她：在{her_place}" + (f"（{note}）" if note else ""))
        elif away or not place:
            lines.append(f"🧍 她：{('在' + place) if place else '位置不确定'}")
        else:
            lines.append("🧍 她：和你在一起")
        if away:
            since = _number(presence.get("since"))
            now = time.time()
            span = f"（出门 {(now - since) / 3600:.1f} 小时）" if since and 0 < since <= now else ""
            lines.append("👤 他：不在家" + span)
        else:
            lines.append("👤 他：在家")
        lines.append(f"👗 穿着：{_label(self._wearing_view(info), 96) or '—'}")
        recent = "、".join(wardrobe[-5:])
        size = f"{len(wardrobe)} 件" if items is None or isinstance(items, list) else "记录格式异常"
        lines.append(f"🧥 衣柜：{size}" + (f"｜最近：{recent}" if recent else ""))
        room_desk = ROOMS.get(her_place, {}).get("desk") if her_place and her_place != place else info.get("desk")
        desk = [name for item in _rows(room_desk) if (name := _item_name(item))]
        lines.append("🪑 手边：" + ("、".join(desk[:8]) or "—"))
        v = self._body_view(info)
        lines.append(
            "📏 身材：{:.1f}cm｜{:.1f}kg｜{} 罩杯｜{:.1f}/{:.1f}/{:.1f}".format(
                v["height_cm"], v["weight_kg"], v["cup"],
                v["bust_cm"], v["waist_cm"], v["hip_cm"],
            )
        )
        try:
            doing, done = self._activity_view(info)
        except Exception:  # noqa: BLE001
            doing, done = "", ""
        if doing:
            lines.append("🧺 正在：" + str(doing).removeprefix("你正在").rstrip("。"))
        if done:
            lines.append("✅ 刚做完：" + str(done).removeprefix("你刚").rstrip("。"))
        gift = info.get("last_gift")
        if isinstance(gift, dict) and _item_name(gift):
            lines.append("🎁 最近收到：" + _item_name(gift))
        lines.append("🚪 可去：" + "、".join(ROOMS.keys()))
        lines.append("想看全部衣柜：/衣柜")
        yield event.plain_result("\n".join(lines))

    @filter.command("去")
    async def go(self, event: AstrMessageEvent, room: str = ""):
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        want = (room or "").strip()
        if want not in ROOMS:
            yield event.plain_result("🚪 能去的地方：" + "、".join(ROOMS.keys()))
            return
        info = self._state(umo)
        if info.get("place") == want and (info.get("her_place") or want) == want:
            yield event.plain_result(f"她本来就在{want}。")
            return
        room_def = ROOMS[want]
        info.pop("her_place", None)
        info["place"] = want
        info["place_note"] = room_def["note"]
        info["place_tags"] = room_def["tags"]
        info["desk"] = list(room_def.get("desk") or [])
        self._note(info, f"你们从别处走到了{want}")
        self._save(umo, info)
        reply = await self._say(event, f"你和他一起走到{want}（{room_def['note']}）。写你到了之后的第一反应，2-4 句。")
        if reply:
            await event.send(MessageChain().message(reply))
            event.stop_event()
        else:
            yield event.plain_result(f"到了{want}。")

    @filter.command("礼物")
    async def give(self, event: AstrMessageEvent, name: str = ""):
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        raw = (name or "").strip()
        
        full = re.sub(r"^\s*/?\S+\s*", "", str(getattr(event, "message_str", "") or "")).strip()
        if len(full) > len(raw):
            raw = full
        if not raw:
            presets = "、".join(GIFT_PRESETS.keys())
            yield event.plain_result(f"🎁 送什么？用法：/礼物 <名字>，现成的有：{presets}；也可以写任意东西，比如 /礼物 一条酒红色吊带裙")
            return
        
        mode_hint = ""
        for kw, mode in (("快递", "parcel"), ("邮寄", "parcel"), ("寄过来", "parcel"),
                         ("当面", "hand"), ("递给我", "hand"), ("亲手", "hand")):
            if raw.startswith(kw):
                mode_hint, raw = mode, raw[len(kw):].strip(" ，,、:")
                break
            if raw.endswith(kw):
                mode_hint, raw = mode, raw[: -len(kw)].strip(" ，,、:")
                break
        if not raw and mode_hint:
            yield event.plain_result(
                f"按「{'快递' if mode_hint == 'parcel' else '当面'}」送，送什么？"
                "用法：/礼物 快递 黑丝旗袍"
            )
            return
        preset = GIFT_PRESETS.get(raw.lower())
        if preset:
            item = {"name": preset["name"], "detail": preset["detail"], "tags": preset.get("tags", "")}
        else:
            item = gift_spec(raw)
        intimate = bool(INTIMATE_RE.search(raw)) or item["name"] in (
            "黑色蕾丝情趣内衣", "白色蕾丝内衣", "黑色丁字裤", "开裆黑丝",
            "薄纱睡裙", "红色肚兜", "黑丝吊带袜",
        )
        item.update({"at": time.time(), "from": "他送的", "intimate": intimate})
        info = self._state(umo)
        mode = mode_hint or str(self.config.get("gift_delivery") or "hand").strip().lower()
        if mode not in ("hand", "parcel", "random"):
            mode = "hand"
        if mode == "random":
            mode = "parcel" if random.random() < 0.35 else "hand"
        if not isinstance(info.get("wardrobe"), list):
            yield event.plain_result("衣柜记录格式异常，礼物未存入。")
            return
        info["wardrobe"].append(item)
        info["last_gift"] = item
        if mode == "parcel":
            self._note(info, 
                f"他寄的{item['name']}到了，你自己拆的" + ("，脸有点热" if intimate else "")
            )
            scene = (
                f"快递到了，箱子放在门口／桌上，收件人写的是你的名字，里面是{item['name']}（{item['detail']}）。"
                "写你拆箱子、拿出来看看、比一比或者直接换上的反应，2-4 句，带一句对他说的话。"
                + ("这件很露：你会先脸红、嘴上嫌他两句，但还是收下、比在身上或换上，别装作没看见。" if intimate else "")
            )
        else:
            self._note(info, 
                f"他送了你{item['name']}" + ("，是很露的那种" if intimate else "")
            )
            scene = (
                f"他刚刚把{item['name']}递到你手里（{item['detail']}）。"
                "写你接过来、看看、试了试或者放好的反应，2-4 句，带一句对他说的话。"
                + ("这件很露：你会先脸红、嘴上嫌他两句，但还是收下、比在身上或换上，别装作没看见。" if intimate else "")
            )
        self._save(umo, info)
        logger.info("World gift umo=%s item=%s mode=%s", umo, item["name"], mode)
        reply = await self._say(event, scene)
        if reply:
            await event.send(MessageChain().message(reply))
            event.stop_event()
        else:
            yield event.plain_result(f"收到「{_item_name(item)}」，已经放进衣柜了（/衣柜 查看，/穿 换上身）。")

    @filter.command("🎁")
    async def gift_alias(self, event: AstrMessageEvent, name: str = ""):
        if not self._allowed(event.unified_msg_origin):
            return
        async for r in self.give(event, name):
            yield r

    @filter.command("送礼")
    async def gift_alias2(self, event: AstrMessageEvent, name: str = ""):
        if not self._allowed(event.unified_msg_origin):
            return
        async for r in self.give(event, name):
            yield r

    @filter.command("衣柜")
    async def wardrobe(self, event: AstrMessageEvent):
        if not self._allowed(event.unified_msg_origin):
            return
        info = self._state(event.unified_msg_origin)
        items = info.get("wardrobe")
        if items is not None and not isinstance(items, list):
            yield event.plain_result("衣柜记录格式异常，暂时无法展示。")
            return
        rows = [(name, _label(item.get("detail"), 56) if isinstance(item, dict) else "")
                for item in _rows(items) if (name := _item_name(item))]
        if not rows:
            yield event.plain_result("衣柜还是空的。用 /礼物 <名字> 送她点什么。")
            return
        lines = [f"👗 衣柜 · {len(rows)} 件"]
        for i, (name, detail) in enumerate(rows, 1):
            lines.append(f"{i:02d}. {name}" + (f"（{detail}）" if detail and detail != name else ""))
        lines.append("用法：/穿 <名字>")
        yield event.plain_result("\n".join(lines))

    def _shop_command_state(self, umo: str):
        info = self._state(umo)
        if any(info.get(key) is not None and not isinstance(info[key], list)
               for key in ("bag", "orders", "cart", "wardrobe", "desk")):
            return None
        self._shop_tick(umo, info)
        return info

    @staticmethod
    def _wallet_text(info: dict) -> str:
        wallet = _number(info.get("wallet"))
        return f"{wallet:.0f}" if wallet is not None else "余额未知"

    @filter.command("买")
    async def shop_buy_cmd(self, event: AstrMessageEvent, name: str = ""):
        """她自己下单：衣服/吃的/小东西，钱从钱包扣，到货自己拆。"""
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        info = self._shop_command_state(umo)
        if info is None:
            yield event.plain_result("购物记录格式异常，暂时无法处理。")
            return
        want = (name or "").strip()
        if not want or want in ("单", "什么", "啥"):
            kinds = {"clothes": [], "food": [], "thing": []}
            for key, spec in SHOP.items():
                kinds[str(spec.get("kind") or "thing")].append(f"{key}({spec.get('price')})")
            lines = [f"🛍 要买什么 · 钱包 {self._wallet_text(info)}"]
            lines.append("👗 衣服：" + "、".join(kinds["clothes"]))
            lines.append("🍜 吃的：" + "、".join(kinds["food"]))
            lines.append("🧸 别的：" + "、".join(kinds["thing"]))
            lines.append("用法：/买 <名字>")
            yield event.plain_result("\n".join(lines))
            return
        out = self._shop_buy(umo, info, want)
        yield event.plain_result(_label(out.get("msg"), 180))
        if not out.get("ok"):
            return
        reply = await self._say(
            event,
            f"你刚{('偷偷' if out.get('secret') else '')}买了{out.get('name')}，{out.get('eta')}。"
            f"写一句你心里怎么想的、准备怎么用，2-3 句，别把价钱说出来。",
        )
        if reply:
            yield event.plain_result(reply)

    @filter.command("淘宝")
    async def taobao_cmd(self, event: AstrMessageEvent, keyword: str = ""):
        """刷淘宝：挑几件她还没买的，记进购物车等他发话。"""
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        info = self._shop_command_state(umo)
        if info is None:
            yield event.plain_result("购物记录格式异常，暂时无法处理。")
            return
        picks = self._shop_browse(umo, info, keyword)
        wallet = self._wallet_text(info)
        if not picks:
            yield event.plain_result("淘宝上翻了一圈，没什么要买的了。")
            return
        lines = [f"🛒 淘宝 · 钱包 {wallet}"]
        for i, p in enumerate(picks, 1):
            spec = dict(SHOP.get(p.get("name")) or {})
            lines.append(f"{i}. {p['name']}（{p['price']:.0f}）{spec.get('detail', '')}")
        lines.append("看上了就说一声「买了」，我直接下单，快递送过来；不点名的就买第一件。")
        yield event.plain_result("\n".join(lines))
        reply = await self._say(
            event,
            "你刚在淘宝上翻了几件，把看中的指给他看：" +
            "、".join(str(p.get("name")) for p in picks) +
            "。写你挑的时候在想什么、想看他什么反应，2-3 句，别提价钱。",
        )
        if reply:
            yield event.plain_result(reply)

    @filter.command("快递")
    async def parcel_cmd(self, event: AstrMessageEvent):
        """在路上的快递和已经到的包裹。"""
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        info = self._shop_command_state(umo)
        if info is None:
            yield event.plain_result("购物记录格式异常，暂时无法处理。")
            return
        orders = [o for o in _rows(info.get("orders")) if isinstance(o, dict)]
        bag = [name for x in _rows(info.get("bag")) if (name := _item_name(x))]
        lines = [f"📦 快递 · 在路上 {len(orders)} 件"]
        now = time.time()
        for i, order in enumerate(orders[:8], 1):
            lines.append(f"{i}. {_item_name(order) or '未命名'}（{_delivery_text(order, now)}）")
        if len(orders) > 8:
            lines.append(f"另有 {len(orders) - 8} 件未展开。")
        lines.append("🛍 门口／桌上：" + ("、".join(bag[-10:]) or "没有"))
        lines.append("衣服到了会自动挂进衣柜，/衣柜 就能看到。")
        yield event.plain_result("\n".join(lines))

    @filter.command("钱包")
    async def wallet_cmd(self, event: AstrMessageEvent):
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        info = self._shop_command_state(umo)
        if info is None:
            yield event.plain_result("购物记录格式异常，暂时无法处理。")
            return
        bags = [name for x in _rows(info.get("bag")) if (name := _item_name(x))]
        rows = [o for o in _rows(info.get("orders")) if isinstance(o, dict)]
        now = time.time()
        orders = [f"{_item_name(o) or '未命名'}（{_delivery_text(o, now)}）" for o in rows[:8]]
        if len(rows) > 8:
            orders.append(f"另有 {len(rows) - 8} 件")
        lines = [f"💰 钱包 · {self._wallet_text(info)}"]
        lines.append("👜 包里：" + ("、".join(bags[-10:]) or "空的"))
        lines.append("🚚 在路上：" + ("、".join(orders) or "没有"))
        wish_lines = self._wish_lines(info)
        if wish_lines:
            lines.extend(wish_lines)
        yield event.plain_result("\n".join(lines))

    @filter.command("充钱")
    async def topup_cmd(self, event: AstrMessageEvent, amount: str = ""):
        """他给她转钱：钱包只进不出（买东西才扣）。"""
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        info = self._state(umo)
        raw = (amount or "").strip().replace("块", "").replace("元", "").replace(",", "")
        try:
            val = float(raw)
        except Exception:
            val = 0.0
        if not isfinite(val) or val <= 0:
            yield event.plain_result(
                f"钱包现在 {self._wallet_text(info)}。用法：/充钱 500"
            )
            return
        if val > 100000:
            val = 100000.0
        wallet = _number(info.get("wallet", 0))
        if wallet is None:
            yield event.plain_result("钱包余额无效，无法入账。")
            return
        info["wallet"] = round(wallet + val, 2)
        self._note(info, f"他给你转了 {val:.0f} 块，你收下了", "wallet")
        self._save(umo, info)
        logger.info("World topup umo=%s +%.0f wallet=%.0f", umo, val, info["wallet"])
        bought = self._wish_tick(umo, info)
        if bought:
            yield event.plain_result(f"到账 {val:.0f}。她立刻把惦记了一晚上的「{bought}」买了下来。")
        else:
            yield event.plain_result(f"到账 {val:.0f}，钱包 {info['wallet']:.0f}")
        reply = await self._say(
            event,
            f"他刚给你转了 {val:.0f} 块。写一句你的反应，1-2 句，别报数字、别道谢得太正经。",
        )
        if reply:
            yield event.plain_result(reply)

    @filter.command("穿")
    async def wear(self, event: AstrMessageEvent, name: str = ""):
        if not self._allowed(event.unified_msg_origin):
            return
        umo = event.unified_msg_origin
        want = (name or "").strip().lower()
        if not want:
            yield event.plain_result("穿哪件？/衣柜 看看。")
            return
        info = self._state(umo)
        self._shop_tick(umo, info)
        items = list(info.get("wardrobe") or []) + list(info.get("bag") or [])
        target = next((it for it in items if want in str(it.get("name", "")).lower()), None)
        if target is None:
            target = next((it for it in items if want in str(it.get("tags", "")).lower()), None)
        if target is None:
            yield event.plain_result(f"衣柜里没有「{name}」。/衣柜 看看有什么。")
            return
        self._put_on_item(info, target)
        info["bag"] = [x for x in (info.get("bag") or []) if x is not target]
        self._note(info, f"她换上了{target['name']}")
        self._save(umo, info)
        reply = await self._say(
            event,
            f"你换上了{target['name']}（{target.get('detail', '')}）。写你换好以后的样子和一句对他说的话，2-4 句。",
        )
        if reply:
            await event.send(MessageChain().message(reply))
            event.stop_event()
        else:
            yield event.plain_result(f"换上了：{target['name']}。")

    async def terminate(self):
        tasks = list(self._weather_tasks.values())
        if self._prep_task:
            tasks.append(self._prep_task)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._weather_tasks.clear()
        self._prep_task = None
