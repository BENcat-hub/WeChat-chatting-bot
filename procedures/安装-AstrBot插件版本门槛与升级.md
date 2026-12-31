# 安装 · AstrBot 插件版本门槛与本体升级

## 触发条件

- 往 `wechat-ai-stack/astrbot/data/plugins/` 装第三方插件，metadata 里写了 `astrbot_version: ">=4.29.4,<5"` 这类比本机高的下限。
- 或者要"顺手把 AstrBot 升到 x.y.z"。

## 首选姿势（可直接抄）

1. **先看门槛会不会挡**：`astrbot/core/star/star_manager.py::_validate_astrbot_version_specifier` 是**硬校验**，不满足直接 `raise PluginVersionUnsupportedError`，插件连 import 都进不去——不是警告、不是跳过。
2. **接口兼容先静态验一遍**：把插件里所有 `astrbot.*` 引用抽出来，用 venv python 逐个 `importlib.import_module` + `hasattr` 探针跑一遍（`filter` 是子模块，用 `import astrbot.api.event.filter` 验）。全 `OK` 才谈"只放宽声明"。
3. **只放宽声明**（不升本体时）：`metadata.yaml` 的 `astrbot_version` 改成 `">=4.29.1,<5"`，留原始值在提交说明里；升级后记得改回 `>=4.29.4,<5`。
4. **要升本体**：
   ```
   astrbot\.venv\Scripts\python.exe -m pip download astrbot==4.29.4 --no-deps -d astrbot\.tmp-wheels
   astrbot\.venv\Scripts\python.exe -m pip install --dry-run astrbot\.tmp-wheels\astrbot-4.29.4-py3-none-any.whl   # 确认只换本体
   ```
   然后"停进程 → `--no-deps --upgrade` 装本地 wheel → 重跑补丁"一条链跑完，安装窗口压到 3~5 秒，看门狗（`scripts/_bridge_watchdog.py`，45s 间隔）来不及拉起旧实例抢文件锁。
5. **升级后必做**：`astrbot\.venv\Scripts\python.exe -X utf8 patches\astrbot-tts-tag-clean\apply_patch.py`，再用 `_restore-20261103\test_tts_clean2.py` 验证三条输出。
6. **重启生效**：新插件目录不会被热加载，`Detected file changes` 只是日志记录。杀 6185 端口属主 + 它的父 venv 进程，等看门狗拉起（约 45~70s）。

## 反面清单（试过不通的）

- ❌ 以为 metadata 版本不匹配只是 Dashboard 里显示个红字 → 实际整插件被拒，日志里只有一行 `Plugin xxx ...` 都没有。
- ❌ 复制进 `data/plugins/` 就等它自己加载 → 老进程不会扫描新目录，必须重启。
- ❌ 直接 `pip install astrbot==4.29.4`（联网解析依赖）→ 窗口几十秒到几分钟，看门狗可能中途拉起旧实例，pip 在 Windows 上替换被占用文件会失败。
- ❌ 升级完不跑 TTS 补丁 → 语音里又念出「PC下划线TTS」。
- ❌ 装完忘了 `purge` 的 `enabled` 默认是 `false`，发 `/画图` 完全无反应。

## 验证方式

- 版本：`logs/astrbot-<时间戳>.log` 首行 `AstrBot v4.29.4`（注意新实例可能改用时间戳日志，`logs/astrbot.out.log` 会停在旧实例）。
- 插件：日志里三个 `Plugin astrbot_plugin_(world|desire|purge) (版本) by ...` + 各自 `log level: INFO.`。
- 配置真的读到了：`Purge diary auto loop armed hour=22 umo=wechat-ob11:FriendMessage:1093403020`（不再是 `umo=(unset)`）。
- 命令层：在微信里发 `/世界`、`/欲望`、`/purge` 有回文。
