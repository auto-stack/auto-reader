# Spec：书源、传输与整库备份（READER-019 · SD-04）

状态：implemented（待独立复审归档）· 2026-12-26 · 来源 [READER-019](../../plans/019-sources-and-backup.md)
权威来源：本文件 + `src/back/source_{transfers,folders,opds,web,abs}.at`、`src/back/library_backup.at`、`src/back/library.at`、`src/back/reader_assist/engine.rs`、`tests/product/verify_sources_backup.py` 及 `docs/plans/evidence/019/`。

## 1. 数据目录布局与凭据隔离

- 所有书源状态位于 `<data>/sources-v1/`（与主书库同根，但**整体排除在整库备份之外**）：
  - `transfers.json` (v1)：持久化传输队列，无正文与凭据。
  - `folders.json` (v1)：已授权文件夹租约（`root`、`include_subfolders`、`watch`、`revoked`、`formats`、`last_scan_at`、`last_file_count`、`granted_at`）。
  - `opds.json` (v1)：OPDS / Calibre-Web 目录记录（`has_auth`、`cred_ref`，不含明文凭据）。
  - `host-creds.json` (v1)：**唯一宿主凭据存储**（Basic / Bearer 令牌）。永不进入 `transfers.json`、备份清单或队列日志。
  - `pse-streams.json` (v1)：OPDS-PSE 在线流式会话（`online_stream: true`、`downloaded_offline: false`、`cancelled`）。
  - `share-inbox.json` (v1)：系统分享一次性幂等收件箱（供 `READER-021` 消费）。
  - `abs.json` (v1) / `abs-state.json` (v1) / `abs-offline/`：Audiobookshelf 服务清单、分集进度及离线音频缓存。
  - `staging/`：私有暂存目录；取消、拒收、失败或完成后立即清理临时文件。

## 2. 持久化传输队列与状态机

- 模块：`src/back/source_transfers.at`
- 幂等去重键：`(source_id, item_id, revision)`。
- 主状态：`queued → transferring → verified → importing → committed`
- 辅助状态：`paused | waiting_auth | cancelled | failed | imported_group_pending | cleanup_warning | rejected`
- 重启协调（`POST /api/library/sources/transfers/reconcile`）：扫描 `transferring | importing | verified` 记录；若关联 `book_id` 已在 `library.json` 中存在则提升为 `committed`，否则转为 `paused`（`error_code: "interrupted"`），避免丢回包导致重复入库。

## 3. HTTP API 契约

### 3.1 传输队列与 LocalSend 兼容邻近收发

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/library/sources/transfers` | 列出持久化队列任务 |
| `POST` | `/api/library/sources/transfers/cancel` | 取消未提交任务（清理暂存；`committed` 返回 `already_committed`） |
| `POST` | `/api/library/sources/transfers/retry` | 将失败/暂停任务重置为 `queued`（已提交幂等返回） |
| `POST` | `/api/library/sources/transfers/reconcile` | 启动/重启后核对中断任务状态 |
| `POST` | `/api/library/sources/localsend/prepare` | 接收方登记待收文件（要求显式 `accept`） |
| `POST` | `/api/library/sources/localsend/upload` | 接收方 base64 解码至暂存并校验 SHA-256（状态 `verified`） |
| `POST` | `/api/library/sources/localsend/accept` | 接收方确认入库、删除暂存并返回回执（重复调用幂等） |
| `POST` | `/api/library/sources/localsend/reject` | 接收方拒收、删除暂存，零入库 |
| `POST` | `/api/library/sources/localsend/send` | 发送方将受管原件经 `localsend_http` 发送至对端（自动解包 `auto_web` 字符串封装） |

### 3.2 授权文件夹导入、监视与撤销

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/library/sources/folders` | 列出文件夹租约 |
| `POST` | `/api/library/sources/folders/grant` | 创建文件夹授权租约（`root`, `name`, `include_subfolders`, `watch`, `formats_json`） |
| `POST` | `/api/library/sources/folders/preview` | 调用 `folder_scan` 预览候选与跳过原因（`duplicate_in_scan`、`path_escape`、`symlink_cycle`、`unsupported_format`） |
| `POST` | `/api/library/sources/folders/import` | 复用 `import_book_named_json` 逐本导入并按目录树写入分组 |
| `POST` | `/api/library/sources/folders/watch` | 开启/关闭监视 |
| `POST` | `/api/library/sources/folders/revoke` | 立即撤销授权并停止监视（已入库书籍与原目录文件保留） |
| `POST` | `/api/library/sources/folders/rescan` | 重扫所有已开启监视且未撤销的租约 |
| `POST` | `/api/library/sources/folders/retry-group` | 仅重放失败的分组写入意图，零重复入库 |

不变式：
- 只保留受管副本，永不修改或删除原目录文件。
- AutoDown 书包目录（`*.ad` 或含 `book.ad` / `book.json`）作为**一部书**处理；向 `import_book_named_json` 传 `source_name = ""` 以走目录入口。
- 分组写入失败（支持 `AUTO_READER_FAIL_GROUP_WRITE=1` 测试钩子）时保留已入库书籍，任务标为 `imported_group_pending`，经 `retry-group` 单独补写分组。

### 3.3 OPDS / Calibre-Web 与 PSE 在线流式

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/library/sources/opds` | 列出已配置在线书库 |
| `POST` | `/api/library/sources/opds/add` | 添加书库（凭据写入 `host-creds.json`） |
| `POST` | `/api/library/sources/opds/remove` | 移除书库记录 |
| `POST` | `/api/library/sources/opds/browse` | 抓取 Atom XML（`401/403` 返回 `auth_required`；`seen_urls` 命中返回 `pagination_cycle`；跨域重定向剥离 `Authorization`） |
| `POST` | `/api/library/sources/opds/download` | 下载至暂存、校验 SHA-256 并交 `import_book_named_json` 入库与去重 |
| `POST` | `/api/library/sources/opds/subscribe-sync` | 幂等订阅同步（重复执行 `added: 0`） |
| `POST` | `/api/library/sources/opds/pse/open` | 创建 PSE 在线流式会话（`online_stream: true`, `downloaded_offline: false`） |
| `POST` | `/api/library/sources/opds/pse/page` | 按页拉取（取消后返回 `stream_cancelled`，不再发 HTTP 请求） |
| `POST` | `/api/library/sources/opds/pse/cancel` | 取消流式会话 |

### 3.4 网页/小说剪藏与系统分享一次性收件箱

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/api/library/sources/web/preview` | 用 `html5ever` 解析标题、摘要及章节链接 |
| `POST` | `/api/library/sources/web/import` | 仅抓取选定章节，剥离 `<script>`/`<style>`/`<iframe>`/`<form>` 与所有事件属性，打包无脚本 EPUB 3 入库；任一选中章节失败返回 `chapter_fetch_failed`，零残书写入 |
| `POST` | `/api/library/sources/inbox/enqueue` | 按 `operation_id` 幂等登记外部 URL |
| `GET` | `/api/library/sources/inbox` | 查询收件箱队列 |
| `POST` | `/api/library/sources/inbox/drain` | 一次性消费未处理条目并置 `drained: true` |

### 3.5 Audiobookshelf 媒体目录、离线缓存与分集进度

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/library/sources/abs` | 列出服务器 |
| `POST` | `/api/library/sources/abs/add` | 添加服务器（Bearer 存 `host-creds.json`） |
| `POST` | `/api/library/sources/abs/sync` | 同步 `/api/libraries` |
| `POST` | `/api/library/sources/abs/play` | 建立播放会话 |
| `POST` | `/api/library/sources/abs/offline` | 下载分集音频至 `sources-v1/abs-offline/` 并记录 SHA-256 |
| `POST` | `/api/library/sources/abs/progress` | 按 `(server_id, item_id, episode_id)` 保存并尽力 PATCH 服务端位置 |
| `GET` | `/api/library/sources/abs/progress` | 按三元组读取独立分集进度与离线路径 |

### 3.6 整库备份、隔离恢复、数据目录迁移与可重建缓存

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/api/library/backup/create` | 生成 `reader-backup/v1` ZIP 快照与 `manifest.json`；快照期间检测 `library.json`/`library-catalog.json` 变更则返回 `snapshot_changed` 拒绝混合快照 |
| `POST` | `/api/library/backup/preflight` | 校验格式、相对路径防越界（`path_traversal`）、条目唯一性（`duplicate_entry`）、展开预算（`expansion_budget_exceeded`）、逐项 SHA-256（`digest_mismatch`）、批注引用完整性（`dangling_annotation_ref`）及剩余空间（`insufficient_space`） |
| `POST` | `/api/library/backup/restore` | 拒绝覆盖活动库（`target_must_be_isolated`）；在目标目录 `.restore-stage-*` 中暂存、将 `library.json` 相对 `managed_path` 重写为目标绝对路径、支持 `fail_stage: "before_commit"` 回滚（`interrupted_before_commit`）、提交后写入 `restore-verified.json` |
| `GET` | `/api/library/backup/data-root` | 返回 `active_root`、`env_override`、`config_path`、`previous_root` |
| `POST` | `/api/library/backup/migrate` | `AUTO_READER_DATA` 激活时拒绝虚假迁移（`env_override_active`）；`confirm: false` 仅预览；`confirm: true` 复制并校验、重写路径、写 `restore-verified.json` 与 `~/.autoreader-root.json` |
| `GET` | `/api/library/backup/cache/scan` | 统计可重建缓存：`library-search`、`uploads-v1/staging`、`sources-v1/staging`、`session-cmds`、`*.tmp` |
| `POST` | `/api/library/backup/cache/clear` | 仅删除所选可重建缓存；不动受管原件、批注与 `exports/` 备份 |

## 4. `reader-backup/v1` 格式与排除边界

- 包含：`books/`、`annotations/`、`covers/`、`reading/`、`audio-pairings/`、`managed-audio/`、`fonts/`、`format-books/`、`format-proj/`、`prefs/`、`tr-book-prefs/`、根目录 `*.meta.json` 与 `*.epubmeta.json`、`library.json`（相对 `managed_path` 重写）、`removed.jsonl`（相对 `record.managed_path` 重写）、`library-catalog.json`、`library-catalog-trash.json`、`library-shelves.json`、`library-metadata.json`、`library-metadata-sources.json`、`preferences.json`、`keybindings.json`、`focus-prefs.json`、`reading-stats.json`、`notebook-sources.json`、`quote-refs.json`、`annotation-toolbar.json`、`ann-replace-ops.json`。
- 排除：`sources-v1/`、`uploads-v1/`、`session-cmds/`、`library-search/`、`exports/`、`import-staging-016/`、`assist-cache/`、`assist-scope-grants/`、`assist-query-audit/`、`locator-proposals/`、`sessions.json`、`translation-settings.json`、`jade-handoffs.json`、`restore-verified.json`、任何 `*.tmp`/`*.bak`/`*.part`、含 `host-creds`/`token`/`secret` 路径文件及 **Notes 共享笔记正文**（`manifest.json` 固定携带 `excluded_notes_notice`）。

## 5. 已知边界（Plan §10）

- 维持受管副本语义，不实现上游原地阅读与删源传播。
- 登录态网页剪藏、浏览器扩展、邮件转发、Calibre 直推插件、付费可信配对、凭据云同步及 OS 级系统分享接收端（由 `READER-021` 接管）保留为显式后续差距。
