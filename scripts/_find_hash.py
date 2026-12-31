import os
needle = "97d39091fb125464c1f95f007471c128c1c651b2fcd79a2e66390b6a237172f0"
for root in (r"astrbot\data\plugin_data", r"astrbot\data\plugins\astrbot_plugin_private_companion"):
    for dp, dn, fns in os.walk(root):
        for fn in fns:
            p = os.path.join(dp, fn)
            try:
                if os.path.getsize(p) > 200_000_000: continue
                b = open(p, "rb").read()
                if needle.encode() in b:
                    print(p)
            except Exception: pass
