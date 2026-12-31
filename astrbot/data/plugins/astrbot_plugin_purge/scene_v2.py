"""更多说明见学习包 README。"""

from __future__ import annotations

import logging
import re
import time

_LOG = logging.getLogger("astrbot_plugin_purge.scene_v2")






GARMENT_LEXICON = (
    
    ("黑丝旗袍", "dress", "(black qipao:1.2), cheongsam, mandarin collar, long sleeves, high slit, satin, black pantyhose", False),
    ("真丝旗袍", "dress", "(silk qipao:1.2), cheongsam, mandarin collar, long sleeves, high slit, satin", False),
    ("旗袍", "dress", "(qipao:1.2), cheongsam, mandarin collar, long sleeves, high slit", False),
    ("汉服", "dress", "hanfu, chinese clothes", False),
    ("和服", "dress", "kimono, japanese clothes", False),
    ("浴衣", "dress", "yukata, japanese clothes", False),
    ("婚纱", "dress", "wedding dress, veil, lace", False),
    ("女仆", "dress", "maid outfit, white apron, frilled headdress", False),
    ("兔女郎", "dress", "bunny suit, playboy bunny, black leotard", False),
    ("空姐", "dress", "flight attendant uniform, pencil skirt, neckerchief", False),
    ("护士装", "dress", "nurse uniform, white dress, white apron, nurse cap, short skirt", False),
    ("护士服", "dress", "nurse uniform, white dress, white apron, nurse cap, short skirt", False),
    ("护士裙", "dress", "nurse uniform, white dress, white apron, nurse cap, short skirt", False),
    ("护士", "dress", "nurse uniform, white dress, white apron, nurse cap, short skirt", False),
    
    ("白衣", "dress", "white dress, nurse uniform, short skirt", False),  
    ("白大褂", "top", "white lab coat, doctor coat, open front", False),
    ("校服", "dress", "school uniform, navy pleated skirt, white shirt, ribbon tie", False),
    ("jk", "dress", "school uniform, navy pleated skirt, white shirt, ribbon tie", False),
    ("体操服", "dress", "gym uniform, buruma, bloomers, white shirt", False),
    ("泳装", "dress", "bikini, swimsuit", False),
    ("比基尼", "dress", "bikini, swimsuit", False),
    ("洛丽塔", "dress", "lolita fashion, frills", False),
    ("睡裙", "dress", "nightgown, lace trim, thin straps", False),
    ("睡衣", "dress", "pajamas, sleepwear", False),
    ("吊带裙", "dress", "slip dress, thin straps, camisole", False),
    ("连衣裙", "dress", "dress, one-piece dress", True),
    ("套裙", "dress", "tailored skirt suit, pencil skirt", False),
    ("包臀裙", "dress", "pencil skirt, tight skirt", False),
    ("百褶裙", "dress", "pleated skirt", False),
    ("短裙", "dress", "miniskirt", False),
    ("长裙", "dress", "long skirt", False),
    ("裙", "dress", "skirt", True),
    
    ("针织衫", "top", "knit sweater", False),
    ("毛衣", "top", "sweater", False),
    ("卫衣", "top", "hoodie", False),
    ("大衣", "top", "coat", False),
    ("外套", "top", "jacket", False),
    ("西装", "top", "blazer, business suit", False),
    ("衬衫", "top", "white shirt, blouse", False),
    ("t恤", "top", "t-shirt", False),
    ("吊带背心", "top", "camisole, tank top", False),
    ("背心", "top", "tank top", True),
    ("上衣", "top", "top, upper garment", True),
    
    ("胸罩", "bra", "bra", False),
    ("文胸", "bra", "bra", False),
    ("蕾丝内衣", "bra", "black lace bra, lace panties, garter belt", False),
    ("内衣", "bra", "bra and panties, lingerie", True),
    ("内裤", "panties", "panties", False),
    ("三角裤", "panties", "panties", False),
    
    ("吊带袜", "legwear", "garter belt, black stockings, sheer stockings", False),
    ("网袜", "legwear", "fishnet pantyhose, fishnet stockings", False),
    ("白丝", "legwear", "white thighhighs, white stockings", False),
    ("黑丝", "legwear", "black pantyhose, sheer black stockings", False),
    ("肉丝", "legwear", "nude pantyhose, sheer stockings", False),
    ("过膝袜", "legwear", "thighhighs, over-knee socks", False),
    ("长筒袜", "legwear", "thighhighs, stockings", True),
    ("丝袜", "legwear", "pantyhose, sheer stockings", True),
    ("裤袜", "legwear", "pantyhose, tights", True),
    ("短袜", "legwear", "socks, ankle socks", False),
    ("袜子", "legwear", "socks", True),
    
    ("高跟鞋", "footwear", "high heels, stiletto heels", False),
    ("高跟", "footwear", "high heels", False),
    ("长靴", "footwear", "boots, thigh boots", False),
    ("靴", "footwear", "boots", False),
    ("乐福鞋", "footwear", "loafers", False),
    ("玛丽珍", "footwear", "mary janes", False),
    ("鞋", "footwear", "shoes", True),
)






def _garment_pick_name(text: str) -> str:
    body = str(text or "").lower()
    if not body:
        return ""
    for keys, _slot, _tags, generic in GARMENT_LEXICON:
        if generic:
            continue
        for key in (keys if isinstance(keys, tuple) else (keys,)):
            if not key or len(key) < 2:
                continue
            pat = re.compile(
                rf"(?:^|[，,。；;！!？?\n])\s*(?:那就?|那|就|要|想|穿|换|选|试)?\s*"
                rf"{re.escape(key)}(?:套装|那套|这套|这一套)?\s*吧\s*(?=[，,。；;！!？?…~]|$)",
                re.I,
            )
            if pat.search(body):
                return key
    return ""



BARE_TOP = re.compile(r"(上身|上半身|上半|胸|上身)[^。！？\n，,]{0,6}(什么都没穿|什么也没穿|光着|没穿|赤裸|裸露|光溜溜)")
BARE_BOTTOM = re.compile(r"(下身|下半身|下半|下面|屁股|下半)[^。！？\n，,]{0,6}(什么都没穿|什么也没穿|光着|没穿|赤裸)")
BARE_ALL = re.compile(r"(一丝不挂|全身赤裸|整个人都光着|身上什么都没穿|什么都没穿|全裸|光着身子|赤身裸体)")





WARDROBE_ACT = re.compile(
    r"(穿上|换成|换上|换回|穿回|套上|披上|戴上|系上|"
    r"把[^。！？\n]{0,6}(穿上|换上|换上|套上|披上|戴上)|"
    r"给我(穿|换)|让她(穿|换)|换(一|个|身|套)|"
    r"穿那(件|套)|换上那|拿(出|来)[^。！？\n]{0,6}(穿|换))"
)
CLOTHES = re.compile(
    r"(旗袍|汉服|和服|婚纱|女仆|护士|空姐|制服|校服|jk|JK|泳装|比基尼|"
    r"睡裙|睡衣|吊带|连衣裙|套裙|包臀裙|百褶裙|短裙|长裙|裙|"
    r"衬衫|t恤|T恤|卫衣|毛衣|背心|西装|外套|大衣|皮衣|围裙|肚兜|"
    r"丝袜|黑丝|白丝|肉丝|网袜|吊带袜|过膝袜|长筒袜|裤袜|短袜|袜子|"
    r"胸罩|内衣|内裤|丁字裤|蕾丝|情趣|"
    r"高跟鞋|长靴|靴子|皮鞋|拖鞋|乐福鞋|玛丽珍|鞋|项链|耳环|戒指|项圈)"
)

STATE_OFF = re.compile(r"(脱掉|脱了|脱下|脱去|脱光|剥掉|剥下|扔掉|甩掉|褪掉|扯掉|摘掉|踢掉|不见了|没穿|不穿了|蹬掉|蹬下去|抽掉)")
STATE_SLIP = re.compile(
    r"(褪下去|褪下来|拉下去|拉下来|褪到|滑到|滑落|滑下去|拉到|扯到|推到|掀开|掀起|撩起|撩到|解开|敞着|半褪|半脱|挂(在|到)|"
    r"堆在|勒在|歪|斜挂|垮到|掉到|挂在|"
    r"往下(剥|褪|拉|卷|推|扯|拽)|(剥|褪|拉|推|卷|扯|拽)下(来|去)|"
    r"从(腰|腿|身上|肩膀)上?往下|褪到大腿|褪到膝|拉到腿|撸到脚踝)"
)



OPEN_NOT_FALL = re.compile(
    r"(扣子|领口|衣领|胸襟|前襟|衬衫|外套|衣襟)[^。！？\n]{0,8}(解开|敞开|敞着|崩开|拉开|松了)|敞着|敞怀"
)
FALL_OFF = re.compile(
    r"(褪|滑|掉|落|脱|抛|扔|扯|拉)[^。！？\n]{0,4}(下去|下来|到腰|到臀|到胯|到膝|到腿|到脚|离开|在地)"
)
STATE_ON = re.compile(r"(穿上|换上|穿好|套上|披上|拉上|系上|扣上|穿回|还是那双|还穿着|仍在|没脱|还在|都还在|还留着|穿着|穿了|裹着)")



STATE_HALF = re.compile(r"(一半|半褪|半脱|半截|半边|褪了一半)")


SLIP_HINT = {
    
    
    
    
    
    "dress": "half undressed, (unbuttoned:1.25), open front, collar loose, "
             "clothes disheveled, slip off one shoulder",
    "outer": "open, unbuttoned, slipping off shoulders, hanging loose",
    "top": "clothes pulled down, half off",
    "bra": "bra pulled aside, bra lowered",
    "panties": "panties pulled aside, panties around one leg",
    "legwear": "torn pantyhose, stockings pulled down",
    "footwear": "shoe half off",
}

SLOT_ORDER = ("legwear", "footwear", "dress", "outer", "top", "bra", "panties")





WHOLESALE_RE = re.compile(r"(换一身|换一套|换整身|换了身|换身|整套|全套|套装|一整套)")
BASE_SLOTS = ("dress", "top", "bra", "panties")

SLOT_CN = {
    "legwear": "腿部（丝袜/袜）",
    "footwear": "鞋",
    "dress": "裙子/套装",
    "outer": "外套/开衫",
    "top": "上衣",
    "bra": "胸罩",
    "panties": "内裤",
}


NUDE_ERASERS = re.compile(
    r"\b(?:completely nude|fully nude|nude|naked|no clothes|topless)\b,?\s*", re.I
)


def _clauses(text: str) -> list[str]:
    """更多说明见学习包 README。"""
    parts = re.split(r"[，,。；;！？\n]+", str(text or ""))
    return [p.strip() for p in parts if p.strip()]




PRODUCT_TAG = re.compile(
    r"(babydoll|cheongsam|qipao|slip dress|chemise|negligee|corset|bodysuit|"
    r"lace trim|sheer|satin|thigh boots|stockings|pantyhose|apron|uniform|"
    r"collar|buttons|ribbon|camisole|halter|off shoulder)",
    re.I,
)


def is_product(item: dict) -> bool:
    """这件是不是"有具体款"的商品（而不是 lexicon 里的泛称）。"""
    if not isinstance(item, dict):
        return False
    tags = str(item.get("tags") or "")
    return bool(PRODUCT_TAG.search(tags)) and not item.get("generic")


def parse_garments(text: str) -> list[dict]:
    """更多说明见学习包 README。"""
    body = str(text or "").lower()
    
    
    _pick = _garment_pick_name(body)
    if _pick:
        body = f"{body}。换上{_pick}"
    found: dict[str, dict] = {}
    prev_slots: list[str] = []

    def put(slot: str, cn: str, tags: str, state: str, note: str = "") -> None:
        found[slot] = {
            "slot": slot, "cn": cn, "tags": tags, "state": state, "note": note,
            "_specific": not _is_generic(cn) and bool(tags),
            "generic": _is_generic(cn),
        }

    for clause in _clauses(body):
        hits = []
        for keys, slot, tags, generic in GARMENT_LEXICON:
            for k in (keys if isinstance(keys, tuple) else (keys,)):
                if k and k in clause:
                    pos = clause.find(k)
                    hits.append((pos, len(k), slot, k, tags, generic))
        state = ""
        if STATE_OFF.search(clause):
            state = "off"
            if STATE_HALF.search(clause):
                state = "slipped"
        elif STATE_SLIP.search(clause):
            state = "slipped"
            
            
            
            
            if OPEN_NOT_FALL.search(clause) and not FALL_OFF.search(clause):
                state = "slipped"
            
            
            if re.search(r"挂(在|到)", clause) and re.search(
                r"(椅|床|床头|架|钩|门|墙|沙发|柜|抽屉|地上|椅背)", clause
            ):
                state = "off"
        elif STATE_HALF.search(clause) and re.search(r"(脱|褪|拉|推|掀|解)", clause):
            
            
            state = "slipped"
        elif STATE_ON.search(clause):
            state = "on"

        if not hits:
            if BARE_TOP.search(clause):
                put("top", "上衣", "", "off")
                put("bra", "胸罩", "", "off")
                prev_slots = ["top", "bra"]
            elif BARE_BOTTOM.search(clause):
                put("panties", "内裤", "", "off")
                prev_slots = ["panties"]
            elif state and prev_slots:
                
                for slot in prev_slots:
                    cur = found.get(slot)
                    if cur and cur.get("state") != state:
                        cur["state"] = state
            continue

        
        best: dict[str, tuple] = {}
        for pos, klen, slot, key, tags, generic in hits:
            cur = best.get(slot)
            if cur is None:
                best[slot] = (pos, klen, key, tags, generic)
                continue
            c_pos, c_len, _c_key, _c_tags, c_generic = cur
            if c_generic and not generic:
                best[slot] = (pos, klen, key, tags, generic)
            
            
            
            elif c_generic == generic and (pos > c_pos or (pos == c_pos and klen > c_len)):
                best[slot] = (pos, klen, key, tags, generic)
        for slot, (pos, klen, key, tags, generic) in best.items():
            put(slot, key, tags, state or "seen")
        prev_slots = list(best)

    if BARE_ALL.search(body):
        for slot in ("top", "bra", "dress", "panties"):
            cur = found.get(slot)
            if cur and cur.get("_specific") and cur.get("state") != "off":
                continue  
            put(slot, "", "", "off")
    
    return [found[s] for s in SLOT_ORDER if s in found]







ADJUST_RULES = (
    ("dress", r"(吊带|肩带|背带|蕾丝带)[^。！？\n]{0,8}(推|滑|褪|掉|落|扯|拉下|松)",
     "一根吊带滑在臂弯",
     "spaghetti strap slipped off one shoulder, strap hanging on upper arm, one shoulder bare"),
    ("dress", r"(裙摆|下摆|裙子)[^。！？\n]{0,6}(掀|撩|推上|拉上|堆)",
     "裙摆被推上去了", "skirt lifted, hem bunched at waist"),
    ("dress", r"(裙|睡裙|旗袍|连衣裙)[^。！？\n]{0,6}(滑到|滑下|褪到|褪下)[^。！？\n]{0,6}(腰|臀|腿)",
     "裙子滑到胯上", "dress pulled down, dress around hips, shoulders bare"),
    ("top", r"(领口|衣领|扣子|衬衫)[^。！？\n]{0,6}(扯|拉|解|敞开|崩开)",
     "领口被扯开了", "collar pulled open, buttons undone, top disheveled"),
    ("bra", r"(内衣|胸罩|bra)[^。！？\n]{0,6}(推上|拉下|扯下|解开|松)",
     "内衣被推上去了", "bra pulled down, breasts exposed"),
    ("body", r"(?:酥胸|胸口|乳房|奶子?|胸)[^。！？\n]{0,6}(?:露|跳|晃|弹)[^。！？\n]{0,2}出|"
             r"露(?:出|了)[^。！？\n]{0,4}(?:胸|乳|奶)|"
             r"上衣[^。！？\n]{0,6}(?:脱|褪|扒)|"
             r"(?:奶子?|乳房|胸脯)[^。！？\n]{0,6}(?:露|裸|晃)",
     "胸口露在空气里", "bare breasts, breasts out, no bra, topless"),
    ("leg", r"(丝袜|裤袜|连裤袜|袜子)[^。！？\n]{0,6}(撕|破|勾|扯|破洞)",
     "丝袜破了", "torn pantyhose, ripped stockings, run in tights"),
    ("panties", r"(内裤|底裤)[^。！？\n]{0,6}(褪|拉|挂|滑|脱到)[^。！？\n]{0,6}(膝|腿|脚踝|脚边)",
     "内裤挂在腿上", "panties pulled down, panties around thighs"),
)


def parse_adjust(body: str) -> list[dict]:
    """更多说明见学习包 README。"""
    text = str(body or "")
    if not text:
        return []
    out: dict[str, dict] = {}
    for slot, pattern, cn, tags in ADJUST_RULES:
        m = re.search(pattern, text)
        if not m:
            continue
        out[slot] = {"slot": slot, "cn": cn, "tags": tags, "quote": m.group(0)[:18]}
    return list(out.values())


def merge_adjust(prev, fresh, items) -> list[dict]:
    """把新认出的并进旧记录：同槽覆盖；件已经脱掉/换掉的那条要清掉。"""
    by_slot = {str(x.get("slot")): dict(x) for x in (prev or []) if isinstance(x, dict)}
    alive = {}
    for it in items or []:
        if not isinstance(it, dict):
            continue
        if str(it.get("state") or "") in ("off", ""):
            continue
        alive[str(it.get("slot") or "")] = str(it.get("cn") or "")
    for rec in fresh or []:
        by_slot[str(rec.get("slot"))] = dict(rec)
    out = []
    for slot, rec in by_slot.items():
        item_cn = alive.get(slot)
        if slot == "body":
            item_cn = item_cn or "身体"
        if not item_cn:
            continue  
        
        said = str(rec.get("cn") or "")
        if slot == "dress" and item_cn and ("吊带" in said and "吊带" not in item_cn and "裙" in item_cn):
            pass
        out.append(rec)
    return out[:4]


def _adjust_records(records) -> list[dict]:
    """把 outfit_adjust 统一成记录列表。

    历史数据里这个字段有两种形状：按槽铺开的 list[dict]（parse_adjust 写的），
    和 {"胸罩": "半脱"} 这种老式 dict。老式 dict 直接 .get 会 AttributeError，
    把整条出图链路打死，所以这里先归一。
    """
    if isinstance(records, dict):
        out = []
        for k, v in records.items():
            if isinstance(v, dict):
                out.append(dict(v, cn=str(v.get("cn") or k)))
            else:
                out.append({"slot": "", "cn": str(k), "tags": str(v), "quote": ""})
        return out
    if isinstance(records, (list, tuple)):
        return [r for r in records if isinstance(r, dict)]
    return []


def adjust_tags(records) -> str:
    return ", ".join(str(r.get("tags") or "") for r in _adjust_records(records) if r.get("tags")).strip(" ,")


def describe_adjust(records) -> str:
    said = [str(r.get("cn") or "") for r in _adjust_records(records) if r.get("cn")]
    return "、".join(said)


def _is_generic(cn: str) -> bool:
    for keys, _slot, _tags, generic in GARMENT_LEXICON:
        if cn in (keys if isinstance(keys, tuple) else (keys,)):
            return generic
    return False


def merge_garments(prev: list[dict], text: str, wearing_hint: str = "") -> list[dict]:
    """更多说明见学习包 README。"""
    items = [dict(x) for x in (prev or []) if isinstance(x, dict)]
    fresh = parse_garments(text or "")
    if not items and wearing_hint:
        fresh = parse_garments(wearing_hint) or fresh
    now = time.time()
    for it in fresh:
        slot = it["slot"]
        name = str(it.get("cn") or "")
        candidates = [i for i, item in enumerate(items) if item.get("slot") == slot]
        index = max(candidates, key=lambda i: (
            bool(name and name in str(items[i].get("cn") or "")),
            items[i].get("state") != "off", i,
        ), default=None)
        old = items[index] if index is not None else None
        state = str(it.get("state") or "seen")
        if old is None:
            merged = dict(it)
            merged["state"] = state if state != "seen" else "on"
            merged["ts"] = now
            items.append(merged)
            continue
        if it.get("generic") and old.get("_specific"):
            
            
            if state in ("off", "slipped", "on"):
                old["state"] = state
            old["ts"] = now
            continue
        if state == "seen":
            
            
            if is_product(old) and not is_product(it):
                old["ts"] = now
                continue
            
            
            
            
            if it.get("tags") and (
                not old.get("_specific")
                or len(str(it.get("cn") or "")) > len(str(old.get("cn") or ""))
            ):
                old["tags"] = it["tags"]
                old["cn"] = it.get("cn") or old.get("cn")
            old["ts"] = now
            continue
        if not it.get("tags") and not it.get("cn"):
            
            old["state"] = state
            old["ts"] = now
            continue
        merged = dict(it)
        
        
        
        
        old_cn = str(old.get("cn") or "")
        new_cn = str(it.get("cn") or "")
        same_garment = bool(old_cn and new_cn) and (new_cn in old_cn or old_cn in new_cn)
        
        
        
        old_cos = (
            bool(re.search(r"(cosplay|costume)", str(old.get("tags") or ""), re.I))
            and not it.get("_specific")
        )
        if old_cos:
            same_garment = True
        
        
        if old.get("_specific") and it.get("_specific") and not same_garment:
            merged["_specific"] = True
            merged["ts"] = now
            items[index] = merged
            continue
        if old.get("_specific") and same_garment:
            merged["_specific"] = True
            merged["cn"] = old_cn
            keep_tags = str(old.get("tags") or "").strip(" ,")
            new_tags = str(it.get("tags") or "").strip(" ,")
            merged["tags"] = ", ".join([x for x in (keep_tags, new_tags) if x]) or keep_tags
            merged["state"] = state
            merged["ts"] = now
            items[index] = merged
            continue
        if old.get("_specific") and not is_product(it):
            merged["_specific"] = True
            merged["cn"] = old.get("cn") or merged.get("cn")
            keep_tags = str(old.get("tags") or "").strip(" ,")
            new_tags = str(it.get("tags") or "").strip(" ,")
            merged["tags"] = ", ".join([x for x in (keep_tags, new_tags) if x]) or keep_tags
        merged["ts"] = now
        items[index] = merged
    out = items
    if WHOLESALE_RE.search(text or ""):
        base = [
            it for it in fresh
            if it.get("slot") in BASE_SLOTS and str(it.get("state") or "") == "on"
        ]
        if base:
            keep_slots = {str(it.get("slot")) for it in base}
            changed = False
            for it in out:
                slot = str(it.get("slot") or "")
                if slot in keep_slots or slot not in SLOT_ORDER:
                    continue
                if it.get("state") != "off":
                    it["state"] = "off"
                    it["ts"] = now
                    changed = True
            if changed:
                _LOG.info(
                    "World garment wholesale change: %s",
                    ", ".join(f"{it.get('slot')}:{it.get('state')}" for it in out),
                )
    for it in out:
        it.pop("specific", None)
    return out


def describe_cn(items: list[dict], *, with_off: bool = True) -> str:
    """更多说明见学习包 README。"""
    names = {
        "legwear": "腿上", "footwear": "脚上", "dress": "裙子",
        "top": "上身", "bra": "胸罩", "panties": "内裤",
    }
    on, slip, off = [], [], []
    for it in items or []:
        slot = str(it.get("slot") or "")
        cn = str(it.get("cn") or "").strip()
        state = str(it.get("state") or "on")
        label = cn or names.get(slot, slot)
        if state == "off":
            off.append(cn or names.get(slot, slot))
        elif state == "slipped":
            slip.append(label)
        else:
            on.append(label)
    bits = []
    if on:
        
        
        
        bits.append("、".join(dict.fromkeys(on)) + "还穿着")
    if slip:
        bits.append("、".join(dict.fromkeys(slip)) + "褪着没脱")
    
    
    off_txt = "、".join(dict.fromkeys(off)) if (off and with_off) else ""
    if not bits and not off_txt:
        return ""
    if with_off:
        head = ("你身上：" + "；".join(bits) + "。") if bits else ""
        tail = (f"已经脱了：{off_txt}。") if off_txt else ""
        return head + tail
    
    return "、".join(bits) + "。"


def outfit_tags(items: list[dict], *, strict_legs: bool = True) -> str:
    """把件列表拼成出图标签。顺序：腿 → 鞋 → 裙 → 上衣 → 内衣。

    丝袜放在最前，是故意的：模型对 prompt 前缀权重最高，
    而丝袜正是最容易在长 prompt 里被淹掉的部件。
    """
    parts: list[str] = []
    legs_on = False
    dresses = []
    for it in items or []:
        state = str(it.get("state") or "on")
        tags = str(it.get("tags") or "").strip(" ,")
        slot = str(it.get("slot") or "")
        if state == "off" or not tags:
            continue
        if slot == "dress":
            
            
            
            dresses.append(tags)
            if state == "slipped" and SLIP_HINT.get("dress"):
                dresses.append(SLIP_HINT["dress"])
            continue
        if state == "slipped":
            bits = [tags]
            hint = SLIP_HINT.get(slot)
            if hint:
                bits.append(hint)
            parts.extend(bits)
            continue
        parts.append(tags)
        if slot == "legwear":
            legs_on = True
    body = ", ".join(p for p in parts if p)
    if dresses:
        body = f"{', '.join(dresses)}, (chest covered:1.15), (wearing dress:1.1), {body}"
    if legs_on and strict_legs:
        body = f"{body}, (pantyhose covering feet:1.3), (toes in nylon:1.2), sheer nylon texture"
    return re.sub(r"\s{2,}", " ", body).strip(" ,")


def nudity(items: list[dict]) -> str:
    """整体暴露度：none / topless / nude。给 explicit 标签和提示词用。"""
    recorded = {item.get("slot") for item in (items or [])}
    covered = {item.get("slot") for item in (items or []) if item.get("state", "on") in ("on", "slipped")}
    upper = {"top", "bra", "dress", "outer"}
    upper_off = bool(recorded & {"top", "dress"}) and not (covered & upper)
    if upper_off:
        return "topless" if covered & {"dress", "panties", "bottom"} else "nude"
    return "none"

def legs_covered(items: list[dict]) -> bool:
    for it in items or []:
        if it.get("slot") == "legwear" and str(it.get("state") or "on") in ("on", "slipped"):
            return bool(str(it.get("tags") or "").strip())
    return False


def strip_erasers(tags: str, items: list[dict]) -> str:
    """有腿袜在穿的时候，不能让 nude/naked/topless 把下半身也抹掉。"""
    if not tags:
        return tags
    body = tags
    if legs_covered(items):
        body = NUDE_ERASERS.sub("", body)
    return re.sub(r"\s{2,}", " ", body).strip(" ,")






FUZZY_ACTS = {"grinding", "fingering", "prone", "carried", "cum"}
CUE_WORDS = re.compile(r"(鸡|阴茎|肉棒|龟头|裤裆|下面|那儿|阴|穴|腿间|股间)")


FINISH_ACTS = {"cum", "after_pullout", "cum_in_mouth", "cum_on_face", "cum_on_body", "cum_on_feet"}


def score_acts(text: str, rules) -> list[tuple[int, int, str, str]]:
    """更多说明见学习包 README。"""
    body = str(text or "")
    out = []
    for order, (name, pattern, tags) in enumerate(rules):
        for m in pattern.finditer(body):
            if name in FUZZY_ACTS and not CUE_WORDS.search(body):
                continue
            out.append((m.start() + act_bonus(name, body), order, name, tags))
            break
    out.sort(key=lambda x: (-x[0], x[1]))
    return out





ACT_BONUS = {
    "anal_creampie": 460,
    "anal": 440,
    "standing_rear": 400,
    "standing_wall": 340,
    "mating_press": 320,
    "lap_sitting": 320,
    "face_sitting": 320,
    "table_edge": 260,
    "lotus": 260,
    "carried": 260,
    "chair_sitting": 200,
    "deepthroat": 180,
    "thigh_job": 180,
    "licking_feet": 180,
    "assjob": 160,
    "nipple_suck": 140,
}


def act_bonus(name: str, body: str) -> int:
    b = ACT_BONUS.get(str(name or ""), 0)
    if name == "from_behind" and re.search(r"(站着|站立|扶(着)?(墙|窗|窗台|桌子|洗手台))", body):
        b -= 250
    if name == "missionary" and re.search(r"(站着|扶(着)?墙)", body):
        b -= 200
    return b


def pick_act(text: str, rules, *, source_weight: int = 0, prev: list | None = None,
             now: float | None = None, sticky_seconds: float = 900.0) -> dict | None:
    """更多说明见学习包 README。"""
    now = now or time.time()
    cands = score_acts(text, rules)
    scored = []
    if cands:
        pos, order, name, tags = cands[0]
        base = 60 + source_weight + min(40, len(cands) * 4)
        
        if pos > len(text) * 0.5:
            base += 10
        scored.append({"name": name, "tags": tags, "score": base, "src": "text"})
    for old in prev or []:
        if not isinstance(old, dict):
            continue
        age = now - float(old.get("ts") or 0)
        if age > sticky_seconds:
            continue
        decay = 30.0 * (age / sticky_seconds)
        base = float(old.get("score") or 50) - decay
        
        
        
        
        if not cands:
            base = min(base, 45.0)
        scored.append({
            "name": str(old.get("name") or ""),
            "tags": str(old.get("tags") or ""),
            "score": base,
            "src": "sticky",
        })
    if not scored:
        return None
    scored.sort(key=lambda x: -x["score"])
    top = scored[0]
    if not top.get("name"):
        return None
    return top










SECONDARY_ACTS = {
    "handjob", "fellatio", "deepthroat", "titjob", "footjob",
    "licking_feet", "nipple_suck", "kissing", "cunnilingus", "breast_grope",
}



SEC_RANK = {
    "deepthroat": 92, "titjob": 88, "fellatio": 80, "cunnilingus": 65,
    "footjob": 60, "nipple_suck": 55, "breast_grope": 50, "licking_feet": 45,
    "handjob": 30, "kissing": 20,
}


SECONDARY_CORE = {
    "handjob": "handjob, hand on penis, stroking with hand",
    "fellatio": "fellatio, penis in mouth, licking penis",
    "deepthroat": "deepthroat, penis in throat, deep penetration",
    "titjob": "paizuri, penis between breasts, breasts around penis",
    "footjob": "footjob, penis between feet, soles on penis",
    "licking_feet": "foot worship, licking foot, toes in mouth",
    "nipple_suck": "nipple sucking, breast in mouth",
    "kissing": "kiss, tongue, faces close",
    "cunnilingus": "cunnilingus, mouth on pussy, licking",
    "breast_grope": "breast groping, hand on breast, squeezing breast",
}


_BLOCKS = {
    "fellatio": {"kissing", "cunnilingus"},
    "deepthroat": {"kissing", "cunnilingus", "fellatio"},
    "cunnilingus": {"kissing", "fellatio"},
    "kissing": {"fellatio", "cunnilingus"},
    "titjob": {"cunnilingus"},
    "footjob": {"cunnilingus"},
    "handjob": {"cunnilingus"},
}




COMBO_SPECIAL = {
    ("titjob", "fellatio"): (
        "paizuri with licking, breasts around shaft, lips on glans, "
        "tongue touching tip, licking the tip, one penis"
    ),
    ("titjob", "deepthroat"): (
        "paizuri with licking, breasts around shaft, lips on glans, one penis"
    ),
}


def combo_tags(text: str, rules, exclude: str = "", limit: int = 2) -> str:
    """找出和主动作同时进行的第二、第三动作，返回它们的核心标签。"""
    body = exclude or ""
    blocked = _BLOCKS.get(body, set())
    found: list[str] = []
    for _pos, _order, name, _tags in score_acts(text, rules):
        if name == exclude or name not in SECONDARY_ACTS or name in blocked:
            continue
        core = SECONDARY_CORE.get(name)
        if core and core not in found:
            found.append(core)
        if len(found) >= limit:
            break
    if exclude:
        for name, _core in [(n, c) for n, c in SECONDARY_CORE.items()]:
            pass
        for (pri, sec), special in COMBO_SPECIAL.items():
            if pri == exclude and sec and COMBO_SPECIAL.get((pri, sec)):
                if any(n == sec for _p, _o, n, _t in score_acts(text, rules)):
                    return special
    return ", ".join(found)

def beat(arousal: float, *, aftercare: bool = False, in_scene: bool = True) -> dict:
    """把 0-100 的 arousal 翻成能直接写进 prompt 的行为指令。

    老实现只把 arousal 印成一句话（"欲望：72/100"），模型看见了也不执行。
    这里给的是可执行的四项：节奏、声音、主动性、身体。
    """
    a = max(0.0, min(100.0, float(arousal or 0)))
    if aftercare:
        return {
            "pace": "慢下来，落在余韵里",
            "voice": "气还没匀，句子短，中间带停顿",
            "initiative": "要贴着、要抱着，不想让他起身",
            "body": "里面还在轻轻缩，腿发软，皮肤一层薄汗",
            "chars": 220,
        }
    if a >= 92:
        return {"pace": "已经刹不住，动作是乱的、重的", "voice": "说不成整句，只有短词和喘",
                "initiative": "不再问、不再等，直接要", "body": "一阵阵缩、绷紧、抖", "chars": 260}
    if a >= 80:
        return {"pace": "快而重，几次呼吸就换一个动作", "voice": "断句，尾音散掉",
                "initiative": "主动往上迎，自己找角度", "body": "湿得厉害，里面绞着，手指抓得很紧",
                "chars": 300}
    if a >= 65:
        return {"pace": "稳中加快，有来有回", "voice": "句子变短，偶尔漏出声音",
                "initiative": "半推半就地要，嘴上还留半分", "body": "呼吸浅，皮肤烫，腰自己动", "chars": 330}
    if a >= 45:
        return {"pace": "慢慢磨，重点是贴着和看着", "voice": "完整句子，语气软",
                "initiative": "等他先动，自己只用眼神和手", "body": "有点湿，心跳快，耳朵热", "chars": 350}
    if a >= 25:
        return {"pace": "不急，主要在前戏和说话", "voice": "正常语速，会绕弯",
                "initiative": "嘴上推，身体不太躲", "body": "脸热，被碰到会缩一下", "chars": 300}
    return {"pace": "闲常节奏", "voice": "平常说话", "initiative": "按她的性子来",
            "body": "没什么特别", "chars": 260}


def beat_hint(b: dict, arousal: float, *, explicit: bool = True, said_len: int = 0,
              bold: float = 0) -> str:
    """更多说明见学习包 README。"""
    if not explicit:
        if said_len <= 8:
            lo, hi = 3, 6
            tail = "他这句到底，把话接实：一个动作 + 一句台词 + 一点心里的话。"
        elif said_len <= 30:
            lo, hi = 5, 8
            tail = "他说的两件事都要接住，别只挑好接的那件。"
        else:
            lo, hi = 7, 12
            tail = "他这段里有话要说，你别用一两句打发，一件一件接。"
        return (
            f"\n\n【这一轮的篇幅】写 {lo}-{hi} 句（约 {lo * 28}-{hi * 34} 字）。"
            f"{tail}不要只回一句「嗯」「好」。"
        )
    lo = int(b["chars"] * 0.75)
    hi = int(b["chars"] * 1.3)
    
    
    try:
        bv = float(bold or 0)
    except (TypeError, ValueError):
        bv = 0.0
    if bv >= 72:
        drive = "\n谁先动：今晚你会自己上来、自己换姿势、自己找角度，不等他开口。"
    elif bv >= 55:
        drive = "\n谁先动：你可以主动一点，想要什么就说，想换姿势就自己动。"
    elif bv and bv <= 32:
        drive = "\n谁先动：今晚你不太敢先动手，更多是在等他。"
    else:
        drive = ""
    return (
        f"\n\n【这一轮身体的实况，按它写，别写成别的档位】\n"
        f"欲望 {int(arousal)}/100。\n"
        f"节奏：{b['pace']}。\n"
        f"声音：{b['voice']}。\n"
        f"主动：{b['initiative']}。\n"
        f"身体：{b['body']}。\n"
        f"篇幅：这一轮写 {lo}-{hi} 字（大概 {max(4, lo // 55)}-{max(6, hi // 55)} 句）。"
        f"铺垫可以短，但动作、身体的感觉、一两句台词要写满，别只回一句话。"
        f"{drive}"
    )





HIS_LEXICON = (
    ("西装外套", "jacket", "suit jacket", False),
    ("西装", "top", "suits, dress shirt", False),
    ("衬衫", "top", "white shirt, dress shirt", False),
    ("t恤", "top", "t-shirt", False),
    ("卫衣", "top", "hoodie", False),
    ("毛衣", "top", "sweater", False),
    ("背心", "top", "tank top", False),
    ("浴巾", "top", "towel around waist", False),
    ("上衣", "top", "shirt", True),
    ("西裤", "bottom", "dress pants, trousers", False),
    ("牛仔裤", "bottom", "jeans", False),
    ("长裤", "bottom", "pants, trousers", False),
    ("短裤", "bottom", "shorts", False),
    ("裤子", "bottom", "pants", True),
    ("内裤", "bottom", "boxer briefs, underwear", False),
    ("皮鞋", "footwear", "dress shoes", False),
    ("拖鞋", "footwear", "slippers", False),
    ("袜子", "legwear", "socks", False),
    ("鞋", "footwear", "shoes", True),
)

HIS_BARE = re.compile(
    r"(我[^。！？\n]{0,6}(全裸|光着|一丝不挂|什么都没穿|脱光|赤条条)|"
    r"(全裸|光着身子)[^。！？\n]{0,4}(抱|压|贴|蹭|插))"
)
HIS_SLOTS = ("legwear", "footwear", "top", "jacket", "bottom")
HIS_SLOT_CN = {"legwear": "袜子", "footwear": "鞋子", "top": "上衣", "jacket": "外套", "bottom": "裤子"}


def parse_his_garments(text: str) -> list[dict]:
    """更多说明见学习包 README。"""
    kept: list[str] = []
    has_me = "我" in (text or "")
    for cl in _clauses(text):
        
        if re.search(r"[你她]", cl) and "我的" not in cl:
            continue
        if "我" in cl:
            kept.append(cl)
            continue
        
        
        if has_me and any(cn.lower() in cl.lower() for cn, _s, _t, _g in HIS_LEXICON):
            kept.append(cl)
    if not kept:
        return []
    body = "，".join(kept)
    found: dict[str, dict] = {}
    
    
    bare_all = bool(HIS_BARE.search(text or "")) or bool(
        re.search(r"我[^。！？\n]{0,10}(光着|全裸|一丝不挂|什么都没穿|脱光|赤条条)", text or "")
    ) or bool(re.search(r"(我们|都)[^。！？\n]{0,6}(衣服都脱|全脱|都脱光|都脱了)", text or ""))
    if bare_all or HIS_BARE.search(body):
        for slot in ("top", "jacket", "bottom"):
            found.setdefault(slot, {"slot": slot, "cn": "", "tags": "", "state": "off",
                                    "note": "bare", "generic": True})
    for cl in _clauses(body):
        state = "on"
        if STATE_OFF.search(cl):
            state = "off"
        elif STATE_SLIP.search(cl):
            state = "slipped"
        elif not STATE_ON.search(cl):
            state = "seen"
        hit = None
        for cn, slot, tags, generic in HIS_LEXICON:
            if cn.lower() in cl.lower():
                if hit is None or (hit[3] and not generic):
                    hit = (cn, slot, tags, generic)
        if not hit:
            continue
        cn, slot, tags, generic = hit
        if state == "off" and not STATE_OFF.search(cl):
            state = "off"
        prev = found.get(slot)
        if prev and prev.get("generic") and not generic:
            pass
        elif prev and generic and not prev.get("generic"):
            continue
        found[slot] = {"slot": slot, "cn": cn, "tags": tags, "state": state,
                       "note": "", "generic": generic}
    out = [found[s] for s in HIS_SLOTS if s in found]
    
    have = {x.get("slot") for x in out}
    for d in HIS_DEFAULT:
        if d.get("slot") not in have:
            out.append(dict(d))
    return [x for s in HIS_SLOTS for x in out if x.get("slot") == s]


def merge_his(prev: list[dict], text: str) -> list[dict]:
    items = [dict(x) for x in (prev or []) if isinstance(x, dict)]
    by_slot = {x.get("slot"): x for x in items}
    for it in parse_his_garments(text):
        old = by_slot.get(it["slot"])
        if old is None:
            items.append(it)
            by_slot[it["slot"]] = it
            continue
        if it.get("generic") and old.get("tags"):
            if it.get("state") in ("on", "slipped", "off"):
                old["state"] = it["state"]
            continue
        old.update({k: it[k] for k in ("cn", "tags", "state", "generic")})
    return [x for s in HIS_SLOTS for x in items if x.get("slot") == s]




HIS_DEFAULT = [
    {"cn": "衬衫", "tags": "dress shirt, white shirt", "state": "on", "slot": "top", "generic": False},
    {"cn": "裤子", "tags": "dark trousers, slacks", "state": "on", "slot": "bottom", "generic": False},
]


def his_tags(items: list[dict]) -> str:
    out = []
    for it in items or []:
        if it.get("state") == "off":
            continue
        if it.get("tags"):
            out.append(it["tags"])
            if it.get("state") == "slipped":
                out.append("pants pulled down" if it.get("slot") == "bottom" else "clothes slipping off")
    return ", ".join(dict.fromkeys(out))


def describe_his_cn(items: list[dict]) -> str:
    on = [x for x in items or [] if x.get("state") in ("on", "slipped") and x.get("cn")]
    off = [x for x in items or [] if x.get("state") == "off"]
    if not on and not off:
        return ""
    parts = []
    if on:
        parts.append("他穿着" + "、".join(x["cn"] for x in on))
    if off:
        bare = [cn for k, cn in (("top", "上衣"), ("jacket", "外套"), ("bottom", "裤子"))
                if any(x.get("slot") == k for x in off)]
        if bare:
            parts.append("他的" + "、".join(bare) + "已经没了")
    return "；".join(parts) + "。"





EXPR_STRIP = re.compile(
    r"\b(?:smile|smiling|grin|smirk|expressionless|closed eyes|half-closed eyes|half closed eyes|"
    r"ahegao|rolling eyes|rolled eyes|tongue out|tongue|drool|drooling|tears|tearing up|blush|"
    r"blushing|heavy blush|parted lips|open mouth|closed mouth|looking at viewer|looking away|"
    r"naughty face|lewd|seductive smile|playful|smug|shy|embarrassed|pout|angry|sad)\b,?\s*",
    re.I,
)





EXPR_FINISH = (
    "rolling eyes, heavy blush, open mouth, panting, dazed, unfocused eyes, "
    "blissful, sweat, half-closed eyes"
)

EXPR_AHEGAO = (
    "ahegao, rolling eyes, tongue out, heavy blush, open mouth, drooling, "
    "tears of pleasure, dazed, unfocused eyes"
)

EXPR_ON_TOP = (
    "smug, playful smile, half-lidded eyes, blush, looking down at him, confident"
)
EXPR_DOMINANT_ACTS = {"footjob", "titjob", "handjob", "cowgirl", "face_sitting",
                      "lap_sitting", "reverse_cowgirl", "masturbation"}

EXPR_BY_LEVEL = {
    0: "soft smile, blush, relaxed",
    1: "blush, half-closed eyes, parted lips",
    2: "blush, half-closed eyes, parted lips, panting, sweat",
    3: "heavy blush, eyes half closed, mouth open, panting, sweat, overwhelmed",
    4: EXPR_FINISH,
}


def expression_tags(act: str, arousal: float | None, *, finish: bool = False) -> str:
    """按动作和欲望档给一套表情。finish 是这一下真的到了。"""
    a = float(arousal or 0)
    if finish and act not in ORAL_FINISH:
        return EXPR_AHEGAO if a >= 95 else EXPR_FINISH
    if act in EXPR_DOMINANT_ACTS and a < 88:
        return EXPR_ON_TOP
    if a >= 95:
        return EXPR_AHEGAO
    if a >= 88:
        return EXPR_BY_LEVEL[4]
    if a >= 72:
        return EXPR_BY_LEVEL[3]
    if a >= 55:
        return EXPR_BY_LEVEL[2]
    if a >= 32:
        return EXPR_BY_LEVEL[1]
    return EXPR_BY_LEVEL[0]


ORAL_FINISH = {"cum_in_mouth", "cum_on_face", "fellatio", "deepthroat"}


def intensity_tags(arousal: float | None, *, wet_place: bool = False) -> str:
    """欲望高的那几轮，画面要跟着出汗、乱掉——不然文字写得再急，图还是干净的。"""
    a = float(arousal or 0)
    out: list[str] = []
    if a >= 52:
        out += ["sweat", "wet skin"]
    if a >= 70:
        out += ["messy hair", "strands of hair on face"]
    if a >= 86:
        out += ["trembling", "flushed skin"]
    if wet_place:
        out += ["steam", "water droplets", "wet hair"]
    return ", ".join(dict.fromkeys(out))




_LIFT_ACTS = {"from_behind", "missionary", "cowgirl", "standing_rear", "prone",
              "spooning", "mating_press", "reverse_cowgirl", "lap_sitting", "table_edge"}
_ASIDE_ACTS = {"from_behind", "missionary", "standing_rear", "prone", "grinding"}
_DOWN_ACTS = {"titjob", "nipple_suck", "masturbation"}


def act_outfit_tags(act: str, items: list[dict]) -> str:
    """按动作决定在穿的衣服被怎么挪开。"""
    act = str(act or "")
    if not act or not items:
        return ""
    def live(slot):
        return [x for x in items if x.get("slot") == slot and x.get("state") in ("on", "slipped")]
    out: list[str] = []
    if act in _LIFT_ACTS:
        worn = [x for x in items if x.get("slot") == "dress" and x.get("state") == "on"]
        if worn:
            out.append("skirt lifted, skirt around waist")
        elif live("dress"):
            
            out.append("skirt bunched at hips")
    if act in _ASIDE_ACTS and live("panties"):
        out.append("panties aside")
    if act in _DOWN_ACTS and live("bra"):
        out.append("bra pulled down, breasts out")
    if act in ("footjob", "licking_feet") and live("legwear"):
        out.append("(stockinged feet:1.3), (sheer nylon over toes:1.2)")
    return ", ".join(dict.fromkeys(out))




MOOD_RULES: tuple[tuple[str, str], ...] = (
    (r"(哭|求(求)?你|不要了|受不了了|太深|疼|轻一点|轻点|慢一点|饶了|别了|停一下)",
     "teary eyes, tears, pleading look, eyebrows drawn together, trembling lips"),
    (r"(羞|别看|不要看|捂住脸|埋进|不好意思|好丢人|耳朵(烧|红|热)|脸(烧|红得)|"
     r"声音(小|低|发飘)|不敢看|低着头|先别说话|别看我)",
     "embarrassed, covering face, blush, averting eyes, shy"),
    (r"(得意|玩味|坏笑|挑衅|居高临下|我说了算|不许动|听我的)",
     "smug, playful smile, half-lidded eyes, looking down at him, confident"),
    (r"((?<![上进过回下起出入])去了|要到了|不行了|高潮|泄了|要去了|马上到了)", EXPR_FINISH),
    (r"(射|灌|满|烫|热热的|流出来|溢出来)",
     "heavy blush, open mouth, panting, overwhelmed, cum on face, cum in mouth, dazed"),
    (r"(亲|吻|抱|贴|黏|蹭脸)", "soft smile, blush, half-closed eyes, affectionate"),
)


def mood_tags(text: str, base: str = "") -> str:
    """按台词里的情绪挑表情；抓不到就沿用按欲望值推出来的那一档。"""
    body = str(text or "")
    if not body:
        return base
    for pat, tags in MOOD_RULES:
        if re.search(pat, body):
            return tags
    return base




AFTERCARE_TOGETHER = (
    "1boy, 1girl, lying together, cuddling, girl resting head on his chest, "
    "close together, eyes closed, soft smile, relaxed, sleepy, messy hair, "
    "afterglow, sweat, cum on body, sheet over hips, from side, medium shot, bedroom"
)
AFTERCARE_ALONE = (
    "1girl, solo, lying on bed, on her back, one arm over eyes, relaxed, sleepy, "
    "messy hair, heavy blush, afterglow, sweat, cum on body, sheet over hips, "
    "from above, medium shot, bedroom"
)
_AFTERCARE_APART = re.compile(
    r"(转过身|背对我|背对着(我)?躺|自己躺|挪开|滚到一边|翻过身去|背过身|不理你)"
)


def aftercare_tags(text: str = "") -> str:
    """余韵的构图。她背过去了就单人，否则两个人贴着。"""
    return AFTERCARE_ALONE if _AFTERCARE_APART.search(text or "") else AFTERCARE_TOGETHER




SPOT_TAGS: dict[str, str] = {
    "浴室": "bathroom, shower, tiled floor, mirror, steam, water droplets",
    "浴缸": "bathtub, bathroom, water, foam, steam, tiles",
    "淋浴": "shower, bathroom, running water, steam, wet tiles",
    "厨房": "kitchen, counter, cabinets, tile floor, warm light",
    "灶台": "kitchen, kitchen counter, stove, cabinets, tile floor, warm light",
    "料理台": "kitchen, kitchen counter, cabinets, tile floor, warm light",
    "水槽": "kitchen, sink, kitchen counter, cabinets, tile floor, warm light",
    "餐桌": "dining table, dining room, chairs, warm light",
    "客厅": "living room, sofa, coffee table, soft light",
    "沙发": "living room, sofa, cushions, soft light",
    "书房": "study, desk, bookshelf, desk lamp, warm light",
    "阳台": "balcony, railing, night city, plants",
    "玄关": "entryway, door, shoes, dim light",
    "车里": "car interior, car seat, window, streetlight, night",
    "酒店": "hotel room, large bed, window, city view, warm lamp",
    "办公室": "office, desk, chair, window blinds, cool light",
    "教室": "classroom, desks, blackboard, window, afternoon light",
    "电梯": "elevator, metal walls, mirror, dim light",
    "楼梯": "stairwell, stairs, railing, dim light",
    "落地窗": "floor to ceiling window, city view, night, curtains",
    "镜子": "mirror, reflection",
    "梳妆台": "vanity, mirror, cosmetics, warm lamp",
    "衣柜": "wardrobe, open closet, clothes hanging",
}



ROOM_KEYS = {"浴室", "浴缸", "淋浴", "厨房", "灶台", "料理台", "水槽", "客厅", "书房", "阳台", "玄关",
             "车里", "酒店", "办公室", "教室", "电梯", "楼梯", "餐桌"}


def spot_tags(text: str) -> str:
    """从这句话里认出地点。房间优先；同类取文本里最后出现的那个。"""
    t = text or ""
    if not t:
        return ""
    room_tags, room_pos = "", -1
    prop_tags, prop_pos = "", -1
    for key, tags in SPOT_TAGS.items():
        pos = t.rfind(key)
        if pos < 0:
            continue
        if key in ROOM_KEYS:
            if pos > room_pos:
                room_tags, room_pos = tags, pos
        elif pos > prop_pos:
            prop_tags, prop_pos = tags, pos
    return room_tags or prop_tags
