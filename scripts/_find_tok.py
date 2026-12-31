import json, urllib.request, os
# read token
tok = None
for p in ("logs/bridge.err.log",):
    pass
cfg = None
for cand in (r"akasha-bridge\config.json", r"akasha-bridge\config.yaml", r"logs\weflow_token.txt"):
    if os.path.exists(cand):
        print("found", cand)
# simpler: query via bridge's weflow token file if any
for root, dirs, files in os.walk("akasha-bridge"):
    for f in files:
        if "token" in f.lower() or f == "config.json":
            print(os.path.join(root, f))
