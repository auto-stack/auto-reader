# AutoReader 路线图：覆盖 Readest 的能力与界面

更新：2026-12-22 · Readest coverage v9。保留文件名以兼容旧链接，以下是当前里程碑路线，不承诺所有能力在一个版本或一份计划中交付。

## 1. 目标与当前决策

本里程碑目标是复刻 Readest 的大多数已发布能力及主要界面。功能覆盖、界面交互和平台实证分别验收，不能以引擎能显示正文、换一套颜色或完成若干计划代替产品覆盖。

**READER-012 已双端验收并归档。** Reader 核实受管原件和页定位，Notes 保存共享正文与来源。009、010、011、013 已按各自范围交付。设计分工见[FeaturePack 影响核对](design/05-notes-featurepack-plan-impact.md)。

[执行顺序与状态表](design/06-reader-notes-execution-sequence.md)列出交付提交、历史限制和当前前置。[READER-014](reports/reader-014-autodown.md) 已交付本地书包、通读和学习卡。

## 2. 已交付基线与证据边界

| 工作 | 交付事实 | 适用边界 |
|---|---|---|
| [001 真实书库](plans/archive/001-real-library.md)、[002 本地注释](plans/archive/002-reading-annotations.md)、[003 最小 EPUB](plans/archive/003-epub-reflow.md) | 受管书籍、TXT/MD、最小 EPUB、搜索/注释/导出与恢复 | 旧计数差异保留，不将历史文本行阅读器当作当前 EPUB 产品面 |
| [004 测试归属](plans/archive/004-reader-test-ownership-migration.md)、[005 独立阅读](plans/archive/005-standalone-epub-and-ui-acceptance.md) | 应用自有驱动、图片/链接/脚注与双端基础门 | 旧原生工具缺口按当时证据解释，不能泛化成新界面已经通过 |
| [006 Readest 调研](plans/archive/006-readest-deep-research.md) | 固定 v0.12.16（3cc39ad7）；257 行发布对照、源码/UI研究与路线建议 | 盘点完整不等于每行均实机通过；原始 plan-artifacts 已清理，研究摘要仍在 |
| [UI026 探针](https://github.com/auto-stack/auto-ui/blob/master/docs/plans/archived/026-reader-engine-embedding-and-locator-probe.md) | 指定 Vue 全链与原生嵌入实验 | 有条件 go 的历史结论保留，原生后继由029承担 |
| [UI029 接缝收口](https://github.com/auto-stack/auto-ui/blob/master/docs/plans/archived/029-reader-native-input-and-surface-closure.md) | 归档路径在案；landing 65bb455f；独立复审与交付由007 T-00核实（其记录12/12） | 这是已交付依赖，归档头部execution_done/10/12仍滞后；旧executing/9/12导航失效，不代表未来全部UI能力已具备 |
| [007 正式 EPUB 产品化](plans/archive/007-epub-product-reader-and-locator-compatibility.md) | 独立 review pass、产品阅读面和 Locator 兼容落地；归档链5000d89/4c93d1d | 头部12/13与归档回执计数不齐，不据计数重判交付；直接编辑/删除及原生 UI 自动化证据仍有具名边界 |
| [008 主界面与书库](plans/archived/008-readest-workspace-and-library-parity.md) | 已有书库/详情/批操作实现，main归档记录在案；头部archived、9/12 | T-10同会话自审、聚合exit3及必需腿未运行/字节与多选缺口；不认定双端全门和独立终审已经通过，009收口 |
| AutoOS/059 主题采纳 | 官方 themes 快照、宿主 family+mode 跟随与正文配色优先级 | 008必须沿用[主题合同](specs/theme-adoption.md)，不另造主题系统 |

007最终复审绑定source 14b818f；gate-final4 31 PASS、verify_epub 22/22、auto test 7/7、standalone Vue 28/28、verify_local Vue 50/50及 oracle-b headed smoke 的适用范围见归档。原生工具/CDP、schema drift、run_ui 生命周期限制不能因此自动转绿。008受影响的新入口必须生成新证据；旧工件缺失时重建，不引用已删除文件作为当前可查证据。

现实现以 [Specs](specs/reader/epub-engine-reading.md)与代码为准；若历史头部仍有 review pending 等滞后文案，以具体独立复审/交付记录区分。新计划仅提出 Spec 增量，不在起草阶段修改 canonical Spec 或改写旧合同。

## 3. 正式后继计划与依赖

| 顺序/计划 | 范围和退出结果 | 前置/下一入口 |
|---|---|---|
| [009 交付与导入接缝收口](plans/archived/009-workspace-delivery-and-import-seams-closure.md) | 两端真多选/EPUB与封面字节保真、1000 metadata、W-01～12完整视觉/任务和独立复审；Spec与交付事实一致 | 已交付 ffde2bf，转交项见 §12.2 |
| [010 排版、图片与阅读控制](plans/archived/010-reading-typography-and-controls-parity.md) | 字体/数值排版/1-2-4栏/出版方样式、全局与书级偏好、图片查看保存及常用控制；重排保持原文 | 已交付 9e89fce |
| [011 标注、笔记本与互操作](plans/archived/011-annotations-notebook-and-interoperability.md) | range样式、本书笔记视图与旧本地兼容；共享编辑/正文/revision/查询/回导走Notes，保原功能目标 | 已交付 ebd62c8，依赖 NOTES-008 8a6b623 |
| [012 PDF正式阅读与页定位](plans/archived/012-pdf-product-reading-and-page-locators.md) | PDF离线依赖、缩略图/目录/缩放/单双页、文本选择搜索标注、页书签/typed locator与冷恢复 | 已交付 r2，8/8，[双端报告](reports/reader-012-pdf.md) |
| [013 EPUB共享笔记首包](plans/archived/013-notes-featurepack-host.md) | 新共享笔记捕获、同组件编辑、按书分页、基础高亮/精确回访、草稿/回执 | 已交付 5a6415a，OS-067 按 013 T-08 证据边界联合收口 |
| [014 书包与学习卡](plans/archived/014-autodown-books-and-card-reading.md) | 十二部经典、通读、章卡切换、原文定位和修订回访 | 已交付 cbd2f57，r2、5/5。见[独立复审](reviews/reader-014-r2.md) |


### 第二阶段 · Readest 对标 015～021

015、016 已交付归档（r2 终审 pass），017 已交付归档（r5 终审 pass）；018～021 其余四份草案已取号，尚未实施（进度见各表）。以本表作为路线入口，具体任务和进度在各计划第 8、9 节。[交付设计](design/10-readest-delivery.md)规定共享文件顺序和界面先出图的要求。[257 行归属表](research/readest/ownership.md)保留原始分母，指向每一行的主责计划。

| 计划 | 交接和可验结果 | 设计图 |
|---|---|---|
| <a id="reader-015"></a>[015 专业阅读体验与排版](plans/archived/015-reading-and-typography.md) | 已交付归档（2026-12-23，landing `2935326`，r2 pass）：30 键排版/字体与简繁原文映射、专注快捷键与续读、双窗格会话与统计、64 MiB/2048 页 PDF 与跨页来源 v2。009 未闭合项保留原 owner 或交 021，剩余差距按 [归属表](research/readest/ownership.md#reader-015) 55 行分母保留。[报告](reports/reader-015.md) · [终审 r2](reviews/reader-015-r2.md) | [图 08](design/reader-ui/index.html#08-reading) |
| <a id="reader-016"></a>[016 全格式阅读引擎](plans/archived/016-document-formats.md) | 已交付归档（2026-12-23，landing `a7ee911`，r2 pass）：CBZ/CBR、MOBI/AZW/AZW3、FB2/FBZ、HTML/MHTML 与 ZIP 成员勾选/预算、MP3/M4A/M4B 有声书配对、`fmt_text` 定位与批注，配对入口左下无遮挡。017 播放/TTS、019/020 在线源与 Notes 未授权共享类型边界保留，归属表原 13 行分母不变。[报告](reports/reader-016.md) · [终审 r2](reviews/reader-016-r2.md) | [图 09](design/reader-ui/index.html#09-formats) |
| <a id="reader-017"></a>[017 智能辅助阅读](plans/archived/017-assisted-reading.md) | 已交付归档（2026-12-24，landing `40e0da6`，r5 pass）：查词、翻译、问答、朗读与生词复习同流程核原文，本地 StarDict/MDX、在线词典与两路获准翻译区分外部真实服务与 loopback 模拟；平台/付费/未覆盖边界保留归属表原 26 行分母。[报告](reports/reader-017.md) · [终审 r5](reviews/reader-017-r5.md) | [图 10](design/reader-ui/index.html#10-assist) |
| <a id="reader-018"></a>[018 高级书库与知识笔记](plans/018-library-and-notebook.md) | 接稳定书目和定位协议。智能分组、跨书正文与笔记检索、标签、摘录导出及 Notes 来源须能回到同一处原文。 | [图 11](design/reader-ui/index.html#11-notebook) |
| <a id="reader-019"></a>[019 书源、传输与数据管理](plans/019-sources-and-backup.md) | 使用 016 导入及 018 书目协议。目录监视、在线书源、传输队列及备份恢复均需验证重复、取消、断网和失败回退。 | [图 12](design/reader-ui/index.html#12-sources) |
| <a id="reader-020"></a>[020 跨设备同步与开放生态](plans/020-sync-and-integrations.md) | 依赖 019 备份恢复。用两台隔离设备验证增量、冲突、离线重试、删除与第三方互通。共享正文交给 Notes。 | [图 13](design/reader-ui/index.html#13-sync) |
| <a id="reader-021"></a>[021 全平台适配与产品终验](plans/021-platforms-and-parity.md) | 提前核设备、平台与预算。015～020 候选齐备后完整复核主要界面、原始矩阵、升级和失败恢复，未验平台保持可见。 | [图 14](design/reader-ui/index.html#14-platforms)、[图 15](design/reader-ui/index.html#15-portrait) |

**顺序**　015、016、017 先定接口，各自开发独立模块与用例。018、019 可在依赖稳定后并行。020 用 019 的可恢复备份验证冲突前后数据。021 从第一批开始跟踪真实设备，最后复核全集。相同页面、存储写入、依赖清单和规范由一方按序集成，交接后同一组合复跑。跨仓接口按实际缺口由责任仓交付。

每个新增界面或显著改版进入实现前，计划必须引用统一图册里对应的生图设计稿。若现有图稿未覆盖，先补图、同步提示词和计划，再动界面。功能、界面和平台分别验收。

## 4. 交付边界与 PDF 验证范围

008的归档、Spec delivered头部和实际验收须分开：归档T-10明确同会话自审，不是原合同要求的独立上下文；work回执是21 PASS+1 GAP、9个not_run、exit3。W-12后补是API坏JSON/恢复5/5，尚不代表完整双端旧门/错tool/UI变异。W-04实际22/1000经HTTP，212ms为22条catalog；累计137本也不能替代1000条真实全库验证。旧回执将它们称完成的概括不覆盖具体缺证事实。

009 按 r4 收口，交付 ffde2bf。传输复验 30/30，合并组合复验仍有 43 项失败记录。按归档 §12.2 查对应责任方和后续实测，不能从归档直接推定原始视觉、性能与输入目标均通过。

012 已完成固定版式首包验收。Reader 从原件重算页内文字和坐标，Notes 修改后重开能回到第二处同文。[AutoUI 216](../../auto-ui/docs/plans/archived/216-reader-ace-vue-routes-and-document-surface.md) 交付四页路由与文档宿主。扫描件无 OCR，单页选区及其他边界见[阅读规范](specs/reader/pdf-reading.md)。

## 5. “大多数能力及界面”的里程碑终验

固定功能基线仍为[矩阵](research/readest/capability-matrix.md)257行发布能力（259减2），候选/主分支/code-only与已发布分开。各计划在T-00逐项冻结本期RDT子范围，简单分组不计嵌套智能规则整行完成，新增入口不计底层功能新增。每批交付后以实际证据更新状态；102行旧待验证和4行待裁定排除不能沿用为当前实测结论，更不能擅自剔出分母。

界面单列页面—状态—操作对照表，覆盖书库/阅读器/目录/检索/笔记/偏好/多格式/辅助阅读/源与同步设置。截图与可执行任务同时成立才算通过。允许AutoOS宿主主题、平台字形与必要导航差异，但差异须解释，不以品牌色掩盖层级、密度和流程缺失。

“大多数”尚无用户裁定的数值比例；不擅自设50%即达标。本路线先推进明确范围，各批次按实际交付补齐固定分母、各域及主要界面的里程碑完成目标和具名例外，需用户裁定的部分单列，后续扩展前解决；不能最后改口径。服务条件受限、Linux发行版前置、移动/电子墨水适配分别列出，不把无法体验等同支持或自动排除。里程碑不能仅凭009～012完成、计划数量或归档状态宣布完成。

## 6. 工程与兼容纪律

书库、book_id/source_hash、受管原件和annotation_id归Reader；EPUB引擎/Locator v1-v2兼容沿007合同，TXT/MD保留。008已引入library-catalog.json v1；坏数据不伪装空库，不破坏原书及注释。010偏好、011旧本地样式/共享笔记映射、012页锚及Notes来源版本分别先冻结兼容协议。应用业务保持.at，不手改生成Rust/Vue。

UI拥有宿主/输入/桥/生命周期，Reader拥有产品UI/业务/数据/验收，语言/网络缺口按实测owner另立前置。跨仓按环境覆盖→兄弟clone→主检出解析，禁止junction/symlink；非框架修改不跑auto-lang cargo/docs_gen。Readest检出仅作固定版本只读研究，运行时不依赖它。

Notes 首包已由 OS-067、NOTES-006 和 READER-013 联合收口。Jade 知识组织及全量旧库迁移另期。应用交付与 OS 组合版本更新分开处理。

[README](../README.md) · [规划入口](README.md) · [总设计](design/01-product-design.md)
