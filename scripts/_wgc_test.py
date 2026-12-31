import sys, os, time
from pathlib import Path
from windows_capture import WindowsCapture

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("logs/wgc-test.png")
hwnd = int(sys.argv[2]) if len(sys.argv) > 2 else 7278236
print("capture hwnd", hwnd, flush=True)

cap = WindowsCapture(window_hwnd=hwnd, cursor_capture=False, draw_border=False)
done = {"n": 0}


@cap.event
def on_frame_arrived(frame, control):
    done["n"] += 1
    try:
        frame.save_as_image(str(out))
    except Exception as exc:
        print("save err", exc, flush=True)
    print("frame", done["n"], "size", getattr(frame, "width", "?"), getattr(frame, "height", "?") if hasattr(frame, "height") else "", flush=True)
    control.stop()


@cap.event
def on_closed():
    print("closed", flush=True)


t0 = time.time()
cap.start()
print("done in %.1fs frames=%d exists=%s size=%s" % (time.time() - t0, done["n"], out.exists(), out.stat().st_size if out.exists() else 0), flush=True)
