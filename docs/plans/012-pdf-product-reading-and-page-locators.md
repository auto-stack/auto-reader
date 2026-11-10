---
plan_id: READER-012
status: drafting
feature_name: PDF正式阅读、文本标注与页定位
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-10
plan_revision: 2
current_step: 0
total_steps: 8
base_branch: main
base_commit: 3bd4b420317194975b81837a4740bab77abe0345
depends_on: [READER-011]
supersedes_spec_components: [docs/specs/reader/real-library.md, docs/specs/reader/reading-annotations.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/pdf-reading.md]
touched_goals: []
---

# READER-012：PDF正式阅读、文本标注与页定位

## 0. 变更摘要

引入首个正式固定版式格式PDF：受管导入、真实渲染、缩略图/目录、缩放/平移/分页、文本选择搜索标注与可靠页定位。PDF资产和适配器必须完整离线可用，不能以仓内已有foliate-pdf.js或打开外部应用计交付。 当前drafting/r2、0/8；**本轮只规划，不实施**。本期是[Readest里程碑路线](../roadmap-v0.6.md)中的一个工作包，不单独宣称大多数能力/界面已覆盖。

## 1. 目标

沿现有书库/身份及Notes FeaturePack接入PDF专属工作区和typed page locator；文本PDF支持精确选择/标注/回访，扫描件支持可见页阅读与页书签，并清楚显示无文本能力。

非目标：不做OCR、PDF正文编辑/签名/原件改写、TTS、口令解密/DRM绕过、所有扫描编解码变体、CBZ/CBR和其他格式。加密/损坏/超额文件具名拒绝，不声称PDF全兼容；Readest PDF标注成功证据不足仍需本计划自身建立。

## 2. 架构方案

主导仓auto-reader；预定唯一实施/内检/顺序复审树为 D:/autostack/.wt/reader-012/auto-reader，分支 codex/reader-012-dev，尚未建立。work先按届时有效规则核准实际工作位/提交，计划簿记留主检出，不接管009或013当前写入。实施与独立上下文复审顺序使用同一权威树；本轮不创建工作树或改动产品。

真实文件选择/导入 → .at受管PDF原件/书目身份 → 固定许可与hash的pdfjs/worker/decoder资源 → doc-surface内PDF专属adapter/文本层 → .at权威页/文本核验 → typed locator/Notes共享笔记与Reader页书签 → 缩放/重启后回同页同原文。

UI拥有宿主/原生输入/布局/生命周期，语言/HTTP/字节等能力按实际复现定责；本计划只修改Reader，若缺必要接口，T-00/01明确最小owner前置及交付提交，不能在本合同中默许改他仓源码。框架候选计划先核现有匹配避免重复取号。跨仓环境覆盖→兄弟clone→主检出，不建junction/symlink。OS装配另做精确pin交付。

## 3. 技术栈

.at业务、AutoUI双profile、既有VM HTTP/受管资产/JSON持久化、doc-surface与固定引擎桥；平台JS/TS只在既有端口/引擎适配边界。沿官方vendor/themes与宿主family+mode，正文偏好与壳主题分层，不手改生成Rust/Vue或主题快照。非框架改动不跑auto-lang cargo/docs_gen。

## 4. 需求分析与背景调查

2026-11-05用户授权：008几乎做完，规划后续几个计划；延续复刻Readest大多数能力和界面目标。本轮可写计划/目标设计/路线/导航及本地文档提交，不启动应用/实现/新代理/chat，不虚构预算、模型角色或实施授权。

起草base=3bd4b420317194975b81837a4740bab77abe0345，当前main；代码/Specs为起草观察，实施时重新冻结交付cohort。008位于[归档](archived/008-readest-workspace-and-library-parity.md)，但同会话review、未完整双端门、原生多选/二进制通道等仍有缺口。后续是否就绪看实际验收及精确交付，不按archive/计数判定。当前[书库Spec](../specs/reader/library-workspace.md)和[界面Spec](../specs/reader/readest-interface-parity.md)含delivered+pending口径，009负责据实校正；本轮不改canonical Spec。

仓内已有foliate-pdf.js/foliate-fixed-layout.js，但PDF适配器动态import @pdfjs/pdf.min.mjs、worker/decoder从/vendor/pdfjs取；目前manifest中有适配器不代表pdfjs完整受管分发。library/importers/API与locator仍是TXT/MD/EPUB语义；canonical验证依赖章缓存，不能把EPUB CFI校验直接套PDF。Readest006只充分观察过打开/缩放/搜索，选区批注链未获充分成功实证。

2026-11-10补充授权与核查：用户要求评估Notes FeaturePack讨论对既定未实施计划的影响。已读取引用聊天及OS-067、NOTES-006 r2、READER-013 r2、READER-011 r3的当前合同/代码；本轮只修订计划与目标设计/导航，不实施或宣称产品验证。原起草源hash保留为历史，work须重核最新交付。此前用户提供的AGENTS指令已撤回，不沿用旧“必须main实现”的限制。

Readest参考固定v0.12.16@3cc39ad7，见[代码地图](../research/readest/code-map.md)、[矩阵](../research/readest/capability-matrix.md)与[UI研究](../research/readest/ui-study.md)；是固定版本证据，不宣称最新。研究检出D:/autostack/readest只读；原始006工件已清理。执行参考先证独立未登录、真实profile/cookies零接触，沿008 v4隔离与断网，不运行用户云会话。

| 真实起草源 | SHA256 |
|---|---|
| src/assets/engine-assets/foliate-pdf.js | 8e6c38dc5d6686002dbfc2dad6b86cba6cd1ef9de97b9e3c8c6db5f516ff22ff |
| src/back/locator.at | a4fd95768b5ea66391931099270d1d1159a70ce999981d86476a06868b875a2c |
| docs/specs/reader/epub-engine-reading.md | daa46296903ffea76aeaab7246137cfab69c5d5730f047b4afd0996b5f493763 |

## 5. 详细设计

1. T-00先用两份自制各不超过5页的文本/扫描PDF做有界整链可行性（只是探针样本，不作为产品限额）：离线受管PDF→真实doc-surface→页与文本层→选区→.at权威核验→保存→缩放/冷恢复。核pdfjs/fork依赖、worker/CSP/解码器实际资源、许可、双端是否可达。必须产出可行/不可行及owner/成本；缺可信页/文本提取就先建实际owner最小前置，不先写不可信PDF锚，也不预设仓内JS已经可运行。
2. T-01冻结PDF支持profile：无口令文本PDF和明确列出的扫描图片PDF样本；文件字节/页数/每页像素/并发解码/cache/worker数、加载/搜索/清理deadline与超额拒绝在实现前有实测依据。旧EPUB30MiB等边界保持，不把新格式限额悄套旧书；分辨损坏/不支持/密码/资源超额，不静默白页。
3. 引擎依赖连同worker/CMap/字体/decoder按实际需要受管打包和hash清单；不依赖npm运行期、Readest检出、外网CDN或@pdfjs未解析别名。字节服务严格本书资源授权，拒越界/跨书/活动动作与嵌入脚本，外链需显式动作；源文件hash与原件不改。
4. 工作区含页码/标签、缩略图、真实outline、适宽/适页/数值缩放、手型/文本选择切换、单双页、跳页/查找、进度与返回书架。以Readest固定版PDF对应状态宽窄明暗冻结对照；页面旋转与跨页选择如何支持由T-01明确，不能把不可选图片画成文本选择入口。
5. 新locator kind如pdf_text/pdf_page（名称/schema T-01冻结），含book_id/source_hash、物理页索引（与page label分开）、归一化坐标/旋转参考、逐字quote/context/出现序（文本面）及引擎版本。格式分派不改变旧EPUB/v1/v2；不伪造CFI/段锚。选择的权威文本与页范围由受管原件导出的可复算结果核验，不能信任客户端传来相同quote就说可信；所需提取器及公开接口必须先证明。
6. 文本PDF复制/搜索/高亮/批注/编辑删除回访和011导出回导保持身份；新共享PDF笔记沿Notes唯一正文/修订/回执入口，Reader保页锚语义与range显示；缩放/平移/单双页后坐标映射仍回同原文，重复句按页/范围消歧。扫描件不伪造文本搜索/OCR，允许页书签，capability flags真实区分。
7. 双实例、快速切书、取消/关闭时，PDF worker/blob/cache/会话清理可观察；迟到事件拒绝、资源缓存有上限。用长文/坏页/字体和图片扫描样本实际验证，清理以自有worker/句柄回收而非只看历史长度。

共同约束：book_id/source_hash、受管原件与annotation_id保持；坏文件/未知版本/写失败要具名并保原件/备份，不空数组回落。写协议按已证明能力，不冒充断电原子性。发布/数据机制不确定先做T-00/01有界核查和决策，再实施；不能为过门降阈值、删必需case或将具名GAP计PASS。

### 2026-11-10 r2 FeaturePack的PDF来源扩展

011/013首包只证明EPUB，不能推导Notes已接受PDF页锚。T-00可先做受管渲染/提取探针；T-01必须核真实已交付包的来源版本、locator类型及授权范围：若公开服务可按既有明确合同无损保存/回传typed PDF来源，给出整链实证；否则先由Notes/必要OS owner交付最小来源版本扩展和旧EPUB兼容。本计划不擅自改他仓接口、把PDF页号伪装EPUB CFI，或另建PDF笔记库。

来源包络至少关联真实book_id/source_hash/书名作者、物理页/页标签区分、typed locator/逐字quote和提取版本；Notes验结构/权限/事务，Reader从受管PDF核原文与坐标。新共享条目按note_id编辑、查询、回执和冲突；Reader保显示样式/书签与来源解释权，正文/revision及持久草稿复用Notes服务/适配。旧本地记录保持原有读写与导出，不隐式迁移或双写。PDF页书签留Reader，扫描页没有文本时不制造文本摘录，图/公式附件和OCR仍后继。

T-04消费011的共享编辑/查询/导入导出适配，按一次意图分配operation_id，保来源不可变与版本回访；不能绕开Notes直接回导共享note_id。D-05必须通过真实PDF选区→Notes保存→Notes主UI修改→关闭/重开Reader→同页同原文回访，以及故意错页/换版/不支持locator版本拒写、丢回包/恢复/跨实例草稿对照。PDF和EPUB并存，分派/权限/导出均核，不能破坏已交付013链。

跨格式首包不需要通用动态插件、AutoLens或等AGE才能开始；沿固定组件及公开参数/事件适配，新引擎迁移时复跑真实用例。渲染/提取可以提前验证，PDF共享笔记的实现和最终交付必须等待已确定的来源扩展前置，不能削掉D-05或AC-05称PDF完成。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/reader/pdf-reading.md | 无PDF合同 → 受管格式/引擎/资源/能力/typed页文本定位与完整任务 | 使功能/数据与证据一致 | AC-01～06 |
| SD-02 | modify | docs/specs/reader/real-library.md | TXT/MD/EPUB分派 → 新PDF身份/原件/索引与能力声明，旧语义不变 | 使功能/数据与证据一致 | AC-02/03 |
| SD-03 | modify | docs/specs/reader/reading-annotations.md | 段/EPUB locator → PDF格式分派/核验、Notes单源及来源协议、导出回导与Reader无文本页书签 | 使功能/数据与证据一致 | AC-03/05 |
| SD-04 | modify | docs/specs/reader/readest-interface-parity.md | 重排工作区 → PDF专属参考状态及双端实际验收 | 使功能/数据与证据一致 | AC-01/04/06 |

所有新增Spec/模块/测试路径为提案，T-01冻结并在work沉淀；本轮不写canonical Spec/旧ledger/生成index。设计导航见[后继批次设计](../design/04-readest-follow-on-program.md)，新增功能仅按本期RDT子范围更新矩阵，不把部分包装成整行完整。

## 6. 测试设计

拟新增 python tests/product/verify_pdf_product.py --profile vue|vm --auto-bin <固定auto> --out-dir <隔离>；T-02注册D-01～05，T-05闭合；T-00探针如需临时入口只在自有隔离目录且须保耐久决策摘要。

| Case ID | owner_stage / AC | 输入、操作与实际路径 | 可观察oracle/关闭条件 |
|---|---|---|---|
| D-01 | work；AC-01/02/03 | 离线资产与安全导入：文本/扫描/坏PDF/密码文件/超限/缺worker或decoder | 真实页像素/文本与自制oracle一致，缺依赖具名非零；拒绝零脏书/原文件不变，完全离线可打开 |
| D-02 | work；AC-04 | 专属工作区：缩略图/目录/页标签、跳页/单双页/缩放/手型与文本模式 | 真实页号和页面位置/几何正确，宽窄明暗参考可达，扫描页文本能力诚实隐藏/拒绝 |
| D-03 | work；AC-03/05 | 可信文本与回访：重复句第2处/跨页范围（按冻结profile）/旋转缩放/重启 | 权威提取页文本和range一致，伪造页/quote/坐标/source_hash拒写；同原文恢复而非相近百分比 |
| D-04 | work；AC-05/06 | 生命周期及跨格式：双实例/切书/关窗迟到事件、旧EPUB/TXT/MD及011导出回导 | worker/cache回收及会话隔离可见；身份/locator分派无回归，坏门真红→合法绿 |
| D-05 | work；AC-03/05/06 | PDF共享来源：真实PDF选区→Notes主UI改文→Reader重开回访；错页/换版/未知版本/丢回包 | 同note_id与新revision、真实PDF页/range不变；服务单源、逐书边车无共享正文双写，非法来源拒绝且原数据保持；旧EPUB共享链不回归 |

实际生产者/消费者即第2节流向，work阶段的T-00/01记录接口/版本/支持与拒绝边界，T-02注册永久case及自制/可再分发语料。每case覆盖本表声明的所有腿；根ID有一条PASS不代表其他腿已关闭。UI必须真实输入→产品动作→独立API/文件读回，不能预写/直接JS设Range冒充选择或保存。两profile分别真实产品窗/页面，独立Rust实验窗不作替代。

必需case缺失/重复/零选择/GAP/not_run/环境失败非零，全体真实PASS才exit0；对照任务/截图/几何/数据分账。工件使用自有隔离目录/自有进程，内容hash/命令/预期实际/退出码可追溯，清理前保耐久摘要，旧已删材料不当新证据。实际破坏性变异只进隔离数据，证明红→还原绿，不只测试mock或静态文字。

实施者内检后，同clone暂停写入，由独立上下文final reviewer复演全部五组核心case中的高风险实际UI、冷读回、反例及视觉对照，绑定精确source/tool/engine/参考身份。用户未指定角色/模型，本轮不派代理；同会话自审不能记为独立终审。前置尚未通过时可以继续只读准备，不能抢写同一app或推进依赖实现。

## 7. 验收标准

| ID | owner_stage | 可观察标准与验证 |
|---|---|---|
| AC-01 | work | 先证明PDF实际双端离线渲染→选区→可信核验→冷恢复可行，缺能力有owner且前置实际交付；验证见D-01～05及T-00～05 |
| AC-02 | work | 支持profile/资源预算/许可与完整依赖manifest冻结，合法导入与密码/坏页/超额拒绝准确；验证见D-01～05及T-00～05 |
| AC-03 | work | 受管字节/权威页文本/格式locator与安全资源成立，伪造/跨书/缺依赖拒绝且不污染旧库；验证见D-01～05及T-00～05 |
| AC-04 | work | PDF专属缩略图/目录/页标签/缩放/单双页/文本手型真实可用，扫描件能力声明诚实；验证见D-01～05及T-00～05 |
| AC-05 | work | 文本选择搜索标注CRUD/导出回导/缩放和冷重启回同原文，Notes主UI修改后同note_id/新revision回访、页书签与worker/缓存生命周期正确；验证见D-01～05及T-00～05 |
| AC-06 | work | 双端全部D用例/视觉任务与旧格式门全PASS；PDF本期子范围/已知不支持及实际证据写入Spec和矩阵；验证见D-01～05及T-00～05 |
| AC-07 | review | 独立上下文按第6节复演，绑定精确revision/commit/cohort，AC-01～06全部通过才reviewed；否则needs_fix/needs_replan/具体阻塞 |
| AC-08 | merge | 独立review pass后精确主干交付/canonical/导航/归档/计数、耐久回执与自有清理闭合，不碰其他WIP或OS pin |

本期RDT子范围见[批次设计映射表](../design/04-readest-follow-on-program.md)；T-00逐行补参考状态、已到/未到与可查证据。服务/平台/未实现高级项不得悄自排除分母；不预报覆盖率。

## 8. 执行步骤

所有步骤未执行；依赖交付后的下一入口为T-00。预定clone/main在第2节，work重新核WIP/HEAD，不改动008他人持续写入。T-00/01是有界核查，未决机制必须产出可行/owner前置/needs_replan决定，不无期限试错。

| ID | owner_stage | 依赖 | 真实改面/动作 | 关闭验证与预期 | AC |
|---|---|---|---|---|---|
| T-00 | work | 011交付 | PDF全链可行性与参考：核foliate-pdf依赖/worker/权威提取与真实双端路径，生成受管小样整链决策，冻结PDF界面状态 | 静态/整链决策摘要及参考状态表可复查，未验证保持具名 | AC-01 |
| T-01 | work | T-00可行且前置交付 | 格式/资源/locator协议：冻结PDF导入profile、许可清单/预算、能力声明/页文本权威/版本与旋转坐标映射、Notes来源扩展及实际owner前置 | 协议/合法坏样例/限额与owner前置有实证，未知机制不先持久化 | AC-01/02 |
| T-02 | work | T-01 | 受管导入与离线资产：修改library/importers/api/jsonx格式分派及新增PDF后端模块/adapter，打包完整引擎依赖 | 本步相关数据/协议与合法拒绝对照通过；后续UI腿不提前标PASS | AC-02/03 |
| T-03 | work | T-02 | PDF工作区与能力：reading_page按格式分派、缩略图/目录/页导航/缩放/单双页/文本与手型、扫描页书签 | 本步相关用户任务真实UI腿通过；数据oracle只是独立读回 | AC-04 |
| T-04 | work | T-03且T-01确定的Notes/OS来源扩展交付 | 文本标注与恢复：locator/annotations新增typed PDF核验/回访、Notes共享来源/编辑/回执、搜索与011导出回导适配，清理/隔离 | 本步相关合法/失败/恢复逐腿成立，保身份与原文件 | AC-03/05 |
| T-05 | work | T-04 | 两端新旧门及沉淀：建立verify_pdf_product.py，完整D-01～05/坏页负控，旧格式与011受影响门、Spec/矩阵沉淀 | D-01～05及冻结旧门双端完整全PASS，反例真红→还原绿 | AC-01～06 |
| T-06 | review | T-05 | 独立上下文同clone复演第6节，核Spec/范围/证据与视觉业务 | AC-01～06全PASS，精确reviewed_commit/revision；不得只写HEAD或同会话pass | AC-07 |
| T-07 | merge | T-06 pass | 精确落地/canonical核验、归档导航/8-of-8与耐久摘要、自有scope清理 | 实际交付回执/归档一致，不动008旧历史标准、他人WIP或OS gitlink | AC-08 |

## 9. 复审记录

2026-11-05：stage: new；READER-012 r1；outcome: blocked（仅实施依赖：READER-011尚未交付，草案已就绪）；next: READER-011真实交付后work T-00。

新建T-00～07、AC-01～08、D-01～04及上述SD增量。当前0/8，无新实现/应用运行/截图/测试成绩。该记录是草案交接，不是独立实施复审，也不代表008原欠项已经关闭。

起草自检：本批12份Reader文档166个本地链接有效；四份计划0～10节、各8任务/8AC/4组用例完整，009～012唯一、下一号013；引用源hash与既有Spec路径已核，本轮改动范围的两仓diff --check通过。只说明合同结构/引用可交接，不是产品门已通过。

2026-11-10 · stage: new · READER-012 r2 · outcome: blocked（仅实施前置；计划修订可审查，依赖仍按第8节） · source: main@c2a78b56649512e79ef792d57654e49679b27eb8及013 r2/011 r3本地修订 · change: 增补D-05、AC-03/05/06和T-01/04/05：PDF来源版本/页锚由Reader核验、共享正文/revision/回执走Notes。缺服务来源扩展先交实际owner前置，旧EPUB/本地数据守旧；原PDF任务与验收不降低。 本轮无产品实现/测试，原起草hash是历史而非当前cohort。未修改013 r2、Notes/OS计划或canonical Spec；next: work按有效前置/唯一工作树续行。

## 10. 待澄清事项

权威PDF提取、worker/decoder离线完整性与宿主实际支持是T-00关键可行性门。失败保留最小复现并回规划/等实际owner前置，不删文本标注AC来冒充“PDF已支持”。CBZ/Kindle/FB2在后继路线，不与PDF捆成一份不可独立验收的大计划。

无阻塞规划的用户问题；实施前由上述任务核实。涉及改变目标/降低验收/扩大仓范围的实质变更另修revision并具体说明，不把合理实现选择变成重复请求用户许可。
