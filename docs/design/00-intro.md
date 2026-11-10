# 设计入口

更新：2026-11-10。目标为复刻Readest的大多数能力及主要界面；总设计/路线为coverage v8，007已交付，008主要功能落地但全门待收口，009/013执行中，010～012按FeaturePack修订。

| 文档 | 状态 | 范围 | 对应计划 |
|---|---|---|---|
| [01 产品总设计](01-product-design.md) | proposed / coverage v8 | 已交付基线、功能与界面双目标、数据/引擎分层及完整里程碑 | 006研究、007交付、008及后继 |
| [02 EPUB引擎设计](02-epub-engine-reading.md) | 007交付设计；实现以Spec为准 | 正式阅读表面/受管资源/Locator兼容 | [007归档](../plans/archive/007-epub-product-reader-and-locator-compatibility.md) |
| [03 Readest工作区与书库](03-readest-workspace-and-library.md) | proposed | 页面状态、日用任务、数据/主题边界和视觉+交互对照；实施前冻结参考 | [008归档及未闭合项](../plans/archived/008-readest-workspace-and-library-parity.md) |
| [04 后继批次设计](04-readest-follow-on-program.md) | proposed | 009收口、010排版、011笔记、012 PDF的RDT/界面/兼容与依赖 | READER-009～012 |
| [05 FeaturePack计划影响](05-notes-featurepack-plan-impact.md) | proposed / 2026-11-10 | 所有权/新旧数据/来源协议、010 r2/011 r4/012 r2及无环依赖 | 009～013 / OS067 / NOTES006 |
| [06 Reader/Notes实施顺序](06-reader-notes-execution-sequence.md) | 本地状态汇总 / 2026-11-10 | FeaturePack里程碑、阅读链、后续Notes附件/知识交接及提交边界 | Reader009～013 / NOTES002/003/006 / OS065/067 |
| [报告](../research/readest/report.md) · [矩阵](../research/readest/capability-matrix.md) · [代码地图](../research/readest/code-map.md) · [UI研究](../research/readest/ui-study.md) · [决策](../research/readest/decisions.md) | delivered（006已归档） | 257行发布对照、源码/UI研究及证据限制 | READER-006 |

当前实现以[正式EPUB Spec](../specs/reader/epub-engine-reading.md)及其他模块Spec为准。UI029的独立复审/交付已由007 T-00核实；旧executing/9/12导航不再表示当前状态。007仍有原生工具和部分直接UI证据边界，008的新入口需要本轮新证据，不能凭归档转绿。

当前下一可执行入口是009 T-00：与008写入者交接并核剩余证据/接口；阅读链010仍依009；011共享部分消费013/NOTES006/OS067首包，012再扩PDF来源协议；后续按实际里程碑交付。008归档中的同会话review、not_run/GAP及22/1000压测不算完整通过；完整标准不降低。正式合同和后继CBZ/辅助阅读/书源同步见[路线](../roadmap-v0.6.md)。
