import asyncio
import importlib
import json
import sys
import time
import types

mod = importlib.import_module("astrbot_plugin_private_companion.proactive_message")
helpers = importlib.import_module("astrbot_plugin_private_companion.helpers")
PM = mod.ProactiveMessageMixin

out = {}

# 1) 出站守卫
cases = [
    "那句写完我自己先得意了两秒 挺像那么回事？",
    "今天风好大 我先回去了",
    "你吃饭了吗？",
    "我挺喜欢这张的（他应该会喜欢）",
    "刚拍了照片 有点糊",
]
out["guard"] = {c: helpers.finalize_outbound_chat_text(c) for c in cases}

# 2) 自述记录
obj = object.__new__(PM)
obj.data = {}
now = time.time()


async def fake_desc(path, umo=""):
    return "蓝发少女在室内自拍，能看到窗户"


obj.describe_image_for_caption = fake_desc
obj.data["recent_photo_continuity"] = {}

asyncio.get_event_loop().run_until_complete(
    obj._remember_sent_photo_self_view("umo-a", "C:/tmp/a.jpg", "今天光线不错", source="proactive")
)
asyncio.get_event_loop().run_until_complete(
    obj._remember_sent_photo_self_view("umo-b", "C:/tmp/b.jpg", "", source="passive")
)
out["records_umo_a"] = obj._sent_photo_self_view_records("umo-a")
out["render_a"] = obj._render_sent_photo_self_awareness_text("umo-a")

# 3) 归档注释（消费一次）
note1 = obj._sent_photo_archive_note("umo-a")
note2 = obj._sent_photo_archive_note("umo-a")
out["note1"] = note1
out["note2"] = note2

# 4) 请求注入幂等
req = types.SimpleNamespace(system_prompt="系统提示")
ev = types.SimpleNamespace(unified_msg_origin="umo-a")
ok1 = asyncio.get_event_loop().run_until_complete(
    obj._append_sent_photo_self_awareness_to_request(ev, req)
)
ok2 = asyncio.get_event_loop().run_until_complete(
    obj._append_sent_photo_self_awareness_to_request(ev, req)
)
out["inject"] = {"first": ok1, "second": ok2, "prompt": getattr(req, "system_prompt", "")}

# 5) 关闭开关后不再渲染
obj.runtime_persona_setting = None
with open("tmp-test-sentphoto.out.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print("done")
