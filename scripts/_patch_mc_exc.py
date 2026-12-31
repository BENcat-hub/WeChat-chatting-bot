from pathlib import Path

p = Path(r"C:\Users\Administrator.DESKTOP-LD9CS9H\Documents\deepseek-harness\default-workspace\wechat-ai-stack\astrbot\data\plugins\astrbot_plugin_memory_companion\core\service.py")
s = p.read_text("utf-8")
a = 'logger.warning("[MemoryCompanion] 核心记忆自动沉淀失败: %s", exc)'
b = 'logger.warning("[MemoryCompanion] 核心记忆自动沉淀失败: %s", exc, exc_info=True)'
c = 'logger.warning("[MemoryCompanion] 自动自然遗忘维护失败: %s", exc)'
d = 'logger.warning("[MemoryCompanion] 自动自然遗忘维护失败: %s", exc, exc_info=True)'
print("counts", s.count(a), s.count(c))
s = s.replace(a, b).replace(c, d)
p.write_text(s, "utf-8")
import py_compile
py_compile.compile(str(p), doraise=True)
print("ok")
