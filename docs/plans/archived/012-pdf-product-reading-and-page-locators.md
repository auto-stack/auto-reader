---
plan_id: READER-012
status: archived
delivered: true
delivery_commit: ff75afa65b01767e6db00f5e1fd45fdcb79a6404
feature_name: PDF正式阅读、文本标注与页定位
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-12-20
plan_revision: 2
current_step: 8
total_steps: 8
base_branch: main
base_commit: 3bd4b420317194975b81837a4740bab77abe0345
depends_on: [READER-011]
supersedes_spec_components: [docs/specs/reader/real-library.md, docs/specs/reader/reading-annotations.md, docs/specs/reader/readest-interface-parity.md, docs/specs/reader/reading-preferences.md, docs/specs/reader/notes-featurepack-host.md]
new_spec_components: [docs/specs/reader/pdf-reading.md]
touched_goals: []
---

# READER-012：PDF正式阅读、文本标注与页定位

## 0. 变更摘要

引入首个正式固定版式格式PDF：受管导入、真实渲染、缩略图/目录、缩放/平移/分页、文本选择搜索标注与可靠页定位。PDF资产和适配器必须完整离线可用，不能以仓内已有foliate-pdf.js或打开外部应用计交付。 r2，8/8，已归档。[交付报告](../../reports/reader-012-pdf.md)和[独立终审](../../reviews/reader-012-r2.md)记录双端验收、依赖与边界。第 9 节列出分支、实测和未通过项。本期是[Readest里程碑路线](../../roadmap-v0.6.md)中的一个工作包，不单独宣称大多数能力/界面已覆盖。

## 1. 目标

沿现有书库/身份及Notes FeaturePack接入PDF专属工作区和typed page locator；文本PDF支持精确选择/标注/回访，扫描件支持可见页阅读与页书签，并清楚显示无文本能力。

非目标：不做OCR、PDF正文编辑/签名/原件改写、TTS、口令解密/DRM绕过、所有扫描编解码变体、CBZ/CBR和其他格式。加密/损坏/超额文件具名拒绝，不声称PDF全兼容；Readest PDF标注成功证据不足仍需本计划自身建立。

## 2. 架构方案

主导仓 auto-reader。唯一实施、内检和顺序复审工作树为 D:/autostack/.wt/reader-012/auto-reader，分支 codex/reader-012-dev。实施基线 e471329，包含 READER-011 交付 ebd62c8。计划簿记留主检出。

真实文件选择/导入 → .at受管PDF原件/书目身份 → 固定许可与hash的pdfjs/worker/decoder资源 → doc-surface内PDF专属adapter/文本层 → .at权威页/文本核验 → typed locator/Notes共享笔记与Reader页书签 → 缩放/重启后回同页同原文。

UI拥有宿主/原生输入/布局/生命周期，语言/HTTP/字节等能力按实际复现定责；本计划只修改Reader，若缺必要接口，T-00/01明确最小owner前置及交付提交，不能在本合同中默许改他仓源码。框架候选计划先核现有匹配避免重复取号。跨仓环境覆盖→兄弟clone→主检出，不建junction/symlink。OS装配另做精确pin交付。

## 3. 技术栈

.at业务、AutoUI双profile、既有VM HTTP/受管资产/JSON持久化、doc-surface与固定引擎桥；平台JS/TS只在既有端口/引擎适配边界。沿官方vendor/themes与宿主family+mode，正文偏好与壳主题分层，不手改生成Rust/Vue或主题快照。非框架改动不跑auto-lang cargo/docs_gen。

## 4. 需求分析与背景调查

2026-11-05用户授权：008几乎做完，规划后续几个计划；延续复刻Readest大多数能力和界面目标。本轮可写计划/目标设计/路线/导航及本地文档提交，不启动应用/实现/新代理/chat，不虚构预算、模型角色或实施授权。

起草base=3bd4b420317194975b81837a4740bab77abe0345，当前main；代码/Specs为起草观察，实施时重新冻结交付cohort。008位于[归档](008-readest-workspace-and-library-parity.md)，但同会话review、未完整双端门、原生多选/二进制通道等仍有缺口。后续是否就绪看实际验收及精确交付，不按archive/计数判定。当前[书库Spec](../../specs/reader/library-workspace.md)和[界面Spec](../../specs/reader/readest-interface-parity.md)含delivered+pending口径，009负责据实校正；本轮不改canonical Spec。

仓内已有foliate-pdf.js/foliate-fixed-layout.js，但PDF适配器动态import @pdfjs/pdf.min.mjs、worker/decoder从/vendor/pdfjs取；目前manifest中有适配器不代表pdfjs完整受管分发。library/importers/API与locator仍是TXT/MD/EPUB语义；canonical验证依赖章缓存，不能把EPUB CFI校验直接套PDF。Readest006只充分观察过打开/缩放/搜索，选区批注链未获充分成功实证。

2026-11-10补充授权与核查：用户要求评估Notes FeaturePack讨论对既定未实施计划的影响。已读取引用聊天及OS-067、NOTES-006 r2、READER-013 r2、READER-011 r3的当前合同/代码；本轮只修订计划与目标设计/导航，不实施或宣称产品验证。原起草源hash保留为历史，work须重核最新交付。此前用户提供的AGENTS指令已撤回，不沿用旧“必须main实现”的限制。

Readest参考固定v0.12.16@3cc39ad7，见[代码地图](../../research/readest/code-map.md)、[矩阵](../../research/readest/capability-matrix.md)与[UI研究](../../research/readest/ui-study.md)；是固定版本证据，不宣称最新。研究检出D:/autostack/readest只读；原始006工件已清理。执行参考先证独立未登录、真实profile/cookies零接触，沿008 v4隔离与断网，不运行用户云会话。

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

另已核对 [按格式排版](../../specs/reader/reading-preferences.md)和 [Notes 组件依赖](../../specs/reader/notes-featurepack-host.md)，分别归入 SD-04 与 SD-03。设计导航见[后继批次设计](../../design/04-readest-follow-on-program.md)，新增功能仅按本期RDT子范围更新矩阵，不把部分包装成整行完整。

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

本期RDT子范围见[批次设计映射表](../../design/04-readest-follow-on-program.md)；T-00逐行补参考状态、已到/未到与可查证据。服务/平台/未实现高级项不得悄自排除分母；不预报覆盖率。

## 8. 执行步骤

READER-011 已交付。T-00 已完成双端有界可行性验证，T-01 仍待上游交付及资源、授权核验。实施基线和工作树见第 2 节，恢复条件见第 9 节。T-00/01是有界核查，未决机制必须产出可行/owner前置/needs_replan决定，不无期限试错。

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

2026-12-10 · stage: work · READER-012 r2 · status: executing · outcome: start · 授权「实施计划012」；唯一工作树 D:/autostack/.wt/reader-012/auto-reader，codex/reader-012-dev，干净基线从 d89d047 快进至 e471329，确认包含交付 ebd62c8。接续 T-00，0/8。旧的两份 T-00 进程探针无当时运行回执；本轮证据另存，不能沿用为通过证明。


### 2026-12-10 · T-00 可行性与产品基线

**work · READER-012 r2 · outcome: needs_replan · T-00/AC-01 未关闭 · 0/8。** Reader worktree 基线 `e471329`，当前 `a2d9b605a0a39e50663f794d6ef31ae41091e040`。AutoMan `43dacdec`、AutoUI `ac035356` 检出记录与实际二进制分别登记。运行的 Auto CLI SHA-256 `ce22a3463e6c1548b47bcd7d37b8c03cfc232857c66f4e3c330478d1f35dcb37`，UI 工具 SHA-256 `e157d7a4e576a7602e2584f2f5dfda38f31a80210ee19b477337ee9591591cbd`。本轮隔离数据、脚本、日志与样本归 READER-012，存 `D:/autostack/plan-artifacts/plan-012/auto-reader-20261210/`。同号旧探针保留原路径。

| 核查范围 | 命令与时间 | 结果与证据边界 |
|---|---|---|
| 参考与本期界面状态 | 固定 Readest v0.12.16 `3cc39ad7`，Reader 006 的 U04 与矩阵 | RDT-C04-006/C02-028 已记录左栏缩略图、单/双页、页码、翻页、Ctrl+滚轮、搜索。RDT-C02-038 已观察 PDF 放大。RDT-C04-015 记录 PDF 固定版式。权威文本标注回访、扫描件能力、宽窄与明暗仍由 012 自身验收。 |
| 固定资产准备 | `npm pack pdfjs-dist@6.2.108` 7.209 s；另准备 Readest 固定 CSS 与 `construct-style-sheets-polyfill@3.1.0` 5.028 s（工具调用墙钟） | PDF.js npm tarball SRI 与参考锁文件完全一致，Apache-2.0，解码器随各自许可证。polyfill SRI 与锁文件一致，MIT。在探针中将 `@pdfjs` 解析到本地，补全 polyfill import map、.mjs 和 .wasm 媒体类型。已有 Reader 静态资产缺这两组解析和运行包，材料仍在隔离区。 |
| 文本 PDF 引擎 | `python -u browser-probe.py text` 45.753 s（含 Chromium 启停与探针退出） | 环回 HTTP 和真实 PDF.js worker，外部请求 0。两页，目录 `First page` / `Rotated page`，页标签 `Sample-5/6`，缩略图 1360 字节。真实鼠标拖选第 2 处 `Repeated PDF source sentence.`，文本层索引 2、宽约 294 CSS 像素。初次拦截式导航超时和随后 .mjs MIME、polyfill 模块缺失均有复现；闭合的是隔离浏览器引擎，整条 Reader 链仍待验。 |
| 图片扫描 PDF 引擎 | `python -u browser-probe.py scan` 8.301 s（含启停） | 1 页，缩略图 1482 字节，截图记录 74592 个蓝色像素，文本层无 span。QCMS WASM 从环回加载，外部请求 0。其它扫描解码变体仍待冻结。 |
| 权威提取对照 | `python -u extract-oracle.py` 0.035 s（程序内） | 独立 PyMuPDF 从原件提取，两页各两处同句，quad 可区分；第 2 页标签 Sample-6、旋转 90°；扫描件无文本。PyMuPDF 仅为独立对照，产品 .at 到受管原件的公开提取通道、反例拒写、缩放和冷恢复均待实证。 |
| 原 Windows VM / Vue | `python baseline.py reader vm` 1.257 s；`python baseline.py reader vue` 35.739 s | VM 返回 `ace.ui/vm-retired`，与 AutoLang PLAN-1275/1317 一致。Vue 已生成四个错误页：书架、详情和阅读页拒 `use.web`，设置页缺 BooksStore 消费者。依赖安装阶段停止自管进程，真实书架未呈现。 |
| Reader ACE/AV | `auto run -r av --no-merge -B 17927 -F 17926` 1.235 s；`python tests/ace_acceptance.py AutoReaderAceAcceptanceTests.test_01_seeded_library_boot_and_catalog_cache -v` 9.845 s → 9.611 s | CLI 因现有 `pac.at api: "rust"` 拒绝 AV。产品 ACE 验收先报 `use future.wait to wait for a Future`。Reader 迁移 9 处 Future 等待（`a2d9b60`）后越过该诊断，下一首错是 `ACE/AV backend does not support File for /api/reader/media/:bid/:res`。AV 的路由生成当前只接受 JSON/Void，PDF 必需的现有原件和静态文件路由同属文件响应边界。 |
| Notes 服务合同 | `auto service --server av -B 17947`：发布侧车 `c6a5694` 1.252 s；主检出 `565cb09` 1.244 s | Notes 的冻结来源合同支持不透明 `locator{kind,value}`。两次真实服务启动均在普通 AV 服务编译拒绝 `type`，未获得授权捕获、读回、冷恢复收据。暂不能判定 PDF 需要扩展 Notes 协议。Rust 服务未在本轮构建。 |

浏览器探针的全部时间保留原值，文本探针超过 10 秒，作为一次性可行性证据。新增正式用例数为 0。渲染探针期间 Chromium 报 Foliate 固定版式 iframe 同时含 `allow-scripts` 与 `allow-same-origin`。产品 D-01 仍须验证活动内容、外链处理、资源隔离及缺包具名报错。两个样本 SHA-256：文本 `524bad59a3efc2ccb842067a1406bf73ba2031a38674841605f4b77ae75db4bd`；扫描 `025a3bf766b4aca17f66bb73080536f0f7fa2925019d8ec18eff5266429d65b9`。

**解除条件与归属。** Reader 和 AutoUI/AutoMan 先在现行支持的 Web 与 Windows 原生宿主恢复既有书架→EPUB 正文，验证同源文件响应、上传/装载与真实文档表面；现有完成记录 OS-064 B-A18 可作历史对照，D-1153-04 已记录部分路由缺口。AV 若作为原生候选，先落实文件响应支持或正式的受管资产服务接缝，并保留 EPUB 及上传能力。原生候选路线待现行入口实证后冻结。Reader 另需选择可随产品分发的权威提取实现，证明由 .at 核对受管原件、页/文本及重复句坐标后可保存和冷读回；Notes 需在已运行且授权的服务上实测捕获、回执与精确回传，再决定是否扩展来源合同。保留 D-01～05 和两端实际产品验收，前置通过后续 T-00/01。当前无 PDF 产品代码、无最终复审或交付。


### 2026-12-10 · ACE/AGE 三轨 Reader 基线复验

**work · READER-012 r2 · outcome: blocked · T-00/AC-01 未关闭 · 0/8。** 用户要求在实施 PDF 前分别通过 AV、ACE/Native、A2R 的现有书架和 EPUB 正文。唯一工作树 `D:/autostack/.wt/reader-012/auto-reader`，分支 `codex/reader-012-dev`，基线 `a2d9b60`，现 `53d14eec7dafa1c71641ea250ba7945052b171f6`。Reader 本地修复删除无消费者的 `real_books`，把导入回执保存在文本状态并由原交互读取，保留原始题名与作者，示例书列表用原 `GET /api/books` 的有类型调用 `list_books().wait`。与 AutoOS PLAN-096 T-01 已登记的 `real_books` 同项，后续组合只需接收已验证提交。

正式入口使用 AutoMan `43dacdec` 的候选 `auto.exe`（SHA-256 `2258bc8415bd674d42f13bbadafdbc913dfc797f066c840997cfac261c652e55`），及从 AutoUI `d50a3ac3`、AutoLang `e1f7c2c0ea`（包含 PLAN-1322 和待交付的 PLAN-1326 修复）重建的 dev `auto-ui-tool.exe`（SHA-256 `ddc74e829373fef106b1271886b5635102baf6a79dac03fb28ef8151587ca12d`）。独立工具构建 288.245 s。ACE/Native 的 `ac_text_runtime.lib` 和 collections in-process 库同源 runtime-dev 准备 3.800 s。输出来自 `D:/autostack/plan-artifacts/plan-012/ace-age-reader-replay/`。用独立数据目录、冷缓存和实际 EPUB（SHA-256 `3e48125b5f4986a5612a98025dfcb2e77663ad212332259c1cc0d742fbf65bfb`），书架标题为 `ACE EPUB Reader verification title`，正文判据为 `The library door opens to the blue observatory.`。通过需见实际书架、点开测试书后正文在产品文档表面显示。

| 路径 | 正式入口及全程 | 实测结果 |
|---|---|---|
| AV merged | `auto run -r av`，8.375 s | AutoMan 已把请求交给 AV 会话。后端注册 `GET /api/reader/media/:bid/:res` 时返回 `ACE/AV backend does not support File`。退出 1，零帧。 |
| ACE/Native | `AUTO_UI_ENGINE=ac auto-ui-tool --internal-vm-exec-ace src/front/app.at`，18.847 s | 配齐运行库后生成 `app.acmod.dll`，到同一 checked backend 的文件路由报错。退出 1，零帧。 |
| A2R | `AUTO_UI_ENGINE=a2r auto-ui-tool --internal-vm-exec-ace src/front/app.at`，16.961 s | 源码投影及 Rust 编译成功生成 `app_app_pkg2cfe621da50630ed.a2rmod.dll`，随后后端报同一个 File 错误。退出 1，零帧。 |
| AV split 对照 | 同正式桌面工具入口、`AUTO_UI_BACK_TOPOLOGY=split`，0.243 s | 回环 back proxy 在拓扑准备阶段拒绝相同 File 路由。退出 1，零帧。 |

初测与逐项复验已保存各自 stdout/stderr、引擎入口轨迹和计时。AutoLang PLAN-1322 候选上依次越过 `st_real_books`、`st_last_import`、原始题名 move 和 `List<api.Book>` 动态恢复。该候选及 AutoUI PLAN-179 候选的生成 Rust 仍各报 135 个 `E0308`，首错为 `A2xDyn` 被传入 `a2x_str_display_i32`（11.761 s / 12.417 s）。合并候选实测已越过。最小宿主对照见 `file-response-repro-v3/`：仅 JSON 路由，4.542 s、5 帧、预期文本可见；同应用加入单个 `FileResponse` 路由，0.916 s、首帧前拒绝。该对照与产品工作树隔离，无永久新测试。

**归属和恢复条件。**

- **AutoUI 首要阻塞**：`auto-ui-runtime/src/native_proxy/av_backend.rs::write_handler` 不接受 File 返回种类，merged 和 split 共享。恢复 Reader 需要在经支持的真实服务通道交付文件响应，保留受管文档和资源路由语义、MIME、HTTP Range 与原有权限边界；同次复验上传路由和 `doc-surface` 的真实正文像素。上传/文档表面处于首错之后，尚无本轮产品行为结果。
- **AutoMan / AutoOS 装配**：本次候选 `auto run -r av` 已消费 AutoUI 工具；早期 `pac.at api: "rust"` 准入诊断在本候选上未复现。正式入口需随修复固定工具版本，ACE/Native 启动需定位并传入同源 AC 运行库。若采用独立文件服务拓扑，由该装配侧交付可复跑的真实启动入口。
- **AutoLang**：A2R 依赖已在合并候选实测的 PLAN-1326 修复正式交付；包含该修复后本次 A2R 已越过代码生成，当前共用首错转 AutoUI。复跑用同一 Reader 提交、同一 EPUB、逐条真实书架及正文证据，不把产出 DLL 当成产品通过。

三条路径均未到书架或 EPUB 正文。保留 Reader 修复在专用分支，等上述运行能力交付后复演，通过再接续 012 的 PDF 产品实现。


### 2026-12-10 · AutoUI 受检文件响应修复

**work · READER-012 r2 · outcome: FileResponse 修复已实测，产品前置仍阻塞 · 0/8。** AutoUI `998539fdf000ae0a91f57438a5a93ee1f51f7675`，工作树 `C:/Users/zhaop/.codex/worktrees/reader-012-file-response/auto-ui`，分支 `codex/reader-012-file-response`，基线 `4a6de667`，依赖 AutoLang `0c08a624cc`、AutoWeb `60ff12fbaa`、AutoDown `6cdc26304a`。AutoUI 仍由原 .at handler 选择文件，把每次调用生成的描述符交给 AutoWeb 共用文件服务，保留受管打开、MIME、Range、HEAD、条件请求和流式传输。修复提交在独立工作树，待正式集成。

- `cargo build --offline -j 8 -p auto-ui-tools --bin auto-ui-tool --features auto-ui-runtime/mpv-widget,ace-vue`，dev 构建 186.409 s，退出 0。工具 SHA-256 `67325b5ff76f863e24c91e5b44ca4abdfbed69eba8a057aa534adb2452ecf245`。
- `cargo test --locked --offline --no-run -j 4 -p auto-ui-runtime --features ace-bridge,mpv-widget --test checked_backend_file`，准备 92.838 s。直跑测试可执行文件 1/1 通过（墙钟 1.154 s，测试过程 0.96 s），真实 TCP 覆盖二进制回读、MIME、HEAD、Range 206、ETag 304、缺失 404、兼容 JSON 调用。
- 同一补丁工具的实际 split 桌面 socket 探针 0.549 s，契约通过。上一轮回放中 JSON+File 在首帧前被拒，本轮相同合并桌面对照 JSON-only 2.068 s、JSON+File 2.217 s，均退出 0、实绘 4 帧。
- Reader `53d14ee` 原 EPUB 夹具与正式入口复跑。AV 7.920 s，ACE/Native 17.089 s，A2R 13.527 s。三个入口均越过 `FileResponse` 注册门，继而因 `ACE/AV backend does not support Upload for /api/library/uploads/:handle` 退出 1，均未达到书架首帧。原始日志在 `D:/autostack/plan-artifacts/plan-012/checked-file-response/` 和 `D:/autostack/plan-artifacts/plan-012/ace-age-reader-replay/file-response-fix/`。

**下一前置归 AutoUI 的受检上传传输。** Reader 端点需真实消费 `UploadRequest` 并返回 `UploadReceipt`，仍沿 AutoWeb 已有上传执行器及 Reader 的票据、取消、大小和摘要逻辑。当前代理将请求体整块缓冲且限 16 MiB，Reader 书包预算为 30 MiB，上传接入需使用有界 body 流保留现有预算。AutoLang PLAN-1329 覆盖 Rust 生成态资源 wrapper，后续需要消费它的路线按实际发布产物复验。上传接通后仍须实测真实 book shelf、点击和 EPUB 文档表面，才能继续 012。

### 2026-12-10 · AutoUI 受检上传修复与后端装配复验

**work · READER-012 r2 · outcome: 上传传输通过，T-00/AC-01 仍阻塞 · 0/8。** AutoUI `96c029314c5491a692956f346b6a5923c1497c9a` 接续 `998539fd`，在同一专用工作树和依赖版本上实现。受检代理按应用、方法和路由识别上传，在真实 HTTP 上将固定长度请求体分块交给 AutoWeb，沿用其选项、容量、接收、提交与清理。应用可在读 body 前拒绝。此接线覆盖已有真实 HTTP 请求通道，merged 的进程内 JSON 调用仍无法携带上传体。工具 dev 构建 57.77 s，SHA-256 `b5be55031e5ad049f45150e24ab12fe3e10caa152c685cd4c983e3b9db619f76`。

- 开发实测 30 MiB 完整上传，返回 201，落盘长度与内容逐字节校验；超额 1 字节先拒绝。早期实测触发短请求的执行时限，上传改用 AutoWeb 总时限后两次完整检查通过（15.11 s、11.09 s）。永久回归以 1 MiB 检查真实流式写入及回执，另固定 30 MiB 声明的早拒、30 MiB + 1 超额、截断、未提交清理。永久上传用例 0.94 s（直跑墙钟 1.410 s），原文件响应回归 1.02 s（直跑墙钟 1.218 s），测试准备 20.60 s。日志位于 `D:/autostack/plan-artifacts/plan-012/checked-file-response/`。
- 同一工具、原 EPUB 夹具与 Reader `53d14ee`，逐轨通过文件、上传路由注册后进入 checked backend 编译。AV 正式入口 15.904 s，ACE/Native 40.225 s，A2R 39.615 s，全部退出 1、零帧，首错均为 `back::catalog: expected local name, found ext`。AV split 对照 1.260 s，同错。仅用于诊断的本地改名越过该处后，编译器继续报 `back::catalog: expected {, found in`。已撤销临时改名，Reader 源码工作树仍为 `53d14ee`。未获得真实书架及正文证据。
- 核对 Reader 已声明的 `api: "rust"`。正式 `auto service --server rust` 首次遇到候选内置的 Web producer 路径失效，明确指定同源工作树后进入生成，于 2.281 s 拒绝 `library_import_shared: undefined function: sh_import`。试用限定调用后推进到 `fp_note_capture: undefined function: fp_err`（2.315 s），探针改动已撤销。原始输出位于 `D:/autostack/plan-artifacts/plan-012/ace-age-reader-replay/` 的 `checked-upload-final`、`checked-upload-split`、`after-local-keyword`、`rust-service-pinned` 与 `rust-service-qualified`。

**剩余归属。** 优先验证 Reader 的正式 Rust API 生成与独立服务就绪。AutoWeb / AutoLang 查明共享模块与端点私有帮助函数的装配问题，并在 PLAN-1329 候选上复跑实际 Reader。AutoUI / AutoMan 核对 ACE 桌面产品入口如何接入 `pac.at` 已声明的 Rust 服务，验证进程就绪、底层 API 和文档表面的同源资源 URL。若选择受检 AV 后端，Reader / AutoLang 需先验证完整后端闭包的受检语法与标准库，再决定迁移范围。两条候选均以实际工具和同一夹具经过 AV、ACE/Native、A2R 的书架、点击和 EPUB 正文为门，之后再执行 PDF。上传及文件修复尚在 AutoUI 专用分支。

### 2026-12-10 · Rust API 生成候选复验

**work · READER-012 r2 · outcome: 双重阻塞已定位 · T-00/AC-01 未关闭 · 0/8。** 在独立树以 AutoLang PLAN-1329 提交 `2e7d57f858174a4202592b03a2e1223416d4e605`、AutoWeb `60ff12fbaa`、AutoDown `6cdc26304a` 重建 dev `auto-web`（7m 04s），用实际 `auto_web::generate_api(..., "rust")` 生成 Reader。探针链接 9.277 s，SHA-256 `1a9d0b455b1a7251b957aa3e1239afecaf6f298b31be83495594f53ec33a2247`。与上轮正式启动一致，生成在 0.530 s 以 `library_import_shared: undefined function: sh_import` 退出 1。

- **作用域缺失。** `generated_api_assembly` 将每个端点体交给共享生成器。共享处理把形参、类型和函数体拼成独立的 `__handler`，其 `source_dir` 为空，未读取 `api.at` 的命名导入和私有函数。真实 Reader 端点审计 78 个，64 个成功发射、14 个拒绝（2 个共享回导和 12 个 FeaturePack 代理/草稿端点）。最小对照复现私有函数和命名导入两种失败，同一源采用现有完整模块发射则生成 Rust 并编译运行，两个返回值均正确。
- **完整后端模块的兼容性。** 在隔离副本限定调用并提取私有帮助函数，78 个端点均能单独发射。实际 AutoWeb 入口随后在 17.392 s 拒绝 `catalog.at`（`type str is not part of this source profile`）。逐模块执行还发现 `cficheck` 的 `tag` 参数、`uploads` 的 `ext` 局部绑定，以及 `hashx`、`pathx`、`jsonx` 的测试辅助函数 `assert_eq`。这些是生成诊断，模块发射成功也仍需生成 crate 编译和真实 HTTP。隔离副本未进入 Reader 代码。
- **Reader 本地修复。** 专用分支提交 `7e70487e9d31698256178a237a698581eefb1437` 把目录、字体和上传的私有 `ext` 绑定改为普通标识符，逐变更行核对其余表达式及持久 JSON 键 `ext`。同一 AutoUI 工具的 AV split 复跑 0.931 s 越过该关键字，停在 `back::catalog: expected {, found in`；零帧。Rust 逐模块探针亦越过 `uploads.at` 的局部名拒绝，继续到该文件的另一处语法问题。
- **独立 AV 服务对照。** `auto service --server av-direct` 能绑定回环端口，但书架和宿主页请求都返回 HTTP 500、`ace.service/handler-diagnostic: source.lex`。150.575 s 就绪探针超时，已收掉本次测试进程。原始证据位于 `D:/autostack/plan-artifacts/plan-012/rust-api-next/` 和 `ace-age-reader-replay/reader-rename-frozen/`、`av-direct-scope-repro/`。

**恢复门。** AutoWeb/AutoLang 需给 HTTP 装配和实际 Rust 发射使用同一 `api.at` 模块作用域，保留导入解析、私有调用、严格证明及 File/Upload 的真实 wrapper。先用上述完整模块对照核验，再编译实际 Reader 生成 crate，处理其语法与测试辅助函数边界。服务须从隔离数据目录读出真 EPUB 书目，并返回受管 EPUB 与宿主页文件响应。AutoUI/AutoMan 此后接入受管服务就绪与同源 URL，三轨再验证点击书目与 EPUB 正文。PDF 产品实现继续由 T-00 前置约束。

### 2026-12-11 · 完整模块作用域与 Reader Rust 服务

**work · READER-012 r2 · T-00/AC-01 前置。** AutoLang `02eac89bb3`（基于 PLAN-1329 `0a7ea4f646`）、AutoWeb `2db8094`、Reader 后端 `2be9e01`、AutoUI 服务接线 `8497600f`。均保留在各自专用分支。AutoLang 从一份完整的 `api.at` 解析命名导入、同模块函数和端点签名。AutoWeb 用同一次发射的 Rust 模块和引用证明生成 HTTP 装配收据，Axum 继续负责请求提取、状态、文件流与上传回执。旧内联路径继续服务无需模块上下文的端点；用户定义的同名类型保留自身身份。

- 公开生成回归 1/1（3.76 s），已有 PLAN-046 资源和类型回归 4/4（5.83 s）。生成并独立编译的样例跑了真实 HTTP，验证私有帮助函数与命名导入的返回、无返回值端点仍执行、中文动态字段、缺字段进入 catch、Range 206、上传 403。
- 实际 Reader 已从原始 `.at` 生成并编译服务。初次生成成功后的 Rust 编译揭示字符串、动态 JSON、列表等降级问题，后续候选完成编译。实测独立数据目录的真实服务读回 `ACE EPUB Reader verification title`，返回 1,742 字节的 EPUB 原件及 2,717 字节的宿主页。HTTP 断言 0.062 s；源、生成、编译和启动日志位于 `D:/autostack/plan-artifacts/plan-012/rust-api-next/`。
- AutoUI 以显式 `service` 拓扑接入已就绪的本地 HTTP 服务，保留受检路由契约，并接上 ACE 的原生文档表面。生成服务已通过 HTTP 验收。桌面书架、点击和正文属于独立产品门，继续逐轨复验。

- 为桌面复验接入书架真实按钮的按消息点击（AutoUI `8a15795f`），并修正书架方法调用括号和原生端口等待签名（Reader `3cfd44f`）。使用同一份隔离 EPUB 数据，通过产品会话和 `surface-url` 启动独立 Edge，正文窗格实际显示 `The library door opens to the blue observatory.`，页面错误 0。该控制验证了生成服务、引擎资产和原件之间的装载链；逐轨通过仍须通过桌面入口完成。
- AV：从 AutoMan 候选运行 `auto run -r av`，实际书架渲染并显示样本题名；点击当前页面的 `CardClick` 后进入样本的章节 URL。阅读页装载逐轮暴露了 Reader 源码与受检 AGE 的兼容问题，包括可空类型写法、动态样式列表、推断对象模型字段、`FpEditSubmit` 自递归和 UUID 被按整数路由参数处理。试验采用同语义的章标题和正文标量、UUID 保持文本以及 JSON 输入规范化后，受检 AGE 仍拒绝标签解析参数的 `JsonValue` 类型；末次证据为 `reader-service-desktop-json-input/av/summary.json`。试验修订在隔离证据区保存；共享笔记提交逻辑的任何后续改写须验证草稿和冲突行为。
- ACE/Native：配置同源 native text/collections 运行库并以 `service` 启动，可挂载书架壳。诊断候选显式派发页面 `Init` 时，机器模块回滚 `-1032`，未显示样本书目。AutoUI 负责页面生命周期接线，AutoLang Native 负责定位 JSON 降级回滚（该状态同时用于显式 JSON 解析和 HTTP JSON 回执解码，具体输入仍待隔离）。
- A2R：同一真实书目已显示。页面模块登记 4 次 `CardClick` guest dispatch，活动路由仍为 `/`。AutoUI/A2R 负责在 guest 事件结束时将导航请求交回宿主，并验证经真实按钮触发的路由；避免通过脚本直接导航代替该验证。
- 恢复顺序：Reader 与 AutoUI/AutoLang 可并行收口阅读页兼容、Native 初始化和 A2R 导航。AutoMan/AutoOS 固定通过三轨验证的工具和运行库后，重放已启动 Rust 服务、冷启动书架、点击同一本 EPUB、文档表面读取正文的完整链。确认后续行 T-00 的 PDF 产品验证。本轮 T-00/AC-01 前置仍未关闭，READER-012 为 0/8。
- 对照记录：`reader-service-engine/summary.json`、`reader-service-desktop-unary/av/evidence.json`、`reader-service-desktop-native-init-runtime/ac/summary.json`、`reader-service-desktop-styles/a2r/evidence.json`。两份实验 patch 保存在证据区，未并入各候选分支。

### 2026-12-11 · 桌面路径修复与产品复验

**work · READER-012 r2 · T-00/AC-01 前置 · 0/8。** Reader 候选 `f3a4b48`，AutoUI 候选 `4024cb71`（路由和初始化 `aeb9a3e6`），AutoLang A2R 队列 `665a292045`，AutoUI 同源集成检出 `af927fc3a1`（基线 `0c08a624cc`）。测试原件 SHA-256 `3e48125b5f4986a5612a98025dfcb2e77663ad212332259c1cc0d742fbf65bfb`，桌面工具 SHA-256 为 `4afbce78e24645648fec15727329c03d5a1a03b0aaab860c144b6c30f94d9f88`。所有重放从隔离目录的实际 Reader Rust HTTP 服务读取同一本书。

| 路径 | 实测 | 判据与证据 |
|---|---|---|
| AV | **通过书架点击至正文**，90.714 s | 实际 `auto run -r av`，渲染 49 帧。脚本只点击书架的公开 `CardClick` 动作，路由从 `/` 切到样本 UUID 的章节。原生 WebView2 正文显示 `The library door opens to the blue observatory.`，文档 URL 中书 ID 与原件 SHA 一致。见 `step10-av-no-dyn-cast/av/{summary,doc,evidence}.json`。 |
| ACE/Native | 初始化回滚已修复，书架产品验收仍失败，106.743 s | `step8-native-fetch/ac/evidence.json` 显示机器模块完成一次书架 `Init`，`st_initialized=true`、`st_visible_n=1`、`st_lib_total=1`、无路由错误。静态桌面投影仍未将 Native 的结构化列表和条件树渲染成卡片。 |
| A2R | **通过书架点击至正文**，源绑定模块复用后 67.008 s | 真实 Reader 书卡经 guest 处理后切到样本章节，43 帧，路由无错误，桌面 WebView2 显示同一句 EPUB 正文且 URL 中原件 SHA 一致。见 `step11-a2r-body/a2r/{summary,doc,evidence}.json`。首次候选 `step7-surface/a2r` 在 420 s 到达时限。最终源冷启动 `step10-a2r-current` 总计 257.460 s，生成 46,563,536 字节 Rust、31,062,528 字节 DLL，宿主页及 EPUB 原件均返回 200。冷启动正文观察器提前结束，正式正文判据取随后同源模块复用的桌面重放。 |

- AV 逐步修复 AGE 可空类型、动态样式、章节状态、UUID 参数、列表使用和消息重试。段落定位复用 PLAN-781 的原生锚并用请求版本允许重复定位。生成的服务要求 JSON Content-Type，真实会话 415 由调用端改走 `Http.post_json` 解决。阅读偏好统一在文本信封解码后解析，去掉将对象拼接成文本的路径。AutoUI 补齐两种桌面视图的 `doc-surface` 投影。Vue 原有两项滚动锚点黄金检查（`plan781_vue_scroll_anchor_attrs_plain`、`plan781_vue_scroll_anchor_attrs_shadcn`）2/2 通过，debug 编译 172 s，测试 0.14 s，独立发现与清理未计时。
- Native 诊断定位 `-1032` 为零长度 JSON 输入，之后 `-1029` 为默认空对象的字段访问。书架使用直接返回文本的受检读取函数并保护缺失偏好。AutoUI 在路由子页接收挂起的 `Init` 并继续轮询回执。下一项由 AutoUI/AutoLang Native 负责把机器模块的结构化列表及条件视图接入受检视图投影，保持 Native 状态与点击事件为执行来源。现有受检视图的 `set_root_scalars` / `set_record_field` 写入面只接受标量，缺少书目列表的投影通道。需要用 Native 的书目列表验证按字段类型投影、真实点击载荷和阅读页挂载。
- A2R 通过源绑定的模块收据暴露一次性导航出队。宿主在 guest handler 成功提交且投影完成后读取队列并执行 push/back。复验使用真实书卡点选。
- 验收仍须完成 ACE/Native 书目显示、点击和 EPUB 正文。PDF 产品实现继续等待该轨完成。证据与脚本保存在 `D:/autostack/plan-artifacts/plan-012/rust-api-next/`。

### 2026-12-11 · ACE/Native 书架与正文通过，恢复 PDF T-00

**work · READER-012 r2 · T-00/AC-01 未关闭 · 0/8。** Reader 工作树仍为 `D:/autostack/.wt/reader-012/auto-reader`，`codex/reader-012-dev@f3a4b48`。本轮 AutoUI 候选 `f0f5f130` 含 Native 结构化投影、路由会话分工与宿主时钟；AutoLang 权威候选 `ffd00fa936`，AutoUI 同源集成检出 `1ac07bc181`。桌面工具 SHA-256 `1cd45d0571e8eced87fc5da728b79563781d63f6a7fbf54c395e0f2b6bff622e`。候选提交留在专用工作树，正式发布组合仍待交付核验。

- Native 结构化值按受检模型布局投影。书架和阅读页的消息均由 Native 机器模块执行，受检视图消费提交后的状态。读回记录的运行时类型标记可以与受检单元不同，字段布局和目标类型仍逐项校验。书架冷态反例触发 `global.record-projection`，修复后显示真实书目及可用的 `CardClick`。
- 阅读页完整编译首先触及 2,000,000 校验步上限。面向受检宿主投影的 Native 模块通过编译入口、初始化及调用闭包裁剪无消费者的视图函数和重复读函数后通过该校验。随后补齐带日志的 `Time.now_ms()` 宿主服务，HTTP 挂起重放复用同一事件原先读到的值。路由壳与子页都按受检布局挂载 outlet，WebView2 正常创建。保留关闭前的失败证据 `step13-native-layout`、`step15-native-live-only` 和 `step17-native-webview`。
- 通过证据由 `verify_native_epub.py step18-native-shelf/ac step18-native-shell/ac` 复核。无点击的书架 23 帧，Native `Init` 成功，实显 `ACE EPUB Reader verification title` 与同一帧的可点 `CardClick`。独立点击重放从 `/` 进入该 UUID 的第一章，182 帧，257.219 s，路由无错误，宿主页与原件 HTTP 200。WebView2 实显 `The library door opens to the blue observatory.`，书目 ID 和 SHA-256 `3e48125b5f4986a5612a98025dfcb2e77663ad212332259c1cc0d742fbf65bfb` 均匹配。AV、A2R 的 EPUB 参考证据沿用前一节。

| PDF T-00 核查 | 实测与边界 |
|---|---|
| 正式 Reader 服务 | `python pdf_t00_service_gate.py` 使用实际生成的 Reader Rust 服务。文本、扫描样本均由 `POST /api/library/import` 返回 `unsupported`，原件与书库哈希保持。PDF.js worker 的根路径与现有单段资产接口下的嵌套路由均为 404。正式导入及离线资产接线属于 Reader 当前合同的缺项。 |
| 原生文档表面 | 使用现行 Reader AV 窗与真实 `doc-surface`，由隔离同源代理提供固定 PDF.js 和两个自制样本。文本 PDF 两页，重放 71.852 s，实际鼠标拖选第 2 处 `Repeated PDF source sentence.`，文本层索引 2。扫描 PDF 重放 68.626 s，单页有 376709 个蓝色像素且正文无可选文本，QCMS WASM 和 PDF worker 由同源探针提供。人工对照了两张 WebView2 截图和 Poppler 对照图。探针复用真实 EPUB 路由进入表面，样本 PDF 由探针资产接口提供，正式 PDF 书目、会话和标注未通过此路径登记。 |
| Rust 提取候选 | `pdf-t00-rust-authority` 独立离线构建，`hayro-interpret=0.7.0`（MIT 或 Apache-2.0）从 PDF 原件识别两处同文，第 1 页字形起点 `(42,118)`、`(42,153)`，第 2 页旋转后起点 `(422,42)`、`(387,42)`。扫描样本一张图、无字形。进程内提取约 8.18 ms，独立探针仅证实样本可提取，生产词序、重复句范围、坐标映射、格式预算和 .at 接线仍待验证。 |
| Notes 依赖 | 已交付侧车 `c6a5694` 的 `fp_source_validate` 对 `locator.kind` 和 `locator.value` 限长，当前源码不限定 EPUB 格式。T-01 要用运行中的授权服务验证 typed PDF locator 无损保存、读回和拒绝路径，再决定是否需要扩大 Notes 来源契约。 |

T-00 继续按现有双端与 D-01～05 目标。Reader 负责受管 PDF 导入、同源受管资源和从原件派生的页文本核验。生成的 Rust 服务需建立 .at 能调用的最小提取接缝，然后验证真实双端选区、伪造锚拒写、保存、缩放和冷恢复；Web PDF 产品腿及 Notes 实际授权回访仍待实证。原生 EPUB 前置已通过，当前关卡在 PDF 产品接线和可信核验。证据位于 `D:/autostack/plan-artifacts/plan-012/rust-api-next/` 下的 `step18-native-shelf`、`step18-native-shell`、`pdf-t00-service-gate`、`pdf-t00-surface-text-selection`、`pdf-t00-surface-scan` 和 `pdf-t00-rust-authority`。

### 2026-12-11 · PDF 离线资源接线与书库回归

**work · READER-012 r2 · T-00/AC-01 未关闭 · 0/8。** 工作树仍为 `D:/autostack/.wt/reader-012/auto-reader`。`codex/reader-012-dev@aefb589` 包含 `bc96d3e` 离线引擎资源、同源 HTTP 路由、类型与 SHA-256 清单，以及 `aefb589` 受检后端书库读回修复。没有提交 PDF 导入或 locator 持久化实现。

| 实测 | 结果与执行边界 |
|---|---|
| 后端生成与构建 | `scoped_generate_reader-service-final.exe` SHA-256 `e645e84328c321b7f8c842f2f757d4fe744307753af773f52d615ce0aa581ab5`。使用同源 AutoWeb `2db8094`、AutoLang `ffd00fa936` 和 AutoDown `6cdc263`，隔离生成最终 Reader 后端 121.888 s，dev build 8.48 s。最终后端 SHA-256 `07fdf380616e1cf656e23d16c2f619dba27116f1a50cfc2451cecd5a06e2e785`。最初生成输出路径被已有旧服务占用，改用独立生成目录和产物名后完成。 |
| 离线资产 HTTP 门 | `pdf_product_assets_probe.py` 对 192 个文件逐个核对 HTTP 200、MIME 和指纹，HTTP 用时 2.153 s。worker 首段 Range 返回 206，6 个非法路径或目录返回 404。232 个清单项的 Git 暂存区字节同 SHA-256 清单核对一致。四份上游许可保留原始尾部空白，其他改动通过 `git diff --check`。 |
| 浏览器表面 | 实际 Reader 后端同源供应脚本、worker 和解码资源。文本 PDF 为两页，页标签 Sample-5/6，目录 First page / Rotated page，真实拖选第 2 处同文，索引 2，表面用时 1.080 s。扫描 PDF 为一页，74592 个蓝色像素，无文本层，0.462 s。跨源请求 0，两个样本由隔离夹具提供正文。 |
| 原生表面 | `pdf_official_native_probe.py` 直接用已验证 AutoUI 桌面工具运行实际 Reader AV 路由。真实链路进入书架书卡及文档表面，隔离 HTML 提供 PDF 夹具，脚本、worker、CSS 与扫描解码 WASM 均由新服务路径返回 200。文本两页且拖选第 2 处原文，扫描一页且无可选文本，截图有 376709 个蓝色像素。两次均为 192 帧，路由无错误，分别 93.157 s、93.429 s。该探针证明宿主装载及渲染，正式 PDF 产品入口仍待开通。 |
| EPUB 及书库对照 | 首次复跑发现生成的 Rust 在成功解析后仍覆盖局部结果为空串。Reader 改为通过原有严格校验后直接返回书库。最终后端通过 `pdf_index_compatibility_probe.py`，规范与旧非规范索引保留书目，重复键和坏 JSON 显式拒绝，原 EPUB 1742 字节和宿主页均返回 200。检查阶段 0.167 s。 |

**权威提取前置。** 在现行受检 HTTP 生成入口，用已存在的带注解 Rust provider `f0_text` 做最小对照。端点调用同包 `authority.at`，其中 `use.rs f0_text` 和 `text_byte_len(text)` 触发 `API assembly rejected back module authority: undefined function: text_byte_len`，0.049 s。纯 Auto 实现的同型端点成功生成，1.681 s。候选 Rust PDF 解析器此前已从两份原件取得可观察页及字形证据，现阶段缺的是 AutoWeb/AutoLang 将受检 provider 随生成服务装配并可由 Reader 调用。最小交付应先让上述作用域对照在真正生成、链接及启动的服务上通过，再由 Reader 把受管文件身份、页序、文本位置和提取版本接到验证入口。客户端提交的数据必须经独立解析核对后才可保存。正式 PDF 双端导入、可信写入、冷恢复及 Notes 实际授权回访继续按原验收条件验证。

本轮没有新增永久用例。隔离工件保存于 `D:/autostack/plan-artifacts/plan-012/rust-api-next/`，见 `pdf-assets-index-fixed-product/`、`pdf-official-native-direct-text/`、`pdf-official-native-direct-scan/`、`pdf-authority-checked-provider-probe/` 与 `pdf-authority-checked-provider-control/`。

### 2026-12-13 · T-00 原件核验、离线打包与 Notes 服务

**stage: work · READER-012 r2 · executing 0/8 · T-00 / AC-01 部分完成。** 主检出基线 `970d04e`，实施树 `D:/autostack/.wt/reader-012/auto-reader`、`codex/reader-012-dev`。从 `aefb589` 合入主线至 `51e7fc0`，保留 OS-096、1324 的 EPUB 会话、章节及同源路径修复。提交 `ccc97aa`、`5af89d7` 仅在实施分支。归档和相关依赖见[执行汇总](../../design/06-reader-notes-execution-sequence.md)。

**前置复核。** [PLAN-1335](../../../../auto-lang/docs/reports/1335-web-checked-rust-provider-delivery.md)已交付，AutoLang `4070c900`、AutoWeb `8254ff17` 分别在本轮读取的 `f49b8cdf44`、`9d26397` 历史内。复用上游受检 HTTP 返回 4、变更后 41 的交付记录。12 月 11 日的 undefined function 不再是当前前置。现有[受检接口](../../../../auto-web/docs/specs/http-contracts.md)限纯函数、单个借用文本参数及整数或布尔返回。AutoLang 的 `crates/auto-generation-core/src/web_provider.rs` 明确拒绝外部依赖（`web.foreign.dependencies`），AutoWeb 的 `provider_build_script.rs.txt` 用 rustc 构建单一编译单元。PLAN-1349 当前独立 Native 服务合同未承诺覆盖该依赖。

**可行性结论。** 本轮实证小样可以从原件独立复算页内范围，并通过 Notes 既有接口无损往返。生成服务直接装配 Hayro 仍受阻。需 AutoLang、AutoWeb 支持受检装配外部依赖及结构化结果返回，或等效的公开受检提取接口。最低正例为正式生成服务用同一受管字节计算 SHA-256 与第 2 处定位，冷启动后复算一致。负例覆盖缺依赖、换版、错页、错书、错误坐标和不支持的版本。Reader 负责从书目和会话取得原件、限制资源及校验格式语义。未改框架、生成 Rust、OS 组合或 Notes 仓。不得把探针的命令行文件路径作为产品请求参数。

| 本轮范围及入口 | 观测、耗时与判定 |
|---|---|
| 离线发行件，`tests/product/prepare_product_assets.py` | 合入后发现宿主页、适配器指纹滞后。旧脚本从干净目录打包会恢复历史适配器、上游 PDF 路径且遗漏离线依赖。已改为保留 Reader 宿主、适配器及 PDF 分支，先校验 206 项固定输入。Readest `3cc39ad7`、Foliate `3d794195`。隔离 `python -B pack.py` 共 1.249201 s，空目录及原地重建逐字节匹配 232 项与清单，缺 worker、坏 worker、清单删 worker 均拒绝且输出不变。 |
| 原件探针，`tests/probe/pdf_authority` | Windows dev，Hayro Interpret 0.7.0、kurbo 0.13.1，首次离线准备 339.863934 s，分离 resolve 与 verify 后锁定增量 3.145544 s。二进制 SHA-256 `27c5a6c5b7d10f1178a9a0da244049c5f59e78a79b80735dfd5fee0f52a284ec`。初始范围对照 1.065766 s，拆分后 2.653984 s。最终 `python -B tests/probe/pdf_authority/verify.py <binary> <sha256>`，T00-PDF-ORIGINAL 2.577308 s，4 个合法范围、17 个拒绝对照及末次合法复验均通过。样本与完整复现命令在该目录 README。 |
| Notes 服务，`python -B check.py notes` | 复用 [OS-067 规格](../../../../auto-os/docs/specs/communication/featurepack-v0.md)中绑定 Notes `2b47583` 的发布件 `f57d004d4e2653ae0dc5d1778fcb4cd805c6e04e4f34b036af70045bc19687ac`。隔离策略、临时数据和端口。初版 1.030133 s。最终 1.032490 s，372 字节 pdf_text 来源捕获、重试同 ID、更新、旧修订冲突、停启后 n-1 revision 2 正文和来源一致，仅一条记录。越权书和超长定位分别 permission_denied、invalid_request。两次停止共 0.013978 s，已计入总时长。未验证最新 Notes 源码构建、扩展导入或主 UI。 |
| 浏览器隔离串联，`python -B browser-net.py --full` | 沿用 12 月 11 日生成的服务 `07fdf380…` 提供本轮资产，HTML 内嵌同一份 PDF 夹具。Chromium headless shell 1248，真实鼠标选中第 2 处原文，UTF-8 [50,79)。独立原件进程 resolve → Notes API 保存、更新、冷读回 → 原件 verify → 新页面按读回偏移核对 DOM 第 2 处文字与几何，Sample-5、画布 420→630，跨源 0。功能断言命中，含清理 **97.113892 s，超过 10 s，不计通过**。首次导航 2.2 s 超时且清理超限，完整墙钟未单记。再次导航失败 83.841279 s，切换 headless shell 的 HTTP 直读成功、浏览器导航失败 110.899654 s。单进程及显式释放对照 46.916852 s，等待页面就绪超时，未执行释放断言。同期有 PLAN-1336 等多项编译和测试，尚不能确定长停顿原因。 |

**浏览器复测。** `python -B browser-final.py --full` 恢复多进程，在两次关页前分别调用 view.close 和 book.destroy，显式关闭浏览器上下文。第二处 [50,79) 再次命中，重开后页标签 Sample-5、画布宽 630，原文和恢复范围相符。首帧画布宽 500，属于初始自适应帧，不能据此断言首帧固定为 100%。首个页面关闭 4.173580 s，第二页关闭 6.764761 s，上下文关闭 6.777353 s，全部退出及临时目录清理完成 83.089292 s。长等待在关闭上下文之后，尚未定位到具体进程或驱动。保留 10 s 门及失败判定，不能用功能断言或进程退出 0 代替时限。未把隔离 HTML、脚本拼接及按偏移读 DOM 的动作当作 Reader 交互或 Notes UI 证据。

**文档检查。** 8 份主检出文档按本次差量核验，159 个本地链接可达，012 保留 8 项任务、8 项验收与 5 组用例。首次暂存区准备及检查 2.948995 s，包含路径、结构及空白检查。另行保留 014 草案、号源和其他会话的书库设计改动。

两份自制 PDF 在实施分支以二进制固定。文本原件 SHA-256 `524bad59a3efc2ccb842067a1406bf73ba2031a38674841605f4b77ae75db4bd`，扫描件 `025a3bf766b4aca17f66bb73080536f0f7fa2925019d8ec18eff5266429d65b9`。按原件绘制顺序检查文本、出现序、上下文、旋转及首末字形基线坐标。独立 MuPDF 对照取未旋转 x=42、283.893 与 y=118、153，再应用旋转。该证据仅覆盖这两个样本。真实阅读序、多字符字形、完整高亮区域、复杂版式、限额及解码隔离仍待实测。样本文件及页数上限仅用于探针。

本轮为定向检查，未启动统一回归，无统一队列等待。未单列的发现、清理时间均包含在对应脚本计时中。临时材料在 `D:/autostack/plan-artifacts/plan-012/t00-1213/`，服务、进程与临时数据仅操作自有实例。下一步在空闲环境重测浏览器全程和释放，待受检装配前置交付后接正式产品。正式导入、书目和会话核验、跨应用主 UI、双端冷恢复及 D-01～05 全套未通过，T-01 未启动。无独立复审、合入或发布结论。

### 2026-12-13 · T-00 生成服务与 PDF 宿主页实测

**executing r2，0/8。** 实施树合入主线 c300573 后，`1ef4f23` 接通原件核验与书目会话，`8073e56` 接通阅读表面与 Notes。业务代码仅在 codex/reader-012-dev。主线尚未开放 PDF，测试仅用自制样本和隔离书库，显式设置 `AUTO_READER_PDF_PROBE=1`。暂用 1 MiB、5 页和单页选区，不能作为 T-01 产品限额或对外开放依据。

**前置判断更新。** 1335 的 use.rs 仍不接收本例的依赖。现有 AutoWeb 的另一条入口已可用。单独写 use auto.reader_pdf 或 use reader_pdf 首报 Module not found；在 src/back/reader_pdf/mod.at 显式声明接口，pac.at 以 rust_sidecar 注册同名 Rust 模块及精确依赖，.at 以借用字符串调用后，完整服务成功生成和编译。Reader 的 pdf.at 从书目取得固定原件路径、校验会话与 SHA-256。Rust 仅从该文件解析字形和页坐标，返回结构化字符串。Notes 捕获和共享回导分支再次从原件核验。未改他仓、生成 Rust 或 OS pin。尚未证明打包、缓存失效和不同前端宿主均会选择相同实现。

**准备与复现。** 见实施分支 tests/probe/pdf_authority/README.md、service.py、surface.py。生成使用既有定向工具 scoped_generate_reader-service-final.exe（SHA-256 `e645e84328c321b7f8c842f2f757d4fe744307753af773f52d615ce0aa581ab5`），入口为 auto_web::generate_api(project, "rust")。设置 AUTO_LANG_ROOT、AUTO_WEB_ROOT 指向主检出，复制 pac.at、src/back 到自有隔离目录。首次控制构建从生成目录运行触发全量重编，停止自有构建后改从外层指定 manifest，离线 -j 2 完成，耗时 222 s。完整应用首次编译拒绝三个 JSON 布尔转换与两处借用类型。修正 .at 后首测会话遇到 try 内 return 引发的无条件 book parse 拒绝，0.793036 s、1.698575 s；改用书目层已规范化的记录，初版通过 1.217788 s。AV 的前端时间戳实测为 0，后续改由后端 UUID 分配独立会话。

最终生成 173.300 s，单独 cargo build --offline -j 2 增量 36.93 s。生成 sidecar 实现与源 SHA-256 同为 `0b32bd2179eaac2cba196c1f7d2a07928585bcaff2246ae47856ea546f403cd8`，生成工作区锁文件 `e782d4f7b21f1ebf856f70f7643ef35ad891cc5aa72c114bc1e7839f6a5f888c`，Reader 服务 `9577b421b0de0977c825d68c72e415af1d8d60e7d87e62ab70f91ea140b34909`。本轮为定向检查，未跑统一回归，未排统一队列。材料在 D:/autostack/plan-artifacts/plan-012/continue-012/。

| 实测入口 | 结果及证据边界 |
|---|---|
| 原件、打包 | 命令行与生成服务共用同一源文件。verify.py 用预构建二进制 a2b8a793… 核 4 个范围、17 条拒绝及合法复验，2.258409 s。prepare_product_assets.py 纳入 PDF 的 HTML、JS、CSS，235 个文件逐个 SHA-256 匹配，0.061994 s。 |
| service.py | 0.877883 s 通过。合法文本与扫描件导入、错书/会话/引擎、受管路径、旧原件 URL 拒绝、文件超限、重复句、错页/版本/原文/出现序/几何、扫描件无文本、服务重启、换版拒绝并还原、双会话独立关闭与旧会话拒读。另 compat.py 验开关默认关闭、EPUB 同库读回、去重和物理页序，1.044705 s。 |
| surface.py | Chromium headless shell 1248，实际宿主页拖选第 2 处、点击保存、独立 Notes 服务读回和 API 修改，重启两服务后用新会话缩放 150% 并从笔记回访。n-1 revision 2、相同来源、文本层索引 2、高亮宽 381.65 px，扫描页有蓝色像素且无文本入口。最终含清理 7.151425 s 通过。首次解析 Notes 转发层错误 9.041 s；修正后功能命中但清理超时 25.954 s；最终二进制前两次首屏超时 23.363346 s、25.196190 s，失败均保留。不代表已稳定达标。 |
| 桌面首开 | 首次 80.644 s 暴露前端时间戳为 0，改后端分配 UUID。第二次 106.567 s 窗口结束过早，第三次 123.692 s 已有 URL 但 362 帧未挂载 WebView。§2 工作树 d3f9d579ff632b04fd7ef2974759bb348b45b3dc 给阅读列补 w-full 后，python -B native4.py native4 配合 watch.py native4，132.416888 s。隔离库先通过 HTTP 导入，AV 脚本派发书架 CardClick，WebView2 用鼠标拖选第 2 处重复句并点击提交。真实 Notes 查询仅有 n-1、revision 1，正文 Desktop test。 |
| 桌面冷恢复 | 原进程退出，python -B cold.py native5 配合 watchcold.py native5，109.294618 s。重启两服务，从 Notes API 改正文为 Desktop cold，开新窗口、独立 WebView2 目录和新会话。150% 点击笔记回访，页标签 Sample-5、高亮文本层索引 2、宽 369.932312 px。比对 native4、native5 的 saved.json，仍只有 n-1，revision 2，source 完全相同，物理页 0、字节 [50,79)、出现序 2、首末点 [100000,283333] 与 [675936,283333]。native5/restored.png 的 SHA-256 为 ad46ad9612f777084ba0db69cb43f887ca6efd35792186d1f32d3b8fa9c334a3。 |
| Vue 产品 | 运行 vue.py，在隔离副本执行 auto run -r vue --server vm -B 17927 -F 17926，仅观察 ACE Vue 生成结果。书架、详情、阅读页均拒 use.web，设置页报 BooksStore has no checked widget consumer。gen/front/vue/src/pages/ace-route-error-{0..3}.vue 全为诊断页。36.048 s 在依赖安装期间停止自有进程。该旧命令不证明 VM 服务可用。 |

桌面入口为 AUTO_UI_ENGINE=ace、AUTO_UI_BACK_TOPOLOGY=service，auto-ui-tool --internal-vm-exec-ace src/front/app.at。工具 SHA-256 为 1cd45d0571e8eced87fc5da728b79563781d63f6a7fbf54c395e0f2b6bff622e。以上桌面计时包含启动及等待帧，超过 10 s，不能计作时限通过。退出后 native4/library/sessions.json 仍有两个 PDF 会话。服务显式关闭已验证，宿主退出清理和跨进程失效未闭合。API 改文与 Notes 主界面改文分开记账。

**stage: work · READER-012 r2 · outcome: blocked · T-00 / AC-01。** 原件提取与保存链在有限样本上可行。当前前置为 [AutoUI PLAN-216](../../../../auto-ui/docs/plans/archived/216-reader-ace-vue-routes-and-document-surface.md)（起草提交 7eaa00c2，独立实施与验收）。先取得该仓可重建交付，在现行 Vue 产品入口复验四条路由，复跑真实选择与冷回访，处理桌面关窗残留和时限，核齐参考状态后再进入 T-01。Reader 继续负责服务会话、格式和定位协议。未冻结产品预算，未完成双端 D-01～05、旧格式回归、独立复审或合入。

### 2026-12-13 · T-00 前置更新

[AutoUI PLAN-216 §9](../../../../auto-ui/docs/plans/archived/216-reader-ace-vue-routes-and-document-surface.md) 已执行 2/5，实施提交 7922a19a、1fef4fac，计划回执 98a6dde3。复建基线确认四个错误页。修复共享 Store 作用域、字符串处理器、浏览器偏好存储与文本 GET 后，定向路由回归 7/7。Reader d3f9d57 重新生成 Vue，设置页使用真实 Reader 服务，点击大字号和紧凑行距，独立读回并刷新仍选中，1.799637 s。书架、详情、阅读页仍为 use.web 诊断页，构建成功不能替代产品验收。

下一项为 [AutoLang PLAN-1350](../../../../auto-lang/docs/plans/archive/1350-checked-vue-web-function-bindings.md) r1 草案（6f313aeb2e，0/5），核实受检 Web 函数和异步返回，随后 AutoUI 216 T-02 接入文件与文档端口。应用层继续保留 012 r2、0/8 和全部原有验收，未合入框架或 Reader 实施代码。

### 2026-12-20 · T-00 继续执行

AutoLang [1350](../../../../auto-lang/docs/plans/archive/1350-checked-vue-web-function-bindings.md) 已合入。AutoUI [216](../../../../auto-ui/docs/plans/archived/216-reader-ace-vue-routes-and-document-surface.md) 的 82c3869a 已消费该接口。沿用 codex/reader-012-dev，受管 PDF 试验继续限制在隔离数据内。书籍详情改用已声明的标题和作者字段，导入响应复用受限的 JSON 解包。四条 Vue 路由首次都生成了实际页面模块，尚须实际交互验证。与 014 分开实施，设计稿与界面范围见[阅读界面](../../design/reader-ui/README.md)。

### 2026-12-20 · 受管 PDF 与完整 Reader 路由

**stage: work · r2 · executing · T-00，继续保留显式开关。** 主计划由主检出记账。D:/autostack/.wt/reader-012/auto-reader（codex/reader-012-dev）从 d3f9d57 继续。实现 75bf037、101e678、7b54ae1、91b6a68、dfc4202、75df674、39d3fad、0d55417、48118fa，测试 92a11c3。54e41da 为候选规范，不表示交付。AutoUI 受检生成器采用 b0825d14d 和后续 79bb6e3a6，后者保留 service 回环后端与当前页面操作。相关分支尚未正式交付。D:/autostack/plan-artifacts/plan-012/reader-check 为本轮诊断目录。

- 后端仅从 .at 和 pac.at 生成，普通 debug 离线构建。初次受其他工作树已失效的 sccache 临时路径影响，33.50 s 后失败。后续进程局部停用 wrapper。第一轮重建 311.90 s 暴露 String 与借用不兼容，修复在 101e678。第二轮受管样本后端 821a78ee…，服务校验 1.044431 s，独立阅读面回访 4.113179 s。Notes f57d004d 不支持扩展导入与删除，完整链改用本地 debug a6ed3caf…，权限和旧服务边界另测。
- 阅读页按书型分发。连续重开 EPUB 曾在同秒取到旧会话。保留旧接口，用新建会话的 UUID 直接生成原件 URL。首次表达式生成 Rust 的 E0600 已通过 39d3fad 修正。ui-v5 搭配 fresh-d4c076fd-back.exe（05a9b53c…），两次从文件选择进正文再返回，EPUB 2.445 s、TXT 2.208 s、MD 2.261 s，PDF 关闭时拒绝且无残留。脚本和日志见 plan-216/v3-5-*.log。
- 前置构建 ui-v4 为 7.537 s，Reader API b7ece725… 为 12.382 s。由 tests/product/prepare_reader_ui.mjs 在隔离目录生成开发包。tests/product/verify_pdf_product.py 的 web-routes 覆盖空库、真实导入、详情、阅读、退出撤销会话、设置刷新，5.050140 s。web-notes 由完整 Vue 书架打开，真实拖选第二处，经 Notes 主界面编辑，重启前后同 note_id、revision 1→2、原文索引 2、高亮 381.65 px，7.221120 s。D-01 补测 0.849541 s。
- AV 实际窗通过 AUTO_UI_ENGINE=ace、AUTO_UI_BACK_TOPOLOGY=service、AUTO_HTTP_BASE 指向隔离服务。原默认缓存容量已满，独立 AUTO_AV_CACHE_DIR 后 av6 首开 35.198 s 可见自制原文，150% 缩放成功，进程耗时 36.323 s；av7 新书 ID 重放仍 35.909 s。不能计入 10 s 时限通过。原生框架暂不支持 flex-wrap。正在核对退出、跨进程回访和运行时编译。D-01～05 和旧格式双端全套、独立终审、交付未完成。
- 012 与 014 隔离合并试验 48118fa + e61fa63，四条真实路由齐备，gen-vue 120.438 s，后端 15.092 s。修齐 AutoDown 源码与前端依赖后 Vite 开发准备 17.517 s。合并候选单独实测《学而》6.15 s。PDF 路由行为成立但一次含清理 28.894 s，超时保留。未以试验树覆盖任一实施分支。

### 2026-12-20 · 真实双端回访与第二轮联合候选

**work · r2 · T-00 尚未关闭。** 在 012 的 54e41da 和 014 的 3e64d8f 上联合验证，复测隔离于两个实施位之外。D:/autostack/plan-artifacts/plan-012/reader-check 下的 joint2、ui-combined2 和 combined2-*.log 对应本轮。工具 79bb6e3a6，四页生成 205.288103 s，dev API 63.935949 s，Vite 25.829229 s。joint2-e15528e1-back.exe SHA-256 569cd62c0a209b6382d28c85596086faaaeb3158b9f574a5a08721248c3986a9，前端 manifest 3155a8b2a96f6c6d3bbd3f865e9e11e4635df0a247f967e1069eece0d96d4ea0。静态引擎由实施树实际提供。以下均为独立定向运行，含启动和清理，未分计发现与清理，未启动统一回归。

| 路径与用例 | 实际判据 | 秒数与结果 |
|---|---|---|
| tests/pdf_workspace.py D-01、D-03 | 离线资源、坏文件、页数预算、伪造定位、旋转、状态恢复 | 0.931422、1.003120 通过 |
| D-02、D-02-scan | 目录、双页、书签、窄屏夜览、扫描页重启 | 4.445602、2.919304 通过 |
| D-04、D-04-formats | 两窗及会话、worker 退出和迟到写入，四格式正文和去重 | 2.044037、0.360183 通过 |
| D-05 | 丢回包、并发编辑后保留草稿、导出回导和删除 | 修改前 8.439399 失败，丢草稿。3bc19df 只在来源、版本和快照成功后替换编辑器内容。复测 5.201424 通过 |
| D-05-main | Notes 主界面修改同一笔记、冷重启、原文第二处 | 6.422197 通过 |
| tests/product/verify_pdf_product.py web-routes、web-notes | 真实上传、书架、详情、阅读、返回撤销及设置。另一用例经 Notes 主界面回访 | 6.740786 通过。后者 12.212853 超时，重试 12.600175 等待正文超时 |
| tests/native/pdf_revisit.py 原生双启动 | 真实 AV、独立 WebView2、Notes 主界面、相同引用第二处 150% 和两个窗口离开后旧会话拒绝访问 | 定帧返回 101.351594 失败。de38397ce 在外部观测后再执行 Back。首次 47.932685，二次 22.012214。合计 73.092265 s，两个窗口均正常退出，n-1 revision 1 → 2，索引 2、369.93 px。仍不满足 10 s。见 bound4.log、bound4/notes-main/receipt.json |
| AutoUI 201637d20 预构建 | 独立生成书架和真实导入 UUID 的章节 0，首次运行缺预构建 provider | 准备 100.779598 s，缺 provider 18.344121 s 失败。切换为校验工具链身份及只读预编译路由 |

### 2026-12-20 · 预构建、正式 Vue 和原生冷回访

**work · r2 · 入口可行，前置交付待核。** 在 012 工作树合入已交付的 014，解决 10 个入口与规格冲突。联合业务 bd01b292119dc9efc39993413cd39d7079654a9f，服务和工具身份与 014 归档第三轮记录一致，PDF 宿主资源来自 c02547d。以下用例为定向实测，未用独立表面代替 Vue 和 AV。准备与运行分开计时，时间覆盖各例内部启动、断言、清理，发现未分计。

- 预备开发服务 joint3-9a71a673-back.exe SHA-256 f93a1adfbffbea9f76a85366cce430dfe4ed69f93b9cadcdb2993335f63573bb，前端 ui-combined3.json b345010abfd881da03471d8f34ba5be04a44047936a8c069e18776fabc957e86，生成 184.997015 s，Rust 27.412559 s，Vite 29.291064 s。资料位 plan-012/reader-check。旧格式真实文件选择、原字节、两轮正文和两轮返回，TXT 6.552936、MD 6.024022、EPUB 6.583309 s，兼容证据另见 [014 终审](../../reviews/reader-014-r2.md)。
- 216 候选 95c35d560 工具 SHA-256 b04b8ca68f1a0481adddbad692bffebd1d08eba1e6d20d8538b022a5ece4dff5。tests/native/prepare_pdf_desktop.py 独立准备 47.791715 s，实导原件、AV_LAZY 关闭、50 个源文件及 94/292/530 个单元。av-prepared2/av-routes-v1.json 的 SHA-256 为 4ea9246f73d2a094123005a220f1ff6e704d2cb38678f5df308cde32bbed656a。校验 provider、Rust 身份与路由包，未在正式用例中构建。
- tests/native/pdf_revisit.py，测试提交 7368fb1。保留 bound6–10 的 46.314409、12.571520、11.772426、11.921773、10.559898 s。解决重复加载书架、独立启动编辑器、Windows 等待本地监听延迟。bound11.log 为 8.488123 s 通过，服务及浏览器退出到 8.467762 s。两次新进程、新 WebView2、真实书架，首开 2.230301 s，二开 2.333979 s。选中第二处同文、Notes 主界面 revision 1 → 2，重启后 150% 仍为原索引 2，宽 369.935394 px。两次退出旧会话均拒绝访问。
- tests/product/verify_pdf_product.py 的 web-routes 7.479813、web-notes 9.891856、web-controls 6.128244、web-scan 7.972166 s。tests/product/pdf_interactions.py 的 highlights 8.046145、exchange 8.068339 s。均通过。额外覆盖 360 px 深色缩放与手型、真实目录、扫描页书签 125% 恢复、两条高亮和取消预览、回导同标识及错误版本拒绝。所有截图及 JSON 位于 run-combined3。保留早期页面加载与清理超时，搜索及书签需先展开面板。highlights 不使用动态脚本求值，遵守文档内容策略。
- 011 受影响旧门首次 API 复验 8.385359 s。N-01 57/69、N-03 15/15、N-04 20/21，保留 13 项差异，定位中文片段边界和 JSON 诊断。见 interop-legacy/report.json。待原生控件、旧格式、AutoUI 正式交付、独立审查与最终回归。当前主干未默认开放 PDF。

### 2026-12-20 · T-00 有界可行性结论与 T-01 前置

**stage: work · r2 · executing · 1/8。** 仅关闭 T-00 的可行性决策，保留 AC-01 未通过。采用受管原件、同源 PDF.js 6.2.108 与独立 Hayro 校验，现有 notes.fpack/1 可无损传递已核验的页内来源。两页文本和单页扫描各用一份自制样本。权威页文本和坐标由服务从原件复算，浏览器、原生 WebView2 和 Notes 主界面共同证明了可行性。桌面重启耗时对主机负载敏感，不能据此判定性能稳定。PDF 保持显式启用。

| 参考任务 | 已在候选版观察 | 未覆盖或不纳入的部分 |
|---|---|---|
| C04-006、C04-015 固定版式 | 受管导入、同源渲染、缩略图、目录、页标签、物理页恢复。扫描件无伪造文本入口 | 其他编解码组合、加密与 OCR。未声明支持全部固定版式格式 |
| C02-028、C02-038 文档工具 | 双页、数值缩放、适页、搜索、手型、360 px 深色文档、扫描页书签 | 全量主题与反差、跨页选区、朗读、快捷键全集和原生宽窄全对照 |
| C03-001、002、003、004 选择标注 | 真实拖选第二处同文。Notes 读写、同页多高亮、冲突稿、删除和页书签 | 跨页与完整样式、命名书签、全部侧栏手势 |
| C03-011、012、013、020 搜索与定位 | 单页内连续文字检索、原件绑定、逐条回导、版本拒写与单源冷回访 | 正则、跨设备和跨修订迁移。旧 UI 的每条用例仍需核实 |

读本与参考版本见本节 12 月 10 日的 Readest v0.12.16 记录。后续核验材料在实施树的 docs/specs/reader/pdf-reading.md、reading-annotations.md、readest-interface-parity.md 与 docs/research/readest/capability-matrix.md。

**双端证据和成本。** 预构建与验证分列，未单独测出的发现和清理费用包含于单例。以下是分项运行，非一次完整回归。

- 桌面 95c35d560 的 Bound11 实测 8.488123 s。desktop-controls 的文本和扫描控件实测分别 6.295113 和 4.420230 s。首次文本在退出后遇 Windows 共享文件占用，重测计入清理。保留早期失败临时数据。第二批 67f80edea + joint4 文本 7.075982、扫描 4.547886 s。revisit-round1 11.472822 s，行为完整但超时。两版记录独立。
- joint4 服务由 9b0ea7e 与 e47cb2a 构成。初次构建遇磁盘不足，dev 目标迁移到 C 盘。生成 113.755627 s，Rust 20.009638 s，前端准备 17.785267 s。C:/Users/zhaop/.codex/reader-artifacts/plan-012/combined4-*.log 包含 D-01 0.793448、D-03 0.525981、D-04-formats 0.382208、D-04 2.072068、D-05 3.091026、D-05-main 2.632399、D-02 3.317800、扫描 2.468539 s。Vue 路由 5.943115、控件 7.022564、两标签生命周期 7.447743、扫描 7.357375、Notes 8.226334、回导 5.011184、多高亮 7.894771 s。保留首轮 86.427191、70.551821 s 等超时。旧格式实读两轮 EPUB 6.762798、TXT 8.062949、MD 6.327724 s。
- 旧版注释回导与导出。恢复旧 VM 的 UTF-8 向左取整窗口和无效 JSON 诊断，保留严格上下文和 CFI 复算。故障注入显式生成旧式句柄字符串并检查拒绝。joint5 暴露短间隔同书导出 8 次仅有 3 个路径。坏文件读回失败时可能覆盖先前成功备份。b8433f6 改用 UUID 随机尾段并拒绝已有路径。
- joint6 服务 SHA-256 d2a666fe0ce4db6012b0a71bf69d466c328b240e8e33d86ea71730286b1c3eb1，前端清单 f4c3944601aad16f188b7de4e2d1ef391bc111c251659c739c28738abe219d10。67f80edea 生成 113.749648 s，dev API 16.027126 s，Vite 13.810257 s。旧 011 API 110/110，8.907255 s。EPUB HTTP 22/22，0.768846 s。原 N-05 API 12/12，准备 1.516516、运行 7.925983、清理 0.005308、总计 9.447807 s。N-04.vm-import-down-note 为原 UI 跳过项，未计 API 通过。PDF 和 EPUB 真实丢回包及故障保护 1.965877、1.574891 s。8 次导出均保留且旧摘要未变 1.148562 s。见 D:/autostack/plan-artifacts/plan-012/reader-check/interop-legacy/after/joint6-api-delivery.json。D-01-bytes 1.282704 s，16 MiB 合法件成功，多 1 字节拒绝且零脏书。上述材料不替代最终服务和桌面重验。

**T-01 的实际依赖。** AutoLang 1350 和 AutoDown 087 已交付。AutoUI 216 在受检端口、真实路由、文档宿主及预构建方面有候选证据，仍需独立复审通过和上游正式交付。Notes 008 源码已交付扩展操作，先前的 a6ed3caf 调试服务已由下节可追溯的构建替代。OS-067 的 f57d004d 发布件和默认五项授权不包含扩展的回导、删除等操作，不能据调试态推定 OS 已支持。Reader 仍需核实发布对应、资源成本、旧 UI 与原生全套、最终回执和独立 T-06。未修改 OS 策略或放宽任何测试阈值。

### 2026-12-20 · 依赖复验与阅读界面

- AutoUI 216 独立工作树 `codex/reader-216`。候选 339803ea9 的六个浏览器用例由实施者实测 1.420 至 2.646 s。独立复核 abb8f7eed 通过源文件投影和诊断复查。r95base、control 分别用时 3.9004931、9.5714041 s。asi 在访问首页阶段超时，计入退出共 121.4751684 s。余下三项未执行。R4 仍为 needs_fix，不能合入。日志见 C:/Users/zhaop/.codex/worktrees/reader-216/plan-216-artifacts/independent-339803ea9。
- Notes 从 70cc02828ca74af1d766de7926e2365cb973ef29 隔离生成，8 个后端源摘要均与 generation.json 一致，consumer c0589e4407175f6e 在生成文件和二进制一致。生成 215.214582 s、离线 dev 构建 21.073286 s。服务 SHA-256 2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd。0.691094 s 实测十项操作，原文的第二处位置和修订 1～5 均有记录。只给旧五项授权时 import 和 delete 均返回 permission_denied。见 C:/Users/zhaop/.codex/reader-artifacts/plan-012/notes-owner/provenance.json、smoke1/report.json。Reader 测试 9a582ef 绑定新 SHA。未更改 OS 发布件或默认授权。
- joint6 预构建文本 56.758410 s、扫描 60.907950 s。复核材料与后续新版本保存在 C:/Users/zhaop/.codex/reader-artifacts/plan-012。原生文本、扫描耗时 7.092870、6.839737 s。旧服务下的双启动再次命中同一 note_id、第二处同文与修订 2，完成释放耗时 11.252495 s，超时失败。D-01、D-03、D-04-formats 通过，耗时 1.086817、0.630258、0.398143 s。改用新 Notes 后首次 D-05-main 等待阅读页超时，外部计时 64.572494 s，停止该组，见 bound6-notes.jsonl。
- [本地图册](../../design/reader-ui/index.html)包含 7 张设计稿和 22 张实机截图。逐张解码及切换、375 px 窄屏检查通过。检查截图发现单章长文的百分比、古籍排版入口和手型提示不准确。候选 b6bcd98 将段号排在正文旁，保留定位，单章只显示章序，多章明确标识章节进度。移除古籍中未生效的排版操作。PDF 手型在重排后仍显示拖动提示。分组脚本 0d148e4 覆盖现有服务 9 项、Vue 7 项、桌面 3 项。三组的统计函数各用 1 正例、10 反例检查。脚本自检不能计入产品验收。

### 2026-12-20 · 联合开发构建与失败定位

- 216 的 ad71c991c 增加机器预检。资源不足时 BLOCKED 非零退出，不把超时重试当成首次通过。另一轮 asi 98.571 s，浏览器关闭 87.208 s。第四轮独立复核 74e6140e9 在 03:22:41 测得 CPU 占用 100%，首例预检返回 75，耗时 1.164156 s，无浏览器启动，六项均待复验。独立分支保留，不操作 AutoUI 主检出。
- joint7 的 Reader 服务和前端源为 b6bcd98。生成 181.069182 s，dev 编译 27.844065 s，前端准备 25.591241 s。API SHA-256 628aa4db0733051f8c14afc26a7617494227da5e1c684d9ef93bdd35b81cd919，前端清单 1e3430093c16227b942193232808730a81ad5ae616b048c7f013960fe38fb758。桌面预构建文本 55.364803、扫描 81.372261 s。完整 Chromium 1248 首组 D-02 超时 36.278956 s。切到同版本 headless shell，D-05-main 揭露保存回执被自动适页覆盖，页面停在文本选择提示。强制窗口变化并等待原画布移除的反例在旧版真失败。5833584 更新独立 PDF 宿主和资产清单，重绘保留操作结果，故障保护与真实回访分别 4.193529、4.170449 s。
- 修补后 joint7-c-service/report.json 的 SHA-256 为 81e5e22b75b1e03b5d9342e3058927ac247cfa252723c76ec81c01ac88eb1e29。外部计时依次 1.305463、1.772772、3.628722、2.515060、0.776983、1.612202、0.732373、3.824473、3.850759 s，服务和宿主页 9/9。Notes 70cc028 的主编辑器回访 n-1 修订 1 到 2，同一句第二处，放大后原文宽 381.65 px。服务组与完整应用另计。
- joint7-c-vue/report.json 的路由与控件断言完成，但服务关闭时测试代理记录连接重置，不能当成无错误退出。扫描页已核页面、书签与重启，外部时间 10.663042 s 超时。joint7-c-vm/report.json 首项文本完成返回书架并撤销会话，清理时 WebView2 锁文件占用，15.499763 s，保留诊断。两个分组均失败。前版 TXT 在并发构建中等待正文超过 3.5 s。手动截屏只作视觉对照。7c5b9ab 开始明确关闭网页上下文，等待活跃代理请求，并将后台线程异常列为整组失败。双层 JSON 的真实书库接口与静态首页文件通过本地代理对照，0.178242 s。

### 2026-12-20 · 最新联合候选与未关闭项

Reader 主干已交付 014。012 的运行时代码和新版界面保留在 codex/reader-012-dev，产品源 a584719ccc0d5d85261e26139c330efd5dd2bf44。测试入口 7c5b9ab，后续桌面测试修正 7579024。默认 PDF 开关仍关闭。以下路径相对 C:/Users/zhaop/.codex/reader-artifacts/plan-012。

| 核查 | 结果与记录 |
|---|---|
| joint8 准备 | 生成 184.124342 s、开发服务 18.195150 s、前端准备 22.775697 s。文本与扫描 AV 分开预构建，分别 63.345382、73.158672 s。inputs8.json 绑定服务 6daf66cf3233692fbe17edd619a007b5afd1b13e25874e3bf136121c89b30e6f 和前端清单 a2bb6826df238c956884f2061bb03e59c3272e621d16b934cd5e100e9e8b4dc4，另绑定 Notes、浏览器、工具及两份路由。 |
| 服务和文档宿主 | joint8-checked-service/report.json，SHA-256 9b9bc94134dd24b2ae240812eb42700d8e796c7157c26521435c5632bca32442。9/9 通过，单项外部计时 0.739 至 5.286 s。D-05-main 3.649 s，Notes 主界面修改、重启与原文复核通过。 |
| 完整网页 | joint8-checked-vue/report.json 失败。路由 7.881 s，页面关闭时代理连接中止且有请求未退出。控件 12.244 s，退出时有未结束请求。其余五项未启动。 |
| 完整桌面 | joint8-checked-vm/report.json 失败。文本、扫描、冷回访分别 7.005、9.580、25.051 s，存在布局读取竞争、WebView2 文件占用、编辑与关停超时。7579024 在一次布局帧读取几何，清理仅使用单例 10 s 的剩余时间。joint8-profile-vm 文本 6.557 s 已返回书架释放文档，冷读回服务启动和清理仍失败，外部总计 17.464 s。保留原始失败日志和被占用的测试目录。 |
| 界面 | [离线图册](../../design/reader-ui/index.html)切换 7 张设计稿与 22 张真实截图。更新 12 张截图。gallery8.log 记录 375 px 窄屏卡片五个操作处于同一行且无溢出。paper8-manual.log 记录 TXT/Markdown 真实导入、左对齐、章序与返回。截图会话不计入性能验收。AutoReader-UI.html 为独立单文件副本，29 张图均可解码，验图与切换 2.394 s。 |
| 216 复核 | AutoUI 主干 535d27228 只提交历史工作及阻塞记录。复核分支仍未交付。独立复核 ad71c991c 的补充窗口中前两项 2.2268468、1.9051138 s。asi 预检 CPU 占用 95.7%，退出 75。后续未启动。见 C:/Users/zhaop/.codex/worktrees/reader-216/plan-216-artifacts/independent-ad71c991c-next/times.txt。 |

当前仍为 executing 1/8。先由 AutoUI 216 在可用环境复核并交付、确认 Notes 发布和按书授权边界，再完成 T-01 协议和预算核验。网页与桌面必须在同一发布组合重新核完全部用例与旧格式，最后独立终审并归档。未执行项、仅在前版通过的项目和界面截图均不算作本版验收成功。

### 2026-12-20 · T-01、T-02 依赖交付和受管导入

**r2，执行中 3/8。** 本轮以 2026-12-20 实际本地交付为准。用户已授权必要的跨仓修复和提交。先前的默认关闭和未交付记录只描述当时版本。

- AutoUI 216 r1 已独立复核，主干 master 交付 fcaead4fa69628553b1dabcb1c2585ddbf0563c8，归档 9f08ad3c850ff3603dffe9385ca3df7c8072ef23，清理 f46b7b1581caa992aef5bfff7dbd8facb3d7ad17。原交叉修改由 merge-tree 逐字重演。Reader 使用等价工具 94fe5f566，摘要 1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a，AutoLang 1dfc38494c9fbc8087a56a4410f9ed5400b8b4e9 和配对 AutoWeb 快照。
- AutoOS 104 主干 main 已含 33336eb2cfcdbaa1fc6a071453b557129203ee03。使用 scripts/reader_notes_dev.py，摘要 eab467ee120aa89b0840903339e3cf13b56dd1ae7426debbe6b6a8953ab199f4。显式逐书七项授权，不扩大默认五项权限。Notes 70cc028 的真实服务 2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd 保持现有 notes.fpack/1 的来源合同。未修改正式策略、用户资料或 OS 子模块版本。
- 冻结 PDF.js 6.2.108、Hayro 0.7.0/t00.1、物理页书签与单页文本来源，固定资源摘要、许可和限额见 SD-01。支持 16 MiB、1 至 512 页、单画布不超过 16,777,216 像素。D-02-cache 在 24 页样本的 1/9/17/24/1 页各读回一个 worker、八张缩略图和一张主画布，JS 已用堆为 4,429,224 至 5,506,728 字节。此为样本观察值，不等于进程内存硬上限。
- joint10 对照中原 11 项通过，但追加的满 32 窗读写在 1.007 秒返回 state_busy。0e88ca7 分开会话和状态锁。相同文本另一处的有效页锚替换可在旧版写入。a4ab7b3 将原始来源与已有笔记绑定，拒绝改位置、书名或作者，仍允许同来源改文。
- joint11 取 a4ab7b3e806e6302545dc63e7f05cab7ce933e11。生成、Rust dev 和 Vue dev 准备分别为 163.228、24.141、17.882 秒，文本与扫描 AV 路由准备为 69.921、62.268 秒。Reader 237a4604787b02cdb78a01eed0b210987847fd125af24f180452dd921a5b59ec。D-01/bytes/leases、D-03、D-04-formats 的外层时间依次为 1.483、1.753、1.481、0.967、0.921 秒。已验证坏页、加密及活动内容、缺资源、字节和页数边界、满载读写及第 33 窗拒绝和释放复用。复测同 ID 三类篡改拒绝和合法改文通过，首次清理超时 3.983 秒，复测含清理 1.571 秒。
- 旧 API 110 项、EPUB 22 项、N-05 12 项及两项丢回包、8 路导出均在独立隔离环境复核。原有 N-04 旧 VM 跳过不纳入通过数。浏览器和桌面按独立用例记账，未验证的分项与已观察到的超时不计入验收。

### 2026-12-20 · T-03 至 T-05 实施验收

r2，6/8。产品源 c8e60873c9d16d2c5a5dd76c5969a3eb281ccd65，测试补充 55da48ec3c4da536b85109509efd2cd1a460874d。Notes 组件 e49ec762dba30f08221097174d5127ef874fe509。最新独立开发构建 joint14，完整命令、时间、来源及证据边界见[交付报告](../../reports/reader-012-pdf.md)。内检完成，等待 T-06 独立复核。

- T-03 已核目录、双页与旋转几何、缩放、手型、明暗窄屏、扫描件书签与能力声明。
- T-04 已核真实选区、同 ID 共享编辑、草稿冲突、丢回包、来源不可变、JSON 交换与冷开第二处。Reader、Notes 均由真实产品入口操作。网页与桌面 Notes 主界面回访分别为 5.573、8.850 秒，双桌面关闭其中一窗后另一窗仍可阅读。
- T-05 服务及文档页 11/11、Vue 7/7、VM 5/5。旧 TXT、Markdown、EPUB 两端实测，旧注释和 EPUB 共享链另计。N-04 失联保留原数据，N-05 12/12。旧 VM 历史跳过未计入通过数。真实网页注释抽屉在 joint13 导致正文消失，修复后原节点持续挂接，高亮颜色和几何均可核。保留早期失败，不改日常用例 10 秒限制。

### 2026-12-20 · T-06 独立复演

r2，7/8。独立终审结果见[复审记录](../../reviews/reader-012-r2.md)。审查对象 27d248bca2d56c8960bf79fe862ee0ae5df31ea8，复演 23 项 PDF、旧格式及共享链。交付前仅同步规范索引及阅读偏好中的状态用语。

### 2026-12-20 · T-06 和 T-07 最终交付

r2，8/8。T-06 独立终审通过，受审提交 `27d248bca2d56c8960bf79fe862ee0ae5df31ea8`。T-07 在本地 main 快进至 `ff75afa65b01767e6db00f5e1fd45fdcb79a6404`。已核对产品、测试、SD-01 至 SD-04、依赖与终审记录。历史失败保留在相应轮次，未扩大 008 的验收或修改 OS 子模块。

**清理回执。** 主干归档 50eadd3c81e069e7d4cf31317a1590e0ad6f48a0。两棵工作树和已合入的开发分支已回收。临时目录与缓存清理受自动审批限制，保留范围及未解决的时间波动见[交付报告](../../reports/reader-012-pdf.md#合入和清理回执)。

## 10. 待澄清事项

权威PDF提取、worker/decoder离线完整性与宿主实际支持是T-00关键可行性门。失败保留最小复现并回规划/等实际owner前置，不删文本标注AC来冒充“PDF已支持”。CBZ/Kindle/FB2在后继路线，不与PDF捆成一份不可独立验收的大计划。

无阻塞规划的用户问题；实施前由上述任务核实。涉及改变目标/降低验收/扩大仓范围的实质变更另修revision并具体说明，不把合理实现选择变成重复请求用户许可。
