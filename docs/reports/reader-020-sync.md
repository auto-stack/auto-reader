# READER-020 交付报告 · 跨设备同步与开放生态（r3 复审冻结版）

日期：2026-12-26  
工作树：`D:/autostack/.wt/reader-020/auto-reader`（分支 `codex/reader-020-dev`）  
状态：`reader-020-r1` 全部 6 `MAJOR` + 6 `MINOR` 与 `reader-020-r2` 全部剩余项（`N-1`～`N-6`、`M-2`、`m-5`）已修复，完成全量重建与 4 套终版门禁验证（全部通过），冻结待 `reviewer-020-r3` 复审（AC-06）。

## 1. 构建与输入指纹（无新增 Cargo 依赖）

所有新增 Rust 能力仅使用 `Cargo.lock` 既有依赖，零新增 crate（`Cargo.lock` SHA-256 与 r1/r2 完全一致）。

| 制品 | 路径 / 说明 | SHA-256 |
|---|---|---|
| Delivery Manifest | `D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json` | `f60ddd2c4eb57f59b4d9e2ffae6e4e8659cbb4f6f4946a302189046a4bc960aa` |
| Reader Backend Binary | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-0972ab47-back.exe` | `841118c1de24b3387263f4a8587ab34dc588fe737ffcc44e1fd592c115dc4871` |
| `source_fingerprint` | `s01` snapshot | `36948f996916bd9e09a2f60aec127ad71ac859ff681fc5b9c6785b19a12ebe4b` |
| `assist_engine_sha` (manifest 字段) | `s01-delivery.json` 中固定模板元数据字段（来自 prepare 模板） | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` |
| `src/back/reader_assist/engine.rs` (磁盘实际 SHA) | 工作树实际源码字节 SHA-256 | `fac6e46d783aa07b08fa41eb2ea9abb3b3d1bc46a3d1805356c6b3ae9f74e125` |
| `engine_manifest` | `D:/autostack/plan-artifacts/reader-020/build/ws/s01/src/assets/engine-assets/manifest.json` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` |
| UI bundle | `D:/autostack/plan-artifacts/reader-020/build/ui-s01.json` | `3532277d01fff343099fcf9503ffd76f63a724f0f2fb6ae98672a5dab780c7de` |
| AV routes | `D:/autostack/plan-artifacts/reader-020/build/s01-av-all/av-routes-v1.json` | `acc74d85122b655d35b5d88f47da6cdf10f0bf0f8bd78c5721eb6008e880bd1d` |
| `Cargo.lock` | `D:/autostack/plan-artifacts/reader-020/build/ws/s01/rust-workspace/Cargo.lock` | `60954a66c15968fc206f3248ff260e4cd9267f514fa31acab3ca345839eeae1c` |

终版全量重建耗时（4 阶段均 `rc=0`）：`gen-vue: 709.160s`、`cargo-dev: 7.437s`、`vite-dev: 31.567s`、`av-all-routes: 642.588s`。

## 2. r2 → r3 复审修复摘要

| r2 编号 | 等级 | 修复落点与措施 | 验证 |
|---|---|---|---|
| **N-1 / M-2** | MAJOR | `sync_wire.at` 新增 `ann-map.json`（`sync_ann_map_get`/`set`/`purge_target`）；`engine.rs` `annotation` 白名单增加 `"locator"`；`sync_objects.at` 拉取批注前查重 `local_ids` + `sync_ann_map_get`，创建后记录远端→本地 ID 映射，正确解析 `ma.style.kind`/`ma.style.color`（兼容字符串回退）并透传 `locator_json` | `V-03` 在 4 次连续拉取后断言 `SYNCED_ANN_FROM_A` **精确计数 `== 1`** |
| **N-2** | MAJOR | `sync_objects.at` 推送禁用 `stats`/`opds`/`notes_map` 时保留净化后的 `old_idx.*`（不抹零）；推送与拉取均将 `progress`/`annotations` 与 `books` 解耦（`want_books \|\| want_prog \|\| want_anns` / `replica_map` 查找） | `V-04` 仅启用 `["books"]` 的目标推送后断言远端 `index.json` 完整保留 `prefs`/`opds`/`stats` |
| **N-3** | MINOR | `sync_files.at` `sync_remote_remove_book_json` 校验远端 `index.json` 重写回执 `pw.ok == true` 并传播错误 | 代码审计 + `V-06` |
| **N-4** | MINOR | `settings.at` `#sync-conflicts-box` 增加 `if cf.state == "open"` 过滤，隐藏已解决冲突行与操作按钮 | 目视核验 `v06-sync-dark-1200x800.png`（已解决冲突行不再显示） |
| **N-5 / m-5** | MINOR | `reader_exports.at` 移除 `export_config_set_json`/`exp_save_receipt` 剩余空 `catch { }` 覆盖；`sync_files.at` 断开时同时清理 `ann-map` 并校验全部 5 项 purge 返回码；`sync_objects.at` 检查 `apply_*` 返回码 `< 0` | 代码审计 + `V-06` |
| **N-6** | MINOR | `sync_objects.at` 推送 `catalog.groups` 经 `sanitize_payload_or_raw("catalog", ...)` 净化；保留 `reg-import` 运行前 commit 说明 | 代码审计 + 本报告 §3.4 |

## 3. 终版验证与回归矩阵

全部 3 份 `summary.json` 严格绑定终版 `inputs_sha256: f60ddd2c4eb57f59b4d9e2ffae6e4e8659cbb4f6f4946a302189046a4bc960aa` 与 `backend_sha256: 841118c1de24b3387263f4a8587ab34dc588fe737ffcc44e1fd592c115dc4871`。

### 3.1 `gate-vue-r3-final`（`verify_sync_integrations.py --profile vue`）
- 证据：`docs/plans/evidence/020/gate-vue/summary.json`
- 结果：**7/7 PASS**，总耗时 `11.489s`，最大单叶 `V-06b` `4.855s`（均 ≤ `10.000s`），`all_ok: true`。

| 用例 | AC | 耗时 | 结果 |
|---|---|---|---|
| `V-01` | AC-01 | `1.190s` | PASS |
| `V-02` | AC-01/02 | `0.854s` | PASS |
| `V-03` | AC-02/03 | `1.990s` | PASS（含 4 次拉取后 `SYNCED_ANN_FROM_A` 精确计数 `== 1`） |
| `V-04` | AC-03 | `1.002s` | PASS（含部分分类 `["books"]` 推送零擦除远端 `prefs`/`opds`/`stats`） |
| `V-05` | AC-04 | `0.922s` | PASS |
| `V-06` | AC-05 | `0.676s` | PASS |
| `V-06b` | AC-05 | `4.855s` | PASS（暗色页首载自动加载 `webdav · ui-acct`，且无已解决冲突误显） |

### 3.2 `gate-vm-r3-final`（`verify_sync_integrations.py --profile vm --case V-06c`）
- 证据：`docs/plans/evidence/020/gate-vm/summary.json`、`av-evidence.json`、`v06-vm-av-desktop.png`
- 结果：**V-06c PASS**，`6.015s`，`all_ok: true`。
- **既有已知披露**（同 READER-018/019，非 020 回归）：`av-evidence.json` 记录 `av.stop(graceful=True)` 发送 `Back\n` 时产生的 transition 3 `/book/...` 退出提示；`v06-vm-av-desktop.png` 含既有 `epub_a` 长表与浮动按钮重叠。

### 3.3 `reg-019-r3-final`（`verify_sources_backup.py --profile vue`）
- 证据：`docs/plans/evidence/020/reg-019/summary.json`
- 结果：**9/9 PASS**，`10.015s`，`all_ok: true`。

### 3.4 `reg-import-r3-final`（`verify_import_transport.py --server rust`）
- 证据：`docs/plans/evidence/020/reg-import/results.json`
- 结果：**30/30 PASS**（注：`source_before.commit` 记录运行时的前一次 HEAD，提交后文件 SHA-256 零差异）。

## 4. 复演命令

```powershell
Set-Location D:\autostack\.wt\reader-020\auto-reader
python -B tests/product/verify_sync_integrations.py --profile vue --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/gate-vue-r3-final
python -B tests/product/verify_sync_integrations.py --profile vm --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/gate-vm-r3-final --case V-06c
python -B tests/product/verify_sources_backup.py --profile vue --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/reg-019-r3-final
python -B tests/product/verify_import_transport.py --server rust --server-bin C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-0972ab47-back.exe --engine-assets D:/autostack/plan-artifacts/reader-020/build/ws/s01/src/assets/engine-assets --out-dir D:/autostack/plan-artifacts/reader-020/reg-import-r3-final
```

## 5. 已知边界（Plan §10）

- **回环/自托管验证边界**：WebDAV、S3（SigV4）、OneDrive（Bearer）、KOSync、Readwise、Pagebound 均基于隔离回环兼容服务及真实 `notes-service.exe` 验证。
- **显式保留未交付项（不计为完成）**：
  - `#sync-integrations-box` 的远端删除、KOSync、Readwise/Pagebound/Hardcover/Notion 交互表单 UI 当前经 API 暴露，留作后续 UI 增量。
  - `sy_pass` 输入框在 AutoUI 当前实现中未使用 `type: "password"` 掩码。
  - 真实云端 OAuth 账号、Google Drive、iCloud、BookOrbit、CrossPoint、Discord 在线状态、限时公开分享云端服务、专属账号云、订阅/配额计费、跨设备共享 Notes 正文通道。
  - 操作系统级 `autoreader://` 深链与平台回前台调度（归属 `READER-021`）。
  - `kept_pending_newer_seq` 分支已在 `sync_journal.at` 实现，未单独暴露测试用 HTTP 端点；`verify_notebook_interop.py` 与 `verify_reading_preferences.py` 未在本次 `s01` 下重跑（已跑 `reg-019-r3-final` 9/9 与 `reg-import-r3-final` 30/30）。
