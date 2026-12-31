import sys
sys.path.insert(0, r"astrbot\data\plugins")
try:
    from astrbot_plugin_memory_companion.core.models import MemoryRecord, EntityRef
    print("import ok", MemoryRecord, EntityRef)
except Exception as e:
    import traceback; traceback.print_exc()
