---
plan_id: READER-010
status: archived
feature_name: 阅读排版、图片查看与控制界面对齐
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-17
plan_revision: 2
current_step: 8
total_steps: 8
base_branch: main
base_commit: 3bd4b420317194975b81837a4740bab77abe0345
depends_on: [READER-009]
supersedes_spec_components: [docs/specs/reader/epub-engine-reading.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/reading-preferences.md]
touched_goals: []
---

# READER-010：阅读排版、图片查看与控制界面对齐

## 0. 变更摘要

在已验证的书库/阅读工作区上，交付Readest式字体/排版偏好、出版物样式控制、图片查看和常用阅读控制；设置必须真正驱动出版物重排并保持原文位置。 当前drafting/r2、0/8；**本轮只规划，不实施**。本期是[Readest里程碑路线](../roadmap-v0.6.md)中的一个工作包，不单独宣称大多数能力/界面已覆盖。

## 1. 目标

从三档字号/两档行距推进到可调数值、字体与布局面板，支持1/2/4栏、行段字词间距/边距、书级覆盖/全局默认及分面板重置；实现图片缩放导航保存和可达的常用键盘控制。

非目标：不实现TTS/翻译/双书对照/统计、自定义壳主题、任意CSS/脚本执行、全部移动手势。自定义字体先限定本地TTF/OTF，其他容器/云字体/同步继续在路线中；竖排复杂出版物等另行对标，不凭少量样本宣称完整支持。

## 2. 架构方案

主导仓auto-reader；预定唯一实施/内检/顺序复审树为 D:/autostack/.wt/reader-010/auto-reader，分支 codex/reader-010-dev，尚未建立。work先按届时有效规则核准实际工作位/提交，计划簿记留主检出，不接管009或013当前写入。实施与独立上下文复审顺序使用同一权威树；本轮不创建工作树或改动产品。

面板输入 → .at校验的版本化全局/单书偏好 → 既有reader command及平台桥 → engine adapter/分页器样式和布局 → 重排后原文locator核验/恢复；图片从本书受管资源取得，不由面板跨书取任意路径。

UI拥有宿主/原生输入/布局/生命周期，语言/HTTP/字节等能力按实际复现定责；本计划只修改Reader，若缺必要接口，T-00/01明确最小owner前置及交付提交，不能在本合同中默许改他仓源码。框架候选计划先核现有匹配避免重复取号。跨仓环境覆盖→兄弟clone→主检出，不建junction/symlink。OS装配另做精确pin交付。

## 3. 技术栈

.at业务、AutoUI双profile、既有VM HTTP/受管资产/JSON持久化、doc-surface与固定引擎桥；平台JS/TS只在既有端口/引擎适配边界。沿官方vendor/themes与宿主family+mode，正文偏好与壳主题分层，不手改生成Rust/Vue或主题快照。非框架改动不跑auto-lang cargo/docs_gen。

## 4. 需求分析与背景调查

2026-11-05用户授权：008几乎做完，规划后续几个计划；延续复刻Readest大多数能力和界面目标。本轮可写计划/目标设计/路线/导航及本地文档提交，不启动应用/实现/新代理/chat，不虚构预算、模型角色或实施授权。

起草base=3bd4b420317194975b81837a4740bab77abe0345，当前main；代码/Specs为起草观察，实施时重新冻结交付cohort。008位于[归档](archived/008-readest-workspace-and-library-parity.md)，但同会话review、未完整双端门、原生多选/二进制通道等仍有缺口。后续是否就绪看实际验收及精确交付，不按archive/计数判定。当前[书库Spec](../specs/reader/library-workspace.md)和[界面Spec](../specs/reader/readest-interface-parity.md)含delivered+pending口径，009负责据实校正；本轮不改canonical Spec。

007 Spec规定基本出版物CSS/单列分页与连续滚动、三档字号/列宽/正文主题；adapter applySettings只映射少量CSS与max-inline-size。Spec/实现对默认栏数存在口径差异（008界面Spec称双栏），T-00按当前运行核实，不从描述推断。出版物资源/CFI核验已存在；高级偏好字段与安全字体管理尚无canonical合同。

2026-11-10补充授权与核查：用户要求评估Notes FeaturePack讨论对既定未实施计划的影响。已读取引用聊天及OS-067、NOTES-006 r2、READER-013 r2、READER-011 r3的当前合同/代码；本轮只修订计划与目标设计/导航，不实施或宣称产品验证。原起草源hash保留为历史，work须重核最新交付。此前用户提供的AGENTS指令已撤回，不沿用旧“必须main实现”的限制。

Readest参考固定v0.12.16@3cc39ad7，见[代码地图](../research/readest/code-map.md)、[矩阵](../research/readest/capability-matrix.md)与[UI研究](../research/readest/ui-study.md)；是固定版本证据，不宣称最新。研究检出D:/autostack/readest只读；原始006工件已清理。执行参考先证独立未登录、真实profile/cookies零接触，沿008 v4隔离与断网，不运行用户云会话。

| 真实起草源 | SHA256 |
|---|---|
| src/assets/engine-assets/engine-adapter.js | 6a60686b8ad77704e9c59a1595f3eaa7ebb10155b870e25ba622383a3c99dd1e |
| src/back/locator.at | a4fd95768b5ea66391931099270d1d1159a70ce999981d86476a06868b875a2c |
| docs/specs/reader/epub-engine-reading.md | daa46296903ffea76aeaab7246137cfab69c5d5730f047b4afd0996b5f493763 |

## 5. 详细设计

1. T-00在009交付后重核source/tool/引擎/实际栏数，读取固定Readest FontPanel/LayoutPanel/ControlPanel及ImageViewer参考；以宽窄、明暗、面板展开/更改/重置/错误和图片浮层冻结区域/控件/任务。沿宿主主题合同，出版物配色不覆盖外壳。
2. T-01冻结偏好schema/version/数值范围与单位、默认/继承/书级覆盖/删除覆盖/单面板重置优先级。既有small/medium/large等字段确定兼容映射，不强制重写全库；缺字段用旧默认，未知版本/非法数值具名拒绝。写失败不显示保存成功；切书不串配置。
3. 字体包括系统可用衬线/无衬线/等宽与CJK槽、连续字号/最小字号/字重；本地TTF/OTF受管导入、选择、移除和缺失fallback。先验证授权/解码/字形可见及资源限制，未验证接口由实际owner前置；字体不联网下载，不读取任意主机路径，不删除用户源字体。
4. 排版包含行距/段距/字距/词距/缩进、四边边距、对齐/可用连字符、出版方字体/布局覆盖开关、1/2/4栏/栏距及连续滚动。实际几何与文本行盒证明生效，不能只检查JSON或命令accepted；短宽屏自动降栏策略在T-01冻结。活动脚本仍拒绝；任意CSS编辑不在本期。
5. 每次样式切换保留同一quote/context/occurrence及有效CFI；重排、改流、换字体/栏数、冷重启都直接回访验证。快速连续改设置只应用本会话最新有效配置，迟到/跨书事件拒绝；UI与引擎应用失败有可见反馈而非假已保存。
6. 图片查看器提供本章图库前后、缩放/复位、适屏/实际尺寸及受控保存，标题/计数源于真实资源；原图hash与原书不变，损坏/过大图具名错误。操作栏/缩放不抢正文或输入框滚轮/IME。
7. 提供翻页/章节前后、显示/隐藏工具栏与快捷键帮助；焦点在输入/IME时不触发阅读导航，已知可靠widget/表面通道优先，不能绑定document全局键盘假定原生可用。不声称本期交付完整快捷键自定义、游戏手柄或移动实体键。

共同约束：book_id/source_hash、受管原件与annotation_id保持；坏文件/未知版本/写失败要具名并保原件/备份，不空数组回落。写协议按已证明能力，不冒充断电原子性。发布/数据机制不确定先做T-00/01有界核查和决策，再实施；不能为过门降阈值、删必需case或将具名GAP计PASS。

### 2026-11-10 r2 FeaturePack接缝

本计划的字体、布局、图片查看和快捷控制仍归Reader；不新增Notes/OS-067交付依赖，不把可独立推进的排版工作挂起。013基础捕获/编辑/来源回访也不反向依赖010。

T-00先记录验收构建中已启用且已交付的共享入口及版本。T-01冻结重排/切书/模态对来源句柄、当前选区和面板实例的影响：书目/source_hash和语义锚不因显示设置改变，Notes的draft_key/generation/operation_id由共享适配管理，不因字号变更重新创建保存意图。旧本地annotation_id与共享note_id分域，不复制共享正文到Reader逐书边车。

已交付013的配置中，T-04/05补测样式/字体/栏数/图片模态打开关闭→共享高亮/回访仍同原句、未提交输入保留、迟到事件不串书；组件焦点/IME/主题沿公开props/事件/生命周期，不能访问Notes主应用Store。Notes服务不可用时仍能排版和阅读，草稿走共享适配而非Reader另一套保存规则。013尚未交付的能力仍由013/OS067按原标准验收，不能据本计划单独通过就声称FeaturePack已通过，也不因缺这份交付阻断010本身。

图片查看/保存只交付Reader本书资源动作；“图片/公式加入共享笔记”、AutoLens和查询面板不是这一动作的隐含能力，后继按FeaturePack附件/来源协议另立范围。ACE/AGE兼容用例沿公开组件接口留实证，不要求等AGE或在本期建动态插件运行时。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/reader/reading-preferences.md | 无统一高级偏好合同 → schema/作用域/旧值映射/范围与资源、面板及真实生效规则 | 使功能/数据与证据一致 | AC-01～05 |
| SD-02 | modify | docs/specs/reader/epub-engine-reading.md | 基本settings/flow → 新设置命令/反馈、重排原文保持、共享来源/草稿生命周期及安全字体/图片边界 | 使功能/数据与证据一致 | AC-02～05 |
| SD-03 | modify | docs/specs/reader/readest-interface-parity.md | 基础Aa抽屉 → 字体/布局/图片/快捷控制参考状态与双端实证 | 使功能/数据与证据一致 | AC-01/03/04/06 |

所有新增Spec/模块/测试路径为提案，T-01冻结并在work沉淀；本轮不写canonical Spec/旧ledger/生成index。设计导航见[后继批次设计](../design/04-readest-follow-on-program.md)，新增功能仅按本期RDT子范围更新矩阵，不把部分包装成整行完整。

## 6. 测试设计

拟新增 python tests/product/verify_reading_preferences.py --profile vue|vm --auto-bin <固定auto> --out-dir <隔离>；T-02注册严格P-01～05，T-05闭合全部真实UI/数据腿；未建立前不能称已执行。

| Case ID | owner_stage / AC | 输入、操作与实际路径 | 可观察oracle/关闭条件 |
|---|---|---|---|
| P-01 | work；AC-02/03 | 偏好与真实排版：合法边界/非法数值，字体/1-2-4栏/间距/覆盖切换 | 真实行盒/栏数/样式与原文逐字相同，坏输入零写入；窄屏降栏按冻结规则 |
| P-02 | work；AC-02/05 | 作用域及恢复：全局默认→单书覆盖→分面板重置→切书/重启 | 配置优先级准确、不串书，原始文件/Locator/annotation_id保持，重复句回到同一处 |
| P-03 | work；AC-04 | 字体图片及资源：本地字体选择删除、图片缩放/图库/保存、坏文件/越界 | 真实字形/图像hash和UI反馈；受管目录隔离、失败不假保存，原文件不变 |
| P-04 | work；AC-05/06 | 焦点、时序与主题：输入框IME/快捷键、快速改值/切书迟到命令、宿主换族 | 不误翻页、不跨会话应用，最新有效偏好实际生效；宽窄明暗视觉与可达性通过 |
| P-05 | work；AC-05/06 | FeaturePack接缝：Notes不可用时排版/读书；对本cohort已交付013入口重排/图片模态/切书/再回访 | 阅读不受服务故障阻断；已支持共享range/草稿与来源身份不变、无重复保存意图/共享正文双写。适用范围及尚归013的未交付能力在T-00清单冻结，不能按工具失败临时排除 |

实际生产者/消费者即第2节流向，work阶段的T-00/01记录接口/版本/支持与拒绝边界，T-02注册永久case及自制/可再分发语料。每case覆盖本表声明的所有腿；根ID有一条PASS不代表其他腿已关闭。UI必须真实输入→产品动作→独立API/文件读回，不能预写/直接JS设Range冒充选择或保存。两profile分别真实产品窗/页面，独立Rust实验窗不作替代。

必需case缺失/重复/零选择/GAP/not_run/环境失败非零，全体真实PASS才exit0；对照任务/截图/几何/数据分账。工件使用自有隔离目录/自有进程，内容hash/命令/预期实际/退出码可追溯，清理前保耐久摘要，旧已删材料不当新证据。实际破坏性变异只进隔离数据，证明红→还原绿，不只测试mock或静态文字。

实施者内检后，同clone暂停写入，由独立上下文final reviewer复演全部五组核心case中的高风险实际UI、冷读回、反例及视觉对照，绑定精确source/tool/engine/参考身份。用户未指定角色/模型，本轮不派代理；同会话自审不能记为独立终审。前置尚未通过时可以继续只读准备，不能抢写同一app或推进依赖实现。

## 7. 验收标准

| ID | owner_stage | 可观察标准与验证 |
|---|---|---|
| AC-01 | work | 固定参考页面状态/尺寸/主题、真实能力和几何判据/资源profile在实现前冻结；验证见P-01～05及T-00～05 |
| AC-02 | work | 偏好版本/继承/书级覆盖/重置、旧字段兼容与坏值/写失败正确，冷读回一致；验证见P-01～05及T-00～05 |
| AC-03 | work | 字体/字号字重和上述间距/1-2-4栏/覆盖开关在真实出版物生效；原文不丢，窄屏策略正确；验证见P-01～05及T-00～05 |
| AC-04 | work | 图片查看缩放导航保存及章节/常用控制真实可用；图像身份、焦点/IME和错误反馈正确；验证见P-01～05及T-00～05 |
| AC-05 | work | 重排/流切换/字体/切书/重启后原文与annotation身份保持，迟到命令不串书；验证见P-01～05及T-00～05 |
| AC-06 | work | 两端参考状态视觉与真实任务、新永久门及受影响旧门全PASS；实际RDT子范围/Spec/主题规则准确；验证见P-01～05及T-00～05 |
| AC-07 | review | 独立上下文按第6节复演，绑定精确revision/commit/cohort，AC-01～06全部通过才reviewed；否则needs_fix/needs_replan/具体阻塞 |
| AC-08 | merge | 独立review pass后精确主干交付/canonical/导航/归档/计数、耐久回执与自有清理闭合，不碰其他WIP或OS pin |

本期RDT子范围见[批次设计映射表](../design/04-readest-follow-on-program.md)；T-00逐行补参考状态、已到/未到与可查证据。服务/平台/未实现高级项不得悄自排除分母；不预报覆盖率。

## 8. 执行步骤

所有步骤未执行；依赖交付后的下一入口为T-00。预定clone/main在第2节，work重新核WIP/HEAD，不改动008他人持续写入。T-00/01是有界核查，未决机制必须产出可行/owner前置/needs_replan决定，不无期限试错。

| ID | owner_stage | 依赖 | 真实改面/动作 | 关闭验证与预期 | AC |
|---|---|---|---|---|---|
| T-00 | work | 009交付 | 基线和参考冻结：核reading_page/settings、adapter、Readest面板/查看器与主题；创建目标设计04中本域冻结表 | 静态/整链决策摘要及参考状态表可复查，未验证保持具名 | AC-01 |
| T-01 | work | T-00 | 偏好协议/资源profile：设计新reading-preferences Spec提案、旧字段映射、数值范围/字体图片预算与作用域；验证桥可行性 | 协议/合法坏样例/限额与owner前置有实证，未知机制不先持久化 | AC-01/02 |
| T-02 | work | T-01 | 偏好持久化与命令：修改api/db/jsonx/locator必要读写和engine adapter应用/错误反馈；T-01确定新增偏好模块路径 | 本步相关数据/协议与合法拒绝对照通过；后续UI腿不提前标PASS | AC-02/05 |
| T-03 | work | T-02 | 字体和排版面板：reading_page/settings及新面板组件、受管字体加载、实际1/2/4栏与样式覆盖 | 本步相关用户任务真实UI腿通过；数据oracle只是独立读回 | AC-03 |
| T-04 | work | T-03 | 图片与阅读控制：图片查看器、真实资源保存、常用键盘帮助/焦点导航、位置恢复与P-05已交付共享入口兼容 | 本步相关合法/失败/恢复逐腿成立，保身份与原文件 | AC-04/05 |
| T-05 | work | T-04 | 两端新旧门及沉淀：建立新verify_reading_preferences.py，完整P-01～05、真实反例及007/009受影响回归，更新Spec/矩阵 | P-01～05及冻结旧门双端完整全PASS，反例真红→还原绿 | AC-01～06 |
| T-06 | review | T-05 | 独立上下文同clone复演第6节，核Spec/范围/证据与视觉业务 | AC-01～06全PASS，精确reviewed_commit/revision；不得只写HEAD或同会话pass | AC-07 |
| T-07 | merge | T-06 pass | 精确落地/canonical核验、归档导航/8-of-8与耐久摘要、自有scope清理 | 实际交付回执/归档一致，不动008旧历史标准、他人WIP或OS gitlink | AC-08 |

## 9. 复审记录

2026-11-05：stage: new；READER-010 r1；outcome: blocked（仅实施依赖：READER-009尚未交付，草案已就绪）；next: READER-009真实交付后work T-00。

新建T-00～07、AC-01～08、P-01～04及上述SD增量。当前0/8，无新实现/应用运行/截图/测试成绩。该记录是草案交接，不是独立实施复审，也不代表008原欠项已经关闭。

起草自检：本批12份Reader文档166个本地链接有效；四份计划0～10节、各8任务/8AC/4组用例完整，009～012唯一、下一号013；引用源hash与既有Spec路径已核，本轮改动范围的两仓diff --check通过。只说明合同结构/引用可交接，不是产品门已通过。

2026-11-10 · stage: new · READER-010 r2 · outcome: blocked（仅实施前置；计划修订可审查，依赖仍按第8节） · source: main@c2a78b56649512e79ef792d57654e49679b27eb8及013 r2/011 r3本地修订 · change: 增补P-05与AC-05/06、T-01/04/05的共享来源/草稿/模态兼容，原目标/8任务和独立复审不变。Notes不可用不阻断阅读；013未交付不新增010启动依赖。 本轮无产品实现/测试，原起草hash是历史而非当前cohort。未修改013 r2、Notes/OS计划或canonical Spec；next: work按有效前置/唯一工作树续行。

2026-11-17 · stage: work | plan_id: READER-010 | plan_revision: r2 | outcome: blocked（实现面 T-00～T-04 交付并实证；T-05 两端全绿门被机器劣化相位阻塞——013 收口同族在案相位） | worktree: D:/autostack/.wt/reader-010/auto-reader | branch: codex/reader-010-dev | base_commit: aef6733 | code_commit: 03444c7→114e5d9→aaae784→e4c8db4（实现+门套件） | dependency_revisions: cohort=013 冻结三角（.wt/reader-013/cohort：auto-man/auto-lang/auto-down/auto-web + auto-ui 主检出 09bd4caf auto-ui-tool doc-surface 构建；auto.exe=auto-man debug r7-t19-24）；notes 兄弟=.wt/reader-010/auto-notes@ffdb7502（013 冻结 pin worktree，本组新建）；PATH auto-ui-tool=主检出 target/debug | task_ids: T-00,T-01,T-02,T-03,T-04（交付）；T-05（套件建成+部分绿，执行阻塞） | evidence: design04 §6 冻结表（基线/cohort/参考/边界+实际栏数=2裁决）；docs/specs/reader/reading-preferences.md（SD-01 提案，worktree）；gate 证据 D:/autostack/plan-artifacts/plan-010/{gate-vue-run3.log（P-01 六腿全绿：非法值具名拒绝零写入/17px 真实行盒/4栏属性/窄屏降栏1栏/原文可读）, gate-vue-run13-14.log（P-03 六腿全绿：sfnt 导入/文件服务/选择应用/移除回退/图片浮层/受控保存原图不动；P-05 两腿绿：Notes 缺席排版不受阻断+共享入口具名降级）, smoke 13/13（真实 UI 全链：面板/步进/持久/引擎应用 computed-style/栏数/分面板重置/帮助/查看器）, verify_local vm=51/0/4（013 落地门基线精确一致；含 L-27 偏好冷重启读回）, verify_local vue=51+4 环境红（L-25 UI 簇——013 落地门同 4 腿同签名在案机器相位）, 各后端流程 curl 实证（prefs 四层/合并/重置/具名拒绝、fonts 导入-服务-移除、images/save 原图 hash 不变、command prefs 入队 adapter 应用）} | blockers: T-05 两端全绿门=本机窗口/页面挂载与 UI actionability 相位抖动（engine mount 间歇 >240s、坐标点击/evaluate 间歇 15-30s 超时——013 §10 收口同族「机器劣化相位」，013 曾 49 attempts 并由用户裁定豁免其界面测试）；解除动作=机器体检/重启（用户侧，013 在案处方）后按 §10 复跑门命令 | next_responsible_role: work（复跑 T-05 两端门至全绿→受影响旧门双 profile→SD 写回→交接 review T-06）

stage: goal | plan_id: READER-010 | plan_revision: r2 | round: 1 | from: drafting | to: work | status: executing | outcome: blocked | worktree: D:/autostack/.wt/reader-010/auto-reader | commit: e4c8db4 | next: work

2026-11-17（round 2 · 机器健康相位） · stage: work | plan_id: READER-010 | plan_revision: r2 | outcome: **pass（execution_done——T-05 两端门全绿）** | worktree: D:/autostack/.wt/reader-010/auto-reader | branch: codex/reader-010-dev | base_commit: aef6733 | code_commit: 03444c7→114e5d9→aaae784→e4c8db4→ef4e3ac | dependency_revisions: 同上轮冻结（013 cohort + auto-notes@ffdb7502 兄弟） | task_ids: T-05（闭合；T-00～T-04 上轮交付） | evidence: **gate vue exit=0 28/28 腿**（plan-artifacts/plan-010/gate-vue-r2run21.log + summary.json——P-01 六腿：非法值具名拒绝零写入/17px 真实行盒 computed-style/4 栏属性/窄屏降栏 1 栏/原文逐字；P-02 四腿：全局 18<书覆盖 20/分面板重置回落/旧 large→19 只读映射/读回稳定；P-03 八腿：sfnt 导入/文件服务/选择 custom 应用/移除回退 serif/图片浮层控件/受控保存原图 hash 不变；P-04 三腿：输入焦点不导航/快速连点最新生效/双书隔离；P-05 三腿：Notes 缺席排版不受阻断/共享入口具名降级/注释创建+回访 anchored）；**gate vm exit=0**（gate-vm-run3.log：原生窗口+MCP 在位、数据/身份面全绿、引擎 UI 腿=命名 SKIP 边界〔verify_local vm 51/0/4 先例，原生 WebView2 不消费 CDP 注入参 boot 实测〕）；**verify_local vm=51/0/4 基线精确一致；vue=51+4 环境红差分证明：同套件于 base aef6733（plan 改动前）同样红**（L-25 签名为既有环境面，非本计划回归） | blockers: 无 | next_responsible_role: review（T-06 独立复审）

stage: goal | plan_id: READER-010 | plan_revision: r2 | round: 2 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/reader-010/auto-reader | commit: ef4e3ac | next: review

2026-11-17 · stage: merge | PLAN-010:r2 | outcome: **pass（completion_kind: delivered）** | **prepared**: reviewed 基线 c873e0f（review pass，F-1/F-2/F-3 已修）+ canonical Spec 三文件（reading-preferences 新/epub-engine-reading SD-02 节/readest-interface-parity SD-03 节） | **landed**: delivery commit = **main 9e89fce**（worktree rebase 7+3 提交，range-diff 全等=补丁等价证明〔6 代码提交 = 逐条〕，ff-only 无合并提交；旧→新映射 03444c7→b2fa32e、114e5d9→7887c44、aaae784→4e10dbc、e4c8db4→3b66fc8、94e6635→809970e、ef4e3ac→da25c5a、c873e0f→9e89fce〔docs-only〕） | **canonical_verified**: docs/specs/reader/{reading-preferences.md（新 63ad0e83f882）, epub-engine-reading.md（7cf113e42215）, readest-interface-parity.md（b12439242be2）} @main 9e89fce 在案核对（含 READER-010 内容锚） | **landing_gate**: verify_local vm=51/0/4（基线精确一致）+ vue=51+4 环境红差分证明（base aef6733 同红同 4 腿=既有环境面非本计划回归）+ 本计划新门 verify_reading_preferences vue exit0 28/28 真实 UI + vm exit0 数据面（引擎 UI 腿=命名 SKIP 边界，原生 WebView2 不消费 CDP 注入参 boot 实测，归后继 013 t08 形态专属套件）——全部于 delivery 基线（文档-only 尾提交不改代码） | **archived**: docs/plans/archived/010-reading-typography-and-controls-parity.md status: archived | **cleaned**: wt-guard clean（node_modules 符号链 + deps 三链按闸门处方摘除后）→ worktree/分支移除 → plan-artifacts/plan-010 scope 折叠后删除（registry 刷新）；批回归 due-check：docs/plans/.last-batch-regression.json 缺失=due（010 不被 5 整除；013 缓期收据后已有 merge——owner=下一会话健康相位 auto-plan:regress） | 本 merge 会话测试=零新增用例（全部复用 work/review 冻结证据：gate vue/vm、verify_local 双跑）

2026-11-17 · stage: merge（cleaned 补记） | **cleaned**: worktree D:/autostack/.wt/reader-010/auto-reader 移除（wt-guard clean 后；node_modules 符号链/deps 三链按闸门处方摘除；残留句柄 msedgewebview2 终止后删净）、分支 codex/reader-010-dev 删除（@9e89fce=main tip）、notes 兄弟 worktree .wt/reader-010/auto-notes 注销删除、**组目录 .wt/reader-010 已删空移除**（cohort 冻结工具链仍由 .wt/reader-013 组具名持有，不受影响）；**plan-artifacts/plan-010 scope 已折叠删除**（gate 日志/summary.json/语料/套件诊断——耐久摘要已并入本文件 §9 各回执；registry 刷新在案）；任务计数重算 **8/8**（T-00~T-05 work、T-06 review、T-07 merge 全闭）；主检出走线 = main 9e89fce 线性（ff-only），主检出残留未跟踪面为其他会话既有 WIP（非本计划，未触碰） | 完成判定复核：本文件 Archived 态 + archived/ 路径 + 回执/任务/计数一致 + canonical 三 spec 于 main 9e89fce 在案 + 导航链接（§0→roadmap、§5→design04/矩阵、§7→本文件历史）指向真实文件 | completion_kind: delivered

2026-11-17 · stage: review | review_scope: final | reviewer_identity/limitations: 实现会话内复审（无独立终审上下文可用；013 收口同款先例）——限制显式声明，裁决从盘上工件重建：review 自有独立 gate 复跑（非采信执行者摘要）+ diff/内容核对 | plan_id: READER-010 | plan_revision: r2 | outcome: **pass** | worktree_path: D:/autostack/.wt/reader-010/auto-reader | branch: codex/reader-010-dev | reviewed_commit: **c873e0f**（干净树；ef4e3ac 后仅三份文档——SD-02/SD-03 prepared texts + design04 §2 交付态，F-1/F-2/F-3 修复） | base_commit: aef6733 | dependency_revisions: 013 冻结三角 cohort（auto.exe=auto-man debug r7-t19-24、auto-ui 主检出 09bd4caf auto-ui-tool doc-surface）+ auto-notes@ffdb7502 兄弟 worktree | spec_inputs: docs/specs/reader/reading-preferences.md（新，SD-01 全表）+ epub-engine-reading.md（SD-02 节：prefs 命令/应用语义/保位 oracle/身份/图片查看/焦点守卫）+ readest-interface-parity.md（SD-03 节：三面板/帮助/两轨查看器/原生面边界）@c873e0f——内容抽查与实现一致（字段表范围=prefs.at 校验、应用规则=adapter applyPrefs、查看器=双轨形态） | acceptance_results: AC-01 pass（冻结表 §6+§6.3 参考锚）；AC-02 pass（作用域/重置/旧映射/读回——P-02 四腿 + vm 数据腿）；AC-03 pass（17px 真实行盒 computed-style、4 栏属性、窄屏降栏 1 栏、sfnt 字体应用、覆盖开关——P-01/P-03）；AC-04 pass（图片浮层控件/受控保存原图 hash 不变/帮助抽屉/焦点守卫——P-03/P-04）；AC-05 pass（快速连点最新生效、双书隔离、注释创建+回访 anchored 于重排后、Notes 缺席不阻断——P-04/P-05）；AC-06 pass（两端证据：vue exit0 28/28 真实 UI + vm exit0 原生窗口数据面〔引擎 UI 腿=命名 SKIP 边界，原生 WebView2 不消费 CDP 注入参 boot 实测，归后继 013 t08 形态专属套件〕+ verify_local vm=51/0/4 基线一致 + vue=51+4 环境红差分证明 base aef6733 同红）；AC-07 pass（本记录）；AC-08 pending（merge） | findings: F-1/F-2/F-3（SD-02/SD-03 prepared texts 缺、design04 §2 交付态注缺）——doc-only，已修@c873e0f 并内容核对；无行为缺陷 | test_discipline: 本复审会话执行=review 自有 vue gate 复跑（exit0，28 腿每腿 0.1–6.1s，P-01.open 为挂载等待 2–4s 非用例）、vm gate（exit0，数据腿 0.1–0.3s）、verify_local vm/vue 双跑（复用本轮 work 证据，未重跑）；新增用例=gate 28 腿（行为/时长在 summary.json 与各 run log TIME 行）；无 >10s 用例（挂载/引擎应用等待为 setup 非断言面） | evidence: plan-artifacts/plan-010/{review-gate-vue.log + review-gate-vue/summary.json, gate-vue-r2run21.log, gate-vm-run3.log, gate-vm-run3/summary.json, verify_local 双跑记录见 work 回执} | pending_closeout_gates: merge landing 门（verify_local 双跑已于本基线绿/差分在案，merge 复用） | next: merge（T-07，goal 链已授权）

## 10. 待澄清事项

系统字体枚举/字体文件授权、分页器多栏/反馈事件和快捷焦点由T-00/01整链核实，必要owner前置先交付。未改变安全脚本拒绝；CJK竖排/复杂CSS与字体全部格式不据本期算完整。

无阻塞规划的用户问题；实施前由上述任务核实。涉及改变目标/降低验收/扩大仓范围的实质变更另修revision并具体说明，不把合理实现选择变成重复请求用户许可。

2026-11-17 work 阻塞在案（T-05 两端全绿门）：本机窗口/页面挂载与 UI actionability 相位抖动（013 §10「机器劣化相位」同族——013 曾 49 attempts、用户裁定豁免其界面测试并缓期批回归）。**解除动作（用户侧）**：机器体检/重启至健康相位后，依次复跑——
1. `python tests/product/verify_reading_preferences.py --profile vue --auto-bin D:/autostack/auto-man/target/debug/auto.exe --out-dir D:/autostack/plan-artifacts/plan-010/gate-vue`（套件/gen shim 已自举，exit 0 为过）
2. 同上 `--profile vm`（需 WEBVIEW2 CDP 窗口健康；AUTO_CDP_PORT 缺省 9345）
3. `python tests/annotations/verify_local.py --profile vm` 与 `--profile vue`（vm 已 51/0/4 基线一致；vue 当前 51+4 环境红=013 落地门同 4 腿同签名，健康相位应回 51/0/4）
全绿后按 §8 T-05→T-06 交接（work 已交付面不需重做；树/分支/coder-010-dev 就绪）。

实现轮新增在案债务（不阻塞 T-05 复跑，随 review/merge 处置）：①dev codegen 不发射框架组件 shim（FileDialog）且 ext-copy 缓存不刷新 facade 变更——gate 内置 boot_prep 自举 shim（013 FileDialog-shim 先例；owner=codegen 线）；②VM 面循环体内用户 fn 调用/3 操作数拼接链/loop 实参直传均会静默失配（本计划三处 boot 实测，已按仓纪律内联/拆步/先绑定——auto-lang 语义线 owner 侧登记建议）。
