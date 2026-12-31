import os, sys, glob, time, subprocess
sys.path.insert(0, os.path.abspath("rvc-backend"))
os.chdir("rvc-backend")
from pathlib import Path
import numpy as np, soundfile as sf, librosa
import server as S, postproc

DESK = Path.home() / "Desktop" / "翻唱A-B试听"
stem = sorted(glob.glob("cache/stems-*/"), key=os.path.getmtime)[-1]
voc = Path(stem) / "vocals.wav"
inst = Path(stem) / "inst_sum.wav"
FF = Path("../tools/ffmpeg.exe").resolve()

def flatness(y, sr):
    S_ = np.abs(librosa.stft(y.astype(np.float32), n_fft=1024, hop_length=512))
    f = librosa.feature.spectral_flatness(S=S_)
    return float(np.median(f))

def leak_db(y, sr, ref_silent):
    hop = 0.01; n = min(len(y), len(ref_silent)); seg = int(sr*hop)
    vals = []
    for i in range(n):
        if not ref_silent[i]: continue
        s0 = y[i*seg:(i+1)*seg]
        if s0.size: vals.append(np.sqrt(np.mean(s0**2)))
    return 20*np.log10(max(np.mean(vals), 1e-9)) if vals else -99

ref, srr = sf.read(str(voc), always_2d=True, dtype="float64"); ref = ref.mean(1)
db = librosa.amplitude_to_db(np.abs(librosa.stft(ref.astype(np.float32))), ref=np.max)
frame_db = db.mean(0); top = np.percentile(frame_db, 95)
silent = frame_db < (top - 42.0)

cases = [
    ("A_老模型_孙燕姿_n04_cl45_den16", "孙燕姿", 0.4, 0.45, 1.6),
    ("B_新模型_孙燕姿2_n04_cl45_den16", "孙燕姿2", 0.4, 0.45, 1.6),
    ("C_新模型_孙燕姿2_n067_cl45_den16", "孙燕姿2", 0.667, 0.45, 1.6),
    ("D_新模型_孙燕姿2_n09_cl45_den16", "孙燕姿2", 0.9, 0.45, 1.6),
    ("E_新模型_孙燕姿2_n067_cl0_den0", "孙燕姿2", 0.667, 0.0, 0.0),
]
for name, model, noise, cl, den in cases:
    os.environ["BACKEND_NOISE_SCALE"] = str(noise)
    os.environ["BACKEND_CLUSTER_RATIO"] = str(cl)
    t0 = time.time()
    raw = Path("cache") / f"set-{name}.wav"
    S._svc_infer(voc, Path("models") / model, raw, 0, "harvest")
    pp = Path("cache") / f"set-{name}-pp.wav"
    postproc.run_chain(voc, raw, pp, Path("cache"), denoise=den)
    y, sr = sf.read(str(pp), always_2d=True, dtype="float64"); y = y.mean(1)
    mp3 = DESK / f"{name}.mp3"
    subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(pp), "-b:a", "320k", str(mp3)], check=True)
    print(f"{name}: {time.time()-t0:.0f}s flat {flatness(y, sr):.4f} leak {leak_db(y, sr, silent):.1f}dB peak {np.abs(y).max():.3f}", flush=True)
