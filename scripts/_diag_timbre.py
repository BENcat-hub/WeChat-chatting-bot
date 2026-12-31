import os, sys, glob, time
sys.path.insert(0, os.path.abspath("rvc-backend"))
os.chdir("rvc-backend")
from pathlib import Path
import numpy as np, soundfile as sf, librosa
import server as S
import postproc

stem = sorted(glob.glob("cache/stems-*/"), key=os.path.getmtime)[-1]
voc = Path(stem) / "vocals.wav"
model = Path("models/孙燕姿2")

def hnr_db(y, sr, hop=1024):
    vals = []
    for i in range(0, len(y) - 4096, 4096):
        seg = y[i:i + 4096] * np.hanning(4096)
        if np.sqrt(np.mean(seg ** 2)) < 1e-4:
            continue
        ac = np.correlate(seg, seg, "full")[4095:]
        lo, hi = int(sr / 1100), int(sr / 70)
        if hi >= len(ac):
            continue
        peak = ac[lo:hi].max()
        vals.append(10 * np.log10(max(peak, 1e-9) / max(ac[0], 1e-9)))
    return float(np.median(vals)) if vals else -99.0

def metrics(path):
    y, sr = sf.read(path, always_2d=True, dtype="float64"); y = y.mean(1)
    S_ = librosa.stft(y.astype(np.float32), n_fft=1024, hop_length=256)
    mag = np.abs(S_)
    flux = float(np.mean(np.sum(np.maximum(np.diff(mag, axis=1), 0), axis=0)))
    hf = float(np.mean(mag[200:400]) / max(np.mean(mag[10:100]), 1e-9))  # 4k~8k vs 200~2k
    return dict(hnr=hnr_db(y, sr), flux=flux, hf=hf, peak=float(np.abs(y).max()))

for cl in (0.0, 0.45):
    t0 = time.time()
    out = S._svc_infer(voc, model, Path("cache") / f"diag-cl{int(cl*100)}.wav", 0, "harvest")
    print(f"cl={cl} svc {time.time()-t0:.1f}s", flush=True)
    for den in (0.0, 1.6):
        dst = Path("cache") / f"diag-cl{int(cl*100)}-den{int(den*10)}.wav"
        postproc.run_chain(voc, out, dst, Path("cache"), denoise=den)
        m = metrics(dst)
        print(f"  cl={cl} den={den}: HNR {m['hnr']:.1f}dB flux {m['flux']:.2f} hf {m['hf']:.3f} peak {m['peak']:.3f}", flush=True)
