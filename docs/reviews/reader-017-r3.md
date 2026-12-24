---
plan_id: READER-017
plan_revision: 2
review_scope: final
verdict: needs_fix
reviewed_commit: 9e2aed1be3e5ca4d3437908018662b0e09699ff4
reviewed_at: 2026-12-24
---

# READER-017 · 独立终审 r3（final · 第 3 轮有界复审）

- **裁决**：**`verdict: needs_fix`**（`review_scope: final`，`plan_revision: 2` 保持不变）。`reviewed_commit` 固定为 **`9e2aed1be3e5ca4d3437908018662b0e09699ff4`**。
- **一句话定性**：**产品层面的 F-07 已确认修复并闭合**（reviewer 用 r2 原输入实点「回书中」已正确定位 TXT 原段，EPUB/PDF 对照亦闭合，F-01～F-06 在新二进制上未回退）；**但按 `test-discipline.md` 的硬计时门仍不能给 `pass`**——本轮 reviewer 亲跑的完整 `vm` 36 叶统一批中，有 **2 个新叶外层墙钟超过 10.000s**：**`V-06d` = `11.1071s`**、**`V-07a` = `10.207`**（脚本 `round(...,4)` 后 JSON 值即 `10.207`，等于 4 位小数 `10.2070`）。两叶子进程内功能断言均 `PASS`、`error` 空、`cleanup_errors=[]`（72/72 子进程回执功能全 PASS），收集器按 `outer_wall > 10.0s` 判收集 FAIL（34/36，exit 1）。
- **为何不放行也不重刷**：`test-discipline.md`（2026-11-14 用户裁定）明确规定「Review must return **needs_fix**, not pass or a nonblocking suggestion, for a new case exceeding 10 seconds」，本轮任务也明确要求「若你亲跑某叶 >10s 请按纪律原值记录并裁决，不要为了过线反复刷跑掩盖」。因此 reviewer **没有**为追求 `vm` 变绿而再跑第二轮完整 `vm` 批；首次完整 `vm` 批的 `summary.json`、全部 72 份回执和 wrapper 日志原样保留在 `D:/autostack/plan-artifacts/reader-017/review-r3/runs/vm/`（仅在**复制到 scratch 另一目录** `collect-review-vm` 上重放 `--collect` 验证收集器确定性），超线两叶的精确原值与负载上下文已固化在本文。
- **关于超线的负载与结构背景（如实并列，不作为豁免理由）**：
  - `vm` 批 `summary.json` 自带 `occupancy`：批前 `resource_wait_s = 41.375s`（`occupancy_at_start.count = 2`，为外部 `rustc.exe` 编译 `dsh-cmp-109-…` 任务 PID 30280/34552；`occupancy_at_end.count = 0`），即开批前外部编译刚结束，但批后/批中系统仍有明显并发负载（批结束时刻附近实测 CPU 1s 负载 **58.1%**，存在他方 `m6_daily_editing.py --render av`（桌面 AV 测试）、`python -m unittest tests.test_dsh_109…`、`test_search_transfers.py --prepare` 等并发进程；另在我方 `vm` 结束后不久的进程扫描中观察到非我方启动的 `review-r3/reviewer-r3-own/probes/` 下两个 F-07 场景 Python 探针进程与 `DeepSeek Harness.exe`，它们数秒内自行退出——**reviewer 未启动、未停止、未干预它们**，其精确创建时间未能读到，故不对它们是否精确重叠 `vm` 窗口作无据断言）。
  - 同时结构性余量变薄也是事实：r3 把 3 组 UI 回访（EPUB、TXT、篡改负向）折进既有 `V-06d`、把 PDF UI 回访折进 `V-06c` 后，`V-06d` 的 `vm` 外层在 work 正式批中已从 r2 正式批的 `7.4355s` 升到 **`9.105s`**（body 从 `6.27s` 量级升至 `7.7501s`，距 10s 余量仅约 0.9s），`V-06c` 在 reviewer `vm` 批中也达 **`9.1811s`**（余量约 0.82s）；work 正式 `vm` 批的 `V-02f` 更达 **`9.9685s`**（余量 0.0315s）。可见正式批 `vm` 已整体贴近 10s 上限，外部负载稍抬即超线。
- **剩余阻断（仅计时门一项）与后续路由（主代理/编排器执行；reviewer 未改 Plan、未提交任何文件）**：
  - 只需做**纯测试脚本编排/计时开销优化**（`tests/product/verify_assisted_reading.py`），**保持全部现有断言原样、保持 `LEAVES` 恰 36 叶、`plan_revision: 2` 与产品/合同不变**；不需要改 `src/` 产品代码，因此**无需重跑 cargo/gen-vue/vite 预构建**，后端二进制 `a5f3dab7…` 与官方 `a01-delivery.json`（`inputs_sha256` `5b79dc0a…`）可原样复用，仅 `script_sha256` 随测试脚本更新（新正式回执需全部统一为新 `script_sha256`）。
  - **主 Plan 路由建议**：主检出 Plan `status` 回 **`executing`**，`plan_revision: 2` 保持；只重开 **`T-06`**（改回 `[ ]`，work_tasks 由 `7/7` 重算为 **`6/7`**：`T-00`～`T-05` 保持完成 `[x]`，`total_steps` 保持 `10`，`current_step` 按主代理重开步口径回填）；`T-07` 保持 `[ ]`，`T-08`/`T-09` 保持 `[ ]` 留 merge。`AC-04` 产品行为本轮已实证闭合（但见 AC 表，整体 Plan 因 `AC-05`/测试纪律计时门不放行）。
  - 修复方必须**把 r3 本次 reviewer `vm` 首跑 `V-06d=11.1071s`、`V-07a=10.207s` 原值及回执阶段值补记入 `docs/reports/reader-017.md` §12（与 r1 `10.3499s` 并列保留，不抹除）**，并在机器负载受控（记录 `resource_wait_s` 与外部并发任务）下提供**新的全量双端 36 叶正式批且每叶 `outer_wall_s <= 10.000`**，交下一轮独立复审（r4）在**受控/干净负载窗口**亲跑全量 `vm`（及 `vue` 核对）确认 72 次外层全 ≤10s。
- **关于「第 3 轮有界预算」的明确回答**：本轮已是约定的第 3 轮终审，裁决已发出 `needs_fix`（不再属于 r3 内可直接 `pass` 收尾）。若严格按 `test-discipline` 不放行超 10s，则**还需要一次窄口径的 r4 复审**——建议主代理/编排器显式批准**一次、有硬上限（仅 1 轮）的窄口径 r4 计时门复核**：范围仅限「`V-06d`/`V-07a` 等叶测试编排开销优化 + 保留原断言 + 新脚本 sha 全量双端 ≤10s 证据 + reviewer 干净窗口亲跑复核」，后端二进制与合同不动、零构建，不做开放式反复修测。若产品/计划负责人不愿增加 r4，只能由其显式修改/豁免计时纪律裁定（reviewer 无权自行豁免）。

## 1. Reviewer 身份、能力边界与本轮特殊过程记录（透明说明）

- **Reviewer 身份**：Kimi Code 独立 reviewer 子代理（非人类评审员，底层模型具体版本号未披露），是 **r1/r2 同一独立 reviewer 的 resume 会话**（保留 r1/r2 反例探针上下文），**始终不是实现会话、未参与任何代码或测试编写**。本轮按独立反例与实机验证裁决，未向 `pass` 压力妥协。
- **平台与能力边界**：本机 Windows，`vue` = Chromium（预构建 Vite 前端与引擎页），`vm` = 桌面 AV WebView2（预编译路由 + CDP）；macOS/iOS/Android、移动锁屏/车载/后台播放、付费 Readest 音色、真实外部商业 LLM 未测。loopback OpenAI 兼容端点与 reviewer 自建本地 HTTP server 均为本机模拟（费用 0）。
- **硬写入纪律**：工作树内唯一新增文件为本文件 `docs/reviews/reader-017-r3.md`（保持未跟踪，不 `git add`、不 `git commit`、不 `checkout`/`reset`/`stash`）。r1/r2 Review 文件核验零改动：`git diff 88cbe1af… 9e2aed1 -- docs/reviews/reader-017-r1.md` = **0 行**，`git diff 2672924f… 9e2aed1 -- docs/reviews/reader-017-r2.md` = **0 行**（`2672924f14d71a1bf6c3d1a8a140903ce083b1d2` 已核为仅含 r2 Review 275 行的纯文档提交）。未修改任何代码/测试/SD/报告/证据/Plan；主检出只读未动。所有探针脚本与输出均在 `D:/autostack/plan-artifacts/reader-017/review-r3/`（**未覆盖 `review-r2/` 的任何原始证据文件**；`review-r2` 只被只读引用过对照值）。
- **本轮探针运行过程的两个真实插曲（如实固化，避免与产品失败混淆）**：
  1. 首跑浏览器探针（`probes/r3_probes.py`，Bash 总耗时 6.191s）在 Probe 1 的 `chromium.launch` 处抛 `Connection closed while reading from the driver`（0 个产品断言失败），当时系统可用内存仅 **5.0 GB / 34.16 GB（占用 85.4%）**、他方 `cargo build --release --bin auto-scape` 正在链接（PID 31804 等持续 145s+）。`CaseContext.__exit__` 已清理后端上下文，失败目录保留在 `review-r3/probes/p1-ctx`。
  2. 随后在同一 Python 进程内连续跑 3 个 `CaseContext` 的浏览器脚本（`probes/r3_ui_probes.py` 初版）出现「第 1 个上下文成功、后两个 launch 立即失败（0.7s）」。代码核查确认原因：harness `get_pw()` 返回模块级单例 `_PW_SHARED`（`reading015_harness.py:36-40`），而 `CaseContext.__exit__` 会 taskkill 本进程所有 `node.exe` 子进程（其中包含共享 Playwright driver 进程），导致同进程第二次复用到死 driver 连接（正式 runner 每叶独立子进程 + `os._exit` 从不复用，故不受影响）。改为**每个浏览器探针各用一个全新 Python 子进程**运行（与正式 runner 生命周期一致）后，3 个目标场景各自在 attempt 1 一次通过。失败尝试日志保留在 `review-r3/probes/r3-ui-probe-results.json`（未删），干净结果分别在 `r3-ui-probe-txt_exact.json`、`r3-ui-probe-cross_ep.json`、`r3-ui-probe-pdf_natural.json`。

## 2. 冻结基线、祖先链与产物身份核验（本轮亲查）

| 项 | 本轮实测结果 |
|---|---|
| 工作树 / 分支 / `HEAD` | `D:/autostack/.wt/reader-017/auto-reader` / `codex/reader-017-dev`；开始、全部亲跑后、写本文件前 `git rev-parse HEAD` 均为 **`9e2aed1be3e5ca4d3437908018662b0e09699ff4`**；写本文件前 `git status --porcelain` 为空 |
| 祖先链 | `c0f3391b`（r1 reviewed）、`88cbe1af`（r1 review doc）、`0290aa5a`（r2 reviewed）、`2672924f`（r2 review doc）的 `merge-base --is-ancestor` 全部 rc=**0**（均为当前 HEAD 祖先） |
| `wt-guard` 与 `specs.json` | `pwsh -NoProfile -File D:/autostack/wt-guard.ps1 …` 输出 `wt-guard: clean`（无 reparse point），exit **0**；仓内无 `specs.json`，diff 无 `specs.json` |
| 主检出权威 Plan | 主检出 HEAD = **`d6dd2cc758f15092a0a0fac83c8b11012a103c30`**（与指定 Plan 提交一致）；Plan 文件 sha256 与 `git show d6dd2cc…:` 均为 **`61f95fa1eb7eb4859a4920ec82cd4ef4ce149822fc9f5d725c2b4c2b2503dd4d`**。frontmatter `plan_revision: 2`、`status: execution_done`、`current_step: 7`、`total_steps: 10`、`base_commit: ed89488…` 溯源保留；`T-00`～`T-06` `[x]`、`T-07`～`T-09` `[ ]`。§9 含 r2 `needs_fix` review 回执（`plan_revision: 2`，`review_doc` `@ 2672924f14d71a1bf6c3d1a8a140903ce083b1d2`）与最新 `stage: work` 重交接回执（`plan_revision: 2`，`outcome: execution_done`，`work_tasks: 7/7`） |
| 官方预构建 manifest | `D:/autostack/plan-artifacts/reader-017/build/a01-delivery.json` 文件 sha256 = **`5b79dc0aac4b932be49693c8bc368b14a5f87bbbb29fa24d0be1008a8c07f78e`**（`inputs_sha256` 同值）；`profile: "dev"`；预构建总墙钟 **940.03s**（`evidence-meta.json`），`timings_seconds`：`gen_vue 458.42014s`、`cargo_dev 9.967493s`、`vite_dev 32.893994s`、`copy_s 0.516`、`cargo_metadata_offline 1.138`、`fixtures17_gen 0.291`（含 seed 与 AV 全路由预编译） |
| 二进制 sha | 磁盘二进制文件实测 sha256 = **`a5f3dab7d3d417e9527a3edc99fe5be3bba9c1f5a1e360a504c087eb57d3bc9a`**，与 manifest `binary.sha256` 及全部 72 份新固化回执的 `binary_sha256` 一致 |
| 脚本 / harness sha | `verify_assisted_reading.py` sha = **`135f09f3120f042cbfecf79dedeb656bce14abe83ec4edc75d4ad23d3b3c329b`**；`reading015_harness.py` sha = **`0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`** |
| `source_fingerprint` 与快照一致 | manifest `source_fingerprint` = **`b29ff8229330b268899bf62af86a0a2b98ed65cc8c815705945cb798b05dbc68`**；reviewer 用 `prepare_reading_build.tree_fingerprint` 对快照重算 = **同值（True）**；快照 `src` 与工作树 `src` 全量逐文件 sha 比对 **0 差异** |
| 36 叶合同与资产 sha | 导入 `verify_assisted_reading` 实测 `len(LEAVES) == 36`，`REQUIRED_PARENTS` 为 `V-01`～`V-07` 7 键（`V-06e/f/g` 已折叠，不在最终 `LEAVES` 中）。`assist-engine-017.js` 磁盘 sha = manifest `files["assist-engine-017.js"]` = **`7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639`**；所有 `CaseContext` 初始化均跑 `h.Inputs._verify()` 全量 sha 校验，零 `PrepStale` |
| 旧脚本与共享 harness 未改 | `verify_notebook_interop.py`、`verify_reading_preferences.py`、`verify_document_formats.py`、`reading015_harness.py` 相对基线 `e2dd062` 的 git diff 均为 **0 行**（`ui_origin` 受限端口重绑只改在 017 测试脚本 `CaseContext` 内） |
| 日测体内零构建 | 本轮 diff 未引入任何 cargo/rustc/gen-vue/vite 调用；统一批仍只跑预编译二进制、`delivery.tool`/`delivery.notes` 与自身 `--child` Python 子进程 |

## 3. 固化正式证据、`--self-test`、`--collect` 与新永久断言核验

- **72 份新固化正式回执（复用 work 证据 + 本轮逐项亲核）**：`docs/plans/evidence/017/formal/{vue,vm}/leaves/*/receipt.json` 各 36 份——全部 `status: PASS`、`error` 空、`details` 非空、`cleanup_errors=[]`；`outer_wall_s` **72/72 ≤ 10.000s**：`vue` max **`5.4283s`（`V-02f`）**，`vm` max **`9.9685s`（`V-02f`）**，`V-06c` 分别 `3.5455s`/`7.7272s`，`V-06d` 分别 `5.0027s`/`9.105s`；`summary-run.json` 两轨均 `PASS`、exit 0、`counts={expected:36,receipts:36,pass:36,fail:0,not_run:0}`、7 父组全 PASS，`total_outer_wall_s` **101.64s（vue）/ 183.096s（vm）**，`resource_wait_s` **0.076s / 0.071s**；72 份四重 sha 均唯一且等于 `(135f09f3…, 0682d4ec…, 5b79dc0a…, a5f3dab7…)`；`summary-run.json` 文件 sha 与 `evidence-meta.json` 中 `summary_sha256` 匹配，meta 中 `collect_exit` 两轨均 0、`self_test_exit=0`。
- **20 张固化截图**：`evidence-meta.json` 的 `sha_matches_leaf_record` **20/20 全为 True**，reviewer 重算文件 sha 与 meta `sha256` **20/20 相等**；报告 §10 已写明 `details.shot` / `details.shot_before` / `details.shots[]` 来源口径（ND-3 该项闭合）。
- **`--self-test`（本轮 reviewer 亲跑）**：exit **0**，墙钟 **0.2814s**，`self_test: PASS`，9/9 反例检查全 `true`。
- **CLI `--collect`（本轮 reviewer 在 scratch 副本亲跑，绝不碰 worktree evidence）**：
  - work 正式证据复制到 `review-r3/collect-work/{vue,vm}` 后 `--collect --inputs <a01>`：`vue` exit **0**（0.8388s）、`vm` exit **0**（0.6811s），两轨 36/36 PASS、7 父组全 PASS、`not_run=0`。
  - reviewer 自己的 `runs/vm` 复制到 `review-r3/collect-review-vm` 后 `--collect`：exit **1**（0.6335s），`counts={pass:34, fail:2, not_run:0}`，非 PASS 项精确复现为 `V-06d`（`outer_wall_s=11.1071`, `detail="outer_wall 11.1071 > 10.0s"`）与 `V-07a`（`10.207`, `"outer_wall 10.207 > 10.0s"`）。原 `runs/vm/summary.json` 保持 `status=FAIL, exit_code=1` 未被覆盖（副本复制后采集）。
- **新永久 UI 断言真实性审查（diff + 固化与亲跑回执双核）**：
  - **`V-06d`（测试脚本 :2918 起新增段）**：保留原预览/确认写入/评分断言（`notes_before_confirm=0`、`notes_after_confirm=1`、`review_count_after_good>=1` 均在回执），新增：
    1. EPUB 卡真实点击 `#as-btn-vocab-revisit` → 等状态含「已返回原处」→ 引擎 `pollOnce` 后等 `lastCitationJump.exact` 且 `quote == rep`；
    2. TXT 卡（`word="meadow"`, `para_pi=2`）进入页面后真实点击 `#as-btn-vocab-revisit` → `wait_for_function` 同时要求状态含「已定位到原段」、不含「回访响应解析失败」且 `.para-marked` 行含 `tq_txt`（原句文本）；
    3. 负向篡改 `vocabulary.json` 中该例句 `para_pi=999`（`try/finally` 恢复原文件字节）→ 再点同一真按钮 → `wait_for_function` 要求状态同时含「需重新定位」与原句 `q`、`.para-marked` 中**不再含** `q`（旧高亮真清除）、且正文显示 `原书已修订`（来自 `.as_needs_reloc` 提示文案）。断言均为正向+负向行为 oracle，非菜单文本检查。
  - **`V-06c`（测试脚本 :2798 起新增段）**：保留原 Notes 改文/篡改/恢复 API 回访断言，新增 PDF 真 UI：在 PDF 表面选 `brook` 并 `resolve`+`pdf/verify`（均断言 `ok` 与 `chapter==1`），加 `word="pdfbrookrev"` 已核验卡，点击真实 `#next` 翻到第 2 页（断言 `dataset.page==='2'`），选中该卡后真实点击 `#as-btn-vocab-revisit` → 等状态含「已返回原书第 1 页」→ 断言 PDF `document.body.dataset.page === '1'` 且 `#sheets` 文本含 `brook`。
  - **固化回执 details 实测值（两轨）**：`V-06d` 的 `epub_revisit_status="原句出处核验通过，已返回原处"`、`epub_revisit_jump.exact=true`（`range_text==quote`）、`txt_revisit_status="原句出处核验通过，已定位到原段"`、`txt_revisit_para_pi=2`、`broken_anchor_status="需重新定位（保留摘录：A quiet brook runs beside the meadow in spring.）"`；`V-06c` 的 `pdf_revisit_status="原句出处核验通过，已返回原书第 1 页"`、`pdf_revisit_page="1"`、`pdf_source_quote="brook"`。
  - **reviewer 本轮亲跑回执 details 实测值**：即使 `vm` 外层超 10s 的两叶（`V-06c` 9.1811s、`V-06d` 11.1071s），其上述 `details` 字段与 `vue`（5.1103s / 5.4503s）**完全相同且全部正向断言通过**（子进程 `status=PASS`、`error=""`），证明功能逻辑在双轨下均成立。
- **外部会话叠加代码的事实核验**：`0290aa5a..9e2aed1` diff 中除了 `vocabulary.at` 补 `para_pi`/`fmt` 与 `reading_page.at` 重写外，还含 `assist-engine-017.js` 的 PDF `assist_query_jump` 分支与 `reading_page.at` 的 PDF 分支/失配清高亮。按 reviewer 职责直接审代码与实测而不论来源：该代码已被完整官方预构建收录（快照 `src` 与工作树 0 差异、JS sha 入 manifest），工作树提交干净无未提交外部改动，`LEAVES` 已折回 36；report §12 ④ 也如实披露了暂停窗口外部会话叠加 PDF 分支与临时 `V-06e/f/g`（含 39 叶过渡目录与 `V-02d` 在 39 叶过渡跑中 `11.4168s` 的历史记录）以及折叠回 36 叶的过程，无隐瞒。reviewer 另用不手动调 `pollOnce` 的自然轮询探针独立验证了 PDF `goToPage` 链路（见 §4）。

## 4. F-07 闭合证据（reviewer 自写独立实机探针，全部在新预构建/新二进制上）

reviewer 没有直接照搬 work 正式测试脚本，而是自写 `review-r3/probes/r3_ui_probes.py`（每个探针独立新 Python 进程、独立 seed 隔离数据目录、Playwright 真实按钮点击）与后端探针。以下 4 个场景均在最终尝试（`txt_exact` 首进程即 attempt 1 成功；`cross_ep` 与 `pdf_natural` 在各自全新单探针进程中的 attempt 1 成功）实测：

| 场景与精确输入 | 期望（按修订 2 §5 与 AC-04） | reviewer 实测结果与耗时 | 判定 |
|---|---|---|---|
| **A. r2 F-07 原输入原样复现（TXT 同书卡）**：在 `assist-txt.txt` 书（seed 固定 `book_id`）加 `word="zzuianchorverifyonly"`、`para_pi=2`（`body.split("\n")` 原始行号，`tq="A quiet brook runs beside the meadow in spring."`）、`locator_json:""`、`source_verified:1` 的卡；打开 `/#/book/<TXT bid>/chapter/1`，等到章节文本含「林岚把旧布包」且无 `正在打开...`（页面完全加载），开助读抽屉→生词 tab（闪卡 `zzuianchorverifyonly`），真实点击 `#as-btn-vocab-revisit` 后**固定等 800ms**（与 r2 探针相同口径）再读 DOM | 不再出现 `回访响应解析失败`；回到原段并高亮目标句 | API `vocab_revisit` 先返回 `revisit_ok:true, locator_json:"", para_pi:2, fmt:"txt"`。点击 800ms 后 `#as-flash-status-box` 文本为 **`原句出处核验通过，已定位到原段`**；`.para-marked` 元素文本列表 = **`["¶2A quiet brook runs beside the meadow in spring."]`**（`para_marked_contains_tq=true`）；`hash_after` 保持目标 TXT 书章页。**本探针总墙钟 2.911s（一次通过）**。reviewer 直接查看截图 `review-r3/probes/ui-runs/txt_exact-att1/ui-txt-exact-revisit.png`：正文 `¶2` 段带左侧高亮边与底纹、上方紫色标签 **`已跳转：第 1 章 ¶2`**，右下闪卡底部灰字状态确为 `原句出处核验通过，已定位到原段`（与 r2 的 `回访响应解析失败` 形成明确红→绿对照） | **CLOSED** |
| **B. EPUB 对照卡真实点击**（`word="zzepubrevword"`，`l_ep` 为 `repeat_en` 第 1 处真实 CFI 定位器） | 点「回书中」后回跳原句、引擎真实选区/范围命中 | 状态 **`原句出处核验通过，已返回原处`**；引擎 `lastCitationJump`：`exact:true`、`quote` 与 `range_text` 均为 `"The brook winds past the old stone bridge."`（逐字相等）、`cfi:"epubcfi(/6/2!/4/2/6[p2],/1:0,/1:42)"`。`cross_ep` 单进程总墙钟 **5.465s**（一次通过） | **CLOSED（对照通过）** |
| **C. PDF 卡跨页真实点击（不手动调 `pollOnce()`，走真实 500ms 自动轮询）**：`assist-text.pdf` 第 1 页 DOM Range 选 `brook`，`/api/reader/pdf/range` `resolve` + `/assist/pdf/verify` 复核，加 `word="zzpdfrevisitreview"` 已核验卡；用 `pdf_t.locator("#next").click()` 翻到第 2 页（`dataset.page==='2'`），选中该 PDF 卡后点 `#as-btn-vocab-revisit`，随后**只等表面 `dataset.page==='1'` 而绝不手动调用 `pollOnce`** | PDF 由后台自然轮询执行 `assist_query_jump` → `opts.goToPage` 回到第 1 页且页面含 `brook` | `pdf_before_click="2"`，点击后 **`ms_from_click_to_back_page1 = 210.2ms`** 内由 PDF 引擎自身 500ms 定时器触发跳回 **`page_after_natural_poll = "1"`**（`natural_poll_jumped_back:true`），第 1 页 `#sheets` 文本含 `brook`（`pq` 为验证返回的 `"brook"`），状态 **`原句出处核验通过，已返回原书第 1 页`**。`pdf_natural` 单进程总墙钟 **3.050s**（一次通过）。代码核验：`pdf-host.js:1204` 确有 `goToPage: n => jump(n)`，`jump(number)` 调 `show(number)`（1 基页码，`pageLabel=labels[number-1]`、`dataset.page=number`），`assist-engine-017.js:2248-2251` 校验整数 `page>0` 后 `await opts.goToPage(page)`——页码基准正确、1 基对应无误 | **CLOSED（PDF 链路与 `goToPage` 页基准独立证实）** |
| **D. 跨书 TXT 卡真实点击**（在 EPUB 书页面上，对 `assist-txt.txt` 的已核验段锚卡 `word="zzcrossbooktxtword"`、quote `她抬头看见渡口亮起了第一盏灯。` 点击「回书中」） | 跨书也能跳回原书章且来源句可达、无报错 | `router.push` **确实跨书导航成功**：`hash_before` 为 EPUB 书 hash，`hash_after` 变为目标 TXT 书 `chapter/1` hash（`navigated_to_txt_and_quote_visible: true`），`body_has_tq2: true`（目标原句已在页面正文中可见），未出现报错或误标 `needs_relocate`。**非阻断小边界**：跨书路由切换后闪卡状态文本实测为空（`status_immediate`/`status_after_nav` 均为 `""`），且未把 `para_pi` 带到落地页自动高亮（`para_marked_texts: []`），长章下定位精度止于章首/章页而非指定段滚动。作为 **L-1 非阻断限制**记录（详见 §7） | 主跳转可用；跨书段落级精确定位与非空状态为**非阻断限制 L-1** |

**F-07 总结论**：r2 阻断的产品「回书中」功能缺陷（同书 TXT `locator_json=""` 解析失败不回跳）已根修并闭环；EPUB、同书 TXT、同书 PDF 回访（含 PDF 跨页自然轮询与失败清高亮/保留摘录负向）均经 reviewer 独立实机证实有效。r3 未给 `pass` 的唯一原因不是产品功能，而是下面的 `F-08` 计时纪律门。

## 5. F-01～F-06 在新二进制（`a5f3dab7…`）上的防回退抽查

reviewer 在新官方二进制与独立隔离后端上重跑了 r1/r2 的关键反例（脚本内联运行，输出固化于 `review-r3/probes/backend-only-a/backend-reg-results.json`，该后端探针脚本内运行段 `wall_s = 1.391s`）：

| 原项 | 本轮抽查输入 | 期望 | 本轮实测 | 结论 |
|---|---|---|---|---|
| F-01 网络总开关 | `network_enabled=0, allow_loopback_providers=1, custom_openai_enabled=1` 下 `co_base_url=http://127.0.0.1@<LAN_IP>:<sink_port>/v1`；另测 loopback 端点回 **307** 跳 `<LAN_IP>`；另测合法 `127.0.0.1` loopback 端点正对照（文本均带时间戳防缓存） | spoof `network_disabled` 0 LAN 命中；307 不跟随 0 LAN；合法 loopback 仍通 | `spoof_code="network_disabled"`、`spoof_lan_hits=0`；307 `row_ok=false` 且 `redir_lan_hits=0`；合法 loopback `pos_loopback_ok=true` | 未回退（PASS） |
| F-02 QA LLM 坏 JSON | 未授权 loopback（`allow_loopback_providers=0`）`use_llm=1` 查询 `林岚` | 合法 dict、extractive 原文保留、零 LLM 外发 | `is_dict=true, ok=true, answer_mode="extractive_verified", llm_check="loopback_disabled"`、loopback 新增请求 **0** | 未回退（PASS） |
| F-03 生词来源核验 | `para_pi=999` 且 `sv=1`；省略 `source_verified` 传合法行 `para_pi=2` | 前者 `source_verify_failed`；后者存 0 且预览拒 | `bad_pi_code="source_verify_failed"`；省略 `sv` 的预览 `preview_ok=false, code="source_unverified"` | 未回退（PASS） |
| F-04 防剧透进度夹紧 | 无进度记录传 `current_chapter:3` 查 `青玉简` | `max_chapter=1` 不搜后章 | `max_chapter=1, chapters_searched=[1], has_evidence=false` | 未回退（PASS） |
| F-06 损坏 grant 健壮性 | `network_enabled=1` 下把一次性 grant `.json` 写成 `"{broken-json"` 调 `/lookup` | 具名 JSON 拒绝、零外发、不断连 | `code="grant_corrupt", external_sent=false`，后端随后 `/api/library/books` HTTP **200** | 未回退（PASS） |
| F-05 计时纪律（新测） | 见 §6 全量双端亲跑 | 每叶外层 ≤10.000s | `vue` 36/36 全 ≤10s；`vm` 出现 `V-06d=11.1071s`、`V-07a=10.207` 超线 | **未闭合（见 F-08）** |

## 6. 阻断 Finding：F-08（测试纪律 ≤10.000s 外层门在 reviewer 亲跑 `vm` 批未通过）

- **严重度**：阻断级测试纪律项（`test-discipline.md` 对新增测试叶的 ≤10s 硬门；非产品功能 bug）。
- **违反准则/不变量**：`test-discipline.md`「Every new test case must complete in **<=10.000 seconds**. Measure elapsed wall time from test entry through its setup, child work, assertions and cleanup… Review must return needs_fix, not pass or a nonblocking suggestion, for a new case exceeding 10 seconds… A repair must provide current valid evidence while retaining the first result」；本轮任务明确的「你亲跑的每叶 `outer_wall_s <= 10.000`；若超线按纪律原值记录并裁决，不要反复刷跑掩盖」。
- **来源、命令与完整环境标识**：
  - 工作目录：`D:/autostack/.wt/reader-017/auto-reader`（HEAD `9e2aed1be3e5ca4d3437908018662b0e09699ff4`）
  - 命令：`python -B tests/product/verify_assisted_reading.py --profile vm --inputs D:/autostack/plan-artifacts/reader-017/build/a01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-017/review-r3/runs/vm`（无 `--case` 全 36 叶统一入口；由 reviewer 外层 `subprocess.run(..., stdout=log, timeout=1500)` 包外层计时器运行）。
  - Profile：`vm`（桌面 AV WebView2 预编译路由 + 同一预编译 dev Rust 后端）；`script_sha256=135f09f3…`、`harness_sha256=0682d4ec…`、`inputs_sha256=5b79dc0a…`、`binary_sha256=a5f3dab7…`（36 份回执逐份复核一致）。
  - 批前占用门：`occupancy_at_start.count = 2`（外部 `rustc.exe` PID 30280 编译 `…\dsh-cmp-109-4bjzxl5_\auto-pkg\watch_config-verify.exe`、PID 34552 同目录 rustc），`resource_wait_s = 41.375s`，`occupancy_at_end.count = 0`、`aborted:false`。批前 `wait_build_idle` 未等满 `max_wait_s`（41.4s 即外部清零放行）。
- **期望 vs 实际**：
  - 期望：36/36 收集 PASS、7 父组全 PASS、exit 0，且 36 叶 `outer_wall_s` 均 ≤10.000s。
  - 实际：`summary.status="FAIL"`、`exit_code=1`、`counts={expected:36, receipts:36, pass:34, fail:2, not_run:0}`，父组 `V-06:FAIL`、`V-07:FAIL`（其余 5 父组 PASS），`total_outer_wall_s = 198.89s`（reviewer 包整次 runner 的子进程外层总墙钟 **240.921s** ≈ `198.89 + 41.375 + ~0.66s` 启动开销，算术自洽）。72 份（含 `vue` 批）子进程回执 `status` 全部 `PASS`、`error` 全空、`details.cleanup_errors` 全 `[]`；36 个 `vm` 单叶的外层 `round(...,4)` 值及三阶段值中**恰有 2 叶 >10s**：

  | 超线用例 ID / 源位置 | 实测 `outer_wall_s`（精确 JSON 值） | `prep_s` | `child_body_s` | `cleanup_s` | 三阶段和 | 外层−三阶段和（启动/Inputs/回执开销） | 回执功能状态 / 收集器判定 |
  |---|---:|---:|---:|---:|---:|---:|---|
  | **`V-06d`**（`tests/product/verify_assisted_reading.py` `case_v06d`，:2868 起） | **`11.1071`** | `0.1501` | **`9.5512`** | `0.3274` | `10.0287` | `1.0784` | 回执 `PASS`/无 error → **收集 FAIL**（`outer_wall 11.1071 > 10.0s`） |
  | **`V-07a`**（`case_v07a`，:3002 起；本轮 diff 未改其断言，仅 `eng_t` 查找提前） | **`10.207`**（4 位小数即 `10.2070`） | `0.1801` | `8.6143` | `0.3475` | `9.1419` | `1.0651` | 回执 `PASS`/无 error → **收集 FAIL**（`outer_wall 10.207 > 10.0s`） |

  - 相邻近 10s 观察名单（虽本次 ≤10s 但余量很小）：`vm` 批中 `V-06c` outer **`9.1811s`**（body 7.6277s）、`V-02f` outer **`9.2284s`**（body 7.8389s）、`V-04d` `8.5844s`、`V-05b` `8.5809s`。work 正式 `vm` 批本身也已贴近上限（`V-02f` **`9.9685s`**、`V-06d` `9.105s`、`V-07a` `8.723s`、`V-06c` `7.7272s`）。
- **耗时对比与负载/结构归因（只作事实陈述，不作豁免）**：
  - `V-06d` `vm` body：r2 reviewer 亲跑批为 `6.5307s`（当时外层 7.9044s）→ r3 work 正式批 `7.7501s`（外层 9.105s）→ r3 reviewer 批 `9.5512s`（外层 11.1071s）。`body` 本身随外部负载上浮约 1.8s，叠加三阶段后仍超过 10s，且外层还有约 1.07s 的子进程 Python 启动与 `h.Inputs` 全量资产 sha 哈希校验开销。`V-07a` body 则从 work 正式 7.3737s 到本轮 8.6143s（外层 10.207s）。
  - 负载证据：批前已有外部 rustc 编译等待 41.375s；批结束时刻（16:31:58）附近实测机器 CPU 1s 负载 **58.1%**，有他方桌面 AV 测试 `m6_daily_editing.py --render av`（`--artifacts .../plan-036/...`）、外部 `unittest` 与 `test_search_transfers.py --prepare` 并发；此外扫描到的非我方 `reviewer-r3-own` F-07 探针进程随后已退出（精确重叠时段未证实，不作主证据）。reviewer **没有**再跑第二轮 `vm` 来验证「干净窗口能不能全 ≤10s」——严格按「不要为过线反复刷跑掩盖」保留首次全量结果。
- **最小后续检查（给 work 的修复方向，全部保留原断言与 36 叶）**：
  1. 优先在 `V-06d` 内**只削减纯编排浪费而不动任何断言条件**，把 body 压回明显低于 8s 的安全区（使外层稳态在 ≤8s 左右）：
     - 当前 TXT 段在 EPUB 页测试后直接 `page.evaluate("window.location.hash = h")` + **`page.reload(wait_until="domcontentloaded")` 整页重载**，随后重新走 `shell_epub_target`/等待文本。若用 SPA 路由切换或把 TXT 回访与原有生词 tab 流程合并到**不整页 reload** 的同页导航（或先打开 TXT 页再按需复用），可省掉一次完整 Vite 文档与引擎页重挂载开销；
     - 把 `for _ in range(4): 点 next + wait_for_timeout(100)` 的固定盲等循环改为 `wait_for_function` 等目标卡/状态出现（或调用既有加载接口后一次断言），消除多余 100ms 轮空与固定 sleep；负向篡改点击前的准备也尽量复用页面状态。
  2. 同步给余量偏薄的 `V-07a`（`10.207s`）和 `V-06c`（`9.1811s`）检查固定 sleep/重复帧查找开销（只压等待开销、不动判定 oracle），或在不新增叶（保持 36）且目标叶 `vm` 余量充足（如 `V-06a`/`V-06b` 当前 `vm` outer 3.77/2.49s，但须实测加入浏览器成本后仍 <8s）的前提下合理分配 UI 腿——**不得**拆弱断言、不得移 PERF、不得提高 `TIME_LIMIT_S`。
  3. **测试脚本改动无需重新 cargo 预构建**：后端 `.at`/Rust 与前端 `src` 不动则二进制 `a5f3dab7…` 与官方 `a01-delivery.json`（`inputs_sha256` 仍 `5b79dc0a…`）保持有效，只产生新 `script_sha256`。重跑 work 正式双端全量 36 叶前**先检查机器他方测试/编译占用**，记录 `resource_wait_s`，确保新正式回执全部同一新 `script_sha256` 且 72/72 外层 ≤10s；在报告 §12 与 Plan §9 中如实追加本轮 r3 reviewer 的 `V-06d=11.1071s`、`V-07a=10.207s` 首跑记录（原值、阶段值与负载背景），同时保留 work 自己首轮 `V-02f` 9.9685s 等历史记录。

## 7. 本次会话实测与机器占用报告（test-discipline 格式）

### 7.1 机器占用检查与等待记录（单列）

- 会话开始（约 16:2x）检查：`cargo/rustc` 有 **4** 个外部进程（他方 `cargo build --release --bin auto-scape`，PID 31804/33252 及 2 个 rustc），可用内存仅 5.0 GB。reviewer 未触碰他方进程；先跑非计时门的回执核对、`self-test`、后端 API 探针，并用 ≤60s 分段间隔做有界负载观察。
- 跑 reviewer 计时统一批前：外部 `auto-scape` release 构建已结束，首次 `vue` 统一批 `occupancy_at_start.count = 0`、`resource_wait_s = 0.07s`。跑 `vm` 前脚本内置 `wait_build_idle` 检测到外部 `rustc.exe` 2 个（`dsh-cmp-109` 编译）并等待 `resource_wait_s = 41.375s` 后清零启动（`aborted:false`），但 `vm` 批执行期间机器仍有外部 CPU/桌面测试负载（见 §6），最终 2 叶外层超 10s。所有 `resource_wait_s` 均单列于测试执行墙钟之外，未混入单叶 `outer_wall_s`。

### 7.2 模块/车道会话实测表（区分 reviewer 亲跑与复用 work 证据）

`Preparation/build` 为测试会话内现场构建（全部 **0s**，用预构建新 `a01`）；work 官方预构建 `940.03s` 仅作 provenance 复用单列。`Discovery` 未单独计时处标「未单列」。三阶段列明确标注为回执字段求和。

| Test module / actual scope | 证据归属 | 结果与执行/排除数 | Preparation/build | Discovery | Tests（body / 回执阶段和） | Cleanup | Total wall time（`resource_wait_s` 单列） |
|---|---|---|---|---|---|---|---|
| `--self-test` | **本轮 reviewer 亲跑** | 9/9 反例检查全 true，`self_test:PASS`，exit 0 | 0s（内存合成回执） | 未单列 | 内存函数调用，未单列 | 进程直接退出，未单列 | **0.2814s**；`resource_wait_s` 0s |
| CLI `--collect`（scratch 副本） | **本轮 reviewer 亲跑** | ① work 正式副本 `collect-work/vue`：36/36 PASS exit 0（0.8388s）；② work 正式副本 `collect-work/vm`：36/36 PASS exit 0（0.6811s）；③ reviewer `runs/vm` 副本 `collect-review-vm`：34/36 收集 PASS（`V-06d` 11.1071 与 `V-07a` 10.207 FAIL）exit **1**（0.6335s） | 0s（含 `h.Inputs` 校验） | 复核 36 叶 | 未重跑产品 | 未执行产品清理 | 各次子进程外层秒见左列括号内；`resource_wait_s` 无门控（0s 构建） |
| **完整 36 叶统一批 `vue`**（无 `--case`，新 `a01`） | **本轮 reviewer 亲跑**（`review-r3/runs/vue`，原 `summary.json` 保留） | **36/36 PASS**，7 父组全 PASS，`not_run=0`，`status=PASS`，exit **0**；全部外层 ≤10s | 0s（预构建新 `a01`） | 固定 36 `LEAVES` 键，未单列 | `child_body_s` 回执求和 **49.1631s**（`prep_s` 和 **4.8990s**） | `cleanup_s` 回执求和 **8.1827s**，36 份 `cleanup_errors` 全 `[]` | runner `total_outer_wall_s` = **97.556s**；reviewer 包整次 runner 外层实测 **98.356s**（命令 Bash 总耗时 **98.486s**）；`occupancy.resource_wait_s` = **0.07s**（start/end count 均 0） |
| **完整 36 叶统一批 `vm`**（无 `--case`，新 `a01`） | **本轮 reviewer 亲跑**（`review-r3/runs/vm`，首次结果原样保留，未重刷） | **收集器 34/36 PASS**（36/36 子进程回执功能 `status=PASS`、无 error）；收集 FAIL 恰为 **`V-06d`（11.1071s）与 `V-07a`（10.207s）**；`V-06`/`V-07` 父组 FAIL，其余 5 父组 PASS；`status=FAIL`，exit **1** | 0s（预构建新 `a01`） | 固定 36 键，未单列 | `child_body_s` 回执求和 **147.4411s**（`prep_s` 和 **5.0799s**） | `cleanup_s` 回执求和 **9.8137s**，36 份 `cleanup_errors` 全 `[]` | runner `total_outer_wall_s` = **198.89s**；reviewer 包整次 runner 外层实测 **240.921s**（命令 Bash 总耗时 **241.043s**）；`occupancy.resource_wait_s` = **41.375s**（start count=2，end count=0） |
| reviewer 后端 API 探针（无浏览器，F-07 API `para_pi/fmt` + F-01～F-04/F-06 回归） | **本轮 reviewer 亲跑**（内联脚本，独立 `CaseContext`） | §5 全部预期通过（F-07 API 返回 `para_pi=2, fmt="txt"`、F-01 spoof/307 0 LAN、F-02 合法 JSON 0 LLM、F-03 拒绝与默认 0、F-04 夹 1、F-06 `grant_corrupt`） | 0s（预编译后端） | 单次上下文直接调用 | 含于整段墙钟 | `CaseContext.__exit__` 正常执行 | 探针运行段实测 **1.391s**（整个 Bash 命令总耗时 1.707s，含解释器启动）；功能探针无统一占用门 |
| reviewer 浏览器 UI 探针（`txt_exact` / `cross_ep` / `pdf_natural`） | **本轮 reviewer 亲跑**（每个探针在独立全新 Python 进程中跑，互不共享死 `_PW_SHARED`） | 3 个目标探针各自 attempt 1 全通过且实测值见 §4；更早同进程多上下文连跑与首次高压下 launch 失败记录均保留在 scratch | 0s（预构建 UI 与后端） | 各脚本内顺序执行 | 单探针上下文墙钟分别为 **2.911s**（`txt_exact`）、**5.465s**（`cross_ep`）、**3.050s**（`pdf_natural`），含 seed/后端启动/页面/点击/清理 | 3 个成功上下文 `CaseContext.__exit__` 正常清理；早期失败上下文也已走 `__exit__` | 3 个独立进程组合 Bash 总耗时 **9.191s**（含两次独立 Python 进程启动与结果 JSON 打印）；单探针内部耗时见左；探针非计时门用例 |
| work 新固化正式双轨 `formal/{vue,vm}` | **复用 work 证据 + 本轮逐叶 sha/≤10s/details 复核与 scratch `--collect`** | work 两轨各 36/36 PASS、exit 0、72/72 ≤10s（max 5.4283 / 9.9685） | work 完整官方预构建 **940.03s**（`gen_vue 458.420`/`cargo 9.967`/`vite 32.894s`） | 36 固定叶 | work 回执逐叶 body 值与报告 §5 72/72 数字一致（本轮比对 0 差异） | work 回执 `cleanup_s` 在场、`cleanup_errors=[]` | work runner `total_outer_wall_s` **101.64s / 183.096s**，`resource_wait_s` **0.076s / 0.071s** |
| work 新二进制预构建旧回归（`prefs-vue`/`prefs-vm`/`docfmt-vue`/`docfmt-vm`/`docfmt-vm-full2`） | **复用 work 固化车道证据（核 `summary.json`/`lane-meta.json`/`lane.log`/`summary_sha256`）** | `prefs-vue`/`prefs-vm` 各 28/28 PASS exit 0（0 SKIP）；`docfmt-vue` 27/27 exit 0（max 4.901s）；`docfmt-vm` **首轮即 27/27 exit 0**（max 9.4144s）；`docfmt-vm-full2` **27/27 exit 0**（max 8.7515s） | 0s（预构建 `--inputs`） | 固定项 | 内层 runner `total_outer_wall_s`：`docfmt-vue` 77.569s、`docfmt-vm` 153.038s、`docfmt-vm-full2` 153.953s（`prefs` 汇总无此字段） | 含于车道流程 | `lane-meta.wall_s`（**含批前 cargo 等待**的外层车道墙钟）：`prefs` **47.731 / 52.916s**，`docfmt` **90.327 / 153.662 / 218.406s**；对应 `resource_wait_s`（在 `summary.json` `occupancy` 中）：`docfmt-vue` **12.136s**、`docfmt-vm` **0.023s**、`docfmt-vm-full2` **63.705s**（`lane.log` `[occupancy] start wait_s=63.705 end_count=0`，算术 `63.705+153.953+~0.75s 启动 ≈ 218.406s` 完全自洽）；`prefs` 的 `summary.json` 无 `occupancy` 字段，其 `resource_wait_s` 标未单列。5 车道 `summary_sha256` 全部匹配文件 sha |

### 7.3 reviewer 亲跑 72 次单叶外层墙钟明细（每行双端各 1 次完整批内实测）

下表 `outer_wall_s` 均为统一批父进程 `subprocess.run` 包住子进程生命周期的实测秒数（含 Python 启动/setup/body/cleanup/回执写出）。**除 `vm` 的 `V-06d`（11.1071）与 `V-07a`（10.207）外，其余 70 次亲跑均 ≤10s**；两超线叶详情已在 §6 单列。

| 叶 ID | 核心行为与 oracle（简述） | `vue` 亲跑 outer（s） | `vm` 亲跑 outer（s） | ≤10s 结果 |
|---|---|---:|---:|---|
| V-01a | EPUB 重复句第 2 处/篡改核验、TXT `txt_para` 核验 | 1.4112 | 1.4865 | 双 PASS ≤10s |
| V-01b | 浮条查词卡、来源徽标、Esc 归还焦点 | 2.8788 | 8.6575 | 双 PASS ≤10s |
| V-01c | 脚注临时查词未核验禁存来源 | 3.1689 | 7.9206 | 双 PASS ≤10s |
| V-01d | PDF 原件复核 `source_verified:true` 存来源关 | 2.2463 | 6.8213 | 双 PASS ≤10s |
| V-01e | 纯图扫描页 `no_text` 禁文本动作 | 2.5276 | 7.0463 | 双 PASS ≤10s |
| V-01f | 慢旧请求 `stale_request` 不覆盖新选区 | 2.4467 | 2.6364 | 双 PASS ≤10s |
| V-01g | PDF 双语旁栏与文字层隔离 | 2.1421 | 6.6170 | 双 PASS ≤10s |
| V-02a | 多源本地词典/词形/候选/跳转 | 1.5621 | 1.4785 | 双 PASS ≤10s |
| V-02b | 坏包/非首批容器拒绝、缓存卸载、系统词典拒 | 1.4558 | 1.5436 | 双 PASS ≤10s |
| V-02c | 离线零外发、一次性令牌/重放、userinfo LAN 零命中、302 不跟随、损坏 grant 拒 | 2.3246 | 3.6580 | 双 PASS ≤10s |
| V-02d | FreeDict/有道/百度百科真实调用与失败（百度百科有界重试）、发音代理边界 | 3.5386 | 3.5939 | 双 PASS ≤10s（亲跑 1 次即中，未触发重试） |
| V-02e | 外部 `eng-nld` DictZip 与 `Encrypted=2` Longman 样本 sha 验证导入查词 | 1.4548 | 1.3886 | 双 PASS ≤10s |
| V-02f | 设置四卡 UI（导入拒、授权/重放、额度、声音） | 4.5499 | 9.2284 | 双 PASS ≤10s |
| V-03a | 自定义 loopback 模板/跳过规则、MyMemory 真实结果 | 2.4356 | 2.5180 | 双 PASS ≤10s |
| V-03b | 双语伪元素零新 DOM 隔离、CFI 不变、关闭清理 | 3.0413 | 7.6430 | 双 PASS ≤10s |
| V-03c | 额度精确停发、仅重试失败段 | 1.4045 | 1.4862 | 双 PASS ≤10s |
| V-03d | 批次取消、坏缓存 sha 重建 | 1.8301 | 1.9145 | 双 PASS ≤10s |
| V-03e | UI 单句翻译失败保原文与仅重试恢复 | 2.4346 | 8.5177 | 双 PASS ≤10s |
| V-04a | 防剧透检索/审计/引文核验/扩范围确认、`pch` 夹紧、未授权 `use_llm` 合法降级、损坏 scope 忽略 | 1.6422 | 1.5837 | 双 PASS ≤10s |
| V-04b | 阅读壳问答引文回跳与第 2 处 CFI 区分 | 3.5469 | 8.4855 | 双 PASS ≤10s |
| V-04c | 语境 `selection` 拒/`selection_context` 授/`local_offline` | 1.3968 | 1.4508 | 双 PASS ≤10s |
| V-04d | UI 扩范围两步确认后出后章引文 | 3.2667 | 8.5844 | 双 PASS ≤10s |
| V-05a | WinRT WAV `<audio>` 真播放/高亮/调速/停止不写批注 | 2.6874 | 7.5530 | 双 PASS ≤10s |
| V-05b | 句锚持久化冷重启恢复、60% 语速睡眠定时停播 | 4.0037 | 8.5809 | 双 PASS ≤10s |
| V-05c | TTS RIFF/sha 缓存与篡改重建、变换文本键 | 1.6253 | 1.8563 | 双 PASS ≤10s |
| V-05d | 冷重启朗读恢复、切声音续播 | 3.1941 | 7.5834 | 双 PASS ≤10s |
| V-05e | `NotAllowedError` 权限拒与坏声音码、无假播放 | 2.4808 | 7.0446 | 双 PASS ≤10s |
| V-05f | 016 音轨 Range 流交接与缺轨保留句锚 | 2.8513 | 7.2341 | 双 PASS ≤10s |
| V-05g | 离线章原子 `complete:true` 清单与下载能力门 | 2.0792 | 1.9260 | 双 PASS ≤10s |
| V-06a | 生词去重/异义/复习冷重启、假段锚拒/缺省 sv=0/合法 TXT 段锚写 Notes 一致 | 2.5506 | 3.7725 | 双 PASS ≤10s |
| V-06b | 预览 0 写、Relay 503 歧义回执对账至多 1 条、`source.quote` 纯净 | 2.4449 | 2.4879 | 双 PASS ≤10s |
| V-06c | 改文后回访/篡改拒/恢复 + **r3 新增 PDF 卡从第 2 页真实点「回书中」回第 1 页** | 5.1103 | 9.1811 | 双功能 PASS；外层均 ≤10s（`vm` 余量仅 0.8189s） |
| V-06d | 预览确认/评分 + **r3 新增 EPUB、TXT、篡改 `para_pi=999` 三组真实点击「回书中」断言** | **5.4503** | **11.1071** | `vue` PASS ≤10s；**`vm` 超 10s 收集 FAIL（F-08，功能 PASS）** |
| V-07a | 1200/375 几何自命中、dark、草稿与方向键保护 | 4.4074 | **10.207** | `vue` PASS ≤10s；**`vm` 超 10s 收集 FAIL（F-08，功能 PASS）** |
| V-07b | 375 设置四卡不溢出、返回书架 | 2.9596 | 8.1007 | 双 PASS ≤10s |
| V-07c | `assist_clear` 清理与会话撤销释放 | 2.9503 | 7.9273 | 双 PASS ≤10s |

## 8. AC、任务与验收项映射

| AC | owner_stage | 证据（亲跑与复用来源已在 §4/§7 标明） | r3 判定 |
|---|---|---|---|
| AC-01（本地双词典和在线词典、百科均有成功与失败证据；平台分列） | work | `V-01`/`V-02` 在 reviewer 亲跑双端全 PASS（`V-02d` 亲跑双端 outer 3.5386/3.5939s）；真实外部服务成功与失败证据、平台/商业边界不变；F-01 在新二进制回归未回退。 | **PASS（work/叶级）** |
| AC-02（划词、双语、语境与问答可用，原文可核，未授权不外发） | work | `V-03`/`V-04` reviewer 亲跑双端全 PASS ≤10s；F-02/F-04 回归未回退。 | **PASS（work/叶级）** |
| AC-03（发声与跟随一致，016 交接真实） | work | `V-05` reviewer 亲跑双端全 PASS ≤10s（`vm` max `8.5809s`）。 | **PASS（work/叶级）** |
| AC-04（复习与显式写 Notes 可重开、可回访） | work | **产品功能已闭合**：reviewer 独立实机点击证实同书 TXT 原段定位/高亮、EPUB 原句跳转、PDF 第 2 页自然轮询跳回第 1 页，以及篡改失配清高亮保留摘录；work 固化与 reviewer 亲跑 72 份回执的 `V-06c/d` 功能断言全 PASS。跨书 TXT 可跳到目标书章且原句可见（段落级自动标高与状态保留见 L-1 非阻断边界）。 | **PASS（产品行为）**——整体 Plan 仍因下方 AC-05 计时纪律门不能 `pass` |
| AC-05（review：独立上下文复演冻结提交，核查每项结果、范围差异与图册） | review | reviewer 独立上下文完成基线/sha/快照/36 叶核验、scratch `--collect` 与 `self-test`、F-07 独立实机正反场景复现、F-01～F-06 回归、全量双轨亲跑（各 36 叶）与 72 次外层精确测量；但 reviewer 亲跑 `vm` 出现 2 个新叶 >10s（`V-06d` 11.1071s、`V-07a` 10.207s），按 `test-discipline` 不能给 `pass`。 | **NEEDS_FIX（计时纪律门）** |
| AC-06（merge） | merge | 须待后续轮次取得满足测试纪律的最终 `pass` 后进入。 | **PENDING（merge-owned）** |

任务计数与状态建议（若 r3 裁决为 `needs_fix`）：

- 主检出 Plan `status` 回 **`executing`**，`plan_revision` **保持 `2`**。
- 因 `T-05` 的产品代码（`vocabulary.at` 与复习/Notes 功能）已验证闭合，剩余修复为测试脚本 `verify_assisted_reading.py` 内 `V-06d`/`V-07a` 等叶的编排耗时与正式重跑收口：建议只重开 **`T-06`**（`[ ]`），`T-00`～`T-05` 保持 `[x]`，work 任务计数 **`6/7`**（`total_steps` 保持 **`10`**）；`T-07` 保持 `[ ]`（待 r4 窄口径复审 `pass` 再勾，届时 `T-00`～`T-07` 共 8 项 `[x]`、`current_step: 8`），`T-08`/`T-09` 保持 `[ ]` 留 merge。
- r3 有界预算说明：本轮已消耗第 3 轮复审并给出 `needs_fix`；严格按计时纪律需 1 次**窄口径 r4 计时门复核**（建议由编排器显式批准并限定最多 1 轮、只审测试脚本耗时改动与全 ≤10s 证据，不做新范围扩张）。

## 9. 文档/SD/报告/回归核查与非阻断项汇总

- **SD-01 与 SD-03（本轮已更新，ND-2 闭合）**：
  - SD-01 `assisted-reading.md:79` 已改为「按来源类型复核（EPUB …、PDF `pdf_source_ok`、TXT 同 `para_pi` 行含 `quote`…）」并准确描述 `.AssistVocabRevisit` 的 EPUB/TXT/PDF 分支、跨书 `router.push` 与失配清高亮（与代码一致；跨书落地状态/段落自动标高细节边界见 L-1）。`current-state` 状态行保留。
  - SD-03 `notes-featurepack-host.md:132` 括号已改为「（临时查词、脚注临时查词、显式省略核验落 0 的记录等未获核验来源）」，不再把核验通过的 TXT/PDF 混称 `source_unverified`；新加的修订 2 bullet 继续一致。
- **ND-1（仍未改，非阻断文档小项）**：主 Plan §5 T-00 有修订 2 的旧笔记回归退役例外条款，而 §6 第 138 行仍是旧的未加例外「旧笔记回归执行……另跑 vm，历史 SKIP 单列」句（§5 显式修订 2 条款优先且报告/证据对 N-01～N-05 未执行口径一致；merge 归档文本发布时顺手对齐 §6 该句即可，非阻断）。
- **ND-3 / N-04 报告披露已闭合**：报告 §10 已明确 sha 对照字段为 `details.shot` / `details.shot_before` / `details.shots[]`（不再只写 `shot.sha256`）；§10 末条与 §11 第 6 条明确写明 N-04「外层壳抽屉边框/顶栏 chrome 仍呈浅色、不冒称全壳变暗」——披露诚实，N-04 作为非阻断视觉边界保留。
- **V-02d 百度百科 `errno:2` 有界真实重试裁定：合理、oracle 未弱化（非阻断）**：
  - reviewer 比对 `git show 0290aa5a:…` 与当前脚本，`assert_true(r_bk.get("found") is True and (r_bk.get("definition") or r_bk.get("subtitle")), "Baidu Baike live lemma 溪流", r_bk)` 逐字完全相同（两版本均出现且仅 1 次）。
  - 重试全部走真实 `/api/reader/assist/lookup` 外部链路（`only_provider:"baidu_baike"`、每次独立 `session_id=f"on-bk-{bk_i}"`），上限 10 次、每次间隔 80ms、循环单调预算 3.0s，且把每次尝试的 `attempt/found/code/status/elapsed_ms` 与分段 `step_ms` 全记入 `details`；预算耗尽仍失败时原 `assert_true` 照常 FAIL，不会假 PASS。work 首轮因上游瞬态失败（`4.4982s`）已在报告 §12 保留，外部 10 次抽样 7 次 `errno:2` 的背景也已披露；本轮 work 正式（4.8484s / 3.6361s）与 reviewer 亲跑（3.5386s / 3.5939s，两轨均为第 1 次请求即 200 成功，`baidu_ms` 141.7/151.5ms）均远低于 10s。`ui_origin` 对 `CHROMIUM_RESTRICTED_PORTS` 重绑并在关闭不合格监听后换绑，`harness` 零改动，最多 30 次有界尝试，无资源泄漏问题。
  - 附带非阻断产品映射观察（不要求本轮处理）：上游 HTTP 200 `{"errno":2}` 属于网关/限流瞬态而非词条不存在，但后端解析器目前按无 `title` 统一映射为 `code:"not_found"`（前端瞬时显示「未找到」而非「服务繁忙」），测试用重试绕开了该瞬态；后续产品打磨可将非 0 `errno` 与真空词条区分映射为 `provider_error`/上游错误码，属非阻断改进项。
- **报告 §9.1 与 §4 文本小瑕疵（均非阻断，merge 发布时顺手清理）**：
  - §9.1 第 194 行在两轨已写「全 27 叶 PASS」后仍保留通式「各非通过项的精确 outer/body/子进程状态如上逐叶区分……」（本轮无「非通过项」存在，通式措辞空悬但无错误数字）。
  - §4 第 40～41 行的 scope 列仍写「`verify_assisted_reading.py` 全 36 叶（`V-01a`～`V-07c`，**含 V-06e/f/g**）」——`V-06e/f/g` 已折叠不在最终 36 叶内（`LEAVES` 实测 36 键、72 份回执无 `V-06e/f/g`、§5 逐叶表与计数也完全正确），属历史中间描述残留，非阻断但应在 merge 发布文本中删去「，含 V-06e/f/g」。
  - 旧回归车道的 `lane-meta.wall_s` 含批前 `resource_wait_s` 而报告表未把 `resource_wait_s` 拆出（例如 `docfmt-vm-full2` 报告列 218.406s，其中含 63.705s 批前 cargo 等待；内层 runner `total_outer_wall_s` 为 153.953s；`docfmt-vm` 报告 153.662s 含 0.023s 等待、内层 153.038s）。`summary.json` 与 `lane.log` 内 `resource_wait_s` 是分开且精确可核的，且所有单叶 `max outer`（4.901/9.4144/8.7515s）均 ≤10s（单叶外层不含批前等待），故非阻断；同时注明：本轮交接文字中提到的 `300.59s`/`occ_end=3` 在固化 `lane.log`/`summary.json`/报告中并不存在（实际落盘为 `wait_s=63.705 end_count=0`），Reviewer 已按磁盘真实文件记录数值，merge 汇总时以 `summary.json` 的 `total_outer_wall_s` 与 `resource_wait_s` 分别列出即可与 `test-discipline` 对齐。
- **`ownership.md` 与退役/预构建回归**：`ownership.md` 本轮未改（26 行计数与 257 合计维持 r1/r2 已核值，付费/平台/未测项未标完整）；`verify_notebook_interop.py` 退役处理不变（N-01～N-05 未执行非 PASS/SKIP），与本 Plan `plan_revision: 2` 合同一致。新二进制预构建旧回归全部通过（见 §7.2 表）。

### L-1（非阻断产品边界记录）：跨书 `回书中` 的落地定位精度与状态提示

- 同书 TXT/EPUB/PDF 的「回书中」均能做到精确原段/原句/原页回跳（§4 已实证）；跨书 TXT（及代码同构的跨书 PDF `router.push` 分支）能从其他书页面 `router.push` 跳回目标书对应章/页路由（本轮实测跨书 TXT `hash_after` 到目标 TXT 章 1 且原句在正文可见、无报错）。
- 但跨书分支未把 `para_pi`（或 PDF 页码在目标页加载完成后自动执行跳页/高亮）随路由传递并在目标书落地后执行二次定位，且路由切换重置组件状态后 `.as_flash_status` 实测变为 `""`（长章中目标段若不在首屏则不自动滚动到段）。因为跨书仍能到达正确书与章（且 `source_hash`/行锚已由后端 `vocab_revisit` 复核通过才发起跳转）、不属于错误跳位或数据损坏，评为**非阻断体验限制**，留 merge 报告/后续版本打磨记录，不据此阻断（本轮阻断仅 F-08 计时纪律门）。

## 10. 后续有界修复与 merge 收尾门

### 10.1 进入下一轮窄口径复审（r4）前的门

1. 只改 `tests/product/verify_assisted_reading.py` 的测试编排/等待开销（优先 `V-06d` 去整页 `page.reload` 与盲等循环、`V-07a`/`V-06c` 压固定 sleep 冗余），**全部现有正/负断言原样保留、`LEAVES` 保持 36、`TIME_LIMIT_S` 仍为 10.0、产品 `src/` 与 `plan_revision: 2` 不动**。
2. 因产品 `src` 与二进制未变，复用同一官方 `a01-delivery.json`（核对磁盘二进制 sha 仍为 `a5f3dab7…`、`h.Inputs` 全通过）；在记录机器占用（`resource_wait_s` 与批前外部并发任务说明）后跑全新正式完整 `vue` 与 `vm` 各一批，要求 **36/36 PASS、7 父组全 PASS、exit 0、72/72 外层 ≤10.000s**（尽量全叶 ≤8.5s 留出负载余量而非压线 9.9s），新 72 回执统一绑定新 `script_sha256`。
3. 将 r3 本轮 reviewer `vm` 首跑超线原值（`V-06d=11.1071s`、`V-07a=10.207`）及阶段值、负载背景写入报告 §12 历史保留（与 r1 `10.3499s`、r2 `7.9044s` 等历史并列），同步清理 §9 的 ND-4 文本残留（`含 V-06e/f/g`、空悬「各非通过项」通式、旧回归 `resource_wait_s` 分列）；旧正式证据或报告历史表不可删改冒充首轮结果。
4. 主代理提交上述**纯测试脚本/报告/证据/Plan 回执**的新提交作为下一轮 `reviewed_commit`（`plan_revision` 仍为 `2`），由独立 reviewer 在核对机器空闲后做窄口径 r4 复核（重点亲跑全量 `vm` 与抽查 `vue`、确认每叶外层 ≤10s 与 F-07 断言未削弱）。

### 10.2 取得最终 `pass` 后留交 merge（T-08/T-09，AC-06）的收尾门

- 主代理在获得 `pass` 后：主检出 Plan `status: reviewed`、`T-07` 置 `[x]`（`T-00`～`T-07` 共 8 项 `[x]`，`current_step: 8`、`total_steps: 10`），`plan_revision: 2` 保留，`reviewed_commit` 固定为通过轮次的 `reviewed_commit`；r3 本 Review 与后续 r4 Review 均各自作为 `reviewed_commit` 之上的独立纯文档提交保留。
- merge 五个 checkpoint（`prepared`、`landed`、`canonical_verified`、`archived`、`cleaned`）：在合并组合树上按合规预构建复跑受影响共同入口（含双端 36 叶全 ≤10s、015 偏好、016 受影响组），核对 `canonical_verified` 与 SD-01～04（含 `回书中` 各来源行为）一致后归档。
- 归档链接与导航发布（最小补丁保护主检出 `roadmap-v0.6.md` 用户 WIP）：更新 `docs/README.md:22`（当前 `drafting · 0/9` 与计划链接）、`docs/roadmap-v0.6.md:50`、`docs/research/readest/ownership.md:13/:110` 链接、`docs/design/reader-ui/README.md:15,24,25` 计划链接，以及 SD-01～04 中 4 处 `../../plans/017-assisted-reading.md` 为 `../../plans/archived/017-assisted-reading.md`；报告 §12 追加最终 Review 链接/裁决与 5 个 merge checkpoint 实测结果，清理 ND-1/ND-4 文字小项（合并前可在文本里顺手完成，属于发布文案核对）。
- 证据留存与保护清理：按留存政策保留具名正式证据与全部历史超线/失败记录（含 r1 `10.3499s`、r3 reviewer `11.1071s`/`10.207s` 与过渡批记录）；`wt-guard.ps1` 通过并确认无未提交残留后清理工作树与不再需要的临时 scratch（reviewer 的 `review-r3/` scratch 属临时运行目录，关键证据与数字已全部自包含在本文及 git 固化证据中），在 §9/merge 报告如实登记实际清理结果；全程不干预其他 agent 的进程与工作目录。

## 11. §9 回执草稿（供主代理在纯文档提交本 Review 后追加到主检出 Plan §9）

将 `<doc_commit>` 替换为本 Review 的纯文档提交 SHA 后粘贴（历史回执全部保留）：

```text
- 2026-12-24 · stage: review | review_scope: final | plan_id: READER-017 | plan_revision: 2 | outcome: needs_fix | reviewed_commit: 9e2aed1be3e5ca4d3437908018662b0e09699ff4 | review_doc: docs/reviews/reader-017-r3.md @ <doc_commit> | affected: AC-05（test-discipline ≤10s 外层门），T-06 重开（T-00～T-05 保持 [x]，work_tasks 重算 6/7，T-07/T-08/T-09 保持 [ ]，plan_revision 保持 2）；AC-04 产品回访行为已实证闭合但受计时门不放行 | reviewer: Kimi Code 独立 reviewer 子代理（r1/r2 同一独立 reviewer resume，非实现会话） | next: Plan status 回 executing；仅做测试脚本 verify_assisted_reading.py 编排耗时优化（不动 src、不需重新预构建，保持全部断言原样、LEAVES=36、TIME_LIMIT_S=10.0 不变），优先优化 V-06d（去掉 TXT 段整页 page.reload 与固定 100ms next 循环盲等）并给 V-07a/V-06c 留足外层余量；复用原官方 a01（binary a5f3dab7… 与 inputs 5b79dc0a… 不变）在受控负载下重跑全新双端全量 36 叶正式批（新 script_sha256 全 72 统一且 ≤10.000s），并把 r3 reviewer 首跑 V-06d=11.1071s（prep 0.1501/body 9.5512/clean 0.3274）、V-07a=10.207s（prep 0.1801/body 8.6143/clean 0.3475）原值补记报告 §12 保留后交 1 次窄口径 r4 复审。本轮已闭合：F-07 产品回访根修 CLOSED（reviewer 用 r2 原输入 txt_para=2/locator_json=""/sv=1 真实点击回书中 800ms 后状态「原句出处核验通过，已定位到原段」且 .para-marked 含目标句；EPUB 对照点击 exact 跳原句；PDF 不手动 pollOnce 靠自然 500ms 轮询 210.2ms 从第 2 页跳回第 1 页含 brook——opts.goToPage 注入与 1 基页码实测正确；V-06d 内 para_pi=999 篡改负向清高亮与保留摘录断言有效），F-01～F-06 在新二进制抽查未回退；plan_revision: 2 与 36 叶合同保持。reviewer 亲跑完整 vue 36/36 PASS（max V-06d 5.4503s，runner wall 97.556s、wrapper 98.356s、resource_wait_s 0.07s、exit 0）；亲跑完整 vm 34/36 收集 PASS（72/72 子进程功能回执全 PASS、cleanup_errors=[]，但 V-06d outer 11.1071s、V-07a outer 10.207s 超 10s，runner wall 198.89s、resource_wait_s 41.375s、批前有外部 dsh-cmp rustc 2 个、批后外部 AV/unittest 并发负载，CLI exit 1；scratch 副本 --collect 复现同样 2 项 FAIL，未重刷掩盖）；self-test 9/9 PASS、work 正式副本 collect 双轨 exit 0、work 固化 72/72 ≤10s（vm max V-02f 9.9685s）。非阻断项：跨书回书中落地后段落级自动高亮/状态保留为 L-1 边界，V-02d 百度百科 errno:2 有界真实重试 oracle 逐字未改裁定合理（errno:2 映射 not_found 为上游映射小观察），N-04 壳 chrome 浅色已在报告披露，ND-1/报告 §4 含 V-06e/f/g 残留字样/§9.1 通式/docfmt 车道 resource_wait_s 报告分列等文字小项留 merge 清理；非我方 review-r3/reviewer-r3-own 并发探针进程由 reviewer 只观测未干预。
```

## 12. 提交与基线完整性核验

- 写本文件前实测：`git rev-parse HEAD` = **`9e2aed1be3e5ca4d3437908018662b0e09699ff4`**，`git status --porcelain` 为空；r1 Review 相对 `88cbe1af`、r2 Review 相对 `2672924f` 均 0 行 diff；`wt-guard.ps1` clean；reviewer 自己启动的全部测试/浏览器进程均已退出（后续复查确认无 `review-r3/probes`、`review-r3/runs` 或内联测试后端残留；扫描中若见他方 `reviewer-r3-own` 路径进程，均非我方创建、绝不停止，也不计入「我方残留」判定）。
- reviewer 仅在工作树创建 `docs/reviews/reader-017-r3.md` 这一个未跟踪文件，未执行任何 git 暂存/提交。最终落盘后的 `git status --porcelain` 与 `HEAD` 复核结果见 reviewer 最终交接回复。
