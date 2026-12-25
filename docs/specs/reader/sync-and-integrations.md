# 跨设备同步与开放生态（`READER-020` · SD-05）

本规范定义 `READER-020` 引入的跨设备同步协议、冲突处理账本、传输白名单、KOReader Sync（KOSync）双向适配、外部单向导出与远端清理边界。实现严格沿用 `Cargo.lock` 既有依赖（零新增 crate），所有本地状态位于 `<data>/sync-v1/`，所有远端写入限定于 `<target_url>/autoreader-sync-v1/`，绝不写入 Readest 数据根，也绝不上传凭据或 Notes 共享正文。

## 1. 目标注册与多协议传输（`sync_files.at`）

- 持久化清单：`<data>/sync-v1/targets.json`（原子写入 `write_with_backup`）。
- 支持协议：
  - `webdav`（HTTP Basic Auth）
  - `s3`（纯 Rust AWS Signature V4，`AWS4-HMAC-SHA256`、`x-amz-date`、`x-amz-content-sha256`）
  - `onedrive`（Bearer Token）
- 凭据隔离：认证凭据仅存于 `<data>/sources-v1/host-creds.json`（`cred_ref = "sync-cred-<target_id>"`），绝不进入 `targets.json`、同步清单或任何远端对象。
- 方向枚举：`bidirectional` / `push_only` / `pull_only`。
- 分类开关：仅当 `categories_json == ""` 时默认启用全部 8 类；显式传入 `"[]"` 原样保留为空集合（绝不隐式展开）。
- 账户代际护栏（`account_epoch`）：修改 `account_id` 或 `url` 时 `account_epoch` 递增；携带旧 `simulated_epoch` 的执行请求返回 `stale_account_response` 且零写入。
- 远端命名空间与防穿越：全部对象固定落于 `autoreader-sync-v1/`（`index.json`、`manifests/<device_id>.json`、`books/<remote_key>/{original.bin,meta.json,cover.bin,progress.json,annotations.json}`）；`sync_valid_remote_key`（仅允许 `[A-Za-z0-9._-]`，拒绝 `.`/`..`/斜杠/`%`/`?`/`#`）与 `sync_valid_rel_path` 拦截路径穿越；S3 SigV4 规范化小写 `host`、URI 编码路径与排序查询串。

## 2. 索引完整性门禁、发件队列与游标（`sync_wire.at`、`sync_journal.at`、`sync_coordinator.at`）

- **损坏索引零写保护**：每次 `sync_run_target_json` / `sync_run_all_json` 启动前均调用 `sync_check_library_intact()` 校验 `<data>/library.json`（`version == 1` 且 `books` 可遍历）；损坏时返回 `corrupt_index`，零远端 `PUT`。
- **发件队列（outbox）与状态转换**：`<data>/sync-v1/journal.json` 记录 `operation_id`、`device_id`、`target_id`、`object_kind`（`book` / `progress` / `annotations`）、`object_id`、`base_rev`、`local_seq`、`op`、`payload_sha256`、`state`、`error_code`、`error_message`。上传前先置 `inflight`（`sync_journal_set_inflight`），完成后置 `acked` 或 `failed`。
- **严格远端索引读取**：仅 HTTP `404`/`not_found` 视为空索引；其余错误（`401`/`429`/`5xx`/网络超时/损坏 JSON）一律中止同步，绝不盲覆远端 `index.json` 或推进拉取游标。
- **按快照精确确认**：`sync_journal_ack` 仅在 `local_seq == acked_seq` 时推进状态为 `acked`；若发送期间产生更新序号则保留 `pending`（`kept_pending_newer_seq`）。
- **重启对账**：`POST /api/library/sync/reconcile` 将所有中断残留的 `inflight` 条目重置为 `pending`（`error_code: "interrupted"`）。
- **游标隔离与损坏文件保护**：`<data>/sync-v1/cursors.json` 按 `(target_id, account_epoch)` 独立维护连续游标；本地状态 JSON 损坏时拒绝覆盖写（返回 `corrupt_*` / `-1`）。
- **失败隔离**：`POST /api/library/sync/run-all` 逐目标串行执行；单目标限流（`429` → `rate_limited`）、鉴权失效（`401/403` → `auth_required`）、断网（`network_error`）各自留存 `last_error_code` / `last_error`，绝不阻断或覆盖其他健康目标的结果。

## 3. 副本映射、分依赖同步与墓碑防复活（`sync_objects.at`）

- 副本映射 `<data>/sync-v1/replica-map.json` 维护 `(target_id, remote_key) ↔ (book_id, source_hash, edition, format, remote_deleted_paused)`。
- **推送顺序与错误传播**：先原件（含 `file_sha256`）与封面，再 `meta.json`、`progress.json`、`annotations.json`（含墓碑数组），最后按白名单写入 `manifests/<device_id>.json` 与 `index.json`（含 `groups` 与 `book_groups`）；任一步骤上传失败立即记账 `failed` 并返回错误。目录式书包（如 AutoDown）显式计入 `skipped_dirs`。统计数据按 `session_id` 去重并经白名单净化。
- **拉取顺序与摘要核验**：先创建目录分组（`catalog_groups_json`），再暂存并按 `file_sha256` 核验下载原件（失配返回 `digest_mismatch`），导入书籍并应用 `book_groups` 成员关系；随后执行阅读进度（基于 `<data>/sync-v1/progress-base.json` 共同基线三方合并）与批注三方合并，并通过 `put_annotations_json` 持久化未冲突的新远端批注；最后按允许列表合入便携 `prefs`（保留本机专属键）、无凭据 `opds` 描述符、去重 `stats`（`<data>/sync-v1/synced-stats.json`）与 `notes_map`（`<data>/sync-v1/notes-source-map.json`）。重复拉取幂等（`pulled == 0`）。
- **批注墓碑**：`<data>/sync-v1/ann-tombstones.json` 以 `(book_id, annotation_id, version, deleted:true)` 持久登记删除记录；更新采用单调 `max(existing_ver, new_ver)` 防降级，拉取时远端墓碑先落盘再参与合并，旧版本批注永不复活。
- **Notes 边界**：仅同步 `notes_map` 来源映射，绝不上传 Notes 共享正文；拉取结束探测真实 Notes 健康端点 `<NOTES_DAEMON>/api/health`（优先 `015_NOTES_DAEMON`），返回 `reachable` 或 `waiting_notes_service`。

## 4. 三方合并与进度冲突账本（`sync_merge.at`）

- 冲突账本：`<data>/sync-v1/conflicts.json`。
- 双边阅读进度分歧绝不按较大百分比或较新时间戳自动决胜，而是在账本记录 `state: "open"` 并交读者决议。
- `POST /api/library/sync/conflicts/resolve` 支持 `keep_local` / `take_remote` / `defer`：
  - 提交前复查 `expected_local_rev` 与 `expected_remote_rev`，任一失配返回 `revision_changed`。
  - `defer` 保持 `open` 不动阅读位置。
  - `take_remote` 先核验章节越界（越界置 `needs_relocate`），通过后仅更新位置并显式保留本机 `font_size` 与 `line_height`。

## 5. 传输白名单（`sync_wire_sanitize`）

发送**与接收**前均在 Rust 侧执行递归白名单过滤（`engine.rs::r20_sync_wire_sanitize_op` / `r20_sanitize_value`），覆盖 `prefs`、`book_meta`、`progress`、`annotation`、`opds`、`notes_map`、`catalog`、`stats` 全部 8 类对象：
- **允许**：`prefs` 仅保留 `font_size/line_height/theme/text_align/margin/paragraph_spacing/letter_spacing/writing_mode/cjk_variant/page_turn_mode/updated_at`；`opds` 仅保留 `id/name/url/kind/subscribed`；`notes_map` 仅保留 `note_id/book_id/source_hash/locator/updated_at`；`book_meta` 含 `file_sha256`；未知非敏感字段隔离入 `_unknown`。
- **强剥离（含 `_unknown` 与嵌套对象/数组）**：`auth_*`、`*token*`、`*secret*`、`*password*`、`*cred_ref*`、`*host_cred*`、`authorization`、`api_key`、`s3_*`、`viewport_*`、`window_*`、`host_mode`、`managed_path`、`original_path`、`local_path`、`data_root` 及所有正文/共享笔记正文字段。

## 6. KOReader Sync 与外部单向导出（`reader_kosync.at`、`reader_exports.at`）

- **KOSync**：
  - 仅在可逆 EPUB 章/段定位时双向转换（`/body/DocFragment[ch]/body/p[pi]`）；拉取校验章节越界（越界返回 `needs_relocate`）并保留本机 `font_size`/`line_height`。
  - 非 EPUB 格式（如 TXT）或不可逆不透明定位串一律返回 `irreversible_locator`。
- **外部单向导出**（`readwise` / `pagebound` / `hardcover` / `notion`）：
  - `preview` / `push` 均校验服务白名单（非法返回 `unsupported_service`）；`configs` / `receipts` 损坏返回 `corrupt_*`。
  - `POST /api/library/exports/preview` 零网络外发。
  - `POST /api/library/exports/push` 未显式传 `confirm: true` 返回 `confirmation_required`（零外发）。
  - 确认后按 `(service, operation_id)` 在 `<data>/sync-v1/export-receipts.json` 幂等落盘，重复发送直接返回 `idempotent: true` 且不再发 HTTP 请求。
  - **Pagebound 字段收窄**：强制仅出站 `{title, status, progress_pct}`，绝不包含摘录或正文。

## 7. 远端移除与断开连接

- `POST /api/library/sync/remote/delete` 校验 `remote_key` 无穿越；默认 `confirm: false` 仅预览待删 `autoreader-sync-v1/books/<remote_key>/{original.bin,meta.json,cover.bin,progress.json,annotations.json}` 清单（`local_kept: true`）；确认后发出 5 项 `DELETE` 并校验非 `404` 错误、从远端 `index.json` 移除对应书籍与成员关系，并在 `replica-map.json` 置 `remote_deleted_paused: true`，后续同步跳过自动回传且保留本机书。
- `POST /api/library/sync/targets/disconnect` 移除目标记录、清空 `host-creds.json` 对应凭据，并清理该目标在 `journal.json`、`cursors.json`、`replica-map.json`、`conflicts.json` 中的关联状态（`local_books_kept: true`, `state_purged: true`），本机原件与阅读完全不受影响。

## 8. 永久 API 面（22 条）与验证入口

全部路由注册于 `src/back/api.at`：
- 同步目标与运行：`/api/library/sync/targets`、`/targets/upsert`、`/targets/pause`、`/targets/disconnect`、`/run`、`/run-all`
- 队列与墓碑：`/api/library/sync/journal`、`/reconcile`、`/tombstone-annotation`
- 冲突与远端：`/api/library/sync/conflicts`、`/conflicts/resolve`、`/remote/list`、`/remote/delete`
- KOSync：`/api/library/kosync/config`（GET/POST）、`/push`、`/pull`
- 外部导出：`/api/library/exports/configs`、`/config`、`/preview`、`/push`、`/receipts`

永久验证入口：`tests/product/verify_sync_integrations.py --profile {vue,vm} --inputs <s01-delivery.json> --out-dir <fresh dir>`（`V-01`～`V-06`、`V-06b`、`V-06c`）。
