import os, sys, subprocess, time, json, socket
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PY_EXE = ROOT / "rvc-backend/.venv/Scripts/python.exe"
LOG = ROOT / "logs/cover-backend.log"
FF = ROOT / "tools/ffmpeg.exe"
DESK = Path.home() / "Desktop" / "翻唱A-B试听"
SRC = ROOT / "rvc-backend/temp/src-愿与愁.mp3"

def port_pid(port=3333):
    out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True, errors="ignore").stdout
    for ln in out.splitlines():
        if f":{port} " in ln and "LISTENING" in ln:
            return int(ln.split()[-1])
    return None

def stop():
    pid = port_pid()
    if pid:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        time.sleep(3)

def start(auto_f0):
    env = dict(os.environ, BACKEND_AUTO_F0="1" if auto_f0 else "0", BACKEND_F0_METHOD="harvest")
    fh = open(LOG, "a", encoding="utf-8")
    p = subprocess.Popen([str(PY_EXE), "-X", "utf8", "server.py"], cwd=str(ROOT / "rvc-backend"),
                         stdout=fh, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env,
                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    for _ in range(90):
        time.sleep(2)
        try:
            socket.create_connection(("127.0.0.1", 3333), timeout=1).close()
            return p.pid
        except OSError:
            continue
    raise SystemExit("backend 起不来")

def convert(tag, key_shift=8):
    from gradio_client import Client
    c = Client("http://127.0.0.1:3333/", verbose=False)
    out = c.predict(song_name_src=str(SRC), api_name="/convert",
                    vocal_vol=0, inst_vol=0, model_dropdown="孙燕姿", key_shift=key_shift,
                    reverb_intensity=4, delay_intensity=0, uvr5_agg=10, uvr5_tta=0,
                    uvr5_postprocess=False, uvr5_window_size=512, uvr5_high_end_process=False,
                    msst_batch_size=1, msst_num_overlap=0.25, msst_normalize=True,
                    vocal_postprocess=False, shift_accompaniment=False, f0_method="harvest",
                    index_rate=0.75, filter_radius=3, denoise="-1", msst_model=False)
    wav = Path(str(out[0] if isinstance(out, (list, tuple)) else out))
    mp3 = DESK / f"愿与愁_{tag}.mp3"
    subprocess.run([str(FF), "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "320k", str(mp3)], check=True)
    print("OK", mp3.name, mp3.stat().st_size, flush=True)
    return mp3

if __name__ == "__main__":
    for auto, tag in ((False, "A_harvest"), (True, "B_autof0")):
        stop(); pid = start(auto)
        print(f"[{tag}] backend pid={pid} auto_f0={auto}", flush=True)
        try:
            convert(tag)
        finally:
            stop()
