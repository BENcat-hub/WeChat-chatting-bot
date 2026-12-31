# -*- coding: utf-8 -*-
"""rvc-backend —— 点歌翻唱后端（Gradio），供 astrbot_plugin_matsuko_cover 调用。

2026-11-03 目录被误删后重建。对外契约严格对齐插件的 gradio_client 调用：

    /show_model          -> list[str]                 模型名（= models/ 下的子目录名）
    /list_voice_profiles -> list[dict]                可选：音色显示名
    /show_msst_models    -> list[str]                 可选：分离模型（本实现只有 demucs）
    /cache_info          -> dict                      可选
    /clear_cache         -> str                       可选
    /convert(...)        -> (out_path, "false")       主入口，返回值元组第二项是缓存标记

/convert 的参数名与顺序**必须**与插件 main.py 的 legacy 分支一致，否则
gradio_client 会报参数不匹配：

    song_name_src, key_shift, vocal_vol, inst_vol, model_dropdown,
    reverb_intensity, delay_intensity, uvr5_agg, uvr5_tta, uvr5_postprocess,
    uvr5_window_size, uvr5_high_end_process, msst_batch_size, msst_num_overlap,
    msst_normalize, vocal_postprocess, shift_accompaniment,
    f0_method, index_rate, filter_radius

流程：Demucs 分离人声/伴奏 -> so-vits-svc(`svc infer`) 换声 -> 混音 -> 输出 wav。
模型缺失时 /convert 抛出可读错误，插件会把它显示在聊天里。
"""
from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _is_ascii_path(path: str) -> bool:
    try:
        str(path).encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def _dir_writable(path: Path) -> bool:
    """目录能否真正写入（mkdir 成功不代表能写：High 完整性目录会拒写）。"""
    try:
        path.mkdir(parents=True, exist_ok=True)
    except Exception:  # noqa: BLE001
        return False
    probe = path / f".wtest_{os.getpid()}"
    try:
        probe.write_bytes(b"ok")
        probe.unlink()
        return True
    except Exception:  # noqa: BLE001
        return False


def _resolve_output_dir() -> Path:
    """翻唱成品统一落到「桌面\\翻唱试听」。

    2026-11-06 用户要求：所有翻唱测试的输出都放在桌面同一个文件夹里，
    不要再散落在 rvc-backend/outputs。用环境变量 COVER_OUTPUT_DIR 可覆盖
    （分享包/别的机器上桌面不存在时也不会崩，自动回落到 rvc-backend/outputs）。
    """
    override = os.environ.get("COVER_OUTPUT_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop" / "翻唱A-B试听"
    # 2026-11-16：只判 mkdir 不够 —— 那个目录带着 High 完整性标签时，
    # 中完整性进程能建目录但一写文件就 PermissionError（Errno 13），
    # 结果翻唱跑完了却在最后一步 _mix 崩掉。这里改成真写一个探针文件。
    if _dir_writable(desktop):
        return desktop
    print(f"[rvc] 桌面输出目录不可写（完整性标签？），回落到 {ROOT / 'outputs'}")
    fallback = ROOT / "outputs"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


OUTPUT_DIR = _resolve_output_dir()

# === fcpe f0 提取器（2026-11-18 注入）===
# so-vits-svc-fork 4.2.30 只认 crepe/crepe-tiny/parselmouth/dio/harvest。
# torchfcpe 自带权重（spawn_bundled_infer_model），把 compute_f0 的 "fcpe" 分支补上，
# 这样后端白名单里加 fcpe 才是真的换算法，而不是被折成 harvest。
def _flog(msg: str) -> None:
    """启动早期 log() 还没定义，用这个兜底（fcpe 注入发生在 OUTPUT_DIR 之后、log() 之前）。"""
    try:
        log(msg)  # type: ignore[name-defined]
    except Exception:  # noqa: BLE001
        print(msg, flush=True)


_FCPE_MODEL = None


def _get_fcpe():
    global _FCPE_MODEL
    if _FCPE_MODEL is None:
        from torchfcpe import spawn_bundled_infer_model

        _FCPE_MODEL = spawn_bundled_infer_model()
        _flog("[fcpe] torchfcpe 模型已载入（bundled infer model）")
    return _FCPE_MODEL


def _fix_octave_jumps(f0, win: int = 31, tol: float = 0.42):
    """把 f0 里成倍的离群帧拉回来（八度错）。

    fcpe/crepe 这类神经网络 f0 最大的毛病不是精度，而是偶发八度跳：
    整段明明在唱同一句，个别帧突然翻倍/减半。听感上就是"跑调"。
    做法：对数域取邻域中值，偏差 ≈ log2(ratio) 落在 [0.58, 1.42]（即 ±0.42~±0.58
    八度）区间、且修正后更接近中值的帧，按 2^k 拉回。
    """
    import numpy as np

    f = np.asarray(f0, dtype=np.float64).copy()
    v = f > 0
    if v.sum() < win:
        return f0
    logf = np.where(v, np.log2(np.maximum(f, 1e-6)), np.nan)
    # 邻域中值（只统计有声帧）
    pad = win // 2
    padded = np.concatenate([np.full(pad, np.nan), logf, np.full(pad, np.nan)])
    med = np.full(logf.shape, np.nan)
    stride = np.lib.stride_tricks.sliding_window_view(padded, win)
    for i in range(logf.shape[0]):
        seg = stride[i][~np.isnan(stride[i])]
        if seg.size >= 3:
            med[i] = np.median(seg)
    diff = logf - med
    k = np.zeros_like(logf)
    k = np.where(np.abs(diff) >= 0.58, np.round(diff), 0.0)  # 整八度错
    fixable = np.isfinite(diff) & (np.abs(diff) >= 0.42) & (np.abs(diff) < 1.6)
    k = np.where(fixable & (np.abs(diff) < 0.58), np.sign(diff), k)
    out = np.where(v & np.isfinite(k) & (k != 0), f * np.power(2.0, -k), f)
    fixed = int(np.count_nonzero(out != f))
    if fixed:
        _flog(f"[octfix] 修正八度错帧 {fixed}/{len(f)} ({fixed / max(len(f), 1) * 100:.2f}%)")
    return out.astype(np.float32)


def _install_fcpe() -> bool:
    """把 fcpe 分支挂到 so_vits_svc_fork.f0.compute_f0 上（幂等）。"""
    try:
        import types

        import numpy as np
        import torch
        from so_vits_svc_fork import f0 as svc_f0_mod
    except Exception as exc:  # noqa: BLE001
        _flog(f"[fcpe] 注入失败（缺依赖）: {exc}")
        return False
    if getattr(svc_f0_mod.compute_f0, "_dsh_fcpe", False):
        return True

    orig = svc_f0_mod.compute_f0

    def compute_f0(wav_numpy, p_len=None, sampling_rate=44100, hop_length=512, method="dio", **kwargs):
        _m = str(method).strip().lower()
        if _m in ("harvest", "harvest16") and _FAST_HARVEST:
            # 老实现整轨 44.1k harvest（314s 的歌 55.8s）；harvest 要的只是基频，
            # 16k 就够，插值回同样的帧数，判定逻辑不变，速度 ~2.5x。
            import time as _t2

            import librosa
            import pyworld as _pw

            t0 = _t2.time()
            wav = np.asarray(wav_numpy, dtype=np.float32).reshape(-1)
            wav = wav / max(float(np.quantile(np.abs(wav), 0.999)), 1e-8)
            y16 = librosa.resample(wav, orig_sr=int(sampling_rate), target_sr=16000)
            fp = max(1000.0 * hop_length / sampling_rate, 5.0)
            f0, _tt = _pw.harvest(y16.astype(np.float64), 16000, f0_floor=65.0,
                                  f0_ceil=1100.0, frame_period=fp)
            target = int(p_len or (wav.shape[0] // hop_length))
            if f0.shape[0] != target:
                f0 = np.interp(np.linspace(0, 1, target), np.linspace(0, 1, max(f0.shape[0], 1)), f0)
            _med = int(os.environ.get("BACKEND_F0_MEDIAN", "0") or 0)  # 0=不滤波：中值滤波会把 f0 压成台阶->电音
            if _med >= 3:
                _v = f0 > 0
                _lf = np.where(_v, np.log2(np.maximum(f0, 1e-6)), np.nan)
                _pad = _med // 2
                _pw_med = np.concatenate([np.full(_pad, np.nan), _lf, np.full(_pad, np.nan)])
                _win = np.lib.stride_tricks.sliding_window_view(_pw_med, _med)
                _smooth = np.array([np.nanmedian(r) if np.isfinite(r).sum() >= 2 else np.nan for r in _win])
                _keep = _v & np.isfinite(_smooth)
                f0 = f0.copy()
                f0[_keep] = np.power(2.0, _smooth[_keep])
                _flog(f"[med-f0] 中值滤波 win={_med} 修正 {int(_keep.sum())} 帧")
            _flog(f"[fast-harvest] 16k harvest {_t2.time() - t0:.2f}s len={target}")
            return f0.astype(np.float32)
        if _m != "fcpe":
            return orig(wav_numpy, p_len=p_len, sampling_rate=sampling_rate,
                        hop_length=hop_length, method=method, **kwargs)
        import time as _time

        t0 = _time.time()
        wav = np.asarray(wav_numpy, dtype=np.float32).copy()
        q = float(np.quantile(np.abs(wav), 0.999)) or 1.0
        wav = wav / q
        target_len = int(p_len or (wav.shape[0] // hop_length))
        model = _get_fcpe()
        audio = torch.from_numpy(wav).unsqueeze(0)
        with torch.no_grad():
            out = model.infer(
                audio,
                sr=int(sampling_rate),
                decoder_mode="local_argmax",
                threshold=0.006,
                interp_uv=True,
                output_interp_target_length=target_len,
            )
        f0 = out.detach().cpu().numpy().reshape(-1).astype(np.float32)
        if f0.shape[0] != target_len:
            raise RuntimeError(
                f"[fcpe] 帧数不符：{f0.shape[0]} != {target_len}（不静默回落）"
            )
        _flog(f"[fcpe] F0 inference time: {_time.time() - t0:.3f}s len={target_len}")
        if os.environ.get("BACKEND_OCTAVE_FIX", "1").strip().lower() in ("1", "true", "on", "yes"):
            f0 = _fix_octave_jumps(f0)
        return f0

    compute_f0._dsh_fcpe = True
    svc_f0_mod.compute_f0 = compute_f0
    # inference.core 里可能是 from ... import compute_f0 的直引，两边都换掉
    try:
        from so_vits_svc_fork.inference import core as svc_core

        if getattr(svc_core, "compute_f0", None) is orig:
            svc_core.compute_f0 = compute_f0
    except Exception:  # noqa: BLE001
        pass
    _flog("[fcpe] compute_f0 补丁已生效（method=fcpe 走 torchfcpe）")
    return True


_FAST_HARVEST = os.environ.get("BACKEND_FAST_HARVEST", "1").strip().lower() in ("1", "true", "on", "yes")
try:
    _FCPE_OK = _install_fcpe()
except Exception as _e:  # noqa: BLE001
    print(f'[fcpe] 注入异常: {_e}', flush=True)
    _FCPE_OK = False
# === fcpe 注入结束 ===
CACHE_DIR = ROOT / "cache"
MODELS_DIR = ROOT / "models"

PY = sys.executable
SVC_EXE = Path(PY).parent / "svc.exe"

# 全局：Demucs 模型常驻，避免每次翻唱重新加载
_SEPARATOR = None

_MODEL_SEP = "\u0000"  # 插件用 MODEL_ALIAS_SEPARATOR，这里只返回纯名字


def log(msg: str) -> None:
    print(f"[rvc] {time.strftime('%H:%M:%S')} {msg}", flush=True)


# --------------------------------------------------------------------------- 模型

def _model_dirs() -> list[Path]:
    if not MODELS_DIR.is_dir():
        return []
    out = []
    for child in sorted(MODELS_DIR.iterdir()):
        if not child.is_dir():
            continue
        if any(child.glob("G_*.pth")):
            out.append(child)
    return out


def _pick_ckpt(model_dir: Path) -> Path:
    preferred = model_dir / "G_latest.pth"
    if preferred.is_file():
        return preferred
    cands = sorted(model_dir.glob("G_*.pth"),
                   key=lambda p: int("".join(ch for ch in p.stem if ch.isdigit()) or 0))
    if not cands:
        raise RuntimeError(f"{model_dir.name} 里没有 G_*.pth")
    return cands[-1]


def list_models() -> list[str]:
    return [p.name for p in _model_dirs()]


def show_model() -> list[str]:
    names = list_models()
    log(f"/show_model -> {len(names)} 个: {names[:5]}")
    return names


def list_voice_profiles() -> list[dict]:
    return [{"profile_id": p.name, "display_name": p.name} for p in _model_dirs()]


def show_msst_models() -> list[str]:
    # 本实现用 demucs 两轨分离，没有可选的 MSST 模型
    return ["demucs-htdemucs"]


# --------------------------------------------------------------------------- 音频

# 2026-11-18：混音/伴奏策略版本号，进缓存指纹，改混音后旧成品自动失效
MIX_VERSION = "mix20-pplimit"


def _demucs_separate(wav: Path) -> tuple[Path, Path]:
    """返回 (vocals, instrumental)。优先 demucs，失败则回退「整轨当人声，静音伴奏」。"""
    global _SEPARATOR
    try:
        import demucs.api  # 延迟导入，缺失时走回退

        if _SEPARATOR is None:
            _SEPARATOR = demucs.api.Separator(model="htdemucs", device="cuda"
                                              if _cuda_ok() else "cpu")
        origin, separated = _SEPARATOR.separate_audio_file(str(wav))
        import numpy as np
        import soundfile as sf  # torchaudio 2.9+ 的 save 要 torchcodec，Windows 没有轮子

        sr = int(getattr(separated, "samplerate", 44100) or 44100)
        stem_dir = CACHE_DIR / f"stems-{int(time.time() * 1000)}"
        stem_dir.mkdir(parents=True, exist_ok=True)
        paths = {}
        for name, tensor in separated.items():
            p = stem_dir / f"{name}.wav"
            data = tensor.detach().cpu().numpy().astype(np.float32)
            sf.write(str(p), data.T, sr)  # (channels, samples) -> (samples, channels)
            paths[name] = p
        vocals = paths.get("vocals")
        # 2026-11-18：原来 inst 只取 "other" —— demucs 把低音/鼓单独分给 bass/drums，
        # 结果伴奏里鼓和贝斯整个消失，成品又薄又糙（频谱实测 40~90Hz 比原曲低 13~20dB）。
        # 这里把 bass/drums/other 相加当伴奏；有 no_vocals 时优先用它（本来就是完整伴奏）。
        inst = None
        if paths.get("no_vocals"):
            inst = paths["no_vocals"]
        else:
            parts = [paths[k] for k in ("bass", "drums", "other") if k in paths]
            if parts:
                import numpy as _np
                acc = None
                for _p in parts:
                    _d, _sr = sf.read(str(_p), always_2d=True, dtype="float32")
                    if acc is None:
                        acc = _d
                    else:
                        _n = max(len(acc), len(_d))
                        if len(acc) < _n:
                            acc = _np.pad(acc, ((0, _n - len(acc)), (0, 0)))
                        if len(_d) < _n:
                            _d = _np.pad(_d, ((0, _n - len(_d)), (0, 0)))
                        acc = acc + _d
                _peak = float(_np.abs(acc).max()) if acc.size else 0.0
                if _peak > 0.95:   # bass+drums+other 直接相加会爆表（实测 1.000 / 1900 样本削波）
                    _g = 0.95 / _peak
                    acc = acc * _g
                    log(f"伴奏合并: 峰值 {_peak:.3f} 超 0.95 -> 衰减 {20 * _np.log10(_g):.2f}dB")
                inst = stem_dir / "inst_sum.wav"
                sf.write(str(inst), acc, sr)
                log(f"伴奏合并: {'+'.join(k for k in ('bass','drums','other') if k in paths)} "
                    f"{acc.shape[1]}ch {len(acc)/sr:.1f}s")
        if vocals and inst:
            log(f"demucs 分离完成: {vocals.name} / {inst.name}")
            return vocals, inst
        raise RuntimeError(f"demucs 未返回预期分轨: {list(paths)}")
    except Exception as exc:  # noqa: BLE001
        log(f"demucs 不可用，回退单轨模式: {exc}")
        return wav, None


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


def _cuda_ok() -> bool:
    try:
        import torch

        return bool(torch.cuda.is_available())
    except Exception:  # noqa: BLE001
        return False


_SVC_CACHE: dict[str, object] = {}
_TORCH_LOAD_PATCHED = False


def _patch_torch_load() -> None:
    """torch >=2.6 默认 weights_only=True，kmeans_*.pt（pickle 了 sklearn 对象）会加载失败：
    "Weights only load failed"。老版（10-28）就是靠这个补丁把 cluster 模型读进来的。
    """
    global _TORCH_LOAD_PATCHED
    if _TORCH_LOAD_PATCHED:
        return
    try:
        import torch

        _orig = torch.load

        def _load(*args, **kwargs):
            kwargs.setdefault("weights_only", False)
            return _orig(*args, **kwargs)

        torch.load = _load
        try:
            import so_vits_svc_fork.utils as _u
            _u.torch.load = _load
        except Exception:
            pass
        _TORCH_LOAD_PATCHED = True
        log("torch.load 已打 weights_only=False 补丁")
    except Exception as exc:  # noqa: BLE001
        log(f"torch.load 补丁失败(忽略): {exc}")


def _get_svc(model_dir: Path):
    """按模型目录常驻一个 Svc 实例（载入一次 6s，之后每次推理只要 1~3s）。"""
    key = str(model_dir.resolve())
    cached = _SVC_CACHE.get(key)
    if cached is not None:
        return cached
    os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
    from so_vits_svc_fork.inference.core import Svc

    _patch_torch_load()
    dev = os.environ.get("BACKEND_SVC_DEVICE") or ("cuda" if _cuda_ok() else "cpu")
    # 2026-11-18：老版（10-28）的 load_svc 会带 cluster_model_path，重装后这段丢了，
    # 模型目录里的 kmeans_*.pt 一直没被加载 → cluster_infer_ratio 形同虚设，
    # 表现为低音跑调/破音/颗粒感重。这里自动发现并把路径传进去。
    cluster = None
    for pat in ("kmeans_*.pt", "cluster*.pt", "*.index.pkl"):
        hit = sorted(model_dir.glob(pat))
        if hit:
            cluster = hit[0]
            break
    svc = Svc(
        net_g_path=str(_pick_ckpt(model_dir)),
        config_path=str(model_dir / "config.json"),
        device=dev,
        cluster_model_path=str(cluster) if cluster else None,
        half=False,
    )
    log(f"cluster 模型: {cluster.name if cluster else '(无)'}")
    _SVC_CACHE[key] = svc
    log(f"svc 模型已常驻: {model_dir.name} device={dev} sr={svc.target_sample}")
    return svc


def _cluster_ratio() -> float:
    """cluster 融合比例（老版默认 0.45：音色更稳、毛刺更少）。

    模型没带 cluster 模型时必须归 0 —— 否则 svc 会抛
    'Svc' object has no attribute 'cluster_model'，进而回退到慢速 svc.exe。
    """
    raw = os.environ.get("BACKEND_CLUSTER_RATIO", "0.30")
    try:
        ratio = float(raw)
    except Exception:
        ratio = 0.45
    if ratio <= 0:
        return 0.0
    svc = next((v for v in _SVC_CACHE.values() if not isinstance(v, Path)), None)
    has = bool(getattr(svc, "cluster_model_path", None)) or getattr(svc, "cluster_model", None) is not None
    if not has:
        log("模型无 cluster，cluster_infer_ratio 归 0")
        return 0.0
    return ratio


def _svc_infer(src: Path, model_dir: Path, out: Path, transpose: int, f0_method: str) -> Path:
    cfg = model_dir / "config.json"
    if not cfg.is_file():
        raise RuntimeError(f"{model_dir.name} 缺少 config.json（so-vits-svc 模型配置）")
    # f0 提取器：默认 harvest。11-06 客观量过（40-80s 窗口，与原唱 vocals 逐帧比
    # parselmouth 的 to_pitch）：进程内 harvest 版 |音分| 中位数 5.2（>100c 占 5%），
    # svc.exe CLI 版同样的 harvest 却是 299（>100c 占 91%）—— CLI 路径在这台机器上
    # 会把音高整体推高约 2.9 个半音（听感就是跑调），所以推理一律走进程内。
    # 要试别的提取器：BACKEND_SVC_F0=crepe|dio|pm|harvest。
    f0 = (f0_method or "harvest").lower()
    env_f0 = os.environ.get("BACKEND_SVC_F0", "").strip().lower()
    if env_f0 and env_f0 != "caller":
        f0 = env_f0
    elif f0 in ("parselmouth", "pm"):
        log("f0 提取器: 请求 parselmouth → 使用 harvest（parselmouth 实测整体偏低 ≈238 音分）")
        f0 = "harvest"
    # 2026-11-11：so-vits-svc-fork 只认 crepe/crepe-tiny/parselmouth/dio/harvest。
    # 插件侧配置默认写的是 rmvpe / fcpe（RVC 生态的名字），原样透传会让进程内和
    # svc.exe 两条路同时报错。白名单外一律折成 harvest，别再让整次翻唱崩掉。
    # 2026-11-18：fcpe 由本文件的 _install_fcpe() 注入（torchfcpe 自带权重）
    SVC_F0_ALLOWED = ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest", "fcpe")
    if f0 not in SVC_F0_ALLOWED:
        log(f"f0 提取器: 请求 {f0} 不被 so-vits-svc 支持 → 使用 harvest")
        f0 = "harvest"
    noise = float(os.environ.get("BACKEND_NOISE_SCALE", "0.20"))
    db_thresh = float(os.environ.get("BACKEND_DB_THRESH", "-40"))
    chunk = float(os.environ.get("BACKEND_CHUNK_SECONDS", "0.5"))
    try:
        import librosa
        import numpy as np
        import soundfile as sf

        svc = _get_svc(model_dir)
        audio, _sr = librosa.load(str(src), sr=svc.target_sample)
        audio = np.ascontiguousarray(audio, dtype=np.float32)
        log(f"svc 进程内推理: f0={f0} t={transpose} n={noise} cl={_cluster_ratio()} db={db_thresh} ch={chunk} len={len(audio)/svc.target_sample:.1f}s")
        res = svc.infer_silence(
            audio,
            speaker=0,
            transpose=int(transpose),
            auto_predict_f0=os.environ.get("BACKEND_AUTO_F0", "0").strip() in ("1", "true", "on", "yes"),
            noise_scale=noise,
            cluster_infer_ratio=_cluster_ratio(),
            absolute_thresh=os.environ.get("BACKEND_ABS_THRESH", "0") not in ("0", "", "false", "False"),
            f0_method=f0,
            db_thresh=db_thresh,
            pad_seconds=0.5,
            chunk_seconds=chunk,
            max_chunk_seconds=40,
        )
        sf.write(str(out), res, svc.target_sample)
        return out
    except Exception as exc:  # noqa: BLE001
        log(f"进程内 svc 失败，回退 svc.exe: {exc}")
    if not SVC_EXE.is_file():
        raise RuntimeError(
            f"缺少 {SVC_EXE}（so-vits-svc-fork 未安装）。"
            "在 rvc-backend 里执行: uv pip install so-vits-svc-fork"
        )
    ckpt = _pick_ckpt(model_dir)
    cmd = [str(SVC_EXE), "infer", str(src), "-m", str(ckpt), "-c", str(cfg),
           "-fm", f0, "-t", str(int(transpose)),
           "-n", str(noise), "-ch", str(int(chunk) or 1), "-db", str(int(round(float(db_thresh)))),
           "-o", str(out)]
    log("svc " + " ".join(cmd[3:]))
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1800,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))
    if proc.returncode != 0 or not out.is_file():
        tail = (proc.stderr or proc.stdout or "")[-800:]
        raise RuntimeError(f"svc infer 失败(rc={proc.returncode}): {tail}")
    return out


def _export_mp3(wav: Path, bitrate: str = "320k") -> Path:
    """成品转成 mp3（微信/手机都能直接听，体积也只有 wav 的 1/20）。

    ffmpeg 用 tools/ffmpeg.exe；转不出来就把 wav 原样交回去，不让一条编码失败
    把整次翻唱判死。
    """
    ff = ROOT / "tools" / "ffmpeg.exe"
    if not ff.is_file():
        try:
            import imageio_ffmpeg
            ff = Path(imageio_ffmpeg.get_ffmpeg_exe())
        except Exception:  # noqa: BLE001
            return wav
    dst = wav.with_suffix(".mp3")
    try:
        proc = subprocess.run(
            [str(ff), "-y", "-v", "error", "-i", str(wav), "-codec:a", "libmp3lame",
             "-b:a", bitrate, "-ar", "44100", str(dst)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000))
        if proc.returncode == 0 and dst.is_file() and dst.stat().st_size > 0:
            log(f"mp3 已导出 {dst.name} {dst.stat().st_size // 1024}KB")
            return dst
        log("mp3 导出失败: " + (proc.stderr or "")[-300:])
    except Exception as exc:  # noqa: BLE001
        log(f"mp3 导出异常: {exc}")
    return wav


def _mix(vocals: Path, inst: Path | None, out: Path,
         vocal_vol: float, inst_vol: float) -> Path:
    import numpy as np
    import soundfile as sf

    v, sr = sf.read(str(vocals), always_2d=True, dtype="float32")
    vg = 1.0 if not vocal_vol else float(vocal_vol)
    v = v * vg
    if inst is not None and inst.is_file():
        i, sr2 = sf.read(str(inst), always_2d=True, dtype="float32")
        # 伴奏在分离阶段就地相加会顶到 1.0（愿与愁实测 inst_sum 1992 样本削波，
        # 听感就是「闻宿命」那半句破音）。缓存里的旧 stems 会绕过分离阶段那次
        # 余量处理，所以混音这里再兜一道。
        _ip = float(np.max(np.abs(i)) or 0.0)
        if _ip > 0.95:
            _g = 0.95 / _ip
            i = i * _g
            try:
                log(f"混音: 伴奏峰值 {_ip:.3f} 超 0.95 -> 衰减 {20 * np.log10(_g):.2f}dB")
            except Exception:
                pass
        ig = 1.0 if not inst_vol else float(inst_vol)
        i = i * ig
        n = max(len(v), len(i))
        if len(v) < n:
            v = np.pad(v, ((0, n - len(v)), (0, 0)))
        if len(i) < n:
            i = np.pad(i, ((0, n - len(i)), (0, 0)))
        if i.shape[1] != v.shape[1]:
            # 2026-11-18：原来把立体声伴奏压成单声道去迁就单声道人声，成品整个变 mono，
            # 现场感/空气感全丢（老成品是 stereo 320k）。现在反过来：人声复制到多声道。
            if v.shape[1] < i.shape[1]:
                v = np.repeat(v, i.shape[1], axis=1)
            else:
                i = np.repeat(i[:, :1], v.shape[1], axis=1)
        mix = v + i
    else:
        mix = v
    # 2026-11-06：以前是「超 0.99 就直接除」（硬顶），清唱段会顶到 0 dBFS 听感发破；
    # 改成软膝限幅到 -1 dBFS（tanh 压拐点以上，不切平）。
    try:
        from pitch_align import _limit as _soft_limit

        if mix.ndim == 2:
            chans = [_soft_limit(np.ascontiguousarray(mix[:, c], dtype=np.float32))
                     for c in range(mix.shape[1])]
            mix = np.stack(chans, axis=1)
        else:
            mix = _soft_limit(np.ascontiguousarray(mix, dtype=np.float32))
    except Exception:
        peak = float(np.max(np.abs(mix)) or 1.0)
        if peak > 0.99:
            mix = mix / peak * 0.99
    out.parent.mkdir(parents=True, exist_ok=True)
    # libsndfile 在 Windows 上打不开含中文的路径（Desktop\翻唱A-B试听\… 直接
    # `LibsndfileError: Error opening …: System error.`，2026-11-06 实测），
    # 所以先写到 ASCII 的 cache 目录，再用 Python 的文件 API 搬过去。
    try:
        sf.write(str(out), mix, sr)
    except Exception:
        if _is_ascii_path(str(out)):
            raise
        tmp = CACHE_DIR / f"mix-{_fingerprint(out.name, time.time())}.wav"
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        sf.write(str(tmp), mix, sr)
        shutil.move(str(tmp), str(out))
    return out


# --------------------------------------------------------------------------- 主流程

def _fingerprint(*parts) -> str:
    h = hashlib.sha1()
    for p in parts:
        h.update(str(p).encode("utf-8", "replace"))
    return h.hexdigest()[:16]


def convert(song_name_src: str,
            key_shift: int = 0,
            vocal_vol: float = 0,
            inst_vol: float = 0,
            model_dropdown: str = "",
            reverb_intensity: float = 0,
            delay_intensity: float = 0,
            uvr5_agg: int = 10,
            uvr5_tta: int = 0,
            uvr5_postprocess: bool = False,
            uvr5_window_size: int = 512,
            uvr5_high_end_process: bool = False,
            msst_batch_size: int = 1,
            msst_num_overlap: float = 0.25,
            msst_normalize: bool = True,
            vocal_postprocess: bool = False,
            shift_accompaniment: bool = False,
            f0_method: str = "harvest",
            index_rate: float = 0.75,
            filter_radius: int = 3,
            # 2026-11-11：matsuko_cover 插件会随请求带上这三个参数（它在 /convert 参数
            # 白名单里查到才会发）。骨架重写时漏声明，gradio_client 会直接 TypeError，
            # 整个翻唱请求崩掉。这里接收但只记录，不改变分离流程。
            svc_f0_method: str = "",
            denoise: float = -1,   # 谱减强度；-1 = 用后端默认（BACKEND_DENOISE_STRENGTH）
            msst_model: str = "",
            msst_use_tta: bool = False):
    """返回 (输出文件绝对路径, 是否命中缓存)。"""
    started = time.monotonic()
    if msst_model or msst_use_tta or svc_f0_method:
        log(
            f"请求级分离参数（本后端骨架不切换，仅记录）: "
            f"msst_model={msst_model or '-'} msst_use_tta={msst_use_tta} "
            f"svc_f0_method={svc_f0_method or '-'}"
        )
    src = Path(str(song_name_src)).expanduser()
    if not src.is_file():
        raise ValueError(f"找不到源音频：{src}")

    models = _model_dirs()
    if not models:
        raise ValueError(
            f"{MODELS_DIR} 下没有任何模型（需要 <名字>/G_*.pth + config.json）。"
            "把音色模型放进去后用 /刷新rvc模型 重新读取。"
        )
    picked = None
    for d in models:
        if d.name == str(model_dropdown):
            picked = d
            break
    if picked is None:
        picked = models[0]
        log(f"未匹配到模型 '{model_dropdown}'，回退 {picked.name}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    # 2026-11-18：svc_f0 必须进缓存指纹，否则换算法会命中旧缓存（矩阵全是假数据）
    _svc_f0 = str(svc_f0_method or "").strip().lower()
    if not _svc_f0:
        _svc_f0 = os.environ.get("BACKEND_SVC_F0_DEFAULT", "harvest").strip().lower()
    if _svc_f0 not in ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest", "fcpe"):
        _svc_f0 = "dio"
    try:
        _den = float(str(denoise).strip() or -1)
    except Exception:
        _den = -1.0
    if _den < 0:
        _den = float(os.environ.get("BACKEND_DENOISE_STRENGTH", "0.6"))
    # 2026-11-18：denoise 也进指纹，否则降噪档位换不动（会命中同一 tag）
    tag = _fingerprint(src.name, src.stat().st_size, picked.name, key_shift, f0_method, _svc_f0, os.environ.get("BACKEND_AUTO_F0", "0"), os.environ.get("BACKEND_F0_MEDIAN", "0"),
                       os.environ.get("BACKEND_LEAD_SPLIT", "auto"),
                       f"den{round(_den, 3)}", MIX_VERSION)
    final_out = OUTPUT_DIR / f"cover-{tag}.wav"
    if final_out.is_file() and final_out.stat().st_size > 1024:
        log(f"缓存命中 {final_out.name}")
        return str(final_out), "true"

    log(f"开始翻唱: {src.name} -> {picked.name} (shift={key_shift}, f0={f0_method})")
    try:
        _t_dm = time.monotonic()
        vocals, inst = _demucs_separate(src)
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
                    log(f"[计时] 主唱分离 {time.monotonic() - _t_ks:.1f}s")
        # 2026-11-04：按会话 56b24645 的最终版把后处理链接回来
        import postproc

        vdn = vocals
        converted = CACHE_DIR / f"svc-{tag}.wav"
        _t_svc = time.monotonic()
        _svc_f0 = str(svc_f0_method or "").strip().lower()
        if not _svc_f0:
            # 2026-11-18 实测（同一首 270s）：harvest svc 43.4s / dio 15.8s，
            # 音准中位偏差 harvest 10.1c vs dio 10.3c，>100c 3.5% vs 5.0%。
            # 所以默认走 dio，要更稳可传 svc_f0_method=harvest。
            _svc_f0 = os.environ.get("BACKEND_SVC_F0_DEFAULT", "harvest").strip().lower()
        if _svc_f0 not in ("crepe", "crepe-tiny", "parselmouth", "dio", "harvest", "fcpe"):
            _svc_f0 = "dio"
        _svc_infer(vdn, picked, converted, int(key_shift or 0), _svc_f0)
        log(f"[计时] svc {time.monotonic() - _t_svc:.1f}s")
        # 2026-11-06：音准最后一道 —— 用 WORLD 把 SVC 输出的音高直接换成原唱旋律
        # （音色 sp/ap 仍是 SVC 的）。只有真分离出人声轨时才做，单轨回退时原唱人声
        # 里混着伴奏，硬套会把旋律带偏。关掉：BACKEND_PITCH_ALIGN=0
        if inst is not None and os.environ.get("BACKEND_PITCH_ALIGN", "0") != "0":
            try:
                import pitch_align

                aligned = CACHE_DIR / f"al-{tag}.wav"
                _t_al = time.monotonic()
                rep = pitch_align.align(converted, vdn, aligned)
                log(f"[计时] 音高对齐 {time.monotonic() - _t_al:.1f}s")
                log(f"音高对齐: 原唱有声 {rep['voiced_pct_ref']}% / 输出有声 {rep['voiced_pct_out']}%")
                converted = aligned
            except Exception as exc:  # noqa: BLE001
                log(f"音高对齐失败，用原始 SVC 输出: {exc}")
        _t_pp = time.monotonic()
        try:
            _den = float(str(denoise).strip() or -1)
        except Exception:  # noqa: BLE001
            _den = -1.0
        processed = postproc.run_chain(vdn, converted, CACHE_DIR / f"pp-{tag}.wav", CACHE_DIR,
                                     denoise=_den)
        log(f"[计时] 后处理 {time.monotonic() - _t_pp:.1f}s")
        if shift_accompaniment and int(key_shift or 0):
            # 伴奏同步变调代价高，这里只在明确要求时提示未实现细节
            log("shift_accompaniment 暂按原调混音")
        _t_mx = time.monotonic()
        _mix(processed, inst, final_out, vocal_vol, inst_vol)
        log(f"[计时] 混音 {time.monotonic() - _t_mx:.1f}s")
    except Exception:
        log("翻唱失败:\n" + traceback.format_exc())
        raise

    delivered = _export_mp3(final_out)
    log(f"完成 {delivered.name} 用时 {time.monotonic() - started:.1f}s")
    return str(delivered), "false"


def cache_info() -> dict:
    files = list(OUTPUT_DIR.glob("*.wav")) if OUTPUT_DIR.is_dir() else []
    total = sum(f.stat().st_size for f in files)
    return {"files": len(files), "bytes": total,
            "output_dir": str(OUTPUT_DIR), "models": list_models()}


def clear_cache() -> str:
    """只清理中间产物（cache/）。

    成品现在落在桌面「翻唱试听」里，那是给人试听/留档的，不该被一次
    「清缓存」按掉（2026-11-06 改输出目录时一起改的）。
    """
    removed = 0
    for d in (CACHE_DIR,):
        if not d.is_dir():
            continue
        for f in d.rglob("*"):
            if f.is_file():
                try:
                    f.unlink()
                    removed += 1
                except OSError:
                    pass
    return f"cleared {removed} files"


def build_app():
    import gradio as gr

    with gr.Blocks(title="rvc-backend") as demo:
        gr.Markdown("# rvc-backend\nDemucs + so-vits-svc 翻唱后端")
        with gr.Row():
            src = gr.Textbox(label="song_name_src（本地路径或 URL）")
            model = gr.Textbox(label="model_dropdown")
        with gr.Row():
            shift = gr.Slider(-24, 24, value=0, step=1, label="key_shift")
            f0 = gr.Dropdown(["crepe", "fcpe", "rmvpe", "harvest", "dio", "pm"],
                             value="harvest", label="f0_method")
        with gr.Row():
            vv = gr.Number(value=0, label="vocal_vol")
            iv = gr.Number(value=0, label="inst_vol")
            rr = gr.Number(value=0, label="reverb_intensity")
            dd = gr.Number(value=0, label="delay_intensity")
        with gr.Row():
            ir = gr.Number(value=0.75, label="index_rate")
            fr = gr.Number(value=3, label="filter_radius")
        with gr.Row():
            u_agg = gr.Number(value=10, label="uvr5_agg")
            u_tta = gr.Number(value=0, label="uvr5_tta")
            u_pp = gr.Checkbox(value=False, label="uvr5_postprocess")
            u_win = gr.Number(value=512, label="uvr5_window_size")
            u_hi = gr.Checkbox(value=False, label="uvr5_high_end_process")
        with gr.Row():
            m_bs = gr.Number(value=1, label="msst_batch_size")
            m_ov = gr.Number(value=0.25, label="msst_num_overlap")
            m_nm = gr.Checkbox(value=True, label="msst_normalize")
        with gr.Row():
            v_pp = gr.Checkbox(value=False, label="vocal_postprocess")
            s_acc = gr.Checkbox(value=False, label="shift_accompaniment")
        with gr.Row():
            s_f0 = gr.Textbox(value="", label="svc_f0_method")
            s_denoise = gr.Number(value=-1, label="denoise(-1=默认)")
            m_md = gr.Textbox(value="", label="msst_model")
            m_tta = gr.Checkbox(value=False, label="msst_use_tta")
        run = gr.Button("convert", variant="primary")
        out_path = gr.Textbox(label="out_path")
        cache_flag = gr.Textbox(label="cache")

        run.click(
            fn=convert,
            inputs=[src, shift, vv, iv, model, rr, dd, u_agg, u_tta, u_pp, u_win, u_hi,
                    m_bs, m_ov, m_nm, v_pp, s_acc, f0, ir, fr,
                    s_f0, m_md, m_tta],
            outputs=[out_path, cache_flag],
            api_name="convert",
        )

        # 只读端点：用 Button.click 注册，插件按 api_name 调用
        b_models = gr.Button("show_model", visible=False)
        t_models = gr.JSON(visible=False)
        b_models.click(fn=show_model, outputs=t_models, api_name="show_model")

        b_cache = gr.Button("cache_info", visible=False)
        t_cache = gr.JSON(visible=False)
        b_cache.click(fn=cache_info, outputs=t_cache, api_name="cache_info")

        b_clear = gr.Button("clear_cache", visible=False)
        t_clear = gr.Textbox(visible=False)
        b_clear.click(fn=clear_cache, outputs=t_clear, api_name="clear_cache")

        b_prof = gr.Button("list_voice_profiles", visible=False)
        t_prof = gr.JSON(visible=False)
        b_prof.click(fn=list_voice_profiles, outputs=t_prof, api_name="list_voice_profiles")

        b_msst = gr.Button("show_msst_models", visible=False)
        t_msst = gr.JSON(visible=False)
        b_msst.click(fn=show_msst_models, outputs=t_msst, api_name="show_msst_models")

    return demo


def main() -> int:
    global MODELS_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=3333)
    ap.add_argument("--models", default=str(MODELS_DIR))
    args = ap.parse_args()
    MODELS_DIR = Path(args.models).expanduser().resolve()
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "outputs").mkdir(exist_ok=True)
    log(f"models={MODELS_DIR} ({len(list_models())} 个)")
    log(f"python={PY}")
    log(f"svc.exe={'有' if SVC_EXE.is_file() else '缺失(需 uv pip install so-vits-svc-fork)'}")
    app = build_app()
    # Gradio 4/5/6 的 launch() 关键字在不同大版本之间增删过（6.x 去掉了 show_api），
    # 这里按签名过滤，避免因为一个可选参数把整个后端起不来。
    try:
        app = app.queue(default_concurrency_limit=1)
    except TypeError:
        app = app.queue()
    wanted = dict(
        server_name=args.host, server_port=args.port, show_api=True, quiet=False,
        allowed_paths=[str(OUTPUT_DIR), str(CACHE_DIR)],
    )
    accepted = set(inspect.signature(app.launch).parameters)
    kwargs = {k: v for k, v in wanted.items() if k in accepted}
    dropped = sorted(set(wanted) - set(kwargs))
    if dropped:
        log(f"launch() 不支持 {dropped}，已忽略")
    app.launch(**kwargs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
