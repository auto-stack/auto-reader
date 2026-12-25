---
plan_id: READER-019
status: archived
feature_name: 书源、传输与数据管理
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-26
plan_revision: 1
current_step: 10
total_steps: 10
base_branch: main
base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7
depends_on: [READER-012, READER-014]
supersedes_spec_components: [docs/specs/reader/real-library.md, docs/specs/reader/library-workspace.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/sources-and-backup.md]
touched_goals: []
---

# READER-019 · 书源、传输与数据管理

## 0. 变更摘要

把文件夹、网络书目、网页与附近设备接到同一套导入流程。给读者一条可验证的整库备份、恢复和换目录路径。以下为 r1 实施草案，现有书库合同仍生效。

## 1. 目标

1. 读者能选择来源、预览待导入内容、取消或重试，看到逐本结果。成功后能从正式书架打开原书，失败时不会留下假书卡。
2. 断网、关闭窗口和重启都能说明任务状态。读者可停止监视某个文件夹，已入库的书和源文件均保留。
3. 在另一空数据目录恢复后，原件、分组、进度、书签、批注仍相互对应。恢复前能预见影响，未成功切换时仍能使用原库。

## 2. 架构方案

书架或偏好面板 → 授权的来源适配器 → 持久化传输任务 → 私有暂存文件 → 现有格式分派和逐书去重 → 书库与分组读回 → 打开阅读。备份经独立快照和恢复预检流程发布，禁止用普通导入重建整库 ID。019 负责书源和本机可恢复性，[020](020-sync-and-integrations.md) 使用已核验的对象清单实现副本同步。两条队列可共用传输面板，回执、重试和提交语义独立。

## 3. 技术栈

业务与页面沿用 AutoLang `.at`、AutoUI 及现有受管书库。目录授权、文件流、HTTP、ZIP 与局域网传输先验证双端公共接口，再选择有明确许可和资源上限的库。网页只拿授权文件或句柄，桌面由宿主实施目录访问。禁止手改生成的 Rust 或 Vue 产物，运行时不依赖 Readest。

## 4. 需求分析与背景调查

依据[合并设计](../design/10-readest-delivery.md)、[路线 019](../roadmap-v0.6.md#reader-019)、[总设计 §4～7](../design/01-product-design.md)、[范围归属](../research/readest/ownership.md)及[固定矩阵](../research/readest/capability-matrix.md)。用户要求为每项实现列出源码参照、提前生成并集中管理界面图。本阶段只写计划和设计。涉及其他仓库的必要改动与本地提交沿用已有授权，具体修改归对应仓库维护者。测试使用隔离书库、授权样书与受控服务。外部分享不得自动向真实设备或联系人发送内容。

- [书架 ImportSelected](../../src/front/pages/bookshelf.at#L1008) 按本地路径或浏览器 `local_id` 分流。[上传终结](../../src/back/uploads.at#L392) 已有一次性票据、取消和清理告警。[import_book_named_json](../../src/back/library.at#L731) 识别受管格式和 AutoDown 目录，目前不做通用递归扫描。
- [真实书库](../specs/reader/real-library.md) 保留 `book_id/source_hash`、受管原件、单文件写后读回和移除登记。[工作区](../specs/reader/library-workspace.md) 用独立目录侧车记录封面、分组与筛选。单文件 `.bak` 无法代替整库恢复。
- [共享笔记](../specs/reader/notebook-and-interoperability.md) 的正文和修订归 Notes。019 只备份 Reader 持有的数据。恢复后按原有授权重新联接，不把服务不可达显示成零笔记。
- 012、014 已归档。016 提供新格式及流式页适配，017 提供播放，018 提供分组和元数据写入合同，021 提供系统打开与平台验证。可先用已交付格式、平级分组开发。T-00 锁定各自版本，未具备的联合功能保持待验。与 018、020 顺序修改 `api.at`、`library.at`、`bookshelf.at`、`settings.at` 与共享规格。

## 5. 详细设计

[图 20 传输恢复](../design/reader-ui/20-recovery.png) · [按操作放大](../design/reader-ui/index.html#20-recovery)。左上、右上、左下、右下依次为目录授权、取消传输、恢复失败、深色传输队列。授权仅限指定目录。取消前说明已完成项的去向。恢复校验失败展示未覆盖的原库及可查原因。深色队列同时给出进度、文字和可恢复操作。

### 界面先行

[12 书源与备份设计稿](../design/reader-ui/12-sources.png) 与 [02 书库状态](../design/reader-ui/02-library-states.png)、[04 偏好与工具](../design/reader-ui/04-tools.png) 在[同一图册](../design/reader-ui/index.html)维护。图中示例数据用实际状态替换。所有新增或改版界面均须先用生图功能出图、存入 `docs/design/reader-ui/`、登记提示词和图册，再在本节引用后实施。图 20 补充授权、取消、恢复失败和夜间队列。未覆盖的窄屏变体按此顺序补图。沿用[主题合同](../specs/theme-adoption.md)。

| 图 12 位置 | 读者任务 | 必须可观察的变化 |
|---|---|---|
| 左上 | 选择目录、预览层级、开启或关闭监视 | 文件数、跳过原因、授权有效期和最近一次检查结果随真实扫描变化 |
| 右上 | 打开 OPDS 或 Calibre、翻页、下载或订阅 | 当前目录、来源、已入库标记和失败重试与服务响应一致 |
| 左下 | 剪藏网页、选择章节、接受附近传书、查看队列 | 来源、目标、进度、取消及重试逐项可见，拒收后无入库 |
| 右下 | 选择备份、预检、恢复和迁移 | 预览书数、差异、缺失项和所需空间。切换前明确确认，失败可回原库 |

图 12 右下的“笔记与批注”计数限定于本地记录，正式界面标明“共享笔记由 Notes 管理”。“保留两份”在整库恢复时表示原库和新库分别保留，不能把冲突记录悄悄写回原库。选择部分数据时先计算必需的书籍与来源依赖，无对应书目的批注不能单独恢复。左上格式按钮由 016 的真实支持清单生成。

### Readest 模块到 Reader 的实现映射

以 `D:/autostack/readest` 的 `v0.12.16 / 3cc39ad7` Git 对象为只读依据。链接固定到符号所在行。行号指上游实现，表中新增 `.at` 模块均为拟建。编号省略 `RDT-`，跨引只计原主行。

| 对标项 | 上游入口与后续调用 | Reader 落点、差异与验收 |
|---|---|---|
| C01-001～005、055 | [useDragDropImport.handleDroppedFiles](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/hooks/useDragDropImport.ts#L30) 与 [ImportFromFolderDialog.handleConfirm](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/ImportFromFolderDialog.tsx#L297) 分开收集输入。[runFolderImport](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/page.tsx#L1675) 过滤后经 [importBooksRun](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/page.tsx#L941) 调 [ingestFile](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/ingestService.ts#L153) | `bookshelf.at` 接拖放和选择，新增 `src/back/source_folders.at` 对目录按格式、大小、层级预览，复用 `uploads.finish_book` 或受管导入。V-01 |
| C01-006、007 | [useAutoImportFolders.run](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/hooks/useAutoImportFolders.ts#L44) 在挂载和回前台时防抖，[autoImportFromWatchedFolders](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/page.tsx#L1094) 过滤已有文件 | 监视按授权根重扫，保留副本。上游原地阅读与删除语义不沿用。V-01 |
| C06-001～004、006、007 | [CatalogManager.handleAddCatalog](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/opds/components/CatalogManager.tsx#L448)、[loadOPDS](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/opds/page.tsx#L215) → [fetchWithAuth](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/opds/utils/opdsReq.ts#L352)。[handleDownload](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/opds/page.tsx#L568) 下载入库。[syncSubscribedCatalogs](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/opds/autoDownload.ts#L306) 按目录调用 [checkFeedForNewItems](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/opds/feedChecker.ts#L352) | 新增 `src/back/source_opds.at` 和 `src/front/components/source_catalog.at`。支持搜索、分页、订阅、Standard Ebooks 及 Calibre-Web 实例。目录凭据只保存宿主引用，020 仅接非敏感字段。V-02 |
| C04-013、C06-005 | [handleStream](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/opds/page.tsx#L728) 创建临时书，参照 [createPseStreamPageLoader](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/opds/pseStream.ts#L38) 按页取数 | 019 拥有目录、资源及取消，016 消费页序和局部缓存。流式内容标明在线，未完整下载不列为离线原件。V-02 |
| C06-008 | [Calibre 插件 push_books 与 get_upload_url](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-calibre-plugin/api.py#L349) 区分书目与文件上传 | 验证书目、原件和自定义列的交接边界。直接推送插件另需服务协议，不以 OPDS 通过代替。V-02 |
| C01-008～010、C06-017～018、022 | [handleClipWebPage](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/page.tsx#L1329) → [convertToEpubWithWorker](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/send/conversion/conversionWorker.ts#L72) → [convertToEpub](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/send/conversion/convertToEpub.ts#L608)。[ImportNovelDialog.startDownload](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/ImportNovelDialog.tsx#L173) 消费 [fetchNovelToc](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/novel/novelImport.ts#L248) 所选章节并调用 [downloadNovel](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/novel/novelImport.ts#L368) | 新增 `src/back/source_web.at`，先展示标题和选章，抽取正文与可用资源，生成无活动脚本的 EPUB，交给既有 EPUB 校验。V-03 |
| C01-011～013、C06-019 | [clipAndImport](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useClipUrlIngress.ts#L85) 与 [drainInbox](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/send/inboxDrainer.ts#L46) 将来源转为导入意图 | 给 021 的系统分享提供一次性接收合同。浏览器扩展、邮件与登录页另列条件，禁止读取用户现有浏览会话。V-03 |
| C06-016、020、023 | [resolveBookSendFile](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/localsend/bookFile.ts#L31) → [sendLocalSendFiles](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/localsend/service.ts#L63)，接收端 [onFileDone](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/localsend/LocalSendManager.tsx#L238) 调用导入。借鉴 [processQueue](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/transferManager.ts#L405) 和 [loadPersistedQueue](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/transferManager.ts#L723) 的持久队列 | 新增 `src/back/source_transfers.at`、`src/front/components/source_queue.at`，对接授权的 LocalSend 兼容收发。在本地任务记录中分清收完、入库、收件方回执。V-04 |
| C04-012、C06-015、C07-015 | [syncAbsServer](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/audiobookshelf/librarySync.ts#L281)、[openPlaybackSession](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/audiobookshelf/client.ts#L321) 与 [downloadAbsForOffline](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/audiobookshelf/offline.ts#L56) 分开处理目录、会话和离线文件 | 新增 `src/back/source_abs.at`。以服务器、图书、分集三元组去重，交给 016 配对和 017 播放，回传位置限定到对应分集。V-04 |
| C01-034 | [BackupWindow.handleBackup](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/BackupWindow.tsx#L91) → [saveBackupFile](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/backupService.ts#L791)，参考 [sanitizeSettingsForBackup](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/backupService.ts#L142)、[validateBackupStructure](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/backupService.ts#L535) 与 [restoreFromBackupZip](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/backupService.ts#L548) | `settings.at` 挂载新增 `src/front/components/backup_panel.at`，新增 `src/back/library_backup.at` 校验本应用清单并恢复到隔离目录。禁止按时间直接覆盖活动库。V-05 |
| C01-042、044、C07-038 | [handleStartMigration](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/MigrateDataWindow.tsx#L190)、[scanCache](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/CacheManagerWindow.tsx#L74) 和 [handleConfirmClear](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/CacheManagerWindow.tsx#L125) | 在备份面板复用预检和目标选择。只列可重建缓存。固定版发布的缓存能力有移动端限制，桌面扩展按本产品新增验。V-06 |

### 提交、重试与恢复

1. 新增 `src/back/api.at` 下 `/api/library/sources/*` 与 `/api/library/backup/*`。来源记录保存版本、来源 ID、授权引用、筛选和游标。任务按来源、条目标识、修订和目标书库区分，持久记录 `queued → transferring → verified → importing → committed`。另有取消、等待授权、重试和清理警告。重启先对照原件和索引核实是否已提交，避免丢回包后重复导入。
2. 手动与监视扫描复用同一过滤器。目录授权撤销立即停止新扫描。监视只在允许时工作，启动和回前台补扫，拒绝越界路径和循环链接。AutoDown 书包作为一部作品处理。源文件删除不传播至受管库。分组写失败保留成功书籍，展示“已导入，分组待重试”，只重放分组意图。
3. 目录 URL、分页及重定向受同一来源策略约束。仅向经授权的服务提供必要认证。公开剪藏与用户明确添加的局域网服务分开处理，禁止自动继承其他来源的请求头。限流可延迟重试，授权失效等待读者处理。拒收、取消和窗口关闭释放临时句柄，已提交项目保留。队列日志无正文和凭据。
4. 备份按照稳定快照生成 `reader-backup/v1` 清单及 ZIP。清单逐项记录逻辑路径、长度、摘要、来源修订和对象关系。包括受管原件、移除登记与可恢复资产、目录侧车、封面、阅读态、书签、Reader 本地标注、允许迁移的偏好及资源。排除命令、临时票据、绝对路径依赖、账号密钥和 Notes 正文。快照期间若检测到版本变化则重试或提示，禁止发布混合版本。
5. 预检验证版本、条目唯一性、相对路径、展开预算、摘要、索引及定位引用。只向新目录写入，重建目标路径和必要缓存。逐书读回后由用户确认切换。切换前停写并核实原库版本，留存旧库和切换记录，启动时只选择经验证的完整目录。失败和取消不删除任何旧库。环境变量强制指定目录时明确说明优先级，禁止显示虚假的迁移成功。旧书库无版本记录时保持原读法。

### 规范增量

| ID | 目标路径 | 现行 → 拟交付 | 验收 |
|---|---|---|---|
| SD-01 | `docs/specs/reader/real-library.md` | 单书导入及单文件备份 → 多入口复用同一受管事务、快照和恢复身份 | AC-01、03 |
| SD-02 | `docs/specs/reader/library-workspace.md` | 选择、逐本反馈 → 来源、订阅、队列和失败恢复 | AC-01、02 |
| SD-03 | `docs/specs/reader/readest-interface-parity.md` | 既有书架和导入 → 图 12 的操作、状态与平台差异 | AC-04 |
| SD-04 | `docs/specs/reader/sources-and-backup.md`（新） | 无来源协议 → 来源租约、任务回执、快照格式、撤销与恢复 | AC-01～03 |

交付后另更新跨计划设计、路线 019、图册实机对照和能力归属表。设计阶段不改现行规格。

## 6. 测试设计

全部未执行。T-00 用本地自制样书和隔离网络固定文件大小、章节数、页数、解压、下载、超时及重试预算，超限必须构造失败用例。T-01 新建 `tests/product/verify_sources_backup.py`，由后续各步骤补充用例。预定命令在 PowerShell 中将 `$AutoBin`、`$ToolchainRoot`、`$Out` 设为实测工具、工具链根目录和本轮独立输出目录后分别运行，任一进程失败立即停记。

~~~powershell
foreach ($p in 'vue','vm') {
  python -B tests/product/verify_sources_backup.py --profile $p --auto-bin $AutoBin --out-dir "$Out/sources-$p"
  if ($LASTEXITCODE) { throw "sources $p" }
}
foreach ($s in 'vm','rust') {
  python -B tests/product/verify_import_transport.py --server $s --auto-bin $AutoBin --toolchain-root $ToolchainRoot --out-dir "$Out/import-$s"
  if ($LASTEXITCODE) { throw "import $s" }
}
~~~

| ID | 实际任务与反例 | 独立观测 |
|---|---|---|
| V-01 | 目录含同名异书、字节相同的两份书、坏书与包含多章的 AutoDown 书包。拖放、过滤、按树分组、重启补扫、撤销授权。令分组写入失败后重试 | 比对实际目录、逐条清单、书架 ID 和原件摘要。重复项仅入库一次，书包子章不拆书，停监视后新书不入库。原目录不变 |
| V-02 | 真实隔离 OPDS 与 Calibre-Web 目录执行登录、搜索、翻页、下载、订阅更新。另测循环分页、认证失效、重复条目、损坏附件、PSE 断页 | 服务访问记录、游标、可打开受管书、页序与取消后请求数。订阅重复运行无副本，失败项可恢复，流式内容不误报已下载 |
| V-03 | 受控网页与三章小说选第 1、3 章，取消后重试，替换第二个选中章节为坏响应，测试系统分享重放 | 对照成书目录和正文，未选章无正文，失败明确且未发布残书。无脚本执行，无跨域认证信息传递 |
| V-04 | 两个隔离端传送同一 EPUB，先拒收后接受，再中断重启、重复回执。隔离 Audiobookshelf 两集切换与离线播放 | 发送与接收端状态独立可查，摘要一致、只入库一次。分集 ID、播放位置、离线文件与回执一致 |
| V-05 | 混合库含 TXT、MD、EPUB 重复原句、PDF 页书签、AutoDown 两修订和已移除书。备份至新根并重开。注入坏清单、越界条目、摘要漂移、空间不足、切换中断 | 独立解析 ZIP，核对书目、封面、索引、原件逐字及各锚回访。凭据与 Notes 正文均缺席。失败后旧库逐项不变，拒绝切换不完整目标 |
| V-06 | 迁移中取消、强制数据目录、缓存清理及重建。图 12 四区在网页和桌面分别操作，含 1200×800、480×900、明暗、键盘、输入法和焦点恢复 | 实际数据根、可用缓存空间、重开原书与控件截图。缓存清理不改原件、批注和备份。已交付导入回归由原脚本独立出结果 |

测试报告逐平台列输入、命令、工具及代码版本、耗时、截图、请求摘要和失败恢复。桌面用正式窗口，网页用浏览器实际授权路径。会话授权与持久授权分列。模拟响应只证明相应协议分支，外部服务、设备和扩展缺证单列。必验任务未跑、超时或无有效断言均不得判通过。

## 7. 验收标准

- AC-01（work，V-01）目录、拖放与监视进入同一事务，分组和失败可恢复，原件与旧身份不变。
- AC-02（work，V-02～04）真实目录、选章、局域网收发与媒体入口能完成任务，取消、重复、重启均有可核回执，已承诺的联合范围逐项实测。
- AC-03（work，V-05～06）新根可读回全部受支持对象，恢复失败与缓存清理不破坏原库。
- AC-04（work，V-01～06）双端界面、既有导入回归及图册对照完成，宿主限制明确。
- AC-05（review）独立上下文在冻结提交复演必验任务和失败恢复，逐项核对 SD 与移交范围。
- AC-06（merge）合入后的实际组合复验通过，正式规格与报告、路线、归档一致。

## 8. 执行步骤

拟用 `D:/autostack/.wt/reader-019/auto-reader` 和 `codex/reader-019-dev`。主检出只维护计划，实施与独立复审按顺序使用同一工作树。若有任务跟踪器，按 T 编号登记依赖、责任人、验收证据和移交状态。

- [x] T-00 work，无前置。按 §4 与 §5 固定上游参考状态、图稿、格式支持表、目录与网络授权、资源预算及依赖版本。登记 AC-01～04 的必验范围。
- [x] T-01 work，依赖 T-00。建 `source_transfers.at`、API、队列组件和测试驱动，以中断后重试验证 V-04 的任务状态与回执，AC-02。
- [x] T-02 work，依赖 T-01。接 `source_folders.at`、选择端口与 `ImportSelected`，完成 V-01、AC-01。
- [x] T-03 work，依赖 T-01 和 016 页接口。接 `source_opds.at`、`source_catalog.at`，完成 V-02、AC-02。
- [x] T-04 work，依赖 T-01 和媒体、分享接口。接 `source_web.at`、`source_abs.at`、邻近设备收发，完成 V-03～04、AC-02。
- [x] T-05 work，依赖 T-02～04。实现 `library_backup.at`、`backup_panel.at` 与目录切换，完成 V-05～06、AC-03。
- [x] T-06 work，依赖 T-05。完成 SD-01～04 和图册对照，双端运行 §6 组合并保留失败记录，AC-04。
- [x] T-07 work，依赖 T-06。以 `docs/reports/reader-019-sources.md`（新）记录 AC-01～04、版本、复演方式、差异和后继。
- [x] T-08 review，依赖 T-07。暂停改动，独立复审写 `docs/reviews/reader-019-r1.md`（新），AC-05。
- [x] T-09 merge，依赖 T-08 通过。主干合并复验、更新规格和导航，归档计划及回执，AC-06。

## 9. 复审记录

2026-12-22 · stage: new · plan_id: READER-019 · plan_revision: 1 · outcome: pass · next: work T-00。仅登记起草与源码核对，实施、产品验收和独立复审均未执行。
2026-12-26 · stage: review (r1) · commit: 02f5a483c2cee1902323820c6b3fbf4270a789cc · outcome: needs_fix (3 MAJOR, 5 MINOR) · record: docs/reviews/reader-019-r1.md
2026-12-26 · stage: review (r2) · commit: 3d66e6b072fa1a7566ea7748662799352789f0dd · outcome: PASS (all r1 MAJOR #1–#3 & MINOR #1–#5 CLOSED; MINOR-r2 #1 1-char binary SHA typo fixed at archive) · record: docs/reviews/reader-019-r2.md · evidence: docs/plans/evidence/019/ (gate-vue 9/9 PASS 10.088s, gate-vm V-06c PASS 6.266s, gate-import 30/30 PASS) · report: docs/reports/reader-019-sources.md

## 10. 待澄清事项

- T-00 由 Reader、宿主和网络模块维护者用隔离样本确认目录句柄能否跨重启、是否可监听局域网及是否支持写入新数据根。缺能力要登记具体仓库、复现和交付版本，保持相关用例待验。
- C01-006 原地阅读涉及删除语义，仍采用受管副本。登录态剪藏、扩展、邮件、Calibre 插件直推、付费可信配对、凭据同步及平台受限功能保留为显式差距。产品负责人确认授权和兼容条件后再修订对应验收，不计全行完成。
- 目录分组、PSE 与播客须在 T-00 对照 016～018 实际合同。021 消费系统分享入口时，由双方记录各平台验收范围，不能以桌面文件选择代替系统集成。
