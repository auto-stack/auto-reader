# 设计入口

更新：2026-11-05。目标为复刻Readest的大多数能力及主要界面；总设计/路线为coverage v6，007已交付，下一份008仅规划。

| 文档 | 状态 | 范围 | 对应计划 |
|---|---|---|---|
| [01 产品总设计](01-product-design.md) | proposed / coverage v6 | 已交付基线、功能与界面双目标、数据/引擎分层及完整里程碑 | 006研究、007交付、008及后继 |
| [02 EPUB引擎设计](02-epub-engine-reading.md) | 007交付设计；实现以Spec为准 | 正式阅读表面/受管资源/Locator兼容 | [007归档](../plans/archive/007-epub-product-reader-and-locator-compatibility.md) |
| [03 Readest工作区与书库](03-readest-workspace-and-library.md) | proposed | 页面状态、日用任务、数据/主题边界和视觉+交互对照；实施前冻结参考 | [008草案](../plans/008-readest-workspace-and-library-parity.md) |
| [报告](../research/readest/report.md) · [矩阵](../research/readest/capability-matrix.md) · [代码地图](../research/readest/code-map.md) · [UI研究](../research/readest/ui-study.md) · [决策](../research/readest/decisions.md) | delivered（006已归档） | 257行发布对照、源码/UI研究及证据限制 | READER-006 |

当前实现以[正式EPUB Spec](../specs/reader/epub-engine-reading.md)及其他模块Spec为准。UI029的独立复审/交付已由007 T-00核实；旧executing/9/12导航不再表示当前状态。007仍有原生工具和部分直接UI证据边界，008的新入口需要本轮新证据，不能凭归档转绿。

008下一任务为T-00固定参考与能力核实，T-01冻结协议/资源profile后实施；后续阅读增强、多格式、辅助阅读、书源/备份和同步见[里程碑路线](../roadmap-v0.6.md)。
