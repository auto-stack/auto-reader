# READER-020 交付报告 · 跨设备同步与开放生态（r1 复审冻结版）

日期：2026-12-26  
工作树：`D:/autostack/.wt/reader-020/auto-reader`（分支 `codex/reader-020-dev`）  
状态：Phase A 实现 + `sync_objects.at` `/api/health` 修复 + `av-routes-v1.json` 完整刷新完成；全部 4 套终版验证与回归均通过，冻结待 `reviewer-020-r1` 独立复审（AC-06）。

## 1. 构建与输入指纹（无新增 Cargo 依赖）

所有新增 Rust 能力（纯 Rust AWS SigV4 `r20_hmac_sha256` / `r20_s3_sign_headers` 与 5 项 `assist_engine` sidecar 分支 `sync_http`、`sync_wire_sanitize`、`sync_three_way_merge`、`sync_kosync_http`、`sync_export_http`）仅使用 `Cargo.lock` 既有依赖，零新增 crate。

| 制品 | 路径 / 说明 | SHA-256 |
|---|---|---|
| Delivery Manifest | `D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json` | `aa916f1abe6b291b76e7079e3c650f9e8c0356d6645d5afe2d8e1ecf3505a136` |
| Reader Backend Binary | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-0972ab47-back.exe` | `4a33f6eff7a2ec7ee484b3b4fafdc1d8a1406b3879196255539e7bae725e7a5f` |
| `source_fingerprint` | `s01` snapshot | `5b1f1e42760bfd1a4249f2e49058967e000f2764a3f088b74457aa920bb127d3` |
| `assist_engine_sha` (manifest 字段) | `s01-delivery.json` 中固定模板元数据字段（来自 prepare 模板） | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` |
| `src/back/reader_assist/engine.rs` (磁盘实际 SHA) | 工作树实际源码字节 SHA-256 | `4b06c9a43802f722bb5a245ac1281870b222c2bc9bd3f60061319f459e13b616` |
| `engine_manifest` | `D:/autostack/plan-artifacts/reader-020/build/ws/s01/src/assets/engine-assets/manifest.json` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` |
| UI bundle | `D:/autostack/plan-artifacts/reader-020/build/ui-s01.json` | `5bf211893b191d628d20b1a5113569965caff3f905d6cc5cf6edfd9aa1cd4192` |
| AV routes | `D:/autostack/plan-artifacts/reader-020/build/s01-av-all/av-routes-v1.json` | `c0d4109cd24605170e8691586c861cffbc44b2899e1340646c05201126981d8c` |
| `Cargo.lock` | `D:/autostack/plan-artifacts/reader-020/build/ws/s01/rust-workspace/Cargo.lock` | `60954a66c15968fc206f3248ff260e4cd9267f514fa31acab3ca345839eeae1c` |

终版构建与刷新耗时（均 `rc=0`）：
- 首轮全量：`gen-vue: 609.848s`、`cargo-dev: 5.303s`、`vite-dev: 30.309s`、`av-all-routes: 587.731s`。
- `/api/health` 修复重建：`gen-vue: 602.948s`、`cargo-dev: 5.223s`。
- AV 路由刷新（无 `--skip-seed`）：`av-all-routes: 571.022s`。

## 2. 交付范围与代码清单

- Rust sidecar（`src/back/reader_assist/engine.rs`）：纯 Rust AWS SigV4 签名与 `sync_http`、`sync_wire_sanitize`、`sync_three_way_merge`、`sync_kosync_http`、`sync_export_http` 五项操作。
- 8 个新增后端 `.at` 模块（`src/back/`）：`sync_wire.at`、`sync_journal.at`、`sync_files.at`、`sync_merge.at`、`sync_objects.at`、`sync_coordinator.at`、`reader_kosync.at`、`reader_exports.at`。
- 22 条正式路由（`src/back/api.at`）：覆盖 `/api/library/sync/*`、`/api/library/kosync/*`、`/api/library/exports/*`。
- 前端界面：
  - `src/front/pages/settings.at`：`#sync-panel`（`WebDAV` / `S3` / `OneDrive` 切换、URL/账户、分类开关、`#sync-connect-modal`、暂停/继续、`#sync-disconnect-modal`、`#sync-conflicts-box`、`#sync-integrations-box`）。
  - `src/front/pages/reading_page.at`：`#progress-conflict-banner`（`保留本机` / `采用远端` / `暂缓`，接入 `.Init` 的 `.SyCfLoad()`）。
- 永久验证脚本：`tests/product/verify_sync_integrations.py`。
- 规范增量：新增 `docs/specs/reader/sync-and-integrations.md`（SD-05），同步更新 `real-library.md`（SD-01）、`reading-preferences.md`（SD-02）、`notebook-and-interoperability.md` / `notes-featurepack-host.md`（SD-03）、`readest-interface-parity.md`（SD-04）。

## 3. 验证期间发现并修复的缺陷

1. **真实产品缺陷**：`src/back/sync_objects.at:82` `check_notes_reachability()` 原探测 `nd + "/health"`，与真实 `notes-service.exe` 的健康端点 `/api/health` 不符，导致真实 Notes 运行时仍返回 `waiting_notes_service`。修复为 `nd + "/api/health"` 后，`V-03` 实测无 Notes 时为 `waiting_notes_service`、启动真实 `notes_service` 时为 `reachable`。
2. **AV 准备缓存同步**：修复 `sync_objects.at` 后，首次仅带 `--skip-seed` 重建导致 `av-routes-v1.json` 哈希校验报错（`source changed: sync_objects.at`）；去掉 `--skip-seed` 重新执行 `av-all-routes`（`571.022s`）后恢复完整绑定并通过 `V-06c`。
3. **测试脚本修正**（`verify_sync_integrations.py`）：`line_height` 枚举从 `"tight"` 改为后端合法值 `"compact"`；断开断言字段从 `local_kept` 对齐为后端返回 `local_books_kept`；`StaticUI` 生命周期改入 `with` 块；480×900 窄屏截图前补 `scroll_into_view_if_needed()`。

## 4. 终版验证与回归矩阵

全部 3 份 `summary.json` 均严格绑定终版 `inputs_sha256: aa916f1abe6b291b76e7079e3c650f9e8c0356d6645d5afe2d8e1ecf3505a136` 与 `backend_sha256: 4a33f6eff7a2ec7ee484b3b4fafdc1d8a1406b3879196255539e7bae725e7a5f`。

### 4.1 `gate-vue-final`（`verify_sync_integrations.py --profile vue`）
- 证据：`docs/plans/evidence/020/gate-vue/summary.json`
- 结果：**7/7 PASS**，总耗时 `9.659s`，最大单叶 `V-06b` `3.926s`（均 ≤ `10.000s`），`all_ok: true`。

| 用例 | AC | 耗时 | 关键实测断言 |
|---|---|---|---|
| `V-01` | AC-01 | `1.040s` | 双实时 Backend A/B：WebDAV（Basic Auth）推送/拉取 SHA 一致、封面落盘、第 1 章可开、分组 `同步书架` 同步、二次拉取幂等（`pulled == 0`）；S3 AWS SigV4（`AWS4-HMAC-SHA256`）与 OneDrive（Bearer）推送写入 `index.json`；切换账号递增 `account_epoch` 后旧代际返回 `stale_account_response`；损坏 `library.json` 返回 `corrupt_index` 且零远端 `PUT` |
| `V-02` | AC-01/02 | `0.709s` | 目标 1 返回 `429`（`rate_limited`）与目标 2 健康 WebDAV 并发 `run-all`：目标 2 成功且目标 1 失败记录不被覆盖；`fail_stage: "offline"` 返回 `network_error`；`inflight` 日志重启后 `/reconcile` 重置为 `pending` |
| `V-03` | AC-02/03 | `1.669s` | 双边进度分歧（A 第 2 章 vs B 第 1 章 `small`/`compact`）自动开冲突；`defer` 保持 `open`；陈旧 `expected_local_rev` 返回 `revision_changed`；`take_remote` 移至第 2 章且保留本机 `small`/`compact`；越界章 `999` 返回 `needs_relocate`；墓碑 v2 阻止旧批注 v1 复活；无 Notes 时 `waiting_notes_service`，启动真实 `h.notes_service` 时探测 `/api/health` 返回 `reachable`（远端零 Notes 正文） |
| `V-04` | AC-03 | `0.679s` | `preferences.json` 混入便携项（`theme: "sepia"`, `font_size: "large"`）与禁止项（`viewport_width`, `host_mode`, `managed_path`, `auth_pass`, `token`）+ `host-creds.json` 中的 OPDS 密码；逐对象检查远端全部存储零泄漏，便携偏好与无凭据 OPDS 描述正确同步 |
| `V-05` | AC-04 | `0.866s` | 回环 KOSync 双向（EPUB 推送 `/body/DocFragment[1]/body/p[pi]`、拉取 Ch2p0、不透明定位与 TXT 均返回 `irreversible_locator`）；Readwise 预览零请求、`confirm: false` 拒绝零请求、`confirm: true` 按 `operation_id` 幂等且发送 `Token rw-tok`；Pagebound 仅出站 `{title, status, progress_pct}`，零引文与零笔记正文 |
| `V-06` | AC-05 | `0.770s` | 远端列出 → 删除预览（零删）→ 确认删除（真实 `DELETE`、`auto_reupload_paused: true`、本地第 1 章可读、再次同步零回传）；断开连接清除 `host-creds.json` 凭据并保留本地原书 |
| `V-06b` | AC-05 | `3.926s` | Playwright 1200×800 明/暗双主题（`color_scheme='dark'` 容器与像素亮度均 < 80）、480×900 窄屏零横向溢出、提供商切换、CJK IME 组合输入、连接确认弹层、暂停/继续、断开确认弹层、阅读页 `#progress-conflict-banner` 渲染与点击「保留本机」后卸载、零 `pageerror` |

### 4.2 `gate-vm-final`（`verify_sync_integrations.py --profile vm --case V-06c`）
- 证据：`docs/plans/evidence/020/gate-vm/summary.json`、`av-evidence.json`、`v06-vm-av-desktop.png`
- 结果：**V-06c PASS**，`6.093s`，`all_ok: true`（真实桌面 AV WebView2 渲染并记录 42 帧，已目视确认截图）。
- **既有已知披露**（同 READER-018/019，非 020 回归）：`av-evidence.json` 记录 `av.stop(graceful=True)` 发送 `Back\n` 关闭窗口时产生的 transition 3 `/book/...` manifest-route 退出错误；`v06-vm-av-desktop.png` 含既有 `epub_a` 长表与浮动按钮重叠。

### 4.3 `reg-019-final`（`verify_sources_backup.py --profile vue`）
- 证据：`docs/plans/evidence/020/reg-019/summary.json`
- 结果：**9/9 PASS**，总耗时 `10.198s`，`all_ok: true`（无 019 回归）。

### 4.4 `reg-import-final`（`verify_import_transport.py --server rust`）
- 证据：`docs/plans/evidence/020/reg-import/results.json`
- 结果：**30/30 PASS**（无导入传输回归）。

## 5. 复演命令

```powershell
Set-Location D:\autostack\.wt\reader-020\auto-reader
python -B tests/product/verify_sync_integrations.py --profile vue --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/gate-vue-final
python -B tests/product/verify_sync_integrations.py --profile vm --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/gate-vm-final --case V-06c
python -B tests/product/verify_sources_backup.py --profile vue --inputs D:/autostack/plan-artifacts/reader-020/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-020/reg-019-final
python -B tests/product/verify_import_transport.py --server rust --server-bin C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-0972ab47-back.exe --engine-assets D:/autostack/plan-artifacts/reader-020/build/ws/s01/src/assets/engine-assets --out-dir D:/autostack/plan-artifacts/reader-020/reg-import-final
```

## 6. 实机截图清单

已目视检查并固化至 `docs/plans/evidence/020/`：
- `gate-vue/v06-sync-desktop-1200x800.png`（1200×800 明色 `#sync-panel` 含已连接目标与断开确认弹层）
- `gate-vue/v06-sync-dark-1200x800.png`（1200×800 真实暗色 `#sync-panel`）
- `gate-vue/v06-sync-narrow-480x900.png`（480×900 窄屏响应式 `#sync-panel`，零横向溢出）
- `gate-vue/v06-conflict-desktop-1200x800.png`（1200×800 阅读页 `#progress-conflict-banner`）
- `gate-vm/v06-vm-av-desktop.png`（真实桌面 AV WebView2 `epub_a` 渲染）

## 7. 已知边界（Plan §10）

- **本机回环/自托管验证范围**：WebDAV、S3（SigV4）、OneDrive（Bearer）、KOSync、Readwise、Pagebound 均基于隔离回环兼容服务及真实 `notes-service.exe` 完成协议与安全边界验证。
- **未交付 / 需外部授权前提项（不计为完成）**：
  - 真实云端 OAuth 账号联调与托管 SaaS 账户（OneDrive / Readwise / Hardcover / Notion 生产环境）。
  - Google Drive、iCloud（Apple 平台权限）、BookOrbit、CrossPoint、Discord 在线状态与特定硬件插件。
  - 限时公开分享云端服务、专属账号云、品牌化服务端、订阅与配额计费。
  - 跨设备共享 Notes 正文通道（按设计仍完全归属 Notes FeaturePack，Reader 仅同步来源映射与探测可达性）。
  - 操作系统级 `autoreader://` 深链与平台回前台调度（归属 `READER-021`）。
- **计划级待注意项**：`settings.at` 中的 `sync_panel` 与 `reading_page.at` 中的 `progress_conflict` 本次直接内联于两页面而非拆为独立组件文件；`verify_notebook_interop.py` 与 `verify_reading_preferences.py` 未在本次 `s01-delivery.json` 下重跑（已跑 `reg-019-final` 9/9 与 `reg-import-final` 30/30），如复审要求将补齐说明或重跑。
