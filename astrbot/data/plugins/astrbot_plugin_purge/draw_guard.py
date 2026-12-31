"""更多说明见学习包 README。"""

from __future__ import annotations

import re


NUDE_UPPER = re.compile(
    r"\b(?:bare breasts|topless|nipples|areolae|breasts out|no bra|exposed breasts)\b",
    re.I,
)
COVER_UPPER = re.compile(
    r"\((?:chest )?covered:[\d.]+\)|\(wearing dress:[\d.]+\)|\bchest covered\b|\bwearing dress\b",
    re.I,
)


CHEST_OUT = re.compile(
    r"(?:露出|露着|掏出|拿出|挺出)[^。！？\n]{0,3}(?:胸|乳房|奶子|乳头)"
    r"|(?:胸|胸口|乳房|奶子)[^。！？\n]{0,4}(?:露|掏|拿|挺)出"
    
    r"|(?:上衣|衬衫|衣襟)[^。！？\n]{0,4}(?:完全)?敞开[^。！？\n]{0,6}(?:胸|乳|裸|没穿|空的)"
    r"|(?:胸|乳)[^。！？\n]{0,6}(?:敞开|敞着)",
    re.I,
)



CHEST_NEG = re.compile(
    r"(?:没|没有|没再|别|不要|不用|不许|不准|遮住|挡住|护着|盖着)[^。！？\n]{0,4}(?:露|掏|拿|挺|敞开)",
    re.I,
)
CHEST_OBJ = re.compile(
    r"(?:胸|胸口|胸前)[^。！？\n]{0,2}(?:的)?(?:项链|吊坠|胸针|领带|领结|锁骨|别针|挂饰|纹身|衣领|蕾丝)",
    re.I,
)

_SENT_SPLIT = re.compile(r"[，,。；;！!？?\n]")


def _sentence_at(text: str, pos: int) -> str:
    """取 pos 所在的那一句（按中文标点/换行切）。"""
    start = 0
    for m in _SENT_SPLIT.finditer(text):
        if m.start() >= pos:
            return text[start:m.start()]
        start = m.end()
    return text[start:]


def chest_exposed(body: str) -> bool:
    """更多说明见学习包 README。"""
    
    
    
    
    for m in CHEST_OUT.finditer(body or ""):
        sent = _sentence_at(body, m.start())
        if CHEST_NEG.search(sent) or CHEST_OBJ.search(sent):
            continue
        return True
    return False



UPPER_GARMENT = re.compile(
    r"\b(?:white shirt|blouse|shirt|camisole|sweater|hoodie|cardigan|sailor collar|"
    r"uniform top|nurse top|bra|brassiere|lingerie top)\b",
    re.I,
)


SHOTS = (
    ("close-up", re.compile(r"\bclose[- ]?up\b|\bcloseup\b", re.I)),
    ("full body", re.compile(r"\bfull body\b", re.I)),
    ("cowboy shot", re.compile(r"\bcowboy shot\b", re.I)),
    ("medium shot", re.compile(r"\bmedium shot\b", re.I)),
    ("upper body", re.compile(r"\bupper body\b", re.I)),
)
ANGLE = re.compile(r"\bfrom (?:side|above|behind|below|front)\b|\bfront view\b|\bpov\b", re.I)


POSE_GROUPS = (
    ("cowgirl", re.compile(r"\b(?:cowgirl|girl on top|straddling him|riding)\b", re.I)),
    
    ("missionary", re.compile(r"\bmissionary(?: position)?\b", re.I)),
    ("standing", re.compile(r"\b(?:standing sex|both standing|upright)\b", re.I)),
    ("doggy", re.compile(r"\b(?:doggystyle|from behind|on all fours|hands and knees|piledriver)\b", re.I)),
)




BODY_LIE = re.compile(
    r"侧(?:着)?(?:身子?|躺|卧)|侧躺|仰躺|仰面|躺在|躺着")

BODY_PRONE = re.compile(r"趴(?:在|着|下)")

BODY_SIDE = re.compile(r"侧(?:着)?(?:身子?|躺|卧)|侧躺|侧身")
BODY_TOP = re.compile(
    r"骑在(?:他|你)身上|坐在(?:他|你)身上|坐上去|跨坐|自己动着腰|自己扭|在上面(?:动|晃)")




POS_LIE_PHRASES = (
    "cowgirl position", "girl on top", "straddling him", "on all fours",
    "doggystyle", "hands and knees", "riding",
)

POS_TOP_PHRASES = ("cowgirl position", "girl on top", "straddling him", "riding")
POS_FLAT_PHRASES = ("lying on back", "lying on stomach", "lying on side")






ACT_POSITION_CN = {
    "missionary": "躺着",
    "cowgirl": "骑在上面",
    "reverse_cowgirl": "骑在上面",
    "from_behind": "背对着",
    "spooning": "侧躺着",
    "fellatio": "跪着",
    "cunnilingus": "躺着",
    "standing": "站着",
}

POS_TAGS = {
    "跪着": (
        "kneeling, on knees",
        (
            "girl sitting on bed", "sitting on bed", "sitting on the bed",
            "lying on back", "lying down", "on her back",
            "lying on stomach", "prone", "on all fours", "standing",
        ),
    ),
    "躺着": (
        "lying on back",
        (
            "girl sitting on bed", "sitting on bed", "sitting on the bed",
            "legs extended", "girl kneeling", "kneeling", "on knees",
            "standing", "on all fours", "lying on side", "on her side",
        ),
    ),
    "侧躺着": (
        "lying on side, on her side",
        (
            "girl sitting on bed", "sitting on bed", "sitting on the bed",
            "legs extended", "lying on back", "girl kneeling", "kneeling",
            "on knees", "standing", "on all fours", "lying on stomach", "prone",
        ),
    ),
    "趴在床上": (
        "lying on stomach, prone",
        (
            "girl sitting on bed", "sitting on bed", "sitting on the bed",
            "legs extended", "lying on back", "girl kneeling", "kneeling",
            "on knees", "standing",
        ),
    ),
    "骑在上面": (
        "girl on top, straddling, cowgirl position",
        (
            "girl sitting on bed", "legs extended", "lying on back",
            "lying down", "on her back", "girl kneeling", "kneeling",
            "on knees", "lying on stomach", "prone", "standing",
            "lying on side", "on her side",
        ),
    ),
    "坐着": (
        "sitting",
        (
            "lying on back", "lying down", "on her back", "girl kneeling",
            "kneeling", "on knees", "lying on stomach", "prone", "standing",
        ),
    ),
    "站着": (
        "standing",
        (
            "girl sitting on bed", "sitting on bed", "sitting on the bed",
            "legs extended", "lying on back", "lying down", "on her back",
            "girl kneeling", "kneeling", "on knees", "lying on stomach", "prone",
        ),
    ),
}


def _bare_tag(piece: str) -> str:
    """去掉括号与权重：(lying on back:1.2) → lying on back。"""
    out = piece.strip().strip("()[]{} ")
    out = re.sub(r":\s*[\d.]+$", "", out)
    return out.strip().lower()


def strip_pose_phrases(text: str, phrases) -> tuple[str, int]:
    """更多说明见学习包 README。"""
    kept: list[str] = []
    removed = 0
    
    
    patterns = [
        re.compile(r"\b" + r"\s+".join(map(re.escape, ph.split())) + r"\b", re.I)
        for ph in phrases if str(ph).strip()
    ]
    for piece in _split(text):
        bare = _bare_tag(piece)
        if bare.startswith("male ") or bare.startswith("1boy"):
            kept.append(piece)
            continue
        if any(pat.search(bare) for pat in patterns):
            removed += 1
            continue
        kept.append(piece)
    return _join(kept), removed


def position_tags(position: str) -> tuple[str, tuple[str, ...]]:
    """体位 → （要补的英文姿势，要剥的冲突短语）。认不出就返回空，不动提示词。"""
    key = str(position or "").strip()
    key = ACT_POSITION_CN.get(key, key)
    spec = POS_TAGS.get(key)
    if not spec:
        return "", ()
    fill, conflicts = spec
    extra = list(conflicts)
    if key != "骑在上面":
        extra += ["girl on top", "cowgirl position", "straddling"]
    if key not in ("躺着", "侧躺着"):
        extra += ["missionary position"]
    return fill, tuple(dict.fromkeys(extra))


SKIRT_UP = re.compile(r"\bskirt lifted\b|\bhem bunched\b|\bskirt around waist\b", re.I)
SKIRT_DOWN = re.compile(r"\bskirt pulled down\b|\bdress pulled down\b|\bdress around hips\b", re.I)


JACKET_WORDS = re.compile(r"外套|夹克|皮衣|大衣|风衣|开衫|jacket|coat", re.I)

JACKET_OFF = re.compile(
    r"(外套|夹克|皮衣|大衣|风衣|开衫)[^。！？\n]{0,6}"
    r"(脱了|脱掉|脱下|脱去|扔了|甩了|挂在|丢在|不见了|不在身上)|"
    r"(没|不)(穿|披)[^。！？\n]{0,3}(外套|夹克|大衣)"
)


SOLO_MALE = re.compile(
    r"\b(?:1boy|2boys|boy|boys|man|men|male|his hand|his hands|his arm|"
    r"penis\w*|cock|dick|testicles|semen|cum)\b",
    re.I,
)




SOLO_ACT = re.compile(
    r"\b(?:standing sex|penis in pussy|penetration|creampie|after sex|sex|"
    r"lifted|holding her up|against wall|male standing|male behind her|"
    r"fucked|fucking|riding)\b",
    re.I,
)


DANGLING_WEIGHT = re.compile(r"\(\s*[:：]?\s*[\d.]*\s*\)")


def _tidy(text: str) -> str:
    """更多说明见学习包 README。"""
    out = DANGLING_WEIGHT.sub("", text)
    out = re.sub(r",\s*,", ",", out)
    out = re.sub(r",\s*$", "", out.strip())
    return out


def _strip(body: str, pattern: re.Pattern) -> tuple[str, int]:
    """删掉匹配的 tag（连同一个逗号），返回 (新串, 删了几个)。"""
    n = 0

    def _repl(m: re.Match) -> str:
        nonlocal n
        n += 1
        return ""

    out = pattern.sub(_repl, body)
    return _tidy(out), n


def _split(body: str) -> list[str]:
    return [p.strip() for p in body.split(",") if p.strip()]


def _join(parts: list[str]) -> str:
    seen: set[str] = set()
    out: list[str] = []
    for p in parts:
        key = p.lower().rstrip(".")
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    return ", ".join(out)


DRESS_SLIPPED_DOWN = re.compile(
    r"(裙|睡裙|旗袍|连衣裙|外套|护士服|白裙)[^。！？\n]{0,6}(褪|滑|脱|拉|扯)[^。！？\n]{0,4}"
    r"(腰|臀|胸|肩|下面|臂弯|膝)"
)


def upper_covered(items: list[dict] | None, level: int, body: str = "") -> bool:
    """更多说明见学习包 README。"""
    slots = {str(x.get("slot")): str(x.get("state") or "on") for x in (items or [])}
    if slots:
        dress_state = slots.get("dress")
        if dress_state == "slipped":
            
            if DRESS_SLIPPED_DOWN.search(body or ""):
                return False
            return True
        if dress_state == "on":
            return True
        if slots.get("top") in ("on", "slipped") or slots.get("bra") in ("on", "slipped"):
            return True
        if slots.get("top") == "off" or slots.get("bra") == "off":
            return False
        
    if level >= 2:
        return False
    return True


def legs_covered(items: list[dict] | None) -> bool:
    for it in items or []:
        if str(it.get("slot")) == "legwear":
            return str(it.get("state") or "on") in ("on", "slipped") and bool(
                str(it.get("tags") or "").strip()
            )
    return False


_WORN_STRIP = re.compile(r"[()\[\]]")


def ensure_worn(tags: str, worn: str, limit: int = 26) -> tuple[str, list[str]]:
    """更多说明见学习包 README。"""
    if not worn:
        return tags, []
    pieces = [p.strip() for p in (tags or "").split(",") if p.strip()]
    
    
    have = {_WORN_STRIP.sub("", p).split(":")[0].strip().casefold() for p in pieces}
    added: list[str] = []
    limit = max(0, int(limit))
    for piece in (p.strip() for p in worn.split(",")):
        if len(added) >= limit:
            break
        
        
        if not piece:
            continue
        key = _WORN_STRIP.sub("", piece).split(":")[0].strip().casefold()
        if not key or key in have:
            continue
        pieces.append(piece)
        have.add(key)
        added.append(piece)
        if len(added) >= limit:
            break
    return ", ".join(pieces), added


def reconcile(
    tags: str,
    *,
    body: str = "",
    items: list[dict] | None = None,
    level: int = 0,
    act: str = "",
    outfit_tags: str = "",
    solo: bool = False,
    position: str = "",
    hint: str = "",
) -> tuple[str, list[str]]:
    """返回 (体检后的 tags, 改了什么)。每条改动都写进日志，方便回看是哪条规则在动手。"""
    notes: list[str] = []
    text = tags or ""

    
    covered = upper_covered(items, level, body)
    chest_out = bool(body) and chest_exposed(body)
    if covered and chest_out:
        
        text, n = _strip(text, COVER_UPPER)
        if n:
            notes.append(f"divwear:胸口已露去覆盖词({n})")
        if not NUDE_UPPER.search(text):
            text = f"{text}, bare breasts, nipples, (exposed breasts:1.2)"
            notes.append("divwear:胸口已露补 bare breasts")
    elif covered:
        text, n = _strip(text, NUDE_UPPER)
        if n:
            notes.append(f"divwear:上身有布(bare_tags-{n})")
        
    else:
        text, n = _strip(text, COVER_UPPER)
        if n:
            notes.append(f"divwear:上身空去掉覆盖词({n})")
        text, n = _strip(text, UPPER_GARMENT)
        if n:
            notes.append(f"divwear:上身空去掉上衣({n})")
        if not NUDE_UPPER.search(text) and level >= 2:
            text = f"{text}, topless"
            notes.append("divwear:补 topless")

    
    
    body_up = bool(body and re.search(r"(裙摆|下摆|裙子)[^。！？\n]{0,4}(掀|撩|推上|卷上|堆在?腰)", body))
    body_down = bool(body and re.search(r"(裙|睡裙)[^。！？\n]{0,4}(褪到|滑到|脱到)[^。！？\n]{0,4}(腰|臀|膝)", body))
    if body_up:
        text, n = _strip(text, SKIRT_DOWN)
        if n:
            notes.append("divwear:裙摆方向(剥 down)")
        if not SKIRT_UP.search(text):
            text = f"{text}, skirt lifted"
    elif body_down:
        text, n = _strip(text, SKIRT_UP)
        if n:
            notes.append("divwear:裙摆方向(剥 lifted)")
    elif items is not None:
        dress_state = next(
            (str(x.get("state") or "on") for x in items if str(x.get("slot")) == "dress"), ""
        )
        if dress_state in ("on", "slipped"):
            text, n1 = _strip(text, SKIRT_DOWN)
            if n1:
                notes.append("divwear:裙摆无方向指令(剥 down)")

    
    
    _jacket_off = bool(body) and bool(JACKET_OFF.search(body))
    worn = ", ".join(str(it.get("tags") or "") for it in items if it.get("state") != "off") if items else outfit_tags
    
    
    
    _outer_state = ""
    if items:
        for _it in items:
            _blob = f"{_it.get('cn') or ''} {_it.get('name') or ''} {_it.get('tags') or ''}"
            if JACKET_WORDS.search(_blob):
                _outer_state = str(_it.get("state") or "on")
                break
    _jacket_named = bool(body) and bool(re.search(
        r"(?:穿着|披着|套着|裹着|肩上|身上)[^。！？\n]{0,4}(?:外套|夹克|大衣|风衣|开衫)"
        r"|(?:外套|夹克|大衣|风衣|开衫)[^。！？\n]{0,4}(?:还在|没脱|挂着|披着|穿着)", body or ""))
    _worn_on = ", ".join(str(it.get("tags") or "") for it in items if it.get("state") == "on") if items else outfit_tags
    _keep_jacket = _jacket_named or bool(JACKET_WORDS.search(_worn_on))
    if _outer_state == "slipped" and not _jacket_named:
        _keep_jacket = False
    if _jacket_off or not _keep_jacket:
        text, n = _strip(text, re.compile(r"\b(?:jacket|coat|cardigan)\b", re.I))
        if n:
            notes.append(f"divwear:无关外套({n})" if not _jacket_off else f"divwear:外套已脱({n})")

    
    
    
    if re.search(r"his hand on her head|hand on her head", text, re.I):
        _head_ask = bool(body) and bool(re.search(
            r"(?:按|压|摁|扣|扶|抓)[^。！？\n]{0,3}(?:我的?|她的?)?(?:头|后脑|头发)"
            r"|(?:抓着|揪着|拽着|扯着)[^。！？\n]{0,3}(?:头发|发根|后颈)"
            r"|手[^。！？\n]{0,4}(?:压|按|扣)[^。！？\n]{0,3}(?:头|后脑|头顶)", body or ""))
        if not _head_ask:
            text, n = _strip(text, re.compile(r"\b(?:his hand on her head|hand on her head)\b,?\s*", re.I))
            if n:
                notes.append(f"divwear:剥未授权按头({n})")

    
    
    
    _night = re.compile(r"\b(?:pajamas?|sleepwear|nightgown|nightdress|camisole|babydoll|negligee)\b", re.I)
    if items and _night.search(text):
        _night_on = False
        for _it in items:
            if str(_it.get("state") or "on") not in ("on", "slipped"):
                continue
            _blob = f"{_it.get('cn') or ''} {_it.get('name') or ''} {_it.get('tags') or ''}"
            if _night.search(_blob):
                _night_on = True
                break
        if not _night_on:
            text, n = _strip(text, _night)
            if n:
                notes.append(f"divwear:身上没有睡衣({n})")

    
    
    
    _outer_on = any(
        str(_it.get("slot") or "") in ("dress", "top", "outer")
        and str(_it.get("state") or "on") in ("on", "slipped")
        for _it in (items or [])
    )
    if items and not _outer_on:
        text, n = _strip(text, re.compile(
            r"\b(?:half off|half undressed|clothes pulled down|clothes disheveled|"
            r"skirt pulled down|dress around hips|open front|unbuttoned)\b(?:[:：][\d.]+)?", re.I))
        if n:
            notes.append(f"divwear:只剩内衣去半脱({n})")

    
    parts = _split(text)
    hits = [(name, bool(pat.search(text))) for name, pat in SHOTS]
    on = [name for name, ok in hits if ok]
    
    
    
    _body = body or ""

    def _shot_wanted(pat: str) -> bool:
        for _m in re.finditer(pat, _body):
            _pre = _body[max(0, _m.start() - 6):_m.start()]
            if re.search(r"(?:不|别|不要|不用|不想|不许|不准)[^，。；！？\n]{0,4}$", _pre):
                continue
            return True
        return False

    want = ""
    if _shot_wanted(r"(?:特写|近景|凑近|低头看|拍下面|看得清)"):
        want = "close-up"
    elif _shot_wanted(r"(?:全身|整个人|从头到脚)"):
        want = "full body"
    elif hint and re.search(r"(?:特写|近景|凑近|局部|细节|贴脸|腿间|嘴|下面|下体|小穴|胸口)", hint):
        
        
        want = "close-up"
        notes.append("divwear:景别取自裁决理由")
    elif hint and re.search(r"(?:全身|整个人|全景)", hint):
        want = "full body"
    if want or len(on) > 1:
        if not want:
            
            first = {}
            for name, _ in SHOTS:
                m = next((p.search(text) for n, p in SHOTS if n == name), None)
                if m:
                    first[name] = m.start()
            want = min(first, key=first.get) if first else on[0]
        
        
        
        drop = [pat for name, pat in SHOTS if name in on and name != want]
        text = _join([
            piece for piece in _split(text)
            if not any(pat.fullmatch(_bare_tag(piece)) for pat in drop)
        ])
        if want not in on:
            text = _join([*_split(text), want])
        notes.append(f"divwear:机位收敛到 {want}")

    
    
    if want or on:
        want1 = want or on[0]
        text = re.sub(
            r"(?<!\()\b" + want1.replace("-", "[- ]?") + r"\b(?![\d)])",
            f"({want1}:1.3)",
            text,
            count=1,
            flags=re.I,
        )
        notes.append(f"divwear:机位加权 {want1}")

    
    
    if re.search(r"\bfrom side\b", text, re.I) and not re.search(r"\bside view\b", text, re.I):
        text = re.sub(r"\bfrom side\b", "(from side:1.2), side view", text, count=1, flags=re.I)
        notes.append("divwear:侧面补 side view")

    
    
    _views = []
    for _v in ("from below", "from above", "from behind", "from side"):
        _m = re.search(r"\b" + _v.replace(" ", r"\s+") + r"\b", text, re.I)
        if _m:
            _views.append((_m.start(), _v))
    if len(_views) > 1:
        _views.sort()
        _keep_view = ""
        if body:
            for _v, _pat in (
                ("from below", r"(仰拍|从下|下面|腿间里?看)"),
                ("from above", r"(俯拍|从上|上面看)"),
                ("from behind", r"(从后面|背后|后入|背对着)"),
                ("from side", r"(侧面|侧身|侧躺|旁边看)"),
            ):
                if re.search(_pat, body):
                    _keep_view = _v
                    break
        _keep_view = _keep_view or _views[0][1]
        for _, _v in _views:
            if _v == _keep_view:
                continue
            text = re.sub(r"\b" + _v.replace(" ", r"\s+") + r"\b,?\s*", "", text, count=1, flags=re.I)
        text = _tidy(text)
        notes.append(f"divwear:视点收敛到 {_keep_view}")

    
    poses = [(m.start(), name) for name, pat in POSE_GROUPS if (m := pat.search(text))]
    if len(poses) > 1:
        poses.sort()
        keep = poses[0][1]
        for _, name in poses[1:]:
            pat = dict(POSE_GROUPS)[name]
            text = pat.sub("", text)
        notes.append(f"divwear:姿势收敛到 {keep}")

    
    
    
    
    _pos_eff = position
    if body:
        _lie = bool(BODY_LIE.search(body))
        _prone = bool(BODY_PRONE.search(body))
        _top = bool(BODY_TOP.search(body))
        if _prone and not _top:
            text, n = strip_pose_phrases(text, POS_TOP_PHRASES)
            if n:
                notes.append(f"divwear:正文趴着(剥骑乘 {n})")
            
            
            _pos_eff = ""
        elif _lie and not _top:
            text, n = strip_pose_phrases(text, POS_LIE_PHRASES)
            if n:
                notes.append(f"divwear:正文躺着(剥骑乘/趴跪 {n})")
            _pos_eff = "侧躺着" if BODY_SIDE.search(body) else "躺着"
        elif _top and not _lie:
            text, n = strip_pose_phrases(text, POS_FLAT_PHRASES)
            if n:
                notes.append(f"divwear:正文骑乘(剥躺姿 {n})")
            _pos_eff = "骑在上面"

    
    
    
    _pos_fill, _pos_conflict = position_tags(_pos_eff)
    if _pos_fill:
        text, n = strip_pose_phrases(text, _pos_conflict)
        if n:
            notes.append(f"divwear:体位({_pos_eff})剥模板姿势({n})")
        _need = re.escape(_pos_fill.split(",")[0].strip()).replace(r"\ ", r"\s+")
        
        
        her_tags = [
            bare for piece in _split(text)
            if not (bare := _bare_tag(piece)).startswith(("male ", "1boy"))
        ]
        if not any(re.search(r"\b" + _need + r"\b", tag, re.I) for tag in her_tags):
            text = f"{text}, {_pos_fill}"
            notes.append(f"divwear:补体位 {_pos_fill.split(',')[0]}")

    
    low = text.lower()
    if not solo and re.search(r"\b(?:creampie|cum in pussy|penis in pussy|penetration|after sex)\b", low):
        if "pov" not in low and "1boy" not in low:
            text = f"{text}, 1boy, 1girl"
            notes.append("divwear:补 1boy/1girl")

    
    if items is not None and not legs_covered(items):
        text, n = _strip(
            text,
            re.compile(
                r"\b(?:pantyhose covering feet|legs in stockings|nylon over toes|"
                r"sheer nylon texture|nylon covering toes|stockinged feet|"
                r"stockinged toes|soles through pantyhose)\b",
                re.I,
            ),
        )
        if n:
            notes.append(f"divwear:无丝袜质感词({n})")

    
    
    
    low = text.lower()
    if re.search(r"\b(?:creampie|cum in pussy|ejaculation inside)\b", low):
        text, n = _strip(
            text,
            re.compile(
                r"\b(?:footjob|penis between feet|glans|toes curled|cum on face|"
                r"cum in mouth|cum on body|cum on stomach|cum on breasts|facial|"
                
                
                r"soles together|feet together|male standing in front)\b",
                re.I,
            ),
        )
        if n:
            notes.append(f"divwear:射精位置收敛({n})")
    elif re.search(r"\b(?:footjob|penis between feet)\b", low):
        
        text, n = _strip(text, re.compile(r"\b(?:creampie|cum in pussy|penis in pussy|cum in mouth)\b", re.I))
        if n:
            notes.append(f"divwear:足交替代({n})")

    
    if re.search(r"白(?:色)?(?:丝|袜|裤袜)|white (?:pantyhose|stockings)", body or ""):
        text, n = _strip(text, re.compile(r"\bblack (?:pantyhose|stockings|thighhighs)\b", re.I))
        if n:
            notes.append(f"divwear:丝袜颜色({n})")
    elif re.search(r"黑(?:色)?(?:丝|袜|裤袜)|black (?:pantyhose|stockings)", body or ""):
        text, n = _strip(text, re.compile(r"\bwhite (?:pantyhose|stockings|thighhighs)\b", re.I))
        if n:
            notes.append(f"divwear:丝袜颜色({n})")

    
    
    
    
    
    if re.search(
        r"\b(?:cowgirl position|girl on top|straddling|missionary position|penis in pussy|"
        r"penetration|from behind|doggystyle|on all fours)\b",
        text, re.I,
    ):
        text, n = _strip(text, re.compile(
            r"\b(?:pantyhose covering feet|legs in stockings|nylon over toes|nylon covering toes|"
            r"stockinged feet|stockinged toes|soles through pantyhose|feet in sheer stockings|"
            r"toes in nylon|sheer nylon texture)\b,?\s*", re.I))
        if n:
            notes.append(f"divwear:插入姿势去脚部特化({n})")
        _dress_state = ""
        if items is not None:
            _dress_state = next(
                (str(x.get("state") or "on") for x in items if str(x.get("slot")) == "dress"), ""
            )
        if _dress_state in ("on", "slipped") and not SKIRT_UP.search(text):
            text = f"{text}, skirt lifted, hem bunched at waist"
            notes.append("divwear:插入姿势撩裙摆")
        
        
        _panties_state = ""
        if items is not None:
            _panties_state = next(
                (str(x.get("state") or "on") for x in items if str(x.get("slot")) == "panties"), ""
            )
        if _panties_state == "on" and not re.search(r"panties (?:pulled aside|aside|to the side)", text, re.I):
            text = f"{text}, panties pulled aside"
            notes.append("divwear:内裤拨到一边")
        elif _panties_state == "off":
            text, n = _strip(text, re.compile(
                r"\b(?:(?:black|white|red|pink|blue|lace|silk|satin|sheer|cotton)\s+)*"
                r"(?:panties|underwear)\b,?\s*", re.I))
            if n:
                notes.append(f"divwear:没穿内裤去标签({n})")

    
    
    
    
    
    
    male = re.search(r"\b(?:1boy|2boys|boy|man|men|male)\b", text, re.I)
    if male and re.search(r"\bsolo\b", text, re.I):
        text = re.sub(r"\bsolo\b,?\s*", "", text, flags=re.I)
        text = _join(_split(text))
        notes.append("divwear:双人去掉 solo")
    if solo:
        text, n = _strip(text, SOLO_MALE)
        if n:
            notes.append(f"divwear:展示图去男角({n})")
        text, n = _strip(text, SOLO_ACT)
        if n:
            notes.append(f"divwear:展示图去动作({n})")
        if not re.search(r"\bsolo\b", text, re.I):
            text = f"solo, 1girl, {text}"
            notes.append("divwear:展示图补 solo")

    return _join(_split(text)), notes


def prompt_signature(tags: str) -> dict:
    """给日志/回归用的一眼体检结果：这一串里有哪些互斥家族。"""
    text = tags or ""
    return {
        "nude_upper": bool(NUDE_UPPER.search(text)),
        "cover_upper": bool(COVER_UPPER.search(text)),
        "shots": [n for n, p in SHOTS if p.search(text)],
        "poses": [n for n, p in POSE_GROUPS if p.search(text)],
        "men": bool(re.search(r"\b1boy\b|\b2boys\b|\bmale\b", text, re.I)),
    }





DETAIL_FILL = (
    (
        re.compile(r"(吊带|肩带)[^。！？\n]{0,8}(滑|褪|掉|落|推|挂)"),
        r"strap|shoulder strap|off one shoulder",
        "strap slipped off shoulder, one strap down",
    ),
    (
        re.compile(r"(跪|跪坐|跪趴)"),
        r"kneel|on her knees|kneeling",
        "kneeling",
    ),
    (
        re.compile(r"(趴下|趴在|趴着|趴在床)"),
        r"lying on (?:her )?stomach|prone|on all fours|face down",
        "lying on stomach, prone",
    ),
    (
        re.compile(r"(俯身|俯下|弯腰|伏低|探过身)"),
        r"bent over|leaning forward|leaning over",
        "bent over, leaning forward",
    ),
    (
        re.compile(r"(内衣|胸罩|蕾丝内衣)"),
        r"\bbra\b|lingerie|underwear",
        "bra, lingerie",
    ),
)


def enrich(tags: str, body: str) -> tuple[str, list[str]]:
    """更多说明见学习包 README。"""
    out = tags or ""
    added: list[str] = []
    hit_prone = False
    for pat, need, fill in DETAIL_FILL:
        if not pat.search(body or ""):
            continue
        if re.search(need, out, re.I):
            continue
        if fill.startswith("bent over") and hit_prone:
            
            continue
        if fill.startswith("lying on stomach"):
            
            
            if re.search(r"侧(?:着)?(?:身子|身|躺|卧)|侧躺|仰躺|仰面|躺着", body or ""):
                continue
            hit_prone = True
        out = f"{out}, {fill}".strip(" ,")
        added.append(fill.split(",")[0])
    return out, added
