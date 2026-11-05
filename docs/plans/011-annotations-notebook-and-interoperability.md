---
plan_id: READER-011
status: drafting
feature_name: 精确标注、笔记本与本地互操作
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-05
plan_revision: 1
current_step: 0
total_steps: 8
base_branch: main
base_commit: 3bd4b420317194975b81837a4740bab77abe0345
depends_on: [READER-010]
supersedes_spec_components: [docs/specs/reader/reading-annotations.md, docs/specs/reader/epub-engine-reading.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/notebook-and-interoperability.md]
touched_goals: []
---

# READER-011：精确标注、笔记本与本地互操作

## 0. 变更摘要

把已有批注抽屉升级为Readest式精确标注工具与本地笔记本，补行内样式、筛选检索、可恢复的笔记编辑及结构化导入导出。只交付本地能力，不用同步入口代替同步实现。 当前drafting/r1、0/8；**本轮只规划，不实施**。本期是[Readest里程碑路线](../roadmap-v0.6.md)中的一个工作包，不单独宣称大多数能力/界面已覆盖。

## 1. 目标

真实范围上渲染三类标注样式/五个预设色及受控自定义色；稳定annotation_id的编辑/删除/回访；本地笔记本、单书/跨书检索和本应用JSON回导，保持v1/v2兼容。

非目标：不做云同步、系统URI注册、ReadEra/Moon+第三方导入、手写、任意Jinja模板、正则搜索和锚范围可变编辑；这些均保留后继。书签/摘录与全局批注的高级语义不凭本期普通标注计完整。

## 2. 架构方案

主导仓auto-reader，唯一预定实施/内检/顺序复审位为D:/autostack/auto-reader独立clone、main；沿app规约不另建worktree/共享Git目录，不在OS apps子模块开发。一app一写入者，先交接再写；当前未跟踪a2r assembly是既有材料，不接管。

真实range选区 → .at canonical locator → annotations-v2/版本化样式 → 本书引擎overlay与笔记本条目 → 稳定ID回访/导出/回导；笔记文档引用书籍/批注身份，不把复制出来的摘录当第二份可随意改锚的权威数据。

UI拥有宿主/原生输入/布局/生命周期，语言/HTTP/字节等能力按实际复现定责；本计划只修改Reader，若缺必要接口，T-00/01明确最小owner前置及交付提交，不能在本合同中默许改他仓源码。框架候选计划先核现有匹配避免重复取号。跨仓环境覆盖→兄弟clone→主检出，不建junction/symlink。OS装配另做精确pin交付。

## 3. 技术栈

.at业务、AutoUI双profile、既有VM HTTP/受管资产/JSON持久化、doc-surface与固定引擎桥；平台JS/TS只在既有端口/引擎适配边界。沿官方vendor/themes与宿主family+mode，正文偏好与壳主题分层，不手改生成Rust/Vue或主题快照。非框架改动不跑auto-lang cargo/docs_gen。

## 4. 需求分析与背景调查

2026-11-05用户授权：008几乎做完，规划后续几个计划；延续复刻Readest大多数能力和界面目标。本轮可写计划/目标设计/路线/导航及本地文档提交，不启动应用/实现/新代理/chat，不虚构预算、模型角色或实施授权。

起草base=3bd4b420317194975b81837a4740bab77abe0345，当前main；代码/Specs为起草观察，实施时重新冻结交付cohort。008位于[归档](archived/008-readest-workspace-and-library-parity.md)，但同会话review、未完整双端门、原生多选/二进制通道等仍有缺口。后续是否就绪看实际验收及精确交付，不按archive/计数判定。当前[书库Spec](../specs/reader/library-workspace.md)和[界面Spec](../specs/reader/readest-interface-parity.md)含delivered+pending口径，009负责据实校正；本轮不改canonical Spec。

现有annotations update只允许kind/comment/tags，换锚语义=删除+新建；v2保旧字段并带canonical locator。现有search是精确子串≤2000章/≤50结果、诚实truncated；导出主要为MD。标注工具栏/笔记本/多色range覆盖没有独立现行合同，adapter没有显式addAnnotation/draw-annotation消费，须T-00核实际引擎接缝，不从foliate库存在推断产品已实现。

Readest参考固定v0.12.16@3cc39ad7，见[代码地图](../research/readest/code-map.md)、[矩阵](../research/readest/capability-matrix.md)与[UI研究](../research/readest/ui-study.md)；是固定版本证据，不宣称最新。研究检出D:/autostack/readest只读；原始006工件已清理。执行参考先证独立未登录、真实profile/cookies零接触，沿008 v4隔离与断网，不运行用户云会话。

| 真实起草源 | SHA256 |
|---|---|
| src/back/annotations.at | d503841cc5727fe74321e8757d57ff537fb2b6b9b18ea33f4c3361a6091225aa |
| src/back/locator.at | a4fd95768b5ea66391931099270d1d1159a70ce999981d86476a06868b875a2c |
| docs/specs/reader/reading-annotations.md | 62848bc838bc75f251c9876d7f5fa11e245bc84d3307ce9196360a6ab19793e5 |

## 5. 详细设计

1. T-00重建Readest HighlightOptions/BooknoteView/SearchOptions/Notebook/ExportMarkdownDialog实际状态，冻结选择工具条、样式、筛选、笔记自动保存、结果/导出预览的宽窄明暗判据。先整链验证应用控制真实引擎overlay、跨段与跨页范围以及当前页面生命周期，不扩展成重写排版器。
2. T-01冻结annotations兼容扩展/样式版本、颜色/不透明度/样式枚举、笔记文档schema、并发修订及导入格式。旧v1/v2可读写不丢未知已支持字段，必要版本迁移先备份/读回；范围仍不可变，编辑评论/颜色不改locator/annotation_id，范围变更继续明确删除+新建。
3. 高亮/下划线/波浪线与五预设/自定义色实际画在canonical range，不用整段底色或侧栏色点替代。多条相交、跨段、CJK/ruby样本、滚动/重排/冷重启、删除后不复活直接验证；无法唯一重定位保quote及needs_relocate，不静默跳第一处。选择工具条复制/保存的文本保原有段落语义。
4. 本地笔记本支持书籍/批注回链、Markdown纯文本编辑预览、自动保存状态/失败重试、标签与搜索；自动保存按文档revision拒绝覆盖更新版本，切书/关闭/网络写失败不丢草稿或标已保存。用户手写笔记内容与自动引用块分开，删批注后笔记保留并明确来源已删。
5. 单书检索增加大小写/整词/章范围选项、章节分组与可定位命中；跨书覆盖题名/批注/笔记文本及明确选择范围。CJK整词规则、Unicode大小写与重叠出现序在T-01冻结，不宣称通用语言学分词。结果分页/总量/截断和冷重启索引一致；不扩为跨书原文全文索引，不把原有限50条静默删除。
6. 导出MD/纯文本/版本化本应用JSON，过滤/预览/转义/来源齐；JSON回导在相同书籍source_hash与有效canonical锚下保留ID并去重，冲突预检/明确选择，不静默覆盖评论或合并错书。跨版本未知字段/格式/伪造书ID/quote/CFI拒绝且零写入；导入逐书提交，部分失败如实反馈。第三方格式另立适配，不能称Readest原生JSON已兼容。
7. 文档、选区、样式与批操作资源限额/自动保存节流/检索分页/导入大小在T-01先冻结。导出不执行用户Markdown/模板脚本；JSON导入不能信任客户端自述验证通过，必须走已有原文核验及新的版本门。

共同约束：book_id/source_hash、受管原件与annotation_id保持；坏文件/未知版本/写失败要具名并保原件/备份，不空数组回落。写协议按已证明能力，不冒充断电原子性。发布/数据机制不确定先做T-00/01有界核查和决策，再实施；不能为过门降阈值、删必需case或将具名GAP计PASS。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/reader/notebook-and-interoperability.md | 无文档/回导合同 → 本地笔记/revision/来源与检索、三格式及本应用JSON导入协议 | 使功能/数据与证据一致 | AC-01/04/05 |
| SD-02 | modify | docs/specs/reader/reading-annotations.md | 基础kind/comment/tags与MD → 兼容样式/筛选/导出回导验证，不改锚不可变原则 | 使功能/数据与证据一致 | AC-02/03/05 |
| SD-03 | modify | docs/specs/reader/epub-engine-reading.md | 选区回传 → canonical range overlay消费/清理/重排恢复 | 使功能/数据与证据一致 | AC-02/03 |
| SD-04 | modify | docs/specs/reader/readest-interface-parity.md | 注释抽屉 → 选区工具/笔记本/检索/导出状态及真实交互 | 使功能/数据与证据一致 | AC-01/03～06 |

所有新增Spec/模块/测试路径为提案，T-01冻结并在work沉淀；本轮不写canonical Spec/旧ledger/生成index。设计导航见[后继批次设计](../design/04-readest-follow-on-program.md)，新增功能仅按本期RDT子范围更新矩阵，不把部分包装成整行完整。

## 6. 测试设计

拟新增 python tests/product/verify_notebook_interop.py --profile vue|vm --auto-bin <固定auto> --out-dir <隔离>；T-02注册N-01～04，T-05闭合；并复用tests/annotations/verify_local.py、007产品门的相关身份/回访/导出负控。

| Case ID | owner_stage / AC | 输入、操作与实际路径 | 可观察oracle/关闭条件 |
|---|---|---|---|
| N-01 | work；AC-02/03 | 范围样式与身份：重复句第二处/跨段/相交样式/重排/重启/删后再开 | 真实overlay位置与canonical quote一致、旧v1/v2身份保持，删除不复活；假段底色不得通过 |
| N-02 | work；AC-04 | 笔记保存与回链：编辑/自动保存、切书/迟到写/写失败、来源批注删除 | revision冲突拒写、草稿/内容保留，保存状态真实；回链同处/来源已删明确 |
| N-03 | work；AC-05 | 检索与筛选：中文/混排/大小写/整词、同句多处/分页/章域和跨书 | 命中集合/次序/总数/定位与独立oracle一致，截断可见，不偷换全书全文范围 |
| N-04 | work；AC-02/05/06 | 导出回导及拒绝：三格式导出、合法JSON回导、重复/冲突/错书/伪CFI/截断文件 | 独立解析比对稳定ID/quote/locator/文本转义；拒绝旧文件hash不变，合法回导/冷读回正确 |

实际生产者/消费者即第2节流向，work阶段的T-00/01记录接口/版本/支持与拒绝边界，T-02注册永久case及自制/可再分发语料。每case覆盖本表声明的所有腿；根ID有一条PASS不代表其他腿已关闭。UI必须真实输入→产品动作→独立API/文件读回，不能预写/直接JS设Range冒充选择或保存。两profile分别真实产品窗/页面，独立Rust实验窗不作替代。

必需case缺失/重复/零选择/GAP/not_run/环境失败非零，全体真实PASS才exit0；对照任务/截图/几何/数据分账。工件使用自有隔离目录/自有进程，内容hash/命令/预期实际/退出码可追溯，清理前保耐久摘要，旧已删材料不当新证据。实际破坏性变异只进隔离数据，证明红→还原绿，不只测试mock或静态文字。

实施者内检后，同clone暂停写入，由独立上下文final reviewer复演全部四组核心case中的高风险实际UI、冷读回、反例及视觉对照，绑定精确source/tool/engine/参考身份。用户未指定角色/模型，本轮不派代理；同会话自审不能记为独立终审。前置尚未通过时可以继续只读准备，不能抢写同一app或推进依赖实现。

## 7. 验收标准

| ID | owner_stage | 可观察标准与验证 |
|---|---|---|
| AC-01 | work | 标注/笔记本/搜索/导出参考状态、overlay路径与资源/版本规则在写入前冻结；验证见N-01～04及T-00～05 |
| AC-02 | work | 旧v1/v2兼容、annotation_id/source_hash/locator语义不变；合法样式扩展与坏数据拒写正确；验证见N-01～04及T-00～05 |
| AC-03 | work | 三式五色与自定义色真实range渲染、复制/编辑/删除/回访/重排重启全链正确；验证见N-01～04及T-00～05 |
| AC-04 | work | 笔记本编辑预览/自动保存/失败草稿/revision冲突/回链及删除来源提示冷读回正确；验证见N-01～04及T-00～05 |
| AC-05 | work | 单书/跨书声明范围检索及MD/TXT/JSON导出、本应用JSON回导去重/冲突/错锚拒绝均实证；验证见N-01～04及T-00～05 |
| AC-06 | work | 两端新旧必需门和本期视觉状态全PASS，真实负控红→还原绿；Spec/RDT只记实际子范围；验证见N-01～04及T-00～05 |
| AC-07 | review | 独立上下文按第6节复演，绑定精确revision/commit/cohort，AC-01～06全部通过才reviewed；否则needs_fix/needs_replan/具体阻塞 |
| AC-08 | merge | 独立review pass后精确主干交付/canonical/导航/归档/计数、耐久回执与自有清理闭合，不碰其他WIP或OS pin |

本期RDT子范围见[批次设计映射表](../design/04-readest-follow-on-program.md)；T-00逐行补参考状态、已到/未到与可查证据。服务/平台/未实现高级项不得悄自排除分母；不预报覆盖率。

## 8. 执行步骤

所有步骤未执行；依赖交付后的下一入口为T-00。预定clone/main在第2节，work重新核WIP/HEAD，不改动008他人持续写入。T-00/01是有界核查，未决机制必须产出可行/owner前置/needs_replan决定，不无期限试错。

| ID | owner_stage | 依赖 | 真实改面/动作 | 关闭验证与预期 | AC |
|---|---|---|---|---|---|
| T-00 | work | 010交付 | 参考与引擎overlay核实：核annotations/locator、reading_page、adapter和Readest标注/笔记/导出状态 | 静态/整链决策摘要及参考状态表可复查，未验证保持具名 | AC-01 |
| T-01 | work | T-00 | 版本与互操作冻结：冻结新笔记/样式schema、ID/冲突/回导协议、Unicode检索规则与资源限额 | 协议/合法坏样例/限额与owner前置有实证，未知机制不先持久化 | AC-01/02 |
| T-02 | work | T-01 | 范围样式和工具条：改annotations/jsonx/api及adapter/reading_page，三式五色/自定义色、overlay生命周期 | 本步相关数据/协议与合法拒绝对照通过；后续UI腿不提前标PASS | AC-02/03 |
| T-03 | work | T-02 | 笔记本与保存回链：新增笔记本.at模块/页面（路径T-01冻结），revision保存/草稿/预览/回链 | 本步相关用户任务真实UI腿通过；数据oracle只是独立读回 | AC-04 |
| T-04 | work | T-03 | 检索和导入导出：改搜索/注释与导出端点及新增JSON回导，过滤/分页/冲突预检和UI预览 | 本步相关合法/失败/恢复逐腿成立，保身份与原文件 | AC-05 |
| T-05 | work | T-04 | 两端新旧门及沉淀：建立verify_notebook_interop.py，完整N-01～04/真实反例，007/009/010受影响回归与Spec/矩阵沉淀 | N-01～04及冻结旧门双端完整全PASS，反例真红→还原绿 | AC-01～06 |
| T-06 | review | T-05 | 独立上下文同clone复演第6节，核Spec/范围/证据与视觉业务 | AC-01～06全PASS，精确reviewed_commit/revision；不得只写HEAD或同会话pass | AC-07 |
| T-07 | merge | T-06 pass | 精确落地/canonical核验、归档导航/8-of-8与耐久摘要、自有scope清理 | 实际交付回执/归档一致，不动008旧历史标准、他人WIP或OS gitlink | AC-08 |

## 9. 复审记录

2026-11-05：stage: new；READER-011 r1；outcome: blocked（仅实施依赖：READER-010尚未交付，草案已就绪）；next: READER-010真实交付后work T-00。

新建T-00～07、AC-01～08、N-01～04及上述SD增量。当前0/8，无新实现/应用运行/截图/测试成绩。该记录是草案交接，不是独立实施复审，也不代表008原欠项已经关闭。

起草自检：本批12份Reader文档166个本地链接有效；四份计划0～10节、各8任务/8AC/4组用例完整，009～012唯一、下一号013；引用源hash与既有Spec路径已核，本轮改动范围的两仓diff --check通过。只说明合同结构/引用可交接，不是产品门已通过。

## 10. 待澄清事项

overlay真实控制、Markdown预览/Unicode检索原语由T-00/01核实，不通过就实际owner最小前置。笔记本仅本地；跨书原文索引、任意模板/第三方导入、云同步不据本期记完成。

无阻塞规划的用户问题；实施前由上述任务核实。涉及改变目标/降低验收/扩大仓范围的实质变更另修revision并具体说明，不把合理实现选择变成重复请求用户许可。
