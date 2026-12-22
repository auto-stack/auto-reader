# 设计入口

更新于 2026-12-22。目标仍为复刻 Readest 的大多数能力及主要界面。009、010、011、013 已交付，012 已交付 PDF 双端阅读、页定位和 Notes 回访。各计划验收边界见下表第 06 项。

| 文档 | 状态 | 范围 | 对应计划 |
|---|---|---|---|
| [01 产品总设计](01-product-design.md) | proposed / coverage v9 | 已交付基线、功能与界面双目标、数据/引擎分层及完整里程碑 | 006研究、007交付、008及后继 |
| [02 EPUB引擎设计](02-epub-engine-reading.md) | 007交付设计；实现以Spec为准 | 正式阅读表面/受管资源/Locator兼容 | [007归档](../plans/archive/007-epub-product-reader-and-locator-compatibility.md) |
| [03 Readest工作区与书库](03-readest-workspace-and-library.md) | proposed | 页面状态、日用任务、数据/主题边界和视觉+交互对照；实施前冻结参考 | [008归档及未闭合项](../plans/archived/008-readest-workspace-and-library-parity.md) |
| [04 后继批次设计](04-readest-follow-on-program.md) | proposed | 009收口、010排版、011笔记、012 PDF的RDT/界面/兼容与依赖 | READER-009～012 |
| [05 FeaturePack计划影响](05-notes-featurepack-plan-impact.md) | proposed / 2026-11-10 | 所有权/新旧数据/来源协议、010 r2/011 r4/012 r2及无环依赖 | 009～013 / OS067 / NOTES006 |
| [06 Reader/Notes 实施顺序](06-reader-notes-execution-sequence.md) | 2026-12-22 | PDF、AutoDown 交付与历史证据边界 | Reader 009～014、Notes、OS、框架依赖 |
| [10 Readest 第二阶段](10-readest-delivery.md) | 015～021 草案 | 具体源码参照、交接、统一生图与验收 | [七份实施草案](../README.md) · [图册](reader-ui/index.html#08-reading) |
| [报告](../research/readest/report.md) · [矩阵](../research/readest/capability-matrix.md) · [代码地图](../research/readest/code-map.md) · [UI研究](../research/readest/ui-study.md) · [决策](../research/readest/decisions.md) | delivered（006已归档） | 257行发布对照、源码/UI研究及证据限制 | READER-006 |

当前实现以[正式EPUB Spec](../specs/reader/epub-engine-reading.md)及其他模块Spec为准。UI029的独立复审/交付已由007 T-00核实；旧executing/9/12导航不再表示当前状态。007仍有原生工具和部分直接UI证据边界，008的新入口需要本轮新证据，不能凭归档转绿。

[012 PDF](../plans/archived/012-pdf-product-reading-and-page-locators.md) 与 014 书包阅读已分别归档。历史验收中的跳过、转交和局限仍按各自计划的实测记录解释。后续格式、辅助阅读与书源同步见[路线](../roadmap-v0.6.md)。
