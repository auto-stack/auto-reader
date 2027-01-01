# AutoReader 产品规划与执行入口

更新于 2026-12-24。READER-012、READER-014 和 READER-015 均已交付归档。Reader 负责书源、定位和阅读内显示，共享正文、修订及回执由 Notes 负责。历史设计分工见[影响核对](design/05-notes-featurepack-plan-impact.md)。

- [离线图册 · 23 张设计稿与 22 张实机截图](design/reader-ui/index.html) · [界面设计与插画](design/reader-ui/README.md)

- [产品总设计（coverage v9）](design/01-product-design.md)
- [里程碑路线与后继工作包](roadmap-v0.6.md)
- [Reader / Notes / FeaturePack实施顺序与状态](design/06-reader-notes-execution-sequence.md)
- [008工作区/书库设计](design/03-readest-workspace-and-library.md) · [009～012后继批次设计](design/04-readest-follow-on-program.md)
- 现实现：[书库](specs/reader/real-library.md) · [正式EPUB](specs/reader/epub-engine-reading.md) · [注释](specs/reader/reading-annotations.md) · [独立阅读](specs/reader/standalone-reading.md) · [主题](specs/theme-adoption.md) · [阅读会话与统计](specs/reader/reading-sessions-and-statistics.md)
- 006研究：[报告](research/readest/report.md) · [矩阵](research/readest/capability-matrix.md) · [代码地图](research/readest/code-map.md) · [UI研究](research/readest/ui-study.md) · [决策](research/readest/decisions.md)

## 015～025（均已交付归档）

[第二阶段设计与交接](design/10-readest-delivery.md) · [对标条目归属](research/readest/ownership.md) · [新界面图册](design/reader-ui/index.html#08-reading)

| 计划 | 本轮主要界面 | 状态 |
|---|---|---|
| [015 专业阅读体验与排版](plans/archived/015-reading-and-typography.md) | [直排与版心、双书对照、阅读统计、专注控制](design/reader-ui/index.html#08-reading) | 已交付归档 · r2 pass · `2935326`（[报告](reports/reader-015.md) · [终审 r2](reviews/reader-015-r2.md)） |
| [016 全格式阅读引擎](plans/archived/016-document-formats.md) | [双页漫画、纵向条漫、格式导入、音轨配对](design/reader-ui/index.html#09-formats) | 已交付归档 · r2 pass · `a7ee911`（[报告](reports/reader-016.md) · [终审 r2](reviews/reader-016-r2.md)） |
| [017 智能辅助阅读](plans/archived/017-assisted-reading.md) | [选词查词、双语与问答、朗读控制、生词复习](design/reader-ui/index.html#10-assist) | 已交付归档 · r5 pass · `40e0da6`（[报告](reports/reader-017.md) · [终审 r5](reviews/reader-017-r5.md)） |
| [018 高级书库与知识笔记](plans/archived/018-library-and-notebook.md) | [智能书架、跨书搜索、笔记编辑、引文导出](design/reader-ui/index.html#11-notebook) | 已交付归档 · r10 pass · `04b5667`（[报告](reports/reader-018.md) · [终审 r10](reviews/reader-018-r10.md)） |
| [019 书源、传输与数据管理](plans/archived/019-sources-and-backup.md) | [导入目录、在线书库、传输队列、恢复预览](design/reader-ui/index.html#12-sources) | 已交付归档 · r2 pass · `a291fa7`（[报告](reports/reader-019-sources.md) · [终审 r2](reviews/reader-019-r2.md)） |
| [020 跨设备同步与开放生态](plans/archived/020-sync-and-integrations.md) | [服务选择、同步队列、冲突决策、第三方连接](design/reader-ui/index.html#13-sync) | 已交付归档 · r3 pass · `fff356c`（[报告](reports/reader-020-sync.md) · [终审 r3](reviews/reader-020-r3.md)） |
| [021 全平台适配与产品终验](plans/archived/021-platforms-and-parity.md) | [窄屏书架、夜读、电子墨水、辅助设置](design/reader-ui/index.html#14-platforms)、[手机竖屏](design/reader-ui/index.html#15-portrait) | 已交付归档 · r2 pass · `33b7141`（[报告](reports/reader-021.md) · [终审 r2](reviews/reader-021-r2.md)） |
| [022 选区快查消费桥](plans/archived/022-quick-lookup-selection-featurepack.md) | [选区浮条「快查」、单字气泡与 `Ctrl+Shift+L` 共享系统快查](plans/archived/022-quick-lookup-selection-featurepack.md) | 已交付归档（随 AutoOS PLAN-087 终审 pass · [报告](reports/reader-022.md)） |
| [023 互动古籍与五分钟学习计划](plans/archived/023-interactive-classics-and-study-plan.md) | [五分钟计划/SM-2 复习、古籍注层与提校、跨书引文、人物与编年](design/reader-ui/26-classics-study.png) | 已交付归档 · r2 pass · `b9032f5`（[报告](reports/reader-023.md) · [终审 r2](reviews/reader-023-r2.md)） |
| [024 AutoPacs v0.1.0 便携打包与首次发行](plans/archived/024-pacs-v0.1.0-release.md) | Windows x64 便携启动器、打包脚本与 `v0.1.0` 发布（AutoPacs `stable seq 6`） | 已交付归档 · r1 pass · `5a455d7`（[终审 r1](reviews/reader-024-r1.md)） |
| [025 跨平台 TTS 修复与 A2R 原生桌面探针](plans/archived/025-cross-platform-tts-and-a2r-probe.md) | `#[cfg(windows)]` WinRT / Linux CLI 降级、Windows & Spark 编译验证与 A2R 探针报告 | 已交付归档 · r2 pass · `b7ea050`（[报告](reports/reader-025-cross-platform-and-a2r-probe.md) · [终审 r2](reviews/reader-025-r2.md)） |

## 001～014 归档

| 计划 | 当前范围/状态 |
|---|---|
| [001 真实书库](plans/archive/001-real-library.md) | archived/r9、32/32 |
| [002 本地注释](plans/archive/002-reading-annotations.md) | archived/r4；本地A交付，历史7/9；Notes归OS协同 |
| [003 最小EPUB](plans/archive/003-epub-reflow.md) | merge 24c9838有回执；历史元数据差异保留 |
| [004 测试归属](plans/archive/004-reader-test-ownership-migration.md) | archived/delivered；框架正对照/HTTP保存有边界 |
| [005 独立阅读](plans/archive/005-standalone-epub-and-ui-acceptance.md) | archived/r1、9/9；旧原生工具限制按当时证据解释 |
| [006 Readest调研](plans/archive/006-readest-deep-research.md) | archived/r1、10/10；固定发布257行对照与研究摘要 |
| [UI026 引擎探针](https://github.com/auto-stack/auto-ui/blob/master/docs/plans/archived/026-reader-engine-embedding-and-locator-probe.md) | archived；指定样本/实验结论与局限保留 |
| [UI029 输入与接缝](https://github.com/auto-stack/auto-ui/blob/master/docs/plans/archived/029-reader-native-input-and-surface-closure.md) | archived、12/12；独立复审/landing 65bb455f由007 T-00核实 |
| [007 正式EPUB与定位兼容](plans/archive/007-epub-product-reader-and-locator-compatibility.md) | 已交付归档；独立review pass；头部12/13滞后与原生/部分直接UI证据限制分开记录，详见路线 |
| [008 主界面与书库](plans/archived/008-readest-workspace-and-library-parity.md) | 已有实现/归档，头部9/12；同会话review、exit3/not_run/GAP和22/1000压测仍需真实闭合，不视为全门通过 |
| [009 交付与导入收口](plans/archived/009-workspace-delivery-and-import-seams-closure.md) | 已归档，r4 交付 ffde2bf。头部 r3、3/8 滞后，转交项见 §12.2 |
| [010 排版与阅读控制](plans/archived/010-reading-typography-and-controls-parity.md) | 已归档，r2、8/8，交付 9e89fce |
| [011 标注笔记本](plans/archived/011-annotations-notebook-and-interoperability.md) | 已交付归档（2026-11-29，main ebd62c8）：范围样式/笔记本/检索/三格式导出与本应用JSON回导，共享域走Notes；draft 期差量见[独立补丁回执](plans/evidence/011/README.md) |
| [012 PDF正式阅读](plans/archived/012-pdf-product-reading-and-page-locators.md) | 已交付 ff75afa65，r2、8/8。[报告](reports/reader-012-pdf.md) · [复审](reviews/reader-012-r2.md) · [规格](specs/reader/pdf-reading.md) |
| [013 Notes FeaturePack宿主](plans/archived/013-notes-featurepack-host.md) | 已归档，r5 交付 5a6415a。头部 4/8，T-08 按有边界的证据关闭 |
| [014 AutoDown 书包与卡片](plans/archived/014-autodown-books-and-card-reading.md) | 已交付 cbd2f57，r2、5/5。[报告](reports/reader-014-autodown.md) · [复审](reviews/reader-014-r2.md) · [规格](specs/reader/autodown-reading.md)。 |

## 工作约定

计划簿记在主检出，实现与顺序复审按各Plan/当前有效规约使用同一权威工作位并交接；不在OS组合子模块开发，不建junction/symlink。主导仓Reader，UI缺失能力由实际owner另立最小前置，不重复取号。

Readest 固定检出 D:/autostack/readest 仅作只读研究。006 原始运行工件已清理，后续按隔离要求重建参考状态。交付以 Specs、代码及各计划验收回执为准。

[运行与测试完整入口](../README.md)
