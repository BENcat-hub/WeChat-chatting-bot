import os, sys, glob, subprocess
sys.path.insert(0, os.path.abspath("rvc-backend"))
os.chdir("rvc-backend")
from pathlib import Path
import numpy as np, soundfile as sf
import server as S

DESK = Path.home() / "Desktop" / "翻唱A-B试听"
stem = sorted(glob.glob("cache/stems-*/"), key=os.path.getmtime)[-1]
inst = Path(stem) / "inst_sum.wav"
FF = Path("../tools/ffmpeg.exe").resolve()
print("inst:", inst, inst.is_file())
for pp in sorted(glob.glob("cache/set-*-pp.wav")):
    name = Path(pp).name[len("set-"):-len("-pp.wav")]
    final = Path("cache") / f"mix-{name}.wav"
    S._mix(Path(pp), inst, final, 0, 0)
    y, sr = sf.read(str(final), always_2d=True, dtype="float64")
    mp3 = DESK / f"{name}.mp3"
    subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(final), "-b:a", "320k", str(mp3)], check=True)
    print(f"{name}: peak {np.abs(y).max():.3f} ch {y.shape[1]} -> {mp3.name}", flush=True)
