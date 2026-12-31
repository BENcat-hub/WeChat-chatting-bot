import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import wxui  # noqa: E402

out = {}
cfg = wxui.config()
try:
    msgs = wxui.api(cfg, "/api/v1/messages", talker="filehelper", limit=4).get("messages", [])
    out["last"] = [{"isSend": m.get("isSend"), "content": (m.get("content") or "")[:80],
                    "localId": m.get("localId"), "createTime": m.get("createTime")} for m in msgs[-4:]]
except Exception as exc:
    out["err"] = repr(exc)
try:
    hwnd, rect, why = wxui.ensure_window_nofocus(cfg)
    reg = wxui._regions(cfg, rect)["bottom"]
    lines, meta = wxui.ocr_region(cfg, hwnd, rect, reg, "bottom")
    out["bottom"] = [l["text"] for l in lines]
except Exception as exc:
    out["err2"] = repr(exc)
(ROOT / "logs" / "_probe_state.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
print("done")
