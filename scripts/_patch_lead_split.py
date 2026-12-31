# -*- coding: utf-8 -*-
"""把 BACKEND_LEAD_SPLIT（主唱/和声分离）固化进 rvc-backend/server.py。

背景（2026-11-23 用户实测结论）：demucs 给的 vocals 里同时含主唱与和声，SVC 会把
两个声部一起"唱"，还会在两者之间逐帧跳 → 副歌跑调/破音。已装好的 karaoke 模型
（mel_band_roformer_karaoke_becruily）能把整首歌拆成"主唱 / 伴奏+和声"，只把主唱
送 SVC 后音准跳变 0.71% → 0.49%，用户听感明显变好。

开关 BACKEND_LEAD_SPLIT：
  auto（默认）= 只有当人声轨的「和声干扰」指标超阈值（相邻帧音高跳变 >200 音分
                的帧占比 > 2%）才启用，代价 +76~82s/首
  1           = 总是启用
  0           = 关闭
"""
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "rvc-backend" / "server.py"
src = SERVER.read_text("utf-8")
stamp_backup = SERVER.with_suffix(f".py.bak-leadsplit-20261123")

BLOCK = '''
MODELS_SEP = ROOT / "models_sep"
LEAD_SPLIT_MODE = os.environ.get("BACKEND_LEAD_SPLIT", "auto").strip().lower()
_KARAOKE_CKPT = MODELS_SEP / "soulx" / "mel_band_roformer_karaoke_becruily.ckpt"
_KARAOKE = None


def _harmony_jump_rate(vocals: Path, hop_s: float = 0.01) -> float:
    """人声轨里相邻帧音高跳 >200 音分的帧占比——「主唱/和声互相抢」的量化代理。

    愿与愁实测 3.24%（副歌 2.88%），落叶归根约 1%，所以阈值取 2%。
    """
    try:
        import librosa
        import numpy as np
        import pyworld as pw
        import soundfile as sf

        y, sr = sf.read(str(vocals), dtype="float32", always_2d=True)
        y = y.mean(1)
        y16 = np.ascontiguousarray(librosa.resample(y, orig_sr=sr, target_sr=16000), dtype=np.float64)
        f0, _t = pw.harvest(y16, 16000, frame_period=hop_s * 1000)
        v = f0 > 0
        if v.sum() < 100:
            return 0.0
        st = 12 * np.log2(np.maximum(f0[v], 1e-3) / 55.0)
        return float((np.abs(np.diff(st)) > 2.0).mean())
    except Exception as exc:  # noqa: BLE001
        log(f"和声干扰率计算失败(忽略，按不启用处理): {exc}")
        return 0.0


def _karaoke_split(src_wav: Path) -> tuple[Path | None, Path | None]:
    """整首歌 -> (主唱轨, 伴奏+和声轨)。模型缺失或失败返回 (None, None)。"""
    global _KARAOKE
    if not _KARAOKE_CKPT.is_file():
        log(f"karaoke 模型缺失，跳过主唱分离: {_KARAOKE_CKPT}")
        return None, None
    try:
        # audio_separator 内部 subprocess 调 ffmpeg，PATH 里必须有它（tools/ffmpeg.exe）
        _tools = str(ROOT.parent / "tools")
        _ff = Path(_tools) / "ffmpeg.exe"
        _env_path = os.environ.get("PATH", "")
        if _ff.is_file() and _tools not in _env_path.split(os.pathsep):
            os.environ["PATH"] = _tools + os.pathsep + _env_path
        from audio_separator.separator import Separator

        outdir = CACHE_DIR / f"kara-{int(time.time() * 1000)}"
        outdir.mkdir(parents=True, exist_ok=True)
        if _KARAOKE is None:
            _KARAOKE = Separator(
                model_file_dir=str(_KARAOKE_CKPT.parent),
                output_dir=str(outdir),
                output_format="WAV",
                use_autocast=True,
            )
        else:
            _KARAOKE.output_dir = str(outdir)
        _KARAOKE.load_model(model_filename=_KARAOKE_CKPT.name)
        names = _KARAOKE.separate(str(src_wav))
        lead = inst = None
        for n in names:
            p = outdir / n
            low = n.lower()
            if "vocals" in low or "vocal_" in low:
                lead = p
            else:
                inst = p
        if lead and lead.is_file() and inst and inst.is_file():
            log(f"主唱分离完成: {lead.name} / {inst.name}")
            return lead, inst
        log(f"主唱分离未返回预期分轨: {names}")
        return None, None
    except Exception as exc:  # noqa: BLE001
        log(f"主唱分离失败，回退 demucs 人声: {exc}")
        return None, None


def _blend_accompaniment(inst_sum: Path | None, kara_inst: Path | None,
                         kara_gain: float = 0.5) -> Path | None:
    """伴奏 = demucs 的 inst_sum（纯伴奏）+ karaoke 的伴奏+和声轨 × kara_gain。

    karaoke 的伴奏轨在"主唱大声帧"仍有约 -18dB 残留（实测），所以默认只取 0.5。
    """
    if kara_inst is None:
        return inst_sum
    try:
        import numpy as np
        import soundfile as sf

        b, sr = sf.read(str(kara_inst), always_2d=True, dtype="float32")
        b = b * kara_gain
        if inst_sum is None or not Path(inst_sum).is_file():
            out = CACHE_DIR / f"inst-mix-{int(time.time() * 1000)}.wav"
            sf.write(str(out), b, sr)
            return out
        a, sr2 = sf.read(str(inst_sum), always_2d=True, dtype="float32")
        if sr2 != sr:
            log(f"伴奏采样率不一致({sr2} vs {sr})，只用 demucs 伴奏")
            return inst_sum
        n = max(len(a), len(b))
        if len(a) < n:
            a = np.pad(a, ((0, n - len(a)), (0, 0)))
        if len(b) < n:
            b = np.pad(b, ((0, n - len(b)), (0, 0)))
        ch = max(a.shape[1], b.shape[1])
        if a.shape[1] < ch:
            a = np.repeat(a, ch, axis=1)
        if b.shape[1] < ch:
            b = np.repeat(b, ch, axis=1)
        acc = a + b
        peak = float(np.abs(acc).max()) if acc.size else 0.0
        if peak > 0.95:
            acc = acc * (0.95 / peak)
            log(f"伴奏混合: 峰值 {peak:.3f} -> 衰减 {20 * np.log10(0.95 / peak):.2f}dB")
        out = CACHE_DIR / f"inst-mix-{int(time.time() * 1000)}.wav"
        sf.write(str(out), acc, sr)
        log(f"伴奏混合: demucs inst_sum + karaoke 伴奏×{kara_gain} -> {out.name}")
        return out
    except Exception as exc:  # noqa: BLE001
        log(f"伴奏混合失败，回退 demucs 伴奏: {exc}")
        return inst_sum


'''

ANCHOR = "def _cuda_ok() -> bool:"
assert ANCHOR in src, "anchor missing"
if "_karaoke_split" not in src:
    stamp_backup.write_text(src, "utf-8")
    src = src.replace(ANCHOR, BLOCK.lstrip("\n") + ANCHOR, 1)

# 1) 指纹里带上开关状态
OLD_TAG = 'os.environ.get("BACKEND_F0_MEDIAN", "0"),'
NEW_TAG = ('os.environ.get("BACKEND_F0_MEDIAN", "0"),\n'
           '                       os.environ.get("BACKEND_LEAD_SPLIT", "auto"),')
if 'BACKEND_LEAD_SPLIT", "auto"),' not in src:
    assert OLD_TAG in src
    src = src.replace(OLD_TAG, NEW_TAG, 1)

# 2) demucs 之后、SVC 之前插入主唱分离
OLD_HOOK = """        vocals, inst = _demucs_separate(src)
        log(f"[计时] demucs {time.monotonic() - _t_dm:.1f}s")"""
NEW_HOOK = """        vocals, inst = _demucs_separate(src)
        log(f"[计时] demucs {time.monotonic() - _t_dm:.1f}s")
        # 2026-11-23：demucs 的 vocals 含主唱+和声，SVC 会在两声部间跳 -> 副歌跑调。
        # 用 karaoke 模型只留主唱送 SVC，和声/伴奏原样混回（用户实测跳变 0.71%->0.49%）。
        if inst is not None and LEAD_SPLIT_MODE != "0":
            _need = LEAD_SPLIT_MODE in ("1", "true", "on", "yes")
            _jr = None
            if not _need:
                _jr = _harmony_jump_rate(vocals)
                _need = _jr > 0.02
                log(f"主唱分离判断: 和声跳变率 {_jr * 100:.2f}% -> {'启用' if _need else '跳过'}")
            if _need:
                _t_ks = time.monotonic()
                _lead, _kara_inst = _karaoke_split(src)
                if _lead is not None:
                    vocals = _lead
                    inst = _blend_accompaniment(inst, _kara_inst, 0.5)
                    log(f"[计时] 主唱分离 {time.monotonic() - _t_ks:.1f}s")"""
if "_harmony_jump_rate(vocals)" not in src:
    assert OLD_HOOK in src
    src = src.replace(OLD_HOOK, NEW_HOOK, 1)

SERVER.write_text(src, "utf-8")
print("patched server.py: LEAD_SPLIT + karaoke split + tag")
