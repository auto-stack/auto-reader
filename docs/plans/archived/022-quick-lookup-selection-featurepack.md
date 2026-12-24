---
plan_id: READER-022
status: archived
delivered: true
delivery_commit: 81d737188905710d6445bc21952708c63518090e
feature_name: Reader 选区系统级快查接入（消费 FeaturePack）
author: [Kimi]
created_at: 2026-12-24
updated_at: 2026-12-24
plan_revision: 1
current_step: 4
total_steps: 4
base_branch: main
base_commit: 242e97b
depends_on: []
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# READER-022 · Reader 选区系统级快查接入（消费 FeaturePack）

跨仓消费计划。主导计划与验收合同在 AutoOS：[`auto-os/docs/plans/archived/087-system-quick-lookup-featurepack.md`](../../../../auto-os/docs/plans/archived/087-system-quick-lookup-featurepack.md)（兄弟检出相对路径，主仓位于 `D:/autostack/auto-os/docs/plans/archived/087-system-quick-lookup-featurepack.md`）。上游服务接口契约为 `quick-lookup.fpack/1`（`auto-lookup` 仓 PLAN-001 已交付，`dd30e84`）。

## 1. 目标与范围

- 在 Reader 正式阅读表面提供三类只读选区快查入口：选区浮条「快查」菜单、单字/极短选区独立快查气泡、快捷键 `Ctrl+Shift+L`。
- 选区正文经 Reader 后端 `POST /api/ql/open` 与临时文件 `<state_dir>/ql-in/<req_id>.txt` 交给 `ql-broker open --caller auto-reader`（读取即删），正文绝不上 argv、绝不写入日志；凭据由 broker 从安装 policy 自取，Reader 后端与页面均不持有 `cred`。
- 外层空白选区零请求直接拒绝；`req_id` 限 1..=64 位 `[A-Za-z0-9_-]`；正文 UTF-8 ≤512B。
- 不改动 `pac.at` 的 `daemon: "015-notes"` 与既有 Notes 代理链；保持本地选区 locator 录入、标注与 Notes 捕获行为不变。
- 双轨覆盖：Vue 轨（Vite 预构建 `StaticUI` 阅读页）与 VM 后继原生 AV 轨（WebView2 `native-host.html` doc-surface，AV CDP 驱动；`auto run -r vm` 已退役，输出 `ace.ui/vm-retired`）。Notes 选区捕获走既有 `locator_select → /api/reader/locator → /api/fp/note/capture` 真实链路。

## 2. 接线清单

- `pac.at`：`rust_sidecar.modules` 追加 `ql_bridge:src/back/ql_bridge/engine.rs`（纯 `std`+`serde_json`，零新增外部 crate）。
- `src/back/ql_bridge/engine.rs` / `mod.at`：写 `<state_dir>/ql-in/<req_id>.txt`，detached 启动 `ql-broker open`（`CREATE_NO_WINDOW`、stdio null），返回 `{ok, err_code, req_id}`。
- `src/back/api.at`：`use ql_bridge: ql_bridge_open`，新增 `POST /api/ql/open`（`ql_open(text, req_id, origin_hwnd, source, t0_ms)`）。
- `src/assets/engine-assets/engine-adapter.js` 与 `manifest.json`：`sbEnsure` 浮条增加 `data-sb-act="lookup"`；单字/`mapped.skip` 或 `!mapped.ok` 选区显示 `[data-ql-bubble]` 快查气泡；`window` 与各 section `doc` 挂 `Ctrl+Shift+L` 守卫（输入框/contenteditable/IME 组合/重复键/Alt/Meta 不触发）；`window.__readerLookup` 暴露非秘密 `lastResult`/`inflight` 供测试观测。
- 验证脚本：`tests/product/verify_quick_lookup.py`（预测试构建 `prepare_reading_build.py` 产物 + `Inputs` sha 自检；测试体零编译；逐例计时 ≤10.000s）。

## 3. 任务与回执

- [x] T-01 Reader 后端 `/api/ql/open` 与 sidecar `ql_bridge` 落地
- [x] T-02 前端浮条、单字气泡与 `Ctrl+Shift+L` 接线并同步 `manifest.json`
- [x] T-03 预测试构建 `ql02` 与自动化验证全绿（含 Notes 选区回归）
- [x] T-04 独立复审并随 AutoOS PLAN-087 落回 `main`、更新 AutoOS `apps/auto-reader` gitlink

stage: work · plan_id: READER-022 · plan_revision: r1 · status: executing · outcome: T-01/T-02/T-03 pass (5/5 cases, all <=10s) · branch: codex/plan-087-reader · commit: (本提交) · evidence: AutoOS docs/plans/evidence/087/t05-reader-verification.json (两次独立运行单例秒数分别 [0.417/0.382/2.095/1.224/0.562] 与 [0.354/0.473/2.184/1.254/0.572]（`MIX_LINE` 含 `𠮷` 生僻字终版样本与含 accept 非阻塞修复的 broker）；预测试构建 prepare_reading_build.py ql02 显式完成 gen-vue 202.212s / cargo-dev 22.099s / vite-dev 17.640s / av-all-routes 136.166s，manifest 同步修复 f1f3baa 历史漂移的 format-adapter-016.js 与 reader-focus.js 哈希) · next: 真实宿主联合复验后落回 main 并更新 AutoOS gitlink

## 归档交付记录（READER-022）

- **状态**：`status: archived`、`delivered: true`；代码在 `main` 的合入提交为 `81d737188905710d6445bc21952708c63518090e`（分支 rebase 到当时 `main` `8c6a351` 后 `--ff-only` 合入）。
- **独立复审**：随主导计划 AutoOS `PLAN-087` 完成独立只读终审 **`final pass`（0 阻断）**，覆盖本分支 Reader 后端、前端与测试代码、SD-01 一致性与测试纪律（复审与复跑明细见 AutoOS `docs/reviews/plan-087-review.md`）。
- **落地复验（rebase 后合并代码重新构建）**：rebase 到 `main`（含 `READER-017` 助读改动）后与 `assist` 模块/sidecar/浮条按钮/`api.at` 并集合并并用官方 `sync_manifest_hashes` 同步清单；显式预测试构建 `prepare_assisted_build.py --name ql03`（dev 增量）后运行 `tests/product/verify_quick_lookup.py` 5/5 全绿且均 ≤10s（单例 `0.3718s / 0.4158s / 2.3477s / 1.1103s / 0.5226s`）。证据存档 AutoOS `docs/plans/evidence/087/t05-reader-rebased-verification.json`；`inputs_sha_verified` 与 `manifest.json` 资产哈希检查均通过。
- **Notes 与范围边界**：`daemon: "015-notes"` 与 Notes 选区批注/捕获链保持不变；快查后端 `caller` 固定 `auto-reader`、凭据不进后端/页面、空白与非法 `req_id` 零写盘零 spawn。
- **关联报告与复审**：Reader 侧交付说明见 `docs/reports/reader-022.md`；AutoOS 主导计划归档与报告位于 `docs/plans/archived/087-system-quick-lookup-featurepack.md`、`docs/reports/plan-087.md`。
