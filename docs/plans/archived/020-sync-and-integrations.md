---
plan_id: READER-020
status: archived
feature_name: 跨设备同步与开放生态
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-26
plan_revision: 1
current_step: 0
total_steps: 10
base_branch: main
base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7
depends_on: [READER-011, READER-012, READER-013, READER-014, READER-019]
supersedes_spec_components: [docs/specs/reader/real-library.md, docs/specs/reader/reading-preferences.md, docs/specs/reader/notebook-and-interoperability.md, docs/specs/reader/notes-featurepack-host.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/sync-and-integrations.md]
touched_goals: []
---

# READER-020 · 跨设备同步与开放生态

## 0. 变更摘要

为两个独立数据目录之间的续读、书库和批注同步建立可复演合同。先用 019 的可恢复快照保护现有书库，再验证离线、重试、冲突、云端清理和第三方互通。r1 仅是实施草案。

## 1. 目标

- 在甲设备阅读、标注和改分组，乙设备能取回书与原文位置。个性化屏幕设置留在本机。
- 在断网时两端都可写。重连后查看变更，遇到不兼容的版本可选择保留本机、远端或稍后处理。重复同步不会重复建书或复活已删除批注。
- 读者控制同步目标、数据类别、频率和外部导出。断开服务后仍可完整地使用本地阅读。

## 2. 架构方案

本地提交与版本登记 → 可重放的变更记录 → 每个目标独立的发件队列 → 远端对象及版本清单 → 拉取暂存、校验与合并 → 经现有书库接口发布 → 读回后确认游标。Reader 同步原件、书目、进度、Reader 本地标注与来源。Notes 通过自己的通道管理共享正文、修订、权限及回执。外部阅读器协议和单向摘录导出使用单独适配器，禁止将第三方回执当成书库已同步。

## 3. 技术栈

沿用 AutoLang `.at`、AutoUI、正式文档宿主和 Notes FeaturePack。网络、授权与本机凭据保管使用已维护的系统接口和服务 SDK。T-00 检查两端公开能力与许可，缺失能力交对应仓库维护者。运行时不加载 Readest，不直接迁入 React、Tauri 或 Supabase 架构，不手改生成代码。

## 4. 需求分析与背景调查

输入来自[合并设计](../design/10-readest-delivery.md)、[路线 020](../roadmap-v0.6.md#reader-020)、[产品总设计 §4～7](../design/01-product-design.md)、[能力归属](../research/readest/ownership.md)和[发布矩阵](../research/readest/capability-matrix.md)。按用户要求记录具体代码和预先生成的界面图。此次仅做设计，跨仓的必要改动和本地提交沿用已有授权。联调使用隔离账户、自建测试服务和自制书籍，不上传用户资料，不向真实用户发送内容。

- 当前 [put_reading_json](../../src/back/library.at#L1140)、[put_annotations_json](../../src/back/annotations.at#L591)、[prefs_set_json](../../src/back/prefs.at#L902) 和 [catalog_books_op_json](../../src/back/catalog.at#L1141) 以本地单写者持久化。写后读回无法解决两个离线副本争写的问题。参见[真实书库](../specs/reader/real-library.md)、[阅读偏好](../specs/reader/reading-preferences.md)。
- [本书笔记本](../specs/reader/notebook-and-interoperability.md) 将本地注释与共享正文分开。[sh_import](../../src/back/sharedio.at#L532) 处理经核验的显式回导。[FpRevisit](../../src/front/pages/reading_page.at#L4968) 按来源返回原句。两者均不可当作后台同步入口。参见[共享组件](../specs/reader/notes-featurepack-host.md)和 [012 复审范围](../reviews/reader-012-r2.md)。
- [019](019-sources-and-backup.md) 的快照、恢复、来源表示与任务回执须先在隔离环境通过。015 提供统计和阅读主题，016 提供新增定位类型，017 提供个人词典，018 提供书架字段及深链。T-00 可提前检查接口。真实写入需锁定各接入版本，共享的 `api.at`、`library.at`、`settings.at`、`reading_page.at`、目录和标注模块由各计划顺序交接。021 负责移动回前台、系统注册和发布验证。

## 5. 详细设计

[图 21 设备授权](../design/reader-ui/21-devices.png) · [按操作放大](../design/reader-ui/index.html#21-devices)。左上、右上、左下、右下依次为授权范围、同步暂停、失联重试、断开服务。连接前可选择数据范围。暂停保留排队数据，失联明确本机写入结果和重试入口。解除授权与删除云端文件分开，断开后核实本地原书仍可读。

### 界面先行

以[13 同步与集成](../design/reader-ui/13-sync.png)为主，参看[04 工具与偏好](../design/reader-ui/04-tools.png)、[07 窄屏与夜读](../design/reader-ui/07-night.png)、[12 来源与备份](../design/reader-ui/12-sources.png)和[主题合同](../specs/theme-adoption.md)。新增或改版界面均须先用生图功能出图、在 `docs/design/reader-ui/` 集中保存并登记提示词、[图册](../design/reader-ui/index.html)及本节引用，再开始实现。图 21 补充授权、暂停、失联和断开。未覆盖的冲突和窄屏变体按同一规则补图，图中文字和账号均为示意。

| 图 13 位置 | 交互 | 读回与错误反馈 |
|---|---|---|
| 左上 | 选择目标、连接、勾选类别和方向、立即同步 | 连接通过与实际数据传完分别显示。换账号须核对目标书库，关闭类别后不再发新任务 |
| 右上 | 查看逐目标队列、暂停、取消、重试和最后成功时间 | 失败按对象保留，另一目标的成功不能清空失败记录 |
| 左下 | 对比两端设备、章节、引文上下文与修订，选择进度或暂缓 | 提交前复查版本，已变化时重开冲突，暂缓不移动当前正文 |
| 右下 | 连接或停用 KOReader、Readwise 等，预览将离开设备的字段 | 只显示适用动作、实际回执、拒绝和重新连接入口，清楚区分单向导出和双向同步 |

图 13 左上单选按钮切换正在配置的服务，切换面板不能替读者停用其他已授权目标。左下用本机第三章 32% 与平板第五章 54% 说明冲突。分别选择、暂缓、切换账户后再确认，核对选择第三章时能主动回读，避免按较大百分比强行前进。

### Readest 参考实现与迁移边界

参考 `D:/autostack/readest` 的 `v0.12.16 / 3cc39ad7` 只读 Git 对象。以下永久链接定位到实际符号。上游的文件同步、云副本和外部服务分别落实到 Reader 数据合同。RDT 编号省略前缀，关联行不重复计功。

| 对标项 | 上游源码与调用路径 | 拟新增模块、差异及验证 |
|---|---|---|
| C07-001、009 | [useLibraryFileSync](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/hooks/useLibraryFileSync.ts#L33) → [runFileLibrarySyncPass](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/runLibrarySync.ts#L141) → [syncOneBackend](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/runLibrarySync.ts#L75) → [FileSyncEngine.syncLibrary](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/engine.ts#L540)。另核账号云的 [useSync.syncBooks](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useSync.ts#L283) | 新增 `src/back/sync_coordinator.at`，检查本地索引完整再按目标串行处理，汇总所有目标的结果。停用时无隐式云端回退。V-01、02 |
| C07-002、003、035 | [SyncCategoriesSection](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/user/components/SyncCategoriesSection.tsx#L87)、[isSyncCategoryEnabled](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/syncCategories.ts#L127)、[SETTINGS_WHITELIST](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/adapters/settings.ts#L36)、[buildRemotePayload](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/wire.ts#L71) | 新增 `src/back/sync_wire.at` 对上传和接收同时列入允许字段。来源凭据、视口尺寸、宿主模式、临时票据和本机路径禁止同步。V-01、04 |
| C07-004、007、039 | [createFileSyncProvider](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/providerRegistry.ts#L76) 选择 [FileSyncProvider](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/provider.ts#L52)。参考 [createWebDAVProvider](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/providers/webdav/WebDAVProvider.ts#L80)、[createS3Provider](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/providers/s3/S3Provider.ts#L437) 与 [buildBookDirPath](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/layout.ts#L63) | 新增 `src/back/sync_files.at` 定义目录、对象读写和版本比较适配器。用独立 Reader 版本目录，绝不写进 Readest 现有数据根。V-01、02 |
| C07-005、006、008 | [GoogleDriveProvider.uploadStream](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/providers/gdrive/GoogleDriveProvider.ts#L714)、[OneDriveProvider.uploadStream](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/providers/onedrive/OneDriveProvider.ts#L237)、[createICloudProvider](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/providers/icloud/ICloudProvider.ts#L67) | 复用文件适配器，分别处理对象 ID、分段传输、授权撤销及设备文件未下载。Apple 目标仅在具有相应权限的平台验。V-01 |
| C07-002、022 | [publishReplicaUpsert](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/replicaPublish.ts#L20) 与 [publishReplicaDelete](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/replicaPublish.ts#L86) 发布副本。[markDirty](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/replicaSyncManager.ts#L129) → [flushBatch](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/replicaSyncManager.ts#L159)，[pull](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/replicaSyncManager.ts#L236) 与 [replicaPullAndApply](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/replicaPullAndApply.ts#L306) 处理增量 | 新增 `src/back/sync_journal.at`。借鉴仅确认发送时快照的做法。Reader 必须在本地持久化成功或持久登记冲突后推进连续游标。V-02、03 |
| C07-022、035 | [useFileSync.pullNow](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useFileSync.ts#L426) → [pullBookConfig](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/engine.ts#L301) → [mergeBookConfig](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/merge.ts#L70) 和 [mergeNotes](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/merge.ts#L34)。另看 [applyRemoteProgress](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useProgressSync.ts#L260) | 新增 `src/back/sync_merge.at` 按共同基线与对象身份合并，冲突交读者。上游时间戳规则仅作对照，共享正文完全委托 Notes。V-03 |
| C07-017～021 | [registerReplicaAdapter](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/replicaRegistry.ts#L58) 的类型合同可对照 [bookshelfAdapter](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/adapters/bookshelf.ts#L6)、[fontAdapter](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/adapters/font.ts#L46)、[textureAdapter](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/adapters/texture.ts#L34)、[dictionaryAdapter](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/adapters/dictionary.ts#L95)、[opdsCatalogAdapter](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/adapters/opdsCatalog.ts#L70)。统计另走 [pushStats](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/statistics/statsSync.ts#L32) | 新增 `src/back/sync_objects.at` 逐类登记版本、依赖、删除和回执。分组先于成员，资源先于引用，统计按会话去重。只传用户有权转移的资源。V-04 |
| C06-009、014、C07-011、025 | [useKOSync.generateKOProgress](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useKOSync.ts#L113)、[pullProgress](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useKOSync.ts#L350) 配合 [KOSyncClient.getProgress](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/KOSyncClient.ts#L208) 和 [updateProgress](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/KOSyncClient.ts#L249)。[kosync.handler](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/pages/api/kosync.ts#L12) 是转发入口 | 新增 `src/back/reader_kosync.at`，只在可逆时转换 EPUB 定位。与独立自托管兼容服务双向测试。代理存在不等于提供完整服务端。V-05 |
| C06-010～013、C07-016 | [runBookOrbitNotesPass](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookorbit/notesPass.ts#L265)、[applyAnnotationResult](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookorbit/annotationExchange.ts#L94)、[pushStatsToBookOrbit](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookorbit/statsPush.ts#L43)。另对照 [KOReader 插件 openLibrary](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest.koplugin/main.lua#L963) 与 [CrossPoint 进度 PUT](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/api/crosspoint/syncs/progress/route.ts#L15) | 对接可用的书签、个人批注和统计交换。插件浏览、特定硬件和服务端部署独立登记，不能由标准进度接口代验。V-05 |
| C07-013 | [useReadwiseSync.pushAllHighlights](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useReadwiseSync.ts#L64) → [ReadwiseClient.pushHighlights](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/readwise/ReadwiseClient.ts#L60) | 新增 `src/back/reader_exports.at`，预览书名、摘录、页和标签，用户选择后单向交付，按目标逐条记回执。V-05 |
| C05-033～034、C07-012、014、032 | [Hardcover.pushNotes](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useHardcoverSync.ts#L90)、[Notion.pushNotes](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useNotionSync.ts#L61)、[Pagebound.pushProgress](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/usePageboundSync.ts#L47)、[useDiscordPresence](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useDiscordPresence.ts#L11) | 单列阅读状态、摘录镜像与在线展示的授权粒度。Reader 不默认公开在读书目，Pagebound 不收正文。V-05 |
| C01-043、C07-036 | [StorageManager.handleDeleteSelected](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/user/components/StorageManager.tsx#L192) 与 [deleteRemoteBookDir](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/file/engine.ts#L162) 分属账号存储和文件端 | `settings.at` 预览命名空间和精确对象清单，独立确认远端移除、本机移除和暂停同步。保留回执及重试入口。V-06 |
| C01-040、052、C07-033 | [ShareBookDialog.handleGenerate](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/ShareBookDialog.tsx#L97)、[handleRevoke](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/ShareBookDialog.tsx#L214)、[useOpenShareLink](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useOpenShareLink.ts#L45) 和 [parseBookDeepLink](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/deeplink.ts#L118) | 沿 018 的对象定位核验给 021 提供系统入口。云端限时公开分享需要独立授权与撤销服务，登记为待裁定。V-06 |
| C07-024、026、010、027～029 | [runtime-config.GET](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/runtime-config.js/route.ts#L6)、[resolveCloudSyncGate](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/sync/cloudSyncProvider.ts#L130)、[账号删除 handler](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/pages/api/user/delete.ts#L7) | 本期自托管先验证自建 WebDAV、S3 兼容端和 KOSync。品牌配置、账号运营、订阅、买断、配额和注销不等同于可用的自建文件服务。V-06 |

### 数据与冲突处理

1. 在 `src/back/api.at` 新增 `/api/library/sync/*`。`src/front/pages/settings.at` 挂载新增 `src/front/components/sync_panel.at`，`reading_page.at` 挂载 `src/front/components/progress_conflict.at`。初始关闭。每个目标声明方向、对象类别、允许写入的根目录和实际支持能力，切换服务或账号不得沿用上一个目标的游标。
2. 复用 019 的对象清单和快照恢复。副本映射绑定 `目标、书库、作品、修订、来源指纹、本地 book_id`，保留源书与本地 ID 的对应关系。不能用书名、百分比或单一摘要合并强制导入的重复书。未能唯一映射时只列待匹配。接收依次校验版本、字段、长度、内容摘要、对象所属关系与原文定位，再用受管接口发布。未知版本保留原数据，禁止将读取失败传播成空库。
3. 每次变更有稳定的 `operation_id`、设备、对象、基准版本、本地序号、操作、载荷摘要和目标。写入意图先持久化，再提交本地变更并读回，最后标记待发送。重启核对状态和本地版本，重放缺失回执，禁止发送未落地的写入。对端先传原件、封面等依赖，再按条件提交版本清单。若不支持并发条件写，采用设备独立的不可变版本清单及显式合并，禁止盲写共享索引。
4. 上传确认只清除此目标的精确版本。回包丢失按原操作 ID 或远端版本读回，明确失败可重试，结果未知且没有幂等协议时先提示核对。离线和限流按退避策略恢复，授权失效、空间不足、版本冲突必须可见并停止对应写入。暂停或撤销授权停止后续请求，迟到的旧账号回包不得写入新库。
5. 以最后共同版本做三方比较。单边修改取变更，不相交的字段合并。双边定位冲突保留两条锚和上下文，不能按时钟或页码强行决胜。提交选择时复查源修订和远端版本。EPUB 走 [locator_verify_core](../../src/back/library.at#L3590)，PDF 走 [pdf_source_ok](../../src/back/pdf.at#L222)，AutoDown 走 [ad_verify](../../src/back/bookpack.at#L260)。无效锚进入待重定位。选择远端也只更新位置，不覆盖本机字体和视口。
6. 删除保留带对象版本的删除记录，旧副本不得复活。并发编辑和删除均保留待决证据，所有在册设备确认前不清理删除记录。远端单独移除后暂停该对象的自动回传并保留本地书。Reader 标注用 `annotation_id` 合并，修改内容不得调换同一句的两处位置。共享笔记仅传允许的来源映射，按设备重新授权，Notes 失败显示“等待笔记服务”，不覆盖本地批注或伪造同步成功。

### 规范增量

| ID | 目标路径 | 现行 → 拟交付 | 验收 |
|---|---|---|---|
| SD-01 | `docs/specs/reader/real-library.md` | 本地单写入 → 副本映射、离线意图与受管发布 | AC-01～02 |
| SD-02 | `docs/specs/reader/reading-preferences.md` | 全局和单书 → 可同步字段与设备本地保留项 | AC-03 |
| SD-03 | `docs/specs/reader/notebook-and-interoperability.md`、`docs/specs/reader/notes-featurepack-host.md` | 本机回导与回访 → 来源映射、跨端重授权和第三方导出边界 | AC-02～04 |
| SD-04 | `docs/specs/reader/readest-interface-parity.md` | 原有设置与阅读界面 → 图 13 的队列、冲突、撤销和集成状态 | AC-05 |
| SD-05 | `docs/specs/reader/sync-and-integrations.md`（新） | 无设备间协议 → 目标能力、数据版本、游标、冲突、移除和服务证据 | AC-01～05 |

交付后另更新设计的已交付边界、路线 020、图册实机对照及发布矩阵，每个外部服务单列成功条件。

## 6. 测试设计

全部未执行。新建 `tests/product/verify_sync_integrations.py`，准备独立设备 A、B 的数据目录、进程和受控服务，使用隔离测试身份。先跑离线故障夹具，再核对真实自建服务及具备授权的外部服务。双向交换 Vue 与桌面 AV 角色。以下为 PowerShell 预定命令，变量指向实测工具、隔离配置文件及新输出根，配置只含目标别名和授权引用。

~~~powershell
foreach ($p in 'vue','vm') {
  python -B tests/product/verify_sync_integrations.py --profile $p --auto-bin $AutoBin --targets $Targets --out-dir "$Out/sync-$p"
  if ($LASTEXITCODE) { throw "sync $p" }
  python -B tests/product/verify_notebook_interop.py --profile $p --auto-bin $AutoBin --out-dir "$Out/notes-$p"
  if ($LASTEXITCODE) { throw "notes $p" }
  python -B tests/product/verify_reading_preferences.py --profile $p --auto-bin $AutoBin --out-dir "$Out/prefs-$p"
  if ($LASTEXITCODE) { throw "prefs $p" }
}
~~~

| ID | 输入与操作 | 通过判据与独立证据 |
|---|---|---|
| V-01 | 空 B 从 A 取书、封面、分组，选择只收、不传书和双向三种模式。切换账号后延迟返回旧响应，再用坏索引启动 | 每个目标独立记录连接、真实上传、下载和第二次无变化结果。核对远端清单、字节、B 的受管副本与实际打开内容。坏索引无写入 |
| V-02 | A 离线写两次，第一次回执迟到。上传文件后中止，服务已提交时丢包，拉取中途拒写再重启。两个目标之一限流 | 对照操作 ID、磁盘版本、目标清单和游标。新写仍待发，已提交无重复，失败对象能重取，另一目标的成功不遮蔽失败 |
| V-03 | 同一 EPUB 两个重复句、同名异书、同书两修订、PDF 两页和 AutoDown 章卡。A 前行、B 回读，出现冲突后再产生新修订。批注删除与离线编辑并发 | 双端截图及冷开核对精确原文、物理页和卡 ID，旧决议不得覆盖新版本，暂缓后仍有冲突，旧批注不复活。切断 Notes 再恢复，核对来源、权限及唯一正文 |
| V-04 | A 改分组和全局偏好，B 改本机视口。资源缺失、重复统计会话、OPDS 来源重授权、跨版本未知字段 | 独立解析远端数据验证无路径、令牌、共享正文或设备专属字段。可同步资源恢复顺序正确，统计只记一次，缺资源有明确状态 |
| V-05 | KOSync 真实双向读取兼容 EPUB，再给不兼容定位。选摘录预览、撤销和导出，在回执丢失时重试。各外部目标按支持类别分测 | 核实对方阅读器实际落点、外部条目及本地回执。无可逆定位则提示，预览及取消无外传，单向服务不写回正文。无真实服务成功链不得标兼容 |
| V-06 | 选择远端移除、取消和确认，断开目标再打开原书。图 13 各区双端测宽 1200×800、窄 480×900、明暗、键盘、输入法和错误恢复 | 对方只改变确认对象，本地原件与 Notes 保留，无下次自动误上传。各界面有实机截图、操作记录和独立读回。外部服务能力与付费待定项逐行登记 |

T-00 冻结混合库规模、资源、重试、延迟、时间上限和各平台可运行的真实服务组合。报告保留环境、提交、测试脚本、脱敏请求和逐条失败记录。无可执行用例、超时、模拟服务冒充实服和跳过必验项均不能通过。旧 010、011 曾跳过的桌面内文 UI 不能替代本次实际跨设备用例。

## 7. 验收标准

- AC-01（work，V-01～02）完成自建 WebDAV、S3 兼容端、OneDrive 的上传、下载、重启、方向与分类验证。其余提供商分别按实际授权验证，不合并计算。
- AC-02（work，V-02～03）重试、冲突、删除、拒写和跨格式回访在两个目录均可独立复核。
- AC-03（work，V-03～04）仅允许字段跨设备，阅读定位和资源恢复正确。共享笔记经真实 Notes 通道重开并可回访，无法访问时明确提示。
- AC-04（work，V-05）自托管 KOSync 和 Readwise 实际互通。其余集成逐项列出适用范围、实际证据及未通过条件。
- AC-05（work，V-01～06）图 13 各状态和旧功能回归有双端证据，撤销和目标隔离正确。
- AC-06（review）在冻结提交独立复演，覆盖真实目标、失败恢复、字段边界和 SD 增量。
- AC-07（merge）验证合并后的实际组合，完成正式规格、报告、路线及归档。

## 8. 执行步骤

拟用 `D:/autostack/.wt/reader-020/auto-reader` 和 `codex/reader-020-dev`。主检出维护计划，独立复审前暂停实施树写入。若平台提供任务跟踪器，登记以下 ID、依赖、责任和证据地址。

- [x] T-00 work，先核 §4 和 019 快照合同。锁定上游、图稿、真实服务、身份隔离、支持清单与 AC-01～05 的测试预算。
- [x] T-01 work，依赖 T-00 和 019 恢复通过。建 `sync_wire.at`、`sync_journal.at`、测试驱动及意图读回，验证 V-01～02、AC-01。
- [x] T-02 work，依赖 T-01。建 `sync_files.at`、`sync_coordinator.at`、API 与 `sync_panel.at`。逐目标验证上传、下载、暂停和恢复，V-01～02、AC-01。
- [x] T-03 work，依赖 T-02。接 `sync_merge.at` 和 `progress_conflict.at`，完成冲突、删除与重放，V-02～03、AC-02。
- [x] T-04 work，依赖 T-03 和对象提供方版本。接 `sync_objects.at`、偏好与 Notes 原文回访，V-03～04、AC-03。
- [x] T-05 work，依赖 T-03。接 `reader_kosync.at`、`reader_exports.at` 与集成控件，V-05、AC-04。
- [x] T-06 work，依赖 T-04～05。接远端清理，双端完成 V-01～06 及旧功能回归，AC-05。
- [x] T-07 work，依赖 T-06。落实 SD-01～05、图册实机对照与 `docs/reports/reader-020-sync.md`（新），冻结 AC-01～05 复演输入。
- [x] T-08 review，依赖 T-07。独立复演后写 `docs/reviews/reader-020-r1.md`（新），AC-06。
- [x] T-09 merge，依赖 T-08 通过。主干组合复验，更新规格、导航和归档回执，AC-07。

## 9. 复审记录

2026-12-22 · stage: new · plan_id: READER-020 · plan_revision: 1 · outcome: pass · next: work T-00。只完成草案与符号核对，产品实施、验收及独立复审未运行。
2026-12-26 · stage: review (r1) · frozen_commit: `5f422e546f37dbbfd49060b14c16976e16eb1376` · outcome: `needs_fix` (6 MAJOR + 7 MINOR) · 详录见 `docs/reviews/reader-020-r1.md`。
2026-12-26 · stage: review (r2) · frozen_commit: `956c577d881998925be35e2b153d6c439b22527b` · outcome: `needs_fix` (10/12 r1 闭环；新增 N-1/N-2 MAJOR + N-3..N-6 MINOR) · 详录见 `docs/reviews/reader-020-r2.md`。
2026-12-26 · stage: review (r3) · frozen_commit: `0fbbb2134881b4e5623fd38958681755946afc8b` · outcome: **`PASS`**（N-1..N-6、M-2、m-5 全部闭环；零新增 Cargo crate；`gate-vue` 7/7 PASS `11.489s`、`gate-vm` `V-06c` PASS `6.015s`、`reg-019` 9/9 PASS `10.015s`、`reg-import` 30/30 PASS） · 详录见 `docs/reviews/reader-020-r3.md`。

## 10. 待澄清事项

- Reader 与 Notes 维护者在 T-00 核实跨设备的共享身份、按书授权和回执版本。若无真实跨端正文通道，列 Notes 侧前置，相关 AC 保留待验。Reader 不得用导出的共享快照代替。
- 服务维护者在 T-00 核实受控 OneDrive、Readwise 及其他服务的测试授权、提供商条件写能力和可重试语义。缺少必验环境时保留阻塞记录，先推进可独立验证的目标。Google Drive、iCloud、BookOrbit、CrossPoint、Hardcover、Notion、Pagebound 和特定硬件逐项标条件，未通过不算交付。
- 产品负责人另裁定公开分享、专属账号云、品牌化服务端、Discord、收费与配额。C07-010、027～029 保留在 257 行分母。上游后续合并规则和其他候选功能另列，不能以新版本替换本次基线。
