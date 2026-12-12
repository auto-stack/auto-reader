# Reader、Notes 与 FeaturePack 实施顺序

核对日期为 2026-12-13。Reader 主检出基线为 `970d04e`，Notes 为 `70cc028`，OS 为 `8822483`。交付状态取自各计划的合入回执。计数滞后、经裁定跳过或转交的用例单独列出。旧的[影响核对](05-notes-featurepack-plan-impact.md)保留 11 月 10 日的规划背景。

## 当前顺序

| 顺序 | 工作 | 状态及下一项可验结果 |
|---|---|---|
| 1 | [READER-012 PDF 阅读与定位](../plans/012-pdf-product-reading-and-page-locators.md) | executing r2，0/8。继续 T-00。工作分支 `5af89d7` 已同步主线的 EPUB 修复，补齐离线打包和原件核验探针。主线尚未开放 PDF 导入。 |
| 2 | 012 T-00 → T-01 | 先让受检服务从受管原件计算页内范围，并复验两端选择、缩放、保存和冷恢复。再定格式、资源预算、坐标与 Notes 来源版本。 |
| 3 | 012 T-02 → T-05 | 受管导入与离线资源 → 固定版式工作区 → 文本标注、扫描页书签和跨应用回访 → 双端新旧用例及规范。T-06 独立复审后才进入 T-07 交付。 |
| 可独立准备 | READER-014 AutoDown 书包、通读与卡片 | 本地未提交草案 r2，0/5。先复核十二本书和两端解析结果，再接导入、目录、通读、切卡与定位。和 012 共享的书库、导入及定位入口需交叉回归。 |

**012 的实际前置**　[PLAN-1335 交付](../../../auto-lang/docs/reports/1335-web-checked-rust-provider-delivery.md)已解决原先的函数不可见问题。[AutoWeb 合同](../../../auto-web/docs/specs/http-contracts.md)支持一个借用文本参数与纯整数或布尔返回。AutoLang 的受检生成入口仍拒绝带 Cargo 依赖的 provider。需要 AutoLang 与 AutoWeb 支持可复现的依赖装配和页定位结果返回，或交付等效受检接口。Reader 负责书目、原件授权、范围语义和重算。

**Notes 证据边界**　OS-067 固定发布件 `f57d004d…` 已实际保存、更新和冷读回本轮 372 字节的 PDF 文字定位样本。服务接受不透明来源，Reader 负责解释和拒绝伪造。不能据此推定完整版本分派、NOTES-008 扩展、Notes 主界面编辑或双端 D-05 已通过。

**014 的实际前置**　[AutoDown 087](../../../auto-down/docs/plans/archived/087-autodown-book-reading-profile.md)已归档 5/5，AutoDown `7bb7b35`、AutoUI `9bdbbcf8`。交接依据为[书籍解析](../../../auto-down/docs/specs/book-reading.md)和[只读组件](../../../auto-ui/docs/specs/ui/autodown-reading.md)。原有 1,594 章、11 份卷首、8,946 张卡的对拍归框架交付，Reader 须在现行桌面和 Web 入口实读。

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
