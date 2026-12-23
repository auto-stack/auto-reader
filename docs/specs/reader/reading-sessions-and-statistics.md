# reader/reading-sessions-and-statistics（SD-03，READER-015）

状态：canonical · 2026-12-23（READER-015 SD-03；T-01/T-04 冻结与实现，r2 终审通过后随 015 交付发布）。
范围：每窗格独立阅读会话与序号回执、双书对照表面、有效阅读时长统计与清除边界。覆盖 AC-03（V-05、V-06）。

## 1. 窗格会话模型与持久化

- 窗格 ID `pane_id ∈ {"p1","p2"}`（默认 `p1`）。会话键为 `(book_id, source_hash, pane_id, session_id)`；每个窗格另有独立持久单调计数 `epoch` 与每会话单调 `last_event_seq`。
- 存储文件：`<data>/reading-panes.json`，`version=1`，含 `counters:[{pane_id,max_epoch}]`（只增不减）与 `active:[...]`（至多 2 条记录，每窗格至多 1 条活动记录）。全部写入走 `write_with_backup` 读回校验；损坏或越界结构拒绝并返回 `corrupt_panes`，不静默重建丢 epoch。
- 模块：`src/back/reading_panes.at`（`pane_open/pane_close/pane_command/pane_event/pane_state_json`），HTTP 路由：
  - `POST /api/reader/pane/open` 入参 `{pane_id, book_id, source_hash, engine}`：校验书存在、`source_hash` 等于受管书目摘要、引擎白名单（EPUB `foliate-js@3d794195`、PDF `pdfjs@6.2.108`）。**同一本书已在另一窗格打开时返回 `{ok:false, error:"same_book_writable"}`**（首版同书只开一个可写窗格）。同 `pane_id` 重开先撤销旧会话：从 `active` 移除、调用 `reader_session_forget` 使旧 `session_id` 在服务会话表失效（后续 `/api/reader/command` 轮询返回 `active:false`、PDF 文件租约失效），并递增该 `pane_id` 的 `epoch`。返回 `{ok:true, pane_id, session_id, epoch, book_id, source_hash}`。PDF 会话复用 `pdf_session_open`（`pdf-` 前缀），EPUB 会话为 `rs-` 前缀并写入 `reader_session_put`。
  - `POST /api/reader/pane/close` `{session_id}`：撤销该会话并释放窗格槽位；重复关闭幂等返回 `{ok:true, already_closed:true}`，不递增其他窗格 epoch。
  - `POST /api/reader/pane/command` `{session_id, op, payload}`：`op` 白名单 `goto|prefs|display|focus|settings|flow|annotate|unannotate`；`payload` 必须是 ≤8192 字节的 JSON 对象文本（`goto` 另验 `index>=0` 整数）；仅当前活动 `session_id` 可入队（否则 `rejected_no_session`）。经 `session_command_enqueue` 分配单调 `seq` 入队到该会话命令文件，返回 `{ok, seq, epoch}`。非窗格普通阅读会话亦可用 `POST /api/reader/command/focus`（`op ∈ {focus, display}`）下发专注/显示命令。
  - `POST /api/reader/pane/event` `{session_id, epoch, event_seq, kind, payload}`：仅当前活动 `session_id` 且 `epoch` 等于当前窗格 epoch 且 `event_seq > last_event_seq` 才接受并持久更新 `last_event_seq`；旧 `session_id`、旧 `epoch` 或重复/更小 `event_seq` 一律返回 `{ok:false, error:"stale_session_or_seq"}`，零部分写入。
  - `GET /api/reader/pane/state`：返回 `{ok:true, state:{version, counters, active}}`。
- 引擎面会话撤销传导：`reader_command_get` 以 `reader_session_get(session_id).found` 计算 `active`；窗格撤销后 `/api/reader/command` 返回 `active:false, cmds:[]`。EPUB 适配器轮询（400ms）见到 `active:false` 立即置 `window.__reader.disposed=true`，调用 `focus.dispose()`（停推进计时器、清段落弱化、隐藏浮层）、`displayTransform.dispose()`、`rich.dispose()`，清 `cmdTimer` 并移除键盘监听；PDF 宿主页命令轮询（500ms）见到 `active:false` 调 `dispose()` 终止装载任务、停全部计时器并置 `document.body.dataset.disposed="1"`。被替换的旧 `dual-host` 子 iframe 因此自动停表销毁，不会继续写进度或接收键盘。

## 2. 双书对照表面（`dual-host.html`）

- 产品资产 `/api/reader/asset/dual-host.html` 提供同源父页 + 左右两个独立子 iframe（避免两个引擎 `mountProbe` 在同一 window 争抢 `window.__reader`）：
  - EPUB/重排子表面：`native-host.html?doc=<book_id>&session=<sid>&hash=<source_hash>`。
  - PDF 子表面：`pdf-host.html?session=<sid>`。
- 参数：`p1_sid, p1_kind(epub|pdf), p1_doc, p1_hash, p2_*`，可选 `active=p1|p2` 与 `link=1`（默认联动关闭）。查询参数经字符白名单过滤，书 ID/会话/hash 不带路径分隔符。窗格标题从真实 `/api/library/books/<id>` 读取。
- 活动窗格与键盘焦点：点击子表面、子 iframe `pointerdown/keydown` 捕获监听或顶部两书标签均调用 `setActive(id)`，更新 `.pane.active`、`aria-pressed`，并向各子 window 写 `__paneActive` 布尔值（供统计心跳只计活动窗格）和将焦点交给活动 iframe。窄窗切换标签后键盘只投给当前可见活动窗格。
- 阅读页入口：`reading_page.at` EPUB 工具行提供「双书对照」按钮与第二本书 ID 输入（留空自动选书库中另一本不同格式的书）。`DualStart` 经 `/api/reader/pane/open` 依次建立 `p1` 当前书、`p2` 目标书会话，把 `.surface_url` 设为 `dual-host.html?...` 并调用 `mountDualSurface`：
  - `vue`：`engine_host.ts` 在 `doc-surface` 宿主内装载同源 `<iframe data-dual-frame src=dualUrl>`；卸载/`pagehide` 时对所有 `p1_sid/p2_sid` 发送 `/api/reader/pane/close` 释放会话与租约。
  - `vm`：原生 `doc-surface` 直接装载该 URL，内部两个子 iframe 同在 WebView2 内运行；`Back` 事件亦显式关闭两个窗格会话。
- 默认独立、显式联动单轮无回声：
  - 默认 `link=false`：任一侧滚动/跳章不影响另一侧；两书进度、草稿（`fp/draft/put` 按 `draft_key` 隔离）和来源独立。
  - 用户点击「联动」开关（`setLink(true)`）开启后，**仅由当前 `activePane` 的章节变化触发一轮**向另一窗格的建议跳转（EPUB 目标按 `view.goTo(sec)` 跳至建议章序号并自行解析真实 spine；跨格式 PDF 目标映射为 `#page` 页码输入并派发真实 `change` 事件跳至对应页、由 PDF 宿主页自行校验渲染页（均设置目标抑制窗））。联动通过 `applyingLink` 重入锁 + 目标窗格 `suppressUntil` 抑制窗口（2s，即 `2000ms`）+ 仅活动窗格发起三重约束保证不回声：`linkRounds` 在一轮跳章后保持 1，不因目标窗格位置回报而二次反向联动。关闭联动后移动不再触发跳转。
- 窄屏与手动恢复：
  - 宽度 `<720px` 时 `body[data-narrow="1"]`，隐藏分隔条，只显示当前 `activePane` 一侧（未关闭前提下），另一本通过顶部两书标签切换显示。
  - 窗格头部 `×` 关闭按钮调用 `closePane(id)`：向服务器 `/api/reader/pane/close` 关闭该会话、子 iframe 置 `about:blank` 并切换活动侧到剩余窗格；两侧均关闭时提示回书架重开。
  - 子表面位置缺失、会话失效（`disposed`）或 PDF 显示 `#problem` 时，父页显示 `[id=locateBar]`「位置未找到，可手动定位章节」与章节/页输入；点击「手动定位」（`#locateGo`）调用 `manualLocate(n)`：先校验输入为正整数且在目标范围内（PDF 不超过 `#page.max`、EPUB 不超过 `book.sections.length`，无效立即判 `ok:false`），随后对 PDF 在 `#page` 输入框写入目标页并派发真实 `change` 事件（PDF 宿主页监听 `change` 调 `show`）、对 EPUB 调用 `view.goTo(ch-1)`，再以短轮询确认子表面真实位置到达目标（PDF 核对 `body.dataset.page`、EPUB 核对当前章节索引）**后才隐藏定位条**并写 `window.__dual.state.lastManual = {pane, kind, requested, ok:true, ts}`；越界或超时（1.8s）保持定位条可见并显示「定位失败…」且写 `ok:false`（不盲信旧偏移、不假报成功）。

## 3. 有效阅读时长统计（`reading_stats.at`）

- 仅保存时长统计，不含正文、阅读进度或笔记内容。文件 `<data>/reading-stats.json`：`{version:1, days:[{date, ms, books:[{book_id, ms}]}], sessions:[{session_id, last_seq, last_mono, last_mod, last_day, active, book_id}]}`，毫秒整数持久化。文件缺失按空统计返回；损坏、超大（>4 MiB）、日期/毫秒非法或版本非 1 返回 `{ok:false, error:"stats_corrupt"}`（原文件保留不覆盖）。
- 事件接口 `POST /api/reader/stats/event` `{session_id, event_seq, kind, book_id, day, mod_ms, mono_ms}`：
  - `kind ∈ {active, tick, pause, idle, hidden, stop}`；`day` 为本地日期 `YYYY-MM-DD`；`mod_ms ∈ [0, 86400000)` 为当日墙上毫秒；`mono_ms ≥ 0` 为单调毫秒。`session_id` 1..64 位字母数字/短横线，`book_id` ≤64 字符，`event_seq ≥ 1`。
  - **去重**：`(session_id, event_seq)` 中 `event_seq <= last_seq` 直接返回 `{ok:true, duplicate:true, added_ms:0}`，不修改状态或文件。
  - **单调与墙上取小、单次上限**：仅当该会话之前处于 `active` 且本次事件推进时结算间隔：`mono_delta = mono_ms - last_mono`（`<0` 报 `non_monotonic_clock` 且零写入），`wall_elapsed` 同日取 `mod_ms - last_mod`、跨日取 `(86400000 - last_mod) + mod_ms`，有效增量 `eff = min(mono_delta, wall_elapsed, 30000)`。非活动状态下的首次事件只建立基线（`added_ms=0`），不计入此前隐藏/空闲/后台时间。
  - **跨午夜切分**：跨日事件将 `eff` 拆为午夜前 `min(eff, 86400000 - last_mod)` 计入旧日期旧会话书，剩余计入新日期；合并引文/时长均不重复计算。
  - **全局单活动会话不变量**：任何时刻 `sessions` 中 `active:true` 的记录至多 1 条（`active_sessions` ≤1）；新会话激活时其余会话 `active` 全部清 `false`，因此隐藏窗格/后台窗格的时间绝不被后续 tick 补记。
  - 结算即更新 `days` 的日期总毫秒与按 `book_id` 分书毫秒；随后更新该会话游标与活动标志。
- 查询 `GET /api/reader/stats/query?book_id=`：`book_id` 空串返回全部，非空只统计该书；返回 `{ok, total_ms, total_seconds(ms/1000), active_sessions, days:[{date, ms, seconds, books:[{book_id, ms, seconds}]}]}`。无记录日不出现在 `days` 列表中；UI 在过滤无结果或总列表为空时明确展示「暂无有效阅读时长（空日 0 秒）」与 `0 秒`。
- 清除 `POST /api/reader/stats/clear` `{scope: "all"|"book", book_id, confirm}`：
  - `confirm != true` 返回 `{ok:false, error:"confirm_required"}` 零改动；`scope` 非法返回 `bad_scope`。
  - `scope="all"` 将统计文件重置为空文档（保留 `version:1`）；`scope="book"` 只移除该书在 `days[].books` 的条目并重算日期总毫秒（全为 0 的日期项移除），其他书统计不动。
  - **绝不触碰** `library.json`、`library-catalog.json`、受管原件、`pdf-page-*` 进度 sidecar、ReadingState 进度文件、`annotations` 文件或 Notes 服务任何数据（V-06b 以清除前后 SHA-256 与 API 读回逐字一致验证）。
- UI 面板：`bookshelf.at` 顶栏「阅读统计」按钮打开统计面板：显示累计秒数与活动会话数、按日期时长列表、按书明细（`book_id` + 秒数）、按 `book_id` 过滤查询与刷新；「清除统计记录」打开二次确认框（明示只删时长不影响书/进度/笔记），提供「取消清除」（关闭确认框、数据不变）与「确认清除」（`confirm:true` 提交后刷新显示 `累计 0 秒`）。日历/多设备同步不在本版范围（跨设备归 020）。
- 生产心跳与测试时钟：
  - 正常路径不读测试专用环境变量。EPUB 适配器与 PDF 宿主页各维护本地单调 `performance.now()` 与本地墙上 `Date` 拆出的 `day/mod_ms`，每 1 秒向 `/api/reader/stats/event` 发 `tick`（可见且活动窗格）或 `hidden`（不可见/非活动窗格）；首次装载发送 `active` 建立基线，`pagehide`、卸载或收到会话撤销 `active:false` 时发送 `stop` 结算并停止计时器。时间间隔计算同时受 `mono` 与服务端 `min(...,30000)` 约束。
  - 确定性逐事件对拍由调用方显式传入受控 `(day, mod_ms, mono_ms)` 完成（V-06a 直接驱动同一公开事件接口），无需在服务内开隐藏测试分支。
