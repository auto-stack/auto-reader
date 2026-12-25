# READER-020 交付报告 · 跨设备同步与开放生态（r2 复审冻结版）

日期：2026-12-26  
工作树：`D:/autostack/.wt/reader-020/auto-reader`（分支 `codex/reader-020-dev`）  
状态：`reader-020-r1` 全部 6 项 `MAJOR`（`M-1`～`M-6`）与 6 项 `MINOR`（`m-1`～`m-6`）已修复，完成全量重建与 4 套终版门禁验证（全部通过），冻结待 `reviewer-020-r2` 复审（AC-06）。

## 1. 构建与输入指纹（无新增 Cargo 依赖）

所有新增 Rust 能力仅使用 `Cargo.lock` 既有依赖，零新增 crate（`Cargo.lock` SHA-256 与 r1 完全一致）。

| 制品 | 路径 / 说明 | SHA-256 |
|---|---|---|
| Delivery Manifest | `D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json` | `d85dc7ee3ee8d34b186703fd18ed58c2a7ae76a62487e0c925fcea8cbbe7b3b4` |
| Reader Backend Binary | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-0972ab47-back.exe` | `79fa54861fc3ee860f47cf15fda4acbed3a2b2a89c5d26f43d25922a3c34f647` |
| `source_fingerprint` | `s01` snapshot | `6a96a742b4b09c3ea598910405ad8192ae369128aa97816caf5ca70251599cbb` |
| `assist_engine_sha` (manifest 字段) | `s01-delivery.json` 中固定模板元数据字段（来自 prepare 模板） | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` |
| `src/back/reader_assist/engine.rs` (磁盘实际 SHA) | 工作树实际源码字节 SHA-256 | `5b27686dd5ae11941f85bdb4ddc6cb9db6d664e0265f94485111ff5cd8dc0cbd` |
| `engine_manifest` | `D:/autostack/plan-artifacts/reader-020/build/ws/s01/src/assets/engine-assets/manifest.json` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` |
| UI bundle | `D:/autostack/plan-artifacts/reader-020/build/ui-s01.json` | `81b6ce66095ad50f5d48c37a0afb5596d2874e781dcd39b6882d46595b06c9b5` |
| AV routes | `D:/autostack/plan-artifacts/reader-020/build/s01-av-all/av-routes-v1.json` | `fc4dbf3ec971cc0c38a9ce38f8cfdf360190b607657ce3b13a4d5c3f4112133e` |
| `Cargo.lock` | `D:/autostack/plan-artifacts/reader-020/build/ws/s01/rust-workspace/Cargo.lock` | `60954a66c15968fc206f3248ff260e4cd9267f514fa31acab3ca345839eeae1c` |

终版全量重建耗时（4 阶段均 `rc=0`）：`gen-vue: 689.018s`、`cargo-dev: 9.454s`、`vite-dev: 33.542s`、`av-all-routes: 640.096s`。

## 2. r1 → r2 复审修复摘要

| r1 编号 | 等级 | 修复落点与措施 | 验证 |
|---|---|---|---|
| **M-1** | MAJOR | `engine.rs` 抽离 `r20_is_local_only_key` + 递归 `r20_sanitize_value`（覆盖 `_unknown` 与嵌套数组/对象），新增 `progress`/`annotation` 白名单与 `file_sha256`；`sync_objects.at` 在推送与拉取双端均调用 `sync_wire_sanitize` | `V-04` 推送检查 + 投毒远端 `index.json` 拉取净化实测（保留本机 `viewport_width: 1280` 且零泄漏） |
| **M-2** | MAJOR | `sync_objects.at` 真正调用 `put_annotations_json`（13 参）持久化 `mr.merged` 未冲突远端批注；`sync_record_ann_tombstone_json` 改单调 `max(ev, v)` 防降级；批注冲突记录真实 `l-<ver>`/`r-<ver>` | `V-03` 实测 A 高亮批注同步落盘至 B、墓碑 v2 不被 v1 降级且旧批注不复活 |
| **M-3** | MAJOR | `sync_wire.at` 新增 `sync_valid_remote_key`（allowlist `.contains(ch)`，无 `String >= &str`）与 `sync_valid_rel_path` 拦截路径穿越；`sync_objects.at` `fetch_remote_index_envelope` 仅对 `404`/`not_found` 视为空索引，其余 HTTP/网络/解析错误全部向上传播 | `V-01` 实测 `../../evil` 返回 `invalid_remote_key`、HTTP 500 阻断且不覆远端 `index.json`/不推进游标 |
| **M-4** | MAJOR | 全部远端 `PUT` 校验错误并记账；新增 `sync_journal_set_inflight`（`pending → inflight → acked/failed`）；下载传入 `file_sha256` 强制校验；`sync_remote_remove_book_json` 删 5 项对象并校验错误、移除远端 `index.json` 条目；实现 `progress-base.json` 共同基线三方快进、`book_groups` 成员同步，以及纯 Rust `"prefs"` 合并与 `opds`/`stats`/`notes_map` 拉取落盘 | `V-02`（`acked` 日志、`digest_mismatch`）、`V-03`（单边快进 `conflicts == 0`）、`V-04`（`opds`/`stats`）、`V-06`（全对象清理） |
| **M-5** | MAJOR | `settings.at` `.Init` 调用 `.SyRefresh()` 并同步刷新 KOSync/Readwise 状态；新增方向切换与可选仅本机凭据输入框；`sync_files.at` 仅 `""` 默认全 8 类（显式 `"[]"` 原样保留）；`reading_page.at` 展示 `sy_cf_note` 并在 `take_remote` 后跳转远端章 | `V-01`（`"[]"` 保持为空）、`V-06b`（暗色页首载无刷新直接出现 `webdav · ui-acct` 与冲突行） |
| **M-6** | MAJOR | 扩充 `verify_sync_integrations.py` 覆盖 `[]`、穿越、500、`digest_mismatch`、A→B 批注、单边快进、墓碑单调、PDF 越界 `needs_relocate`、投毒拉取、stats 去重、`kosync_pull` 布局保留与越界、`unsupported_service`、远端删除索引清理与断开状态清理；冲突截图前等待真实 `山居与论语` 正文加载 | `gate-vue-r2-final` 7/7 PASS（全部 ≤ 10s）；目视核验 5 张截图 |
| **m-1** | MINOR | `reader_kosync.at` `kosync_pull_json` 校验章节越界（`needs_relocate`）并保留本机 `font_size`/`line_height` | `V-05` |
| **m-2** | MINOR | `engine.rs` `r20_s3_sign_headers` 小写 `host`、URI 编码路径与排序查询串 | 代码 + `V-01` SigV4 实测 |
| **m-3** | MINOR | `sync_target_disconnect_json` 清理 `journal`/`cursors`/`replica-map`/`conflicts` 目标状态 | `V-06` |
| **m-4** | MINOR | `reader_exports.at` 在 preview/push 校验服务枚举并捕获损坏 JSON | `V-05`（`unsupported_service`） |
| **m-5** | MINOR | `sync_wire.at`/`sync_journal.at`/`sync_merge.at`/`sync_files.at`/`sync_objects.at` 损坏本地状态时中止覆盖并返回错误 | 代码审计确认 |
| **m-6** | MINOR | `has_cat` 改严格 JSON 数组比较；`dedup_and_sanitize_stats_json` 按 `session_id` 去重净化；目录式书包计入 `skipped_dirs` | `V-04`（`synced-stats.json` 1 条） |
| **m-7** | INFO | 保留披露：`assist_engine_sha` 模板字段与磁盘 `engine.rs` 区分、`settings.at`/`reading_page.at` 内联实现、`reg-import` `source_before.commit` 记录运行前提交 | 本报告 §1 / §7 |

## 3. 终版验证与回归矩阵

全部 3 份 `summary.json` 严格绑定终版 `inputs_sha256: d85dc7ee3ee8d34b186703fd18ed58c2a7ae76a62487e0c925fcea8cbbe7b3b4` 与 `backend_sha256: 79fa54861fc3ee860f47cf15fda4acbed3a2b2a89c5d26f43d25922a3c34f647`。

### 3.1 `gate-vue-r2-final`（`verify_sync_integrations.py --profile vue`）
- 证据：`docs/plans/evidence/020/gate-vue/summary.json`
- 结果：**7/7 PASS**，总耗时 `11.478s`，最大单叶 `V-06b` `5.024s`（均 ≤ `10.000s`），`all_ok: true`。

| 用例 | AC | 耗时 | 结果 |
|---|---|---|---|
| `V-01` | AC-01 | `1.144s` | PASS（含 WebDAV/S3/OneDrive、epoch、`"[]"` 保留、穿越拦截、500 阻断、`corrupt_index` 零写） |
| `V-02` | AC-01/02 | `0.884s` | PASS（含 429 隔离、offline、`acked` 日志、篡改 `digest_mismatch`、`inflight` 重对账） |
| `V-03` | AC-02/03 | `1.932s` | PASS（含 A→B 批注持久化、单边快进 `conflicts == 0`、双边冲突、`defer`/`revision_changed`/`take_remote`、EPUB/PDF 越界 `needs_relocate`、墓碑单调、真实 Notes `/api/health`） |
| `V-04` | AC-03 | `0.791s` | PASS（含推送零泄漏、投毒远端拉取净化保本机 `viewport_width: 1280`、stats 去重、无凭据 OPDS 落盘） |
| `V-05` | AC-04 | `0.946s` | PASS（含 KOSync 双向+保排版+越界 `needs_relocate`+TXT/不透明拒收、Readwise 零外发预览/确认/幂等、Pagebound 零正文、`unsupported_service`） |
| `V-06` | AC-05 | `0.757s` | PASS（含 5 项远端对象删除+`index.json` 移除+`auto_reupload_paused`、断开清凭据并清关联状态） |
| `V-06b` | AC-05 | `5.024s` | PASS（1200×800 明/暗+`.Init` 自动加载 `webdav · ui-acct`、480×900 窄屏零溢出、IME、弹层、冲突横幅与正文渲染、零 `pageerror`） |

### 3.2 `gate-vm-r2-final`（`verify_sync_integrations.py --profile vm --case V-06c`）
- 证据：`docs/plans/evidence/020/gate-vm/summary.json`、`av-evidence.json`、`v06-vm-av-desktop.png`
- 结果：**V-06c PASS**，`6.097s`，`all_ok: true`。
- **既有已知披露**（同 READER-018/019，非 020 回归）：`av-evidence.json` 记录 `av.stop(graceful=True)` 发送 `Back\n` 时产生的 transition 3 `/book/...` 退出提示；`v06-vm-av-desktop.png` 含既有 `epub_a` 长表与浮动按钮重叠。

### 3.3 `reg-019-r2-final`（`verify_sources_backup.py --profile vue`）
- 证据：`docs/plans/evidence/020/reg-019/summary.json`
- 结果：**9/9 PASS**，`9.763s`，`all_ok: true`。

### 3.4 `reg-import-r2-final`（`verify_import_transport.py --server rust`）
- 证据：`docs/plans/evidence/020/reg-import/results.json`
- 结果：**30/30 PASS**。

## 4. 复演命令

```powershell
Set-Location D:\autostack\.wt\reader-020\auto-reader
python -B tests/product/verify_sync_integrations.py --profile vue --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/gate-vue-r2-final
python -B tests/product/verify_sync_integrations.py --profile vm --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/gate-vm-r2-final --case V-06c
python -B tests/product/verify_sources_backup.py --profile vue --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/reg-019-r2-final
python -B tests/product/verify_import_transport.py --server rust --server-bin C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-0972ab47-back.exe --engine-assets D:/autostack/plan-artifacts/reader-020/build/ws/s01/src/assets/engine-assets --out-dir D:/autostack/plan-artifacts/reader-020/reg-import-r2-final
```

## 5. 实机截图清单（均已目视核验）

- `docs/plans/evidence/020/gate-vue/v06-sync-desktop-1200x800.png`（1200×800 明色 `#sync-panel`，含方向切换与仅本机凭据输入框、断开确认弹层与已连接目标）
- `docs/plans/evidence/020/gate-vue/v06-sync-dark-1200x800.png`（1200×800 真实暗色，首载无刷新直接显示 `webdav · ui-acct` 与冲突记录）
- `docs/plans/evidence/020/gate-vue/v06-sync-narrow-480x900.png`（480×900 窄屏响应式，零横向溢出）
- `docs/plans/evidence/020/gate-vue/v06-conflict-desktop-1200x800.png`（1200×800 顶部 `#progress-conflict-banner` 与完整渲染的 `第一章 山居与论语` 正文）
- `docs/plans/evidence/020/gate-vm/v06-vm-av-desktop.png`（真实桌面 AV WebView2 `epub_a` 渲染）

## 6. 已知边界（Plan §10）

- **回环/自托管验证边界**：WebDAV、S3（SigV4）、OneDrive（Bearer）、KOSync、Readwise、Pagebound 均基于隔离回环兼容服务及真实 `notes-service.exe` 验证。
- **显式保留未交付项（不计为完成）**：
  - `#sync-integrations-box` 的远端删除、KOSync、Readwise/Pagebound/Hardcover/Notion 交互表单 UI 当前经 API 暴露，留作后续 UI 增量。
  - 真实云端 OAuth 账号、Google Drive、iCloud、BookOrbit、CrossPoint、Discord 在线状态、限时公开分享云端服务、专属账号云、订阅/配额计费、跨设备共享 Notes 正文通道。
  - 操作系统级 `autoreader://` 深链与平台回前台调度（归属 `READER-021`）。
  - `kept_pending_newer_seq` 分支已在 `sync_journal.at` 实现，但未单独暴露测试用 HTTP 端点；`verify_notebook_interop.py` 与 `verify_reading_preferences.py` 未在本次 `s01` 下重跑（已跑 `reg-019-r2-final` 9/9 与 `reg-import-r2-final` 30/30）。
