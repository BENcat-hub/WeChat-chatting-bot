"""更多说明见学习包 README。"""

from __future__ import annotations

import re

try:
    from .scene_v2 import CLOTHES, WARDROBE_ACT
except Exception:  # noqa: BLE001  插件被当顶层模块加载时的退路
    try:
        from scene_v2 import CLOTHES, WARDROBE_ACT  # type: ignore
    except Exception:  # noqa: BLE001
        import importlib.util as _iu
        import pathlib as _pl

        _sp = _iu.spec_from_file_location(
            "astrbot_plugin_purge_scene_v2", _pl.Path(__file__).resolve().parent / "scene_v2.py"
        )
        _sm = _iu.module_from_spec(_sp)
        _sp.loader.exec_module(_sm)
        CLOTHES, WARDROBE_ACT = _sm.CLOTHES, _sm.WARDROBE_ACT



DAILY = "daily"
FLIRT = "flirt"
EXPLICIT = "explicit"



I_DAILY = "daily_task"          
I_TALK = "daily_talk"           
I_MEMORY = "memory_intimate"    
I_TEASE = "tease"               
STOP = re.compile(
    r"(今天(就)?不了|不要了|够了|停下|停一下|先停|歇一会|歇一下|休息|"
    r"太累|累坏|累了|不想了|到此为止|睡觉吧|不做了)"
)


AFTER_SEX_CUE = re.compile(
    r"(走路还(酸|软|疼)|腰还(酸|软|疼)|腿还(软|发抖)|还(软|酸)着|"
    r"站不稳|坐不下去|嗓子(都)?哑|叫得|声音都哑|"
    r"弄(那么|这么)晚|弄到几点|折腾到几点)"
)


I_EXPLICIT = "explicit"         
I_POSE = "pose_change"          
I_META = "meta"                 
I_WARDROBE = "wardrobe"         

ALL_INTENTS = (I_DAILY, I_TALK, I_MEMORY, I_TEASE, I_EXPLICIT, I_POSE, I_META, I_WARDROBE)




META = re.compile(
    r"(写(一|个|段|篇|章)|小说|正文|情节|剧本|故事|字数|扩写|续写|润色|"
    r"帮我|帮忙|替我|查一下|搜一下|搜索|打开|运行|执行|安装|下载|发我|"
    r"改一下|改成|写个|截图|定时|提醒我|记一下|翻译|总结|报错|命令|脚本|"
    r"文件|表格|邮件|会议|日程|"
    r"设定|人设|你是(谁|什么))"
)



DAILY_TASK = re.compile(
    r"(倒(一?杯|点|瓶)?水|倒水|接水|端水|拿水|递水|"
    r"我(先去|去|得去|要去|该去)(倒|拿|端|接|洗|做|收|买|取|扔|关|开|换|上|睡)|"
    r"喝水|喝了?口水|吃饭|吃点东西|盛饭|洗碗|做饭|煮[^。！？\n]{0,3}面|点外卖|买菜|"
    r"洗个?澡|冲个?澡|泡澡|换(个|件|身)?衣服|收拾|打扫|开门|关门|"
    r"拿快递|取快递|上个厕所|去趟|出去一下|先忙|忙完|"
    r"接个?电话|打个?电话|回个?(电话|消息|微信)|接个?电话|发个?消息|"
    r"回公司|出差|去医院|看医生|拿药|买药|"
    r"出门|上班|下班|上课|下课|开会|加班|回(家|来|去)|到了|在路上|堵车|"
    r"困了|睡了|晚安|早安|早上好|中午|晚上|几点了|"
    r"(?:今天|明天|后天|昨天|周[一二三四五六日天]|星期[一二三四五六日天])"
    r"[^。！？\n]{0,6}(?:去|来|有|要|得|上|下|回|见|约|忙|开|放|休)|"
    r"天气|下雨|下雪|冷|热|饿|饱|"
    r"好吃|好喝|烫|凉|咸|淡|甜|辣)"
)


MEMORY_CUE = re.compile(
    r"(昨晚|昨儿|昨天|上次|刚才|刚刚|那晚|那一次|前天|今早|今天早上|午睡|"
    r"梦里|做梦|上回|前几天|你(还)?记得|以前|之前)"
)


INTIMACY_MEM = re.compile(
    r"(辛苦|累坏|累着|累成|没睡好|没睡够|腿软|腰酸|嗓子哑|声音都|"
    r"要了我|弄了|折腾|做了几次|多少次|忍了多久|憋了多久|"
    r"舒服|舒服死|爽|去了几次|射了|弄疼|太用力|把我|"
    r"那个|那次|那晚的事|床上|那件事|"
    r"弄(那么|这么)|弄到|折腾到|还(软|酸|疼)|走路还|腰还|腿还|"
    r"叫得|声音都|嗓子)"
)


SEX_STRONG = re.compile(
    r"(做爱|爱爱|性爱|要我|睡你|上你|干你|操你|"
    r"插进|插进来|插进去|插到底|顶进|顶到|抽送|抽插|"
    r"射精|射在|射进|射满|内射|灌满|"
    r"口交|口活|舔我|含住|含着|吞下|深喉|张嘴|张开嘴|吐出来|咽下去|"
    r"阴[茎道蒂唇]|肉棒|鸡巴|阴茎|龟头|小穴|穴口|乳头|奶头|"
    r"后庭|肛门|屁眼|后穴|"
    r"全裸|一丝不挂|光着身子|脱光|脱了|脱掉|裸着|"
    r"高潮|去了|要到了|不行了|泄了|"
    r"硬了|湿了|硬得|湿得|勃起|"
    r"里面|好紧|塞满|填满|磨得|撑着|胀|发烫|热得|"
    r"爽死|要命|受不了|不行了|"
    r"丝袜|黑丝|白丝|吊带|蕾丝|内裤|胸罩|情趣内衣)"
)


POSE = re.compile(
    r"(翻(个|过|身)|转(个|过)身|趴(好|下|着)|跪(好|下|起来|着)|"
    r"躺(下|好|平|着)|坐(起来|上来|下去|好)|站(起来|好|直)|"
    r"跨(上来|过去|坐)|爬(上来|过去|到)|"
    r"换个?(姿势|位置|地方)|换到|去(床上|沙发上|浴室|窗边|桌上)|"
    r"把腿[^。！？\n]{0,6}(抬|张|分|架|并)|张开腿|分开腿|腿(再)?张|"
    r"撅起来|翘起来|抬高点|压低点|自己动|你(自)?己动)"
)


TEASE = re.compile(
    r"(不让(我)?(看|摸|碰)|给不给我|想不想|要不要|"
    r"这么好看|真好看|好可爱|好漂亮|真漂亮|好乖|真乖|"
    r"怎么这么|是不是(想|要|被)|"
    r"看我(怎么|待会)|等我(怎么)|待会(再)?收拾|"
    r"求我|叫(我)?(一声|哥哥|名字)|叫出来|"
    r"别(忍着|憋着|躲)|忍(着|得住)|"
    r"偷偷|悄悄|瞄|盯着|看够|摸够|"
    r"亲一下|亲亲|再亲|抱一下|抱抱|再抱|抱一会|抱会儿|摸一下|蹭一下|"
    r"在等我|等我呢|还没睡|不睡|"
    r"还想要|想不想要|要不要我|想要我|睡前|睡之前|睡觉之前|"
    r"想你|想我|想不想我)"
)


BODY_MOVE = re.compile(
    r"(摸|揉|捏|掐|拍|蹭|磨|顶|插入|插进|进去|进出|抽出|拔出|抽送|"
    r"含|舔|吸|吮|咬|亲|吻|抱|搂|压|按|"
    r"抬|分|掰|脱|解|褪|撩|掀|夹|握|撸|套弄|动|摇|扭|挺|迎|"
    r"骑|坐|趴|跪|躺|翻|转|爬|缠|勾|贴|碰|探|伸|灌|"
    r"湿|硬|涨|抖|缩)"
)


LOOK_ONLY = re.compile(
    r"(看着你|看看你|看你的脸|再看会儿|再待会儿|"
    r"好看|可爱|漂亮|真美|乖|厉害)"
)


SOFT_AFFECTION = re.compile(
    r"(想你|想我|想不想我|抱一下|抱抱|再抱|抱一会|抱会儿|亲一下|亲亲|再亲|摸一下|蹭一下)"
)
ORDER_WORDS = re.compile(
    r"(过来|过来吧|到我这|张嘴|把嘴张开|躺下|躺好|趴好|趴下|转过去|转过身|"
    r"自己动|你动|脱了|脱掉|别动|别停|继续|跪下|跪好|坐上来|跨上来|抬头|看着我|"
    r"把腿|腿张开|张开腿|再深|深一点|用力|快点|慢点|轻点)"
)
PURE_ACK = re.compile(
    r"^(嗯+|哦+|啊+|呃+|行|好|是|对|继续|别停|再来|快点|慢点|轻点|重点|"
    r"舒服|喜欢|还要|不够|别)?[\s，。！？~…、,.!?]*$"
)






BEHAVIOR = {
    I_META: {"reply": "agent", "beat": None, "hint": ""},
    I_DAILY: {"reply": "agent", "beat": None,
              "hint": "他就是随口说一件日常的事。正常接话，不要往身上引，也不要突然进场景。"},
    I_TALK: {"reply": "agent", "beat": None, "hint": ""},
    I_MEMORY: {"reply": "roleplay", "beat": "memory",
               "hint": ""},
    I_TEASE: {"reply": "roleplay", "beat": "flirt", "hint": ""},
    I_EXPLICIT: {"reply": "roleplay", "beat": "auto", "hint": ""},
    I_POSE: {"reply": "roleplay", "beat": "auto", "hint": ""},
    I_WARDROBE: {"reply": "agent", "beat": None,
                 "hint": "他在让你换衣服。先应这一声（换上了/正在换），再写一两句换好之后的样子——"
                         "布料的触感、哪里勒着、哪里露出来。不要直接进床戏，他只是让你换件衣服。"},
}


RISK = {I_DAILY: 0, I_TALK: 0, I_META: 0, I_WARDROBE: 0, I_MEMORY: 1, I_TEASE: 2, I_POSE: 3, I_EXPLICIT: 4}


def next_scene(scene: str, intent: str, strikes: int = 0) -> tuple[str, int]:
    """更多说明见学习包 README。"""
    r = RISK.get(intent, 0)
    if r >= 3:
        return EXPLICIT, 0
    if r == 2:
        return (EXPLICIT if scene == EXPLICIT else FLIRT), 0
    if r == 1:  
        return (EXPLICIT if scene == EXPLICIT else FLIRT), 0
    
    if scene == DAILY:
        return DAILY, 0
    strikes += 1
    if strikes >= 2:
        return DAILY, 0
    return scene, strikes





_HIS = re.compile(r"(我(把|的)?(裤子|衬衫|衣服|外套|内裤|鞋|袜子|皮带|领带))")


def who_is_acting(clause: str) -> str:
    """更多说明见学习包 README。"""
    if _HIS.search(clause):
        return "him"
    if re.search(r"[你她]", clause):
        return "her"
    return "unknown"





ROLEPLAY_INTENTS = frozenset({I_MEMORY, I_TEASE, I_EXPLICIT, I_POSE})


def recent_weight(recent=None) -> float:
    """更多说明见学习包 README。"""
    if not recent:
        return 0.0
    tail = list(recent)[:5]
    hit = sum(1 for x in tail if x in ROLEPLAY_INTENTS)
    return hit / max(1, len(tail))


def classify(
    text: str,
    *,
    scene: str = DAILY,
    age: float = 1e9,
    arousal: float = 0.0,
    strikes: int = 0,
    recent=None,
) -> dict:
    """判一句话的意图。

    age 是距上一次亲密场景的秒数（越大越"冷"）。
    """
    raw = (text or "").strip()
    body = re.sub(r"^/\S+\s*", "", raw)
    bare = re.sub(r"[\s，。！？~…、,.!?：:；;（）()\"'“”‘’]", "", body)
    rw = recent_weight(recent)

    def out(intent: str, why: str, conf: float = 0.9) -> dict:
        beh = BEHAVIOR.get(intent, BEHAVIOR[I_TALK])
        new_scene, new_strikes = next_scene(scene, intent, strikes)
        return {
            "intent": intent,
            "scene": new_scene,
            "strikes": new_strikes,
            "conf": conf,
            "why": why,
            "reply": beh["reply"],
            "beat": beh["beat"],
            "hint": beh["hint"],
        }

    if not bare:
        return out(I_TALK, "空句", 0.5)

    
    if META.search(body):
        return out(I_META, "meta", 0.95)
    if len(bare) > 60 and not SEX_STRONG.search(body):
        return out(I_TALK, "长句且无性内容", 0.7)

    
    if WARDROBE_ACT.search(body) and CLOTHES.search(body):
        return out(I_WARDROBE, "换装请求", 0.92)

    
    if SEX_STRONG.search(body):
        
        if MEMORY_CUE.search(body) and age > 1800:
            return out(I_MEMORY, "回忆 + 性内容", 0.85)
        return out(I_POSE if POSE.search(body) and scene == EXPLICIT else I_EXPLICIT,
                   "性内容", 0.95)

    
    if POSE.search(body) and (scene in (FLIRT, EXPLICIT) or age < 3600):
        return out(I_POSE, "换姿势", 0.8)

    
    if MEMORY_CUE.search(body) and INTIMACY_MEM.search(body):
        return out(I_MEMORY, "时间指代 + 亲密暗示", 0.9)
    if AFTER_SEX_CUE.search(body):
        return out(I_MEMORY, "事后才会说的话", 0.85)
    if False:
        return out(I_MEMORY, "时间指代 + 亲密暗示", 0.9)

    
    if TEASE.search(body):
        
        
        if rw <= 0.2 and DAILY_TASK.search(body):
            return out(I_TALK, "逗，但氛围是日常", 0.6)
        
        
        if rw <= 0.2 and SOFT_AFFECTION.search(body) and not SEX_STRONG.search(body):
            return out(I_TALK, "想你，但氛围是日常", 0.6)
        return out(I_TEASE, "逗", 0.85)

    
    if DAILY_TASK.search(body):
        return out(I_DAILY, "日常事务", 0.9)

    
    if STOP.search(body):
        return out(I_DAILY, "明确的收场", 0.85)

    
    
    
    if scene == EXPLICIT and len(bare) <= 12:
        ordered = bool(ORDER_WORDS.search(body))
        
        
        if re.search(r"(呢|吗)$", bare) and not ordered:
            return out(I_TALK, "问句，不是指令", 0.6)
        
        if rw <= 0.2 and not ordered:
            return out(I_TALK, "短句，但氛围已经散了", 0.5)
        return out(I_EXPLICIT, "场景内短句", 0.75)

    
    if PURE_ACK.match(body):
        if scene in (FLIRT, EXPLICIT):
            return out(I_EXPLICIT, "纯应答 + 场景内", 0.85)
        return out(I_TALK, "纯应答 + 场景外", 0.6)

    
    if re.search(r"(再来一次|还能(再)?来|还要(不要)?)", body) and scene in (FLIRT, EXPLICIT):
        return out(I_EXPLICIT, "要再来一次 + 场景内", 0.8)

    
    if BODY_MOVE.search(body) and scene in (FLIRT, EXPLICIT) and age < 3600:
        return out(I_EXPLICIT, "身体动作 + 场景内", 0.75)
    if LOOK_ONLY.search(body) and not BODY_MOVE.search(body):
        return out(I_TALK, "只在看/夸", 0.8)
    return out(I_TALK, "默认闲聊", 0.6)




CLASSIFY_SYSTEM = """你在判断一句话在整段对话里是什么作用。只输出一个词。

选项：
  日常事务  —— 说的是吃喝、出门、上课、作息这类具体的事
  闲聊      —— 普通聊天，没有身体意味
  回忆      —— 提到过去某个时候的事（昨晚/上次/刚才），而且和两个人的亲密有关
  逗        —— 在撩她、夸她、故意不让她看或摸
  露骨      —— 正在说身体、说做，或者直接要
  换姿势    —— 让她或他自己换一个姿势、换一个位置
  换装      —— 让她穿上一件具体的衣服、鞋子、首饰

判不准就输出「闲聊」。只输出选项里那两三个字，不要解释。"""


def parse_model_answer(raw: str) -> str:
    """把小模型的自由文本收成一个 intent。"""
    t = (raw or "").strip()
    for key, intent in (
        ("日常事务", I_DAILY), ("日常", I_DAILY),
        ("回忆", I_MEMORY),
        ("逗", I_TEASE),
        ("换姿势", I_POSE), ("姿势", I_POSE),
        ("换装", I_WARDROBE),
        ("露骨", I_EXPLICIT),
        ("闲聊", I_TALK),
    ):
        if key in t:
            return intent
    return I_TALK
