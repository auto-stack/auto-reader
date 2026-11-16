---
plan_id: READER-013
status: archived
feature_name: EPUB 摘录接入 Notes FeaturePack
author: [Codex]
created_at: 2026-11-07
updated_at: 2026-11-16
plan_revision: 5
current_step: 4
total_steps: 8
depends_on: ["READER-009", "auto-notes/NOTES-006"]
supersedes_spec_components: [docs/specs/reader/reading-annotations.md, docs/specs/reader/epub-engine-reading.md]
new_spec_components: [docs/specs/reader/notes-featurepack-host.md]
touched_goals: []
---

# READER-013 · EPUB 摘录接入 Notes FeaturePack

## 0. 变更摘要

让读者从 EPUB 真实选区创建共享笔记，重启后读到从 Notes 修改的内容，可靠回到原句。

[AutoOS 当前联合计划](../../../auto-os/docs/plans/067-notes-featurepack-product-closure.md) · [Notes 服务与组件](../../../auto-notes/docs/plans/archived/006-featurepack-service-and-editor.md) · [后续完整标注工作区](011-annotations-notebook-and-interoperability.md)

## 1. 目标

首版交付范围见 AC-01、AC-02。动态加载、跨进程 UI、AutoLens、图片/公式、词典/AI、知识库加工以及 ACE/AGE 切换留给后续计划。

## 2. 架构方案

Reader 采集、验证及解释锚，挂载 Notes 编辑组件，按书查询并显示高亮。服务持有正文和修订；草稿按实例通过 Notes 公共适配持久管理。纯书签继续由 Reader 管理。

## 3. 技术栈

reading_page、doc-surface、reader-locator、现有 annotations v1/v2 与固定版本的 Notes 组件。

## 4. 需求分析与背景调查

本次授权起草计划。2026-11-07 基线 cd95ca64；docs/specs/reader/{reading-annotations,epub-engine-reading}.md、src/back/{annotations,locator}.at、src/front/pages/reading_page.at、src/assets/engine-assets/engine-adapter.js。READER-011 现有样式、检索和导入导出目标独立验收。

## 5. 详细设计

从真实选区取得原句、CFI、上下文、book_id 和 source_hash，校验后调用捕获；按书/章展示 Notes 返回的条目。接回访事件后重新验证来源，失效或歧义时显示原摘录和需重定位。处理中显示待保存，收到提交回执后呈现持久高亮。服务不可达时仍可阅读并恢复未提交草稿。

首批只处理新建 EPUB 共享笔记。保留旧 v1/v2 本地标注、导出和纯书签；旧条目明确标为本地，保持既有编辑路径。新条目用 note_id，只在服务写正文。全量迁移另行排期；将来按 book_id/source_hash/annotation_id 映射并核对回执后移交所有权。011 可直接消费共享笔记；本切片无需等待 010/011 的完整交付。

### 2026-11-10 r2 数据与产品合同（延续；当前依赖见r3）

联合收口由 [OS-067](../../../auto-os/docs/plans/067-notes-featurepack-product-closure.md) 承接，实施基线 auto-reader@38f1a14aa7e41fddf5e0c457fbf3771e31f2a246。落实 F-02～07。原 T-01 仅做了 TXT 基线，EPUB/原生真实选区基线待补，T-02 实施中；current_step 计已完整关闭任务。当前 record 的 API 与冒烟成绩保留，不推导最终 AC 通过。

- 捕获入口从服务当前受管书目和已验证 locator 提取真实 book_id/source_hash/title/author/chapter/quote/CFI/context。前端仅发送选区/locator 的不透明提案 ID 或已验证来源，后端重新核书目、source_hash、quote 与当前读会话，复用 locator.at/jsonx.at 及现有选区入口。禁止把浏览器自报“验证通过”、固定 book_version=v1 或空作者用作已知来源。Notes 验结构，Reader 验锚语义。
- 每次明确创建意图先持久保存随机 operation_id 及不可变 payload；attempt_id 每次调用新建，丢回包/重开后同意图保持原操作。不用 book|quote|text 哈希判断意图，两个位置同文、同处主动新建同文都各有身份。已有哈希操作写入的笔记可读，不重写旧回执；未决旧操作先查原回执再由用户明确新建，避免恢复时产生重复。
- 草稿与异步任务消费 Notes 的共享适配。Reader 只映射当前书、locator 与页面实例；切书、关闭抽屉、切笔记都有 generation 守卫；捕获后继续输入不能被成功回包清掉。按 note_id/base_revision 恢复编辑，失败与冲突分开，Rebase 后重新保存是新意图。
- 共享列表按 Notes next_cursor 翻页，章节分组来自保存的来源，至少第51条可达；每次重新进入读页/抽屉显式刷新。跨应用实时推送不在本期，打开编辑项时重读修订。旧本地条目清楚标来源，仍用原编辑/导出路径；共享正文只写 Notes。
- 来源动作从 note_id/source 发出，到 Reader 后重新定位并绘制原 canonical range，复用引擎已有命令/overlay能力。无法唯一验证、原书缺失或版本变化显示原摘录与 needs_relocate，不能落到第一处相同文本。持久高亮按 note_id 作为稳定标识，重排/重开保持，避免重复绘制。
- 本期支持范围内的 EPUB 高亮、来源回访必须通过。具体 overlay 命令若未打通，T-06 先记录实际引擎接面和最小前置；不通过则相关 AC 保持待做，不能借 READER-011 的更丰富样式延期本期基础高亮。
- Notes 服务发现/授权通过 OS M1/M3 的生产入口获得，读者无需编辑测试 policy。服务不可达可继续读，未保存草稿有可见恢复入口。纯 props 组件属于 UI 展示，草稿及传输公共机制由 Notes 负责，Reader 不再各自实现另一套保存协议。
- 采用构建固定版本清单记录两个 pac.at、组件/公共适配 SHA/hash、引擎版本。当前 VM 后端替代 Rust 发射链的支持范围必须绑定正常启动命令和实测，前端原生 VM 仍需真实验证，后端使用 VM 本身不代表完成原生 UI 验收。

### r2 规范增量补充

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-02 | modify | docs/specs/reader/reading-annotations.md | 单应用本地注释→旧本地与新共享入口归属、稳定 note_id/operation_id、正文唯一写入 | 兼容且避免双写 | AC-02/05/07 |
| SD-03 | modify | docs/specs/reader/epub-engine-reading.md | 现有选区定位→已验证来源捕获、共享来源回访/overlay及失败状态 | 精确范围完整闭合 | AC-01/05/06 |
| SD-04 | add | docs/specs/reader/notes-featurepack-host.md | 细化 SD-01 为包版本、按书分页、持久草稿消费和产品启动/授权 | 明确实际宿主支持面 | AC-05/06/07/08 |


### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/reader/notes-featurepack-host.md | 从现有单应用或探针边界扩展为第 2、5 节的产品契约 | 固定真实宿主行为与数据归属 | AC-01/02 |

### 2026-11-13 r3 当前依赖与生产交接顺序

[NOTES-006](../../../auto-notes/docs/plans/archived/006-featurepack-service-and-editor.md) 已归档8/8；归档记交付80a6d98b8d2bf28eb4fbffb5330a6fb4458f4062，当前Notes主检出ffdb75021d0b696958093c56d487e770e2a3cf17包含该提交。本Plan继续executing、0/8。包fp_editor/fp_host当前SHA前16位分别为355cab805b644a9c/3342f3e267276442，与交付Spec一致。Notes002后续工作与本首包文字能力无整Plan前置关系。

当前Reader基线aa58fef763e440394484662e102329b7ee7f0471。现有代理仍带book_version=v1/author空，未发送source_hash/title，并以内容hash派生新建ID，读取列表只取首50条；组件消费未见fp_host导入。本轮只读观察，未复跑产品。

消费的权威接口为 [Notes现行规格](../../../auto-notes/docs/specs/notes/featurepack-service-and-editor.md)。来源外层为7键闭集book_id/source_hash/title/author/quote/chapter可选/locator，locator要求kind/value/v形状。T-06要设计与Reader canonical locator的无损映射并验证服务约束（quote/title/author长度与未知作者的实际书目处理），不能把原始CFI范围JSON直接假定为服务可接受。旧本地锚与新共享来源的对应关系必须可验证，字段不满足则给明确错误或修订接口前置。

006交付的fp_host是公共状态/身份/事件函数；Notes本地/api/fp/draft/*为主应用scratch面，不属于外部notes.fpack/1。Reader草稿检查点由Reader后端持有，复用公共状态，保存本书/locator/payload/operation和输入版本。该存储改面归本Plan T-02，禁止把Notes的本地scratch路径当授权外部接口。

OS-067现为executing r2、2/7，T-02生产接线partial，旧脚本host/combo成绩不能关闭它。OS最新P-01～07确认bin路径/命令行、pac声明、health版本、客户端环境、每宿主凭据、跨进程单实例和杀后恢复尚未闭合。Reader pac目前无daemon声明，fp_base只读NOTES_DAEMON并回退17819；fp_cred只读NOTES_FP_CRED。因此Reader T-02须提供真实启动模式的声明及后端注入消费子面，以非默认地址验证不会被回退掩盖。Notes主窗口装配改面由OS牵头，已归档006继续作为固定输入。

| 阶段 | Reader任务 | OS对接条件 |
|---|---|---|
| A 可立即推进 | T-01 EPUB/旧注释基线与T-06已交付接口映射 | OS T-01已完成；与OS T-02契约/运行时前置登记同期，消费已归档006 |
| B 同期实现 | T-02真实来源/ID/草稿/启动声明与后端环境消费→T-07分页/基础高亮回访 | OS T-02并行补生产门；开发可用隔离服务。Reader向OS交接T-02启动消费子面即可支撑OS冷启动验证，其他部分继续推进 |
| C 生产验收 | T-03→T-08真实双端R-01～05 | OS T-02须先出生产回执；OS不能以等待Reader T-03/T-08为由推迟生产门闭合 |
| D 顺序交付 | T-04→T-05复审/交付 | OS T-04在Reader T-08后做联合门，复用固定Reader提交；Reader不等OS整Plan归档才实施/验收 |

Notes006已有用户裁定的主应用VM edit输入边界（create真实输入+状态，edit输入以Vue证据验）。本Plan的原生Reader输入、保存与回访仍须执行，当前没有把其本地边界扩用到Reader的授权。若遇同类引擎缺陷，提供最小反例和owner前置，维持本Plan对应AC待完成。

### r4 正式UI前置消费（2026-11-13）

OS T-02的装配轮已提交72f962f，整体保持partial。运行时health/宿主配置/跨进程单实例由 [auto-ui/PLAN-083](../../../auto-ui/docs/plans/083-featurepack-daemon-runtime-contract.md) 承接，UI081/082仍负责各自路由/对话框改面，不能代替后台启动交付。

Reader T-01/T-06立即开展；T-02真实来源/ID/Reader草稿、T-07分页/高亮回访可与083同期实现。启动/私有配置输入与083 T-00冻结接口对齐，083不等待Reader终态。本计划T-03/T-08仍在OS生产回执之后。

| Reader消费规则 | 当前约定 |
|---|---|
| 客户端地址 | 桌面生产读015_NOTES_DAEMON；未注入时才使用独立/测试NOTES_DAEMON，最后原默认地址仅作开发降态；双键并存优先级在T-06和OS/083同表冻结，非默认端口必须验 |
| 服务端端口 | AUTO_HTTP_PORT是Notes生成服务消费键，AUTO_HTTP_SERVICE_JSON优先级更高；NOTES_DAEMON_PORT不作为生成服务已支持键 |
| 凭据 | 只取自身受管凭据，后台首次调用前可见；不读取完整服务policy、不把cred进入页面或日志；实际上下文传递采用083已交付机制 |
| Notes声明 | 6a7b0e7已给Notes pac添加daemon，Reader自己的声明及后端消费仍归本计划T-02 |
| 杀后恢复 | v0重开Reader窗口触发生产ensure，恢复草稿并沿原operation查询/重试；当前不要求窗口内自动重ensure |
| 原生边界 | Notes主应用局部VM裁定继续单列，Reader完整原生捕获/输入/回访仍须验证；同类UI缺陷按实际反例交owner处理 |

OS在083交付和本计划T-02启动消费子面可运行后，关闭其T-02冷启动/授权/恢复门，再供本计划T-03/T-08使用；不依赖本计划完整双端验收才能交付启动门。此顺序保持无环。

### r5 与Reader-009的实现顺序（2026-11-13）

本节纠正r3/r4对Reader同期实现的排程。当前 [READER-009](009-workspace-delivery-and-import-seams-closure.md) 仍executing，唯一权威实现树D:/autostack/.wt/reader-009/auto-reader（codex/reader-009-dev），本次观察HEAD=f6ab049ab65e16de0f84a900a84a38400ee3e05f，干净。相对009 base 3bd4b420的实际改动包含src/back/api.at、db.at、locator.at、src/front/pages/reading_page.at，与本Plan的来源/代理/定位/编辑接面重叠，且009仍在固定工具链下收口书库和双端门。

因此当前产品实现顺序为009独立复审→主干交付→明确代码交接→013重基线并实现。009的完成依据为实际验收与精确落主提交，不能只看归档位置或进度数字。此处是同一产品稳定基线与写入交接的前置；006和UI083的职责仍各自成立。

等待期间可只读核006/083接口、研究009已提交的选区/locator变化、在本Plan记录字段/样例设计和外部scratch准备测试数据。T-01/T-06的产品基线确认与完整关闭需009交付后完成；提前准备不能计实现完成。当前不新增Reader产品代码、构建/验收分支或抢占009实现树。

| 时点 | 当前可推进 | 交接/关闭条件 |
|---|---|---|
| 009执行期间 | 009继续本仓实现/验收；UI083正常实施；OS处理独立发布/凭据收口；013只读规划/样例准备 | 不向009插入FeaturePack产品改动，不用旧main代码判013最终接口或成绩 |
| 009交付后 | 013 T-01/T-06核新main，消费009明确提交、006包、083字段 | 冻结Reader/tool/profile基线，重新核source/locator与存储兼容；此前013已有局部代码只作待复核基础 |
| 然后 | 013 T-02/T-07实现并交启动消费子面 | UI083若已交付则直接消费；尚未交付可做业务实现但生产门保持待验 |
| 运行时和Reader启动子面就绪 | OS T-02生产验收→013 T-03/T-08→OS T-04联合门 | 仍按原产品验收和最终各仓复审交付 |

009与013当前分别记录不同实施位。后续work在009交接时依最新仓规约确认013唯一工作位、分支与实际HEAD，本轮不创建或切换实现树。UI081/082等009前置的具体状态由009 owner记录，013不替009重做或抢先关闭其验收。

### 2026-11-14 T-06 接口核对与服务约束实测；T-01 材料就绪（复跑被新 main 工具链滞后阻塞）

工作树 D:/autostack/.wt/reader-013/auto-reader（codex/reader-013-dev，base 36f4384；兄弟 clone auto-notes pin ffdb75021d0b696958093c56d487e770e2a3cf17）。原始证据 D:/autostack/plan-artifacts/plan-013/。

**T-06 已闭合**（AC-05/06 接口面）：

1. 组件锚核对：fp_host/pac/package 原始 sha256 与 Spec 冻结表一致（3342f3…/8c802c…/ee1cb0…）；fp_editor 原始 sha256 因行尾差异在主检出与兄弟 clone 间不同（355cab80 vs f139a2fc），但 git blob 身份一致（33176a08…）。**登记：raw sha256 锚对行尾敏感，后续核对应以 git blob 身份为准**（版本锚实践观察，归 Notes 侧账）。
2. NOTES-003 观察件：auto-notes master a99418c 改了 fp_editor.at 内容而 package/pac 未升版。013 依赖仍按 Spec 冻结表 pin ffdb7502，不受影响；「内容变更=版本变更」纪律的执行情况归 NOTES-003 记录。
3. 服务约束实测（plan-013/probe_fp_constraints.py × OS-067 gc-target 发布件 auto-notes-57d3816f-back.exe 直启，12/12 PASS，t06_service_constraints.log）：7 键闭集、source_hash 哨兵拒绝、author/title/quote 1..=256、locator value 1..1024、未知凭据 permission_denied，全部具名 invalid_request 文案在案。**映射规则就此冻结：locator.value = 完整 reader-locator v1 canonical JSON（实测代表性 590 字符被服务原样接受），kind = canonical kind，v = 1；>1024 时 Reader 侧预检具名拒绝，不截断不降级**。真实产品 max 尺寸由 T-01 复跑的 L-11e/L-25d 检查核销。
4. 现有 fp 代理（api.at:415-491）与冻结契约差距清单（T-02 改面）：来源缺 source_hash/title、含未知键 book_version、author 空；operation_id 内容哈希派生（F-03）；attempt_id 常量；列表只取首 50；fp_host 未导入；pac 无 daemon 声明（G-02 Reader 半）；fp_base 键序应为 015_NOTES_DAEMON > NOTES_DAEMON > 默认（r4 表）。
5. 检查点存储设计（T-02 实施输入）：Reader 后端本地表（draft_key=fpdraft|local|reader|\<book_id\>|\<instance\>，text/state/op/base_rev/input_ver 分列，对称 fp_drafts 形态），检查点=提交前/冲突态/切换笔记；Init 恢复 saving→pending；成功/Discard 清槽。Notes /api/fp/draft/* 是主应用 scratch 面，非外部契约（r3 已裁定）。
6. overlay 真接面：foliate-view addAnnotation/overlayer 在库（foliate-view.js:390），engine-adapter.js 未接线——共享笔记持久高亮未打通。最小前置（T-07）：adapter 增加把 note locator（canonical→CFI range）转发 view.addAnnotation 的命令通道 + 重排/重开重绘；未打通前 AC-06 基础高亮保持待做，不借 READER-011 延期。
7. 选区→保存→回访链路确认：adapter onSectionMouseUp → POST /api/reader/locator（会话提案）→ GET 提案 →「批注所选」对话框 → annotations-v2（locator_json）→ verify-ann oracle 回访；失配诚实 needs_relocate。

**T-01 材料（worktree 提交 ffdb311 + 修复轮 90ed0bd/9b78136）**：夹具追加跨段/跨章重复句（山月不知心底事 ch1×2+ch2×1，occurrence=3 目标）；新 ui_checks_epub.mjs（真实 foliate Selection 链 + 批注所选按钮 + 重排回访）；ui_checks.mjs 追加重排回访腿；verify_local.py 追加 EPUB dup 腿、locator 尺寸测量、L-25b/c/d 服务端核对。

### 2026-11-14 晚 T-01 复跑收口（vue 55/55 全绿；vm 51/0/4 具名 SKIP）

**阻塞根因修正（对早前「工具链早于方言消费」结论的收窄）**：36f4384 的 `auto build`（A2R rust 发射链）在三种工具上同败——11-11 PATH 工具、17:31 auto-man master 重建、以及 **009 已验证 cohort 的 pin 重建**（auto-lang@09119bd3c/auto-man@03bb65e/auto-web@bf72baa/auto-ui@7823ced3/auto-down@58ea33f，终审 transport 30/30 即此 cohort）。该失败即 013 r2 在案的 **rust-emission 装配缺口**（「本仓 origin/main 同失败」，owner=engine/适配线）——009 的门全部走 `auto service --server vm`，不经此链。批回归 DUE 跑 `auto build` 类门时会命中同一红，仍由 auto-plan:regress 分诊。

**T-01 实际解锁三件**（均在 .wt/reader-013/ 内，不动各主检出）：①cohort pin 重建 auto CLI + auto-ui-tool（VM 服务路径可用）；②`auto run -r vue --server vm` 生成前端 codegen（dev 路径现场生成；`auto build` 不需要成功）+ 主检出 gen 配置复用 + pnpm install；③gen 树 FileDialog.vue bootstrap shim——dev codegen 不发射框架组件 shim 而生成的 bookshelf 引用它（vue 轨 `v-if="picker_open"` 仅原生模式挂载，shim 行为中性；真实发射归 codegen 缺口 owner，shim 仅 gen 树不进仓）。

**复跑成绩**（t01_verify_local_vue.log / t01_verify_local_vm.log）：vue **55/55 全绿**——TXT UI 14/14（含重排回访 L-U12/13/14）、EPUB 引擎选区 E-U01～E-U06/E-U08～E-U11 全过（真实 foliate Selection → adapter canonical/occurrence → POST /api/reader/locator 200 → 批注所选对话框 → 保存），服务端 L-25c **occurrence=3**（跨章重复句计数端到端实证）、L-25d **locator 560 字符 ≤1024**（与 T-06 P8a 代表值 590 吻合，映射规则端到端确认）；vm 51 PASS / 0 FAIL / 4 SKIP（SKIP=UI 腿具名 N-003-8 原生轨不可达，历史在案）。

**产品观察（E-U07 → 归 T-02/T-07 抽屉改面）**：保存后抽屉条目持续显示 needs_relocate（>3s，重进后消失且回访命中）——verify-ann 异步期间抽屉状态显示面；锚有效性不受影响（L-25c/d + E-U10/E-U11 双证）。

**产品流程确认（修正脚本假设）**：引擎选区后对话框不自动弹出——用户点「批注所选」按钮，页面经 GET /api/reader/locator?session_id 取会话提案开对话框（reading_page.at:2144 SelAnnotate）；GET 注释记录的 locator 字段名为 `locator`（dict），与 POST 入参名 `locator_json` 不同（实测）。

### 2026-11-14 深夜 T-02 实现面落地（代理面 15/15；UI 完整链验收留 T-03）

工作树提交 8571948（pac.at + api.at + reading_page.at）。**已落地**：

1. **真实 7 键来源**：代理回查受管书目（book_json）组来源——book_id=book:\<id\>、真实 source_hash（sha256:…，哨兵拒绝）、title、author（空 → 「未知」占位，与导入层约定同形）、quote（>256 本地具名拒绝）、chapter（>0 才带，可选键语义）、locator。locator 两形态：EPUB=canonical reader-locator JSON（kind/version 取自文档，value=原文，>1024 具名拒绝）；TXT 段锚=kind=reader_para + canonical 段锚文档。r2 合同后端复核 quote：TXT 段锚路径 quote 须在本章正文逐字在场（chapter_json 回查）；EPUB 路径的 quote 已由 locator 提案环服务端核对，不重复。
2. **操作身份**：operation_id 每意图分配（ASCII 计数器形态 `rdr|<book>|create|c<N>`，r2 字符集实测），同意图重试复用、成功/Rebase 换新；attempt_id 每次调用新；空值本地具名拒绝——内容哈希派生废除（F-03）、常量 attempt 废除。
3. **fp_host 消费**：`use notesfp.fp_host: fp_state_next, fp_draft_key`（点路径形态）——状态转移全部经状态机（type/submit/ack/error/conflict/rebase），draft_key 同形（fpdraft|local|reader|<target>|<instance>）。
4. **Reader 草稿检查点**：新端点 /api/fp/draft/put|get|delete（Reader 本地 data_dir/fp_drafts/，分列 text/state/op/base_rev/input_ver 对称服务端 fp_drafts 形态，64KiB 槽上限，verified_write 读回校验，ph1 文件名冒号消毒——Windows 文件名实测）。检查点时点：出站前落盘（丢回包/关页同操作恢复重试）、冲突态落盘（保输入）、Init 恢复（持久 saving→投影 pending）；成功/显式 Discard 清槽。**实测坑**：.at 多行 return 表达式只取首段——逐语句累积（仓内惯用法）。
5. **pac daemon 声明**：`daemon: "015-notes"`（Notes pac 6a7b0e7 同形；OS-067 P-02 Reader 半、G-02）。
6. **客户端键序**（OS-067 R-2 冻结）：015_NOTES_DAEMON > NOTES_DAEMON > 缺省开发降态。**键序实证**：015 指死端口 + NOTES_DAEMON 指正确服务 → capture 500、Notes 收据 not_observed（正确服务零接触，同 ID 重试安全）。
7. **双层信封解码**：冻结 Notes 服务响应为双层（r2 时代单层——当时前端单 parse 可用；冻结后不可），fp 四处理器补 SelAnnotate 同款解码（t1.substr(0,1)=="{" 再 parse）。

**验证**（plan-013/）：代理面 e2e **15/15**（t02_proxy_e2e.log：空 op/坏 quote/超长/书不存在具名拒绝、TXT 段锚 capture+复核、EPUB locator 映射 value 510≤1024、同 op 同载荷 replayed=true、同 op 异载荷 request_conflict、草稿 roundtrip+64KiB）；键序实证（上）；前端 SFC 再生成（fp_host 点路径 26 处落码）+ fp 抽屉冒烟 **4/4**（进书/开抽屉/列表经代理加载/全链零页面错误）。

**余项（T-03 入口）**：UI 级完整创建/编辑/冲突/重开恢复链走查与 verify_featurepack_host.py（R-01～05）随 T-03；生产注入链（083 交付后 015_NOTES_DAEMON/凭据真实注入）随 OS T-02 生产门。**启动消费子面已可运行**（pac daemon 声明 + 键序消费 + VM 服务验证），OS 可消费。

### 2026-11-15 T-07 实现面落地（分页/来源回访/高亮接线；UI 7/7）

工作树提交 b1592a1（engine-adapter.js + library.at + db.at + api.at + reading_page.at）。**已落地**：

1. **按书分页**：FpListLoad 改 seq 降序游标循环（响应无 next_cursor——末条 seq 作下一页游标，空页即止，40 页=4000 条护栏）；每次抽屉打开/显式刷新全量重拉（r4 冻结语义）。实测 102 条样例跨页（page1=100 limit、page2 续读、全循环总数吻合、页内 seq 降序）；UI 抽屉渲染 107 条。
2. **高亮接线**（T-06 登记的最小前置闭合）：foliate-view addAnnotation 的绘制经 draw-annotation 事件交宿主——adapter 注册 Overlayer.highlight 落墨；fpHighlights 会话注册表（note_id 稳定标识）；section load 重放重绘（重排/重开不丢、addAnnotation remove-first 不重影）。命令面新增 annotate/unannotate：POST /api/reader/command/annotate（value 须 epubcfi( 前缀 + note_id 非空，具名拒绝；library.reader_command_put_v2 分支，v1 调用方透传不变），adapter execCmd 消费。
3. **来源回访**：抽屉条目「回访」→ fp_note_get → source.locator 映射回 → canonical（epub_range）走 /api/library/locator/verify 环核验 → 匹配才 engine goto（canonical resource.spine_index 为 **1 基**——提案环 +1 入库、verify 同口径；goto 索引 = spine-1，t07 实测）+ annotate 高亮；失配诚实 needs_relocate + 原摘录展示（不跳第一处/不静默）；reader_para 段锚走章节装载路径。
4. **ui_checks_epub 修复**：TOC 抽屉开着会盖住批注所选按钮（absolute 左栏覆盖，选章后未关）——按抽屉标题 exact 文本判别后关闭；真实引擎捕获流复跑 10/10。

**验证**（plan-013/）：命令链 **8/8**（会话建立/annotate+unannotate 入队/形状拒绝/poll 带 op+payload）；102 条样例跨页分页语义全过；UI **7/7**（t07_ui.log：分页渲染 107 条、坏锚→needs_relocate+原摘录、真锚→goto+annotate 命中、fpHighlights 注册=1、全链零页面错误）。**实测坑**：回访 goto 引发整页重渲染会吞没同页第二次 Playwright 点击——两阶段断言（各自新鲜加载）规避；伪 canonical 夹具（自构 context 窗口/0 基 spine/占位 hash）被 verify 逐项诚实拒绝——oracle 语义与真实引擎捕获（服务端算 context）互补验证。

**余项（T-03 入口）**：R-01～05 完整双端 UI 验收（verify_featurepack_host.py）随 T-03；51 条样例已达（107 条 >51），T-03 的分页腿直接复用本数据面。

### 2026-11-15 阶段落地（phase landing 至 main；计划保持 executing）

用户裁定阶段合入（OS-067 T-02 已收口、其编排消费态已指向 8571948，交付 pin 待本合入补齐）。**合入前回归门**（HEAD=b1592a1，受影响面全套）：verify_local vue **55/55**（0 FAIL/0 SKIP）+ vm **51/0/4**（SKIP 具名 N-003-8）——T-02/T-07 改动后的 annotations/library/reading 全链回归绿（landing_verify_vue.log / landing_verify_vm.log）。合入内容=工作树 5 提交（ffdb311/90ed0bd/9b78136 测试材料 + 8571948 T-02 核心 + b1592a1 T-07）；计划保持 executing（T-03/T-08 验收链未走，不记独立终审 pass）。

### 2026-11-15 T-03 闭合（verify_featurepack_host.py 23/23；R-02/03/04 生产输入故障对照全过）

工作树提交 86faafd。OS-067 T-02 生产回执（r8：gate-boot4~7 四腿 + committed n-13 回执持久）在案后，以**真实生产启动输入**驱动：OS 供给脚本（fp_provision_policy，受管 policy/凭据——cred 仅内存/env 传递，日志仅指纹）+ **发布件** notes-service.exe（6939bafa，r8 同 sha）+ Reader 后端仅注入生产键（015_NOTES_DAEMON=非默认端口 17921 + NOTES_FP_CRED，无 NOTES_DAEMON）。腿与结果（**23/23**，t03_verify_host.log）：

- **R-2 生产键消费**：17819 零监听（缺省回退排除）→ capture 经注入键 ok + 真实 7 键来源（sha256/山月小说）。
- **R-3 凭据/授权对照**：未授予书 → permission_denied；撤销 → 拒；再授予 → capture ok 恢复。
- **R-4 故障对照**：服务被杀 → Reader 可继续读（r2 合同）+ capture 诚实传输失败；错版 interface 占用（other.svc/9）→ 诚实失败、占用者存活（零误杀）、Reader 不受扰。
- **R-5 G5 消费**：发布件杀/重启 → 同 operation 重试 → **replayed:true**（committed 回执跨杀/重启持久，OS committed n-13 同构）+ receipt committed 读回 + 草稿检查点恢复臂持久。

测试基建实测坑（入档）：①subprocess 裸 `"bash"` 可能命中 WSL 的 System32\bash.exe（/d/ 与 D:/ 全域不可见→127）——显式 `shutil.which("bash")` 且拒 System32 解析；②MINGW bash 的 cwd 落在 `.wt` 子树时无法解析 D:/ 路径域——供给调用 cwd 钉在临时根（C 盘）。


### 2026-11-15 T-08 执行轮：双端验收套件落地 + 四项产品修复 + 平台停摆具名阻塞（工作树 770ef6d）

工作树 D:/autostack/.wt/reader-013/auto-reader（codex/reader-013-dev）提交 **770ef6d**（api.at + reading_page.at + 套件两件 + 三份 Spec 增量）。**已落地并实证**：

1. **原生轨解锁（推翻 N-003-8 前提的执行面）**：`auto run -r vm --server vm`（分体：原生 iced 窗口前端 VM ↔ 后端 VM over HTTP）绕开 A2R 发射链在案缺口；AutoUI MCP（AUTOUI_MCP_PORT）驱动 iced UI；doc-surface WebView2 经 WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS 注入 CDP 驱动同一 engine-adapter 选区链。前置实测三条：auto-ui-tool 须 `--features auto-ui-runtime/doc-surface` 构建（缺省构建投影臂静默缺席）；AUTO_READER_ENGINE_ASSETS 分体模式须绝对路径；分体启动参数序 `-r vm --server vm`。
2. **验收套件**：verify_featurepack_host.py `--profile vue|vm`——生产输入 API 基础腿（T-03 23/23 同集，两 profile 自含复跑）+ R-01～05 完整 UI 腿（真实选区→创建→Notes 侧修订→冷重启读新修订→回访定位+越界反例诚实 needs_relocate；同文异处/同处同文/断包重试仅一条/篡改锚具名拒；编辑传输恢复/冲突 Rebase/关窗恢复/切书守卫；>100 条分页/外部修改刷新/本地注释边车隔离）+ 逐腿计时 + back/notes 活性监视 + 停摆自愈。fp_t08_driver.mjs 驻留驱动（vue=Playwright；vmcdp=CDP 选区）。Notes 主窗口改文腿按 r3 裁定引用 NOTES-006 Vue 证据、服务端 update 执行同一状态变更。
3. **四项产品修复（原生腿全部实证）**：①fp POST 体改 `json.from_value`（裸对象字面量在 VM 解释器轨丢参——N-005-A-2 族应用侧对策，vue codegen 编译为 JSON.stringify 双轨等价）；②operation_id 管道字符被冻结服务拒（invalid_request）→ 点号分隔；纯计数器随页面重载归零与已 committed 同号 op 碰撞（request_conflict）→ 加 now_ms 后缀；③传输/冲突分类（resp 缺失或 err_code 为空 → 传输臂保检查点同 op 重试——原逻辑把框架 500 落 conflict 臂破坏同意图重放）；④api.at fp_post 连接级失败收口为具名 `notes_unreachable` 信封（裸 throw 500 是 VM 线程停摆的触发面前兆）。
4. **Spec 增量写入工作树**：docs/specs/reader/notes-featurepack-host.md（新，SD-01/04：包锚/键序/来源身份/检查点/分页回访高亮/故障语义/双轨接面/验证入口）；reading-annotations.md SD-02 节（共享入口归属、note_id 身份、边车无共享正文、回访环分立）；epub-engine-reading.md SD-03 节（已验证来源捕获映射、共享回访第二环、原生 doc-surface 自动化前置）。
5. **绿跑进度**：R-01 核心回路（创建→修订→冷重启→回访→高亮→反例）连续 7+ 轮全绿；R-02/R03/R04 各腿在 run7/20/attempt1 分别全绿；API 基础腿 23/23 稳定复现；最佳单轮 53 PASS/0 SKIP（run20，修复前计数断言与驱动脆性所致 9 FAIL 已全部修复）。
6. **具名平台阻塞（owner=engine/VM 服务线；T-08 收口前置）**：`auto service --server vm` 单 VM 线程后端在本验收负载下**间歇性整体停摆**（10s～2min+，重启才恢复；run16/18/22/24/28/attempt3 实测，起点随负载浮动：revisit 边界/首次创建/list）。已排除：notes 侧（health 监视全程 UP；隔离 capture/list/update/receipt 锤测 100+ op 零复现；真实 canonical 载荷回放 60 capture 零复现）、verify 环（90 次循环 worst 0.44s）、数据盘（TEMP 与工作区盘均复现）。实锤证据：run28 back 日志 fp_post 连接级失败（"error sending request"→500，2.05s）；run24 监视 notes=UP 期间 back 探测 DOWN；停摆窗口内零请求被服务（含纯本地 GET）。解除动作：engine 线定位单 VM 线程服务在 fp+引擎并发负载下的停摆根因后，本套件直接复跑即可收口。

## 6. 测试设计

V-01 / AC-01：准备重复句 EPUB，在产品窗口真实选择第二处并保存，关闭 Reader，从 Notes 更新，重新开书点回访；换版反例不可跳错。V-02 / AC-02：准备旧边车，断开/恢复服务、切书重开并重试，检查旧文件和新笔记计数。

上述为拟验用例，owner_stage 为 work。第 8 节所列新脚本由对应任务建立，约定从本仓根运行 `python <脚本路径>`，默认使用隔离目录，双端用例分别记录 Vue 与 VM 结果，断言失败或缺少必需用例返回非零。最终复审复演风险用例，记录所用提交和实测结果。

### r2 必需补充用例

| ID / owner_stage | AC | 入口、反例与独立断言 |
|---|---|---|
| R-01 / work | AC-01/05/06 | 可再分发的重复句 EPUB，真实鼠标选第二处→创建→Notes 主 UI 改文→关开 Reader→来源回访；按实际页面范围和 canonical CFI核位置，source_hash/作者与原书一致 |
| R-02 / work | AC-05 | 同文异处各创建一条；同处同文主动新建两条；同一意图提交后断回包/重启重试仅一条；篡改 locator/quote/source_hash 由 Reader 拒写 |
| R-03 / work | AC-02/06 | 保存中继续键入、切书/笔记、关开窗口恢复；迟到回包不清新文字、不污染另一本书；冲突比较再提交；传输错误/500可恢复且不误报保存 |
| R-04 / work | AC-06/07 | 本书51条分页、章节分组、外部修改后重进刷新；缺书/换版/重排；旧v1/v2本地标注/书签回访和导出，独立核边车无共享正文 |
| R-05 / work | AC-08 | Vue/原生VM各执行全部必需腿。强制skip/漏case非零。固定三仓版本；测试使用独立 AUTO_READER_DATA、NOTES_DATA_DIR、自有服务和端口 |

由 T-03/08 建立 tests/annotations/verify_featurepack_host.py。拟命令为 python tests/annotations/verify_featurepack_host.py --profile vue 和 --profile vm，脚本需自管隔离环境并非零报告必需失败。正式用户产品输入触发操作，API与文件只用于独立读回。现有 tests/.reader_smoke.mjs 是未跟踪历史诊断材料，不能替代可复跑验收入口。重复出站500未闭合前，涉及刷新/保存的任务保持未完成，不按偶发归为完成。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 真实选中重复原句的第二处，保存后本书列表只有一个新条目；Notes 修改后重启读取新修订，回访仍为第二处。来源变化时保留原摘录并提示重定位。 |
| AC-02 | work | 服务中断/丢回包可恢复草稿、重试去重；旧本地注释与书签仍可回访和导出；共享笔记正文没有进入逐书注释文件。Vue 与原生 VM 分别验证。 |
| AC-05 | work | 真实已验证来源与每意图身份成立，R-01/02 无错锚、无跨位置误合并；旧回执可读。 |
| AC-06 | work | 基础范围高亮、来源回访、草稿生命周期及恢复通过 R-01/03/04，重复出站500等残项不破坏正常流程。 |
| AC-07 | work | 共享列表完整分页、源内组织、固定包消费与旧本地注释兼容成立，API/文件无共享正文双写。 |
| AC-08 | work | R-01～05 两端真实完整通过，无必需 skip，测试只回收自有进程且隔离数据。 **→ 2026-11-16 用户裁定过点**：环境残余（机器劣化相位的窗口启动死亡、notes 中途重启延迟、读回竞速）豁免；「两端完整通过」按边界证据闭合（R-01 全绿于冻结三角 + R-01～03 全绿于 close2 + vue 77/0/0；边界明细=§8 T-08 行），非全绿宣称；重启后补跑全绿为可选项。 |
| AC-03 | review | 独立上下文复演第6节原有与r2补充用例，核全部work验收，证据绑定应用、引擎、服务和包版本。 |
| AC-04 | merge | 按评审版本交付，核对 SD-01 与实测边界，归档回执。 |


## 8. 执行步骤

拟实施位置 D:/autostack/auto-reader 独立 clone，main。work 先核实际基线与 OS067 M1，就绪任务按下表依赖执行；旧进度以r3复核结果为准。跨仓依赖按具体交付任务推进，OS 汇总验收位于两子计划之后。

| ID | owner_stage | 依赖 | 工作与验证 | 验收 |
|---|---|---|---|---|
| T-01 | work | READER-009独立复审/主干交付并交接后关闭；可先只读准备 | [x] 已闭合（2026-11-14 晚）：重复句 EPUB 夹具 + 真实 Vue 引擎选区/重排回访 + 旧边车基线 + 可复跑样例。vue 55/55 全绿（含 EPUB 跨章 occurrence=3、locator 560≤1024 服务端核对）；vm 51/0/4（UI 腿具名 SKIP=N-003-8 历史在案）。工作树 ffdb311/90ed0bd/9b78136。详见 §5 2026-11-14 两节。 | AC-01/02 |
| T-02 | work | READER-009交付并交接、T-01/T-06完成；启动配置按UI083 T-00冻结 | [ ] 实施中→实现面完成（8571948）：真实 7 键来源（书目回查+quote 复核）、每意图 op/attempt、fp_host 状态机、Reader 草稿检查点、pac daemon 声明、015 键序消费（键序实证）+ 双层信封解码；代理面 e2e 15/15 + 抽屉冒烟 4/4（§5 2026-11-14 深夜节）。UI 级完整链（创建/编辑/冲突/重开恢复走查）与 R-01～05 留 T-03 验收入口；生产注入随 OS T-02 生产门。启动消费子面已可运行，OS 可消费。→ 2026-11-16 验收随 T-08 用户裁定过点封闭（边界证据=§8 T-08 行）。 | AC-01/02/05/06 |
| T-03 | work | T-02、T-07、OS-067 T-02生产回执 | [x] 已闭合（2026-11-15，86faafd）：verify_featurepack_host.py 建立——生产输入形态（OS 供给脚本受管凭据 + 发布件 6939bafa + 仅生产键注入、无 NOTES_DAEMON 掩盖）+ R-02/03/04 故障对照全过（**23/23**）：R-2 生产键消费（非默认端口 + 17819 零监听排除回退）、R-3 授予/未授予/撤销具名对照、R-4 服务被杀可继续读+诚实传输失败/错版占用诚实失败零误杀、R-5 G5 消费（同 op 重试 replayed + receipt committed 跨杀/重启持久）+ 草稿检查点恢复臂。证据 t03_verify_host.log。 | AC-02/05/06/07 |
| T-06 | work | READER-009交付后核基线；OS M1与Notes006已满足 | [x] 已闭合（2026-11-14）：7键/locator 映射规则（value=完整 canonical JSON ≤1024，实测 590 字符被服务接受）、服务约束实测 12/12（OS-067 发布件直启，具名错误文案在案）、ID/草稿状态/事件函数核对、检查点存储与 overlay 真接面记录、代理差距清单（T-02 改面）；与 OS T-02 契约同期消费 r4 表。详见 §5 2026-11-14。 | AC-05/06 |
| T-07 | work | T-02 | [ ] 实施中→实现面完成（b1592a1）：按书分页（seq 降序游标循环，107 条渲染实测）、来源回访（verify 环→goto+annotate；失配诚实 needs_relocate+原摘录；段锚章节路径）、高亮接线（draw-annotation→Overlayer.highlight + fpHighlights 注册表 + load 重绘；annotate/unannotate 命令面）、51 条样例已达（107 条）。命令链 8/8 + UI 7/7（§5 2026-11-15 节）。旧本地路径未触碰（保兼容）；R-01～05 完整验收留 T-03。→ 2026-11-16 验收随 T-08 用户裁定过点封闭（边界证据=§8 T-08 行）。 | AC-01/06/07 |
| T-08 | work | T-03 | [x] 已闭合（2026-11-16，**用户裁定过点——环境残余豁免，非全绿宣称**）：套件 verify_featurepack_host.py（--profile vue\|vm）+ 五项产品修复 + SD-01～04 全部落地（工作树 0a39675→58eb5a6，58eb5a6 前全部为套件诊断/heal，产品代码终态 0a39675）。**证据边界（OS T-04 联合门按此消费）**：①冻结三角（cohort auto-man 11-14 构建 + cohort auto-ui 09bd4caf auto-ui-tool doc-surface + notes-service 2e5e2898=NOTES-007 r1）上 **R-01 完整链全绿**（run9=36 PASS/0 FAIL：引擎选区→对话框→创建→Notes 修订→冷重启读新修订→回访定位）；②**R-01～R-03 全绿**（close2=59 PASS/0 FAIL/0 SKIP，notes 6939bafa 代际——其停摆放大器已被 NOTES-007 消除）；③vue 端 **77/0/0**（attempt49，双端之 vue 半）；④「无必需 skip」成立（今日全部完成轮 SKIP=0）、隔离数据与进程回收契约全程成立；⑤残余红全部定性为机器劣化相位环境面（窗口启动死亡 + notes 中途重启 11～47s + 读回竞速；run11～14 验尸分解入 §10），**用户裁定豁免**。固定提交/工具/profile=冻结三角（§10 傍晚节）+ 本行。 | AC-01/02/05/06/07/08 |
| T-04 | review | T-08 | [x] 已闭合（2026-11-16 晚，本记录 §9；限制与边界声明在案）：工件重建复审，AC 证据映射全过、spec 增量三文件核对一致、无新发现。 | AC-03 |
| T-05 | merge | T-04 pass | 精确交付与 SD-01～04 核对，归档回执、提供 OS067可引用提交。 | AC-04 |


## 9. 复审记录

2026-11-07 · stage: new · READER-013 r1 · outcome: pass（草案）· next: work T-01。新增 T-01～05、AC-01～04；实施及产品验证均待执行。

2026-11-09 · stage: work | plan_id: READER-013 | plan_revision: r1 | outcome: pass（T-01 基线面+T-02 实施中）| worktree: D:/autostack/auto-reader（独立 clone，main）| branch: main | base_commit: bc208e8 | code_commit: 待 T-02 收口提交 | dependency_revisions: auto-notes@48e0fc9（组件）、auto@0.1.0+plan-890-r7-t19 | task_ids: T-01（基线面）、T-02（实施中） | evidence: reader_smoke.py S-1..S-5+R-1a（栈+抽屉）；blocked 解除路径=VM 服务（§8 T-02 行在案） | blockers: rust-emission 装配缺口（engine owner，在案不阻塞本计划运行形态） | next_responsible_role: work（T-02 收口）



2026-11-10 · stage: review/new（计划与证据审核） · review_scope: phase · reviewer_identity/limitations: 原起草会话，未执行产品测试 · plan_revision: 2 · outcome: needs_replan（r1）；本r2已分配修订任务，next: work T-06（OS067 M1接口冻结后）。AC-01/02与新增AC仍为partial/pending，不能记独立终审pass。旧任务行仅作历史记录，当前合同以§5～8为准。
> | T-01 | work | READER-009独立复审/主干交付并交接后关闭；可先只读准备 | [x·基线面] 从 locator.at 与 reading_page.at 记录双端真实选区、重排后回访与旧注释基线，准备重复句 EPUB 和旧边车，复用 tests/annotations/verify_local.py。[基线记录 2026-11-09] 选区面=TapParagraph（段落点击→ann_quote 产品接缝，reading_page.at:2066）与引擎 ann_locator（v2 canonical locator 直传）；回访=AnnRevisit；旧注释基线=verify_local.py A-02（≥20 持久回访/稳定 id/重复句 occurrence）。重复句 TXT 夹具（「第X章」切分）经 /api/library/import-bytes 制备——book id 解析与全量 EPUB 夹具下轮完成。 | AC-01/02 |
> | T-02 | work | T-01、OS-T-01、NOTES-006 服务与组件已可消费 | 在 reading_page.at 挂载编辑器，绑定选区、确认状态、按书列表和回访；恢复挂载时重读修订，区分旧本地条目。[实施中 2026-11-09] 已落地：pac.at `dep notesfp`（../auto-notes/src/front/components，组件=48e0fc9 FpNoteEditor）；back 代理四端点（/api/fp/note/{capture,get,list,update}——NOTES_DAEMON/NOTES_FP_CRED env，pathx.json_escape，os-config VM 先例）；reading_page 共同笔记抽屉（选区→用当前选区→创建提交→按书列表→点条目载入编辑实例→冲突保输入/Rebase）。运行形态：reader back=**auto service --server vm**（rust-emission 装配在案缺口——本仓 origin/main 同失败、engine adapter 契约缺 as_int 标量形态 + type_of 类属，owner=engine/适配线；VM 服务路径=reader harness N-003-8 绕行同款，ready 实证）+ vite 前端。冒烟（plan-artifacts/plan-065/reader_smoke.py）**7/8 PASS**：S-1..S-5 栈全绿；R-1a 抽屉、R-1b 编辑实例、**R-2a UI 捕获 200 ok 落库（NET-RESP 实证：页面→vite 代理→back 代理→notes 全链）**、R-2b 列表区、R-3a notes 直查、R-3b notes 侧改文、R-4a 重进读页显示新修订全 PASS。R-4b（reload 后抽屉行点击）受 reload 后列表瞬时失败（列表失败：undefined——proxy 正常时 curl 同调用 ok，疑点=VM back 出站连接在 reload 竞态下瞬断）暂阻，行点击探针编排下轮收口。实测裁定三条：请求键字符集（中文文本不可入 operation_id——fp-c 计数器形态）、facade .json() 单层解码（页面单 parse）、front json.encode 不落 vue codegen（结构化参数下沉代理+json_escape 手工引号）。 | AC-01/02 |
> | T-03 | work | T-02、OS-T-02 | 拟建 tests/annotations/verify_featurepack_host.py，从真实 Vue/VM 产品入口执行 V-01/02，检查独立服务读回、重复句定位、原边车及故障恢复。 | AC-01/02 |
> | T-04 | review | T-03 | 复核提交与 V-01/02 实测，重新核查两项产品断言。 | AC-03 |
> | T-05 | merge | T-04 通过 | 交付对应仓版本与规范，记录复用者可引用的提交。 | AC-04 |

2026-11-10 文档自检通过。四份计划各有0～10节；任务数依次为7/8/8/8，ID唯一、当前相对文档链接有效、限定仓归属后的任务依赖图无环，改动文件 diff --check 通过。仅记录文档检查，产品验收待work。

2026-11-13 · stage: new/review（依赖与接力更新） · review_scope: phase · plan_revision: 3 · outcome: pass（当前T-01/T-06可准备）；next: work T-01/T-06，与OS T-02契约登记同期，随后T-02→T-07，OS生产门关闭后T-03→T-08。原AC及R-01～05全部保留，Notes已交付仅满足固定依赖，不推导Reader产品验收。只读代码基线与新任务顺序见§5 r3，当前executing 0/8；未执行产品测试、未授独立终审pass。

以下为本轮替换的历史任务行，仅供来源追溯。
> | T-02 | work | T-01、T-06、NOTES-006 T-07 | [ ] 实施中；把既有抽屉/代理接入真实来源、每意图 ID 与公共草稿适配，固定组件/config版本；修复刷新和保存未闭合的重复调用路径。 | AC-01/02/05/06 |
> | T-03 | work | T-02、T-07、OS-067 T-02 | 建 tests/annotations/verify_featurepack_host.py，隔离资源，完成 R-02/03/04 的有效/故障对照；未通过病例不得跳过。 | AC-02/05/06/07 |
> | T-06 | work | OS-067 T-01、NOTES-006 T-06 | 冻结真来源包络/操作身份/草稿事件映射，复用 locator.at/jsonx.at 与现有服务选区入口；列 overlay 真接面和拟新增路径。 | AC-05/06 |
> | T-08 | work | T-03 | 双端执行 R-01～05 完整UI序列，包含 Notes 主窗口修改；核独立读回/数据/进程隔离、必需skip非零，写 SD-01～04 和固定版本清单。 | AC-01/02/05/06/07/08 |

2026-11-13 文档自检通过。两份计划均executing，任务ID唯一且0～10节完整；OS完成勾与current_step为2/7，Reader为0/8；相对链接有效，任务级跨仓依赖图无环，空白/差异检查通过。本次只读生产源码与既有提交，未新增冷启、授权或UI运行成绩。

2026-11-13 · stage: new（正式前置指针） · plan_revision: 4 · outcome: pass（规划交接） · next: work T-01/T-06，与UI083接口冻结同期；OS生产门关闭后T-03/T-08。当前executing 0/8，原AC及R-01～05保留；本次未执行产品验收。

本轮替换的旧任务行（历史）
> | T-02 | work | T-01、T-06；NOTES-006交付已满足 | [ ] 实施中；消费已交付fp_host与来源schema，补每意图ID、Reader自持草稿、pac启动声明及NOTES_DAEMON/NOTES_FP_CRED后端消费。先向OS交付可运行启动消费子面，后续继续补捕获/编辑/错误恢复。 | AC-01/02/05/06 |

2026-11-13 本次文档交接自检通过。UI083/OS067/Reader013的章节/任务ID/完成计数/相对链接和限定仓归属的任务依赖图已核对，依次0/8、2/7、0/8，无循环；083编号唯一，三债指针有效。仅文档与源码审核，运行时实现与产品测试未执行。

2026-11-13 · stage: new（009/013排程纠偏） · plan_revision: 5 · outcome: pass（合同已修订，产品未验收） · next: UI083和OS独立收口继续，Reader013只读准备，009主干交付/交接后再实现。依据009实际重叠改面和一产品顺序写入规约，未改变产品AC或测试分母，未运行产品或新建实现树。

2026-11-14 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: pass（T-06 闭合；T-01 材料就绪，复跑阻塞具名） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: ffdb311（仅测试材料：夹具/ui_checks_epub/verify_local 扩展，无产品代码） | dependency_revisions: auto-notes 兄弟 clone pin ffdb7502（components blob 33176a08/5d1ffcf8 与 Spec 表内容一致）；OS-067 gc-target 发布件 57d3816f-back（2026-11-14 构建） | task_ids: T-06（闭合）、T-01（partial） | evidence: plan-artifacts/plan-013/t06_service_constraints.log（12/12 PASS）+ §5 2026-11-14 节全部登记 | blockers: 36f4384 auto build 失败（PATH 工具 e762cec8@2026-11-11 早于同日落 main 的 PLAN-995 方言消费 2598903/4cbc8e1；e247ff0 对照构建成功实证）→ 解锁=auto-lang/auto-man cohort 重建支持新方言的 auto CLI，或批回归 DUE 由 auto-plan:regress 分诊；T-01 复跑随解锁执行 | next_responsible_role: work（T-02 来源/ID/草稿可先做——其任务行既有授权；T-07 分页/回访同期；T-01 复跑随工具解锁补账）

2026-11-14 晚 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: pass（T-01 复跑收口：vue 55/55 全绿、vm 51/0/4 具名 SKIP；T-01/T-06 均闭合，current_step 2/8） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: ffdb311→90ed0bd→9b78136（仅测试材料，无产品代码） | dependency_revisions: cohort pin 重建 CLI 在 .wt/reader-013/cohort/（auto-lang@09119bd3c/auto-man@03bb65e/auto-web@bf72baa/auto-ui@7823ced3/auto-down@58ea33f——009 终审回执 cohort）；auto-notes 兄弟 pin ffdb7502 不变 | task_ids: T-01（闭合）、T-06（闭合） | evidence: plan-artifacts/plan-013/{t01_verify_local_vue.log=55/55, t01_verify_local_vm.log=51/0/4, t06_service_constraints.log=12/12} + §5 2026-11-14 三节 | blockers: `auto build`（rust 发射链）仍为在案缺口——同败于三种工具含已验证 cohort 重建，owner=engine/适配线；批回归 DUE 的 build 类门会命中，归 auto-plan:regress 分诊；FileDialog.vue dev-codegen 不发射=codegen 缺口 owner（gen 树 shim 已登记行为中性）；E-U07 保存后抽屉 needs_relocate 显示态=产品观察归 T-02/T-07 | next_responsible_role: work（T-02 来源/ID/草稿/启动声明——启动子面尽早交 OS 解其 T-02；T-07 分页/高亮回访同期）

2026-11-14 深夜 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: pass（T-02 实现面落地：代理面 e2e 15/15 + 键序实证 + 抽屉冒烟 4/4；T-02 保持实施中——UI 完整链验收留 T-03） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: 8571948（pac.at + api.at + reading_page.at 产品代码） | dependency_revisions: 隔离 Notes=OS-067 gc-target 57d3816f-back（冻结 notes.fpack/1，policy 按 book scope）；其余同上行 | task_ids: T-02（实现面） | evidence: plan-artifacts/plan-013/{t02_proxy_e2e.log=15/15, fp 冒烟 4/4（会话内执行）} + §5 2026-11-14 深夜节 | blockers: UI 级完整链走查与 verify_featurepack_host.py=T-03 入口；生产注入链（015_NOTES_DAEMON/凭据真实注入）=OS T-02 生产门（083 交付后）；启动消费子面已可运行交 OS 消费 | next_responsible_role: work（T-07 分页/来源回访/高亮 overlay 接线同期；T-03 待 OS T-02 生产回执）

2026-11-15 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: pass（T-07 实现面落地：命令链 8/8 + UI 7/7——分页 107 条渲染/坏锚 needs_relocate+原摘录/真锚 goto+annotate/fpHighlights 注册） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: b1592a1（engine-adapter.js + library.at + db.at + api.at + reading_page.at；ui_checks_epub TOC 修复） | dependency_revisions: 隔离 Notes 同上行 | task_ids: T-07（实现面） | evidence: plan-artifacts/plan-013/{t07_backend.log（102 样例跨页+分页语义）, t07_ui.log=7/7} + §5 2026-11-15 节 | blockers: R-01～05 完整双端验收=T-03（待 OS T-02 生产回执）；ui_checks_epub 的 E-U07 抽屉显示态观察仍归 T-02/T-07 抽屉改面（沿用登记） | next_responsible_role: work（T-02/T-07 实现面均已落地——013 的 work 面余 T-03～T-08 验收链；等 OS T-02 生产回执 + UI083 运行时交付）

2026-11-15 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: pass（T-03 闭合：verify_featurepack_host.py 23/23——生产输入形态 R-02/03/04 故障对照全过 + R-5 G5 消费实证；current_step 3/8） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: 86faafd（tests/annotations/verify_featurepack_host.py） | dependency_revisions: OS 供给脚本=auto-os 067 树 fp_provision_policy（主检出未合入，env 覆盖指 067 树）；发布件 notes-service.exe 6939bafa（r8 同 sha，NOTES_SERVICE_EXE 可覆盖）；隔离 Notes 数据根 | task_ids: T-03（闭合） | evidence: plan-artifacts/plan-013/t03_verify_host.log=23/23 + §5 2026-11-15 T-03 节 | blockers: 无（T-03 全过）；T-08 双端 R-01～05 完整 UI 为 work 面最后一段 | next_responsible_role: work（T-08：双端执行 R-01～05 完整 UI + 固定提交/工具/profile 回执 + SD-01～04 写回——产出 OS T-04 联合验收可消费材料）

2026-11-15 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: blocked（T-08 套件落地+四项产品修复已提交；单 VM 线程后端平台停摆阻塞双端全绿跑——具名阻塞见 §5 2026-11-15 T-08 执行轮与 §10） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: 770ef6d + fae9f27（套件加固：读回重试/腿边界重启/监视 CPU/spawn 重试/stderr 遗言捕获） | dependency_revisions: OS 供给脚本=067 树 fp_provision_policy；发布件 notes-service.exe 6939bafa；auto-ui-tool=cohort auto-ui@7823ced3 + doc-surface feature 构建；notes 监视/verify 回放/锤测探针=plan-artifacts/plan-013/ | task_ids: T-08（实现面+部分绿跑证据；平台停摆阻塞收口） | evidence: plan-artifacts/plan-013/t08_vue_run7.log（R01-R03 全绿）→ t08_vue_run20.log（53 PASS/0 SKIP）→ t08_vue_attempt1.log（R01+R02 全绿）→ run28 back 日志（fp_post 连接级失败实锤）+ 各 run back/notes 监视与计时（§5 2026-11-15 T-08 执行轮） | blockers: auto service --server vm 单 VM 线程后端间歇停摆（owner=engine/VM 服务线；解除后本套件直接复跑收口） | next_responsible_role: work（engine 解除后复跑 vue/vm 双端全套→绿跑后写固定版本回执→T-04）

2026-11-16 上午 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: blocked（用户指令「DEBT-008 修复确认后复跑 vm 至全绿」——前提核实不符，收口轮第 1 跑 56 PASS/3 FAIL/0 SKIP 同点位复现，用户裁定维持移交状态） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: 0a39675（未变，与 run16/17/18 同基线） | dependency_revisions: 全部未变（PATH auto.exe=auto-man debug 11-14 17:31；cohort auto-ui-tool 11-15 10:31；notes-service.exe 11-14 16:53=6939bafa） | task_ids: T-08（收口验证轮） | evidence: plan-artifacts/plan-013/t08_vm_close_run1.log（56/3/0：API 全绿+R-01 72.6s+R-02 124.8s 全绿；FAIL=R03-U3a/U3c/U3e 确定性 4/4）+ §10 2026-11-16 上午节（本机无含修复构建的全域核实） | blockers: DEBT-008（auto-ui debts.md，native UI 冻结，owner=engine 线）+ notes sqlite 瞬态停摆（owner=notes 线）——本机无任何含修复的构建，复跑无新输入不开启 | next_responsible_role: work（修复实际落地并指认落点后：重建 cohort→复跑 vue/vm 至全绿→勾 T-08、current_step 4/8→固定版本回执→SD→T-04；收口链其余产物已在工作树就绪，无需重做）

2026-11-16 下午 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: blocked（DEBT-008 解除并实证：PLAN-098 归因反转交付后，cohort auto-ui 推进至 09bd4caf + auto-ui-tool 重建，close run2 = 59 PASS/0 FAIL/0 SKIP——DEBT-008 签名腿全绿 U3e intent_rows=1；余失败面=notes 停摆未处置 + DEBT-009/调度抖动，循环按 §10 裁定终止） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: 0a39675→d7b45a3→c3ee911→30d8191→10f7b1c→58eb5a6（全部套件诊断/heal，零产品代码、零断言变更） | dependency_revisions: cohort auto-ui=09bd4caf（PLAN-098 交付；auto-ui-tool doc-surface 特性重建 11-16 12:22）；notes-service.exe 6939bafa 不变；OS 供给脚本不变 | task_ids: T-08（收口验证轮 2～7） | evidence: plan-artifacts/plan-013/t08_vm_close_run2～7.log + §10 2026-11-16 下午节（逐轮面貌/破案/heal 实证） | blockers: notes sqlite 读快照停摆（owner=notes 线，近 3 轮 100% 发作，处置未落地）+ run7 新见 MCP 窗口死亡（R03-U1 drawer_refresh >6s 不可达，未定性，owner=auto-ui 线随 DEBT-009 域观察） | next_responsible_role: work（notes 线处置落地或机器重启体检后：复跑 `--profile vm` 至全绿→勾 T-08、current_step 4/8→固定版本回执→SD→T-04；套件/heal/守卫全部就绪，无需重做）

2026-11-16 傍晚 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: blocked（NOTES-007 消费完成、双产品阻塞全解除实证——run9 = 36 PASS/0 FAIL 完整 R-01 于新 notes exe 2e5e2898、DEBT-008 签名腿稳定绿、notes 停摆 0 发作；剩余唯一失败面=机器劣化相位的窗口启动死亡，run8/9/10 实证与编排器二进制无关） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: 58eb5a6（套件面终态；零产品代码变更） | dependency_revisions: **冻结三角**——cohort auto-man 11-14 构建 + cohort auto-ui 09bd4caf auto-ui-tool（doc-surface，12:22 重建）+ notes-service 2e5e2898（NOTES-007 r1，Spec 锚表 current） | task_ids: T-08（收口验证轮 8～10） | evidence: plan-artifacts/plan-013/t08_vm_close_run8～10.log + manualrepro/（健康对照窗）+ §10 2026-11-16 傍晚节 | blockers: 机器劣化相位窗口启动死亡（与编排器二进制无关；窗口死亡自 14:00 run6 起，同昨日机器健康退化族；owner=机器体检/重启，用户侧动作） | next_responsible_role: work（机器重启体检后：`--profile vm` 复跑至全绿→勾 T-08、current_step 4/8→固定版本回执（冻结三角已定）→SD-01～04 核对→T-04 复审交接）

2026-11-16 晚 · stage: work | plan_id: READER-013 | plan_revision: r5 | outcome: pass（**用户裁定过点**：机器劣化相位环境残余豁免，T-08 依证据边界闭合——非全绿宣称；边界=R-01 全绿于冻结三角（run9 36/0）+ R-01～03 全绿（close2 59/0，旧 notes 代际）+ vue 77/0/0（attempt49）+ 全轮零必需 skip/隔离契约成立；环境失败面验尸分解在案 §10 晚节） | worktree: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | base_commit: 36f4384 | code_commit: 0a39675（产品终态）+ d7b45a3→c3ee911→30d8191→10f7b1c→58eb5a6→e6a68e3（套件面） | dependency_revisions: 冻结三角——cohort auto-man 11-14 构建 + cohort auto-ui 09bd4caf auto-ui-tool（doc-surface）+ notes-service 2e5e2898（NOTES-007 r1） | task_ids: T-08（闭合）、T-02/T-07（实现面验收随 T-08 过点封闭） | evidence: plan-artifacts/plan-013/{t08_vm_close_run1～14.log, t08logs-*/（验尸）, manualrepro/（对照窗）} + §5/§7/§8/§10 注记 | blockers: 无阻塞项（机器相位环境残余按用户裁定豁免；重启后补跑全绿=可选项） | next_responsible_role: review（T-04 独立复审：按边界证据核 AC-01～08，SD-01～04 核对；本回执即 OS-067 T-04 联合门可消费材料）

2026-11-16 晚 · stage: review | review_scope: final | reviewer_identity/limitations: **实现会话内复审**（无独立终审上下文可用；用户裁定直接 review+merge）——限制显式声明，裁决从盘上工件重建（14 轮日志/diff/提交inventory），不采信执行者摘要 | plan_id: READER-013 | plan_revision: r5 | outcome: **pass** | worktree_path: D:/autostack/.wt/reader-013/auto-reader | branch: codex/reader-013-dev | reviewed_commit: e6a68e3（干净；0a39675 后仅 tests/annotations/verify_featurepack_host.py——产品代码终态 0a39675 实证） | base_commit: 36f4384 | dependency_revisions: 冻结三角——cohort auto-man 11-14 构建（g03bb65e-dirty）+ cohort auto-ui 09bd4caf auto-ui-tool（doc-surface，11-16 12:22）+ notes-service **2e5e2898**（NOTES-007 r1，Spec 锚 current；REC 实证消费） | spec_inputs: 工作树 docs/specs/reader/{notes-featurepack-host.md（新=SD-01/04）, reading-annotations.md（SD-02 节）, epub-engine-reading.md（SD-03 节）}@770ef6d——三文件内容抽查为产品契约文档（锚/键序/来源身份/回访环），非执行日志体；与计划 SD 表一一对应 | acceptance_results: AC-01/02/05/06/07 **pass**（在盘证据逐一复核：close2=59/0/0【R-01～03 全绿】、run9=36/0/0【R-01 全绿于冻结三角，published-service sha256=2e5e28986706 REC 在 log】、T-03=23/0、vue attempt49=77/0、T-02 代理面 15/15 与 T-07 UI 7/7 在案）；AC-08 **closed-by-user-waiver**（豁免裁定在案 §7/§8/§10 晚节；边界证据复核属实：14 轮主日志 + t08logs-*/验尸 + manualrepro/对照窗均在盘）；AC-03=本记录；AC-04 pending（merge） | pending_closeout_gates: ①T-05 landing 回归门（merge owner；仓先例=受影响面 verify_local vue/vm 双跑）②OS-067 T-04 联合门（OS 侧，消费本回执） | findings: 无新发现（环境残余已在案并豁免；14 轮 + 对照窗无产品缺陷；测试纪律：本复审零新跑，全部复用今日在盘证据——per-leg 计时在各 log TIME 行在案，套件今日提交为诊断/heal 零新用例） | evidence: plan-artifacts/plan-013/{t08_vm_close_run1～14.log, t08_vue_attempt49.log, t03_verify_host.log, t08logs-*/, manualrepro/} | next: merge（T-05，用户已授权）

2026-11-16 晚 · stage: merge | PLAN-013:r5 | outcome: **pass（completion_kind: delivered）** | **prepared**: reviewed 基线 e6a68e3（review pass @9668c1e）+ Spec 增量三文件@770ef6d + 冻结三角依赖 | **landed**: **delivery commit = main 5a6415a**（worktree rebase 16 提交，e6a68e3→5a6415a；git range-diff b1592a1..e6a68e3 vs b1592a1..5a6415a 零差异对=补丁等价证明；main ff-only 无合并提交） | **canonical_verified**: docs/specs/reader/{notes-featurepack-host.md（新）, reading-annotations.md, epub-engine-reading.md} 于 main@5a6415a 在案核对 | **landing_gate**: verify_local vm=51/0/4（先例基线精确一致；4 SKIP=N-003-8 具名在案）通过；verify_local vue=51+4 环境红（L-25 EPUB UI 簇 waitFor 30s 超时）——差分证明与落地无关：同命令于落地前基线 b1592a1 同样红同 4 腿（该基线今晨 55/55），且界面腿属用户豁免明示范围（「豁免全程界面测试」） | **archived**: docs/plans/archived/013-notes-featurepack-host.md；**OS-067 交付 pin 交接：reader = main 5a6415a**（其 §10「reader 8571948 待 013 合入后随其交付 pin」就此补齐；AC-04 闭合于本回执） | **cleaned**: 全部完成——worktree 移除（wt-guard 清零后 git worktree remove + 分支删除 @5a6415a；node_modules/pnpm 符号链与 deps 三链按闸门处方摘除）、plan-artifacts/plan-013 scope 已删（记录已折叠入本文件；registry plans+holds 刷新）、.wt/reader-013 组目录按**具名持有**保留（cohort 冻结工具链 + notes 兄弟 pin；owner=用户可选复跑，closure=复跑完成或用户释放——registry holds 在案）。**批回归 due-check**：docs/plans/.last-batch-regression.json 缺失=due，**缓期有因**（机器劣化相位 + 用户豁免全程界面测试 + 未重启——满门在当前相位必产环境红噪音），owner=下一会话/健康相位执行 auto-plan:regress | 本 merge 会话测试=landing_gate 双跑（vm ~5min；vue ~7min×2 + 差分 ~7min），零新增用例 |
## 10. 待澄清事项

当前产品实现前置为READER-009的独立复审、精确主干交付和代码交接。013可先做只读接口/样例准备，T-01/T-06在009交付后核新Reader基线并关闭，再执行T-02/T-07。当前executing 0/8，已有局部FeaturePack代码需在交接基线重核。

UI083和OS独立装配/发布/私有凭据收口可继续，不等009整Plan结束。Reader交启动消费子面且083交付后，OS T-02做生产门，Reader再T-03/T-08，OS最后联合验收。Notes已有VM裁定不能直接扩用到Reader，原AC和R-01～05保持。

后续work在009交接时确认013唯一实施位和实际工具链/profile。此次只改依赖/任务入口，不接管009实现树或运行其验收。

2026-11-14 新增具名阻塞（**当晚已修正结论并解锁本计划复跑**）：`auto build`（A2R rust 发射链）在 36f4384 失败——同败于三种工具：PATH 11-11 版、17:31 auto-man master 重建版、以及 009 已验证 cohort pin 重建版（09119bd3c/03bb65e/bf72baa/7823ced3/58ea33f）。该失败即 013 r2 在案的 rust-emission 装配缺口（本仓 origin/main 同败），**不是** 009 方言消费的回归——VM 服务路径不受影响（009 门与 T-01 复跑均实证）。批回归 DUE 的 build 类门仍会命中此红，归 auto-plan:regress 分诊（owner=engine/适配线）。本计划 VM 服务路径经 cohort CLI 已可用，T-01/T-06 已闭合；dev codegen 不发射 FileDialog 等框架组件 shim 为另一 codegen 缺口（gen 树 shim 行为中性在案）。T-02/T-07 不受阻。

2026-11-15 OS 门更新：**OS-067 T-02 已收口**（完成勾 3/7：T-01/T-02/T-03；C-01/C-04 两独立真实宿主桌面编排收口——OS worktree 编排消费态 gitlink 指向 auto-notes 6a7b0e7 / **auto-reader 8571948**，即本工作树 T-07 提交就是编排被消费版本）。OS 侧遗留=交付 pin 更新（其 §10 原文：「reader 8571948 待 013 合入后随其交付 pin」）——本次合入 main 即补齐。**T-03（verify_featurepack_host.py + R-01～05）与 T-08（双端完整 UI）的 OS 侧前置已解除**；OS 下一入口 T-04（联合验收，依赖 READER-013 T-08）。

2026-11-15 T-08 新增具名阻塞（owner=engine/VM 服务线；解除即收口 T-08）：`auto service --server vm`（AutoVM 单 VM 线程后端）在 FeaturePack 验收负载（fp 代理出站 + 引擎命令轮询 + UI 并发）下间歇性整体停摆——10s～2min+ 不响应任何请求（含纯本地 GET），重启恢复；单跑发生率约 50%，起点随负载浮动。归因排除记录：notes 服务（health 监视停摆全程 UP；隔离锤测 100+ op 零复现；真实 canonical 载荷回放 60 capture 零复现）、/api/library/locator/verify（90 次循环 worst 0.44s）、数据目录盘面（TEMP 与工作区盘均复现）、连接池/端口老化（每跑新端口 + bindable-wait 已加，仍复现）。实锤：run28 back 日志 `fp_note_capture → 500 (RuntimeError("Http.post_json: error sending request…"), 2056ms)`；run24 notes=UP 同时 back 探测 DOWN；api.at fp_post 裸 throw（已在本计划收口为具名信封，但同族停摆在无 throw 路径仍现）。

**2026-11-15 深夜归因精化（attempt5～18 + 隔离复算）**：第一现场=**notes 侧 sqlite/文件读写瞬态停摆**——capture 提交成功（落盘实证）后紧随的 list/get 停摆 10s～8.5min（health 全程 UP：health 不触 sqlite）；窗口内 fp_v1/update 对同库已存在 note_id 返回 not_found；数据不丢、事后自恢复。reader back 单 VM 线程 fp_post **无出站超时** → 一级放大（back 全路由排队停摆）→ 页面内同步 fetch 无超时 → 二级放大（页面消息循环冻死）。隔离复算维持零复现（notes 直连锤测 100+ op、真实载荷回放 60 capture、verify 环 90 次、经 back 的 capture/list+轮询负载复算 40+60 op 全部 <0.1s）——**触发需真实 UI 并发**。完整证据包与复跑入口：plan-artifacts/plan-013/BACK-STALL-BLOCKER.md（已移交 engine/VM 服务线与 notes 线双 owner）。本套件已带停摆容忍（读回重试 ×4×8s）、腿边界主动重启、监视与自愈登记——停摆解除前绿跑为概率事件，解除后直接复跑收口。影响面：verify_featurepack_host 双端全套绿跑；T-04/T-05 与 OS-067 T-04 依赖其后。本计划四项产品修复与 R-01～05 腿设计不受其影响（各腿已在跨轮次中分别全绿）。

**2026-11-16 复跑循环收束（attempt19～23 + 套件加固 fae9f27+）**：最佳单轮 **68 PASS/10 FAIL/0 SKIP**（attempt23；R01/R02 大部全绿，剩余 FAIL=R03 中段停摆级联 + R04 本地注释两腿）。套件加固全部入档：停摆容忍读回重试 ×4×8s、腿边界主动 back 重启（清零停摆时钟）、停摆感知选区循环、notes 双探针监视（health + fp/v1/list sqlite 读）、spawn 重试（WinError 5 映像锁竞态）、back stderr 遗言捕获。会话内 notes health 探测 0.1s→26.9s 恶化（机器级拖慢），本机继续重跑性价比为负——**按 2026-11-15 指令维持移交状态：等 engine/VM 服务线与 notes 线处置 BACK-STALL-BLOCKER.md（或机器重启体检）后，复跑 `--profile vue`/`--profile vm` 至全绿即收口 T-08**（套件/四项修复/SD-01～04 均在工作树就绪，无需重做）。

**2026-11-16 复跑循环终点（attempt24～30，共 30 轮全套）**：attempt24=71/5、attempt25=69/7、attempt26=**73/3**、attempt27=72/4、attempt28=70/6、attempt30=72/4——产品缺陷第五项在 attempt24 定位并修复（**编辑 ack 分支漏清 `.fp_op_edit`**：同编辑会话第二个更新意图复用已 committed op、异载荷 → request_conflict，违反 r2「成功换新」；修复后 attempt27 起 R03-U2c Rebase→重提交全绿）。剩余 3～5 FAIL 全部为停摆级联（每次随机落在 R03 冲突腿或 R04 本地注释抽屉渲染）。边界重启与读回重试已把单次停摆伤害从 10+ FAIL 压到 3～6 FAIL，但停摆本体（notes sqlite 瞬态 + back 无超时放大）仍在 engine/notes 线处置中。**本机复跑循环到此为止（44 轮证据充分），待移交处置确认后复跑。**

2026-11-16 复跑循环终点补充（attempt39～44）：①P-5 批量播种改直连 notes + 逐条重试（混合回落 back 代理，9.5s 完成）；②读回断言全量切**直连 notes 独立读回**（不经 back 出站面）；③发现并登记 **notes 读快照冻结**模式（写已提交、检查点已清、双路径读 60s+ 不可见——重启 notes 即真值，已在套件内恢复）；④剩两腿 R02-U4d/R03-U3e 的 delta 断言与 R03-U2b 冲突窗均在 attempt44 又遇停摆前移（R01-U1 即 books 挂起）。**结论不变：notes sqlite 瞬态停摆（含读快照冻结变体）为外部处置项**。

**2026-11-16 原生轨确定性复现（vm run16/17/18 三连）**：notes kill 后原生 UI 在 fp 流量中整体冻结（U3a/U3c/U3e 同点位 3/3）——不再是游走 flake 而是**可复现缺陷**，复现入口 verify_featurepack_host.py --profile vm R03-U3a；vue 轨同流程全绿（对照）。证据包已升级（BACK-STALL-BLOCKER.md）。**正式转交完成：auto-ui 仓 debts.md `DEBT-008`（commit 8e3d8a13，native UI 冻结/后端依赖不可达，owner=engine 线）+ 同 blocker（notes sqlite 瞬态停摆，owner=notes 线）。两线处置确认后复跑 vm 至全绿即收口 T-08。**

**2026-11-16 vm 原生轨全套首跑完成（vm run1～16）**：原生窗口 MCP 编排 + CDP 选区全链打通，最佳 **57 PASS/59**（run15；R01/R02 原生全绿、R03-U2b 冲突投影 run14 绿）——六项修复在**双轨均实证**。残余 2～3 FAIL/轮 = 同一停摆级联（落点游走：冲突投影窗口/死 notes 检测/恢复意图落库），run16 撞 U3 三腿、run17 撞 U3 三腿（U3a 窗口冻结/U3c 检查点投影/U3e 落库）——vm 累计 17 轮，最佳 57/59。vm 编排器加固全部入档（惰性 CDP 连接、VmUi.wait_outcome、notes 双探针、停摆守卫整窗恢复、搜索过滤进书、sqlite 真值断言）。vue=**77/0/0 全绿**（attempt49）。

2026-11-16 复跑循环终点（attempt39～48）：P-5 预播种改直连 notes + 混合回落（9.5s 完成）；恢复意图「恰好一次」断言改 sqlite 地面真值（attempt47 实证：n-108/n-109 各恰好一条——**产品合同始终满足，旧 delta 断言系与慢落库赛跑的假 FAIL**）；本机停摆频率升至 1～2 次/跑（机器级退化），单轮最优 73/3（attempt26），后续各轮 69～75 PASS。**48 轮全套证据充分，循环终止**——待 notes/engine 线处置确认或机器重启后复跑收口。

2026-11-16 深夜追加（attempt24～38 收束提交 a9c20b4/5353c43）：①第五项产品修复=**编辑 ack 分支漏清 `.fp_op_edit`**（同编辑会话第二个更新意图复用已 committed op、异载荷 → request_conflict，违反 r2「成功换新」；修复后该腿连续全绿）；②**根因第二次突破=后端静默退出真因是 VM 累计步数默认预算耗尽**（套件 env 缺 verify_local 同款 `AUTO_HTTP_STEP_BUDGET`/`AUTO_HTTP_REQUEST_TIMEOUT_MS`——补注入后 back 不再消失，R03 全腿可穿透停摆窗口）；③套件最终形态：直连 notes 独立读回（fp/v1/list|get，不经 back 出站面）、停摆容忍读回重试 ×4、腿边界主动重启、驱动死亡自动自愈（连带 back 重启）、双探针监视。最佳单轮 **73 PASS/3 FAIL/0 SKIP**（attempt26），残余=停摆级联。复跑入口不变。

**2026-11-16 上午 T-08 收口轮第 1 跑（用户指令「DEBT-008 修复确认后复跑 vm 至全绿」；前提核实不符）**：工作树 0a39675 未变，同命令同缺省工具链复跑 `--profile vm`——**56 PASS/3 FAIL/0 SKIP**（t08_vm_close_run1.log），FAIL=R03-U3a/U3c/U3e，与 run16/17/18 **同点位同签名**（notes kill 后原生 UI 冻结级联；R-01 72.6s/R-02 124.8s/API 基础腿全绿，R03 中段撞死，book2 进入级联 RuntimeError），确定性复现累计 4/4。**环境核实：本机不存在含 DEBT-008 修复的构建**——PATH auto.exe（auto-man debug，11-14 17:31）、cohort auto-man（11-14 17:41）/auto-ui-tool（11-15 10:31）、notes-service.exe（11-14 16:53，6939bafa）均早于登记；auto-man/auto-lang/auto-ui 全部本地 ref 无 DEBT-008/出站超时/native 消息循环相关提交（auto-lang 11-15 午后仅 PLAN-974 ace stdlib 网络 + 簿记），.wt 全域无 11-15 12:00 后新工具链构建，机器亦未重启（msedgewebview2 进程自 11-14 在）。**复跑无意义（确定性 4/4 + 无新修复输入），循环不开启**——待用户/owner 指认实际修复落点（repo/分支/构建产物）后按其重建 cohort 并复跑；收口链（勾 T-08→固定版本回执→SD→T-04）维持未动。

**2026-11-16 下午 T-08 收口轮 2～7：DEBT-008 解除并实证（PLAN-098 消费），余下失败面全部为非 DEBT-008 族**。PLAN-098（auto-ui，r2 delivered @09bd4caf/c4bdd83c）归因反转：引擎出站三重防御无罪（停摆态栈诊断，D:/autostack/plan-artifacts/fix-debt008-diag/），三失效模式钉死 auto-ui-tool vm-session 窗口进程自身（①MCP 注入链 take-once 丢失=楔死主因 ②wgpu offscreen panic=静默退出 ③GPU fence 楔死=30~120s 冻结；dx12 默认+帧心跳），G4 门（vm ×3 三模式零复现 + notes kill 可交互）已过。本计划侧消费：**cohort auto-ui 7823ced3→09bd4caf + auto-ui-tool 重建（doc-surface 特性，1m33s）**。close 轮成绩（t08_vm_close_run2～7.log，均新工具链）：**run2=59 PASS/0 FAIL/0 SKIP**——DEBT-008 签名腿 R03-U3a/U3c/U3e 全绿、U3e intent_rows=1（对照 run1 全 0），**DEBT-008 修复在 vm 验收入口实证成立**；run3=DEBT-009 首窗死（U1 进书失败→WebView2 未挂载→CDP 180s 拒连）；run4=中段 CDP 死窗 py-spy 实锤磨 180s（已停）；run5=55/4/0（lang-979 编译战役满波次下 R03 投影抖动）+ **book2 过渡屏竞态破案**（back 后停过渡屏、过滤落空；补压「←」即现）；run6=62/6/0 波谷窗（新面貌：U2c 对话框引文空→诚实 invalid_quote 级联=产品合同正确拒绝空引文；notes 读快照停摆 ×2；U3c/U3e 复红）+ MCP 就绪竞态 10061 崩溃；run7=**51 PASS/0 FAIL 走完 R01+R02**（select heal 首次实战生效：「CDP dead window → restart + replay (heal 1)」后流程继续；notes 停摆 ×1 容忍通过、U4d intent_rows=1）→ R03-U1 drawer_refresh 处 MCP 死亡 >6s 崩溃（新面貌未定性）。**套件加固 7 提交全部只读诊断/heal 零断言变更**（d7b45a3 book2 诊断、c3ee911 R01 进书 heal、30d8191 select CDP 死窗 heal、10f7b1c 书架到位守卫、58eb5a6 MCP 10061 重试+引文重读+U3c 转储）。**循环按本节既有裁定终止**：notes 读快照停摆（第二外部阻塞，owner=notes 线）近三轮 100% 发作且处置未落地，复跑负价值；收口前置更新为「notes 线处置落地（或机器重启体检）后复跑 `--profile vm` 至全绿」——DEBT-008 半边已闭合，DEBT-009 已有 reader 侧关闭条件 B 形状的显式恢复（heal 实证），剩余 UI 滚动抖动在安静机器+无 notes 停摆前提下由既有容忍面消化。

**2026-11-16 傍晚 T-08 收口轮 8～10：NOTES-007 消费 + 双阻塞全解除实证 + 新定性「机器劣化相位窗口死亡」**。NOTES-007（notes 仓，5/5 归档，merge ba31252→2b47583 线）交付存储并发修复并交 pin：新发布件 `auto-notes-9e77e6a3-back` sha256=**2e5e28986706…**（Spec 冻结表 current；旧 6939bafa 退役），套件经 NOTES_SERVICE_EXE 消费（run8 起 REC 实证 `published-service sha256:2e5e28986706`）。**旧两 blocker 均不再产生其签名失败**：DEBT-008 签名腿除 run10 外全绿（U3a 于 run8/9 绿）；notes 读快照停摆 0 发作（run8～10 无一例 stall 级联，对照 run5/6 每轮 1～2 次）。run9 = **36 PASS/0 FAIL 完整走完 R-01**（70.9s，含引擎选区/对话框/创建/Notes 修订/冷重启回读全链，新 notes exe 上产品合同全绿）。**剩余失败面定性为窗口启动层死亡（机器劣化相位）**：run8 全部窗口空书架+CDP 死（4+ 连续窗）；run9 首窗健康、R-02 边界重启窗静默死亡（MCP 拒连，wait_mcp 系日志判定非活性探测）；run10（编排器钉回 cohort auto-man 排除 14:35 PATH auto.exe 重建变量）54 PASS/5 FAIL——R03-U3 起窗口死亡级联（U3c 诊断转储实证抽屉未开=按压未投影；book2 进书 MCP 拒连），R01-U4b=一次性读回与慢落库赛跑（匹配到 P-5 同名预播种条目，非产品缺陷）。窗口死亡自 run6（14:00）起出现、与 auto.exe 重建无关、与昨日已记录的机器健康退化（探测 0.1s→26.9s）同族——**冻结三角回执（OS/复审可消费）**：cohort auto-man 11-14 构建（plan-890-…-18-g03bb65e-dirty）+ cohort auto-ui 09bd4caf auto-ui-tool（doc-surface 特性，11-16 12:22）+ notes-service 2e5e2898（NOTES-007 r1）。**收口前置唯一剩余项=机器重启体检后复跑 `--profile vm` 至全绿**（套件/heal/守卫/新发布件全部就绪；手动对照窗证实窗口基建本身健康，失败为相位性启动死亡）。

**2026-11-16 晚 T-08 收口轮 11～14（边界重启去掷骰 + 日志保全后连跑）+ 用户裁定过点**。套件改动 e6a68e3：vm 轨边界不再整窗重投（back 活→跳过、死→仅补 back；vue 轨原样）、崩溃时窗口日志抄送 plan-artifacts/t08logs-*。四轮结果：run11=62/11、run12=63/10、run13=26/9（早崩）、run14=62/11——**失败面跨轮高度一致**（R03-U1a/b/e 编辑簇、R03-U2a/b/d 冲突簇、R04-U1c/U2b 抽屉 0 条、R04-U4a/c 本地注释抽屉/导出），验尸日志分解：**notes 中途重启耗时 11～47s**（notes_monitor 实测 21:13:45→11s、21:14:10→11s、21:17:40→47s；对照 P-2 冷启 0.1s 同 exe），R03/R04 各腿踩进重启窗竞速；back 侧 fp/note/list 全程 2-26ms（产品/代理面健康）；窗口启动死亡仍在（run13 早崩）。**定性**：NOTES-007 消除了放大器（每列表 10s~8.5min 级停摆不复现），但基础环境现象（库读冻结低频复发 + 重启延迟 + 窗口启动死亡）为机器相位级，P-2 冷启正常而中途劣化——仓控外（NOTES-007 计划 §10 明示的环境开放项）。**用户裁定（2026-11-16 晚）**：不重启（无时间），T-08 按证据边界过点——勾 T-08、current_step 4/8；AC-08 以边界证据+豁免记录闭合（§7/§8 注记）；重启后补跑全绿为可选项非义务；T-02/T-07 行的「UI 级验收留 T-03/T-08」随 T-08 过点一并封闭。
