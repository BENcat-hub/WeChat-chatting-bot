# 排查 · SQLite「unable to open database file」（Windows 偶发）

## 触发条件

- 日志或微信里出现 `sqlite3.OperationalError: unable to open database file`，或 AstrBot 回一句「调用插件 xxx 时出现异常」。
- 特征是**偶发**：同一功能大部分时候正常，隔几十分钟炸一次，重启后暂时安静。
- 典型库：`astrbot\data\plugin_data\<plugin>\*.db`（WAL 模式）。

## 首选姿势（按顺序，别跳）

1. **先证明库没坏**（不做这步就会瞎恢复备份）：
   ```
   astrbot\.venv\Scripts\python.exe -c "import sqlite3;c=sqlite3.connect('file:astrbot/data/plugin_data/<p>/x.db?mode=ro',uri=True,timeout=5);print(c.execute('PRAGMA quick_check').fetchone())"
   ```
   `ok` 就是好的，问题在**打开**不在**内容**。
2. **找外部锁源**（这才是真凶，Windows 专属）：
   - `(Get-MpPreference).ExclusionPath` —— Defender 实时保护在扫这个目录就会周期性锁住 .db 几百毫秒。
   - `Get-Process SearchIndexer` —— `C:\Users\*\Documents` 是默认索引范围，工作区正好在下面，索引器也会来抢。
   - 判断：`C:\Users\...\Documents\...` 下的库 + Defender 排除里没有该目录 = 高危组合。
3. **解掉锁源**（立即生效，不用重启）：
   ```powershell
   Add-MpPreference -ExclusionPath "<...>\astrbot\data\plugin_data"
   Add-MpPreference -ExclusionPath "<...>\astrbot\data\plugins"
   & attrib.exe "+I" "<...>\astrbot\data\plugin_data" /S /D   # 打上"不索引"标志
   ```
4. **给插件补自愈**（选装但推荐）：`astrbot_plugin_memory_companion` 自带 `_run_with_database_recovery_sync`（退避 0.05/0.2/0.5s 重开连接），但**只有 2 个入口包了**，`upsert_identities` / `capture_write_batch` / `add_timeline_event` / `archive_stale_pending_memories` 四条写路径是裸调，一失败就抛给用户。
   补丁与验证脚本：`patches/astrbot-plugin-memory-companion-db-retry/{apply_patch.py,verify.py}`。
   ```
   astrbot\.venv\Scripts\python.exe patches\astrbot-plugin-memory-companion-db-retry\apply_patch.py
   astrbot\.venv\Scripts\python.exe -X utf8 patches\astrbot-plugin-memory-companion-db-retry\verify.py
   ```
   verify 会复制真实库到临时目录，先验正常写入、再注入一次 CANTOPEN 验重试，不碰线上库。
5. **重启 Plugin 进程**（代码补丁只在进程启动时读）：重启前**先确认看门狗在跑**（见反面清单）。

## 反面清单（试过不通的）

- ❌ 以为 `busy_timeout=3000` 能兜住 —— `SQLITE_BUSY` 才走 busy handler，文件**打开失败**是 `SQLITE_CANTOPEN`，一秒都不等。
- ❌ 反复重启 AstrBot —— 外部进程照样锁，重启只是重置了运气。
- ❌ 直接删库/回滚备份 —— 库通常是好的（quick_check ok），删了才是真的丢记忆。
- ❌ 只加 Defender 排除就完事 —— Windows Search 索引器同样会扫，两个都要处理。
- ❌ 以为补丁改完就生效 —— 插件代码在进程内存里，必须重启；`Detected file changes` 只是日志。
- ❌ **杀 AstrBot 前不确认看门狗**：`_bridge_watchdog.py` 掉了就没人拉起，会真停服。杀之前查一次（注意它跑在 **pythonw.exe** 里，只筛 `python.exe` 会漏）：
  ```
  Get-CimInstance Win32_Process -Filter "Name like '%python%'" | Where-Object { $_.CommandLine -match '_bridge_watchdog' }
  ```
  没有就手动起：`powershell -File scripts\_start_astrbot_detached.ps1`（它会连看门狗一起拉）。

## 验证方式

- `patches/.../verify.py` 两条都 `[PASS]`（正常写入 + 注入 CANTOPEN 后自动重试成功，`attempts=1 successes=1`）。
- 起来后查新日志：`grep -ac "unable to open database file" logs/astrbot-<时间戳>.log` = 0。
- 库内容对得上：`SELECT COUNT(*) FROM memories` / `knowledge_nodes` 数量与出事前一致。
