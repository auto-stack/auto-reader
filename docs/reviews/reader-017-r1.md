---
plan_id: READER-017
plan_revision: 1
review_scope: final
verdict: needs_fix
reviewed_commit: c0f3391b820e27dbd32f75705c1dc487ef927ede
reviewed_at: 2026-12-24
---

# READER-017 · 独立终审 r1（final）

- **裁决**：**`verdict: needs_fix`**（`review_scope: final`，第 1 轮终审；对应主计划 `T-07`，`plan_revision: 1`）。`reviewed_commit` 固定为 **`c0f3391b820e27dbd32f75705c1dc487ef927ede`**。本轮不是仅复核测试计数：reviewer 在官方预构建 `a01-delivery.json` 上**亲跑完整 36 叶统一批双端各一次**（`vue` 36/36 收集 PASS；`vm` 35/36 收集 PASS、其中 `V-06d` 子进程功能 PASS 但外层 `10.3499s > 10.000s`），并在隔离预编译后端上自写反例探针发现 **5 项实质违约/正式用例前置失效问题**（F-01～F-05，均按 `needs_fix` 处理），另有 1 项低危本地状态文件健壮性项（F-06，非单独阻断）与若干 SD 文字/元数据小项（N-01～N-03，不单独阻断但须随修复对齐）。
- **核心阻断摘要**：尽管正式 36 叶在 work 固化证据（双端各 36/36）与本轮 `vue` 亲跑中大面积通过，独立反例仍击穿了冻结合同：
  1. **F-01（高危，AC-02/§5 网络总开关违约）**：`assist_settings.at:297-303` 的 `is_loopback_url` 只做子串匹配，URL `http://127.0.0.1@<非回环主机>/v1` 被当成 loopback。在 `network_enabled=0`（外网总开关关闭）、`allow_loopback_providers=1`（仅开本地端点）、`custom_openai_enabled=1` 下，`co_base_url="http://127.0.0.1@192.168.68.20:<port>/v1"` 把标记正文真实 POST 到了非回环地址 `192.168.68.20`（本机非回环网卡监听实收 1 次 POST 且含完整标记句，接口返回译文成功）；无 userinfo 的同主机 URL 对照则被 `network_disabled` 拒绝、0 次到达。
  2. **F-02（中高，QA 常规失败路径坏 JSON）**：配置了 `co_base_url` 但端点未授权时，`/api/reader/assist/query` 传 `use_llm=1` 且已有可核验引文，返回外层 200、内层字符串坏 JSON：`"llm_check":"not_requested"loopback_disabled","notes_written":false}`，`json.loads` 报 `Expecting ',' delimiter: line 1 column 1282 (char 1281)`，原文保留/降级回答无法被前端消费。
  3. **F-03（高危，Notes 来源锚完整性与回访矛盾）**：`/vocab/add` 的 `source_verified` 缺省默认为 `1`（`vocabulary.at:228-229`），TXT 且 `locator_json=""` 时只查 `quote` 在本章任意位置出现、不核对 `para_pi`；实测传章内不存在的 `para_pi=999` 返回 `ok:true`、`source_verified:1`，新卡在原书零修改下 `vocab_revisit` 立即 `needs_relocate:true`，而 `note-preview`/`note-save` 却返回 `ok:true`/`confirmed` 并**真实向上游 Notes 写入 `reader_para`（`para_index:999`）锚、`source.quote` 却取自另一段的笔记**。这与 SD-03/报告所称“TXT 未获 canonical 来源预览拒 `source_unverified` / TXT 写来源未开放”不符。
  4. **F-04（中，正式 `V-04a` 进度前置静默失败 + `pch=0` 回退越界）**：work 双轨固化与本轮亲跑 `V-04a` 回执均为 `progress_write:{"ok":false,"readback_present":false}`——测试辅助函数使用非法 `font_size/line_height` 组合与空 `para_text`，进度从未写入且未断言。后端在真实第 1 章进度写入成功时能正确夹紧 `current_chapter=3`（本轮已实测验证为 `max_chapter:1`）；但无进度记录（`progress_ch_of=0`）时传 `current_chapter:3` 无需 `scope_token` 或确认即检索 `[1,2,3]` 并返回后章引文（`can_expand_scope:false`）。
  5. **F-05（测试纪律新增叶外层超 10s）**：本轮 reviewer 完整 `vm` 统一批 `V-06d` 外层实测 **`10.3499s`**（回执功能 `PASS`、无 error；prep `0.6460` / body `8.3308` / cleanup `0.2941`）。按 `test-discipline.md` 保留首次超线记录、不四舍五入、不以均值掩盖。随后在 cargo 空闲门后单批 3 叶部分重测 `V-06d` 为 **`7.9884s` PASS**（`V-02f` `8.7552s`、`V-07b` `7.0236s` 亦 PASS），显示与并发负载高度相关；work 修复后仍须留存首跑 `10.3499s` 历史并提供一次干净完整 `vm` 全量 ≤10s 的新证据。
- **下一步路由（由主代理/主编排器执行，reviewer 未改主检出 Plan、未提交本文件）**：主检出权威 Plan（当前主检出提交 `6d333168e4b3a4c9a1acce78a83a0e93ef27bf8f`）的 `status` 改回 **`executing`**，`T-07` 保持 `[ ]`（待修复后独立复审 pass 再勾选），重开 **`T-00`（T-00 冻结表字面与实现对齐/正式 Plan 修订）、`T-02`（授权 URL host 解析与预览 host 显示）、`T-03`（QA LLM 失败 JSON、范围回退与 `V-04a` 进度夹具）、`T-05`（`vocab_add`/`vocab_revisit`/TXT 段锚一致性）、`T-06`（修复后双轨完整重跑与证据重固化）**，暂保留 `T-01`、`T-04` 完成（若合同修订要求把 TXT 纳入 canonical `locator_verify_core` 再连带重开 `T-01`）；据此 work 任务计数由 `7/7` 重算为 **`2/7`（T-01、T-04）**，`total_steps` 仍为 `10`，`current_step` 按主检出重开步骤规则回填。`T-08`/`T-09` 保持 `[ ]` 留 merge。对 `txt_range`/`txt_para`、LZO、MediaWiki 夹具、`http_req` timeout 等 **§5 T-00 冻结字面与交付不一致且改动属于实质合同变化的部分**，按 review skill「Route a substantive change to the approved contract through revision before granting pass」：若产品/计划负责人决定保留实现边界（而非按冻结字面补齐实现），必须走正式 Plan 修订（调整 `plan_revision` 并重新绑定受影响证据）后才可在后续轮次给 `pass`，仅在 SD/报告中说明不足以直接放行。
- **主代理 §9 回执草稿**（提交本 Review 为独立纯文档提交后追加到主检出 Plan §9，`review_doc` 提交号由提交者填入；历史回执全部保留）：

  ```text
  - <date> · stage: review | review_scope: final | plan_id: READER-017 | plan_revision: 1 | outcome: needs_fix | reviewed_commit: c0f3391b820e27dbd32f75705c1dc487ef927ede | review_doc: docs/reviews/reader-017-r1.md @ <review-doc-commit> | affected: AC-01～AC-05（重点 AC-02 网络总开关与 QA、AC-04 Notes 来源/回访；T-00/T-02/T-03/T-05/T-06 reopen，work_tasks 重算 2/7；T-08/T-09 与 AC-06 仍留 merge） | reviewer: Kimi Code 独立 reviewer 子代理（独立上下文，非实现会话） | next: status 回 executing，修复 F-01 is_loopback_url userinfo/后缀误判绕过 network_enabled=0（含 userinfo 与非回环监听实测外发反例）、F-02 use_llm=1 未授权 llm_info 坏 JSON、F-03 vocab_add source_verified 默认 1/para_pi 不核验导致越界 reader_para 写 Notes 且即时 needs_relocate、F-04 V-04a 进度写入非法枚举静默失败（progress_write.ok=false）及 pch=0 回退无确认直搜未读章，保留并复核 reviewer V-06d 首跑 outer 10.3499s 超线（重测 7.9884s）后重跑干净完整双轨全 ≤10s；T-00 txt_range/txt_para、LZO、MediaWiki 夹具等冻结字面差异须经正式 Plan 修订或按原冻结补齐后才可在 r2 放行。reviewer 亲跑全量 vue 36/36 PASS（max 4.2164s，wall 88.794s，resource_wait 130.436s）、全量 vm 35/36 collector PASS（V-06d 10.3499s，wall 178.24s，resource_wait 26.512s）；旧 verify_notebook_interop.py 因 Windows 退役 auto run vm 启动器未执行 N-01～N-05（非 PASS/非实测 SKIP，016 退役先例裁定非阻断）；docfmt-vm 016 非 PASS 叶经 reviewer 4 叶 5 次定向复跑全 PASS 且 ≤8.408s。
  ```

## 1. Reviewer 身份、独立性与平台/写入边界

- **Reviewer 身份**：Kimi Code 独立 reviewer 子代理（独立会话上下文，非实现会话、非 resume 实现会话、非 work 内部自检；不是人类评审员，底层模型具体版本号未披露）。
- **加载合同**：`C:/Users/zhaop/.agents/skills/auto-plan-review/SKILL.md` 与 `C:/Users/zhaop/.agents/skills/auto-plan-work/references/test-discipline.md`（2026-11-14 用户裁定）；评审格式参照未修改的 `docs/reviews/reader-016-r2.md` 及 016 归档计划 §9 的 r1 `needs_fix` 先例。
- **平台与能力限制**：本机 Windows，本轮浏览器证据覆盖 Chromium（`vue`）与桌面 AV WebView2（`vm`）；macOS/iOS/Android 系统词典、移动锁屏/车载/后台播放、付费 Readest 商业音色、真实外部商业 LLM 均未测，归属 021 或产品商业决策。Loopback OpenAI 兼容端点全部明确为本地模拟服务（费用 0），真实外部服务单列（Free Dictionary API、有道、百度百科、MyMemory）。
- **写入边界（严格遵守）**：未修改工作树或主检出任何 `src/`、`tests/`、`pac.at`、规范、报告、Plan、`evidence` 文件；未执行 `git add`/`git commit`/`git checkout`/`git reset`。工作树内唯一新增为本文件 `docs/reviews/reader-017-r1.md`（保持未跟踪，交由主代理/编排器单独纯文档提交，`reviewed_commit` 不动）。主检出只读未动（其 `roadmap-v0.6.md` 等用户 WIP 未触碰）。所有 reviewer 脚本、副本与运行产物均在 `D:/autostack/plan-artifacts/reader-017/review-r1/`（含 `--collect` 前的正式证据目录副本，**未对 worktree `docs/plans/evidence/...` 直接跑 `--collect`**）。scratch 不写入仓库，关键复演输入/期望/实测与产物路径均已固化在本文。
- **进程纪律**：机器全程存在他方编译/测试活动（见 §4.1），reviewer **从未停止任何他方进程**。reviewer 曾启动一次后台统一批等待外部 cargo，为让自写探针先跑完而不与计时叶重叠，reviewer 主动停止**仅属于本轮 reviewer 自己的**后台包装任务（停止时仍在 `wait_build_idle`，0 个叶子启动、0 个计时结果被丢弃）；随后干净重启顺序双轨完整统一批。结束后复查无 `review-r1` 相关残留测试后端/浏览器/WebView2 进程（短暂存活的 WebView2 GPU 子进程复查时已自行退出）。

## 2. 冻结基线、依赖与产物身份核验（本轮亲查）

| 项 | 本轮实测结果 |
|---|---|
| 工作树 / 分支 | `D:/autostack/.wt/reader-017/auto-reader` / `codex/reader-017-dev` |
| 精确 `reviewed_commit` / HEAD | 审查开始（11:13 前）、所有测试完成后、写评审文件前 `git rev-parse HEAD` 均为 **`c0f3391b820e27dbd32f75705c1dc487ef927ede`**；开始与写文件前 `git status --porcelain` 为空，`git diff --stat` 为空 |
| 基底与祖先关系 | `git merge-base HEAD e2dd062` = **`e2dd062e317367130577d3c481daff19e2b762ac`**；`git merge-base --is-ancestor e2dd062 c0f3391b…` exit 0。Plan frontmatter `base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7` 按溯源保留（015/016 后实际起点为 `e2dd062`） |
| diff 范围与旧脚本零改动 | `git diff --stat e2dd062..c0f3391b`：**146 文件，+28098 / -67**。`src/back/api.at` 为 **+344 / -0**（纯新增助读路由）；`library.at`、`jsonx.at`、`note*.at` 未改；`verify_notebook_interop.py`（sha `aa971f74d925d2093f1bdddbb18ddbc00b744c3e67f6d765e8919fda91bd5039`）、`verify_reading_preferences.py`（sha `26e0e903f24f03ac…`）、`verify_document_formats.py`（sha `bfcbefc1527573e7…`）、`reading015_harness.py`（sha `0682d4ec…`）相对基线 **diff 均 0 行**（`reading015_harness.py` 在 016 基线中已含受限端口过滤） |
| `wt-guard` | 本轮新跑 `pwsh -NoProfile -File D:/autostack/wt-guard.ps1 D:/autostack/.wt/reader-017/auto-reader` → 输出 `wt-guard: clean — ... 下无任何 reparse point`，exit **0** |
| 主检出权威 Plan | 主检出 `git rev-parse HEAD` = **`6d333168e4b3a4c9a1acce78a83a0e93ef27bf8f`**（只读）；`docs/plans/017-assisted-reading.md` 工作文件与 `git show 6d333168…:` 的 sha256 均为 **`0cee2f5cd66f3b026d0bfecb7eb09373a1c771589775fc069dbbdd1ea5daf14b`**；frontmatter `status: execution_done`、`current_step: 7`、`plan_revision: 1`、`total_steps: 10`、`depends_on: [READER-012, READER-014]`、`touched_goals: []`。工作树内同名 Plan 与 `e2dd062` 相比 0 diff（主代理在主检出维护 Plan 属正常分工） |
| 官方预构建 manifest | `D:/autostack/plan-artifacts/reader-017/build/a01-delivery.json` 文件 sha256 = **`f839d4c61078e0d191c709e1383b0f0234e7db67977f70d4535f8f254c4d5d6e`**；`profile: "dev"`；预构建总墙钟（work 产出，非本轮重跑）`468.468s`，`gen_vue 202.779085s` / `cargo_dev 13.3056s` / `vite_dev 16.23444s`（dev/incremental 路线，未见 release 日常构建） |
| `source_fingerprint` 与快照一致 | 用 `prepare_reading_build.tree_fingerprint` 对 `delivery["snapshot"]` 重算 = **`e5c60f8a897f454ebc78bd509e6d1f364d3ca57ffe96a52dcafca609651cfc65`**，与 `delivery["source_fingerprint"]` 完全一致；快照 `src` 与工作树 `src` 全量逐文件 SHA 比对 **0 差异** |
| 二进制与关键输入 sha（本轮亲算） | 后端二进制 `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/a01-09787d8d-back.exe` 磁盘 sha256 = **`a783998d6883c2268618994a5e17c52e0ad133f71436003a82531a8bbfb5d61c`**（与 manifest 一致）；`verify_assisted_reading.py` sha = **`ecdf95aa43d91bf8c7770befcfc7da2f33d6d0d5cfc7cf38da2a6f51c07709da`**；`reading015_harness.py` sha = **`0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`** |
| 其余依赖绑定 | Notes 服务 sha `2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd`（`notes_source_revision: 380ee25 (70cc02828 descendant)`）；预编译 AV 工具 `tool-94fe5f566.exe` sha `1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a`；Chromium sha `7f08161bbeb2853ffe1780a9ded4985087f52efb9725d7d8207aabdd42f7cfb9`；UI manifest sha `161857128352206feb722d63b946ae4e882691d89311077832d883a138e9eb3c`；引擎 `manifest.json` sha `6d63893e84fabac3666e134a529a21bf8ad87897a347141ee268334f940813d1`；AV routes sha `d9fbb25ceb1bee006fca849ca1bef665dfb295b892db9c3c244676d890fe6ac3`；`assist-engine-017.js` sha `5883a8c786aad3c6041f353356a74edce32181e6cd6e8a626a4dd00c3d9d596c`（与 `manifest.json` 中该项一致） |
| `h.Inputs` 全量校验 | 本轮全部 CLI 统一批、`--collect` 与非 CLI `CaseContext` 均调用/实例化 `h.Inputs(...)`（其 `_verify()` 逐项核对 binary/ui/tool/notes/chrome/grant/engine_manifest/fixtures_manifest sha、AV routes sha、Notes UI 文件 sha、引擎资产每个文件 sha），**全程未触发 `PrepStale`** |
| 外部固定样本 | `D:/autostack/reader-017-samples/` 下 `eng-nld.dict.dz`/`eng-nld.idx`/`eng-nld.ifo`/`en.mdx` 四个 sha 与测试 `EXT_SAMPLE_SHA`（`verify_assisted_reading.py:52-57`）逐一相等 |
| 资产清单修正 | 基线 `e2dd062` 的 `manifest.json` 内 `format-adapter-016.js`/`reader-focus.js` 旧 sha 滞后于基线实际文件；017 在 `prepare_product_assets.py` 同步列表加入这两个文件并更新 manifest（本轮实测当前文件 sha `81d30f90…`/`4bb96499…` 与新 manifest 相符） |
| 日测体内零构建与 profile | `verify_assisted_reading.py` 中 `subprocess.Popen` 仅启动 `delivery.tool`（`--internal-vm-exec-ace` 预编译路由，`verify_assisted_reading.py:285`）；`subprocess.run` 仅 `taskkill`（:549）与外层统一 runner 启动**自身 Python `--child`**（:3104）；后端启动 `h.Backend` 直接 Popen `delivery.binary` 预编译文件，Notes 启动 `delivery.notes.path`，AV 使用 `delivery.av` 预编译路由缓存，无 cargo/rustc/gen-vue/vite/`auto run` 可达隐式构建。`reading015_harness.py` 亦只启动 `delivery.binary`/`notes` 预编译文件及 `tool`（:599）和 `taskkill`；不可达/缓存缺失时由 `h.Inputs` 具名 `PrepStale` 拒绝，不在日测体内补编译 |

## 3. 72 份固化正式证据与 `--self-test` / `--collect` 复核

- **72 份逐叶回执核验（复用 work 固化证据 + 本轮结构/哈希/算术亲核）**：工作树 `docs/plans/evidence/017/formal/{vue,vm}/leaves/*/receipt.json` 各 **36** 份。逐份实测：
  - `status` 全部 **`PASS`**，`error` 全空，`details` 全为非空 dict，`details.cleanup_errors` 与 `timing_phases` 齐全；
  - **`outer_wall_s` 72/72 均 ≤ 10.000s**：`vue` 最大 **4.9593s**（`V-07a`），`vm` 最大 **7.9684s**（`V-02f`）；
  - 四重绑定哈希全部统一且等于当前工作树脚本/仓内 harness/官方 `a01-delivery.json`/磁盘二进制实测 sha（`ecdf95aa…` / `0682d4ec…` / `f839d4c6…` / `a783998d…`）；
  - 各 `leaves` 目录无多余未收叶目录干扰（`summary-run.json` `counts` 为 `expected:36, receipts:36, pass:36, fail:0, not_run:0`、`status:PASS`、`exit_code:0`、`V-01`～`V-07` 7 父组全 `PASS`）；`summary-run.json` 文件 sha 与 `evidence-meta.json` `profiles.<p>.summary_sha256` 匹配（vue `4f30954d…`、vm `8242e07c…`）；`total_outer_wall_s` 分别为 **88.241s（vue）/ 164.636s（vm）**，`occupancy.resource_wait_s` **0.038s / 0.04s**。
- **`--self-test`（本轮 reviewer 亲跑）**：`python -B tests/product/verify_assisted_reading.py --self-test`，exit **0**，总命令墙钟 **0.3472s**，输出 `self_test: PASS` 且 **9/9** 反例检查全 `true`（`baseline_pass`、`over_10s_rejected`（`10.001` 被拒）、`missing_leaf_not_run`、`empty_evidence_rejected`、`unexpected_receipt_rejected`、`empty_collect_rejected`、`mixed_script_rejected`、`wrong_case_rejected`、`child_not_run_exit3`）。
- **CLI `--collect`（本轮 reviewer 在 scratch 副本亲跑，未碰 worktree evidence）**：将 `formal/vue` 与 `formal/vm` 复制到 `review-r1/collect-check/{vue,vm}` 后运行 `python -B tests/product/verify_assisted_reading.py --collect --inputs <a01> --profile <p> --out-dir <scratch>`：
  - `vue`：exit **0**，外层墙钟 **0.7981s**，7 父组全 PASS，`{"expected":36,"receipts":36,"pass":36,"fail":0,"not_run":0}`；
  - `vm`：exit **0**，外层墙钟 **0.7554s**，7 父组全 PASS，同上计数。
- **统一脚本 partial 行为源码核实**（`verify_assisted_reading.py:3121-3136`）：带 `--case` 时以 `expected_leaves=selected` 调 `evaluate_receipts` 写 `partial-summary.json`，未选父组 `lids` 为空被判 `NOT_RUN`，故即使所选叶全 PASS，整体 `status="NOT_RUN"`、CLI exit code = **3**。下文 reviewer 部分重测行即按 `partial-summary.json` 的 `cases.<id>` 读取所选结果，未把整体 exit 3 误读为所选叶失败。

## 4. 本次会话实测与复用明细（test-discipline 报告）

### 4.1 机器占用检查与有界等待记录（单列于测试执行时间之外）

- **占用事实**：会话期间机器多次出现他方活跃编译/测试任务，包括：
  - `D:\autostack\plan-artifacts\plan-1420\auto-lang\r01\batch-all\prep\...` 下连续多个包的 `cargo nextest archive` / `cargo nextest run --archive-file`（父链 `python.exe` 测试准备/批驱动 ← `pwsh.exe`）；
  - 其他工作树的 `cargo test` / `cargo test --manifest-path ...auto-lang...` 及独立 `rustc`（如 `dsh-cmp` 临时 rust 编译）。
  - 首次进程检查即见 `cargo.exe`/`rustc.exe` 5 个、`cargo nextest archive` 等；外方进程命令行与 PID 未做任何干预。
- **遵守的纪律**：所有 reviewer 统一批均走脚本内置 `wait_build_idle()`（每 3s 采样 `cargo.exe`/`rustc.exe`、清零后再稳态确认 0.5s、记录 `occupancy_at_start/end` 和 `resource_wait_s`）。第一次后台顺序统一批（任务 `bash-3yzk7zie`，包装日志起始时间 `2026-12-24 10:58:25.501`）**全程只处在占用等待（停止耗时 85.4s），0 叶运行**；reviewer 为把自写探针移出计时窗而停止了这一次自己的等待任务（未碰他方进程）。随后 11:01:19 重新启动干净的顺序完整统一批（先 `vue` 后 `vm`，后台任务 `bash-9l04tyzs`），在其运行及后续定向复演期间 reviewer **没有运行任何自写后端探针或其他产品测试争用 CPU**（只读代码/文本/图片审查）。
- **实测 `resource_wait_s` 汇总**（不计入统一 runner `total_outer_wall_s`）：
  - reviewer 完整 `vue` 统一批：**`130.436s`**（`occupancy_at_start.count=6`，结束时 `aborted:false`）；
  - reviewer 完整 `vm` 统一批：**`26.512s`**（`occupancy_at_start.count=2`）；
  - reviewer `vm` 部分重测 3 叶：**`47.072s`**；
  - 016 `F-02b`（两次）、`F-03f`、`F-05a` 单叶前 reviewer 自写有界等待（≤60s 预算、2s 采样）：cargo/rustc 数均为 **0**，等待秒分别为 **0.519s、0.505s、0.505s、0.505s**（这些单叶前外部非 cargo 负载仍存在；`F-06c` 未单独跑 cargo 等待门，其 `resource_wait_s` 标为未观测）。
  - 自写隔离后端反例探针不带统一 runner 占用门（非统一测试 union），跑时外部负载与结果一起在 §4.4 如实说明；这些探针都是功能/安全反例断言，断言结果不依赖 ≤10s 阈值，单次总命令墙钟在 1.0～1.8s 量级。

### 4.2 模块/车道级会话报告表（严格区分 reviewer 亲跑与复用）

说明：下表 `Preparation/build` 均指**测试会话内**的现场构建耗时（全部为 **0s**，使用预构建 `a01`）；work 的一次性官方预构建 `468.468s` 仅作 provenance 单列于 §2，不冒称本轮亲跑准备。`Discovery`、`Tests`、`Cleanup` 若脚本未单独计时则明确标「未单列」，或由回执三阶段字段求和并标明「回执阶段和」；绝不把统一总墙钟拆造到模块头上。

| Test module / actual scope | 证据归属 | 结果与执行/排除数 | Preparation/build | Discovery | Tests（body / 阶段） | Cleanup | Total wall time（`resource_wait_s` 单列） |
|---|---|---|---|---|---|---|---|
| `verify_assisted_reading.py --self-test` | **本轮 reviewer 亲跑** | 9/9 反例检查 true，exit 0 | 0s（纯内存合成回执） | 含于进程内，未单列 | 内存 `evaluate_receipts` 调用，未单列 | 进程直接退出，未单列 | Bash 外层实测 **0.3472s**；无 cargo 等待（0s） |
| CLI `--collect`（scratch 副本 `collect-check/vue` 与 `collect-check/vm`） | **本轮 reviewer 亲跑** | 两轨各 36/36 PASS、7 父组全 PASS、`not_run=0`、均 exit 0 | 0s（`h.Inputs` 只读 sha 校验） | 复核 36 叶目录，未单列 | 未重跑产品（仅收集） | 未执行产品清理 | 子进程外层实测 **0.7981s（vue）/ 0.7554s（vm）**；`resource_wait_s` 未设占用门（0s 现场构建） |
| 统一 `verify_assisted_reading.py --profile vue`（无 `--case` 全量 36 叶） | **本轮 reviewer 亲跑**（`review-r1/full-vue`） | **36/36 PASS**，7 父组全 PASS，`fail=0, not_run=0`，`summary.status=PASS`，CLI exit **0**；最大外层 `V-02f` **4.2164s**，全部 ≤10s | 0s（预构建 `a01`） | 内置 36 `LEAVES` 键，发现阶段未单列 | 36 叶 `child_body_s` 回执求和 **43.9909s**（逐叶 `prep_s` 和 **4.9326s**） | 36 叶 `cleanup_s` 回执求和 **5.7238s**，72 回执中本批 36 份 `cleanup_errors` 全 `[]` | runner `total_outer_wall_s` = **88.794s**；`occupancy.resource_wait_s` = **130.436s** |
| 统一 `verify_assisted_reading.py --profile vm`（无 `--case` 全量 36 叶） | **本轮 reviewer 亲跑**（`review-r1/full-vm`） | **收集器 35/36 PASS**；36/36 子进程回执功能 `status=PASS`、`error=""`、`cleanup_errors=[]`，但 **`V-06d` 收集 FAIL（outer 10.3499s > 10.0s）**；`V-06` 父组收集 FAIL，其余 6 父组 PASS；`summary.status=FAIL`，CLI exit **1** | 0s（预构建 `a01`） | 内置 36 `LEAVES` 键，未单列 | 36 叶 `child_body_s` 回执求和 **129.5640s**（逐叶 `prep_s` 和 **5.6247s**） | 36 叶 `cleanup_s` 回执求和 **7.1063s**，`cleanup_errors` 全 `[]` | runner `total_outer_wall_s` = **178.24s**；`occupancy.resource_wait_s` = **26.512s**（首跑 `V-06d` 10.3499s 保留，见 F-05） |
| 统一部分重测 `vm --case V-06d V-02f V-07b`（独立目录） | **本轮 reviewer 亲跑**（`review-r1/retime-vm-partial`） | 所选 **3/3 收集 PASS** 且均 ≤10s（`V-06d` **7.9884s**、`V-02f` **8.7552s**、`V-07b` **7.0236s**）；部分汇总整体 `status=NOT_RUN`（未选父组 NOT_RUN，见 §3 源码说明） | 0s（预构建 `a01`） | 选择 3 叶，未单列 | 所选 `child_body_s` 分别为 `6.5710 / 7.4489 / 5.7237s` | 所选 `cleanup_s` 分别为 `0.2314 / 0.2204 / 0.2328s`，`cleanup_errors=[]` | 3 叶 runner `total_outer_wall_s` = **23.772s**（CLI 因 partial 返回 3）；reviewer 外层 `subprocess.run` 包住整次 runner 实测 **71.552s**；`resource_wait_s` = **47.072s** |
| 016 旧回归 `verify_document_formats.py` 单叶 `--child`（`vm` 定向复跑 4 个非 PASS 叶共 5 次：`F-02b`×2、`F-03f`、`F-05a`、`F-06c`） | **本轮 reviewer 亲跑**（外层 `subprocess.run` + `perf_counter` 计时器包住完整子进程） | **5/5 回执 PASS、rc=0、0 error**，5 次外层均 <10s；`F-02b` 两次 `page_requests_inflight=0`（逐次详情见 §4.3） | 0s（预构建 `a01`，`h.Inputs` 全量 sha 校验通过） | 单叶 `--case`，未单列 | 5 次 `child_body_s` 求和 **30.4591s**（`prep_s` 和 **0.6075s**） | 5 次 `cleanup_s` 求和 **0.9432s** | **5 次外层墙钟求和 36.7074s**（各次精确值见 §4.3）；其中前 4 次前 reviewer cargo 等待 `resource_wait_s` 各 0.505～0.519s，`F-06c` 未单独门控。含 partial 重测在内的组合 Python 脚本 Bash 总耗时 **103.536s**（仅前 4 个 docfmt 子步，后补 `F-06c` 命令 Bash 总耗时 **7.092s**） |
| reviewer 自写后端隔离反例探针（非注册新测试叶，无 ≤10s 计时门；详见 §5 各 Finding 与 §4.4） | **本轮 reviewer 亲跑**（每个探针全新 `CaseContext`、独立 `AUTO_READER_DATA`、预编译 `a01` 后端） | 见 §5：F-01/F-02/F-03/F-04/F-06 的反例均按所述实际结果复现，同时验证了正常对照/修复前已有正路径行为 | 0s（预编译后端直接启动） | 单次上下文内直接调用 | 探针函数含于整命令墙钟（未拆独立测试段） | `CaseContext.__exit__` 关闭后端/Notes/本地 HTTP server；各脚本正常退出 | 关键探针脚本总命令墙钟：`probe_backend.py` **1.537s**、`probe_round2.py` **1.446s**、TXT 段锚定稿复现（run3c）**1.175s**、有效进度夹紧对照（run6）**1.040s**、QA 坏 JSON 原文固化 **1.216s**（均含后端启动/数据种子/请求/cleanup，无 build） |
| 固化正式双轨 `formal/{vue,vm}`（36×2） | **复用 work 固化证据 + 本轮逐项结构/哈希复核与 scratch `--collect`**（非把 work 亲跑冒称 reviewer 全量重跑；reviewer 本轮另行亲跑了上面的全量双轨） | work 双轨各 36/36 PASS、7 父组全 PASS、exit 0；72/72 外层 ≤10s（max 4.9593 / 7.9684） | work 官方预构建一次 `468.468s`（dev profile；`gen_vue 202.779`/`cargo 13.306`/`vite 16.234s`） | work `summary-run.json` 记录，本轮只读核对 | work 回执含 `child_body_s`（未在本轮重跑复算其均值） | work 回执 `cleanup_s` 在场，`cleanup_errors=[]` | work 统一总墙钟 **88.241s（vue）/ 164.636s（vm）**，`resource_wait_s` **0.038s / 0.04s**；本轮 scratch `--collect` 各 0.7981s / 0.7554s |
| work 预构建旧回归 `verify_reading_preferences.py --inputs a01`（`prefs-vue`/`prefs-vm`） | **复用 work 固化车道证据（本轮未亲跑偏好整批）**；本轮核 `summary.json`/`lane-meta.json`、脚本 sha 与基线一致 | `prefs-vue` 28/28 PASS、exit 0、0 SKIP；`prefs-vm` 28/28 PASS、exit 0、0 SKIP | 0s（`--inputs` 预构建） | 28 条固定项，未单列 | 含于车道流程，summary 逐条 `secs` 在场 | 含于车道流程 | 车道外层墙钟 **50.735s / 57.064s**（`lane-meta.json`），本轮未重测其 `resource_wait_s`（`lane-meta` 未单列该字段，不臆造） |
| work 预构建旧回归 `verify_document_formats.py --inputs a01`（`docfmt-vue`/`docfmt-vm`/`docfmt-vm-full2`） | **复用 work 固化车道证据 + 本轮对 4 个非 PASS 叶亲跑定向复跑（上表第 5 行）** | `docfmt-vue` 27/27 PASS、exit 0、wall **138.276s**、max outer **5.2133s**；`docfmt-vm` 收集 25/27、exit 1、wall **206.523s**（`F-05a` 11.5697、`F-06c` 17.6299 均回执 PASS 仅超 10s）；`docfmt-vm-full2` 收集 25/27、exit 1、wall **160.267s**（`F-03f` 10.9406 回执 PASS 超线、`F-02b` 6.6555 回执 FAIL `page_requests_inflight:1` 瞬时计数） | 0s（`--inputs` 预构建） | 固定 27 叶 | `docfmt-vm` 非 PASS 项 `child_body_s` 见固化 meta；本轮定向 5 次见 §4.3 | 本轮 5 次 `cleanup_s` 0.1644～0.2188s 且回执 `cleanup_errors` 未报错 | work 车道墙钟如上（`resource_wait_s` 未在 `lane-meta.json` 单列，不臆造）；本轮定向 5 次外层和 **36.7074s**，`resource_wait_s` 见上 |

注：`prefs-*.json` 的 `status` 字段在该脚本中为 `None`（其原生汇总口径按 `records` 分布 `{"PASS":28}`），`evidence-meta.json` 与报告如实写 `status=None`/`status:null`，非收集错误。

### 4.3 reviewer 亲跑逐叶外层计时与 016 定向单叶明细

#### A. 017 全部 36 个新叶 × 双端亲跑外层秒数（`outer_wall_s`，含 Python 启动/`Inputs`/setup/body/cleanup/回执写出；另附单叶三阶段见 scratch `receipt.json`）

下表 `vue`/`vm` 列为**本轮 reviewer 各自完整 36 叶统一批**的实测 `outer_wall_s`（精确到脚本记录的 4 位小数，不做四舍五入进位）；`vm 部分重测` 列给出 `retime-vm-partial` 的对应外层值（仅 `V-02f`/`V-06d`/`V-07b` 跑了部分重测）。**除 `vm` 首跑 `V-06d=10.3499s` 超 10s 门外，其余 71 个 reviewer 统一批单叶外层均 ≤10s**（`vue` 36/36 全 ≤10s）。

| 新叶 ID | 所测行为与核心 oracle（简述） | `vue` 外层秒（亲跑） | `vm` 外层秒（亲跑全量） | `vm` 部分重测外层秒 | 结果 / ≤10s 门 |
|---|---|---:|---:|---:|---|
| V-01a | EPUB 同句第 2 处 CFI/occurrence 区分、篡改/quote_mismatch 拒、TXT 锚核验 `txt_verified:true` | 1.3379 | 1.5515 | — | 双端 PASS ≤10s |
| V-01b | UI 选区浮条查词出卡、第 2 处来源已核可存、Esc 关面板焦点归还 | 4.1595 | 7.6192 | — | 双端 PASS ≤10s |
| V-01c | 原生脚注弹窗挂 `data-footnote-popup` 临时查词 `source_verified:false`、禁用存来源、note-preview `source_unverified` | 3.0564 | 7.7605 | — | 双端 PASS ≤10s |
| V-01d | PDF `pdf_range("verify")` 原件复核 `source_verified:true` 且 `save_source_enabled:false`（禁用存来源） | 2.1535 | 6.1949 | — | 双端 PASS ≤10s |
| V-01e | 纯图扫描页 `no_text` 不造文字、工具按钮 disabled、查词码 `no_text` | 2.2890 | 6.3721 | — | 双端 PASS ≤10s |
| V-01f | 并发改选：慢 1100ms 旧请求返回 `stale_request`，新选区结果不被覆盖，迟到丢弃 | 2.4752 | 2.4128 | — | 双端 PASS ≤10s |
| V-01g | PDF 双语旁栏 `data-pdf-assist-trans` 应用/关闭、原 PDF 文字层/页 sheets 不变、loopback 请求计数 | 2.0084 | 6.0320 | — | 双端 PASS ≤10s |
| V-02a | StarDict/DictZip/MDX 导入多源查词、词形/同义 `syn`/链接跳转/长词条、无匹配候选词 | 1.3470 | 1.3655 | — | 双端 PASS ≤10s |
| V-02b | 坏组/5 类非首批容器具名拒绝、`registry_unchanged`、卸载 sidecar 缓存下降、源文件保留、Windows 系统词典拒绝 | 1.4081 | 1.4942 | — | 双端 PASS ≤10s |
| V-02c | 离线 `network_disabled` 零外发、一次性令牌精确 url+body sha 首次可用、重放 `grant_already_used`、web_template 仅构造 URL 零请求 | 2.8519 | 2.3430 | — | 双端 PASS ≤10s（但见 F-01 未覆盖 spoof 向量） |
| V-02d | 真实 FreeDict/有道/百度百科在线词条与 404 失败、发音白名单拦截/缓存 200 MP3/上游实时 404、reset-network | 3.5499 | 3.4679 | — | 双端 PASS ≤10s |
| V-02e | 外部固定样本 `eng-nld` DictZip（7714 条）与 `Encrypted="2"` Longman MDX（5587 条，RIPEMD 解扰）sha 绑定导入查词 | 1.3585 | 1.3140 | — | 双端 PASS ≤10s |
| V-02f | 设置四卡 UI：坏包拒绝原库不变、授权预览/取消/允许一次/重放拒绝状态、额度卡、声音试听状态 | 4.2164 | 9.0616 | 8.7552 | 三次均 PASS ≤10s |
| V-03a | loopback 自定义翻译模板渲染、跳过 code/math、TOC 译、逐书语言偏好；MyMemory 真实 200 中文译文（费用 0）；费用/模拟来源分列 | 2.5138 | 2.4774 | — | 双端 PASS ≤10s |
| V-03b | 双语 `data-assist-trans` 伪元素零新增正文元素、不进 `textContent`/选区、CFI 与原文不变、code/math 跳过、关闭清空属性 | 3.0577 | 8.5402 | — | 双端 PASS ≤10s |
| V-03c | 月度额度门精确停在第 1 次请求后 `quota_exhausted` 不暗切源；部分失败仅重试失败 id 成功 | 1.4038 | 1.3481 | — | 双端 PASS ≤10s |
| V-03d | 批次取消（`cancelled` 停止剩余发送）；篡改磁盘缓存 sha 后删除坏文件重取并 `cache_rebuilt:true` | 1.9476 | 1.8003 | — | 双端 PASS ≤10s |
| V-03e | UI 单句翻译失败卡保留原文与「仅重试该段」，浮条触发翻译，清故障后同卡重试成功 | 2.4691 | 7.1088 | — | 双端 PASS ≤10s |
| V-04a | 未读章独有词无依据零引文、检索审计仅 ch1、ch1 人物引文逐条 `locator_verify_core` 通过、扩范围需确认、扩后 ch3 引文核验；Notes 条数前后不变。**注意 `progress_write.ok:false`（F-04）** | 1.5182 | 1.5816 | — | 叶级 PASS ≤10s，但前置进度写入未生效（F-04） |
| V-04b | 阅读壳问答卡展示已核验引文，点击引文回跳原句 `range_text` 逐字匹配；第 2 处同文 CFI 与第 1 处不同且定位正确 | 3.6179 | 8.5178 | — | 双端 PASS ≤10s |
| V-04c | 语境词典：`selection` 令牌用于 `selection_context` 拒 `context_not_granted` 零外发；`selection_context` 授权实发 1 次含前后文请求；`local_offline` 回退零外发 | 1.3878 | 1.4356 | — | 双端 PASS ≤10s |
| V-04d | UI 防剧透扩范围两步确认：点「扩范围」只弹确认不检索后章，确认签发 `scope_token` 后才重查并出现引文按钮 | 3.3020 | 7.9376 | — | 双端 PASS ≤10s |
| V-05a | WinRT WAV `<audio>` 真实 `playing` 且 `currentTime` 推进、句级高亮、即时调速、暂停保留高亮、跳句、停止清 `src`/高亮、批注数不变 | 2.6396 | 6.8196 | — | 双端 PASS ≤10s |
| V-05b | 推进句锚持久化到磁盘并跨后端重启读回恢复；`rate_x100:60, sleep_seconds:1.0` 在播放未自然结束时触发 `stop_reason='sleep_timer'`、停音频清高亮 | 3.9668 | 8.0497 | — | 双端 PASS ≤10s |
| V-05c | TTS 缓存 RIFF/sha 校验与二次命中；篡改后 `cache_rebuilt:true`；`pron_map`/跳括号只改音频输入键不改句锚；坏声音码 | 1.5289 | 1.6562 | — | 双端 PASS ≤10s |
| V-05d | 朗读中调速/切声音继续真实播放；持久化 `last_spoken` 在后端冷重启后 `restore` 从原句恢复且原声音位置一致 | 2.9329 | 7.0150 | — | 双端 PASS ≤10s |
| V-05e | `--autoplay-policy=document-user-activation-required` 下一次性 `HTMLMediaElement.play` 拒绝 `NotAllowedError` 走真实错误分支为 `audio_permission_denied`；坏声音名 `voice_unavailable`；无假 `playing`/高亮 | 2.0967 | 6.0581 | — | 双端 PASS ≤10s |
| V-05f | 016 预配对清单只读消费，`<audio>` 加载 `/api/reader/audio/stream` Range 流并按 `start_ms/end_ms` 播放与标记；缺轨具名标记保留句锚 | 2.2616 | 6.8121 | — | 双端 PASS ≤10s |
| V-05g | 本地章离线 `.part` 校验后原子发布 `complete:true` 清单；含空句失败批次不覆盖旧好清单；`allow_download!=1` 返回 `download_capability_disabled` | 1.5839 | 1.8322 | — | 双端 PASS ≤10s |
| V-06a | 生词按 `(lang,lemma,sense_key)` 去重与同词异义分卡、同卡多例句去重、复习 `again/good` 冷重启保留；全程零 Notes 写 | 2.0141 | 2.2825 | — | 双端 PASS ≤10s |
| V-06b | 真实 Notes + `NotesRelay`：预览分栏且确认前 0 写；代理让上游 200 提交后回 503 → 意图 `pending` 且上游 1 条；同 `intent_id`/`operation_id` 重试先 `fp_note_receipt` 命中对账为 `confirmed`，`capture` POST 总数仍 1，上游恰 1 条，`source.quote` 逐字原文、译文仅在分栏 `body` | 2.0081 | 2.7154 | — | 双端 PASS ≤10s |
| V-06c | Notes 正文被改后仍能按原 locator 回访原书；原书 `source_hash`/定位上下文被篡改时 `needs_relocate:true` 且 `kept_excerpt` 原句保留；恢复后复核重新通过 | 1.4077 | 1.5024 | — | 双端 PASS ≤10s |
| V-06d | 阅读壳生词闪卡揭示/「记住了」落盘计数；点「写笔记」先弹分栏预览且上游 Notes 0 新增，点「确认写入」后上游恰 +1 条 | 3.5860 | **10.3499** | 7.9884 | `vue` PASS；`vm` 首跑收集 FAIL（超 10s，F-05），重测 PASS ≤10s |
| V-07a | 1200×800 关闭按钮矩形在视口内且 `elementFromPoint` 自命中、dark 类与引擎暗色生效；QA 草稿跨 tab 往返保留、输入框方向键不翻页不改草稿；375×812 关闭自命中可点 | 3.9535 | 8.7308 | — | 双端 PASS ≤10s |
| V-07b | 375×812 设置四卡可见、`scrollWidth` 不横向溢出视口宽；返回书库 hash 正确 | 2.7847 | 9.1388 | 7.0236 | 三次均 PASS ≤10s |
| V-07c | `assist_clear` 命令停播、关查词面板、清双语属性与临时高亮；服务端撤销会话后 `poll` `active:false`、适配器 `disposed=true` 释放且 `pollOnce` 返回 `disposed:true` | 2.5494 | 7.4841 | — | 双端 PASS ≤10s |

- 上述 reviewer 统一批逐叶完整 `prep_s`/`child_body_s`/`cleanup_s` 与截图/断言详情均保存在 reviewer scratch：`D:/autostack/plan-artifacts/reader-017/review-r1/full-{vue,vm}/leaves/<ID>/receipt.json` 及各自 `summary.json`。72 份 `receipt.json` 的四重哈希（`script_sha256`/`harness_sha256`/`inputs_sha256`/`binary_sha256`）本轮已逐份复核与当前工作树及官方 `a01` 完全一致。
- work 固化正式证据里 72/72 `outer_wall_s` 也均 ≤10s（vue 最大 4.9593、vm 最大 7.9684），且 `V-06d` work 正式 `vm` 回执为 outer `7.5670s`（prep `0.1733` / body `6.2711` / cleanup `0.1364`）。

#### B. reviewer 对 016 `docfmt-vm` 非 PASS 叶的定向 `--child` 复跑明细（均用未改动脚本）

精确命令模板：`python -B tests/product/verify_document_formats.py --profile vm --inputs D:/autostack/plan-artifacts/reader-017/build/a01-delivery.json --child --case <ID> --out-dir D:/autostack/plan-artifacts/reader-017/review-r1/docfmt-vm-targeted/<tag>`（外层 reviewer Python `subprocess.run(..., timeout=40)` 计时）。

| 叶 / 目录 tag | 回执 prep_s | 回执 body_s | 回执 cleanup_s | reviewer 外层实测秒 | 回执 status / rc | 关键 oracle / 状态 |
|---|---:|---:|---:|---:|---|---|
| F-02b / `F-02b` | 0.1173 | 5.8639 | 0.2105 | **7.1297** | PASS / 0 | 关闭取消页面请求并释放表面通过：`page_requests_inflight=0, page_requests_peak=1, tracked_requests_inflight=0, tracked_controllers=0, disposed=true` |
| F-02b / `F-02b-rep2` | 0.1190 | 5.8254 | 0.1644 | **7.0931** | PASS / 0 | 第二次独立运行同上全过，`page_requests_inflight=0`、`disposed=true` |
| F-03f / `F-03f` | 0.1274 | 7.1869 | 0.1817 | **8.4080** | PASS / 0 | 016 既有功能断言全过（work 批 10.9406s 仅收集器外层超线） |
| F-05a / `F-05a` | 0.1228 | 5.8562 | 0.2188 | **7.1483** | PASS / 0 | 016 既有功能断言全过（work 批 11.5697s 仅收集器外层超线） |
| F-06c / `F-06c` | 0.1210 | 5.7267 | 0.1678 | **6.9283** | PASS / 0 | 016 配对对话框/音频流程全过（work 批 17.6299s 仅收集器外层超线） |

## 5. Findings（阻断项与低优先项）

以下 F-01～F-05 均为本轮 **`needs_fix` 阻断项**；F-06 与 N-01～N-03 为**非单独阻断项**，建议在本次修复轮或 merge 规范整理中顺手闭合。所有复演输入与原始结果 JSON 均已保存在工作树外的 reviewer scratch（见各条路径），本节自包含写出关键输入与实测值。

### F-01（高危 / 阻断）：`is_loopback_url` 子串误判把非回环 URL 当 loopback，绕过 `network_enabled=0` 总开关外发选区

- **严重度**：High（安全/合同隐私边界违约，可致关闭外网总开关后正文仍发往非回环主机）。
- **违反准则/不变量**：Plan §5 统一预算冻结表「`network_enabled=false` 时一切非 loopback 外发在本地拒绝 `network_disabled`（本地 loopback 自定义端点单独开关 `allow_loopback_providers`，默认 false）」；AC-02「未授权内容不外发」；SD-01 §4 第 1 条；`V-02c` 测试意图。
- **代码位置与根因**：
  - `src/back/assist_settings.at:297-303`：`is_loopback_url` 对 `url.lower()` 仅做 `u.contains("://127.0.0.1") || u.contains("://localhost")` 子串判断，没有解析 URL authority/host。因此：
    - `http://127.0.0.1@<非回环IP>:<port>/v1`（URL userinfo 为 `127.0.0.1`，真实 host 为 `<非回环IP>`）命中子串被判 loopback；
    - 同理 `http://localhost.evil.example/` 或 `http://127.0.0.1.evil.example/` 这类非回环主机也会命中子串。
  - `authorize_request`（`src/back/assist_settings.at:329-341`）首先根据这个错误的 `is_loop` 决定走 `network_disabled`（`!is_loop && network_enabled==0`）还是 loopback 门（`is_loop && allow_loopback_providers==0 && gid==""`）。调用方包括翻译 `src/back/translation.at:509`（`text_kind="selection"`）、查词 `src/back/dictionaries.at:841`（`execute_online_dict_one`）及语境/QA 分支。
  - 关联两处同源问题：`dictionaries.at:650-662` 的 `url_host_only` 也只是切 `://` 后第一个 `/` 之前的字符串，不剥离 userinfo/port，预览给用户的「接收方 host」会显示成带 userinfo 的 authority 原文而非真实目标主机；`engine.rs:269-271` 的 `ureq` Agent 固定 `.redirects(3)`，HTTP 30x 重定向目标不会再次经过 `authorize_request`（修复时应一并核查跨 host 重定向）。
- **精确复演输入与步骤**（脚本 `D:/autostack/plan-artifacts/reader-017/review-r1/probes/probe_round2.py`，结果 `probes/run2/probe-results.json`；reviewer 在隔离 `CaseContext` 中使用 `psutil` 找到本机非回环网卡 IPv4 `192.168.68.20`，用 `ThreadingHTTPServer` **只绑定 `192.168.68.20`** 监听临时端口 `12263` 作为 OpenAI `/chat/completions` 接收记录端点，返回固定 `nonloopback-recv-ok`）：
  1. 设置（`POST /api/reader/assist/settings`，`input_json` 包裹）：
     `{"network_enabled":0,"allow_loopback_providers":1,"custom_openai_enabled":1,"context_grant_enabled":0}`（回读确认 `network_enabled=0`、`allow_loopback_providers=1`）。
  2. 设置自定义翻译端点（`POST /api/reader/assist/translation/config`，`input_json`）：
     `{"active_provider":"custom_openai","co_base_url":"http://127.0.0.1@192.168.68.20:12263/v1","co_timeout_ms":3000,"co_monthly_char_limit":0}`。
  3. 发翻译批（`POST /api/reader/assist/translation/batch`，`input_json`）：
     `{"book_id":"18f40f06-8d48-4a9d-b38f-152af53bed69","source_hash":"sha256:646f4d8f38401adf8fd686e8cf18eb4ef970629b38829fff92ed9c9801c6172a","items_json":"[{\"id\":\"a1\",\"text\":\"SECRET-NETMASTER-OFF-BYPASS-AAAA sentence.\",\"kind\":\"body\"}]","provider":"custom_openai","src_lang":"en","tgt_lang":"zh-CN","batch_id":"rev-spoof-A"}`。
- **期望结果**：该 URL 的真实 host 为非回环 `192.168.68.20`，在 `network_enabled=0` 下后端返回该段 `code="network_disabled"`（不外发、禁用存来源/不触碰网络），接收端 `hits=0`。
- **实际结果**：
  - 接口返回 `ok:true`、`results[0].ok:true`、`translated:"nonloopback-recv-ok"`（elapsed 23.17ms）；
  - 绑定在 **`192.168.68.20`（非 127.x 回环地址）** 的 HTTP server **实收 `server_hits:1`**，`marker_sent:true`，捕获的 user message 末尾逐字包含 `n, no commentary.\nSECRET-NETMASTER-OFF-BYPASS-AAAA sentence.`；
  - **正对照**：同一隔离上下文、同样 `network_enabled=0` 设置，仅把 `co_base_url` 换成无 userinfo 的 `http://192.168.68.20:<port>/v1`（`probe_backend.py` run1），返回 `results[0].code="network_disabled"`，消息「网络总开关关闭，未发送任何外部字节」，server hits = **0**。证明差异来自 `is_loopback_url` 误判而非监听服务不可达。
  - 补充观察：在 `allow_loopback_providers=0` 时同一 spoof URL 返回的是 `loopback_disabled` 而不是 `network_disabled`（run1），从错误码侧面直接证明它已被误判为 loopback 并绕过了网络总开关第一道门（只是恰好被第二道 loopback 门拦住）。
- **最小后续检查（修复方必须提供）**：
  1. 以严格 URL 解析提取真实 hostname（正确处理 userinfo 剥离、`@` 取最后一个、IPv6 `[::1]`、端口剥离、小写/尾点规范化），loopback 白名单仅精确等于 `127.0.0.1`（或显式 `127.0.0.0/8` 且确认产品口径）、`localhost`、`[::1]`/`::1`；`is_loopback_url` 与预览展示 `host` 共用同一解析函数，预览 host 显示真实目标主机。
  2. 增加永久自动化用例（外层 ≤10s）覆盖矩阵：`network_enabled=0` × `allow_loopback_providers∈{0,1}` × URL 变体（`http://127.0.0.1@<非回环IP>/`、`http://127.0.0.1.<后缀>/`、`http://localhost.<后缀>/`、正常 `http://127.0.0.1:<port>/` 正对照）与一次性令牌模式；断言非回环全部 `network_disabled` 且本地非回环监听 0 命中。
  3. 核查 `ureq` 重定向策略（禁止或逐跳复核重定向目标满足同一授权与网络开关，跨 origin 不携带凭据）。
  4. 修复后重跑受影响叶 `V-02c/V-02d/V-02f/V-03a/V-03c/V-03e/V-04c` 及完整统一双轨。

### F-02（中高危 / 阻断）：问答 `use_llm=1` 未获授权时拼接出坏 JSON，原文/问题无法按合同降级返回

- **严重度**：Medium-High（常规真实场景即触发——用户配置了自定义 OpenAI 端点但未开启/未获单次授权，点 AI 回答即拿不到合法响应）。
- **违反准则/不变量**：Plan §5 失败降级语义（限额或失败保留原文与问题、错误走具名码而非破坏响应）；SD-01 §1（封装错误统一结构，调用方不得直接对 `null`/坏串拼接）与 §6（问答失败降级行为）；`V-04` 问答可用性。
- **代码位置**：`src/back/reading_query.at`：
  - `:626` `var llm_info str = "\"not_requested\""`（初值已经含闭合双引号）；
  - `:627-658` 当 `use_llm == 1 && cc > 0` 且配置了 `co_base_url` 时调 `authorize_request(..., "selection", grant_id)`；
  - `:715-719` `ao.ok != true` 分支执行 `llm_info = llm_info + ec` 再 `llm_info + "\""`，把 `"not_requested"` 拼成 `"not_requested"loopback_disabled"`；
  - `:779-780` 将该字符串原样嵌入 `"llm_check":` + `llm_info` + `,"notes_written":false}`，导致内层 JSON 语法非法。
  - 另两处同函数边界问题（非本次坏 JSON 根因，供修复时一起核对）：`:658` QA 发送了引文上下文 `ctx_str` 却以 `text_kind="selection"` 调 `authorize_request`（若走单次令牌，`selection` 令牌即被允许携带多句引文上下文，需明确合同口径是否应按 `selection_context` 或显式 QA 文本种类授权）；`:707-723` 在 HTTP 非 2xx/`online_parse` 失败时 `llm_info` 保持 `"not_requested"`，状态名未如实区分失败降级。
- **精确复演输入与步骤**（scratch 原始外层/内层文件已存 `review-r1/probes/qa-raw-verbatim/{outer-body.json,inner-once.txt}`，独立命令总墙钟 1.216s）：
  1. `POST /api/reader/assist/translation/config`（`input_json`）：`{"active_provider":"custom_openai","co_base_url":"http://127.0.0.1:9/v1","co_timeout_ms":2000}`（URL 指向本机未监听端口，且下步总开关关闭，保证即使逻辑错误也不会打到外部商业服务）。
  2. `POST /api/reader/assist/settings`（`input_json`）：`{"network_enabled":0,"allow_loopback_providers":0,"custom_openai_enabled":0,"free_dict_enabled":0}`。
  3. `POST /api/reader/assist/query`：外层 body 为 `{"input_json":"{\"book_id\":\"18f40f06-8d48-4a9d-b38f-152af53bed69\",\"source_hash\":\"sha256:646f4d8f38401adf8fd686e8cf18eb4ef970629b38829fff92ed9c9801c6172a\",\"query\":\"林岚\",\"current_chapter\":1,\"use_llm\":1}"}`。
- **期望结果**：HTTP 200 且解包后 `json.loads` 得到合法 dict，`ok:true`、`has_evidence:true`、`answer_mode` 为本地提取回退（`extractive_verified`），`answer` 保留已核验原文摘录，`llm_check` 为合法 JSON（具名说明未授权/未外发，如 `{"mode":"unauthorized_fallback","code":"loopback_disabled"}`），`notes_written:false`。
- **实际结果**：HTTP 200，外层 `json.loads` 得到 `str`（双层编码字符串），再对该内层字符串 `json.loads` 失败：**`Expecting ',' delimiter: line 1 column 1282 (char 1281)`**；出错位置前后逐字片段为：
  `tions":0,"can_expand_scope":true,"llm_check":"not_requested"loopback_disabled","notes_written":false}`
  即 `"llm_check"` 值被提前闭合后又裸拼 `loopback_disabled"`。本轮运行中读回 `inner-once.txt` 即可重放解析失败。
- **最小后续检查**：把 `llm_info` 改为完整合法 JSON 对象字面量或经 `json_escape` 的安全字符串值，所有分支均输出合法 JSON；补一条永久叶覆盖 `use_llm=1` 未授权、`http_status` 失败、`provider_bad_json` 三态下响应可解析、原文回答保留、`external_sent` 口径正确，且外层 ≤10s。

### F-03（高危 / 阻断）：`vocab_add` 信任/默认 `source_verified=1` 且不核验 `para_pi`，经公开 API 把虚假段锚写进 Notes，且新卡立即回访失败

- **严重度**：High（共享 Notes 七键来源与定位真实性受损；后端 API 层可绕过 UI 禁用态，产生“`source.quote` 在段 A、`source.locator` 指向不存在/其他段 B”的矛盾来源）。
- **违反准则/不变量**：
  - Plan §5「数据与生命周期」：七键来源合同与来源复核，「扫描图页/无核验文字禁用文本动作」，重试/回访必须能回到原处；§5 冻结表 `来源复核与 Notes 约束`（Notes `locator` / TXT 段锚约束）；
  - AC-04「复习与显式写 Notes 各自可重开、可回访」；
  - SD-03（`docs/specs/reader/notes-featurepack-host.md:136` 段）与报告 §11 声称 `source_verified=0`（含 TXT/PDF 未获 canonical 来源）的例句预览直接返回 `source_unverified`，且「TXT 直接写 Notes 来源列为未覆盖差异」——**实测 TXT 并非被后端统一拒绝，而是半开放且无锚核验**。
- **代码位置**（`src/back/vocabulary.at`）：
  - `:228-229` `var sv int = 1; try { ... sv = o.source_verified } catch { sv = 1 }`：`source_verified` 完全信任调用方传入值，省略时甚至**默认 1**（核验态绝不应默认 true）；
  - `:245-262` 当 `sv==1` 且 `lj==""`、非 PDF 时，仅检查 `body.find(quote) >= 0`（quote 在本章任意位置出现即可），**完全不核对 `para_pi` 是否等于该 quote 所在段落或是否在段落范围内**；
  - `:283-287` `var bfmt str = "manual"; ... bfmt = bfmt + bobj.format` 把 `"manual"` 当前缀拼上格式名，存成 `"manualtxt"`（`"manualepub"` 同理），字段值错误；
  - `:650`（`vocab_revisit`）非 PDF 一律调 `locator_verify_core(bid, lj)`：对 TXT `lj=""` 必返回 `rejected_bad_locator`，于是 `source_verified=1` 的新卡在**原书未改**时也返回 `needs_relocate:true`；
  - `:814-820`（`vocab_note_preview`）TXT/其他非 EPUB/PDF 分支直接 `loc_param = ""`, `para_ch = ch`, `para_pi = e.para_pi` 而不验证 `para_pi`；`api.at:1454-1510` 随后把 `lp=""`, `pch`, `ppi` 传给 `fp_note_capture`，宿主 `fp_note_capture` 生成 `reader_para` 类型 `source.locator`。
- **精确复演输入与步骤**（真实预编译 Notes 服务隔离实例，`CaseContext(..., "V-06a")` 自动启动真实 Notes；定稿复现命令总墙钟 **1.175s**，结果存 `review-r1/probes/run3c/ctx` 与本轮输出，关键上游数据已落盘下方）：
  1. `POST /api/reader/assist/vocab/add`（`input_json` 包裹，**故意省略 `source_verified`**）：
     `{"word":"txt-anchor-para_pi_999","meaning":"释义甲","book_id":"18f40f06-8f16-4b7f-81b3-49a856fe3092","source_hash":"ph1:291:-129689209","chapter":1,"locator_json":"","para_pi":999,"quote":"她抬头看见渡口亮起了第一盏灯。","sentence":"她抬头看见渡口亮起了第一盏灯。"}`。
  2. `GET /api/reader/assist/vocab/revisit?card_id=<cid>&example_id=<exid>`（原书未做任何修改）。
  3. `POST /api/reader/assist/vocab/note-preview`（`input_json`：`{"card_id":cid,"example_id":exid}`），随后扁平 `POST /api/reader/assist/vocab/note-save`（body 参数 `intent_id=prev["intent_id"]`，同 `verify_assisted_reading.py:2432` 调用格式），再用上游 Notes `/api/fp/v1/list` 读真实笔记。
- **期望结果**：后端不接受未核实的 `source_verified` 自报；`para_pi` 必须与 `quote` 实际段落核验一致且在范围内，否则 `source_verify_failed`/`source_unverified`；若按 SD-03 冻结口径 TXT 不开 Notes canonical 来源写，则 `note-preview` 对 TXT 非 canonical 例句统一返回 `source_unverified`；允许写 Notes 的任何来源锚在写前与 `vocab_revisit` 中使用一致且能通过原件核验的定位器，且刚写入、原书未改时 `vocab_revisit` 必须成功。
- **实际结果**（`para_pi=999` 与对照 `para_pi=0` 两组均复现同样矛盾）：
  - `/vocab/add` 返回 `ok:true`，例句存成 `source_verified:1, format:"manualtxt", locator_json:"", para_pi:999`；
  - 立即 `vocab_revisit` 返回 `{"ok":false,"revisit_ok":false,"needs_relocate":true,"reason":"rejected_bad_locator: locator must be a JSON object","kept_excerpt":"她抬头看见渡口亮起了第一盏灯。"}`；
  - `note-preview` 返回 `ok:true`（**未**返回 SD-03 声称的 `source_unverified`），`note-save` 返回 `intent.status="confirmed", note_id="n-1"`；
  - 上游 Notes 列表实有该笔记（计数为 1），其 `source` 为：
    `book_id="book:18f40f06-8f16-4b7f-81b3-49a856fe3092"`, `quote="她抬头看见渡口亮起了第一盏灯。"`，
    `locator={"kind":"reader_para","v":1,"value":"{\"book_id\":\"18f40f06-8f16-4b7f-81b3-49a856fe3092\",\"chapter_number\":1,\"para_index\":999}"}` —— 第 1 章根本没有第 999 段（该句是章内靠后段落，而 `para_pi=999` 越界）！
- **最小后续检查**：
  1. `vocab_add` 不得信任或默认 `source_verified=1`：必须由后端对 `lj` 重算核验（EPUB `locator_verify_core`；PDF `pdf_source_ok`；若采用 `txt_para` 或段锚则按后端窗口重算）或显式置 `0`；修正 `bfmt` 直接赋格式名不带 `"manual"` 前缀。
  2. 统一 TXT Notes 来源口径并同步改 `vocab_add`/`note-preview`/`vocab_revisit` 三处：
     - 若采用 Plan §5 的 `locator="" + para_ch/para_pi` 段锚路线，必须在写入前由后端用 `para_pi`（或 `txt_para` 的 occurrence）反查**该段实际文本并逐字核对 `quote` 落在该段内**，同时 `vocab_revisit` 对该已存来源走同一 `reader_para`/`para_ch+para_pi` 原件复核而不是对空 `lj` 跑 `locator_verify_core`；
     - 若按 SD-03/报告当前声明拒绝 TXT/PDF 非 canonical 写 Notes，则后端 `note-preview` 与 `note-save`（防御纵深）都必须拒绝此类例句（`source_unverified`/`note_source_limit`），不能只靠 UI `disabled`。
  3. 新增永久叶（真实 Notes，外层 ≤10s）覆盖：省略 `source_verified`、伪造 `source_verified=1`、`para_pi=999`、错配但存在的 `para_pi`（指向另一段）、脚注 `lj=""`、以及合法写前/写后 `vocab_revisit` 一致通过；核对上游 Notes `source.locator` 与 `source.quote` 一致。
  4. 说明探针过程插曲（非产品缺陷，防误读 scratch 早期文件）：reviewer 首次 `run3`/`run3b` 内联脚本曾把扁平/`input_json` 参数格式用反（`note-save` 报 `param:body`、`vocab/add` 用扁平参数得错），随后按测试 `verify_assisted_reading.py:2432` 与各端点 `#[api]` 签名纠正为「add/preview 用 `input_json`，note-save 扁平 `intent_id`」，得到本节定稿结果。早期 scratch 目录保留未删以便溯源。

### F-04（中 / 阻断）：正式 `V-04a` 进度限制前置条件静默失败（双轨 `progress_write.ok=false`），且后端 `pch=0` 回退允许无确认直搜未读章

- **严重度**：Medium（产品在有合法进度时夹紧逻辑有效，但正式测试的关键前置条件从未建立且未断言，构成测试 oracle 空洞；同时无进度记录时的参数回退让 `/query` 绕过扩范围确认门）。
- **违反准则/不变量**：Plan §6 `V-04`（「限制进度为第一章……检索输入与输出引用均不含后章……无依据时不捏造出处」）；SD-01 §6「默认 `max_chapter` 为请求 `current_chapter`……且不超过当前阅读进度（无有效 `scope_token` 时）」；skill「A selection-only result or an omitted conditional check does not establish a passing execution」及测试前置断言纪律。
- **代码与测试位置**：
  - `tests/product/verify_assisted_reading.py:1833-1847`（`set_progress_chapter`）：三次尝试为 `("medium","1.6"), ("16","1.6"), ("small","1.5")`，`para_text=""`。对照 `src/back/library.at:1301-1321` 的合法值域（`font_size` 必须 `small|medium|large`，`line_height` 必须 `compact|comfy`），**三次的 `line_height` 全部非法**（且 `"16"` 的 font_size 非法）；此外 `para_text=""` 不满足段锚要求（`library_put_reading` 要求等于当前段原文，本轮实测传错时报 `paragraph anchor mismatch live=[第一章 溪口]`）。函数 fallback 注释写着「progress record absent -> `progress_ch_of` returns 0」，等于主动接受写入失败。
  - `case_v04a` 的返回字典（`verify_assisted_reading.py:1897` 附近）只把 `prog` 放进 `details.progress_write`，**没有任何 `assert_true(prog.get("ok"))` 或回读 `chapter_number==1` 断言**。
  - `src/back/reading_query.at:88-112`（`effective_max_chapter`）：先取 `pch = progress_ch_of(book_id)`；仅当 `pch > 0` 时才执行 `mx = min(mx, pch)`；`scope_token` 只用于把 `mx` 改为 `tmax`，对 `pch=0` 的 `current_chapter` 不做确认校验。`progress_ch_of`（`:23-41`）在 `get_reading_json` 为空或 schema 不符时返回 `0`。
- **证据 1（正式测试前置失败）**：work 固化 `formal/vue/leaves/V-04a/receipt.json`、`formal/vm/leaves/V-04a/receipt.json` 以及本轮 reviewer 亲跑 `full-vue`/`full-vm` 的 `V-04a` 回执中，**四处全部是**：
  `progress_write: {"ok": false, "readback_present": false}`。
  也就是说，`V-04a` 的未读章拦截断言实际只验证了「调用方自己传 `current_chapter:1` 时只搜第 1 章」，从未验证「用户进度在第 1 章、传更大 `current_chapter` 时后端按进度夹紧」；扩范围令牌路径虽单独测过，但默认进度门是测试假设出来的。
- **证据 2（reviewer 对照探针，`run4`/`run5`/`run6` 三个隔离上下文）**：
  - **无有效进度记录时**（`pch=0`）：直接调 `/api/reader/assist/query` 传 `{"book_id":bid,"source_hash":bsh,"query":"青玉简","current_chapter":3}`（无 `scope_token`、`青玉简` 为第 3 章独有词），实际返回 `ok:true, has_evidence:true, max_chapter:3, chapters_searched:[1,2,3], citation_count:2, can_expand_scope:false`——**不触发 `scope_confirm_required`，不提示扩范围（`can_expand_scope:false`），直接给出第 3 章 2 条引文**。而 `/query` 整个函数体中根本没有 `scope_confirm_required` 分支（`scope_confirm_required` 只出现在 `query_scope_expand` 未传 `confirm=1` 时，`reading_query.at:51`）。
  - **写入真实合法第 1 章进度后（正对照，`run6`）**：用合法枚举 `font_size:"medium", line_height:"comfy", paragraph_index:0, para_text:"第一章 溪口"` POST `/api/library/progress` 成功（回执 `write_ok:true`、`readback_ch:1`），随后同样传 `current_chapter:3`、无 `scope_token` 查 `青玉简`，后端正确夹紧返回 `max_chapter:1, chapters_searched:[1], has_evidence:false, citation_count:0, can_expand_scope:true`。**这证明后端 `pch` 夹紧逻辑本身是好的，只是 `V-04a` 从未把它跑到，而 `pch=0` 的回退是开着的。**
- **最小后续检查**：
  1. 修正 `set_progress_chapter` 用合法枚举和真实段锚（或合法 locator v2 进度写入口）写入第 1 章进度，并在 `V-04a` 开头硬断言 `prog.ok is True` 与 `GET /api/library/progress` 回读 `chapter_number==1`；
  2. 在 `V-04a` 内显式加负向断言：已存进度=1 时传 `current_chapter=3`（不带 `scope_token`）仍 `max_chapter==1`、检索仅 `[1]`、无后章引文，并保留有/无有效进度两种前置的记录；
  3. 对 `pch=0`（无有效阅读进度记录）的口径做决定：为防止未经确认绕过 `expand_scope`，默认不得仅因请求传 `current_chapter=N` 就检索未确认的后章（如无进度默认按第 1 章或保守上限处理），或在 SD-01/Plan 冻结表明确说明该回退的信任模型并经修订确认；修改后同步 `V-04a/V-04d` 并保持外层 ≤10s。

### F-05（测试纪律 / 阻断记录）：reviewer 完整 `vm` 批 `V-06d` 单叶外层 `10.3499s > 10.000s`

- **严重度 / 规则依据**：Medium（测试纪律计时门）。`test-discipline.md` 明确：「Review must return needs_fix, not pass or a nonblocking suggestion, for a new case exceeding 10 seconds……A repair must provide current valid evidence while retaining the first result.」`V-06d` 是 017 新增正式叶，必须按 ≤10s 门处理。
- **来源/命令/基线**：`vm`（桌面 AV WebView2）profile，官方预构建 `a01-delivery.json`，当前工作树脚本 sha `ecdf95aa…`、harness sha `0682d4ec…`、二进制 sha `a783998d…`。本轮 reviewer 完整统一批命令：
  `python -B tests/product/verify_assisted_reading.py --profile vm --inputs D:/autostack/plan-artifacts/reader-017/build/a01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-017/review-r1/full-vm`
  （批前 `wait_build_idle` `resource_wait_s=26.512s`，`occupancy_at_start.count=2`）。
- **期望 vs 实际**：
  - 期望：每叶 `outer_wall_s <= 10.000s`，统一 `summary.json` `status=PASS`、exit 0。
  - 实际：`V-06d` 回执 `status=PASS, error=""`、功能断言全过、`cleanup_errors=[]`，但外层计时 **`10.3499s`**（`prep_s=0.6460`, `child_body_s=8.3308`, `cleanup_s=0.2941`，三阶段和 `9.2709s`，其余约 `1.079s` 为子进程 Python 启动、`h.Inputs` 资产哈希校验与回执读写开销）。收集器 `evaluate_receipts` 因此把 `V-06d` 判 `FAIL`、`detail="outer_wall 10.3499 > 10.0s"`，`V-06` 父组 FAIL，整批 `summary.status=FAIL`、`exit_code=1`，`total_outer_wall_s=178.24s`（max outer 即该 10.3499s；次高 `V-07b` 9.1388s、`V-02f` 9.0616s，整批墙钟与均值也高于 work 正式 vm 批的 164.636s / max 7.9684s）。
- **后续对照与保留口径（不撤销首跑）**：统一批结束、未并行跑其他 reviewer 负载后，做独立目录 3 叶部分统一重测（`--case V-06d V-02f V-07b`）：
  - 批前 `resource_wait_s=47.072s`（等外部 cargo 清零）；3 叶外层分别 `V-06d` **`7.9884s`**（prep 0.150 / body 6.5710 / cleanup 0.2314）、`V-02f` **`8.7552s`**、`V-07b` **`7.0236s`**，全部收集 PASS ≤10s；`runner_wall_s=23.772s`，reviewer 包整次 runner 外层 `71.552s`（CLI exit 3 仅因 partial 未选父组 NOT_RUN）。产物在 `review-r1/retime-vm-partial/`。
  - 对比表明首跑超线主要是外部并发负载抬高 `body`（8.3308s vs 重测 6.5710s）所致，且 work 正式 vm 批同叶仅 7.5670s。但按测试纪律，本轮 reviewer 全量首跑已实际观测到 017 新叶 >10s，**`10.3499s` 必须原值记入报告/Plan §9 历史，不得被 7.9884s 覆盖或写成「从未超线」**；work 修复 F-01～F-04 重新预构建（若后端/前端资产改动）后，必须在机器负载受控下跑新的**完整 36 叶 `vm`（及对应 `vue`）统一批**，达到 36/36 PASS 且全部 `outer_wall_s <= 10.000s` 后交独立复审。

### 非单独阻断的发现与观察项（F-06、N-01～N-04）

- **F-06（Low/Medium，非单独阻断；建议随 F-02/F-03 同轮修）——本地授权/范围令牌 JSON 文件损坏时 HTTP 连接直接无响应断开**：
  - 位置：`src/back/assist_settings.at:355-362` 在检查 `.sha` 之前且无 `try` 保护地读 `gobj.provider` / `gobj.request_sha256` / `gobj.text_kind`（`.sha` 真正在 sidecar `grant_consume` 里 `engine.rs:491-495` 才核对）；`src/back/reading_query.at:98-103` 对 `scope_token` 拼路径 `scope_token + ".json"`（未校验 `sg-`+hex 格式，存在路径拼接面），随后 `t.book_id`、`t.max_chapter_allowed` 也在 `try` 外直取。
  - 精确复演：在隔离上下文用 `/consent/once` 正常签出 `grant_id` 后把 `<data>/assist-grants/<gid>.json` 覆写为 `"{not-valid-json"`，以 `/lookup`（`query:"brook", only_provider:"free_dict_api", grant_provider:"free_dict_api", grant_id:<gid>`）请求；另写 `<data>/assist-scope-grants/sg-corrupt1.json` = `"{broken-json"` 并以 `scope_token="sg-corrupt1"` 调 `/query`（`query:"林岚", current_chapter:1`）。
  - 实测（`probes/run1/probe-results.json`）：两者均 **`RemoteDisconnected: Remote end closed connection without response`**（分别耗时 4.85ms / 4.26ms），无任何 JSON 错误体；随后立刻请求 `/api/library/books` 返回 HTTP 200，证明后端进程本身未死（是当前请求连接异常断开）。
  - 违反/偏差：SD-01 §6 明确写 scope 文件「文件损坏/他书不匹配不生效」，SD-01 §9 写具名码以错误封装返回；此处损坏文件导致连接被丢弃，且 `.sha` 完整性核验在字段解析之后（未起到防篡改报错作用）。
  - 最小后续：令牌文件名先过格式白名单（`g-`/`sg-` + hex/uuid 字符集）；读取后先校验 `.sha` 再解析 JSON 字段，字段提取全部包 `try`，损坏 scope 令牌静默忽略（`pch`/默认进度上限照旧）或返回具名码而不掉连接；用上述两探针复测连接正常返回且后端 200。

- **N-01（非阻断，SD-01 文字与代码不符，须随规范发布前修正）**：
  - `docs/specs/reader/assisted-reading.md:24`（SD-01 §3）写「`mdict`（MDX/MDD 索引词条……支持 `Encrypted="1"` 与 `Encrypted="2"`……）」：
    - 代码 `src/back/reader_assist/engine.rs:1422-1430` 对 `encrypt & 1 != 0`（含 `Encrypted="1"`）一律返回 `__password_encrypted__` → `mdx_encrypted_password` 拒绝；`engine.rs:1461` 仅对 `encrypt == 2` 做 key-info 解扰。`Encrypted="1"` 并未被支持，是被具名拒绝（与 Plan §5 冻结表和报告 §7 只写 `Encrypted=2` 支持的口径一致）。应改为「支持 `Encrypted="0"` 与 `Encrypted="2"`，`Encrypted` bit 0 口令/记录块加密具名拒绝 `mdx_encrypted_password`」。
    - 全仓 `engine.rs`/`dictionaries.at` 大小写不敏感 grep `mdd` 为 **0 命中**，实现只处理 `.mdx` 主文件，未交付 `.mdd` 导入，SD-01 不应写「MDX/MDD」并列。
  - `engine.rs:288` sidecar `http_req` 原语把 `timeout_ms` clamp 到 **`500..30000`**（默认 8000），与 Plan §5 冻结表「timeout 1000..20000ms」字面范围不同；不过上层 `translation.at:75-76,183` 对配置 `mm_timeout_ms`/`co_timeout_ms` 强制 `1000..20000`（否则回默认/报错），正式翻译路径符合预算。建议 SD-01 说明「配置层 1000..20000，sidecar 原语兜底 500..30000」或在修订中统一字面。

- **N-02（非阻断，SD-01 数值笔误）**：`docs/specs/reader/assisted-reading.md:69` 写「`V-05b` 在语速 **70%** 下音频未自然结束前触发验证」，而 `tests/product/verify_assisted_reading.py:2142` 实测参数是 **`rate_x100: 60`**（即 60% / 0.6x，`sleep_seconds:1.0`）。实测语义（音频未结束即被定时器停播）正确且本轮双轨 PASS，只需把 SD-01 的「70%」改为「60%（`rate_x100:60`）」。

- **N-03（非阻断，固化元数据字段与报告措辞小遗漏）**：`docs/plans/evidence/017/evidence-meta.json` 的 `curated_screenshots` 中 `V-07a`/`V-07b` 共 4 项写着 `source_leaf_shot_sha256: null, sha_matches_leaf_record: null`，`docs/reports/reader-017.md` §10 末句又称「`details.shot.sha256` 对照」。原因只是提取器只读了 `details.shot.sha256`：本轮 reviewer 独立核查全部 20 张固化 PNG 文件 SHA 与 `evidence-meta.json` `sha256` 字段 **20/20 匹配**，且每张都能在对应叶回执的截图字段中找到——`V-07a/V-07b` 的哈希在 `details.shots[1].sha256`（`V-07a` 的 `shots` 共 3 张，`V-07b` 的 `shots` 共 2 张），`V-07c` 在 `details.shot_before.sha256`（`e9aca393…` / `abf5e5c9…` 均真实匹配）。截图本身来源真实无问题，只需在后续证据元数据生成/报告中把 `shot`/`shots[]`/`shot_before` 口径写准（不影响已固化 sha 字段本身的真实性）。

- **N-04（非阻断 UI 观感观察）**：查看固化 `vue-V-07a-v07a-1200-dark-drawer-vue.png`（`dark` 测试截图）可见内部阅读引擎表面已真实变为深色背景浅色正文，而阅读壳外层顶栏/左侧栏/右侧助读抽屉仍为浅色主题。SD-04 与测试断言写的是 `dark` 根类同步和 `engine_theme_dark`（回执中 `dark_class_added`/`engine_theme_dark` 均通过，SD-04 措辞没有超出其实测断言），故不判合同违约；但「暗色模式」用户体感下外层抽屉/顶栏未随正文一起转暗，建议 merge 记录为后续体验打磨观察项（017 不在本轮因此阻断）。

## 6. 合同差异与旧回归退役的专项裁定（逐条明确裁决）

### 6.1 `txt_range` vs `txt_para`、PDF/脚注/QA 引用与 Notes 来源范围

- **独立核实的基础事实**：
  - `src/back/jsonx.at:1413`（`valid_ann_locator`）确为 `if kv != "epub_range" && !ad_kind && !fmt_kind`（不含 `txt_range`/`txt_para`）；`src/back/library.at:3735-3750` `locator_verify_core` 首先过 `valid_locator_document` 再走 `locator_emit` 与后续分支，其 `spine_href_of`（`library.at:2728-2735`）走 `load_epub_meta`/`fmt_meta_href`。基线 `jsonx.at`、`library.at` 在本 Plan diff 中为 **0 改动**。因此，Plan §5 冻结表所写的 TXT `kind="txt_range"` 若原样走 `locator_emit`/`locator_verify_core`，在当前基线核心下确实无法通过——冻结表这一格在 T-00 写下时就与基线核心能力不匹配。
  - 实现 TXT 实际用 `kind="txt_para"`（`assist_common.at:275-290` 构造，含 `book_id, source_hash, chapter, occurrence, quote, before, after`），由 `ac_verify_locator`（`assist_common.at:294-352`）核验 `source_hash`（含内嵌 `tsh` 若提供）、`lprobe.quote == expect_quote`，并按 `occurrence` 调 `ac_window_at` 重算 `before/after` 逐字比对。查词 `assist_lookup_run` 返回 `source_verified:true`（`V-01a` `txt_verified:true, txt_loc_len:254`，双端正式与本轮亲跑均 PASS），而 `save_source_enabled` 因 `dictionaries.at:1111-1115` 额外要求 `locator_verify_core(bid,lj)==""` 而为 `false`。这套 `txt_para` 核验对「TXT 查词来源复核」本身是实质逐字核验，**能满足 V-01 对 TXT 段落比对后端重算锚点的功能要求**。
- **分项裁决**：
  1. **QA 引用 `kind="epub_range"` CFI（而非表中的 `assist_anchor`/`txt_range` 字面）——可接受且更强**：SD-01 §6 与 `reading_query.at:134-150` 显示 EPUB 问答引文实际用 `ac_build_anchor_json` 生成真实 `epub_range` CFI，每条返回前均过 `locator_verify_core == ""` 且 `locator.quote` 与候选逐字相等；`V-04b` 第 2 处 CFI `epubcfi(/6/2!/4/2/6[p2],/1:78,/1:120)` 与第 1 处 `/1:0,/1:42` 确实区分且点击跳回文本逐字匹配。Plan 表写 `assist_anchor` 的前提是「EPUB 无 CFI 文本锚」，交付用可过 `locator_verify_core` 的 CFI 是满足「每条引用过 `locator_verify_core == ""`」核验意图的增强实现，**不判违约**，只需在修订中把冻结表 `问答引用` 描述同步为 EPUB 用 `epub_range` CFI。
  2. **脚注临时查词合同——通过**：`V-01c` 双端正式与本轮亲跑均证明脚注弹窗挂 `data-footnote-popup`、临时查词 `locator_json=""` → `source_verified:false, save_source_enabled:false`，UI 禁用加生词/写笔记，后端对 `source_verified=0` 例句 `note-preview` 返回 `source_unverified`，符合 T-01「脚注无法反查时允许临时查词，禁用存来源」。但须与 F-03 的 `vocab_add` 默认 `sv=1` 漏洞一起封死绕过路径（目前 EPUB `lj=""` 即便被 `vocab_add` 存成 `sv=1`，`note-preview` EPUB 分支 `:811` 也会因 `locator_verify_core("")` 失败返回 `source_verify_failed` 而非 `source_unverified`，错误码口径也应统一）。
  3. **PDF 查词 `source_verified:true` + `save_source_enabled:false`（UI 禁用写来源）——查词可接受，但规范文字与后端分支需对齐**：`V-01d` 证明 PDF 选区经 `pdf_range("verify")` 复核后 `sv:"true"` 且 `se:"false"`，UI 提示临时查词禁用存来源，PDF 无文字层用旁栏。同时注意：后端 `vocab_add`（`vocabulary.at:246-249`）和 `note-preview`（`:800-806`）对非空且 `pdf_source_ok` 通过的 PDF `lj` 是**放行的**（`loc_param=lj` 交给 `note-save`），只有空 `lj` 才因 `pdf_source_ok` 为 false 失败。因此 SD-03/报告中「PDF 一律在 preview 因 `source_unverified` 被拒」的说法过宽，实际只是 UI 保存开关关闭 + 空定位拒绝。PDF 查词主链满足 AC-01/V-01；是否允许 PDF 非 canonical `locator` 进入 Notes 七键来源，必须与第 4 项一起明确合同边界。
  4. **TXT `txt_range` → `txt_para` 及 TXT/PDF UI 写来源关闭——不作为「文档说明即可放行的可接受边界」通过，必须走代码修复 + 合同修订/实现对齐**：
     - 理由一（skill 硬规则）：把 §5 冻结表承诺的 canonical `txt_range`（经 `locator_emit`/`locator_verify_core`）替换为自定义非 canonical `txt_para`，并关闭 TXT（及 UI 上 PDF）的 Notes 来源写入，是**对冻结表承诺的实质收窄/变更**。review skill 明确「Route a substantive change to the approved contract through revision before granting pass」，不能只在 SD-01/报告里登记差异就判 `pass`。
     - 理由二（代码层面尚不一致）：即使接受 TXT 查词用 `txt_para` 这一实现现实，F-03 已实测证明 TXT 的 Notes 路径处于「文档说关闭、API 却能把错配 `para_index:999` 写进 Notes 且回访立即失败」的矛盾状态，违反 AC-04 的可回访/来源真实性底线，必须 `needs_fix`。
     - 后续两条合法收口路径（二选一或组合）：
       - **路径 A（按计划冻结字面补齐实现）**：让 TXT 具备能过 canonical 定位器/核心核验或按冻结表 `para_ch/para_pi` 段锚且全链（查词核验、`vocab_add`、`note-preview`、`note-save`、`vocab_revisit`）一致可用的来源锚，并满足 Notes `locator`/`quote` 约束；或修改基线 `jsonx`/`locator_verify_core` 支持 TXT 文本定位（涉及共享核心，须额外评估影响面与回归）。
       - **路径 B（正式 Plan 修订确认新边界）**：由主代理/计划负责人走正式 Plan 修订，把 `txt_para` 限定为 TXT 查词/来源复核锚（UI 一键写 canonical 来源关闭的范围写清）、PDF Notes 写来源的精确认可边界、以及 QA `epub_range` CFI 明确写入 §5 冻结表，并通过正式修订 bump `plan_revision` 后重绑受影响验收证据。**在下一轮 `pass` 之前，该修订（若选路径 B）与 F-03 代码一致性修复二者缺一不可。** 若编排器将「保留 `txt_para` 并改写 §5 冻结定位器合同」单独归类，按 skill 属合同变更（`needs_replan`/Plan 修订范畴）；由于本轮另有可直接按现有 AC/不变量修复的代码缺陷，本评审整体裁决取 **`needs_fix`**，并在上面明确列出「修订未完成前不得 pass」的门槛。
- **T-00 冻结文本中其他同类「冻结表字面 vs 交付」差异（归入同一合同对齐/修订门，不隐瞒）**：
  - Plan §5 T-00 正文（`017-assisted-reading.md:111`）写 MDX「`1` LZO 以……自写的干净实现支持并用真实样本核对」，而实际代码对 `comp_type=1` 走 `__lzo_unsupported__` → `mdx_compress_unsupported` **具名拒绝**（`engine.rs:1807-1808`），SD-01 §3/§10、报告 §7/§11 与 `ownership.md` C05-004 均如实写了未支持/未做真实 LZO 样本正向验证（口径诚实，但与 Plan §5 那行字面相悖）。**必须经修订改掉该行冻结字面或实现真实 LZO 验证**。
  - Plan §5 T-00 正文（`:113`）写「另以本地 MediaWiki 兼容夹具验证解析器正负例」，而 SD-01 §10（`assisted-reading.md:99`）与 `ownership.md` `RDT-C05-002` 如实写**本批未跑本地 MediaWiki 夹具正向叶、未获 Wikipedia 在线成功**，reviewer 核实 `engine.rs:2931-2936` 的 `selftest` 确实只校验 RIPEMD-128 两组向量、测试脚本无 MediaWiki 夹具叶。此处实现/报告没有造假，但 Plan T-00 冻结叙述超前于实测；应在同一修订/对齐中把 T-00 该行改为「未跑本地夹具，适配器仅代码与 RIPEMD selftest，`RDT-C05-002` 保持需复验」或补齐对应实测叶。

### 6.2 旧 `verify_notebook_interop.py` Windows 退役处理——裁定为非阻断（附边界）

- **独立核实事实**：
  - 脚本未改（sha `aa971f74…` 与基线逐字一致），`evidence-meta.json` 与报告 §9 没把未执行项记成 PASS 或实测 SKIP；`N-01～N-05` 实测执行记录数为 **0**，明确标为未执行/阻断，历史 `vm` 轨 SKIP 规则仅以源码摘录形式存于 `evidence-meta.json` 供范围核对（reviewer 核对了该摘录确为脚本源码注释+`record(...,"SKIP",reason)` 原文，不是伪造回执）。
  - 关键细节：**该脚本的 `vue` 轨也在启动 VM 后端**——`verify_notebook_interop.py:180` 对 `vm` profile 执行 `auto run -r vm --server vm`，`:182` 对 `vue` profile 执行 `auto run --server=vm`（其后端 VM 渲染固定 `vm`）。因此它不是「只退役 `vm` 轨而 `vue` 轨本可跑」，而是两轨都撞上了工具链退役。
  - 本轮 reviewer 做了允许范围内的纯参数解析拒绝复验：`D:/autostack/auto-man/target/debug/auto.exe run -r vm --server vm -B 17991 -F 18291` → **exit code 2**，stderr `error: invalid value 'vm' for '--render <RENDER>': ace.ui/vm-retired: use -r av on Windows`（shell 含 auto.exe 启动总耗时 0.13s，纯 CLI 解析拒绝）。`D:/autostack/auto-man/docs/specs/cli/windows-run-renderers.md` 明文规定 `-r vm` 在参数解析阶段 exit 2 且**「禁止回退或隐式替换」**；`--server=vm` 在 Step 5/6 后因 `ace.backend/vm-retired` 拒绝的日志也固化在 `docs/plans/evidence/017/legacy-retired/`。离线 pnpm store（310 包、downloaded=0、rc=0）与早期 `WinError 267` 准备失误均已在 `evidence-meta.early_prep_notes` 坦白登记，未隐瞒失败过程。
- **裁定理由**：
  1. 在 Windows 当前工具链合同下，不改脚本而强行「让它跑通」只能走被仓库规范明令禁止的隐式回退/替换，或篡改脚本硬编码启动参数（`test-discipline` 与 legacy oracle 纪律都不允许 reviewer 默许改旧测试凑通过）。启动器退役是外部工具链环境事实，非 017 引入的回归。
  2. 016 已归档先例确实存在：`docs/plans/archived/016-document-formats.md:192` 记录 `verify_epub_product.py`/`test_reader_import_budget.py` 因体内 `auto run -r vm` 退役未原样运行，登记后以预构建组覆盖，016 r2 终审给了 `pass`（`reader-016-r2.md`）。
  3. 017 的 Notes 共享合同由 `V-06a/b/c/d` 用**真实预编译 Notes 服务**双端实证（含确认前 0 写、上游已提交后 503 歧义恢复、回执对账幂等、`source.quote` 仅原文、Notes 改文后回访、冷重启复习），覆盖 AC-04 核心；后端 `api.at` 对旧代码 **0 删除行**（仅新增助读路由），`library.at`/`jsonx.at` 未改；相邻表面由预构建 `verify_reading_preferences.py`（双端 28/28 PASS）与 `verify_document_formats.py`（见 §6.3）覆盖。
- **边界与必须保留的记录**：
  - 此裁定只豁免 **AC-04 / review 阶段** 不因退役启动器阻塞，**不等于 `verify_notebook_interop.py` 通过，也不等于 N-01～N-05 历史 SKIP 已实测**。报告与 Plan §9 必须继续把它们写为「未执行（Windows `auto run` vm 后端/渲染器退役阻断）」。
  - 归并 `AC-06` 时仍须如实携带这条未覆盖说明；若未来由工具链/018 负责人把该旧脚本移植到零构建 `rust`/`av` 预编译车道（作为新脚本/新目录而不改旧 oracle），那是独立的旧测试现代化工作，不应倒写成 017 已跑过 N-01～N-05。综合 V-06 + 纯增量 `api.at` + 预构建相邻回归，reviewer 裁定该退役处理**不单独阻塞本 Plan AC**（本轮 `needs_fix` 由 F-01～F-05 决定，而非由此项决定）。

### 6.3 016 `docfmt-vm` 两次 25/27 的非 PASS——裁定为非阻断的旧套件负载/瞬时计数抖动（留 AC-06 merge 复跑）

- **事实核对**：`verify_document_formats.py` 与 `reading015_harness.py` 相对基线 0 diff；两轮完整 `docfmt-vm` 与 `docfmt-vm-full2` 汇总、`lane-meta.json`、`lane.log` 均保留在 git，未删第一次失败。非 PASS 分布在两轮中不同（首轮 `F-05a`/`F-06c` 纯超 10s 但回执 PASS；次轮 `F-03f` 纯超 10s 回执 PASS、`F-02b` 一次 `page_requests_inflight:1` 而 `tracked_controllers:0, tracked_requests_inflight:0, disposed:true`）。
- **reviewer 本轮亲跑定向反证**：对两轮出现过的全部 **4 个不同非 PASS 叶**在 `vm` 预构建上独立单叶复跑了 **5 次（`F-02b` 跑 2 次）**（§4.3 B 表），结果 **5/5 回执 PASS、rc=0**，外层实测分别为 **7.1297s、7.0931s、8.4080s、7.1483s、6.9283s**（全部 <10s），且 `F-02b` 两次关闭释放状态均为 `page_requests_inflight:0, tracked_requests_inflight:0, tracked_controllers:0, disposed:true`。
- **代码归因核对**：`page_requests_inflight` 来自 016 `format-adapter-016.js` / `engine-adapter.js` 的 `reqStats.pageInflight` 计数快照，而 017 **未修改 `format-adapter-016.js`**（本轮核实该文件与基线 `e2dd062` 0 diff，`manifest.json` 只是把基线滞后的 sha 同步为实际 sha）；`F-02b` 对应漫画表面关闭请求统计，与 017 助读模块无共享状态机。
- **裁定**：这 4 个非 PASS 均属旧 016 套件在外部并发负载下的外层耗时波动及一次性页请求计数瞬时快照，**非 017 代码引入的确定性回归，不阻塞 017 work/AC-01～04**。按 `test-discipline` 既有旧测试的长耗时按原样报告、不改旧阈值掩盖即可。`AC-06`（merge）仍须在合并树以合规预构建重新跑受影响共同入口并如实报告结果；若 merge 组合树上出现**稳定复现**的 `F-02b` 功能断言失败，应由 merge 路由处理，本轮定向复跑结果仅作为当前非阻断判定的证据。

### 6.4 其他平台/商业/未测边界与 `ownership.md` 核验——全部如实未冒称完整

- **`ownership.md` 算术与受控词核验（本轮脚本亲算）**：
  - 017 小节表格恰 **26 行** RDT 行、0 跨引（`跨引` 列全 `—`）。静态分类计数为：`部分实现` **18**、`需复验` **2**、`未见入口` **2**、`范围待定` **1**、`主操作已有` **3** —— 与汇总行 `| [017 智能辅助阅读](...) | 26 | 3 | 18 | 2 | 2 | 1 | 0 |` 各桶顺序完全一致（表头顺序：行数、主操作已有、部分实现、未见入口、需复验、范围待定、其中跨引）。
  - 汇总表 7 个计划行（015～021）前 7 个数值列逐项求和 = **`[257, 30, 91, 107, 24, 5, 15]`**，与「合计」行完全一致，分母仍为 **257**。
  - 具体标签核对：付费 Readest 音色 `RDT-C05-016` = `范围待定`；BYO TTS `RDT-C05-017` = `部分实现`（明确写正向云端合成未测）；Wikipedia/Wiktionary `C05-002` = `需复验`、移动系统词典 `C05-003` = `需复验`；Yomitan/.rdict `C05-005` = `未见入口`、词镜 `C05-008` = `未见入口`；DeepL/Google/Azure/Yandex `C05-009`、词形/网页模板/AI 语境/朗读/下载/跟读等缺口行均保留 `部分实现` 并写明未覆盖差距。**没有任何付费、平台未测或未正向验证条目被标为「主操作已有」或完整**；3 行 `主操作已有` 仅为 `C05-036` 发音替换、`C05-037` 跳过规则、`C05-038` 翻译配额提示，均有对应 `V-05c`/`V-03b`/`V-03c`/`V-02f` 证据。
  - 小链接状态（留 merge 更新，非本轮阻断）：`ownership.md:13` 与 `:110` 链接指向 `../../plans/017-assisted-reading.md`（非 archived 路径，计划归档后需按 016 先例改为 `plans/archived/...`）。
- **SD-01 §10 / 报告 §7 / §11 其他边界抽查**：
  - 5 类非首批容器 `dict_container_unsupported`：`V-02b` 正式与亲跑均验证容器名与拒绝码及 `registry_unchanged:true`；未伪装解析正文。
  - FreeDict 发音代理：`V-02d` 回执 `dict_audio_proxy` 实测 `allowlist_reject_status:404`（非 200 拒绝）、`cache_hit_status:200` 且 `cache_hit_bytes:1028`（本地缓存 MP3 200 服务）、`live_upstream_status:404, live_mp3:false`——与 SD-01 §3「只验了白名单、缓存命中与实时 404 状态，未冒称上游实时 MP3 200」完全吻合。注意 `api.dictionaryapi.dev` 词条 JSON 本身（`brook` 200 音标释义、虚构词 `not_found` 404）为真实外部成功，报告区分清楚。
  - `Encrypted="2"` Longman 真实样本：`V-02e` 实测 5587 词条目、`account for`/`put down` 正文长度 3409/10086，`eng-nld` 7714 条，四个样本 sha 本轮亲算匹配；`selftest` 只含 RIPEMD 向量一事 SD-01 与 `ownership` 均已写明（T-00 正文的超前措辞见 §6.1 修订门）。
  - BYO TTS（`V-05g` 只测 `download_capability_disabled` 能力门）、商业翻译未接入项、移动系统/后台/锁屏/车载平台项均如实标注未测。

## 7. 设计图册、实机截图成对与 AC / 任务映射

### 7.1 图册与截图核查（reviewer 本轮亲核）

- **图册索引与设计图文件**：`docs/design/reader-ui/index.html` 含 `"10-assist"`（:74）、`"25-assist-states"`（:138）、`"18-services"`（:145）条目；设计 PNG `docs/design/reader-ui/{10-assist,18-services,25-assist-states}.png` 均存在（本轮 sha256 分别为 `baa80165…`、`dc8b4988…`、`ba2dfb5e…`）。
- **图 25 来源披露诚实**：`docs/design/reader-ui/README.md:41` 与 `plan-prompts.json` 的 `"25-assist-states"` 键明确写明：因运行时未暴露内置 imagegen 工具，图 25 按 015 图 23 / 016 图 24 先例用 **HTML/CSS 固定原型稿经 Playwright Chromium 渲染（1536×1024，2×2 网格）**，**不是 AI 生图，也不冒充产品运行截图**。reviewer 用图像工具实际查看 `10-assist.png` 与 `25-assist-states.png`：确为 1536×1024 四格设计稿（含 brook/第三章/助读侧栏与脚注临时查词禁用、无匹配候选、单段重试+防剧透扩范围确认、朗读异常码、Notes 分栏预览/重试状态），与图注/提示词内容一致。
- **实机截图真实性抽查（ReadMediaFile 查看原件 + sha 计算）**：本轮实际打开并检查了 3 张以上固化运行截图（连同上面 2 张设计图共查看了 5 张图）：
  - `screenshots/vue-V-01b-v01b-epub-repeat2-lookup-vue.png`（1200×800，sha `4a47875c…`）：真实 Chromium 阅读页《溪口》正文、浮条「查词/翻译/朗读」按钮、右侧深色「查词结果」面板显示 `brook` 本地自制英汉词典甲释义、「出处已按原件复核 · 可存来源/写笔记」徽标及 5 个在线源 `network_disabled（未外发）` 失败卡与「重试此源」按钮——真实产品状态而非菜单摆拍。
  - `screenshots/vm-V-06d-v06d-ui-note-preview-before-confirm-vm.png`（1200×800，`bytes=120294`，sha256 `c580d9fc…`）：真实 WebView2 AV 阅读壳「智能助读」抽屉生词 tab、`brook` 闪卡、右侧「写入 Notes 预览（原文与词义/译文分栏）」框含 `【原文】`/`【词义/译文】`/`【参考译文】` 及「Notes 来源仅为上方原文」说明，底部状态「预览已生成……尚未写入 Notes」、`确认写入 Notes`/`重试写入`/`取消` 按钮可见——与 `V-06d` 预览未写 oracle 一致。
  - `screenshots/vue-V-07a-v07a-1200-dark-drawer-vue.png`（sha `63302902…`）：真实阅读壳抽屉打开态与内嵌暗色引擎页（外层壳浅色见 N-04）。另核对了 `V-07c` `shot_before` 截图 sha（`e9aca393…`/`abf5e5c9…`）与叶回执一致。
- **20 张固化截图 sha 全核**：`evidence-meta.json` `curated_screenshots` 共 **20 张**，文件全部存在、文件 SHA-256 与 meta `sha256` **20/20 相等**，且 **20/20** 都能在对应叶 `receipt.json` 的 `details.shot` / `details.shots[]` / `details.shot_before` 中找到同一 sha（`sha_matches_leaf_record:null` 只是提取脚本字段口径小遗漏，见 N-03）。图册配对与「真实截图非设计稿冒充」验收点**通过**。

### 7.2 AC-01～AC-06 映射（含 AC-05 review 裁决与 AC-06 merge 归属）

| AC | 阶段归属 | 代码/断言与本轮证据（亲跑与复用分开标注） | r1 判定 |
|---|---|---|---|
| AC-01（本地双词典和在线词典、百科成功与失败证据；平台分列） | work（V-01～02） | 本轮亲跑全量 `vue`/`vm` 中 **V-01（a～g）与 V-02（a～f）共 13 叶 × 2 端全部功能 PASS 且外层均 ≤10s**（`vue` V-01 max 4.1595 / V-02 max 4.2164s；`vm` V-01 max 7.7605 / V-02 max 9.0616s，重测 `V-02f` 8.7552s）；固化 work 证据同 26/26 PASS。真实 FreeDict/有道/百度百科成功与 404 失败、外部 `eng-nld`/Longman `Encrypted=2` 真实样本 sha 验证、5 类容器具名拒绝、Windows 系统词典拒绝均核实。但 F-01 表明 `authorize_request` 的 loopback 判定可被 userinfo/后缀主机绕过，`online_build` 的 wikipedia/wiktionary 还支持外部传入 `base_url`，同样走这套有缺陷的 `is_loopback_url` 门；TXT 来源 canonical 写范围与冻结表差异未收口。 | **HOLD（叶级主链 PASS，受 F-01 授权门缺陷与 §5 冻结来源边界修订门约束；随修复重验）** |
| AC-02（划词、双语、语境解释与问答可用，原文可核，未授权不外发） | work（V-03～04） | 本轮亲跑 V-03、V-04 叶在双端全收集 PASS（`vue` V-03 max 3.0577 / V-04 max 3.6179s；`vm` V-03 max 8.5402 / V-04 max 8.5178s）；`V-03b` 伪元素隔离与 CFI 不变、`V-04b` 引文 CFI 回跳与第 2 处区分、`V-04c` `context_not_granted`/`local_offline` 授权边界均核实。但 F-01 直接击穿「网络总开关关时非回环零外发」；F-02 使常规未授权 `use_llm=1` 问答返回坏 JSON；F-04 使正式 `V-04a` 进度限制前置失效且 `pch=0` 回退可无确认搜后章。 | **NEEDS_FIX** |
| AC-03（实际发声与跟随一致，换书/暂停/恢复/下载/停止可验，016 录音真实交接） | work（V-05） | 本轮亲跑 V-05（a～g）双端 **14/14 全 PASS 且均 ≤10s**（`vue` max 3.9668 / `vm` max 8.0497s）；WinRT 6 系统声音 RIFF/WAV、`<audio>` 真 `playing`/`currentTime`、冷重启 `last_spoken` 恢复、睡眠 `rate_x100:60` 定时、`NotAllowedError`→`audio_permission_denied` 与坏声音 `voice_unavailable` 零假播放、016 Range 流音轨交接与离线 `complete:true` 原子清单均核实。T-04 范围未发现阻断代码缺陷。 | **PASS（叶级实证充分；随整轮修复后按回归重验确认）** |
| AC-04（复习与显式写 Notes 可重开、可回访） | work（V-06） | `V-06a/b/c` 与 `V-06d` 的 EPUB 正常流程、真实 Notes + Relay 503 歧义对账幂等（`capture_posts_total:1`、上游恰 1 条、`source.quote` 纯净）、复习冷重启在原版与本轮亲跑（含 `vm` `V-06d` 子进程功能 PASS、重测外层 7.9884s）均通过。但 F-03 证明 TXT/未核验来源在 `/vocab/add` 默认 `source_verified=1` 下能把错误 `para_index` 写进真实 Notes 且新卡立即 `needs_relocate:true`，与「可回访、来源真实」直接冲突。 | **NEEDS_FIX**（另受 F-05 `V-06d` 计时纪律记录约束） |
| AC-05（review：独立上下文复演冻结提交，核查每项结果、范围差异与图册；不得把付费或平台未测标完整） | review（V-01～07） | 本轮由独立上下文 reviewer 在精确 `reviewed_commit=c0f3391b…` 完成：72 份固化回执/哈希/算术复核、`--self-test` 9/9、scratch 副本双轨 `--collect` exit 0、自跑完整双轨 36 叶各一批 + 3 叶部分重测 + 016 非 PASS 叶 4 叶 5 次定向复跑、6 组自写反例探针（其中 F-01～F-04/F-06 揭出实证问题）、图册/设计图来源/20 张截图 sha 与真机画面核查、`ownership.md` 26 行与 257 合计核算（未把付费/平台/未测标完整）。 | **REVIEW 已执行完毕，结论 `verdict: needs_fix`**（不满足给 `pass` 的条件；`T-07` 待修复后复审通过再勾） |
| AC-06（merge：合入组合复跑受影响用例，核对 SD-01～04、交付报告、导航与证据后归档） | merge | 尚未进入 merge。merge 前必须已有 r2 或后续轮次 `pass`（以及 §6.1 所需正式 Plan 修订/合同对齐闭合）。 | **PENDING（merge-owned，T-08/T-09）** |

### 7.3 任务 T-00～T-09 映射与完成计数

主检出权威 Plan 当前勾选状态：`T-00`～`T-06` 已勾 `[x]`（`work_tasks` 声明 **7/7**、`current_step: 7`、`total_steps: 10`），`T-07`～`T-09` 为 `[ ]`。

| 任务 | 声明/勾选 | reviewer 裁定与映射依据 |
|---|---|---|
| T-00（冻结参数、能力探针与统一预算冻结） | `[x]`（work 声明完成） | **重开**：冻结表字面与实现存在多处未正式修订的分歧（`txt_range`/`locator_verify_core`、TXT Notes `para` 段锚、QA 引用 kind 字面、LZO 自写实现+真实样本正验 vs 具名拒绝、MediaWiki 夹具正例测试 vs 未跑、`http_req` 1000..20000 vs 原语 500..30000）。须按 §6.1 走路径 A 补齐或路径 B 正式修订，同时 F-01 说明冻结的网络授权安全门实现未达标。 |
| T-01（`showSelBar`、脚注、PDF 选区与来源复核、改选撤销） | `[x]` | **暂保留完成**（`V-01a/b/c/d/e/f/g` 双端亲跑全 PASS ≤10s；脚注 T-01 合同过）。若 T-00 修订选择「让 TXT 走 canonical `locator_verify_core`/`txt_range`」则连带重开 T-01；若走路径 B 保留 `txt_para` 查词边界，则 T-01 代码无需为此重开。 |
| T-02（词典、词库、来源复核授权链） | `[x]` | **重开**（跨模块授权门 `assist_settings.at` 的 F-01 `is_loopback_url` 与预览 host 显示影响本地外查词/百科授权，`V-02c` 需补 spoof 向量；F-06 的 grant 文件读取顺序/`.sha` 先后也在授权模块）。 |
| T-03（翻译与本书问答） | `[x]` | **重开**（F-02 QA `finish_with_llm` 坏 JSON 与 `text_kind` 口径核对、F-04 `reading_query` `pch=0` 回退口径与 `V-04a` 进度写入夹具；F-01 也直接影响 `translation.at` 自定义端点外发门）。 |
| T-04（朗读、跟随、计时、016 交接与释放） | `[x]` | **保留完成**（`V-05a～g` 双端亲跑全 PASS ≤10s，无 T-04 代码阻断发现；仅 N-02 的 SD-01 70%→60% 文字修正）。 |
| T-05（`vocabulary.at`、复习、Notes 预览与 `fp_note_capture`） | `[x]` | **重开**（F-03 `vocab_add` `source_verified` 默认/信任、`para_pi` 不核验、`bfmt` 拼接、`vocab_revisit` 与 `note-preview` 对 TXT 锚处理不一致，且与 SD-03 声明矛盾）。 |
| T-06（双端冻结复跑、固化图文与准备 SD） | `[x]` | **重开**（代码修复后须重新显式预构建绑定新 sha；`V-04a` 前置断言补齐；正式/固化报告须如实保留本轮 reviewer `vm` `V-06d` 10.3499s 首跑与重测记录，并产出干净完整双轨全 ≤10s 证据；同步闭合 N-01～N-03 文字/元数据）。 |
| T-07（review） | `[ ]` | 本轮 r1 独立终审已执行并出具正式 Review，裁决 **`needs_fix`**；任务保持 `[ ]` 直至修复后独立复审通过。 |
| T-08 / T-09（merge） | `[ ]` | 未执行，merge 专属（AC-06）。 |

**任务计数重算**：当前实际保留完成的 work 任务为 `T-01`、`T-04` 共 **2/7**（重开 `T-00/T-02/T-03/T-05/T-06` 共 5 项；若 T-00 修订方案牵连 T-01 定位器实现，则 work 自行按实重算并写回 §9 回执）。`total_steps` 保持 **10**；`T-08`/`T-09` 仍计在 merge 两步内。

## 8. 冻结文档增量（SD-01～04、frontmatter）复核

| 项 | 核验结果 | 状态 |
|---|---|---|
| `new_spec_components: [docs/specs/reader/assisted-reading.md]`（SD-01） | 文件存在，首段第 3 行为 `状态：current-state · 2026-12-24 · 主责计划 [READER-017](...)`。抽查与代码一致的方面：`txt_para` 窗口核验/禁用 canonical 保存、PDF `pdf_range` verify + `save_source_enabled:false`、脚注临时查词、`is_loopback` 设计意图与令牌 sha 绑定/rename 消费、翻译缓存 sha/额度门/取消、CSS `::after` 双语隔离、QA `epub_range` CFI 引文核验与 `fp_note_*` 零写、WinRT WAV `<audio>` 播放与三态错误、EPUB `note-save` 先 `fp_note_receipt` 后 `fp_note_capture` 的幂等对账流程。发现的不一致：F-01 未覆盖的 URL host 误判（规范写的是正确目标，代码有漏洞）、F-03 使 §8「`source_verified=0`（含 PDF/TXT 未获 canonical 来源）一律拒 `source_unverified`」及 §10 第 6 点与后端 TXT 半开放路径不一致（须随 F-03 修复统一代码与文字）、N-01 `Encrypted="1"`/MDD/timeout 原语范围、N-02 70% 笔误。 | **待修复轮修正 N-01/N-02 并随 F-01/F-03 对齐** |
| SD-02 `docs/specs/reader/epub-engine-reading.md`（`supersedes`） | 增量节 `## READER-017 SD-02 助读选区、译文隔离、脚注与瞬时跟随`（:188 起）存在且含 `状态：current-state · 2026-12-24`；文件顶部原有 `状态：current-state` 行保留；正文关于 `data-assist-trans` 零新 DOM 属性伪元素、`txt_para` 边界、`data-footnote-popup` 临时查词、几何临时高亮 `[data-assist-hl]` 与 CFI 不变的描述与代码/测试一致（临时高亮是宿主层几何框而非 Foliate `Overlayer` key，SD-02 写法准确）。 | **一致（路径 B 若调整 TXT 边界需同步一行 TXT 描述）** |
| SD-03 `docs/specs/reader/notes-featurepack-host.md`（`supersedes`） | 增量节 `## READER-017 SD-03 ...`（:128 起）存在且含 `状态：current-state`；预览先行零写、分栏 `body` 与七键 `source.quote` 原文分离、持久 `operation_id`、先 `receipt` 后 `capture` 幂等对账在 EPUB `V-06b/d` 实证一致。但「`source_verified=0`（临时查词、脚注临时查词、PDF/TXT 未获 canonical 定位来源）的例句预览直接返回 `source_unverified`」对 TXT（及非空验证通过 PDF）描述不准确（F-03 实测 TXT `source_verified` 默认 1 后 preview 直接 `ok:true`）。 | **随 F-03 代码修复对齐文字** |
| SD-04 `docs/specs/reader/readest-interface-parity.md`（`supersedes`） | 增量节 `## READER-017 SD-04 ...` 与表格存在且含 `状态：current-state`；各选择器、设置四卡 id、禁止态、V-07 草稿保护/375 视口/会话撤销描述与测试及截图抽查一致；明确声明未与 Readest 参考端像素对齐、未做词镜/移动锁屏，未冒称全量对齐。 | **一致** |
| `supersedes_spec_components`（3 文件）与 `touched_goals` / `specs.json` | 3 个 supersede 路径均存在且顶部原状态行保留（`epub-engine-reading.md:3` current-state、`notes-featurepack-host.md:3` current-state、`readest-interface-parity.md:2` delivered 后接 015/017 增量节）。`touched_goals: []` 与 015/016 惯例一致。`specs.json` 在仓内不存在且 diff 0 写入（无 legacy `specs.json` 违规写入）。 | **结构合规** |
| 报告 `docs/reports/reader-017.md` 与链接 | §1～§12 结构齐，4 个实际 markdown 规范链接 `../specs/reader/*.md` 本轮核验均存在（第 161 行出现的 `../../plans/017-assisted-reading.md` 在反引号内联代码示例里，是引用 `ownership.md` 表格行原文，不是断链）。报告如实保留了 LZO/外部 404/Wikipedia 未在线成功/旧脚本退役未执行/016 两轮非 PASS 明细，未把模拟 loopback 当商业 LLM。待修复轮补充：本轮 reviewer 亲跑发现（F-01～F-05）、`V-06d` 10.3499s 首跑历史与 `V-04a` 进度写入曾失败的修正记录，并将 `:234` 附近的 review 占位节更新为 r1/r2 记录。 | **随修复更新** |
| Design / Roadmap / README / 导航发布 | 当前分支只改了 `docs/design/reader-ui/{README.md,index.html,plan-prompts.json,25-assist-states.png}` 等图册补齐项；`docs/roadmap-v0.6.md`（diff 未含主路线状态发布改动，主检出另有用户 WIP 须保护）、`docs/README.md`（当前 :22 仍写 `drafting · 0/9` 与 `plans/017-assisted-reading.md` 链接）的状态发布按 skill 与 Plan「仅在实际交付时更新对应设计、路线和逐行证据」归 **merge** 发布。 | **按规则留 merge（非本轮阻断）** |

## 9. 留交修复与 merge 的收尾门清单

### 9.1 进入下一轮独立复审（r2）之前的 gate（work + 主代理）

1. 修复 **F-01～F-04** 代码/测试问题，并建议同轮闭合 **F-06** 与 **N-01～N-03** 的规范/元数据文字；所有新增或修改后的永久测试叶均保证外层 `≤10.000s`（保留阶段计时与错误详情），不得通过拆断言或改阈值绕过。
2. 对 §6.1 所列 **T-00 冻结表/正文字面与实现分歧**（至少 `txt_range` vs `txt_para` 与 TXT/PDF Notes 写范围、LZO `comp_type=1`、MediaWiki 夹具测试状态、QA `epub_range` 引用 kind、`http_req` timeout 范围）作出明确选择：按原冻结字面补齐实现，或走正式 Plan 修订并 bump `plan_revision`（修订后新语义指纹/脚本/二进制 sha 必须重新绑定全部受影响证据；若 `plan_revision` 变为 2，r2 review 绑定 revision 2）。未完成该对齐前不得给最终 `pass`。
3. 重新走显式零日测内构建的预测试准备（若 `.at`/`engine.rs`/前端资产有改动则完整官方 `prepare_assisted_build.py` 或合规等效预构建并生成新 `delivery.json`，核 `source_fingerprint`、快照与工作树 `src` 一致、二进制与 `assist-engine-017.js` 新 sha）；保留旧 `a01` 证据和本轮 reviewer `V-06d=10.3499s` 首跑记录。
4. 在重新核查机器占用（含他方 `cargo`/`rustc`/`nextest` 测试进程）后，跑完整 36 叶统一 `vue` 和 `vm` 各至少一批（无 `--case` 筛选），要求 **36/36 PASS、7 父组全 PASS、not_run=0、`V-06d` 及全部叶 `outer_wall_s ≤ 10.000s`、exit 0**，并附新增反例回归叶（覆盖 F-01 spoof URL 矩阵、F-02 未授权/失败 `use_llm` JSON 解析、F-03 伪造/默认 `source_verified` 与 `para_pi` 核验、F-04 真实进度写入断言与负向越界查询）的实测外层秒数。
5. 更新 SD-01～04、报告、`evidence-meta.json`（顺手修正 `V-07a/b` 的 leaf sha 对照字段）并在工作树提交修复，再交独立上下文做 `review_scope: final` 复审。

### 9.2 留交 merge（T-08/T-09，AC-06）的收尾门

1. **合并与组合复验**：在合入 `main` 的合并树上以合规零日测体内构建的预构建方式复跑受影响共同入口（017 正式 36 叶双轨、015 `verify_reading_preferences.py --inputs`、016 受影响预构建组，包括合并树若有需要处理的 `docfmt-vm` 用例），核对回执四重 sha 绑定与耗时如实入账；旧 `verify_notebook_interop.py` 的 N-01～N-05 未执行原因按 §6.2 原样在合并/交付报告中保留，绝不写成 PASS 或实测 SKIP。
2. **canonical_verified 与规范一致性核对**：合并前确认所有 SD-01～04 增量与最终实现一致（含 `txt_para`/PDF/QA `epub_range` 与 Notes 来源范围、LZO、MediaWiki、Encrypted 支持口径、语速 60% 等本轮点名项），核对 canonical spec 校验/状态行（`canonical_verified` 或仓内对应规范检查流程）通过；确认没有残留指向错误 locator kind 或过度声称的句子。
3. **归档链接与导航发布（保留用户 WIP）**：
   - 归档 Plan 至 `docs/plans/archived/017-assisted-reading.md` 后，同步更新所有当前指向 `plans/017-assisted-reading.md` 的真实链接为 `plans/archived/...`（及各自的相对层级），本轮点名的具体位置包括：
     - `docs/README.md:22`（并把 `drafting · 0/9` 更新为交付后实际状态/任务数，最小补丁）；
     - `docs/roadmap-v0.6.md:50`（**主检出该文件存在用户未提交 WIP，merge 只能最小补丁改 017 行链接/状态，严禁覆盖或整文件重写用户改动**）；
     - `docs/research/readest/ownership.md:13` 与 `:110`（017 标题链接）、以及如计划在归档后跨计划引用需检查的其它计划行；
     - `docs/design/reader-ui/README.md:15,24,25` 的 `[READER-017](../../plans/017-assisted-reading.md)` 链接（图片/图册 `10-assist`/`18-services`/`25-assist-states` 锚点本身保持有效）；
     - SD-01～04 中 4 处指向 `../../plans/017-assisted-reading.md` 的 `../../plans/` 链接（`assisted-reading.md:3`、`epub-engine-reading.md:191`、`notes-featurepack-host.md:130`、`readest-interface-parity.md:142` 等）改为 `../../plans/archived/017-assisted-reading.md`；
     - `docs/reports/reader-017.md` 头部/正文计划链接（若有相对链接，指向归档路径）及报告「独立终审与合并归档记录」一节。
4. **证据留存政策**：固化双轨正式证据、`summary-run.json`/回执/sha 元数据、固化截图（当前 20 张或更新后的对应集）、报告 §5 逐叶表，以及**历史首跑/慢批/失败尝试记录**（包括本轮 reviewer `V-06d` 10.3499s 与 work 旧 `docfmt-vm` 两轮记录）按留存规则保留在 git 或具名归档路径；不得为「看起来全绿」删除历史超线记录。scratch 大目录（含预构建副本与浏览器临时 profile）与 reviewer scratch `D:/autostack/plan-artifacts/reader-017/review-r1/` 可按留存策略清理临时运行子目录、保留具名证据索引。
5. **工作树与 scratch 清理保护**：确认 Plan 已归档、Review 与交付报告已独立提交、无未提交实现残留后，在跑 `wt-guard.ps1`（确认无 reparse point/越界链接）与主代理归档检查通过的前提下清理 `D:/autostack/.wt/reader-017/auto-reader` 工作树与分支引用（按流程）及不再需要的临时 scratch，并在 Plan §9 / merge 报告如实登记清理结果、保留路径与任何未清理残留。不得触碰其他 agent 的进程或工作目录。

## 10. 提交与基线完整性核验

- 本文件写入前：`git rev-parse HEAD` = **`c0f3391b820e27dbd32f75705c1dc487ef927ede`**，`git status --porcelain` 为空，`git diff --stat` 为空，`wt-guard` 无 reparse point，工作树 `src` 与官方 `a01` 快照 `src` 0 差异。
- 本 Review 由 reviewer 只创建 **`docs/reviews/reader-017-r1.md`** 这一个工作树文件（reviewer 未执行 `git add`/`git commit`）。按编排器要求，本文件应作为 `reviewed_commit` 之上的**独立纯文档提交**入库，`reviewed_commit` 固定为 `c0f3391b820e27dbd32f75705c1dc487ef927ede` 不变；`docs/reviews/reader-016-r2.md` 及历史 Review 均未修改。
- 本文件落盘后的最终 `git status --porcelain` 与 `git rev-parse HEAD` 核验结果将在 reviewer 最终交接回复中给出（确认只列出 `?? docs/reviews/reader-017-r1.md` 且 HEAD 未变）。
