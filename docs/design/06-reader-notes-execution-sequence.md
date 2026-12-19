# Reader、Notes 与 FeaturePack 实施顺序

2026-12-20 更新。交付以实际合入回执为准。历史计数滞后、跳过或转交的用例单独列出。[设计稿与插画](reader-ui/README.md)覆盖四条产品路由和阅读工具。

## 当前顺序

| 顺序 | 工作 | 状态及下一项可验结果 |
|---|---|---|
| 1 | [READER-012 PDF 阅读与定位](../plans/012-pdf-product-reading-and-page-locators.md) | T-00 已结项，1/8。真实桌面与 Vue 从书架进入 PDF。Notes 主界面改文后重开回同原文。返回撤销会话已验证，桌面单轮达标，仍有超时。 |
| 2 | [AutoUI PLAN-216](../../../auto-ui/docs/plans/216-reader-ace-vue-routes-and-document-surface.md) → 012 T-01 | 候选已生成四个路由并接通真实 Web 选择。验证预构建、冷启动和上游实际交付，再冻结格式与预算。 |
| 3 | 012 T-02 → T-05 | 受管导入与离线资源 → 固定版式工作区 → 文本标注、扫描页书签和跨应用回访 → 双端新旧用例及规范。T-06 独立复审后才进入 T-07 交付。 |
| 已交付 | [READER-014 AutoDown 书包、通读与卡片](../plans/archived/014-autodown-books-and-card-reading.md) | 五项任务完成，交付 cbd2f57。[报告](../reports/reader-014-autodown.md)记录复验与版本边界。 |

**012 的实际前置**　AutoWeb rust_sidecar 装配 Hayro，Reader 从受管原件重算定位。AutoUI 216 候选负责端口、路由、预构建与文档宿主。Reader 负责从书架到真实原文的双端业务复验。

**Notes 证据边界**　OS-067 固定发布件 `f57d004d…` 已实际保存、更新和冷读回本轮 372 字节的 PDF 文字定位样本。后续 PDF 探针已用真实选区保存并通过服务 API 修改正文，桌面重开保留 note_id 和原文范围。服务接受不透明来源，Reader 负责解释和拒绝伪造。不能据此推定完整版本分派、NOTES-008 扩展、Notes 主界面编辑或双端 D-05 已通过。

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
