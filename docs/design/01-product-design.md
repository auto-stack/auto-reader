# AutoReader：产品总设计与 Readest 覆盖目标

状态：proposed（目标设计）；更新：2026-11-10；Readest coverage v8。现实现仍以docs/specs与代码为准，本文描述产品目标与后续设计。

## 1. 产品定位与成功定义

AutoReader是以本地阅读为基础的完整个人电子书阅读器。本里程碑要复刻Readest的大多数已发布能力及主要界面，覆盖书库、阅读/排版、选区标注、多格式、辅助阅读、书源与同步；AutoOS知识流是额外集成方向。

固定研究基线来自已交付[006](../plans/archive/006-readest-deep-research.md)：Readest v0.12.16（3cc39ad7），[矩阵](../research/readest/capability-matrix.md)257行发布对照（259减C04-010主分支候选和C05-035 code-only），另列主分支候选。此数字是盘点分母，不是逐项实测通过数。旧待验证/待裁定排除和约25项服务条件必须继续核实，不能擅自缩小目标。

成功同时要求功能真实可用和主要界面交互相近：相同任务下，信息层级、区域布局、控制位置、内容密度、状态反馈及操作路径可对照；界面中的操作需要真实数据闭环。截图相似、数据字段存在或引擎装载成功均不能独立代表覆盖。平台适配和服务依赖另列；当前Windows的Vue/原生VM为必验路径，Linux仍有发行版前置，移动/电子墨水不自动等于同期交付。

当前不宣称覆盖百分比，也不擅设“大多数”的数值比例。按每份计划冻结RDT子范围、每批更新实证；009 T-00继续提交各域剩余差距、里程碑覆盖目标/核心任务及具名例外提案，需用户裁定的范围单列；不阻断008已明确范围内的核查，不在做完后倒定口径。

## 2. 当前基线与下一步

[001～005](../README.md)已交付基础书库、TXT/MD、EPUB数据面、注释搜索导出与独立阅读测试；[006调研](../research/readest/report.md)、[UI026实验](https://github.com/auto-stack/auto-ui/blob/master/docs/plans/archived/026-reader-engine-embedding-and-locator-probe.md)、[UI029收口](https://github.com/auto-stack/auto-ui/blob/master/docs/plans/archived/029-reader-native-input-and-surface-closure.md)有各自交付记录。[007正式EPUB](../plans/archive/007-epub-product-reader-and-locator-compatibility.md)已通过独立复审并归档，不再是等待029的草案。

| 当前观察 | 仍待对齐的产品面 |
|---|---|
| EPUB已使用受管文档引擎，具有结构/CSS、图片、目录/脚注、分页/滚动和基本偏好 | 高级字体/样式、复杂出版物、图片查看、多列/竖排等逐项实测与补齐 |
| Locator兼容、真实选区/标注、搜索、导出及恢复已形成产品链 | 多色样式、笔记本/跨书查找、更多导出及新入口直接编辑/删除证据 |
| 008已实现真实封面、网格/列表、检索排序筛选、分组标签/状态、详情和批操作 | 原生多选、EPUB web/封面字节链、千条与完整双端视觉/交互及独立复审仍需收口；具体见009 |
| 官方themes快照和宿主family+mode已采纳 | 新工作区沿用语义token，窄屏/大字号/明暗/宿主切换验证 |
| 007有当前cohort独立review和headed smoke适用证据 | 原生工具/CDP、schema drift/run_ui及部分直接UI操作仍有证据边界，不代表新布局自动通过 |

007头部12/13与归档回执有计数滞后，以实际独立review和交付事实区分，不仅凭归档或计数判断全验收。008受影响的操作必须重新获得直接证据；历史限制不作为未来放宽验收的授权。详见[路线](../roadmap-v0.6.md)与007复审记录。

当前[008](../plans/archived/008-readest-workspace-and-library-parity.md)已在代码/归档落地，但头部archived/9-of-12、同会话T-10与exit3/pending不证明全门完成。W-04仅22条查询/部分导入，W-12仅API变异补录，不能替代原合同完整千条/双端门。canonical Spec的delivered与pending冲突由009实施按实证修正，本轮不改Spec，也不重写旧验收标准。

当前待实施合同按FeaturePack修订：[010 r2](../plans/010-reading-typography-and-controls-parity.md)补重排/草稿/来源接缝；[011 r4](../plans/archived/011-annotations-notebook-and-interoperability.md)已将共享正文/编辑/查询/互操作统一复用Notes并归档交付（2026-11-29）；[012 r2](../plans/012-pdf-product-reading-and-page-locators.md)补PDF typed来源扩展与跨应用回访。009仍走原收口，不新增Notes依赖。已执行的[013 r2](../plans/013-notes-featurepack-host.md)由[OS067](../../../auto-os/docs/plans/067-notes-featurepack-product-closure.md)/[NOTES006](../../../auto-notes/docs/plans/006-featurepack-service-and-editor.md)首包链承接，不等010/011，也不能用OS065归档代替联合实证。

分工/参考状态与有条件依赖见[04批次设计](04-readest-follow-on-program.md)和[05影响核对](05-notes-featurepack-plan-impact.md)。Readest大多数能力与界面目标、旧数据兼容及双端真实验收不变。CBZ与更多格式、公共查询/翻译/TTS/双书、书源备份和同步仍在里程碑内。

## 3. 对标能力域

| 域 | 目标 |
|---|---|
| C01 书库 | 文件选择/拖放/批量/网络导入、封面元数据、去重、分组标签、排序筛选、移除恢复、备份迁移 |
| C02 阅读与排版 | 滚动分页、多列、字体/行距/边距、主题/出版物CSS、图片/表格/代码/公式、CJK/竖排、脚注导航 |
| C03 标注与定位 | 精确选择/复制、高亮书签批注、笔记本/查找、回访与定位、导出互操作 |
| C04 多格式 | EPUB、PDF、MOBI/AZW3、FB2、CBZ、TXT及矩阵其他格式，分别验证可读/可选/可标注的深度 |
| C05 辅助阅读 | 词典百科、翻译、TTS与定位跟随、双书对照、统计、专注与无障碍 |
| C06 书源传输 | OPDS、calibre/自建源、URL导入、局域网和设备互通 |
| C07 同步生态 | 书籍/位置/偏好/注释同步、离线队列、冲突、自托管/第三方、外部导出及平台差异 |
| C08 AutoOS知识流 | 带原文、稳定来源和附件的Notes/Jade交接，不作为独立本地阅读前置 |

每域以[矩阵](../research/readest/capability-matrix.md)稳定ID为准，完整/部分/缺失/待验证与平台条件分别记；简单分组不替代嵌套智能规则，入口不替代业务。OCR等基线外扩展、候选/计划中/code-only另列，不混入发布覆盖成绩。

## 4. 架构与所有权

书库/资产层拥有book_id、source_hash、受管原件、覆盖元数据和索引。文档/引擎适配层按格式提供资源、目录、排版、选区、查找与定位。阅读交互层承载壳、工具栏、侧栏、选区与偏好。Reader标注/引用层拥有旧annotation_id、原句/上下文、格式定位器与显示样式；新增共享笔记由Notes服务持有note_id、正文、修订与回执，Reader不另造共享正文库。服务层按公共契约接词典、翻译、TTS、书源、同步及跨app交接。不同引擎不能各建一套书库或注释身份。

继续采用应用数据/服务主干.at + AutoUI壳 + 成熟文档引擎。007已经将[02 EPUB设计](02-epub-engine-reading.md)产品化，不再停留于“先做嵌入探针”的决策阶段。Readest及其foliate-js fork与上游库不是等价物，沿[代码地图](../research/readest/code-map.md)/[决策](../research/readest/decisions.md)核许可和实际能力；业务不移植成React/Tauri，不手改生成Rust/Vue，运行时不依赖研究检出。

Reader主导产品UI、资产/数据、定位核验与消费者验收；UI拥有宿主/输入/桥/合成/生命周期，语言与网络按实际owner定责。新增多选、speech或表面能力先核公开接口/运行路径，缺失时在实际主导仓建立最小前置，不能因为底层库存在就声称.at双端已可用。外部应用只作具名长尾过渡，不代替主要阅读体验。

## 5. 界面、主题与工作流

界面复刻以固定版Readest真实状态为参照，不凭记忆预设侧栏结构。各计划T-00重新采集同语料/语言/主题/尺寸参考，再冻结关键区域、尺寸/密度容差、主要控制与焦点流。最小宽窄屏1200×800/480×900；本轮尚无新参考截图或运行结果。

008界面范围包括书库空/加载/错误/过滤无结果、封面网格/列表、搜索排序/筛选、多选操作条、详情编辑/封面替换、逐书导入结果；阅读工作区整理书名/返回/工具栏、目录/搜索/笔记侧栏、外观及选区操作，返回保留书架查询/分组/滚动。新增入口必须实际创建/编辑/删除/回访，不能以隐藏旧入口或静态按钮制造完成感。后续格式、辅助阅读、书源与同步分别增加自己的参考页面与任务。

应用chrome消费官方themes快照及宿主family+mode，不为贴近Readest写第二套主题或改vendor；允许有依据的品牌/平台字形差异，布局与流程依旧对照。正文light/sepia/dark等出版物阅读偏好与壳主题分层，优先级沿[主题Spec](../specs/theme-adoption.md)。键盘、中文IME、系统无障碍、大字号、焦点与表面遮挡/裁剪必须在真实两端验证。

## 6. 数据与兼容

沿007保留Locator v1/v2兼容、book_id/source_hash、annotation_id、原句与重复句消歧。CFI来自真实文档树/范围并经.at原文核验，百分比只用于展示；不能凭扁平文本章段号制造可逆CFI。无法唯一映射保留原数据并明确needs_relocate；PDF页/坐标另有格式语义，不强制全库升级或更换身份。

008的组织关系/视图偏好已用book_id关联的版本化catalog sidecar；元数据为用户覆盖，不重写出版物。缺新文件可默认读旧库，损坏文件须保留和具名报错，不用空数组假装空库。封面受管复制、路径/类型/大小校验；批导入沿逐书事务和去重，取消停尚未开始项，部分成功明确，不承诺未证明的跨文件原子性。后继新增偏好/笔记/页锚的协议、API、资源/性能profile在各自T-01先冻结再写入。

Notes FeaturePack首包已开始实现并由OS067/NOTES006/READER013待验收合同收口：固定版本构建时共享组件与单一笔记后台；当前实现/冒烟不等于全部双端/来源回访通过。Reader验来源语义、Notes验结构/权限并持久正文/修订/回执，旧本地标注/纯书签保留，持久草稿/冲突复用Notes公共适配。Jade知识组织、全量旧库迁移、AutoLens/附件和查询能力按后继公共契约分包。通道复用AutoOS公共通信与DevTools（[通信RFC](https://github.com/auto-stack/auto-os/blob/main/docs/design/strategy/auto-app-communication-v0.6.md)、[DevTools RFC](https://github.com/auto-stack/auto-os/blob/main/docs/design/strategy/system-devtools-v0.6.md)），保留本地导出，不重开002-B。

## 7. 质量、覆盖与交付

每份计划以真实用户任务绑定RDT和AC；截图/几何与功能/数据恢复分账，参考版本/语料/工具/引擎/cohort可追溯。007以前的成绩只证明原范围，不作为当前新入口实测。旧研究原始运行目录已清理，按[baseline](../research/readest/baseline.md)隔离重建，不能引用已删工件作新证据。

新旧必需门完整全PASS，缺项/GAP/not_run/零选择非零，保有区分力的坏数据/错会话/拒写等反例红→还原绿。性能先按固定机器/语料/冷热状态实测并冻结资源边界，不凭空继承旧延迟数字。出版物/格式不支持要具名，不静默丢内容后称兼容。独立上下文final review先于交付/归档，内检不替代终审。

计划簿记留主检出；开发/顺序复审按各Plan及当前有效规约使用同一权威树，独立上下文复审期间暂停实现写入；OS子模块仅组合pin，应用交付与系统装配分开，跨仓禁junction/symlink。010～012仅修订计划、009/013在途工作原样保留，本次不修改产品源码、canonical Spec或旧ledger，不实施、不推送或升级OS pin。

[规划入口](../README.md) · [路线图](../roadmap-v0.6.md) · [当前实现](../specs/reader/epub-engine-reading.md)
