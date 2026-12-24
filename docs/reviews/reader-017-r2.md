---
plan_id: READER-017
plan_revision: 2
review_scope: final
verdict: needs_fix
reviewed_commit: 0290aa5a2287b5de68d42139a14c8167981d534b
reviewed_at: 2026-12-24
---

# READER-017 · 独立终审 r2（final）

- **裁决**：**`verdict: needs_fix`**（`review_scope: final`，第 2 轮终审，`plan_revision: 2`；对应主计划 `T-07`）。本轮 `reviewed_commit` 固定为 **`0290aa5a2287b5de68d42139a14c8167981d534b`**。
- **总体判断（诚实区分已闭合项与本轮新阻断项）**：
  1. **r1 的 F-01～F-06 全部在代码/后端/测试纪律层面独立验证闭合**：reviewer 自写新探针在新官方预编译二进制（sha `a962ebba…`）上重跑了全部 r1 反例并扩展了正对照与边界变体，全部达到预期；本轮 reviewer 又亲跑了全新完整 36 叶统一批 **`vue` 36/36 PASS（max outer `4.6353s`）** 与 **`vm` 36/36 PASS（max outer `8.6195s`，`V-06d` `7.9044s`）**，双端 exit 均为 **0**，72 次亲跑单叶外层全部 ≤10s，无新增超线（F-05 闭合）。work 固化的 72 份正式回执同样 36/36 + 36/36 全 PASS、全部 ≤10s（max `6.1079` / `9.0182`）。
  2. **`plan_revision: 2` 正式合同修订路径成立**：主检出权威 Plan frontmatter 升至 `plan_revision: 2`，在 §5 T-00 正文与冻结表就地改写冲突字面并新增 `### plan_revision 2 修订说明`，§9 追加 `stage: revision` 回执；AC-01～AC-06 编号/分母、`total_steps:10`、`depends_on`、spec 清单均未变；r1 `plan_revision: 1` 的 review/work 历史回执原样保留；修订后重跑了完整官方预构建（总墙钟 848.885s）与全新双端全量正式批，72 份新回执四重 sha 全部绑定新产物与修订后脚本（详见 §7 修订有效性评估）。
  3. **本轮仍有 1 项新发现的阻断缺陷 `F-07`**（来自对修订后 `回书中` 合同真实 UI 入口的反例复演，而非因测试红）：修订 2 在 §5 `生词卡与 Notes 意图` 明确冻结了「回书中先按来源类型复核（EPUB canonical、PDF 原件、**TXT 同 `para_pi` 行含 `quote`…**）」，后端 `vocab_revisit` 对 TXT 已核验段锚卡也返回 `revisit_ok:true`，但阅读壳复习闪卡的 **「回书中」按钮**（017 新增 UI 处理 `reading_page.at:4372-4414`）无条件把 `ro.locator_json` 当 EPUB canonical JSON 解析。对 `vocab_revisit` 返回 `locator_json:""` 的合法 TXT 卡，reviewer 在真实 Chromium 页面（章节已加载完成）实点该按钮后，界面状态显示 **`回访响应解析失败`** 且不发生任何回跳/定位。正式测试从未点击过 `#as-btn-vocab-revisit`（脚本 grep 0 次）。它直接落在 AC-04「复习……可回访」与 §5 复习卡「回书中」动作合同上，不能带伤给 `pass`。
- **下一步路由（由主代理/主编排器执行；reviewer 未改主检出 Plan、未提交任何文件）**：
  - 本修复**不需要再改合同**，主检出 Plan 的 **`plan_revision` 保持 `2`** 不变；`status` 置回 **`executing`**，`current_step` 按主代理重开步规则回填（r1 主代理在 `needs_fix` 时曾置 `current_step: 0` 或按执行步口径处理，遵主代理既有字段规则即可）。
  - **重开 `T-05` 与 `T-06`**（frontmatter 任务清单勾回 `[ ]`），暂保留 `T-00`～`T-04` 完成 `[x]`：work 任务计数由 `7/7` 重算为 **`5/7`（`T-00`～`T-04` 完成）**，`total_steps` 保持 `10`。`T-07` 保持 `[ ]`（待修复后下一轮独立终审通过再勾选，任务描述中的历史 `reader-017-r1.md` 文件名可在勾选时按实际最新 review 文件处理或保留历史路径），`T-08`/`T-09` 保持 `[ ]` 留 merge。受影响 AC：`AC-04`（F-07）、`AC-05`（本轮 review 结论 `needs_fix`）；`AC-01`/`AC-02`/`AC-03` 本轮亲跑与反例均闭合（仅随后端预构建若重绑二进制再做常规回归确认）。`plan_revision` 无需因代码对齐而 bump（若负责人反而想改窄 §5 `回书中` 合同，则须另走正式修订）。
  - 保留 r1 Review `docs/reviews/reader-017-r1.md`（commit `88cbe1af…`）与全部历史回执不变；r1 reviewer 首跑 `V-06d=10.3499s` 历史继续保留在 r1 Review 与报告 §12。本 r2 Review 文件由主代理/编排器作为 `reviewed_commit=0290aa5a…` 之上的**独立纯文档提交**入库，`reviewed_commit` 不变。

## 1. Reviewer 身份、独立性与本轮写入边界

- **Reviewer 身份（如实说明上下文关系）**：Kimi Code 独立 reviewer 子代理（非人类评审员，底层模型具体版本号未披露）。本轮是**从 r1 独立 reviewer 会话 resume 的同一独立 reviewer**（保留 r1 独立复演上下文），**仍然不是实现会话、未参与任何实现/修复代码编写、非 work 内部自检**。本轮按 r1 review 纪律独立设计并亲跑了反例探针与全新全量统一批，未把 work 摘要当作结论背书。
- **加载合同**：`C:/Users/zhaop/.agents/skills/auto-plan-review/SKILL.md`、`C:/Users/zhaop/.agents/skills/auto-plan-work/references/test-discipline.md`；格式沿用 `docs/reviews/reader-016-r2.md` 与本 Plan r1 Review（`reader-017-r1.md`）。
- **平台与能力限制**：Windows 本机，`vue` = Chromium（预构建 Vite 前端与 EPUB/PDF/原生阅读页），`vm` = 桌面 AV WebView2（预编译 `--internal-vm-exec-ace` 路由 + CDP）；macOS/iOS/Android、移动锁屏/车载/后台播放、付费 Readest 音色、真实外部商业 LLM 均未测（归 021/商业决策）。loopback OpenAI 兼容端点与 reviewer 自建本地 HTTP 服务均为本机模拟服务（费用 0），不冒充外部商业服务。
- **写入边界严格遵守**：未修改工作树或主检出的任何代码、测试、SD、报告、`evidence` 或 Plan 文件；**未改动 r1 评审文件** `docs/reviews/reader-017-r1.md`（实测 `git diff 88cbe1af..0290aa5a -- docs/reviews/reader-017-r1.md` 为 **0 行**，`88cbe1af` 提交仅含该 r1 文件 438 行新增）；未执行 `git add`/`git commit`/`git checkout`/`git reset`。工作树唯一新增为未跟踪的 **`docs/reviews/reader-017-r2.md`**。所有探针脚本、副本、截图与运行输出均写入 `D:/autostack/plan-artifacts/reader-017/review-r2/`；`--collect` 只在复制到 scratch 的副本目录执行，从未对 worktree `docs/plans/evidence/...` 直接调用。全程零 `cargo`/`rustc`/`gen-vue`/`vite`/预构建脚本调用，未停止任何他方进程，结束后复查无 `review-r2` 相关残留测试/浏览器进程。

## 2. 冻结基线、祖先链与语义/产物身份（本轮亲查）

| 项 | 本轮实测结果 |
|---|---|
| 工作树 / 分支 | `D:/autostack/.wt/reader-017/auto-reader` / `codex/reader-017-dev` |
| r2 `reviewed_commit` / 当前 HEAD | 开始、全部亲跑后、写本文件前均为 **`0290aa5a2287b5de68d42139a14c8167981d534b`**；写本文件前 `git status --porcelain` 为空 |
| 提交链与祖先关系 | `git merge-base HEAD e2dd062` = `e2dd062e317367130577d3c481daff19e2b762ac`；`c0f3391b820e27dbd32f75705c1dc487ef927ede`（r1 reviewed）、`88cbe1af2841580e220ab0886bb90111c98ce42c`（r1 review doc-only，`docs(reader-017): independent final review r1`）、`e2dd062` 三者 `merge-base --is-ancestor` 全部返回 **0**（均为当前 HEAD 祖先） |
| `wt-guard` 与 `specs.json` | `pwsh -NoProfile -File D:/autostack/wt-guard.ps1 D:/autostack/.wt/reader-017/auto-reader` → `wt-guard: clean`、exit **0**（无 reparse point）；仓内不存在 `specs.json`，diff 无 `specs.json` |
| 主检出权威 Plan | 主检出 HEAD = **`6db21572f03898399057d44f464c7040229487d7`**；`docs/plans/017-assisted-reading.md` 文件 sha256 与 `git show 6db21572…:` 均为 **`9e19fe95c0a5560ee42919180557d623a5a113aec95024ab62ba42abc88922aa`**。frontmatter：`plan_revision: 2`、`status: execution_done`、`current_step: 7`、`total_steps: 10`、`base_commit: ed89488…` 溯源保留、`depends_on: [READER-012, READER-014]`、`supersedes_spec_components` 3 项、`new_spec_components` 1 项、`touched_goals: []`；`T-00`～`T-06` `[x]`，`T-07`～`T-09` `[ ]` |
| Plan §9 回执链 | r1 及更早回执保持 `plan_revision: 1` 原文未删改；新增 `:194` r1 `stage: review`（`plan_revision: 1`, `outcome: needs_fix`, `review_doc` `88cbe1af…`）、`:196` `stage: revision`（`plan_revision: 2 (from 1)`，`outcome: contract_revision_for_review`，声明 AC 编号与分母/`total_steps` 不变）、`:198` `stage: work`（`plan_revision: 2`，`outcome: execution_done`，`work_tasks: 7/7`，记录 `work 交接 HEAD=0290aa5a…` 与新四重 sha） |
| 新官方 `a01-delivery.json` | 文件 sha256 = **`a76c06764c7b950d1cefd1b10e50e533c006d60880e4e5c37fc001699faccc0b`**（r1 旧 manifest sha 为 `f839d4c6…`，已换新）；`profile: "dev"`；预构建总墙钟（work 产出）**`848.885s`**，`timings_seconds`：`gen_vue 367.860969s`、`cargo_dev 13.491167s`、`vite_dev 29.395914s`、`copy_s 0.163`、`cargo_metadata_offline 2.166`、`fixtures17_gen 0.476`（含 seed 与全新 AV 路由预编译，AV routes 文件 sha `4507bc37e96bee59076c1b97fbcc1ae7fa76de7a5e074d4d3c5a17c5693e6dd0`） |
| 新二进制 sha（区别于 r1） | `delivery.binary.path`（`.../a01-09787d8d-back.exe` 同名路径重编译覆盖）磁盘实测 sha256 = **`a962ebba02f33e6449372a05013f3c93192042e64eae88cb294f2d2487707d7d`**，等于 manifest `binary.sha256`；≠ r1 的 `a783998d…` |
| 脚本 / harness sha | `tests/product/verify_assisted_reading.py` sha = **`4c8b2ff54b413b666d540dbf391f0c823332f89375c3a20b318b25a56a3464ed`**（本轮亲跑与全部新固化回执一致）；`reading015_harness.py` sha = **`0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`**（未变） |
| `source_fingerprint` 与快照 | manifest `source_fingerprint` = **`0e7080ed6170720bdc046022abfb69e694aabae1e57b1f057051ff64a22c89f6`**；reviewer 用 `prepare_reading_build.tree_fingerprint` 对快照重算**完全一致**；快照 `src` 与工作树 `src` 全量逐文件 sha 比对 **0 差异**（预构建后无 `src/` 漂移） |
| 其余依赖 sha | UI manifest `161857128352206feb722d63b946ae4e882691d89311077832d883a138e9eb3c`；引擎 `manifest.json` `6d63893e84fabac3666e134a529a21bf8ad87897a347141ee268334f940813d1`；`assist-engine-017.js` `5883a8c786aad3c6041f353356a74edce32181e6cd6e8a626a4dd00c3d9d596c`；Notes 服务 `2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd`；预编译 AV tool `1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a`；Chrome `7f08161bbeb2853ffe1780a9ded4985087f52efb9725d7d8207aabdd42f7cfb9` |
| 修复代码 diff 范围（`c0f3391b..0290aa5a`） | `src/` 与 `tests/` 仅改 **6 个文件**：`src/back/assist_settings.at`、`dictionaries.at`、`reader_assist/engine.rs`、`reading_query.at`、`vocabulary.at` 与 `tests/product/verify_assisted_reading.py`（+475 / -119 含测试）；`reading_page.at`、`src/assets/`、`ui-a01.json` 均未改（这也是 §5 F-07 UI 缺陷未被修复触及的原因）。三个旧回归脚本与 `verify_notebook_interop.py` 相对基线 `e2dd062` diff 均为 **0 行** |
| 日测体内零构建 | 修复未引入任何构建调用；统一批与 `--child` 仍只启动 `delivery.binary`/`delivery.tool`/`delivery.notes` 预编译产物、自身 Python `--child` 与 `taskkill`；`h.Inputs._verify()` 在每次 CLI/`CaseContext` 初始化时全量核 sha 均通过、零 `PrepStale` |

## 3. 新固化 72 回执、`--self-test`、scratch `--collect` 与元数据核验

- **72 份新固化正式回执**（工作树 `docs/plans/evidence/017/formal/{vue,vm}/leaves/*/receipt.json`）：
  - 全部 `status: PASS`、`error` 为空、`details` 非空、`details.cleanup_errors` 均为 `[]`；
  - **`outer_wall_s` 72/72 均 ≤ 10.000s**：`vue` 最大 **6.1079s**（`V-02f`），`vm` 最大 **9.0182s**（`V-02f`），`vm` 的 `V-06d` 精确值 **`7.4355s`**（handoff 文字写约数 `7.436s`，回执精确值 `7.4355s`）；
  - 72 份的四重 sha 全部且仅为一组 `(script_sha256, harness_sha256, inputs_sha256, binary_sha256)` = **`(4c8b2ff5…, 0682d4ec…, a76c0676…, a962ebba…)`**，与本轮亲算的工作树脚本、harness、官方 manifest、磁盘二进制 sha 完全一致；
  - 两轨 `summary-run.json` 均 `status:PASS`、`exit_code:0`、`counts={expected:36, receipts:36, pass:36, fail:0, not_run:0}`、7 父组全 `PASS`；`summary-run.json` 文件 sha 与 `evidence-meta.json` `profiles.<p>.summary_sha256` 匹配；`total_outer_wall_s` **91.634s（vue）/ 167.545s（vm）**，`occupancy.resource_wait_s` **0.046s / 0.047s**；meta `collect_exit` 两轨均 0。
- **新增/修复测试断言在固化回执中的实证（亲查 `details`）**：
  - `V-02c`（两轨）：`userinfo_spoof_code:"network_disabled"`、`userinfo_sink_hits:0`、`redirect_row_ok:false`、`redirect_sink_hits:0`、`redirect_loopback_hits:1`、`corrupt_grant_code:"grant_corrupt"`（另有 `missing_sha_code` 键亦在 details，两轨 PASS）。
  - `V-04a`（两轨）：`progress_write:{"ok":true,"readback_chapter":1}`（r1 的 `ok:false` 已消除且有断言）、`no_progress_max_chapter:1`、`qa_llm_unauth_fallback:{"ok":true,"answer_mode":"extractive_verified","llm_check":"loopback_disabled"}`、`corrupt_scope_max_chapter:1`。
  - `V-06a`（两轨）：`f03_bad_pi_code:"source_verify_failed"`、`f03_wrong_quote_code:"source_verify_failed"`、`f03_default_preview_code:"source_unverified"`、`f03_txt_para_pi:2`、`f03_notes_quote_matches:true`。
- **`--self-test`（本轮 reviewer 亲跑）**：exit **0**，总命令墙钟 **0.2761s**，`self_test: PASS`，9/9 检查全 `true`。
- **CLI `--collect`（本轮 reviewer 在 scratch 副本 `review-r2/collect-check/{vue,vm}` 亲跑）**：`vue` exit **0**（0.5963s）、`vm` exit **0**（0.5884s）；两轨 7 父组全 `PASS`，`{expected:36, receipts:36, pass:36, fail:0, not_run:0}`。

## 4. 本次会话实测与机器占用明细（test-discipline 报告）

### 4.1 机器占用与运行顺序纪律

- 会话开始时检查 `cargo.exe`/`rustc.exe` 数为 **0**；存在他方非 cargo 的 `python -B tests/test_search_transfers.py --prepare`（auto-explorer 目录）进程（起始年龄约 22s），reviewer 未停止、未干预任何他方进程。
- **执行顺序**：先在计时统一批**之前**一次性跑完 reviewer 自写探针（含后端隔离上下文与 Chromium UI 点击，全部在 `review-r2/` 下独立 `CaseContext` 与临时 HTTP server 中，探针期间外部未出现 cargo/rustc，或即使出现也不涉 ≤10s 计时门，探针总耗时均约 6～8s）。随后**单独顺序启动** `vue` 完整统一批与 `vm` 完整统一批（后台包装任务 `bash-uwd60gq1`，脚本内置 `wait_build_idle` 门）；统一批运行期间 reviewer **只读文本/git 日志与图片，未运行任何探针或其他产品测试争 CPU**。
- **实测 `resource_wait_s`（单列于测试 `total_outer_wall_s` 之外）**：reviewer 亲跑完整 `vue` 批 **0.048s**（启动占用计数 0）；完整 `vm` 批 **0.049s**（`occupancy` 日志 `start wait_s=0.049 end_count=0`）——两批都在干净零 cargo 窗口内完成，无争用等待。自写探针与 `self-test`/`--collect` 非统一计时 union（`--collect` 脚本未设 `wait_build_idle`，现场构建为 0s，进程直接读取回执 JSON）。

### 4.2 模块/车道会话报告表（严格区分亲跑与复用）

`Preparation/build` 为测试会话内现场构建（全部 **0s**，用预构建 `a01`）；work 的一次性预构建耗时仅作 provenance 复用单列，不冒称 reviewer 现场准备。未单列的阶段标「未单列」，三阶段和均明确标注为回执字段求和。

| Test module / actual scope | 证据归属 | 结果与执行/排除数 | Preparation/build | Discovery | Tests（body / 回执阶段和） | Cleanup | Total wall time（`resource_wait_s` 单列） |
|---|---|---|---|---|---|---|---|
| `verify_assisted_reading.py --self-test` | **本轮 reviewer 亲跑** | 9/9 检查 true，`self_test:PASS`，exit 0 | 0s | 内存执行，未单列 | 内存 `evaluate_receipts`，未单列 | 进程直接退出，未单列 | **0.2761s**；`resource_wait_s` 0s（无占用门需求） |
| CLI `--collect`（scratch 副本 `review-r2/collect-check/{vue,vm}`） | **本轮 reviewer 亲跑** | 两轨各 36/36 PASS、7 父组全 PASS、exit 0 | 0s（含 `h.Inputs` sha 校验） | 复核 36 叶，未单列 | 未重跑产品 | 未执行产品清理 | **0.5963s（vue）/ 0.5884s（vm）**；`resource_wait_s` 无门控（0s 现场构建） |
| 统一 `verify_assisted_reading.py --profile vue`（无 `--case`，全 36 叶，官方新 `a01`） | **本轮 reviewer 亲跑**（`review-r2/runs/vue`） | **36/36 PASS**，7 父组全 PASS，`not_run=0`，`status=PASS`，exit **0**；全部外层 ≤10s，最大 **`4.6353s`（`V-02f`）** | 0s（预构建新 `a01`） | 固定 `LEAVES` 36 键，未单列 | 36 叶 `child_body_s` 回执求和 **42.5056s**（`prep_s` 和 **5.3934s**） | `cleanup_s` 回执求和 **5.7867s**；36 份 `cleanup_errors` 全 `[]` | runner `total_outer_wall_s` = **86.205s**；`occupancy.resource_wait_s` = **0.048s** |
| 统一 `verify_assisted_reading.py --profile vm`（无 `--case`，全 36 叶，官方新 `a01`） | **本轮 reviewer 亲跑**（`review-r2/runs/vm`） | **36/36 PASS**，7 父组全 PASS，`not_run=0`，`status=PASS`，exit **0**；全部外层 ≤10s，最大 **`8.6195s`（`V-07a`）**，`V-06d` **`7.9044s`** | 0s（预构建新 `a01`） | 固定 36 键，未单列 | `child_body_s` 求和 **120.0727s**（`prep_s` 和 **5.3357s**） | `cleanup_s` 求和 **6.6467s**；36 份 `cleanup_errors` 全 `[]` | runner `total_outer_wall_s` = **164.707s**；`occupancy.resource_wait_s` = **0.049s** |
| 顺序双轨统一批外层包装（`vue` + `vm` 同一后台包装顺序执行） | **本轮 reviewer 亲跑** | 两轨合并 72 次叶子执行全 PASS | 0s | 同上 | 两轨 `child_body_s` 和合计 **162.5783s** | 两轨 `cleanup_s` 和合计 **12.4334s** | 后台任务总墙钟（含两轨内部串行启动与收集）**252.440s**；`resource_wait_s` 合计 **0.097s**（0.048+0.049） |
| reviewer 自写后端反例+正对照探针 `probes/r2_probes.py`（隔离预编译后端 + 本地 HTTP server；无 ≤10s 新叶计时门） | **本轮 reviewer 亲跑**（计时统一批启动前完成） | F-01 8 负向 + 4 重定向码全拦且 0 LAN 命中，正对照 `127.0.0.1`/`[::1]` 成功；F-02 未授权/空配置/未开 context 权限合法 JSON 降级；F-04/F-06 后端行为见 §5 明细；UI 初测见 F-07 | 0s（预编译二进制直接启动） | 脚本内按组调用，未单列 | 含于整脚本墙钟 | `CaseContext.__exit__` + `srv.shutdown` 全部执行 | 总命令墙钟 **7.948s**（其中 `partA` 后端探针段 **3.870s**，`partB` F-03 + 初版 UI 段 **3.690s**、UI 段内浏览器操作 **2.199s**） |
| reviewer 自写补充探针 `probes/r2_supplement.py`（F-06 在 `network_enabled=1` 下 grant 变体、F-01 `localhost` IPv6 正对照、F-02 全分支与单次令牌粒度、F-07 章节加载完成后 UI 复点） | **本轮 reviewer 亲跑**（计时统一批前完成） | 各项预期与实测一致；F-07 在章节加载完成后仍复现 `回访响应解析失败` | 0s | 同上 | 含于整脚本墙钟 | 上下文与 server 全部正常关闭 | 总命令墙钟 **6.418s**（脚本内 `total_wall_s` **6.057s**）。注：首次写入 scratch 脚本时有一处字典推导语法错（0.114s SyntaxError 未运行任何探针），修正后完整运行得到上述结果 |
| work 新固化正式双轨 `formal/{vue,vm}`（36×2） | **复用 work 固化证据 + 本轮结构/哈希/72 值上限亲核与 scratch `--collect`**（reviewer 另有自己的全量亲跑，见上两行） | work 正式两轨各 36/36 PASS、7 父组全 PASS、exit 0、72/72 ≤10s（max 6.1079 / 9.0182） | work 完整官方预构建 **848.885s**（dev；`gen_vue 367.861`/`cargo_dev 13.491`/`vite_dev 29.396s`） | 36 固定叶 | work 回执含逐叶 `child_body_s`（未在本轮重跑其和） | work 回执 `cleanup_s` 在场且 `cleanup_errors=[]` | work `total_outer_wall_s` **91.634s（vue）/ 167.545s（vm）**，`resource_wait_s` **0.046s / 0.047s** |
| work 新二进制预构建旧回归 `prefs-vue`/`prefs-vm`/`docfmt-vue` | **复用 work 固化车道证据（本轮未亲跑整批，核 `summary.json`/`lane-meta.json`/`summary_sha256` 与脚本 0 diff）** | `prefs-vue` 28/28 PASS exit 0（`status=None` 原生格式）；`prefs-vm` 28/28 PASS exit 0；`docfmt-vue` 27/27 PASS exit 0、max outer **4.7853s** | 0s（`--inputs` 预构建） | 固定项，未单列 | 见 `summary.json` | 含于车道流程 | 车道墙钟 **47.832s / 51.894s / 75.165s**；`summary_sha256` 与文件 sha **5/5 匹配**；`resource_wait_s` 在 `lane-meta.json` 中未单列（不臆造） |
| work 新二进制 `docfmt-vm`（首轮）与 `docfmt-vm-full2`（完整重跑） | **复用 work 固化车道证据** | 首轮 `docfmt-vm`：收集 **26/27 PASS**、exit 1，仅 `F-04b`（回执 `status=PASS`、error 空、outer **10.2307s**、body **8.9956s**）因收集器 >10s 判 FAIL，首轮原样保留；完整重跑 `docfmt-vm-full2`：**27/27 PASS**、exit **0**、max outer **8.5258s** | 0s（预构建 `--inputs`） | 固定 27 叶 | 首轮 `F-04b` body 8.9956s，其余见 `summary.json` | 含于车道流程 | 车道墙钟 **150.396s（首轮）/ 146.687s（full2）**；两轨 `summary_sha256` 均匹配 |

### 4.3 reviewer 亲跑 72 次单叶外层精确秒数（每行双端各 1 次统一批亲跑，全部 ≤10s）

| 叶 ID | 行为/oracle 简述（含 r2 新增断言） | `vue` 亲跑 outer（s） | `vm` 亲跑 outer（s） | ≤10s 门 |
|---|---|---:|---:|---|
| V-01a | EPUB 重复句第 2 处/篡改核验、TXT 查词 `txt_para` 核验 | 1.3678 | 1.3608 | 双 PASS ≤10s |
| V-01b | 浮条查词出卡、来源复核徽标、Esc 关面板 | 2.4486 | 6.5894 | 双 PASS ≤10s |
| V-01c | 原生脚注弹窗临时查词未核验禁存来源、`source_unverified` | 3.0035 | 7.0709 | 双 PASS ≤10s |
| V-01d | PDF `pdf_range` verify 复核查词、UI 存来源关闭 | 2.0465 | 5.9549 | 双 PASS ≤10s |
| V-01e | 纯图扫描页 `no_text`、按钮禁用 | 2.2612 | 6.3348 | 双 PASS ≤10s |
| V-01f | 慢旧请求 `stale_request`、快新结果不被迟到覆盖 | 2.3833 | 2.4711 | 双 PASS ≤10s |
| V-01g | PDF 双语旁栏应用/关闭、文字层不变 | 1.9336 | 5.7400 | 双 PASS ≤10s |
| V-02a | 多源本地词典、词形/同义/跳转候选 | 1.3967 | 1.3257 | 双 PASS ≤10s |
| V-02b | 坏包与 5 类容器拒绝、缓存卸载、Windows 系统词典拒绝 | 1.4964 | 1.4825 | 双 PASS ≤10s |
| V-02c | 网络默认关、一次性令牌精确绑定/重放拒绝 + **r2 新增 LAN userinfo 零命中、302 不跟随、损坏/缺 sha grant 具名拒绝** | 2.4932 | 3.0238 | 双 PASS ≤10s |
| V-02d | 真实 FreeDict/有道/百度百科成功与失败、发音代理边界、reset | 3.5028 | 3.7813 | 双 PASS ≤10s |
| V-02e | 固定外部样本 `eng-nld` DictZip 与 `Encrypted=2` Longman sha 导入查词 | 1.3468 | 1.3126 | 双 PASS ≤10s |
| V-02f | 设置四卡 UI（导入拒绝、授权预览/取消/使用/重放、额度、声音） | 4.6353 | 8.0656 | 双 PASS ≤10s |
| V-03a | 自定义 loopback 模板/跳过 code/math/TOC、MyMemory 真实结果 | 2.6952 | 2.5126 | 双 PASS ≤10s |
| V-03b | 双语 `data-assist-trans` 零新增 DOM 隔离、CFI 不变、关闭清空 | 3.0126 | 6.9415 | 双 PASS ≤10s |
| V-03c | 额度门精确停发不切源、仅重试失败段 | 1.3348 | 1.3136 | 双 PASS ≤10s |
| V-03d | 批次取消、坏缓存 sha 重建 | 1.8467 | 1.8112 | 双 PASS ≤10s |
| V-03e | UI 单句翻译失败保原文与仅重试该段恢复 | 2.2618 | 6.3753 | 双 PASS ≤10s |
| V-04a | 防剧透检索/审计/引文 CFI/扩范围确认 + **r2 新增 `pch=0` 与已存进度夹紧（进度写入断言成功）、未授权 `use_llm=1` 合法 JSON 降级、损坏 scope 忽略** | 1.5953 | 1.5915 | 双 PASS ≤10s |
| V-04b | 阅读壳问答引文回跳、第 2 处同文 CFI 区分 | 3.4454 | 7.5146 | 双 PASS ≤10s |
| V-04c | 语境 `selection` 拒前后文、`selection_context` 授权、`local_offline` | 1.4253 | 1.3481 | 双 PASS ≤10s |
| V-04d | UI 扩范围二次确认后才检索后章出引文 | 3.1092 | 7.1691 | 双 PASS ≤10s |
| V-05a | WinRT `<audio>` 真播放、高亮/调速/暂停/跳句/停止不写批注 | 2.4726 | 8.0722 | 双 PASS ≤10s |
| V-05b | `last_spoken` 持久化与冷重启恢复、`rate_x100:60` 睡眠定时停播清道 | 3.9086 | 8.4494 | 双 PASS ≤10s |
| V-05c | TTS WAV RIFF/sha 校验、篡改缓存重建、音频文本变换键 | 1.6233 | 1.5004 | 双 PASS ≤10s |
| V-05d | 朗读冷重启句锚恢复、播放中切声音继续播 | 2.9656 | 6.5858 | 双 PASS ≤10s |
| V-05e | `NotAllowedError`→`audio_permission_denied`、坏声音 `voice_unavailable` 无假播放 | 2.0666 | 5.8663 | 双 PASS ≤10s |
| V-05f | 016 配对音轨 Range 流交接与缺轨保留句锚 | 2.2929 | 6.3653 | 双 PASS ≤10s |
| V-05g | 离线章 `.part` 校验原子 `complete:true` 清单与下载能力门 | 1.5134 | 1.5543 | 双 PASS ≤10s |
| V-06a | 去重/异义分卡/复习冷重启 + **r2 新增 `source_verified` 默认 0、假段锚/假 quote 拒绝、合法 TXT 段锚 revisit 与 Notes `para_index`/`quote` 一致** | 2.2699 | 2.2111 | 双 PASS ≤10s |
| V-06b | 预览 0 写、`NotesRelay` 上游 200 后 503 歧义、同 `operation_id` 回执对账至多 1 条、`source.quote` 原文 | 2.0633 | 2.1073 | 双 PASS ≤10s |
| V-06c | Notes 改文后回访、原书篡改 `needs_relocate` 保留摘录、恢复复核 | 1.3639 | 1.4097 | 双 PASS ≤10s |
| V-06d | UI 闪卡揭示/评分与「预览→确认写入」真实 Notes +1（`V-06d` 轮询间隔 80→40ms） | 3.6004 | 7.9044 | 双 PASS ≤10s |
| V-07a | 1200/375 几何自命中、dark 根类与引擎 dark、草稿保留与方向键不翻页 | 3.9588 | 8.6195 | 双 PASS ≤10s |
| V-07b | 375 设置四卡不横向溢出、返回书架 hash | 2.5384 | 6.4944 | 双 PASS ≤10s |
| V-07c | `assist_clear` 清理、会话撤销后 `disposed` 释放与 `pollOnce` | 2.4800 | 6.4259 | 双 PASS ≤10s |

每叶的完整 `prep_s`/`child_body_s`/`cleanup_s` 在 reviewer scratch：`D:/autostack/plan-artifacts/reader-017/review-r2/runs/{vue,vm}/leaves/<ID>/receipt.json`（72 份均已复核四重 sha 与 `cleanup_errors=[]`）。work 报告 §5.1/§5.2 共 72 行四列耗时经本轮脚本按浮点值逐行比对，与固化回执 **72/72 完全一致（0 差异）**。

## 5. r1 Findings / N 项闭合核验（独立复演，不轻信描述）

下面每条「reviewer 复演」均在**新预编译二进制 `a962ebba…`**、全新隔离数据目录（`CaseContext` 自动 seed）上运行 reviewer 自写脚本（脚本路径 `review-r2/probes/r2_probes.py` 与 `r2_supplement.py`，原始 JSON 结果分别存 `r2-probe-results.json`、`r2-supplement-results.json`），关键输入与期望/实测已自包含写在下表与紧随其后的补充说明中。

| r1 项 | 修复 diff 路径与要点（本轮代码审查核实） | reviewer 独立复演输入、期望与实际（含计时） | r2 结论 |
|---|---|---|---|
| **F-01**（loopback 子串误判绕过网络总开关） | `engine.rs:2926` 新增 `url_host_info` 经 sidecar op `url_info` 暴露：限 `http/https`，在 `/`、`?`、`#` 前截 authority，拒空白/控制字符、非数字端口，userinfo 取最后一个 `@` 之后为 hostport，IPv6 支持 `[...]` 括号与端口数字校验；`loopback` 仅当 **`!has_userinfo`** 且 host 精确等于 `127.0.0.1`/`localhost`/`::1`。`assist_settings.at:297-303` `is_loopback_url` 改调 `url_info` 且异常/非 `ok` 一律 false（fail-closed）；`dictionaries.at:650` `url_host_only` 复用 `o.host`；`engine.rs:271` `redirects(0)`；`http_req_direct` timeout clamp 改为 `1000..20_000`。`V-02c` 新增 `LanSink` 非回环绑定测试 | **复演 A（`r2_probes.py` Part A，含 1 个全新隔离后端 + 本机非回环 LAN `192.168.68.20` sink + loopback server）**：<br>设置 `network_enabled:0, allow_loopback_providers:1, custom_openai_enabled:1`。<br>**8 种负向 URL**（每次用不同随机文本避免缓存命中）：`http://127.0.0.1@192.168.68.20:12962/v1`、`http://localhost@…`、`http://127.0.0.1:80@…`、`http://127.0.0.1.evil.invalid/v1`、`http://localhost.evil.invalid/v1`、`http://localhost.evil.invalid:8080/v1`、`http://127.0.0.1\@192.168.68.20:…/v1`（反斜杠变体）、`http://127.0.0.1:abc@…/v1`（非数字端口）。期望全部 `row_code="network_disabled"` 且 LAN 新增 hits=0；实测 **8/8 均为 `row_ok:false, row_code="network_disabled", lan_new_hits:0`**（后缀 `.invalid` 因本地先拒而零 DNS 发包）。<br>**4 种重定向码（301/302/307/308）**：loopback 端点 302/301/307/308 返回 `Location: http://<LAN_IP>:<port>/redir-target`，期望不跟随；实测 4/4 loopback server 各收 1 次请求、请求段 `row_ok:false, row_code:"http_status"`、**LAN sink 全程 0 命中**（无 marker 外泄）。<br>**合法 loopback 正对照（证明没修过头）**：同 `network_enabled:0, allow_loopback_providers:1` 下，① `co_base_url=http://127.0.0.1:12964/v1` → `row_ok:true`、`translated` 以 `译：` 开头、loopback server 首次实收 **1** 次请求（`lp_hits_after=1`）；② `http://[::1]:12988/v1`（IPv6 `::1` 监听）→ `row_ok:true, translated:"srv-ok-reply"`、监听 hits **1**；③ `http://localhost:<port>/v1` 配 **IPv6 `::1` 监听**（`r2_supplement.py` runD，因系统把 `localhost` 优先解析到 `::1`）→ `row_ok:true, translated:"srv-ok"`、监听 hits **1**。<br>注：Part A 中一次 `localhost` 指向**只绑 IPv4 `127.0.0.1`** 的 `LoopbackOpenAI` 得到 `network_timeout` 且 server hits 不增，这是客户端先尝试 `::1` 而监听仅在 IPv4 的连接层地址族问题，**不是授权拦截**（返回的是 `network_timeout` 而非 `network_disabled`/`loopback_disabled`）；改用 `::1` 监听后 `localhost` 立即成功。<br>work 固化 `V-02c` 两轨也实测 `userinfo_spoof_code=network_disabled`、LAN 0 命中、302 0 LAN 命中，本轮亲跑 `V-02c` 双端 PASS（2.4932s / 3.0238s） | **CLOSED** |
| **F-02**（`use_llm=1` 未授权坏 JSON） | `reading_query.at` `finish_with_llm`：错误分支 `llm_info = "\"" + json_escape(ec) + "\""` 完整赋值；新增显式 `llm_http_failed`/`llm_parse_failed`/`llm_empty_reply`/`llm_build_failed` 完整字符串；`tco.co_base_url` 与 `po.content` 取值包 `try`；QA 调 `authorize_request` 改为 **`text_kind="selection_context"`**。`V-04a` 新增未授权 `use_llm=1` 合法 JSON 回 extractive 断言 | **复演 B（`r2_probes.py` + `r2_supplement.py`）**：查询 `book_id=<assist.epub>, source_hash=<bsh>, query="林岚", current_chapter:1, use_llm:1`（已知 ch1 有已核验引文 `cc>0`），用原始 urllib 读响应并显式对内层字符串再做 `json.loads`：<br>1. 未授权 loopback（`network_enabled:0, allow_loopback_providers:0`）：HTTP 200、外层解包为 `str` 后**内层 `inner_parse_ok:true`**，`ok:true, has_evidence:true, answer_mode:"extractive_verified", llm_check:"loopback_disabled", notes_written:false`，`answer` 保留原句（`林岚在清晨离开山口…`），loopback 新增请求 **0**。<br>2. `co_base_url=""`：内层解析成功，`llm_check:"llm_not_configured"`、extractive 原文保留。<br>3. 开 `context_grant_enabled:1, allow_loopback_providers:1, custom_openai_enabled:1` 指向自建本地服务：① 服务回 **HTTP 500** → `llm_check:"llm_http_failed"`、服务实收 **1** 次、内层合法 JSON、extractive 原文保留；② 服务回 **200 非 JSON 体** → `llm_check:"llm_parse_failed"`、服务 1 次、合法 JSON 原文保留；③ 服务回带伪造 `「完全伪造不存在引文XYZ」` 的回答 → `answer_mode:"llm_unverified_fell_back_extractive"`、`llm_check` 对象 `{quotes_verified:0, quotes_rejected:1}`、**伪造引文被丢弃且恢复 extractive 原文**。<br>4. **令牌粒度（`r2_supplement.py` 用首次服务端实收抓取的精确 `url` 与 `body` 调 `consent/once`，并设 provider flag/context flag 均 0 使只有 `grant_id` 生效）**：① `text_kind:"selection"` 一次性令牌用于 QA → 内层合法 JSON、`llm_check:"context_not_granted"`、服务端**新增 0 次请求**；② `text_kind:"selection_context"` 一次性令牌 → **首次调用服务端恰新增 1 次请求**，返回 `llm_unverified_fell_back_extractive`（服务端故意回伪造引文）合法 JSON；**同 `grant_id` 重放** → `llm_check:"grant_already_used"`、合法 JSON extractive、两次合计服务端请求仍为 **1** 次。<br>（附注：在服务端回无任何 `「」` 引号的 `ok` 文本 `srv-ok` 时，既有逻辑 `r_cnt==0` 记为 `llm_quote_verified` 并采用 `srv-ok`——这是 r1 已存在的 `use_llm` 可选分支口径、非 r2 回归改动，且默认 `use_llm=0` 为 extractive；记为低风险既有口径观察。）<br>work 固化 `V-04a` `qa_llm_unauth_fallback` 字段与本轮亲跑 `V-04a` 双端 PASS（1.5953s/1.5915s）一致 | **CLOSED** |
| **F-03**（后端/Notes 来源核验部分：`sv` 默认 1、假 `para_pi` 写 Notes、格式 `"manualtxt"`、新卡即时 `needs_relocate`） | `vocabulary.at:228` `sv` 默认与 catch 均改 `0`；显式 `sv==1` 时 PDF 须 `lj!=""` 且 `pdf_source_ok`，非 PDF `lj!=""` 走 `ac_verify_locator(bid,bsh,lj,quote)`（含 quote 相等与窗口/CFI 核验），TXT `lj==""` 走 `para_pi` 原始行下标在界、非空行 trim 含 `quote` 否则 `source_verify_failed`（`vocabulary.at:256-267`）；`bfmt` 改为 `bfmt = "" + bobj.format`；`vocab_revisit`（`:602,639` 起）对 TXT `lj==""` 核 `source_hash` 与同 `para_pi` 行含 `q`；`note-preview` TXT 分支验 `raw_pi>=0`、行在界且含 `q` 后才传 `loc_param=""` + `para_ch/para_pi`。`V-06a` 新增对应正负测试 | **口径先核**：`paragraph_index`/`para_pi` 在 `library.at:1363-1368` 明确定义为 `body.split("\n")` 的**原始行下标**（`lines[pi]` 非空且 trim 后与锚文本相等）。本轮 TXT `assist-txt.txt` 第 1 章 body 第 0 行是首段正文（标题在 `title` 字段不在 body 首行），英文句 `A quiet brook…` 在原始行下标 **`pi=2`**（第 1 行是空行），因此测试的 `pi_real=2`、后端 `split("\n")[pi]` 与 `library` 行号口径三者一致。<br>**复演 C（`r2_probes.py` Part B，真实预编译 Notes 服务）**：<br>负例 4 项（均 `sv` 场景不同）：① `para_pi=999, source_verified:1` → `ok:false, code:"source_verify_failed"`、不建卡；② **`para_pi` 为另一已存在的非空行下标（非空但不含 `quote`）且 `sv:1`**（r1 未测的“合法范围内错段”变体）→ `source_verify_failed`；③ `para_pi` 指向**空白行** 且 `sv:1` → `source_verify_failed`；④ **省略 `source_verified`** 传有效行 `para_pi` → `ok:true` 但存 `source_verified:0`，随后 `note-preview` 返回 `ok:false, code:"source_unverified"`。<br>正例：合法 `pi=2` 含 `tq` 行、`source_verified:1` 加卡（`word` 唯一标记）→ `ok:true`、例句 `format:"txt"`（`"manualtxt"` 已消除）、`source_verified:1`；API `GET /vocab/revisit` 返回 `revisit_ok:true, needs_relocate:false, locator_json:"", quote==tq`（原书未改，不再误报 `needs_relocate`）；`note-preview` 返回 `ok:true` 且调用前/后上游 Notes 条数 **0→0**；`note-save`（扁平 `intent_id`）返回 `status:"confirmed"`；上游 Notes 实收恰 **+1 条**（0→1），该笔记 `source.quote` 逐字等于 `tq`、`source.locator.kind="reader_para"` 且 `value` JSON 内 `para_index=2`、`chapter_number=1`。<br>EPUB 假 quote 定位器由 work `V-06a` 两轨断言 `f03_wrong_quote_code=source_verify_failed` 并获本轮亲跑 PASS。<br>**API/后端与 Notes 落盘目标全部达成**；但该 TXT 卡在**阅读壳 UI 点「回书中」**时暴露出新集成断点，另立 **F-07**（见 §6） | **CLOSED（API/后端与 Notes 落盘层）；UI 消费端断点另列 F-07** |
| **F-04**（`V-04a` 进度写入失败未断言、`pch=0` 回退越界） | 测试 `set_progress_chapter` 改 `font_size:"medium", line_height:"comfy", paragraph_index:-1, para_text:""` 并硬断言写入接受与 GET 回读 `chapter_number==ch`；`reading_query.at` `effective_max_chapter` 在 `pch<=0` 且 `mx>1` 时夹紧 `mx=1`；`V-04a` 增 `pch=0` 预探与存进度后 `cur3` 夹紧断言 | **复演 D（`r2_probes.py` Part A F04 段，全新隔离上下文）**：<br>1. 无任何进度记录时传 `current_chapter:3` 查后章词 `青玉简`：期望不搜后章；实测 `ok:true, max_chapter:1, chapters_searched:[1], has_evidence:false, citation_count:0`（r1 时为 `max_chapter:3`、后章 2 条引文，现已堵住）。<br>2. 直接调用测试内修正后的 `v.set_progress_chapter(ctx, bid, 1)`：返回 `{"ok":True,"readback_chapter":1}`（无 AssertionError，证明写入与 readback 断言通过）；再传 `current_chapter:3` → `max_chapter:1, chapters_searched:[1], has_evidence:false`。<br>3. 再写进度章 `2`（`set_progress_chapter` 同样成功 `readback_chapter:2`），传 `current_chapter:3` → `max_chapter:2, chapters_searched:[1,2]`（按 `min(current,进度)` 夹紧，符合修订 2 表）。<br>work 固化两轨 `V-04a` `progress_write` 均为 `{"ok":true,"readback_chapter":1}`、`no_progress_max_chapter:1` | **CLOSED** |
| **F-05**（reviewer 首跑 `V-06d` 外层 10.3499s 超测试纪律） | 测试 `V-06d` 两处轮询 `wait_for_timeout(80)` → `40`；r1 `10.3499s` 与 partial `7.9884s` 保留在 r1 Review 与报告 §12；work 重跑全量正式批与预构建 | reviewer 本轮亲跑全新完整统一批：① `vue` 批 `V-06d` 外层 **`3.6004s`**；② `vm` 批 `V-06d` 外层 **`7.9044s`**（该批 max 为 `V-07a` **`8.6195s`**，`resource_wait_s` 仅 `0.049s`）。本轮 reviewer 亲跑的 **72 次新叶执行 72/72 ≤10s**（`vue` max 4.6353 / `vm` max 8.6195），无新增超线需要保留；work 新固化 72 份亦 72/72 ≤10s（`vm` `V-06d` 7.4355s）。r1 `10.3499s` 首跑历史经核在 r1 Review 与报告 §12 原样保留未抹除 | **CLOSED** |
| **F-06**（损坏 grant/scope 文件 `RemoteDisconnected`） | `assist_settings.at` grant 分支先查 `.sha` 存在、读非空 `.sha`（空则 `grant_corrupt`），字段提取全包 `try`（`parse_ok` 否则 `grant_corrupt`），再交 `grant_consume` 核原始 sha 后原子改名；`reading_query.at` scope 文件读取/字段/`to_int` 全包 `try`（`tok_ok` 且 `book_id` 匹配且 `tmax>0` 才生效） | **复演 E-1（scope 文件，`r2_probes.py`，HTTP 200 解析成功、不断连）**：写入 `sg-bad1.json` = `"{corrupt-scope"`，查询 `scope_token:"sg-bad1"`、`current_chapter:3`（此时已存进度章 2）→ HTTP 200、`inner_parse_ok:true`、`max_chapter` 保持 **2**（未越权扩到 3）、`chapters_searched` 不含后章；传路径样式 `scope_token="../assist-settings"`（该目标 JSON 文件真实存在但缺 `book_id` 字段）→ `try` 捕获 `tok_ok:false`、同样 HTTP 200 合法 JSON、`max_chapter` 保持 2；后端后续 `/api/library/books` 返回 **200**。<br>**复演 E-2（grant 文件，在 `network_enabled:1, allow_loopback_providers:0, free_dict_enabled:0` 下跑 `r2_supplement.py` Part C，确保过总开关门进入 grant 分支且本地拒绝零外发）**：4 类情况均 **HTTP 200、`inner_parse_ok:true`、`external_sent_count:0`、无 `transport_error`、令牌未被消费（`.used` 文件不存在）、后端健康 200**：<br>① `corrupt_json`（`.json` 写坏）：`row_code="grant_corrupt"`；② `missing_sha`（删 `.sha`）：`grant_corrupt`；③ `wrong_sha_content`（`.sha` 写 64 个 `0`）：sidecar 返回 `grant_payload_mismatch` 被 `authorize_request` 统一映射为具名拒绝码 **`grant_already_used`**（`co.ok != true` 分支映射，属可接受具名拒绝集合，绝无 panic/断连）；④ `tampered_json_provider`（改文件内 provider 并用同 provider 调用）：先触发 `request_sha256` 比对不符返回 **`grant_request_mismatch`**。若改 `.json` 内其它字段不改请求 sha，`grant_consume` 的 raw sha 校验兜底拒绝。<br>work 固化 `V-02c` 的 `corrupt_grant_code=grant_corrupt`（测试在 `network_enabled:1` 下执行，路径正确）两轨 PASS | **CLOSED** |
| **N-01**（SD-01 `Encrypted=1`/MDD/timeout 不符） | SD-01 §3 改为支持 `Encrypted="0"`/`"2"`，`encrypt & 1 != 0`（含 `1`/`Yes`/`3`）拒 `mdx_encrypted_password`、不支持 `.mdd`；Plan §5/SD-01/`engine.rs:288` timeout clamp 统一为 `1000..20000` | 逐字核对 `docs/specs/reader/assisted-reading.md:24` 与 `engine.rs:1422-1429,1461,288` 一致；`MDD` 不再声称支持 | **CLOSED** |
| **N-02**（`V-05b` 语速 70% 笔误） | SD-01 改为 `60%（rate_x100:60）` | `assisted-reading.md:71` 现为「在语速 60%（`rate_x100:60`）下」，与 `verify_assisted_reading.py` `rate_x100:60, sleep_seconds:1.0` 一致；70% 字样已消失 | **CLOSED** |
| **N-03**（20 张截图 `sha_matches_leaf_record` 有 null） | 修正提取脚本口径使 `shots` 匹配 | 本轮重算：20 张固化 PNG 文件 sha 与 `evidence-meta.json` `sha256` **20/20 相等**，`sha_matches_leaf_record` **20/20 全为 `true`**（无 null/false）；报告 §10 的 20 个路径全部存在、表内 sha16 与真实 PNG 及 meta 全部匹配 | **CLOSED**（curated 换图带来的 N-04/小注见下） |
| **N-04**（暗色态外层壳抽屉/顶栏仍浅色） | 未改前端壳（`reading_page.at` 0 diff） | 仍为非阻断观感现状；`V-07a` 回执（本轮新亲跑亦 PASS）仍确认 `dark_class_added:true` 与 `engine_theme_dark:"dark"`（内层阅读引擎暗色真实生效）。注意本轮 curated 20 张中 `V-07a` 换成了 `v07a-1200-light-drawer` 图（原 `dark-drawer` curated PNG 被替换，暗色帧仍在原运行叶目录/测试断言中），报告 §10 已同步换成新文件名与正确 sha16（无断链/错哈希），但报告正文未专门回应 N-04。维持 r1 的**非阻断观察项**定位 | **未变（非阻断观察保留）** |

## 6. 本轮新发现 F-07（阻断项）

### F-07（Medium / 阻断 AC-04 `回书中` 动作）：阅读壳「回书中」按钮只按 EPUB canonical `locator_json` 处理，对修订 2 合法的 TXT 段锚回访响应报错 `回访响应解析失败` 且不回跳

- **严重度**：Medium（复习卡上明示且常显可用的「回书中」动作在合同已支持并已核验通过的一类来源卡上必现失败，给出误导性的「解析失败」提示且停在原处）。
- **违反准则/不变量**：
  - AC-04：「复习与显式写 Notes 各自可重开、可回访」；
  - Plan `plan_revision: 2` §5 界面表 `右下 · 复习`：「记住、再练、**回书中**、加入笔记分别执行」；§5 冻结表 `生词卡与 Notes 意图`（修订 2 刚写入的合同）：「**回书中先按来源类型复核（EPUB canonical 定位器、PDF 原件复核、TXT 同 `para_pi` 行含 `quote` 且 `source_hash` 一致）**」；
  - review skill：检查实际公共入口（UI 按钮调用点）与受影响 AC 的可验证结果，区分反例与对照，不能仅凭 API 测试计数给过。
- **代码位置与根因**：
  1. `src/back/vocabulary.at:639-670`（`vocab_revisit` TXT `lj==""` 分支）：复核通过后返回 `{"ok":true,"revisit_ok":true,"needs_relocate":false,"book_id":...,"chapter":1,"locator_json":"","quote":"<tq>"}` —— 这是修订 2 合同明确规定的合法成功形状（TXT 无 canonical `locator`，`locator_json` 为空串）。
  2. `src/front/pages/reading_page.at:4290-4295`（`.AssistVocabReload`）：请求 `/vocab/list` 时传 **`book_id:""`** 加载全部生词卡进复习闪卡，不按当前书或是否 EPUB 过滤；`reading_page.at:3165-3170` 的 `#as-btn-vocab-revisit`「回书中」按钮**没有 `disabled` 门**，任何显示的卡都可点击。
  3. `src/front/pages/reading_page.at:4372-4414`（017 新增 `.AssistVocabRevisit`）：在 `ro.revisit_ok == true` 分支里先设 `.as_flash_status = "原句出处核验通过，已返回原处"`，随后**无条件**执行：
     - `:4385-4388` `let lj = "" + ro.locator_json`（TXT 为 `""`）→ `let lo = json.parse(lj)` → `lo.quote` 与 `lo.resource.spine_index`（对空串/Null 访问必抛异常或得无效值）；
     - `:4405` 只构造 EPUB 引擎命令 `assistCmdEnqueue(.epub_sid, "assist_query_jump", pl)`（`.epub_sid` 是 EPUB 会话 id，TXT 原生阅读页无此 EPUB 助读引擎目标，handler 也没有 TXT 原生章节/行跳分支）；
     - 异常落入 `:4414` 的 `catch { .as_flash_status = "回访响应解析失败" }`，覆盖掉先前设置的「已返回原处」，用户看到解析失败提示且页面位置不变。
  4. 同模式对 PDF 分支也需一并核查：后端允许 `pdf_source_ok` 通过的 PDF `lj` 存成 `source_verified=1` 并在 `vocab_revisit` 返回 `revisit_ok:true`（`lj` 为 PDF range locator 值而非 EPUB `reader-locator` 的 `resource.spine_index` JSON 结构），该 UI handler 同样未按 PDF 页码跳分支处理。本轮 PDF 项为代码审查风险提示，TXT 项已由下方实机复现确证。
  5. **测试覆盖空洞**：`grep -n "as-btn-vocab-revisit" tests/product/verify_assisted_reading.py` 返回 **0 行**——正式脚本从未在 UI 上点击过「回书中」按钮（连 EPUB 正常路径的该按钮跳转也未做过 UI 断言；`V-06c`/`V-06a` 只直接调后端 `vocab/revisit` API）。因此 `V-06a` 的 TXT 正例在 API 层全 PASS 却完全漏过了按钮消费端。
- **精确复演输入与命令（reviewer 自写实机 UI 脚本）**：
  - 脚本与产物（均在 reviewer scratch，工作树外）：`D:/autostack/plan-artifacts/reader-017/review-r2/probes/r2_supplement.py`（Part E，运行记录在其输出 JSON 的 `ui_txt_revisit_loaded` 键；早期未等页面加载完的首测脚本 `r2_probes.py` Part B 亦独立复现同一失败文本，故排除页面加载时序因素）。运行方式：在 `D:/autostack/.wt/reader-017/auto-reader` 下执行 `python -B D:/autostack/plan-artifacts/reader-017/review-r2/probes/r2_supplement.py`（零构建；Bash 总耗时 **6.418s**，脚本内总耗时 **6.057s**，本 Part E 在全新 `CaseContext` `profile="vue"` 中运行）。
  - 步骤与数据（`assist-txt.txt` 种子书，`book_id="18f4134b-c793-450d-819f-3b1dea1be123"`，`source_hash="ph1:291:-129689209"`，固定样本 book_id 跨隔离实例稳定）：
    1. 后端 `POST /api/reader/assist/vocab/add`（`input_json`）加一张**已核验 TXT 卡**：`word="zzuianchorverifyonly", meaning="m", sense_key="s-ui-only", book_id=<上述TXT bid>, source_hash=<上述bsh>, chapter=1, locator_json="", para_pi=2`（正文 `split("\n")` 下标 2 的行 trim 后为 `A quiet brook runs beside the meadow in spring.`）`, quote="A quiet brook runs beside the meadow in spring.", sentence=同 quote, source_verified=1`。加卡返回 `ok:true`。
    2. 阅读壳打开 `ctx.ui_origin() + "/#/book/<TXT bid>/chapter/1"`（`vue` Chromium 预构建 Vite UI + 真实后端），`page.wait_for_function` 等到 `document.body.innerText` **不含 `正在打开...` 且包含 `林岚把旧布包`**（本轮实测 `loaded_within_10s: true`，页内标题 `第一章 河畔`，底部 `第 1 / 2 章`——**排除任何未加载完成因素**）。
    3. 点击 `#as-top-toggle button`、`#as-tab-vocab button` 进入生词 tab；闪卡列表加载到该卡（单卡上下文计数 `1 / 1`，`#as-flash-word-box` 实测文本为 `zzuianchorverifyonly`）。
    4. 用 Playwright **真实点击 `#as-btn-vocab-revisit button`**（按钮文本「回书中」），等待 800ms 后读取 DOM 状态与页面 hash，并截图。
- **期望结果**：「回书中」按后端已核验通过的 `chapter=1` 与 `quote`（及 `para_pi=2` 行锚）回到原书对应位置（原生文本页定位/显示该句所在段，或给出真实定位高亮），状态提示与「已返回原处/已定位」一致，绝不出现 `回访响应解析失败`，也不误报 `needs_relocate`。
- **实际结果**：
  - 后端 `vocab_revisit` 在点击前确已验证 `revisit_ok:true`（Part B 对同形状卡实测返回 `revisit_ok:true, needs_relocate:false`）；点击按钮后无异常页面崩溃、URL hash 保持 `#/book/18f4134b-c793-450d-819f-3b1dea1be123/chapter/1`，但 UI 未做任何段落跳转/定位；
  - 包含按钮与状态行的外层容器文本实测为（尾部逐字摘录）：
    `…揭示释义再想想记住了下一张回书中加入笔记（预览）朗读单词刷新生词回访响应解析失败`
  - 两次独立探针均在按钮正下方渲染出状态文本 **`回访响应解析失败`**；截图原件存于 `D:/autostack/plan-artifacts/reader-017/review-r2/probes/ui-txt-revisit-after-loaded.png`（第一张 `ui-txt-vocab-revisit-after.png` 亦同），reviewer 已用图像查看工具直接核对截图画面——正文区显示第一章各段原文（¶0、¶2、¶4 段号），右下闪卡 `zzuianchorverifyonly` 下方状态确为灰色小字 `回访响应解析失败`。
- **最小修复与后续检查（不改合同即可闭合，`plan_revision` 保持 2）**：
  1. 在 `reading_page.at` 的 `.AssistVocabRevisit` 按返回形状/书格式分支处理，而不是盲解 `lo.resource.spine_index`：
     - `lj` 为非空 canonical EPUB locator（`lo.resource` 存在）时保留现有 `assist_query_jump` 路径，并作为对照断言；
     - `lj == ""` 或非 EPUB 原生格式（TXT）时：切到后端复核返回的 `ro.chapter`（例如复用原生 `JumpTo`/`chapter_num` 装载与段落/原文行定位，按 `chapter` 与 `para_pi`/行锚或 `quote` 落到原段），清空旧 EPUB 会话命令依赖，给出真实一致的状态提示；失配/无权限时显示真实原因而不是统一吞成「回访响应解析失败」；
     - 顺带核对 PDF `revisit_ok:true` 返回的 `lj` 格式并按 PDF 页码路由（或若合同不允许 PDF 已核验生词卡则与后端 `vocab_add`/`note-preview` 口径统一；按修订 2 §5 原文 PDF 在 `vocab_add`/`vocab_revisit` 中列明了来源类型，因此优先在 UI 支持 PDF 页码跳转或明确按钮不可用边界并经合同修订——优先对齐修订 2 现有文字）。
  2. 增加**真实点击按钮的 UI 断言**（可加入既有 `V-06` 叶且保持该叶外层 ≤10s，或新增 ≤10s 的轻量叶并完整测量）：至少各覆盖一张合法 TXT 段锚卡（点击 `#as-btn-vocab-revisit` 后断言不出现 `回访响应解析失败`、页面/章节视图定位到目标 `quote` 所在内容）和一张 EPUB 对照卡（点击后原句跳转/高亮生效）；失配卡仍显示 `needs_relocate` 与保留摘录。
  3. 因修改 `src/front/pages/reading_page.at` 会改变前端产物与快照 `src`：修复后须**重新运行显式官方预构建**生成新 `delivery.json`（绑定新 `source_fingerprint`、UI/脚本/回执哈希），在 scratch 新目录跑全量双端 36 叶统一批（全叶外层 ≤10s），并同步 `docs/reports/reader-017.md` 与 `evidence/017/` 证据（保留本轮 reviewer 已测数据作为 r2 历史记录）。顺手闭合下方非阻断文档小句（ND-1～ND-3）即可在 r3 复审一并核验。

## 7. AC、任务与 `plan_revision: 2` 修订有效性评估

### 7.1 `plan_revision: 2` 正式修订有效性（skill revision route 评估）

**结论：修订程序与证据重绑本身成立且有效，闭合了 r1 要求的正式合同修订路径；本轮 `needs_fix` 针对的是尚未对齐该合同的 UI 代码入口，无需 revision 3（除非负责人主动改合同）。**

- **程序与范围核对**（本轮对主检出 `6d333168..6db21572` Plan diff 逐行核验）：
  - frontmatter 除 `plan_revision: 1 → 2` 外，`status` 交接后为 `execution_done`、`current_step: 7`、`total_steps: 10`、AC-01～AC-06 编号与文字、§8 `T-00`～`T-09` 定义、`depends_on`、`supersedes_spec_components`、`new_spec_components`、`touched_goals: []` 全部未变（分母未缩水、验收标准未借修订放水——修订反而把授权/来源核验要求写得更严格明确，并诚实收窄了基线本就不支持的 `txt_range`/LZO 正解/未跑 MediaWiki 夹具等字面承诺）。
  - 就地更新位置：`§5` T-00「两端启动与预构建纪律」段补入明确的 Windows 退役条款；本地词典 MDX bullet 改为 LZO 具名拒绝、`Encrypted` 0/2、无 `.mdd`；在线 MediaWiki bullet 如实写未执行本地夹具叶、`需复验`；冻结表 6 行（来源复核与 Notes、网络与授权、外部 HTTP 原语、防剧透问答与语境、生词卡与 Notes 意图）按修订要点更新；新增 `### plan_revision 2 修订说明` 完整记录触发原因（r1 `needs_fix`）、修订条目与代码根修并行、重跑正式预构建与证据重绑承诺。
  - 修订后绑定的 `reviewed_commit=0290aa5a…` 与全新官方 `a01-delivery.json`（manifest sha `a76c0676…`、二进制 sha `a962ebba…`、`source_fingerprint` `0e7080ed…`）以及新脚本 sha `4c8b2ff5…` 一一对应；全部 72 份新正式回执与本轮 reviewer 72 份亲跑回执都使用这套新哈希；§9 `stage: revision`（`plan_revision: 2 (from 1)`）、r1 review（`plan_revision: 1` 保留）、新 work（`plan_revision: 2`）三条回执齐备。满足 skill「semantic revision… invalidates affected evidence」后重绑的要求。
- **修订正文与实际代码/测试一致性抽查**：
  - `来源复核与 Notes 约束` 行：EPUB 问答 `epub_range` CFI 过 `locator_verify_core` 且 `locator.quote==quote`（与 `reading_query.at:134-150` 一致）；TXT `txt_para` 查词核验 `source_verified:true` 且 `txt_para` 本身 `save_source_enabled:false`（与 `assist_common.at`/`dictionaries.at:1113` 一致）；TXT 生词 Notes 走行级核验 `locator="" + para_ch/para_pi`、`source_verified` 默认 0（与 `vocabulary.at` 实测一致）；PDF 查词复核 `source_verified:true` 非 canonical UI 存来源关闭（与 `V-01d` 一致）；脚注临时查词未核验拒写来源（与 `V-01c` 一致）。**唯一缺口**：该行同表另一行 `生词卡与 Notes 意图` 的 `回书中` 在 UI 按钮消费端未实现 TXT/PDF 分支（即 F-07），属于代码未完全对齐合同而非修订文字与后端矛盾。
  - `网络默认关闭与授权` 行：`loopback` 严格 authority 解析、`!userinfo` 精确 host（表内写「仅 http/https、剥除/识别 userinfo 后 host 必须精确…且不得带 userinfo」）、`127.0.0.1@<外机>`/`127.0.0.1.evil` 非 loopback——与 `engine.rs` `url_host_info` 和本轮 8 种负向变体实测完全一致；`.sha` 先核、损坏 JSON 拒 `grant_corrupt` 实测一致（`.sha` 内容不符走 sidecar `grant_payload_mismatch` 并统一以 `grant_already_used` 具名拒绝，属表列具名码之一）。
  - `外部 HTTP 原语` 行：`redirects(0)` 3xx 不自动跟随、timeout clamp 1000..20000ms —— 与 `engine.rs` 及本轮 301/302/307/308 实测一致。
  - `防剧透问答与语境` 行：`pch<=0` 夹紧 1、有进度夹 `min(current,进度)`、合法 `scope_token` 生效且损坏令牌忽略（本轮实测有效令牌仍可按合同扩到目标章、损坏文件忽略）、`use_llm=1` 按 `selection_context` 粒度授权且失败回合法 JSON extractive——全部实测一致。
  - `旧笔记回归` 退役条款：写入 §5 T-00「两端启动与预构建纪律」段（与 r1 我们裁定的非阻断退役处理逐字对应：脚本与 oracle 零改、N-01～N-05 未执行非 PASS/非实测 SKIP、以预构建 `--inputs` 回归与 `V-06` 覆盖），与代码库实际状态一致。

### 7.2 AC-01～AC-06 映射

| AC | owner_stage | 本轮代码与独立实测证据（亲跑/复用已分别标注于 §4） | r2 状态 |
|---|---|---|---|
| AC-01（本地双词典和在线词典、百科均有成功与失败证据；平台分列） | work（V-01～02） | reviewer 亲跑完整双轨中 V-01（7 叶）与 V-02（6 叶）双端 **26/26 全 PASS 且 ≤10s**（`vue` V-01 max 3.0035 / V-02 max 4.6353s；`vm` V-01 max 7.0709 / V-02 max 8.0656s）；work 固化同 26/26 PASS。F-01 授权门修复并经 8 负向 + 4 重定向 + 3 合法 loopback 正对照独立验证闭合；词典真实外部成功/404、外部样本 sha、5 类容器拒绝、Windows 系统词典拒绝与平台/商业边界（`ownership` 未冒称完整）均核实。 | **PASS**（work/叶级与 F-01 闭合） |
| AC-02（划词、双语、语境解释与本书问答可用，原文可核，未授权不外发） | work（V-03～04） | reviewer 亲跑 V-03/V-04 双端 **16/16 全 PASS ≤10s**（`vue` V-03 max 3.0126 / V-04 max 3.4454s；`vm` V-03 max 6.9415 / V-04 max 7.5146s）。F-02 QA 未授权/HTTP500/坏 JSON/伪造引文各分支均回合法 JSON extractive 原文，`selection`/`selection_context` 令牌粒度与单次重放实测正确；F-04 `pch=0` 与进度夹紧实测正确且 `V-04a` 进度写入断言 `ok:true`；F-01 网络总开关绕过已封死。 | **PASS** |
| AC-03（实际发声与跟随一致，换书/暂停/恢复/下载/停止可验；016 交接真实） | work（V-05） | reviewer 亲跑 V-05（a～g）双端 **14/14 全 PASS ≤10s**（`vue` max 3.9086s / `vm` max 8.4494s）；WinRT WAV `<audio>` 真播放、`last_spoken` 冷重启恢复、`rate_x100:60` 睡眠定时、三态无假播放、缓存篡改重建、016 Range 流交接与离线原子清单均核。 | **PASS** |
| AC-04（复习与显式写 Notes 各自可重开、可回访） | work（V-06） | `V-06a/b/c/d` 在 reviewer 亲跑双端均 PASS ≤10s（`V-06d` 3.6004s/7.9044s），复习去重/异义/冷重启、EPUB 预览 0 写、NotesRelay 503 歧义对账至多 1 条、`source.quote` 纯净与 API 层 TXT 段锚 revisit/Notes 写入均经本轮独立复演通过。但 §5 复习卡「回书中」真实 UI 按钮在合法 TXT 已核验卡上必现 **`回访响应解析失败`** 且不回跳（F-07），而修订 2 §5 冻结了按来源类型（含 TXT）的 `回书中` 与 §5 界面表「回书中」动作。 | **NEEDS_FIX**（仅因 F-07 UI 入口缺陷） |
| AC-05（review：独立上下文复演冻结提交，核查结果、范围差异与图册；未测项不标完整） | review（V-01～07） | 本轮 reviewer（r1 的独立 reviewer resume、非实现会话）在精确 `reviewed_commit=0290aa5a…` 完成基线/祖先链/`wt-guard`/身份 shas/快照一致核验，72 固化回执与 scratch `--collect`、`--self-test` 复核，自跑全量双轨各一批（72 次外层全 ≤10s），对 F-01～F-06 逐条自写独立反例+正对照探针，并通过图像/点击反例发现 F-07；核对了 `plan_revision: 2` 正式修订有效性、`ownership.md` 未变计数与标签、报告 §5 全 72 行数字与 20 截图 sha 一致。 | **review 已执行完毕，裁决 `needs_fix`（`T-07` 保持 `[ ]`）** |
| AC-06（merge：合入组合复跑受影响用例，核对 SD/报告/导航与证据后归档） | merge | 未进入 merge；需先完成 F-07 修复并通过后续轮次最终独立终审 `pass`。 | **PENDING（merge-owned）** |

### 7.3 任务 T-00～T-09 与计数重算

| 任务 | 当前主 Plan 勾选 | r2 reviewer 建议与依据 |
|---|---|---|
| T-00～T-04 | `[x]`（5 项） | **保留完成**：T-00 冻结差异已由正式 `plan_revision: 2` 合同对齐；T-01～T-04 覆盖的 `V-01`～`V-05` 与 F-01/F-02/F-04/F-05/F-06 根修均在双端亲跑/反例中闭合。 |
| T-05（`vocabulary.at`、复习与 Notes 入口贯通） | 当前为 `[x]` | **建议重开为 `[ ]`**：F-07 的 UI 侧 `.AssistVocabRevisit` 在 `src/front/pages/reading_page.at` 属于复习「回书中」入口贯通范围，需让 UI 支持 `vocab_revisit` 的 TXT 段锚返回形状（并核 PDF 形状）及补按钮级 UI 断言。 |
| T-06（双端冻结复跑、证据固化与 SD 准备） | 当前为 `[x]` | **建议重开为 `[ ]`**：改 `reading_page.at` 后须重新官方预构建重绑新 `source_fingerprint`/产物 sha，重跑双端全量 36 叶 ≤10s 并刷新报告与固化证据（保留 r2 本轮已测记录作历史）。 |
| T-07（review） | `[ ]` | 本轮 r2 已执行独立终审并形成 `docs/reviews/reader-017-r2.md`，裁决 `needs_fix`；任务保持 `[ ]` 至下一轮独立终审 `pass`。 |
| T-08 / T-09（merge） | `[ ]` | 不动，留 merge（AC-06）。 |

**计数重算**：work 已完成任务 **`5/7`**（`T-00`～`T-04` 完成，`T-05`/`T-06` 重开），`total_steps` 仍为 **`10`**；主 Plan `status` 回 **`executing`**，`plan_revision` 保持 **`2`**。

## 8. 冻结文档增量、报告/ownership 与非阻断小项

### 8.1 SD-01～04 与 frontmatter 清单核验

- `new_spec_components: [docs/specs/reader/assisted-reading.md]`：存在，`assisted-reading.md:3` 为 `状态：current-state · 2026-12-24`，`plan_revision: 2` 修订标记写入 `:20`（TXT `txt_para` + 行级 `para_ch/para_pi` Notes 段锚与 `V-06a` 实测字段一致）；`Encrypted="1"`/MDD 已更正（:24），语速已更正为 60%（:71），`redirects(0)` 与 timeout `1000..20000` 与 `url_info` loopback 规则均已同步；§10 第 6 条已改为 TXT 段锚生词可预览写 Notes 的准确边界（:104）。不一致小句见 ND-2。
- `supersedes_spec_components` 3 文件：均存在且原顶部状态行未破坏；`epub-engine-reading.md:191`、`notes-featurepack-host.md:130` 的 017 增量节状态行均为 `状态：current-state · 2026-12-24` 且更新了修订 2 TXT 说明；`readest-interface-parity.md:142` 保持 `current-state`（本轮未改，描述仍与实际一致）。`touched_goals: []` 与 `specs.json` 不存在/未改均符合仓库规则。Design/Roadmap/README 状态发布按 skill 与流程归 merge，不在 review 阶段提前发布。

### 8.2 报告、固化证据与 `ownership.md` 核验

- **报告数字一致性**：`docs/reports/reader-017.md` §5.1（36 行 `vue`）与 §5.2（36 行 `vm`）的 `outer/prep/body/cleanup` 四列与本轮新固化 72 份回执按浮点值比对 **72/72 相等、0 差异**；报告中的 max `6.1079`/`9.0182`、墙钟 `91.634`/`167.545` 与 `evidence-meta.json` 和 `summary-run.json` 一致；`V-06d` 在 `vm` 段为 `7.4355s`（与回执精确值一致）。
- **报告截图表一致性**：§10 已改用新的 20 个 PNG 文件名（含 `v07a-1200-light-drawer`、`v07b-settings-375-dark`），本轮核对这 20 个路径全部存在、表内 sha 前 16 位与实际文件 sha 及 `evidence-meta` 全匹配，0 断链/0 错哈希。
- **报告 §12 历史与 pending 表述**：准确记录 r1 Review 路径、`88cbe1af` doc commit、r1 `needs_fix`（`plan_revision:1`、`c0f3391b`）、reviewer 当时 `vue` 36/36 与 `vm` `V-06d` 首跑 `10.3499s` 超线及 partial `7.9884s`（明确声明首跑历史不抹除）；随后如实写 r2 独立复审与 merge 五 checkpoint 留待 r2/merge 追加，work 自评未冒称 r2 或 merge 已通过。
- **旧预构建回归（新二进制复跑）**：`prefs-vue`/`prefs-vm` 各 28/28 PASS exit 0（0 SKIP，墙钟 47.832/51.894s），`docfmt-vue` 27/27 PASS exit 0（75.165s，max 4.7853s），`docfmt-vm` 首轮 26/27 exit 1（150.396s，仅 `F-04b` 回执功能 PASS 但外层 `10.2307s` >10s，body `8.9956s`）与完整重跑 `docfmt-vm-full2` **27/27 PASS exit 0**（146.687s，max `8.5258s`）两轮原样保留。`summary_sha256` 5/5 与磁盘 `summary.json` 相符，016/015 脚本 sha 与基线一致、oracle 未改。维持 r1 裁定：旧套件首跑 `F-04b` 单叶外层超时在完整重跑已消失且回执功能 PASS，**非阻断遗留回归观察**，merge `AC-06` 在合并组合树按预构建复跑受影响组并如实入账即可。
- **旧 `verify_notebook_interop.py` 退役**：维持 r1 非阻断裁定，且修订 2 已把该例外条件正式写入 §5 合同条款（脚本 sha 未变，N-01～N-05 仍未执行且如实记为未执行而非 PASS/SKIP）。
- **`ownership.md`**：`git diff c0f3391b..0290aa5a -- docs/research/readest/ownership.md` 为 **0 行**（未改），r1 已核的 26 行分类（`主操作已有` 3、`部分实现` 18、`未见入口` 2、`需复验` 2、`范围待定` 1）与汇总行 `26|3|18|2|2|1|0`、7 计划行合计 `257|30|91|107|24|5|15` 继续成立；付费 Readest 音色 `范围待定`、BYO TTS `部分实现`、Wikipedia/系统词典 `需复验` 等标签未变，没有把未测/平台/付费项标完整。

### 8.3 非阻断小项（ND-1～ND-4，可在 F-07 修复轮或 merge 顺手清理，不单独阻断）

- **ND-1（Plan §6 与 §5 退役例外句位置轻微不一致）**：修订 2 把旧脚本退役例外写进了 §5 T-00「两端启动与预构建纪律」段，但 §6 引言第 138 行仍保留未加例外的旧句「旧笔记回归执行 `python -B tests/product/verify_notebook_interop.py ...`，另跑 vm，历史 SKIP 单列」，且修订说明写「§5 表格与 §6 车道条款已在上方正文就地更新」。由于 §5 已有显式且更具体的修订 2 例外规则（正文明确 N-01～N-05 记未执行），实际合同优先级清楚、不造成误放行，因此**非阻断**；建议 merge 发布前把 §6 第 138 行末句同步指向该修订 2 退役条款（在归档文本中保持自洽）。
- **ND-2（SD-01 §8 / SD-03 旧句括号残留小措辞）**：
  - SD-01 `assisted-reading.md:79` 仍写「回书中/复习前 `locator_verify_core` 复核」作总述（对 TXT `lj==""` 实际走行+hash 复核；Plan §5 修订 2 同句已正确写成「按来源类型复核」，SD-01 `:20` 与 `:104` 也已写对，故仅为 :79 单句概括未同步）。
  - SD-03 `notes-featurepack-host.md:132` 保留 r1 的括号「`source_verified=0`（临时查词、脚注临时查词、PDF/TXT 未获 canonical 定位来源）」——主条件 `source_verified=0` 被拒 `source_unverified` 本身为真（后端 `sv==0` 在最前面统一拒），但括号把「PDF/TXT 未获 canonical」一概等同于 `source_verified=0` 略不精确（API 核验通过的 TXT/PDF 例句 `source_verified` 为 1），好在紧随其后的新 bullet（`:137` `生词 source_verified 与 TXT 段锚一致性（plan_revision: 2）`）已把三种格式精确口径写清。修复 F-07 涉及 SD-01 §8 回书中文案时可顺带把这处措辞对齐（也正好能写清 UI 回书按钮对 TXT/PDF 的真实跳转行为）。
- **ND-3（报告 §10 末句概括小措辞与 N-04 未落文字）**：报告 §10 末行仍写「逐张…原始叶 `details.shot.sha256` 对照」，而本轮 20 张中有的来自 `details.shots[]`（`sha_matches_leaf_record:true` 已由新提取器正确核对）；另 r1 的 N-04（暗色态外层壳浅色）代码未变且未在报告文字中提及，而 curated `V-07a` 换成了 light-drawer 截图。均为展示/说明层面小项，不影响测试断言或 PNG 哈希真实性；merge 发布时顺手把「`details.shot.sha256`」改成「叶回执截图 sha（`shot`/`shots[]`/`shot_before`）」并可用一句话说明 N-04 观感观察即可。

## 9. 留交 merge（T-08/T-09，AC-06）的待办收尾门

前置条件：先闭合本轮 **F-07** 并由后续独立复审给出最终 `pass`（`reviewed_commit` 将绑定修复后的新提交）。在取得最终 `pass` 后，merge 只拥有以下明确的收尾门：

1. **合并与组合复验（`prepared`/`landed`）**：合入 `main` 后记录 `landed` 提交，按合规零日测体内构建的预构建方式在合并组合树上复跑受影响共同入口（017 双端正式 36 叶统一批全部 ≤10s、015 偏好预构建组、016 受影响预构建组——含核 `docfmt-vm` 是否有外层超时波动并保留各轮原始汇总）；确认脚本/harness/manifest/二进制 sha 绑定一致、F-07 新 UI 回跳断言在合并树生效。旧 `verify_notebook_interop.py` N-01～N-05 未执行原因继续如实携带（不写成 PASS/实测 SKIP）。
2. **canonical_verified**：核对 SD-01～04 与最终交付行为一致（含 `回书中` 各来源 UI 行为、修订 2 `txt_para`/段锚、`epub_range` CFI、LZO 具名拒绝、MediaWiki 未跑夹具、Encrypted 0/2），并执行仓内对应的规范状态/`canonical_verified` 核对步骤；报告 §12 按真实 merge 进度记录，不提前填写。
3. **归档与导航发布（`archived`）**：将 Plan 归档至 `docs/plans/archived/017-assisted-reading.md`，同步更新指向非归档路径的真实链接（与 r1 已列相同位置，本轮未变）：
   - `docs/README.md:22`（当前仍为 `drafting · 0/9` 与 `plans/017-assisted-reading.md` 链接，须最小补丁改为交付后状态与归档路径）；
   - `docs/roadmap-v0.6.md:50`（**主检出该文件有用户 WIP，只准最小补丁改 017 行链接与状态，严禁覆盖用户未提交改动**）；
   - `docs/research/readest/ownership.md:13` 与 `:110` 的 `../../plans/017-assisted-reading.md` 链接；
   - `docs/design/reader-ui/README.md:15,24,25` 的 3 处计划链接；
   - SD-01～04 中 4 处 `../../plans/017-assisted-reading.md`（`assisted-reading.md:3`、`epub-engine-reading.md:191`、`notes-featurepack-host.md:130`、`readest-interface-parity.md:142`）改为指向 `../../plans/archived/017-assisted-reading.md`；
   - 交付报告 §12 追加 r2/r3 独立 review 链接与裁决、merge checkpoint 与归档链接，保持历史 review 文件与历史 §9 回执不删不改。
4. **证据留存与保护清理（`cleaned`）**：按仓库留存策略保留具名正式证据、回执/sha 元数据、固化截图及历史超线记录（含 r1 reviewer `V-06d` 10.3499s、work 预构建旧回归各轮记录、r2 评审与后续轮次 Review）；按流程在完成归档/提交核验后运行 `wt-guard.ps1` 确认无 reparse point，再清理 `D:/autostack/.wt/reader-017/auto-reader` 工作树与不再需要的临时 scratch（reviewer 的 r1/r2 scratch 目录 `D:/autostack/plan-artifacts/reader-017/review-r1/`、`review-r2/` 属临时测试产物，具名报告证据已自包含在本文或 git 固化证据中，可按留存策略保留 manifest/报告或清理 scratch 临时运行子目录），并在 §9 / merge 报告如实记录实际清理结果与任何残留项。全程不得干预其他 agent 的进程与工作目录。

## 10. 供主代理粘贴的 Plan §9 r2 `stage: review` 回执草稿

在将本 Review 文件作为 `reviewed_commit=0290aa5a…` 之上的**独立纯文档提交**后，把 `<review-doc-commit>` 替换为该纯文档提交 SHA，追加到主检出权威 Plan §9（其余回执原样保留）：

```text
- 2026-12-24 · stage: review | review_scope: final | plan_id: READER-017 | plan_revision: 2 | outcome: needs_fix | reviewed_commit: 0290aa5a2287b5de68d42139a14c8167981d534b | review_doc: docs/reviews/reader-017-r2.md @ <review-doc-commit> | affected: AC-04（F-07 复习卡「回书中」UI 按钮），AC-05；T-05/T-06 reopen（T-00～T-04 保持 [x]，work_tasks 重算 5/7），T-07 保持 [ ]，T-08/T-09 与 AC-06 仍留 merge；plan_revision 保持 2 无需 bump | reviewer: Kimi Code 独立 reviewer 子代理（自 r1 resume 的独立非实现会话上下文，非实现会话自检） | next: Plan status 回 executing；仅修代码/前端对齐修订 2 合同（不重改 AC）：修复 src/front/pages/reading_page.at .AssistVocabRevisit（当前 :4372-4414 对 ro.locator_json="" 盲解 lo.resource.spine_index 并在 catch 报「回访响应解析失败」，且只发 EPUB assist_query_jump），使修订 2 合同下的合法 TXT 段锚卡（vocab_revisit 返回 revisit_ok:true, locator_json:""）点击 #as-btn-vocab-revisit 后真实按 chapter/行锚/quote 回到原文位置（并核查 PDF 已核验卡分支），补真实点击按钮的 UI 断言（TXT 卡 + EPUB 对照卡，叶外层 ≤10s）；顺手对齐 SD-01:79 与 SD-03:132 概括小句（ND-2）。因改前端源文件，需重跑官方完整预构建重绑新 manifest/source_fingerprint/产物 sha 并跑全新完整双轨 36 叶统一批（全叶 ≤10s）后交 r3 独立复审。本轮已闭合项：r1 F-01～F-06 经 reviewer 独立反例+正对照在新二进制 a962ebba… 上全部验证 CLOSED（含 8 种 spoof URL 全 network_disabled 零 LAN、301/302/307/308 均不跟随零 LAN、127.0.0.1/localhost/[::1] 合法 loopback 正对照全通、QA 未授权/HTTP500/坏 JSON/伪造引文均合法 JSON extractive、selection 令牌拒 QA context_not_granted 零请求且 selection_context 单次令牌首发 1 次重放拒 grant_already_used、vocab_add sv 默认 0 与错行/空行/999 拒绝且合法 TXT 写真实 Notes para_index/quote 一致、pch=0/进度夹紧与 V-04a 进度断言通过、损坏 grant/scope 文件 HTTP 200 具名 JSON 无断连）；plan_revision: 2 正式修订程序与证据重绑有效；reviewer 亲跑全新完整统一批 vue 36/36 PASS（max 4.6353s、wall 86.205s、resource_wait 0.048s、exit 0）与 vm 36/36 PASS（max 8.6195s、V-06d 7.9044s、wall 164.707s、resource_wait 0.049s、exit 0），72/72 亲跑与 72/72 work 固化外层均 ≤10s；自测 9/9 PASS、scratch collect 双轨 exit 0。非阻断 ND-1/ND-3 与 016 docfmt-vm 首跑 F-04b 10.2307s（full2 27/27）及旧 verify_notebook_interop 退役口径按 Review §8/§9 留 merge。
```

## 11. 提交与基线完整性核验

- 本文件写入前：`git rev-parse HEAD` = **`0290aa5a2287b5de68d42139a14c8167981d534b`**，`git status --porcelain` 为空，已跟踪 `git diff` 为空；r1 评审文件相对 `88cbe1af` 0 行改动；`wt-guard` clean；快照 `src` 与工作树 `src` 0 差异；`review-r2` 无残留测试/浏览器进程。
- reviewer 在工作树内只创建 **`docs/reviews/reader-017-r2.md`** 这一个新文件，未执行任何 git 暂存或提交操作。落盘后的最终 `git status --porcelain`、HEAD 与 `wt-guard` 检查结果见 reviewer 交接回复（确认 `status --porcelain` 仅 `?? docs/reviews/reader-017-r2.md`、HEAD 未变）。
