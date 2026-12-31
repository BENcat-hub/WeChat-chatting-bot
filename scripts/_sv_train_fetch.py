"""从 QQ 音乐（本人 VIP 凭据）拉某歌手曲目 → demucs 分离人声 → 统一 44.1k 单声道 → 切片。

数据处理顺序（按本人要求）：
  1. 下载原始 mp3 到 rvc-backend/train_src/qq/      ← 元数据/中间物都不进 train/
  2. demucs 分离人声 → rvc-backend/train_src/vocals/
  3. 统一重采样 44.1kHz / 单声道，按静音切 8~14s 片段
  4. 片段落 rvc-backend/train/raw/<dst_name>/        ← 这里只放能直接喂 svc 的 wav
  5. manifest 写 rvc-backend/train_meta/manifest.json（数据集之外）

用法（用 astrbot venv，它装了 qqmusic_api）:
  python -X utf8 scripts/_sv_train_fetch.py --singer 孙燕姿 --want 80
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

from qqmusic_api import Client, Credential
from qqmusic_api.modules.song import SongFileInfo, SongFileType

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "rvc-backend" / "train_src" / "qq"
VOC_DIR = ROOT / "rvc-backend" / "train_src" / "vocals"
RAW_ROOT = ROOT / "rvc-backend" / "train" / "raw"
META = ROOT / "rvc-backend" / "train_meta"
MANI = META / "manifest.json"
SINGER_MID = "001pWERg3vFgg8"   # 孙燕姿
BAD = re.compile(r"live|演唱会|伴奏|纯音乐|inst|instrumental|カラオケ|前奏|铃声|remix|dj版|翻自|cover|钢琴|吉他版", re.I)


def find_cred() -> Path | None:
    for base in [ROOT, *ROOT.parents][:6]:
        p = base / "secrets" / "qqmusic_credential.json"
        if p.is_file():
            return p
    return None


def pick_quality(types: list) -> str:
    names = {str(getattr(t, "name", t)) for t in types}
    for name in ("FLAC", "MP3_320", "MP3_192", "MP3_128"):
        if name in names:
            return name
    return "MP3_320"


async def download(args) -> list[dict]:
    cred_path = find_cred()
    cred = Credential.model_validate_json(cred_path.read_text("utf-8")) if cred_path else None
    print("cred:", cred_path, "musicid:", getattr(cred, "musicid", None), flush=True)
    client = Client(cred) if cred else Client()

    songs: list[dict] = []
    seen_mid_preview: set[str] = set()
    page = 1
    while page <= 20 and len(songs) < args.want * 3:
        try:
            resp = await client.singer.get_songs_list(mid=SINGER_MID, page=page, num=30)
        except TypeError:
            resp = await client.singer.get_songs_list(SINGER_MID, num=30, page=page)
        rows = getattr(resp, "song_list", None) or getattr(resp, "song", None) or getattr(resp, "songs", None) or []
        if not rows:
            break
        for s in rows:
            _m = str((s.get("mid") if isinstance(s, dict) else getattr(s, "mid", "")) or "")
            if _m:
                seen_mid_preview.add(_m)
            if isinstance(s, dict):
                name = str(s.get("name") or s.get("title") or "")
                mid = str(s.get("mid") or s.get("song_mid") or "")
                dur = int(s.get("interval") or 0)
                who = ",".join(str(x.get("name", "")) for x in (s.get("singer") or []))
            else:
                name = str(getattr(s, "name", "") or getattr(s, "title", ""))
                mid = str(getattr(s, "mid", "") or getattr(s, "song_mid", ""))
                dur = int(getattr(s, "interval", 0) or 0)
                singers = getattr(s, "singer", None) or []
                who = ",".join(str(getattr(x, "name", "")) for x in singers) if singers else ""
            if not mid or not name or BAD.search(name):
                continue
            if args.singer not in who:
                continue
            if not (args.min_dur <= dur <= args.max_dur):
                continue
            med = ""
            fobj = s.get("file") if isinstance(s, dict) else getattr(s, "file", None)
            if isinstance(fobj, dict):
                med = str(fobj.get("media_mid") or "")
            elif fobj is not None:
                med = str(getattr(fobj, "media_mid", "") or "")
            songs.append({"mid": mid, "media_mid": med or mid, "name": name, "dur": dur, "singer": who})
        page += 1
        if not rows:
            break
        total = int(getattr(resp, "total_num", 0) or 0)
        if total and len(seen_mid_preview) >= total:
            break
        if not total and len(rows) < 30:
            break
    seen, uniq = set(), []
    for s in songs:
        if s["mid"] in seen:
            continue
        seen.add(s["mid"])
        uniq.append(s)
    print(f"候选 {len(uniq)} 首，目标 {args.want}", flush=True)

    SRC_DIR.mkdir(parents=True, exist_ok=True)
    META.mkdir(parents=True, exist_ok=True)
    repo = json.loads(MANI.read_text("utf-8")) if MANI.is_file() else {}
    got = 0
    for s in uniq:
        if got >= args.want:
            break
        dst = SRC_DIR / f"{s['mid']}.mp3"
        if dst.is_file() and dst.stat().st_size > 200_000:
            repo[s["mid"]] = {**repo.get(s["mid"], {}), **s, "bytes": dst.stat().st_size, "file": str(dst.relative_to(ROOT))}
            got += 1
            continue
        q = "MP3_320"
        try:
            det = await client.song.get_detail(s["mid"])
            types = [getattr(t, "file_type", None) for t in (getattr(det, "file", None) or [])]
            if types:
                q = pick_quality([t for t in types if t])
        except Exception:
            pass
        try:
            finfo = [SongFileInfo(mid=s["mid"], file_type=getattr(SongFileType, q, SongFileType.MP3_320))]
            urls = await client.song.get_song_urls(finfo, file_type=getattr(SongFileType, q, SongFileType.MP3_320))
            items = getattr(urls, "data", None) or getattr(urls, "urls", None) or []
            purl = ""
            if items:
                first = items[0]
                purl = str(getattr(first, "purl", "") or (first.get("purl") if isinstance(first, dict) else "") or "")
            url = ""
            if purl:
                if purl.startswith("http"):
                    url = purl
                else:
                    try:
                        cdn = await client.song.get_cdn_dispatch()
                        sip = getattr(cdn, "sip", None) or []
                        url = (sip[0] if sip else "https://isure.stream.qqmusic.qq.com/") + purl
                    except Exception:
                        url = "https://isure.stream.qqmusic.qq.com/" + purl
            if not url:
                print("skip(no url)", s["name"], flush=True)
                continue
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                blob = r.read()
            if len(blob) < 200_000:
                print("skip(small)", s["name"], len(blob), flush=True)
                continue
            dst.write_bytes(blob)
            repo[s["mid"]] = {**s, "bytes": len(blob), "file": str(dst.relative_to(ROOT)), "quality": q}
            got += 1
            print(f"[{got:3d}] {s['name']} {s['dur']}s {len(blob)//1024}KB {q}", flush=True)
        except Exception as exc:  # noqa: BLE001
            print("fail", s["name"], type(exc).__name__, str(exc)[:100], flush=True)
        if got and got % 10 == 0:
            MANI.write_text(json.dumps(repo, ensure_ascii=False, indent=1), "utf-8")
    MANI.write_text(json.dumps(repo, ensure_ascii=False, indent=1), "utf-8")
    print(f"下载完成 {len(repo)} 首 / {sum(v['dur'] for v in repo.values())/60:.1f} 分钟", flush=True)
    return list(repo.values())


def separate_all(limit: int | None = None) -> int:
    """demucs 批量分离人声（只处理还没有 vocals 的）。"""
    VOC_DIR.mkdir(parents=True, exist_ok=True)
    jobs = sorted(SRC_DIR.glob("*.mp3"))
    done = 0
    for mp3 in jobs:
        out = VOC_DIR / f"{mp3.stem}.wav"
        if out.is_file() and out.stat().st_size > 100_000:
            done += 1
            continue
        if limit is not None and done >= limit:
            break
        work = VOC_DIR / "_work"
        if work.exists():
            shutil.rmtree(work, ignore_errors=True)
        cmd = [str(ROOT / "rvc-backend" / ".venv" / "Scripts" / "python.exe"), "-X", "utf8",
               "-m", "demucs", "--two-stems=vocals", "-n", "htdemucs",
               "-o", str(work), str(mp3)]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        cand = list(work.rglob("vocals.wav"))
        if proc.returncode != 0 or not cand:
            print("demucs fail", mp3.name, (proc.stderr or "")[-160:], flush=True)
            continue
        shutil.move(str(cand[0]), str(out))
        shutil.rmtree(work, ignore_errors=True)
        done += 1
        print(f"vocals [{done}/{len(jobs)}] {mp3.stem}", flush=True)
    print(f"人声分离完成 {done} 首", flush=True)
    return done


def slice_to_dataset(dst_name: str, seg_min: float = 8.0, seg_max: float = 14.0) -> int:
    """44.1k 单声道 + 静音切分，片段写 train/raw/<dst_name>/。"""
    import numpy as np
    import soundfile as sf

    out_dir = RAW_ROOT / dst_name
    out_dir.mkdir(parents=True, exist_ok=True)
    total = 0
    for wav in sorted(VOC_DIR.glob("*.wav")):
        y, sr = sf.read(str(wav), always_2d=True, dtype="float32")
        mono = y.mean(axis=1)
        if sr != 44100:
            import librosa
            mono = librosa.resample(mono, orig_sr=sr, target_sr=44100)
            sr = 44100
        n = len(mono)
        seg_len = int(seg_max * sr)
        idx, start, k = 0, 0, 0
        # 简单能量切分：每段到 seg_max 或遇到 ≥0.35s 的静音（<-40dBFS）就切
        win = int(0.05 * sr)
        while start < n:
            end = min(start + seg_len, n)
            if end - start >= int(seg_min * sr) or end == n:
                best = None
                p = start + int(seg_min * sr)
                while p < end - win:
                    chunk = mono[p:p + win]
                    if 20 * np.log10(np.sqrt(np.mean(chunk ** 2)) + 1e-9) < -40:
                        q = p
                        while q < min(p + int(0.5 * sr), end - win) and 20 * np.log10(np.sqrt(np.mean(mono[q:q + win] ** 2)) + 1e-9) < -40:
                            q += win
                        best = q
                        break
                    p += win
                cut = best if best else end
                seg = mono[start:cut]
                if len(seg) >= int(seg_min * sr):
                    k += 1
                    sf.write(str(out_dir / f"{wav.stem}_{k:03d}.wav"), seg, sr)
                    total += 1
                start = cut
            else:
                seg = mono[start:end]
                if len(seg) >= int(seg_min * sr):
                    k += 1
                    sf.write(str(out_dir / f"{wav.stem}_{k:03d}.wav"), seg, sr)
                    total += 1
                start = end
    mins = 0.0
    for f in out_dir.glob("*.wav"):
        import wave
        with wave.open(str(f)) as w:
            mins += w.getnframes() / w.getframerate() / 60
    print(f"数据集就绪 {out_dir.name}: {total} 片段 / {mins:.1f} 分钟", flush=True)
    return total


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--singer", default="孙燕姿")
    ap.add_argument("--dst", default="孙燕姿2")
    ap.add_argument("--want", type=int, default=80)
    ap.add_argument("--min-dur", type=int, default=90)
    ap.add_argument("--max-dur", type=int, default=420)
    ap.add_argument("--skip-download", action="store_true")
    ap.add_argument("--sep-limit", type=int, default=0)
    ap.add_argument("--no-slice", action="store_true")
    args = ap.parse_args()

    if not args.skip_download:
        await download(args)
    separate_all(limit=(args.sep_limit or None))
    if not args.no_slice:
        slice_to_dataset(args.dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
