"""Local turn director. Pure transitions: one turn, one beat, no provider calls."""
from dataclasses import dataclass
import re
from time import time
from collections import deque


_BOUNDARY = re.compile(r'不要|停(?:下|一下|止)?|疼|不行|等等|等一下|慢点|慢一点|轻点|轻一点|受不了|别动|别按|别碰')
def boundary(text):
    text = re.sub(r'不要停(?:下)?|别停(?:下)?|不停(?:地)?|停不下来', '', text or '')
    return bool(_BOUNDARY.search(text))

@dataclass(frozen=True)
class Beat:
    phase: str
    autonomy: str
    pace: str
    draw_hint: str
    tone: str
    allowed_acts: tuple
    since: float
    changed: bool
    blocked: bool
    why: str
    care: str

TONES = {"试探":"先留出回应空间，只问一件事。","迎合":"只回应当前动作，不另加动作。",
         "索求":"用第一人称表达一个愿望，不替别人决定。","失控":"用短句与停顿，不跨越任何边界。",
         "余韵":"简短安静，关注舒适，不推进情节。"}
def current(store, now=None, ttl=1800):
    """Projected beats expire without mutating state; never resume an abandoned phase."""
    now=time() if now is None else now
    beat=store.get("beat");ts=store.get("updated_at",store.get("since",0))
    if not beat or not isinstance(ts,(int,float)) or now<ts:return None
    if beat.phase=="aftercare":
        return beat if 0<=now-beat.since<240 else None
    return beat if now-ts<ttl else None

def step(store, text, *, intent="", active=False, arousal=0, progress=0, threshold=94, relation="初识", now=None, round_id=None, social_score=None):
    now = time() if now is None else now
    if round_id and round_id in store.get("turns",{}): return store["turns"][round_id]
    prev = store.get("phase","idle")
    if store.get("beat") and current(store,now) is None:
        prev="idle";store["quiet"]=0
    phase=prev; autonomy="react"; why="回应"; since=store.get("since",now)
    blocked = boundary(text)
    imperative=bool(re.search(r'过来|脱|跪好|别动|继续|给我|放下|穿上',text))
    lock=max(0,int(store.get("lock",0)))
    if blocked:
        lock=3; phase="aftercare"; autonomy="follow"; why="边界"; since=now
    elif lock:
        lock-=1; phase="aftercare"; autonomy="follow"; why="边界冷却"
    elif prev=="aftercare":
        phase="idle" if now-since>=240 else prev
    elif not active: phase="idle"
    elif prev=="climax": phase="aftercare"
    elif prev=="idle" and active and (intent in ("explicit","flirt") or imperative): phase="foreplay"
    elif prev=="foreplay" and re.search(r"进来|进入|插进",text): phase="penetration"
    elif prev=="penetration" and arousal>75: phase="peak"
    elif prev=="peak" and progress>=threshold: phase="climax"
    streak=0 if imperative or blocked or phase in ("idle","aftercare") else store.get("quiet",0)+1
    if not blocked and why!="边界冷却" and phase not in ("idle","aftercare"):
        if imperative: autonomy="follow"; why="明确指令"
        elif streak>=3 and (social_score is None or social_score>=45) and arousal>70 and relation in ("亲密","依赖") and store.get("autonomy")!="lead": autonomy="lead"; streak=0; why="允许单次主动"
    if phase!=prev: since=now
    age=max(0,now-since); care=("cleanup" if age<60 else "hold" if age<180 else "talk") if phase=="aftercare" else ""
    pace="slow" if phase in ("idle","foreplay","aftercare") else "urgent" if phase in ("peak","climax") else "steady"
    tone="余韵" if phase=="aftercare" else "试探" if phase=="idle" else "索求" if autonomy=="lead" else "失控" if phase=="climax" else "迎合"
    shot="none" if phase=="idle" or blocked or why=="边界冷却" else "medium shot" if phase in ("aftercare","foreplay") else "close-up"
    beat=Beat(phase,autonomy,pace,shot,tone,("stop",) if blocked or phase=="aftercare" else ("respond",) if autonomy!="lead" else ("suggest",),since,phase!=prev,blocked or why=="边界冷却",why,care)
    hist=store.setdefault("log",deque(maxlen=6));hist.append((now,phase,autonomy,why))
    store.update(phase=phase,autonomy=autonomy,since=since,updated_at=now,quiet=streak,lock=lock,beat=beat)
    if round_id:
        turns=store.setdefault("turns",{});turns[round_id]=beat
        if len(turns)>12:del turns[next(iter(turns))]
    return beat
