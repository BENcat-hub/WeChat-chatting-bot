
## 2026-11-18 微信 PostMessage 与桌面目录完整性
- 现象：发消息时鼠标被抢着点搜索框/聊天行。解法：`scripts/wxui-config.json` 用 `input_backend="message"`（winmsg PostMessage）+ `locate_search_first=false`（侧栏优先）；High 完整性下 PostMessage 完全可用，实测光标位移 0px。
- 现象：翻唱成品写桌面 `Permission denied`。解法一：`icacls <dir> /setintegritylevel (OI)(CI)L`；解法二：后端以 High 启动（从 High shell `Start-Process`，venv 的 python 启动器会把子进程降成 Low）。

## 2026-11-18 so-vits-svc-fork 参数与 f0 注入
- `so-vits-svc-fork 4.2.30` 的 `infer_silence` 没有 `noise_scale_w`/`sdp_ratio`（那是 4.0 的参数），传了直接 TypeError → 回退 svc.exe。
- f0 白名单只认 crepe/crepe-tiny/parselmouth/dio/harvest；parselmouth 在 `_svc_infer` 里被硬折成 harvest。加 fcpe 要 monkeypatch `so_vits_svc_fork.f0.compute_f0` 且同时替换 `inference.core.compute_f0`，断言帧长等于目标长度。
- gradio `/convert` 实际只暴露 23 个形参，**没有 `msst_use_tta`**；`denoise`/`svc_f0_method` 是 str，`msst_model` 是 bool。缓存指纹必须含 `svc_f0` 与 `denoise`，否则换算法/换档位全命中旧缓存（表里会出现 0.1s 的假数据）。

## 2026-11-18 文件投递校验
- `wxui.py send-file` 走 `send_image(as_file=True)`；文件在消息模式下**不能**用 WM_PASTE（Qt 不认，文件卡在输入框里永不落库），必须抢前台 + 原生 Ctrl+V + Enter；文件校验超时单独给 `verify_timeout_file_s`（默认 90s，图片仍是 15~45s）。
- 重发队列的「其实已送达就丢弃」逻辑能防重复（日志 `重发队列：… 其实已送达（localId=…），丢弃不重发`），但它按时间窗匹配，可能把同名相近的文件误判成已送达。

- 翻唱「薄/糙/丢细节」：`rvc-backend/server.py:_demucs_separate` 只取 `paths["other"]` 当伴奏——**demucs 把贝斯和鼓分在 bass/drums 两个 stem**，只拿 other 等于整段丢掉低频与鼓（实测成品 40~125Hz 比原曲低 9~19dB）。解法：bass+drums+other 相加（或优先 no_vocals），并把 `inst_sum.wav` 命名进 `MIX_VERSION` 缓存指纹。
- 成品变 mono：`_mix` 里「人声单声道 / 伴奏立体声」时把伴奏降成单声道；反过来把**人声复制到多声道**才对，老成品(3_harvest_f0.mp3)是 stereo 320k，我们的曾是 mono 192k。
- 后处理里 HF_CUT 默认 1.0 = 不低通，`clean_vocal_output` 的 8k+ 缺口其实来自 svc 声码器（vs 原唱人声 −4~7dB）；`BACKEND_HF_TILT_DB` / `BACKEND_HF_TILT_FROM` 可加空气感（+3dB@8k 只追回 ~0.9dB，作用有限）。
- 查「以前某版参数」：会话历史在 `$DSH_HOME/sessions/--<workspace>--/session-*/session.v4.jsonl.zstd`，多帧 zstd，要 `zstd.ZstdDecompressor().stream_reader(f, read_across_frames=True)`；**系统 python 与 astrbot venv 有 zstandard，rvc-backend venv 没有**。老成品命名可反查：`3_harvest_f0.mp3` ← `rvc-backend/output/luoye-f0-harvest-1027-1410.mp3`。
- [2026-11-19] 伴奏 bass+drums+other 相加会顶到 1.3 以上：inst_sum 削波（愿与愁 1992 样本），听感是特定半句破音，且新旧模型都破（共用伴奏链）。→ 分离后与混音前各加 0.95 余量，并把 MIX_VERSION 升版本，否则旧 stems 缓存会绕过补丁。
- [2026-11-19] `Path.open("utf-8")` 把编码当 mode，抛 `ValueError: invalid mode: 'utf-8'`；要 `.open("r", encoding="utf-8")`。
- [2026-11-19] PowerShell 5.1 无 BOM 的 .ps1 按 ANSI 读：脚本里出现中文（模型名/歌名参数）会引发"字符串缺少终止符"式解析错。→ 文件存成 UTF-8 **带 BOM**。
- [2026-11-19] `_restart_backend_high.ps1` 放进 job 里跑，job_kill 会连后端一起带走；要前台跑，或让脚本自己 Start-Process 后再退出。
- [2026-11-19] 插件"默认模型"在 `astrbot/data/user_preferences.json` 里按用户存 `default_model_index`（1-based，对应 /show_model 顺序），改插件配置只影响新用户；老用户要同时改这文件。
- [2026-11-24] 装 metadata 写 `astrbot_version: ">=4.29.4,<5"` 的插件，本机 4.29.1 **硬拒**（`star_manager._validate_astrbot_version_specifier` → `PluginVersionUnsupportedError`，不是警告）。两条路：改 metadata 声明，或升本体。升级用本地 wheel + `pip install --no-deps`（3~5s 窗口，不给看门狗 45s 拉起旧实例抢文件锁的机会），升完**必须重跑** `patches/astrbot-tts-tag-clean/apply_patch.py`。另：日志里 `Detected file changes` 只是记录，新插件/新目录不会热加载，必须重启。

- [2026-11-20] 跑调≠对齐问题：量同歌三版 svc f0 的八度错率（对比 demucs 原唱人声）：harvest 2.68% / fcpe 8.34% / dio 11.73%。神经网络 f0 的"跑调"主要是整句翻八度，给 fcpe 加八度纠错只能修孤立帧（8.34→8.14，等于没用）。要准就 harvest。
- [2026-11-20] harvest 55.8s→50s 的加速做法：注入包装 so_vits_svc_fork.f0.compute_f0，把 harvest 放到 16k 单声道再插值回 p_len（`BACKEND_FAST_HARVEST=1`）；省下的是 f0 段，pyworld.harvest 本身仍是大头（41s 音频 ~5.9s）。
- [2026-11-20] 从 bash 用 PowerShell `Start-Process` 起后端会卡住不返回（重定向 stdio 时）；可靠做法是 python `subprocess.Popen(..., creationflags=DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP, stdin=DEVNULL)`。

- 2026-11-21 翻唱「主唱/和声来回跳」→ 在 fast-harvest 里对 f0 做 5 帧中值滤波（`BACKEND_F0_MEDIAN`，默认 5）就治住了：跳变 3.94%→2.47%，音准 ±50c 84.7%→83.8%（几乎不掉）。**量音准必须量纯人声轨 `cache/svc-*.wav`，直接量混音 mp3 全是伴奏干扰的假数**；新增开关一定要进 `_fingerprint(...)`，否则两次不同配置命中同一缓存、文件 md5 完全一样。
- 2026-12-31 「改动上传 github」走 `_restore-20261103/gh_api_push2.py`：`python` 不在 PATH → 用 `rvc-backend\.venv\Scripts\python.exe -X utf8`；`--apply` 一次 POST 738 个 tree entries 会 422「input too large / timed out」→ 脚本改成 `--tree-batch 50` 基于 `base_tree` 链式建树；blob 传完后可 `--skip-upload` 只建树+commit+改 ref。
