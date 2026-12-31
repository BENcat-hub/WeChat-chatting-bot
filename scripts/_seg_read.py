import glob,re
for p in glob.glob(r"astrbot\data\plugins\astrbot_plugin_private_companion\*.py"):
    s=open(p,encoding="utf-8",errors="replace").read().splitlines()
    for i,l in enumerate(s):
        if "def _should_defer_segmenting_to_astrbot_tts" in l or "def _segmented_platform_allows" in l:
            print("FILE",p,"LINE",i+1)
            print("\n".join(f"{j+1}: {s[j]}" for j in range(i,min(len(s),i+45))))
            print("-----")
