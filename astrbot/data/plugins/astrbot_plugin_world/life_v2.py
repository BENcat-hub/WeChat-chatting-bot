"""Deterministic-at-clock local fiction simulation; no I/O or provider calls."""
from datetime import datetime, date
import random
import re

LIFE = (
    ("music","在窗边写歌","客厅",60,False),("bath","在泡澡","浴室",40,True),
    ("noodle","在厨房煮面","厨房",35,True),("balcony","在阳台发呆","阳台",15,True),
    ("album","在翻旧相册","卧室",45,False),("drama","在追老剧","客厅",90,False),
    ("piano","在弹琴","客厅",50,False),("clean","在收拾房间","卧室",30,False))
ROOMS={"卧室":["旧书","窗帘","台灯"],"浴室":["浴缸","镜子","花洒"],"厨房":["冰箱","水壶","砧板"],
       "客厅":["沙发","地毯","唱片","窗"],"阳台":["晾衣绳","小凳","栏杆"]}
AMBIENT=("楼下的猫在叫","楼道有人经过","远处有车驶过","风吹过窗边的树","隔壁关上了门")
STAGES=("初识","熟悉","亲密","依赖")
def number(x,default=0):
    try:return float(x) if -1e14<float(x)<1e14 else default
    except (TypeError,ValueError,OverflowError):return default
def day(ts):return datetime.fromtimestamp(ts).date()
def _map(info,key):
    if not isinstance(info.get(key),dict):info[key]={}
    return info[key]
def interaction(info,now,total=0,promises=0):
    r=_map(info,"relation");today=day(now).toordinal();last=int(number(r.get("last_day")));old=r.copy()
    days=int(number(r.get("days"))) if last==today else int(number(r.get("days")))+1 if last==today-1 else 1
    level=STAGES.index(r["stage"]) if r.get("stage") in STAGES else 0
    
    if last and today-last>=30 and r.get("demoted_for")!=last:
        level=max(0,level-1);r["demoted_for"]=last
        r["count_floor"]=int(number(total));r["promise_floor"]=int(number(promises))
    level=max(level,*(i for i in range(4) if days>=(0,7,30,90)[i] or number(total)-number(r.get("count_floor"))>=(0,10,50,150)[i] or number(promises)-number(r.get("promise_floor"))>=(0,1,5,15)[i]))
    if r.get("stage")!=STAGES[level]:r["since"]=now
    r.update(stage=STAGES[level],days=days,last_day=today)
    return r!=old
_OBJECT_ROOM = (*ROOMS, "玄关")
_OBJECT_ROOMS = "|".join(_OBJECT_ROOM)
_OBJECT_HEAD = re.compile(rf"^(?:(我|你|请你|请))?(?:在({_OBJECT_ROOMS})(?:里|上)?)?(.*?)$")
_OBJECT_ASSERTION = re.compile(r"^(?:已经|刚刚|刚|亲手)")

_OBJECT_FORMS = tuple((re.compile(cmd), re.compile(done), key, value) for cmd,done,key,value in (
    (r"关(?:掉|上)?(?:台灯|灯)|把(?:台灯|灯)关(?:掉|上)?(?:了)?",
     r"关(?:掉|上)?了(?:台灯|灯)|关(?:掉|上)?(?:台灯|灯)了|把(?:台灯|灯)关(?:掉|上)?了","灯","关"),
    (r"开(?:一下)?(?:台灯|灯)|打开(?:台灯|灯)|把(?:台灯|灯)(?:打开|开起来|开)(?:了)?",
     r"(?:打开|开)了(?:台灯|灯)|(?:打开|开)(?:台灯|灯)了|把(?:台灯|灯)(?:打开|开)了","灯","开"),
    (r"放(?:点|首|一首)?(?:音乐|歌)",
     r"放了(?:点|首|一首)?(?:音乐|歌)|放(?:点|首|一首)?(?:音乐|歌)了","唱片","播放"),
    (r"(?:拉上|关上)窗帘|把窗帘(?:拉上|关上)",
     r"(?:拉上|关上)(?:了)?窗帘(?:了)?|把窗帘(?:拉上|关上)(?:了)?|把窗帘(?:拉|关)了","窗帘","合"),
    (r"(?:拉开|打开)窗帘|把窗帘(?:拉开|打开)",
     r"(?:拉开|打开)(?:了)?窗帘(?:了)?|把窗帘(?:拉开|打开)(?:了)?|把窗帘开了","窗帘","开"),
))
_OBJECT_TOPIC = re.compile(
    r"(?:把[^。！？；\n]{0,12}(?:台灯|灯|窗帘)[^。！？；\n]{0,6}(?:关|开|拉))"
    r"|(?:(?:关|开|拉)[^。！？；\n，,]{0,5}(?:台灯|灯|窗帘))"
    r"|(?:放[^。！？；\n，,]{0,5}(?:音乐|歌))"
)
_OBJECT_LOCATION = re.compile(
    rf"(?:在|去|到|回)(?:了)?(?:{_OBJECT_ROOMS})(?:里|上|后|之后|那儿|那边)?"
)

_EXPLICIT_MOVE = re.compile(
    rf"^\s*((?:我|我们)(?:已经|刚刚|刚)?(?:走到了?|走进了?|走回了?|回到了?|到了|进了|去了)"
    rf"(?:{_OBJECT_ROOMS})(?:里|了)?)"
)
_MOVE_NOT_COMMITTED = re.compile(r"如果|假如|要是|万一|要不要|怎么|能不能|一会儿?|明天|后天|以后|之后|后再|然后再")

def object_movement_text(text):
    """Remove a location-bearing object clause, without swallowing independent actions.
    
    E.g. ‘我在厨房关了灯’ reports an object, not arrival; ‘过来吧。窗帘开着吗？’
    still contains an independent summons which must retain the existing behavior.
    """
    parts = re.split(r"([。！？!?；;\n])", text)
    kept = []
    for i in range(0, len(parts), 2):
        clause = parts[i]
        location = _OBJECT_LOCATION.search(clause)
        obj = _OBJECT_TOPIC.search(clause)
        if location and obj and abs(location.start() - obj.start()) <= 36:
            
            
            move = _EXPLICIT_MOVE.match(clause)
            suffix = parts[i + 1] if i + 1 < len(parts) else ""
            if move and suffix not in ("?", "？") and not _MOVE_NOT_COMMITTED.search(clause):
                kept.append(move[1] + suffix)
            continue
        kept.append(clause + (parts[i + 1] if i + 1 < len(parts) else ""))
    return "".join(kept).strip()

def object_change(info, text):
    if not isinstance(info, dict) or not isinstance(text, str) or len(text)>100:
        return False
    trim=lambda s: s.strip().rstrip("。！.!").strip()
    body=trim(text)
    if body.startswith(("(","（")):
        close={"(":")","（":"）"}[body[0]]
        if not body.endswith(close):
            return False
        body=trim(body[1:-1])
    match=_OBJECT_HEAD.fullmatch(body)
    if not match:
        return False
    actor,declared,action=match.groups()
    completed = False
    if actor=="我":
        
        moved_marker=_OBJECT_ASSERTION.match(action)
        completed = bool(moved_marker and moved_marker[0] != "亲手")
        if not declared and moved_marker:
            reaffirmed=_OBJECT_HEAD.fullmatch(action[moved_marker.end():])
            if reaffirmed and not reaffirmed[1] and reaffirmed[2]:
                declared,action=reaffirmed[2],reaffirmed[3]
        marker=_OBJECT_ASSERTION.match(action)
        completed = completed or bool(marker and marker[0] != "亲手")
        action=_OBJECT_ASSERTION.sub("",action,count=1)
    choice=next(((key,value) for command,done,key,value in _OBJECT_FORMS
                 if ((done.fullmatch(action) or (completed and command.fullmatch(action)))
                     if actor=="我" else command.fullmatch(action))),None)
    if not choice:
        return False
    p=info.get("presence")
    at_home=p.get("at_home") is True if isinstance(p,dict) else False
    if actor=="我":
        room=info.get("place") if at_home else None
    else:
        her=info.get("her_place")
        room=her if her not in (None,"") else info.get("place") if at_home else None
    if not isinstance(room,str) or room not in _OBJECT_ROOM or declared not in (None,room):
        return False
    scene=info.get("scene_obj",{})
    if not isinstance(scene,dict):
        return False
    items=scene.get(room,{})
    if not isinstance(items,dict):
        return False
    key,val=choice
    if items.get(key)==val:
        return False
    items[key]=val
    scene[room]=items
    info["scene_obj"]=scene
    return True
def cycle(info,now):
    body=_map(info,"body");c=_map(body,"cycle");today=day(now).toordinal()
    if c.get("ordinal")==today:return False
    n=max(21,min(35,int(number(c.get("len"),29))));old=int(number(c.get("ordinal"),today))
    d=(max(1,int(number(c.get("day"),1)))-1+max(0,today-old))%n+1
    c.update(day=d,len=n,ordinal=today,phase="经期" if d<=5 else "卵泡" if d<n-15 else "排卵" if d<=n-12 else "黄体")
    body.setdefault("temperature",36.6);return True
def awake_hours(local: datetime) -> float:
    """Civil hours since the last 06:30; minute precision, including after midnight."""
    return ((local.hour * 60 + local.minute - (6 * 60 + 30)) % (24 * 60)) / 60.0


def sleeping(local: datetime) -> bool:
    return awake_hours(local) > 17


def _phase(info, local, scene=None):
    presence = info.get("presence")
    if isinstance(presence, dict) and presence.get("at_home") is False:
        return "away"
    if scene is None:
        
        
        saved = info.get("phase")
        if saved in ("intimate", "aftercare"):
            return saved
    elif scene:
        return "aftercare" if scene == "aftercare" else "intimate"
    return "sleep" if sleeping(local) else "idle"


def visible(info, now, legacy=False, *, local=None):
    """Pure projection shared by prompt, mobile and command (no simulation or writes)."""
    a=info.get("activity" if legacy else "activity_v2")
    room=info.get("her_place") or info.get("place")
    p=info.get("presence")
    if legacy:
        saved=info.get("phase")
        phase="away" if isinstance(p,dict) and p.get("at_home") is False else saved if saved in ("intimate","aftercare","sleep") else "idle"
    else:
        phase=_phase(info,datetime.fromtimestamp(now) if local is None else local)
    hold=number(info.get("activity_hold_until"))
    if phase!="idle" or now < hold <= now+172800 or not room or not isinstance(a,dict) or a.get("room")!=room or number(a.get("ends_at",a.get("end")))<=now:
        return {}, phase
    if not legacy and _legacy_sleep_start(info, a):
        return {}, phase
    return a,"activity"

COMPLETION_GRACE = 300
_ACTIVITY_CATALOGUE = {key: (label, room, minutes) for key, label, room, minutes, _ in LIFE}


def _legacy_sleep_start(info, activity):
    """Only reject an old night start when the native schedule proves its origin."""
    ident = activity.get("id")
    spec = _ACTIVITY_CATALOGUE.get(ident) if isinstance(ident, str) else None
    recent = info.get("life_recent")
    start, end = info.get("life_v2_at"), activity.get("ends_at")
    if (not spec or activity.get("label") != spec[0] or activity.get("room") != spec[1]
            or not isinstance(recent, list) or not recent or recent[-1] != ident
            or type(start) not in (int, float) or type(end) not in (int, float)
            or number(start) <= 0 or number(end) != start + spec[2] * 60):
        return False
    try:
        return sleeping(datetime.fromtimestamp(start))
    except (OSError, OverflowError, ValueError):
        return False


def recent_completion(info, now, phase=None):
    """Canonical natural finish at the stored deadline, never a transition/write."""
    presence = info.get("presence")
    if (isinstance(presence,dict) and presence.get("at_home") is False
        or phase in ("away","sleep","aftercare","intimate")
        or info.get("phase") in ("away","sleep","aftercare","intimate")):
        return None
    active = info.get("activity_v2")
    candidate = active if isinstance(active,dict) and active else info.get("activity_v2_done")
    if not isinstance(candidate,dict):
        return None
    ident = candidate.get("id")
    spec = _ACTIVITY_CATALOGUE.get(ident) if isinstance(ident,str) else None
    room = info.get("her_place") or info.get("place")
    ended = number(candidate.get("ends_at" if candidate is active else "ended_at"))
    if not spec or room != spec[1] or candidate.get("room") != room or not ended or not 0 <= now-ended < COMPLETION_GRACE:
        return None
    
    
    if sleeping(datetime.fromtimestamp(ended)) or (candidate is active and _legacy_sleep_start(info, candidate)):
        return None
    for key in ("activity_hold_until","activity_mute_before"):
        hold = number(info.get(key))
        if ended < hold <= now+172800:
            return None
    return {"id":ident,"room":room,"ended_at":ended}

def completion_line(record):
    spec = _ACTIVITY_CATALOGUE.get(record["id"]) if record else None
    return f"你刚结束了「{spec[0].removeprefix('在')}」这件事。" if spec else ""

def tick(info,now,scene="",rng=None,*,hold_new_activity=False):
    rng=rng or random;dirty=cycle(info,now); old_phase=info.get("phase");dt=datetime.fromtimestamp(now)
    a=info.get("activity_v2");a=a if isinstance(a,dict) else {}
    phase=_phase(info,dt,scene or "")
    log=""; clock=number(info.get("life_v2_at")); ends=number(a.get("ends_at"))
    done = recent_completion(info,now,phase)
    if done is not None and done != info.get("activity_v2_done"):
        info["activity_v2_done"] = done
        dirty = True
    elif done is None and "activity_v2_done" in info:
        info.pop("activity_v2_done")
        dirty = True
    here=info.get("her_place") or info.get("place")
    hold=number(info.get("activity_hold_until"))
    if a and (a.get("room")!=here or ends<=now or now<hold<=now+172800 or _legacy_sleep_start(info,a)):
        info.pop("activity_v2",None);dirty=True
        if a.get("room")!=here:
            info["activity_hold_until"]=max(now+300,hold if now<hold<=now+172800 else 0)
        a={}
    if phase in ("idle","activity"):
        if a and ends>now and a.get("room")==here:phase="activity"
        elif (not hold_new_activity and done is None
                and not now<number(info.get("activity_hold_until"))<=now+172800
                and (now-clock>=1200 or clock>now)):
            info["life_v2_at"]=now;items=[row for row in LIFE if (dt.hour<23 or row[4])]
            seen=info.get("life_recent");seen=seen if isinstance(seen,list) else []
            least=min((seen.count(r[0]) for r in items)); items=[r for r in items if seen.count(r[0])==least]
            pick=rng.choices(items,weights=[2 if row[2]==info.get("place") else 1 for row in items],k=1)[0]
            key,label,room,minutes,_=pick
            info["activity_v2"]={"id":key,"label":label,"room":room,"ends_at":now+minutes*60}
            info["life_recent"]=(seen+[key])[-8:];info["her_place"]=room;phase="activity";log=f"她{label}";dirty=True
    elif a:info.pop("activity_v2",None);dirty=True
    if now>=number(info.get("ambient_until")) or number(info.get("ambient_until"))>now+3600:
        info["ambient"] = rng.choice(AMBIENT);info["ambient_until"]=now+rng.randint(1800,3600);dirty=True
    info["phase"]=phase
    return dirty or phase!=old_phase,log
def prompt(info,rng=None):
    room=info.get("her_place") or info.get("place");obj=(info.get("scene_obj") or {}).get(room,{}) if isinstance(info.get("scene_obj"),dict) else {}
    parts=["手边："+ "、".join(str(k)+":"+str(v) for k,v in obj.items())] if isinstance(obj,dict) and obj else []
    if not parts and room in ROOMS and (rng or random).random()<.08:parts.append("手边："+(rng or random).choice(ROOMS[room]))
    c=(info.get("body") or {}).get("cycle",{}) if isinstance(info.get("body"),dict) else {}
    if isinstance(c,dict) and c.get("phase")=="经期":parts.append("今天肚子有点坠。")
    return "；".join(parts)
