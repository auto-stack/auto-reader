---
plan_id: READER-017
plan_revision: 2
review_scope: final
verdict: pass
reviewed_commit: 034f982c9a70c8c252ae5a05a3a43a8a90d349ec
reviewed_at: 2026-12-24
---

# READER-017 · occupancy-only 纯占用窄确认终审（r5 · final）

- **裁决**：**`verdict: pass`**（`review_scope: final`，`plan_revision: 2` 不变，`reviewed_commit` 固定为 **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`**）。
- **本轮结论（occupancy-only，零代码/脚本/二进制变化）**：承接 r4 Review 明确建议并由主代理编排器在 `2a9fa746` 授权的纯占用重跑路线，Reviewer 使用经源码审查的 git 外占用门 `occ_clean_run.py`（`--cpu-max-pct 47.0 --streak-s 20`）在**全新目录**亲跑了完整 36 叶统一批 `vm`——**第 1 次尝试即全绿，无需任何重试**：收集器 **36/36 PASS、7 父组全 PASS、exit 0、`status: PASS`**，最大单叶 `outer_wall_s` **`V-02f = 9.7443s`**（全部 36 叶 `≤10.000s`），36 份子进程回执全部 `status=PASS`、`error` 空、`cleanup_errors=[]` 且四重 sha 与冻结新组完全一致。批占用指标极干净：**批内 `rustc` 活跃 `0.0s`（峰值 0）、批均 CPU `32.2%`、CPU≥65% 秒数 `0.0s`**（外层预批等待仅 `22.83s`）。
- 结合本轮仍实测全绿的**我方 r4 亲跑 `vue` 批**（`script_sha256` 同为 `6491e812…`、二进制同为 `a5f3dab7…`，36/36 PASS、max `4.2056s`）、work 已固化的 C_r4 正式 72 回执（本轮复核 sha 未变且全 ≤10s）以及 r4 已完成的 279/279 断言零删减审计（本轮 `git diff` 已跟踪文件为 0 行，脚本 sha 未变即断言未变），**r4 唯一阻断 F-08（计时门）已正式闭合，r1～r3 的产品级阻断全部维持闭合**。本轮范围内无遗留阻断项；非阻断项 L-1、N-04 与若干 merge 文案/跟踪小项如实列于 §7，均留 merge 或后续打磨处理。
- **Pass 后的路由（主代理/主编排器执行；Reviewer 未执行任何 git 暂存或提交，未改主 Plan）**：
  1. 将本文件 `docs/reviews/reader-017-r5.md` 与已在工作树原位恢复、经逐字节 sha 核验未改的 `docs/reviews/reader-017-r4.md` **一并（或分两个纯 Review 文档提交）作为纯文档提交**，放在 `034f982c9a70c8c252ae5a05a3a43a8a90d349ec` 之上。核验这些纯文档提交**只含 Review 文件**、`src`/`tests`/`pac.at` 对 `034f982` **0 行 diff**，`reviewed_commit` 固定为 **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`** 不变。
  2. 主检出权威 Plan 更新：frontmatter `status` 改为 **`reviewed`**，`current_step` 改为 **`8`**（`total_steps: 10` 保持，`plan_revision: 2` 保持）；`T-00`～`T-07` 全部勾选 **`[x]`**（含把 r4 阶段暂标 `[ ]` 的 `T-06` 恢复勾选，以及 `T-07` 勾选），`T-08`/`T-09` 保持 **`[ ]`** 留 merge。
  3. 在主检出 Plan §9 追加下方 §8 给出的 `stage: review`、`outcome: pass` 回执（填入 r5 Review 的纯文档提交 SHA，保留全部历史回执）。AC-05 以本轮独立终审 `pass` 闭合；AC-06 与 merge 收尾门交 merge。

## 1. Reviewer 身份、纯占用窄口径范围与硬边界遵守

- **Reviewer 身份**：Kimi Code 独立 reviewer 子代理（非人类评审员，底层模型具体版本号未披露），自 r1 一路 resume 的同一独立非实现 reviewer 会话；未参与任何代码、测试或脚本编写。
- **本轮范围严格限定为 occupancy-only**：不做新代码修复审查、不重开已闭合产品项（产品二进制 `a5f3dab7…` 自 r3 起未变，F-07 与 F-01～F-06 的闭合证据在 r3/r4 Review 已独立实机确认），只核验：① 冻结不变量零漂移；② reviewer 在有效占用门下亲跑的干净完整 `vm` 批满足全部 ≤10s/全 PASS/哈希与清理条件；③ 我方 r4 已绿 `vue` 批与 work 固化证据的 sha 未变可复用性。历史所有 >10s 失败尝试原值均如实保留并在此引用（不删目录、不冒称全部历史尝试一次过；本轮 r5 的 reviewer `vm` 只有 1 次尝试且一次通过）。
- **写入纪律严格遵守**：未 `git add`/`git commit`/`git checkout`/`git reset`/`git stash`；未修改任何已跟踪文件（`git diff` 与暂存区 diff 均为 0 行）；未改 r1/r2/r3 Review、`reader-017-r4.md`、代码、测试、SD、报告或 `evidence`；`--collect` 只在 scratch **副本**目录执行（原 `r5-vm-1/summary.json` 未动）。工作树最终未跟踪文件恰为允许的 **`docs/reviews/reader-017-r4.md`** 与 **`docs/reviews/reader-017-r5.md`** 两个。所有 reviewer 新运行产物均在 `D:/autostack/plan-artifacts/reader-017/review-occ/` 下。全程零 `cargo`/`rustc`/`gen-vue`/`vite`/预构建命令，未停止任何他方进程。

## 2. 冻结不变量核验（本轮亲算，零漂移）

| 不变量项 | 实测结果（本轮亲查） |
|---|---|
| 工作树 / 分支 / `HEAD` | `D:/autostack/.wt/reader-017/auto-reader` / `codex/reader-017-dev`；开始、亲跑后、写本文件前 `git rev-parse HEAD` 均为 **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`**（与 r4 `reviewed_commit` 一致，无新代码/测试提交） |
| `script_sha256` | 工作树 `tests/product/verify_assisted_reading.py` sha256 实测 = **`6491e812363456ee49a3742c4c60e32b9d405b9d92c6839117d6c92f0bb33d92`**（与 r4 完全相同，字节未变 → r4 的 279/279 AST 断言审计结论直接适用） |
| 官方 manifest / 二进制 / harness sha | `a01-delivery.json` 文件 sha（=`inputs_sha256`）= **`5b79dc0aac4b932be49693c8bc368b14a5f87bbbb29fa24d0be1008a8c07f78e`**；磁盘二进制 sha = **`a5f3dab7d3d417e9527a3edc99fe5be3bba9c1f5a1e360a504c087eb57d3bc9a`**；`reading015_harness.py` sha = **`0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`** |
| 快照 `src` 与指纹 | 预构建快照 `src` 与工作树 `src` 全量逐文件 sha 比对 **0 差异**；`tree_fingerprint` 重算与 manifest `source_fingerprint`（`b29ff822…`）一致 |
| 叶数、时限与修订 | `len(LEAVES) == 36`（无 `V-06e/f/g`）、`TIME_LIMIT_S == 10.0`、Plan frontmatter `plan_revision: 2` |
| r4 Review 恢复件逐字节核验 | 工作树未跟踪 `docs/reviews/reader-017-r4.md` 字节数 = **40836 B**（与 r4 写出时工具报告的字节数完全一致），且与 scratch 备份 `D:/autostack/plan-artifacts/reader-017/reader-017-r4-review-preserve.md` 的 sha256 **相等**（两者 sha256 均为 **`3a2f9c1b96988e5ee14f71b9596ebfb14015ae3c07f6f67322dc1dd6d7d7c651`**）——逐字节恢复无误，本轮未改动它 |
| r1～r3 Review 历史零改动 | 相对各自原始提交 `88cbe1af` / `2672924f` / `0c966212` 的 `git diff` 行数均为 **0** |
| `wt-guard` 与已跟踪 diff | `wt-guard.ps1` 输出 `wt-guard: clean`、exit **0**（无 reparse point）；已跟踪未暂存与已暂存 diff 行数均为 **0** |
| 主检出权威 Plan | 主检出 HEAD = **`2a9fa746fb308abc0c691ba323be7934446f62c5`**（与指定 commit 一致）；frontmatter `plan_revision: 2`、`status: executing`、`current_step: 6`、`total_steps: 10`，`T-06` 暂为 `[ ]`、`T-07`～`T-09` `[ ]`；§9 含 r4 `needs_fix` 记录（说明 r4 Review 暂存 scratch 备份、待与 occupancy-only Review 一并纯文档提交）及 orchestrator `occupancy-only` 授权（明确 `reviewed_commit`/`script_sha256`/二进制固定、零构建、保留失败尝试、非阻断小项留 merge）。**核对意见**：`status: executing`/`T-06` 暂 `[ ]` 是编排器为保持工作树 HEAD 不动而刻意安排的纯占用阶段状态，与授权合同一致，不作阻断；pass 后由主代理按 §8 路由恢复 `status: reviewed`、`current_step: 8` 与勾选 |

## 3. `occ_clean_run.py` 源码审查（批前审查确认无副作用/不改计时）

使用前完整 Read 了 `D:/autostack/plan-artifacts/reader-017/occ_clean_run.py`（135 行）：

- 运行测试前硬断言 `git rev-parse HEAD == 034f982…` 且 `script_sha256 == 6491e812…`（任一漂移直接抛错退出，本轮实测通过未抛）；断言 `--out-dir` 不存在或为空（`assert not out_dir.exists() or not any(out_dir.iterdir())`）——因此 Reviewer 的外部日志放在 `out_dir` 之外的父目录（`review-occ/r5-vm-1-outer.log`），`out_dir` 本身在调用前不存在，由脚本自行创建。
- 预批安静门：排除自身进程树（`own_ids`）后统计外部 `rustc.exe` 数量，仅当 **`rustc.exe == 0` 且 `cpu_p < --cpu-max-pct`（本轮 47.0%）连续满 `streak_s`（本轮 20s）**，且释放前再做一次 1s 采样确认 **`rustc==0` 且 CPU `<43.0%`** 才放行——与授权合同一致，不会把编译潮放进来。
- 批内监控：后台线程每 1s 纯采样 CPU 与外部 `rustc` 数量，记录 `batch_rustc_active_s`（`rustc` 数>0 的活跃秒）、`batch_max_rustc`、`batch_cpu_mean_pct`、`batch_cpu_max_pct`、`batch_cpu_ge65_s`（CPU≥65% 秒数）与 `monitor_samples`；随后原样 `subprocess.run([python, "-B", 未改脚本, "--profile", ..., "--inputs", ..., "--out-dir", ...])` 调用未改测试脚本，记录 `outer_runner_wall_s`（外层包装包住 runner 的墙钟）与 `child_exit_code`，写入 `<out-dir>/outer-occupancy.json`。**不修改测试脚本、不碰单叶计时、不改变任何断言**。

## 4. 实测报告（test-discipline 格式，亲跑与复用严格区分）

### 4.1 占用事实汇总（等待与侵入全部单列）

- **Reviewer 本轮 `vm` 亲跑尝试次数 = 1（一次通过，无失败重跑）**：门参数 `--cpu-max-pct 47.0 --streak-s 20 --max-wait-s 3600`；外层预批安静等待 **`outer_prebatch_wait_s = 22.83s`**；批内 `rustc` 活跃 **`batch_rustc_active_s = 0.0s`**、外部 `rustc` 峰值并发 **`0`**；批均 CPU **`32.2%`**、峰值 CPU `56.4%`、CPU≥65% 累计 **`0.0s`**；脚本内部 `wait_build_idle` 的 `resource_wait_s` = **`0.082s`**。
- 资源等待口径拆分（均在测试叶计时之外）：
  - 脚本 `summary.json` `total_outer_wall_s` = **`188.519s`**（从批内占用门结束后到 36 叶串行执行+收集完成）；
  - 包装 `outer-occupancy.json` `outer_runner_wall_s` = **`189.218s`**（含 Python 子进程启动约 0.7s）；
  - Reviewer 外层 Python 包装（含 `occ_clean_run` 预批等待 + 收尾打印）总墙钟 = **`212.832s`**（`22.83 + 189.218 + ~0.78s` 启动/收尾开销，算术自洽；后台任务记录总时长 3m33s）。

### 4.2 会话模块实测表

| Test module / actual scope | 证据归属 | 结果与执行/排除数 | Preparation/build | Discovery | Tests（body / 回执阶段和） | Cleanup | Total wall time（占用等待与批内侵入单列） |
|---|---|---|---|---|---|---|---|
| **Reviewer 完整 36 叶统一批 `vm`（`r5-vm-1`，无 `--case`，官方 `a01`）** | **本轮 reviewer 亲跑**（`D:/autostack/plan-artifacts/reader-017/review-occ/r5-vm-1`，全新目录） | **收集器 36/36 PASS**，7 父组 `V-01`～`V-07` 全 PASS，`counts={expected:36, receipts:36, pass:36, fail:0, not_run:0}`，`status=PASS`，exit **0**；**36/36 单叶 `outer_wall_s` ≤ 10.000s**（max **`V-02f` = 9.7443s**）；36 份子进程回执全 `status=PASS`、`error` 空、`cleanup_errors=[]`、四重 sha 全等于新组 | 0s（复用预构建 `a01`） | 固定 36 `LEAVES` 键，未单列 | 36 叶 `child_body_s` 回执求和 **`142.9637s`**（`prep_s` 求和 **`5.0521s`**） | `cleanup_s` 回执求和 **`8.5300s`** | runner `total_outer_wall_s` = **188.519s**；包装 `outer_runner_wall_s` = **189.218s**；含外层预批等待的总外层实测 = **212.832s**。外层预批等待 `outer_prebatch_wait_s` = **22.83s**（20s 连续安静窗，门阈值 47% CPU）；脚本内 `resource_wait_s` = **0.082s**；批内 `rustc` 活跃 **0.0s**（峰值 0）、批均 CPU **32.2%**、CPU≥65% **0.0s**（全部字段见该目录 `outer-occupancy.json`） |
| CLI `--collect`（scratch **副本** `review-occ/collect-r5-vm-1`） | **本轮 reviewer 亲跑** | exit **0**，`status: PASS`，7 父组全 PASS，`counts={expected:36, receipts:36, pass:36, fail:0, not_run:0}` | 0s | 复核 36 叶，未单列 | 未重跑产品 | 未执行产品清理 | 外层实测 **0.6152s**（原 `r5-vm-1/summary.json` 未改动，`status` 仍为 `PASS`） |
| `--self-test` | **本轮 reviewer 亲跑** | exit **0**，`self_test: PASS`，9/9 检查全 true | 0s（内存合成） | 未单列 | 内存执行，未单列 | 直接退出 | **0.2585s** |
| CLI `--collect`（work C_r4 正式证据的 scratch **副本** `collect-c4-vue`、`collect-c4-vm`） | **本轮 reviewer 亲跑** | 两轨均 exit **0**、`status: PASS`、7 父组全 PASS、各 36/36 PASS | 0s | 复核 36 叶 | 未重跑产品 | 未执行产品清理 | `vue` **0.6079s**、`vm` **0.6497s** |
| work 固化 C_r4 `evidence/017/formal/{vue,vm}`（72 份） | **复用 work 固化证据 + 本轮逐份 sha/≤10s 复核** | 两轨各 36/36 PASS、全 ≤10s（`vue` max **`4.3507s`**、`vm` max **`9.8038s`**），`bad=[]`；36×2 四重 sha 集合均**仅含新冻结组** `(6491e812…, 0682d4ec…, 5b79dc0a…, a5f3dab7…)`——与 r4 核验时完全一致、零漂移 | work 官方预构建 `940.03s`（产物 sha 未变） | 36 固定叶 | 逐叶回执值与报告 §5 已核一致（本轮未改） | `cleanup_errors=[]` | work 脚本内 `total_outer_wall_s` `91.719 / 178.344s`（r4 已核），外层占用 JSON 见 r4 Review §4.2 |
| **我方 r4 已绿完整 `vue` 批**（`review-r4/runs/vue`） | **复用本轮 reviewer 自己在 r4 的既有亲跑证据**（脚本 sha 与二进制 sha 本轮复核未变，符合同身份复用条件；非 work 证据冒称） | **36/36 PASS、7 父组全 PASS、exit 0**；36 叶全部 ≤10s（max **`V-02f` = `4.2056s`**）；36 份回执 sha 本轮复核全部为新冻结组、`cleanup_errors` 全 `[]`（其逐叶 `outer_wall_s` 全表已列在 r4 Review §4.3 并随本轮 git 提交） | 0s（r4 当时现场复用预构建） | 36 固定叶 | r4 回执阶段和已在 r4 Review §4.2 列出（`prep` 4.8208 / `body` 45.893 / `clean` 8.1349s） | `cleanup_errors=[]` | r4 当时脚本内 `total_outer_wall_s` **`90.509s`**、包装 `outer_runner_wall_s` **`91.163s`**、`resource_wait_s` **`0.08s`**、外层预批等待 **`47.277s`**、批内 `rustc` **0.0s**（均来自 `review-r4/runs/vue` 现存 `summary.json`/`outer-occupancy.json` 本轮复读一致） |
| work 另跑的干净 `vm` 批（`runs/occ-clean-work-vm-1`，旁证非替代我方亲跑） | **复用 work 证据（reviewer 只读核验 sha 与回执）** | **36/36 PASS、7 父组 PASS、exit 0**、max outer **`V-01b` 9.7371s**；36 份回执 `outer_wall_s` 与 `summary.json` 逐叶相等、四重 sha 全为新组、`bad=[]`（`V-06b` 8.6526、`V-06c` 8.0202、`V-06d` 8.3566、`V-07a` 8.543s） | 0s（预构建 `a01`） | 固定 36 叶 | 含于 runner 流程 | 未在本轮重跑其清理 | 脚本内 `total_outer_wall_s` **`200.007s`**、内层 `resource_wait_s` **`0.068s`**；`outer-occupancy.json`：`outer_prebatch_wait_s` **`22.538s`**、批内 `rustc` 活跃 `61.559s`（峰值 2）、批均 CPU `48.13%`——**即使批内有轻度 `rustc` 侵入也 36/36 ≤10s**，与我方零侵入 `r5-vm-1`（max 9.7443s、mean CPU 32.2%）相互印证产品计时余量已改善 |

### 4.3 Reviewer 干净 `vm` 批（`r5-vm-1`）36 叶逐叶精确四阶段表（单位：秒）

下表全部直接读自 `review-occ/r5-vm-1/leaves/<ID>/receipt.json`（与 `summary.json` `cases` 逐叶 `outer_wall_s` 一致）。全部 ≤10.000s、全部 `status=PASS`。

| 叶 ID | `outer_wall_s` | `prep_s` | `child_body_s` | `cleanup_s` |
|---|---:|---:|---:|---:|
| V-01a | 1.3511 | 0.1200 | 0.1190 | 0.2382 |
| V-01b | 8.6199 | 0.1165 | 7.3727 | 0.2553 |
| V-01c | 7.2732 | 0.1608 | 5.9772 | 0.2288 |
| V-01d | 6.2849 | 0.1550 | 4.9894 | 0.2564 |
| V-01e | 6.5655 | 0.1226 | 5.2683 | 0.2599 |
| V-01f | 2.3822 | 0.1208 | 1.1806 | 0.1939 |
| V-01g | 7.9643 | 0.1199 | 6.7381 | 0.2307 |
| V-02a | 1.3202 | 0.1258 | 0.1306 | 0.1808 |
| V-02b | 1.5370 | 0.1296 | 0.2134 | 0.2828 |
| V-02c | 2.2095 | 0.1376 | 0.9668 | 0.2119 |
| V-02d | 7.2362 | 0.1233 | 6.0287 | 0.1827 |
| V-02e | 1.2890 | 0.1267 | 0.1384 | 0.1694 |
| V-02f | **9.7443**（本批 max） | 0.1271 | 8.4615 | 0.2462 |
| V-03a | 2.4438 | 0.1477 | 1.1815 | 0.2014 |
| V-03b | 9.0381 | 0.1302 | 7.7557 | 0.2686 |
| V-03c | 1.3307 | 0.1276 | 0.0965 | 0.2023 |
| V-03d | 1.8293 | 0.1370 | 0.5750 | 0.2111 |
| V-03e | 6.5109 | 0.2982 | 5.0661 | 0.2626 |
| V-04a | 1.5888 | 0.1502 | 0.3263 | 0.2048 |
| V-04b | 7.6323 | 0.1314 | 6.2991 | 0.2961 |
| V-04c | 1.3488 | 0.1289 | 0.0917 | 0.2026 |
| V-04d | 7.7477 | 0.1362 | 6.4392 | 0.2840 |
| V-05a | 6.6651 | 0.1304 | 5.3816 | 0.2678 |
| V-05b | 7.6772 | 0.1353 | 6.4333 | 0.2291 |
| V-05c | 1.6451 | 0.1251 | 0.4297 | 0.2135 |
| V-05d | 6.9987 | 0.1274 | 5.7732 | 0.2127 |
| V-05e | 5.8710 | 0.1315 | 4.6313 | 0.2578 |
| V-05f | 6.4731 | 0.1317 | 5.2171 | 0.2407 |
| V-05g | 1.4949 | 0.1621 | 0.3092 | 0.1672 |
| V-06a | 2.2345 | 0.1594 | 1.0320 | 0.1743 |
| V-06b | 8.2391 | 0.1858 | 6.8878 | 0.3047 |
| V-06c | 7.7305 | 0.1511 | 6.4387 | 0.2869 |
| V-06d | 8.1865 | 0.1549 | 6.8728 | 0.2710 |
| V-07a | 8.2590 | 0.1308 | 6.9807 | 0.2707 |
| V-07b | 6.9458 | 0.1257 | 5.6682 | 0.2756 |
| V-07c | 6.7938 | 0.1278 | 5.4923 | 0.2875 |

注：36 个 `outer_wall_s` 求和为 **`188.462s`**，与 runner `total_outer_wall_s=188.519s` 相差约 `0.057s`（收集汇总与写汇总文件开销），印证 `outer_wall_s` 口径干净、无并发隐藏执行。

### 4.4 干净 `vm` 批内原断言与 F-07 新 UI 断言共存实证（回执 `details` 抽查）

r4 把 TXT 回访移入 `V-06b` 后，确认 `V-06b` **既有 Notes 对账断言与 TXT 正负向回访断言在同一干净批里同时通过**（`V-06b` 单叶 outer `8.2391s`）：

- `V-06b`（本干净 `vm` 批回执 `details`）：原 Notes Relay 幂等对账关键字段仍在且成立——`capture_posts_total = 1`（重试未发第二条 capture）、`note_count_final = 1`（上游 Notes 恰 1 条）、`source_quote_exact = True`；新增 TXT UI 字段——`txt_revisit_status = "原句出处核验通过，已定位到原段"`、`txt_revisit_para_pi = 2`、`broken_anchor_status = "需重新定位（保留摘录：A quiet brook runs beside the meadow in spring.）"`。
- `V-06c`：`pdf_revisit_status = "原句出处核验通过，已返回原书第 1 页"`、`pdf_revisit_page = "1"`。
- `V-06d`：原 UI 确认写 Notes 字段 `notes_before_confirm = 0`、`notes_after_confirm = 1`；EPUB 回访 `epub_revisit_status = "原句出处核验通过，已返回原处"`、`epub_revisit_jump.exact = true`。

## 5. 历史超线记录留存与 F-07 / F-08 最终状态

- **历史失败与超线记录（全部保留、不冒称全史一次过；本轮 r5 的 reviewer `vm` 只有 1 次尝试且 0 失败）**：
  - r1：reviewer `vm` `V-06d` 首跑 outer `10.3499s`（partial 重测 7.9884s）——保留在 `docs/reviews/reader-017-r1.md`（commit `88cbe1af`）与报告 §12。
  - r3：reviewer `vm` `V-06d` 首跑 `11.1071s`、`V-07a` `10.207s`——保留在 `docs/reviews/reader-017-r3.md`（commit `0c966212`）与报告 §12。
  - r4：reviewer 两轮 `vm` 负载被侵入批——首跑 `V-05b` outer `10.1668s`（批内 `rustc` 侵入 `79.191s`）与次跑 `vm-clean` `V-06d` `11.5793s`、`V-07a` `13.5323s`（批均 CPU `52.21%` 外部非 `rustc` 负载），以及第 3 次纯 CPU 门 1200s 超时未放批——目录 `review-r4/runs/vm`、`review-r4/runs/vm-clean` 原样保留未删，精确数值与阶段值自包含在 r4 Review（工作树恢复件与 scratch 备份 sha 已核一致，本轮将提交进 git）。另有 work 的 `formal4-vm-attempt1..4` 过渡失败批数值与盘上回执核对，已在 r4 Review §3.2 逐项自包含记录。
- **F-07（产品回访功能）**：维持 **CLOSED**（r3/r4 已用独立实机探针验证 TXT 原段、EPUB 原句、PDF 跨页跳回；本轮产品二进制 `a5f3dab7…` 未变，且本干净 `vm` 批的 `V-06b/c/d` 功能断言再次全 PASS）。
- **F-08（计时门）**：**CLOSED（本轮达成全部目标条件）**——Reviewer 亲跑完整 `vm`（无 `--case`、官方 `a01`、未改脚本 sha `6491e812…`）收集器 36/36 PASS、7 父组 PASS、exit 0、`status=PASS`、36 叶 `outer_wall_s` 全部 ≤10.000s（max `9.7443s`），36 份子进程功能 PASS、`cleanup_errors=[]`，批内 `rustc` 侵入为 0；其回执副本 `--collect` exit 0；同 `script_sha256` 的我方 `vue` 亲跑批亦 36/36 全 ≤10s。脚本/断言自 r4 起未变（git 已跟踪 diff 0、sha 相同），F-08 正式闭合。

## 6. AC 与任务映射（供主代理更新主 Plan）

- **AC-01～AC-04**：work 归属，功能与叶级证据全部成立（work 固化 72/72 PASS ≤10s，reviewer 亲跑双端完整批功能断言全 PASS，F-07/F-01～F-06 已独立验证闭合，未冒称平台/付费未测项）。
- **AC-05**（review 独立复演）：**PASS（本轮独立 occupancy-only 窄确认终审闭合 F-08）**。
- **AC-06**：**PENDING（merge-owned，T-08/T-09）**。
- 主 Plan pass 后任务与字段：将 `status` 置 **`reviewed`**，`current_step` 置 **`8`**（`total_steps: 10`、`plan_revision: 2` 不变），`T-00`～`T-07` **全部勾 `[x]`**（含恢复 `T-06` `[x]` 与勾上 `T-07`），`T-08`/`T-09` 保持 `[ ]`；`reviewed_commit` 保持 **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`**（r4 与 r5 Review 在其之上作为纯 Review 文档提交，不改 `src`/`tests`）。

## 7. 非阻断项与留 merge 的文案/留存小项（均不阻断本 pass）

1. **L-1（跨书「回书中」段落级精度）**：跨书 TXT/PDF 可 `router.push` 回目标书章/页且来源句在页内可见（r3 实测跨书 TXT 原句在正文可见、无报错），但路由切换后闪卡状态文本清空且跨书未自动把 `para_pi` 落到落地页做段级滚动/高亮（长章定位止于章首）。同书三种格式精确回访均已实证闭合，跨书此为非阻断体验打磨项，留后续版本或 merge 报告记录。
2. **N-04（暗色壳 chrome 观感）**：内层阅读引擎与根 `dark` 类生效已实证，外层壳抽屉边框/顶栏 chrome 仍为浅色；报告 §10/§11 已如实披露「不冒称全壳变暗」，维持非阻断视觉边界。
3. **`wrapper-pre-wait.log` 需 `git add -f`**：该文件含三层耗时中的包装预等原文 `wait_s= 300.59 occ_end= 3`，但受 `.gitignore` 的 `*.log` 规则忽略、当前未跟踪（逐字原文已内联于报告 §9.1 正文中，信息不丢）。Merge 时建议 `git add -f docs/plans/evidence/017/prebuilt-reg/docfmt-vm-full2/wrapper-pre-wait.log`（或转存为 `.txt`/`.json` 纳入版本跟踪）后提交，避免报告指向一个未跟踪路径。
4. **报告 §12 与小措辞（merge 文案提交顺手处理）**：报告 §12 目前列到窄 r4 work 交接与历史失败，merge 文案提交时把 r4 Review（`docs/reviews/reader-017-r4.md`）与 r5 Review（`docs/reviews/reader-017-r5.md`）链接/纯文档提交号补入 §12；顺带可把 §12 过渡小数的 `12.008`/`10.347`/`14.038` 补为精确 `12.0075`/`10.3474`/`14.0382`、把 §9.1「全部 27 份回执均固化于 `prebuilt-reg/`」写准为「`summary.json` 内嵌 27 叶逐条记录」（非阻断小措辞）。
5. **主 Plan §6 第 138 行旧句**：归档文本发布时把 §6 第 138 行「旧笔记回归执行…另跑 vm，历史 SKIP 单列」与 §5 修订 2 的退役例外条款对齐（§5 修订 2 条款优先，N-01～N-05 未执行非 PASS/SKIP 的口径在各文档已一致）。
6. **Scratch 证据留存衔接（merge 清理前处理）**：本 Review 的逐叶 36 行精确四阶段表、四重 sha 与全部指标已自包含写入本 git 提交文件（满足纪律留存）；Reviewer 原始运行目录（`review-occ/r5-vm-1`、r4 的 `review-r4/runs/vue` 与两轮 `vm`、work 的 `runs/occ-clean-work-vm-1` 与 `runs/formal4-vm-attempt1..4`）都在 git 外的 scratch 路径。Merge 若需保留机读原件，可在 `plan-artifacts` 清理前把具名 `summary.json`/`outer-occupancy.json`（小 JSON 文件）复制到持久证据目录纳入提交，或在清理记录中如实写明哪些 scratch 目录已按留存政策清理、哪些保留；不要声称清理后的 scratch 路径仍可现场读取。

## 8. §9 回执草稿（供主代理在 r4/r5 Review 纯文档提交后追加到主检出 Plan §9）

若 r4 与 r5 一起提交进同一个纯 Review 文档提交，则 `<doc_commit>` 填该提交 SHA；若分两个纯文档提交，`<doc_commit>` 填 r5 文件所在提交 SHA，并可在 `review_doc` 后补注 r4 提交号：

```text
- 2026-12-24 · stage: review | review_scope: final | plan_id: READER-017 | plan_revision: 2 | outcome: pass | reviewed_commit: 034f982c9a70c8c252ae5a05a3a43a8a90d349ec | review_doc: docs/reviews/reader-017-r5.md @ <doc_commit>（与 docs/reviews/reader-017-r4.md 一并纯 Review 文档提交，src/tests 对 034f982 零 diff） | affected: AC-05（occupancy-only 确认 F-08 计时门闭合；AC-01～AC-04 产品/叶级证据维持成立，AC-06 与 T-08/T-09 留 merge）；T-00～T-07 全 [x]（含恢复 T-06 勾选），T-08/T-09 [ ]，status: reviewed，current_step: 8，plan_revision: 2 保持 | reviewer: Kimi Code 独立 reviewer 子代理（自 r1 resume 同一独立非实现会话） | 本轮纯占用零改动核验：HEAD 始终 034f982…、script_sha256 保持 6491e812…、manifest 5b79dc0a…/binary a5f3dab7…/harness 0682d4ec… 不变，快照 src 与工作树 src 0 差异，LEAVES=36、TIME_LIMIT_S=10.0、plan_revision:2 不变（断言未变由同 script sha 与 git diff 0 保证）；r4 Review 恢复件 sha 3a2f9c1b… 与备份逐字节一致，r1～r3 Review 0 diff。Reviewer 用经源码审查的 git 外 occ_clean_run.py（--cpu-max-pct 47.0 --streak-s 20）在全新目录 D:/autostack/plan-artifacts/reader-017/review-occ/r5-vm-1 亲跑完整 vm（无 --case 全 36 叶）第 1 次尝试即全绿（本 r5 无失败尝试）：收集器 36/36 PASS、7 父组全 PASS、status=PASS、exit 0，36 叶 outer_wall_s 全部 ≤10.000s（max V-02f 9.7443s；V-06b 8.2391s、V-06c 7.7305s、V-06d 8.1865s、V-07a 8.259s、V-05b 7.6772s），36 份子进程回执全 PASS、error 空、cleanup_errors=[]、四重 sha 全为 (6491e812…, 0682d4ec…, 5b79dc0a…, a5f3dab7…)；回执阶段和 prep 5.0521 / body 142.9637 / cleanup 8.5300s；runner total_outer_wall_s 188.519s、包装 outer_runner_wall_s 189.218s、含预批总外层 212.832s；外层预批等待 outer_prebatch_wait_s 22.83s、脚本内 resource_wait_s 0.082s、批内 rustc 活跃 0.0s（峰值 0）、批均 CPU 32.2%、峰值 CPU 56.4%、CPU≥65% 秒数 0.0s。该批回执 scratch 副本 --collect exit 0（0.6152s，原 summary.json 未动）；--self-test 9/9 PASS（0.2585s）。复用核验：我方 r4 亲跑 vue 批（review-r4/runs/vue，同 script sha 与二进制）36/36 PASS max 4.2056s 且 sha/cleanup 全核一致；work 固化 C_r4 72 回执 sha 未变全 ≤10s、其 scratch 副本双轨 --collect exit 0；work 旁证干净 vm 批 runs/occ-clean-work-vm-1（36/36 PASS max V-01b 9.7371s）回执 sha 与外层占用核对一致（旁证非替代我方亲跑）。干净 vm 批 V-06b 同叶 Notes 对账（capture_posts_total=1、note_count_final=1、source_quote_exact=true）与 TXT 正反 UI 回访断言共存通过。历史超线原值（r1 10.3499s、r3 11.1071s/10.207s、r4 V-05b 10.1668s 与 V-06d 11.5793s/V-07a 13.5323s 及过渡批）已在 r1/r3/r4/r5 Review 自包含永久保留。F-07 维持 CLOSED，F-08 正式 CLOSED，AC-05 pass。非阻断留 merge：L-1 跨书段级精度、N-04 壳 chrome 浅色（报告已披露）；wrapper-pre-wait.log 受 *.log 忽略需 merge git add -f（逐字行已内联报告）；报告 §12 补 r4/r5 Review 链接与可选 4 位小数/27 cases 措辞；主 Plan §6:138 旧句与 §5 修订 2 退役条款归档对齐；git 外 scratch 目录（review-occ、review-r4/runs、runs/occ-clean-work-vm-1 与 formal4-vm-attempt1..4）在清理 plan-artifacts 前按留存政策决定复制 summary/outer-occupancy 入持久证据或如实记录清理结果，不声称已删 scratch 仍可现场读取。
```

## 9. 提交与基线完整性核验

- 写本文件前实测：`git rev-parse HEAD` = **`034f982c9a70c8c252ae5a05a3a43a8a90d349ec`**，`git status --porcelain` 仅 `?? docs/reviews/reader-017-r4.md`（未跟踪、sha 与备份一致未动）；已跟踪 diff 为 0；`wt-guard.ps1` clean；r1～r3 Review 与各自原始提交 0 diff。所有本轮后台运行任务（仅 `bash-fr0ejm92` 一个，已 `status: completed`、`exit_code: 0`）均已完成，无 reviewer 残留测试/浏览器进程。落盘后最终 `git status --porcelain`（应恰含 `r4.md` 与 `r5.md` 两个未跟踪项）与 `HEAD` 复核结果见 Reviewer 交接回复。
