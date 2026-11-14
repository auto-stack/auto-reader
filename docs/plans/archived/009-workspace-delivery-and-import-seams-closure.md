---
plan_id: READER-009
status: archived
feature_name: 书库交付验收与文件导入接缝收口
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-07
plan_revision: 3
current_step: 3
total_steps: 8
base_branch: main
base_commit: 3bd4b420317194975b81837a4740bab77abe0345
depends_on: [READER-008, PLAN-988, auto-ui/PLAN-068]
supersedes_spec_components: [docs/specs/reader/library-workspace.md, docs/specs/reader/readest-interface-parity.md, docs/specs/reader/standalone-reading.md]
new_spec_components: []
touched_goals: []
---

# READER-009：书库交付验收与文件导入接缝收口

## 0. 变更摘要

承接008已经落地的书库/工作区，完成真实多文件导入、二进制传输及双端全量验收。008归档存在不等于原合同全门通过；本计划不降低008标准，也不重复实现已交付功能。 当前executing/r3、2/8；T02及后续验收执行中，新增原生宿主前置由auto-ui/PLAN-068承接。本期是[Readest里程碑路线](../roadmap-v0.6.md)中的一个工作包，不单独宣称大多数能力/界面已覆盖。

**r4（2026-11-14，用户裁定"收缩关闭线"）**：009完成定义收缩为库/存储接缝面全绿；打磨级红叶（dark视觉矩阵/W-08输入域/S11投影/epub CDP门等42叶）显式re-parent至归属计划作为各自关闭条件（§12移交表=登记处）；建立模块化门（library-data/library-ui/visual-matrix，§12），后续计划按模块跑门不再默认全manifest。cold-load维持round27-①A裁定语义（预算不修，红叶随框架perf交付消费重测）。剩余唯一009自主工作=W-10四数据腿+S08 light视觉轮。详见§12。

## 1. 目标

将008的原生多选、EPUB web字节与封面文件选择链、W-01～12完整双端任务和独立复审闭合；把实际成绩与未完成项准确写回当前Spec及路线。

非目标：不增加高级书架/更多格式/排版/同步，不整仓优化语言或UI，不把未测问题一概归为环境或框架。

## 2. 架构方案

主导仓auto-reader；实现/内检/顺序复审使用 D:/autostack/.wt/reader-009/auto-reader，分支 codex/reader-009-dev，共用唯一权威工作树。计划簿记留主检出。按当前work技能保持主干零WIP代码；不在OS apps子模块开发。一app一写入者，先交接再写；当前未跟踪a2r assembly是既有材料，不接管。

用户真实选择 → 授权文件/字节句柄 → 本仓file_host平台适配 → catalog/import既有逐书事务 → 受管原件/封面 → 书卡与逐书结果。JS/TS只作浏览器文件及传输适配，业务与持久化仍归.at；不把File.name当路径、不把任意二进制转UTF-8文本。

UI拥有宿主/原生输入/布局/生命周期，语言/HTTP/字节等能力按实际复现定责；009产品改动归Reader。用户于2026-11-06先授权auto-lang/auto-ui独立工作树内最小多选/字节前置，PLAN-988已交付；随后明确授权另建框架前置计划，定位并完成原生路由状态、结果显示和系统无障碍的最小修复，经独立复审交付后继续009。新前置由auto-ui/PLAN-068主导，auto-lang仅确有必要时涉及独立工作树；009本仓消费精确pin，原验收标准不变。其余仓范围不变。跨仓环境覆盖→兄弟检出→主检出，不建junction/symlink。OS装配另做精确pin交付。

## 3. 技术栈

.at业务、AutoUI双profile、既有VM HTTP/受管资产/JSON持久化、doc-surface与固定引擎桥；平台JS/TS只在既有端口/引擎适配边界。沿官方vendor/themes与宿主family+mode，正文偏好与壳主题分层，不手改生成Rust/Vue或主题快照。非框架改动不跑auto-lang cargo/docs_gen。

## 4. 需求分析与背景调查

2026-11-06 r3续行授权：用户选择“授权最小原生宿主修复并继续”，新增auto-ui/PLAN-068原生路由异步状态/结果投影/系统无障碍前置（仅必要时改auto-lang）；独立复审交付后继续本计划。r3只改授权范围/前置与依赖入口，保留已完成T00/T01及实际导入/千条/批注证据，全部AC/C/W标准与8个任务分母不变。

2026-11-06续行授权：用户先选择“按计划009完成收尾”，继而选择“授权最小跨仓修复并继续”。r2仅调整实施位与已授权框架前置依赖PLAN-988；目标、AC-01～08、W-01～12、30MiB/8MiB边界、全量两端与独立复审不变。r1“只规划”叙述为历史，当前进入执行。前置未交付不推进T-02依赖实现。

2026-11-05用户授权：008几乎做完，规划后续几个计划；延续复刻Readest大多数能力和界面目标。本轮可写计划/目标设计/路线/导航及本地文档提交，不启动应用/实现/新代理/chat，不虚构预算、模型角色或实施授权。

起草base=3bd4b420317194975b81837a4740bab77abe0345，当前main；代码/Specs为起草观察，实施时重新冻结交付cohort。008位于[归档](archived/008-readest-workspace-and-library-parity.md)，但同会话review、未完整双端门、原生多选/二进制通道等仍有缺口。后续是否就绪看实际验收及精确交付，不按archive/计数判定。当前[书库Spec](../specs/reader/library-workspace.md)和[界面Spec](../specs/reader/readest-interface-parity.md)含delivered+pending口径，009负责据实校正；本轮不改canonical Spec。

008归档头部archived/9-of-12；T-10明确同会话自审，非独立角色；聚合门21 PASS+1 GAP、9个not_run、exit3。后补W-12仅API变异5/5，不能覆盖其全部原必需腿。W-04仅22/1000经HTTP、累计137本，212ms是22条catalog，不是1000条成功证据。file_host.ts实际逐文件fatal UTF-8解码，异常后写空text；VM facade返回[]，真实dialog_open目前为单文件。上述均为静态/回执观察，本轮未重跑。

Readest参考固定v0.12.16@3cc39ad7，见[代码地图](../research/readest/code-map.md)、[矩阵](../research/readest/capability-matrix.md)与[UI研究](../research/readest/ui-study.md)；是固定版本证据，不宣称最新。研究检出D:/autostack/readest只读；原始006工件已清理。执行参考先证独立未登录、真实profile/cookies零接触，沿008 v4隔离与断网，不运行用户云会话。

| 真实起草源 | SHA256 |
|---|---|
| src/front/file_host.ts | 0688f3f4ffb42f5e28535768693d5d0d932091394c7409e7ee023814271349ee |
| src/front/ports/file_host.vm.at | cb97e98729af247c7a7c95b6ca2a6b6700fd092afd6ab3ef5c332cc1d5874f6a |
| tests/product/verify_readest_workspace.py | 3affb00e81f65d1786c3ca03567ef43c7272f78b18f2c81ff7afd4ee62ad0466 |
| docs/specs/reader/library-workspace.md | 0511947d15008c8a3b4491f93b516ab2295bda6741434de664ee3701c1861753 |

## 5. 详细设计

1. T-00先与008最后写入者交接，逐项重建W-01～12×vue/vm的参考/UI/数据/负控证据；绑定具体提交，不能写HEAD冒充不可变版本。已关闭项复核后复用，未关闭项才修复；008仍在推进时不争抢同一app写入。若008后来全部闭合且无新增缺口，009进入needs_replan核实必要性，不能空跑宣布一份新交付。
2. T-01端到端核实公开多选接口、浏览器二进制/授权、File.read_bytes/write_bytes与HTTP映射；单文件对话框不能算多选。先比较现有字节/分块/受管临时句柄机制，明确实际owner和最小前置；本轮不在UI/语言仓代取号或改代码。必要前置未交付时相关实现/验收保持blocked。
3. 合法UTF-8文本和任意合法EPUB/PNG/JPEG/WebP字节分别传输并以独立hash核对；空文本、解码失败、取消、坏EPUB、超额不是同一结果。保原有30MiB出版物、8MiB用户封面边界，传输膨胀/分块/队列限额在T-01冻结，不降低既有支持范围。每书成功/重复/失败/取消可追踪，失败不落假书。
4. 真正建立1000条合法隔离metadata/书籍索引样本：生成器可直接构造有效隔离夹具，避免把测试装载成本等同产品导入能力；查询/自然序/过滤结果有全库独立oracle，UI显示数量及分页正确。另测真实小批导入时延并按复现定责，不把22条结果外推至1000条，也不把原始日志中5828s/22的吞吐表述照抄为已校准指标。
5. 完成S01～S12/窄屏参考与Reader双端任务、W-07编辑删除回访/再选择、W-08键盘IME系统无障碍、W-09宿主题、W-11视觉和W-12完整聚合。沿008既定±10%区域判据；新环境仍不可用就记录具体阻塞，不以同会话自审替代独立复审。Readest参考隔离必须先验证未登录/真实profile零读写，使用008 v4与断网策略；不得再读取用户cookies或同步其云书。

共同约束：book_id/source_hash、受管原件与annotation_id保持；坏文件/未知版本/写失败要具名并保原件/备份，不空数组回落。写协议按已证明能力，不冒充断电原子性。发布/数据机制不确定先做T-00/01有界核查和决策，再实施；不能为过门降阈值、删必需case或将具名GAP计PASS。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | modify | docs/specs/reader/library-workspace.md | 文本字节/原生单选局限 → 真多选与受管字节传输、逐书错误/取消边界 | 使功能/数据与证据一致 | AC-02/05 |
| SD-02 | modify | docs/specs/reader/readest-interface-parity.md | delivered含pending → 参考状态与双端逐腿实证、千条规模和剩余边界 | 使功能/数据与证据一致 | AC-03/04/06 |
| SD-03 | modify | docs/specs/reader/standalone-reading.md | 历史门/同会话回执 → 当前cohort完整新旧门与独立review事实 | 使功能/数据与证据一致 | AC-04～06 |

所有新增Spec/模块/测试路径为提案，T-01冻结并在work沉淀；本轮不写canonical Spec/旧ledger/生成index。设计导航见[后继批次设计](../design/04-readest-follow-on-program.md)，新增功能仅按本期RDT子范围更新矩阵，不把部分包装成整行完整。

## 6. 测试设计

现有 python tests/product/verify_readest_workspace.py --profile vue|vm --auto-bin <固定auto> --out-dir <隔离>，保留W-01～12语义并补齐真实UI腿；T-03使完整集可运行。不得删not_run或把一条数据PASS当整个W根已完成。

| Case ID | owner_stage / AC | 输入、操作与实际路径 | 可观察oracle/关闭条件 |
|---|---|---|---|
| C-01 | work；AC-02/05 | 真多选与字节身份：TXT/MD/EPUB混合批、含重复/坏字节/取消；封面选择 | 浏览器与原生真实picker→逐书受管hash/格式和返回值一致；禁止路径/HTTP预写代替选择 |
| C-02 | work；AC-03 | 千条查询及性能：1000合法索引/metadata，含同名/中文/自然数/组合过滤 | 全库book_id与稳定次序/总数一致；T-01冻结延迟预算，记录实际规模/冷热/机器，不用22样本顶替 |
| C-03 | work；AC-04 | 工作区完整交互：S01～S12宽窄/明暗、编辑删除回访、保存后再选择 | 两端真UI结果+数据冷读回+视觉/几何逐项；IME/焦点/宿主族和无障碍直接证据 |
| C-04 | work；AC-05/06 | 失败、隔离与证据门：传输中断/坏数据/占口/缺case/错cohort/变异→还原 | 原文件/catalog/注释hash保持；门必须真实非零→合法绿；Readest真实profile不接触 |

实际生产者/消费者即第2节流向，work阶段的T-00/01记录接口/版本/支持与拒绝边界，T-02注册永久case及自制/可再分发语料。每case覆盖本表声明的所有腿；根ID有一条PASS不代表其他腿已关闭。UI必须真实输入→产品动作→独立API/文件读回，不能预写/直接JS设Range冒充选择或保存。两profile分别真实产品窗/页面，独立Rust实验窗不作替代。

必需case缺失/重复/零选择/GAP/not_run/环境失败非零，全体真实PASS才exit0；对照任务/截图/几何/数据分账。工件使用自有隔离目录/自有进程，内容hash/命令/预期实际/退出码可追溯，清理前保耐久摘要，旧已删材料不当新证据。实际破坏性变异只进隔离数据，证明红→还原绿，不只测试mock或静态文字。

实施者内检后，同clone暂停写入，由独立上下文final reviewer复演全部四组核心case中的高风险实际UI、冷读回、反例及视觉对照，绑定精确source/tool/engine/参考身份。用户未指定角色/模型，本轮不派代理；同会话自审不能记为独立终审。前置尚未通过时可以继续只读准备，不能抢写同一app或推进依赖实现。

## 7. 验收标准

| ID | owner_stage | 可观察标准与验证 |
|---|---|---|
| AC-01 | work | W-01～12逐腿事实/owner/提交与可执行命令明确；必要前置已核，不从归档推全PASS；验证见C-01～04及T-00～05 |
| AC-02 | work | 两端真实多选、EPUB与封面字节授权/传输保真、逐书取消/重复/失败与冷读回成立；验证见C-01～04及T-00～05 |
| AC-03 | work | 1000条全库检索/排序/过滤/分页独立oracle及冻结预算通过；真实导入时延分账；验证见C-01～04及T-00～05 |
| AC-04 | work | 参考全状态与新旧工作区两端视觉/真实输入、IME/无障碍/宿主题均有直接证据；验证见C-01～04及T-00～05 |
| AC-05 | work | 字节/坏数据/取消/写失败/隔离与完整聚合负控有区分力，恢复合法对照全绿；验证见C-01～04及T-00～05 |
| AC-06 | work | Spec delivered/pending按实际证据校正；008全部原标准不降低，必需集完整全PASS/exit0才宣称收口；验证见C-01～04及T-00～05 |
| AC-07 | review | 独立上下文按第6节复演，绑定精确revision/commit/cohort，AC-01～06全部通过才reviewed；否则needs_fix/needs_replan/具体阻塞 |
| AC-08 | merge | 独立review pass后精确主干交付/canonical/导航/归档/计数、耐久回执与自有清理闭合，不碰其他WIP或OS pin |

本期RDT子范围见[批次设计映射表](../design/04-readest-follow-on-program.md)；T-00逐行补参考状态、已到/未到与可查证据。服务/平台/未实现高级项不得悄自排除分母；不预报覆盖率。

## 8. 执行步骤

当前T00/T01已闭合，T02部分实现与双端实证已完成，T03～05仍有待验收项，终审/交付未开始。先完成已授权auto-ui/PLAN-068前置与009集成，再续各未闭合腿；不重做无影响已验证单元，不降低分母。work按第2节核权威树/WIP/HEAD；当前scope决策已给，无重复待批。

| ID | owner_stage | 依赖 | 真实改面/动作 | 关闭验证与预期 | AC |
|---|---|---|---|---|---|
| T-00 [x] | work | 008原写入者交接 | 交接与差距冻结：核归档/Spec/真实门与不可变提交，输出W-01～12逐腿表及实际owner | 静态/整链决策摘要及参考状态表可复查，未验证保持具名 | AC-01 |
| T-01 [x] | work | T-00 | 多选/字节全链核查：核file_host/ports、catalog、HTTP与语言/宿主公开接口；冻结支持/限额和必要owner前置 | 协议/合法坏样例/限额与owner前置有实证，未知机制不先持久化 | AC-01/02 |
| T-02 [x] | work | T-01且必要前置交付（988已交付；UI068待交付） | 补齐导入接缝：修file_host.ts、ports/file_host.*.at及catalog/api/db必要改面；正常/失败传输保真 | 本步相关数据/协议与合法拒绝对照通过；后续UI腿不提前标PASS | AC-02 |
| T-03 | work | T-02 | 完整工作区验收入口：补tests/product/verify_readest_workspace.py真实双profile、UI/数据全部必需腿及参考索引 | 本步相关用户任务真实UI腿通过；数据oracle只是独立读回 | AC-03/04 |
| T-04 | work | T-03 | 千条与恢复反例：建立可再生成1000条夹具/查询oracle，小批导入分测；取消/拒写/损坏恢复和完整W-12 | 本步相关合法/失败/恢复逐腿成立，保身份与原文件 | AC-03/05 |
| T-05 | work | T-04 | 双端复演及沉淀：完整W-01～12、新旧阅读/主题受影响门、真实红→还原绿；写Spec/矩阵/导航证据 | C-01～04及冻结旧门双端完整全PASS，反例真红→还原绿 | AC-02～06 |
| T-06 | review | T-05 | 独立上下文同clone复演第6节，核Spec/范围/证据与视觉业务 | AC-01～06全PASS，精确reviewed_commit/revision；不得只写HEAD或同会话pass | AC-07 |
| T-07 | merge | T-06 pass | 精确落地/canonical核验、归档导航/8-of-8与耐久摘要、自有scope清理 | 实际交付回执/归档一致，不动008旧历史标准、他人WIP或OS gitlink | AC-08 |

## 9. 复审记录

2026-11-06：stage:new | READER-009 r2 | outcome:pass | changed: §2/§4、PLAN-988依赖 | next: PLAN-988 work，然后009 T-01冻结/闭合。用户已批准最小跨仓前置，无待答授权；T-00既有交接证据保留，T-01动态字节红/读回控制绿不当产品验收通过。

- stage: goal | plan_id: READER-009 | plan_revision: r2 | round: 2 | from: new | to: work | status: executing | outcome: pass | worktree: pending creation | commit: 2ee95c7 | next: PLAN-988 work T-00。

2026-11-05：stage: new；READER-009 r1；outcome: pass（草案可交接，T-00先核008最新交接；本轮未执行）；next: work T-00（另行启动后）。

新建T-00～07、AC-01～08、C-01～04及上述SD增量。当前0/8，无新实现/应用运行/截图/测试成绩。该记录是草案交接，不是独立实施复审，也不代表008原欠项已经关闭。

起草自检：本批12份Reader文档166个本地链接有效；四份计划0～10节、各8任务/8AC/4组用例完整，009～012唯一、下一号013；引用源hash与既有Spec路径已核，本轮改动范围的两仓diff --check通过。只说明合同结构/引用可交接，不是产品门已通过。

- stage:goal | plan_id:READER-009 | plan_revision:r3 | round:7 | from:work | to:work | status:executing | outcome:waiting | worktree:D:/autostack/.wt/reader-009/auto-reader（595eb627 clean）；前置D:/autostack/.wt/ui-068/auto-ui（ca4c8acd clean） | commit:595eb627e55226adcb3e4ac3404e403cff358191 | next:user取消08真实picker→068 work。上一四文件/解锁请求均已答；本轮正文卸载真实像素已绿、正常q退出/端口可重绑已证，新增封顶结果外壳被长书目挤成零高的实际红绿（最终3结果case+4原布局控制全部通过），新精确tool已构建并备09启动脚本。068系统树/consumer与完整NVM门仍pending，未进终审；0092/8及原双端48状态/完整验收标准不变。新待答仅08取消输入，工具cached app state失败且焦点未确认，不盲输。连续等待轮计数1；host goal仍active，未complete/paused/blocked。全部hash/源/二进制及剩余项见068共享Plan末尾。

- stage:goal | plan_id:READER-009 | plan_revision:r3 | round:8 | from:work | to:work | status:executing | outcome:waiting | worktree:D:/autostack/.wt/reader-009/auto-reader；前置D:/autostack/.wt/ui-068/auto-ui | commit:595eb627e55226adcb3e4ac3404e403cff358191 / UI ca4c8acd6bee902b050e863e926d160826d535b0 | next:user取消08真实picker→068 work。上一goal turn分类为progress（实际提交封顶外壳修复、新工具构建及原红转绿），本轮为verified wait：重新读取两Plan的§9/10，未收到取消答复；只读核CLI3660/UI20528/exec24540的完整路径/创建时间与既有记录相符，管理exec55280空stdin轮询5s返回同一running session、无退出输出。没有重启、输入窗口或重复产品测试；UI权威树clean。相同手动取消阻挡连续等待计数2，尚未达到host blocked阈值，goal保持active、0092/8及0683/8不变。

- stage:goal | plan_id:READER-009 | plan_revision:r3 | round:9 | from:work | to:user | status:executing | outcome:blocked | worktree:D:/autostack/.wt/reader-009/auto-reader；前置D:/autostack/.wt/ui-068/auto-ui | commit:595eb627e55226adcb3e4ac3404e403cff358191 / UI ca4c8acd6bee902b050e863e926d160826d535b0 | next:user取消当前08“打开”框并回复后恢复goal。上一turn为verified wait；本轮再次读取两Plan，当前无取消答复，exec55280空stdin轮询5s仍返回同一running session；CLI3660/UI20528/exec24540路径/创建时间未变。新Sky窗口清单/真实截图及AX共同确认窗口26412464的“打开”框仍在，未对菜单/文件名/其它窗口发输入。取消同一阻挡已连续三轮，达到host blocked审计阈值；实现、新工具与09脚本均已完成当前独立可执行单元，真实consumer/系统树腿需实际输入，依赖它们的终审/merge不得抢跑。保留进程/窗口/全部证据，0092/8、0683/8和全目标不变；将host goal标blocked而非complete或paused。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 13 | from: merge | to: work | status: executing（前置068已交付归档） | outcome: pass | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean）；本组auto-ui兄弟检出已更新02316271→0b3ee62d（clean） | commit: 595eb627e55226adcb3e4ac3404e403cff358191 | next: 009自身work续T02～05。本轮完成068 T06/T07 merge：master ff-only落地0b3ee62d（range-diff记录11提交等价+2冲突重写偏差：PLAN-060已把split_scroll_visual_classes移至ui/view.rs且无封顶修复，冲突解决把最终封顶语义落至view.rs:5547-5596）；成对交付auto-lang 37350656→92bbf298（master代码需current_spec等新API）；刷新冻结并集+r748布局=76/76 PASS全exit0（delivery-*.log）；canonical四Spec落地hash记录；归档8/8至archived/（cbeb65c5+cleaned提交）；wt-guard五树clean后删组目录/分支/scope，registry改deleted_at_merge；交接plan-009/t02/ui-068-handoff/（reader-ui-tool-0b3ee62d.exe=18194b40交付源构建、reader-p068-ui.exe=6ce87feb行为cohort、lock f8e51e1c）。068 archived 8/8；009仍2/8，自本轮起恢复自身实施。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 14 | from: work | to: user | status: executing（T-02收口中） | outcome: waiting | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean） | commit: 595eb627e55226adcb3e4ac3404e403cff358191 | next: user在封面图片选择框选native-ui-05/fixtures/替换封面.png并回报→work完成T-02收口（受管封面+catalog指向+冷读回+像素），随后续T-03～05。本轮以交付对（auto-ui 0b3ee62d+验证cohort工具6ce87feb）新建native-ui-05：导入picker取消腿与封面picker取消腿均三通道绿（009自有证据），详情页原生首次完整渲染实证，数据/原件/catalog全程未变，q exit0。封面替换选择因OS对话框无法自动选文件（无ValuePattern）待用户一次手选；等待轮计数1。


### 2026-11-07 消费交付pin恢复T-02：native-ui-05双取消腿与详情页原生实证（封面替换选择待用户）

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial/waiting-input | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean） | code_commit: 595eb627e55226adcb3e4ac3404e403cff358191（无新代码） | current_step: 2/8 | next: 用户在封面选择框选替换封面.png后executor续T-02收口。
- **新隔离会话native-ui-05**（009自有scope，脚本t02/native-ui-05.py+stop哨兵）：数据沿009/t02/vm-ui-04（3本，managed==original逐本断言）+fixtures本地化自vue-ui-01；端口34021-23独占预检；**消费交付对**：本组auto-ui=0b3ee62d、lang=37350656、工具=handoff/reader-p068-ui.exe（6ce87feb行为验证cohort，hash断言）；CLI24260/UI47112窗口。初始库基线三通道正常（46元素grid、view_mode=prefs持久grid、状态通道同步）。
- **导入picker取消腿（本plan自有证据，自服务）**：MCP press .PickFiles→真实OS“打开”框（UIA #32770）→NativeWindowHandle BM_CLICK取消（OS对话框无ValuePattern/InvokePattern，先前已证）→“已取消文件选择”在渲染树+**UIA系统树元素9**+真实像素（after-cancel.png sha256=441a5abb...）三通道可见；书卡列表完好。
- **封面流取消腿**：reading页←返回（.Back→/book/{id}）进**详情页**（原生首次实测完整渲染：封面图/替换封面/移除封面/标签/分组/继续阅读/移除本书可恢复，UIA 25元素）→.PickCover→真实图片选择框→BM_CLICK取消→“**已取消图片选择**”（op_result）在像素（after-cover-cancel.png sha256=2cf40369...）+UIA元素5+渲染树可见；covers/仍仅原74字节提取封面（0456f14f...），cover_path空，catalog字节不变（d5a41cb3...），library.json仅路径本地化差异、3本managed==original保持。
- **q正常退出exit0/0.32s**（normal-exit.json），进程消失、34021-23无监听。工具消费注记：18194b40（0b3ee62d源新构建）已交接但未经运行时验证，本会话按已验证cohort 6ce87feb执行；T-05前若需绑最终cohort再以0b3ee62d源重建并验证。
- **剩余T-02具名腿（唯一待用户输入）**：原生封面**替换选择**（.PickCover真实选替换封面.png→受管封面写入+catalog指向+字节冷读回+像素显示）。OS对话框无法自动选文件（无ValuePattern，t05已证），须用户手选一次；其余导入接缝（多选/逐书结果/取消×2/路径导入/坏例拒收/批注/正文/系统树）已双端或原生实证。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 15 | from: user | to: user | status: executing（T-02收口中，同一输入第2等待轮） | outcome: waiting | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean） | commit: 595eb627e55226adcb3e4ac3404e403cff358191 | next: user在已弹出的封面图片选择框（native-ui-06，UI进程16264）选fixtures/替换封面.png点“打开”并回报→work三通道验证收口T-02。本轮按指示重开选择框：新隔离会话native-ui-06（数据沿native-ui-05，首启因旧_fixtures本地化 lineage断言失败已修正重试），导航library→阅读→详情→.PickCover→**OS图片选择框保持打开**（ AskUser两次未获答复，为不破坏可能进行中的手选，未取消，桌面留框）；会话稳定（CLI4476/UI16264 Responding=True，MCP可读）。等待轮计数2；未发任何对话框输入。session.json: pins同round14（ui 0b3ee62d/tool 6ce87feb），initial_data_sha256记录。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 16 | from: user | to: work | status: executing（3/8） | outcome: pass | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean） | commit: 595eb627e55226adcb3e4ac3404e403cff358191 | next: work T-03完整工作区验收入口（W-01～12真实双profile全腿）。用户“已选PNG”解除round15待答；封面替换五重oracle全绿（真实POST/受管字节相等/catalog指向+source=user/封面已更新/冷启动显示+像素红条带），T-02 [x] 3/8。等待计数清零，无待答。


### 2026-11-07 T-02收口：封面替换全oracle链（native-ui-06/07），import接缝完成3/8

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: pass（T-02单元） | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean） | code_commit: 595eb627e55226adcb3e4ac3404e403cff358191（无新代码） | task_ids: T-02 [x]，3/8 | next: T-03完整工作区验收入口。
- 用户在native-ui-06弹出框真实选**替换封面.png**点“打开”（round15待答解除，等待计数清零）。全oracle链绿：①PickCover续体真实`POST /api/library/catalog/cover`（op=set带所选路径）→200 ok（app.log req-247）；②**受管封面**`covers/{book_id}-{18e59da5-...}.png`125字节SHA256=32b2b3f1...与所选fixture**逐字节相等**；③catalog cover指向新受管路径、cover_source=user，旧74字节提取封面按合同在catalog提交后清理；④渲染树“封面已更新”（native-ui-06；其窗口surface随后失活，q exit0/0.33s——干净退出对窗口状态鲁棒）。⑤**冷启动显示**（native-ui-07，数据沿06）：详情页从持久catalog显示新封面（红条带，替换前为蓝条带），移除封面按钮仅cover_uri非空渲染，UIA含替换/移除按钮；像素after-cover-replace-cold.png sha256=6d0b9ef3...；session.json记录pins（ui 0b3ee62d/tool 6ce87feb）与初始catalog ecd39f57。q exit0，进程/端口冷。两个lineage脚本错误（06首启fixtures本地化、07首启误沿05）均被断言拦下并修正重试，未污染数据。
- **T-02收口总结**（接缝全腿双端/原生实证）：后端30/30×两服务（2e8014c）；Vue多选/封面/拒收/冷读（058856a cohort）；原生3本导入（vm-ui-04）、4本3重复+1坏（06/10）、路径导入、导入picker取消+封面picker取消（native-ui-05）、**封面替换选择全链（本轮）**、正文/批注保存编辑回访（068 session 03-06）、请求体wire、路由/结果/系统树封顶修复（068 T01-T04交付）。AC-02的接缝面闭合；T-03起进入完整工作区验收（W-01～12全腿）。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 17 | from: work | to: work | status: executing（3/8，T-03进行中） | outcome: pass | worktree: D:/autostack/.wt/reader-009/auto-reader | commit: 2336d6e06aaad3c8672bc46deae7027aa3981e05 | next: work续T-03单元2（cached-view/bulk/transport/annotation四门接线→UI叶MCP编排→vue profile）。本轮接入永久门生产者机制并实跑两门：清单20+1GAP+126not_run → **32 PASS/114 not_run/0 GAP**；真实1000件oracle叶开始经冻结gate生产。无待答。


### 2026-11-07 T-03单元1：永久门叶生产者机制接入（view-pipeline+read-contract），清单32 PASS/114 not_run

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03进行中） | code_commit: **2336d6e06aaad3c8672bc46deae7027aa3981e05**（权威树，2文件） | current_step: 3/8 | next: 续接cached-view/bulk/transport/annotation四门，然后app-session UI叶（MCP驱动）与vue profile。
- **基线**（ws-vm-baseline-01，改造前）：147叶=20 PASS+1 GAP+126 not_run；finding暴露W-02.epub-bytes-gap未声明（清单实际为legacy-text-epub-refused）。**机制**（2336d6e0）：verify_readest_workspace新增`--toolchain-root`（默认009 pin）与GATE_PRODUCERS——冻结gate以子进程独立执行（自带服务/夹具/finally清理、<out>/gates/<name>/），按显式映射表回填必需叶（每表项注明gate侧真实断言）；gate缺case/非PASS/超时→映射叶FAIL；gate级状态入results.json `gates` meta（不进RECORDS，RECORDS只承载声明叶）；unmapped cases如实列出（后续接线清单）。W-02旧GAP叶改为声明的`W-02.legacy-text-epub-refused`：文本通道具名拒绝EPUB=正确边界行为PASS，真实EPUB字节通道由binary-transport-suite叶承载（988/068交付后旧GAP框架过时）。verify_library_view_pipeline补`--server`参数（双profile就绪，rust待后续实测）。
- **验证**（ws-vm-baseline-02）：view-pipeline exit0/15 cases/60.1s→W-04 natural-title±desc/added±desc/recent±desc/query-full-oracle(4case)/stable-same-title/no-match(2case)/combined-filter共**10叶PASS**；read-contract exit0/26 cases/15.0s→W-04.valid-1000-fixture PASS（actual-1000-index+3章冷读回4case）。清单**32 PASS+114 not_run，0 GAP/0 FAIL/0 undeclared**；两lineage（本轮无会话）。真实oracle：1000件夹具+生产libview纯函数实际服务内执行，ordered book_id全序列与独立oracle逐一相等。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 18 | from: work | to: work | status: executing（3/8，T-03进行中） | outcome: pass | worktree: D:/autostack/.wt/reader-009/auto-reader | commit: 6fa573b89068cf279f267fdaf9e733aa1f689ef5 | next: work续T-03单元3（vm MCP驱动的UI叶编排）。本轮五门全接线实跑exit0，40 PASS/106 not_run/0 GAP；冻结数据oracle族已全部经真实生产者回填。无待答。


### 2026-11-07 T-03单元2：五门全接线实跑，清单40 PASS/106 not_run（6fa573b8）

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03进行中） | code_commit: **6fa573b89068cf279f267fdaf9e733aa1f689ef5** | current_step: 3/8 | next: UI叶编排（vm MCP驱动）→vue profile→W-01参考索引。
- 新增三门接线（解析器归一化results/records×dict/list四种形态）：cached-view（47 cases/69.8s，页夹紧page-low/high+page-2..21→page-boundaries；empty-library；坏库/坏目录/缓存缺失/损坏/截断恢复→load-error）；bulk-contract（11 cases/222.1s，status-193→batch-status、tags/groups增删→batch-tag/batch-group、混合缺失/稀疏重复/孤儿/四类坏档恢复→batch-failure-recovery；touch-opened入unmapped清单）；transport（30 cases/15.8s，全30场景→binary-transport-suite整族，0 unmapped）。
- **ws-vm-baseline-03**（全新鲜out-dir）：五门全exit0（82.6s/21.5s/69.8s/222.1s/15.8s）；清单**40 PASS+106 not_run，0 GAP/0 FAIL/0 undeclared**；unmapped清单：read-contract 22（变异/恢复控制→后续W-10/W-02接线）、cached-view 39（scenario-14+page-20+5，对应warm预算UI叶与选择边界）、bulk 1（touch-opened）——均为后续轮次的真实接线清单，非噪音。
- 剩余106 not_run分布：W-11×48（S01~S12视觉4态）、W-04×7（grid/list全库显示、cold/warm×4 UI预算）、W-02×6（真实picker腿）、W-03×6（picker三格式+取消+元数据编辑）、W-05×5、W-06×3（select-filtered-all-pages/batch-cancel/batch-remove-restore）、W-07×5、W-08×6、W-09×4、W-01×3、W-12×10。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 19 | from: work | to: work | status: executing（3/8，T-03进行中） | outcome: needs_fix（真实缺陷转向work修复） | worktree: D:/autostack/.wt/reader-009/auto-reader | commit: d591b348c41e619b0f71a6b1ddc019d198d92437 | next: work修复原生query/排序/过滤视图失效缺陷（输入值→store.query绑定断链）与cold-load超预算，然后重跑W-04 UI门。本轮grid/list全库walk真实闭绿（21页×2模式全oracle对），并发现高严重原生缺陷（查询值不达store，四运行一致；probe-01曾一次性正确=非确定性）。修复轮计数1（对009实施，非终审轮）。


### 2026-11-07 T-03单元3：W-04原生UI门（grid/list walk绿）+真query绑定缺陷发现（d591b348）

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial | code_commit: **d591b348c41e619b0f71a6b1ddc019d198d92437**（新增tests/product/verify_workspace_ui_vm.py + runner接线ui-vm门/profile门控/--ui-tool） | current_step: 3/8 | next: work修复query绑定缺陷后重跑本门。
- **新冻结UI门**（verify_workspace_ui_vm.py）：1000件夹具（workspace_fixture.generate）→真实原生app（MCP驱动）→W-04 UI腿。调试中确立的方法论事实：autoui_exists会命中AURA**源文本**（静态模板），不能当渲染证据——渲染判定一律用snapshot；autoui_find输出为根→匹配祖先链，**匹配节点在最后一个vnode**（首轮取首个=根节点，press落空）；app真实两阶段装载（books GET≈4s→渲染→catalog GET≈2.5-3.5s→偏好/缓存应用→重建“正在加载书库…”→稳定渲染）。
- **实跑结果**（ws-ui-vm-02，6叶）：`grid-full-library` **PASS**（21页walk：每页卡数/页标签x21x48/总匹配1000/题名multiset/首位采样全对，像素9caea134…）；`list-full-library` **PASS**（同法，d5202b80…）；`cold-load-budget` **FAIL（真实预算红）**：load_complete=15.1~17.8s>15s（三次实测，两阶段装载+缓存构建；vue cohort曾11.7s）；`warm-query/sort/filter-budget` **FAIL（真实缺陷红，见下）**。卡片解析器按真实结构实现：`[for: book,`+`.CardClick`块（.OpenDemo为Demo排除），题名=已知题名集合最长命中——对稳定快照自检48/48 multiset相等。
- **发现包（高严重，原生query/排序/过滤视图失效）**：现象=1000件稳定渲染后，autoui_type进搜索框（ActionResult ok、handler=.QueryChanged、输入框显示“中文”）→匹配数40s恒1000、视图不过滤；排序/状态循环press同样无视图变化；分页（不触发重建）正常。prefs落盘`query:""`=store.query**从未收到输入值**（空QueryChanged处理器+值写回缺失；native特有的值绑定断链）。**对照**：probe-01同二进制同夹具曾在0.68s正确过滤到193（状态依赖/非确定性）。后端trace：prefs POST 6986ms（catalog千条全量序列化慢，另记性能观察）。受影响：W-04三个warm预算叶+AC-03查询功能本身；修复路径：查native输入事件→store.query的绑定写回链（对照vue生成物），修后重跑本门。W-04.grid/list两叶已真实闭绿，cold-load超预算为独立性能缺陷（同样需work处置）。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 20 | from: work | to: work | status: executing（3/8，T-03修复轮1） | outcome: partial | worktree: D:/autostack/.wt/reader-009/auto-reader | commit: fe8b3a518f5e1048b08daa00aa7f51c063a0223d（stash@{0}保留镜像尝试） | next: work续typing缺陷专项诊断。本轮warm-sort/filter转绿（W-04现状4绿2红）；typing缺陷重新定性为runtime写路径条件性失效（原源码复现、r14曾工作），修复去向（009内继续 vs 框架plan）下一轮判定。修复轮计数1维持。


### 2026-11-07 T-03修复轮1：warm-sort/filter转绿；query typing缺陷重新定性（fe8b3a51）

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial | code_commit: **fe8b3a518f5e1048b08daa00aa7f51c063a0223d**（gate改进）+ stash@{0} "query mirror WIP"（bookshelf.at镜像字段尝试，**已验证无效故不入树**，保留可恢复） | current_step: 3/8 | next: typing缺陷专项诊断（环境/状态依赖）。
- **修复1（gate）**：稳定信号补目录应用判据（分组chips渲染=catalog应用完成——typed值在catalog覆盖窗口会被持久偏好重置）；press节点选择改从find祖先链尾向根取第一个button/input（条件标签按钮的find匹配落在Text子件上，Text不可按压——**修复后warm-sort 0.86s PASS、warm-filter 0.53s PASS转绿**）。
- **typing缺陷重新定性**（本轮核心工作）：①源码级定位——auto-ui runtime `scan_node_for_inputs`仅注册`self.field`形value绑定（Dot(Ident,field)），嵌套`.store.query`（Dot(Dot,field)）静默不注册→input_state_map无该事件（框架extract缺口，ann/import直field均注册）；②Reader侧镜像字段尝试（.query直绑+handler推送store）**未生效**——MCP type_text→VM页状态写路径对直field也不达（query-probe-02：search与import_path双输入均滞留""）；③**对照实验**：stash还原原源码后双输入**同样失败**（query-probe-03）——排除我的编辑回归；④但round14同pins（595eb627+0b3ee62d+6ce87feb）path-import typing曾真实工作（POST携带typed路径）。结论：**缺陷为环境/状态依赖**（runtime写路径条件性失效），非源码回归；三个根因候选：instance状态写目标解析、MCP派发臂的通道文本未设、加载后状态迁移时序。涉及runtime层（auto-ui已归档域）——修复去向需下一轮判定（009内work继续诊断 vs 框架侧plan）。
- ws-ui-vm-04：cold-load 17.78s>15s FAIL（真实，稳定复现）；grid/list PASS保持；warm-sort/filter PASS（新增2叶绿）。W-04六叶现状：4绿（grid/list/sort/filter）+2红（cold预算、query预算）。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 21 | from: work | to: user | status: executing（3/8，T-03进行中） | outcome: waiting | worktree: D:/autostack/.wt/reader-009/auto-reader | commit: fe8b3a518f5e1048b08daa00aa7f51c063a0223d | next: user裁定typing缺陷修复路由（建议：新开auto-ui小修plan修复VM-mode MCP type_text值写臂；或指定其他处置）→work继续。诊断完结：typing缺陷=runtime域（值写臂静默未执行，四假设排除：时序/缓存/runtime版本/Reader侧绑定），press类不受阻。等待轮计数1。


### 2026-11-07 T-03诊断轮：typing缺陷定性完成——runtime框架域（MCP type_text值写不达VM状态）

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（诊断完成，修复路由待用户） | code_commit: fe8b3a51（无新改动） | current_step: 3/8 | next: 用户裁定框架修复路由后继续。
- **系统诊断**（t02/diag-*、ui-probe-02/snap-stable.txt、nocache-run4、diag-oldui、diag-focus、diag-inspect）：①time-series：3本与1000件两app、t+3/15/30/60s四时点typing共8次全部不达（query恒""）——非时序；②ui-cache删除重跑：不达——非缓存；③runtime对照：AUTO_UI_ROOT指ca4c8acd诊断检出重跑：不达（且tool 6ce87feb内嵌runtime不变——AUTO_UI_ROOT只影响生成源）；④**渲染树实证**：搜索input事件链完整（oninput: .QueryChanged，inspect规范化显示onchange→QueryChanged），dispatch ActionResult ok——但工具日志**无QueryChanged的CALL_HANDLER**、状态恒不变：**type_text的值写（write_state或通道文本）在VM-mode应用上静默未执行**，handler解析成功≠已派发；⑤对照：press类动作（排序/过滤/翻页）同队列真实派发生效——缺陷特定于type_text的值写臂。
- 影响面：W-04.warm-query-budget、W-03元数据编辑UI腿、W-02/03 picker内手输腿（约4-6叶）；其余campaign（press驱动+数据门）不受阻。真实键盘路径有独立通道（channel文本由真实input回调写入），物理键盘未证不可用（Sky外部限制照旧具名）。
- **修复域裁定建议**：缺陷位于auto-ui runtime（VM-mode MCP type_text值写臂）——009仓内无可修面（Reader消费侧已排除镜像/缓存/时序三假设）。先例：988/068均为用户授权的框架前置plan。**需用户裁定**：新开auto-ui小修plan（建议路径）vs 其他处置；009的typing阻塞叶在裁定前保持具名not_run，campaign其余部分继续。
- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 22 | from: work | to: work | status: executing（3/8，T-03修复轮2/068 T08 phase） | outcome: partial | worktree: D:/autostack/.wt/reader-009/auto-reader | commit: 25a80ce6c956579ae340f6aa748e89dcbf43d0d1 | next: work cold-load perf专项（W-04仅剩真实红）→W-04门6/6后继续W-05~12。本轮根因定谳（clear_first双派发+in-flight guard；prefers写park为次要因素）、W-04门5/6绿（新增warm-query）、两实验测量否决已revert。修复轮计数1维持（本轮为其延续单元）。068 T08 phase进行中（runtime侧无改；缺陷定性为gate用法+perf）。


### 2026-11-07 T-03修复轮2（068/T08 phase）：typing根因定谳=clear_first双派发+in-flight guard；W-04门5/6绿（25a80ce6）

- stage: work | plan_id: READER-009（068/T08 phase消费侧） | plan_revision: r3 | outcome: partial | code_commit: **25a80ce6c956579ae340f6aa748e89dcbf43d0d1**（gate：单次派发+walks先行序） | current_step: 3/8 | next: cold-load perf专项（真实红）与W-05~12续。
- **根因定谳**（推翻前轮"runtime值写臂"假设）：autoui_type `clear_first=true`=**clear+type两次op=input派发**；clear段（QueryChanged("")→store prefs写）在prefs POST上park（后端catalog全量序列化7-11s/次）；type派发撞VM**同handler in-flight guard**→日志实证`re-entry ignored (segment in flight)`→**中文值被丢弃**。clear_first=false单派发→0.27-0.31s即应用（matched=193/193）。既有pass旁证：sort/filter的handler参数在段内计算（不依赖输入payload）故一直绿。clear动作（MCP action=clear）对该输入同样静默不达（同写臂）；空text type被工具忽略。
- **068/T08诊断基建**（plan-artifacts/plan-068/auto-ui/重建）：worktree重建于master tip+四sibling兄弟检出（lang92bbf298/down58ea33f6/web bf72baab于原pin；man不在UI workspace依赖内）——round-13清理时删除的兄弟检出导致ui workspace无法resolve（已复原）；instrumented tool（66a2889c，T08DBG trace）证实type值未达VM dispatch但**handler确实parked**——trace推翻"未派发"假设、确立"双派发+guard"真相。
- **实验并否决**（catalog.at/jsonx.at已revert回committed态）：①prefs写splice直通（跳过books_text重序列化）——prefs POST仍14.5s（热点非重序列化而是canonical_ok重建比较×2）；②piecewise逐字canonical校验——读路径恶化（cold-load 40-49s；VM字符级扫描≫memcpy拼接），36门中34过但1000件case 30s超时。两实验均以测量否决，无残留。
- **W-04 UI门终态**（ws-ui-vm-05/07/08，源=committed 595eb627+tool 6ce87feb）：**5/6绿**——grid/list 21页walk全oracle对（77e0f09c/e83f3a89/9caea134/d5202b80）、warm-query 0.27-0.31s（193/193）、warm-sort 0.45-0.65s、warm-filter 0.49-0.53s；**cold-load_budget FAIL（真实性能红）**：15.1-19.8s>15s（边界5s内，随系统负载浮动；两阶段books/catalog GET串行+缓存构建）。修为后项：cold-load perf专项（009 store域）待做；prefs写7-11s（后端catalog全量序列化）为同族性能观察。


## 10. 待澄清事项

当前无待答范围授权。原“置前/选择三本”问题已由用户手工完成并有实际200/3本/完整字节冷读回，不再作为当前待答。先前这些阻挡的r2原文保留于Git及§11历史回执，不能据旧pending再索取相同授权。

2026-11-07 round10：round9的blocked已解除——tasklist核实08会话全部进程（CLI3660/conhost44252/UI20528/exec24540/exec55280）不存在、窗口26412464消失，旧“点取消”问题moot；用户以“继续完成计划009”恢复。同轮以同源冻结pin完成封顶修复真实消费者消费（真实四文件→三通道可见→数据hash不变→q exit0），细节与hash见068共享Plan §9及本Plan§9 round10收据。当前无待答输入或范围授权。

2026-11-07 round15当前唯一待答输入：native-ui-06封面图片选择框已弹出（UI进程16264），请选 D:/autostack/plan-artifacts/plan-009/t02/native-ui-06/fixtures/替换封面.png 并点“打开”；完成即收口T-02。2026-11-07 round13起前置已交付：auto-ui/PLAN-068 archived 8/8，master 0b3ee62d（成对auto-lang 92bbf298）；本组auto-ui检出=0b3ee62d，工具plan-009/t02/ui-068-handoff/reader-ui-tool-0b3ee62d.exe（18194b40）。009续T02～05时原生/系统树相关消费固定用此pin与工具；autoui_state脱同步与关闭端口timeout两项具名观察继续有效（跨通道互证）。参考隔离、IME/系统AX与48状态/完整门仍具名pending。

当前前置（round10前历史，已被上条取代）：auto-ui/PLAN-068（r2，已授权，executing/3-of-8）。原生路由/真实carrier、批注保存与系统编辑落盘已取得限定实证；正文卸载像素已通过，系统树滞后仍未闭。封顶结果外壳的零高根因已定向修复并完成3结果+4旧布局控制，新工具已构建，真实Reader消费仍待。不得把MCP/机制绿冒充真实UI和系统树。当前唯一输入请求是068/08窗口26412464的“打开”框点取消并回复，旧四文件与解锁均已答，不重复索取。其独立交付后本计划消费精确pin，再继续T02～05；参考隔离、原生其它任务、IME/系统AX与48状态/完整门仍具名pending。

原独立Chrome启动曾被自动审批以blocked by policy拒绝，不绕过；已可用IAB继续网页工作。Sky物理输入未达仍须与产品问题分开诊断，不能因此降低原生/IME标准。PLAN-988的第4轮授权及交付已经结束，不是当前权限阻挡。

2026-11-07 round27：round24/26两项待答全部闭合——用户明示两项裁定：**①A**（授权新框架perf计划：VM json.parse/stringify与canonical_ok单parse化，auto-ui/auto-lang域，同068先例；009消费新pin后重测W-04 cold叶；round23实证的VM codegen hazard目录——动态集合二遍迭代空段/if内嵌调用==大文本误判/大串累积跨模块形状敏感——为该计划前置约束，不得在已证hazard区直接单parse化）；**②A**（授权框架/runtime缺陷修复计划，068后续auto-ui域，打包round-19家族：query绑定（scan_node_for_inputs仅注册self.field形value绑定）/typing值写臂（runtime侧root fix；gate侧25a80ce单派发绕行已绿，并存注记）/阅读页route_id丢失→详情不可达（高严重）/合成派发路由域）。后果：W-04 cold红**不修预算**，维持具名真实红至框架perf计划交付+009消费pin重测；W-05/W-03详情腿/W-07详情页UI腿维持阻断至缺陷计划交付+pin消费；等待轮计数清零；009不受阻叶子（W-05 uia_act真实通道接线、W-06+）继续。

## 11. 2026-11-06 续行证据（§9 补充，保持历史不改写）

- stage: work | plan_id: READER-009 | plan_revision: r1 | outcome: blocked | task_ids: T-00 complete; T-01 partial | source: D:/autostack/auto-reader main | code_commit: 64ff06503d359de0b730f4cfbddaf5affe3d0bf8 | next: framework prerequisites / user scope decision。
- 尚未编辑实现或创建开发树；本轮仅只读源核查、隔离探针和共享 Plan 记账。主目录两个未跟踪 assembly.json 原样保留；lang-955 的 Reader 树归其他计划，不接管。后续实现按当前 work 技能使用专属工作树，起草时 main 直写安排不作为绕过现行零 WIP 规则的理由。
- T-00：008 archived 不等于全部通过；旧同会话 review 没有独立终审效力。PLAN-956 的冷启动/页面修复已有精确交付记录，但不自动覆盖导入、IME、视觉或 008 新 UI 验收。本次未重跑产品，未宣称当前新全绿。

| 008 case | 本轮核对后的状态 / 所需证据 |
|---|---|
| W-01 | 008 后补 23 张参考采集在案；后续绑定本 cohort 核验，不能当 Reader UI 证据 |
| W-02 | 未闭：Vue 解码全部文件为 UTF-8；EPUB 后端明确拒绝；VM facade 返回 []，宿主仅单选 |
| W-03 | 历史路径封面/覆盖数据面证据；真实浏览器封面二进制选择和身份仍待补 |
| W-04 | 未闭：22/1000 不是千条通过；须合法 1000 metadata 全库 oracle |
| W-05 | 历史组织关系 UI/数据证据可核对复用；完整冷重启/双端仍需绑定 |
| W-06 | 历史批量操作证据；取消/失败保留/恢复/完整两端作用域仍需覆盖 |
| W-07 | 抽屉/返回证据不足以证明新 UI 编辑删除回访与再次选择全部通过 |
| W-08 | 未闭：MCP 语义树和输入不是系统无障碍/真实 IME 组词证据 |
| W-09 | 宽窄暗色历史截图不足以关闭宿主 family+mode 往返全集 |
| W-10 | 历史 catalog 数据拒绝对照；后续字节传输失败须追加原件保护验证 |
| W-11 | 旧 11/13 判定；S11/S12 Reader 侧仍待补且双端不得省略 |
| W-12 | API 变异 5/5 不是完整双端新旧聚合；永久入口仍有 9 个 not_run |

T-01 源核查：auto-lang `de2b606aed298df0f0b342c72d209af990d6d4e2` 的 `DialogHostProvider` 仅 open/save；auto-ui `22a925c72d7620b929c947ff2bbddead13fda783` 的 `host_adapters/dialog.rs::os_open` 使用 rfd.pick_file，未发现 pick_files 公开链。Reader `file_host.ts` fatal UTF-8 解码失败写空 text；catalog.import_bytes_json 拒绝 EPUB。问题有实际源码依据，不能笼统归因于旧启动回归。

T-01 动态字节探针（仅自有 scratch，无产品/用户数据）：

- 工具：`D:/autostack/auto-man/target/debug/auto.exe` SHA256 `54124fd43afc76f3cf41268a57c6cb3defd6b008433390a5f0992166a12871bd`；UI 工具 SHA256 `580294fa64a1bd83c05e7b19990714b01c87822ec53598c68d9734cfc2261048`，与 956 默认工具收据一致。
- 命令：`auto.exe D:/autostack/plan-artifacts/plan-009/t01/byte-probe.as`；动态 `List<int>.new([])` 逐次 push 0/127/128/255 后 file.write_bytes，exit 1，`RuntimeError("Invalid list ID: 4000001") at line 8`，无输出文件。脚本 SHA256 `fd7725b6a022e266d002f6429c2a44fc343d6b39e9be6d4e0c1011c4111f0f83`。
- 对照命令：`auto.exe D:/autostack/plan-artifacts/plan-009/t01/control.as`；读取同四字节再写回，exit 0、write 返回 0，input/control SHA256 均为 `89273d2f70b93285bb7ddb4bcee86a5347ca7159352e3cbdd20c23e9d1e507d3`。脚本 SHA256 `870f6833dc2f0fa5569e71842e71b4ca4b6e18cf3b403e8f6970e85e324962b1`。
- 结论限于当前安装 VM 的动态 list → native write 边界；文件复制控制成功，不能外推为磁盘权限问题，也不宣称已排除其他可行公共字节 API。默认 Rust 后端支持不替代 VM 必需腿。
- stage: goal | plan_id: READER-009 | plan_revision: r1 | round: 1 | from: work | to: work | status: executing | outcome: blocked | worktree: not created (prerequisite audit only) | commit: 64ff06503d359de0b730f4cfbddaf5affe3d0bf8 | next: user/framework prerequisites。

框架是否已有可用多选/字节接口由T-01实证；目前只确认单选及UTF-8文本面。解锁真实桌面和必要owner前置是验收条件，不是起草阻塞。008的持续收尾与009的实际写入须先交接。

无阻塞规划的用户问题；实施前由上述任务核实。涉及改变目标/降低验收/扩大仓范围的实质变更另修revision并具体说明，不把合理实现选择变成重复请求用户许可。


### 2026-11-06 PLAN-988已交付：009恢复T-01

- stage: work | plan_id: READER-009 | plan_revision: r2 | outcome: prerequisites_delivered | prerequisite: PLAN-988 r1独立R5 PASS、两仓ff-only/canonical/归档与自有清理完成 | language_delivery: 3735065684968aad958140250e763ecea9838aa7 | UI_delivery: 02316271da9b9cd90750ca5a38ed91143f6c4be4 | next: work T-01。988归档D:/autostack/auto-lang/docs/plans/archive/988-reader-file-picker-and-byte-bridge.md为耐久事实来源，原raw已按政策全删，不当新产品验收证据。
- 公开dialog_open_files(filter)->JSON数组字符串/native9942：真实OS picker多选、取消[]；旧host unsupported/无provider报错；VM parented，生成Rust沿已有unparented边界。988真OS两腿多选/取消/owner恢复各已通过，不代替Reader产品按钮链、键盘IME或辅助功能。
- 受测公共字节路径：实际typed整数数组、JSON数字数组、从File.read_bytes来的列表、函数参数返回与纯空值。VM Vec<i32>桥检查成员与整数范围；Rust helper先全量检验成员再创建目标，非法成员保哨兵，0..255全字节一致。无需也不得继续依赖已知不受支持的List<int>.new([])/通用List.clone边界。T-01将用实证支持路径做本产品消费并冻结传输/资源预算，仍保30MiB出版物/8MiB封面。
- 新工具必须在唯一reader-009组从以上固定源构建；只读兄弟auto-man03bb65ef7fb6181caa6a08d9752ac7d57c75516c、auto-down58ea33f699efa5cb1194473a2d45dcec51006842、auto-webbf72baabf28fa865b5a7c680b8a5fa4018a0a63d。CLI包auto，UI包auto-ui-tools/bin auto-ui-tool；显式AUTO_UI_TOOL_BIN/AUTO_LANG_ROOT/AUTO_UI_ROOT与--auto-bin绑定，不用旧已安装工具冒充新能力。构建target位本组或009scope，TEMP/TMP使用scope路径全大写，避免旧HTTP测试夹具将Windows反斜杠路径未转义嵌源时\t成为tab；产品正常路径仍按真实JSON/API转义。
- 988最终有效冻结验证为1390个唯一实际PASS（原并集1373PASS+1环境FAIL保留，完整HTTP50同物理大写TEMP重放PASS，非HTTP1324/metadata16保留），excluded459/not_run0；永久字节50场景真实两端、UI生成1/真picker1/provider6通过。这里只引用框架前置，009当前仍T00完成1/8；W02～12产品/UI/规模/视觉/负控尚未新验，原008目标未完成，不标全绿。
- 授权沿用户先选择按009继续、跨仓最小前置及追加1轮定向修复后merge/009；不重复请求相同权限。原host goal仍blocked且工具不能自行恢复，当前按新用户答复手动串行继续，不伪称host active。009实现/独立复审/交付范围和验收保持，主检出两个旧assembly.json不接管。


### 2026-11-06 T-01消费核查：权威工作树、新工具与流式原件通道

- 权威Reader树D:/autostack/.wt/reader-009/auto-reader、branch codex/reader-009-dev、base a4ddb5a（代码仍64ff06503d359de0b730f4cfbddaf5affe3d0bf8），首次写前已核show-toplevel/branch与clean。同组5只读依赖沿上一交接精确提交；主检出2个旧assembly.json原样保留。共享Plan留main，代码/验证后继只在本树。009 scope原5个旧T01文件逐项hash认领后，已补全局auto-reader/READER-009在途登记；旧ag-examples/009 deleted历史记录不覆盖。
- CLI新build exit0、77秒，auto.exe SHA256 **cb31bc2ad7ad04459b4f1c18332a25746c07ed594c5b29a2749a251f418e040f**；UI-tool build exit0、194秒，auto-ui-tool.exe SHA256 **5f08292833a1266afcb9cf8b937a87f197703ba5d9d9ec1b5938ccee77db23fd**。均在009/t01/toolchain-target/debug，不覆盖已安装工具。两仓tracked source/lock保持clean。
- 原auto-man Cargo.lock与新路径依赖缺ace-semantics-contract，标准--locked诚实exit101。为保持只读，使用本机cargo+nightly1.90.0-nightly(eabb4cd92 2025-07-09)的外置--lockfile-path，RUSTC/RUSTDOC显式仍stable1.98.0(88d9e12ae 2026-08-18)。最初generate-lockfile会额外升级32个registry版本，在消费判定前停止该构建；最终从原lock拷贝、metadata --offline只补**1个本地ace-semantics-contract**、0移除/0registry升级，冻结外置lock SHA256 **9cc9dd7d5521eb15a9c7a967c4d0d6b5b404cf32fb473a3cad4eb283d358778f**，再build --offline --locked通过。UI同样外置原lock最小解析后locked构建。原tracked锁不改，不声称旧已安装binary可用。
- 协议比较：JSON数字数组最坏约4倍，30MiB可超默认10MiB JSON body甚至100MiB配置上限；base64/hex内建decode为UTF-8 lossy字符串，不能用于二进制保真。已有http UploadRequest→upload_receive→upload_commit支持原生流式私有暂存、受控终态、create-only相对目标，避免构造出版物整份VM整数列表。方向选此公开机制，业务/文件名/受管句柄与导入留.at，TS仅真实选择/字节传输适配，不另改框架。
- 实际有界原型位009/t01/upload-probe（非产品实现），新auto service --server vm：全256字节原样落盘SHA256=40aff2e9d2d8922e47afd4648e6967497158785fbd1da870e7110266bf944880；30MiB 31457280 bytes以真实raw HTTP传输，1.703秒，受管暂存SHA256=8460a3ef74fc87a3ad129af4d6807471e84306b2e558eddbc3d3ec5426dc3143，与输入一致。超1字节真实chunked传输413、错content-type415、空输入422各具名且已提交文件hash保持；真实断连接后staging空且无假提交。6组实际PASS/exit0；source_sha与auto_sha见upload-vm-results.json，文件SHA256=ee936c8ae2619d74fba1ce70862ed9295576271940bd4850f23ce59ae35c9f20。不是实际Picker/EPUB业务/UI验收。
- 前置红/正确控制：raw模式仅设置max_file_bytes不拦raw线字节，实际30MiB+1被201接收；源码run_receive的Raw分支使用max_wire_bytes。原红源码另存upload-probe-max-file-only-red.at、原log保留；补**同一数值max_wire_bytes**后完整正反控制通过（未改框架或放宽上限）。multipart后继若使用须同时冻结file与wire开销预算。Rust同源消费者腿正在构建/重放，尚未计通过，T01资源/时延/1000查询预算及最终协议仍pending，current_step保持1/8。
- 参考安全新核：旧008/ref/readest_boot.py实际v4注释承认Known Folder不受APPDATA环境覆盖、auth cookie仍可能被读；黑洞代理只阻止网络，不证明真实profile零读取。该旧脚本不直接启动/复用，不把旧“零接触”表述当新证据。后继须用固定同版本的真实隔离profile/可验证无用户profile读写方式重新核参考；在证明前不运行原生参考，继续独立导入工作。


### 2026-11-06 T-01完成：双端实证与T-02冻结执行合同

- stage: work | plan_id: READER-009 | plan_revision: r2 | outcome: pass（T01机制/预算范围） | tasks: T00/T01 [x],2/8 | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | code_base: a4ddb5a | next: T02。本轮仅生产接口原型和共享Plan；Reader实现未修改，独立产品/UI验收不提前通过。
- 同一final原型源码SHA256=564dd852ab1dfc162a276513bcec724363cdd7b5dc596dbeb311bd5b691e7777，两腿各6组实际PASS：所有256字节、真实30MiB、chunked超1字节413、415错误内容类型、422空文件、断连接无假commit且staging为空。VM30MiB=1.809s，Rust30MiB=2.197s，输入/输出SHA均8460a3ef74fc87a3ad129af4d6807471e84306b2e558eddbc3d3ec5426dc3143。Rust是真正auto service --server rust生成→原样release Cargo→实际HTTP服务，冷准备与传输时延分账；未手改生成Rust。results SHA：vm=400090a06536bf9e186827b56905317b8fd0feebc0a061e8ddd5d0a7138551c7；rust=9c9472368d7e984397fe361a1b71bf550fefcb855b8394a5afa0c4c878dbeb86。
- 原型适配的真实生产分支：无任何API数据类型的scalar-only原型在Rust生成中丢UploadRequest且返回i64，E0061/E0308；原红log与源upload-probe-wire-scalar-api.at保留，不宣称scalar-only支持。final原型复制Reader已存在的**原样Book类型声明**，进入真实Reader相同有模型分支，两端重放通过。未添加产品虚假dummy type、修改框架或修补生成源；T02须在真实Reader api.at同路径验证，不把无模型限制扩展为Reader必要前置。
- metadata全路径依赖核对：CLI与UI的所有source=None package均在reader-009组内，无主检出隐式代码依赖。原外置man最小lock只补本地ace-semantics-contract，不升级registry；build实际target由env指定009scope，生成Rust服务也实际运行该scope/toolchain-target/release可执行文件。Cargo/锁/源/新exe身份沿上文，不混入旧安装binary。

| 冻结项 | 实施协议、资源/关闭oracle |
|---|---|
| 生产者/消费者 | 浏览器真input多选/图片单选→File对象本地短句柄（TS Map）→.at逐文件调用TS纯传输函数→.at begin票据→raw UploadRequest→私有staging→create-only临时文件→.at既有导入或封面事务→真实书卡/逐书结果；VM dialog_open_files→授权路径→同一导入事务，封面用图片单选。不用重复单选/路径预写代替web选择。 |
| 元数据/原件身份 | begin只收name/kind/size的小JSON；服务器校验basename/扩展名、book或cover及整数限额，生成严格UUID票据，文件路径由可信data_dir固定推导，返回句柄不返回用户绝对路径。实际收到size必须与票据一致，UTF-8文本由既有importer验证，EPUB保持原始ZIP字节；File对象传给fetch body，无TextDecoder/base64/hex lossy或整份数字JSON膨胀。 |
| 大小与队列 | book<=31457280 bytes、cover<=8388608 bytes；raw的max_wire_bytes与对应文件上限相等，同时设置max_file_bytes。单个浏览器/本地批次逐文件传输/消费，active=1，不将整批内容载入JS/VM堆；保原生多选整批不静默截断。宿主已有全局active4/queue16、64KiB块、pending2/fs_ops4、总600s/idle60s/lease30s，App不提高硬上限。 |
| 临时状态与取消 | 票据v1 pending→receiving→received→consuming→终态；取消需标记并使迟到commit不可被import消费，清理由private目录严格UUID与状态控制，绝不删除用户原件。输错/超额/坏EPUB/空文件/重复/取消各独立逐书结果；传输中断清staging。已commit未消费票据15min到期清理，异常/未知版本具名保留并报错；server重启按自有目录恢复/回收，写失败保留可恢复材料，导入io_error保留票据重试。 |
| 字节/应用验证 | C01/C04在真实Reader两profile运行；输入File/选中原生路径与managed original/cover用独立SHA256冷读回相等；坏数据/写失败检查已有library/catalog/原件/注释hash保持。原型6组只证明宿主接缝，不计真实EPUB/picker/封面业务通过。 |
| 时延预算 | 本机warm本地传输30MiB<=10s、8MiB<=5s（不含系统picker等待/冷编译）；合法小TXT/MD<=64KiB、EPUB<=512KiB混合3书真实批从选择确认到逐书结果<=30s，分别列出传输与导入时间。1000条合法独立metadata全库首次加载<=15s，warm查询/排序/组合过滤UI事件至最终结果<=3s；单profile每种操作逐项，不以22条或数据API冒充UI。 |
| 千条/分页 | 合法生成1000个索引+有效meta+对应受管文本，独立全库oracle含同名/中文/自然数/组合过滤/稳定tie，逐页48项（最后页余数）与总数精确；选择“当前筛选全部”保持全库语义不局限本页。夹具直接生成与真实3书导入性能分账，不承诺以导入1000本的装载成本衡量界面。 |
| 框架/产品边界 | 本轮只改Reader .at业务/数据/前端与既有TS传输适配和永久验证/Spec；JS不决定book_id、catalog、去重或封面持久化。上述正式预算与真实反例未闭前不能把T02～05标PASS。参考±10%、IME/系统无障碍、宿主题族+mode、S01～12、全双端/旧门保持，不降低AC。 |

- 对负控的区分力已实证：仅max_file_bytes的raw实现超额201（红）→同上限max_wire_bytes后413且原件保持（绿）；整份字节hash控制、合法30MiB控制和断连接控制均有实际文件与HTTP证据。C01～04后续要对产品实现重复相关高风险consumer oracle，非静态计数/文字镜像测试。


### 2026-11-06 T-02实施中：真实Reader VM接口30项通过，Rust/界面仍待闭合

- 权威树/branch仍reader-009/auto-reader / codex/reader-009-dev，base a4ddb5ae8dcc10c2f0d28c752cc91e5758c61608；本轮Reader实现为未提交WIP，未改5个只读依赖或主检出代码。新增uploads.at及永久tests/product/verify_import_transport.py，src/back api/db/library/epub/catalog和front选择端口/书架/详情/libview在原树实施。T02尚未完成，当前仍2/8，不把API数据腿计为真实picker/UI/IME证据。
- .at服务器负责basename/类型/30MiB或8MiB/实际size/SHA校验、UUID票据与初始导入事务；source_name/title_hint在库索引首次提交时写入，EPUB保OPF题名，TXT/MD用所选真实文件stem，不再先提交随机暂存名后补写。路径导入保既有签名并对所有出版物执行30MiB/类型闸。TS只持File短句柄、逐文件raw传输，双端均分开书籍多选和图片单选；原生filter按实际宿主合同使用逗号扩展名，不用Windows式掩码。
- 私有临时协议普通细化：objects/staging文件名带可信创建epoch+UUID，票据含canonical JSON字段和接收摘要。取消tombstone独立于可变状态，迟到收完的字节也不得复活导入；received→consuming仅在摘要/size一致后。明确终态回收、io_error保留可重试，15min陈旧票据和崩溃孤儿回收；未知缓存内容具名保留/报错，实际故障恢复后再通过。阶段30MiB/8MiB/全字节身份等原合同不变。
- 封面改为新一代文件先完整写入并SHA读回，catalog成功提交后才清理旧图；设置/清除的catalog写失败均保原catalog与旧封面。魔数用真实前12字节验证，不将两个无效UTF-8字节当JPEG。libview JSON转义换用多字节安全replace链，防中文所选文件名/书卡丢字；未把这些源改动当界面复演已通过。
- 永久API腿入口：`python tests/product/verify_import_transport.py --auto-bin <009新auto> --server vm|rust --toolchain-root <009/t01/toolchain-target> --out-dir <fresh owned>`。真实生产.at→实际HTTP→独立文件冷读回；注册唯一必需集，缺项/此前失败后的not_run均非零，文件hash/已存catalog及原件保持为oracle，不是文字镜像。runner后补source_before/source_after（源/依赖/工具）漂移检查，不将其未执行的新增检查补写成旧成绩。
- VM最终阶段原子结果vm-api-07：**30/30 PASS、exit0**；3格式真实字节导入/重复/坏UTF8/坏EPUB/6类begin拒绝、实际book/cover超额chunked拒绝、size错配、pending/received/真实inflight取消、取消后生产者仍继续完整发送、真断连接、票据重用/未知/坏版本/同长度字节篡改、过期与丢票据崩溃孤儿、PNG/JPEG/WebP及8MiB边界、坏magic、设置/清除写失败保护和正常清除均有文件与HTTP证据。新孤儿用例实际unknown文件→begin失败并保留→移除隔离故障→真实begin恢复、回收自有陈旧对象/隐藏stage和标记，canonical数据hash保持。结果SHA256=1481c5f99d65433b0b5fd145c49cb17c08bb45362fa3f4ab6caf963b1cef055a；对应back文件清单fingerprint=e6cc120687d9a901672997323f658cd981b1a3055d9bbde7a07086ab22b4a197（back-source-05，直接实际源hash，未用HEAD冒充已提交实现）。
- VM合法30MiB文本完整上传+导入+独立managed冷读回为5.491s、SHA=f70523088c8cf513ff6b708b516b3902ec0e68b08f703825a886d05b1de999e8；8MiB合法PNG（有CRC的未知ancillary chunk，非非法尾部填充）完整封面替换2.230s，低于冻结5s，SHA=99ba2592e43c7a00aa65e96228ac58a9e19aebd3cce15fe9ea539870599f7588。小批真实UI选取时延、1000条与其它profile尚未通过，不外推这些数值。
- 本轮有区分力的原红保留：VM动态路由先注册会吞cancel字面路由（404 invalid_handle）→静态路由先行；原File.read_bytes的len()实测74字节报7，索引/for-in实际值正确，故Caller用最多12次真实迭代，不依赖旧len；原两magic伪JPEG/PNG现在拒绝且旧图保持。未扩大到修通用语言接口。
- Rust源/生成实证：strict完整生产转译最先报read_ticket的try/catch路径无外层return，修正控制流后strict通过；不是修改生成Rust。全部Reader API沿db覆盖合同，未设置AUTO_ALLOW_PARTIAL_DB。现有db扫描不识别pub async fn，改为**实际被API调用、负责pending→receiving原子业务前置的同步db entry**，异步UploadRequest体在.at端口及uploads.receive消费；不是给guard塞未使用dummy函数。新原型没有该db生产形状，故以真实Reader复演为准。
- Rust消费原红还指出File.size/remove_dir_all拼写无当前生成映射、read_bytes为Vec<Value>、delete消费owned String；已在Reader内选择已有fs.file_size、fs.walk隐藏host文件+fs.remove_dir、十进制元素转换及显式保留删除校验路径修正。崩溃回收用命名中的创建时间，避免依赖VM-only mtime/递归删除；只删除UUID目录中明确host文件，遇未知内容保留。具体未通过记录rust-api-01～04各exit1保留；当前同源Rust-api-05正在完整生产生成/编译/HTTP重放，尚未宣称Rust通过。
- 界面端口/逐书结果/取消与图片选择已有源改动，但还未实编/运行；下一步先收Rust接口终态，然后完成双profile编译和真实系统picker→产品动作→独立冷读回。computer-use技能、guidance、confirmations已读并用node_repl @oai/sky初始化/列窗，仅做环境库存；未操作用户现有Readest/浏览器或其它计划窗口，未启动不安全参考。T03/T04/T05与独立T06/T07仍待完成，原008→009整体目标不关闭。


### 2026-11-06 T-02后端单元提交：两种服务真实30/30，进入界面消费

- 实现单元commit **2e8014c3fe8ebfb0885491579a0b9afb1824bae1**（权威reader-009树，7文件：6个back模块含新uploads.at及永久API门）。本单元仅后端/测试；6个front文件仍是同树未提交WIP。T02真实前端编译/picker→产品链未闭，current_step保持2/8，不提前交独立终审/合入。
- `verify_import_transport.py`冻结必需集30项，VM vm-api-07与Rust rust-api-05均**30/30实际PASS、exit0、无not_run**。Rust从真实Reader全模块生成，原样Cargo release编译14.81s后AUTO_SERVICE_READY/HTTP复演；full-db覆盖guard保留且通过，没有partial-db旁路、编辑生成Rust或降阈值。Rust run源前后文件/依赖identity完全相同，提交前逐个读回当前源hash再次匹配；commit2e仅把同一已测源纳入Git，未在通过后改后端。Rust results SHA256=adeab720a0a975b88f9990b3a416029208291ef9cba2b8a18d453efea7d1a4da；code/source_before/source_after/newauto SHA见该原始收据，本Plan保留此映射。
- Rust合法30MiB完整上传+导入+managed字节冷读回 **8.212s**，SHA=f70523088c8cf513ff6b708b516b3902ec0e68b08f703825a886d05b1de999e8；合法8MiB PNG封面完整替换 **2.292s**（<=冻结5s），SHA=99ba2592e43c7a00aa65e96228ac58a9e19aebd3cce15fe9ea539870599f7588。VM同两个完整业务控制、同长度字节篡改与未知版本保留、取消后仍全量发送、陌生stage文件拒删→恢复后孤儿回收、旧cover及catalog写失败保留均已通过。性能只指这些具体输入和服务，不外推1000条/真实UI/完整EPUB30MiB解析能力。
- 生命周期最终细化：digest随received状态同份canonical票据写入；对象和每票据独立stage目录使用创建epoch+UUID命名，可在票据缺失时按15min回收自有孤儿。只用现有公共fs.walk（含隐藏host stage）、fs.remove_dir、fs.file_size；删除前校验直接父目录与host已知命名，未知内容报错保留。无需跨仓新增FS能力，也不依赖未映射的File.size/remove_dir_all或VM-only mtime；不把这些接口无映射宣称已经修复。
- 术语更正：上一条“pending→receiving原子业务前置”的“原子”不准确；该前置为同步校验并写状态，遵循Reader既定单写入者和客户端逐文件编排，不承诺多写入者CAS或断电事务。真正create-only文件发布由既有HTTP宿主提供，取消以独立tombstone防止迟到消费；不提升既有并发/持久化承诺。
- 下一步正在用固定新auto/UI-tool生成Vue项目，再进行两端真实操作；front改动不等于UI已通过。computer-use仍仅初始化/库存，未点击用户窗口。原参考profile隔离约束/全部W01～12、千条全库oracle、IME/无障碍/宿主题和±10%视觉标准保持；008整体目标仍进行中。


### 2026-11-06 T-02前端单元与浏览器真实选择实证（部分，不关闭T02）

- stage: work | plan_id: READER-009 | plan_revision: r2 | outcome: partial | code_commit: **058856a3b70a3c317950da113f005fb0977a72e0** | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | tasks: T02 partial, current_step仍2/8 | next: 原生/取消及计时闭合；等待窗口工具恢复时准备独立验收入口。后端2e8014c源未改变，5个只读依赖精确pin不变。
- 新auto `gen -p`生成85文件，源码未手改生成物；离线pnpm安装成功，`pnpm --dir gen/front/vue build`真实vue-tsc与Vite均exit0（2183模块，Vite3.58s）。build log SHA256=9bee0f7d739e304eca191875f18873acb0fb2295d264c68f1e5e540a14e17ba3。所测6个front文件已作为独立实现单元提交058856a，不据此声明整项UI验收完成。
- 自有隔离Vue页127.0.0.1:2072，VM服务2071（两个owned PID及数据在009/t02/vue-ui-01/session.json），IAB真实“导入书籍”控件→filechooser isMultiple=true→一次选择TXT/MD/EPUB→全部逐书“已导入”，页面3/3书卡；第二批重复TXT/非法UTF8/坏EPUB分别显示“书库中已存在”“不是有效的UTF-8文本”“缺少META-INF/container.xml”，冷读回仍只有3条，无假书。采用浏览器支持的真实filechooser File授权，不是路径API预写、JS修改input或TextDecoder替代。
- 独立磁盘原件比对：中文 书2.txt 50bytes SHA256=6fec528eedb4492ac6e84f0c01ec0c4048734ab959c9037f1d5503cee60a562a；笔记10.md 44bytes SHA256=69f32def9e5a154903814bd3358b840f12427a75df0c6c283cf2cdbd125b5f2f；EPUB1670bytes SHA256=c4f323fcafb2ffca760d7c1b36bcc4ebc5a34449f1d0612220a0b0d32133a96e。均与真实选中fixture完整相等；保原selected name与OPF题名。
- 真实详情页“替换封面”→单选isMultiple=false→PNG/JPEG/WebP依次替换，每次有catalog指向的新受管文件和独立完整字节对比；JPEG652bytes SHA256=cf7fc0e820db7fa250351333c673088df71c138bc93cdd3c7520e777bc692b94，另两种完整hash见各readback.json。刷新后封面状态保留。mixed/rejected import及cover截图均在该自有scope。observations.json保存当时源文件raw hash、不可变commit、各证据hash，SHA256=cd7867e7df3b0aeed06d9ed1adecc3b1df91ae8152e0bfb1a54040ee968a1741。
- 未关闭边界：浏览器chooser工具不支持setFiles([])（明确拒绝at least one file），故没有把空选择/页面刷新冒充系统取消；确认到最终UI时刻未独立计时，不拿HTTP耗时冒充30s真实批次预算。真实原生auto run -r vm --server vm已启动，书库Init与后端请求完成，owned window返回正确新UI-tool路径；Sky首次激活失败，刷新精确唯一窗口后重试仍返回`failed to activate captured window`，两次捕获仅桌面背景/标题栏，未发送任何产品点击/键盘。LockApp检查为false，用户真实Readest与其他计划窗口均未操作。已异步请求用户将本轮窗口置前，原生C01/C03保持not_run，不能计PASS。
- 原生启动还记录默认MCP9247忙后回退9248；这是实际环境事实，不当占口失败闸证据，也未借此访问他人实例。后续固定自有端口并核实例身份后才采正式cohort。参考隔离、完整W01～12/千条/IME/系统无障碍/宿主题/视觉及独立review/交付仍待完成。


### 2026-11-06 独立验收准备与千条接口定向修复（未关闭UI任务）

- stage: work | plan_id: READER-009 | plan_revision: r2 | outcome: blocked（当前真实原生窗口输入前置） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | code_commit: **7d1e1f2c8d5a636faed35e145bfee106712e728f** | current_step:2/8 | next_responsible_role: 用户置前owned窗口后executor续T02；T03/04当前仅独立准备/定向数据证据，未勾选。
- 汇总门原红：直接导入旧verify_readest_workspace.py，每个W01～12根只放一条invented fake-root-presence PASS，旧aggregate('vue')实际返回(True,[],0)。commit **8a1f7c2**新增workspace_contract.py的精确必需叶清单/双profile及cohort维度检查，旧aggregate接入严格叶门，test_workspace_contract.py实际8组控制（缺叶/重复/零选择/GAP/not_run/环境失败/未知outcome/错profile/每个身份维度）红→合成合法集合绿，exit0；log SHA256=a159e5572075de4a13af57820d19d13ac2d15088e2d0ba1187218d30de27e7d5。合成绿只验证admission算法，不是W12产品变异或全工作区通过。旧数据生产者/完整--profile与全部真实UI证据的编排仍待接全，当前永久入口不会因此变绿。
- 同commit的workspace_fixture.py可重建1000本完整合法TXT/MD书库：每本distinct受管原件、UUID索引、有效章节meta；同名/中文/自然数题名、作者、分组/标签/三种状态和重复最近时间，13组独立Python token自然序/查询/组合过滤全库oracle及48项页预算。冷检查全部原件SHA/size/ph1/meta偏移与正文、1000唯一ID和原件路径；ph1独立实现先与两本真实浏览器导入的存储ph1比对相等。fixture直建不冒充1000书导入性能；oracle.json SHA256=4e0b5ddf24859f0fcc223c701e321e8be524e46d2b6b9bdfe54209151b075946；expected-orders.json SHA256=fa86d0c62fae932121f2d984dac5b3a57302d2bef5d837962e630600323018ef。实际页面/逐页48项/全筛选跨页选择与15s/3s仍未通过。
- 新千条真实VM接口原红：默认HTTP30s超时/503（scope t03/scale-fixture-01/service.log），没有提高预算。一次scan_string_end native find跳跃+有界record切片的定向尝试仍30s503（service-02.log），已精确撤回，jsonx.at与既有commit字节一致；45s独立CLI lexer探针未产出阶段结果，不当充分性能归因证据。原红/被撤方案只留scope，不混入最终源。
- **7d1e1f2**最终只改library.books_json：先按已有固定key/类型/显式i32边界重建canonical索引；原始trim字节与重建全文完全相等且<=1MiB才以该自证形态直接读。重复/缺key、错误类型/coercion/溢出/未知字段不能相等；非canonical旧文件仍原valid_index严格门（合法空白/转义键/未知字段兼容），不换低标准parser、不缓存或放大HTTP限额。所有读路径都保原件且无写入；jsonx词法语义未改。
- 永久定向数据入口：`python tests/product/verify_library_read_contract.py --auto-bin <009新auto> --server vm|rust --toolchain-root <009/t01/toolchain-target> --out-dir <fresh owned>`。本source两种实际生产服务各**26/26 PASS、exit0、源前后hash相同**：合法canonical1条；12类版本/容器/缺字段/类型/数值越界；重复version/book_id/转义同名key、尾随/空/坏JSON等6类实际变异；每次坏读拒绝+真实导入拒写且坏索引/原件hash保持→精确还原合法控制绿；3种合法旧格式；实际1000 book_id完整集合；第0/499/999真实章节冷读回；全1000原件与metadata再次验证。结果唯一case数均26。Rust两个TypeError缺字段反例会打印被catch的panic hook，服务随后实际合法控制继续通过，并非进程崩溃后忽略。
- 实际1000接口（非UI）耗时VM **3.222s**、Rust **0.148s**。VM results SHA256=aa2909344fb6063e2eaeab0072833a9318194ff608b429fa33d11f9b9758123a；Rust=2ad638c64a18e0d5970292a35148205546c6175e0902a1b4489c9c49cfe12931。Rust完整生产生成/Cargo release/实际service，ready instance svc-38220-18e56178b4f10748，config155f5492c81c7e3d，assembly77ba46b581b59b91。未编辑生成Rust或改框架；提交前逐个源hash与两服务结果匹配，代码树最终clean。
- 证据影响边界：早先二进制API30/30仍是2e8014c后端单元/058856a浏览器cohort的历史事实；本次books_json改变读入口，不能据旧30项宣称7d1e1f2完整导入闸已重跑。当前定向26覆盖本修复及同因分支，完整新旧联合门按work技能留最终功能冻结后执行。catalog千条、前端缓存/分页、所有UI/取消/恢复/IME/无障碍/参考隔离及独立复审仍须后续实际闭合。
- 本轮probe自有01/02由有界终止停止，03孤立服务已核PID/可执行文件/精确端口6934后停止；两26项runner均finally清自有进程树。Vue/native自有验收会话及证据保持供恢复，未删用户数据/其它工作树。五个只读依赖、main旧两个assembly原样保持；未合Reader实现、未改canonical Specs/索引/旧ledger、未归档009或完成总goal。
- stage: goal | plan_id: READER-009 | plan_revision: r2 | round:3 | from:work | to:work | status:executing | outcome:waiting | worktree:D:/autostack/.wt/reader-009/auto-reader | commit:7d1e1f2c8d5a636faed35e145bfee106712e728f | next:user置前原生窗口后续work。host get_goal仍返回此前blocked；本轮在用户明确续行授权下串行工作，没有虚构active/complete状态或新建重复goal。


### 2026-11-06 目录与视图定向工作：数据正确性改善，完整验收仍进行中

- stage: work | plan_id: READER-009 | plan_revision:r2 | outcome:partial | code_commit:**3e24fbb4042edfc0d01f7c9ea251f61c5138cf78** | tree:D:/autostack/.wt/reader-009/auto-reader | branch:codex/reader-009-dev | current_step:2/8 | next:缓存/48项分页与真实UI链。此轮有新实现和实际反例/正控，属于progress；不是独立review，也不累计009的work↔final-review修复轮（009尚未提交终审）。
- 用户回复“已置前”后曾捕获到真实Reader窗口，后续捕获变成Windows锁屏，依computer-use技能guidance停止UI输入并异步请求解锁（未修改任何安全/锁屏设置）。用户随后显式将host goal设为active；get_goal已核active，不再沿用历史blocked状态。再次清点旧native PID31808已不存在，新建owned **vm-ui-02** 会话，source3e24fbb，CLI PID27404，UI工具子PID45332与内部执行子PID25904，后端10497、front10498、MCP精确pin10499（无回退），data位scope/t02/vm-ui-02/data。旧Vue服务2071/PID23868与front2072/PID32040仍是自有会话，未接管其它PID。
- 当前native新窗口可显示，精确WindowID25562450与执行进程主窗口句柄相等，进程Responding=true、与shell同Session1，shell为Medium完整性；不能据此断言输入已执行。Sky对已观察坐标的导入按钮、Tab、系统最大化均无可观察响应，API日志没有对应事件，完整列窗无新“打开”对话框；重建Node REPL/Sky会话、从返回的唯一owned窗重新绑定后一次有根据重试仍相同。未猜坐标偏移、注入Win32消息或绕过安全边界；未操作截图中的其它app。当前最后画面为正常Reader而非锁屏，故不再把“等待解锁”当现有唯一原因。
- 当前异步诊断请求：用户手动点本轮Reader的“导入书籍”，若弹出选择框保持打开回复“已打开”，否则回复“无反应”，用以区分输入工具与产品。尚未收到该答复；不重复要求置前/权限。native-visible.jpg SHA256=52609d85bff73f27895f9fb29ee64e381232852799fcc3229ed5b0c692bfc0b9；系统AX原文SHA256=d95a06c33dd6d21a52ed02d46f2ca84c39a41d5cc7be1b173612725eeb2c2d73（只有窗口/标题栏系统项，不能冒充全部产品控件无障碍通过）。原生picker、取消、IME/系统无障碍仍未验收；未知归因保持具名，不宣称已修框架输入。
- 目录新原红：scope/t03/catalog-probe-01中真实1000-entry GET在**18.856s**耗尽默认10M指令预算，HTTP500，trace定位jsonx.scan_value_end；未抬预算。commit **779e3b3**只在Reader catalog中增加<=1MiB精确canonical重建比较的有界快路径，另显式检查status/prefs枚举和两个字符串数组64项上限；错/缺/重复/未知key、错误容器/元素、bool/数字coercion不能与固定serializer逐字节相等，继续原valid_catalog具名拒绝/兼容空白与转义键。读与提交均使用同一判断，不修改旧jsonx、schema或其它仓。
- `verify_catalog_read_contract.py --server vm|rust --auto-bin <009新auto> --toolchain-root <009 target> --out-dir <fresh>`两种实际生产服务各**36/36 PASS、exit0、源前后完全相同**：24种JSON/字段/数组/枚举实际变异+6种重复/尾随/空/坏JSON；每次具名GET拒绝、真实prefs写拒绝且坏原文/library/原件hash保持→还原合法绿；合法空白/转义键、64项边界、真实全1000 catalog逐字段深比较、1000-entry prefs写回后books/groups/原件保持。首次VM01仅“tag”标识符与语言token冲突，改tag_value后VM02通过，未改生成代码。VM02 results SHA256=03a80467a7d90cacea0a47da59d35228a208e9eb602c1197297c74865c497ba9；Rust01=6b3dcb384d13852279a5098da0f75ed4120c041b900aca014efddac8a6924cc8。目录读VM2.090s/Rust0.044s；写prefs+冷读回VM8.493s/Rust0.213s（不是UI交互成绩）。提交前全部back hash逐个与两个结果匹配。
- 视图原红/归因：精确复制当时Reader libview纯函数在真实VM有界service中运行，query直接来自UTF8文件/源码literal，排除GET参数编码干扰。literal中文ABC10被改成aaaaaaabc10；搜索“日本”错误返回两本“中文”书（scope/t03/view-probe-03，原件API读回与输入一致）。大小写循环对不完整UTF8 substr取空串，再up.find(空串)=0，是实际错误面；不再以旧“substr按码点”注释作事实。
- **3e24fbb**：ASCII小写用26个整串replace，保完整Unicode；自然数键只在ASCII数字边界切片，保中间完整字符；整串键比较替代逐字节比较。旧msort每轮仍读取初始lines，1000完整排序真实不符oracle；新选择已有公共List.sort，但先把split结果逐个物化为dynamic List中的string值，再排序复合键/唯一book_id，避免typed backing IDs被当排序值。不改语言/UI仓、不将原生默认sort_by（不支持闭包）当自定义排序；临时Array索引写的Invalid array ID及直接sort(split)按内部ID错排均有独立红结果，最终源未保留这两种写法。
- 永久`verify_library_view_pipeline.py`建立真实1000原件/meta/index并用精确hash的生产libview模块在VM运行；14组独立Python自然token全库oracle，6种升降序（题名/导入/最近）、中文/作者/标签/大小写/空匹配/日本负控与组合过滤。实际**15/15 PASS、exit0**，所有完整ordered book_id序列/总数及题名/作者/format/status/chapter_count逐字段相等，源前后未变；source SHA256=15e3a4c463519d0992c63ca14779d708c4d3752cdf39db4ebf4c6b852470a5eb，results SHA256=9896d5760e1efa400c9396a1b15ab9fdd3c4d7006cce9737035852294d72ebb2（view-contract-vm-04）。它是纯计算实际VM腿，**不是产品页面操作/分页或UI预算**。完整1k排序5.803～8.236s，查询/过滤1.475～1.867s；排序尚不满足冻结3s，不能关闭AC03。所有未通过尝试保scope，未重置阈值/删case。
- 新auto `gen -p`与`pnpm --dir gen/front/vue build`均exit0，vue-tsc通过，Vite2183模块/4.53s；build log SHA256=7f65a0c10b4028e4e943508f67120590079529e0c8e0c5ac9332d242450c1775。gen日志的29710是含已有node_modules的输出树总文件计数，不宣称新生成29710个业务文件。生产生成Rust/Vue未手改。3e24提交前源与VM15 raw hash匹配，代码树clean；canonical Specs/归档/独立终审均未提前写成完成。
- 下一独立工作是按冻结48项/页把首次装配后的归一化书卡及排序/查询键缓存于.at store；warm操作仅筛选/排序cached行并装配当前页48张，保全库filtered IDs供“当前筛选全部”，数据变更/重载使缓存失效。不得以只查当前页、截1000条、忽略错误/更换后台或抬3s预算达标；真UI最终计时与冷重启prefs回读仍必要。首次Init/Reload重复HTTP也需避免。缓存/分页尚未实现；既有首字fallback的VM UTF8切片及源码旧注释需在后续视觉/可维护性闭合时校正。
- stage:goal | plan_id:READER-009 | plan_revision:r2 | round:4 | from:work | to:work | status:executing | outcome:needs_fix（继续work的未完事项，非终审失败） | worktree:D:/autostack/.wt/reader-009/auto-reader | commit:3e24fbb4042edfc0d01f7c9ea251f61c5138cf78 | next:work缓存/分页；原生诊断同时等待用户手动点击反馈。host goal保持active；全目标008→009未完成，不标complete/blocked。


### 2026-11-06 缓存/分页实现单元：计算与网页构建通过，真实千册页面仍待闭合

- stage:work | plan_id:READER-009 | plan_revision:r2 | outcome:partial | code_commit:**6a8d8e5** | worktree:D:/autostack/.wt/reader-009/auto-reader | branch:codex/reader-009-dev | tasks:T02～05仍未完成，2/8 | next:真实千册页面/原生选择与其余UI门。独立终审尚未开始，不累计009终审修复轮。
- 用户已回复“已打开”；已直接观察owned原生Reader的系统“打开”对话框，文件类型为txt/md/markdown/epub，证明用户手动点击能打开真实选择框。Sky对AX文件名编辑项set_value返回“Cannot set a value for an element that is not settable”，刷新后AX仍标settable；一次AX点击和一次基于当前dialog截图的坐标点击均未改变焦点（始终SearchEditBox），没有盲输路径或低层注入。当前异步请求用户在文件名栏输入本scope三本带引号路径并点打开；截至本记录仍未收到结果。混合原生选择、取消、封面/IME/系统无障碍保持未验，不以系统对话框AX替代产品全部控件AX。
- 冷缓存原红：先后发现unwrap_resp把已解析JSON对象转成VM内部heap ID；新解包只处理真正字符串信封。直接Map替换字符串查找后仍约29.9s；独立阶段计时books=0s/catalog=1s，耗时集中书卡阶段。最终每本先组装独立小行，再追加一次全库文本，避免每个字段重复复制整份累积缓存；冷计算降至6.146s。首个暖升序控制通过后降序独立全库oracle失败；List.reverse未产生所需可观察反转，现按排序结果的正/反索引取值，非降标准或重写oracle。
- 缓存每行JSON转义包裹所有字符串，保tags/group IDs数组、完整Unicode及控制字符，不再512字节截断；Map按book_id归并catalog，缓存仅在刷新/变更后重建。暖操作筛选全库、按唯一book_id稳定排序、输出全部filtered IDs且只装配当页48卡；双NUL终止且NUL转义的排序字段避免控制字符/短前缀误序。丢失、损坏及整行截断均具名拒绝并保总数，恢复缓存后回绿。标量JSON使用两端既有json.stringify(s,null,0)；json.encode在Vue不映射、typed Map字面量在TS无索引签名的编译红均已消除，无跨仓新改动。
- 永久入口`python tests/product/verify_cached_library_view.py --auto-bin <009新auto> --out-dir <fresh owned>`：t03/cached-view-vm-10实际**47/47 PASS、exit0、源前后同hash**。真实1000合法原件/meta fixture、14组完整ordered IDs/逐字段oracle、21页共1000唯一ID、越界页夹紧、0/47/48/999选择、193条中文筛选跨页全选、1769-byte覆盖元数据含TAB/换行/引号/反斜杠/NUL、坏库/目录与恢复、7类封面首字（中/é/emoji/扩展汉字）均实际执行。冷计算6.146s；暖计算0.177～0.807s；这些仅为计算腿，不能宣称真实UI15s/3s已过。source SHA256=2f104acc20b720aecaeed3fd52b1fd060154cbff3713714f5b7293d03881ad7e；results SHA256=1642a916c4c753f8533fb2970c9587712563f8c88f93082e1f2a0c4fe51dce4d。
- BooksStore已接入immutable缓存/48卡分页与完整filtered_ids；Init同实例去重、刷新epoch拒绝过时响应，离开书库失效并在回访刷新；只首次成功读取持久化偏好，回访保当前筛选/页号并按实际页数夹紧。暖查询/排序/筛选/选择不重复GET；偏好单写入者coalesce最新值并具名显示保存失败；缓存错误不冒充空库/无匹配，页面可重试。当前这些store生命周期与偏好竞态仍待真实大库UI/冷读回验证，未因源码存在标PASS。
- 新auto gen -p与实际vue-tsc/Vite生产构建exit0（t03/vue-gen-07.log SHA256=803f03eaaa2a30c2a96e52b83366c5ec6edc2403e023a72d9fb51d3d6868deea；build-07.log SHA256=61dcceddc1dff045e8a8cbcdb3753c39c77fa2718663187bd5ecaefa3735dcc5，2183模块/4.39s）。发现SFC缓存不随间接libview变动自动失效，以及导入纯函数仅从handler/computed/lifecycle根拉取、不包含view/local-fn根；最终封面首字在真实cache/reload_detail数据装配中计算，UI消费结果。失败build03～06保scope；未手改生成物或框架。曾在gen03尚运行时过早启动一次vue-tsc，已停止并待生成退出后串行重建；该失败不作验收。
- 当前IAB新自有tab在旧Vue会话2072，backend仍旧058单元实例，因此只作新frontend基本操作证据：真实加载3本、1/1页；真实输入“笔记”→1本且258ms观察完成，连续“中文”→“日本”最终0本且显示具名无匹配，不误命中中文。不是1000成绩，不把旧进程冒充最终cohort。接下来创建新隔离1000实例，核当前source/tool/config身份后验全部页、查询/排序/过滤/跨页选择/持久化；五依赖pin仍原值只读。主干未合实现，Specs/导航/归档和总goal均未标完成。


### 2026-11-06 千册真实网页复演、分组/选择补洞与原生新诊断

- stage:work | plan_id:READER-009 | plan_revision:r2 | outcome:partial | committed_code:6a8d8e5→**bb24b0c4139c572b1f301689d3d0188ea11a8328**→**d458fe44f10170925ad8202db451d335a47fa3cf** | current_step:2/8。此处是真实Vue任务子集，不是双端W01～12总PASS，也不是独立终审。当前另有未提交bulk修复，不能把这些已冻结的历史UI证据改绑到未来版本。
- 新自有vue-scale-01：backend VM PID37728/12692、Vite PID19884/12693；boot source6a8d8e5，后续前端gen08/09分别消费bb24b0c/d458fe4；截至这些UI复演后端源与6a相同。1000个distinct受管原件/meta/index，独立oracle SHA256=2a260a6cb18334c66ce955c3454192510c5eba4c8f50675314d15f1f0f174582。首次UI开启到观测“1000本/21页/48卡”的有界上界**11.745s**（包含工具往返）；不拿API时间代替UI。第一次locator内部等待提前报deadline后马上观察到完整页面，没有提高15s预算或将报错当PASS。
- bb24b0c只为两种真实投影加稳定book_id HTML id/key，消除同题名/同作者时只靠文本无法辨别身份的观测缺口。CUA实际逐页点“下一页/上一页”，每次从当前DOM读取ID与可见字段再决定下一动作，不调用store/handler或预写选择：网格21页与列表21页各完整1000唯一ID，前20页48、末页40；全部ordered IDs与独立Python自然token预期完全相等，题名/作者/格式/状态逐字段一致。grid-pages.json SHA256=dd8aea22cfc41411bd4a2d535306cea8dad23f41a79eafacf2b3ab51c896e71f；list-pages.json=93aae80bf6bb26ba4da93806914ef418fed39e3103c3ace574a3c21c0ae4b285。独立汇总首版误按“第N页”文本排序（1,10,11…）报错，检查原始收据后改为解析实际页号，未改任何UI结果或预期。
- 实际6种全库排序：题名升序由上述双模式全页提供；题名降/最近降升/导入升降均逐21页核全部1000 ID。排序动作→首48卡观察分别373/333/303/370/306ms；分页最大网格326ms、列表367ms。7种真实查询全分页：中文193（5页）、同名书2=88（2）、tag2=91（2）、张三250（6）、BOOK 1=59（2）、不存在/日本均0（1）；动作观察27～85ms，且不误命中中文。都是实际浏览器输入/按钮；所有完整ID序列相等，不仅首屏。scenarios-observed.json包含13个新增场景（另有升序全页基线），SHA256=1009387578369c396a19aadef79d097950aac60b039dd78075798fb66ad46f78。
- 实际操作揭出分组筛选/批量分组方法没有可用入口、列表没有选择反馈。d458fe4补分组名字按钮/加入分组入口和列表勾选。其实际gen/vue-tsc/Vite build09 exit0，SHA256=9fd65b7ec21ce33b8f0ca65aa41e3d51c7e29631ea1812393944b37da1132895。真实查询“研究”+在读+md+乙组→2本，动作观察321ms，两个ID逐一等于独立组合预期；真实全选后列表两项均显示✓。combined-selected-list.json SHA256=f0e2e9d3970a1c66e3fbda7c6f34878ba11627cf03665ed8ba4c028d9fce3dfb。
- 真实中文193条“全选当前结果”→已选193，网格5页共193个ID都显示✓，selection-all-pages.json SHA256=207da30a4b4478a19a7316eabf062218bb7efe75372ca95ff0f14f9d3ccddd95。最先在旧列表检查✓时失败，进一步观察是计数193但列表无indicator，并非仅选择了48；未忽略该失败，d458补反馈后2条组合控制实际绿。完整193条列表反馈的当前最终复演仍待bulk工作后冻结。
- 偏好有独立磁盘冷读：连续查询后最终“日本”留存；大库最终view=list/title升/reading/md/group-b/研究精确留存。真实reload清空前端状态→**9.581s**观察到同两书ID、研究输入、状态在读/格式md/乙组active及列表；不是直接修改store或仅读API。preferences-restored.json SHA256=f237669bb6d9562ef13339aa00af1e242c705f59f1fa48e24292d62dd5f00085；截图SHA256=b0ec5cfe0dfd35099128d8dc418f56b964625e4ed55ec565557e9a03c0661428。
- 新实际失败：隔离bulk-probe-01对1000书中的193条一次set_status，HTTP503/30.014s，catalog前后SHA均943a22f1ae78c6e6ca71047a506bda13adb46e123d5d89401a66ab6d64c5cd38。源码定责catalog_books_op_json对每个ID重复book_json→books_json全库严格重建，并有全库×批内扫描；前端又逐书发请求且把HTTP200业务失败计成功。当前WIP改为请求内只读一次严格library，并以带引用转义的完整ID行做精确成员判断；一批metadata一次提交、逐书回执验证，提交前有可取消确认，移除保持逐书并能停止后续。未改HTTP限额或框架；所有原件/未知版本/拒写恢复仍是门。
- bulk-probe-02降到HTTP200/10.477s，但独立全字段比较发现13条多tag、26条多group带入额外回车；是本轮Windows源码写入把原有裸换行字面量转为CRLF，修复未过便被oracle挡住。现catalog27个分隔符与此前仅添Invalidate的reading_page1个分隔符显式写\n，恢复原LF语义并防未来检出换行差异。bulk-probe-03实际HTTP200/**10.536s**、193逐书ok且全部1000状态/原tags/groups/受管原件保持正确；catalog source SHA256=be3d87497deaef13aa5ef4c052fed78aebc38ba4532de35d15be087e673eb571。永久verify_catalog_bulk_contract.py的VM/Rust定向门正在执行/待执行；目前不把原型成功等同完整新bulk门通过，WIP尚未提交。
- 用户新回复仅给一段路径；观察vm-ui-02真实选择框已关闭，但本scope没有library.json，日志有`POST /api/library/import →400 missing param path`。没有把用户回复当成功、也没有把旧3e24 bundle的失败宣称新实现失败归因。已保存after-user-selection截图/AX；按确切CLI PID27404/命令/程序路径核所有权后停止该自有树，未影响其它窗口。重启当前d458 native **vm-ui-03**：CLI31816、backend3980/front3981/MCP3982，唯一owned WindowID38471984，新App Init一次books/catalog请求完成；Sky一次新截图导入点击仍无动作。已异步请求用户在该最新窗口选择同scope三本后报实际结果；仍待答，原生C01/C03不记PASS。新原生截图还直接揭出排序/状态按钮的函数插值标签为空，当前Reader WIP改为字段比较静态标签，不扩仓修UI引擎。
- 当前其余缺口保持：原生真实多选/取消/封面/1000操作，全部W01～12/参考隔离/IME/系统AX/宿主题/48状态几何，新旧联合门、独立复审/Specs/交付清理未闭合；主干仍零WIP代码，五依赖只读pin未变，009/总goal继续active。


### 2026-11-06 批处理闭合单元与当前Rust网页实证（仍非整体验收）

- stage:work | plan_id:READER-009 | plan_revision:r2 | outcome:partial | code_commit:**ba944f861a79fd6f883e89840e47202a32fc1f69** | worktree:D:/autostack/.wt/reader-009/auto-reader | branch:codex/reader-009-dev | current_step:2/8 | next:原生C01回传/其余工作区UI、参考隔离及完整验收。实现树clean，5个只读依赖pin未改；不提前提交终审或合Reader实现。
- catalog批操作请求内只读一次严格books_json，再以引用转义后的完整ID行匹配已知/已选/已见，避免每ID重建1000索引；严格库损坏返回空时显式具名拒写，不能继续parse空值。VM第一轮bad-index控制曾得到HTTP200 bool false而非具名对象，永久门实际拦住；现已修复，不弱化该断言。缺失/前缀ID逐书失败、稀疏catalog重复请求只存一条、孤儿catalog项不因失败ID被修改。metadata一批一次POST，UI校验实际逐书回执身份、唯一性和数量；根失败/逐书失败/缺项/错ID/重复不再当成功。
- `verify_catalog_bulk_contract.py --server vm|rust --auto-bin <固定auto> --toolchain-root <009 target> --out-dir <fresh>`：**VM02与Rust01各11/11真实PASS、exit0、source前后同hash**。含193选中/1000全字段与全部原件、mixed存在/不存在、重复+缺侧车条目、孤儿项、逗号/引号/反斜杠/中文标签增删、三种组操作、touch_opened、坏/未知catalog、坏index及backup目录拒写→恢复后合法控制；未改生成Rust或提高预算。193状态更新VM **10.559s**、Rust **0.133s**。catalog source SHA256=536da11c7e67132604d05ce3139f697bf133b18f3bd35a65f764dc63d5ffecdf；VM results SHA256=bfb9885ddcb779df4280d770435546f0cfef2884005187a5f051f992291542be；Rust=4707224bfa12abf739afe58a17b2c919ce43dfb20947566385bf1db067ef4209。Rust坏输入控制有被catch的TypeError panic hook，随后所有恢复控制及finally退出正常，不把钩子输出隐去或称进程崩溃。
- 永久`verify_bulk_ui_protocol.py`精确抽取生产页面的selected_ids_json/bulk_summary并在真实VM执行，**10/10 PASS、exit0、源未改**：两个成功、HTTP200根业务失败、逐书混合失败、缺项/重复/陌生ID、坏JSON/primitive/array全部按对应语义显示，不能伪报成功。results SHA256=36a4a9528863e99add00a8334bffc7d916c686327e57653cfc830f8d4af656d3。该纯helper门不是实际确认/选择UI腿。
- 页面新增批处理前的冻结ID/数量确认，可取消且未提交；metadata只提交一次；可恢复移除逐书按业务ok计数，可停止后续，输出成功/失败/取消三数。修复原生截图已观察的排序/状态函数插值空白：渲染改字段比较静态标签，书卡状态同样不依赖view函数；本轮尚未在新原生bundle观察该最终修复，不外推native通过。所有分隔符显式\n（含reading_page para_hash的1处同因字面量）不再受CRLF源码写入影响。gen11和实际vue-tsc/Vite build11均exit0；gen SHA256=076ea1682d440042d33eb215c7b4a3ce9682ce3117eeb006260c3e6d227836c1；build=4e2ed924fd9bc5f5310ce5666ec30cc95a4c913afca787f354a204f0dfadbe0d，2183模块/3.16s。
- 真实当前Vue/Rust cohort：核旧owned VM PID37728/程序/12692命令后停止其树；Vite19884/12693保持，换为当前ba944的Rust服务CLI9076、child45352，instance=svc-45352-18e5768a1922fd68、config42a4aedf4a9ffb5b、assembly4bbce4fac96bcdc7。生产生成/Cargo release启动，cold compile不计UI预算；新浏览器reload观察原2本组合结果仅472ms。原session.json保留旧boot事实，新backend-restart.json另记重启，没有覆盖旧收据冒充同一实例。
- 当前真实列表“中文”筛选193条→全选→逐5页核每本ID和✓，全193都被选中，补齐旧列表无indicator的反例。点“标为在读”显示确认193本；点取消后“已取消，未提交操作”，独立磁盘catalog与library逐字节/hash均不变。再次确认提交→**343ms**观察成功193/失败0及重载后状态；独立全1000 catalog深比较只允许193项status变reading，原tags/groups/prefs/BookRecord及1000受管原件全部保持。不是用HTTP直写代替UI动作。
- 真实选择2本（6e934f4e-f8a3-5994-9483-ddb242199f08、75e76277-33af-5aa6-922d-393b2da3c404），输入完整单标签`验收标签,"一"`；仅在此隔离数据把catalog.bak设为含哨兵的目录。真实加标签→确认→HTTP200业务拒写，页面明确`批量操作失败：catalog 写入失败 rc=-4`；catalog/index字节和哨兵保持。原样恢复自有备份后实际同UI重试，成功2/失败0，冷读证明逗号/引号属于一个完整标签，仅两本改变。再真实“加入分组：甲组”→确认，冷读全1000仅两本group-a成员关系增加，其他字段逐一不变。
- 真实两本移除→确认成功2/失败0/取消0，时延很短，停止按钮未实际可见，**不把此轮记为inflight取消通过**。冷读998条精确剩余ID、removed.jsonl正好两条完整原BookRecord、1000原件/meta均保留；经公开restore API恢复两本（各约0.135s），重新核1000唯一ID/所有BookRecord字段/原件，不宣称存在尚未实现的UI恢复入口。既有restore只恢复BookRecord、不恢复已移除catalog项；本证据不宣称标签/分组/阅读状态侧车被恢复。
- 随后真实全选193条→确认移除→在确实出现的“停止后续移除”点击停止，页面**成功3/失败0/取消190**。磁盘精确只移除请求顺序前3本、其余190仍存在，完整剩余997 BookRecord和全部1000原件不变；removed.jsonl精确3项。公开restore API恢复实际3项后，再冷核1000记录身份和空移除日志；真实reload显示1000/匹配193/第一页48项，ordered IDs等于原独立预期。未预写选择或invoke内部store/handler，未把本证据当原生或完整W12。
- 该cohort的各真实UI/冷读回收据、截图及当前所有front/back raw hash集中`vue-scale-01/bulk-current-observations.json`，SHA256=36f20fd6f27d4c7bd672f69ce220a5c8f015b4bb218786c23c1bd51358d6be0e。所有破坏性控制仅在本scope生成的数据；没有修改用户Readest/资料/其它工作树/主题快照。Browser部分已观察恢复后的最终页面并收口；原生vm-ui-03的用户三本选择仍等待明确结果，不能据输入框中一段路径填PASS。整体验收、独立复审、Spec沉淀、归档/清理仍待完成。


### 2026-11-06 当前网页文件选择通过与原生真实缺参反例（继续work）

- 用户明确回复最新vm-ui-03“已选三本”；实际本实例PickFiles事件结束，三次POST /api/library/import均400 missing param path，隔离目录仍无library.json。多选已实际返回三项，但不等于导入通过。暂不再请求用户重复选择。源码证实裸Http.post记录体进入VM的post_json字符串原语，没有序列化；本仓四个页面/store共56个POST/PUT记录体受同因影响。现有公共json.from_value在VM为Value→JSON文本、Vue发射为恒等后由fetch层单次stringify；按该已提供契约做Reader内修复，不修改框架源。当前WIP尚待真实wire/两端UI复演，不预填PASS。
- 当前ba944网页/Rust真实混合picker允许多选，TXT/MD/EPUB三项选择确认→最终逐书已导入706ms，书库1000→1003。三份受管原件名字/完整字节独立读回：50bytes SHA256=6fec528eedb4492ac6e84f0c01ec0c4048734ab959c9037f1d5503cee60a562a；44bytes=69f32def9e5a154903814bd3358b840f12427a75df0c6c283cf2cdbd125b5f2f；EPUB1670bytes=c4f323fcafb2ffca760d7c1b36bcc4ebc5a34449f1d0612220a0b0d32133a96e。第二次真实picker选重复TXT/坏UTF8/坏EPUB，逐书分别已存在、不是有效UTF-8、缺META-INF/container.xml；磁盘仍1003、已存三原件hash保持。证据vue-scale-01/mixed-import-ui.json/readback.json与mixed-rejection-ui.json/readback.json。不是路径API代选；系统取消仍未测。
- 网页W07实际打开新导入EPUB揭出阅读/详情Init先await store.Invalidate后才调用router.param，Vue useRoute在await后取不到setup上下文。Reader WIP把所有路由参数读取前置；真实reload已显示正确题名并无新同类console异常。随后真实正文空白：引擎宿主依赖仅debug生成的data-auto-tag，WIP改稳定epub-engine-host id，缺装载显示人类可读错误。当前Rust服务资产端点独立HTTP实测404，配置的默认相对路径落在生成服务cwd；后续以已支持AUTO_READER_ENGINE_ASSETS固定自有应用资产根再复演，不把当前空白当通过。
- gen -p现有工程仅增量SFC/self-heal，不重拷转递ext TS。仅删除自有ui-cache的gen14 exit0仍保旧TS，反例保留；复制现有package.json到scope后只删除这个自有生成文件，gen15走fresh generation，已观测源与生成engine_host.ts SHA完全相同cd086d2dccf5f35ef31b5edd17c4404b8abaf780d37109c874dea80891ea09a3，生成仍运行中。没有手改生成物。整个009仍2/8、executing，最终独立复审/完整门/交付未开始。


### 2026-11-06 请求/正文宿主修复交付单元与网页批注真实闭环

- 实现单元 **ebfb36949643597eba2d1ac3d1be0379848abffb**：Reader四个前端页面/store的56处POST/PUT记录体均用现有公共json.from_value；VM发送JSON文本、Vue既有发射层恒等后单次stringify，不增加框架源改动。永久verify_native_request_body.py实际抽取5种生产调用，VM→真实独立HTTP监听器：裸map原红只能解出非对象；修复后import/cover/bulk/prefs/PUT-progress中文、引号、反斜杠、bool/int字段精确相等，6次请求完整收到、exit0、四源字节未变。results SHA256=aac84b3ac05113431ebb48654ba5f319aad8f0942be5f3b04bb44370e9eff782；该wire门不是系统picker或整个原生UI通过。
- 同单元阅读/详情先读取全部router.param再await store.Invalidate；引擎容器使用稳定id=epub-engine-host，错误显式显示，状态写DOM属性不改产品标题。fresh gen15让受管TS源/生成hash一致后，gen16/18以5个只读兄弟依赖精确pin生成，实际build16与build18 exit0（18为5.35s）；gen18 SHA256=1d1d1c5a39f56292534c4fabba2eafd1cbbddb24cbddec94e3edfd53a7f787f0、build18=901f4b37492897ecc74ffc8c0a799ab2f35bfaeaf515f6c57605c409f0d50f70。gen14/15环境曾显式指主检出根，后续已纠为固定兄弟根，这两次仅作生成路径诊断，不作为最终cohort pin证据。未手改生成物。
- 当前Rust真实服务重启CLI37544、child10272、12692，instance=svc-10272-18e578eb4bf9a580，config42a4aedf4a9ffb5b/assembly4bbce4fac96bcdc7；明确AUTO_READER_ENGINE_ASSETS指本应用受管src/assets/engine-assets、PUBLIC_BASE指当前owned后端，消除生成服务cwd相对资源404。原服务只在核程序/命令/owned PID9076后清自有树。实际网页显示EPUB题名/正文；真实pointer drag产生“封面提取验证章。”蓝色选区及新的locator POST，批注所选进入实际对话框、真实输入comment/tags并保存，独立磁盘version2记录身份/定位/文本完全匹配。先前双击未捕获选区的失败保留，不把无选区动作当成功。
- 实际编辑暴露两项Reader遗留问题：标签编辑框空→保存清空原tags；有效v2 CFI仍用legacy ¶-1比较误报需重定位。实际回访已返回v2锚匹配，证明徽标与验证冲突。**bd2ed004f178dfadb080d7e3b31a3253fdbe2b6f**修复编辑带回完整标签，编辑文本未变时保原始tags JSON（含逗号单标签不拆），新输入安全转义引号/反斜杠；引擎范围显示“引擎选区”，legacy负index保坏锚判据，v2由真实AnnRevisit验证。永久verify_annotation_editor.py实际VM **11/11 PASS、exit0**：有效/不存在/负index legacy、v2范围、unknown schema与未验证其他章，tags完整投影、未改/改/清空/空项等5编辑态。results SHA256=25e0f861ab82881aca41921d7b94553f79cd068b70254cb383eddcb9401c9e27；reading源57817c7e4e75fdfb71af50c5ff73d19548a5c5141d503f2bea4289aa34035f75。首版tag关键字解析失败、gen17因仅fn内import辅助函数未发射而build exit2都被实际门挡住；最终直接用既有json.stringify原语、VM11及build18重过，不把旧失败隐去或计成独立review修复轮。
- 当前Vue真实批注重放：UI补四标签验收/中文/"引号"/反斜杠路径→冷reload→编辑框精确带回→只改comment保存。独立冷读annotation_id、created_at、quote/occurrence/chapter/para_idx、完整locator及四tags逐字段不变；真实回访“v2锚定位匹配”。真实删除→暂无注释且磁盘annotations=[]；再次pointer drag→新created_at的真实locator→保存新annotation_id，quote/range/book/hash与原文保持。返回详情正确同一题名，返回书库1003/匹配1、query封面书甲/list/title升及全部过滤恢复，与磁盘prefs相同。没有JS Range、内部handler/store或写API代替UI。当前观察收据annotation-current-observations.json SHA256=e61c77c0fae07197113f1c959e77dbfe1246bd9fb484a8046c241547989ae6c1；仅关闭该网页路径，不外推其它语料/布局、native或全W07/48状态。
- 原生公共doc-surface能力为现有Cargo可选feature，旧default工具未包含wry。五个只读依赖源完全不改，用原外置ui-minimal锁（SHA256=c8d9f5e6db4bc2e5f58a859b314bd449e36b77fe28997a5ac7c0817082c5cbae）执行cargo +nightly -Z unstable-options build --offline --locked --lockfile-path <owned锁> -p auto-ui-tools --bin auto-ui-tool --features auto-ui-runtime/doc-surface，stable rustc/rustdoc1.98显式固定，**exit0、1m15s**。log SHA256=b925f2585839223480d97c9d57ba879a4e1bddf0f6adfcb29959d83e00763776；新工具SHA256=46f7f091a3595a63afb0227b3c67daae73670b5e1ae29112ff7c50a9a6688d31，旧无doc工具保留owned scratch别名以对照，旧cohort不会被冒称新工具。原生vm-ui-03核PID/命令后停止，**vm-ui-04**新source bd2ed00、CLI46900、UI36232/exec17836，backend11578/front11579/MCP精确11580；data自有空目录，PUBLIC_BASE/资产及全部五根明确pin，HTTP trace仅此自造数据。WindowID15339060真实截图已显示排序/状态静态标签修复；系统AX仍只有标题栏，Sky一次新截图点击仍无动作。已请用户在此新窗口再选三本以验缺参修复，尚待答；不把wire正控或标签截图计native C01/系统AX通过。
- 当前current_step仍2/8，全部W01～12双端/参考隔离/48状态几何/IME/系统AX/主题及完整聚合、独立终审、Specs/交付清理继续待闭。实现树目前clean；没有改主干代码、canonical Spec、主题vendor或任何只读依赖源。


### 2026-11-06 原生真实三本导入缺参反例转绿，逐书提示投影仍待修

- 用户再次明确“已选三本”后，vm-ui-04真实PickFiles实际三次POST均200/code ok：EPUB book_id=18e579d2-a510-4fc1-a77b-76b49f829df8，MD=18e579d2-a887-4c1e-8e63-a0c0f83da560，TXT=18e579d2-ab0a-41ea-b763-f814e3d41c99。原生trace真实JSON体有path/author/force，之前400缺path反例已闭合；handler本次等待224.1596ms仅作为日志，不冒充用户点系统打开→最终UI的独立计时。
- 冷读library.json正好3本，原始授权路径以Windows规范化后与所选fixture完全相同，受管原件逐字节相等；EPUB1670bytes SHA256=c4f323fcafb2ffca760d7c1b36bcc4ebc5a34449f1d0612220a0b0d32133a96e、MD44bytes=69f32def9e5a154903814bd3358b840f12427a75df0c6c283cf2cdbd125b5f2f、TXT50bytes=6fec528eedb4492ac6e84f0c01ec0c4048734ab959c9037f1d5503cee60a562a。永久夹具的独立text_fingerprint验证文本既有ph1身份，EPUB校验sha256。首版读回误将三格式source_hash都断言成sha256而失败，随后核实际ph1契约后修验收器，未改受管数据或产品哈希。mixed-picker-readback.json SHA256=a24e51978990ee13fb85210bf281c1e2a0001c8e000f28f43b4f8fd8bed16b96。
- Sky直接捕获一度得到Codex遮挡画面，未对该画面发送产品输入；显式激活当前精确WindowID15339060后实际Reader截图显示共3/匹配3及中文书2/封面书甲/笔记10三卡，排序/状态静态标签正确。截图mixed-picker-visible.jpg SHA256=f7946d207ace99124214bda183b70d511c7288ae81413fef35bea3bb085d3563。页面却没有逐书结果区，故不把3卡计完整C01逐书结果UI通过。
- 仅对自有11580公开MCP调用tools/list后，按其readOnly schema读取autoui_snapshot/autoui_state，没有执行action/type/注入。状态is_importing=false、import_results精确三行“w03-cover.epub：已导入\n笔记10.md：已导入\n中文 书2.txt：已导入”；rendered VTree没有这三行。state收据SHA256=c84508e19c138548931441402cea01f24fbb01b13c5d207eaad99b8371dccd2c。此为状态/渲染差异诊断，不冒充系统AX或用户输入；系统AX仍只有标题栏。原生结果区域真实可见、重复坏书/取消/封面/正文与批注等仍待。
- 诊断scratch native-status-probe-01：root widget Init真实HTTP await后，direct与if result!=空分支在rendered快照都正确显示AFTER_HTTP，合法对照否定“所有VM字符串guard都坏”的过宽归因。routed prototype02目前在UI启动parse_event报expected arrow/colon/question，merged及实际split两模式均未进入页面，尚不是路由投影反例；不把该解析失败归因为Reader缺陷或充分框架前置。scope内prototype01 CLI11752仍owned运行，02三次失败进程已退，源码/日志保留供定向诊断，未碰其他窗口。
- 实现单元 **a78c5cf**仅修永久工作区runner的真实入口：强制--profile vue|vm、各自Rust/VM后端可显式覆盖、动态或显式端口/占口前置拒绝、新鲜数据目录/各profile分账、固定只读依赖根与受管引擎/public base，移除历史300s/十亿步覆盖。record附真实profile，按精确manifest给所有未执行叶逐一not_run并写results.json，不能用根pending或API子项补整根。当前仍明确data-only producer，未宣称全UI编排已完成。
- 定向gate控制扩为**10/10实际unit PASS、exit0**（0.453s）：原8项严格负控+两个profile在真实已占socket立即非零且未创建目录/未启动子进程、缺profile argparse exit2；实际--help公开vue/vm与server/port。仅证明入口/准入，不计产品W12占口及完整workspace绿，后续冻结后实际两服务全门仍pending。当前代码树clean；009执行2/8，独立review/merge仍未开始。


### 2026-11-06 r3授权与auto-ui/PLAN-068前置交接

- 用户明确选择“授权最小原生宿主修复并继续”，当前无待答权限问题。实施树a78c5cf291a638c7f1653ce5e4b2cf3aeebc7cb7 clean，原生04实际阅读失败日志与结果投影反例已保留；一次未验证的“常挂结果label”页面尝试已精确撤回，未提交、未算修复。root合法probe01 CLI11752已按owned命令核后清自有树；routed probe02最后split CLI43040也已报UI失败退出，parse_event错误仍仅探针错误，不当原生路由充分反例。
- stage:new | plan_id:READER-009 | plan_revision:r3 | outcome:pass | changed:§0/2/4/8/10及depends_on（auto-ui/PLAN-068） | task_count:仍2/8 | evidence:a78c5cf + vm-ui-04原错误/只读状态/真实系统树 | next:UI068 work T00/T02。保留AC01～08/C01～04/W01～12、30MiB/8MiB、双profile与独立终审原标准。
- 新框架Plan为D:/autostack/auto-ui/docs/plans/068-reader-native-async-routing-and-system-accessibility.md，r1/drafting/0-of-8；已核UI主干与009pin的vm_bridge/dynamic raw hash相同，不能用最新Vue057已交付替代原生修复。UI060范围不同不接管。原始009材料和活动消费者会话不交给框架scope删除。
- stage:goal | plan_id:READER-009 | plan_revision:r3 | round:5 | from:new | to:work | status:executing | outcome:pass | worktree:D:/autostack/.wt/reader-009/auto-reader | commit:a78c5cf291a638c7f1653ce5e4b2cf3aeebc7cb7 | next:auto-ui/PLAN-068 work；其独立交付后继续009。host goal active，未创建第二goal，未标complete/blocked。

- 068草案交接自检发现r1把进行中的消费基线009误列为交付依赖，已在实施前以r2移除该环；只依已交付988，T00～07/8AC/V01～05不变。当前框架前置为**auto-ui/PLAN-068 r2**（UI docs提交见其主干），不是等待009完成才开工；本计划r3不再追加语义变更。


### 2026-11-07 原生宿主前置的消费者诊断（非009全门成绩）

- UI068权威树已有9cb97226（HTTP/CPU完成投影、root路由/back、旧receiver取消）及573c0d46（真实Windows provider、按实例编辑缓存、首次帧与关闭生命周期）代码检查点，仍执行中、未独立复审/交付，009固定依赖未偷换主干。真实carrier新反例正在补闭，最新进展以068共享Plan为准。
- 诊断消费者Reader a78c5cf，UI实验tool SHA256=2b5b027f2061599ecb9dde1f3025a01f211235603b0b866d33a7ab062c0655ae（早于最终当前源码，不当最终cohort），显式ui-068/lang37350656/其余009只读pin。新隔离scope D:/autostack/plan-artifacts/plan-068/auto-ui/t04-reader-native-02（data/fixtures全本地化、3份原件/managed hash相等），CLI16544/API7100/front7101/MCP7102，Windows18550458“图书阅读器”；旧009/vm-ui-04证据/会话原样保留。
- 原生EPUB卡片经既有NVM-03公开MCP控件press实际导航；HTTP Init完成，原缺__current_route异常消失，Windows系统树现在可见壳按钮/搜索及wry Document正文“封面书甲/封面提取验证章。”，不是MCP树冒充系统树。Sky父窗拖选被msedgewebview2子进程目标校验拒绝，按规恢复后一次重试仍拒绝；用户真实拖选并明确“正文已选中”，系统selected_text精确匹配、adapter POST及独立locator GET found=true（created_at1793980545；book_id18e579d2-a510-4fc1-a77b-76b49f829df8、sha256:c4f323fc...、spine1/c1.xhtml、CFI epubcfi(/6/2!/4/4,/1:0,/1:8)）。原始材料归068 scope，不删除009材料。
- “批注所选”尚未打开对话：068定位真实TypedInst Send carrier实例地址含@/路由，被dispatch先按@切类型而截断；旧直接instance参数用例漏过此面，13项新基线实际11绿2红（真实路由HTTP误写root、含@key双实例丢弃），框架按原scope修解析顺序；修后14/14目标case及旧实例4/4已通过，正在复演系统owner/原path控制。未用Reader页面复制root等规避。
- 独立GET提案的canonical range.end.cfi出现字符串"0"，与adapter最初仅start CFI不同，待后续009定位/保存/回访严格核查；目前只是观察，不预报错误归属或已保存。原生实际annotation保存/回访/重开尚未通过。
- 一次隔离fixture的json.dumps空格破坏既有索引前缀，导致目录[]/“内容缺失”；只恢复自有3份索引紧凑格式，API目录已正确。没有因此改Reader源码，已开页标题尚未正常重进刷新，不计标题正确。用户回复后Sky有截图抓到遮挡的Codex，未作为产品像素证据；真实选区以系统selected_text/adapter/API链为据。
- 当前009仍r3/executing/2-of-8，W01～12/48状态/完整双profile/原件身份/终审/交付原标准保持。两个用户手动对照均已答（计数First=1与原生正文选区）；无新的范围权限待答。next:完成068前置与独立交付，然后继续009；goal未完成。

### 2026-11-07 原生正文标题与失败提示修正

- Reader实施提交595eb627e55226adcb3e4ac3404e403cff358191，仍仅009权威树：native-host文档标题固定“阅读正文”，引擎诊断改保data属性；装载失败显示role=alert的“正文装载失败，请返回书库后重试”，不再把定位JSON/用户原文放系统标题。模板/生成HTML/manifest三处一致，其余27项资产hash完整；native-host SHA256=b58ae1fd35d1fdb6ce931ae66712f4d571455f1f105048c8fd6ff9161e41055a。模块语法检查exit0。
- 自有浏览器wrapper缺失doc负控实际显示“正文装载失败”标题与可读提示；只证明wrapper失败路径，未冒充Windows系统失败证据。新的真实native正控/失败对照须随新068工具继续核查。
- 068解析修复272c0e1b的14路由/9系统机制/11旧路径目标集均exit0；旧Reader02进程已按完整exe与自有WebView profile停止，CLI随断流退出，原真选区/定位材料保留。重建新的精确二进制中；系统AX与NVM-03操作证据分别记账，未将旧binary成绩移给新源码。
- 009仍2/8；完整验收、独立终审、交付清理均未闭合，goal继续。UI主干原有4份terminal_pixel PNG仍为他人材料，未纳入提交/构建。

### 2026-11-07 新工具原生真实选区与批注保存（限定消费者证据）

- 实验consumer03：Reader595eb627+UI272c0e1b clean构建tool d6261209eb9563d3b2ae68993a79649ec22a420a3f9c750998286bc6cc666e58；本068独立data/fixtures，API13957/front13958/MCP13959，窗口35916452。正确章名/正文Document及失败前提示已在Windows系统树出现，原按钮无响应反例经NVM-03已闭，用户新版真实拖选并明确答复。selected_text精确封面提取验证章。，新session r7-1793982468725 / created_at1793982839；非沿用旧session提案。
- 真实控件打开批注框、NVM-03输入comment/四tags并保存。独立version2磁盘唯一annotation_id18e58207-c9dd-4797-97e3-982c0f2fa068，完整book/hash/quote/locator/comment/tags一致。原件三份字节仍完整。raw本068/03，annotation-cold-read SHA256=c337c445bd802815245d2ce3b5413b40140c402fd60ba76d1ed746a7757176a9；真正有效产品保存图1461cd28795afcb885fab4d5cbb3a8e9205c53ef79487f3337541fa2f7a37cfa。
- 回访verify-ann实际anchored/match=true、UI提示v2锚定位匹配。但当前AnnRevisit只发goto spine index0；本短章不能证明长文CFI精确落点，009全门仍须具区分力输入验证，不以匹配徽标代替实际定位。原提案end.cfi字符串0已被逐字段原样保存，未冒称此字段经过修复。
- 03看到实际画面/当前MCP已更新而系统树滞后，前置T03仍open。04用同源保存数据本地化重开，UI237ebdd9加临时trace工具da9875d3...：实际系统SetValue成功将comment改为“系统中文编辑核对”含中文/引号/反斜杠；正常控件保存后，磁盘逐字段保annotation_id/created_at/quote/occurrence/tags/完整locator。系统字段读回与应用控件读回一致；保存后一次系统读被工具报告窗口最小化，不计该腿通过。03/04均已按精确自有exe/profile停止，数据证据保留。
- UI068当前真实发现无变化语义仍重复wake/publish，正补永久反例/修复，不把这一新发现绕过。系统树滞后原因仍待定位（不得只凭工具旧树归因）；009仍r3/executing/2-of-8，未启动终审，goal继续。

- stage:goal | plan_id:READER-009 | plan_revision:r3 | round:6 | from:work | to:work | status:executing | outcome:waiting | worktree:D:/autostack/.wt/reader-009/auto-reader（595eb627 clean）；前置D:/autostack/.wt/ui-068/auto-ui（9aa7ab73 clean） | commit:595eb627e55226adcb3e4ac3404e403cff358191 | next:user四文件真实选择→068 work。本轮已实际推进：原生批注创建/系统编辑落盘、真实选区/冷重开/异步回访系统更新；前置新增旧owner拒绝、无变化停刷新、正文卸载隐藏和永久2+11机制控制。细节/hash在068共享Plan末尾；并非009全门或独立终审通过。新待答仅本068/06 picker 3重复+1坏书，旧选区/计数请求均已答且不重问；等待轮计数从本次起1，host goal仍active，未complete/paused/blocked。

- 2026-11-07 round6待答已解除：用户明确“已选四个”，真实原生trace已核3重复+1epub_invalid、书库仍3本且原件完整。输入来自009自有fixtures，与068/06四副本逐字节相同；没有要求重选。四行rendered结果正确但实际像素仍不显示，正文popup残留修复fbb65dc2已提交待消费；新增系统Checkbox/Multiline/Disabled和两次实际SetValue正控已通过。当前继续068 work，等待计数清零、goal active，无范围/输入问题待答；T03/04/full009与终审仍未完成。证据/hash和探针界限见068共享Plan最新§9，不能把API/MCP正确当全部真实UI通过。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 10 | from: work | to: work | status: executing | outcome: pass | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean）；前置 D:/autostack/.wt/ui-068/auto-ui（ca4c8acd clean） | commit: 595eb627e55226adcb3e4ac3404e403cff358191 | next: 068 work继续T03/T04收口，其独立交付后回009消费pin。round9的“08打开框取消”阻挡经tasklist核销（CLI3660/UI20528/exec24540/55280全部不存在、窗口26412464消失），问题moot；用户以“继续完成计划009”恢复goal。本轮以冻结同源pin（reader595eb627+UI ca4c8acd+tool 6ce87feb）新建10会话：真实OS picker四文件（3重复+坏EPUB，与原红同输入）→4次真实POST全200→封顶结果区在真实像素/渲染树/Windows系统树三通道可见（原06/08红转绿），库页系统树52元素首次实测可见；library.json/catalog hash前后全等，q正常exit0/0.37s，三PID消失、端口无监听。新具名观察：autoui_state MCP通道在picker park后与live state脱同步（证据互证规则已记068§9）；关闭端口timeout非refused沿用07同名观察。009仍2/8，068仍3/8；未动终审/merge，无待答授权。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 11 | from: work | to: review | status: executing（068: execution_done） | outcome: pass | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean）；前置 D:/autostack/.wt/ui-068/auto-ui（ca4c8acd clean） | commit: 595eb627e55226adcb3e4ac3404e403cff358191 | next: 068 T05独立上下文终审，pass后T06/T07 merge与009消费pin。本轮前置work收口：V05定向受影响并集在最终版ca4c8acd一次性64/64 PASS全exit0（routed14/ownership4/native-ax14/codegen15/plan015 6/plan654 11，锁f8e51e1c，日志在068 scope/v05-final/）；11会话真实系统树焦点腿（UIA SetFocus→HasKeyboardFocus False→True）与操作腿（UIA Invoke“⊞ 网格”→state view_mode=grid、像素重建紧凑卡、系统树52→49同步重建、catalog仅prefs.view_mode一字段持久化、library.json字节不变、q exit0/0.30s）。068 T00～T04 [x] 5/8、SD01～04提案在树、4项具名环境观察移交终审；009仍2/8，未动009自身T02～05。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 12 | from: review | to: merge | status: executing（068: reviewed 6/8） | outcome: pass | worktree: D:/autostack/.wt/reader-009/auto-reader（595eb627 clean）；前置 D:/autostack/.wt/ui-068/auto-ui（ca4c8acd clean，reviewer复核） | commit: 595eb627e55226adcb3e4ac3404e403cff358191 | next: 068 T06/T07 merge交付（精确落地/冻结并集/canonical/归档/清理/pin交接），完成后009消费pin续T02～05。本轮执行068 T05独立终审：按用户指令派独立新上下文subagent（同树只读，实施写入持续暂停），baseline全部核验（HEAD/分支/clean/四依赖pin/tool 6ce87feb/锁f8e51e1c重算相符；dep主检出前进但pin均祖先）；六处改面file:line核验；reviewer自跑V05六组64/64全exit0与v05-final一致；证据hash重算相符并亲览s10四行/s11网格像素；独立live复演（自会话34001-03：UIA Invoke真实打开OS picker→对话框无ValuePattern，NativeWindowHandle BM_CLICK取消→“已取消文件选择”在渲染树/系统树/像素三通道可见→q exit0/0.269s→冷）；observation④独立复现。AC01～05全PASS，findings仅Low/Info（SD03路径笔误、dep祖先注记、OS对话框无ValuePattern、跨通道互证强制）。068 status:reviewed 6/8，终审修复轮0。009自身仍2/8未动。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03修复轮2延续单元：诊断+幂等写抑制落地） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **6c52dfc**（src/front/book_store.at：saved_*镜像+6处幂等抑制+5处apply镜像回写） | dependency_revisions: auto c`b31bc2a/tool 6ce87feb（冻结pin不变） | task_ids: T-03进行中（3/8不变） | evidence: D:/autostack/plan-artifacts/plan-009/t03/{ws-perf01..04-catalog-read,ws-ui-vm-09-baseline-confirm,ws-ui-vm-10-suppress,dyn-iter-probe-01..17,fresh-get} | blockers: cold-load预算红未闭（见下） | next_responsible_role: work（build_view_cache优化+静负载复测）

2026-11-07 round23 诊断与事实（全部实测，probe与run留存于t03 scope）：

- **冷装载关键路径重定性**：ws-ui-vm-08/09/10三run一致——books GET 5.0-5.5s（负载峰值10.1s）+ catalog GET 3.7s + 首帧/缓存构建，稳定渲染15.1-23.7s随**环境负载±2×浮动**（books GET同代码跨run 5.0→10.1s）。prefs POST为park后台写（warm叶触发，不阻塞UI事件时延，warm 0.30-0.58s全绿）；其中**装载期冗余prefs写**已由本轮6c52dfc抑制：同一fixture装载POST数2→1（ws-ui-vm-09 vs -10 app.log对照）。
- **VM codegen hazard目录（框架观察，已用17个probe实证，供auto-lang/auto-ui owner跟进）**：①动态集合不可二次迭代（dyn-iter-probe-01/05：二遍迭代得空段）；②if条件内嵌方法调用的`==`（`rebuilt == raw.trim()`）在216KB量级误判false，先绑定局部再比较正确、return表达式位置不触发（probe-08 fulldiff/trace对照）；③大串累积函数对同一形状跨模块上下文表现不确定（probe-03/05真 vs probe-13/16/17假，同函数文本不同module布局）；④模块var大串赋值/存串比较安全（probe-07/11/12）。canonical_ok单parse+memo重构因此**整体回退**（stash@{0} wip-singleparse-memo，验证无效不入树），baseline canonical_ok以fresh-get对照实证2.87s/千条proof（同机同binary当日）。
- **下一轮work设计**（已定向）：cold红主因=build_view_cache（libview.at，VM profile专属~9-10s；vue cohort同后端11.7s total）+books/catalog双解析冗余。设计：pass2/pass3直连Map消TSV编码-解码往返（每行省1 split+4小json.parse），保持page_view契约与行格式不变；实测须静负载窗口（复测两次取band）。W-04六叶其余五叶稳定绿；data契约门（catalog read 36）受本轮catalog.at回退保护不受影响。
- 本轮catalog.at/library.at最终=committed态（595eb627源，无diff）；book_store.at为唯一产品改面。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 23 | from: work | to: work | status: executing（3/8，T-03修复轮2延续单元） | outcome: partial | worktree: D:/autostack/.wt/reader-009/auto-reader（6c52dfc，catalog/library回退committed态） | commit: 6c52dfc | next: work续T-03——build_view_cache直连Map优化+静负载cold复测→W-04门6/6→W-05~12。本轮17 probe实证VM codegen hazard目录（动态集合二遍迭代空段/if内嵌trim比较大文本误否/大串累积跨模块形状敏感/模块var大串赋值安全），单parse+memo重构测量否决已revert（stash@{0}）；baseline canonical_ok当日实证2.87s/proof。幂等prefs写抑制落地（6c52dfc，POST 2→1实证），cold红未闭（主因build_view_cache+双解析，环境负载±2×干扰测量）。无待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03修复轮3：两项store域优化落地+静负载判定，cold红达域内下限） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **17e6b62**（6c52dfc幂等写抑制+17e6b62 prefs尾段直取） | dependency_revisions: auto cb31bc2a/tool 6ce87feb（冻结pin不变） | task_ids: T-03进行中（3/8不变） | evidence: t03/{libview-bench-01..03,ws-ui-vm-11..13,fresh-get} | blockers: cold-load预算红=域内下限，剩余1.5s需框架级处置（见§10） | next_responsible_role: user（框架perf路由裁定）→work续W-05+叶子

2026-11-07 round24 判定（静负载窗口实测）：

- **两优化落地**：①6c52dfc 幂等prefs写抑制（saved_*镜像；同fixture装载POST 2→1实证）；②17e6b62 prefs尾段直取 `catalog_prefs_text_of`——`,"prefs":` 在合法JSON中仅可为顶层结构键（串内引号必转义）且prefs必为末键，find+substr取127B对象替代250KB全量parse（bench-03：值正确/pt_len=127对照python全量序列化长度一致）。8-Map直连build_view_cache重写**测量否决已revert**（输出逐字节同hash 6aa785cb但+0.5s——24K Map操作开销>TSV往返）。
- **静负载cold实测（ws-ui-vm-13，CPU 3-17%窗口）**：16.54s/15s预算，6叶5绿（grid/list walk+3 warm全PASS）。分量：boot~1.5s+books GET 3.9s+catalog GET 2.6s+front(prefs 0.06s+build 6.2s+渲染/采样~1.3s)≈16.5 ✓对账闭合。趋势23.7(负载)→18.8→16.5(静)——优化真实生效，剩余差1.5s。
- **域内下限论证**：build 6.2s含4次必要大parse（信封解码+对象解析×2文档）——动态值不可跨函数边界（T-02冻结实测）迫使文本中转；books/catalog GET=canonical证明重序列化（改构=round23已否决的VM codegen hazard区）。剩余差需框架级（VM json parse/stringify与canonical_ok单parse化）——同typing缺陷先例，须用户新授权框架perf计划（auto-ui/auto-lang域）。
- **框架观察补充（round23 hazard目录）**：str.find原生支持start_pos（natives_strings/strings_json:173 shim_str_find_manual）；`,"prefs":`结构唯一性依赖JSON串内引号强制转义（本轮尾段直取的正确性基础）。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 24 | from: work | to: user | status: executing（3/8，T-03修复轮3） | outcome: waiting | worktree: D:/autostack/.wt/reader-009/auto-reader（17e6b62 clean） | commit: 17e6b62 | next: user裁定cold-load剩余1.5s的处置（建议：新框架perf计划授权，同068先例；或接受16.5s静负载实测并修预算证据口径）→work续W-05+。本轮静窗口16.54s/15s（6叶5绿），优化6c52dfc+17e6b62落地且分量对账闭合；8-Map重写测量否决已revert。等待轮计数1。

2026-11-07 round24 待答（§10）：cold-load 16.54s（静负载窗口实测，CPU 3-17%）对15s冻结预算差1.5s——009 store域已至架构下限（4次必要大parse：动态值不可跨函数边界迫使信封解码+对象解析文本中转；canonical证明重序列化属已证VM codegen hazard区）。请裁定处置：A）授权新框架perf计划（VM json.parse/stringify与canonical_ok单parse化；同068先例，auto-ui/auto-lang域，009消费pin后重测）；B）接受静负载16.5s实测并调整W-04预算证据口径（需修订冻结预算——AC变更，须用户明示）；C）其他处置。裁定前W-04维持5/6真实红，T-03其余叶子（W-05+）不受阻可续。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03续：W-04叶映射入runner+W-05 UI叶实现+walk负载加固；W-05阻断于合成输入路由域） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **4e1ddf7**（verify_workspace_ui_vm.py W-05五叶+wait_page/press_visible加固；verify_readest_workspace.py GATE_UI_VM_MAP映射） | dependency_revisions: auto cb31bc2a/tool 6ce87feb（冻结pin不变） | task_ids: T-03进行中（3/8不变） | evidence: t03/{libview-bench-01..03,ws-ui-vm-14..18,find_probe*} | blockers: W-05五叶待真实输入通道（见下）；cold-load红待user裁定（§10） | next_responsible_role: work（UIA真实输入接入gate）

2026-11-07 round25 判定：

- **runner接线**：GATE_UI_VM_MAP将ui-vm门7 case映射至W-04六叶（cold/grid/list/warm×3）；W-04 UI叶自此在runner必需集中计分。
- **W-05五叶实现**（group-create-rename/membership/tags-state/restart-identities/group-delete-keeps-books）：真实UI输入（新建分组/创建/＋/状态循环/切换归属/删组）→独立catalog API读回→中途q退出+同数据冷重启身份对照→删组书存验证。行输出契约以bench对照（6aa785cb）。
- **负载加固**（ws-ui-vm-14/15实测52-77%负载下walk偶发读旧帧/空帧）：press_visible（等待标签真实渲染再按压）+wait_page（以页标签到位为翻页完成判据——分页无装载闪帧，通用stable判据会提前通过）。加固后run17/18两walks连续全绿。
- **合成输入路由域发现（框架级，同round-19家族）**：MCP autoui_action press对卡行row[for:book]与阅读页←返回——.at handler真实执行（ActionResult ok含handler名），但**路由变更不提交**（/book/:id无页面挂载、无数据请求、阅读壳持续20s+）；而shelf页CardClick同构push正常到达阅读页。068真实OS输入会话（UIA invoke）同版本曾达详情页——合成派发域静默丢路由状态变更，与typing值写臂同家族。W-03/W-05/W-07的详情页UI腿须走真实输入通道（t02 native-ui harness的uia_act.ps1 invoke模式已证）。
- W-05阻断点：gate的卡行/←按压须接uia_act真实通道（下一轮接入）；其余W-05步骤（表单输入/按钮/读回/重启）MCP通道已就绪。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 25 | from: work | to: work | status: executing（3/8，T-03续） | outcome: partial | worktree: D:/autostack/.wt/reader-009/auto-reader（4e1ddf7 clean） | commit: 4e1ddf7 | next: work——gate接入uia_act真实输入通道（卡行/←按压）→W-05五叶闭环→runner vm profile全量。cold-load红与§10路由裁定继续待user（等待计数维持）。本轮runner计分接线+W-05叶实现+walk负载加固落地；合成输入路由域发现已记框架观察。无新增待答（§10两项维持：cold处置裁定+W-05通道不须裁定——真实通道是已证既有harness的接入，不涉授权变更）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03续：W-05导航调试完成——隔离出高严重原生缺陷；证据链闭合） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009/dev-见下 | base_commit: 3bd4b420 | code_commit: **6a9cba2**（gate诊断捕获） | dependency_revisions: auto cb31bc2a/tool 6ce87feb | task_ids: T-03进行中（3/8不变） | evidence: t03/{ws-ui-vm-19..25,find_probe3..5,各fail-detail-snap/state} | blockers: ①阅读页route_id丢失缺陷（高严重，见§10）②cold-load裁定待user | next_responsible_role: user（两项裁定）→work

2026-11-07 round26 缺陷证据链（全部实测复现，probe与gate工件留存）：

- **高严重原生缺陷：阅读页route_id丢失→详情页不可达**。链路：shelf卡行press→CardClick路由提交✓（阅读页装载、按正确book_id拉取books/:id+progress+toc全200）→阅读页正常渲染该书→**模型var route_id=""**（autoui_state实测，此时页面仍在显示该书）→←(精确label"←"按钮,handler .Back)→`router.push("/book/"+"" )="/book/"`→路由提交到"/book/"→outlet `no route for /book/`→详情页永不挂载。A/B对照：pre-009改动的store文件（25a80ce版book_store/libview）**行为完全相同**（非009回归）；068会话（595eb627源）同链路曾成功（其action-back的state_changes落至/book/18e5...）→回归窗口或状态依赖在595eb627..现HEAD之间/运行时域。run21的'←'包含匹配误按PrevChapter已修（精确label定位）。
- **gate侧修复落地**：wait_detail 60s+超时dump（fail-detail-snap/state）+back-press ActionResult捕获。W-04六叶在run19/21/24/25连续稳定绿（walks 21页×2+3warm）。
- W-05五叶gate代码就绪（表单/按钮/读回/重启通道全部MCP可用），唯详情页到达被上述缺陷阻断。

2026-11-07 round26 §10 新增待裁定：**阅读页route_id丢失→详情不可达**（高严重）。证据：autoui_state实测route_id=""于正常显示的阅读页；Back push落"/book/"（outlet no route）；A/B排除009回归；068同期链路曾成功。影响：W-05/W-03详情腿/W-07的详情页UI腿全部阻断（vm profile）。裁定选项：A）授权框架/runtime缺陷修复计划（068后续，auto-ui域，含round-19家族三缺陷：query绑定/typing值写臂/本缺陷+合成派发路由域）；B）009内修复若属产品代码域（route_id丢失点定位后定责）；C）其他。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 26 | from: work | to: user | status: executing（3/8，T-03续） | outcome: waiting | worktree: D:/autostack/.wt/reader-009/auto-reader（6a9cba2 clean） | commit: 6a9cba2 | next: user两项裁定（§10）：①cold-load 16.5s静负载实测的处置（A框架perf计划/B修订预算/C其他）；②阅读页route_id丢失缺陷的处置（A框架068后续/B产品域修复/C其他）。裁定前W-04五绿一红维持，W-05代码就绪待通道，W-03/W-07详情腿同阻。等待轮计数1（新增裁定后重计）。

2026-11-07 round27 裁定落定（§10闭合，waiting解除）：用户明示 **①A、②A**。
- **①cold-load处置=A：授权新框架perf计划**——VM json.parse/stringify与canonical_ok单parse化（auto-ui/auto-lang域，同068先例），009消费新pin后重测W-04 cold叶；冻结预算15s**不修订**。前置约束：round23实证的VM codegen hazard目录（动态集合二遍迭代空段/if内嵌调用==大文本误判/大串累积跨模块形状敏感）——计划须先消hazard或绕行设计，不得在已证hazard区直接单parse化（round23/24的8-Map重写与单parse+memo测量否决为先例证据）。
- **②route_id丢失处置=A：授权框架/runtime缺陷修复计划**（068后续，auto-ui域）——打包round-19家族：①query绑定（框架extract仅注册self.field形value绑定，嵌套.store.query静默不注册）；②typing值写臂runtime侧root fix（clear_first双派发+in-flight guard；gate侧25a80ce单派发绕行已绿，runtime侧修复与其并存）；③阅读页route_id丢失→详情不可达（高严重）；④合成派发路由域（MCP autoui_action press对卡行/←路由变更不提交，.at handler执行ok但状态不落）。
- **后果与路径**：W-04维持5/6（cold红具名真实红，不修口径）；W-05/W-03详情腿/W-07详情页UI腿维持阻断至缺陷计划交付+009消费pin；两项授权=两个新框架plan（auto-plan-new，auto-ui/auto-lang仓，先后与依赖由其各自立项时定）；009不受阻叶子（W-05 uia_act真实输入通道接线→五叶复测、W-06+）work继续。等待轮计数清零。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 27 | from: user | to: work | status: executing（3/8，T-03续） | outcome: pass（两项裁定已答） | worktree: D:/autostack/.wt/reader-009/auto-reader（6a9cba2 clean） | commit: 6a9cba2 | next: work续不受阻叶子（W-05 gate接入uia_act真实通道→五叶复测→W-06+）；两项框架授权已落：①新框架perf计划（VM json.parse/stringify+canonical_ok单parse化，前置=消round23 codegen hazard目录）②框架缺陷修复计划068后续（query绑定/typing值写臂root fix/route_id丢失/合成派发路由域）——框架plan各自立项交付后009消费pin重测cold红与详情腿。等待计数清零，§10无待答。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 28 | from: work | to: work | status: executing（3/8不变） | outcome: pass（round27两项框架plan草案立项完成，簿记轮） | commit: 本主检出簿记提交 | next: 009自身work继续不受阻叶子；两框架plan各自work独立执行，交付后009消费pin重测。round27①A②A授权的两个框架plan已各自auto-plan-new起草并簿记提交：**①缺陷计划=auto-ui/PLAN-069**（auto-ui master f2771699，docs/plans/069-vm-synthetic-input-value-write-and-route-commit-closure.md；round-19家族四缺陷打包，T-00～07/AC-01～08；继承并取代068重开T08 phase的值写臂授权，协调注记在069 §10——068所有者需记T08 superseded回执，双树不得并行写值写臂域）；**②perf计划=PLAN-995**（auto-lang master 160ed38ff，docs/plans/995-vm-json-natives-perf-and-hazard-closure.md；hazard处置+VM json native性能+canonical_ok单parse化参考实现，T-00～06/AC-01～07；canonical落地口径=参考实现+009消费re-land避免跨树双写入，注记在995 §2/§10）。用户建议缺陷计划优先（解锁面更大）已记入两plan合同；F3 route_id/F4合成派发根因未定谳如实标注为T-00有界调查项，定谳前不实施依赖修复。009证据（t03 scope工件与round19~27回执）被两plan只读引用，未搬移；009写入面无变化。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03续：W-05真实输入通道单元——route_id缺陷通道无关定谳，供069 T-00/F3调查引用；五叶仍阻②A） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **cf4677e**（tests/product/uia_act.ps1收编+gate真实输入探针+snap_detail/cat5潜在缺陷修复） | dependency_revisions: auto cb31bc2a/tool 6ce87feb（冻结pin不变） | task_ids: T-03进行中（3/8不变） | evidence: t03/{ws-ui-vm-26..31-w05,uia-title-probe-01} | blockers: W-05五叶/W-03/W-07详情腿阻§10②A（route_id缺陷通道无关定谳，待069交付+pin消费） | next_responsible_role: work（W-06+不受阻叶子；069交付后真实通道回归复测）

2026-11-07 round29 判定（六run矩阵ws-ui-vm-26..31，全部实测，证据留t03；round28簿记并发轮已保留在案）：

- **真实输入通道单元落地**（cf4677e）：tests/product/uia_act.ps1收编（t02已证harness原样+新增click/sendclick/dump OutFile模式）；gate ui_pid=UIA根子窗×进程树解析。两前提实证：auto run以pac.at title_zh“图书阅读器”覆盖gate注入的AUTO_VM_TITLE（run26）；Get-Process MainWindowTitle启发式对UI进程不成立（run26/27树内零命中）。探针uia-title-probe-01：窗口名实证+进程树=auto.exe→reader-p068-ui.exe。注：用户自装Readest（E:\soft\readest.exe）在UIA根层有“Readest - …”窗口，与本gate无关，不触碰。
- **卡行通道定谳**（run28-30矩阵）：①UIA精确Name命中题名ControlType.Text——无InvokePattern（NO INVOKE/TOGGLE）；②物理click窗口非前台被激活吞没（CLICK OK at 1648,868但app.log零CardClick）；③sendclick（WM_LBUTTONDOWN/UP直投HWND客户区，068 BM_CLICK同类先例）亦零CardClick。OS三通道均不触发卡行；MCP press为既证通道（round26 runs19-25多次CardClick✓）→gate卡行腿按MCP press。
- **route_id缺陷通道无关定谳**（run31，**069 T-00/F3直接判据**）：MCP卡行press→阅读页✓（与round26一致）；返回键UIA实测ControlType.Button Name='←'→**INVOKE OK真实投递成功**→详情页仍未达（wait_detail 45s超时，execution FAIL='detail page not loaded'）→缺陷在应用/运行时路由提交域（reading页模型route_id=""→push"/book/"），**非输入通道域**——round25“合成派发路由域”假设据此收窄：真实UIA输入同样丢路由。w05-back-invoke.txt留证；本轮fail-detail-state未捕获（超时窗autoui_state读取失败，具名观察）。
- **gate潜在缺陷修复**：snap_detail（group-create-rename处引用未赋值）与cat5（restart-identities处引用未赋值）——原代码open_detail一旦成功必NameError；本轮补赋值并让open_detail返回详情页快照。
- **W-04六叶**：26..31六run稳定5绿1红（cold 17.4-22.3s随环境负载浮动；grid/list 21页walk全oracle对；warm三叶0.28-0.61s）。
- **状态**：W-05五叶维持阻断（069框架缺陷计划交付+009消费pin后，以本轮落地真实通道harness回归复测）；W-06+其余叶子不受阻，work继续。无新增待答。

- stage: goal | plan_id: READER-009 | plan_revision: r3 | round: 29 | from: work | to: work | status: executing（3/8，T-03续） | outcome: partial | worktree: D:/autostack/.wt/reader-009/auto-reader（cf4677e clean） | commit: cf4677e | next: work续不受阻叶子（W-06+）；069框架缺陷计划交付+009消费pin后W-05/W-03/W-07详情腿以真实通道harness回归复测。本轮route_id缺陷通道无关定谳（UIA Button INVOKE OK投递成功仍丢路由——069 T-00/F3判据）；卡行通道定谳=MCP press（OS三通道不触发卡行，run28-30实证矩阵）；gate snap_detail/cat5潜在缺陷修复；W-04稳定5绿1红。§10无新增待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03/T-05续：W-06三叶harness落地——batch-cancel真实PASS；两叶具名红=995域DELETE竞争+复位加固待验；**round29结论重大修正**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **83bc6dd**（W-06三叶实现+runner映射+节序W-06先行+状态复位/drain加固） | dependency_revisions: auto cb31bc2a/tool 6ce87feb（冻结pin不变） | task_ids: T-03进行中（3/8不变） | evidence: t03/{ws-ui-vm-32..36-w06} | blockers: ①W-05/W-03/W-07详情腿=069（RC use-after-free，见下）②batch-remove-restore=995域DELETE竞争（22-24s/本→scope deadline 503）③select-filtered-all-pages=复位加固待下一run验证 | next_responsible_role: work（复位加固验证；069/995交付后回归）

2026-11-07 round30 判定（五run矩阵ws-ui-vm-32..36，全部实测，证据留t03）：

- **W-06三叶harness落地**（83bc6dd）：select-filtered-all-pages/batch-cancel/batch-remove-restore实现+GATE_UI_VM_MAP映射+**节序提前**（W-06纯shelf先于detail阻断的W-05——run32/33实证detail页僵尸化会毒化后续所有叶子）。工具面：press_exact（exact引号label校验+find_control祖先链——run34实证工具栏按钮为子文本标签，button节点无label）、card_rows_n、sel_n_of/op_line_of、restore_books（重试+60s）、book_blobs/book_metas（受管副本/meta hash，api.at:105契约面）、收尾best-effort全量还原。
- **batch-cancel真实PASS**（run35/36两轮复现）：A确认框取消（已取消，未提交操作+目录/副本/meta不动）✓；B移除循环内停止后续移除（X+Y+Z=选择数、取消≥1、目录=1000-成功）✓。
- **select-filtered-all-pages中间红（gate侧）**：sel_n=64=中文∩warm-filter残留状态子集——**选择行为本身符合filtered_ids契约**（libview.at:786全匹配集）；run36复位循环仍被park超时击穿（连按跳过all态），run36后已加固（等matched真实变化再按，8次上限），验证待下一run。
- **batch-remove-restore命名红（995域）**：3本删除成功1-2本、余者503 "cooperative cancel: scope terminal/deadline/drain"——**DELETE=catalog重序列化级22-24s/本**（与prefs POST同族），首个deadline击穿后scope短窗503；copies_intact✓（受管副本与meta逐字节不动）、restore 0.1-0.9s✓、逐本身份对比通道就绪。软删/恢复语义部分证明；整叶待995落地（DELETE延迟坍缩）后复测。
- **round29结论重大修正（069 T-00/F3/F4证据包，日志实证）**：①UIA Invoke的←按压**路由提交成功**——run31/32实测book_detail_Init运行且books/:id抓取**真实uuid（2b2881ea…，route_id非空！）**，round29"通道无关route_id丢失"作废；②真阻断=**detail页Init的VM RC use-after-free**（auto-lang vm/rc.rs:829 canary，堆对象4000013 boot期释放后持续引用；run31/32/35各3282/约1.7万/3751次边界panic；**detail路由上每帧panic=僵尸**——渲染停帧输入全弃，run32/33恢复按压无效实证；**shelf路由不受影响**——run35 canary=3751下walks/warm/批量全绿实证）；③MCP press路径丢路由仍成立（F4，26-30实证）；④boot期reading_page_Init cancelled+book_detail_Init parked为31/32独有（26-30无）——挂载生成竞态，时序敏感。069 T-00/F3新根因候选：页面模型提前释放（route_id=""读值与detail Init崩溃同源候选）。
- **W-04六叶**：32..36五run稳定5绿1红（cold 17.4-27s随负载浮动）。
- **状态**：T-03/T-05继续；§10无新增待答（两红均有具名owner：995/复位验证）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-05续：复位验证收官三连绿；W-07 harness落地阻于TapParagraph快照缺失——069家族新成员候选；同名书观察） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **68d1ba8**（W-07批注环harness+同名书免疫oracle（目录差集/sha256身份/route_id直读）+稳定值N选择oracle+503读重试+W-07独立try） | dependency_revisions: auto cb31bc2a/tool 6ce87feb（冻结pin不变） | task_ids: T-03进行中（3/8不变） | evidence: t03/{ws-ui-vm-37..41-w07} | blockers: ①W-07五叶=TapParagraph onclick快照缺失（069家族候选）②batch-remove-restore=995域503抽签（39轮3/3全200实证产品语义，40/41负载503） | next_responsible_role: work（069/995交付后回归；W-08+不受阻叶子续）

2026-11-07 round31 判定（五run矩阵ws-ui-vm-37..41，全部实测，证据留t03）：

- **复位验证收官（用户round30后指令第一项）**：select-filtered-all-pages **三连绿**（39/40/41，matched稳定N=64、sel_n@p1/p2=64=64，N>48跨页语义成立）。最终形态=稳定值N相对oracle废除硬编码期望类——run37/38定谳：每个query/状态变更付10-27s catalog重写且串行排队+同handler in-flight guard丢按，任何硬编码等待都追不上队列深度；warm-filter残留状态成为被观察filtered集的一部分（如实记录）。
- **同名书观察（C-02同名设计的harness级后果）**：run39实证fixture含同名书（"中文 书5"×2、"中文 书28"×2）——by_title映射歧义导致删除/还原id错位（产品操作全成功、断言全错）。修复：删除事实=目录前后差集（恰3）、身份=catalog内sha256+size逐本对比、W-07书id=autoui_state路由直读（/book/<uuid>）——全部不再经题名映射。
- **batch-remove-restore 503抽签终证（995域）**：run39 **3/3 DELETE全200**（17-18s/本）+3 restore全200+目录997→1000——软删/恢复/目录记账产品语义**完整走通**；run40/41同代码503 scope-deadline（负载差）。整叶PASS与否=995落地后的延迟坍缩，非产品缺陷。
- **batch-cancel四连绿**（35/36/39/40/41）：确认框取消+循环内停止后续移除稳定。
- **W-07 harness落地+新框架阻断（069家族候选）**：五叶harness（点段记位置→＋注释/书签→添加注释→保存注释→编辑/删除/回访→返回保持，oracle=annotations API独立读回）就绪；实阻于**TapParagraph onclick在vm会话快照不渲染**（run40/41 fail-dump实证：chrome按钮onclick全渲染、shelf循环节点CardClick onclick渲染、段落col的onclick缺失→点段面不可达；引擎canonical选区=EPUB-only且fixture无EPUB=既有具名GAP）。069 T-00新调查项候选：VM渲染桥对「循环节点+条件style数组」的onclick绑定/快照缺失（真窗口可点性未测——需真实OS点击验证，MCP/UIA树均不可见）。W-07独立try不毒化W-05证据链。
- **W-04六叶**：37..41五run稳定5绿1红（cold 16.1-21.2s）。
- **状态**：T-03/T-05继续；§10无新增待答（三红均有具名owner：069×2、995×1）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-05/T-07续：W-09两叶harness落地——抽屉经混合通道打开成功；active态快照不可观测，主题态读回通道待建（autoui_state格式或像素oracle）） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **ea7c903**（W-09 harness：样式抽屉混合通道+shelf独立性/重启持久流+放宽按钮匹配+失败dump） | dependency_revisions: auto cb31bc2a/tool 6ce87feb（冻结pin不变） | task_ids: T-03进行中（3/8不变） | evidence: t03/{ws-ui-vm-42..44-w09} | blockers: ①W-09两叶=主题active态不可观测（条件style数组快照缺失——069家族数据点+1；读回通道=autoui_state格式或像素oracle，待建）②host-family-mode-roundtrip/solarized-light=宿主主题切换面未定位（008合同语义在案）③W-07/W-05详情腿维持069④remove-restore维持995 | next_responsible_role: work（主题态读回通道→W-09两叶闭环；W-08键盘/IME/几何域后续）

2026-11-08 round32 判定（三run矩阵ws-ui-vm-42..44，全部实测，证据留t03）：

- **W-09 harness落地（ea7c903）**：样式抽屉经**混合通道**（MCP press优先/UIA invoke+sendclick兜底）打开成功——run44实证Aa（ToggleStyle）经**MCP派发成功**（阅读主题/亮/米/暗/栏宽全部渲染）——**positive：reading页顶层按钮MCP派发正常**（推翻"reading页派发整体不达"假设）；失效面精确收窄为循环节点onclick（TapParagraph）。
- **active态快照不可观测（069家族数据点+1）**：主题按钮style为三元数组（active="bg-primary text-primary-foreground"）——run44 fail-dump实证按钮块内**style行完全不渲染**（同.body_style模型引用style/TapParagraph循环节点onclick缺失家族）。两叶oracle待主题态读回通道：autoui_state模型态格式（route已在场可作先例探查）或autoui_screenshot像素采样（真实渲染真值，合§6像素标准）。
- **W-07/W-05详情腿/run44其余**：与41轮一致（W-07阻TapParagraph、W-05阻detail Init RC、remove-restore 503抽签、batch-cancel五连绿、select-filtered-all-pages六连绿、W-04稳定5绿1红 cold 16.1-18.9s）。
- **宿主主题两叶**（host-family-mode-roundtrip/solarized-light）：008合同语义已锚定（壳token跟随宿主family+mode、solarized-light既有消费回归面、正文独立偏好优先级）——宿主主题切换surface在vm会话内未定位，具名pending（定位属运行时/069域调查）。
- **状态**：T-03继续；§10无新增待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-05/T-07续：W-09像素直证oracle建成——亮基线98.3%亮白+暗按压经MCP实际生效34.5%精确色；残断=切暗后回家导航（069派发域）） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **2c8a8bb**（像素oracle（PIL精确hex计数±6）+shot重试/证据/traceback+←invoke回家） | dependency_revisions: auto cb31bc2a/tool 6ce87feb（冻结pin不变） | task_ids: T-03进行中（3/8不变） | evidence: t03/{ws-ui-vm-45..50-w09,shot-probe-01} | blockers: W-09两叶=切暗后shelf返回导航（link MCP不导航+←invoke本轮态不导航——069派发域；此前读回通道问题已以像素oracle解决） | next_responsible_role: work（069交付后两叶一轮闭环——oracle与流已就绪）

2026-11-08 round33 判定（六run矩阵ws-ui-vm-45..50，全部实测，证据留t03）：

- **主题态读回通道建成（像素直证）**：autoui_state格式探查让位于PIL像素计数——主题底色为精确hex字面量（theme_body_of：sepia=#f4ecd8/dark=#1f2430/light=亮token），PNG无损截图按期望色±6精确计数即三态分类。PIL 12.3.0本机可用；shot()加src读取4次重试+响应全文证据；W-09/07段except带traceback落盘。
- **run50像素证据（离线PIL复算）**：亮基线w09-reading-light.png=bright 98.3%（1007000/1024000）✓；**切暗后w09-reading-dark.png=精确#1f2430占34.5%（353252px）——暗按压经MCP（抽屉内主题按钮）实际生效**✓。positive finding再加一：抽屉内按钮MCP派发正常；reading页失效面=循环节点onclick（TapParagraph）+导航类（link Library MCP不导航、←invoke切暗后不导航——run49/50实证）。
- **两叶残断定位**：reading-shell-theme-independent/theme-restart的oracle与流全部就绪（像素三证+重启持久），唯一残断=切暗后回家导航步骤（run49/50 shelf not reached）——069派发域。诊断增量：shot路径误删自查（46-48三轮+traceback定位）、shot-probe-01隔离探针（reading页截图管线本身无恙）。
- **host-family-mode-roundtrip/solarized-light**：维持具名pending（宿主主题切换面未定位）。
- **其余**：W-04稳定5绿1红（cold 15.8-18.6s）；batch-cancel六连绿；select-filtered-all-pages七连绿。
- **状态**：T-03继续；§10无新增待答（具名红owner：069×3、995×2）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03/T-04/T-05消费轮：**069消费验证成功**——详情腿修复实证（W-05四叶两轮稳定绿+canary归零）；**cold首次破预算14.62s但band骑跨**（14.62/16.66）；canonical_ok re-land为cold/503剩余杠杆） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **280f4e7**（消费适配：窗口还原模式/shelf前置守卫/状态循环按可见label/W-06故障隔离/截图src重试） | dependency_revisions: **auto-ui@258bbd52（069，master）+ auto-lang@36b5fbd4a（995，master）——兄弟检出已换pin**；工具=**reader-069-ui.exe（7ffb3f937bb6b699**，t04/toolchain-target新构建，替6ce87feb）；驱动=t01冻结auto.exe（cb31bc2a，**重建被PLAN-062后续会话在main auto-ui的未提交WIP阻塞**——drain_resource_releases/ResourceRelease trait/enum半成品，E0277×13，已surface待其owner落地） | task_ids: T-03进行中 | evidence: t03/{ws-ui-vm-51..55-consume069,shot-probe-01}+t04/{reader-069-ui.exe,build-auto-newpin.log} | blockers: 见剩余问题清单 | next_responsible_role: work（canonical_ok re-land→cold/503闭环；group-delete kept缺陷调查；W-09导航残断随069后续）

2026-11-08 round34 判定（消费验证五run矩阵ws-ui-vm-51..55，新工具全门重测）：

- **交付核验**：069=auto-ui master 258bbd52（archived r1：F1/F2嵌套绑定+单派发4fa4673c、F3路由页类型精确实例解析+route派发oracle 4214340c、**root-state UAF修复bb6eab9a**、F-01/02收尾d0e1a688）；995=auto-lang master 36b5fbd4a（VM json natives parse-30%/stringify-36%、H1-H6 hazard处置、canonical_ok单parse化**参考实现**（probe h8，009侧re-land口径注明——plan-artifacts已随merge清理，仅存plan文件摘要））。
- **069域消费验证成功**：①**RC canary归零**（run51=0，此前单run最高1.7万次边界panic——UAF修复实证）；②**详情腿修复实证**：W-05四叶两轮稳定绿（group-create-rename/membership/tags-state/restart-identities——open_detail×2/3循环、重命名API+UI反映、**冷重启后身份/详情链路完好**）；③F1/F2 typing/query绑定实证（warm-query 193/193稳定）。
- **995消费现状**：工具侧front build吃到VM改进——**cold首次破预算14.62s（run54）**，但band确认轮16.66s（**两run骑跨15s线，不以单run宣称**）；995自陈e2e用旧工具故未见改善，本round新工具使其显现。剩余杠杆=**canonical_ok re-land**（995明确口径：prefs POST 7.7-8.1s的重建比较×2消除由009自施——本轮remove-restore 503与该热点同源，re-land为下单元）。
- **新发现：group-delete-keeps-books kept=False两轮确定性复现**（gid_gone✓ books=1000✓ 但成员书group_ids仍含已删gid——删组悬挂引用，产品缺陷候选，009 catalog.at域，待专项调查）。
- **维持具名**：W-07五叶（TapParagraph快照缺失——069未覆盖渲染投影域）；W-09两叶（切暗后←/Library回家导航不提交——069派发域残留）；host主题两叶（宿主切换面未定位）；W-03 picker腿未动。
- **gate鲁棒性增量**（280f4e7）：新工具窗口最小化跳过截图→uia restore模式；W-05 shelf前置守卫；详情页状态按钮label=当前态（打开即reading）→按可见者循环至reading；W-06各叶独立try+select_mode兜底关闭+收尾全量restore。
- **状态**：T-03继续；§10无新增待答；剩余问题均有归属（re-land=009下单元、kept=009调查、导航/投影=069后续、宿主主题=运行时定位）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03消费轮2：**canonical_ok re-land落地（dc29015）——prefs POST实测7.0-8.3s→2.2-3.4s（-68%）**；read-contract 26/26+source_unchanged；cold band待静窗口复测） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **dc29015**（catalog.at：canonical_ok单parse内联化+prefs写路径单parse流+catalog_commit_trusted隔离） | dependency_revisions: auto-ui@258bbd52/auto-lang@36b5fbd4a（兄弟）+工具7ffb3f93+驱动cb31bc2a（冻结） | task_ids: T-03进行中 | evidence: t04/{read-contract-reland,build-auto-newpin.log}+t03/{ws-ui-vm-56-reland}（组件计时对照：55 vs 56 app.log） | blockers: cold band待静窗口（本轮24.65s为负载噪音窗）；tags-state状态循环负载下偶发（54/55绿/56红）；kept=False三连待调查 | next_responsible_role: work（静窗口cold band两run+kept调查；W-09导航/投影随069后续）

2026-11-08 round35 判定（re-land实施+组件级对照）：

- **canonical_ok单parse化re-land落地（dc29015，995消费）**：①canonical_ok内联重写——一次parse供语义检查+三段物化（**方言约束拦截记录：动态值不可跨函数边界（T-02冻结实测）**，段构建必须内联不可拆函数——首版拆函数设计被此约束否决后内联重写）；②prefs写路径单parse流：parse→语义→段物化→canonical判定与段输出共享；canonical→**catalog_commit_trusted**（组装免重建比较门，canonical-by-construction：段序列化器恒同+语义字节门先行）；非canonical但valid→旧重建路径走全门（负例具名拒绝行为保持）；③其余调用方（metadata/位置写等）一律维持catalog_commit全门，变更面仅prefs热点路径。
- **组件级实测对照（app.log，负载鲁棒）**：prefs POST **PRE(run55)=8191/7507/6902/8311ms → POST(run56)=2579/2587/2788/2520/2479/2754/3435/2315/2467/2153ms（-68%）**；catalog GET维持~2.3-2.9s（其内canonical_ok为字节验证固有面——重建即验证，进一步削减需哈希旁路类设计变更，未在本口径内）。
- **等价验证**：read-contract门**26/26 PASS+source_unchanged=true**（千册ID集/章节读回/损坏拒写/原件保持/还原——数据腿全绿）；负例路径具名拒绝保持（语义非法→valid_catalog具名或语义校验失败具名；valid但非canonical→旧重建路径全门）。
- **冷band诚实结论**：本轮实测24.65s为**负载噪音窗**（对照run54静窗14.62s）——band结论须静窗口两run，留待下轮夜间窗复测；组件级-68%为re-land效果的主证据。
- **本run其他**：membership member_line=True转正；tags-state状态循环在负载下偶发超时（12s poll vs prefs写延迟，54/55绿——具名flaky，非re-land回归）；restart-identities级联于status未达reading（同源）；group-delete kept=False三连（维持待调查）；W-09两叶维持069导航域。
- **状态**：T-03继续；§10无新增待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-04/T-05/T-07续：**kept=False定案=非产品缺陷**（harness级联：remove-restore 503异常路径漏restore+1000硬编码——run60证据转储bid_gids=['group-a']洁净+group-delete PASS）；W-08五叶harness落地（geometry rect精确/AX PASS/键盘通道送达）；cold band静窗不可得具名） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **2a23647**（group-delete证据转储+pre-state断言+remove-restore异常还原+W-08五叶+ps1四模式与模式门控元素解析） | dependency_revisions: auto-ui@258bbd52/auto-lang@36b5fbd4a+工具7ffb3f93+驱动cb31bc2a（冻结） | task_ids: T-03/T-04进行中 | evidence: t03/{ws-ui-vm-57..60} | blockers: cold band静窗不可得（今夜背景负载18.5-41s展布，CPU静窗判据不满足）；W-09导航/W-07投影=069后续；tags-state负载flaky具名 | next_responsible_role: work（静窗band复测；W-08控制可见性断言对齐页态；W-11视觉门）

2026-11-08 round36 判定（四run矩阵ws-ui-vm-57..60；57/58因本会话误并行互染作废不计band，59/60串行有效）：

- **②kept=False定案（证据转储定谳）**：run60 `gid_gone=True books=996==996 kept=True bid_present=True bid_gids=['group-a']`——**产品删组剥离语义正确**（后端组删除对全部书条目剥离该gid，代码+实证双确认）；round34的"产品缺陷候选"判断**撤回**。真因=harness级联：remove-restore的503异常路径漏restore致3本未还原→catalog 997≠1000→组删除断言硬编码books==1000失效。修复：remove-restore异常路径也restore+组删除断言改本叶前置态pre_del_n。
- **③W-08 harness落地**：五叶全实现并实跑——system-accessibility **PASS**（窗口身份=图书阅读器+系统树31元素+真实输入三证：本会话UIA invoke/click/restore/key实际驱动）；wide/narrow-geometry **MoveWindow rect精确(1200,800)/(480,900)**（控制可见性断言失败=AX导航后页态为shelf而断言读页控制——对齐修复下轮）；键盘TAB通道=SendInput送达（FOCUSED=窗口级，应用内焦点步进不可观测——008同款环境先例，键盘两叶具名pending）；ime-composition维持环境pending。
- **①cold band：静窗不可得具名**——今夜四轮18.54-40.96s展布（含本会话并行失误互染57/58作废），CPU静窗判据不满足；re-land效果以组件级证据为准（round35 prefs POST -68%），cold叶band结论留真静窗两run。
- **其余**：W-05核心绿维持（group-create-rename/membership两轮绿）；tags-state负载flaky再现（56/60红，54/55绿——具名）；W-09导航维持069域。
- **状态**：T-03/T-04继续；§10无新增待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-05/T-07续：**W-11视觉门phase-1落地（e00e04f）——11叶绿**（S12×4像素dark/S09×2/S10×2/书架wide-light×4）；S06 hop状态间隙具名；S01空库/S08 picker/S11投影/书架dark=具名pending） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **e00e04f**（W-11段：状态矩阵流+robust回家守卫+S10诊断转储+S06 hop重试+逐态截图归档） | dependency_revisions: auto-ui@258bbd52/auto-lang@36b5fbd4a+工具7ffb3f93+驱动cb31bc2a | task_ids: T-05/T-07进行中 | evidence: t03/{ws-ui-vm-61..64-w11}（w11-*.png逐态截图+w11-traceback+S10抽屉dump） | blockers: S06/S07及narrow/dark变体=S05后shelf状态间隙（first_card 45s重试仍空——证据w11-traceback）；S01空库mini-session未实施；S08/S11/书架dark=域依赖 | next_responsible_role: work（S06 hop状态间隙诊断→剩余可达叶；S01空库session；W-12聚合门）

2026-11-08 round37 判定（四run矩阵ws-ui-vm-61..64，W-11 phase-1）：

- **绿11叶**：S12-wide/narrow-light（阅读主题面板）+S12-wide/narrow-dark（**像素dark=精确#1f2430 26291px**——w09像素oracle复用）；S09-wide/narrow-light（目录抽屉）；S10-wide/narrow-light（搜索面板+命中计数——run62诊断转储后修复）；S02/S03/S04/S05-wide-light（网格卡行/列表行/即时过滤/批量条已选=191）。
- **S06 hop状态间隙具名**：S05序列（清选择/退选择/清query）后shelf快照结构性缺row[for:book]（run63单发即空、run64 45s重试仍空——非瞬态reload间隙；traceback+现场留存）。S06/S07及全部narrow/dark下游变体（约15叶）待此间隙诊断后一轮补齐。
- **具名pending**：S01空库（独立空数据mini-session未实施）；S08导入反馈（picker域）；S11选区弹层（069投影域）；S02~S08书架dark（宿主family+mode面=W-09 pending）。
- **其余维持**：W-04稳定5绿1红（cold 18.5-25.7s负载窗）；W-05五叶全绿（run62：kept修复+状态循环修复双双稳定）；W-08五叶维持（AX PASS/geometry/键盘pending）；remove-restore 503（DELETE路径热点，未在本轮re-land面）；W-09导航两叶维持。
- **状态**：T-03/T-05/T-07继续；§10无新增待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-07续：W-11诊断轮（2dfb1c5）——**S06hop根因定谳=1200×800响应式布局卡容器row→col**（run65转储实证），first_card/card_rows_n双匹配修复后hop通过；新断点=reading→detail←导航偶发不达（069派发域）） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **2dfb1c5**（row|col双匹配+S06hop失败标记转储+robust回家守卫+S06重试） | dependency_revisions: 同前（工具7ffb3f93/驱动cb31bc2a冻结） | task_ids: T-07进行中 | evidence: t03/{ws-ui-vm-65-w11diag,66-w11}（w11-S06hop-fail-snap.txt定谳转储） | blockers: S06/S07=←导航偶发不达（069派发域，与W-09/W-07同族）；S01空库mini-session待实施；S08/S11/书架dark域依赖 | next_responsible_role: work（S06/S07随069派发修复一轮补齐；S01空库session；W-12聚合门）

2026-11-08 round38 判定（两run矩阵ws-ui-vm-65/66，W-11诊断）：

- **S06hop根因定谳（run65转储实证）**：1200×800响应式布局下书架卡容器=**col [for: book, N = <vmref>]**（大窗默认尺寸=row）——first_card/card_rows_n正则只认row致45s重试必败。修复=row|col双匹配（2dfb1c5），run66实证hop通过（流程推进至S06编辑步）。
- **新断点（069派发域同族）**：S06步reading→detail的←invoke在1200×800偶发不达（run66：'编辑'不在场=未离阅读页）——与W-09回家失败/W-07 TapParagraph同属reading页派发/投影族，归069后续。
- **W-11绿维持12叶**（S12×4/S09×2/S10-narrow/S02-S05-wide-light×4+AX跨域实证）；S10-wide本run偶发（搜索面板超时，负载相关，具名）。
- **状态**：T-07继续；§10无新增待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-05/T-07续：**S01空库mini-session落地+具名pending sweep+早期窗口强制布局**；run67-70撞**桌面锁屏环境墙**（008已记载）——band与W-11验证暂停待解锁） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **60db7e0**（S01空数据respawn+hero轮询+具名pending sweep+_respawn守卫/logf保活+早期MoveWindow强制布局+ps1标题匹配窗解析） | dependency_revisions: 同前 | task_ids: T-05/T-07进行中 | evidence: t03/{ws-ui-vm-67..70} | blockers: **桌面锁屏**（run70中后段全部截图跳过+导航失败——008已记载环境限制：真实输入族与窗口族暂停，解锁后即刻可跑）；cold band静窗亦被其污染 | next_responsible_role: user（**解锁桌面会话**）→work（解锁后：S01验证+band两run+W-11剩余叶一轮收口）

2026-11-08 round39 判定（四run矩阵ws-ui-vm-67..70）：

- **S01空库mini-session落地（60db7e0）**：空数据目录冷启（fixture还原三段式会话切换）→S01两尺寸light态+截图；hero轮询修正（'导入书籍'工具栏常在不可作装载判据→'从电脑中选择'hero文案）；具名pending sweep（S08 picker/S11投影/书架dark宿主域/S01-dark——20叶如实落record不留无名缺失）；_respawn守卫（旧proc自退出后q写入OSError 22——run68实证）+logf句柄保活。
- **桌面锁屏环境墙（本round主发现）**：run70中后段全部'window size is zero (minimized or not yet laid out)'截图跳过+导航失败——与008计划记载的桌面锁屏环境限制逐字吻合（LogonUI下真实输入族/窗口族全部暂停，008当时同因暂停S02~S12参考态采集与W-11视觉对照）。今夜band四轮18.5-41s展布与导航偶发失败同源（锁屏前后混合窗口）。**008先例：解锁后驱动脚本即刻可跑**。
- **早期窗口强制布局**（对新工具窗口摆放不定）：TargetPid=0按标题匹配根子窗（ps1新增）+MoveWindow显式尺寸强制WM_SIZE触发布局——ShowWindow不足以治运行时零布局态（run70实证）。
- **run67正面**：reading-shell-theme-independent首次PASS（导航间歇缓解实证）+theme-restart抓到**真实产品发现**（重启后主题回light——阅读状态持久化不含主题，具名待查）。
- **状态**：T-03/T-05/T-07继续；§10无新增待答；**阻塞=桌面锁屏（环境域，须用户解锁）**。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-05/T-07续：**解锁后复验**——绿叶全复现（W-05三叶/S02-S05-wide/S09-narrow/S10-narrow/S12×4/AX/kept）；W-11'编辑'断点**解锁后依旧**=非锁屏所致，坐实069派发域间歇；tags-state负载flaky持续；S01 oracle二次解包修复（a93ccf0）待下轮验证） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **a93ccf0**（S01 books API包装串二次解包+快照转储） | dependency_revisions: 同前 | task_ids: T-03/T-05/T-07进行中 | evidence: t03/{ws-ui-vm-71,72-final} | blockers: S06/S07 hop+W-09导航=069派发域间歇（解锁后依旧复现——非锁屏，定谳）；theme-restart=主题不持久（产品发现）；tags-state=负载flaky；S01=oracle修复待验 | next_responsible_role: work（S01验证一轮；剩余叶随069后续）

2026-11-08 round40 判定（两run矩阵ws-ui-vm-71/72，解锁后复验）：

- **解锁后绿叶全复现**：W-05三叶（group-create-rename/membership/group-delete-keeps-books含kept=True）、S02-S05-wide-light×4、S09/S10-narrow、S12×4像素、system-accessibility——**消费矩阵稳定面成立**。
- **关键定谳：W-11'编辑'断点解锁后依旧**（run71/72同败）——非锁屏所致，**坐实069派发域间歇**（reading→detail←导航偶发不达）。同run内W-05的back_to_shelf（'← 书库'invoke）多次成功——失效面收窄至**reading页顶栏←（短导航）**。
- **tags-state持续flaky**（71/72红：status循环在当前延迟 economy下不稳定；54/55/62绿）——具名，候选修=状态断言轮询窗口放宽或循环上限提高。
- **theme-restart产品发现维持**（run67：重启后主题回light——阅读状态持久化不含主题）。
- **S01**：mini-session机制运行正常（空数据会话+还原链），oracle的books API包装串解包缺失已修（a93ccf0）——下轮一轮闭环。
- **状态**：T-03/T-05/T-07继续；§10无新增待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-03/T-04/T-05/T-07/T-09续：**round41收尾序列三项全闭环+W-12聚合门落地**——①S01二次解包修复验证生效+oracle按产品真相定稿（run74双尺寸light绿）；②tags-state轮询放宽落地+根因定谳=catalog写路径503（995域，非轮询窗）；③W-08页态对齐run73/74双run绿；W-12四真实对照全绿+W-08×6/W-11×48接线+三首轮判定修复；静窗band定谳=冷载17.29s@CPU0%仍超预算——方差与负载无关） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **8702e90**（链：103512a=tags-state轮询放宽+W-08页态对齐→2deee9a=W-12对照实现+清单接线→b1dd8d9=S01 oracle定稿→8702e90=W-12首轮判定修复[逐case解析/数据变异腿序/W-07无名缺失]） | dependency_revisions: 同前（驱动auto.exe cb31bc2a冻结/工具reader-069-ui.exe 7ffb3f93/兄弟auto-ui@258bbd52+auto-lang@36b5fbd4a/man 03bb65e/down 58ea33f6/web bf72baab） | task_ids: T-03/T-04/T-05/T-07/T-09进行中 | evidence: t03/{ws-ui-vm-73-round41,ws-vm-baseline-04-w12,ws-ui-vm-74-band} | blockers: 995写路径503（tags-state状态写/restart-identities下游/batch-remove-restore三连同源）；069派发域间歇（'编辑'断点杀S02n-S11变体+S06-wide本run偶发/W-09导航）；W-12三旧门=029 cohort耦合（verify_epub_product.check_cohort_desk硬绑029 landing+plan-029 archived+doc-surface工具——需自身修复轮，不能在009 cohort冒充绿）；W-08键盘两叶+IME=环境域；W-11 dark=宿主family+mode域；picker族=真实picker域；cold band=冷载经济学骑跨预算（见判定） | next_responsible_role: work（W-12三旧门029 cohort修复轮→epub-gate/theme-gate/old-reader-gate真实接线；069/995交付后回归tags-state/W-07/S06族；宿主主题域随W-09）

2026-11-08 round41 判定（三run矩阵：ws-ui-vm-73-round41 + ws-vm-baseline-04-w12 + ws-ui-vm-74-band）：

- **③ W-08页态对齐闭环**（103512a）：AX书架富树导航后恢复阅读页（首卡→'☰ Contents'）再断言——run73/run74连续两run wide-geometry `rect=(1200,800) 控制四件在场=True`+narrow-geometry `rect=(480,900) True`（run72双红定谳的页态错位修复实证）；system-accessibility维持PASS（31元素树+真实输入三证）；键盘两叶维持窗口级FOCUSED具名pending（008同款环境先例，应用内焦点步进不可观测）。
- **① S01闭环**（a93ccf0验证生效+b1dd8d9 oracle定稿）：run73实证unwrap修复生效（`API空库=True`，run72 AttributeError消失）；run73同轮暴露oracle终判据缺陷——**分页条cache_ready即渲染，'下一页'在0本时也在场（禁用态）**，产品源码bookshelf.at:292-302实证；oracle改为空库三truth=API books==0+导入按钮在场+分页真相`第 1 / 1 页`+无`.CardClick`真实书卡（Demo卡=`.OpenDemo`带"示例数据"标注头，bookshelf.at:534-538）——run74 **S01-wide/narrow-light双绿**（dark=宿主域具名pending维持）。
- **② tags-state根因定谳**（103512a放宽+run73/74证据链）：轮询窗12→30s/终读回15→30s落地后run73仍红且`tag_核心=True status=reading:False`——**30s窗×3循环仍不达=非轮询窗问题**。源码定谳（book_detail.at:615-622）：CycleStatus=本地.status立即翻转+异步POST set_status；本轮POST路径503（与batch-remove-restore三连503/batch-cancel exc 503同源同窗）→写失败后UI与服务端状态错位→按错位label继续循环永不落reading；restart-identities红=其下游（cold读回status≠reading，其余gid/member/tag/ui全True）。**具名阻塞迁移至995写路径503域**（已具名项），轮询窗不再是绑定约束；54/55/62绿窗=503缺席窗。
- **W-12聚合门落地**（2deee9a+8702e90）：十叶中八叶真实生产——**四对照全绿**（missing-case/duplicate-case红→还原=validate_cases真语义具名finding；wrong-cohort=validate_report真语义具名wrong_cohort；occupied-port=真实占口bind具名拒绝`os error 10048`日志+释放后同端口服务up）；data-mutation=import真书+catalog版本篡改具名拒绝+字节保留+还原读回ok全链已证（cover腿run首轮404定谳=篡改窗口内端点不可用，腿序修复8702e90待下轮复跑）；new-workspace-gate/full-required-set=收敛追踪器如实FAIL（在册非PASS/缺例102，域阻塞族在册）。清单接线：W-08×6+W-11×48叶入GATE_UI_VM_MAP。**首轮判定三修复**（8702e90）：门exit≠0误杀绿case（逐case解析替代）、数据变异腿序、**W-07无名缺失**（中断时五叶静默缺席→具名FAIL+阻断留证，run74实证生效）。
- **静窗band定谳**：run74于CPU 0%真静窗冷载**17.29s仍超15s预算**（对照：run73有载14.6s PASS、baseline-04 gates窗19.37s）——**冷载方差（14.6-19.4s）与ambient负载无关，"静窗不可得"假设被数据推翻**；预算vs冷载经济学（两阶段books/catalog+缓存构建）张力为真实性能面，归T-03后续（非harness问题）。
- **本轮绿叶面**：W-04六叶（run73 cold 14.6s PASS+grid/list/warm×3+select跨页全选）+batch-cancel+group-create-rename/membership/group-delete-keeps-books（kept=True）+AX+geometry×2+S01×2（run74）；五数据门129 case全绿（baseline-04：view-pipeline15/read-contract26/cached-view47/bulk11/transport30）。
- **状态**：T-03/T-04/T-05/T-07/T-09继续；§10无新增待答；W-12三旧门（old-reader/epub/theme）029 cohort耦合为下轮work项。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**W-12三旧门029 cohort修复轮闭环**——cohort desk重绑定+epub验证器兄弟pin/启动旗标适配+theme门cohort重绑定，epub gate vm档009 cohort端到端跑通（not_run=0，数据族6腿+resource-gate全绿），theme门vm腿FB/FR双轮绿，两旧门接入清单整门叶如实FAIL，W-12 harness自有叶全绿（data-mutation cover uri来源修复+独立探针+manifest内PASS）） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **190f731**（链：52d2054=cohort desk重绑定→4740692=theme门重绑定→19b4d78=兄弟pinning+崩溃护栏→8f9d33b=desk根默认→d24a288=vm boot旗标适配→9d6d86a=theme vm boot适配→89d8fad=两旧门接线+theme results.json协议→d991903=extra_env类型→190f731=cover uri来源） | dependency_revisions: 同前（驱动cb31bc2a冻结/工具7ffb3f93/兄弟auto-ui@258bbd52+auto-lang@36b5fbd4a） | task_ids: T-09进行中 | evidence: t03/{epub-gate-vm-01..05-round42,bootprobe-*,theme-gate-01/02,w12-cover-probe-01,ws-vm-baseline-05..07-w12legacy,ws-vm-baseline-07-w12final} | blockers: epub-gate叶FAIL=10×CDP工具链域GAP（007已录：WebView2调试端口不开放）+4具名FAIL（P-02.load-chain asset腿/P-02.asset-independence/P-09.import-bounds两旧例E-04+E-05/P-12.old-gates证据年龄109.8h）；theme-gate叶FAIL=F腿（run1=reading派生theme哨兵缺于autoui_state文本/run2=detail导航不达——069派发域+状态格式待查）；old-reader-gate=vue档未接线（vue boot未测，下轮）；995写路径503/069派发域/宿主主题域/picker族维持 | next_responsible_role: work（old-reader-gate vue档接线+epub P-02资产两腿/P-09旧例诊断；069/995交付后回归）
2026-11-09 round42 判定（修复链8提交+epub门5run+theme门2run+独立探针+manifest三run收口baseline-07）：
- **cohort耦合三连修复定谳**：①desk硬绑029（archived status记法漂移+主检出HEAD==029 landing+doc-surface工具串）→重绑现役真集（archived目录位+pin集{029,009兄弟258bbd52}+r7-t19谱系+autoui现役接口串），判别力保留（异cohort仍FAIL）；②epub验证器spawn未设兄弟根→解析主检出auto-lang拒绝009 catalog.at（type mismatch）→group_env五兄弟无条件pin；③`--no-merge`旗标在冻结驱动cb31bc2a上破坏Rust后端生成（bootprobe A/B：no-merge FAIL vs --server vm -B -F PASS）→两验证器vm boot全部适配harness已证形态。
- **epub gate 009 cohort状态（epub-gate-vm-05，全量跑）**：**not_run=0端到端可跑**——P-01四腿（desk/backend/window/mcp）+P-04.data-oracle+P-05.v1-compat/v2-anchor+P-06.data-coldrestart+P-08.mutation-matrix+P-09.resource-gate+P-10.data **10腿PASS**；10 GAP=vm CDP工具链域（007已录同族，非产品缺陷）；4 FAIL具名待诊断（P-02资产两腿/P-09.import-bounds=旧套件E-04超限+E-05明zip拒绝两例/P-12.old-gates=oracle工件年龄109.8h超窗）。
- **theme门009 cohort首采（theme-gate-01/02）**：**FB（坏digest具名拒绝+保旧light #ffffff精确+日志grep具名行）与FR（重开采纳#09090b精确）两轮稳定绿**；F腿具名（host派生dark_mode:true哨兵已过，reading默认theme哨兵缺于autoui_state文本+detail导航偶发不达——W-09宿主域+069派发域交叉）。
- **W-12收口（baseline-07）**：harness自有叶**7/8绿**（四对照+occupied-port+data-mutation含cover sha检出/还原+new-workspace-gate按叶真值）；epub-gate/theme-gate整门叶如实FAIL（exit1，具名清单入detail）；old-reader-gate=not_run（vue档未接线，具名）；full-required-set=FAIL 76在册（收敛追踪器如实）。五数据门exit0（129 case）；ui-vm 75 case含W-07五叶具名FAIL（round41修复生效维持）。
- **状态**：T-09继续；§10无新增待答；W-12剩余=old-reader-gate vue档+epub 4 FAIL诊断+域阻塞族回归。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round43——W-12旧门FAIL诊断+old-reader-gate vue档接线闭环**；manifest收口run被桌面锁屏污染待复跑） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **a334a26**（链：0682703=P-02资产轮询+E-04/E-05期望集适配→a334a26=P-12现跑化+epub-gate-vue接线） | dependency_revisions: 同前（驱动cb31bc2a/工具7ffb3f93/兄弟258bbd52+36b5fbd4a） | task_ids: T-09进行中 | evidence: t03/{p02-asset-probe-01,p09-codes-probe-01,spec-repro-01,verify-sa-vue-round43*.log,epub-gate-vue-01-round43,ws-vm-baseline-08-round43} | blockers: **桌面锁屏（run中后段LogonUI在跑——round39环境墙，须用户解锁）**；manifest内P-12因端口FATAL rc1+epub-vm门P-10连接重置=锁污染；vue档两真实选区域FAIL稳定具名（P-03.reflow-selection events 0→0/P-04.ui-create drag提案未消费——run1与manifest内一致）；theme-gate F腿维持 | next_responsible_role: user（**解锁桌面**）→work（解锁后manifest复跑收口；vue选区两FAIL诊断；995/069交付后回归）
2026-11-09 round43 判定（epub-vue档全量run+standalone三run+四独立探针+manifest run）：
- **P-02资产两腿定谳=启动竞态非产品缺陷**：现役服务探针（p02-asset-probe-01）实证engine-adapter.js 200/text/javascript/21717B含makeBook+mountProbe、manifest.json与repo字节级全等；run5的`asset err 404`=资产生成期窗口（load-chain检查无就绪轮询而asset-independence有）→load-chain补≤60s轮询（0682703）。
- **P-09.import-bounds定谳=旧套件期望码漂移非产品缺陷**：探针（p09-codes-probe-01）实证现役产品对明zip=具名`unsupported`（扩展名前置拒绝，比旧期望decode_error/epub_invalid更前置清晰）、对超限epub=`too_large`（旧名epub_too_large）——拒绝语义完整保留，期望集适配后**verify_epub 22/22全绿**。
- **P-12.old-gates现跑化**：工件年龄oracle（reader-007他计划scope+<24h窗随时间必然腐败）→cohort内现跑verify_standalone（嵌套verify_local/verify_epub/变异红→绿）。三败诊断=环境装配（spec的@playwright/test经npx缓存无法解析用户config import→tests/ pnpm install装配@playwright/test 1.62.1+chromium-1234在位；孤儿端口清理）→**verify_standalone vue 28/28全绿**（round43d）；vm档维持N-003-8具名GAP不冒充。
- **old-reader-gate vue档落地**：vue boot探针实证cohort可跑（backend 22s/front 26s）；epub-gate-vue-01全量run=**not_run 0、29 PASS/3 FAIL**（P-01四腿+数据族+P-02五腿含ui-mount/product-ui/footnote-link+P-03.flow-switch+P-07.search-jump+P-05.visit-ui全绿）；3 FAIL=两真实选区域（P-03.reflow-selection events 0→0 shift-click路径/P-04.ui-create drag2提案未消费——独立run与manifest内两轮一致=稳定具名产品面待诊断）+P-12（已修）。接入GATE_PRODUCERS=W-12.old-reader-gate整门叶。
- **manifest（baseline-08）**：八门全跑（5数据门exit0；ui-vm 70case；epub-vm 424s；epub-vue 961s；theme 57.6s）；**W-12 harness自有叶5/5绿**（四对照+data-mutation维持）；三旧门叶如实FAIL（exit1具名）。**run中后段桌面被锁**（LogonUI在跑——键盘两叶打到`锁屏界面`、cold 18.38s、W-05/W-07退化、epub-vm P-10连接重置、manifest内P-12端口FATAL）=round39已记载环境墙；锁前绿叶面与独立run证据成立，收口manifest待解锁复跑。
- **状态**：T-09继续；§10新增待答=用户解锁桌面会话。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round44——t06冒烟009 cohort适配+b31c7b5；manifest×3（09非复现崩溃/10完成）**；**新具名阻塞=机器反复自动锁屏（~15-20min周期）**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **b31c7b5**（t06冒烟ROOT/驱动/scope/证据路径适配+gate侧T06_EVIDENCE_PATH env化） | dependency_revisions: 同前 | task_ids: T-09进行中 | evidence: t03/{ws-vm-baseline-09/10-round44} | blockers: **自动锁屏（LogonUI每~15-20min新实例——ui-vm门连续两run中段被锁：`锁屏界面`占焦、W-05/W-07退化、cold 18s；50min manifest无法在锁周期内完成ui-vm真实输入门）**——须user解除自动锁屏定时或保持会话解锁约1h；vue选区两FAIL维持（三轮一致）；995/069交付后回归 | next_responsible_role: user（**解除自动锁屏/保持解锁约1h**）→work（收口manifest一条命令即可；其后t06冒烟headed再生成oracle-b证据→P-03/P-04按腿设计转绿路径）
2026-11-09 round44 判定（解锁窗口manifest×3+诊断四探针+smoke适配）：
- **baseline-09非复现异常终止**（exit1、0字节输出、无results——ui-vm spawn窗口死亡；孤儿进程清理后baseline-10带PYTHONFAULTHANDLER+unbuffered完整跑通；死亡点=孤儿auto.exe残留+ui-vm真实UI窗口碰撞假设，未复现即不在案）。
- **baseline-10收口态**：八门全跑；**W-12 harness自有叶5/5绿**（缺例/重复/错cohort红→还原+占口具名10048+数据变异含cover sha检出——跨run确定性复现）；三旧门叶如实FAIL（epub-vm exit1 CDP GAP域/epub-vue exit1两选区FAIL三轮一致/theme exit1 F腿）；new-workspace-gate非PASS=11叶稳定具名（cold 17.74s+995写503族+069派发族+W-09主题+键盘环境域）；full-required-set=76在册如实。
- **锁屏污染证据链**：ui-vm门focus检查读到`ControlType.Pane Name=锁屏界面`（baseline-08 Pid 19540与本run同Pid再 现）→W-07 TapParagraph不可见/W-05 restart-identities退化/cold 18.38s全为锁期采样；锁前数据门+epub/theme门（headless/HTTP面）不受影响照常出证。**ui-vm门在当前代码态的干净样本=run74（b1dd8d9后脚本未再改）**，manifest的ui-vm采样被锁=具名环境条件。
- **events 0→0机理定位**：engine-adapter.js:343——events数组=locator POST回传面（POST失败也计数）；0→0=选区监听未触发。029时代已录headless合成拖选不动（engine可信输入域）；shift-click链同败=同域。腿设计自带oracle-b接受路径（headed真实输入冒烟<6h新鲜+cases.reflow-selection）——t06冒烟已适配009 cohort（b31c7b5），解锁后headed再生成证据即可按腿设计走oracle-b转绿；live路径修复归引擎/输入域后续。
- **状态**：T-09继续；§10待答=user解除自动锁屏。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round45——W-12.old-reader-gate转绿（六/十叶PASS）**；t06冒烟headed 0 failures=oracle-b按腿设计生效） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **b31c7b5**（无新代码——本轮纯证据轮） | dependency_revisions: 同前 | task_ids: T-09进行中 | evidence: t03/{t06-smoke-round45.log,t06-smoke-evidence.json,ws-vm-baseline-11-round45} | blockers: epub-gate叶=CDP工具链域GAP族（7+腿，007已录：WebView2调试端口不开放——跨计划工具链域）；theme-gate叶=F腿派生哨兵（W-09宿主域）；ui-vm门本轮采样=用户侧活动致产品窗口丢失（窗口树现PixPin——需独占桌面~50min出干净采样；干净参照=run74，当前代码态不变）；995写503/069派发族回归待交付 | next_responsible_role: work（theme F腿诊断；epub-vm CDP域随工具链；独占桌面ui-vm采样择机；995/069交付后回归）
2026-11-10 round45 判定（t06冒烟headed+manifest baseline-11，桌面全程未锁）：
- **t06冒烟headed 0 failures**（009 cohort适配后首采）：import/disk-v2/verify-ann/drag2-locate/cross-quote/reflow-selection（font=True真实引文捕获）全PASS——**产品选区→提案→批注回传链在可信输入下完好**；门内live路径失败定谳=纯headless合成输入域（029时代在案），oracle-b证据新鲜落位（cases.reflow-selection=true+p04-ui-create-core=true）。
- **W-12.old-reader-gate转绿**（epub-gate-vue exit0——009 cohort首个全绿旧门）：oracle-b让P-03/P-04按腿设计PASS+P-12现跑28/28维持→vue门32/32全绿。**W-12十叶现状=6 PASS**（old-reader-gate+五harness自有叶）/4 FAIL（epub-gate=CDP工具链域具名/theme-gate=F腿具名/new-workspace-gate=域收敛追踪/full-required-set=收敛追踪）。
- **ui-vm本轮采样=用户侧窗口丢失污染**（非锁屏：LogonUI全程0）：窗树现PixPin+产品窗口标题匹配失效→W-07起快照失卡行、窗口族腿全败——真实输入门需独占桌面；干净参照维持run74（ui-vm脚本当前代码态不变）。
- **epub-vm门**：exit1=纯CDP GAP族维持（P-02资产轮询修复后无新增FAIL——0682703生效）；跨计划工具链域闭合前该叶如实FAIL。
- **状态**：T-09继续；§10无新增待答；W-12剩余=theme F腿+epub-vm CDP域（工具链）+独占桌面ui-vm采样+995/069回归。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round46——独占桌面干净采样run75落地+theme F腿根因定谳（跨计划：auto-ui运行时种子链）**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **b31c7b5**（无新代码——证据+诊断轮） | dependency_revisions: 同前 | task_ids: T-09进行中 | evidence: t03/{ws-ui-vm-75-exclusive,theme-gate-01/state-F.txt} | blockers: theme-gate F腿=宿主策略→阅读页保留字段种子链导航后未达（书架dark_mode=true已种子/阅读页=false；产品派生逻辑在位且正确reading_page.at:1439-1443——**auto-ui运行时域，随069+**）；其余维持（995写503/069派发族/键盘环境域/cold经济学/epub-vm CDP域/picker族） | next_responsible_role: work（W-12剩余四叶均为域态：随069/995/工具链交付回归；本plan harness面无缺口）
2026-11-10 round46 判定（独占桌面run75+theme F腿源码级诊断）：
- **run75独占干净采样**：75 case/26 PASS/49 FAIL——无锁屏（键盘=窗口级具名签名非`锁屏界面`）、无窗口丢失；FAIL全落具名域（batch-remove-restore 503+tags-state/restart-identities=995族、W-07五叶TapParagraph+reading-shell/theme-restart shelf不达=069派发族、键盘两叶=环境域、cold 17.67s=冷载经济学、S族36叶=宿主dark域+编辑断点+S10负载flake）——与run73/74轮廓一致，**当前代码态干净参照成立**。
- **theme-gate F腿根因定谳**（state-F.txt转储+源码）：书架dark_mode=true已种子（壳像素#002b36过）、阅读页theme=light且theme_explicit=false——**宿主策略→阅读页保留字段dark_mode的种子链在页面导航后未达**；产品侧派生逻辑在位且正确（reading_page.at:1439-1443 `!theme_explicit && dark_mode → theme=dark`），非本仓缺陷——**auto-ui运行时域（069兄弟+）**，跨计划具名随其交付回归。
- **状态**：T-09继续；§10无新增待答；W-12十叶=6 PASS+4域态FAIL（epub-gate=CDP工具链域/theme-gate=F腿auto-ui域/new-workspace-gate+full-required-set=收敛追踪器）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round47——995/069消费回归轮：交付确认+重建+隔离归因+cohort决策**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **b31c7b5**（无新代码） | dependency_revisions: **变更——驱动重建=auto-man@03bb65e+auto-lang@df55a6289（995交付）+r47解析锁（t01/locks/auto-man-r47-resolved.lock，+174/−98离线最小漂移）→auto.exe e0b6339a…**（describe尾缀dirty=构建期换锁痕迹）；工具维持reader-069-ui.exe 7ffb3f93（auto-ui@258bbd52中间态构建）；兄弟=auto-ui@258bbd52（回退至消费源）+auto-lang@df55a6289 | task_ids: T-09进行中 | evidence: t03/{ws-ui-vm-76-consume-r47,ws-ui-vm-77-isolate-newdrv-oldtool}+t04/{build-auto-r47b.log,build-ui-tool-r47.log}+t01/locks/auto-man-r47-resolved.lock | blockers: **新具名发现（owner=auto-ui）：工具@d0e1a688构建（069终 landing）破坏reader流——batch-cancel'选择'条不可见→级联（12/75），258bbd52中间态构建正常（25/50），需owner在258bbd52..d0e1a688区间二分**；995/069交付未闭合009具名域（run77 fail集≈run75：503族/069派发族维持——write 503与派发断裂为其后框架债，非995/069范围）；其余维持 | next_responsible_role: work（009维持现cohort继续域态回归等待；auto-ui owner消费新发现；995 natives冷载收益已兑现15.74s）
2026-11-10 round47 判定（消费回归三步：pin刷新→重建→隔离归因）：
- **995/069交付状态确认**：两计划均archived/done（069=master d0e1a688，121/0冻结回归+8/8清理；995=df55a6289，批量回归已执行）——009组兄弟pin陈旧（auto-ui@258bbd52早于069终landing、auto-lang@36b5fbd4a早于995交付），消费回归解锁。
- **重建**：驱动=auto-man owned锁+r47离线解析（accesskit无障碍依赖族随df55a6289依赖链进入VM构建）exit0；工具@d0e1a688 exit0（ef71f96a）。仓锁build后还原保持clean；r47解析锁存t01/locks。
- **run76（新驱动+新工具）大幅回退**：12/75 PASS——batch-cancel'选择'条不可见→级联（batch后UI态分叉）、cold 20.29s、park等待膨胀（44s/94s/32s）。
- **run77隔离（新驱动+旧工具）**：25/50≈run75轮廓（26/49），batch-cancel PASS（A=True B=True旧签名）、级联未发生、cold **15.74s（995 natives生效迹象，较run75的17.67s改善）**、唯一delta=S01-narrow-light窗口还原瞬态（PID匹配未中，非oracle败）。**回退归因=工具侧（d0e1a688构建），新驱动行为等价**。
- **cohort决策**：009维持消费=新驱动e0b6339a（995 natives收益兑现）+旧工具7ffb3f93+兄弟258bbd52/df55a6289；工具@d0e1a688回退具名auto-ui owner待二分修复后重消费。
- **关键事实**：995/069交付**未闭合**009的具名域（run77 fail集≈run75——write 503与派发族维持）——round28已知：069的F3/F4（route_id/合成派发根因）为T-00有界定谳前不实施项；write 503为069后框架债。009剩余域态回归的解锁仍待这些后续框架交付。
- **状态**：T-09继续；§10无新增待答。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round48——picker harness三版迭代+两映射+theme SL接线落地；picker叶验证被两间歇故障夹击=具名收口**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **5857cdf+cd8fede+b31c7b5系列**（uia_act dialog-open/dialog-type两模式+harness picker段8叶+transport两映射+theme SL接线+marker修复） | dependency_revisions: 同round47（驱动e0b6339a/工具7ffb3f93；兄弟258bbd52/df55a6289后回退36b5fbd4a→最终85043223考古后未定） | task_ids: T-09进行中 | evidence: t03/{picker-probe-02..18,picker-demo-01..04,ws-ui-vm-80..86-picker} | blockers: **①驱动e0b6339a后端间歇死亡（4/5运行batch区后死亡；旧cb31bc2a=0/5；漂移源=accesskit族依赖进入VM构建——auto-lang/995后域）②对话框生成flake（完整harness上下文4/4生成、最小会话0/4——根因未定谳）③IFileDialog文件名框=DirectUI无HWND Edit（probe-13 DIAG）——纯UIA ValuePattern通道已建未端到端验证** | next_responsible_role: work（picker叶=纯UIA通道待稳定cohort上端到端验证；accesskit漂移崩溃与restore崩溃具名auto-lang/995后owner；W-01×3+metadata×2未阻Leaf续）
2026-11-10 round48 判定（picker通道三版迭代+最小demo四轮+全矩阵六run）：
- **用户协助协议定谳与放弃**：用户手点对话框（round30先例）可行但无法接入manifest的gate-producer协议（gate在无人值守语境运行）——改全自动通道迭代。
- **通道三版**：①WM_SETTEXT（run80：对话框搜索框也是Edit类且Z序靠前——误设致Open空跑+宿主窗口消失）②SendInput（SetForegroundWindow前台锁拒绝——用户实观"对话框开着无输入"）③**纯UIA ValuePattern**（SetValue+Invoke，零焦点/零键盘/零HWND消息——已提交，端到端未验证）。
- **定谳一（对话框生成域）**：完整harness上下文4/4生成（run80/82/84+demo-01用户实观），最小fresh会话0/4（probe-12/15/16/17+demo-03/04全窗口差分扫描40s无新窗）——根因未定谳（长会话上下文依赖？），具名。
- **定谳二（驱动域）**：e0b6339a（accesskit族锁漂移重建）后端间歇死亡4/5（run81 batch区/run85 boot卡死/run86 S01后拒绝连接）vs旧驱动0/5——**漂移依赖入VM构建的回归，owner=auto-lang/995后**；cb31bc2a字节不可复现（t01构建锁未存档——教训已录：构建须存实际解析锁）。
- **本轮已落非阻塞项**：transport两映射（inflight-cancel/cover-write-recovery，case语义精确同构）+theme SL接线（W-09.solarized-light+roundtrip壳侧；state_post拆-derive子case）+picker harness全部就位（8叶+session独立会话版）。
- **状态**：T-09继续；§10新增：picker叶验证待①②任一定谳后一轮。
- **移交包已落**（round48补）：plan-009/handoff-autolang/README.md——驱动漂移回归的精确复现命令+锁路径+裁定请求（哪个依赖致死或提供等价锁），交auto-lang会话执行；009侧batch-remove-restore叶的阻塞口径更新为「503注入后drift驱动后端死亡（2/2 vs冻结0/4）」，与995后域同记。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round49——七臂二分裁定消费+H配方落地+三叶新翻转**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **5857cdf系列+picker快速失败**（本轮新码=picker快速失败+gate暂摘+纯UIA通道，见round48链） | dependency_revisions: **H配方落地——auto-ui@d0e1a688+auto-lang@0b3fc9063+驱动82f27bc3（bisect H臂实测82叶零死）+工具7ffb3f93不变** | task_ids: T-09进行中 | evidence: t03/{ws-ui-vm-87/88-h-cohort,ws-vm-baseline-13/14-round49,bisect-autolang/}+handoff-autolang/RESPONSE-bisect-verdict.md | blockers: picker叶=H驱动对话框不生成（PickFiles park 45s无#32770，2/2；e0b6339a上3/3——与teardown-cancel owner-filter修复同包，owner auto-ui；picker-gate已暂摘、8叶如实not_run）；W-09.host-family-mode-roundtrip=F腿壳哨兵本轮败（run48时过——间歇，H bridge域具名）；S族/batch区=069族修复在致死组合捆绑的auto-ui内（auto-ui owner以owner-filter修复后再交付）；theme-gate F-derive=auto-ui种子链域 | next_responsible_role: work（H配方为009消费基线直至auto-ui owner-filter修复交付；其后再消费修复版+picker门接回+manifest终收口）
2026-11-11 round49 判定（H消费两run+manifest两run）：
- **H配方消费验证成立**：run87/88双run **82叶零死亡**；run88 fail集（53）为bisect-H fail集（55）的**严格子集**且零新增——tags-state/restart-identities在pre-995写路径**转绿**（995伤亡叶实际修复）；run87多出的10叶窗口零尺寸级联未在干净run88复现=用户侧窗口干扰定谳。
- **baseline-14三叶新翻转保持**：W-09.solarized-light+W-02.inflight-cancel+W-03.cover-write-recovery全PASS；ui-vm门快速失败生效（77 case/838s不再超时）。
- **manifest矩阵现状**：五数据门exit0；ui-vm门exit1（77 case，H轮廓=具名域）；epub两门exit1（CDP GAP域+选区两FAIL具名）；theme-gate exit1（F-derive=auto-ui种子链域具名+本轮F壳哨兵间歇败）；picker门暂摘（8叶not_run）。
- **W-12十叶**：5 PASS（五harness对照）+5 FAIL（epub-gate=CDP域/old-reader-gate=选区两FAIL/theme-gate=F-derive域/new-workspace-gate+full-required-set=收敛追踪器）——全具名，owner在案。
- **状态**：T-09继续；§10待外部=auto-ui（owner-filter修复+对话框生成flake+种子链）、995后（write 503残余若复现）、W-01参考采集轮。
- **round49补：PLAN-079已立项**（auto-ui@5713cdc3，docs/plans/079-vm-teardown-cancel-owner-filter-picker-spawn-theme-seed.md，r1 drafting）——三缺陷打包（teardown-cancel owner-filter/picker对话框生成/阅读主题种子链），T-01..T-07+AC-01..04+证据锚点全绑，基线d0e1a688；009待其交付后换pin终收口（picker门接回+S族/batch区再消费）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round50——PLAN-079交付消费就绪+终版通道提交；终验证待独占桌面窗**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **dialog-type终版（Win32检测+AttachThreadInput前台化+SendInput，已提交）** | dependency_revisions: **PLAN-079消费cohort——auto-ui@9dd3fc27（009组兄弟已被079终审换pin）+auto-lang@0b3fc9063；本组自有构建驱动8d7dc2cf+工具9514beb6** | task_ids: T-09进行中 | evidence: t03/{ws-ui-vm-89-plan079,ws-ui-vm-90-plan079} | blockers: **机器并行活动（12:31-12:37他会话/用户进程同窗运行）致run90后端拒绝连接中途终止——终验证需独占桌面窗**；picker 8叶=纯UIA检测盲区已修（Win32 EnumWindows终版）待验证 | next_responsible_role: work（独占窗内run91终验证→picker门接回→manifest终收口）
2026-11-11 round50 判定（PLAN-079消费准备+两run）：
- **PLAN-079交付确认**：archived 7/7，master@8389a1e5；009组auto-ui兄弟已被其终审pin至9dd3fc27（=落地内容，可快进master）；终审T-07消费回归已由079会话代执行（82叶零死亡+picker 3连生成[DLG-DIAG]+F-derive/FR-derive翻绿，仪器26aeb35c/1fc06935随scope清理，哈希在案）。
- **本组仪器重建**：驱动8d7dc2cf+工具9514beb6（自有构建，组兄弟9dd3fc27/0b3fc9063）。
- **run89（PLAN-079 cohort全矩阵）**：**全程走完82叶零死亡**——PLAN-079 cohort稳定性首证；picker-mixed-batch/duplicate `dlg=NO DIALOG`=UIA探针盲区（PLAN-079回执line198同判定：对话框在场由host enter/exit+Win32 cancel腿确证）+文件名DirectUI输入限制（其范围外）；picker-cancel（W-02）PASS（Win32通道）。
- **通道终版**（run90）：dialog-type检测改Win32 EnumWindows（#32770可见性已证）+AttachThreadInput绕前台锁+SendInput——run90遭并行活动中途终止（ConnectionRefused；12:31-12:37他会话进程同窗），未获验证。
- **状态**：T-09继续；§10待外部=独占桌面窗（他会话并行活动期间全矩阵无法独占资源）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round52——picker腿移出自动矩阵（用户裁定），picker-gate接回为唯一生产者；run97干净全矩阵；picker_session用户协助两launch未完成（用户离席+机器并行活动）**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **picker段中性化+picker-gate接回（已提交）** | dependency_revisions: 同round50（PLAN-079 cohort：auto-ui@9dd3fc27/auto-lang@0b3fc9063/驱动8d7dc2cf/工具9514beb6） | task_ids: T-09进行中 | evidence: t03/{ws-ui-vm-97-nopicker,picker-session-manual*.log,picker-session-bootdeath-app.log} | blockers: picker 8叶=用户协助会话待用户在场完成（脚本就绪；指引已修正——每导入腿需先点"导入书籍"）；机器并行活动（plan-1005会话17:26仍在跑）致独占验证间歇不可得 | next_responsible_role: work（用户在场时：picker_session重launch→7对话框→manifest baseline-16终收口）
2026-11-11 round52 判定（用户裁定执行：picker腿移出自动矩阵）：
- **用户裁定**：对话框生成flake+DirectUI输入问题反复消耗全矩阵运行——picker腿全部移出自动矩阵，ui-vm矩阵不再按压/轮询（不再烧门超时）；8叶移交picker_session.py用户协助会话（脚本已就绪，每腿600s+独立oracle），picker-gate为唯一生产者接回manifest。
- **run97（无picker全矩阵）**：75叶完整走完零死亡，26 PASS/49 FAIL=H轮廓一致（S族/batch/W-09域态维持；tags/restart本轮503抽签回Fail——间歇）。
- **picker_session两launch未完成**：①用户离席全腿超时②③两次boot后数秒后端静默死亡（app.log无panic截断，证据已存t03/picker-session-bootdeath-app.log）——**机器并行活动（plan-1005会话同窗运行）干扰嫌疑**，非cohort定谳；指引修正=每导入腿需先点"导入书籍"（原指引缺失该步）。
- **状态**：T-09继续；§10待外部=用户在场完成picker_session（脚本+指引就绪）→manifest终收口。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round53——picker_case逐用例跑通前两腿（mixed-batch PASS+duplicate-bad PASS），cancel-w02具名取消态未观测（点击动作脚本侧不可证实），封面三腿待用户**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **picker_case.py逐用例执行器+断言三轮修正（original_path全路径匹配/detail端点题名解析/managed存在性断言/确定性夹具/state变量面取消断言）——全部已提交** | dependency_revisions: 同round50（PLAN-079 cohort） | task_ids: T-09进行中 | evidence: t03/{case-mixed4..9.log,case-dup.log,case-cancelw02*.log,picker-uia-dump-r92.txt,picker-session-bootdeath-app.log} | blockers: cancel-w02=对话框确认弹出后60s内import_results状态面未现"已取消文件选择"（点击动作脚本侧不可证实——toast时长/是否点击均不可观测）；封面三腿+cancel-w03待用户在对话框操作 | next_responsible_role: work（用户在场时picker_case逐用例补跑剩余5腿→manifest终收口；观测通道改进=若state面永不出现则具名断言降级为count不变+无导入POST，或以宿主日志grep为证——待下一轮定）
2026-11-11 round53 判定（picker_case逐用例验证）：
- **picker-mixed-batch PASS**（new1=True bad_absent=True managed_ident=True，0.1/0.2s即中——书已在库）：断言三轮修正定谳=①picker导入的original_path为**完整所选路径**（非import-bytes的file:前缀）②catalog条目仅含覆盖字段，title/original_path须**detail端点解析**③managed身份=存在性断言（跨跑同名书积累为共享数据目录设计；夹具确定性化后sha稳定）。用户对话框导入全程真实（含epub_invalid正确拒绝）。
- **picker-duplicate-bad PASS**：alpha唯一（不重建）+new2入库+bad缺席。
- **cancel-w02 FAIL（本轮真态）**：Win32确认对话框弹出后，60s×1s轮询autoui_state的import_results未现"已取消文件选择"——本数不变✓。可能=用户未及点击/toast时长短于1s采样/state面另有覆写——脚本侧不可判别。改进项已记（宿主日志grep或取消POST探针——下一轮定）。
- **状态**：T-09继续；§10待外部=用户在场完成cancel-w02（点取消）+封面三腿（粘贴三路径）+cancel-w03（点取消）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round54——cancel-w02根因定谳：对话框生成flake实证（独立Win32扫描70s零#32770）——auto-ui宿主对话框生成可靠性缺陷，非测试/用户问题**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **不 变（纯诊断轮）** | dependency_revisions: 同round50 | task_ids: T-09进行中 | evidence: t03/{case-cancelw02*.log,cancel-diag.log} | blockers: **picker腿全部阻塞于同一根因=host对话框生成可靠性（~50%/压，PLAN-079 AC-02在其验证窗3/3、009消费窗~50%——环境/时序敏感，owner auto-ui）**；诊断器=独立Win32 EnumWindows扫描（cancel-diag.log零命中） | next_responsible_role: work（移交包补此发现给auto-ui；009侧剩余non-picker叶W-01×3+metadata×2可先行）
2026-11-12 round54 判定（决定性诊断跑）：
- **对话框生成flake实证**：用户点“导入书籍”（press ok=PickFiles park确认）后，独立Win32 EnumWindows扫描70s（2s间隔）**零#32770**——对话框未生成，非UIA可见性问题（Win32/UIA双通道均无）；非用户操作问题（用户在场）。PLAN-079 AC-02验证窗内3/3生成 vs 009消费窗~50%——生成可靠性对环境/时序敏感，owner=auto-ui。
- **cancel-w02判定修订**：非“用户没点”非“toast观测”——**对话框根本没弹**。本数不变=True（无导入）与此一致。
- **picker_case断言通道现状**：state变量面（import_results）通道本身可用——生成成功时即可观测；本轮未观测=生成未发生的正确反映。
- **对auto-ui移交包的补充**：对话框生成flake（009消费窗~50%）与teardown-cancel错杀（7d3a73aa回归）是**两个独立缺陷**，owner-filter修复不覆盖前者；rfd/IFileDialog spawn路径的可靠性需单独定位（STA/MTA、前台态、线程模型候选）。
- **状态**：T-09继续；§10待外部=auto-ui对话框生成可靠性修复；009侧non-picker未阻叶（W-01×3+metadata×2）可先行。
- **round54补：修复计划已立项**（最初编号080→**重编号PLAN-081**——080与并行会话的080-age-node3d冲突，本计划先提交（10:46）对方后占（11:08）， cooperatively让号；auto-ui@ad9c05da，docs/plans/081-vm-host-dialog-lifecycle-and-s-region-redelivery.md，r1 drafting）——两mode打包（mode A自毁1.1s插桩实证/mode B不生成）+D3 S区编辑链再交付，T-01..T-05+AC-01..04，基线master@8389a1e5；009待其交付后换pin终收口（picker门+S族/W-07消费）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round55——PLAN-081交付消费（run98全程82叶零死亡）+对话框生成flake跨四代cohort实证定性=桌面状态敏感环境依赖**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **picker段恢复（6e7ca0b块，run98）** | dependency_revisions: **PLAN-081消费cohort——auto-ui@7823ced3（master landed）+auto-lang@master(fed006f0d)；本组构建驱动66ece90d+工具7667e0b8** | task_ids: T-09进行中 | evidence: t03/{ws-ui-vm-98-plan081,run97b.log,cancel-diag.log} | blockers: **picker 8叶=对话框生成环境敏感性（独占窗生成可靠/竞争窗~50%或零——跨四代cohort实证：冻结/H/PLAN-079/PLAN-081全部同型），owner=auto-ui（rfd/IFileDialog spawn上下文）+运行环境独占性**；S族编辑链/详情导航=PLAN-079 D3未覆盖的S区修复（致死线捆绑，owner auto-ui再交付）；write 503抽签=995后域 | next_responsible_role: work（独占桌面窗一轮：ui-vm全矩阵（picker腿自动化v4通道）或picker_session用户协助→picker 8叶+S族消费→manifest终收口；或等auto-ui spawn可靠性修复）
2026-11-12 round55 判定（PLAN-081 cohort消费run98）：
- **PLAN-081交付消费成立**：auto-ui@7823ced3+auto-lang@master+本组构建（驱动66ece90d/工具7667e0b8）——run98全程82叶零死亡；H轮廓一致（tags 503抽签/S02编辑链/PNP导航域维持）。
- **对话框生成flake跨四代cohort实证定性**：冻结/H/PLAN-079/PLAN-081全部同型——独占/安静窗生成可靠（PLAN-079验证窗3/3、run91生成+TYPED、run97b生成），竞争/并行窗~50%或零（run89/94/95/98 NO DIALOG、cancel-diag独立扫描零命中）。**运行环境独占性=第一变量，驱动版本非决定因素**。
- **mode A自毁插桩实证（run97b，用户手点导入）**：enter@158998ms→pick_files→exit n=0@160144ms（1.146s自毁，无输入）+后段模态阻塞宿主（MCP全挂起）——IFileDialog生命周期缺陷（mode A）与生成flake（mode B）并存，owner=auto-ui（rfd/COM/父窗交互域）。PLAN-081的修复（two-frame anchor）未覆盖此形态。
- **picker_case断言三轮修正后通道全通**：mixed-batch叶子断言在书已入库状态秒过（new1/alpha/managed存在性）——per-case runner机制就绪，只待生成可靠窗口。
- **状态**：T-09继续；§10待外部=独占桌面窗（picker 8叶一轮闭合）+auto-ui（mode A/B与S区再交付）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round56——独占窗终验证轮：v4 OS通道废止定谳（产品已切应用内FileDialog组件）+PLAN-082原生通道009消费8/8全绿+manifest baseline-16终收口（picker八叶在册全绿）**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **4b057e7（picker-gate busy断言对齐）+5bd616f（revert 47a63fb=picker段再中性化，75叶矩阵形态恢复）** | dependency_revisions: 同round55（PLAN-081消费cohort：auto-ui@7823ced3/auto-lang@fed006f0d；驱动66ece90d+工具7667e0b8不变） | task_ids: T-09进行中 | evidence: t03/{ws-ui-vm-99-exclusive,run99.log,picker-session-02/03/04-plan082,ws-vm-baseline-16-round56,baseline-16.log} | blockers: ui-vm S族/W-07/W-08/W-09级联=PLAN-079 D3未覆盖S区修复（owner auto-ui再交付）；epub两门本轮1800s超时0case（门时长回归新观察，此前百叶内完成——下轮诊断）；theme F=auto-ui种子链域；cold-load=冷载经济学；tags/restart/batch-remove=write 503抽签（995后域）；W-01×3参考采集+metadata×2未阻 | next_responsible_role: work（W-01×3+metadata×2 non-picker叶；epub门时长诊断；S族随auto-ui再交付回归）
2026-11-13 round56 判定（独占窗终验证轮）：
- **v4 OS-#32770通道首验=通道废止定谳（结构性过时，非flake）**：run99（独占窗，82叶发射至picker段完成后按计划终止）picker腿照旧NO DIALOG，但app.log决定性证据=按压后**零PickFiles park、零DLG-DIAG**（对照run97b手点=全链在场）。根因=ef00316（11-13 12:38）产品已切**应用内FileDialog组件**（PLAN-082交付；picker_mode.vm.at usesNativeFileDialog()=true→.PickFiles走同步UI态.picker_open=true，OS IFileDialog路径不存在）。round54/55「环境敏感性」定性适用于旧OS路径，现树不再适用；run99发射时另一会话网络抓取进程在跑（无窗口活动，判非干扰，如实记录）。
- **PLAN-082原生通道009消费首验8/8全绿**（picker-session-04，exit0；-02四核心腿已绿、-03 busy观测层发现）：mixed-batch（3文件真实导入/managed字节相等/坏书拒绝/逐项结果）、small-batch-budget（3.8s/240s）、duplicate-bad（alpha身份不变+new2）、cancel（具名取消态+原件hash不变）、png/jpg/webp（http+managed字节身份+可见Image节点）、cancel-w03（WebP字节不变+具名取消）。**两轮断言对齐（如实留痕）**：①busy窗口16-235ms短于首采样延迟（原生路径直连Http.post）→观测降级尽力而为；②MCP action层对禁用按钮派发按压（ActionResult），互斥实际由handler守卫（book_detail.at .PickCover早退）承担→错误层断言移除；字节/显示/no-selector泄漏oracle不变。
- **manifest baseline-16终收口**（exit3，137叶：68 PASS/69 FAIL）：**picker八叶8/8全绿（picker-gate唯一生产者在册，37.6s）**；五数据门全绿（view-pipeline 15+cached-view 47+read-contract 26+bulk-contract 11+transport 30=129/129）；ui-vm门13/82=H轮廓（cold预算/tags+restart+batch-remove 503抽签/W-07~W-09级联/S族=S区修复域；已废OS通道picker腿在门内自跑不映射叶）；epub-gate-vm/vue双超时（1800s，cases=0，W-12.epub-gate/old-reader-gate如实FAIL——**门时长回归新观察**）；theme-gate SL绿/F具名FAIL；W-12五harness对照叶全绿+new-workspace-gate/full-required-set收敛追踪FAIL（域态维持）。
- **证据哈希**：picker-session-04 results.json=6764b7e81cef0c06…；baseline-16 results.json=64466fc8550e75cd…；run99.log=008a8338d8b37089…；run99 app.log=fdf41b5d4c80a30a…；baseline-16.log=7acfa51f73a6bc4e…。
- **状态**：T-09继续；§10待外部=auto-ui（S区再交付/theme种子链）+995后（503残余）+epub门时长诊断（009侧下轮）；picker域**已闭合**（PLAN-082通道消费全绿，用户协助会话与v4 OS通道均不再需要）。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round57——009侧可动队列清空：W-01×3参考绑定门+metadata×2详情页UI门落地在册全绿；ui-vm门S区死亡线闭合（W-07五腿+S02-S07/S09-light全绿）；baseline-17=97/142（+29净翻转）；round56 epub门误判更正**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **f807e84（w01-gate+metadata-gate两新生产者+manifest接线）+5bd616f（picker段再中性化）+4b057e7（picker-gate busy断言对齐）** | dependency_revisions: 同round55/56（PLAN-081消费cohort：auto-ui@7823ced3/auto-lang@fed006f0d；驱动66ece90d+工具7667e0b8不变） | task_ids: T-09进行中 | evidence: t03/{ws-vm-baseline-17-round57,baseline-17.log,w01-gate-02,metadata-gate-11,ws-vm-baseline-16-round56} | blockers: 剩余45叶全部具名域——W-11 dark×22+theme-gate F+W-09×2=auto-ui宿主种子链域；W-08×5=环境/工具链域；S08×4=导入反馈视觉具名pending；S10×3=断言域待核；S11×4=069渲染投影域；cold-load=冷载经济学（§10裁定待user）；tags/restart/batch-remove=995写503抽签；epub两门=CDP工具链GAP+选区两FAIL（慢性）；**select-filtered-all-pages=本轮新红（sel_n@p1=0@p2=1000抽签型，run98/16绿——下轮复核）** | next_responsible_role: work（select-filtered复核+S10断言域核；其余待外部owner交付后消费回归）
2026-11-13 round57 判定（009侧可动队列清空轮）：
- **round56 epub门误判更正（诚实修正）**：门目录时间戳实证=epub-gate-vm实际**5.2分钟健康完成**（round42同型6.0min）、epub-gate-vue 14.8min（round43同型14.5min）；`exit=1 cases=0`为**慢性具名态**（该门从不写results.json，baseline-14同型FAIL行在案）——非超时无时长回归。真实观察=vue门进程尾隙~10分钟（named-FAIL重试变慢，wall-clock观察，不影响判定语义）。
- **W-01×3参考绑定门落地3/3绿**（w01-gate-02，新生产者verify_reference_collection.py）：008已闭参考物料对本cohort再核验——identity=Readest v0.12.16 sha256当场重算=记录值683a620d…65f74（92852224B）+屏册26张精确点名（**收据散文计23与实物26的差异如实入leaf detail**——收据枚举含S04双帧/S08双帧/S03双视图/S11三帧）；isolation=fs_scope锁portable+零C:/Users泄露+Settings.json在册；offline=updater双端点采集期失败×8。纯文件核验，无UI无桌面依赖。
- **metadata×2详情页UI门落地2/2绿**（metadata-gate-11 exit0，新生产者verify_metadata_ui.py）：编辑模态全MCP驱动（无OS对话框）。edit-cancel=标记题名→取消→题名/作者/受管字节零变化；save-restart=保存→q冷重启（**q须带\\n——裸q驱动按行读不成行→超时强杀exit1**，exit0后）catalog override在册+书架卡按有效题名可寻址+详情页渲染override+受管字节不动。调试定谳产品语义：**/api/library/books/{bid}端点返回源记录不解析override**（有效题名由页面.eff_title客户端合并，round53同源结论）——断言层据此校准为UI层。
- **ui-vm门S区死亡线闭合（重大翻转37/82）**：W-07五腿（real-selection-save/edit-revisit/save-reselect/delete-revisit/return-library-preserves-state）**全绿**——round41以来"reading page not reached"致死线在当前cohort（PLAN-082 FileDialog集成）消失；W-11 S02-S07/S09全light变体+全部S01/S02-S12 narrow-light绿。剩余S族FAIL=dark×22（宿主family+mode种子链域，W-09同源）+S08×4/S10×3/S11×4（具名pending/断言域/069投影域）。
- **baseline-17终收口**（exit3，**97 PASS/45 FAIL**，142叶；baseline-16为68/69=+29净翻转）：W-01×3+W-03×14+W-07×5+W-02×17+W-10整族+W-04×19在册全绿；新门在册=w01-gate 3/3（0.2s）+metadata-gate 2/2（35.3s）+picker-gate 8/8（36.7s exit0）；五数据门维持全绿；W-12五harness对照叶全绿。剩余45叶owner全部在案（见stage行blockers）。
- **证据哈希**：baseline-17 results.json=3ec210192ced1d7d…；baseline-17.log=5aa872522c1bc4a4…；w01-gate-02 results.json=4e7fc7bd2adb3177…；metadata-gate-11 results.json=76f29dd4d70a01c5…。
- **状态**：T-09继续；**009侧可动队列已清空**（W-01/metadata/picker全闭合）；剩余45叶=外部owner域+两项复核（select-filtered抽签、S10断言域）+§10 cold预算裁定待user。下轮=复核两项+外部交付消费回归。

- stage: work | plan_id: READER-009 | plan_revision: r3 | outcome: partial（T-09续：**round58——两复核项定谳修复+PLAN-1028消费回归干净+cohort换pin（auto-lang@09119bd3c）：baseline-18=99/142**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **e18aad7（S10有界轮询）+6f97abf（select-filtered读回轮询至==N）** | dependency_revisions: **cohort换pin——auto-lang@09119bd3c（fed006f0d→master：PLAN-1027/1028/1042）+重建驱动e18ce1f8+工具ab7ba483；auto-ui@7823ced3/auto-man@03bb65e/auto-web/auto-down不变** | task_ids: T-09进行中 | evidence: t03/{ws-ui-vm-100-round58,run100.log,ws-ui-vm-101-plan1028,run101.log,ws-vm-baseline-18-round58,baseline-18.log} | blockers: 剩余43叶全具名域——W-11 dark×22+theme F+W-09×3=auto-ui宿主种子链域；W-08×5=环境/工具链域；S08×4=导入反馈视觉pending；S10 dark×2+12 dark同源；S11×4=069投影域；cold-load=冷载经济学（§10待user裁定）；tags/restart/batch-remove=995写503抽签（**PLAN-1028作用域恢复未消之**）；epub两门=CDP工具链GAP+选区两FAIL（慢性） | next_responsible_role: work（外部owner交付后消费回归；无009侧自主动作剩余）
2026-11-14 round58 判定（两复核项+外部消费轮）：
- **S10断言域定谳=oracle时序工件（已修e18aad7）**：baseline-17 drawer转储实证按搜索后固定sleep 2s采到`搜索中…`+主区`Loading…`（慢后端下检索+渲染>2s）——修为30s有界轮询（命中计数oracle不变）；run100 S10-wide/narrow-light双绿验证。
- **select-filtered定谳=读回竞态（已修6f97abf）**：baseline-17+run100同签名`sel_n@p1=0@p2=1000`可复现（非抽签）——`if n_p1>=0: break`把全选写回未落地的首拍0当有效读数（p2=1000证明按压确实落地，非in-flight guard丢弃）；修为p1/p2均轮询至`==稳定N`（相对oracle强度不变，持续0超时如实FAIL）；run101/baseline-18新cohort双验证PASS（p1=1000@p2=1000）。
- **PLAN-1028消费回归干净+cohort换pin**：外部盘点=auto-ui master仅多归档docs（无新码）；auto-lang master前进三计划（1027 UTF-8编辑保真/1028嵌套解栈观察作用域恢复/1042 a2py stdlib）。sibling推进fed006f0d→09119bd3c（detached）+重建驱动66ece90d→**e18ce1f8**/工具7667e0b8→**ab7ba483**。run101全矩阵零新增破坏（FAIL集=基线具名域减select-filtered）；**503写抽签未因作用域恢复消失**（tags/restart/batch-remove同型——仍owner 995后域，"scope terminal/deadline/drain"与PLAN-1028观察作用域非同层）。
- **baseline-18终收口**（新cohort，exit3，**99 PASS/43 FAIL**；baseline-17为97/45=+2恰为两修复翻转）：select-filtered/S10-wide-light在册绿；w01-gate 3/3（0.2s）+metadata-gate 2/2（19.2s）+picker-gate 8/8（38.7s exit0）在册；五数据门维持全绿；W-07五腿维持绿（S区死亡线闭合在新cohort保持）；run100=旧cohort+S10修38/75（翻转前基线对照）。W-12.full-required-set在册非PASS=47（49-2同两翻转）。
- **证据哈希**：baseline-18 results.json=13a3e629065a759c…；baseline-18.log=976c01422c9970bc…；run100.log=5195b19aaea9f536…；run101.log=058bf662c68638e6…。
- **状态**：T-09继续；**009侧无自主动作剩余**；剩余43叶=auto-ui宿主种子链（W-11 dark/W-09/theme F）+环境工具链域（W-08）+069投影（S11）+995写503+CDP工具链（epub门）+§10 cold预算裁定待user。下轮=外部交付消费回归（无则保持）。
## 12. 收缩关闭线修订（r4，2026-11-14，用户裁定）

**裁定**：用户判定打磨级测试面（性能预算/视觉矩阵）相对产品主线（010阅读排版、011批注笔记）过早冻结，且全manifest每轮烧屏时间不可持续。009关闭线收缩为**库/存储接缝面全绿**；打磨级红叶显式re-parent至归属计划作为各自关闭条件。本节=re-parent登记处（移交后各计划立项时必须消费本表作为具名基线，不得无名丢失）。

### 12.1 收缩后的009关闭定义

1. **接缝族全绿**：W-01×3、W-02×17、W-03×14、W-04（除cold-load）、W-05、W-06、W-07、W-10×7 —— 其中当前红叶按§12.2 re-parent后由归属owner关闭；
2. **009自主剩余清零**：W-10四数据腿生产者落地绿（unknown-version-preserved / write-failure-preserved / cache-loss-rebuild / original-annotation-identities——自baseline-14起缺例，round59更正round58"队列清空"漏计）+ S08 light×2视觉轮；
3. **re-parent叶全部在册**（§12.2表，各owner计划立项时消费）；
4. T-09沉淀收口（Spec/矩阵写回）→ 独立终审 → merge归档。

### 12.2 re-parent移交表（42叶+W-04 cold，共43项非009自主红）

| 移交至 | 叶 | 关闭条件语义 |
|---|---|---|
| **auto-ui宿主主题种子链交付计划** | W-11 dark×22（S01-S12全dark变体）、W-09.reading-shell-theme-independent、W-09.theme-restart、W-09.host-family-mode-roundtrip(F腿)、W-12.theme-gate | 宿主family+mode→阅读主题种子链交付后，模块门复跑翻转（~26项，占红叶61%） |
| **框架perf计划**（round27-①A已授权，995已交付部分：json natives -30%/-36%+canonical_ok参考实现，009 re-land dc29015 prefs写-68%） | W-04.cold-load-budget | 预算不修（round27裁定语义）；cold路径books/catalog大JSON单parse交付后消费重测；受round23 codegen hazard前置约束 |
| **995后写路径** | W-05.tags-state、W-05.restart-identities、W-06.batch-remove-restore | write 503抽签（scope terminal/deadline/drain）；PLAN-1028观察作用域非同层未消之；写路径修复后模块门复跑 |
| **011批注/选区计划**（069渲染投影域同源） | W-11.S11×4（选区弹层） | S11选区弹层属批注/选区功能面，随011交付关闭 |
| **010/011阅读控件计划** | W-08×5（ime-composition、wide/narrow-geometry、wide/narrow-keyboard-focus） | 真实键鼠/IME/AX域，属阅读控件功能面；工具链CDP GAP同源 |
| **S08 light视觉轮（009自留）** | W-11.S08-wide-light、S08-narrow-light | 导入反馈属009接缝面——light两态009自测；dark两态随主题链 |
| **007侧CDP工具链** | W-12.epub-gate、W-12.old-reader-gate | WebView2调试端口不开放（007已录GAP）+vue选区两FAIL（慢性具名） |
| **（自动翻转，不独立计）** | W-12.new-workspace-gate、full-required-set | 随上游叶绿自动翻转 |

### 12.3 模块化门（后续计划的默认跑门规则）

| 门 | 内容 | 屏幕占用 | 触发条件 |
|---|---|---|---|
| **library-data** | read-contract+transport+bulk-contract+w01-gate+W-10家族 | 无UI，~4分钟 | 凡动catalog/store/导入路径 |
| **library-ui** | metadata-gate+picker-gate（原生组件）+S08视觉轮 | 真窗~3分钟 | 凡动书架/详情UI |
| **reading-ui**（010落地时建立） | 阅读页/批注/笔记leg集 | 真窗 | 凡动阅读/批注 |
| **visual-matrix** | ui-vm矩阵+theme-gate+epub-vue | ~35分钟 | 仅计划closeout/终审/外部主题交付消费 |

全manifest只在计划closeout与合并后批量回归（按模块裁剪）运行。变更→模块映射由各计划Spec声明。

### 12.4 口径更正（随本轮生效）

- round56/57/58 stage行"§10 cold预算裁定待user"**过时**——round27（11-07）用户已裁两项①A/②A，§10无待答；cold红叶语义=①A执行剩余（见§12.2）。
- round58"009侧可动队列已清空"**漏计**W-10×4（自baseline-14起not_run缺生产者）——已列§12.1.2为009自主剩余。

- stage: work | plan_id: READER-009 | plan_revision: **r4** | outcome: partial（**round59——r4修订落地：收缩关闭线（用户裁定）+re-parent登记表+模块化门入§12；口径双更正（cold裁定round27已答/round58漏计W-10×4）**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: 不变（e18aad7+6f97abf系列） | dependency_revisions: PLAN-1028消费cohort（auto-lang@09119bd3c/驱动e18ce1f8/工具ab7ba483/auto-ui@7823ced3） | task_ids: T-09进行中（关闭线见§12.1） | evidence: 本文件§12+baseline-18在案 | blockers: 009自主剩余=W-10×4+S08 light×2；其余42叶+ cold按§12.2 re-parent至归属owner | next_responsible_role: work（W-10四腿生产者→library-data门→S08视觉轮→沉淀→终审→merge）
2026-11-14 round59 判定（r4修订轮）：
- **用户裁定"收缩关闭线"**：009完成定义收缩为库/存储接缝面全绿（§12.1），打磨级红叶42项+cold按§12.2表re-parent至auto-ui主题链/框架perf/995写路径/011批注选区/010阅读控件/007 CDP工具链各owner——本表=登记处，各计划立项时消费为具名基线。动机=用户判定打磨级测试过早冻结+全manifest屏幕时间不可持续；依据=009接缝族是010/011的地基（本周W-07/W-05翻转与503拦截均为接缝测试红利），而dark矩阵/W-08/S11/S08-dark/epub-CDP属010/011功能面与工具链域。
- **模块化门入§12.3**：library-data（无UI~4min）/library-ui（真窗~3min）/reading-ui（010建）/visual-matrix（仅closeout）——后续计划按模块跑门，全manifest仅closeout与批量回归。
- **口径双更正**：①cold-load裁定round27（11-07）已答①A/②A且两项均部分交付消费（995: parse-30%/stringify-36%+canonical_ok参考实现；009 re-land dc29015 prefs写-68%）——round56/57/58"待user裁定"表述作废，cold红=①A执行剩余；②round58"队列清空"漏计W-10×4（自baseline-14起not_run缺例）——列009自主剩余。
- **状态**：T-09继续（r4关闭线）；009自主剩余=W-10×4+S08 light×2；下轮=W-10生产者→library-data门→S08视觉轮→沉淀→终审→merge。

- stage: work | plan_id: READER-009 | plan_revision: r4 | outcome: partial（**round60——W-10四腿落地在册全PASS+prefs version冻结面产品修复回归干净；S08 light腿落地（narrow在册PASS，wide待稳定桌面复验）；ui-vm门两连环境性不稳定如实记录**） | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **78fedf8（W-10四腿+catalog.at prefs version门产品修复）+4c7b86a（S08 light腿）** | dependency_revisions: PLAN-1028消费cohort不变（auto-lang@09119bd3c/驱动e18ce1f8/工具ab7ba483/auto-ui@7823ced3） | task_ids: T-09收口准备 | evidence: t03/{ws-ui-vm-100-round58,run100.log,ws-ui-vm-101-plan1028,run101.log,ws-vm-baseline-18-round58,baseline-18.log,ws-vm-baseline-19-round59,baseline-19.log,ws-ui-vm-102-s08,run102.log,w10-smoke-out,w10-probe2/3/4} | blockers: **009自主剩余=S08-wide-light复验一跑（4c7b86a已实现，narrow已PASS）**；re-parent 43项见§12.2（各owner计划立项时消费）；ui-vm门本两轮环境性不稳定（baseline-19窗口零尺寸中止41.6s+run103 W-11起点ConnectionRefused级联22/69）——稳定桌面时段单门复跑即可 | next_responsible_role: work（S08-wide复验→沉淀→独立终审→merge）
2026-11-14 round60 判定（W-10+S08落地轮）：
- **W-10四腿在册聚合PASS（baseline-19主流程）**：unknown-version（真数据面version:99具名拒绝+字节逐字保留+写拒绝+还原恢复）、write-failure（只读sidecar→具名rc=-1+字节/库册数/.bak备份不变+恢复权限后写成功——异值prefs绕幂等写抑制17e6b62）、original-annotation-identities（v1锚live_para镜像create+无关catalog写前后注集合快照/注文件磁盘hash恒等）、cache-loss-rebuild（格式感知侧车txt=.meta.json/epub=.epubmeta.json丢失→toc诚实降级[]+库完好→同源force重导入侧车重建toc一致）。
- **产品修复回归干净**：catalog_set_prefs_json接入catalog_raw_or_err门（prefs单parse化路径此前绕过version:1冻结面——GET拒而写通，corrupt腿仅因空prefs:{}形状侥幸拦住）=009已授权的最小产品修复（dc29015同类）；五数据门exit0+picker 8/8 exit0+metadata/w01全绿（baseline-19）。
- **S08 light腿落地**：原生FileDialog组件通道驱动混合导入（2合法txt+1坏epub），逐书反馈结构oracle（坏书具名拒绝+导入失败+合法反馈+dialog消失）+w11截图+clear-first查询清场（run102实证IME/select腿残留"中刘"过滤态遮蔽反馈）。S08-narrow-light run102在册PASS；S08-wide待稳定桌面复验（run103 W-11起点ConnectionRefused级联未达S08）。
- **ui-vm门环境性不稳定两连（如实记录）**：baseline-19窗口零尺寸中止（41.6s，cold 20.25s偏慢=桌面态异常窗）；run103 W-11起点ConnectionRefused级联（22/69，S02-S07 light全灭=级联非真实轮廓）。均known环境敏感形态（PLAN-081健康探针覆盖W-11段，W-11前段冷启窗口零尺寸在案），稳定时段单门复跑。
- **证据哈希**：baseline-19 results.json、baseline-19.log、run102.log见t03在案（哈希随round59/60收口提交）。
- **状态**：T-09收口准备；r4关闭线剩余=S08-wide复验一跑+沉淀收口；re-parent 43项在§12.2登记待各owner计划。

- stage: work | plan_id: READER-009 | plan_revision: r4 | outcome: **work complete（round61——复验通过+沉淀收口：009自主队列清零，工作移交独立终审）** | worktree: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | base_commit: 3bd4b420 | code_commit: **3b756fe（三Spec写回）+4c7b86a（S08 light腿，run104双PASS验证）** | dependency_revisions: PLAN-1028消费cohort不变 | task_ids: T-09沉淀收口完成 | evidence: t03/{ws-ui-vm-104-s08final,run104.log,ws-vm-baseline-19-round59} | blockers: 无009自主项；re-parent 43项在§12.2登记待各owner计划 | next_responsible_role: review（独立终审）
2026-11-14 round61 判定（复验+沉淀收口轮）：
- **复验通过**：run104（75叶）41 PASS——S08-wide-light+narrow-light**双PASS**（原生FileDialog组件通道混合导入反馈全oracle命中）；红集34叶=纯§12.2已登记re-parent叶（dark 22+S11 4+W-08 4+cold 1+theme 2+503抽签3减本轮batch-remove幸免2）+reading-shell/theme-restart（主题链域）。**009自主队列正式清零**。
- **沉淀收口（3b756fe）**：三Spec按SD-01/02/03写回——library-workspace（数据完整性腿契约：全写路径version冻结门/写失败具名+备份/注store隔离/格式感知侧车与force重建语义）；readest-interface-parity（r4关闭态：参考重绑定+视觉矩阵re-parent义务登记）；standalone-reading（PLAN-1028 cohort消费态+模块化门§12.3）。
- **状态**：work complete（r4关闭线全达标）→ 独立终审 → merge。009自主项无。EOF

- stage: review | review_scope: final | reviewer_identity: 独立subagent上下文（agent_61bc6386，与实施会话隔离的独立复演；实施会话自审按§6不记独立终审，故派独立上下文；局限=无跨模型复核） | plan_id: READER-009 | plan_revision: r4 | outcome: **pass（reviewed）** | worktree_path: D:/autostack/.wt/reader-009/auto-reader | branch: codex/reader-009-dev | reviewed_commit: 3b756fe | base_commit: 3bd4b420 | dependency_revisions: auto-lang@09119bd3c/auto-ui@7823ced3/auto-man@03bb65e/驱动e18ce1f8/工具ab7ba483/auto-web@bf72baa/auto-down@58ea33f | spec_inputs: docs/specs/reader/{library-workspace,readest-interface-parity,standalone-reading}.md @3b756fe | acceptance_results: §12.1四条件全实证——①接缝族在册全绿（W-01×3/W-02×17/W-03×14/W-10×7 baseline-19独立解析+W-04除cold/W-05/W-06/W-07 run104最终代码独立解析，逐叶PASS）②009自主清零（W-10四腿+S08 light×2 run104双PASS）③re-parent 34/34零遗漏（run104 FAIL叶程序化映射§12.2，unmapped=0；S12-dark×2/ime本轮已绿=家族行内自然收敛）④三Spec写回3b756fe diff实读一致；AC-01/02/05/07 PASS、AC-03/04按r4+round27裁定语义PARTIAL-登记关闭（cold→框架perf、503×3→995、dark/W-08/S11→§12.2各owner）、AC-06按r4用户裁定关闭线、AC-08待merge | pending_closeout_gates: merge收口折叠（re-parent义务由各owner计划承接，非009 merge阻塞） | findings: 4条叙述级备注不改变判定——①w10-smoke-out/results.json工件缺席（权威在册证据=baseline-19，冒烟仅旁证）②round61红集拆分叙述有误（run104实际=batch-remove-restore FAIL 503非幸免；真构成dark22+S11light2+W08×4+cold1+theme2+503×3=34，承载结论不变）③§12.2家族级行与逐叶计数漂移（S12-dark×2/ime本轮自然转绿——各owner消费按家族语义读取）④baseline-19聚合ok:false=ui-vm中止缺例已如实记录，权威ui轮廓=run104 | evidence: t03/{ws-vm-baseline-19-round59/results.json,run104.log,run102.log,run103.log}独立程序化解析+git show 3b756fe/78fedf8/4c7b86a diff实读 | next: merge（auto-plan-merge）

- stage: merge | plan_id: READER-009 | plan_revision: r4 | outcome: **pass（delivered+archived+cleaned）** | delivery_commit: ffde2bf（main ff-only，无合并提交；旧链 3b756fe→新链 06a19b5→ffde2bf，rebase -X ours 解决 docs/main 冲突+找回被吞的 uploads 路由块 ffde2bf） | canonical_spec_paths: docs/specs/reader/{library-workspace,readest-interface-parity,standalone-reading}.md @3b756fe（在 ffde2bf 主干在案） | archive_path: docs/plans/archived/009-workspace-delivery-and-import-seams-closure.md（status: archived，5808b2a） | checkpoints: prepared（Spec delta 3b756fe+rebase 审计：api.at/pac.at 双侧共存、reading_page.at 分支全量 87+/54- 存活、docs 归 main）→ landed（main tip=ffde2bf）→ canonical_verified（三 Spec 主干在案）→ **rebased 组合验证刷新（baseline-20：ui-vm 42/75 史上最佳——S08双light+cold+select-filtered全绿，transport 门曾因 rebase -X ours 吞 uploads 路由块 1.5s 崩溃→找回路由块 ffde2bf 后独立复跑 30/30 PASS）**→ archived → cleaned（wt-guard clean 后 worktree+分支+依赖 sibling+组目录移除；plan-artifacts/plan-009 作用域删除） | evidence_hashes: baseline-20.log=a7813ab43ba8313e… rangediff-r4-rebase.txt=2431490479bb8302…（作用域删除前折叠入本收据）（rebased 验证 103 PASS/43 FAIL=登记集+transport已修）；rangediff-r4-rebase.txt 全对等 0 '!' | stale_artifacts_observation: 生产面 release 构建（driver release/前端产物）晚于本交付未重建——运行时 cohort 仪器（debug 驱动 e18ce1f8/工具 ab7ba483）随作用域删除，后续计划按各自 cohort 重建 | batch_regression: **DUE**（.last-batch-regression.json 缺失）——移交 auto-plan:regress 于主检出跑批量全门（fix-forward 红路由，永不 unmerge）；本会话上下文尽未跑，已显式登记待办 | next: 无——009 收口；re-parent 43 项义务由 §12.2 各 owner 计划承接（010/011 立项时消费）
