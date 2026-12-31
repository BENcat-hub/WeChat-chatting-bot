# -*- coding: utf-8 -*-
"""翻唱后处理：去噪 → 音色回补 → 人声门控 → 动态对齐 → 去齿音。

2026-11-04 按会话 session-56b24645-3946-4abf-b8cb-6d2619948980 的**最终版**
重写（早期 docs 里的参数已经过时）。常数全部走 BACKEND_* 环境变量，默认值
就是那一版调完之后定下来的值：

    DENOISE_STRENGTH 1.6   GATE_FLOOR 0.12    TIMBRE_DYN 1  TIMBRE_MAX_DB 6
    DYN_MAX_DB 8  DYN_SMOOTH 3  DEESS_THR 1.8  DEESS_FLOOR 0.65  HF_CUT 0.85
    NOISE_SCALE 0.26(wide)  F0_REPAIR 1

生产顺序（与旧版一致）：

    denoise_vocals(demucs 人声) -> svc(harvest) -> restore_timbre
    -> melody_mask/gap_mask -> apply_vocal_gate -> match_dynamics
    -> clean_vocal_output -> mix
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import uniform_filter1d

try:
    import librosa
except Exception:  # pragma: no cover
    librosa = None

HOP_S = 0.02
N_FFT = 1024
HOP = 256

# 2026-11-18：默认 0.6（原 0）。0 完全不降噪 → svc 的沙粒全留着；1.6 曾把气声
# 削成音乐噪声。0.6 = 谱减强度约为 1.6 的 37.5%，压颗粒但留换气。
DENOISE_STRENGTH = float(os.environ.get("BACKEND_DENOISE_STRENGTH", "1.3"))
GATE_FLOOR = float(os.environ.get("BACKEND_GATE_FLOOR", "0.08"))
# 2026-11-18：门控模式。full=按帧能量衰减（旧行为，会把气声压掉）；
# voicing=只静音长间隙/无音高帧，不按能量衰减（保气息）；off=不门控。
PP_GATE_MODE = os.environ.get("BACKEND_PP_GATE_MODE", "legacy").strip().lower()
TIMBRE_DYN = int(os.environ.get("BACKEND_TIMBRE_DYN", 0))
TIMBRE_MAX_DB = float(os.environ.get("BACKEND_TIMBRE_MAX_DB", 3))
DYN_MAX_DB = float(os.environ.get("BACKEND_DYN_MAX_DB", "8"))
# 逐帧 20ms 的增益修正是「颗粒感/忽大忽小」的直接来源（实测 20-80Hz 调制能量
# 是静态增益的 3.4 倍），所以默认把平滑拉到 15 帧（300ms）、上限压到 6dB。
DYN_SMOOTH = int(os.environ.get("BACKEND_DYN_SMOOTH", "20"))
DEESS_THR = float(os.environ.get("BACKEND_DEESS_THR", 2.6))
DEESS_FLOOR = float(os.environ.get("BACKEND_DEESS_FLOOR", 0.85))
HF_CUT = float(os.environ.get("BACKEND_HF_CUT", 1.0))
HF_TILT_DB = float(os.environ.get("BACKEND_HF_TILT_DB", 0.0))
HF_TILT_FROM = float(os.environ.get("BACKEND_HF_TILT_FROM", 8000.0))
NOISE_SCALE_PRESETS = {"wide": 0.26, "normal": 0.32}
NOISE_SCALE = float(os.environ.get(
    "BACKEND_NOISE_SCALE", NOISE_SCALE_PRESETS.get(
        os.environ.get("BACKEND_PRESET", "wide"), 0.26)))
F0_REPAIR = int(os.environ.get("BACKEND_F0_REPAIR", 1))
# 2026-10-28 调参结论：辅音移植 0.6 会把原唱音色成片混回来（7-12k 相关性 0.75），
# 改成 0.10 且只在「原唱无音高」的帧上移植，既保咬字瞬态又不带原唱的音高段。
CONS_RATIO = float(os.environ.get("BACKEND_CONS_RATIO", 0.10))
REF_VOICING_MIN, REF_VOICING_MAX = 53.0, 900.0


# --------------------------------------------------------------------- 基础

def _read(path: Path) -> tuple[np.ndarray, int]:
    y, sr = sf.read(str(path), dtype="float32", always_2d=True)
    return y.mean(axis=1), int(sr)


def _write(path: Path, y: np.ndarray, sr: int) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    y = np.nan_to_num(y, nan=0.0, posinf=0.0, neginf=0.0)
    sf.write(str(path), np.clip(y, -1.0, 1.0), sr)
    return path


def _stft(y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    S = librosa.stft(y, n_fft=N_FFT, hop_length=HOP, window="hann")
    return np.abs(S), np.angle(S)


def _istft(mag: np.ndarray, phase: np.ndarray, length: int) -> np.ndarray:
    return librosa.istft(mag * np.exp(1j * phase), hop_length=HOP, length=length)


def frame_rms_db(y: np.ndarray, sr: int, hop_s: float = HOP_S) -> np.ndarray:
    hop = max(1, int(sr * hop_s))
    n = max(1, int(np.ceil(len(y) / hop)))
    pad = np.pad(y, (0, n * hop - len(y)))
    frames = pad[: n * hop].reshape(n, hop)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    return 20.0 * np.log10(rms + 1e-9)


def _resample_gate(gate: np.ndarray, n_samples: int) -> np.ndarray:
    if gate.size == 0:
        return np.ones(n_samples, dtype=np.float32)
    idx = np.linspace(0, gate.size - 1, n_samples)
    lo = np.floor(idx).astype(int)
    hi = np.minimum(lo + 1, gate.size - 1)
    frac = idx - lo
    return (gate[lo] * (1 - frac) + gate[hi] * frac).astype(np.float32)


def melody_mask(reference: Path, n_frames: int | None = None,
                hop_s: float = HOP_S) -> np.ndarray:
    """按参考人声的能量包络判断“这一刻到底有没有在唱”。"""
    y, sr = _read(reference)
    hop = max(1, int(sr * hop_s))
    db = frame_rms_db(y, sr, hop_s)
    if n_frames:
        db = np.interp(np.linspace(0, 1, n_frames), np.linspace(0, 1, db.size), db)
    if db.size == 0:
        return np.zeros(n_frames or 0, dtype=np.float32)
    top = float(np.percentile(db, 95))
    # 2026-11-06：-32dB/12dB 太狠，轻声长音（真在唱）被整段判成静音 →
    # 人声被切掉一截、听感跑调且「中气不足」。放宽到 -45dB、斜坡 15dB。
    mask = np.clip((db - (top - 45.0)) / 15.0, 0.0, 1.0)
    return uniform_filter1d(mask, size=max(1, int(0.12 / hop_s)), mode="nearest")


def gap_mask(reference: Path, n_frames: int, max_gap_s: float = 0.45,
             hop_s: float = HOP_S) -> np.ndarray:
    """短于 max_gap_s 的静音缝填平，避免字尾被削得太干。"""
    mm = melody_mask(reference, n_frames, hop_s) > 0.5
    out = mm.astype(np.float32)
    gap = int(max_gap_s / hop_s)
    i = 0
    n = len(mm)
    while i < n:
        if mm[i]:
            i += 1
            continue
        j = i
        while j < n and not mm[j]:
            j += 1
        if 0 < i and j < n and (j - i) <= gap:
            out[i:j] = 1.0
        i = j
    return uniform_filter1d(out, size=max(1, int(0.04 / hop_s)), mode="nearest")


# --------------------------------------------------------------------- 各阶段

def denoise_vocals(src: Path, dst: Path, strength: float | None = None) -> Path:
    strength = DENOISE_STRENGTH if strength is None else float(strength)
    y, sr = _read(src)
    if y.size == 0:
        return _write(dst, y, sr)
    mag, phase = _stft(y)
    energy = mag.mean(axis=0)
    quiet = energy <= np.percentile(energy, 20)
    noise = np.median(mag[:, quiet], axis=1, keepdims=True) + 1e-9
    clean = np.maximum(mag - strength * noise, 0.02 * mag)
    # 掩蔽沿着时间轴平滑一点，避免“水声”起伏
    clean = uniform_filter1d(clean, size=3, axis=1, mode="nearest")
    return _write(dst, _istft(clean, phase, len(y)), sr)


def _ref_uv_weight(reference: Path, n_frames: int, hop_s: float) -> np.ndarray:
    """原唱每一帧「无音高」的权重（1=气声/辅音，0=唱出来的音高段）。

    用 parselmouth 判浊音（53-900 Hz，voicing_threshold 0.6）。判不出来就返回全 0，
    也就是「宁可不移植」，绝不把原唱音高段混进成品。
    """
    try:
        import parselmouth
        from parselmouth.praat import call as praat_call
    except Exception:  # noqa: BLE001
        return np.zeros(n_frames, dtype=np.float32)
    try:
        y, sr = _read(reference)
        snd = parselmouth.Sound(y.astype(np.float64), sampling_frequency=sr)
        pitch = praat_call("To Pitch", snd, hop_s, REF_VOICING_MIN, REF_VOICING_MAX)
        f0 = np.nan_to_num(pitch.selected_array["f0"], nan=0.0)
        voiced = (f0 > 0.0).astype(np.float32)
        if voiced.size == 0:
            return np.zeros(n_frames, dtype=np.float32)
        idx = np.clip(np.linspace(0, voiced.size - 1, n_frames).astype(int), 0, voiced.size - 1)
        return (1.0 - voiced[idx]).astype(np.float32)
    except Exception:  # noqa: BLE001
        return np.zeros(n_frames, dtype=np.float32)


def restore_timbre(converted: Path, reference: Path, dst: Path,
                   cons_ratio: float | None = None) -> Path:
    """把原唱的音色倾向「轻量」挪过来：只补气声/辅音段，不动音高段。

    10-28 的实测：整段 LTAS 移植（0.6 权重）会把原唱的 6-16 kHz 波形叠回来，
    两个歌手的齿音互拍频 → 用户听到的「撕裂 / 颗粒」。这里权重降到 0.10，
    并且乘上「原唱无音高帧」掩码，只覆盖真正是辅音的帧。
    """
    ratio = CONS_RATIO if cons_ratio is None else float(cons_ratio)
    y, sr = _read(converted)
    if y.size == 0 or ratio <= 0:
        return _write(dst, y, sr)
    ref, sr2 = _read(reference)
    if sr != sr2 or ref.size == 0:
        return _write(dst, y, sr)
    c_db = frame_rms_db(y, sr)
    r_db = frame_rms_db(ref, sr)
    n = min(c_db.size, r_db.size)
    uv_w = _ref_uv_weight(reference, n, HOP_S)
    if float(uv_w.mean()) <= 0.0:
        return _write(dst, y, sr)
    mag, phase = _stft(y)
    ref_mag, _ = _stft(ref)
    c_l = 20 * np.log10(mag.mean(axis=1) + 1e-9)
    r_l = 20 * np.log10(ref_mag.mean(axis=1) + 1e-9)
    diff = uniform_filter1d(r_l - c_l, size=9, mode="nearest")
    diff = np.clip(diff, -TIMBRE_MAX_DB, TIMBRE_MAX_DB) * ratio
    gain = 10 ** (diff / 20.0)
    frames = mag.shape[1]
    w = np.interp(np.linspace(0, 1, frames), np.linspace(0, 1, uv_w.size), uv_w)
    mag = mag * (gain[:, None] ** w[None, :])
    return _write(dst, _istft(mag, phase, len(y)), sr)


def _smooth_attack_release(x: np.ndarray, hop_s: float,
                           attack_s: float = 0.02, release_s: float = 0.28) -> np.ndarray:
    """起音跟得快、收尾放得慢：字头不被削薄，字尾和换气不会被「切断」。"""
    a = float(np.exp(-hop_s / max(1e-6, attack_s)))
    r = float(np.exp(-hop_s / max(1e-6, release_s)))
    out = np.empty_like(x)
    prev = 0.0
    for i, v in enumerate(x):
        coef = a if v > prev else r
        prev = coef * prev + (1.0 - coef) * v
        out[i] = prev
    return out



def _onset_window(db: np.ndarray, hop_s: float, rise_db: float = 8.0,
                  look_back_s: float = 0.10, hold_s: float = 0.14,
                  tail_s: float = 0.06) -> np.ndarray:
    """标记"真正的字头"：原唱电平在 100ms 内抬升 >=8dB 的位置，向前后各撑开一点。

    2026-11-22：之前"字头保命闸"是**整段常开**的（只要原唱电平高于 p95-45dB 就给 0.6 下限），
    结果间奏里 demucs 漏出来的人声残响也拿到了 0.6，用户听到"间奏还有人声"。
    现在只有真起音（辅音/爆破）附近才开保命，其余照常压掉。
    """
    n = int(db.size)
    mask = np.zeros(n, dtype=bool)
    if n == 0:
        return mask
    back = max(1, int(look_back_s / hop_s))
    for i in range(back, n):
        if db[i] - db[i - back] >= rise_db:
            mask[i] = True
    if not mask.any():
        return mask
    hold = max(1, int(hold_s / hop_s))
    tail = max(1, int(tail_s / hop_s))
    out = mask.copy()
    for k in range(1, hold + 1):
        out[k:] |= mask[:-k]
    for k in range(1, tail + 1):
        out[:-k] |= mask[k:]
    return out

def apply_vocal_gate(converted: Path, reference: Path, dst: Path,
                     lyric_gate: np.ndarray | None = None,
                     gap_gate: np.ndarray | None = None) -> Path:
    y, sr = _read(converted)
    hop_s = HOP_S
    n = max(1, int(len(y) / (sr * hop_s)))
    db = frame_rms_db(y, sr, hop_s)
    db = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, db.size), db)
    ref_level = float(np.percentile(db, 95))
    # 2026-11-20（第二次）：门控必须以**原唱**判定"这一段到底有没有人声"。
    # 只看 SVC 输出的能量没用 —— 它在该静音处也会凭空唱，能量还不小。
    # 而且必须按"成段"处理：单帧硬零会被后面的 attack/release 抹回去，
    # 于是前奏/间奏还是能听到人声。这里先找连续静音段（>=120ms），
    # 整段置 0，再给 60ms 淡入淡出，避免字头被切。
    ref_silence_mask = np.zeros(n, dtype=bool)
    try:
        ref, sr_ref = _read(reference)
        db_ref = frame_rms_db(ref, sr_ref, hop_s)
        db_ref = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, db_ref.size), db_ref)
        ref_top = float(np.percentile(db_ref, 95))
        # 2026-11-21：阈值从 -25dB/120ms 放宽到 -45dB/250ms，并且两端各让 40/80ms，
        # 否则轻声字头、字间气口全被整段清零（用户："每句首字咬字怪"）。
        quiet = db_ref < (ref_top - 45.0)
        min_run = max(1, int(0.25 / hop_s))
        i = 0
        while i < n:
            if quiet[i]:
                j = i
                while j < n and quiet[j]:
                    j += 1
                if j - i >= min_run:
                    _a = i + int(0.04 / hop_s)
                    _b = max(_a + 1, j - int(0.08 / hop_s))
                    ref_silence_mask[_a:_b] = True
                i = j
            else:
                i += 1
    except Exception:
        pass
    energy_gate = np.clip((db - (ref_level - 40.0)) / 10.0, GATE_FLOOR, 1.0)
    mm = melody_mask(reference, n, hop_s)
    # 真长静音（间奏/前奏/尾奏，>0.9s）才压到 0；其余地方保底 0.30，
    # 否则轻声、换气、字尾都会被切掉 —— 2026-11-06 用户的「切得太死/中气不足」。
    long_gap = gap_mask(reference, n, max_gap_s=0.9, hop_s=hop_s)
    if lyric_gate is not None and len(lyric_gate) == n:
        allowed = np.maximum(long_gap.astype(np.float32), lyric_gate.astype(np.float32))
        if gap_gate is not None and len(gap_gate) == n:
            allowed = np.maximum(allowed, gap_gate.astype(np.float32) * mm)
    else:
        allowed = long_gap.astype(np.float32)
    # 2026-11-18：原来非音高帧一律留 0.30，导致间奏/无人声段还有 30% 人声残留
    # （用户："没有了无人声部分静音"）。现在用**参考人声的能量**区分：
    #   参考本来就安静（低于 ref_p95-45dB）→ 压到 0.02（真静音）
    #   参考有能量但没音高（换气/字尾/气声）→ 仍留 0.30，保住气口
    try:
        ref, sr_ref = _read(reference)
        db_ref = frame_rms_db(ref, sr_ref, hop_s)
        db_ref = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, db_ref.size), db_ref)
        ref_top = float(np.percentile(db_ref, 95))
        quiet_ref = db_ref < (ref_top - 45.0)
    except Exception:
        quiet_ref = np.zeros(n, dtype=bool)
    sung = np.where(mm > 0.5, 1.0, np.where(quiet_ref, 0.02, 0.30))
    allowed = allowed * sung
    allowed = _smooth_attack_release(allowed, hop_s)
    if PP_GATE_MODE == "legacy" and ref_silence_mask.any():
        fade = max(1, int(0.06 / hop_s))
        m = ref_silence_mask.astype(np.float32).copy()
        for k in range(1, fade + 1):
            w = 1.0 - k / (fade + 1.0)
            m[k:] = np.maximum(m[k:], ref_silence_mask[:-k] * (1.0 - w))
            m[:-k] = np.maximum(m[:-k], ref_silence_mask[k:] * (1.0 - w))
        allowed = allowed * (1.0 - m)
    if PP_GATE_MODE == "off":
        return _write(dst, y, sr)
    if PP_GATE_MODE == "legacy":
        # 误删前那套：只看原唱能量包络（ref_p95-40dB 起 10dB 斜坡，地板 0.08）。
        # 2026-11-20（第三次）：**再乘一层"原唱这里有没有音高"的掩码**。
        # 原因是 demucs 分出来的人声轨在前奏/间奏有 -44dB 左右的泄漏，
        # 只按能量判静音永远判不出来；而 SVC 在那段会凭空唱（-27dB）。
        # 用原唱的 melody_mask 做判据最直接：原唱没有音高 = 不是在唱。
        # 掩码先膨胀 ~120ms 再平滑，字头/辅音不会被切掉。
        mm_soft = mm.astype(np.float32).copy()
        dil = max(1, int(0.12 / hop_s))
        for k in range(1, dil + 1):
            mm_soft[k:] = np.maximum(mm_soft[k:], mm[:-k])
            mm_soft[:-k] = np.maximum(mm_soft[:-k], mm[k:])
        mm_soft = _smooth_attack_release(mm_soft, hop_s, attack_s=0.01, release_s=0.10)
        # 斜坡直接架在**原唱**电平上（不是 SVC 输出）：demucs 泄漏约 -53dB，
        # 一唱 -19dB，取 p95-25dB 起 10dB 斜坡，泄漏段必然归 0，轻声仍按比例留。
        try:
            _ry, _rs = _read(reference)
            _dbr = frame_rms_db(_ry, _rs, hop_s)
            _dbr = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, _dbr.size), _dbr)
            _top = float(np.percentile(_dbr, 95))
            ref_gate = np.clip((_dbr - (_top - 25.0)) / 10.0, 0.0, 1.0)
        except Exception:
            ref_gate = energy_gate
        gate = ref_gate * np.maximum(mm_soft, 0.0)
        # 2026-11-21：字头（辅音/清声母）没有音高，被 mm_soft 判成"没在唱"，
        # 于是每句第一个字被压掉 → 用户听到"咬字怪"。这里给辅音单独一条通路：
        # 只按**原唱能量**开闸（比真静音高 15dB 以上就算有字头），上限 0.8，
        # 且在音高掩码已开的地方不参与（不削弱正常演唱）。
        _consonant = (np.clip((_dbr - (_top - 45.0)) / 12.0, 0.0, 1.0)
                      * (mm_soft < 0.25) * _onset_window(_dbr, hop_s))
        gate = np.maximum(gate, 0.8 * _consonant)
        # 再补一刀：原唱电平比 p95 低 45dB 以上、且持续 >=150ms 的段直接归 0（原先 -30dB/100ms 会连字头一起切）。
        # demucs 的人声轨在前奏/间奏会漏出 -50dB 上下的伴奏残响，倾斜斜坡
        # 只能压到 0.1 左右（听感上仍是"有人在哼"），必须硬清零。
        try:
            _strict = _dbr < (_top - 45.0)
            _minrun = max(1, int(0.15 / hop_s))
            _i = 0
            strict_silence = np.zeros(n, dtype=bool)
            while _i < n:
                if _strict[_i]:
                    _j = _i
                    while _j < n and _strict[_j]:
                        _j += 1
                    if _j - _i >= _minrun:
                        _j2 = max(_i + 1, _j - int(0.06 / hop_s))
                        strict_silence[_i:_j2] = True
                    _i = _j
                else:
                    _i += 1
            if strict_silence.any():
                _fade = max(1, int(0.05 / hop_s))
                _m = strict_silence.astype(np.float32).copy()
                for _k in range(1, _fade + 1):
                    _w = 1.0 - _k / (_fade + 1.0)
                    _m[_k:] = np.maximum(_m[_k:], strict_silence[:-_k] * (1.0 - _w))
                    _m[:-_k] = np.maximum(_m[:-_k], strict_silence[_k:] * (1.0 - _w))
                gate = gate * (1.0 - _m)
        except Exception:
            pass
        if ref_silence_mask.any():
            # 2026-11-21：整段静音不再一刀切成 0 —— 那会把紧贴静音的字头（辅音）
            # 一起清零，听感就是"每句第一个字咬字怪"。这里只压到 0.02，
            # 但把"原唱有明显能量、只是没音高"的辅音帧豁免出来（最高 0.75）。
            _cons = np.zeros(n, dtype=np.float32)
            try:
                _cons = (np.clip((_dbr - (_top - 45.0)) / 12.0, 0.0, 1.0) * 0.75
                         * _onset_window(_dbr, hop_s)).astype(np.float32)
            except Exception:
                pass
            gate = np.where(ref_silence_mask, np.maximum(np.minimum(gate, 0.02), _cons), gate)
    elif PP_GATE_MODE == "full":
        gate = np.maximum(energy_gate, 0.5) * allowed
    else:  # voicing
        gate = allowed
    # 2026-11-21（最终）：字头保命闸。不管上面哪条规则把门关上了，
    # 只要**原唱在这一帧明明有能量**（p95-45dB 以上），门就不许低于 0.6。
    # 之前几版都栽在"规则叠规则"上：斜坡 × 音高掩码 × 整段静音，
    # 三层各自看都对，叠起来就把每个字的辅音切没了（用户："每句首字咬字怪"）。
    try:
        _ry2, _rs2 = _read(reference)
        _db2 = frame_rms_db(_ry2, _rs2, hop_s)
        _db2 = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, _db2.size), _db2)
        _top2 = float(np.percentile(_db2, 95))
        _has = (_db2 > (_top2 - 45.0)) & _onset_window(_db2, hop_s)
        gate = np.where(_has, np.maximum(gate, 0.6), gate)
        gate = _smooth_attack_release(gate, hop_s, attack_s=0.020, release_s=0.120)
    except Exception:
        pass
    y2 = y * _resample_gate(gate, len(y))
    return _write(dst, y2, sr)


def match_dynamics(converted: Path, reference: Path, dst: Path,
                   hop_s: float = HOP_S, max_db: float | None = None,
                   smooth_frames: int | None = None) -> Path:
    max_db = DYN_MAX_DB if max_db is None else float(max_db)
    smooth_frames = DYN_SMOOTH if smooth_frames is None else int(smooth_frames)
    y, sr = _read(converted)
    ref, sr2 = _read(reference)
    if sr != sr2 or y.size == 0 or ref.size == 0:
        return _write(dst, y, sr)
    c_db = frame_rms_db(y, sr, hop_s)
    r_db = frame_rms_db(ref, sr, hop_s)
    n = min(c_db.size, r_db.size)
    if n == 0:
        return _write(dst, y, sr)
    c_db, r_db = c_db[:n], r_db[:n]
    # 只对齐“有声”的帧，静音段的比值没有意义
    voiced = r_db > (np.percentile(r_db, 95) - 40.0)
    ratio = np.zeros(n)
    ratio[voiced] = r_db[voiced] - c_db[voiced]
    if voiced.any():
        ratio = np.interp(np.arange(n), np.flatnonzero(voiced),
                          ratio[voiced]) if not voiced.all() else ratio
    ratio = uniform_filter1d(np.clip(ratio, -max_db, max_db), size=max(1, smooth_frames), mode="nearest")
    # 2026-11-21：增益曲线原来 30ms 就变一次，副歌里跟着逐帧电平上下跳，
    # 听感就是"破音/炸"。改成 whoosh 式包络：上冲 30ms、回落 180ms，
    # 既不会在小节线上立即抬增益，也不会跟着每个字的音量抖。
    _att = max(1, int(0.03 / hop_s)); _rel = max(1, int(0.18 / hop_s))
    _env = np.empty_like(ratio)
    _cur = ratio[0]
    for _k in range(ratio.size):
        _tgt = ratio[_k]
        _coef = _att if _tgt > _cur else _rel
        _cur += (_tgt - _cur) / _coef
        _env[_k] = _cur
    ratio = _env
    y2 = y * _resample_gate(10 ** (ratio / 20.0), len(y))
    peak = float(np.max(np.abs(y2)) or 1.0)
    if peak > 0.98:
        y2 = y2 / peak * 0.98
    return _write(dst, y2, sr)


def clean_vocal_output(src: Path, dst: Path) -> Path:
    y, sr = _read(src)
    if y.size == 0:
        return _write(dst, y, sr)
    mag, phase = _stft(y)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=N_FFT)
    # 1) 去齿音：4.5k~9k 的瞬态能量超过中位数 DEESS_THR 倍就压下去
    band = (freqs >= 4500) & (freqs <= 9000)
    if band.any():
        e = mag[band].mean(axis=0)
        thr = float(np.median(e) * DEESS_THR) + 1e-9
        hot = np.clip(thr / (e + 1e-9), DEESS_FLOOR, 1.0)
        hot = uniform_filter1d(hot, size=3, mode="nearest")
        mag[band] *= hot[None, :]
    # 2) 高频滚降：HF_CUT 以上慢慢收，别让 svc 的金属味刺出来
    # 2026-11-18：svc 的声码器把 8k 以上压掉约 4~5dB（实测 vs 原唱人声），
    # 这里给一条可控的空气感提升（0=不处理），从 HF_TILT_FROM 起线性抬到 HF_TILT_DB。
    if abs(HF_TILT_DB) > 0.01:
        t0 = max(1000.0, HF_TILT_FROM)
        w = np.clip((freqs - t0) / max(1.0, (freqs[-1] - t0)), 0.0, 1.0)
        mag *= (10.0 ** (HF_TILT_DB * w / 20.0))[:, None]
    cut = HF_CUT * (sr / 2)
    if cut < freqs[-1]:
        ramp = np.clip((freqs - cut) / max(1.0, (freqs[-1] - cut)), 0.0, 1.0)
        mag *= (1.0 - 0.85 * ramp)[:, None]
    return _write(dst, _istft(mag, phase, len(y)), sr)


def _smooth_limit(path: Path, ceiling: float = 0.90) -> None:
    """后处理链尾部做真正的限幅（look-ahead limiter），不是整轨压缩。

    谱减/去齿音会把峰值抬到 0.98 附近（实测 svc 0.811 -> pp 0.981），混音时这些局部
    过冲就是用户听到的「轻微破音」。这里只对超过 ceiling 的包络做增益衰减，别动整体电平
    （曾经用过整轨 tanh，结果把 pp 峰值从 0.98 压到 0.70，人声整体被压扁）。
    """
    import numpy as np
    from scipy.ndimage import uniform_filter1d

    y, sr = _read(path)
    if y.size == 0:
        return
    peak = float(np.max(np.abs(y)))
    if peak <= ceiling:
        return
    env = uniform_filter1d(np.abs(y), max(3, int(sr * 0.005)), mode="nearest")
    gain = np.ones_like(env)
    over = env > ceiling
    if over.any():
        gain[over] = ceiling / env[over]
        gain = uniform_filter1d(gain, max(3, int(sr * 0.003)), mode="nearest")
    y2 = y * gain
    p2 = float(np.max(np.abs(y2)))
    if p2 > ceiling:
        y2 = y2 * (ceiling / p2)
    _write(path, y2, sr)


def run_chain(vocals: Path, converted: Path, out: Path, workdir: Path,
              denoise: float | None = None) -> Path:
    """把后处理串起来：converted 是 svc 的输出，vocals 是参考人声。

    denoise: 本次的谱减强度；None 或 <0 用模块默认 DENOISE_STRENGTH。
    """
    workdir.mkdir(parents=True, exist_ok=True)
    _strength = DENOISE_STRENGTH if denoise is None or float(denoise) < 0 else float(denoise)
    step1 = workdir / "pp-timbre.wav"
    step2 = workdir / "pp-gate.wav"
    step3 = workdir / "pp-dyn.wav"
    src = converted
    if _strength > 0:
        den = workdir / "pp-denoise.wav"
        denoise_vocals(converted, den, _strength)
        src = den
    restore_timbre(src, vocals, step1)
    apply_vocal_gate(step1, vocals, step2)
    match_dynamics(step2, vocals, step3)
    _final = clean_vocal_output(step3, out)
    _smooth_limit(_final, 0.90)
    return _final
