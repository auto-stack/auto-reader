# Reader、Notes 与 FeaturePack 实施顺序

2026-12-22 更新。交付以实际合入回执为准。历史计数滞后、跳过或转交的用例单独列出。[设计稿与插画](reader-ui/README.md)覆盖四条产品路由和阅读工具。

## 当前顺序

015～021 已形成草案。阅读壳、格式和辅助阅读先定接口，共享笔记沿用现有 Notes 责任边界。见[第二阶段设计](10-readest-delivery.md)和[当前路线](../roadmap-v0.6.md#reader-015)。下表为历史交付。

| 顺序 | 工作 | 状态及下一项可验结果 |
|---|---|---|
| 已交付 | [READER-012 PDF 阅读与定位](../plans/archived/012-pdf-product-reading-and-page-locators.md) | r2，8/8。双端从书架打开 PDF，Notes 主界面修改后重启恢复原文。[报告](../reports/reader-012-pdf.md) |
| 已交付 | [AutoUI 216](../../../auto-ui/docs/plans/archived/216-reader-ace-vue-routes-and-document-surface.md) | 四页路由、文档挂载和预构建 |
| 已交付 | [AutoOS 104](../../../auto-os/docs/plans/archive/104-reader-pdf-notes-dev-service.md) | 本机开发环境按书授予 PDF 来源所需操作 |
| 已交付 | [READER-014 AutoDown 书包、通读与卡片](../plans/archived/014-autodown-books-and-card-reading.md) | 五项任务完成，交付 cbd2f57。[报告](../reports/reader-014-autodown.md)记录复验与版本边界。 |

**012 的实际前置**　AutoWeb rust_sidecar 装配 Hayro，Reader 从受管原件重算定位。AutoUI 216 负责端口、路由、预构建与文档宿主。Reader 负责从书架到真实原文的双端业务复验。

**Notes 证据边界**　服务保存不透明来源与正文，Reader 核对页码、文字、坐标和原件。真实双端已复核新修订与同一处原文，开发授权不改变系统默认策略。

**014 的实际前置**　[AutoDown 087](../../../auto-down/docs/plans/archived/087-autodown-book-reading-profile.md)已归档 5/5，AutoDown `7bb7b35`、AutoUI `9bdbbcf8`。交接依据为[书籍解析](../../../auto-down/docs/specs/book-reading.md)和[只读组件](../../../auto-ui/docs/specs/ui/autodown-reading.md)。原有 1,594 章、11 份卷首、8,946 张卡的对拍归框架交付，Reader 已在桌面和 Web 入口实读，见归档回执。

## 已交付基线

| 计划 | 交付依据 | 使用时的限制 |
|---|---|---|
| [Reader 009 书库与导入](../plans/archived/009-workspace-delivery-and-import-seams-closure.md) | r4，`ffde2bf`，已归档 | 头部仍为 r3、3/8。传输复验 30/30，组合回归留有 43 个失败记录，按 §12.2 查转交范围。 |
| [Reader 013 EPUB 共享笔记](../plans/archived/013-notes-featurepack-host.md) | r5，`5a6415a`，已归档 | 头部 4/8。T-08 按有边界的证据关闭，原生全套同轮全绿未证实。 |
| [Reader 010 排版与控制](../plans/archived/010-reading-typography-and-controls-parity.md) | r2，8/8，`9e89fce` | 重排阅读的验收不覆盖 PDF 固定版式。 |
| [Reader 011 标注与笔记本](../plans/archived/011-annotations-notebook-and-interoperability.md) | r4，8/8，`ebd62c8` | 使用 NOTES-008。原 VM 引擎界面有具名跳过，完整同步和第三方导入仍在后续范围。 |
| [OS 065](../../../auto-os/docs/plans/archived/065-notes-featurepack-v0.md) → [OS 067](../../../auto-os/docs/plans/archived/067-notes-featurepack-product-closure.md) | 065 归档头部 2/5，067 r4、7/7，`c036184` | 067 联合验收沿用 013 T-08 的裁定。实际启动及权限合同见 [FeaturePack v0](../../../auto-os/docs/specs/communication/featurepack-v0.md)。 |
| [Notes 006 服务与编辑器](../../../auto-notes/docs/plans/archived/006-featurepack-service-and-editor.md) → [007 存储](../../../auto-notes/docs/plans/archived/007-storage-concurrency-and-read-stall.md) → [008 扩展](../../../auto-notes/docs/plans/archived/008-featurepack-extensions.md) | 已归档，分别 8/8、5/5、9/9。008 交付 `8a6b623` | 008 的 VM 编辑器按基线零回归裁定，7 条基线失败仍需单列。源码版本和实际运行的服务版本分别核对。 |
| [Notes 002 卡片和附件](../../../auto-notes/docs/plans/archived/002-quick-card-assets.md) → [003 入口与知识交接](../../../auto-notes/docs/plans/archived/003-entry-and-knowledge-adapters.md) | 已归档，`afc8486`、`467ea76` | 002 头部 5/8，003 为 8/8。未验收 Reader 从 PDF 捕获图片、附件或公式。 |

Reader 保留纯书签、历史本地标注和阅读内显示。Notes 是新共享正文、修订和回执的唯一写入方。OS 负责服务发现、启动和授权。更多格式、辅助阅读、书源、备份、同步和最终覆盖审计见[里程碑路线](../roadmap-v0.6.md)。
