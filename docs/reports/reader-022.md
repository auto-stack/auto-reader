# [READER-022] 交付报告 · 系统快查选区入口消费桥（随 AutoOS PLAN-087）

- **归档计划**：[022-quick-lookup-selection-featurepack.md](../plans/archived/022-quick-lookup-selection-featurepack.md)（`READER-022` r1，`status: archived`）
- **跨仓主导计划与终审**：AutoOS `docs/plans/archived/087-system-quick-lookup-featurepack.md`（`PLAN-087` r2），独立终审 `docs/reviews/plan-087-review.md`（`review_scope: final`，结论 **`final pass`**，0 阻断）；交付报告 `docs/reports/plan-087.md`
- **交付代码提交（Reader `main`）**：`81d737188905710d6445bc21952708c63518090e`（rebase 自原 `8b6afb8`/`123a3fc` 到 `main@8c6a351` 后 `--ff-only`）
- **交付日期**：2026-12-24

## 1. 实际交付范围

- 后端 `POST /api/ql/open`（`src/back/api.at` 的 `ql_open`）与 `rust_sidecar` `ql_bridge`（`src/back/ql_bridge/engine.rs` + `mod.at`）：`caller` 固定 `auto-reader`，正文经 `<state_dir>/ql-in/<req_id>.txt` 临时文件传 `ql-broker open`（正文不上 argv、凭据不经后端或页面），空白/`req_id`/512B 守卫零写盘零 spawn。
- 前端 `src/assets/engine-assets/engine-adapter.js`：浮条 `data-sb-act="lookup"`「快查」按钮（与 `main` 上 `READER-017` 的 `assist_lookup`「查词」、`assist_translate`、`assist_read` 按钮并存，点击分流互不干扰）、单字 `[data-ql-bubble]` 气泡、`Ctrl+Shift+L` 守卫与外层空白零网络拒绝；`manifest.json` 经官方 `sync_manifest_hashes` 同步并逐项校验一致；`pac.at` `rust_sidecar` `modules` 同时保留 `reader_assist` 与 `ql_bridge`，`deps` 保留 `main` 完整依赖集，`daemon: "015-notes"` 不变。

## 2. 验证结果（含 rebase 后合并代码复验）

- 显式预测试构建（无测试体内编译）：合并分支上 `prepare_assisted_build.py --name ql03`（dev 增量构建与 Vite/AV 资产准备）生成 `ql03-delivery.json`（构建分项耗时记录在该 delivery 的 `timings_seconds`）。
- 用例结果：在合并 `READER-017` 后的代码上运行 `tests/product/verify_quick_lookup.py` **5/5 pass**（`all_passed_with_time_gate=true`，`test_body_compiles=false`），逐例秒数（含 setup/清理）：`[0.3718, 0.4158, 2.3477, 1.1103, 0.5226]`，全部 ≤10s。机读证据归档于 AutoOS `docs/plans/evidence/087/t05-reader-rebased-verification.json`。
- 跨宿主联合证据：AutoOS `docs/plans/evidence/087/t06-joint-live-verification.json`（5/5，Notepad TSF 与 Reader 真实书页快捷键共享同一面板 `hwnd`、同一服务 PID 与同源释义/出处/版本）。

## 3. 剩余说明

- 本仓 `main` 主检出原有的用户未提交 WIP（`src/back/api.at` 的 `use shelves` 导入及设计文档改动等）已通过路径级 `git stash push -- src/back/api.at` + `git stash pop` 保护恢复，并逐行断言原新增行零丢失、无冲突标记；本次归档/报告提交仅路径级 `git add` 相关文档文件。
