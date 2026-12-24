---
plan_id: READER-017
plan_revision: 2
review_scope: final
verdict: needs_fix
reviewed_commit: 034f982c9a70c8c252ae5a05a3a43a8a90d349ec
reviewed_at: 2026-12-24
---

# READER-017 · 窄口径独立复审 r4（final，专注 F-08 计时门）

- **裁决**：**`verdict: needs_fix`**（`review_scope: final`，`plan_revision: 2` 不变）。本轮 `reviewed_commit` 为 **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`**。
- **核心结论（务必区分「代码/脚本是否修好」与「Reviewer 是否已在干净窗口实测到全叶 ≤10s」）**：
  1. **r4 的计时编排修复本身是有效、未削弱 oracle 的**：独立 AST 核对 `assert_true` 总数 **279 → 279**、消息零减少，条件差异仅 2 处局部变量改名（谓词完全同构），`LEAVES=36`、`TIME_LIMIT_S=10.0` 未变，`src`/`pac.at`/资产相对 r3 **0 行 diff**。work 固化正式双端均 **36/36 PASS、exit 0、72/72 ≤10s**（`vm` max `9.8038s`，`V-06b/c/d` 为 `8.0053/7.693/8.0503s`）。reviewer 亲跑完整 `vue` 全量 **36/36 PASS、exit 0、max `4.2056s`**。更关键的是：在 reviewer 自己的 `vm` 首跑（虽遭 `79.191s` 外部 `rustc` 侵入导致未改旧叶 `V-05b` 10.1668s 超线）中，**r4 调整后的全部回访叶仍全在 ≤7.997s 通过**（`V-06b` 7.9971、`V-06c` 7.318、`V-06d` 7.3866s）——与 r3 时 `V-06d` 11.1071s 的结构超线相比已明显修好。
  2. **但本轮仍不能给 `pass`，因为 reviewer 未能在干净窗口取得一次亲跑全量 `vm` 36/36 且每叶 ≤10s 的有效计时批**（本轮任务明确要求亲跑两轨 `vm` 也满足 36/36、`exit 0`、每叶 ≤10.000s）：
     - **Reviewer `vm` 首跑（`runs/vm`，已原样保留）**：收集器 **35/36 PASS、exit 1**；全部 36 份子进程功能回执 `PASS`，唯一收集 FAIL 是未改动旧叶 **`V-05b` 外层 `10.1668s`**（body `8.6622s` vs work 正式 `6.3065s`）。包装监控实证该批**批内外部 `rustc` 编译侵入活跃长达 `79.191s`**（占批执行约 44%）。
     - **Reviewer `vm` 次跑（`runs/vm-clean`，60s 安静门，独立目录已原样保留）**：收集器 **34/36 PASS、exit 1**；全部 36 份子进程功能回执 `PASS`。`V-06d` 外层 **`11.5793s`**（body `9.718s`）与 `V-07a` 外层 **`13.5323s`**（body `11.7648s`）超 10s。该批 `rustc` 侵入只有 `1.099s`，但监控显示**批均 CPU 高达 `52.21%`**（work 正式 `vm` 仅 `35.65%`）；紧随批后的 20s 外部采样证实 `rustc=0` 时仍有**两个外部 `auto-ui-tool.exe` 进程各吃约 1.5～2 核及 WebView2/远程桌面负载**把总 CPU 维持在均值 **49.1%（最高 78%）**，导致多个 UI 叶 body 整体上抬（如未改多少断言的 `V-07a` body 从 work 正式 `6.91s` 拉到 `11.76s`）。
     - **为拿真正干净窗所做的第 3 次有硬上限尝试（纯 CPU 水位门，未放批）**：自定义纯 CPU 门要求连续 45s 均值 `<32%`、单秒峰值 `<45%` 且零 `cargo/rustc`（比 work 正式批均值 35.65% 更严）等了 **1200.72s** 仍无一次满足（`best45_mean_cpu = 38.72%`；日志多次记录外部 12～16 个 `rustc` 并发把 CPU 推到 99.9%）。门禁按硬预算超时退出（exit 4，落盘 `pure-gate-timeout.json`），**0 个测试被放出**（避免继续制造满载无效超线样本）。
  3. **纪律依据**：`test-discipline.md` 既有「新叶 >10s 须 `needs_fix`」，也有 §70-92「统一批前检查其他 agent 测试/编译并在其活跃时等待、不得声称机器空闲」——两次完成的 reviewer `vm` 批均在实测重外部负载下执行，第三次干净窗等待 20 分钟未获窗口。Reviewer **不能**拿这两次负载被侵入的 >10s 批去证明产品/脚本有内在慢叶问题（反向也不拿它们凑 `pass`），所以给出 **`needs_fix`（环境/占用导致的计时验证未闭合）**，而非修改产品代码或删弱断言的修复要求。
- **下一步路由（主代理/编排器执行；reviewer 未改主 Plan、未提交任何文件）**：
  - **代码、测试脚本与二进制一律不需要再改**：`script_sha256` 保持 **`6491e812363456ee49a3742c4c60e32b9d405b9d92c6839117d6c92f0bb33d92`**，`reviewed_commit` 可继续保持 **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`**，`binary_sha256` `a5f3dab7…` 与 `a01-delivery.json`（`inputs_sha256` `5b79dc0a…`）完全复用，**零构建**。
  - **编排器协调一次机器安静窗后的纯重跑确认**（这是环境排期问题，建议按 `test-discipline` §85 优先使用仓内/平台已有的共享执行租约或与各 agent 协调暂停桌面 AV/编译任务的方式；不要在其他 agent 持续跑 `auto-ui-tool` GUI 循环和 `rustc` 波时盲等或盲跑）。重跑工作树当前**未改**的 `verify_assisted_reading.py --profile vm`（全 36 叶、`--inputs` 官方 `a01`、全新目录），要求 **36/36 PASS、7 父组全 PASS、exit 0、每叶 `outer_wall_s ≤ 10.000s`**；`vue` 已由本轮 reviewer 亲跑 36/36 max 4.2056s 及 work 正式 36/36 max 4.3507s 闭合，脚本不变无需因计时修复重跑（可按编排器惯例同时复跑或复用同 sha 证据并注明来源）。
  - 本 Review 已**自包含固化**所有失败首跑/负载侵入批的精确叶号、`outer_wall_s` 三阶段、门参数与外部负载指标（作为 git 内持久证据，满足测试纪律「保留首跑结果」要求，不强制为此单独改报告再产生新提交）；merge 时可顺手在报告 §12 加一行指向 r4 Review 链接即可。
  - **窄预算说明**：主 Plan 授权的「最多 1 次窄口径 r4 修复与复审」已由本轮评审使用完毕并给出 `needs_fix`。由于剩余动作**只是环境安静窗下的纯占用复跑确认**（同一棵 `reviewed_commit`、同一 `script_sha256`、零代码变化），不需要再走一轮代码修复大循环；建议主代理/编排器在协调到安静窗跑出合格 `vm` 批后，显式指定一个**仅核验安静窗回执/哈希/≤10s 与不变 `reviewed_commit` 的窄占用确认步**（若由独立 reviewer 执行，可约定为一次 occupancy-only 确认，不重开代码审查）。

## 1. Reviewer 身份、窄口径范围与写入边界

- **Reviewer 身份**：Kimi Code 独立 reviewer 子代理（非人类评审员，底层模型具体版本号未披露），自 r1 一路 resume 的同一独立非实现 reviewer 会话；未参与本轮或任何轮次的代码/测试编写。本轮按主 Plan `bc0b921` 的窄口径 r4 授权（commit `242e97b` 内回执亦载明）只审 F-08 计时门、脚本断言零删减与绑定完整性、以及报告 r4 文字项，不重开 r1～r3 已闭合产品项（产品二进制未变）。
- **平台与能力边界**：Windows 本机，`vue` = Chromium，`vm` = 桌面 AV WebView2（均用预编译官方 `a01` 产物）；平台/移动/付费商业边界沿用 r1～r3 已核口径（`plan_revision: 2` 未变，不在本轮重开）。
- **写入纪律严格遵守**：工作树内唯一新增为本文件 `docs/reviews/reader-017-r4.md`（未跟踪、不 `git add`/commit/checkout/reset/stash）。r1/r2/r3 Review 零改动（详见 §2）；未改任何代码/测试/SD/报告/证据/Plan；主检出只读未动。所有 reviewer 输出均在 `D:/autostack/plan-artifacts/reader-017/review-r4/` 下；`--collect` 仅在复制到 scratch 的副本上执行。全程零 `cargo`/`rustc`/`gen-vue`/`vite`/预构建构建命令，未停止任何他方进程（包括外部 `auto-ui-tool`、`ToDesk`、他方测试 Python 进程）。

## 2. 冻结基线与身份核验（开始、亲跑后、写文件前三次核 HEAD）

| 项 | 本轮实测 |
|---|---|
| 工作树 / 分支 / HEAD | `D:/autostack/.wt/reader-017/auto-reader` / `codex/reader-017-dev`；三次 `git rev-parse HEAD` 均为 **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`**；写本文件前 `git status --porcelain` 为空 |
| 祖先链与 r1～r3 历史 | `9e2aed1`（r3 reviewed）、`0c966212`（r3 Review 纯文档提交，仅含 `docs/reviews/reader-017-r3.md` 253 行新增）、`0290aa5a`、`88cbe1af`、`2672924f` 均 `merge-base --is-ancestor` rc=0。`git diff` 相对各自原始提交：r1 vs `88cbe1af` **0 行**、r2 vs `2672924f` **0 行**、r3 vs `0c966212` **0 行** |
| `src`/`pac.at`/资产不变与 `wt-guard` | `git diff 9e2aed1..034f982 -- src pac.at` 为 **空（0 行）**；相对 r3 除固化 evidence 外仅改 `docs/reports/reader-017.md`、`docs/reviews/reader-017-r3.md`（祖先带来的纯文档提交）、`docs/specs/reader/assisted-reading.md`、`tests/product/verify_assisted_reading.py`。`wt-guard.ps1` 输出 clean、exit **0**；无 `specs.json` |
| 主检出权威 Plan | 主检出 HEAD = **`242e97b13acb0db5facba591b8d9d54e43b98489`**；Plan 文件 sha256 与 `git show 242e97b…:` 均为 **`429e487a461be2221dc2f73cd88a12898fa4ac92cc3a62b45b0874f771d2c94d`**。`plan_revision: 2`、`status: execution_done`、`current_step: 7`、`total_steps: 10`、`touched_goals: []`，`T-00`～`T-06` `[x]`、`T-07`～`T-09` `[ ]`；`bc0b921` 是 `242e97b` 祖先（窄 r4 授权祖先链成立），§9 含 r3 `needs_fix` 回执（`@ 0c966212…`）、窄 r4 授权段与最新窄 r4 work `execution_done` 重交接回执（记录新 `script_sha256` 与新 `reviewed_commit` `034f982…`） |
| `a01` manifest / 二进制 / harness / 脚本 sha | `a01-delivery.json` sha（=`inputs_sha256`）= **`5b79dc0aac4b932be49693c8bc368b14a5f87bbbb29fa24d0be1008a8c07f78e`**；磁盘二进制 sha = **`a5f3dab7d3d417e9527a3edc99fe5be3bba9c1f5a1e360a504c087eb57d3bc9a`**（与 manifest 一致）；`reading015_harness.py` sha = **`0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`**；工作树 `verify_assisted_reading.py` sha 实测 = **`6491e812363456ee49a3742c4c60e32b9d405b9d92c6839117d6c92f0bb33d92`**（与给定值一致，**区别于 r3 脚本 sha**） |
| `source_fingerprint` 与快照一致 | 用 `prepare_reading_build.tree_fingerprint` 对快照重算与 manifest `source_fingerprint`（`b29ff8229330b268899bf62af86a0a2b98ed65cc8c815705945cb798b05dbc68`）完全一致；预构建快照 `src`（`D:/autostack/plan-artifacts/reader-017/build/ws/a01/src`）与工作树 `src` 全量逐文件 sha **0 差异**——证明未重跑预构建而复用 `a01` 是有效的 |

## 3. 脚本 diff 审计、断言零删减核验与固化证据

### 3.1 测试脚本 diff 逐行审查与独立 AST 核对

- **独立 AST 比对（比 work 仅比消息文本更严格）**：提取 `9e2aed1` 与当前 `034f982` 中所有 `assert_true` 调用的 `(条件 AST 反解析字符串, 消息字符串)`：
  - 两版本 `assert_true` 总数均为 **279 次**（0 减少、0 删除）；
  - **消息文本多重集差异 = 0**（没有任何原断言消息丢失）；
  - **条件字符串多重集差异仅 2 条**，逐行核对 `git diff` 后确认全部是 `V-06d`→`V-06b` 迁移 TXT 段时的**局部变量防冲突改名**，谓词逻辑完全同构：
    - 旧 `st_ch == 200 and isinstance(chj, dict) and chj.get('body')` → 新 `st_ui_ch == 200 and isinstance(ui_chj, dict) and ui_chj.get('body')`（消息同为 `'TXT chapter 1 fetched for revisit para index'`）；
    - 旧 `txt_card.get('ok') is True` → 新 `ui_card.get('ok') is True`（消息同为 `'TXT verified paragraph card added for revisit click'`）。
  - `V-07a` 的所有 `assert_true` 条件字符串 **100% 未变**（不在缺失差异列表中）。
- **常量与占用门**：`len(LEAVES) == 36`、`TIME_LIMIT_S == 10.0`；`machine_build_occupancy()` 从 `cargo/rustc` 扩为 `cargo/rustc/nextest/cargo-nextest`（保留排除自身进程树与 parents/children 逻辑），比原来更严而非放宽；脚本内占用门轻量只判编译工具，跨进程 AV/python 活动等待放在外部包装层（`occ_gated_run.py`）执行，不碰单叶计时。
- **叶分布变化核对**（保持 36 叶不变）：
  - `V-06a`：恢复为只含原断言与原返回字段 `res_a`（本轮亲跑回执 `details` 中也无新增 UI 键）；
  - `V-06b`：原有 Notes Relay 503 歧义/对账全部断言在前执行并保存到 `res_b` 后，追加 TXT `meadow` 已核验段锚卡 UI 回访。通过 `/vocab/list` 动态读卡数 `ui_n_cards` 定有界 `next` 循环上限 `min(max(ui_n_cards+1,2),14)`（按实际卡数封顶且至少允许翻一圈），内层用 `polling=40` 条件等待而非固定 100ms 盲等，最后仍有硬断言 `assert_true("meadow" in cur_w, ...)`；直接 `open_shell` 打开 TXT URL 一次、**去掉了 `page.reload`**；含 `para_pi=999` 篡改负向点击（断言状态含「需重新定位」和原句、`.para-marked` 不再含原句、页面显示 `原书已修订`）及 `finally` 原字节恢复 `vocabulary.json`；
  - `V-06c`：保留原 API 回访全部断言与 PDF 第 2 页→回第 1 页真按钮断言，`next` 循环把固定 `wait_for_timeout(100)` 改为条件等待（`polling=40`），循环上限从 5 改为 8（循环后仍有硬断言卡名匹配，多给有界尝试而非放宽结果）；
  - `V-06d`：保留原预览/确认写入/评分断言与 EPUB 回访真点击/引擎 `lastCitationJump.exact`+quote 断言，TXT 段移出（减轻该叶负担）；
  - `V-07a`：3 张截图与全部断言不变，仅非断言 `200ms` 固定 sleep 改为 `wait_for_function("() => window.innerWidth === 1200/375")` 视口精确条件等待（比固定 sleep 更严格可靠），暗色绘制微等 `120ms`→`40ms`。

### 3.2 72 份固化正式回执、`self-test`、scratch `collect`、新旧占用文件

- **72 份新固化回执**（`docs/plans/evidence/017/formal/{vue,vm}`）：
  - 全部 `status: PASS`、`error` 空、`details` 非空、`cleanup_errors=[]`；`outer_wall_s` **72/72 ≤ 10.000s**：`vue` max **`4.3507s`（`V-02f`）**，`vm` max **`9.8038s`（`V-02f`）**；`V-06a/b/c/d` 在 `vm` 分别为 `2.1963 / 8.0053 / 7.693 / 8.0503s`，`V-07a` `8.2296s`。
  - 72 份四重 sha 唯一且等于新组 **`(6491e812…, 0682d4ec…, 5b79dc0a…, a5f3dab7…)`**。两轨 `summary-run.json` 均 `PASS`、exit 0、7 父组全 PASS、counts `{expected:36,receipts:36,pass:36,fail:0,not_run:0}`；脚本内 `total_outer_wall_s` 为 **`91.719s`（`vue`）/ `178.344s`（`vm`）**（36 个单叶 `outer_wall_s` 求和分别为 `91.666s`/`178.304s`，几乎相等，因叶执行严格串行、叶间 runner 开销极小——报告把该数称为叶执行累计外层的近似口径，数值与 summary 字段一致），脚本内 `resource_wait_s` 为 `0.095s`/`0.072s`。
  - **固化 `outer-occupancy.json` 两轨均已被 `git ls-files` 确认为受跟踪文件**，实测内容：work `vue` `outer_prebatch_wait_s=77.844s`、`batch_external_build_active_s=2.257s`、`batch_max_external_build_count=3`、`quiet_gate_s=15.0`、`outer_runner_wall_s=92.574s`、`batch_mean_cpu_pct=54.34`；work `vm` `outer_prebatch_wait_s=661.435s`、`batch_external_build_active_s=0.0s`、`batch_max_external_build_count=0`、`quiet_gate_s=45.0`、`outer_runner_wall_s=179.081s`、`batch_mean_cpu_pct=35.65`（`outer_runner_wall_s` 与 `summary.total_outer_wall_s` 差约 0.85s 为子进程 Python 启动与收尾开销，正常）。报告 §4 行 42/43 引用的正是这组外层包装数字（没有把 `77.844`/`661.435s` 预批等待混进叶 `outer_wall_s`）。
  - 新断言在固化回执 `details` 中实证：两轨 `V-06b` 均有 `txt_revisit_status="原句出处核验通过，已定位到原段"`、`txt_revisit_para_pi=2`、`broken_anchor_status="需重新定位（保留摘录：A quiet brook runs beside the meadow in spring.）"`；`V-06c` 有 `pdf_revisit_status="原句出处核验通过，已返回原书第 1 页"`、`pdf_revisit_page="1"`；`V-06d` 有 `epub_revisit_status="原句出处核验通过，已返回原处"` 且 `epub_revisit_jump.exact=true`（`range_text==quote`）。
  - 20 张固化截图 `sha_matches_leaf_record` **全为 True** 且文件 sha 与 meta 全相等；meta `collect_exit` 两轨均 0、`self_test_exit=0`。
- **`--self-test`（本轮亲跑）**：exit **0**，墙钟 **0.2316s**，9/9 检查全 true。
- **CLI `--collect`（scratch 副本 `review-r4/collect-work/{vue,vm}` 亲跑，未对 worktree evidence 直接跑）**：`vue` exit **0**（0.5216s）、`vm` exit **0**（0.5435s），7 父组全 PASS，36/36 PASS、`not_run=0`。
- **旧预构建回归（复用 work 证据）**：`evidence-meta.json` 与 `summary.json` 核对未变：同二进制/脚本下 `prefs-vue`/`prefs-vm` 各 28/28 PASS（`lane-meta.wall_s` 47.731 / 52.916s），`docfmt-vue`/`docfmt-vm`/`docfmt-vm-full2` 均 27/27 PASS exit 0（`lane-meta.wall_s` 90.327 / 153.662 / 218.406s；`docfmt-vm` max outer 9.4144、`full2` max 8.7515s）。
- **r4 过渡失败批在盘上原样存在且数值核对一致**（均在 `D:/autostack/plan-artifacts/reader-017/runs/` 下，reviewer 直接读取各自 `summary.json`、回执与 `outer-occupancy.json`）：
  - `formal4-vm-attempt1`：`summary.json` `fail:4, pass:32`、`total_outer_wall_s=212.513s`。外层 >10 的 4 叶为 `V-02f` **11.767s**（body 9.8585，回执 PASS）、`V-03b` **11.6554s**（body 10.2078，回执 PASS）、`V-06a` **12.6208s**（body 11.2056，回执 PASS）、`V-04d` **13.4782s**（回执功能 `FAIL`，error 为 `Page.wait_for_selector Timeout 6000ms exceeded` 等 `#as-top-toggle`——与报告写的「selector 6s 超时」一致；注意此叶子进程本身功能 FAIL 而不仅是超线，报告亦如实区分了 `selector 6s 超时`）。`outer-occupancy.json` 记录 `outer_prebatch_wait_s=79.362s`。
  - `formal4-vm-attempt2`：`pass:35, fail:1`，唯一非 PASS `V-06a` outer 精确值 **`12.0075s`**（报告/交接写 3 位小数 `12.008s`），body **`10.5828s`**，**子进程回执 `status=PASS`、`error` 空**（功能全过仅超线），`batch_external_build_active_s=18.002s`。
  - `formal4-vm-attempt3`：`pass:34, fail:2`，非 PASS `V-04b` 精确 outer **`10.3474s`**（报告写 `10.347s`，回执 PASS）与 `V-04d` **`14.0382s`**（报告写 `14.038s`，子进程 selector 6s 超时 FAIL）；`V-06a/b/c/d` 与 `V-07a` 均 PASS；`outer-occupancy.json` `batch_external_build_active_s=79.31s`（与报告一致）、`batch_max_external_build_count=5`。
  - `formal4-vm-attempt4`：`pass:31, fail:5`，外层 >10 的 5 个未改旧叶为 `V-01g` **11.3578s**、`V-02f` **13.9437s**、`V-03b` **10.9379s**、`V-04b` **15.7006s**（该叶回执功能 FAIL 为 selector 6s 超时）、`V-04d` **14.4573s**（回执 PASS）；回访叶 reviewer 亲查原回执均 PASS 且 ≤10s（`V-06a` 2.9883、`V-06b` **8.5248**、`V-06c` 8.5162、`V-06d` 8.3629、`V-07a` **8.5254s**——`V-07a` 也是 8.5254s，风暴下回访相关叶均守住 10s 内）；`outer-occupancy.json` `batch_external_build_active_s=198.16s`、`batch_max_external_build_count=14`、`batch_mean_cpu_pct=72.05`。
  - `wrapper-pre-wait.log` 在盘存在且原文含逐字 `starting clean docfmt-vm rerun after wait_s= 300.59 occ_end= 3`，解释了 `300.59s`/`occ_end=3` 的来源——属外层 `rerun_docfmt_vm.py` 在启动内层车道进程之前的包装预等（与内层 `resource_wait_s=63.705s` 是先后串联的两段不同等待，报告 §9.1 三层口径解释清楚：包装预等 300.59s 不计入 `lane-meta.wall_s=218.406s`）。**非阻断小跟踪项**：该 `.log` 被 `.gitignore:33` 的 `*.log` 规则忽略、`git ls-files` 不在跟踪列表中（而报告写「已原文固化在 evidence/...」）——好在逐字原文已完整内联进受跟踪的报告 §9.1 正文，merge 发布时 `git add -f` 补入该文件（或改存 `.txt`/`.json`）即可消除链接悬空。另报告 §9.1 末句「全部 27 份回执均固化于 `prebuilt-reg/`」实际形态是 5 个目录各存 `summary.json`（内嵌 27 条 `cases` 逐叶数据）+ `lane-meta.json` + `lane.log`（无独立 `receipt.json` 文件）——数据均在受跟踪的 `summary.json` 中，仅措辞可顺手写准为「`summary.json` 内嵌 27 叶逐条记录」（均非阻断）。

## 4. Reviewer 亲跑与机器占用报告（test-discipline 格式）

### 4.1 占用门工具审查与三次 `vm` 尝试的外层包装事实

- **`occ_gated_run.py` 源码审查（只读使用，未修改该文件）**：它不改 `verify_assisted_reading.py` 代码或单叶计时，先采样等 `quiet_streak_s` 安静窗（CPU `<45%` 且无候选外部进程 CPU 速率 `>0.12` 核），再原样 `subprocess.run` 调用 `verify_assisted_reading.py`，监控线程每秒统计 `rustc.exe` 数量并写 `outer-occupancy.json`。但实测发现该外部包装器的两个测量局限（**外部包装器本身在 git 外，不影响 `script_sha256`**）：
  1. 预批 `active_other` 的判定阈值 `rate > 0.12` 核在 20 逻辑核上只相当于 **0.6% 总 CPU**——日志中多次在总 CPU 仅 **19%～29%** 的干净段把 `quiet_streak` 清零，导致在错误的高负载时段（后续总 CPU 升到 45～55%）才放行；
  2. 批内监控 `batch_external_build_active_s` **只统计 `rustc.exe`**，不统计非编译的外部 `auto-ui-tool`/AV/GUI/python 测试负载——因此 `vm-clean` 批内 `rustc` 侵入显示仅 `1.099s`，但 `batch_mean_cpu_pct` 却高达 **52.21%**，Reviewer 在批后做的独立外部进程采样才发现是两个外部 `auto-ui-tool.exe` 进程（`D:\autostack\auto-ui\...` 与 `.wt\edit-036\...`）各持续消耗约 1.5～2 核，外加 WebView2/`ToDesk` 远程桌面/GUI 负载。
- 因此 reviewer 第三次改用**直接按总 CPU 水位**的纯 CPU 门（`review-r4/pure_cpu_gated_run.py`）：要求连续 45s 每秒 `cpu_percent` 均值 `<32%`、45 个样本最大值 `<45%`、且 45 个样本采集时刻均无 `cargo/rustc/nextest`（1s 采样 + 每秒轻量名称计数）；批内监控线程仅做 `psutil.cpu_percent(interval=1.0)` 纯采样。该门按设计工作：外部 99.9% CPU 编译潮期间一秒都没放行，硬等满 1200s 因最佳 45s 均值 38.72% 未达 <32% 而主动超时退出（未启动测试批）。它的 **1200s 全程日志**（每 20s 一行 `roll45_mean`、`rustc_n`）保存在后台任务输出与 `runs/vm-pure-quiet/pure-gate-timeout.json`，是本轮机器持续重外部负载的直接一手证据。
- **资源等待时间单列**：下面表内「外层预批等待」为测试会话开始前外部占用包装器等待时间（`occ_gated_run` 的 `outer_prebatch_wait_s`，或纯 CPU 门 `waited_s`），**不计入**任何叶 `outer_wall_s`，也不计入 runner `total_outer_wall_s`；脚本内部 `resource_wait_s` 另列。

### 4.2 会话实测表（严格区分 reviewer 亲跑与 work 复用证据）

`Preparation/build` 均为测试会话内现场构建（全部 **0s**，用预构建 `a01`）。三阶段列明确标注为回执字段求和。

| Test module / actual scope | 证据归属 | 结果与执行/排除数 | Preparation/build | Discovery | Tests（body / 回执阶段和） | Cleanup | Total wall time（预批等待/`resource_wait_s`/批内 `rustc` 侵入单列） |
|---|---|---|---|---|---|---|---|
| `--self-test` | **本轮 reviewer 亲跑** | 9/9 检查全 true、exit 0 | 0s | 未单列 | 内存执行，未单列 | 进程直接退出 | **0.2316s** |
| CLI `--collect`（scratch 副本 `collect-work/vue` 与 `vm`） | **本轮 reviewer 亲跑** | 两轨各 36/36 PASS、7 父组全 PASS、均 exit 0 | 0s（含 `h.Inputs` sha 校验） | 复核 36 叶，未单列 | 未重跑产品 | 未执行产品清理 | `vue` **0.5216s**、`vm` **0.5435s**（外层实测各次墙钟） |
| **完整 36 叶统一批 `vue`**（无 `--case`，官方 `a01`；经已审 `occ_gated_run` `--quiet-streak-s 45`） | **本轮 reviewer 亲跑**（`review-r4/runs/vue`，`summary.json` 与 `outer-occupancy.json` 保留） | **36/36 PASS**，7 父组全 PASS，`not_run=0`，`status=PASS`，exit **0**；max outer **`4.2056s`（`V-02f`）**；36 份回执四重 sha 均为新组、`cleanup_errors=[]` | 0s | 固定 36 键，未单列 | `child_body_s` 求和 **45.8930s**（`prep_s` 和 **4.8208s**） | `cleanup_s` 求和 **8.1349s** | runner `total_outer_wall_s` = **90.509s**；包装 `outer_runner_wall_s` = **91.163s**；含外层预批等待的总外层实测 = **139.05s**（命令 Bash 总耗时 **139.168s**）。**外层预批等待 `outer_prebatch_wait_s` = 47.277s**（`quiet_gate_s=45.0`）；脚本内 `resource_wait_s` = **0.08s**；**批内外部 `rustc` 活跃秒 `batch_external_build_active_s` = 0.0s**（max rustc=0；`batch_mean_cpu_pct=54.86%`——即使总 CPU 均值 54.86% 时 `vue` 叶也全部 ≤4.21s，说明 `vue` 对该级背景负载不敏感） |
| **Reviewer `vm` 首跑（完整 36 叶，`occ_gated_run` 45s 安静门）** | **本轮 reviewer 亲跑**（`review-r4/runs/vm`，原目录原值完整保留未重刷/未删） | **收集器 35/36 PASS、exit 1**；但 **36/36 子进程功能回执 `status=PASS`、`error` 空、`cleanup_errors=[]`**；收集 FAIL 仅未改旧叶 **`V-05b`（outer `10.1668s`）**；**r4 改动回访叶 `V-06b/c/d` 为 `7.9971 / 7.318 / 7.3866s` 全 PASS ≤10s**，`V-07a` `9.4226s` PASS；`V-06`、`V-07` 收集父组 PASS，仅 `V-05` FAIL | 0s（复用预构建） | 固定 36 键 | `child_body_s` 求和 **134.6820s**（`prep_s` 和 **5.1539s**） | `cleanup_s` 求和 **8.7968s** | runner `total_outer_wall_s` = **180.897s**；包装 `outer_runner_wall_s` = **181.534s**；含预批等待总外层实测 = **1210.79s**（命令 Bash 总耗时 **1211s 量级**，工具记录 20m11s 任务总时长）。**外层预批等待 `outer_prebatch_wait_s` = 1028.569s**（多次达 23～26s 后受外部微进程速率>0.12 重置）；脚本内 `resource_wait_s` = **0.08s**；**批内 `rustc` 活跃秒 = `79.191s`**（max 2，`batch_mean_cpu_pct=34.79%`）——批内遭外部编译侵入，非干净窗口有效批 |
| **Reviewer `vm` 次跑（`vm-clean`，`occ_gated_run` 60s 安静门）** | **本轮 reviewer 亲跑**（`review-r4/runs/vm-clean`，独立目录原样保留） | **收集器 34/36 PASS、exit 1**；**36/36 子进程回执功能 `PASS`**；收集 FAIL 为 **`V-06d`（`11.5793s`）与 `V-07a`（`13.5323s`）**；`V-06b` 9.7895s、`V-06c` 9.8352s 仍 ≤10s（余量仅约 0.21s/0.16s）；`V-06`/`V-07` 收集父组 FAIL | 0s（复用预构建） | 固定 36 键 | `child_body_s` 求和 **147.4721s**（`prep_s` 和 **4.9045s**） | `cleanup_s` 求和 **9.6811s** | runner `total_outer_wall_s` = **195.387s**；包装 `outer_runner_wall_s` = **196.022s**；含预批等待总外层实测 = **257.874s**。**外层预批等待 `outer_prebatch_wait_s` = 61.496s**；脚本内 `resource_wait_s` = **0.074s**；批内 `rustc` 活跃秒 = **`1.099s`**（max 1），**但批均 CPU `52.21%`（非 `rustc` 外部 AV/GUI 负载侵入）**——同属外部负载被侵入的无效干净批 |
| **Reviewer `vm` 第 3 次硬上限纯 CPU 门尝试（`vm-pure-quiet`，均值<32%/峰值<45%/零编译持续 45s）** | **本轮 reviewer 亲跑门禁（批未启动）** | **未执行任何产品测试（0 叶运行）**：等满硬预算 1200s 未获干净窗，落盘 `pure-gate-timeout.json`（`{"waited_s": 1200.72, "best45_mean_cpu": 38.72}`），脚本 exit **4** | 未启动测试 | — | 未运行 | 未启动后端/浏览器 | 门禁等待实测 **1200.72s**（后台任务总墙钟 20m01s，任务最终 exit 4）；`batch_external_build_active_s` 不适用（未进批） |
| work 本轮固化正式双端 `formal4-{vue,vm}`（72 回执） | **复用 work 证据 + 本轮结构/sha/≤10s/details/占用 JSON 亲核与 scratch `--collect`** | work 两轨各 **36/36 PASS**、7 父组全 PASS、exit 0；72/72 ≤10s（`vue` max 4.3507 / `vm` max 9.8038，`V-06b/c/d` `vm` 为 8.0053/7.693/8.0503s） | work 官方完整预构建（r3 周期同一 `a01`，`src`/二进制未变，预构建墙钟 `940.03s`） | 36 固定叶 | 报告 §5 72 行与回执数值本轮比对 **0 差异** | `cleanup_errors` 全 `[]` | 脚本内 `total_outer_wall_s` **91.719 / 178.344s**、内层 `resource_wait_s` **0.095 / 0.072s**；外层包装预批等待 **77.844 / 661.435s**、包装 `outer_runner_wall_s` **92.574 / 179.081s**、批内 `rustc` 活跃 **2.257 / 0.0s**（`outer-occupancy.json` 已入 git 跟踪） |
| 同二进制旧预构建回归五车道 | **复用 work 固化车道证据（`summary.json`/`summary_sha256` 核对一致）** | `prefs-vue`/`prefs-vm` 各 28/28 PASS exit 0；`docfmt-vue`/`docfmt-vm`/`docfmt-vm-full2` 均 27/27 PASS exit 0（`docfmt-vm` 本轮首轮即全 PASS） | 0s（`--inputs` 预构建） | 固定项 | 内嵌于 `summary.json` `cases`/`records` | 含于车道 | `lane-meta.wall_s` 47.731 / 52.916 / 90.327 / 153.662 / 218.406s（`summary.json` 内层 `total_outer_wall_s` 与 `resource_wait_s` 已在 r3/本节核清） |

### 4.3 逐叶外层墙钟对照表（36 叶 × 四组完整批：work 固化双端 + reviewer 亲跑三批）

单位均为秒，数值直接读自各叶 `receipt.json` 的 `outer_wall_s`（`round` 4 位小数显示）。`>` 标记者为收集器超 10s 判 FAIL 的叶（其**子进程功能回执全部 `status=PASS`、`error` 空**）。注意后三列 reviewer `vm` 中第 4 列对应 `runs/vm`（首跑，批内 `rustc` 侵入 79.19s），第 5 列对应 `runs/vm-clean`（次跑，批均 CPU 52.21% 外部非编译负载）；r4 改动回访叶 `V-06b/c/d` 在前两批 `vm` 中的第 1 次表现分别为 7.9971/7.318/7.3866s 全过。

| 叶 ID | work 固化 `vue` | work 固化 `vm` | reviewer 亲跑 `vue` | reviewer `vm` 首跑（79.19s rustc 侵入） | reviewer `vm` 次跑（CPU 均值 52.21% 负载） |
|---|---:|---:|---:|---:|---:|
| V-01a | 1.5271 | 1.3880 | 1.3927 | 1.2922 | 1.3454 |
| V-01b | 3.0103 | 7.0671 | 2.6669 | 6.5101 | 6.5767 |
| V-01c | 3.2254 | 6.8057 | 3.0575 | 6.7965 | 7.0884 |
| V-01d | 2.1529 | 6.2342 | 2.0993 | 5.8653 | 6.2065 |
| V-01e | 2.4020 | 7.9249 | 2.2734 | 6.3626 | 6.0120 |
| V-01f | 2.5310 | 2.4250 | 2.3598 | 2.3923 | 2.3558 |
| V-01g | 2.0641 | 5.6181 | 1.9839 | 6.0221 | 5.9231 |
| V-02a | 1.4318 | 1.3589 | 1.3914 | 1.4740 | 1.3423 |
| V-02b | 1.4777 | 1.3766 | 1.4966 | 1.4134 | 1.4427 |
| V-02c | 2.4009 | 2.4738 | 2.2417 | 2.3003 | 2.4297 |
| V-02d | 3.6545 | 3.5102 | 3.3086 | 4.5109 | 4.5192 |
| V-02e | 1.5707 | 1.6370 | 1.3441 | 1.3792 | 1.2760 |
| V-02f | 4.3507 | 9.8038 | 4.2056 | 9.5609 | 8.3225 |
| V-03a | 2.3929 | 2.4573 | 2.3945 | 2.5450 | 2.4933 |
| V-03b | 3.0818 | 6.5877 | 2.9698 | 6.9785 | 6.9146 |
| V-03c | 1.3111 | 1.2728 | 1.2931 | 1.3838 | 1.3259 |
| V-03d | 1.7791 | 1.7449 | 1.7710 | 1.8235 | 1.7937 |
| V-03e | 2.3761 | 6.2360 | 2.3971 | 6.3310 | 6.4361 |
| V-04a | 1.4433 | 1.4839 | 1.6519 | 1.6223 | 1.6291 |
| V-04b | 3.4453 | 7.4061 | 3.5463 | 7.4777 | 7.6787 |
| V-04c | 1.2688 | 1.2778 | 1.3397 | 1.2715 | 1.3710 |
| V-04d | 3.0433 | 7.3088 | 3.2232 | 7.7635 | 7.6005 |
| V-05a | 2.5097 | 8.1157 | 2.6051 | 6.7191 | 6.5416 |
| V-05b | 3.8876 | 7.4951 | 3.9490 | **10.1668（超线）** | 8.3770 |
| V-05c | 1.6504 | 1.5025 | 1.6098 | 1.7527 | 1.6240 |
| V-05d | 3.0758 | 6.5741 | 3.0386 | 7.8752 | 7.0682 |
| V-05e | 2.0927 | 5.7601 | 2.1492 | 6.1658 | 6.9913 |
| V-05f | 2.3619 | 6.0827 | 2.4342 | 6.2244 | 7.1524 |
| V-05g | 1.5421 | 1.5043 | 1.5670 | 1.5525 | 1.6406 |
| V-06a | 2.2753 | 2.1963 | 2.2964 | 2.2987 | 2.2976 |
| V-06b | 4.1441 | 8.0053 | 4.1543 | 7.9971 | 9.7895 |
| V-06c | 3.4784 | 7.6930 | 3.4998 | 7.3180 | 9.8352 |
| V-06d | 3.6002 | 8.0503 | 3.5995 | 7.3866 | **11.5793（超线）** |
| V-07a | 3.8221 | 8.2296 | 3.7862 | 9.4226 | **13.5323（超线）** |
| V-07b | 2.7809 | 7.3331 | 2.7964 | 6.6115 | 8.1102 |
| V-07c | 2.5043 | 6.3638 | 2.5662 | 6.2753 | 8.6919 |

## 5. AC、任务与非阻断项评估（窄口径）

- **AC 状态（基于已验证代码与证据）**：
  - `AC-01`～`AC-04`：work 归属。产品代码/二进制相对 r3 未变，r3 已实证 F-07 与 F-01～F-06 闭合；本轮新测试脚本下 work 正式 `V-01`～`V-07` 父组双端全 PASS（36/36×2），reviewer 亲跑 `vue` 全 36/36 PASS、两次 `vm` 全部 72 个子进程功能断言 PASS（`V-06b`/`V-06c`/`V-06d` 在 reviewer 亲跑 `vm` 回执 details 中同样实测 `txt_revisit_status="原句出处核验通过，已定位到原段"`、`broken_anchor_status="需重新定位（保留摘录：…）"`、`pdf_revisit_page="1"`、`epub_revisit_status="原句出处核验通过，已返回原处"`）。故 **AC-01～AC-04 功能/叶级证据保持成立**（其中 `V-06b/c/d` 回访计时优化本身在 run1 `vm` 中已实测 7.997/7.318/7.387s 有效）。
  - `AC-05`（review 独立复演）：**未完成通过** —— reviewer 本轮亲跑 `vm` 未能取得满足全叶 ≤10s 的干净窗统一批（两次负载被侵入批超线 + 第三次严格纯 CPU 门 1200s 未获窗），按纪律给出 `needs_fix`。
  - `AC-06`（merge）：继续 PENDING（merge-owned）。
- **任务计数建议**：主 Plan `status` 回 `executing`；只重开 **`T-06`**（`T-00`～`T-05` 保持 `[x]`），work 任务计数 **`6/7`**（`total_steps` 保持 `10`），`T-07`～`T-09` 保持 `[ ]`；`plan_revision: 2` 不变。由于修复动作是**机器占用协调后的纯重跑确认**（脚本 sha `6491e812…` 与二进制 `a5f3dab7…` 不变），`reviewed_commit` 若树不变可继续固定为 `034f982c9a70c8c252ae5a05a3a43a8a90d349ec`；待协调出干净窗跑出合格 `vm` 批后，由编排器指定一个 **occupancy-only 的窄确认**（核对该批 36/36、`exit 0`、逐叶 `outer_wall_s` ≤10s、四重 sha 等于当前未变树、F-07/F-08 断言未变），无需再做一轮代码修复审查。
- **非阻断项与说明（不单独阻断；merge/收尾顺手核对）**：
  1. **`wrapper-pre-wait.log` 未入 git 跟踪**：`.gitignore:33` 的 `*.log` 忽略它，而报告 §9.1 写「已原文固化在 `evidence/.../wrapper-pre-wait.log`」。其逐字内容 `starting clean docfmt-vm rerun after wait_s= 300.59 occ_end= 3` 已内联在受跟踪的报告正文中（故证据内容未丢），建议 merge 时 `git add -f` 补入该文件（或转存为 `.json`/`.txt` 纳入提交）后再归档清理工作树。`outer-occupancy.json` 两轨与四元组 `summary.json`/`lane-meta.json` 均已入 git 跟踪。
  2. **报告小措辞与小数位**：① §9.1 末句「完整 `summary.json` 与全部 27 份回执均固化于 `prebuilt-reg/`」实际文件形态是 `summary.json`（内嵌 27 叶 `cases`）而非 27 个独立 `receipt.json` 文件，建议措辞写为「`summary.json` 内嵌 27 叶逐条记录」；② §12 过渡历史中的 `12.008s`/`10.347s`/`14.038s` 为盘上精确值 `12.0075s`/`10.3474s`/`14.0382s` 的 3 位小数写法（对应关系明确、非改数，若要精确到 ms 可写 4 位小数）。报告 §4 已去掉活跃叶列表中的 `V-06e/f/g`（全文 grep 无 `V-06e` 残留），§9.1 空悬「各非通过项」通式已改为明确「本轮首轮与完整重跑均全 27 叶 PASS」+ 三层耗时口径（包装预等 300.59s 不计入 218.406s、内层 153.953+63.705s），§12 已含 r3 记录、`11.1071s`/`10.207s` 原值、窄 r4 说明与 attempt1～4 失败保留——以上 r3 要求的文字闭合项本轮均已核实完成。
  3. **L-1（跨书回访段落级精度）与 N-04（壳 chrome 暗色）**：本轮产品代码未变，维持 r3 非阻断裁定；N-04 已在报告 §10/§11 明确披露，L-1 为跨书落地后段级自动滚动/高亮与状态保留的后续体验边界，留 merge 报告或后续版本打磨说明。主 Plan §6 第 138 行旧句与 §5 修订 2 退役条款一致性核对按授权留 merge 核对（§5 修订 2 条款优先）。

## 6. Merge 收尾门（须待后续干净窗 `vm` 确认与窄占用确认通过后）

- 取得 `pass` 后：主 Plan `status: reviewed`、`T-07` `[x]`（`T-00`～`T-07` 共 8 项 `[x]`，`current_step: 8`、`total_steps: 10`），`plan_revision: 2` 保留，r4 及后续确认 Review 各自作为纯文档提交保留。
- merge 五 checkpoint（`prepared`、`landed`、`canonical_verified`、`archived`、`cleaned`）按 r3/016 流程执行：合并组合树预构建受影响复验、规范与 SD-01～04 一致、`roadmap-v0.6.md` 最小补丁保护用户 WIP、`docs/README.md:22`/`ownership.md:13,110`/`design/reader-ui/README.md:15,24,25`/SD 4 处计划链接改归档路径、报告 §12 补全 r3/r4 与最终 Review 链接并注明所有历史超线批原值已保留；`wt-guard.ps1` 通过后清理工作树与临时 scratch 并如实登记留存路径（`runs/formal4-vm-attempt1..4` 等 reviewer 引用的 scratch 过渡批在清理 `plan-artifacts` 前须确认其留存政策——若报告 §12 写「原样保留于 scratch」，归档清理时应将具名关键回执/summary 一并固化或记录清理后的可追溯位置，避免引用已清理 scratch）。

## 7. §9 回执草稿（供主代理在纯文档提交本 Review 后追加到主检出 Plan §9）

```text
- 2026-12-24 · stage: review | review_scope: final | plan_id: READER-017 | plan_revision: 2 | outcome: needs_fix | reviewed_commit: 034f982c9a70c8c252ae5a05a3a43a8a90d349ec | review_doc: docs/reviews/reader-017-r4.md @ <doc_commit> | affected: AC-05 环境/计时复验门未闭合（非产品或脚本断言缺陷）；建议 T-06 重开（T-00～T-05 保持 [x]，work_tasks 6/7，status 回 executing），T-07/T-08/T-09 保持 [ ]，plan_revision 保持 2 | reviewer: Kimi Code 独立 reviewer 子代理（自 r1 resume 同一独立非实现会话） | next: 代码/测试脚本/二进制/合同一律不再改（script_sha256 保持 6491e812…、reviewed_commit 保持 034f982c…、复用官方 a01 binary a5f3dab7… 与 inputs 5b79dc0a…，零构建）；由编排器协调机器安静窗（建议用共享执行租约或协调外部 AV/编译暂停，采用按总 CPU 水位计的安静门而非 rate>0.12 核即清零的包装阈值，并监控批内非 rustc 外部负载）重跑未改脚本的完整 vm 36 叶统一批取得 36/36、7 父组全 PASS、exit 0、每叶 outer_wall_s≤10.000s 的有效批后，由编排器指定一次仅核对该批回执/哈希/≤10s 的窄占用确认（r3/r4 全部超线历史原值已在 r3 Review 与本 r4 Review 自包含永久保留，merge 时在报告 §12 补 Review 链接即可）。本轮已验证：reviewed_commit/plan_revision/src/二进制与 a01 绑定一致（快照 src 与工作树 0 差异）；LEAVES=36、TIME_LIMIT_S=10.0 不变；独立 AST 断言 279→279、消息零减少、仅 2 处局部变量改名谓词同构、oracle 未弱化；self-test 9/9、scratch collect 双轨 exit 0；work 固化 72 份同新四重 sha 全 PASS ≤10s（vue max 4.3507、vm max 9.8038，V-06b/c/d vm 8.0053/7.693/8.0503s）且 V-06b/c/d 新 UI 断言 details 全部实证、20 截图 sha 匹配、outer-occupancy.json 两轨已入 git；reviewer 亲跑完整 vue 36/36 PASS（max V-02f 4.2056s、runner total_outer_wall_s 90.509s、outer_runner_wall_s 91.163s、外层预批等待 47.277s、脚本内 resource_wait_s 0.08s、批内 rustc 活跃 0.0s、exit 0）；reviewer vm 首跑收集 35/36（36 子进程功能全 PASS，未改旧叶 V-05b outer 10.1668s body 8.6622s，批内 rustc 活跃 79.191s，预批等待 1028.569s，runner wall 180.897s，但 r4 回访叶 V-06b/c/d 已实测 7.9971/7.318/7.3866s 全 PASS 证明编排修复有效）；reviewer vm 次跑 vm-clean 收集 34/36（子进程功能全 PASS，V-06d 11.5793s body 9.718、V-07a 13.5323s body 11.7648s，批内 rustc 仅 1.099s 但批均 CPU 52.21% 外部非编译 AV/GUI 负载侵入，预批等待 61.496s，runner wall 195.387s）；第三次纯 CPU 硬门（45s 均值<32%/峰值<45%/零编译）等 1200.72s 最佳 45s 均值仍 38.72%，按硬预算超时退出未放任何批（两外 auto-ui-tool 各吃约 1.5～2 核与外部 rustc 波持续占用）。原目录 runs/vm 与 runs/vm-clean 均完整保留未重刷。非阻断小项：wrapper-pre-wait.log 被 .gitignore *.log 忽略未入跟踪但逐字行已内联报告（merge 可 git add -f）、报告「27 份回执固化」措辞实为 summary.json 内嵌 27 条 cases、过渡小数 12.008/10.347/14.038 精确值为 12.0075/10.3474/14.0382；L-1 跨书段落精度与 N-04 壳 chrome 保持非阻断，主 Plan §6:138 留 merge 核对。
```

## 8. 提交与基线完整性核验

- 写本文件前实测：`git rev-parse HEAD` = **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`**，`git status --porcelain` 为空；r1/r2/r3 Review 相对 `88cbe1af`/`2672924f`/`0c966212` 均 0 行 diff；`wt-guard.ps1` clean。三个后台任务（首次 `vm` 包装任务 `bash-0jmuiiox`、第二次 `vm-clean` 任务 `bash-2fr5j4fb`、纯 CPU 门任务 `bash-sdm83e3z`）均已全部结束，无 reviewer 后台任务在运行。落盘后最终 `git status` 与 `HEAD` 复核见交接回复。
