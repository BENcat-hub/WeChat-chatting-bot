"""Read one exact appointment time in the product's Asia/Shanghai civil calendar."""
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import re
from zoneinfo import ZoneInfo

SHANGHAI = ZoneInfo("Asia/Shanghai")
_DAY = {
    "今天": (0, ""), "今晚": (0, "晚上"), "明天": (1, ""),
    "明晚": (1, "晚上"), "后天": (2, ""),
}
_WDAY = {c: i for i, c in enumerate("一二三四五六日")} | {"天": 6}
_WEEK = {"本": 0, "这": 0, "下": 1, "下个": 1, "下下": 2, "下下个": 2}
_NUM = dict(zip("零一二三四五六七八九", range(10))) | {"〇": 0, "两": 2}
_DIGITS = "零〇一二两三四五六七八九十"
_WEEKDAY = "[一二三四五六日天末0-9]"
_PERIODS = "凌晨|午夜|深夜|夜里|夜间|晚上|傍晚|下午|中午|上午|早上|清晨"



_DATE_CUE = re.compile(
    rf"(?<![0-9])(?:[0-9]+[-/][0-9]+[-/][0-9]+|[0-9]{{4,}}\.[0-9]+\.[0-9]+|[0-9]{{4,}}[-/][0-9]+|"
    rf"[0-9]{{1,2}}/[0-9]{{1,2}}(?![0-9/])|"
    rf"[0-9]+年(?:[0-9]+月(?:[0-9]+[日号]?)?)?|[0-9]+月(?:[0-9]+[日号]?)?)|"
    rf"(?:(?<![本这上下每第个])[本这上下每第个]+(?:周|星期|礼拜){_WEEKDAY}?|(?:周|星期|礼拜){_WEEKDAY})|"
    r"(?:(?<![本这上下])[本这上下]+个?月(?:[0-9]+[日号]?)?|月[初中底]|去[年]|[今明后前]年|次年|"
    r"(?<!大)大*后天|今[天晚早日]|明[天晚早日]|(?<!大)大*前天|昨[天晚]|后日|次日|每天|每日|隔天)"
)
_WEEK_EXACT = re.compile(r"(?:(本|这|下(?:下)?(?:个)?))?(?:周|星期)([一二三四五六日天])")
_ISO = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")
_CN_DATE = re.compile(r"(?:([0-9]{4})年)?([0-9]{1,2})月([0-9]{1,2})[日号]")
_CLOCK = re.compile(
    rf"(?:(?P<period>{_PERIODS})\s*)?(?<![0-9{_DIGITS}])(?P<hour>[0-9]+|[{_DIGITS}]+)\s*"
    rf"(?:[:：](?P<colon>[0-9]*)|点(?:\s*(?P<spoken>半|[0-9]+分?|[{_DIGITS}]+分))?)"
)
_ONLY_PERIOD = re.compile(rf"(?:^|[，,。；;])\s*(?:{_PERIODS})(?!好)")
_RETURN = re.compile(r"(?:等|待)我(?:回家|回来|到家)")
_APPROX = re.compile(
    rf"^[\s，,]*(?:左右|上下|之后|之前|以后|以前|前后|过后|或(?:者)?|要么|"
    rf"[-+–—~～至到/或、]\s*(?:(?:{_PERIODS})\s*)?[0-9{_DIGITS}]+"
    r"(?=$|[\s，,。！？；;点时:：]|之间)|"
    r"(?:a\.?m\.?|p\.?m\.?|UTC|GMT|PST|PDT|EST|EDT|JST|Z)\b|"
    r"(?:美[东中西]|洛杉矶|纽约|东京|伦敦|当地)时间)", re.IGNORECASE
)
_UNCERTAIN_PRE = re.compile(r"(?:不是|不要定|不定|别定|不要约|不约|别约|不改到|别改|如果|假如|要么|大概|可能)[^，,。；;]{0,5}$")
_SEPARATORS = " \t\r\n。.!！,，;；"
_FORMAT = str.maketrans("０１２３４５６７８９：／－", "0123456789:/-")


@dataclass(frozen=True)
class Schedule:
    trigger: str = ""
    due: float = 0.0
    issue: str = ""


def _cn_number(value: str, *, minute: bool = False) -> int:
    if value.isascii():
        return int(value) if re.fullmatch(r"[0-9]{1,2}", value) else -1
    if value in _NUM:
        return _NUM[value]
    if minute and len(value) == 2 and value[0] in "零〇" and value[1] in _NUM:
        return _NUM[value[1]]
    left, sep, right = value.partition("十")
    if not sep or (left and left not in "一二三四五六七八九") or (right and right not in "一二三四五六七八九"):
        return -1
    return (_NUM[left] if left else 1) * 10 + (_NUM[right] if right else 0)


def _day(text: str, today: date) -> tuple[date, str]:
    if text in _DAY:
        delta, period = _DAY[text]
        return today + timedelta(days=delta), period
    if m := _WEEK_EXACT.fullmatch(text):
        prefix, weekday = m.groups()
        delta = _WDAY[weekday] - today.weekday()
        return today + timedelta(days=delta % 7 if not prefix else delta + 7 * _WEEK[prefix]), ""
    if m := _ISO.fullmatch(text):
        return date(*(int(x) for x in m.groups())), ""
    if m := _CN_DATE.fullmatch(text):
        year, month, day = m.groups()
        return date(int(year) if year else today.year, int(month), int(day)), ""
    raise ValueError("unrecognized calendar date")


def _clock(match: re.Match, implied: str) -> tuple[int, int]:
    explicit, hour, colon, spoken = match.group("period", "hour", "colon", "spoken")
    if implied and explicit and implied != explicit:
        raise ValueError("contradictory period")
    period = explicit or implied
    if colon is not None and (len(colon) != 2 or not hour.isascii()):
        raise ValueError("write an exact H:MM")
    h = _cn_number(hour)
    m = (int(colon) if colon is not None else 30 if spoken == "半"
         else _cn_number(spoken.removesuffix("分"), minute=True) if spoken else 0)
    if not 0 <= h < 24 or not 0 <= m < 60:
        raise ValueError("clock out of range")
    if period in ("下午", "晚上", "傍晚") and 1 <= h <= 11:
        h += 12
    if period == "中午" and h == 1:
        h = 13
    windows = {
        "凌晨": (0, 5), "午夜": (0, 2), "清晨": (4, 8), "早上": (5, 11), "上午": (1, 11),
        "中午": (11, 13), "下午": (12, 18), "傍晚": (17, 20), "晚上": (17, 23),
        "深夜": (21, 23), "夜里": (21, 23), "夜间": (21, 23),
    }
    if period and not windows[period][0] <= h <= windows[period][1]:
        raise ValueError("incompatible hour and period")
    return h, m


def parse(text: str, now: float, *, whole: bool = False) -> Schedule:
    if len(text) > 16000:
        return Schedule(issue="invalid")
    text = text.translate(_FORMAT).strip(_SEPARATORS)
    dates = [m for m in _DATE_CUE.finditer(text)
             if not (re.fullmatch(r"[0-9]{1,2}/[0-9]{1,2}", m[0])
                     and re.match(r"^\s*(?:杯|份|碗|个|公斤|升)", text[m.end():]))]
    if len(dates) > 1:
        return Schedule(issue="ambiguous")
    day = dates[0] if dates else None
    returns = list(_RETURN.finditer(text))
    
    
    masked = list(text)
    if day:
        masked[day.start():day.end()] = " " * len(day[0])
    clocks = []
    for clock in _CLOCK.finditer("".join(masked)):
        near_date = day and day.end() <= clock.start() and not text[day.end():clock.start()].strip()
        bare_quantity = (clock["hour"] in ("一", "两") and clock["period"] is None and
                         clock["colon"] is None and clock["spoken"] is None and not near_date)
        if bare_quantity and not whole and clock.start() and text[clock.start()-1] not in _SEPARATORS:
            continue  
        if bare_quantity and not whole and text[clock.end():].startswith("点"):
            continue
        clocks.append(clock)
        if len(clocks) > 1:
            return Schedule(issue="ambiguous")
    if returns:
        before = text[:returns[0].start()]
        if (len(returns) != 1 or dates or clocks or _ONLY_PERIOD.search(text)
                or re.search(r"(?:不|别|不要|别再|不用|无需|不必|另等)\s*$", before)
                or _UNCERTAIN_PRE.search(before)
                or re.search(r"(?:或(?:者)?|要么)\s*(?:等|待)[我你她他]", text)
                or whole and returns[0].span() != (0, len(text))):
            return Schedule(issue="ambiguous")
        return Schedule("return")
    if not dates and not clocks:
        return Schedule(issue="incomplete" if whole or _ONLY_PERIOD.search(text) else "")
    if not clocks:
        return Schedule(issue="incomplete")
    clock = clocks[0]
    if day and (day.end() > clock.start() or text[day.end():clock.start()].strip()):
        return Schedule(issue="ambiguous")
    begin = day.start() if day else clock.start()
    tail = text[clock.end():]
    before = text[:begin].rsplit("。", 1)[-1]
    if (whole and (begin or tail) or _APPROX.match(tail) or
            re.match(r"^\s*[:：][0-9]", tail) or re.match(r"^\.[0-9]", tail) or
            re.search(rf"(?:{_PERIODS})\s*$", before) or _UNCERTAIN_PRE.search(before)):
        return Schedule(issue="ambiguous")
    spoken = clock["spoken"]
    if (clock["colon"] is None and spoken is None and
            re.match(rf"^[{_DIGITS}]", tail) and not tail.startswith("一起")):
        return Schedule(issue="incomplete")
    if spoken and spoken.isascii() and re.match(r"^[份杯碗个件次]", tail):
        return Schedule(issue="ambiguous")
    try:
        here = datetime.fromtimestamp(now, SHANGHAI)
        target, period = _day(day[0], here.date()) if day else (here.date(), "")
        hour, minute = _clock(clock, period)
        stamp = datetime(target.year, target.month, target.day, hour, minute, tzinfo=SHANGHAI).timestamp()
    except (OverflowError, ValueError, OSError):
        return Schedule(issue="invalid")
    return Schedule("time", stamp) if stamp > now else Schedule(issue="past")
