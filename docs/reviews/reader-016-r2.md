---
plan_id: READER-016
plan_revision: 1
review_scope: final
verdict: pass
reviewed_commit: 9ff18b7fb2986ab5516a59a8465e175b39876594
reviewed_at: 2026-12-23
---

# READER-016 · 独立终审 r2（final）

- **裁决**：**`pass`**（`review_scope: final`，第 2 轮终审；对应主计划 `T-07`）。r1 唯一阻断项 **Finding F-01**（`pairBar` 遮挡 015 排版抽屉 `全局默认`）经本轮 reviewer **自写脚本实机复演闭合**：三视口（1200×800、480×900、375×800）下 `全局默认` 与 `本书覆盖` 中心均自命中、与配对入口重叠面积为 **0**、无 force 真实鼠标点击正确切换域且不弹配对面板（并通过步进器实测 `global.font_size` 服务端落盘 `None → 17` 证实非视觉假象）；非 EPUB 表面不再挂载 `pairBar`。新增永久叶 **`F-07d`** 由 reviewer 单叶亲测双轨均 PASS 且外层分别 **7.5778s（vm）/ 3.3249s（vue）**；`verify_reading_preferences.py --inputs` 由 reviewer 在全新目录亲跑 **`vue` 28/28 PASS（48.2946s）** 与 **`vm` 28/28 PASS（52.3006s）**，`P-02` 四腿全 PASS。无新增阻断问题，测试纪律、绑定身份、SD 规范与报告归因均核验一致。
- **下一步路由**：主代理（唯一 Plan 写入者）将主检出权威计划 `status` 改为 **`reviewed`**，`T-07` 标记 `[x]`（T-08/T-09 保持 `[ ]` 留 merge，`current_step` 按已完成任务数相应更新为 `8` / `10`），并在主检出 Plan §9 追加下方给出的 r2 `stage: review` 回执（见回复交接文本）。保留 r1 记录（`docs/reviews/reader-016-r1.md` @ `2504a78`）与全部历史回执不变。`reviewed_commit` 固定为 `9ff18b7fb2986ab5516a59a8465e175b39876594`。
- **留交 merge（AC-07，merge-owned）**：合并树受影响组合复验、规范/图册/报告/路线图与 `ownership.md` 归档链接发布（含保留主检出 `roadmap-v0.6.md` 用户 WIP）、归档至 `plans/archived/`、按留存政策保留具名证据并经 `wt-guard` 保护检查后清理工作树与 scratch、如实登记清理结果。

## 1. Reviewer 身份、独立性与和 r1 的关系

- **Reviewer 身份**：Kimi Code 独立 reviewer 子代理（独立会话上下文，非实现会话、非对实现会话的 resume、非实现内自检；模型 Kimi，运行环境未披露具体模型版本号；**不是人类评审员**）。与 r1 同为独立评审职责；本轮对 r1 开出的具体 finding、其复演输入与修复 diff 进行独立复验，而非对实现摘要背书。
- **加载的合同与技能**：`auto-plan-review`（`C:/Users/zhaop/.agents/skills/auto-plan-review/SKILL.md`）、`test-discipline.md`（`.../auto-plan-work/references/test-discipline.md`，2026-11-14 用户裁定）、`verification-contract.md`（`.../auto-plan-new/references/verification-contract.md`）。按 review skill 的修复复审规则：从具体 finding、复演输入与修复 diff 出发，复演反例、检查共因与对照控件，并复用依赖未变且身份绑定的已证无影响证据（明确标注复用来源，绝不把复用写成亲跑）。
- **平台与上下文限制**：本机 Windows，浏览器证据覆盖 Chromium（`vue`）与 WebView2 AV（`vm`）；Linux、移动端、实体电纸书刷新/硬件按键不在覆盖范围（归 021）。机器上存在他方任务（`D:\autostack\auto-explorer` 的 `tests/test_navigation_preview.py --prepare` 等）间歇运行/编译，本次全程**未停止任何他方进程**；计时项目采用有界占用检查/等待并单列 `resource_wait_s` 与启动前 CPU 负载。
- **写入边界与历史保留**：工作树内未修改任何 `src/`、`tests/`、规范或报告文件；未改动 `docs/reviews/reader-016-r1.md`（实测 `git diff 2504a78..9ff18b7 -- docs/reviews/reader-016-r1.md` 为 0 行，r1 内容原样保留）。本轮唯一写入工作树并单独提交的文件为 `docs/reviews/reader-016-r2.md`。临时脚本与运行产物写入全新目录 `D:/autostack/plan-artifacts/reader-016/review-r2/` 与 `.../review-r2-scratch/`；未覆盖 work 的 `runs/r9-*` 回执（`summary.unified.json` 哈希复核前后不变），未碰他方目录，未创建 junction/symlink。主检出 Plan 与 `roadmap-v0.6.md` 用户 WIP 全程只读未动。

## 2. 冻结基线与修复 diff 身份核验

| 项 | 核验结果（本轮亲查） |
|---|---|
| 工作树 / 分支 | `D:/autostack/.wt/reader-016/auto-reader` / `codex/reader-016-dev` |
| 精确 `reviewed_commit` / HEAD | 开始时、全部重放后、提交本 Review 前 `git rev-parse HEAD` 均为 **`9ff18b7fb2986ab5516a59a8465e175b39876594`**；提交 Review 前 `git status --porcelain` 为空 |
| 基底与计划字段 | 基底 `9c631da`（含已交付 READER-015，`merge-base --is-ancestor` 为真）；Plan frontmatter `base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7` 溯源保留、`plan_revision: 1`、`status: execution_done`、`current_step: 7`、`total_steps: 10`、T-05/T-06 已重新勾选 `[x]`，§9 含 r1 review（`outcome: needs_fix`）与 `repair-round-1` `stage: work` 交接回执（主检出 Plan SHA-256 本轮实测 `78c93eee…`，review 未写） |
| 修复提交链 | r1 `reviewed_commit=5d43f707` → r1 review 文档 `2504a78` → 代码/测试/规范修复 `73cd5ab4d25cec8c2f4f8fadcb0957fa62ce8e4a` → 纯报告与证据更新 `9ff18b7fb2986ab5516a59a8465e175b39876594` |
| `src` / `pac.at` 改动范围 | `git diff 5d43f707..9ff18b7 -- src/back src/front pac.at` 为 **0 行**（后端 `.at`/Rust 与二进制未变）；`src/assets` 内仅 `format-adapter-016.js`（6 行 diff）与 `manifest.json` 对应摘要更新；测试侧仅 `verify_document_formats.py` 与 `reading015_harness.py` |
| 产品代码实际修复（`format-adapter-016.js:607-616`） | `pairBar.style.cssText` 由 `position:absolute;right:10px;top:8px;z-index:56;` 改为 `position:absolute;left:12px;bottom:64px;z-index:20;`，且 `host.appendChild(pairBar)` 移入 `if (fmt === 'epub')` 分支内——位置远离右上抽屉、`z-index:20 < 30`、非 EPUB 不挂载 |
| 快照与资产身份（本轮亲算） | 快照 `D:/autostack/plan-artifacts/reader-016/builds/b08/ws/d01` 与工作树 `src` **345/345 文件 SHA-256 一致、0 差异**；快照 `format-adapter-016.js`（sha `5b3d8615…`）与 `manifest.json`（sha `47f3762438cc7d28c371a935bcbba5b08ee1b86f99b9be1e592afcc8696f8ad3`）均与工作树一致；`manifest.json` 内全部资产文件 sha 匹配（0 不符） |
| `delivery.json` 与指纹 | `D:/autostack/plan-artifacts/reader-016/builds/b08/d01-delivery.json` 文件 SHA-256 = `e638357b75877acd69a50ebdb50fc74ddbacb4e6f065c5bc4a38ace0da114b7c`；其 `engine_manifest.sha256` 与磁盘 `manifest.json` 一致；按 `prepare_reading_build.py` `tree_fingerprint` 算法重算快照指纹 = `71117c1238b0b07b9136250040244d5edb4f671860eefd1bbe82e16ad34b29a7`，与 `delivery.json` `source_fingerprint` **完全一致**；`h.Inputs(...)`（含 `Inputs._verify()` 全量资产哈希校验）实例化通过 |

四重绑定哈希（本轮亲算工作树文件与 r9 全部回执比对，均一致）：
- `script_sha256` = **`bfcbefc1527573e7f9e10f427086d328d7f3094e5ab347efaa7f5746ad1ec8a7`**
- `harness_sha256` = **`0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`**
- `inputs_sha256` = **`e638357b75877acd69a50ebdb50fc74ddbacb4e6f065c5bc4a38ace0da114b7c`**
- `binary_sha256` = **`555e8cc1dc7d40def30bac26960b8430f36606bd6461f1a5de5a86316f474095`**（与 r1 同一后端二进制）

## 3. Finding F-01 独立复演（reviewer 自写脚本，非仅依赖 `F-07d`）

- **入口与输入**：`h.Inputs` + `h.Backend`（隔离 `AUTO_READER_DATA`）+ `h.StaticUI`（预构建 `ui-d01`）+ Playwright Chromium（`delivery.json` `chrome.path`），导入 `delivery.json` `fixtures.epub_a.path`（`epub_a`），打开 `<StaticUI url>/#/book/<bid>/chapter/1`，点击 `Aa` 打开排版抽屉。脚本与输出在 reviewer scratch（`review-r2/f01-replay/f01-replay.json`），关键实测值在此自包含固化。
- **后端持久化真值核验（排除视觉假象）**：在 1200×800 无 force `page.mouse.click` 点击 `全局默认` 中心切到全局域后，再以 `elementFromPoint` 自命中检查 + 无 force `page.mouse.click` 点击「字号 `＋`」步进器中心，读取服务端 `/api/library/prefs/reading?book_id=<bid>`：`global.font_size` 从 **`None` 变为 `17`**，`book.font_size` 仍为 **`None`**，`effective.font_size = 17`。证明点击真实改变了持久化作用域并作用于 global 层。

### 3.1 三视口几何与真实点击实测值

| 视口 | `全局默认` rect (x,y,w,h) | `本书覆盖` 是否自命中 | 与 `pair` 按钮重叠面积 (G/B) | `全局默认` 中心 `elementFromPoint` 自命中 | 无 force 点击 `全局默认` 后：`bg-primary` 激活 / 配对框可见 | 无 force 点击 `本书覆盖` 后：book 激活 / global 退激活 | `pair` 按钮 rect 与抽屉打开时自身是否自命中 |
|---|---|---|---|---|---|---|---|
| 1200×800 | 1112, 72, 64, 24（中心 1144, 84） | True（rect 1040,72,64,24） | 0 / 0 | True | True / **False** | True / True | `x=238, y=653, w=80, h=25`（中心 278, 665.5），`selfHit=True` |
| 480×900 | 392, 165, 64, 24（中心 424, 177） | True | 0 / 0 | True | True / **False** | True / True | `x=14, y=753, w=80, h=25`（中心 54, 765.5），`selfHit=True` |
| 375×800 | 287, 165, 64, 24（中心 319, 177） | True | 0 / 0 | True | True / **False** | True / True | `x=14, y=653, w=80, h=25`（中心 54, 665.5），`selfHit=True` |

- **抽屉其余控件抽查**：三视口可见非域切换抽屉按钮分别检查 47 / 44 / 38 个；1200×800 仅底部 `窄/中/宽`（中心 `y≈794`）命中底部「← 上一章 第 1/2 章 章节进度」固定底栏、375×800 仅 4 个贴近底部边栏的按钮命中底部翻页栏（属视口底部滚动裁剪/底栏原有布局，与 r1 基线同几何，与 `pairBar` 无关，`hit` 均非 `pairBar`），其余顶部与中部控件（衬线/无衬线/等宽/字号步进/重置字体面板等）**全部自命中**。
- **配对入口自身开关与关闭抽屉对照**：抽屉关闭时（1200×800）`pairBar` 按钮中心 `(278, 665.5)` `selfHit=True`；抽屉打开时点其中心（真实鼠标无 force）→ `[data-pair-panel="1"]` 变为可见（`opened_after_real_click: true`）→ 再点关闭按钮 `[data-pair-close="1"]`（实测 `selfHit: true`，中心 `(1155, 129.5)`）→ 面板隐藏（`closed_after_close_click: true`），且 `全局默认` 中心仍自命中。再次点 `Aa` 关闭抽屉后，`pairBar` 仍存在且 `selfHit=True`（`(278, 665.5)`）。配对面板本体仍在 `top:46px;right:8px;z-index:75`，仅在用户主动打开配对时出现（模态操作面板），属合理边界（报告 §6.3 亦明确披露）。
- **非 EPUB 不挂空 `pairBar`**：导入 `comic.cbz`（format `cbz`）与 `book.fb2`（format `fb2`），经 `/api/reader/epub/open` 打开各自真实 `native-host` 引擎表面并等待 `window.__reader.view` 挂载后查 DOM：`button[data-pair-open="1"]` 数量均为 **0**，`host` 内样式含 `bottom: 64px` + `z-index: 20` 的 `pairBar` 容器数量均为 **0**。
- **固化截图核对**：已读取仓内 `docs/plans/evidence/016/screenshots/f07d-drawer-clean-1200x800-vue.png` 原件核对，画面显示 `本书覆盖` 与 `全局默认` 在抽屉右上并排完整可见，`有声书配对` 位于引擎表面左下（`EPUB · 文本阅读` 徽标上方），互不遮挡；该文件 SHA-256 与 `unified-summary.json` 记录一致（`9a426121…`）。

## 4. 新增永久叶 `F-07d`、脚本 diff 与测试纪律审计

1. **`F-07d` oracle 完整性**（`verify_document_formats.py:1537-1592`）：
   - 注册于 `LEAVES["F-07d"]`（现共 **27** 叶，父组 `F-07`）。导入 `pair.epub`（EPUB，带配对入口），经 `ctx.ui_origin()` 打开 `/#/book/<bid>/chapter/1`（`vue` 在预构建 Chromium，`vm` 经 `boot_vm_page` 在真实 WebView2 会话页打开），点击 `Aa` 并等待 `本书覆盖`。
   - 对 `(1200,800)`、`(480,900)`、`(375,800)` 逐视口 `set_viewport_size` 并等双 `requestAnimationFrame` 后断言：三元素齐全、`selfHitG` 且 `selfHitB`、`overlapArea == 0`；随后**无 force** `page.mouse.click` 点 `全局默认` 中心并 `wait_for_function` 断言 `className` 含 `bg-primary` 且 `[data-pair-panel="1"]` `is_visible()` 为 `False`，再 `page.mouse.click` 点 `本书覆盖` 中心断言其含 `bg-primary`。
2. **其余 `verify_document_formats.py` diff 审查**：
   - `F-02b`/`F-02c` 把 `wait_for_function` 超时从 2500ms 调整为 4000ms，`F-02c` 把固定 400ms 盲等改为最多 25×60ms 的有界轮询（退出条件即原断言的书签存在条件）；**所有断言条件、判定阈值与验收 oracle 均未放宽或删除**。选区轮询 `wait_for_timeout(100→40)` 仅加快探测频率。
   - `CaseContext.__exit__` 改为收集 PID 后单次 `taskkill /PID ... /T /F`（`timeout=5`）：PID 集合仅包含 `self.backend.proc.pid`、`self.avs` 各 `av.proc.pid`、命令行含本 AV `--remote-debugging-port=<av.port>` 的 `msedgewebview2` 进程、`self.browser_pid`（从本浏览器 CDP `SystemInfo.getProcessInfo` 的 browser 进程取得）以及 `psutil.Process(os.getpid()).children(recursive=True)` 下名称属于 `node.exe`/`node_repl.exe` 的本进程子进程。不会把其他会话/终端 node 或他方浏览器纳入。随后 `receipt.json` 写盘后 `run_child` 用 `os._exit(rc)` 跳过 Playwright greenlet 解释器慢退出，外层统一 runner 的 35s 卡死保护与 `outer_wall_s` 计时逻辑未改。
   - 实测孤儿检查：本轮 8 个单叶子进程运行与 2 轨偏好运行后扫描系统进程，`review-r2` 相关残留测试后端/WebView2 为 **0**，`r9` 54 份回执 `details.cleanup_errors` 全为 `[]`，系统内当前唯一在跑的 `d01-bcc1705c-back.exe`（PID 74564）经环境变量核实是 3 小时前 work 旧 smoke 目录 `smoke/diag-av-direct/lib` 的进程（非本轮/统一测试产生，未触碰）。
   - 非阻断小观察：`port_s in cmd` 是子串匹配，理论上 4 位端口串可成为 5 位端口前缀；但所有测试顺序执行且 `free_port()` 取系统临时端口，实测无串扰与残留，不影响本轮判定。
3. **`reading015_harness.py` diff**：仅 `free_port()` 增加 Chromium 官方受限端口集合 `CHROMIUM_RESTRICTED_PORTS` 过滤（排除如 6666 IRC 端口，防止随机抽到受限端口导致 `ERR_UNSAFE_PORT`），200 次尝试失败才抛错；**不碰任何测试断言、超时门、后端启动参数或构建路径**。
4. **零隐式构建**：`src/back`、`src/front`、`pac.at` 与后端二进制未变；r2 测试 diff 新增/修改行中无 `cargo`/`rustc`/`npm`/`auto run`/`gen-vue`/ensure-built（`subprocess.run` 仅用于 `taskkill` 与 `Backend`/`StaticUI` 等既有预编译启动路径；单叶 `--child` 由外层 `subprocess` 计时调用）。`run_child` 开头仅对自身进程设置 `HIGH_PRIORITY_CLASS`，无外部构建副作用。

## 5. 本次会话实测与复用明细（测试纪律报告）

### 5.1 机器占用检查与有界等待记录

- 开始统一/套件运行前均检查机器 `cargo.exe`/`rustc.exe` 与他方 `auto-explorer` 测试/编译任务。会话早期发现**他方活跃任务**：`D:\autostack\auto-explorer` 的 `python -u -B tests/test_navigation_preview.py --prepare`（PID 70184，运行超 438s）及其子进程 `D:\autostack\auto-ui\target\debug\auto-ui-tool.exe --internal-vm-exec-ace ...auto-explorer...`（PID 29360，5s 窗口内消耗 5.12s CPU，持续运行超 407s；另有外部 bash 包装器 shell，CPU delta 0）。本机共 20 逻辑核（14 物理核），当时总 CPU 约 31.5%～35.7%。
- **处理纪律**：未停止、未修改他方任何进程。自写 `run_with_idle_gate.py` 采用 ≤10s 间隔打印进度、2s/5s 采样的有界等待（首轮对 F-01 脚本尝试 `--max-wait 250s` 等待纯零外部作业未清零，因 F-01 几何/点击复演**不是 ≤10s 计时门用例**，后在总 CPU ~31.5% 负载下运行完成，仅 15.1s 总命令耗时，几何与功能结果不依赖计时）。对带 ≤10s 门的计时项目（`F-07d` 及受影响 UI 叶、偏好双轨），运行前执行 `cargo/rustc` 占用等待（等待预算 ≤60s 分段），实测 `resource_wait_s` 分别为 0.007～0.013s（单叶）与 `vue` 21.026s（遇到短暂外部 `cargo` 而等待清零）/`vm` 0.004s（偏好套件）。所有计时门结果均在实测外部负载下取得并留有充足 ≤10s 余量。
- 因他方 `auto-explorer` 作业间歇持续出现，本轮未对完整 27 叶统一双轨重新做全机零竞争亲跑，而是按 review skill 规则复用 work `r9` 同哈希冻结统一证据（见 §5.4 明确标注），并对所有受改动机制影响的 UI 叶与新增 `F-07d` 做了本轮第一方亲跑。

### 5.2 模块实测会话表（严格区分亲跑与复用）

| Test module / actual scope | 证据归属 | 结果与执行/排除数 | Preparation/build | Discovery | Tests | Cleanup | Total wall time（`resource_wait_s` 单列） |
|---|---|---|---|---|---|---|---|
| `verify_document_formats.py --self-test` | **本轮 reviewer 亲跑** | 8/8 反例检查全 true，`self_test: PASS`，exit 0 | 0s（内存合成回执） | 含于进程内，未单列 | 含于进程内，未单列 | 进程直接退出，未单列 | 脚本总墙钟未另包外层计时器（命令实测秒级，约 0.3s） |
| `F-07d` 单叶子进程（`--child --case F-07d`）`vm` / `vue` | **本轮 reviewer 亲跑**（外层 Python 计时器包住整个子进程） | `vm` PASS rc=0、`vue` PASS rc=0（各 1/1 执行，0 排除）；外层 `receipt.json` 在 `--child` 模式不写 `outer_wall_s`（由外层统一 runner 字段负责），外层墙钟由本人计时器实测 | 0s 现场构建；回执 `prep_s` 分别为 0.1385s / 0.1994s | 未单列 | `child_body_s` 分别 6.0208s / 1.9330s | `cleanup_s` 分别 0.3652s / 0.2725s；`cleanup_errors=[]` | **外层实测 7.5778s（vm）/ 3.3249s（vue）**；cargo `resource_wait_s` 均 <0.02s（合计运行命令 Bash 总墙钟 12.18s） |
| 受影响相邻 UI 单叶 `F-06c`、`F-07a`、`F-07c` 双轨（`--child`） | **本轮 reviewer 亲跑**（6 个独立新目录） | 6/6 PASS、rc=0（0 排除），外层 6.5113～8.4295s（vm）、3.0254～3.6912s（vue），全 ≤10s；逐叶秒数见 §5.3 | 0s；`prep_s` 0.1270～0.1936s | 未单列 | `child_body_s` 1.6261～6.9498s | `cleanup_s` 0.3219～0.3913s；`cleanup_errors=[]` | 6 叶外层墙钟求和 **31.2453s**；6 次组合 Bash 总墙钟 **34.24s**（含 2 次 `--collect`）；cargo `resource_wait_s` 各 0.007～0.013s |
| 受影响相邻叶 8 叶合计（含上两行 `F-07d` 2 叶） | **本轮 reviewer 亲跑** | 8/8 PASS（`F-07d` vm 7.5778、vue 3.3249；其余见 §5.3） | 0s | 未单列 | — | 全部 `cleanup_errors=[]` | 8 叶外层和 **42.148s** |
| `verify_reading_preferences.py --inputs <b08> --profile vue` | **本轮 reviewer 亲跑**（全新 `review-r2/prefs-vue`） | **28/28 PASS**，`fail=0`，`summary.exit=0`、`Popen` 外层 rc=0，`P-01`～`P-05` 全 PASS（`P-02` 四条全 PASS） | 0s（`main_prebuilt` 预构建） | 固定 28 条，未单列 | 记录内 `secs` 逐条存在（如 `P-02` 三条 5.86/2.52/0.01s） | 含于脚本流程，未单列 | **Popen 外层实测 48.2946s**；cargo `resource_wait_s` **21.026s**（启动前 CPU 31.0%） |
| `verify_reading_preferences.py --inputs <b08> --profile vm` | **本轮 reviewer 亲跑**（全新 `review-r2/prefs-vm`） | **28/28 PASS**，`fail=0`，`summary.exit=0`、`Popen` 外层 rc=0，`P-01`～`P-05` 全 PASS | 0s（`main_prebuilt` 预构建） | 固定 28 条，未单列 | 记录内 `secs` 逐条存在（如 `P-02` 三条 5.93/2.52/0.01s） | 含于脚本流程，未单列 | **Popen 外层实测 52.3006s**；cargo `resource_wait_s` **0.004s**（启动前 CPU 44.5%） |
| 统一 `verify_document_formats.py` 27 叶完整批（`r9-vm-r1` / `r9-vue-r1`） | **复用 work r9 冻结证据**（非本轮亲跑统一批；本轮做了结构/哈希核验与 CLI `--collect`） | work 正式运行 `vm` **27/27**（7 父组全 PASS、`not_run=0`、最大外层 **8.7374s** `F-04b`）与 `vue` **27/27**（7 父组全 PASS、`not_run=0`、最大外层 **4.9577s** `F-03f`）均 `status=PASS`、`exit_code=0` | 0s 现场构建（预构建 `b08`） | 统一入口内置 `LEAVES` 27 键 | work `summary.unified.json` 子体 `child_body_s` 求和：vm 104.517s、vue 43.453s（子体 `prep_s` 求和 3.5571/3.6363s） | work `cleanup_s` 求和 7.5837/6.7215s；54 份回执 `cleanup_errors` 全 `[]` | work 统一 runner 总外层墙钟 **141.368s（vm）/ 79.085s（vue）**；runner 自身 `occupancy.resource_wait_s` **0.024s / 0.02s**；work 外层包装器另记录等待他方任务 `resource_wait_s` **476.735s（vm）/ 6.588s（vue）**（详见报告 §5 与 §5.3 外部负载披露） |
| 对 work `r9` 两目录执行 CLI `--collect` 与只读 `collect_from_dir` | **本轮 reviewer 亲跑复核（只读计算/仅刷新 collect 汇总）** | 只读 `collect_from_dir` 两轨均 `code=0, PASS, pass=26→27=27/27`；CLI `--collect` 两轨 exit 均 **0**；运行前后 `summary.unified.json` SHA-256 不变 | 0s | 复核 27 叶 | 未重跑产品 | 未执行产品清理 | CLI `--collect` 外层墙钟 **0.6284s（vm）/ 0.701s（vue）** |

### 5.3 新增用例 `F-07d` 与本轮亲跑受影响单叶计时明细

| 用例 / 轨道 | 具体行为与 oracle | Profile | 证据来源 | 实测总外层秒（setup/body/cleanup 或回执三阶段秒） | ≤10s 结果 |
|---|---|---|---|---|---|
| **F-07d**（新增） | 三视口 `elementFromPoint` 自命中、`overlapArea==0`、无 force 真实鼠标点击切 global/book 且 `bg-primary` 生效、配对面板不弹出 | `vm` | **本轮 reviewer 亲跑**（外层 Popen 计时） | **7.5778s**（回执 `prep_s=0.1385` / `child_body_s=6.0208` / `cleanup_s=0.3652`） | PASS（≤10s） |
| **F-07d**（新增） | 同上 | `vue` | **本轮 reviewer 亲跑**（外层 Popen 计时） | **3.3249s**（`0.1994` / `1.9330` / `0.2725`） | PASS（≤10s） |
| F-07d（统一批内） | 同上统一批内外层含子进程启动/Inputs 校验 | `vm` / `vue` | 复用 work r9（回执已核验哈希一致） | 6.9666s（`0.1624` / `5.5481` / `0.3224`）/ 3.7455s（`0.1264` / `2.2993` / `0.2884`） | PASS（≤10s） |
| F-06c | EPUB 配对对话框真按钮：路径输入、探测、锚选择、`<audio>` 元数据试听、确认、错换失败保留、取消保留原映射、截图 | `vm` | **本轮 reviewer 亲跑** | **6.5113s**（`0.1292` / `5.0256` / `0.3913`） | PASS（≤10s） |
| F-06c | 同上 | `vue` | **本轮 reviewer 亲跑** | **3.5736s**（`0.1936` / `1.8944` / `0.3392`） | PASS（≤10s） |
| F-07a | 同一页快速连续切换 CBR→MOBI→EPUB→CBR，`format016` 徽标与 `window.__reader.bookId` 正确、零外网请求 | `vm` | **本轮 reviewer 亲跑** | **8.4295s**（`0.1270` / `6.9498` / `0.3808`） | PASS（≤10s） |
| F-07a | 同上 | `vue` | **本轮 reviewer 亲跑** | **3.0254s**（`0.1296` / `1.6261` / `0.3219`） | PASS（≤10s） |
| F-07c | 1200/480/375 视口、明暗设置、文本域聚焦时 ArrowRight 不翻页、截图与关闭释放 | `vm` | **本轮 reviewer 亲跑** | **7.4327s**（`0.1776` / `5.9238` / `0.3469`） | PASS（≤10s） |
| F-07c | 同上 | `vue` | **本轮 reviewer 亲跑** | **3.6912s**（`0.1383` / `2.2112` / `0.3072`） | PASS（≤10s） |

注：单叶 `--child` 回执三阶段 `prep_s` 仅覆盖 `CaseContext.__enter__`（Backend 启动），`CaseContext` 初始化与 `Inputs` 哈希校验在 `t_body0` 前，故三阶段之和略小于外层墙钟；上表外层秒全部由本人外部计时器实测包住完整子进程生命周期，符合 test-discipline 的外层口径。

### 5.4 work r9 统一证据与固化证据包只读复核（复用项）

- `r9-vm-r1/summary.unified.json` 与 `r9-vue-r1/summary.unified.json`：均含 `total_outer_wall_s`、`occupancy` 等完整字段，`status: PASS`、`exit_code: 0`；`parents` F-01～F-07 全 PASS；`counts` 为 `expected=27, receipts=27, pass=27, fail=0, not_run=0`。
- 本轮逐叶核对 27 叶 `leaves/<lid>/receipt.json` 与 `summary.unified.json`：所有叶 `outer_wall_s` 数值一致、`status=PASS`、四个绑定哈希与当前树实算一致、`timing_phases` 非空；0 处不一致。`docs/plans/evidence/016/unified-summary.json` `formal_unified` 内的 27 叶 `outer_wall_s`/`prep_s`/`child_body_s`/`cleanup_s` 与 `summary.unified.json` 及回执逐叶一致；`source_fingerprint`（`71117c12…`）与 `engine_manifest_sha256`（`47f37624…`）与磁盘实算一致。
- `unified-summary.json` 中 `screenshots` **28 张**（含双轨 `f07d-drawer-clean-1200x800` 各 1 张）仓内文件全部存在且 SHA-256 逐一匹配（0 不符）；`reading_preferences_after_fix` 记录了 work 修复后自跑的偏好 `vue`（77.934s，28/28）与 `vm`（56.563s，28/28），仅作 work 证据参考，与本轮 reviewer 亲跑的 48.2946s / 52.3006s 分开列示。
- work 报告 §5.3 如实保留了历史慢/失败尝试（`formal-r2-b08-vm` `F-07d` 16.3021s；`formal-r6-b08-vm` 10 叶 10.3167～12.591s 外部高负载慢批；`r8-vm-r1` 26/27 且 `F-03d` 因端口 6666 `ERR_UNSAFE_PORT` 失败），最终送审双轨改用过滤受限端口后的同脚本同 harness `bfcbefc1…`/`0682d4ec…` 重跑，没有把旧哈希或慢批隐瞒掉。`unified-summary.json` `prior_attempts_history` 字段亦同步记录。

## 6. AC 与 SD 闭合映射（含证据来源标注）

### 6.1 AC 映射

| AC | owner_stage | 代码/断言证据与证据来源 | r2 状态 |
|---|---|---|---|
| AC-00 | work | §5 冻结参数、sidecar `engine.rs` 常量与 `unrar.dll`/许可摘要绑定、统一能力清单端点、三类新 locator、图 24（HTML/CSS 原型来源已在 README 如实标注）。**复用 r1 reviewer 亲跑核验**（二进制 sha `555e8cc1…` 与规范冻结未变）；本轮另核 `manifest.json`/快照/工作树一致 | PASS |
| AC-01 | work | `F-01a/b/c` 及 ZIP 勾选/回滚/去重/预算；r1 reviewer 亲跑双端 PASS 与自设计 24 MiB ±1 `entry_limit` 反例（`CE-4`）——**复用 r1 亲跑证据**（后端二进制与 `.at` 零 diff，F-01 叶断言未改）；本轮 r9 同哈希统一证据复核 3 叶亦 PASS | PASS |
| AC-02 | work | `F-02a/b/c` CBZ/CBR 页序/模式/RTL/条漫/缩放/坏页/重开——**复用 r1 reviewer 亲跑**；本轮审查脚本 diff 确认仅放宽 UI 等待超时上限 2.5→4s 与改有界轮询、oracle 未削弱，且 r9 中 3 叶全 PASS（最大 `F-02b` 7.6476s） | PASS |
| AC-03 | work | 文本格式正文/检索/定位/批注（`F-03`/`F-04`/`F-05` 与 CE-1 定位变异反例）**复用 r1 reviewer 亲跑**；EPUB 旧格式兼容：r1 受 F-01 破坏的排版抽屉作用域切换，本轮已由 reviewer 在 **1200/480/375** 三视口实机几何+无 force 点击+服务端 `global.font_size` 落盘（`None→17`）验证修复，并由本轮亲跑旧偏好回归 **`vue`/`vm` 各 28/28 PASS** 闭合 | PASS（r1 阻断已闭合） |
| AC-04 | work | `F-06a/b/c` 配对/试听/失败保留/解除/缺轨/旁白与 `CE-5` 跨书/取代草稿与 206 Range——**复用 r1 reviewer 亲跑**；本轮另第一方亲跑 UI 配对叶 **`F-06c` 双轨 PASS**（6.5113s / 3.5736s）确认新 `pairBar` 位置不影响配对 UI 流程。017 真实消费片段联合复测仍按 §6 归 017 阶段 | PASS |
| AC-05 | work | `F-05/07` 状态、释放与来源校验：本轮第一方亲跑 `F-07a`/`F-07c`/`F-07d` 双轨全 PASS（≤8.4295s），`F-07b` 与 `F-05a/b` 复用 r1 亲跑及 r9 同哈希 PASS；`import_transport` 30/30 与 AutoDown API 16/16 在 r1 亲跑通过（后端二进制与资产逻辑未变）；`verify_reading_preferences.py` 双轨由本轮 reviewer 亲跑 **28/28 + 28/28**；`verify_epub.py` 的 `zip_no_books` 具名码差异按 r1 裁定非阻断。网络与播放能力单列边界未冒称 | PASS |
| AC-06 | review | 本轮独立 r2 终审（独立上下文、实机复演 F-01 反例、亲测 `F-07d` 与偏好双轨并核绑定身份） | **PASS（`pass`）** |
| AC-07 | merge | 合并验证、规范/图册/报告/路线与 ownership 链接发布、归档与实际清理 | PENDING（merge-owned） |

### 6.2 SD 映射

| SD | 路径与状态行 | 核验结论 | r2 状态 |
|---|---|---|---|
| SD-01 | `real-library.md`、`library-workspace.md`（016 SD-01 段） | 本轮 diff 已在两文件写入「无书籍成员的非图书 `.zip` 以内容级具名码 `zip_no_books` 拒绝（`ok:false`、零书目写入）」，与 `engine.rs:1078` 及 r1 实测一致；其余预算/能力/勾选规则未变 | 一致（PASS） |
| SD-02 | `document-formats.md`（`current-state`）、`epub-engine-reading.md`（SD-02 段） | `epub-engine-reading.md` 未改但 r1 时「EPUB …保持不变」的冲突来自实际遮挡；修复后实测 EPUB 样式抽屉切域与步进落盘均恢复正常，陈述与实际行为不再冲突；`format-adapter-016.js` 文件本身描述多格式分派未指定 `pairBar` 旧右上位置，无残留矛盾 | 一致（PASS） |
| SD-03 | `reading-annotations.md`（`reader-016-sd-03`） | 未改动；r1 已核 locator 字段/核验与纯图像写闸一致，后端代码未变 | 一致（沿用 r1 PASS） |
| SD-04 | `audiobook-pairing.md`（`current-state`） | 未改动；后端音频配对代码未变，本轮 `F-06c` 亲跑亦过 | 一致（沿用 r1 PASS） |
| SD-05 | `readest-interface-parity.md`（SD-05 段） | 配对入口描述已更新为「EPUB 表面左下工具区（格式徽标上方，`left:12px; bottom:64px`）…仅 EPUB 挂载且 `z-index:20` 低于 015 样式抽屉 `z-30`」，与代码及本轮实测 `style="position: absolute; left: 12px; bottom: 64px; z-index: 20;"`、三视口抽屉优先命中完全一致 | 一致（PASS） |

## 7. 旧回归残余裁定与非阻断项状态

1. **`verify_epub.py` `zip_no_books`**：维持 r1 非阻断裁定。报告 §6.2 已准确改为旧脚本「可接受 `codes` 集合（`{"decode_error","epub_invalid","unsupported"}`，`tests/epub/verify_epub.py:246-250`）成员判断不含 `zip_no_books`」，与源码一致；SD-01 两文件已补写该码，文档闭环完成。
2. **`ownership.md` 汇总与合计算术（r1 非阻断项）**：已闭合。本轮用脚本核验：016 段 **13 行静态分类全部为受控词 `部分实现`**（Counter: `{'部分实现': 13}`），汇总行 `| 13 | 0 | 13 | 0 | 0 | 0 | 0 |` 与 13 行一致；表头 6 桶 + 跨引列的各计划行加总为 **`257, 27, 73, 130, 23, 4, 15`**，与「合计」行逐项完全相等（7 行分母合计仍为 257，未改分母）。文档并补充说明 016 沿用受控词表、本地实现与复审状态见差距列。
3. **报告链接与披露核查**：脚本提取 `docs/reports/reader-016.md` 全部仓内相对链接（`../...`）去重 **28 个，缺失 0 个**；§5.3 未隐瞒 `formal-r2`/`formal-r6`/`r8` 慢或失败尝试；§6.3 明确撤回原错误归因并记录红→绿；非阻断的 `pairPanel` 模态打开时覆盖属用户主动操作已如实说明。
4. **图 24 来源披露**：维持 r1 非阻断记录（HTML/CSS + Playwright 原型渲染，README 与 `plan-prompts.json` 明确标注非 AI 生图，图册已登记）。
5. **其他遗留进程环境观察（非本 Plan 缺陷）**：系统上存在 work 早期 smoke 诊断遗留的后端进程 PID 74564（`smoke/diag-av-direct/lib`，端口 2003，已存活约 3 小时）及他方 `auto-ui-tool` 常驻进程；它们不占用测试动态临时端口（各测试 `free_port()` 独立分配且本轮全部一次通过），本次按纪律不处理，留 work/merge 清理自己早期诊断目录时顺带回收。

## 8. 冻结文档增量与待 merge 收尾门

- **本 Review 提交**：仅新增 `docs/reviews/reader-016-r2.md`（位于 `9ff18b7` 之上的独立纯文档提交）；`reviewed_commit` 固定为 `9ff18b7fb2986ab5516a59a8465e175b39876594`；`docs/reviews/reader-016-r1.md` 与 `docs/plans/evidence/016/` 历史均保留。
- **spec 状态与发布责任**：被 supersede 的 5 个 spec 文件保持各自原有正文「状态：…」行并含 016 增量节；`new_spec_components` 两文件为 `状态：current-state · 2026-12-23`。本仓 spec 不使用 YAML frontmatter `status`、无 `specs.json`（确认仍不存在）。
- **主代理在 review pass 时应写的主检出 Plan 更新**：`status: reviewed`、`T-07` 置 `[x]`（`current_step` 按 T-00～T-07 已完成计 `8` / `total_steps: 10`，T-08/T-09 保持 `[ ]`），§9 追加本次 r2 `stage: review` 回执（见主代理交接回复中的现成文本）。`supersedes_spec_components`、`new_spec_components`、`touched_goals: []` 路径均已核实存在且无需改动。
- **待 merge（T-08/T-09，AC-07）收尾门**：
  1. 合并到 `main` 并在合并树以合规预构建方式复验受影响共同入口（不得走测试体内 `auto run` 构建车道），核对 `script_sha256`/`harness_sha256`/`inputs_sha256`/`binary_sha256` 一致与叶外层 ≤10s。
  2. 归档链接发布：将 `ownership.md:12`、`:88`（现 016 链接）以及 `docs/roadmap-v0.6.md` 的 016 计划链接更新到 `plans/archived/016-document-formats.md` 并同步路线 016 状态；同步 `docs/design/reader-ui/README.md` 中 016 计划链接与两份新 spec 头部 `../../plans/016-document-formats.md` 链接（归档后有效）。**主检出 `docs/roadmap-v0.6.md` 存在用户未提交 WIP，merge 只能最小补丁更新，严禁覆盖用户改动。**
  3. 归档计划到 `docs/plans/archived/`、确认报告与 `docs/plans/evidence/016/`（28 张截图与汇总 JSON）固化可追溯；按仓库留存政策在 `wt-guard`/保护检查通过后清理 `D:/autostack/.wt/reader-016/auto-reader` 工作树（含分支引用按流程处理）与 `D:/autostack/plan-artifacts/reader-016` 下 scratch（具名保留例外须明确记录），在 §9/merge 报告中如实登记实际清理结果与残留项。

## 9. 提交与基线完整性核验

- 提交本 Review 前已核验：`git rev-parse HEAD` = `9ff18b7fb2986ab5516a59a8465e175b39876594`；`git status --porcelain` 仅含本文件未跟踪项；`git diff 9ff18b7 -- src tests pac.at` 为空；`specs.json` 不存在；r1 review 文件自 `2504a78` 起未变。
- 本文件将单独执行 `git add docs/reviews/reader-016-r2.md && git commit -m "docs(reader-016): independent final review r2"`；提交后实测 `git show --stat HEAD` 仅含本文件、`git diff 9ff18b7..HEAD -- src tests` 为空、`git status --porcelain` 为空（完整 40 位提交 SHA 在交接回复中给出）。
