---
plan_id: READER-015
plan_revision: 1
review_scope: final
verdict: needs_fix
reviewed_commit: 0f8d8a758685ea00a96176ce3fe8e47775e733de
reviewed_at: 2026-12-23
---

# READER-015 · 独立终审 r1（final）

- **裁决**：**`needs_fix`**（final review 第 1 轮）。AC-00、AC-01、AC-02、AC-04 证据闭合；AC-05 在已披露的预构建替代范围下成立；**AC-03 未满足**：存在 1 个已实机复现的冻结需求缺陷 **F-01**（双窗格 PDF 侧「手动定位」为静默无效操作且全部测试零覆盖，违反计划 §5 V-05 手动定位要求、§5.5 冻结 UI 与 SD-03 §2 明示行为）。其余 AC 的通过不抵消 F-01，本次不授予 final pass。
- **下一步路由**：主检出计划 `status` 应由主代理置回 **`executing`**，reopen 受影响任务 **T-04**（`dual-host.html` / V-05 / SD-03）及随 `engine-assets` 哈希绑定受影响的统一报告证据，T-06 保持完成但受 F-01 影响的 V-05 证据需重跑更新，**T-07 保持 `[ ]`**（review 未过）；work 在同一工作树修复后回到 `execution_done`，再交独立 review 复验 F-01 与受影响叶。保留既有 unaffected 进度与全部历史回执，不删首轮记录。

## 1. 终审身份、独立性与边界

- **Reviewer 身份**：Kimi Code 独立 reviewer 子代理（Agent 工具派生的全新独立会话；非实现会话、非对实现会话的 resume、非实现会话内自检）。本报告为第 1 轮 final review（`review_scope: final`）。
- **加载的合同与技能**：`auto-plan-review`（`C:/Users/zhaop/.agents/skills/auto-plan-review/SKILL.md`）、`test-discipline.md`（`C:/Users/zhaop/.agents/skills/auto-plan-work/references/test-discipline.md`，2026-11-14 用户裁定）、`verification-contract.md`（`C:/Users/zhaop/.agents/skills/auto-plan-new/references/verification-contract.md`）。技能文件均为本机当前已安装版本（仓库未冻结技能文件哈希，如实记录路径来源）。
- **共享工作树与写入边界**：与实现共用同一提交工作树 `D:/autostack/.wt/reader-015/auto-reader`。review 全程**未修改**任何 `src/`、`tests/`、资产文件或计划文件，未合并分支、未推送远端、未触碰他人进程。唯一写入工作树的文件为本 Review 文档（纯文档提交，见文末提交核验）。
- **工件写入位置**：临时重放与探针全部写入新建目录 `D:/autostack/plan-artifacts/plan-015/review-scratch/` 下全新子目录，未覆盖任何 work 交付回执。按任务书授权在 `runs/unified-vue` 与 `runs/unified-vm` 执行只读 `--collect`：经源码确认 `verify_professional_reading.py:403,486` 的 `--collect` 写的是同目录 `collect-report.json`，**不会改写 `report.json`**；实测两份 `report.json` 运行前后 SHA-256 完全不变（仅同目录 `collect-report.json` 被正常刷新为 PASS）。
- **主检出保护**：主检出 `D:/autostack/auto-reader` 全程只读，未暂存、未提交、未覆盖其中他人的未提交改动（`docs/design/00-intro.md`、`docs/roadmap-v0.6.md`、未跟踪 07～09 设计稿等原样保留）；主检出计划文件 §9 review 回执与状态更新留给主代理统一写。本工作树内同名计划文件是早期分支拷贝，本 Review 也不改动它。
- **reviewed_commit 固定**：`reviewed_commit` 始终为 `0f8d8a758685ea00a96176ce3fe8e47775e733de`（其本身为纯文档提交，仅新增 `docs/reports/reader-015.md`）。本 Review 作为其后的独立纯文档提交落盘，`reviewed_commit` 不变。

## 2. 冻结基线核实（开始前与结束前两次核对）

| 项 | 核实值与结果 |
|---|---|
| 工作树 / 分支 | `D:/autostack/.wt/reader-015/auto-reader`，分支 `codex/reader-015-dev` |
| 精确 `reviewed_commit` / HEAD | `0f8d8a758685ea00a96176ce3fe8e47775e733de`；开始前、所有重放后、提交 Review 前 `git rev-parse HEAD` 均为此值 |
| 被测实现父提交 | `33d9ee4ca19a0f28f0d603c7498b0084bcead703`；`git merge-base --is-ancestor 33d9ee4 HEAD` 为真；`git diff 33d9ee4..0f8d8a7 -- src tests` 为空（亲测复核） |
| `33d9ee4` 相对流水线结束的变化 | 仅 `tests/product/verify_reading_preferences.py` 的 `main_prebuilt` 增加 1 行 `from pathlib import Path`（commit 时间 `10:30:39`）；`master-summary.json` 中 `legacy_prefs` 早期 exit=2 正是该行缺失导致，`runs/prefs-r2/prefs-{vue,vm}/summary.json`（mtime `10:29:34`、`10:30:24`）在该代码状态下 28/28 PASS、exit=0。统一报告使用的 `verify_professional_reading.py`（mtime `10:07`）与 `reading015_harness.py`（mtime `09:42`）此后未变，SHA-256 与当前文件一致 |
| 工作树清洁度 | review 各阶段 `git status --short` 均为空（提交 Review 前干净） |
| `base_branch` / `base_commit` | `base_branch: main`，计划 front matter `base_commit: a882a1728a06a75c6fd1da39be767c05bafceb91`（实施基线）；起草基线为 `ed89488`（已在 §9 work 首条回执说明） |
| 权威批准计划 | 主检出 `D:/autostack/auto-reader/docs/plans/015-reading-and-typography.md`，位于主检出提交 `bd4a517`（`status: execution_done`、T-00～T-06 全 `[x]`、`current_step: 7`、`total_steps: 10`、§5「T-00/T-01 冻结接口、限额与预算」7 项与 §9 各任务回执）；文件 SHA-256 开始前与结束前均为 `bfea88b1465488e70f073d26b59adf4d98b13ee7739060d0e9b7de77b62f8350`（未变） |
| 兄弟仓工作树 | `D:/autostack/.wt/reader-015/auto-notes`：分支 `codex/reader-015-notes-dev` @ `380ee2567b08c214a8f1ab25700442587fae67c9`，工作树干净（Notes 冻结 schema 未改代码）；`D:/autostack/.wt/reader-015/auto-down`：分离头 `7bb7b35c0ddddb01a9e8566d62805ae0239934a7`，工作树干净 |
| 被测源与预构建源一致性 | 快照 `D:/autostack/plan-artifacts/plan-015/ws/t03a` 与工作树 HEAD 的 `src/back`、`src/front` 下 **51 个 `.at`/`.ts` 文件逐字节 SHA-256 一致**（0 mismatch、0 缺失）；预构建后端二进制 mtime `2026-12-23 06:35:48` 晚于所有工作树 `src/back` 的 `.at`/`.rs`/`.toml` 修改时间；前端 Vite 产物与引擎资产在 t03c 显式准备阶段（`10:08:36` 之后）重新生成并绑定哈希 |

## 3. 依赖与交付输入身份（本次亲算 SHA-256 核验）

统一交付清单 `D:/autostack/plan-artifacts/plan-015/t03c-pipeline/builds/t03c-delivery.json`，文件 SHA-256 = `31ce84ae284fefe7d720b1b7f326acfe70e27361a36effc1b9c74d8617da2ab9`（与报告 §1 声明一致，`profile: "dev"`，非 release）。

| 依赖 / 组件 | 身份（版本 / 路径） | SHA-256 核验结果 |
|---|---|---|
| AutoUI / AV 工具 | 012 工具 `C:/Users/zhaop/.codex/worktrees/reader-216/plan-216-artifacts/landing/tool-94fe5f566.exe`；`--version` 输出 `auto-ui-tool 0.1.0` | `1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a`（一致） |
| 预构建 Reader 后端 | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/t03a-bd3be5da-back.exe`（dev/debug 二进制，46,289,408 B） | `96b076560c9f20c8fe69e9a75e09573fcd85c7aee9edd1ea99e6082e7df67e25`（一致） |
| 预构建 Vite UI 清单 | `D:/autostack/plan-artifacts/plan-015/t03c-pipeline/builds/ui-t03c.json`（目录 `ui-t03c`） | 清单 sha `8da2728ee6c501815ffd18463d645291d76cc05d8453c22b1e35457e23e1bf90`（一致）；**104 个产物条目 SHA-256 逐一核对全部匹配（0 不符）** |
| 离线引擎资产清单 | `D:/autostack/plan-artifacts/plan-015/ws/t03a/src/assets/engine-assets/manifest.json` | 清单 sha `8b3d09ea568244319747874e766fee93882b8288d027e5728fded805a493996b`（一致）；**273 个文件在快照与工作树 `src/assets/engine-assets/` 两处逐一核对全部匹配清单**（含 `dual-host.html`、`pdf-host.js`） |
| Notes 服务 | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/notes-owner/package/notes-service.exe`（源 `auto-notes` `70cc02828` / `380ee25`，冻结 `notes.fpack/1`） | `2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd`（一致） |
| Chromium | Playwright Chromium `chrome-1248` `chrome.exe`（路径见 `t03c-delivery.json` `chrome`） | `7f08161bbeb2853ffe1780a9ded4985087f52efb9725d7d8207aabdd42f7cfb9`（一致） |
| 012 固定 Cargo.lock | `D:/autostack/plan-artifacts/plan-012/reader-check-fp021/joint14/rust-workspace/Cargo.lock` | `aeccc068f2a97a1722c95a78f060ec649d222b6973bf9502e01317d3dee19229`（一致） |
| AV 预编译路由 | `t03c-av-all/av-routes-v1.json`（`AUTO_AV_LAZY=0` 加载） | `0dab9e8cbaa399368e2f2742040de8f0a365f1ababc02bc65c619b410ea71f1b`（一致） |
| 测试样本 | `t03c-delivery.json` `fixtures` 21 个样本（64 MiB−1=`67,108,863` B、精确 `67,108,864` B、+1=`67,108,865` B、2048/2049 页、1200 页、TTC 2 字面、WOFF2、坏字体等） | 本次独立计算 **21/21 SHA-256 与清单一致**（`bytes` 三档边界值亦核对一致） |
| 引擎与第三方 | Foliate `3d794195`、PDF.js `6.2.108`、Hayro `0.7.0/t00.1`；vendored `opencc-js` 1.4.2（MIT AND Apache-2.0，tarball `acde2ed4…`）、KaTeX `0.16.47`（MIT）、Prism `1.30.0`（MIT） | `vendor-015.json` 中 **29 个文件哈希全部与工作树文件匹配**，4 份 LICENSE 文件齐备，零外网请求由 V-01c 验证 |
| 预构建环境 / rustc | `ACE_NODE_DESKTOP_ROOT=D:/autostack/plan-artifacts/plan-216/perf-provider`、`ACE_NODE_DESKTOP_PREPARED_RUSTC=rustc 1.98.0 (88d9e12ae 2026-08-18)` | 本次所有重放、`--collect`、`--self-test` 子进程环境均显式注入这两个变量 |
| 测试脚本身份 | `verify_professional_reading.py` sha `3fba13aeaf0d990d1dedd3898eb225a33e71c0d3b2735edd28b32defbd82e350`；`reading015_harness.py` sha `55059711357083227ced543e051343bf13ddd4fd2824e1c4a41c1cd5e3d6584f` | 与两份统一报告顶层及 **44 条叶回执**中的 `script_sha256`/`harness_sha256`/`inputs_sha256` 逐字一致 |

## 4. 可达隐式构建审计与测试纪律（硬门检查）

结论：**本次采用的日常预构建入口不存在可达隐式构建**；release 路径未被用作日常验证。

1. **统一入口 `verify_professional_reading.py`**：
   - 调用链：外层 `main()` → `run_one_outer()` 启动子进程 `python -B -u verify_professional_reading.py ... --case <leaf> --child` → `run_child()` → `CASE_FUNCS[leaf]`（`case_V_05a` 及 `reading015_cases_t02.py`～`t06.py` 的 `T02`～`T06_CASES`）。
   - 全部用例模块 `reading015_cases_t02`～`t06` 内 **0 处 `subprocess`、0 处 `os.system`、0 处 `auto run`/`cargo`/`npm`/`gen-vue`**。`reading015_harness.py` 的 `Popen` 仅启动清单内的预构建后端二进制（`[self.inputs["binary"]["path"]]`）、预构建 AV 工具（`[tool, "--internal-vm-exec-ace", "src/front/app.at"]`）和预构建 Notes 二进制；其余 `subprocess.run` 仅为回收**自身派生**进程树的 `taskkill` 和 runner 外层占用查询用的只读 `powershell Get-CimInstance`。
   - 缓存未命中与错误恢复分支：`Inputs._verify()`（`reading015_harness.py:179-200`）在任何测试动作前校验 `binary/ui/tool/notes/chrome/grant/engine_manifest/fixtures_manifest`、AV 路由 sha、`notes_ui` 三文件、`engine_manifest` 内全部资产文件的 SHA-256；缺失或不符抛 `PrepStale`。后端 6 秒监听超时或子进程提前退出也抛 `PrepStale`（`Backend.__enter__` 第 252 行），子进程映射为 `status="PREP_FAIL"`、错误 `PREP_STALE: ...`、exit=2，**没有任何现场重编译分支**。`--self-test` 第 1 项篡改 `binary.sha256` 实测被拒绝（本次重跑 `tamper_rejected: true`）。
   - AV 路径：`AVSession.__enter__` 明确设置 `AUTO_AV_LAZY="0"`、`AUTO_AV_CACHE_DIR` 与 `AUTO_UI_AV_ROUTES_SHA256`（`reading015_harness.py:574-575`）；找不到对应 `WebView2` 表面目标时停止进程并抛具名 `AssertionError("AV WebView2 surface target not found for ...")`（第 610-612 行），`vm_engine_page`/`vm_open_url` 仅借用预编译书架路由启动后通过 CDP `page.goto` 导航到预构建后端资产 URL，不触发惰性路由编译。
   - 次要硬化建议（非阻断）：`Inputs._verify()` 校验了 `fixtures_manifest`（`fixtures.json`）本身的哈希，未逐项重算 `data["fixtures"]` 内 21 个文件的 sha 字段；本次 reviewer 已独立把这 21 个文件在盘重哈希且全部匹配，建议后续在 `_verify` 中顺手循环调用 `_check_entry` 式核对。
2. **偏好回归 `verify_reading_preferences.py --inputs`**：
   - `--inputs` 走 `main_prebuilt`（`1184-1185` 行分流），不进入默认 `--auto-bin` 分支（默认分支第 255、370、1190 行确有 `auto run` / `verify_epub.py --auto`，本次与 work 正式验收均未走该路径）。
   - `main_prebuilt` 只实例化预构建 `Backend`、`StaticUI`（读预构建 Vite 目录与 gzip 清单，不起 dev server、不构建）以及预构建 `AVSession`（`vm` 走真实 WebView2，`AUTO_AV_LAZY=0`），未调用 `boot_prep`（无 shim 改写、无 `auto run`）。体内唯一 `subprocess` 为 `import_corpus` 调用 Python 确定性书籍语料生成脚本 `gen_product_corpus.py`（生成测试书籍数据文件，非编译宿主工具/代码），以及回收自身进程 `taskkill`。
   - 实测 `runs/prefs-r2/prefs-{vue,vm}/summary.json`：`mode: "prebuilt-inputs"`、`exit: 0`、28 条 `records` 的 `outcome` **全部 `PASS`**（0 非 PASS、0 SKIP/GAP 抵扣；其中 P-01～P-05 子项共 24 条全 PASS，覆盖字号真实行框、4 栏/窄窗降栏、作用域优先级、面板重置、旧值映射、字体全链、图像查看器、输入焦点守卫、双书隔离、主题分层、Notes 降级诚实提示与重排批注身份核验）。
3. **旧 `verify_epub_product.py` 差异与 AC-05 等价覆盖评估**（对应报告 §5 披露）：
   - **不执行旧入口是合规且必然的**：①其 `_boot_app`（`861-906` 行）及 P-12 子腿（`370-372` 行 `verify_epub.py --auto`、P-09 导入腿）在测试体内多次 `auto run`，直接违反 2026-11-14 零隐式构建纪律；②`check_cohort_desk`（`255-289` 行）硬编码要求 `auto --version` 含 `g47d8f7b` 或 `r7-t19-1` 且 `auto-ui` HEAD ∈ `{65bb455, 258bbd5}`，而本计划按 AC-00 冻结的 012 工具 `--version` 为 `auto-ui-tool 0.1.0`，运行旧 desk 门必判红；③脚本在 `vm` 分支对 `P-07.search-jump`、`P-05.visit-ui`、`P-06.ui-restore`、`P-09.engine-bounds`、`P-11`、`P-03.hideshow` 显式写死记录 `GAP`（如 `1818-1820`、`2162-2164` 行），而 `aggregate()` 规定任何 `GAP` 必使 exit 非零。即旧脚本在纪律内与当前冻结 cohort 下**结构上不可能 exit=0**。work 如实披露而未伪报旧入口 exit=0，处理正确。
   - **预构建替代覆盖映射**：P-01 启动/cohort → `t03c-delivery.json` 全哈希绑定 + 全部 22 叶预构建启动；P-02 导入/目录/图/脚注/重开 → `verify_epub.py` 预构建 22/22 + V-01～V-03；P-03 字号/栏宽/重排重选 → prefs `--inputs` P-01/P-04 腿 + V-01a/V-02a；P-04 第 2 处重复句批注与锚核验 → V-02a（原文 quote/CFI/occurrence=2、冷重启）+ prefs `--inputs` `P-05.ann-identity-across-reflow`；P-06/P-08 的部分锚与变异拒绝 → V-02c（伪造 quote/CFI 拒绝）、V-08c（坏会话/坏 sidecar 拒绝）、V-07d（JSON 导出回导）；PDF 与跨格式互操作 → 旧 PDF 23/23（含 `exchange`、`highlights`、`D-04-formats`、`D-05`）。015 在 `library.at` 的 diff 集中于字体导入、PDF 30→64 MiB 分流与窗格/会话辅助函数，未改 EPUB 搜索、导出或 v1 本地批注存储实现；`reading_page.at` 对这些 handler 的改动是把 `resp.find("\"ok\":true")` 修正为 `unwrap_resp(resp).find("\"ok\":true")`。
   - **残余限制（如实记录，留 merge 注意）**：007 的 `P-05.v1-compat` 全量 UI 迁移腿、`P-07` 搜索跳转→Markdown 导出整族、`P-08.mutation-matrix` 全 EPUB 变异矩阵、`P-10` 写失败/只读目录恢复族**未以预构建形态整族重跑**。鉴于旧入口违反测试纪律且锁死历史 cohort，且 015 未改其后端实现并有上述交叉证据支撑，本次认定预构建覆盖**足以支撑 AC-05 的回归判定**；merge 后组合复测（AC-07）应在合并树上继续以合规预构建方式覆盖受影响共同路径，不得把旧脚本临时改两行了事。
4. **Debug/incremental 与资源占用门**：
   - `t03c-delivery.json` `profile` 为 `dev`，cargo 离线 dev 编译绑定 012 Cargo.lock（`cargo_dev` 31.018s 显式准备），Vite 为 dev bundle；日常验证未使用 `--release`。
   - runner 统一全量模式在启动叶前调用 `machine_occupancy()` 检查外部 `cargo.exe`/`rustc.exe` 并等待；记录到 work 的统一运行 `resource_wait_s` 分别为 `128.442s`（vue）与 `97.529s`（vm），均与测试墙钟分开记账（`total_run_and_collect_wall_s` 81.923s / 117.951s 不含该等待）。注意 `verify_professional_reading.py:499` 的统一占用等待上限写的是 240s、每步 sleep 30s，比测试纪律「≤60s 有界等待并保持可见」的单次间隔更长（本次 reviewer 自跑的统一子进程外的逐叶重放自行采用 ≤60s 有界检查；work 统一报告回执显示已按 30s 间隔记录等待，未隐瞒外部负载）。列为非阻断观察项。

## 5. ≤10 秒纪律、统一回执与脚本级检查核验

### 5.1 统一报告逐项核对（复用 work 证据，已做结构/哈希/时间只读复核）

- 新增叶总数与父组映射：**22 叶/profile**，分组计数为 V-01 **3**（a/b/c）、V-02 **3**、V-03 **2**（a/b）、V-04 **2**（a/b）、V-05 **3**（a/b/c）、V-06 **2**（a/b）、V-07 **4**（a/b/c/d）、V-08 **3**（a/b/c），合计 3+3+2+2+3+2+4+3 = **22**。两份统一报告均 `status: PASS`、`problems: []`、8 个 `parents` 全部 `PASS`、22 叶 `status: PASS` 且 `exit: 0`、`timing_overrun: false`、0 个 `NOT_RUN`/`PREP_FAIL`/`SKIP` 抵扣。
- 每叶 `phases` 均含 `setup_s`、`body_s`、`cleanup_s`（另含 `cleanup_step_s` 明细）。最大外层秒数：`vue` V-07a **6.949794s**，`vm` V-07b **7.693282s**，全部严格 ≤10.000s。
- 两份统一报告顶层 `script_sha256`/`harness_sha256`/`inputs_sha256` 与当前工作树 runner、`reading015_harness.py`、`t03c-delivery.json` 实际 SHA-256 完全一致，且 44 行回执逐行一致；每行回执的 `log_sha256`、`child_sha256` 亦经 `--collect` 实算通过。
- 复用报告身份（开始前与本次 `--collect` 后 SHA-256 相同）：
  - `unified-vue/report.json` sha256 `3a5beeadb936a0b8bc8600c3e4d0f97bb30ba6e59816f29f5261272caa762fa6`；`resource_wait_s=128.442`、`occupancy_at_end.count=0`。
  - `unified-vm/report.json` sha256 `49951f33bce1bf40848682bf2799f3480062eeac2f7d77878579ad6ca242563f`；`resource_wait_s=97.529`、`occupancy_at_end.count=0`。

### 5.2 本次 reviewer 亲自重跑的结果（非复用）

机器占用检查：统一审计时 `psutil` 实测 CPU `58.1%`、外部 `cargo.exe`/`rustc.exe` 为 **0**；观察到 1 个他人运行中的 `auto.exe run -r av`（PID `63296`，`D:\autostack\auto-man\target\debug\auto.exe run -r av`），它不是编译进程且当时 CPU <85%，未触碰、未停止，如实记录。`--collect` 前 CPU `33.1%`、cargo/rustc 为 0；各次重放叶前 CPU `23.0%～58%`（均 <85%）、cargo/rustc 为 0，有界占用等待仅采样本身约 `0.3s`（后两叶为 `0.0s`）。重放均在全新 `review-scratch` 子目录串行执行，外层 Python 计时器包住 runner 子进程（超时 30s 则 `taskkill /PID <pid> /T /F` 回收自有进程树），全部正常退出无超时强杀，结束后无遗留 reviewer 派生进程。

| 本次实际运行项 | 实测墙钟 / 秒 | exit | 结果与说明 |
|---|---:|---:|---|
| `verify_professional_reading.py --profile vue --inputs <t03c> --out-dir <runs/unified-vue> --collect` | 0.282297 | 0 | `collect vue PASS problems=0`；`collect-report.json` status `PASS`、`problems=[]`；原 `report.json` sha 不变 |
| 同上 `--profile vm` `--collect`（`runs/unified-vm`） | 0.253876 | 0 | `collect vm PASS problems=0`；原 `report.json` sha 不变 |
| `--list`（发现） | 0.236714 | 0 | 输出 22 行叶定义（work `master-summary` 复用值为 0.276783s，本次为 0.236714s） |
| `--self-test --out-dir review-scratch/self-test-r1-1797993239` | 外层 0.436322 | 0 | `status: PASS`，5 项反例检查全 `true`（work `master-summary` 复用值为 0.5618s） |

本次实际重放的 9 个代表叶（每行独立全新 `--out-dir`，完整路径见 `review-scratch/replay-results-r1.json` 与 `replay-extra-results-r1.json`；外层秒数为 reviewer 外层计时器包裹 runner 进程的真实墙钟）：

| New case ID | Profile | 行为与 oracle（本次验证点） | Reviewer 实测外层秒数 | Runner 回执秒数（setup/body/cleanup） | 本次结果 / ≤10s 门 |
|---|---|---|---:|---|---|
| V-01b | vue | TTC 2 字面提取独立 TTF、WOFF2 导入与 MIME、坏字体拒绝、字体加载与删除回退提示 | **3.592130** | 3.352050（1.804030 / 0.495935 / 0.245800） | PASS / ≤10s |
| V-04b | vue | 专注 4 源互斥 `activeTimers≤1`、TTS/hidden 停表、沉浸空字段、撤销 `active:false` 清理、续读与删书不循环 | **5.223406** | 4.976859（0.956362 / 3.141537 / 0.293300） | PASS / ≤10s |
| V-07a | vue | 路径导入 64 MiB−1/64 MiB/64 MiB+1、上传票据三档、非 PDF 30 MiB `too_large`、零脏书、原件哈希不变 | **6.156165** | 5.913723（0.201562 / 5.119698 / 0.005900） | PASS / ≤10s |
| V-07d | vue | 跨页 JSON 导出/回导/错改拒绝、Notes 改文 source 不变、草稿保留、worker 1→0、冷重启 v2 复核 | **3.140069** | 2.887502（1.230543 / 1.074553 / 0.004700） | PASS / ≤10s（`workers_after=0`） |
| V-08c | vue | 坏 keybindings 回退、错会话拒绝、404 资产、删字体可见警告与回退、坏 PDF sidecar 字节保留且禁书签 | **3.003409** | 2.780162（0.147887 / 1.828650 / 0.215800） | PASS / ≤10s |
| V-02a | vm | 简繁显示变体下第 2 处重复句原文字串/CFI/occurrence=2 高亮、冷重启读回、服务端原文未改（真实 WebView2） | **7.531648** | 7.253628（4.504894 / 1.776083 / 0.277600） | PASS / ≤10s |
| V-05b | vm | 双 EPUB 窗格真实正文隔离、草稿独立、焦点切活动窗格、显式联动单轮 `rounds=1` 无回声、480 窄屏切书 | **6.073690** | 5.822823（0.189133 / 4.653095 / 0.327900） | PASS / ≤10s |
| V-05c | vm | EPUB+PDF 跨格式窗格隔离、旧 `event_seq`/epoch/旧会话拒绝、旧表面 `active:false` 自清理、PDF 冷恢复第 2 页 | **6.269764** | 6.015493（0.161574 / 4.940591 / 0.293200） | PASS / ≤10s |
| V-07c | vm | v1 页锚不变、跨页真实鼠标拖选存 Notes 单条 v2、错第二页/伪造 quote 拒绝、混扫描页 `no_text`、页序 `page_order` | **6.236362** | 5.991842（0.707993 / 4.404888 / 0.286700） | PASS / ≤10s |

合计：9/9 实机重放 PASS，外层最大 **7.531648s**（vm V-02a），9 叶外层墙钟求和 `47.226643s`（两段重放脚本 Bash 工具总墙钟分别为 `43.461s` 和 `6.933s`，含 Python 启动与结果写盘）。

### 5.3 测试纪律指定模块会话表（区分本次实测与复用）

说明：本表列 reviewer 本次实际执行的范围；未在 review 会话中执行的模块标注「未执行（复用见 §5.4）」，绝不拿复用 union 总数冒充本次模块时间。`--collect`/`--list`/`--self-test` 的内部 setup/cleanup 未单独打点，显式标 `未观测`。

| Test module / actual scope | Result and executed/excluded counts | Preparation/build | Discovery | Tests | Cleanup | Total wall time |
|---|---|---:|---:|---:|---:|---:|
| 统一 22 叶 `--collect`（`unified-vue`） | 校验 22 回执全 PASS / 排除 0，problems=[] | 0（预构建） | 未观测（含于总墙钟） | 0（未跑测试体） | 未观测 | 0.282297（进程总墙钟） |
| 统一 22 叶 `--collect`（`unified-vm`） | 校验 22 回执全 PASS / 排除 0，problems=[] | 0（预构建） | 未观测（含于总墙钟） | 0（未跑测试体） | 未观测 | 0.253876（进程总墙钟） |
| 发现 `--list` | 22 叶输出 / 排除 0 | 0 | 0.236714 | 0 | 0 | 0.236714 |
| `--self-test`（5 项合成反例） | PASS 5 / 失败 0（exit=0） | 0 | 未观测 | 未观测（含于总墙钟） | 未观测 | 0.436322（外层总墙钟） |
| 新叶单叶 `--case` 重放 `vue`（5 叶：V-01b、V-04b、V-07a、V-07d、V-08c） | PASS 5 / 执行 5 / 排除 0，FAIL 0、NOT_RUN 0 | 0（预构建复用，体内 0 构建） | 未单独计时（含于外层） | setup+body 子进程回执求和 16.000757 | 回执 cleanup 求和 0.765500 | 逐叶外层墙钟求和 21.115179（含子进程启动与回收包装） |
| 新叶单叶 `--case` 重放 `vm`（4 叶：V-02a、V-05b、V-05c、V-07c） | PASS 4 / 执行 4 / 排除 0，FAIL 0、NOT_RUN 0 | 0（预构建复用，体内 0 构建） | 未单独计时（含于外层） | setup+body 子进程回执求和 21.338251 | 回执 cleanup 求和 1.185400 | 逐叶外层墙钟求和 26.111464（含子进程启动与回收包装） |
| `manualLocate` 只读诊断探针（非验收叶，2 次尝试） | 第 1 次探针脚本失败（探针自身问题，见注），第 2 次成功复现 F-01 | 0（用预构建后端与预构建资产） | 不适用 | 不适用 | 第 1 次 `finally` 回收自有浏览器/后端，无残留 | 第 1 次约 32.33s（Playwright 默认 30s 等待隐藏输入 `#locateCh` 超时）；第 2 次脚本总墙钟 5.397s |

- 诚实留痕说明（测试纪律要求不省略失败/慢尝试）：`manualLocate` 探针第 1 次尝试对默认 `display:none` 的定位条内输入框直接 `.fill()`，Playwright 等待可见性满默认 30s 超时（工具实测总墙钟 32.33s），异常经 `finally` 清理自有浏览器与后端后抛出；第 2 次先将定位条置为产品显示态（`display:flex`）再点击真实 `[data-dual-manual]` 按钮，5.397s 内完成并得到 F-01 结论。两次均为 reviewer 自写的诊断脚本，未改动仓内测试或产品文件。
- 另：`--self-test` 内合成回执叶 `seconds=0.5` 与 `10.001` 均为人工构造用于验证门灵敏度的假数据，非真实测试执行耗时；其门拒绝行为（`10.001` 判红）已实测 `true`。

### 5.4 复用的 work 交付证据汇总（本次未整组重跑，仅做只读核验与上述抽叶重放）

- **22 叶双档全量**：`unified-vue` 22/22 PASS（setup 求和 22.944s、body 33.097s、cleanup 6.203s，叶回执 `seconds` 求和 81.783s，`total_run_and_collect_wall_s=81.923175s`，另有占用等待 `128.442s`）；`unified-vm` 22/22 PASS（setup 55.741s、body 45.525s、cleanup 3.980s，叶回执 `seconds` 求和 117.833s，`total_run_and_collect_wall_s=117.950557s`，占用等待 `97.529s`）。逐叶秒数与 §3.4 报告表一致（vue 范围 1.083524～6.949794s，vm 范围 0.888209～7.693282s）。
- **旧 PDF 23 例**（`runs/legacy-pdf/{service,vue,vm}/report.json`）：复用状态均 `PASS`、`problems=[]`；service 11/11（最大 4.877446s）、vue 7/7（最大 5.345975s）、vm 5/5（最大 `revisit` 8.899430s），均 ≤10s；`master-summary.json` 记录三组 `--collect` exit 均 0。本次抽查确认三组报告文件内 23 条 `status` 均为 `PASS`。
- **预构建偏好 `--inputs`**：`runs/prefs-r2/prefs-vue/summary.json` 与 `prefs-vm/summary.json` 各 28/28 PASS、`exit=0`、非 PASS 计数 0；复用报告给出的模块墙钟为 `47.720s`（vue）/ `50.580s`（vm）。这是既有正式偏好脚本（22 条新键兼容回归），按纪律适用旧用例原尺度，非本计划新增叶；其中单腿记录最长 `P-02.scope-priority` 5.84s（vue），均未见超 10s 的单条记录（记录含 `secs` 字段）。
- **预构建 `verify_epub.py`（非 `--auto`）**：`runs/verify-epub/summary.json` 与 `master-summary.json` 记录 `exit=0`、用时 `0.288s`、`PASS=22 FAIL=0`（E-01 装载/toc/正文/图片、E-02 进度保存与锚读回、重复与强制导入、E-04 超限拒绝、E-05 坏包拒绝）。

## 6. AC-00～AC-05 与 SD-01～SD-04 证据映射

| AC | 判定（本次终审） | 代码路径与关键断言 / 本次与复用证据 |
|---|---|---|
| AC-00 | **满足**（附 3 处冻结表述 delta，见 §7，非独立阻断） | `base_commit: a882a17` 与分支祖先一致；`t03c-delivery.json` 全输入哈希绑定（工具/二进制/UI/Notes/Chrome/Cargo.lock/21 样本实测匹配）；51 个源文件快照与工作树逐字一致；冻结限额 `67,108,864` B / `2048` 页、非 PDF `31,457,280` B、流 8 MiB / 128 MiB（`engine.rs:26-27` 与常量核实 `8*1024*1024`、`128*1024*1024`、`64*1024`）。图 16/图 23 PNG 存在且图册 `index.html`、`README.md`、`plan-prompts.json` 登记一致；图 23 如实标明为 HTML/CSS 原型经 Chromium 渲染、非 imagegen（图册 README 第 35 行与 prompts 键一致），计划 §5 亦如实披露。Notes 仓零改动、冻结二进制接受 v2。T-00 探针证据 `plan-015/t00/` 由计划 §9 与报告引用（本次未重跑 T-00 探针，复用其已落盘结论并独立核对了冻结二进制哈希与当前 v2 `capture`/`verify` 代码路径） |
| AC-01 | **满足** | `prefsCss` 真移除：`engine-adapter.js:926-932` 仅当 `override_font`/`override_layout` 为真才输出对应规则；`sectionTextCache` 为按 `book` 的 `WeakMap`（`114-118`）；`ov.__show`（`828,850`）；TTC 提取重建表偏移、`head` 清零重算表校验和及 `0xB1B0AFBA` 整文件调整值（`engine.rs:888-921`），符合 OpenType 规范；`reader-transform.js:204-236` 只改 `Text.data`、歧义先返回 `ambiguous_mapping` 不执行回调、原文窗口计算并 `finally` 精确恢复显示文本。V-01～V-03 共 8 叶双档 PASS（最大 vue 4.601s / vm 6.628s）；本次实机重放 `vue V-01b`（3.592s）与 `vm V-02a`（7.532s）均 PASS。断言为真实计算样式、fontTools 解析、服务端批注读回与冷重启，非自证 |
| AC-02 | **满足**（`vm` UI 腿边界已披露） | `reading_focus.at:148-214` 冲突 `binding_conflict` 零写入、`replace=true` 交换保留 8 键无重复组合、全量/单项还原与损坏回退；`reader-focus.js:25` IME `isComposing`/`keyCode==229` 守卫与 `reader-focus.js:386-387` 计算方向判定；`pdf-host.js:3` 直接 import 同一 `resolveKeyAction`；专注单计时器、TTS/hidden 停表、沉浸 `[data-ar-clock]`/`[data-ar-battery]` 留空经 V-04a/b 断言。`reading_page.at` 偏好/字体 POST handler 统一 `unwrap_resp(resp).find("\"ok\":true")`（含 5363、5424、5496、5523、5680、5705、5715 等处，grep 核实无残留未解包同类判定）。`vm` 档 V-04b 不跑书架续读 UI 与设置页 UI（`/settings` 不在 AV 预编译表），该边界在 SD-02 与报告如实写明；`vue` 档实测续读自动打开、实删书清空记录留书架不循环（本次重放 `vue V-04b` 5.223s PASS） |
| AC-03 | **不满足（`needs_fix`）** | 已通过部分：`reading_panes.at` 的 epoch 递增、`same_book_writable`（211-216 行）、`stale_session_or_seq`（351-360 行）、旧会话 `reader_session_forget` 后 `active:false` 自清理；`reading_stats.at` 去重（197-199）、`min(mono, wall, 30000)`（211-212）、跨午夜切分（218-221）、全局单活动会话（269-271）、`confirm=true` 清除只写 `reading-stats.json` 不碰书/进度/笔记（356-405）。V-06a/b 双档 PASS，V-05a/b/c 双档 PASS；本次重放 `vm V-05b`（6.074s）、`vm V-05c`（6.270s）PASS。**阻断缺口 F-01**：`dual-host.html` `manualLocate` 的 PDF 分支实测静默无效且无测试覆盖（见 §8），违反 §5 V-05「无法恢复的一侧支持手动定位」与 SD-03 §2 |
| AC-04 | **满足**（附非阻断断言硬化建议） | `engine.rs` `MAX_BYTES` 64 MiB、`MAX_PAGES` 2048；v2 `check_segment_order` 限 2..16 且严格递增（569-578）、逐段 `check_range`（旋转/区间逐字 quote ≤256B/前后文/重叠出现序/首末字几何，305-365 行）+ `f/l` 坐标复核（636 行）+ `b`/`h` 与 `actual_sha` 绑定（624-629 行）+ 合并 quote `\n` 连接 ≤256B（581-587 行）+ `value` ≤1024B（609,617,642 行）；`pdf.at:220-228` `pdf_source_ok` 复核 `quote`/`chapter`；`sharedio.at:273-291` 与 `api.at:834-860` 两条写入面都强制走核验，非 PDF 书拒绝 PDF locator。限额三处一致：`library.at:760`（路径导入 PDF 分流在通用 30 MiB 前）、`uploads.at:45-47,261-263`（票据 `begin` 与 raw 上限按 `.pdf` 扩展名）、`engine.rs:26`（`pdf_import` 在 `mkdirs` 前先 `inspect` 拒绝，不产生部分受管目录）。`rangeChunkSize: 1048576`（`pdf-host.js:1167`）。V-07a～d 双档 PASS（预算实测：首屏 vue 0.8907s / vm 0.3176s ≤6s，后端 RSS 增量 12.96 / 16.49 MiB ≤256 MiB）；本次重放 `vue V-07a`（6.156s）、`vue V-07d`（3.140s，`workers_after=0`）、`vm V-07c`（6.236s）全 PASS；旧 PDF 23 例 PASS（复用） |
| AC-05 | **满足**（在已披露预构建替代范围内，附残余限制） | V-08a/b/c 双档 PASS（本次重放 `vue V-08c` 3.003s PASS）；V-08b 双档回执测量均含 `w08_pass: 6, distinct: 44`、`ime: true`、对话框 `role=dialog`/`aria-label` 非空/焦点进入/按钮具名/480 宽适配。`009-current-triage.json` 与 `009-reparent-triage.json` 闭合：7 家族行计数 `26+1+3+4+5+2+2=43`，`w08_controls` 5 叶 + `W-08.ime-composition` = 6 个 `pass_current_measured_015`，其余 38 叶全部 `owner_retained_no_new_pass_claim`（未虚报新 PASS），`s11_selection` dark 2 叶与 `theme_chain` 重叠，名义唯一 41 + 3 兄弟 = 44 独立叶。未覆盖设备范围（Linux/移动、墨水屏实体刷新、手柄/翻页器、TTS 引擎本体、跨设备统计、系统全局快捷键）在报告 §6 如实列出。旧版回归：PDF 23/23、prefs `--inputs` 28/28×2、预构建 `verify_epub.py` 22/22 均 PASS；旧 `verify_epub_product.py` 替代评估见 §4.3，残余未重跑族已记录 |
| AC-06 | **本次未通过（needs_fix）** | 独立上下文已在精确 `reviewed_commit`、同一工具与 SHA-256 绑定样本上完成审计与 9 叶实机重放；F-01 属于 AC-03 必需路径上的真实功能缺陷，按纪律不能以部分通过替代 final pass |
| AC-07 | 待 merge（本次不判） | 见 §10 merge 待收尾门 |

| SD | 判定 | 与批准计划增量表、实际行为的一致性 |
|---|---|---|
| SD-01 | 一致（发布状态待 merge） | `reading-preferences.md`、`epub-engine-reading.md` 均已更新，覆盖 30 键、TTC 提取为独立 TTF 与 OpenType 校验和、WOFF2、`prefsCss` 真移除、显示变体只改 `Text.data` 与同步窗口原文映射/歧义拒绝、`sectionTextCache` WeakMap、`ov.__show`、`unwrap_resp` 修复说明及 vendored 版本/许可/替换边界，与代码和实测一致。front matter `supersedes_spec_components` 前两项路径正确且存在。两文件 `状态` 字段当前标 `proposed`（写明「随 015 merge 发布为 canonical」），发布动作留 merge |
| SD-02 | 一致 | `readest-interface-parity.md` 新增 SD-02 子集表，明确 `source` 取值、冲突交换、共享动作表、RTL 方向键、互斥单计时器、TTS/hidden、留空字段、续读与书删除行为及 `vue`/`vm` UI 腿覆盖边界；与 `reading_focus.at`、`reader-focus.js`、`settings.at` 及 V-04/V-02c 实测一致。未把平台专属行或整行 C02 标为全完成 |
| SD-03 | **不一致（随 F-01 需修订）** | 新建文件 `docs/specs/reader/reading-sessions-and-statistics.md` 存在且列入 `new_spec_components`（路径正确）。§1 窗格会话与 §3 统计主体和代码一致；但 §2 第 34 行声称点击「手动定位」会把活动窗格跳至目标章节/页，PDF 分支实测不跳转却隐藏提示条（F-01）。另 §2 写「目标窗格 `suppressUntil` 抑制窗口（1.5s）」而 `dual-host.html:187` 实际为 `Date.now() + 2000`（2.0s）；§2 写「跨格式时目标窗格自行取真实页」而 `dual-host.html` 联动只在 EPUB 分支 `readChildPos` 对目标 `__reader` 调 `goTo`，目标为 PDF 窗格（无 `__reader`）时不会跳转。`状态: proposed` 待 merge 发布为 canonical |
| SD-04 | 一致 | `pdf-reading.md`（限额迁移表含 16 MiB/512 页与 4 MiB 流旧阈值的上下对照迁移、64 项哈希缓存说明、8/128 MiB 流上限、画布预算分离、v2 结构与 1024B/256B/2..16 约束、逐段 `check_range` 与 `pdf_source_ok`/`sharedio` 复核）与 `engine.rs`、`pdf.at`、`sharedio.at`、`pdf-host.js`、`tests/pdf_workspace.py`、`service.py` 的实测迁移一致。`notes-featurepack-host.md` 新增 v2 段与 `api.at`/`sharedio.at` 信封一致。两点微小差异见 §7（`pdf-reading.md` 表头行未加 015 标识、文件哈希缓存 64 项 vs §5.1 的 ≤8 项已在 SD-04 中按实际写为 64 项） |

front matter 其他字段核对：`touched_goals: []` 与当前 v0.6 计划族（010、012、016～021）的惯例一致（`first-real-release` 属旧 `archive/` 时代 goal）；未发现对 `specs.json` 的任何写入（无 legacy `specs.json` 违规）。

## 7. 代码与不变量深查记录（含非阻断发现、缓存风险与规范 delta）

以下各项本次均核实，除明确标注为阻断的 F-01（单列 §8）外，均**不单独构成 needs_fix**，但应如实留给修复/merge 对齐：

1. **轮询响应 `epoch` 字段与冻结表 §5.5 的差异**：§5.5 写「引擎面轮询响应增加 `active`…和 `epoch`」，但 `library.at` 的 `reader_command_get` 实际返回 `{ok, seq, active, cmds}`（`active` 由 `reader_session_get(session_id).found` 决定，会话撤销即 `false` 且 `cmds:[]`），未输出 `epoch`。由于旧会话重开/关闭时后端先 `reader_session_forget(prev_sid)`，旧表面立即收到 `active:false` 并 `dispose`，且服务端 `/pane/event` 严格校验当前 `epoch` 拒绝 `stale_session_or_seq`，旧回执写不入（V-05a、V-05c、V-04b 均实测通过）。属冻结接口文本与实现的轻量 delta，建议 work 修 F-01 时在轮询 JSON 中顺手补 `epoch` 或在归档计划说明中以 `active`+事件 epoch 校验为准记录。
2. **哈希缓存容量与 `(path, size, mtime)` 键风险**（任务书要求专项评估）：
   - 计划 §5.1 写哈希缓存「≤8 项」，`engine.rs:452` 与 SD-04 实际均为 **64 项**（`open_doc_cached` 为 2 项 LRU，二者不同缓存，SD-04 已按 64 项如实记录）。
   - 误判风险评估：`FILE_HASH_CACHE` 命中条件是 `cp == path && cs == size && cm == mtime`（`engine.rs:440-444`），若外部对受管 `original.pdf` **原地覆写相同字节数并人为伪造完全相同的 mtime（`SystemTime` 精度内相等）**，缓存命中期间会直接返回旧 digest 匹配结果而不重读文件。正常文件复制/写入会改变 mtime（Windows NTFS mtime 为高分辨率时间戳），且受管路径 `pdf_dir(source)/original.pdf` 按内容哈希寻址、`pdf_import` 只在文件不存在时拷贝、之后只读，正常业务流程不会原地改同一文件。结论：残余风险限于本地恶意/异常外部进程刻意保持 size+mtime 原地篡改受管文件的场景，风险低；非阻断，merge 后若提高威胁模型可在缓存值中附加文件头/尾抽样哈希或租约代次。
3. **统计时钟与 §5.7 冻结句的表述差异**：§5.7 写「测试时钟仅在隔离测试服务进程显式设置环境变量时启用，正常路径用服务时钟」。实现与 SD-03 §3（52-54 行）实际为：公开 `POST /api/reader/stats/event` 始终接收调用方给的 `(day, mod_ms, mono_ms)`；正常路径浏览器/宿主传 `performance.now()`（客户端单调时钟）与本地 `Date` 拆出的 `day/mod_ms`，服务端做 `min(mono_delta, wall_elapsed, 30000)` 与负单调拒绝；测试（V-06a）在私有隔离后端进程上通过同一公开接口传受控时钟值，服务内无环境变量测试分支。这不影响 AC-03 的逐事件对拍、去重与单活动会话正确性（本次审查代码与 V-06a 回执一致），SD-03 也已透明写明，但**与 §5.7 冻结句字面不同**。处理建议：归档时由 merge 在计划 §5.7/§9 注明该实现口径替代原环境变量时钟设想（属于文档 delta 记录，不要求推翻已验证的客户端单调心跳实现）；若团队认为 §5.7 字面必须严格执行，则应走计划 revision 而非静默忽略。本次将其作为已披露的冻结 delta 记录，不单独判阻断。
4. **跨格式联动表述超出代码**：`dual-host.html` `readChildPos` 中 PDF 分支（160-169 行）只更新 `p.page`/`posLabel`，不做 `link` 联动；EPUB 分支（180-193 行）触发联动时目标若是 PDF 窗格，`frames[other].contentWindow.__reader` 不存在（PDF 宿主只暴露模块内状态），`if (rr && rr.view)` 跳过。即显式联动实际支持 EPUB→EPUB 目标，SD-03「跨格式时目标窗格自行取真实页」不准确。计划 §5 表格把「跨格式 EPUB/PDF」标注为「额外验证项」，AC-03 必需项是双书隔离、联动一轮无回声与附 EPUB/PDF 对照（已由 V-05b/V-05c 覆盖且本次 `vm` 重放通过），故此处按**规范表述越界**处理：随 F-01 修订 SD-03 该句（写明联动建议作用于 EPUB 目标章节，跨格式 PDF 侧手动/独立导航）或在修复中补齐跨格式导航，不能保留虚报表述。
5. **测试断言硬化建议（非阻断，实测值已证明本次行为）**：
   - `V-05b` 第 186 行把进度 `chapter_number==2/1` 断言包在 `if isinstance(ga, dict) and ga.get("ok") is not False and ga.get("chapter_number") is not None:` 条件内，且 `link_single_round` 断言直接检查了 `rounds==1`、`p1sec` 与关联动后 `offSec`，未把 `p2sec == target` 写成硬断言；不过本次回执测量明确记录 `{"rounds": 1, "p1sec": 1, "p2sec": 1}` 且 `cur=0`（目标确为 1），实际联动已发生。建议去掉条件包装、直接断言 `p2sec == target`。
   - `V-05c` 第 277 行 `measure("pdf_cold_resumed_page", ...)` 读的是外层 `dual-host` 的 `document.body.dataset.page`（回执显示 `null`），而真实硬断言 `assert resumed_ok`（第 276 行）检查的是内层 PDF iframe `document.body.dataset.page === '2'`——业务断言是真的，只是测量字段取错对象，建议改记内层页码。
   - `V-07d` 第 464 行 `assert workers_after <= workers_before` 偏弱（若 worker 未减少，`workers_after` 初值等于 `workers_before` 也会过）；实测所有回执（含本次重放）均为 `workers_before=1, workers_after=0`，建议改为 `workers_before >= 1 and workers_after < workers_before`（或 `== 0`）。同叶第 419-423 行 `bad_cap`（错 quote `capture`）未直接断言 `bad_cap.get("ok") is False`（只断言草稿未丢）；后端 `api.at:835` 已强制 `pdf_source_ok` 拒绝 quote 不符，业务安全成立，建议补 `assert bad_cap.get("ok") is not True`。
   - `V-07c` 第 319-344 行的 `import-shared` 伪造 quote 拒绝测试包在 `if export.get("path") ...: if payload_items:` 条件块内，可能静默跳过；本次核对其条件前置的 `export-v2` 实际生成了导出文件（V-07d 同导出接口断言了 `shared_notes_status == "ok"` 且路径存在并回导成功），且 `sharedio.at:734` 强制 `sh_check_source` 逐条核验，建议将条件块改为硬断言 `payload_items` 非空后执行拒绝断言。

## 8. 阻断发现包（Finding F-01）

- **ID / 严重度 / 路由**：`F-01` · **severity: major（阻断 final pass）** · 影响 **AC-03 / T-04（V-05、SD-03）**。
- **违反的准则 / 不变量**：
  - 批准计划 §5（主检出 `015-reading-and-typography.md` 第 49 行）：「V-05 在窄屏切换两本书，**无法恢复的一侧支持手动定位**。」
  - 批准计划 §5.5 冻结接口（第 107 行）：双书模式窄屏/不可用位置需有「位置未找到/手动定位」可用路径。
  - 交付规范 SD-03 `docs/specs/reader/reading-sessions-and-statistics.md` §2（第 34 行）：「点击『手动定位』将活动窗格跳至用户输入的目标章节/页（目标窗格重新取真实位置，不盲信旧偏移）。」
  - 任务书代码审查要求核对 `dual-host.html` 的「手动定位」与防假断言纪律；现有 V-05b/V-05c 回执 PASS 未覆盖该按钮，属于必需交互的测试 oracle 缺口（不可由其他断言通过推定手动定位可用）。
- **基线与输入**：
  - 工作树 `D:/autostack/.wt/reader-015/auto-reader` @ `0f8d8a758685ea00a96176ce3fe8e47775e733de`（代码与 `33d9ee4` 相同）。
  - 预构建清单 `D:/autostack/plan-artifacts/plan-015/t03c-pipeline/builds/t03c-delivery.json`（sha `31ce84ae284fefe7d720b1b7f326acfe70e27361a36effc1b9c74d8617da2ab9`），后端 `t03a-bd3be5da-back.exe`（sha `96b07656…`），引擎资产 `ws/t03a/src/assets/engine-assets`（`dual-host.html` 与 `pdf-host.js` 均与工作树 `manifest.json` SHA-256 一致），Chromium `chrome-1248`。
- **相关代码路径与根因（已确认原因，非猜测）**：
  1. `src/assets/engine-assets/dual-host.html:127-131`（`manualLocate` 的 PDF 分支）：设置内层 `#page` 的 `.value = String(ch)` 后派发 `new KeyboardEvent('keydown', { key: 'Enter' })`，随后 `pageInput.blur()`；再检查 `if (f && f.show) f.show(ch)`。
  2. `src/assets/engine-assets/pdf-host.js:880`：`#page` 只注册了 `change` 事件（`listen('#page', 'change', e => show(e.target.valueAsNumber))`），没有 `keydown` 监听；程序式 `.value` 赋值后 `blur()` 不触发 `change`。同时 `show` 是 ES module 内部函数（`pdf-host.js:344`），文件内**没有** `window.show = show` 导出（grep `window.` 仅见 `__resolvePdfKey`、`__pdfLastReject`、`__pdfFocus`、`__pdfBindings`、`__pdfSelected`），故 `f.show` 为 `undefined`，两个路径全部落空。
  3. `dual-host.html:136-137`：无论是否跳转，`manualLocate` 都把 `#locateBar` 设为 `display:none` 并 `return true`，造成「已处理成功」的假象；`V-05b`/`V-05c` 以及全部 `tests/` 中 **0 处**调用 `manualLocate`、`data-dual-manual`、`locateGo`（grep 全 `tests/` 无匹配）。
- **本次实机复现（reviewer 亲自运行，第 2 次成功探针）**：
  - 环境：Windows，`AUTO_READER_ENGINE_ASSETS` 指向清单 `engine_assets`，私有隔离 `AUTO_READER_DATA` 种子库；通过真实接口 `/api/reader/pane/open` 建立 `p1` = PDF `cross-4p.pdf`（4 个物理页，初始页 1）、`p2` = EPUB `epub_a`，打开 `/api/reader/asset/dual-host.html?...&active=p2`，无头 Chromium（预构建清单 Chrome）连接。`p1` PDF 子 frame 确认初始 `document.body.dataset.page === '1'`（4 页样本中输入 3 是合法页码，非越界）。
  - 操作：`setActive('p1')`，定位条显示后输入框 `#locateCh` 填 `"3"`，真实鼠标点击 `[data-dual-manual]`（「手动定位」按钮），等待 1.5s 后读回 PDF 子 frame `document.body.dataset.page` 与 `#page.value`；随后同法测 EPUB 对照 `p2` 输入 `"2"` 点击。
  - **预期结果**：PDF 子 frame `dataset.page === "3"`（`state.panes.p1.page` 同步为 3），定位条关闭；EPUB 对照跳至第 2 节（0 基 `section === 1`）。
  - **实际结果**（原始探针输出 JSON）：
    ```json
    {
      "pdf_initial_ready_page1": true,
      "pdf_manual_locate_3_result": {
        "dataset_page": "1",
        "input_value": "1",
        "locateBar_visible": "none"
      },
      "epub_manual_locate_2_result": { "section": 1 }
    }
    ```
    即 PDF 目标页 3 完全未生效（仍停第 1 页），却关闭了定位条；EPUB 对照正常跳到 `section=1`。
  - 本次探针工件目录（临时留存）：`D:/autostack/plan-artifacts/plan-015/review-scratch/probe-manual-locate-<第二次目录>/result.json` 与同目录截图；关键证据已完整内嵌本 Review，scratch 清理后亦可按下方自包含脚本复现。
- **最小复现脚本（自包含，reviewer 用；work 可用作修复前红控与修复后绿控，正式永久断言请落入 `reading015_cases_t04.py`）**：
  前置：注入 `ACE_NODE_DESKTOP_ROOT` 与 `ACE_NODE_DESKTOP_PREPARED_RUSTC`（同 §3），在 Reader 实施工作树根运行 Python（约 6～15s；本探针为 reviewer 诊断脚本，正式落入 V-05 叶时须保持该叶外层 ≤10s）：

  ```python
  import sys, time, json
  from pathlib import Path
  WT = Path(r"D:/autostack/.wt/reader-015/auto-reader")
  sys.path.insert(0, str(WT / "tests/product"))
  from reading015_harness import Inputs, Backend, seed_private_library, kill_browser_fast
  from playwright.sync_api import sync_playwright

  inputs = Inputs(r"D:/autostack/plan-artifacts/plan-015/t03c-pipeline/builds/t03c-delivery.json")
  d = inputs.data
  books = d["books"]
  work = Path(r"D:/autostack/plan-artifacts/plan-015/review-scratch") / ("repro-f01-" + str(int(time.time()*1000)))
  work.mkdir(parents=True, exist_ok=False)
  seed_private_library(inputs, work, only_ids=[books["epub_a"]["book_id"], books["cross"]["book_id"]])
  b = Backend(inputs, work / "backend", data_root=work / "library")
  b.__enter__()
  pw = sync_playwright().start()
  browser = pw.chromium.launch(executable_path=d["chrome"]["path"], headless=True, args=["--disable-gpu", "--no-proxy-server"])
  try:
      p1 = b.post("/api/reader/pane/open", pane_id="p1", book_id=books["cross"]["book_id"], source_hash=books["cross"]["source_hash"], engine="")
      p2 = b.post("/api/reader/pane/open", pane_id="p2", book_id=books["epub_a"]["book_id"], source_hash=books["epub_a"]["source_hash"], engine="")
      u = (f"{b.base}/api/reader/asset/dual-host.html?session={p1['session_id']}"
           f"&p1_sid={p1['session_id']}&p1_kind=pdf&p1_doc={books['cross']['book_id']}&p1_hash={books['cross']['source_hash']}"
           f"&p2_sid={p2['session_id']}&p2_kind=epub&p2_doc={books['epub_a']['book_id']}&p2_hash={books['epub_a']['source_hash']}&active=p2")
      page = browser.new_page(viewport={"width": 1200, "height": 800})
      page.set_default_timeout(5000)
      page.goto(u, wait_until="commit", timeout=10000)
      page.wait_for_function("() => !!(window.__dual)", timeout=5000)
      t0 = time.monotonic()
      while time.monotonic() - t0 < 8:
          ok = any("pdf-host.html" in f.url and f.evaluate("() => document.body.dataset.page") == "1" for f in page.frames)
          if ok: break
          page.wait_for_timeout(100)
      page.evaluate("() => { window.__dual.setActive('p1'); document.getElementById('locateBar').style.display = 'flex' }")
      page.locator("[data-dual-ch-input]").fill("3")
      page.locator("[data-dual-manual]").click()
      page.wait_for_timeout(1200)
      got = [f.evaluate("() => document.body.dataset.page") for f in page.frames if "pdf-host.html" in f.url]
      print("PDF page after manualLocate(3):", got)
      assert got and got[0] == "3", f"F-01 reproduced: expected page 3, got {got}"
  finally:
      kill_browser_fast(browser)
      pw.stop()
      b.__exit__(None, None, None)
  ```

- **最小后续修复与复验要求（交 work）**：
  1. **修业务路径**：在 `dual-host.html`（必要时同步在 `pdf-host.js` 暴露受控接口）使 PDF 手动定位真正调用 `show(ch)`——例如对 `#page` 赋 `.value` 后显式派发 `new Event('change', {bubbles:true})`（或在 `pdf-host.js` 暴露窄接口并仅调合法页码范围 `1..pdf.numPages`）；且应在确认目标页实际变化（或监听超时/异常）后再隐藏 `#locateBar`，失败时显示「定位失败，请输入有效页码/章节号」，禁止未跳转先报成功。EPUB 分支保留现有 `goTo(ch-1)` 行为。
  2. **补永久测试断言**：在 `V-05b` 或 `V-05c`（建议 `V-05c`，已含 EPUB+PDF 双窗格且外层预算充足：当前 `vm` 6.27s，需留足 ≤10s 余量）通过真实按钮点击断言：PDF 侧手动定位到有效目标页后内层 PDF `dataset.page` 变为目标页（同时测 EPUB 侧定位与定位条出现路径），双档 `vue`、`vm` 均须覆盖且保持该叶外层 `≤10.000s`。顺手修正 §7.5 列出的同文件弱断言（条件 assert、`pdf_cold_resumed_page` 测量对象等，属低成本加固）。
  3. **同步修订 SD-03**：修正手动定位已验证行为、`suppressUntil` 实际值（2000ms，或代码改为与 SD 一致的 1500ms 后按实写）与跨格式联动表述（SD-03 §2 第 30、34 行）。
  4. **预构建哈希重绑定（关键，不可只改源文件直接跑）**：`dual-host.html`、`pdf-host.js` 均在 `manifest.json` `files` 内（本次已核实），受 `Inputs._verify()` 的 `engine_manifest` 哈希与 `t03c-delivery.json` 的 `inputs_sha256` 双重绑定：
     - 只需同步静态资产到预构建资产目录并更新 `manifest.json` 各文件 SHA-256 与新的 `delivery.json`（`engine_manifest.sha256` 等）；后端 Rust 二进制无需重编译（资产由 `AUTO_READER_ENGINE_ASSETS` 直接提供）。
     - 由于 `collect()` 要求全部 22 张回执的 `inputs_sha256` 与当前 `--inputs` 文件一致，**不要原地改 `t03c-delivery.json` 后拿旧 22 张回执硬凑 `--collect`**。请写新的 delivery 清单路径并在显式准备阶段更新快照资产，然后重新跑受影响双档统一套件（推荐在全新 `--out-dir` 重跑 `vue` 与 `vm` 全量 22 叶或用新 `--inputs` 跑齐 22 叶后 `--collect`），确保新回执 `script_sha256`/`harness_sha256`/`inputs_sha256` 一致且全叶 ≤10s；保留本次及历史报告与原始失败/红控记录。
  5. **最小复验命令（work 修复交付后，供下一轮 review 快速核对）**：
     - 先跑上面红控脚本改为指向新 `--inputs` 路径（预期 PDF `dataset.page == "3"` PASS）；
     - 再在新 `--out-dir` 分别跑 `V-05b`、`V-05c` 双档 `--case` 及受影响统一集合的 `--collect`，并核对新 `report.json` 全部 22 叶 PASS、`problems=[]`、≤10s 和哈希绑定；
     - 下一轮 review 在同一新工作树提交上独立重跑 F-01 探针与代表叶（AC-06），再决定 final verdict。

## 9. 其他非阻断文档 / 设计表述核对摘要

- `docs/design/10-readest-delivery.md`：§1 把「015 之外的后续批次新增范围仍为草案」与 015 交付范围区分清楚，并指向 `ownership.md#reader-015` 保留差异分母；§3 015 行补引图 16 与图 23，范围描述与图稿对应一致，未虚报未交付项。其中链接 `../plans/015-reading-and-typography.md` 在 merge 归档后需改为 `archived/`（见 §10）。
- `docs/research/readest/ownership.md`：汇总行 `| 55 | 18 | 29 | 6 | 2 | 0 | 4 |` 与本次逐行统计完全一致（55 行表；主操作已有 18、部分实现 29、未见入口 6、需复验 2、范围待定 0，合计 55；`主行 != "—"` 的跨引行恰 4 行 `C05-025～028` 对应 `C02-052～055`）。015 各表内行分类克制（如 `C05-023` 双书保留 `部分实现` 并注明 3 窗格/比例持久化未做，`C02-020` 注明笔记正文公式归 018，`C02-019` 注明仅 6 种语言白名单且非 EPUB 代码块未全覆盖），未见把跨引或平台项冒充全完成。
- `docs/roadmap-v0.6.md`：work 分支未修改 015 行（仍写「重排、直排、双书、专注、统计和大 PDF 都须有真实操作及冷恢复」的草案式表述），而 §5 第 98 行要求「交付时另更新设计 10、路线 015、图册和能力分工」。由于主检出 `docs/roadmap-v0.6.md` 有他人未提交改动，work 不在分支动它是合理的避冲突选择；列为 **merge 明确待收尾门**。
- `docs/README.md`：工作树第 14 行标题仍为 `## 015～021 草案`，第 20 行 015 状态为 `drafting · 0/10`，链接指向 `plans/015-reading-and-typography.md`。属于 merge 归档发布收尾门。

## 10. 留给 work / merge 的收尾门清单

### 10.1 work 修复与重交门（F-01 闭环必需）
1. 修 `dual-host.html`（及必要的 `pdf-host.js` 窄接口）PDF 手动定位与失败反馈；在 V-05b 或 V-05c 加双档真实点击断言，保持该叶外层 ≤10.000s；同步修订 SD-03（F-01、2.0s 抑制窗、跨格式联动表述），并顺手落实 §7.1（轮询 `epoch` 说明或补字段）与 §7.5 的低成本断言加固。
2. 在显式预测试准备阶段同步新引擎资产到快照/资产目录并更新 `manifest.json` 与**新路径** `delivery.json` 哈希（后端二进制不必重编，除非改动 `.at`）；用新 `--inputs` 在全新目录重跑双档统一用例并 `--collect` 全 PASS（保留旧报告与历史尝试），更新 `docs/reports/reader-015.md` 的输入清单 SHA-256、回执耗时表与本次 delta 说明（同时修正报告 §3.2/§3.3 中 `V-05c` `pdf_cold_resumed_page: null` 等误导性摘要值或注明其为外层测量瑕疵）。
3. 全绿后提交纯实现/测试/文档修复提交，暂停写入、置计划 `status: execution_done` 并写 §9 work 修复回执（关联 F-01 闭环表），交回独立 final review r2（同一 reviewer 或独立新上下文复核 F-01 反例与受影响叶）。

### 10.2 merge 待收尾门（本轮非阻断、final pass 后由 merge 执行；当前因 needs_fix 尚未进入）
1. 主检出合并 `codex/reader-015-dev` 前，保护主检出 `docs/roadmap-v0.6.md` 等他人未提交改动，不覆盖、不误暂存。
2. 计划归档：将主检出 `docs/plans/015-reading-and-typography.md` 移至 `docs/plans/archived/015-reading-and-typography.md`，按 012 归档惯例设 `status: archived`、`delivered: true`、`delivery_commit: <合并后交付提交>`，更新 `updated_at`、`current_step`/`total_steps` 与 T-07～T-09 勾选实况（清理未做时计数须如实保留未完成项）；补齐 §9 `stage: review` 与 merge 回执，并在 §9 或归档说明记录 §7.3 统计时钟口径 delta 与 §7.1 轮询 `epoch` 字段 delta。保留 T-07 review 链接 `docs/reviews/reader-015-r1.md`（以及后续 r2 链接与历史）。
3. 归档链接与索引同步（本 Review 已逐一 grep 定位）：
   - `docs/README.md`：第 14 行分组标题「015～021 草案」口径与第 20 行 015 状态（当前 `drafting · 0/10`）改为实际交付/归档状态，链接改为 `plans/archived/015-reading-and-typography.md`。
   - `docs/roadmap-v0.6.md`：第 48 行 015 行链接改为 `plans/archived/015-reading-and-typography.md`，并按 §5 第 98 行更新 015 行交付状态/范围表述（保留他人未提交的其他路线改动）。
   - 相对链接改指归档路径：`docs/design/10-readest-delivery.md`（第 9、21 行）、`docs/research/readest/ownership.md`（第 11、24 行）、`docs/design/reader-ui/README.md`（第 13、21、27 行）中的 `plans/015-reading-and-typography.md` 均改为对应深度的 `plans/archived/015-reading-and-typography.md`。
4. 规范发布：将 `docs/specs/reader/reading-preferences.md` 与新建 `docs/specs/reader/reading-sessions-and-statistics.md` 的 `状态: proposed` 按仓库惯例发布为 canonical/current-state；`readest-interface-parity.md` 头部「随 015 交付发布」标记与 `pdf-reading.md` 头部 015 SD-04 来源一并刷新为已交付状态；核对 SD-01～SD-04 正文与 merge 后代码一致。确认 front matter `supersedes_spec_components`、`new_spec_components` 全部存在且已更新，`touched_goals: []` 无需变更，零 `specs.json` 改动。
5. **合并后组合复测（AC-07，T-08）**：在合并后的树上按显式预测试准备阶段重新绑定快照项目身份与 AV 路由/输入清单（原 `t03c-delivery.json` 绑定的是分支快照 `ws/t03a` 与特定项目身份，不可直接冒充合并树身份）；在机器占用门通过（无外部 `cargo/rustc`、CPU 不超载）后重跑受影响的双档新叶与共同路径（至少 `V-01`、`V-02`、`V-04`、`V-05`、`V-06`、`V-07` 相关叶及修复后的手动定位断言，或按合并后统一口径跑双档全套并 `--collect`），每新叶外层 ≤10.000s；并按合规预构建方式复测受影响的旧 PDF / 偏好共同路径，结果与复用证据分列记账。
6. **交付提交、留存与清理（T-09，AC-07）**：核实合并交付提交与工件留存，按仓库 wt-guard / worktree 保护规则处置 `D:/autostack/.wt/reader-015/auto-reader`（及兄弟 `auto-notes`/`auto-down` 015 工作树的处置归属），登记 `.retention`（保留 `plan-artifacts/plan-015/` 下的交付清单、统一报告、旧组报告与终审复验回执，以及 F-01 修复前后红绿对照回执）；清理前确认所有 `reviewed_commit` 与交付提交均已合并或记录留存，最后核对实际剩余任务数与归档 front matter 计数一致。

## 11. 本次 Review 自身核验记录

- review 期间未执行任何代码修复，未运行任何 `auto run`、cargo/rustc 编译或 npm 构建；review 会话自身只读哈希计算与预构建测试运行合计占用均在低负载时段，无超时残留进程。
- Review 文件写入后仅执行 `git add docs/reviews/reader-015-r1.md` 与一次纯文档提交；提交后核验：`git diff 0f8d8a758685ea00a96176ce3fe8e47775e733de..HEAD -- src tests` 为空、`git status --short` 为空、`git merge-base --is-ancestor 0f8d8a758685ea00a96176ce3fe8e47775e733de HEAD` 为真，精确 `reviewed_commit` 保持 `0f8d8a758685ea00a96176ce3fe8e47775e733de` 不变。提交哈希记录在主代理返回信息中（本文件内不预写尚未生成的提交哈希）。
