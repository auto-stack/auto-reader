# Notes FeaturePack 对 Reader 未实施计划的影响核对

状态：proposed / 计划影响审核；日期：2026-11-10。用户要求依据[架构讨论](thread://01a1b429-2703-7791-9c99-45254f6a2b30?hostId=local)重新核查既定计划。已通过read_thread读取最新讨论及三仓合同，结合当前代码静态核对。本次没有运行产品，不构成独立产品终审。

## 1. 结论与变更范围

需要调整数据/组件所有权、来源协议、验收和依赖，不必推倒已有阅读/书库计划。Readest的大多数能力及界面仍是目标；实现共享笔记时复用Notes服务/组件，Reader负责来源捕获、格式定位和阅读内显示。

| 计划/状态快照 | 影响及本轮处理 | 进入条件 |
|---|---|---|
| [009](../plans/009-workspace-delivery-and-import-seams-closure.md)，executing/r3、头部3/8 | 不改合同、不接管在途实现。继续导入/书库/双端交付收口；其阅读旧门不证明新FeaturePack成功 | 原前置/验收不变，不新增Notes依赖 |
| [010](../plans/010-reading-typography-and-controls-parity.md)，drafting/r2、0/8 | 小范围修订：排版/图片/焦点保持已交付共享入口的范围高亮、回访与草稿；P-05补接缝；不为共享正文另建存储 | 仍依009；不硬等013，未交付的共享能力仍归013验收 |
| [011](../plans/archived/011-annotations-notebook-and-interoperability.md)，已归档交付 | 主要受影响。保留另一讨论的r3，再明确旧本地/新共享/书签分域与N-05、T-03联合前置；扩展查询/导入由Notes提供，不重造本地笔记库/通用编辑器 | T-00可在010后核查；共享实现须013、NOTES-006精确交付及OS067首包联合验收；后续缺接口由实际owner前置 |
| [012](../plans/archived/012-pdf-product-reading-and-page-locators.md)，drafting/r2、0/8 | 主要受影响。PDF渲染/提取仍Reader；PDF笔记正文走Notes、页锚由Reader核验；D-05补跨应用修改/重开/回访、格式兼容/拒写 | 仍依011；T-01先证Notes来源协议支持typed PDF，否则先交付来源扩展，不伪造EPUB CFI |
| [013](../plans/013-notes-featurepack-host.md)，executing/r2、0/8 | 已有API/组件初步实现，r2正在收口。复用其操作身份、持久草稿、基础EPUB高亮/回访与分页；本轮原样保留，不替代执行者修改 | 消费OS067 M1/M3和NOTES006服务/适配/组件里程碑；不依010或011 |

计划头部/导航进度可能滞后；以上为本轮本地快照，产品通过与否以真实完整门及精确交付为准。未改任何计划完成数或终态。010～012原T-00～07/AC-01～08保持，新增第五组区分用例，功能目标与双端标准不降低。

## 2. 已核实的计划与现实现

| 依据 | 当前观察与边界 |
|---|---|
| [OS065归档](../../../auto-os/docs/plans/archived/065-notes-featurepack-v0.md) / [FeaturePack Spec](../../../auto-os/docs/specs/communication/featurepack-v0.md) | 已有候选系统契约和初步实现；归档不等于正常入口生产ensure/双端EPUB闭环均已验收 |
| [OS067](../../../auto-os/docs/plans/067-notes-featurepack-product-closure.md) | drafting/r1；承接生产启动/授权/固定包/联合验证，先M1再M2/M3/M4，无需等待011 |
| [NOTES006](../../../auto-notes/docs/plans/006-featurepack-service-and-editor.md) | executing/r2；共享服务、FpNoteEditor及公共草稿/请求适配，尚需完成原生真实输入、持久恢复、每意图操作ID/权限与失败测试 |
| Reader当前源码 | pac组件依赖、reading_page共享抽屉、api的fp代理已存在。当前FpCreate/FpEdit与代理仍有来源/请求身份/迟到回包问题，已由013 r2和OS067审计列项；不能据此宣称可直接开工所有011能力 |
| 既有Reader Spec | reading-annotations/epub-engine-reading仍定义旧v1/v2与本地导出。共享新增权威归属须013实施后沉淀，不能在起草时改canonical Spec把设计写成已支持 |

本轮起点Reader main@c2a78b56649512e79ef792d57654e49679b27eb8；011 r3/013 r2及号源为先前会话未提交修订。011在其r3基础上续改r4，保其全部归属规则；013/号源、009及产品源码原样保留。本轮不跨仓修改OS或Notes计划、不分配新号。初次审核时调整未提交；用户后续授权提交后，仅提交本次可独立识别文件。011整文件仍有另一会话r3，故本次将r3→r4差量以[隔离补丁](../plans/evidence/011/README.md)交付，工作文件保持完整r4待原会话r3先提交；013/号源与外仓草案不纳入。

## 3. 稳定的分工

- **Reader**：书目/原件、真实选区与quote/source_hash、EPUB/PDF定位核验、范围显示/高亮样式、书中组织视图、纯书签与旧本地标注兼容。
- **Notes**：新共享笔记正文、note_id/revision、来源快照保存、事务/操作回执、冲突/草稿公共机制、可配置编辑组件及通用查询/组织/互操作能力。
- **AutoOS**：包/服务发现、版本/授权、生产按需启动及联合验收；**AutoUI**提供公开组件、事件、焦点/生命周期，而非保存第二份业务库。

旧annotation_id与新note_id不是同一命名空间；Reader可以保展示缓存/范围样式和Notes适配持久草稿，但不能变成第二个共享正文权威。旧库全量迁移另行分包，逐条凭真实回执移交，不自动双写/删旧库。服务失败时保草稿、继续阅读，不静默保存成另一条本地笔记。

## 4. 依赖与实施顺序

阅读链维持009→010；共享链为OS067 M1→NOTES006 T-06/07→013 T-06/02/07，并在OS067 M3/M4完成真实正常入口联合验证。OS067的整体验收位于子计划之后，子计划可先做本仓复审，不把OS067整体“已归档”设成013启动条件，避免循环。

011 T-00/01可先核参考/接口，但共享功能T-03消费010及013/NOTES006固定交付和首包联合实证；011导入/查询/通用编辑扩展若缺能力，先由Notes另行实现，保原目标。012沿011接入PDF typed来源和服务能力；只验证PDF页/文本提取不代表跨应用笔记通过。

不将ACE/AGE整体交付作为当前阅读/FeaturePack硬前置。现在构建时固定版本共享组件；组件挂载/参数/事件、实例隔离、IME/选区、重开回访作为将来ACE/AGE迁移的真实兼容用例。运行时动态插件、跨进程UI留平台后继。

## 5. 对长期Readest路线的影响

词典/百科/Web/翻译/AI是可独立使用的查询能力，用户明确“加入笔记”后才由Notes保存结果/出处；不因首包不含查询而让Reader私建另一套服务。图片/公式捕获由Reader来源能力与未来AutoLens分工，再交Notes附件协议；010图片查看、012扫描页阅读均不自动代表附件/OCR已支持。

笔记按书/章只是Reader视图；跨书作者/主题/集合检索及知识组织复用Notes/Jade的稳定对象，不复制正文构造第二个知识库。将来跨设备同步时，阅读位置/书籍/偏好由Reader与OS相应链路负责，共享笔记正文同步由Notes负责，协议仍需另立验证。首包v0只覆盖Windows本地构建时嵌入，不声称这些后继能力已交付。

[总设计](01-product-design.md) · [批次设计](04-readest-follow-on-program.md) · [路线](../roadmap-v0.6.md)

文档检查：本轮10份文档171个本地链接有效；010/011/012各8任务、8AC、5组用例，0～10节完整，限定仓/任务的依赖图无环；013草稿与号源字节未变，改动范围diff --check通过。只说明合同/引用检查，不是产品运行验收。

本次选择性提交与三仓实施状态/里程碑顺序，见[06实施顺序](06-reader-notes-execution-sequence.md)。011差量已在独立临时index中从严格匹配的r3快照应用并还原完整r4，真实index/工作文件未被替换。
