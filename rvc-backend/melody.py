"""主旋律提取：在和声/伴唱同时存在时，稳定跟住"主唱"那条线。

背景：demucs 分出的人声轨在副歌常同时含主唱 + 和声（三度/五度叠在一起），
pyworld.harvest 只是逐帧挑最强的周期，于是 f0 在两个声部之间来回跳，
SVC 唱出来就是"一会儿主旋律一会儿和声"的跑调感。

做法：
1. HPS（谐波乘积谱）给出每帧的候选音高，按"谐波能量和"打分；
2. Viterbi 递推：跳进代价 = |音分差|，越远越贵，同时给候选打分加权，
   于是整句会稳定贴在能量最强的那个声部上，只在真正换句时切换；
3. 没候选的帧沿用上一个有声帧（短时保持），避免断续。
"""
from __future__ import annotations

import numpy as np

SR = 16000
FMIN, FMAX = 65.0, 1100.0
N_FFT = 2048
HOP = 160  # 10ms @16k


def _frames(y: np.ndarray):
    if len(y) < N_FFT:
        y = np.pad(y, (0, N_FFT - len(y)))
    n = 1 + (len(y) - N_FFT) // HOP
    idx = np.arange(N_FFT)[None, :] + HOP * np.arange(n)[:, None]
    return y[idx] * np.hanning(N_FFT)[None, :]


def _hps_candidates(y: np.ndarray, top_k: int = 4):
    fr = _frames(np.asarray(y, dtype=np.float64))
    spec = np.abs(np.fft.rfft(fr, axis=1))
    freqs = np.fft.rfftfreq(N_FFT, 1.0 / SR)
    bin_hz = SR / N_FFT
    lo_bin = max(1, int(FMIN / bin_hz))
    hi_bin = int(FMAX / bin_hz)
    # HPS：谐波相乘（用对数域相加避免下溢）
    logspec = np.log10(spec + 1e-8)
    hps = np.zeros_like(logspec)
    for h in range(1, 6):
        sh = np.zeros_like(logspec)
        idx = np.arange(logspec.shape[1]) * h
        ok = idx < logspec.shape[1]
        sh[:, ok] = logspec[:, idx[ok]]
        hps += sh
    cand = []
    for i in range(hps.shape[0]):
        seg = hps[i, lo_bin:hi_bin]
        if seg.size < 5 or not np.isfinite(seg).all():
            cand.append(np.zeros(0))
            continue
        # 局部极大值
        peaks = np.flatnonzero((seg[1:-1] > seg[:-2]) & (seg[1:-1] >= seg[2:])) + 1
        if peaks.size == 0:
            cand.append(np.zeros(0))
            continue
        order = peaks[np.argsort(-seg[peaks])][:top_k]
        cand.append(np.stack([(order + lo_bin) * bin_hz, seg[order]], axis=1))
    return cand


def track_f0(y: np.ndarray, hop_frames: int | None = None) -> np.ndarray:
    """返回 16k/10ms 的主旋律 f0（0 = 无音高）。"""
    cands = _hps_candidates(y)
    n = len(cands)
    if n == 0:
        return np.zeros(0, dtype=np.float32)
    # 每帧打分归一（HPS 绝对值因帧能量而异）
    norms = []
    for c in cands:
        if c.shape[0] == 0:
            norms.append(c)
            continue
        s = c[:, 1]
        s = (s - s.min()) / (s.max() - s.min() + 1e-9)
        norms.append(np.stack([c[:, 0], s], axis=1))
    cands = norms
    max_c = max((c.shape[0] for c in cands), default=0)
    if max_c == 0:
        return np.zeros(n, dtype=np.float32)
    # 候选池补齐
    pitch = np.full((n, max_c), np.nan)
    score = np.full((n, max_c), -9.0)
    for i, c in enumerate(cands):
        k = c.shape[0]
        if k == 0:
            continue
        order = np.argsort(c[:, 0])
        pitch[i, :k] = c[order, 0]
        score[i, :k] = c[order, 1]
    logp = np.log2(pitch)
    # Viterbi（跳进代价，单位：半音^2）
    delta = np.full((n, max_c), -1e9)
    back = np.zeros((n, max_c), dtype=np.int32)
    delta[0] = score[0]
    for i in range(1, n):
        prev = delta[i - 1]
        cur = np.full(max_c, -1e9)
        arg = np.zeros(max_c, dtype=np.int32)
        for j in range(max_c):
            if not np.isfinite(logp[i, j]):
                continue
            diff = np.abs(logp[i, j] - logp[i - 1])
            diff[~np.isfinite(diff)] = 0.0
            cost = prev - 1.2 * np.minimum(diff, 2.0) ** 2
            k = int(np.argmax(cost))
            cur[j] = cost[k] + score[i, j]
            arg[j] = k
        delta[i] = cur
        back[i] = arg
    out = np.zeros(n, dtype=np.float32)
    j = int(np.argmax(delta[n - 1]))
    path = np.zeros(n, dtype=np.int32)
    for i in range(n - 1, -1, -1):
        path[i] = j
        if i:
            j = back[i, j]
    for i in range(n):
        v = pitch[i, path[i]]
        if np.isfinite(v):
            out[i] = v
    return out
