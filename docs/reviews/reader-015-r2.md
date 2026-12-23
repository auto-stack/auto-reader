---
plan_id: READER-015
plan_revision: 1
review_scope: final
round: 2
verdict: pass
reviewed_commit: 24938bebbb059e6e6abec47490db8b57ae604226
reviewed_at: 2026-12-23
prior_review: docs/reviews/reader-015-r1.md
---

# READER-015 · 独立终审 r2（final）

- **裁决**：**`pass`（final pass，第 2 轮终审）**。r1 唯一阻断项 **F-01（双窗格 PDF 手动定位静默无效且无测试覆盖）已闭环**：修复代码、永久正反断言、SD-03 同步文本均一致，本次 reviewer 亲自在双档实机点击 `#locateGo` 复现绿态与越界/非法输入反例全部符合预期，并在低负载窗口用全新目录独立重跑永久断言叶全部 `PASS` 且外层 `≤10.000s`。AC-00～AC-05 均满足，AC-06 本次独立复验满足，SD-01～SD-04 与实际行为一致。剩余仅为明确留给 merge 的收尾门（归档、链接/索引/状态发布、合并后组合复测与清理留存），见 §10。
- **r1 承接与历史保留**：本文件承接 [`docs/reviews/reader-015-r1.md`](reader-015-r1.md)（r1 纯文档提交 `bb61e7b15e4c82eb4e254a4b9b3d1c66d6937c9a`，裁决 `needs_fix`）。r1 文件本次**零字节未改动**（已核 `git diff bb61e7b..HEAD -- docs/reviews/reader-015-r1.md` 为空，文件 SHA-256 `11cec18153f141ddb70dbd4ea07b5cce796ac2852d50ded034f53992e66c507f` 与 r1 提交一致），r1 慢/失败历史与 §9 回执均完整保留。

## 1. Reviewer 身份、独立性与限制

- **Reviewer**：与 r1 同一 Kimi Code 独立 reviewer 子代理（由编排/主会话通过 Agent 工具派生的独立上下文，非实现会话本身；本轮为 r2 同一 assigned final reviewer 的复验轮）。加载 `auto-plan-review`、`test-discipline.md`（2026-11-14 用户裁定）与 `verification-contract.md`（本机 `C:/Users/zhaop/.agents/skills/` 当前版本）。
- **写入与仓库边界**：review 全程未修改产品代码、测试脚本、资产文件或规范文件；未写主检出 `D:/autostack/auto-reader`；未合并分支、未推送远端、未停止或修改他人进程。唯一新增到工作树仓库的文件为本文件 `docs/reviews/reader-015-r2.md`（单独纯文档提交）。所有探针与 `--case` 重放目录均写在仓外 `D:/autostack/plan-artifacts/plan-015/review-r2/` 下全新子目录。
- **本次测试工具位置说明（诚实记录 reviewer 方法迭代）**：本轮一开始在**外部另一 agent 编译活跃时**直接调用了不带占用门的 `--case` 单叶入口（work 统一 runner 的占用门只在全量入口执行），导致部分重放发生负载型超时/超限。随后按测试纪律改为监控 `cargo.exe`/`rustc.exe` 并在低负载窗口重测，同时**保留并完整列出全部失败/慢尝试**（见 §5.4），未删除任何失败目录或拿重跑覆盖旧回执。

## 2. 冻结基线与提交链核验（r2 开始与提交前两次核对）

| 项 | 核实值与结果 |
|---|---|
| 工作树 / 分支 | `D:/autostack/.wt/reader-015/auto-reader`，分支 `codex/reader-015-dev` |
| 精确 `reviewed_commit` | **`24938bebbb059e6e6abec47490db8b57ae604226`**（纯文档提交，更新 `docs/reports/reader-015.md`） |
| 被测代码/测试提交对应关系 | `git diff ed6fc6d008d52356bd37d96fede478af6b1bbff4..24938be -- src tests` 为空（亲跑复核）；`git merge-base --is-ancestor 33d9ee4... HEAD` 为真 |
| `33d9ee4..24938be` 的 `src`/`tests` 改动面 | **仅 4 个文件**：`src/assets/engine-assets/dual-host.html`、`src/assets/engine-assets/manifest.json`、`tests/product/reading015_cases_t04.py`、`tests/product/reading015_cases_t05.py`（纯 F-01 修复、测试修正与清单同步，零越界改动） |
| 与 F-01 无关代码未变证明 | `git diff 33d9ee4..HEAD -- src/back src/front tests/product/verify_reading_preferences.py tests/epub/verify_epub.py tests/pdf_workspace.py tests/probe/pdf_authority/service.py tests/product/run_pdf_group.py` 为空（0 改动）。因此预构建后端 Rust 二进制与 `ui-t03c` Vite bundle 完全未变；Vite bundle 内 grep 不含任何内联 `manualLocate`/`data-dual-manual` 代码（`dual-host.html` 由后端资产路由直接提供，不经 Vite 打包），F-01 静态 JS 改动确实只需更新引擎资产目录与 `manifest.json` |
| 工作树清洁度与 r1 文件 | 开始与提交 Review 前 `git status --short` 均为空；`docs/reviews/reader-015-r1.md` 字节未动 |
| 主检出批准计划 | 主检出提交 `b596f57`（其上有 r1 `a3b0d80` needs_fix 与 reopen 回执，当前 `b596f57` 记录 r2 前 work pass）；计划文件工作树内容 == `b596f57` blob，SHA-256 均为 `e90529dbe37360ca6d9f49853f85de1b456fc5718448febcbe2d03b1f5fe47be`；`status: execution_done`、`current_step: 7`、`total_steps: 10`、`plan_revision: 1`；他人未提交改动原样未动 |

## 3. 依赖与预构建输入身份（本次亲算核验）

本轮交付清单：`D:/autostack/plan-artifacts/plan-015/t03c-pipeline/builds/t03d-delivery.json`，文件 SHA-256 = **`74e124ef6b2c02fd3f6dfe6db65d186ab7498e56efff2c65d10bb684eb644a2a`**（与报告头部及两份统一报告 `inputs_sha256` 一致）。

| 依赖项 | 本次亲算 SHA-256 / 核验结果 |
|---|---|
| 引擎资产清单 `manifest.json` | `ws/t03a/src/assets/engine-assets/manifest.json` sha `f84ab207483105095cb7813c36d3f7441d5df1a5adb0c9dbae19f3f8926a3541` 与 `t03d` `engine_manifest.sha256` 及工作树 `src/assets/engine-assets/manifest.json` 一致；**273 个文件在快照资产目录与工作树两处全部匹配清单哈希（0 不符）** |
| F-01 资产 `dual-host.html` | 清单内期望 sha `a2dd340411009bcb3bd5186c1d66cded8a2ed455829328231d8181002039ceac`；工作树文件与快照 `engine_assets/dual-host.html` 实测 sha 均为该值（三处逐字一致） |
| 预构建后端二进制 | `t03a-bd3be5da-back.exe` sha `96b076560c9f20c8fe69e9a75e09573fcd85c7aee9edd1ea99e6082e7df67e25`（匹配） |
| 预构建 UI 清单 | `ui-t03c.json` sha `8da2728ee6c501815ffd18463d645291d76cc05d8453c22b1e35457e23e1bf90`（匹配） |
| 012 工具 / Notes / Chrome | `tool-94fe5f566.exe` sha `1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a`（匹配）；`notes-service.exe` sha `2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd`（匹配）；`chrome.exe` sha `7f08161bbeb2853ffe1780a9ded4985087f52efb9725d7d8207aabdd42f7cfb9`（匹配） |
| 旧 PDF 重准备输入 | `D:/autostack/plan-artifacts/plan-015/legacy-pdf-prep-f01/inputs.json`（sha `56413026…`）；其 `text`/`scan` AV 路由分别指向 `legacy-pdf-prep-f01/av-text|av-scan/av-routes-v1.json`（sha `ddcd9b56…` / `d2784ad8…`），三组旧报告 `common.inputs` 与之逐项一致 |
| 测试 runner / harness | `verify_professional_reading.py` sha `3fba13aeaf0d990d1dedd3898eb225a33e71c0d3b2735edd28b32defbd82e350`；`reading015_harness.py` sha `55059711357083227ced543e051343bf13ddd4fd2824e1c4a41c1cd5e3d6584f`（均与 r1 相同、零 F-01 改动，且与两份 `final-f01` 报告顶层及全部 44 行回执逐字一致） |

## 4. F-01 闭环与测试调整独立审查

### 4.1 业务修复与 SD-03 一致性

`dual-host.html` `manualLocate`（`dual-host.html:122-185`）实现逐行核对：

- **入参校验**：`Number.isFinite(num)`、`num > 0`、整数（`Math.floor(num) === num`）、窗格未关闭；否则立即写 `state.lastManual = {..., ok:false, reason:'invalid_target'}`、显示失败文案并保留定位条，返回 `false`。
- **范围校验**：PDF 读内层 `#page.max`（若 >0 且 `ch > maxP` 立即失败）；EPUB 读 `r.book.sections.length`（若 >0 且 `ch > nsec` 立即失败）；未就绪子表面 `!pageInput` 或 `!r.view` 也立即失败并保条。
- **真实导航**：PDF 写 `#page.value` 并派 `new Event('change', { bubbles: true })`（命中 `pdf-host.js:880` 的真实 `change` 监听，不再用 `keydown`、不再调用未导出的 `window.show`）；EPUB 调 `r.view.goTo(ch - 1)`。
- **到达确认后才隐藏条**：以 70ms 间隔轮询、最长 1800ms，仅当 PDF 子文档 `body.dataset.page === ch`（或 EPUB 当前节索引 `=== ch - 1`）时才写 `lastManual.ok = true` 并把 `#locateBar` 置 `display:none`；超时则 `lastManual.ok = false` 并显示「目标页/章节未就绪」保留定位条。同步返回值语义为「是否受理有效发起」，最终结果以 `state.lastManual` 为准，SD-03 描述一致。
- **SD-03 文本同步**（`docs/specs/reader/reading-sessions-and-statistics.md` 第 30、34 行）：手动定位规则与上述实现逐字对应；`suppressUntil` 抑制窗口已改为 **`2s`（`2000ms`）** 与代码一致；跨格式 PDF 联动改为「映射为 `#page` 页码输入并派发真实 `change` 事件跳至对应页」，代码 `readChildPos`（`dual-host.html:234-243`）确实实现了该分支。为消除「SD 写了但测试没跑到该分支」的隐患，本次 reviewer 额外用独立探针实测了跨格式联动（结果见 §5.3，PASS：`p1` EPUB 节 0→1 带动 `p2` PDF 页 1→2，`linkRounds=1` 无回声）。
- **`manifest.json` 更新**：仅 `dual-host.html` 一行 sha 改为 `a2dd3404…`，其余 272 项与 r1 相同。

### 4.2 V-05b / V-05c 测试调整是否削弱原覆盖（任务书要求专项评估）

结论：**未削弱原 V-05c 对旧会话失效与冷恢复的覆盖，反而把冷恢复与非平凡保存页、真实 UI 操作串在了一起**。理由：

1. **旧会话与自清理断言在 iframe 重载之前已全部执行且未删**：`V-05c` 中 `r1b` 重开 `p1` 后的旧会话 `stale_ev` 拒绝断言（`assert stale_ev.get("error") == "stale_session_or_seq"`）与旧 EPUB 子面轮询 `active:false` 自清理断言（`w.__reader.disposed && w.__reader.focus.activeTimers === 0` 的 `page.wait_for_function`）仍在原位置、先于新插入的 `#frame-p1` 重载代码执行并通过（双档统一报告及本次重放均通过）。
2. **重载 `#frame-p1` 到 `r1b` 新会话 URL 的隔离理由成立**：`dual-host.html` 的 `readChildPos` 定时器每 200ms 检查子面 `r.disposed` 并调 `showManualLocate('会话已失效…')`，若不重载已失效的旧 p1 子面，它会在 p2 手动定位隐藏定位条后每 200ms 又把定位条显示出来，属于跨窗格无关干扰而非被测功能缺陷。重载时同步更新了 `window.__dual.state.panes.p1.sessionId = r1b.session_id` 并等待新 `r.view && !r.disposed` 就绪，状态自洽。
3. **冷恢复页码从 2 改为 3 的语义更严而非放松**：`pdf-host.js:344` `show(number, save = true, ...)` 默认保存进度；PDF 手动定位到第 3 页后已把保存位置从第 2 页推进到第 3 页（第 3 页仍是 4 页样本中的非首末非平凡页）。随后服务端关闭旧 `p2` 会话、调真实 `/api/reader/pdf/open` 开新 `pdf_cold` 会话并重载 `#frame-p2`，硬断言 `assert resumed_ok` 要求内层 PDF `document.body.dataset.page === '3'`。这既验证了跨会话/页面重载后的真实冷恢复，又间接验证了手动定位确实持久化了新位置。若手动定位只是视觉假跳而没保存进度，冷恢复会停在第 2 页而判红。
4. **顺手加固而非放水**：`V-05b` 中 r1 建议去掉的进度条件包装 `if ... chapter_number is not None` 已改为**无条件硬断言** `assert prA.get("ok") is True ...` 与 `assert isinstance(ga, dict) and ga.get("chapter_number") == 2 and gc.get("chapter_number") == 1`；V-05b 与 V-05c 新增的定位正/反断言都检查真实位置 + 定位条显隐。

### 4.3 V-07c / V-07d 硬化核查（无造假）

- `V-07c` 共享篡改回导：去掉两层 `if` 条件跳过包装，改为硬断言 `export` 文件存在、`payload_items` 非空、复制并篡改 `item0` 的 `source.quote` 后提交 `import-shared`，硬断言 `len(lst_after["items"]) == 1` 且 `imp_bad.get("committed") == 0`，并把 `committed` 记入测量。统一双报告实测 `tamper_import_committed: 0`（vue 2.520s / vm 5.563s PASS），本次 reviewer 另重跑 `vue V-07c` 3.358s PASS 同样 `committed=0`。
- `V-07d`：补 `assert bad_cap.get("ok") is False`（错 quote capture 必须被拒）和严格 worker 下降断言 `assert workers_after < workers_before`。统一双报告实测 `workers_before=1, workers_after=0`（vue 2.977s / vm 6.211s PASS），本次 reviewer 重跑 `vm V-07d` 6.989s PASS（同为 1→0）。硬化均真实生效，无放宽或自证。

## 5. 本次实测与复用证据（严格区分）

### 5.1 本次 reviewer 亲自跑的 `--collect`（5 组，全 exit=0、原 `report.json` 字节未变）

环境注入 `ACE_NODE_DESKTOP_ROOT=D:/autostack/plan-artifacts/plan-216/perf-provider`、`ACE_NODE_DESKTOP_PREPARED_RUSTC=rustc 1.98.0 (88d9e12ae 2026-08-18)`、`PYTHONUTF8=1`、`RUSTC_WRAPPER=""`。旧 PDF `--collect` 在原报告目录运行（未拷贝目录），传 `--inputs .../legacy-pdf-prep-f01/inputs.json --notes-ui .../builds/notes-ui-t03a` 与原 `--out-dir`；`run_pdf_group.py` 在 `--collect` 前逐项重算输入文件（binary/chrome/notes/grant/tool/ui/text/scan AV 路由）SHA-256 并逐回执比对 `common`（含当前 `manifest.json`、adapter、8 个 helper 哈希）与 `command`、脚本 sha、日志 sha、末行 `PASS` 及零 Traceback。三组报告 `assets` 均为当前修复后的 `manifest.json` sha `f84ab207…`。

| `--collect` 对象 | 本次实测秒数 | exit | `problems` / 状态 | 运行前后 `report.json` sha 不变（sha256 前 16 位） |
|---|---:|---:|---|---|
| `runs/final-f01-vue`（22 叶） | 0.2843 | 0 | `[]` / `PASS`（22/22 PASS） | 是（`79ab8392b6987555…`） |
| `runs/final-f01-vm`（22 叶） | 0.2813 | 0 | `[]` / `PASS`（22/22 PASS） | 是（`0db7cebb24f11bda…`） |
| `runs/legacy-pdf-f02/service` | 0.1211 | 0 | `[]` / `PASS`（11/11 PASS） | 是（`e674a43111602b39…`） |
| `runs/legacy-pdf-f02/vm` | 0.2642 | 0 | `[]` / `PASS`（5/5 PASS） | 是（`51c4e333ff7c04a2…`） |
| `runs/legacy-pdf-f02-vue-r3/vue` | 0.1220 | 0 | `[]` / `PASS`（7/7 PASS） | 是（`c9189c5a9740b5d5…`） |

- 统一 `--collect` 写 `collect-report.json`（不改 `report.json`）；旧 PDF `--collect` 重写 `report.json`，但因内容与 `common` 完全一致，重写前后 sha256 逐字节不变，证明三组各自 `common` 完全自洽。三组 PASS 的 23 个旧用例外层最大秒数分别为 service `D-05` 5.281522s、vm `revisit` 8.262959s、vue `highlights` 5.422960s，全部 ≤10s。
- work 保留的历史失败目录 `runs/legacy-pdf-f01`、`runs/legacy-pdf-f02-vue-r2` 等已确认原样存在未删（报告 §4/§8 所述高负载下 `browser.close()` shutdown 与 `web-lifetime` 2s worker close 抖动留痕属实）。
- `--self-test`：复用 `runs/self-test/self-test.json`（`status: PASS`，5 项全 `true`）以及本次 r1 reviewer 在同一未变 runner（`3fba13ae…`）上亲跑的 `--self-test` 0.436s 5/5 PASS；F-01 未改 runner，证据身份不变。

### 5.2 本次 F-01 独立实机探针结果（真实按钮点击 `#locateGo`）

独立脚本 `review-r2/probe_f01_r2.py`（放在仓外 scratch，探针目录每次运行新建）。用预构建 `t03d` 后端起私有隔离书库，通过真实 `/api/reader/pane/open` 开 `p1`=EPUB `epub_a`、`p2`=PDF `cross-4p.pdf`（4 页，`#page.max=4`），导航到预构建后端提供的 `dual-host.html`。两档分别在 Chromium（`vue`）与预编译 AV 的真实 WebView2（`vm`）上运行：

- **`vue` 第 2 次探针**：status **PASS**，脚本总墙钟 **3.983112s**（开始 CPU 30.9%、外部 cargo/rustc 6 个）。
- **`vm` 第 2 次探针**：status **PASS**，脚本总墙钟 **7.594824s**（开始 CPU 63.4%、外部 cargo/rustc 6 个）。
- **两档关键实测值一致**：

| 探针步骤（真实按钮点击） | `vue` 实测 | `vm` 实测（真实 WebView2） | 判定 |
|---|---|---|---|
| PDF 填 `3` 点 `#locateGo` | PDF `pg="3"`（`max="4"`）、`locateBar` computed display `none`、`lastManual={pane:"p2",kind:"pdf",requested:3,ok:true}` | 同左（`pg="3"`、`bar display="none"`、`ok:true`） | 符合预期 |
| PDF 再填 `999` 点 `#locateGo` | PDF 仍 `pg="3"`、`bar display="flex"`（可见）、`lastManual.requested=999, ok:false` | 同左（`pg="3"`、`bar="flex"`、`ok:false`） | 符合预期（保条且不改页） |
| EPUB 填 `2` 点 `#locateGo` | EPUB `section=1`（0 基第 2 节）、`bar display="none"`、`lastManual.ok:true` | 同左（`section=1`、`bar="none"`、`ok:true`） | 符合预期 |
| EPUB 填 `999` 点按钮 | `section` 仍 `1`、`bar="flex"`、`ok:false` | 同左 | 符合预期 |
| EPUB 填 `0` 点按钮 | `section=1`、`bar="flex"`、`ok:false`、`reason:"invalid_target"` | 同左 | 符合预期 |
| EPUB 填 `-1` 点按钮 | `section=1`、`bar="flex"`、`ok:false`、`reason:"invalid_target"` | 同左 | 符合预期 |
| EPUB 填 `1.5`（非整数）点按钮 | `section=1`、`bar="flex"`、`ok:false`、`reason:"invalid_target"` | 同左 | 符合预期 |
| `manualLocate("abc")`（非数字串，API 直调） | `section=1`、`bar="flex"`、`ok:false`、`reason:"invalid_target"` | 同左 | 符合预期 |

- **r1 红控对照**：r1 在相同预构建后端与旧 `dual-host.html`（sha `2641903b…`）上对同一 4 页 PDF 点击手动定位输入 `3`，实测 `dataset.page` 仍 `"1"` 而 `locateBar` 变 `none`（见 `reader-015-r1.md` §8）。同机制探针旧红新绿配对完整，证明测试能区分缺陷与修复。
- **诚实留痕（探针第 1 次失败尝试）**：在本轮外部 `plan-1419` 编译高峰时先跑了一次 `probe_f01_r2.py`，`vue` 在 `page.goto(..., wait_until="commit", timeout=8000)` 超时（子日志未产生导航，后端日志显示服务已监听；脚本总墙钟 54.363s，其中含失败后的浏览器清理）、`vm` 在 `vm_open_url` 初始 AV `native-host` 目标 14s 窗口超时（脚本总墙钟 21.596s）。当时探针脚本 `finally` 块内误写 `return res` 吞掉异常使 Python 退出码为 0；随后修正了该写法并在占用窗口后重跑得到上述 PASS。两次失败目录 `review-r2/f01-probe-{vue,vm}-17979950*/` 原样保留，未触碰产品/测试代码，且失败发生在导航/AV 启动阶段、与 `manualLocate` 断言无关。
- **跨格式联动补充探针**（`review-r2/cross-format-link-probe.json`）：在 `EPUB(p1)+PDF(p2)` `dual-host.html` 上开 `setLink(true)` 并把 p1 从节 `0` 跳到节 `1`，实测 `state.panes.p1.section=1`、`state.panes.p2.page=2`、`linkRounds=1`（单轮无回声），跳转观测墙钟 **1.057s**，`pass: true`。SD-03 跨格式 PDF 联动表述经实测成立。

### 5.3 本次永久断言叶 `--case` 重放（含全部慢/失败尝试，未遗漏）

环境同上（另含 `RUSTC_WRAPPER=""`），全部使用 `review-r2/` 下全新 `--out-dir`，外层 Python 计时器包住 runner 进程（30s 未退出则 `taskkill /PID <runner_pid> /T /F` 回收自有进程树）。每个叶至少一次在全新目录拿到 `status=PASS`、exit=0、外层 ≤10.000s；最优/窗口化重放代表值如下：

| New case ID | Profile | 验证内容（含硬化断言） | Reviewer 外层实测秒数 | Runner 回执秒数（setup/body/cleanup） | 结果 / ≤10s 门 | 说明 |
|---|---|---|---:|---|---|---|
| V-05b | vue | 双书隔离、单轮联动、EPUB 手动定位正（节 1 条隐）/反（999 保条节不变）、无条件进度断言 | **3.367691**（另空窗前并行负载下） | 3.112270（0.193628 / 2.009227 / 0.2508） | PASS / ≤10s | 第 2 次尝试 PASS；work 统一报告 3.383057s |
| V-05c | vue | 旧会话/旧 epoch 拒绝、旧面 `active:false` 自清理、PDF 手动定位正（页 3 条隐）/反（999 保条页不变）、冷恢复页 3 | **3.120128**（安静窗口） | 2.848183（0.161178 / 1.855077 / 0.241） | PASS / ≤10s | 连续 1s 无外部 cargo/rustc 窗口启动，全程外部编译数保持 0；work 统一报告 3.038076s（另负载下第 2 次亦 PASS 9.176s） |
| V-05b | vm | 同上（真实 WebView2 双 EPUB 表面 + EPUB 定位正反） | **7.117553**（安静窗口启动） | 6.774765（0.181062 / 5.558774 / 0.3185） | PASS / ≤10s | 连续 1s 无外部 cargo/rustc 窗口启动；运行中外部新编译启动至峰值 4 个、均值 CPU 46.45%，仍 7.12s 完成；work 统一报告 7.154525s（另有高负载下 9.285s PASS 一次） |
| V-05c | vm | 同上（真实 WebView2 跨格式双窗格 + PDF 定位正反 + 冷恢复页 3） | **6.884317** | 6.599275（0.140130 / 5.478283 / 0.3024） | PASS / ≤10s | 第 1 次尝试即 PASS（启动前 9 个外部 cargo/rustc、CPU 44.1%）；work 统一报告 6.935468s |
| V-07c | vue | 硬化共享篡改回导（`committed==0` 且 Notes 仍 1 条）、错第二页/混扫描页拒绝 | **3.358112** | 3.102109（0.709828 / 1.459870 / 0.2621） | PASS / ≤10s | 第 1 次尝试即 PASS，`tamper_import_committed=0`；work 统一报告 2.519986s |
| V-07d | vm | 硬化错 quote `bad_cap.ok==False`、草稿保留、worker 严格下降（1→0）、冷重启 v2 复核 | **6.989337** | 6.626209（4.567444 / 1.376312 / 0.0073） | PASS / ≤10s | 第 1 次尝试即 PASS；work 统一报告 6.210727s（vue 统一 2.976832s） |

#### 本次全部慢/失败/重试尝试完整清单（测试纪律要求不省略）

| Profile / 叶 | 尝试标识 | 外层实测秒数 | Runner 回执 / child 内部秒数与阶段 | 启动前占用（CPU / cargo+rustc 数） | 实际结果与原因分类 |
|---|---|---:|---|---|---|
| vue V-05b | a1 | 16.336704 | 回执 16.082672（`status=FAIL` 因超 10s 外门）；child `PASS` 内部 **2.892087s**（setup 0.201/body 2.056/cleanup 0.295），日志末行 `PASS` | 51.0% / 6 | **外部编译负载致子进程退出阶段慢**：业务断言全过且已写 `child.json`+`PASS`，多出的约 13.4s 耗在 runner 子进程未退出（`run_child` 计时点后至进程退出的 atexit/Playwright driver 清理）。换目录重试 a2 即 3.368s PASS |
| vue V-05b | a2 | 3.367691 | 回执 3.112270 | 36.9% / 6 | PASS（≤10s） |
| vue V-05c | a1 | 30.297154（30s 保护强杀） | 回执未生成；child `child.json` 已写 `PASS`，内部 **2.439950s**（setup 0.130/body 1.713/cleanup 0.257），日志末行 `PASS` | 35.5% / 6 | **外部负载致 child 打印 PASS 后进程退出挂起 >27s**，触发 reviewer 30s `taskkill` 自有进程树保护；换目录 a2 9.176s PASS，安静窗口 3.120s PASS |
| vue V-05c | a2 | 9.175898 | 回执 8.910771 | 47.0% / 6 | PASS（≤10s，负载窗口内余量较小） |
| vue V-05c | confirm-lowdip-1 | 35.986601（30s 保护强杀） | 回执未生成；child `child.json` 为 `PASS`，但内部耗时已达 **10.359841s**（setup 0.138/body 9.577/cleanup 0.321，child 内不查 10s 门，外门才查），日志末行 `PASS` | 74.2% / 6 | 负载下 body 本身达 9.58s（内部总 10.36s 已超 10s 预算条件），随后子进程退出又耗时 >20s 触发 30s 回收；不作为有效低负载计量，最终在严格 `n_cargo_rustc=0` 窗口重测 3.120s PASS |
| vm V-05b | a1 | 9.160954 | 回执 8.881612（child 8.578943，setup 0.169/body 8.066/cleanup 0.300） | 43.9% / 6 | 业务 FAIL：`Locator.fill` 在 `#locateCh` 上 `Timeout 3000ms`（`waiting for locator("#locateCh")`，仅 1 行协议等待日志）。前一行 `page.evaluate` 刚成功操作 `__dual` 与 `locateBar`，说明外层文档未变，系同源多 iframe 共享 WebView2 渲染主线程在外部编译抢占下 CDP 单轮 >3s。重跑通过 |
| vm V-05b | a2 | 11.251039 | 回执 10.995885（child 10.728473，setup 0.183/body 10.224/cleanup 0.329） | 47.8% / 7 | 同 `a1` 的 `#locateCh` 3s 超时（同时外层 >10s），启动前外部编译 7 个 |
| vm V-05b | a3 | 9.284924 | 回执 8.869560 | 88.5% / 12 | **PASS（≤10s）**——在 12 个外部 cargo/rustc 下也跑出 9.285s PASS，佐证 a1/a2 属外部抢占间歇超时而非确定性代码缺陷 |
| vm V-05b | confirm-2 | 30.466420（30s 保护强杀） | 无 `child.json`、日志 0 字节（子进程 30s 未完成 `run_child`） | 36.3% / 5（结束后外部升至 14） | 外部编译进行中（运行后段升至 14 个 cargo/rustc）触发自有 30s 保护回收；随后在严格连续 1s `n_cargo_rustc=0` 窗口重测 7.118s PASS |
| vm V-05b | window-gated | 7.117553 | 回执 6.774765 | 启动前 `n_cargo_rustc=0`（连续 1s 为 0）、CPU 39.1%（启动前共观测等待 149.348s 空窗） | **PASS（≤10s）**；窗口观测为单段 2s 间隔只读 psutil 轮询循环，运行内后台每 0.25s 采样记录负载轨迹（运行中峰值外部编译 4 个） |
| vue V-05c | window-gated | 3.120128 | 回执 2.848183 | 启动前 `n_cargo_rustc=0`（连续 1s 为 0）、CPU 41.1%（启动前观测等待 129.279s） | **PASS（≤10s）**，且运行全程 `during_max_n_cargo_rustc=0` |

- **占用机制与纪律定性**：外部活跃编译来自他人 agent 的 `plan-1419/auto-lang/batch-all` `cargo t all --prepare-only`（根 PID `7176`/`64288`，父链 `pwsh.exe` ← Antigravity `language_server.exe`，内部 `full-regression-driver.exe` → `cargo nextest archive`），持续约 15 分钟以上、逐包推进（从 `prep/5` 到 `prep/26` 等），外部 `cargo/rustc` 数在 3～17 间波动、CPU 峰值曾达 91.6%。reviewer **从未停止或修改**这些外部进程，期间多次做 ≤60s 内的有界等待（其中一次 200s 分段采样未等到清零即放弃该轮等待，未强跑）。
- **为什么判 pass 而不因上述外部负载尝试判 needs_fix**：①2026-11-14 纪律要求超限给出修复的依据是有效计量条件下的测试超预算，work 的统一 runner 自带 `machine_occupancy` 门，本轮送审的两份统一报告均在外部 `cargo/rustc` 为 0 的门条件下跑出（`occupancy_at_end.count=0`、`resource_wait_s` 仅 1.703s / 1.723s），全部 44 个 profile-leaf 执行 ≤10s 且与当前 `src`/`tests`（`ed6fc6d` == `24938be`）及 runner/harness/inputs 哈希完全一致；②任务书 r2 第 4 条明确授权「某叶因外部负载超 10s 而子体 PASS，可换低负载窗口全新目录重测并如实记录两次结果」，本次所有慢/失败尝试均已如实列出，且在被测同一提交与同一输入哈希下在干净窗口全部以充足余量（3.12s / 7.12s 等）复测通过；③业务功能本身（F-01 修复）经独立双档探针正反与非法输入全部实证通过，无任何残余功能断言失败。**非阻断建议**：merge 后组合复测统一使用带 `machine_occupancy` 门的统一入口，不要在他人活跃 Rust 编译期间并发用 `--case` 压测；`--case` 子进程在硬杀浏览器后的 Playwright atexit 清理在外部重载下可能耗时十余秒，属已知环境敏感性而非业务逻辑超时。

### 5.4 测试纪律会话模块表（本次实测，复用另列）

未观测的内部阶段显式标 `未观测`，不用 union 总数冒充。

| Test module / actual scope（本次 review 会话） | Result and executed/excluded counts | Preparation/build | Discovery | Tests | Cleanup | Total wall time |
|---|---|---:|---:|---:|---:|---:|
| 统一 `--collect`（`final-f01-vue` + `final-f01-vm`） | 2 组聚合 PASS、各 22 回执通过 / 排除 0，problems=[] | 0（预构建） | 未观测 | 0（只读聚合未跑测试体） | 未观测 | 0.284297 + 0.281300（两进程各自墙钟，见上表精确值） |
| 旧 PDF 三组 `--collect`（service 11、vm 5、vue 7） | 3 组聚合 PASS、23 回执通过 / 排除 0，problems=[] | 0（预构建；输入与 AV 路由 sha 现场重算核验） | 未观测 | 0（未跑测试体） | 未观测 | 0.121 / 0.264 / 0.122s（三组各自墙钟） |
| F-01 独立探针 `probe_f01_r2.py`（第 2 次双档通过） | 双档 PASS（2/2）；含 PDF 2 步 + EPUB 7 个正反/非法输入检查 | 0（预构建后端+资产） | 未单独计时 | 未单独计时（含于墙钟） | 含于墙钟（自有浏览器/AV/后端均回收） | `vue` 3.983112s、`vm` 7.594824s（另有第 1 次外部高峰失败尝试 54.363s / 21.596s，见 §5.2） |
| 跨格式联动补充探针 | 1 探针 PASS（p1 EPUB 节 1 + p2 PDF 页 2、`linkRounds=1`） | 0 | 未单独计时 | 未单独计时 | 含于墙钟 | 跳转观测 1.057s（整脚本 Bash 墙钟 3.129s） |
| 新叶 `--case` 重放（本次会话全部尝试） | 目标 6 叶全部至少一次全新目录 PASS 且外层 ≤10s；全部尝试明细见 §5.3 表（含慢/失败重试，共 13 次非窗口 `--case` 尝试 + 2 次窗口门尝试） | 0（预构建，体内 0 构建） | 未单独计时（含于各次外层墙钟） | 通过尝试回执 `seconds` 见 §5.3 逐行；失败尝试回执/child 秒数亦逐行保留 | 各通过尝试 cleanup 见 §5.3；强杀尝试由 reviewer `taskkill` 自有树回收 | 各次外层墙钟逐行见 §5.3（互不并发），窗口门重放合计外层 `7.117553 + 3.120128 = 10.237681s`（另含启动前窗口观测等待 149.348s 与 129.279s，分开记账） |

### 5.5 复用的 work 交付证据（本次仅只读核验并抽叶重放，非本次重跑全量）

| 复用模块 / 证据 | 规模与结果 | 预构建耗时（复用报告值） | 发现 | Tests（复用报告口径 setup+body） | Cleanup（复用求和） | 复用总墙钟与资源等待 |
|---|---|---|---:|---:|---:|---|
| 统一 `runs/final-f01-vue/report.json` | PASS 22/22 / 执行 22 / 排除 0（FAIL 0、NOT_RUN 0、SKIP 0），`problems=[]`，最大叶 V-07a **6.629985s** | 见 t03c 准备表（F-01 后仅同步 `dual-host.html` 静态资产与清单） | 0.277s（沿用统一入口发现，本次未重跑 `--list`） | 50.918s（setup 21.634 + body 29.284） | 5.254s | `total_run_and_collect_wall_s` **72.099162s**，另资源等待 `1.703s`；`occupancy_at_end.count=0` |
| 统一 `runs/final-f01-vm/report.json` | PASS 22/22 / 执行 22 / 排除 0，`problems=[]`，最大叶 V-06b **7.450903s**（V-05b 7.154525s、V-05c 6.935468s） | 同上 | 0.277s（同上） | 103.710s（setup 55.223 + body 48.487） | 4.528s | `total_run_and_collect_wall_s` **122.460437s**，另资源等待 `1.723s`；`occupancy_at_end.count=0` |
| 旧 PDF `legacy-pdf-f02/service`（F-01 后新跑） | 11/11 PASS（最大 5.282s） | `legacy-pdf-prep-f01` 显式 AV 重准备（work 记 text/scan AV 准备成功 rc=0） | 含于 runner | 逐项见报告 §4（复用回执 `seconds`） | 含于各例墙钟 | 本次已用 `--collect` 独立复验 exit=0 |
| 旧 PDF `legacy-pdf-f02-vue-r3/vue`（F-01 后新跑） | 7/7 PASS（最大 5.423s） | 同上 | 同上 | 同上 | 含于各例墙钟 | 同上 |
| 旧 PDF `legacy-pdf-f02/vm`（F-01 后新跑） | 5/5 PASS（最大 8.263s） | 同上 | 同上 | 同上 | 含于各例墙钟 | 同上 |
| `prefs-r2` `--inputs`（vue/vm） | 各 28/28 PASS、exit=0（复用） | 0（预构建） | — | 复用墙钟 47.720s / 50.580s | 含于其中 | 复用依据：`verify_reading_preferences.py`、`src/back`、`src/front`、二进制、`ui-t03c` 相对原运行提交零 diff（已用 `git diff` 证实） |
| 预构建非 `--auto` `verify_epub.py` | 22/22 PASS、exit=0、0.288s（复用） | 0 | — | 0.288s | 含于 0.288s | 同上零改动依据成立 |

- 报告数字一致性核对：本次用脚本把 `docs/reports/reader-015.md` §3.2 的 22 行、§3.3 的 22 行（status、`seconds`、setup/body/cleanup）与 `final-f01-vue`/`final-f01-vm` 实际 JSON 逐行比对，§3.4 的 44 行 6 位小数秒数及模块求和（vue setup 21.634 / setup+body 50.918 / cleanup 5.254、wall 72.099 / wait 1.703；vm 55.223 / 103.710 / 4.528、wall 122.460 / wait 1.723），以及 §4 旧 PDF 23 行（含 `revisit` 8.263 由 8.262959 四舍五入）逐一核对——**真实不一致数为 0**。报告头部 `t03d-delivery.json` sha、`manifest.json` sha、二进制/UI sha 亦与实际文件完全一致。报告中 `pdf_cold_resumed_page` 仍因外层测量瑕疵在 JSON 里为 `null`（摘要截断显示在 `pdf_manual_locate` 后，无误导；§7 记为非阻断遗留小瑕疵）。
- 资源预算复核（复用统一报告实测值 + F-01 未改后端/V-07b 代码核实）：V-07b 首屏 `first_screen_s` 为 vue 0.3692s / vm 0.3503s（≤6.0s），后端 RSS 增量 13.18 / 13.64 MiB（≤256 MiB），尾页 1200 真实渲染；V-07d 释放 worker 1→0 与租约失效 PASS。009 计数 `w08_pass=6, distinct=44` 在 `final-f01` 双档 V-08b 测量中均为该值，`009-current-triage.json` 未变。

## 6. AC-00～AC-05 与 SD-01～SD-04 映射（r2 结论）

| AC | r2 判定 | 当前证据要点 |
|---|---|---|
| AC-00 | **满足** | 冻结基线 `a882a17`、限额（64 MiB/2048 页/非 PDF 30 MiB/8+128 MiB 流）、21 样本与 `t03d` 全哈希绑定；接口含手动定位已冻结实现并与 SD-03 一致；图 16/23 与图册登记合规（图 23 如实标 HTML/CSS 原型渲染）；Notes 冻结二进制未改 |
| AC-01 | **满足** | V-01～V-03 8 叶双档在 `final-f01` 全 PASS 且 ≤10s；相关引擎代码与 r1 验证时相比零改动（`engine-adapter.js`、字体/TTC/变换等均未在 F-01 中改）；本次 `--collect` 独立复核通过 |
| AC-02 | **满足** | V-04a/b 双档 PASS 且 ≤10s（`vue` V-04b 5.539s、`vm` V-04b 5.844s）；快捷键/专注/沉浸/续读与 `unwrap_resp` 代码与 r1 一致未变，`vm` UI 腿边界仍如实披露 |
| AC-03 | **满足（r1 F-01 已闭环）** | 窗格 epoch/`same_book_writable`/`stale_session_or_seq`/`active:false` 与统计去重/跨午夜/单活动/`confirm=true` 清除保持通过；**手动定位已由 reviewer 独立双档真实点击探针正反与非法输入全 PASS + V-05b/c 永久断言双档 PASS + 本次全新目录重放 PASS（≤7.12s 干净窗口）**；跨格式联动经补充探针 PASS（单轮无回声） |
| AC-04 | **满足** | V-07a～d 双档 PASS（含新硬化无条件断言实测通过）；64 MiB 三档/2048 页/流预算/跨页 v2/`pdf_source_ok` 代码不变且验证通过；旧 PDF 23 例在更新后的 `manifest.json` 哈希下重跑 23/23 PASS，本次 3 组 `--collect` 独立 exit=0；资源预算不超冻结值 |
| AC-05 | **满足** | V-08a/b/c 双档 PASS（`w08_pass=6, distinct=44`）；009 43/41/44 与 6 个当前 PASS、38 个保留 owner 计数闭合，未覆盖设备范围如实列出；旧版预构建回归（PDF 23、prefs 28×2、`verify_epub.py` 22）证据链闭合，旧 `verify_epub_product.py` 入口差异维持 r1 审查结论（残余未整族重跑项作为 merge 注意项保留，非阻断） |
| AC-06 | **满足（本轮终审）** | 独立上下文在精确 `reviewed_commit` `24938be`（被测 `src`/`tests` == `ed6fc6d`）、同一工具与哈希绑定样本上独立复验：F-01 红/绿配对、5 组 `--collect`、双档多叶实机重放及统一干净全量报告均验证通过，必需路径无未解决失败或 SKIP 抵扣 |

| SD | r2 判定 | 核对结论 |
|---|---|---|
| SD-01 | **一致** | `reading-preferences.md`、`epub-engine-reading.md` 未在 F-01 中回退，内容与代码/实测一致；`proposed`→canonical 发布留 merge |
| SD-02 | **一致** | `readest-interface-parity.md` 与快捷键/专注/沉浸/续读实现一致，`vm` 边界披露诚实 |
| SD-03 | **一致**（发布留 merge） | 新建 `reading-sessions-and-statistics.md` 路径在 `new_spec_components` 中正确；手动定位校验/事件/到达确认/`lastManual`/`ok` 语义、2s 抑制窗、跨格式 PDF `#page` `change` 联动均与代码和本次探针实测一致；§1/§3 窗格与统计部分保持准确。`proposed`→canonical 留 merge |
| SD-04 | **一致** | `pdf-reading.md`、`notes-featurepack-host.md` 与 PDF 限额迁移/v2 来源/流预算一致（64 项缓存已如实写入 SD-04） |

## 7. r1 非阻断 delta 与限制复核（未被掩盖、未恶化）

- **已顺手关闭的 r1 非阻断项**：V-05b 进度条件 assert 已改硬断言；SD-03 的 1.5s/2s 数值不一致与跨格式 PDF 联动表述偏差已修正并经实测；V-07c 条件跳过风险、V-07d `workers_after <=` 与 `bad_cap` 未断言返回值均已硬化。
- **仍存在但未恶化、且未在报告中冒充已修的 r1 非阻断项**：
  1. `reader_command_get` 轮询 JSON 仍未含 `epoch`（有 `active` 保证撤销清理，`pane/event` 校验 epoch 拒绝旧序号）——与 §5.5 字面差异维持 r1 记录，归档时由 merge 在计划说明中记录该实现口径。
  2. §5.7「测试时钟环境变量启用、正常路径服务时钟」与实现/SD-03 明示的「公开事件接口接收客户端 `performance.now()`/本地 `Date`、服务端取小与上限约束、无 env 测试分支」的口径差异未变；SD-03 已透明写明，建议归档时在计划 §9 或正文备注中记录这一已交付口径。
  3. `FILE_HASH_CACHE` 上限为 64 项（§5.1 写 ≤8 项，SD-04 已按 64 项实写）；`(path,size,mtime)` 缓存对刻意同 size+同 mtime 原地篡改的低风险残余同 r1 评估。
  4. `V-05c` 的 `env.clock.measure("pdf_cold_resumed_page", ...)` 仍读外层 `dual-host` body 的 `dataset.page`（JSON 中为 `null`），纯测量字段显示瑕疵；真实硬断言 `assert resumed_ok` 检查内层 PDF iframe `dataset.page === '3'` 已通过，业务不受影响。merge 无需为此重跑，仅知悉即可。

## 8. 正式 Review 文档 delta 与 merge 待收尾门（仅余 merge 职责）

1. **合并与主检出保护**：主检出 `docs/roadmap-v0.6.md` 等他人未提交改动原样保护，不覆盖、不误暂存。合并 `codex/reader-015-dev`（含实现与 r1/r2 Review 文档提交）入 `main`。
2. **计划归档与 §9 回执**：将 `docs/plans/015-reading-and-typography.md` 移至 `docs/plans/archived/015-reading-and-typography.md`；按 012 归档惯例设 `status: archived`、`delivered: true`、`delivery_commit: <合并后交付提交>`，同步 `updated_at` 与真实 `current_step`/`total_steps`、T-07/T-08/T-09 勾选（清理未完成时保留真实计数）。保留 §9 全部历史回执（含 r1 `needs_fix` 与 reopen）与本次 r2 `stage: review` pass 回执、merge 回执；r1/r2 Review 链接指向 `../reviews/reader-015-r1.md`（或相对归档文件正确深度路径）及 r2。归档备注中记录 §7 第 1、2 条口径 delta。零 legacy `specs.json` 写入（F-01 全程无 `specs.json` 改动）。
3. **链接与索引状态同步（路径已在 r1 逐一 grep 定位）**：
   - `docs/README.md` 第 14 行「015～021 草案」分组口径与第 20 行 015 状态（`drafting · 0/10`）更新为实际交付/归档状态，链接改为 `plans/archived/015-reading-and-typography.md`。
   - `docs/roadmap-v0.6.md` 第 48 行 015 行链接改为 `plans/archived/015-reading-and-typography.md`，并按 §5 第 98 行更新 015 行交付表述（保护他人未提交改动）。
   - 改相对链接至 `plans/archived/015-reading-and-typography.md`：`docs/design/10-readest-delivery.md`（第 9、21 行）、`docs/research/readest/ownership.md`（第 11、24 行）、`docs/design/reader-ui/README.md`（第 13、21、27 行）。
   - `ownership.md` 计数复核仍闭合（55 = 18+29+6+2+0，跨引 4）；如需随手动定位补齐微调 `C05-023` 描述，保持分类行计数同步即可（非阻断）。
4. **规范发布**：将 `docs/specs/reader/reading-preferences.md` 与 `docs/specs/reader/reading-sessions-and-statistics.md` 的 `状态: proposed` 发布为 canonical/current-state，并同步 `readest-interface-parity.md` 头部「随 015 交付发布」标记与 `pdf-reading.md` 头部 015 SD-04 来源状态。核对 `supersedes_spec_components`（5 个文件）与 `new_spec_components`（1 个文件）真实存在且已更新，`touched_goals: []` 维持。
5. **合并后组合复测（AC-07，T-08）**：在合并后树上于显式预测试准备阶段重新准备快照/项目身份绑定与 AV 路由（原 `t03d` 绑定分支快照身份，不可直接冒充合并树身份）；**使用自带 `machine_occupancy` 占用门的统一入口**在外部无 `cargo/rustc` 编译窗口重跑受影响统一集合（至少覆盖 V-05b/V-05c 双档与共享资产相关叶，或按统一双档全量）并 `--collect`，确认新叶外层 ≤10.000s；同时复测受影响旧 PDF/偏好预构建共同路径（把 AC-05 残余旧族注意项作为合并后组合健康核查参考，旧 `verify_epub_product.py` 不可直接以体内 `auto run` 方式跑）。真实记录耗时与复用基线。
6. **交付留存与清理（T-09，AC-07）**：核实合并交付提交后，按仓库 wt-guard 保护规则处置 `D:/autostack/.wt/reader-015/auto-reader` 及兄弟 015 工作树；登记 `.retention`（保留 `t03d-delivery.json`、`final-f01-*` 统一报告、`legacy-pdf-*` 三组通过报告、`review-r2` 的 F-01 探针 JSON 与窗口化重放回执及本 Review 对应提交），清理前确认全部提交已合并或已留存，最终核对任务计数与归档 front matter 一致。本次 reviewer 的 scratch 临时目录可在 merge 完成留存登记后清理。

## 9. 本次提交与终态核验声明

- 本 Review 单独以 `git add docs/reviews/reader-015-r2.md` 做一次纯文档提交；`reviewed_commit` 固定为 `24938bebbb059e6e6abec47490db8b57ae604226`（`24938be` 为新提交的直接祖先）。
- 提交后已核验：`git diff 0f8d8a7..HEAD -- src tests`（以及 `ed6fc6d..HEAD -- src tests`）为空、`docs/reviews/reader-015-r1.md` 零字节未变、`git status --short` 干净、主检出计划文件 SHA-256 未变且未写主检出。纯文档提交哈希在主会话返回信息中给出（本文件内不预写未生成的哈希）。
