# AutoReader 产品规划与执行入口

更新：2026-11-10。本轮审核Notes FeaturePack对未实施计划的影响，修订010 r2、011 r4、012 r2（均drafting/0-of-8），009/013在途状态不变；新共享笔记正文/编辑归Notes，Reader保来源/定位/显示与旧本地兼容。详见[影响核对](design/05-notes-featurepack-plan-impact.md)。本次无产品实施/验收。

- [产品总设计（coverage v8）](design/01-product-design.md)
- [里程碑路线与后继工作包](roadmap-v0.6.md)
- [Reader / Notes / FeaturePack实施顺序与状态](design/06-reader-notes-execution-sequence.md)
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
| [009 交付与导入收口](plans/009-workspace-delivery-and-import-seams-closure.md) | executing/r3、头部3/8；原收口与验收继续，不新增FeaturePack依赖 |
| [010 排版与阅读控制](plans/010-reading-typography-and-controls-parity.md) | drafting/r2、0/8；仍依009，补已交付共享入口的重排/草稿/焦点兼容 |
| [011 标注笔记本](plans/archived/011-annotations-notebook-and-interoperability.md) | 已交付归档（2026-11-29，main ebd62c8）：范围样式/笔记本/检索/三格式导出与本应用JSON回导，共享域走Notes；draft 期差量见[独立补丁回执](plans/evidence/011/README.md) |
| [012 PDF正式阅读](plans/012-pdf-product-reading-and-page-locators.md) | drafting/r2、0/8；仍依011，先证PDF typed来源在Notes合同内支持，否则owner前置 |
| [013 Notes FeaturePack宿主](plans/013-notes-featurepack-host.md) | executing/r2、头部0/8；EPUB首包经Notes/OS里程碑接力；原r2修订保留，尚未完成联合验收 |

## 工作约定

计划簿记在主检出，实现与顺序复审按各Plan/当前有效规约使用同一权威工作位并交接；不在OS组合子模块开发，不建junction/symlink。主导仓Reader，UI缺失能力由实际owner另立最小前置，不重复取号。

Readest固定检出D:/autostack/readest仅作只读研究；006原始运行工件已清理，后继实施前按隔离规约重建所需参考状态，不使用用户profile。现实现单源为docs/specs；本轮仅修订合同与目标设计/路线/导航，不改canonical Spec、源码或旧ledger。009不以008归档代替验收；010～012不能提前继承未核实能力，受影响任务须直接重验。

[运行与测试完整入口](../README.md)
