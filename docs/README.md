# AutoReader 产品规划与执行入口

更新：2026-11-05。008主要界面/书库已落地并有归档记录，完整双端门/独立复审及导入接缝尚待收口；本轮新建009～012四份正式草案，均drafting/r1、0/8，只规划不实施。目标仍是Readest大多数能力和主要界面。

- [产品总设计（coverage v7）](design/01-product-design.md)
- [里程碑路线与后继工作包](roadmap-v0.6.md)
- [008工作区/书库设计](design/03-readest-workspace-and-library.md) · [009～012后继批次设计](design/04-readest-follow-on-program.md)
- 现实现：[书库](specs/reader/real-library.md) · [正式EPUB](specs/reader/epub-engine-reading.md) · [注释](specs/reader/reading-annotations.md) · [独立阅读](specs/reader/standalone-reading.md) · [主题](specs/theme-adoption.md)
- 006研究：[报告](research/readest/report.md) · [矩阵](research/readest/capability-matrix.md) · [代码地图](research/readest/code-map.md) · [UI研究](research/readest/ui-study.md) · [决策](research/readest/decisions.md)

## 计划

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
| [009 交付与导入收口](plans/009-workspace-delivery-and-import-seams-closure.md) | drafting/r1、0/8；先交接008，只修实际剩余项，完整原标准/独立review后交付 |
| [010 排版与阅读控制](plans/010-reading-typography-and-controls-parity.md) | drafting/r1、0/8；等待READER-009真实交付，先核可行性/参考/协议 |
| [011 标注笔记本](plans/011-annotations-notebook-and-interoperability.md) | drafting/r1、0/8；等待READER-010真实交付，先核可行性/参考/协议 |
| [012 PDF正式阅读](plans/012-pdf-product-reading-and-page-locators.md) | drafting/r1、0/8；等待READER-011真实交付，先核可行性/参考/协议 |

## 工作约定

计划、实现和顺序复审使用D:/autostack/auto-reader独立clone main，一app一写入者；不在OS组合子模块开发，不建junction/symlink。主导仓Reader，UI缺失能力由实际owner另立最小前置，不重复取号。

Readest固定检出D:/autostack/readest仅作只读研究；006原始运行工件已清理，后继实施前按隔离规约重建所需参考状态，不使用用户profile。现实现单源为docs/specs；本轮仅新增合同与批次目标设计/路线/导航，不改canonical Spec、源码或旧ledger。009不以008归档代替验收；010～012不能提前继承未核实能力，受影响任务须直接重验。

[运行与测试完整入口](../README.md)
