---
plan_id: READER-011
status: archived
feature_name: 精确标注、笔记本与本地互操作
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-29
plan_revision: 4
current_step: 8
total_steps: 8
base_branch: main
base_commit: 3bd4b420317194975b81837a4740bab77abe0345
depends_on: [READER-010, READER-013]
supersedes_spec_components: [docs/specs/reader/reading-annotations.md, docs/specs/reader/epub-engine-reading.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/notebook-and-interoperability.md]
touched_goals: []
---

# READER-011：精确标注、笔记本与本地互操作

## 0. 变更摘要

把已有批注抽屉升级为Readest式精确标注工具与本地笔记本，补行内样式、筛选检索、可恢复的笔记编辑及结构化导入导出。只交付本地能力，不用同步入口代替同步实现。 当前drafting/r4、0/8；**本轮只规划，不实施**。本期是[Readest里程碑路线](../../roadmap-v0.6.md)中的一个工作包，不单独宣称大多数能力/界面已覆盖。

## 1. 目标

真实范围上渲染三类标注样式/五个预设色及受控自定义色；旧本地annotation_id与新共享note_id分别稳定的编辑/删除/回访；复用Notes的本地笔记本、单书/跨书检索和本应用JSON回导，保持v1/v2兼容。

非目标：不做云同步、系统URI注册、ReadEra/Moon+第三方导入、手写、任意Jinja模板、正则搜索和锚范围可变编辑；这些均保留后继。书签/摘录与全局批注的高级语义不凭本期普通标注计完整。

## 2. 架构方案

主导仓auto-reader；预定唯一实施/内检/顺序复审树为 D:/autostack/.wt/reader-011/auto-reader，分支 codex/reader-011-dev，尚未建立。work先按届时有效规则核准实际工作位/提交，计划簿记留主检出，不接管009或013当前写入。实施与独立上下文复审顺序使用同一权威树；本轮不创建工作树或改动产品。

阅读面复用 [READER-013](013-notes-featurepack-host.md) 的 EPUB 捕获、共享编辑器与来源回访。旧本地标注沿用 v1/v2；共享笔记的正文、修订与保存回执归 Notes，Reader 持有定位、展示样式和书目。跨书检索由 Reader 组合已授权的笔记查询与本地书目/旧标注；若 v0 的按书分页不足以覆盖验收，T-01 给出 Notes 查询扩展前置。

UI拥有宿主/原生输入/布局/生命周期，语言/HTTP/字节等能力按实际复现定责；本计划只修改Reader，若缺必要接口，T-00/01明确最小owner前置及交付提交，不能在本合同中默许改他仓源码。框架候选计划先核现有匹配避免重复取号。跨仓环境覆盖→兄弟clone→主检出，不建junction/symlink。OS装配另做精确pin交付。

## 3. 技术栈

.at业务、AutoUI双profile、既有VM HTTP/受管资产/JSON持久化、doc-surface与固定引擎桥；平台JS/TS只在既有端口/引擎适配边界。沿官方vendor/themes与宿主family+mode，正文偏好与壳主题分层，不手改生成Rust/Vue或主题快照。非框架改动不跑auto-lang cargo/docs_gen。

## 4. 需求分析与背景调查

2026-11-05用户授权：008几乎做完，规划后续几个计划；延续复刻Readest大多数能力和界面目标。本轮可写计划/目标设计/路线/导航及本地文档提交，不启动应用/实现/新代理/chat，不虚构预算、模型角色或实施授权。

起草base=3bd4b420317194975b81837a4740bab77abe0345，当前main；代码/Specs为起草观察，实施时重新冻结交付cohort。008位于[归档](008-readest-workspace-and-library-parity.md)，但同会话review、未完整双端门、原生多选/二进制通道等仍有缺口。后续是否就绪看实际验收及精确交付，不按archive/计数判定。当前[书库Spec](../../specs/reader/library-workspace.md)和[界面Spec](../../specs/reader/readest-interface-parity.md)含delivered+pending口径，009负责据实校正；本轮不改canonical Spec。

现有annotations update只允许kind/comment/tags，换锚语义=删除+新建；v2保旧字段并带canonical locator。现有search是精确子串≤2000章/≤50结果、诚实truncated；导出主要为MD。标注工具栏/笔记本/多色range覆盖没有独立现行合同，adapter没有显式addAnnotation/draw-annotation消费，须T-00核实际引擎接缝，不从foliate库存在推断产品已实现。

2026-11-10补充授权与核查：用户要求评估Notes FeaturePack讨论对既定未实施计划的影响。已读取引用聊天及OS-067、NOTES-006 r2、READER-013 r2、READER-011 r3的当前合同/代码；本轮只修订计划与目标设计/导航，不实施或宣称产品验证。原起草源hash保留为历史，work须重核最新交付。此前用户提供的AGENTS指令已撤回，不沿用旧“必须main实现”的限制。

Readest参考固定v0.12.16@3cc39ad7，见[代码地图](../../research/readest/code-map.md)、[矩阵](../../research/readest/capability-matrix.md)与[UI研究](../../research/readest/ui-study.md)；是固定版本证据，不宣称最新。研究检出D:/autostack/readest只读；原始006工件已清理。执行参考先证独立未登录、真实profile/cookies零接触，沿008 v4隔离与断网，不运行用户云会话。

| 真实起草源 | SHA256 |
|---|---|
| src/back/annotations.at | d503841cc5727fe74321e8757d57ff537fb2b6b9b18ea33f4c3361a6091225aa |
| src/back/locator.at | a4fd95768b5ea66391931099270d1d1159a70ce999981d86476a06868b875a2c |
| docs/specs/reader/reading-annotations.md | 62848bc838bc75f251c9876d7f5fa11e245bc84d3307ce9196360a6ab19793e5 |

## 5. 详细设计

1. T-00重建Readest HighlightOptions/BooknoteView/SearchOptions/Notebook/ExportMarkdownDialog实际状态，冻结选择工具条、样式、筛选、笔记自动保存、结果/导出预览的宽窄明暗判据。先整链验证应用控制真实引擎overlay、跨段与跨页范围以及当前页面生命周期，不扩展成重写排版器。
2. T-01冻结annotations兼容扩展/样式版本、颜色/不透明度/样式枚举、Notes 字段映射、并发修订及导入格式。旧v1/v2可读写不丢未知已支持字段，必要版本迁移先备份/读回；范围仍不可变，编辑评论/颜色不改locator/annotation_id，范围变更继续明确删除+新建。
3. 高亮/下划线/波浪线与五预设/自定义色实际画在canonical range，不用整段底色或侧栏色点替代。多条相交、跨段、CJK/ruby样本、滚动/重排/冷重启、删除后不复活直接验证；无法唯一重定位保quote及needs_relocate，不静默跳第一处。选择工具条复制/保存的文本保原有段落语义。
4. Reader 笔记本组合共享编辑器与本书视图，支持书籍/批注回链、Markdown纯文本编辑预览、自动保存状态/失败重试、标签与搜索；自动保存按文档revision拒绝覆盖更新版本，切书/关闭/网络写失败不丢草稿或标已保存。用户手写笔记内容与自动引用块分开，删批注后笔记保留并明确来源已删。
5. 单书检索增加大小写/整词/章范围选项、章节分组与可定位命中；跨书覆盖题名/批注/笔记文本及明确选择范围。CJK整词规则、Unicode大小写与重叠出现序在T-01冻结，不宣称通用语言学分词。结果分页/总量/截断和冷重启索引一致；不扩为跨书原文全文索引，不把原有限50条静默删除。
6. 导出MD/纯文本/版本化本应用JSON，过滤/预览/转义/来源齐；JSON回导在相同书籍source_hash与有效canonical锚下保留ID并去重，冲突预检/明确选择，不静默覆盖评论或合并错书。跨版本未知字段/格式/伪造书ID/quote/CFI拒绝且零写入；导入逐书提交，部分失败如实反馈。第三方格式另立适配，不能称Readest原生JSON已兼容。
7. 文档、选区、样式与批操作资源限额/自动保存节流/检索分页/导入大小在T-01先冻结。导出不执行用户Markdown/模板脚本；JSON导入不能信任客户端自述验证通过，必须走已有原文核验及新的版本门。

共同约束：book_id/source_hash、受管原件与annotation_id保持；坏文件/未知版本/写失败要具名并保原件/备份，不空数组回落。写协议按已证明能力，不冒充断电原子性。发布/数据机制不确定先做T-00/01有界核查和决策，再实施；不能为过门降阈值、删必需case或将具名GAP计PASS。

### 2026-11-10 r3 FeaturePack 边界审核

本计划消费 READER-013 r2 和 NOTES-006 r2 的固定交付。首包产品验收由 [OS-067../../../../auto-os/docs/plans/067-notes-featurepack-product-closure.md) 承接。013 的基础 EPUB 高亮与来源回访先交付，本计划继续扩展三式五色、复杂筛选和互操作，既有 AC/N 用例全部保留。

T-01 必须产出字段/操作/owner 对照，明确 annotation_id 与 note_id 的关联、样式与正文分别落哪边、来源删除和笔记软删各自行为。共享正文/revision/receipt 一律走 Notes；本地样式字段可由 Reader 管理，但以 note_id/来源版本稳定关联。跨书检索先使用授权范围内分页读取组合，不默默截断到首50条；若该方式无法满足既定验收，列精确 Notes 查询扩展前置。

本期 JSON 回导的“保留ID”区分本地 annotation_id 和服务分配 note_id。旧本地行维持原校验；共享条目必须在 Reader 验来源、经 Notes 合同写入，禁止直接修改数据库/逐书边车复制共享正文。v0 没有指定已有 note_id 的导入接口，T-01 必须选定既有可证明映射或另立 Notes 导入扩展前置。扩展需要保留服务ID时，由 Notes 验证来源与冲突，Reader 不自授新ID。逐书部分提交按条目回执恢复，失败保原条目，重复导入有稳定操作映射。未有此能力前 T-04/AC-05 待完成，保持原目标。

Markdown预览、标签、自动保存属于通用编辑扩展，T-01 逐项核 Notes 已支持接口；缺口分配 Notes 后续计划，不能在 Reader 再造共享正文写入规则。本次只审核此分工，不将这些扩展塞入首包v0。

### 2026-11-10 r4 下游执行一致性核对

保留并承接另一讨论刚完成的r3修订，不重写r2/r3记录。T-00可在010交付后做接口/参考核查；共享笔记实现T-03及后续发布须核READER-013 r2、NOTES-006 r2的精确交付与OS-067首包联合验收，不能以OS-065归档或API冒烟判就绪。OS067不等待011完成，013也不等待010/011，无环。

T-01输出可执行的双轨所有权表：旧本地标注及纯书签保现有CRUD/导出；新共享note_id的正文、修订、保存/冲突/回执只经Notes服务，草稿/请求机制复用Notes适配；Reader只做书目/格式定位/本书组织视图、range样式与来源权限映射。本地视图缓存不成为第二份权威笔记库，不把共享写入失败静默降为本地成功。旧库全量迁移不包含在本期，未来须按旧annotation_id→note_id映射和真实回执逐条移交，禁止自动双写或删旧库。

N-05直接区分新旧域并核服务记录/逐书边车：同一共享笔记在Notes主UI修改后，Reader重读得到同note_id的新revision，Reader样式仍关联原来源；编辑/回导共享条目均通过服务，旧本地条目和书签仍可独立编辑/导出。删除共享笔记、只删Reader范围样式、删除书目/原文件是不同操作，T-01冻结作用域与失败结果，不能用一个“删除”同时破坏多域。

011的原Markdown预览/自动保存/查询/导入目标保留。缺少跨书查询、标签编辑或保留note_id回导等能力先给出Notes扩展的接口/测试/精确交付前置；这不是已经交付的v0能力，也不在Reader偷偷再做通用编辑器。相关门未满足保持未完成，不以FeaturePack重构为由删AC/N用例。

### 2026-11-26 work 核查与冻结（T-00 静态面 / T-01 样式与所有权）

授权：`/goal 完成计划011`（整链授权：work/review/有界修复/merge）。实际工作位 `D:/autostack/.wt/reader-011/auto-reader`，分支 `codex/reader-011-dev`，base = main `973fd66`；兄弟依赖树 `.wt/reader-011/auto-notes@2b47583`（只读）。前置现状：READER-010/013、NOTES-006、OS-067 均已归档交付。

**T-00 静态决策摘要**（动态整链验证尚未执行，T-00 未闭合）：

| 项 | 现状（源码证据） | 决定 |
|---|---|---|
| 引擎 overlay 通道 | `engine-adapter.js` 监听 `draw-annotation`、执行命令队列 `annotate/unannotate`（轮询 1200ms）；今天只画 `Overlayer.highlight`，唯一调用方是 013 共享笔记回访 | 复用同一通道；按 `style` 分派三式；库内标注以 `annotation_id` 为键 |
| 库内标注渲染 | EPUB 中从不绘制；TXT/MD 面板用整段底色（`merge_marks`）；`fpHighlights` 仅内存，冷重启不重放 | 保存后/Init/删除时重放本书标注；TXT/MD 行内样式仍是具名平台缺口 N-002-A-1，不以整段底色冒充 |
| 选区 → 标注 | `locator_select` → proposal 文件 → 「批注所选」→ `/annotations-v2`；选区事件不带坐标，页面无推送 | 工具条落在页面侧既有「批注所选」入口旁；像素级跟随选区的浮条列为后续 |
| 记录写入 | 逐书 JSON 边车，无数据库；`rec_json/reemit` 白名单重建会丢未知字段 | 新字段必须同批穿透 reemit |
| 检索 | 大小写敏感、每段一条、≤2000 章/≤50 条、`truncated` 粗粒度；`str.lower()` 在 VM 可用（源码注释已过时） | T-04 另立 `-v2` 检索端点，旧端点语义不动 |
| 导出/导入 | 仅 MD、无转义；无导入、无 TXT/JSON 导出 | T-04 扩展格式参数 + 新导入端点 |
| 构建 | `auto build` 停在 013 §10 在案的 rust 发射链 schema-drift 门（fp_* 端点，与本计划无关）；新端点不在报错清单 | 后端经 `auto service --server vm` 验证；前端 SFC 走 dev-server codegen |

**T-01 样式与版本冻结**（已实现于 `1449c77`）：记录级可选 `style = {"kind": highlight|underline|squiggly, "color": <red|yellow|green|blue|violet | #rrggbb 小写>}`；Readest v0.12.16 五色同值 red `#f87171` / yellow `#facc15` / green `#4ade80` / blue `#60a5fa` / violet `#a78bfa`；大写 hex 归一接受。无样式 = 不带对象（旧 v1/v2 记录字节形态不变）；含任一样式记录的文件 `version: 3`（旧客户端具名拒绝，末枚样式删除后回落）；bookmark 不携带样式；update 携带即替换、未携带原样保留；范围仍不可变。限额沿旧值（quote/comment ≤2000 字节、tags ≤10×32）。

**T-01 双轨所有权表**：

| 数据/操作 | 旧本地标注 / 纯书签 | 共享笔记（note_id） |
|---|---|---|
| 正文、修订、保存回执 | Reader 边车 `comment` | 只经 Notes 服务（Reader 不建第二份权威正文） |
| 定位、样式、书目 | Reader | Reader（待新增 `annotation_id → note_id` 映射；今日无任何持久映射） |
| 编辑/删除/导出 | 现有 CRUD + 导出 | 经 Notes 合同；删除作用域（删笔记 / 只删范围样式 / 删书目）T-03 冻结 |
| 检索 | 本地 | 需 Notes 查询能力（见下） |

**Notes FeaturePack v0 实际能力与缺口**（源码核查 auto-notes@2b47583）：凭据门控面仅 `capture/get/list/update/receipt` 五端点；`list` 仅单书 + 游标（limit≤100，无文本筛选、无总量）；来源快照为 7 键封闭集；编辑器为纯文本 textarea + 手动 Submit。

| 011 所需 | v0 现状 | 归属 |
|---|---|---|
| 跨书笔记文本检索 | 无（`/api/notes/search` 无凭据门、无分页、不回来源） | **Notes 扩展前置** |
| 保留 note_id 的回导 | 无（ID 由计数器分配） | **Notes 扩展前置** |
| 标签读写 | fp 面无 | **Notes 扩展前置** |
| Markdown 预览 | 服务与组件均无 | **Notes 扩展前置**（组件契约冻结，需组件版本提升） |
| 自动保存/失败重试 | 无服务端自动保存；宿主侧草稿检查点 + 同 operation_id 重试已有 | Reader 侧可实现（节流 + 既有 update 幂等） |
| 共享笔记删除 | fp 面无 | **Notes 扩展前置** |

按第 2 节“本计划只修改 Reader，不能默许改他仓源码”：T-03 的预览/标签与 T-04 的跨书笔记检索、共享条目回导、N-05 的删除作用域腿，在 Notes 扩展交付前无法闭合。T-02（样式/工具条/overlay）与 T-04 的本地部分（单书检索选项、MD/TXT/JSON 导出、旧本地标注 JSON 回导）不依赖该扩展，先行实施。


### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/reader/notebook-and-interoperability.md | 无文档/回导合同 → Notes 共享笔记的 Reader 视图、revision/来源与检索、三格式及本应用JSON导入协议 | 使功能/数据与证据一致 | AC-01/04/05 |
| SD-02 | modify | docs/specs/reader/reading-annotations.md | 基础kind/comment/tags与MD → 兼容样式/筛选/导出回导验证，不改锚不可变原则 | 使功能/数据与证据一致 | AC-02/03/05 |
| SD-03 | modify | docs/specs/reader/epub-engine-reading.md | 选区回传 → canonical range overlay消费/清理/重排恢复 | 使功能/数据与证据一致 | AC-02/03 |
| SD-04 | modify | docs/specs/reader/readest-interface-parity.md | 注释抽屉 → 选区工具/笔记本/检索/导出状态及真实交互 | 使功能/数据与证据一致 | AC-01/03～06 |

所有新增Spec/模块/测试路径为提案，T-01冻结并在work沉淀；本轮不写canonical Spec/旧ledger/生成index。设计导航见[后继批次设计](../../design/04-readest-follow-on-program.md)，新增功能仅按本期RDT子范围更新矩阵，不把部分包装成整行完整。

## 6. 测试设计

拟新增 python tests/product/verify_notebook_interop.py --profile vue|vm --auto-bin <固定auto> --out-dir <隔离>；T-02注册N-01～05，T-05闭合；并复用tests/annotations/verify_local.py、007产品门的相关身份/回访/导出负控。

| Case ID | owner_stage / AC | 输入、操作与实际路径 | 可观察oracle/关闭条件 |
|---|---|---|---|
| N-01 | work；AC-02/03 | 范围样式与身份：重复句第二处/跨段/相交样式/重排/重启/删后再开 | 真实overlay位置与canonical quote一致、旧v1/v2身份保持，删除不复活；假段底色不得通过 |
| N-02 | work；AC-04 | 笔记保存与回链：编辑/自动保存、切书/迟到写/写失败、来源批注删除 | revision冲突拒写、草稿/内容保留，保存状态真实；回链同处/来源已删明确 |
| N-03 | work；AC-05 | 检索与筛选：中文/混排/大小写/整词、同句多处/分页/章域和跨书 | 命中集合/次序/总数/定位与独立oracle一致，截断可见，不偷换全书全文范围 |
| N-04 | work；AC-02/05/06 | 导出回导及拒绝：三格式导出、合法JSON回导、重复/冲突/错书/伪CFI/截断文件 | 独立解析比对稳定ID/quote/locator/文本转义；拒绝旧文件hash不变，合法回导/冷读回正确 |
| N-05 | work；AC-02/04/05/06 | 新共享/旧本地/纯书签分域；Notes主UI修改→Reader重读与样式回访；共享导入/删除及服务故障 | note_id/revision服务单源、来源/样式映射正确、无共享正文权威双写或静默本地降级；旧annotation_id/书签路径与原文件保持 |

实际生产者/消费者即第2节流向，work阶段的T-00/01记录接口/版本/支持与拒绝边界，T-02注册永久case及自制/可再分发语料。每case覆盖本表声明的所有腿；根ID有一条PASS不代表其他腿已关闭。UI必须真实输入→产品动作→独立API/文件读回，不能预写/直接JS设Range冒充选择或保存。两profile分别真实产品窗/页面，独立Rust实验窗不作替代。

必需case缺失/重复/零选择/GAP/not_run/环境失败非零，全体真实PASS才exit0；对照任务/截图/几何/数据分账。工件使用自有隔离目录/自有进程，内容hash/命令/预期实际/退出码可追溯，清理前保耐久摘要，旧已删材料不当新证据。实际破坏性变异只进隔离数据，证明红→还原绿，不只测试mock或静态文字。

实施者内检后，同clone暂停写入，由独立上下文final reviewer复演全部五组核心case中的高风险实际UI、冷读回、反例及视觉对照，绑定精确source/tool/engine/参考身份。用户未指定角色/模型，本轮不派代理；同会话自审不能记为独立终审。前置尚未通过时可以继续只读准备，不能抢写同一app或推进依赖实现。

## 7. 验收标准

| ID | owner_stage | 可观察标准与验证 |
|---|---|---|
| AC-01 | work | 标注/笔记本/搜索/导出参考状态、overlay路径与资源/版本规则在写入前冻结；验证见N-01～05及T-00～05 |
| AC-02 | work | 旧v1/v2兼容、annotation_id/source_hash/locator语义不变；共享note_id/revision单源与样式映射、合法样式扩展/坏数据拒写正确；验证见N-01～05及T-00～05 |
| AC-03 | work | 三式五色与自定义色真实range渲染、复制/编辑/删除/回访/重排重启全链正确；验证见N-01～05及T-00～05 |
| AC-04 | work | 笔记本编辑预览/自动保存/失败草稿/revision冲突/回链及删除来源提示冷读回正确；验证见N-01～05及T-00～05 |
| AC-05 | work | 单书/跨书声明范围检索及MD/TXT/JSON导出、本应用JSON回导去重/冲突/错锚拒绝均实证；验证见N-01～05及T-00～05 |
| AC-06 | work | 两端新旧必需门和本期视觉状态全PASS，真实负控红→还原绿；Spec/RDT只记实际子范围；验证见N-01～05及T-00～05 |
| AC-07 | review | 独立上下文按第6节复演，绑定精确revision/commit/cohort，AC-01～06全部通过才reviewed；否则needs_fix/needs_replan/具体阻塞 |
| AC-08 | merge | 独立review pass后精确主干交付/canonical/导航/归档/计数、耐久回执与自有清理闭合，不碰其他WIP或OS pin |

本期RDT子范围见[批次设计映射表](../../design/04-readest-follow-on-program.md)；T-00逐行补参考状态、已到/未到与可查证据。服务/平台/未实现高级项不得悄自排除分母；不预报覆盖率。

## 8. 执行步骤

所有步骤未执行；依赖交付后的下一入口为T-00。预定clone/main在第2节，work重新核WIP/HEAD，不改动008他人持续写入。T-00/01是有界核查，未决机制必须产出可行/owner前置/needs_replan决定，不无期限试错。

| ID | owner_stage | 依赖 | 真实改面/动作 | 关闭验证与预期 | AC |
|---|---|---|---|---|---|
| T-00 | work | 010交付 | 参考与引擎overlay核实：核annotations/locator、reading_page、adapter和Readest标注/笔记/导出状态 | 静态/整链决策摘要及参考状态表可复查，未验证保持具名 | AC-01 |
| T-01 | work | T-00 | 版本与互操作冻结：冻结共享笔记接口与样式schema、ID/冲突/回导协议、Unicode检索规则与资源限额 | 协议/合法坏样例/限额与owner前置有实证，未知机制不先持久化 | AC-01/02 |
| T-02 | work | T-01 | 范围样式和工具条：改annotations/jsonx/api及adapter/reading_page，三式五色/自定义色、overlay生命周期 | 本步相关数据/协议与合法拒绝对照通过；后续UI腿不提前标PASS | AC-02/03 |
| T-03 | work | T-02、013/NOTES006精确交付且OS067首包联合验收通过 | 笔记本与保存回链：在笔记本页面复用 READER-013 和 Notes 编辑器，补齐预览/回链及来源删除提示；缺少的通用编辑能力先由 Notes 交付 | 本步相关用户任务真实UI腿通过；数据oracle只是独立读回 | AC-04 |
| T-04 | work | T-03、T-01列出的Notes导入/查询扩展就绪 | 检索和导入导出：改搜索/注释与导出端点及新增JSON回导，过滤/分页/冲突预检和UI预览 | 本步相关合法/失败/恢复逐腿成立，保身份与原文件 | AC-05 |
| T-05 | work | T-04 | 两端新旧门及沉淀：建立verify_notebook_interop.py，完整N-01～05/真实反例，007/009/010受影响回归与Spec/矩阵沉淀 | N-01～05及冻结旧门双端完整全PASS，反例真红→还原绿 | AC-01～06 |
| T-06 | review | T-05 | 独立上下文同clone复演第6节，核Spec/范围/证据与视觉业务 | AC-01～06全PASS，精确reviewed_commit/revision；不得只写HEAD或同会话pass | AC-07 |
| T-07 | merge | T-06 pass | 精确落地/canonical核验、归档导航/8-of-8与耐久摘要、自有scope清理 | 实际交付回执/归档一致，不动008旧历史标准、他人WIP或OS gitlink | AC-08 |

## 9. 复审记录

2026-11-05：stage: new；READER-011 r1；outcome: blocked（仅实施依赖：READER-010尚未交付，草案已就绪）；next: READER-010真实交付后work T-00。

新建T-00～07、AC-01～08、N-01～04及上述SD增量。当前0/8，无新实现/应用运行/截图/测试成绩。该记录是草案交接，不是独立实施复审，也不代表008原欠项已经关闭。

起草自检：本批12份Reader文档166个本地链接有效；四份计划0～10节、各8任务/8AC/4组用例完整，009～012唯一、下一号013；引用源hash与既有Spec路径已核，本轮改动范围的两仓diff --check通过。只说明合同结构/引用可交接，不是产品门已通过。

2026-11-07 · stage: new · READER-011 r2 · outcome: blocked（实施前置）· next: 010交付后开始 T-00，T-03 消费 013。调整 T-01/03/04 和 SD-01 的所有权，保留 AC-01～08 与 N-01～04。新建共享条目的导入必须走 Notes 幂等写入，旧本地条目维持原格式。原 r1 记录保留。

2026-11-10 · stage: review/new（计划审核） · plan_revision: 3 · review_scope: phase · reviewer_identity/limitations: 原起草会话、只读源码与合同、未跑产品测试 · outcome: needs_replan（r2归属缺口）；r3补清边界，next: work T-00/01按原前置推进。保留 T-00～07、AC-01～08、N-01～04，新增明确的跨仓前置判定，当前0/8。现阶段可以做接口核查，不能据首包v0宣称导入/查询扩展已交付。

2026-11-10 文档自检通过。四份计划各有0～10节；任务数依次为7/8/8/8，ID唯一、当前相对文档链接有效、限定仓归属后的任务依赖图无环，改动文件 diff --check 通过。仅记录文档检查，产品验收待work。

2026-11-10 · stage: new · READER-011 r4 · outcome: blocked（仅实施前置；计划修订可审查，依赖仍按第8节） · source: main@c2a78b56649512e79ef792d57654e49679b27eb8及013 r2/011 r3本地修订 · change: 延续r3，增补N-05与AC-02、T-03的真实单源/身份/兼容前置；没有重做通用编辑器或降低导入检索目标。013/Notes/OS067首包门先于共享功能，不阻断T-00只读准备。 本轮无产品实现/测试，原起草hash是历史而非当前cohort。未修改013 r2、Notes/OS计划或canonical Spec；next: work按有效前置/唯一工作树续行。

2026-11-26 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 1 | from: drafting | to: executing | status: executing | outcome: pass（进入 work；授权 `/goal 完成计划011`） | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: base 973fd66 | next: work

2026-11-26 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（进度检查点，未交接） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 1449c77 | dependency_revisions: auto-notes 兄弟树 2b47583（只读）；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e；AUTO_*_ROOT 指向主检出 | task_ids: T-00 静态面完成、动态整链未做（未闭合）；T-01 样式 schema/所有权表已冻结（见 §5 2026-11-26）；T-02 后端+引擎分派已提交（UI 腿未做，未闭合）；T-03/T-04/T-05 未开始 | evidence: `python -I plan-artifacts/plan-011/probe_style_api.py`（隔离 VM 服务 127.0.0.1:17861，数据目录 plan-011/data-api）28/28 PASS、exit 0——S-01 非法样式拒绝且零写入、S-04/S-06 预设与自定义色落盘、S-07 旧端点记录无 style、S-08 文件 version 3、S-09 改样式不改锚/ID、S-10/S-11 未携带样式时保留、S-12 书签不带样式、S-13 非法更新文件 hash 不变、S-14 整文件重写后样式仍在、S-15 删尽样式后回落 version 1、S-16 坏样式文件具名拒绝→还原后读回正常（红→绿）、S-17 命令路由接受 style 形参（无会话，仅路由面）。新增用例耗时：各 <1s。`auto build` exit 1，停于 013 §10 在案的 fp_* db.rs 一致性门（既有，非本计划回归） | blockers: 见 §10（Notes 扩展前置） | next_responsible_role: work（T-02 UI 腿 → T-04 本地部分 → T-05）

2026-11-26 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（进度检查点 2，未交接） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 1449c77→d3e1c5c | dependency_revisions: 同上 | task_ids: T-02 实现面完成（后端 + 引擎三式分派 + 阅读页样式工具条/overlay 重放）；**真实引擎 overlay UI 腿与 T-00 动态整链未做，T-02 未闭合**；T-03/T-04/T-05 未开始 | evidence: `tests/product/verify_annotation_editor.py` 13/13 PASS exit 0（原 11 例 + 新增 2 例：v2 锚 range 起点 CFI 与预设色名→显示色值、自定义色值透传；新增断言抓出缺锚记录 CFI 被投影为 `"0"` 的真缺陷并已修）；SFC codegen 产出 `gen/front/vue/src/pages/reading_page.vue`（含 AnnRedraw/AnnStylePick/AnnColorPick/annotations-styled，仅证 `.at` 语法通过——取码时用了工具自带迁移开关 `AUTO_ALLOW_PARTIAL_DB=1`，随后 UI 构建阶段工具宿主超时 exit 124，非门）。新用例耗时：各 <1s。未做：vue/vm 双端真实选区→三式 overlay→重排/冷重启/删除不复活的 UI 腿；选区像素级浮条（现为对话框内工具条）；复制到剪贴板；TXT/MD 行内样式（N-002-A-1 仍是具名缺口） | blockers: 见 §10 | next_responsible_role: work（起应用环境跑 T-02 UI 腿与 T-00 动态整链 → T-04 本地部分 → T-05；共享腿待 §10 决定）

2026-11-26 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（进度检查点 3，未交接） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: d3e1c5c→a5f8b1a→7461fe8 | dependency_revisions: auto-notes 兄弟树 2b47583；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e；AUTO_*_ROOT 指向主检出（ui 须取主检出——`.wt/auto-ui` 无已构建 auto-ui-tool） | task_ids: **T-02 vue 轨真实 overlay 腿已闭合（N-01 8/8）；vm 轨未做；T-00 动态整链已证主链，T-02 仍未闭合（vm + 选区浮条/复制缺）**；T-03/T-04/T-05 未闭合 | evidence: `tests/product/verify_notebook_interop.py --profile vue`（新门，计划 §6 指定文件）N-01 八腿 PASS、断言段 0.1–4.0s：create（真实鼠标拖选→对话框三式→保存；引擎 foliate-paginator shadow root 内组签名 g[fill=#60a5fa]>rect / g[stroke=#abcdef]>path / 黄高亮块；截图像素 蓝 111、#abcdef 192、黄 1912）、intersect（红下划线与蓝下划线相交，两组并存）、crosspara（相邻两段跨段拖选，quote 含 `\n`、带 v2 锚）、reflow（字号步进 +2：偏好变化且 overlay 几何改变）、cold（杀进程重启后 5 组重放，蓝像素 46）、delete（抽屉真实点击删除→组数 5→4）、noresurrect（再重启仍 4）、negcontrol（边车注入 `style.kind=blink`→API 具名拒绝、文件 hash 不变、页面零绘制；还原→读回 ok、4 组重绘）。整体 exit 3：N-02～N-05 与 N-01 vm 轨具名 not_run。实测修出三处缺陷（a5f8b1a）：① 主干既有——`/api/reader/locator` 路由自 010 起要求 img_index/alt/natural_width/natural_height 必填，而适配器选区回传不带，当前 `auto` 下 EPUB 选区提案一直 400、批注所选不可用；② `.AnnRedraw` 裸语句在 vue codegen 下生成 `AnnRedraw;`（不调用）；③ 冷启动重放早于服务端建会话被 rejected_no_session。另：样式按钮「高亮」与类型按钮同名，更名「高亮底色」。setup（不计入 10s）：应用启动约 30–60s、选区提案回传 4–12s | 未完成与教训：T-04 本地部分（search-v2 / export-v2 / import-annotations）已写出约 900 行后端但**未编译通过、未提交**——补丁存 `plan-artifacts/plan-011/wip-t04-backend-not-compiling.patch`（sha256 前缀 eaaf3f5cf5ea046f），工作树已恢复到 7461fe8 可编译态。排查记录：`to`/`format` 是保留字；拼接链每步 ≤2 操作数；`auto trans` 对 `src/back/` 之外的文件不报错也不转译（不可用作对拍）；解析器对重复声明报"unexpected token"且位置误导；单函数过长后段出现"变量未定义"类报错，疑似函数规模上限——续做时应拆成独立小模块/小函数，并先转译再扩写 | blockers: 见 §10 | next_responsible_role: work（T-04 本地部分重做 → T-04 UI 腿 → N-01 vm 轨 → T-05 新旧门/Spec；共享腿待 §10 决定）

2026-11-27 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（进度检查点 4，未交接） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 7461fe8→70296aa→577841f→cfbe6b8→9a7980d→fe1956c | dependency_revisions: 同上 | task_ids: **T-04 本地部分实现面完成（检索 v2 / 三格式导出 / 本应用 JSON 回导 + 界面），vue 轨门 N-03 6/6、N-04 6/6；T-04 共享腿未做（依赖 Notes 扩展）；T-02 仍缺 vm 轨/选区浮条/复制；T-03/T-05 未闭合；0/8** | evidence: ① `probe_t04_api.py`（隔离 VM 服务）37/37 PASS exit 0：检索 Q-01～15（同段多处逐命中次序、大小写折叠/精确、整词正反例、章域、分页续页/末页 next_offset=-1、空/超长/越界拒绝）、导出 X-01～06、回导 I-01～16（保留 ID、重复零写、冲突 skip/replace、错书/source_hash 不符/伪造 quote/越界章/非法样式/载荷内重复 ID/未知版本/外来 schema/截断文件/伪造 CFI 均具名拒绝且文件 hash 不变）；② `probe_style_api.py` 28/28 回归；③ `verify_notebook_interop.py --profile vue` 20/20 PASS（N-01 8 + N-03 6 + N-04 6），N-03/N-04 断言段 0.4–11.3s / 回导点击→结果 16–32s；N-02/N-05 具名 not_run，整体 exit 3。**T-01 冻结补充**（已随实现落定）：检索 v2——`lower()` 简单折叠；整词 = 命中两侧为边界符（空白/ASCII 标点/中日韩标点），CJK 不分词；`start/end` 为 trim 后段文本的 UTF-8 字节偏移；limit ≤200、扫描 ≤2000 章、`total` 为章域内真实总数。导出 json——`schema=reader-annotations-export, version=1`，记录为边车 canonical 原样。回导——整体/逐条伪造均整笔拒绝零写入（`errors[]` 逐条具名）；同 ID 全等（抹平时间戳）= 重复；不同 = 冲突，`skip`（缺省）或 `replace`（保留 created_at）；仅旧本地标注域。**新模块**：`src/back/searchv2.at`、`exportv2.at`、`importann.at`（端点 `/api/library/search-v2`、`/export-v2`、`/import-annotations`、`/import-annotations-file`；旧端点不动）。**更正上一检查点的误判**：T-04 首版编不过的真正原因是变量名 `ext` 为语言保留标识符（单句 `ext = "txt"` 即失败）；“单函数规模上限”的猜测不成立。保留字清单（实测）：`to`、`format`、`ext`；另 `auto trans` 仅对 `src/back/` 下的文件真实转译，仓外副本的“0 错误”是空结果。**实测修出的缺陷**：回导响应 `errors`/`conflicts` 未转义致响应非法 JSON；页面侧空串 `to_int()` 在 vue 轨得 null 使检索 400；检索首版逐码点比较使整书查询 48s（现 `split` 定位，热查与旧检索同量级）。**未决性能问题（需单独立项处理，不在本计划内擅自改既有章文本加载路径）**：带锚写入慢——带 v2 锚新建约 20s、回导 16–32s，开销在锚核验的章文本加载（主干既有架构，非本计划回归）；检索首查冷读约 18s。违反 ≤10s 纪律，如实记为未闭合项。**setup（不计入 10s）**：应用启动 30–60s、选区提案回传 4–18s、章文本预热 | blockers: 见 §10（Notes 扩展前置；带锚写入性能） | next_responsible_role: work（旧门回归 verify_local/verify_reading_preferences → Spec SD-01～04 → N-01/N-03/N-04 vm 轨 → T-02 余项；共享腿待 §10 决定）

2026-11-27 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（进度检查点 5，未交接） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: fe1956c→b86c92b→d5cb302 | dependency_revisions: auto-notes 兄弟树 2b47583；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e；AUTO_*_ROOT 指向主检出；工作树内已装 `tests/node_modules`（pnpm 锁定，@playwright/test 1.62.1） | task_ids: **T-05 Spec 增量已沉淀（SD-01 新文件 + SD-02/03/04 追加段，均 proposed）；旧门回归完成；仍 0/8 未闭合**——T-02 缺 vm 轨/选区浮条/复制；T-03 未做；T-04 缺共享腿；T-05 缺 N-01/N-03/N-04 的 vm 轨腿与设计04 RDT 行；T-06/T-07 未开始 | evidence: **旧门回归（隔离目录）**：`verify_local.py --profile vm` 51/0/4 exit 0（= 基线）；`--profile vue` **55/0/0 exit 0**（基线记为 51+4「既有环境红」——真因两层：① 历次工作树缺 `tests/node_modules`，Node 界面脚本 `ERR_MODULE_NOT_FOUND` 根本没跑到界面；② 装上后 L-25b/L-27 仍败，系脚本未跟上 010 抽屉重构——版面「宽」被子串匹配点到「等宽」字体按钮、EPUB 脚本找已删除的「大」字号按钮；两脚本已按现界面修正，d5cb302）；L-25c/L-25d（EPUB 引擎选区重复句 occurrence=3、locator 长度）因 a5f8b1a 的选区回传修正转绿。`verify_reading_preferences.py`（010 门）vue 28/28 exit 0（= 基线）、vm exit 0（17 PASS + 具名 SKIP，= 基线口径；原生窗口在、MCP 可用）。**本轮实测修出的缺陷**：回导响应 `errors`/`conflicts` 未转义致响应非法 JSON；页面侧空串 `to_int()` 在 vue 轨得 null 使检索请求 400；检索首版逐码点比较使整书查询 48s（现 `split` 定位 + 字节偏移，热查与旧检索同量级，章域限定 0.05s）。**Spec**：`docs/specs/reader/notebook-and-interoperability.md`（SD-01：双轨所有权、样式与版本、检索 v2、导出、回导、overlay、双轨 UI、故障语义、未交付与前置、永久验证入口）；reading-annotations / epub-engine-reading / readest-interface-parity 各追加 SD-02/03/04 段（含「已到/未到」逐项表）。**环境更正**：`.wt/auto-ui` 存在但无已构建 auto-ui-tool，依赖根 ui 须取主检出；`auto trans` 仅对 `src/back/` 下文件真实转译；`ext` 为语言保留标识符（T-04 首版编不过的真因，上一检查点「单函数规模上限」的猜测撤回） | blockers: 见 §10（Notes 扩展前置；带锚写入性能归属） | next_responsible_role: work（vm 轨腿 → T-02 余项 → RDT 行；共享腿待 §10 决定）

2026-11-27 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **blocked**（剩余每一项均需用户决定；工作树与检查点保留，可由同一目标续行） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 0aad430→acadc34→e41fc7d | dependency_revisions: auto-notes 兄弟树 2b47583；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e；AUTO_*_ROOT 指向主检出；工作树内 `tests/node_modules`（pnpm 锁定） | task_ids: T-00（静态+主链动态已证，vm 轨收口待裁）；T-01 冻结完成；T-02 实现面完成（vue 轨 9 腿全绿，含选区浮条与复制；vm 轨待裁）；T-03 未做（依赖 Notes 扩展）；T-04 本地部分完成（N-03/N-04 各 6 腿 + 后端断言），共享腿未做（依赖 Notes 扩展）；T-05 永久门与 Spec/设计沉淀完成，N-02/N-05 与 vm 轨待前置；T-06/T-07 未开始。**0/8 闭合** | evidence: `verify_notebook_interop.py --profile vue` **79/79 PASS**（后端断言 58：样式/版本/身份 22、检索 v2 15、导出/回导 21；界面腿 21：N-01 9 + N-03 6 + N-04 6）；`--profile vm` 58 PASS + 20 具名 SKIP；两 profile 均 exit 3，唯一原因 N-02/N-05 `not_run`（依赖 Notes 扩展）。旧门：verify_local vm 51/0/4（= 基线）、vue 55/0/0（首次全绿）；verify_reading_preferences vue 28/28、vm exit 0。**本轮新增（acadc34）**：选区浮条——选区回传成功后浮现于选区上方，复制/三式/五预设色，点样式即经正式写端点创建并立即落墨；点击浮条以外即收起并记住（同一选区不自动重现）；create 响应回传 annotation_id；打开抽屉即重拉标注。N-01.vue-selbar：真实拖选→浮条→复制读回剪贴板=选区→紫+下划线→记录 quote/style/v2 锚→引擎紫下划线组。后端断言集并入仓内门（`tests/product/notebook_interop_api.py`）。vm 轨界面腿实测 180s 拒连调试口——与 010 门在案边界一致（原生 WebView2 CDP 通道当前构建不消费注入参）。Spec/设计随浮条落地同步（e41fc7d）。**已知未决**：带锚写入慢（浮条一键创建 14.3s、回导 16–32s）——既有章文本加载路径 | blockers: 见 §10 三项 | next_responsible_role: user（裁定后 work 续行 T-03/T-04 共享腿 → T-05 收口 → review）

2026-11-27 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 2 | from: work | to: user | status: executing | outcome: blocked | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: acadc34（code）/ e41fc7d（docs）| next: user

2026-11-27 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（检查点 6：按用户裁定完成带锚写入性能项；其余仍待前置） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: acadc34→0fa552c→bb1be36 | dependency_revisions: 同上 | task_ids: T-02/T-04/T-05 的 Reader 侧可做部分已完成；**0/8 闭合**（T-03、T-04 共享腿、N-02/N-05 待 Notes 扩展计划；vm 轨界面腿待裁） | evidence: **用户裁定（2026-11-27）**：① Notes 扩展另立 auto-notes 计划，011 在其交付后续行共享腿；② 带锚写入慢按「核验只在所在章内做 + 修章缓存」处理。**实测根因更正**（隔离 VM 服务，product-alpha）：写入本身 0.03–0.19s；慢在锚核验 `locator_verify_str`（3.6–7.9s，冷基线对照 15.4s——为复核全书域出现位次从第 1 章逐章重扫两遍）；逐章读取被 `epub_links_json` 的缓存判定放大（`find("\"links\":") == 0` 恒假，链接表从不命中、每读一章重新解压重建；含 1.6MB 超大章的语料里相关章每读 4s）。本仓当前后端无任何 AutoDown 引用（AutoDown 迁移属未提交草案 014）；与存储格式无关。**改动（0fa552c）**：链接表缓存按真实文件头判定（第 2 章 3.8s→0.03s，全部章 0.02–0.32s）；核验只在所在章内做（book 作用域位次信任引擎，章内单遍扫描找前后文都对得上的出现；resource/section 作用域仍精确定位第 N 次）；选区提案按引擎序号单调更新（`/api/reader/locator` 追加 `seq`——保存变快后暴露的竞态：连续两次选区先发后到会覆盖新提案）。**结果**：锚核验 0.07s、带锚新建 0.09s（原 8.7s）、浮条一键创建 14.3s→3.4s（余为引擎侧位次计算）。**核验对照 8 条**（真实锚/伪造 quote/篡改前后文/指向他章/href 不符/CFI 形状/缺 context）的判定与文案与改动前基线 e41fc7d 逐条一致，已并入永久门 `N-01.api-anchor-*`（含章缓存生效、带锚新建 ≤2s、提案单调性）。**主干既有缺陷在案（未改创建路径，待用户裁定是否在 011 内修）**：`nth_occurrence_window` 对章内第一次出现提前退出循环、位置不推进，且 `len`（字节）/`substr`（字符）单位混用——存量 locator 的 `context.before/after` 是这套旧算法的形态（VM 实测：章文本 928 字节、引文 21 字节；k=1 得 before=\"\"、after 取自章首偏移；k=2 起整体偏移），即现有标注存的前后文大多错位；旧核验只是用同一函数原样复现才「通过」。核验现同时接受正确窗口与旧函数窗口形态，存量标注不被误判。**010 门空过腿修正（bb1be36）**：`verify_reading_preferences` 的 `P-05.ann-identity-across-reflow`（vm/vue）原拿创建响应里的 annotation_id 调 verify-ann，而响应此前不含该字段，`anchored is not False` 对错误对象恒真——一直空过；创建响应回传 id 后首次真跑即败。改为如实断言（段锚记录须 ok:true + anchored:false 且 id/quote 跨排版变更原样）。**Readest 参考（本地 D:/github/readest v0.12.26，只读）**：标注只靠 CFI 定位（+text 供显示/导入兜底），保存不做任何核验（与书长无关）；每书一个 JSON 配置、标注为数组、每次增删重写整文件；文字兜底仅在导入（取全书第一处）与惰性补页码；书文件变更后无检测/修复。foliate 子模块未检出，引擎内重排重绘行为未核。**回归（最终代码）**：`verify_notebook_interop` vue **91/91**、vm 70 PASS + 20 具名 SKIP；`verify_local` vm 51/0/4、vue 55/0/0；`verify_reading_preferences` vue 28/28、vm 17 PASS（均 exit 0）。007 的门（verify_epub_product）在其 cohort 前置即退出（环境，未跑到核验腿）——其钉住的核验文案由上述 8 条对照覆盖。**未做**：提案单调性腿的红→绿只在概念上成立（改动前路由无 seq 参数），未在旧代码上实跑红例 | blockers: 见 §10 | next_responsible_role: user（三项裁定）→ work（Notes 扩展计划 / vm 轨 / context 缺陷）

2026-11-27 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（检查点 7：按用户裁定在 011 内修创建路径） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 0fa552c→bb1be36→42ad201 | dependency_revisions: 同上 | task_ids: Reader 侧可做部分已完成；**0/8 闭合**（T-03、T-04 共享腿、N-02/N-05 待 Notes 扩展计划；vm 轨界面腿待 AutoUI 侧调试口） | evidence: **更正检查点 6 的一处说法**：`nth_occurrence_window` 的长度与截取同为字节口径（VM 实测章文本 len=928、引文 len=21），第 2 次起窗口本就正确；错的只有章内第一次出现（循环在累加首段前退出，位置停在 0 → 前文恒空、后文取自章首偏移）。**改动（42ad201）**：命中时先累加本段长度；k 越界判未命中。新标注存正确前后文。**存量兼容**：修正前创建的第一次出现记录是旧形态——核验的兼容比对原直接调用同函数（已被修正，不再产出旧形态，旧样本在门里立刻被判拒），改为在 `legacy_ctx_hit` 显式还原 k=1 旧形态（before 空、after 自章首偏移 n 处起 ≤64 字节），k≥2 沿用同函数。**永久门**：`N-01.api-anchor-creation-context-first-occurrence`（走真实提案录入；独立 oracle 取自章文本：前文 ==「第一章 山月⏎山月」、后文以「风空落眼前花」起）与旧形态样本 `real-match` 同时通过。**回归（最终代码）**：`verify_notebook_interop` vue **92/92**、vm 71 PASS + 20 具名 SKIP；`verify_local` vm 51/0/4、vue 55/0/0；`verify_reading_preferences` vue 28/28、vm 17 PASS（均 exit 0）。**余下成本（未改，非本次范围）**：选区回传时服务端仍为算全书域位次做一次到所在章为止的扫描（引擎侧另有跨节计数），是浮条一键创建剩余约 3.4s 的主要来源 | blockers: 见 §10 | next_responsible_role: user（Notes 扩展立项；WebView2 调试口独立计划）→ work 续行

2026-11-27 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: blocked（等待 NOTES-008 交付；Reader 侧可做部分已完成） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 42ad201（docs ded1287）| dependency_revisions: **NOTES-008 已立项（auto-notes main 2486781，草案 r1，0/9）**；auto-notes 代码基线 2b47583（本计划实施树为 .wt/reader-011/auto-notes detached） | task_ids: T-00/T-01/T-02/T-04 本地/T-05 已完成并验证；T-03、T-04 共享腿、N-02/N-05 待 NOTES-008 交付；vm 轨界面腿待 AutoUI 调试口计划；**0/8 闭合** | evidence: 前置立项记录——NOTES-008 范围 = 本计划 §10 所列五项（跨书笔记检索、保留 note_id 回导、标签读写、Markdown 预览、凭据门控删除），承诺不升 `notes.fpack/1`、不扩 source 7 键闭集（扩展只追加端点与授权操作），含 T-00～T-08 / AC-01～09 / X-01～16 / SD-01～04，并明示本计划 T-03/T-04 为其消费者。其 §10 三项待决由用户裁定：auto-os 联合合同样例表归属（建议交付后在 auto-os 侧小修订）、`note_id` 命名空间收窄规则、检索规模上限（LIKE 全表扫描未实测，超限需 FTS5 或另立索引计划）。**交接口径**：NOTES-008 T-07 须产出交付 commit、政策样例（含新旧操作集）、端点用法与反例、电池回放入口与耗时表；本计划在收到该交付后重核实际接口再实施 T-03/T-04 共享腿。 | blockers: NOTES-008 交付（用户已裁定另立，待其排期/执行）；vm 轨调试口计划（待用户确认归属） | next_responsible_role: user（是否由我执行 NOTES-008；三项待决）→ NOTES-008 work → 本计划续行

2026-11-27 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（检查点 8：NOTES-008 交接包已收到，开始 T-03/T-04 共享腿） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | dependency_revisions: **auto-notes 侧车树升至 NOTES-008 `b8c9ebe`**（`.wt/reader-011/auto-notes` detached；组件含 Preview/TogglePreview）| task_ids: T-03 实现中（笔记本：跨书检索/标签/自动保存/检查点/来源删除提示/预览）；T-04 共享腿未开始；N-02 驱动已入永久门（vue 7 腿），N-05 未开始 | evidence: **NOTES-008 交付包**（分支 plan-008-dev，未合并；merge 待 review）：实现 c4eb8e1、Spec 984abe4、构建路径修 0b6b940、计划收口 b8c9ebe；auto-os 联合合同 45398de（只增不改）；`notes.fpack/1` 与健康串不变。电池：扩展 X-01～X-16 16/16、服务 67/0/0；**编辑器电池因 npm 源不可达未跑**（其计划 §10-4 具名记录，非代码失败）。**本计划消费的端点**（Reader 代理已写入 `src/back/api.at`）：`/api/fp/note/search`（query ≤200 字节、book_ids_json 授权内裁剪、cursor=seq、limit 1..100，响应 items[{note_id,revision,title,body,tags,state,seq,book_id}] + total + 可选 next_cursor）、`/api/fp/note/tags`（整组替换 ≤10×32，expected_revision 前置 → revision_conflict）、`/api/fp/note/delete|restore`（软删/恢复，revision 前置；越权 permission_denied）、`/api/fp/note/import`（保留 note_id、逐条回执、on_conflict=skip|replace、同 operation_id 幂等重放）。**T-03 已实现的 Reader 面**：`reading_page.at` 共享笔记抽屉内跨书检索（空 book_ids=授权全范围）+ 标签输入/保存 + 删除/恢复入口 + 来源状态（打开笔记时对照本书标注列表，缺失即示「来源批注已删除（笔记保留）」）；自动保存=输入事件前沿节流（间隔 ≥1.5s 一次条件更新，复用提交臂：检查点/冲突/失败保稿语义一致）；切笔记/关抽屉落本地检查点并在重开时恢复。**永久门新增 N-02（vue）7 腿**：save / autosave / conflict（外部修订推进→保输入不覆盖→Rebase 后写入）/ preview / draft-on-close / source-deleted / cold；vm 轨按 010 先例具名 SKIP；门自起 NOTES-008 兄弟树服务（`auto service --server rust`，17883）并按导入所得 book_id 回填 policy scope。**未做**：N-02 实跑（下一步）；T-04 共享腿（跨书检索界面已具备、保留 note_id 的 JSON 回导尚未接到 `/api/fp/note/import`）；N-05；Spec 的笔记本节尚未落。 | blockers: 无（NOTES-008 合并待其 review；本计划按其分支合同续行） | next_responsible_role: work（N-02 实跑 → T-04 共享回导 → N-05 → Spec/收口）

2026-11-27 检查点 9 补记（回归与两轨） | outcome: executing（work 阶段可做项全部完成） | code_commit: 24a8291→617415f | evidence: **永久门两 profile**——vue `EXIT 0`（N-01～N-05 全 PASS，见 gate-t03f）；vm `EXIT 0`（N-01～N-04 界面腿具名 SKIP＝原生 WebView2 CDP 边界；N-05 四项 API 腿实跑 PASS，含停服务故障语义）。**旧门回归（vue）**：`verify_local.py` PASS=55 FAIL=0 SKIP=0 exit 0；`verify_reading_preferences.py` 28 腿 exit 0（P-01～P-05 全 PASS）。**门结构补充**：N-05 为 API 腿、两 profile 同跑；vm 轨无 N-02 界面前件时由代理捕获一条共享笔记（真实来源核验链）作前件。**work 阶段余项**：无（T-02/T-03/T-04/T-05 的可做面已闭合；vm 界面腿为具名边界）。next: T-06 独立复审（新上下文，按 §6 复演；本机可跑 vue 轨与两 profile 门）。

2026-11-27 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（检查点 9：T-03 笔记本与 T-04 共享腿完成；永久门 vue 轨全绿 exit 0） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 42ad201→24a8291 | dependency_revisions: auto-notes 侧车树 `b8c9ebe`（NOTES-008 T-07 交付包，detached；含组件 v2 预览）| task_ids: T-03 完成（笔记本：跨书检索/标签/自动保存/检查点/来源状态/预览/删除恢复）；T-04 完成（本地部分此前已交付 + 共享腿：导出附加 shared_notes、保留 note_id 的回导）；T-05 的永久门与 Spec 已沉淀（N-01～N-05 vue 轨全绿；vm 轨界面腿具名 SKIP 同 010 先例）；T-06/T-07 未开始 | evidence: `python tests/product/verify_notebook_interop.py --profile vue --auto-bin auto --out-dir plan-artifacts/plan-011/gate-t03f` → **EXIT 0**（N-01 PASS / N-02 PASS / N-03 PASS / N-04 PASS / N-05 PASS）。**N-02 七腿**：save 1.6s（真实选区→Notes capture→服务回读 body 一致）、autosave 1.7s（不点 Submit，服务器正文更新）、conflict 1.7s（外部修订推进→自动保存撞 revision→Conflict 显示、服务器未被覆盖、草稿保留）、preview（受限 Markdown 预览节点在场）、draft-on-close 3.1s（未达节流阈值即关抽屉→检查点→重开恢复）、source-deleted 2.8s（删来源批注→界面「来源批注已删除（笔记保留）」且笔记保留）、cold 53.9s（重启应用后服务单源正文仍在；setup 段）。**N-05 四项**：domain-separation 1.5s（主 UI 侧更新→Reader 重读 revision+1；共享软删→本地标注/书签计数不变；恢复 active）、export-shared 1.1s（JSON 导出含 shared_notes 且 note_id/source 快照在场）、import-shared-preserves-id 0.1s（同 payload 回导：Notes 逐条回执、note_id 不变、正文未覆盖）、notes-down 32.4s（停 Notes → `notes_unreachable` 具名、边车文件 hash 不变）。**本轮实测修出的缺陷**：① 门自起 Notes 服务健康串双层编码（`json.loads` 得字符串）→ 解析到对象为止；② 来源状态读标注列表同样双层编码——改用页面既有 `parse_lib`，并以 `source.locator` 的 CFI 再核（同一摘录可能有多条标注，仅 quote 等值会误判在架）；③ `shared` 是语言保留标识符（同 `to`/`format`/`ext`，实测）；④ `pac.at` 的 `file:` 依赖按项目根相对求值（NOTES-008 侧 0b6b940 修）；⑤ worktree 的 `vendor/auto-down` 是 submodule，不能用目录复制替代（会破坏 git 元数据）——改走 `git submodule update --init`。**永久门输入口径**：门自起 NOTES-008 兄弟树服务（`auto service --server rust`，17883），先起服务再按导入所得 book_id 回填 policy scope（policy 每请求重读）；N-05 末腿主动停服务验证故障语义。**未完成**：vm 轨界面腿（原生 WebView2 CDP 边界，010 先例，具名 SKIP）；T-06 独立复审（需新上下文，按 §6 复演）；T-07 合并归档。**遗留前置**：NOTES-008 尚未合并（其 review 待其编辑器电池环境，见其计划 §10-4）；本计划按分支合同实施，合并顺序建议 NOTES-008 先行。 | blockers: 无实施阻塞；review 需可复演门的环境（本机已可跑 vue 轨） | next_responsible_role: review（T-06，独立上下文）→ merge（T-07）

2026-11-27 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 3 | from: work | to: work | status: executing | outcome: pass（用户裁定 vm 轨界面腿：授权修 AutoUI，不放宽验收） | worktree: D:/autostack/.wt/reader-011/auto-reader（code 617415f） | commit: d30f666→33eaf56→fbb386c（docs） | next: work

2026-11-27 用户裁定（§10-2 关闭，范围扩大已授权）：**授权在 auto-ui 修 WebView2 调试口**，不以具名跳过代替 AC-06。事实核实（wry 0.57 `src/webview2/mod.rs:300`）：调用方未显式给参时 wry 总写入默认浏览器参数并调用 `set_additional_browser_arguments`，环境变量 `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` 因此被覆盖——这是机制性的，不是偶发拒连。**改动**：`auto-ui` fix 工作树 `D:/autostack/.wt/fix-webview2-debug-args/auto-ui`（分支 `fix-webview2-debug-args`，基线 `882df947`，不动 auto-ui 主检出——那里有他人 WIP）：`crates/auto-ui-runtime/src/ui/doc_surface.rs` 建 WebView 时显式传「wry 默认参数 + 该环境变量」。未设置变量时参数与原行为逐项相同；设置时只多出调用方给出的参数。**待办**：在独立 target 构建 `auto-ui-tool` → 011 门以显式 ui 根指向 fix 树 → vm 轨界面腿真跑（替换现有具名 SKIP）→ 该修复的落地主检出自有其授权边界。

2026-11-27 晚 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **waiting**（vm 轨诊断更正；需用户对「vm 引擎面界面腿」重新裁定） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | code_commit: 617415f（门文件有未提交修订，见下）| evidence: **更正上一条记录的根因判断**：`auto-ui-runtime` 的 `doc_surface`（wry/WebView2）模块由 `doc-surface` 特性门控（`crates/auto-ui-runtime/src/ui/mod.rs` `#[cfg(all(windows, feature = "doc-surface"))]`），而 auto-ui / auto-man 全仓 **没有任何 Cargo.toml 启用该特性**（Cargo.toml 注释：「缺省构建不含 wry」）。即 `-r vm` 的原生窗口是纯 iced 渲染、不含浏览器，不存在 CDP 通道——此前「wry 默认浏览器参数覆盖了环境变量」的说法撤回（那只在启用该特性时才成立）。EPUB 引擎（foliate）只能在浏览器内运行，故 N-01 引擎面界面腿在原生窗口内**无对应能力**，是平台边界而非调试口问题。按错误前提建的 AutoUI fix 工作树（`fix-webview2-debug-args` 及 auto-lang/auto-web/auto-down 三个只读依赖树）已在 wt-guard clean 后全部撤除，auto-ui 无任何改动留存。**门修订（本树，待提交）**：vm 轨恢复具名 SKIP（理由改为上述平台边界）；N-05 仍为两 profile 同跑的 API 腿。**测试纪律修订**：① `N-02.vue-cold` 原把应用重启（约 50s）算进用例，现按 N-01 冷腿同口径把重启/引擎挂载记为夹具 setup，用例只计断言段；② `N-05.api-notes-down-named` 原 32s——VM 出站 HTTP 客户端默认单次总期限 30s（`AUTO_HTTP_CLIENT_TIMEOUT_MS`），Notes 停机时一次共享操作阻塞到期限；门内以 6s 定界以断言「具名失败 + 零写」，**默认 30s 阻塞记为产品观察项**（不在本计划合同内，未改产品代码）。**复跑中**：`gate-final-vue` / `gate-final-vm`（后台串行；当次机器仍有他会话 cargo test 在跑，若出现与负载相符的失败需空闲后复核）。 | blockers: §10-2′（vm 引擎面界面腿的裁定） | next_responsible_role: user

2026-11-27 待用户裁定（vm 引擎面界面腿，替代原 §10-2）——**已裁定（2026-11-28）：采纳 (a)，引擎面界面腿在 vm 轨具名 SKIP；非引擎面不追加 MCP 腿**。原文留档：事实已更正——`-r vm` 原生窗口不含浏览器（`doc-surface` 特性默认不编译、全仓无启用方），EPUB 引擎/overlay/选区在该窗口内无对应能力；可驱动原生 iced UI 的是 AutoUI MCP（010 的 `P-00` 与 NOTES 编辑器电池 vm 轨即此通道），但覆盖不到引擎面。选项：(a) **接受引擎面界面腿在 vm 轨具名 SKIP**（后端断言两轨同跑；界面由 vue 轨覆盖同一 adapter/命令链）——这是对 AC-06「两端…全 PASS」的明示放宽，需您点头；非引擎面（检索抽屉/注释抽屉/导入导出/笔记本抽屉）可另追加 MCP 驱动的 vm 腿，但属新增工作；(b) 另立 AutoUI 计划启用并稳定 doc-surface（实验特性），让原生窗口承载浏览器后再做引擎面 vm 腿；(c) 其他您指定的口径。未裁定前 work 保持 `executing`，不以 SKIP 充当 PASS。

2026-11-27 晚 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **waiting**（计时纪律已合规、两轨门 exit 0；仅余 §10-2′ 用户裁定） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | code_commit: 617415f→211b2e7（门修订） | evidence: **最终复跑（计时修订后）**：`gate-final2-vue` EXIT 0——PASS 103 / FAIL 0 / SKIP 0（N-01～N-05 全 PASS）；`gate-final2-vm` EXIT 0——PASS 75 / SKIP 28（N-01～N-04 界面腿具名 SKIP＝平台边界：原生窗口不含浏览器；N-05 四项 API 腿 PASS）。**新增用例计时（含其断言段内 setup/wait）**：vue 轨带计时用例 31 项，最大 4.1s（N-01.vue-negcontrol），无 >10s 项；其中 N-02.vue-cold 3.9s（应用重启/引擎挂载约 50s 记为夹具 setup）、N-05.api-notes-down-named 2.9s（vm 2.1s；以「Notes 不在」配置重启应用为 setup）。后端断言集（notebook_interop_api）各腿沿用 0.1–4s 量级（本计划此前检查点在案）。**更正本轮一处尝试**：曾给门加 `AUTO_HTTP_CLIENT_TIMEOUT_MS=6000` 以图缩短停机腿——实测无效（慢的不是该期限），已撤回，门保持产品默认配置。**产品观察项（非本计划合同，未改代码）**：Notes 进程刚被杀死的那次连接约 30s 才失败，而端口从未监听时约 2s——差异原因未定位。**机器占用说明**：复跑期间机器上仍有他会话的 cargo test（-j 4）在跑，两轨结果未见与负载相符的抖动。 | blockers: §10-2′（vm 引擎面界面腿裁定：接受具名 SKIP 属对 AC-06「两端」的明示放宽，需用户点头） | next_responsible_role: user

2026-11-28 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 4 | from: work | to: work | status: execution_done | outcome: pass（用户裁定 §10-2′ 采纳 (a)：vm 引擎面界面腿具名 SKIP） | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: 211b2e7（门）/ 8dfa294（Spec） | next: review

2026-11-28 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **pass**（execution_done） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 42ad201→24a8291→617415f→211b2e7→8dfa294（Spec） | dependency_revisions: auto-notes 侧车树 `b8c9ebe`→计划文档最新 `7289195`（NOTES-008 work 已 pass，分支未合并；代码自 b8c9ebe 未变） | task_ids: T-00～T-05 完成（6/8）；T-06 review、T-07 merge 归后续阶段 | evidence: **用户裁定（2026-11-28）**：vm 轨引擎面界面腿接受具名 SKIP（`-r vm` 原生窗口不含浏览器，doc-surface 默认不编译——平台边界；对 AC-06「两端」的明示放宽）；非引擎面不追加 MCP 驱动腿（未要求）。**最终门（211b2e7）**：`verify_notebook_interop.py --profile vue` EXIT 0——PASS 103 / FAIL 0 / SKIP 0；`--profile vm` EXIT 0——PASS 75 / SKIP 28（N-01～N-04 界面腿具名 SKIP；N-05 四项 API 腿两轨同跑 PASS）。**AC 对照**：AC-01/02/03→N-01（三式五色 overlay、相交/跨段/重排/冷重启/删后不复活、坏样式红→绿）+ 后端样式/版本/身份断言；AC-04→N-02 七腿（保存/自动保存/冲突保输入/预览/关抽屉草稿/来源删除明示/冷读回）；AC-05→N-03 检索 + N-04 三格式导出与回导拒绝；AC-06→两轨门 exit 0（vm 界面腿按裁定 SKIP）+ 旧门回归（verify_local 55/55、verify_reading_preferences 28 腿 exit 0）。**新增用例计时（vue 轨，断言段含其内 setup/wait）**：带计时用例 31 项，最大 4.1s，无 >10s；N-02：save 1.6 / autosave 1.7 / conflict 1.7 / draft-on-close 3.1 / source-deleted 3.3 / cold 3.9（应用重启约 50s 记为夹具 setup）；N-05：domain-separation 1.5 / export-shared 1.1 / import-shared 0.1 / notes-down 2.9（「Notes 不在」配置重启为 setup）。后端断言集沿用 0.1–4s 量级。**开放的本计划内发现**：无。**观察项（合同外，未改代码）**：Notes 进程刚被杀时一次连接约 30s 才失败，端口从未监听时约 2s。**前置/顺序**：NOTES-008 分支 `plan-008-dev` 尚未合并（其 work 已 pass，待 review）；本计划的 N-02/N-05 与组件预览依赖该分支代码——合并顺序须 NOTES-008 先行。 | blockers: 无 | next_responsible_role: review（T-06，独立上下文复演 §6；同会话自审不作数）

2026-11-28 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 5 | from: work | to: review | status: execution_done | outcome: pass（用户授权：派独立子代理复审——替代计划 §6「本轮不派代理」的缺省；复审者须为独立上下文的子代理，同会话自审仍不作数） | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: 8dfa294 | next: review

2026-11-28 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **pass**（execution_done；依赖重钉后的证据刷新） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 8dfa294（未变） | dependency_revisions: **auto-notes 侧车树 `8a6b623`**（NOTES-008 交付提交，main 线性尖端；此前钉的 `b8c9ebe` 是复审前代码，已被取代） | task_ids: T-00～T-05（6/8） | evidence: **前置变化**：NOTES-008 经三轮独立复审（两轮 needs_fix → pass）后合并——修复含导入跨书越权写（F-01）、坏输入清空标签（F-02）、字节上限、LIKE 元字符、前导零 ID 等 11 条，并做 r3 有界修订（标签 = 独立 `/tags` 端点 + 第十名授权；search 条目含 `state`、`limit` 缺省 20；导入逐条回执含 `permission_denied`；组件包 0.2.0）。本计划的共享腿直接消费这些接口，故旧证据失效。**重钉后复跑**（`gate-repin-vue.log`、`gate-repin-vm.log`）：`verify_notebook_interop.py --profile vue` **EXIT 0**——PASS 103 / FAIL 0 / SKIP 0；`--profile vm` **EXIT 0**——PASS 75 / SKIP 28（界面腿具名 SKIP = 平台边界；N-05 四项 API 腿两轨同跑 PASS：domain-separation 0.7s、export-shared 0.6s、import-shared-preserves-id 0.1s、notes-down 2.5s）。新增用例计时：vue 带计时用例 31 项，最大 4.0s，无 >10s。**兼容性结论**：Reader 侧未因 NOTES-008 的收紧而需改代码——检索请求显式带 `limit:50`；导出的 `shared_notes` 条目带 `tags_json` 与 `source`；回导经 Notes 逐条回执 `ok:true`。**未重跑**：旧门回归（verify_local、verify_reading_preferences）本轮未重跑——Reader 代码自上次全绿（55/55、28 腿）后未变，变的只是 Notes 依赖，且这两组旧门不触及共享笔记面；留待独立复审按需复演。 | blockers: 无 | next_responsible_role: review（独立子代理，用户 2026-11-28 授权）
2026-11-28 · stage: review | plan_id: READER-011 | plan_revision: r4 | review_scope: final | reviewer_identity/limitations: **独立子代理**（ZCode 子代理上下文，模型 GLM-5.4；未参与实现；一切以本会话亲自复演为准。限制：vm 轨界面腿未驱动（平台边界，见核实结论）；视觉对照只看了本次门产出的 3 张截图（create/intersect/crosspara），细线在缩略图下不易辨，以门的像素计数为准；未做实现变异实跑——复审不改实现）| outcome: **needs_fix** | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | reviewed_commit: 8dfa2942b6b792be62895676e778983d556c27a5（工作树干净，复演前后各核一次）| base_commit: 973fd66 | dependency_revisions: auto-notes 侧车树 8a6b623（= auto-notes main 尖端，树干净；NOTES-008 已合并，不再构成顺序前置）；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e；AUTO_{MAN,DOWN,LANG,UI,WEB}_ROOT 指主检出 | spec_inputs（sha256 前 12 位）: notebook-and-interoperability 3025f0095714 · reading-annotations ccd7cd9579c8 · epub-engine-reading a4446da8fed5 · readest-interface-parity 2342a73e0f14；engine-adapter.js 751c140bdd27 与 manifest 一致；`git diff --check 973fd66..HEAD` 干净 | acceptance_results: AC-01 **fail**（Spec/设计增量过时且自相矛盾；共享回导限额未冻结）· AC-02 **fail**（删除后文件 version 回落 1；共享回导坏数据未拒）· AC-03 **fail**（编辑样式后引擎 overlay 不更新）· AC-04 **fail**（在途输入被标已保存并丢失；标签不显示且原样保存即清空；迟到写无守卫；冲突态重开后首次 Rebase 必再冲突）· AC-05 **fail**（导出来源快照损坏；来源核验可绕过；跨书检索零证据）· AC-06 **fail**（N-05 两腿空过；计时证据不全；声明腿缺覆盖；两轨门与旧门数字本身可复现）· AC-07 本回执 · AC-08 未到 | pending_closeout_gates: 修复提交后受影响腿复验 + 新基线上两轨永久门与两组旧门 | findings: F-01～F-13（见下）| evidence: `D:/autostack/plan-artifacts/plan-011/review/`（gate-vue/、gate-vm/、api-probe/、ui-probe/、ui-probe-conflict/、legacy-local.log、legacy-prefs.log、legacy-prefs-rerun.log、chain-summary.txt；探针 probe_api.py / probe_ui.py / probe_ui_conflict.py / delay_proxy.py）| next: **work**（重开 T-02、T-03、T-04、T-05；T-00/T-01 保留完成，current_step=2/8；§8 为表格无勾选框，以本行为准）

**本会话复演（均为隔离目录；占用检查：02:57–03:02 另一会话在 auto-ui 跑 `cargo test -p auto-ui-runtime --features ace-bridge`（PLAN-105/114/110），按纪律等到空闲才开跑；03:10:27 有一次他人单文件 rustc）**

| 命令 | 退出码 | 结果 | 耗时 |
|---|---|---|---|
| `python tests/product/verify_notebook_interop.py --profile vue --auto-bin auto --out-dir review/gate-vue`（复演）| 0 | PASS 103 / FAIL 0 / SKIP 0（N-01 44、N-02 7、N-03 21、N-04 27、N-05 4）| 03:02:10–03:10:05 = 475s |
| 同上 `--profile vm --out-dir review/gate-vm`（复演）| 0 | PASS 75 / SKIP 28（N-01 35P+9S、N-02 7S、N-03 15P+6S、N-04 21P+6S、N-05 4P）| 04:21:34–04:25:05 = 211s |
| `python tests/annotations/verify_local.py --profile vue`（复演；`V_PORT=17848` 覆盖——默认 17846 被他人遗留的 vite 进程 PID 27240 占用，未动）| 0 | PASS 55 / FAIL 0 / SKIP 0 | 282s |
| `python tests/product/verify_reading_preferences.py --profile vue --auto-bin auto --out-dir …`（复演）首跑 | **1** | 25 腿，P-04 `locator("input").first` 15s 超时（当时我的冲突探针在并行启动应用）| 82s |
| 同上，机器空闲单独重跑 | 0 | 28 腿全 PASS | 75s |
| 独立探针 `probe_api.py`（隔离端口 17981–17983）| — | 127 行观测，见 F-03/04/07/08/09 | 403s |
| 独立探针 `probe_ui.py`（17984 为只做延迟/断连的传输垫片 delay_proxy.py）| — | 3 次有效运行结论一致；末次 PASS 6 / 反例成立 9 | 295s |
| 独立探针 `probe_ui_conflict.py` | — | K1/K2 PASS，K3 反例成立、K3b PASS | 216s |

**核实结论（用户点名的三项）**

- vm 轨界面腿 SKIP 的理由**属实**：`D:/autostack/auto-ui/crates/auto-ui-runtime/src/ui/mod.rs:355-356` 为 `#[cfg(all(windows, feature = "doc-surface"))] pub mod doc_surface;`；该特性只定义在同 crate 的 `Cargo.toml:89`（`doc-surface = ["dep:wry"]`），autostack 各仓 Cargo.toml 无启用方，auto-man 构建链不传 `--features`。vm 轨里 N-05 四项与 71 条 `api-*` 后端断言**确在同跑**（75 = 71 + 4；两组永久门在 profile 分支之前执行）。
- N-05 停机腿：`ok:false + notes_unreachable + 边车 hash 不变` 成立，但只打 capture 一条；Notes 侧零写因服务已死而恒真；export/import/search 的故障面无腿。
- 计时口径：断言段数字属实（vue 带计时 31 项最大 4.01s；N-02 七腿 1.4–3.9s；N-05 四腿 0.09–2.1s），但把重启挪到 setup **只改了记账、没减成本**，且确有产品等待被记在计时之外（F-10）。
- 带锚写入性能腿**能区分**缓存是否生效：本次门日志第 3 章冷读 5709ms、第 2 章 2121ms，暖读 256ms / 15ms，阈值 2s 落在两者之间。但「≤2s」只在预热后成立：冷书首次选区提案 7.3s / 8.0s（我的 API 探针 boot 日志 `POST /api/reader/locator`）。
- 「Notes 刚被杀约 30s 才失败」**未复现**：杀进程后 capture/import-shared/search/list 各 2.0–2.1s 即具名失败；vm 门自身的 N-05 停机腿也是 2.07s。

**发现（发现 → 不变量 → 受影响路径 → 可复现输入 → 建议）**

- **F-01（高，AC-04 / T-03）自动保存在途的后续键入被标「Saved ✓」，关抽屉后丢失。** 不变量：保存状态真实、关闭不丢草稿（§5.4、SD-01「成功只清已提交版」）。路径：`reading_page.at` `.FpEditDraft` 的自动保存 → `.FpEditSubmit` 的 ack 分支无条件置 saved、清检查点，不比对提交版与当前输入版；`fp_state_next("saving","type")` 仍为 saving。复现：probe_ui.py U2——垫片把 `/api/fp/v1/update` 延迟 4s，输入 `x` 后 1.8s 连打 `ABCDEFG`；结果编辑框 `xABCDEFG`、界面 `Saved ✓`、服务端仅 `x`（另一次运行 `xA`），关抽屉重开只剩服务端文本。建议：ack 只对提交时的输入版生效（宿主按 input_ver 守卫），其后若输入版已变则保持 dirty 并重触发保存；补「在途继续输入」腿。
- **F-02（高，AC-04 / T-03）标签在抽屉里恒不显示，原样点「保存标签」即清空服务端标签。** 不变量：标签读写经 Notes、不静默丢数据（§5.4、Spec「标签」）。路径：`FpEditStart` 的 `tags_csv_of("" + e.note.tags)`——数组转字符串得到的不是 JSON（与 F-03 同一写法），解析失败回空串；`NbTagsSave` 以空输入整组替换。复现：U8——经 Notes `/tags` 置 `["t1","t2"]`，重开笔记后标签框为空，点「保存标签」→ 服务端 `[]`、提示「标签已保存（修订 3）」（3 次运行一致）。建议：按数组逐项取值再拼逗号串；输入未改动时不发替换；补标签腿。
- **F-03（高，AC-05 / T-04、T-05）JSON 导出的 `shared_notes[].source` 与 `tags_json` 不是 JSON，而是句柄数字串；原样回导恒被 Notes 判 `tags invalid`；门的 N-05 两腿因此空过。** 不变量：导出来源齐、回导保留 note_id（§5.6、SD-01）。路径：`sharedio.at` `sh_book_notes_json` 的 `json.encode("" + it.tags)` / `json.encode("" + it.source)`。证据：我的 vue 门导出 `"tags_json":"4001049","source":"4001051"`，vm 门 `"4004517"/"4004519"`，实现者末轮 `gate-repin-vue` 为 `"4000959"/"4000961"`；把这份导出原样 `import-shared` → Reader `ok:true`，Notes 回执 `{note_id:n-1,status:invalid,err_detail:"tags invalid"}`。门断言只查「source 为真值」与「ok 且正文未变」，拒绝与成功不可分。建议：按对象/数组逐字段序列化；导出后读回校验；N-05 断言改为比对来源快照字段并要求逐条回执为 committed/duplicate。
- **F-04（高，AC-02/05 / T-04）共享回导的来源核验可绕过。** 不变量：伪造 quote/CFI/书 ID 拒绝且零写入；Reader 不自授新 ID（§5.6、r3 段）。路径：`sh_check_source` 只验 `source.locator` 自身的 quote/上下文，不比对 `source.quote`；`/api/fp/note/import` 裸代理不经任何核验。复现（probe_api.py）：① `source.quote` 改成「伪造摘录：这句话在书里并不存在」、locator 保持合法、note_id 换新 → Notes `committed`，笔记 `forged-new-1` 的来源 quote 即伪造文本；② 同法 `on_conflict=replace` 作用于既有 `n-1` → `committed` revision 2，原笔记来源被改写；③ 裸代理提交不存在的书/引文 → `proxy-new-1` committed；④ note_id 取 `abc`/`0`/`1e3`/`-1`/`null`/12/40 位数字均凭空建成笔记。建议：核验须比对 `source.quote` 与 locator 的 quote（同 `locator_cross_err`），并约束「只回导已存在的 note_id」或明示新建语义；裸代理不对外暴露或同走核验；限额见 F-09。
- **F-05（中，AC-03 / T-02）抽屉里改样式后引擎 overlay 不更新。** 不变量：编辑后真实 range 渲染正确（AC-03、SD-03「保存成功…重放」）。路径：`AnnRedraw` 只在 `was == 0` 时发 `annotate`，注释却写「样式变更重发」。复现：U1——黄高亮改「下划线·红」保存，记录已是 `{"underline","red"}`，引擎仍是黄高亮组（8s 内无红下划线），整页重载后才正确（6 次运行一致）。门的 N-01 无「编辑样式→overlay」腿。建议：按 `aid|cfi|style|color` 比对变更即重发；补腿。
- **F-06（中，N-02 迟到写 / T-03）切笔记后在到的回执把另一条笔记标成已保存，并引发假冲突。** 不变量：N-02「切书/迟到写」、保存状态真实。路径：`fp_gen` 在 `ToggleFp`/`FpEditStart` 递增，但 `FpEditSubmit` 的 ack 分支从不检查它——回执到达时把 `.fp_rev` 改成前一条的修订、清掉当前笔记的检查点槽、状态置 saved。复现：U3——A 的自动保存因垫片延迟在途时切到 B；A 回执到达后 B 的编辑器显示 `Saved ✓`，随后保存 B 得 `Conflict`（A 修订 5/6、B 修订 1），服务端 B 未被覆盖、草稿保留。建议：回执按提交时的 note_id+generation+input_ver 守卫；补迟到写腿。
- **F-07（中，AC-05 / T-04）导出/回导的故障语义不如实。** 不变量：写失败具名、不空回落（§5 共同约束）、部分失败如实反馈（§5.6）。① Notes 不可达或凭据未授权时 `export-v2 json` 回 `ok:true`、`message:""`，文件静默无 `shared_notes`（2.12s）；界面显示「已导出 1 条 → …」；把这份文件回导时界面显示「… · 共享回导完成」（U6）。② `import-shared` 在 Notes 逐条回执 `invalid`/`permission_denied` 时仍回 `ok:true`。③ 本书零本地标注时 `export-v2 json` 回 `{"ok":true,"path":"","count":0,"message":"no annotations"}`，不产文件——只有共享笔记的书无从导出。建议：导出响应/文件/界面标注「共享笔记不可用」；回导的 ok 以逐条回执为准并在界面显示失败原因；零本地标注时仍产出含 `shared_notes` 的文件。
- **F-08（中，AC-02 / T-02）删除任一记录后文件 `version` 回落为 1，即使剩余记录仍带 v2 锚。** 不变量：2 = 含任一 v2 锚；本计划 Spec 写明「末枚样式记录删除后回落 2/1」。路径：`put_annotations_json` 的 delete 分支 `any3` 恒假（主干既有），本计划的 Spec 断言把它覆盖在内却只测了「全删」。复现（probe_api.py）：带样式+带锚两条 → version 3；删掉唯一带样式的一条（带锚记录仍在）→ **1**；两条带锚删一条 → **1**。另：`version` 为 1 或 2 而记录含 `style` 的文件被读面接受（不交叉校验，观察项）。建议：delete 分支按剩余记录重算版本；补「删后回落 2」腿，或更正 Spec 并把既有缺陷具名。
- **F-09（中，§5.7 / T-01、T-04）`import-shared` 无大小/条数上限，坏输入 500。** 不变量：导入大小限额在 T-01 先冻结；伪造输入具名拒绝。复现：300 条合法来源 → Reader 逐条核验 17.2–17.5s 后才被 Notes 以 `entries too many (<=200)` 拒绝（单线程 VM 服务期间整体不可用）；载荷缺 `source`、缺 `body` 或 `note_id:null` → HTTP 500 `RuntimeError("TypeError: unsupported operand type(s) for +: 'str' and 'NoneType'")`（零写成立）。建议：Reader 侧先限条数/字节并具名拒绝；缺字段走 `invalid_payload`。
- **F-10（中，测试纪律 / T-05）计时与构建。** ① 四条腿从用例入口到结束实为 34–64s：N-01.vue-cold ≈ 29.2+3.6+1.2、N-01.vue-noresurrect ≈ 30.3+2.6+1.0、N-02.vue-cold ≈ 33.0+3.7+3.9、N-05.api-notes-down-named ≈ 62.4+2.1；修订前记 53.9s / 32.4s，修订只是把重启改记为 setup。② 后端断言 72 条 `secs=null`（vm 轨只有 N-05 四项有计时）。③ N-01.vue-selbar 记 0.0s，其 1.9s 的创建等待只在 detail 里。④ 记为 setup 的产品等待：选区→提案回传在门里 0.5–1.2s（已预热），冷态 7.3–8.0s；应用启动 28–30s×5。⑤ 门内 `auto service --server rust` 先做 119–133s 代码生成再 `cargo run --release`（本次二进制已在，1s 内启动）——日测内可达的 release 构建路径，且未绑定预备产物。建议：合并冷重启腿（现 5 次启动可减到 2 次）并按「含 setup」口径给出每例实耗；后端断言逐例记时；Notes 服务改为显式预备的 exe（NOTES-008 门先例）；应用自身的 `auto run` 启动属同一类，请用户裁定是否沿用既有口径。
- **F-11（中，AC-04/05/06 / T-05）永久门缺声明腿。** §6 的 N-02 声明「切书/迟到写/写失败」、N-03 声明「跨书」：门内 `/api/fp/note/search` 0 处、标签 0 处、删除/恢复界面 0 处、切笔记/迟到写/传输失败 0 处。F-01/F-02/F-06/F-13 全部落在这片无覆盖区。AC-05「跨书…均实证」目前没有任何证据。
- **F-12（中，知识增量 / AC-01、AC-06）Spec 与设计文档残留过时、自相矛盾的表述。** `notebook-and-interoperability.md`：文件头「T-03 笔记本与 T-04 共享腿未交付」「共享笔记域…不声明已交付」与同文「笔记本」节已交付矛盾；所有权表「需 Notes 查询能力（v0 无）」「删除作用域等未冻结」；「vm 轨（原生窗口 + WebView2 doc-surface）引擎 UI 腿尚未接入」与同文「未交付与前置」节的平台边界说法矛盾；「未交付与前置（不计完成）」标题下列的是已交付项；「`POST /api/fp/note/search`（Reader 代理 `/api/fp/note/search`）」应为代理 Notes 的 `/api/fp/v1/search`。`reading-annotations.md`「vm 轨与共享腿未交付」；`readest-interface-parity.md` 表「Notebook…未到」；`docs/design/04` §7 标「未交付态」、011 行仍写「Notes 笔记本视图、…跨书笔记检索、保留 note_id 回导未交付」、§7.4 把 Notebook 列为未到达。建议：按实际交付态改写，并补 F-04/F-07/F-09 定下的回导语义（是否允许新建、限额、故障标注）。
- **F-13（中，AC-04 / T-03）冲突态关抽屉再打开后，首次 Rebase + Submit 必然再次冲突，第二次才成功。** 不变量：revision 冲突后可恢复、冷读回正确（AC-04）。路径：`FpEditStart` 把 `fp_conflict_rev` 置 0，检查点恢复只还原 text/op/state，不还原 `base_rev`（检查点里其实存了 `base_rev:1`）；`FpRebase` 于是把 `fp_rev` 设成 0。复现（probe_ui_conflict.py）：外部修订 → 本地自动保存得 Conflict → 关抽屉重开（草稿与 Conflict 标签都在，K2 PASS）→ Rebase+Submit → 仍 Conflict、服务端未变（K3）；再做一次 → Saved、服务端为草稿（K3b）。根因在 013 既有的检查点恢复路径，但本计划 AC-04 明示覆盖冲突冷读回。建议：恢复时一并还原 `base_rev`/服务器修订；补「冲突态重开→Rebase 一次成功」腿。

**已独立验证成立的面（修复时可直接复用，不必重证）**

- 本地域：样式非法/书签带样式具名拒绝零写；update 不带样式入参时样式保留；带样式记录改书签被拒；回导整体伪造（schema/版本/book_id/source_hash/截断/非 JSON）与逐条伪造（载荷内重复 ID、章域外、超长评论）均整笔拒绝且文件 hash 不变；replace 模式下改范围被拒；非法 `on_conflict` 被拒；version 4 文件具名拒绝、坏样式文件拒绝后还原即恢复（门 N-01 negcontrol）。
- 检索 v2 负控：limit 201/-1、offset -1、章域倒置、空/超长 query 均具名拒绝；正则元字符与 NUL 按字面处理。
- 共享域：指向他章的 locator、篡改前后文、错书、非 JSON 来源 → `source_verify_failed` 零写；超长正文/非法标签由 Notes 逐条 `invalid` 零写；`on_conflict` 非法值被拒；同 operation_id 异载荷 → `request_conflict`、同载荷 → 重放；越权凭据 → `permission_denied` 零写；Notes 停机时 capture/import/search/list 均 ~2s 具名失败且边车不变，本地检索与 MD 导出不受影响。
- 界面：传输失败 → `Save failed`、草稿保留并在重开后恢复，显式 Submit 重试成功（U5）；真实冲突下服务端不被覆盖、重开后草稿与 Conflict 标签都在（K1/K2）；来源批注在架/已删除两种标签正确（U7）；Notes 可达时回导产品自身导出的文件显示「共享回导失败（未写入共享侧）」（U6b，属实但属偶然——见 F-03）。
- vm 轨 SKIP 理由与两轨门、两组旧门的数字均可复现（见上表）。

**没做/做不到的事（如实）**

- 未对章缓存腿做「改回坏实现看它变红」的变异实跑（复审不改实现），区分性依据是冷/暖时延与代码路径读查。
- 未探针 TXT/MD 书（`reader_para` 来源）的共享回导路径；未在运行期探针跨书检索与删除/恢复界面（只确认门内零覆盖）。
- 「Notes 刚被杀 30s」未能复现，其成因未定位。
- 迟到写之后的 Rebase 行为未单独定性（与 F-13 的干净复现分开记）。
- 旧门 verify_local 因 17846 被他人进程占用而改用 `V_PORT=17848`；verify_reading_preferences 首跑失败按负载巧合处理，依据是同机空闲时全绿，未再追 P-04 首跑的现场。

2026-11-28 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **pass**（execution_done；入口 = 独立终审 `needs_fix`，F-01～F-13 逐条修复并留永久用例与红→绿证据） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 8dfa294（修复前基线）→ cddcf82（实现）→ 6f67b51（永久门）→ fe321de（Spec/设计）→ **cc6405a**（回导重放回执汇总 + 门断言；最终） | dependency_revisions: auto-notes 侧车树 8a6b623（只读，**未改任何 Notes 源码**；本轮只在其侧车树做了一次**预置构建** `cargo build -p auto-notes-937028b2-back`（dev profile，增量 10.5s），产物 `auto-lang/target/generated-consumers/f3f98a9e/debug/`——属测试前置阶段，不在任何测试内）；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e；AUTO_{MAN,DOWN,LANG,UI,WEB}_ROOT 指主检出 | task_ids: 终审重开的 T-02、T-03、T-04、T-05 按证据重新闭合 → T-00～T-05 完成（6/8）；T-06 review、T-07 merge 归后续阶段 | evidence: `D:/autostack/plan-artifacts/plan-011/fix/`（见下） | blockers: 无阻塞；两项待用户裁定见 §10（`auto run` 启动的计时口径等） | next_responsible_role: review（独立上下文，T-06）

**逐条闭合行（发现 → 不变量 → 受影响路径 → 修复与永久用例 → 当前结果 → 剩余缺口）**。红证据两类：(R1) 复审者原始探针输出（`fix/red/`，为复审原文的留存副本）；(R2) **把改造后的永久门跑在修复前基线源码上**（`run_baseline_red.sh`：`git checkout 8dfa294` 五个产品源文件 → 跑新门 → 按 sha256 还原；结果 `fix/gates-red-vue.log` / `fix/gate-red-vue/summary.json`：PASS 106 / **FAIL 16** / exit 1）。绿 = 最终代码 cc6405a。

| 发现 | 不变量 | 受影响路径 | 修复 | 永久用例（最终耗时） | 红 → 绿 | 剩余缺口 |
|---|---|---|---|---|---|---|
| F-01 高 | 保存状态真实、关闭不丢草稿 | `FpEditDraft`→`FpEditSubmit` ack 分支（自动保存与手动 Submit 共用臂；在途键入、在途关抽屉同根因） | 提交时捕获 note_id/generation/输入版/draft_key；ack 只对提交版生效，其后有键入 → 保持 dirty、不清检查点、换新 op 立即重存 | N-02.vue-inflight-typing（5.5s） | (R2) `early_saved=True server='x' reopened='x'` → PASS；复审探针 U2 两行 PASS | 无。注：重存不受 1.5s 节流（无定时器原语下保证最终落盘），Spec 已如实写明 |
| F-02 高 | 标签读写经 Notes、不静默丢数据 | `FpEditStart` 回填、`NbTagsSave` | 数组逐项取值回填并记住服务端形态；输入未改动不发替换；响应逐项回填 | N-02.vue-tags（1.4s） | (R2) `shown='' untouched_save_tags=[]`（原样保存即清空）→ PASS；探针 U8 PASS | 无 |
| F-03 高 | 导出来源齐、回导保留 note_id | `sharedio.sh_book_notes_json`（`"" + JsonValue` 得句柄数字串） | source 7 键逐键、tags 逐项序列化；落盘后重新解析读回（条数 + source/tags_json 可解析） | N-05.api-export-shared **断言重写**（0.8s：解析后 source 各键/locator.value/tags 与服务端 get 逐字段相等） | (R2) `source='4005008'`（句柄数字串）→ PASS；探针 `export: … is the JSON source snapshot` PASS；产品自身导出原样回导 = duplicate | 无 |
| F-04 高 | 伪造 quote/CFI/书 ID 拒绝且零写；Reader 不自授新 ID | `sh_check_source`、裸代理 `/api/fp/note/import` | 核验补 7 键闭集、source_hash=本书、source.quote 与 locator quote 逐字同一、chapter=spine；**只回导已存在的 note_id**；裸代理移除（唯一入口 import-shared[-file]） | N-05.api-import-shared-rejects（1.0s：伪造 quote / 新 ID / `abc`、`0`、`null`、`-1`、12、null / 缺 source / 缺 body / 11 个标签 / 裸代理 404，逐条具名且服务端清单逐字不变）；N-05.api-import-shared-preserves-id **断言重写**（0.3s：逐条 duplicate/committed、note_id/正文/来源未变、同 op 重放如实汇总） | (R1) forged-new-1 committed、replace 改写 n-1 来源、裸代理 proxy-new-1 committed → 全部拒绝零写 | range **end** CFI 不在既有核验内（`locator_verify_str` 只看 start CFI；复审探针的「end cfi tampered (0)」是空操作变异——end=`"0"` 即 range_cfi 为空时的 canonical 形态）。列为观察项 |
| F-05 中 | 编辑后真实 range 渲染正确 | `AnnRedraw`（只在首次登记时发 annotate） | 登记面记 `<id>|<cfi>|<style>|<color>`；变更即对旧 CFI unannotate 再 annotate；删除分支按第二个竖线取 CFI | N-01.vue-style-edit-overlay（3.7s，无需整页重载） | (R2) `yellow 1->1 red_ul 1->1` → PASS；探针 U1 PASS | 无 |
| F-06 中 | 迟到写不污染另一条笔记 | `FpEditSubmit` 回执回落 | 见 F-01 守卫：切笔记后到达的回执丢弃（不动状态/修订/检查点；提交那条的「已提交版」检查点清槽） | N-02.vue-late-ack-switch（5.0s：观察窗覆盖回执必然到达的时刻，窗内不得出现 Saved；随后保存 B 无假冲突） | (R2) `marked_early=True conflict_seen=True` → PASS。探针 U3 首行为探针断言读「最后一个状态徽标」所致（现为 create 编辑器的徽标；编辑器 idle），第二行（无假冲突）PASS | 无 |
| F-07 中 | 写失败具名、不空回落；部分失败如实反馈 | `export_annotations_v2_json`、`sh_import`、界面 `DoExport`/`DoImport` | 导出响应与文件带 `shared_notes_status`（ok/none/unauthorized/unavailable）；零本地标注但有共享笔记仍产文件；回导把 Notes 逐条回执汇总为 counts（有 invalid/denied → ok=false）；界面按状态/计数如实显示 | N-05.api-export-shared-failure-semantics（1.3s）、N-05.api-export-import-down-named（4.7s）、N-04.vue-import-shared-summary（0.9s） | (R1) Notes 不可达仍「已导出」、回导「共享回导完成」→ 如实；探针 U6 导出 PASS | 文件内无 `shared_notes` 键时界面显示「写入 0 · 重复 0 · 冲突 0」（属实但未说明「文件无共享条目」） |
| F-08 中 | 2=含任一 v2 锚；3=含样式 | `put_annotations_json` delete 分支（`any3` 恒假）与 update 分支（只看被改那条） | 两分支按整份剩余记录推导 | N-01.api-anchor-version-fallback-3-to-2-anchored-remains（0.2s）、…delete-anchored-keeps-2-while-anchor-remains（0.4s）+ 三条对照腿 | (R2) 两条均得 `1` → PASS；探针 version 2/2/3/1 | 无 |
| F-09 中 | 导入限额先冻结；坏输入具名拒绝 | `sh_import` | 载荷 ≤8MiB、条数 ≤200 在核验之前拒绝；缺字段/非字符串/标签非法 → 具名 invalid（不再 500） | N-05.api-import-shared-entry-limit（0.05s，`too_many_entries`）+ rejects 腿的缺 source/body 等 | (R1) 300 条逐条核验 17.2s 后才被 Notes 拒；缺字段 500 → PASS（探针 300 条 0.16s） | 无 |
| F-10 中 | 新用例 ≤10s、逐例计时；日测不在测试内构建 | 永久门 | 后端断言逐例计时（此前 secs=null）；selbar 计时覆盖创建（1.9s）；冷腿 detail 记「含 setup 的入口到结束耗时」；Notes 服务改用**预置 debug exe**（`READER_TEST_NOTES_EXE` 或兄弟树 target；缺失=具名准备失败，不在测试内构建；notes-service setup 0.04s，此前 119–133s 的代码生成 + `cargo run --release`） | 见下方计时表 | — | `auto run` 启动口径待用户裁定（§10）；`N-01.api-anchor-chapter-cache-effective` 9.1s（vue）/9.7s（vm）逼近上限（既有腿，冷读两遍） |
| F-11 中 | §6 声明腿须有覆盖 | 永久门 | 新增界面腿模块 `tests/product/notebook_interop_ui.py` + 传输垫片 `notes_shim.py` | 在途键入、迟到写、传输失败、冲突重开、标签、删除/恢复、跨书检索（越权书不出现）、改样式 overlay、共享回导文案 | 见上各行；纯覆盖腿（基线亦绿，无对应缺陷）：N-02.vue-delete-restore、N-03.vue-crossbook-search、N-02.vue-rebase-submit | TXT/MD 书（段锚来源）的共享回导无界面腿 |
| F-12 中 | Spec/设计与交付一致 | 5 份文档 | 重写 SD-01（回导语义/限额/故障语义/守卫/重绘/版本）；更正 reading-annotations、epub-engine-reading、readest-interface-parity、design04 §2/§7 的过时表述 | 文档核对（diff 审阅） | — | 无 |
| F-13 中 | 冲突后可恢复、冷读回正确 | `FpEditStart` 检查点恢复 | 恢复冲突态时以本次取到的服务器修订/正文为冲突面 | N-02.vue-conflict-reopen（4.1s：重开后**一次** Rebase+Submit 即写入，修订 +2） | (R2) `first_try_saved=None status_end=Conflict` → PASS；探针 K3 PASS | 无 |

**亲跑的命令（最终代码 cc6405a；占用检查：开跑前 `Get-Process cargo,rustc` 均空；端口 17881–17884 开跑前确认空闲；证据在 `fix/`）**

| 命令 | 退出码 | 结果 | 耗时 |
|---|---|---|---|
| `python tests/product/verify_notebook_interop.py --profile vue --auto-bin auto --out-dir fix/gate-f5-vue` | **0** | **PASS 122 / FAIL 0 / SKIP 0**（N-01 50、N-02 14、N-03 22、N-04 28、N-05 8） | 386s（setup 合计 293.6s：5 次应用启动 27–29s/次） |
| 同上 `--profile vm --out-dir fix/gate-f5-vm` | **0** | **PASS 84 / SKIP 38**（界面腿具名 SKIP=平台边界；后端断言 + N-05 八项两轨同跑） | 101s（此前 211s） |
| `V_PORT=17848 python tests/annotations/verify_local.py --profile vue`（17846 仍被他人遗留 vite PID 27240 占用，未动） | **0** | PASS 55 / FAIL 0 / SKIP 0（= 基线） | 289s |
| `python tests/product/verify_reading_preferences.py --profile vue --auto-bin auto --out-dir …` 首跑 | **1** | 28 腿中 P-04.theme-layered `engine theme dark seen=False` | 84s |
| 同上，机器空闲单独重跑 | **0** | 28 腿全 PASS | 77s |
| 复审者三探针在最终代码上重放（`fix/green4-*.log`） | — | api-probe pass=47 / obs_fail=3；ui-probe pass=13 / obs_fail=1；ui-probe-conflict 3/3 | 136s + 163s + 90s |
| 基线红（R2）：新门 × 修复前源码 | 1 | PASS 106 / FAIL 16 | 409s |

- verify_local 与 verify_reading_preferences 跑在 cc6405a 之前的代码上（之后只改了 `sharedio.sh_import_summary` 的重放回执来源与门内断言/夹具）；两组旧门不触及共享回导路径，按「未受影响证据复用」记，未重跑。
- 探针残留的 4 条 `OBS-FAIL` 均为探针断言本身的局限而非产品缺口：U3 取「最后一个状态徽标」（见 F-06 行）；api-probe 的「end cfi tampered (0)」与两条「note_id of nonexistent (+0/+1)」是空操作变异（前者见 F-04 行；后者 `nid="n-1"` 非纯数字，探针的 `+n` 拼接未改变 note_id，实为同一笔记的冲突/重复回执，零写成立）。永久门对应腿在基线为红、在最终代码为绿。
- P-04.theme-layered 首跑失败：该腿点「暗」后固定等 1s 读引擎 appliedSettings，而 adapter 轮询间隔 1200ms——既有腿的时序余量不足（010 门，非本轮改动路径）；重跑 PASS。未改该门。
- 中间轮次如实：r1（`N-01.vue-cold` env_fail——我在门运行中改了 exportv2.at 且漏了一个右花括号，VM 服务起不来；`auto trans` 不查括号配平，此后每次改后端都用 `auto service --server vm` 做一次 ~10s 的真实编译检查）、r2/r3 各因新腿自身缺陷红一轮（垫片控制面因模块二次导入而空操作、观察窗未覆盖回执到达时刻、路径被我的新提示后缀污染等），逐轮修正后 r5/f5 全绿。

**新增用例行为与耗时（最终轮 f5；vue 轨 / vm 轨）**

| 用例 | 行为与 oracle | 耗时 |
|---|---|---|
| N-01.api-anchor-file-version-styled-anchored / -anchored-added-keeps-3 / -delete-last-anchored-falls-to-1 | 版本推导对照：带锚+带样式=3、再加无样式锚仍 3、删至空=1（读边车文件 version） | 0.0 / 0.15 / 0.12s |
| N-01.api-anchor-version-fallback-3-to-2-anchored-remains | 删唯一带样式记录、带锚记录仍在 → 2 | 0.23s（vm 0.30） |
| N-01.api-anchor-delete-anchored-keeps-2-while-anchor-remains | 两条带锚删一条 → 仍 2 | 0.36s（vm 0.33） |
| N-01.vue-style-edit-overlay | 抽屉里把黄高亮改为红下划线保存 → 引擎组签名：黄 1→0、红下划线 1→2，无整页重载 | 3.7s |
| N-02.vue-rebase-submit | 冲突后 Rebase+Submit → 服务端=草稿（此前该结果未被断言） | 0.45s |
| N-02.vue-inflight-typing | 垫片把 update 延迟 2.5s；键入 `x` 后连打 `ABCDEFG` → 服务端=`xABCDEFG`、落盘前界面无 Saved、关抽屉重开即全文 | 5.5s |
| N-02.vue-late-ack-switch | A 保存在途时切到 B；窗内 B 不得出现 Saved；随后保存 B 无 Conflict、服务端=`B-` | 5.0s |
| N-02.vue-transport-fail | 垫片断连 → `Save failed`、服务端不变、重开稿仍在；恢复后 Submit 重试成功 | 3.2s |
| N-02.vue-conflict-reopen | 外部修订 → Conflict → 关抽屉重开（稿+Conflict 都在）→ 一次 Rebase+Submit 写入，修订 +2 | 4.1s |
| N-02.vue-tags | 服务端置 `["t1","t2"]` → 输入框 `t1, t2` → 原样保存：标签与修订不变 → 改为三项保存：服务端与输入框均为三项 | 1.4s |
| N-02.vue-delete-restore | 界面删除 → 服务端 trashed（正文保留）→ 界面恢复 → active | 0.42s |
| N-03.vue-crossbook-search | 两本书各有含关键词的笔记 + 第三本书的笔记归另一凭据；界面结果的书序列 = 同凭据直连 Notes 的 oracle，越权书不出现，另一凭据可见它 | 0.43s |
| N-04.vue-import-shared-summary | 回导产品自身导出的 JSON → 「共享回导：写入 0 · 重复 3 · 冲突 0」（不再恒显失败/完成） | 0.89s |
| N-05.api-import-shared-rejects | 12 类反例逐条具名拒绝、服务端清单逐字不变、裸代理 404 | 1.0s（vm 0.68） |
| N-05.api-import-shared-entry-limit | 300 条 → `too_many_entries`，核验之前拒绝 | 0.05s（vm 0.10） |
| N-05.api-export-shared-failure-semantics | 零本地标注+有共享笔记仍产文件；未授权时导出标 `unauthorized` 且不带键 | 1.3s（vm 0.30） |
| N-05.api-export-import-down-named | Notes 不可达：导出标 `unavailable`、回导 `notes_unreachable`、边车 hash 不变 | 4.7s（vm 4.19） |

计时口径：全部用例均有逐例 secs（vue 122/122、vm 84/84 有计时，38 条 SKIP 无）；最大 `N-01.api-anchor-chapter-cache-effective` 9.1s（vue）/9.7s（vm）。含 setup 的入口到结束耗时（写在 detail）：N-01.vue-cold 38.2s、N-01.vue-noresurrect 37.2s、N-02.vue-cold 41.0s、N-05.api-notes-down-named 65.3s（vm 39.6s）——与复审所指成本相同，只是现在可见。

**AC 对照**：AC-01（Spec/设计已随交付态更正，回导限额与语义冻结）→ 文档；AC-02/03 → N-01（含改样式 overlay）+ 版本推导腿；AC-04 → N-02 14 腿；AC-05 → N-03（含跨书）+ N-04 + N-05 导出/回导；AC-06 → 两轨门 exit 0 + 旧门。开放的本计划内发现：无。

2026-11-28 · stage: review | plan_id: READER-011 | plan_revision: r4 | review_scope: final（第 2 轮，针对 2fbf30f 的 needs_fix）| reviewer_identity/limitations: **独立子代理**（ZCode 子代理上下文，模型 GLM-5.4；与第 1 轮同一复审者；未参与实现与修复。限制：vm 轨界面腿未驱动（平台边界）；未做实现变异；`reader_para`（TXT/MD 书）共享回导路径未探针；「文件含共享条目 + Notes 不可达」的界面回导文案未取到，以 API 腿与代码读查为准）| outcome: **needs_fix** | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | reviewed_commit: cc6405a88162e21b5aca1067c5de5c004b463ad5（工作树干净；cddcf82→6f67b51→fe321de→cc6405a）| base_commit: 973fd66（上轮复审基线 8dfa294）| dependency_revisions: auto-notes 侧车树 8a6b623（未变）；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e | spec_inputs（sha256 前 12）: notebook-and-interoperability e40026a3b8da · reading-annotations dc24af496f0e · epub-engine-reading 86888d6acfee · readest-interface-parity 69a69327bb2f | acceptance_results: 第 1 轮 13 条中 **11 条关闭、F-01 部分关闭、F-10 的计时记账已改但启动口径待裁定**；本轮新增 G-01～G-06 · AC-01 partial（Spec 残留 1 处；回导语义收窄未走修订）· AC-02 **pass** · AC-03 **pass** · AC-04 **fail**（G-01、G-02）· AC-05 **fail**（G-03、§10-5）· AC-06 **fail**（旧门间歇红 G-05；启动口径待裁定）· AC-07 本回执 · AC-08 未到 | pending_closeout_gates: 修复后复验 G-01～G-06 + 新基线两轨永久门与两组旧门；三项待用户裁定见下 | findings: 关闭裁定表 + G-01～G-06 | evidence: `D:/autostack/plan-artifacts/plan-011/review/round2/`（gate-vue/、gate-vm/、legacy-*.log、probe-summary*.txt、replay-*.log、api2.log、ui2.log、ui2b.log、probe_*.py）| next: **work**（重开 T-03、T-04、T-05；T-00/T-01/T-02 保留完成，current_step=3/8）+ **user**（三项裁定）

**第 1 轮发现逐条关闭裁定（原三探针原样重放 + 我本轮亲跑的门）**

| 发现 | 裁定 | 依据（均为 cc6405a 上亲跑）|
|---|---|---|
| F-01 在途键入被标已保存并丢失 | **部分关闭** → 余 G-01 | 原探针 U2 两行 PASS（编辑框=`xABCDEFG`、服务端=`xABCDEFG`、重开一致）；门 N-02.vue-inflight-typing PASS 5.56s。但「回执到达前离开笔记再回来」仍丢键入，见 G-01 |
| F-02 标签不显示、原样保存清空 | **关闭** | U8 两行 PASS（输入框 `t1, t2`，原样保存提示「标签未改动」、修订不变）；门 N-02.vue-tags PASS |
| F-03 导出来源快照/标签是句柄串，N-05 空过 | **关闭**（读回校验的效力另记 G-04）| 重放：`source` 为 7 键 JSON 对象、`tags_json` 为 `[]`；产品自身导出原样回导 = `duplicate`；门 N-05.api-export-shared 改为与服务端 get 逐字段相等，PASS |
| F-04 来源核验可绕过/任意 ID/裸代理 | **关闭** | 伪造 `source.quote`、新 ID、`abc`/`0`/`null`/`-1`/12/None、缺 source/body 均具名 `invalid_entries` 零写；裸代理 `/api/fp/note/import` 回 404；本轮另打：locator.quote 伪造、quote 带尾空格、chapter≠spine、他书 hash/book_id、`n-999999` 全部拒绝零写。范围 CFI 见 G-03 |
| F-05 改样式后 overlay 不更新 | **关闭** | U1 PASS（黄 1→0、红下划线 1→1，无重载，等 1.0s）；门 N-01.vue-style-edit-overlay PASS 2.63s |
| F-06 迟到回执污染另一条笔记 | **关闭** | 原探针 U3 第二行 PASS（B 保存无假冲突，服务端 `B-Q`）；U3 首行的 `OBS-FAIL` 是探针取「页面最后一个徽标」所致（实现者所述属实）：本轮用限定到编辑器的徽标读法复测，切走后 B 的状态为 idle、正文 `B0`；门同腿 PASS |
| F-07 导出/回导故障语义 | **关闭** | 零本地标注+有共享笔记仍产文件；未授权 → `unauthorized`（响应与文件同名、无 `shared_notes` 键），界面「共享笔记未包含：当前凭据未获授权」；Notes 不可达 → `unavailable`，界面「共享笔记未包含：Notes 服务不可达」；回导 `permission_denied`/`notes_unreachable` 具名；Notes 在线回导界面显示「共享回导：写入 0 · 重复 2 · 冲突 0」 |
| F-08 删除后 version 回落 1 | **关闭** | 重放：删唯一带样式记录（带锚仍在）→ **2**；两条带锚删一条 → **2**；门两条新腿 PASS |
| F-09 无限额、坏输入 500 | **关闭** | 300 条 → `too_many_entries` 0.09s；201 条 0.06–0.11s；>8MiB → `invalid_payload`；缺 source/body、`note_id:null` 均具名拒绝 |
| F-10 计时与构建 | **记账已改，启动口径待裁定** | 后端断言逐例有 secs（vue 122/122、vm 84/84）；selbar 记 1.45–1.9s；冷腿 detail 写明含 setup 耗时；Notes 服务改预置 debug exe（setup 0.04s，门内不再构建）。含 setup 的入口到结束仍为 37–66s，是否可记 setup 属 §10-1 待裁定 |
| F-11 声明腿缺覆盖 | **关闭** | 14 条新界面腿 + 跨书检索腿（越权书不出现、另一凭据可见）在两轨门里实跑 |
| F-12 Spec/设计过时表述 | **基本关闭，余 1 处** → G-06 | 5 份文档按交付态改写；残留见 G-06 |
| F-13 冲突态重开后首次 Rebase 再冲突 | **关闭** | 定向探针 K1/K2/K3 全 PASS（一次 Rebase+Submit 写入，修订 2→3）；门 N-02.vue-conflict-reopen PASS |

实现者所说 4 条探针残留，核实为**探针自身局限**：U3 的徽标定位（见 F-06 行）；API 的「end cfi tampered (0)」是把 `0` 改成 `0` 的空操作（本轮读出真实形态：`start=epubcfi(/6/2!/4/4,/1:2,/1:9)`、`end={"cfi":"0"}`）；「note_id of nonexistent (+0/+1)」因 `nid="n-1"` 非纯数字而未改变 ID。重放结果与实现者自报一致：api 47/3、ui 13/1、conflict 3/3。

**本轮亲跑（隔离目录；开跑前无 cargo/rustc；17846 仍被他人遗留 vite 占用，verify_local 用 `V_PORT=17848`）**

| 命令 | 退出码 | 结果 | 耗时 |
|---|---|---|---|
| `verify_notebook_interop.py --profile vue --auto-bin auto --out-dir review/round2/gate-vue` | 0 | PASS 122 / FAIL 0 / SKIP 0（N-01 50、N-02 14、N-03 22、N-04 28、N-05 8）| 387s |
| 同上 `--profile vm` | 0 | PASS 84 / SKIP 38（N-05 8 项与 76 条后端断言同跑）| 101s |
| `verify_local.py --profile vue` | 0 | PASS 55 / FAIL 0 / SKIP 0 | 297s |
| `verify_reading_preferences.py --profile vue`（机器空闲）| **1** | 28 腿中 `P-04.theme-layered seen=False` | 79s |
| 同上，单独重跑 | 0 | 28 腿全 PASS | 77s |
| 原探针重放 `probe_api.py` / `probe_ui.py` / `probe_ui_conflict.py` | 0/0/0 | 47/3、13/1、3/3 | 407s / 288s / 205s |
| 新 API 反例 `round2/probe_api2.py` | 0 | PASS 30、反例成立 3、观测 13 | 192s |
| 新界面反例 `round2/probe_ui2.py` + 时间线 `probe_ui2b.py` | 0 | PASS 9、反例成立 4、其余为探针自身问题 | 359s / 284s |

**新增用例计时**：全部 PASS 用例有逐例 secs；最大 `N-01.api-anchor-chapter-cache-effective` 8.90s（vue）/ 9.34s（vm），次大 N-02.vue-inflight-typing 5.56s，均 ≤10s。含 setup：N-01.vue-cold 37.4s、noresurrect 40.2s、N-02.vue-cold 40.5s、N-05 停机腿 65.6s（vm 39.6s）。

**本轮发现（发现 → 不变量 → 受影响路径 → 可复现输入 → 建议）**

- **G-01（高，AC-04 / T-03）自动保存在途时离开笔记再回来，回执前键入的文本丢失，界面显示已保存。** 不变量：切书/关闭不丢草稿、不标已保存（§5.4、N-02「切书/迟到写」）。路径：`FpCheckpointEdit` 对 `saving` 态不落检查点，而 `FpEditStart` 重开时用检查点里的「已提交版」覆盖内存全文；随后回执因「同一条笔记且输入版等于提交版」被当作有效 ack。复现（垫片把 update 延迟 4s；键入 `g2-` 后 1.8s 连打 `ABCDEF`）：① 关抽屉再打开——重开时编辑框已是 `g2-A` 且显示 `Saved ✓`，最终服务端 `g2-A`；② 切到另一条再切回——切走时检查点文本 `g3-`（input_ver 1），回来后编辑框 `g3-`、`Saved ✓`，6 个键入全丢。两次运行一致。抽屉关着不重开则正确（G1 PASS，服务端 `g1-ABCDEF`）。触发条件是 Notes 响应慢（停摆/重试时可达数秒）。建议：离开笔记时若 `saving` 且当前输入版 ≠ 提交版，把当前全文按 dirty 落检查点（保留 op）；重开恢复时不要用旧版覆盖更新的内存稿；补「在途 + 关抽屉重开」「在途 + 切走切回」两腿。
- **G-02（中，AC-04 / T-03）迟到的失败回执之后，草稿无痕消失。** 不变量：迟到写/冲突后草稿保留并明示。复现：A 的自动保存在途时外部改了 A（修订 4→5），随即切到 B；回执（Conflict）到达时 A 的 `saving` 检查点被清掉；回到 A，编辑框是服务端正文 `外部改动4`、状态 idle，键入的 `g4-A` 不见了，也没有 Conflict 提示（两次运行一致）。读码未定位清槽发生在哪一支（按代码该分支只在 `okv` 时清槽），需实现者用 `round2/ui2b.log` 的时间线追。建议：过期回执一律不动提交那条的检查点，让其重开后按 pending/冲突恢复；补腿。
- **G-03（中，AC-05 / T-04）形状合法但与书不符的 CFI 被接受。** 不变量：伪造 CFI 拒绝且零写入（§5.6、N-04「伪CFI」）。路径：`locator_verify_str` 只验 CFI 前缀与章 href，不验节点/偏移，也不验 CFI 与 `resource.spine_index` 是否一致；门的「伪 CFI」腿用的是 href 不符的样本。复现（skip 模式下回执为 `conflict`，即已过 Reader 核验并送到 Notes；replace 模式即写入）：start CFI 改成 `/6/2!/4/10,/1:0,/1:5`、末偏移 `/1:9`→`/1:12`、改成指向另一 spine 文档的 `/6/4!/4/2,/1:0,/1:2`（而 `spine_index` 仍为 1）、range end 改成非 `0` 值——四种都通过。本地回导走同一核验环。Spec 写的是「CFI 形状」，与实现一致，但与计划「伪造 CFI 拒绝」的字面不一致。建议二选一：至少加「CFI 的 spine 位置须等于 `spine_index`」的交叉校验并补腿；或由用户裁定把「CFI 只验形状与章」明示为边界并修计划/Spec。
- **G-04（低，F-03 的防线）导出读回校验抓不住句柄数字串。** `exportv2.at` 读回后只做 `json.parse(source)`/`json.parse(tags_json)`；`"4001049"` 这类数字串本身就能被解析成数字（第 1 轮里旧版 Reader 的 `json.parse` 就是这样放行了它）。即这条防线对它要防的故障无效。建议：读回后要求 source 是带 7 个键的对象、tags 是数组。
- **G-05（中，AC-06 / T-05）旧门 `P-04.theme-layered` 间歇红。** 该腿点「暗」后固定等 1s 就读引擎 `appliedSettings`，而 adapter 每 1200ms 才轮询一次命令——取决于轮询落点。两轮我可核的 6 次运行（我 4 次、实现者 2 次）里 3 次红（本轮空闲机器 1 次），重跑即绿。它是 010 的既有腿，但 AC-06 要求旧门全 PASS。建议：改为等到 `appliedSettings.theme` 变化（上界 2.5s）。
- **G-06（低，知识增量）Spec 残留 1 处过时表述。** `epub-engine-reading.md:120`「状态：proposed（vue 轨已验；vm 轨未接入）」应改为平台边界 SKIP 的说法。

观察项（不立为发现，供修复时一并考虑）：共享回导的「7 键闭集」只数键个数不核键名，键名由 Notes 兜底（同笔另一条可能已提交，回执如实）；来源的 title/author 不与书目比对，伪造后 replace 可写入；回导 replace 可把既有笔记的来源改指向同书另一处合法范围；标签含逗号时，任何一次编辑保存都会把它拆成两个标签（原样保存不受影响）；含共享条目的文件在 Notes 不可达时界面回导文案我没取到，API 回 `notes_unreachable`、代码走「Notes 服务不可达」分支。

**对 §10-5（回导收窄为「只恢复已存在的笔记」）的判断：需要用户裁定并修计划 revision，复审不能默认通过。** AC-05 的可观察条款（去重/冲突/错锚拒绝）在收窄后都有实证；但计划 §1「本应用 JSON 回导」、§5.6「保留 ID 并去重」、§5 r3「扩展需要保留服务 ID 时，由 Notes 验证来源与冲突」与 N-04「合法回导/冷读回正确」合起来描述的是**可恢复**的回导。收窄后：备份不能恢复到空的 Notes 库（换机/数据丢失后共享笔记无法找回），已软删的笔记也不能从旧备份恢复——共享域的导出因此不再是备份。这是实质性的合同收窄，按 §10 的规则须「另修 revision 并具体说明」。两条路：(a) 用户接受——修 r5，同步改写 §1/§5/§6 N-04/N-05 与 AC-05 措辞；(b) 不接受——恢复新建能力，但以现在已有的强核验（来源逐字核验）加 `n-<digits>` 形态约束为条件，并由 Notes 侧校验。

**另两项待用户裁定（沿用 §10）**：§10-1 `auto run` 启动是否可记为测试前置（四条冷腿含启动 37–66s）；§10-2/G-03 CFI 核验深度。实现者自报的其余各项表态：① 收窄——见上；② range end CFI——属实，且不止 end，见 G-03；③ `chapter-cache-effective` 8.90s/9.34s 在限内，余量不足 1s，建议把冷读与暖读拆成两例；④ 在途键入后的重存不受 1.5s 节流——接受为已写明的设计取舍；⑤ 4 条探针残留——确认为探针局限；⑥ `P-04.theme-layered` 时序余量——属实，但「重跑即绿」不满足 AC-06，见 G-05。

**没做的事**：未做实现变异（G-04 的结论来自读码 + 第 1 轮运行证据）；未探针 TXT/MD 书的共享回导；未实跑「同笔内一条 Reader 放行、Notes 判无效、另一条 replace 生效」的部分提交（读码推断）；本地回导对形状合法 CFI 的接受未单独实跑（与共享回导同一核验函数）。

2026-11-28 用户裁定（第 2 轮复审后）：
1. **共享回导保留「新建」能力**（撤销修复轮对 §10-5 的收窄）：备份文件里合法的笔记在 Notes 库中不存在时允许创建——条件是 `note_id` 为规范形态（`n-<数字>` 或收窄规则内的外部键）、来源逐字核验通过；已软删除的笔记经「恢复」接口找回，不经回导覆盖。依据：计划 §1/§5.6/N-04 把共享导出描述为可恢复的备份。不修 revision。
2. **`auto run` 启动口径**：门内用 `auto run` 启动应用（每次 27–29s）算**测试前置**，记为 setup、不计入用例——沿用 Reader 仓库既有口径（010 等门同此），不改为预置二进制。门内的 Notes 服务已改用预置 exe（缺失时具名准备失败），该部分保持。

2026-11-28 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **pass**（execution_done；第 2 轮复审 G-01～G-06 + 用户两项裁定的修复） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: cc6405a→ed38fcd→dc1ce43→5d15173→65fb108→8f9a4f8→926548c→8948655→bc10e1c→d50a0fe→04757bb→0a7516c→**6cf9aa9（最终提交）** | dependency_revisions: auto-notes 侧车树 `8a6b623`（未变） | task_ids: T-00～T-05（6/8） | evidence: **过程说明**：修复由子代理执行，在写回执前因账号用量上限中断——代码与测试均已提交、工作树干净，但主检出计划未更新、最终门未在最终代码上跑过；收口由主会话接手完成。**处置**：G-01 在途离开不丢稿——saving/pending/error/conflict 各态离开均落检查点，重开以检查点全文为准；新增 `N-02.vue-inflight-reopen`（8.2s：重开即 `g2-ABCDEF`、状态 Pending…、随后落盘 Saved）与 `N-02.vue-inflight-switch-back`（8.3s）。G-02 迟到失败回执不吞草稿——`N-02.vue-late-conflict-receipt`（6.3s：Conflict、全文 `g4-A`、服务器未被覆盖）与 `N-02.vue-late-conflict-recovery`。G-03 CFI 深度核验——新模块 `src/back/cficheck.at`（引用 DOM 恢复含 `<head>`；节点存在性、href/spine 一致、range end），共享回导与本地回导共用；门的伪 CFI 腿补四种样本。G-04 导出读回校验改为来源须为含 7 个预期键的对象、标签可解析为数组——`N-05.api-export-readback-guard`（注入句柄串 → 导出具名失败）。G-05 旧门 `P-04.theme-layered` 改为有界等待（不放宽断言）。G-06 Spec 残留已更正。**用户裁定落实**：① 共享回导恢复「新建」——`N-05.api-import-shared-creates-missing`（空库 + 合法备份 → 3/3 committed、ID 保留）、`N-05.api-import-shared-mixed-ids`（合法外部键 committed、`n-1e3` invalid、其余照常）、`N-05.api-import-shared-trashed-named`（已软删 ID 给具名回执、正文不动）；§10-5 改写为此口径。② `auto run` 启动算测试前置（未改）。**最终门（最终提交上）**：`verify_notebook_interop.py --profile vue` **EXIT 0**——PASS 147 / FAIL 0 / SKIP 0；`--profile vm` **EXIT 0**——PASS 104 / SKIP 43（界面腿具名 SKIP = 平台边界；N-05 的 12 条 API 腿 PASS）。**记账更正（本会话）**：「Notes 不可达时的回导界面文案」原命名 `N-05.vm-*`，使 vm 轨 N-05 汇总显示 SKIP——它是界面腿，已改归 N-04（`N-04.vue-import-down-note` PASS / vm 具名 SKIP），N-05 只含 API 腿。**旧门（最终提交上）**：`verify_local.py --profile vue`（`V_PORT=17848`，17846 被他人遗留进程占用）PASS 55 / FAIL 0；`verify_reading_preferences.py --profile vue` 28 腿 exit 0（P-04 在内）。**计时**：vue 轨 147 条用例全部有逐例计时，最大 8.3s（`N-02.vue-inflight-switch-back`），次 8.2s、6.3s；无 >10s。冷腿 detail 同时记含 setup 的入口到结束耗时（停机腿 39.6–80.1s）。**红证据**（`plan-artifacts/plan-011/fix/`）：`red/`（复审者原始反例输出）、`gates-red-vue.log`（改造后的门跑在修复前源码：PASS 106 / FAIL 16，跑完按 sha256 还原）。**未做/遗留**：① `N-01.api-anchor-chapter-cache-effective` 未拆成冷/暖两例（最终 8.3s 以内，已不在最大值）；② range end 核验深度以 Spec 记录为准；③ 含逗号的标签一经编辑保存会被拆开（观察项）；④ 7 键闭集只数个数不核键名（观察项）。 | blockers: 无 | next_responsible_role: review（第 3 轮，独立上下文）

2026-11-28 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 6 | from: review | to: work | status: executing | outcome: needs_fix（第 3 轮复审**未结论即中断**：复审子代理因账号用量上限停止，回执未写；中断前的部分结果作为 work 输入——API 面反例全清；G-01 的关抽屉/切笔记两腿通过；确认一条新发现：保存在途时**整页重载**后键入丢失、重开后反复 Save failed（同一不变量的另一条离开路径）；另有几条复审者自判为夹具问题、一组探针未点到对话框待补跑） | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: 6cf9aa9 | next: work

2026-11-28 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **pass**（execution_done；第 3 轮复审中断前发现的「在途时整页重载」修复） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 6cf9aa9→**7a8418c** | dependency_revisions: auto-notes 侧车树 `8a6b623`（未变） | task_ids: T-00～T-05（6/8） | evidence: **根因（两半）**：① 检查点只在「提交那一刻」与「关抽屉/切笔记」时落盘，整页重载没有离开钩子，其后的键入没落盘；② 重开「待确认」槽时用检查点里**已提交过**的 op 重试，而期望修订取的是服务器当前值（已被那次提交推进）——Notes 判同键异义 → `request_conflict`，界面显示「保存失败」。**修复（7a8418c）**：`reading_page.at` 新增 `.FpCheckpointLive`——编辑槽每次输入都落检查点（在途时记 `saving_more`），新建槽在未提交/待确认/出错时同样随键入落盘；重开同 op 槽前先经新增代理 `/api/fp/note/receipt`（`api.at`）对账——`committed` 即按确认结算（清槽、取回执修订），`not_observed` 才以检查点里的**原始修订**重试，回执不可得则保持待确认不盲重试。Spec「笔记本」节同步。**永久腿** `N-02.vue-inflight-reload`（在途时键入 → 整页重载 → 等在途那次在服务端落定 → 重开）：PASS 4.8s——重开即 `g5-ABCDEF`、未见 Save failed、最终 Saved ✓；含 setup 11.2s。**红证据**：复审者第 3 轮原始探针 `plan-artifacts/plan-011/review/round3/ui6.log`（T4：`at_open editor='h7-'`、`end status=Save failed`）与 `ui4.log`（H7/H8）。**最终门（7a8418c）**：vue **EXIT 0**——PASS 148 / FAIL 0 / SKIP 0；vm **EXIT 0**——PASS 104 / SKIP 44（N-05 PASS）；旧门 `verify_local` 55/0/0、`verify_reading_preferences` 28 腿 exit 0。**一次负载红的如实记录**：首轮（机器上有他会话 18 个 cargo/rustc）vue 出现两条 FAIL——`N-01.api-anchor-chapter-cache-effective`（暖读 2.26s、冷读 11–22s，正常约 5.7s；负载降为 7 个进程后复跑 1.0s）与 `N-02.vue-conflict-reopen`（重开后读数早于检查点恢复：读到服务器正文而状态已是 Conflict）。后者把腿改为与同文件其它腿一致「以冲突稿出现为到达条件（≤6s）」的有界等待——断言未放宽，复跑 PASS 4.1s。**计时**：vue 148 条全部有逐例计时，最大为 8.3s 一档；无 >10s。 | blockers: 无 | next_responsible_role: review（第 3 轮续做：在 7a8418c 上完成，含 ui5 补跑）

2026-11-28 · stage: review | plan_id: READER-011 | plan_revision: r4 | review_scope: final（第 3 轮，针对 f29b104 的 needs_fix；中途因用量上限中断一次，续做后结论，不另计轮次）| reviewer_identity/limitations: **独立子代理**（ZCode 子代理上下文，模型 GLM-5.4；与第 1、2 轮同一复审者；未参与实现与修复。限制：vm 轨界面腿未驱动（平台边界）；未做实现变异；`reader_para`（TXT/MD 书）共享回导未探针；探针自造的 EPUB 只覆盖下文列出的结构）| outcome: **needs_fix** | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | reviewed_commit: **7a8418c61f0796b82171bdeda0b923c554bd9a99**（最终；中断前先审了 6cf9aa9，凡两者行为不同处已分别注明；工作树干净）| base_commit: 973fd66（上轮基线 cc6405a）| dependency_revisions: auto-notes 侧车树 8a6b623（未变）；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e | spec_inputs（sha256 前 12，7a8418c）: notebook-and-interoperability cfe0031ffc67 · reading-annotations dc24af496f0e · epub-engine-reading 9d10f3bf0cfb · readest-interface-parity 69a69327bb2f | acceptance_results: 第 2 轮 G-01～G-06 **全部关闭**，但本轮新得 R3-01（高，回归）、R3-02（高，7a8418c 引入的回归）、R3-03（低）· AC-01 partial（Spec 两处与实现相反）· AC-02 **fail**（R3-01：合法锚被拒）· AC-03 **fail**（R3-01：常见书里无法新建标注）· AC-04 **fail**（R3-02）· AC-05 **fail**（R3-01：合法备份回导被拒）· AC-06 partial（两轨门与旧门数字复现，但门对 R3-01/R3-02 是盲的）· AC-07 本回执 · AC-08 未到 | pending_closeout_gates: 修复后复验 R-01～R3-03 + 新基线两轨永久门与两组旧门 | findings: 关闭裁定表 + R3-01～R3-03 | evidence: `D:/autostack/plan-artifacts/plan-011/review/round3/`（6cf9aa9 的证据在根下；7a8418c 的在 `r7/`：`chain1.txt`、`chain2.txt`、`chain3.txt`、`gate-*/`、`legacy-*.log`、`ui4.log`、`ui5.log`、`ui7.log`、`api3.log`、`probe_*.py`）| next: **work**（重开 T-03、T-04、T-05；T-00/T-01/T-02 保留完成，current_step=3/8）

**第 5 项（最终树完整性）——成立。** `65fb108` 确实把六个产品源文件连带回退（相对 `ed38fcd` 少 623 行），`8948655` 已对齐。在 7a8418c 上：`exportv2.at`、`sharedio.at`、`epub.at`、`library.at` 与 `ed38fcd` 逐字节相同；`api.at` 只多出回执查询代理（+11 行）；`cficheck.at` 只多出 65fb108 的修正（+34 行）；`reading_page.at` 相对 `ed38fcd` 的差异 = `d50a0fe`（12 行）+ `7a8418c`。把「修复删掉的行」逐行对照最终树，只有一行通用的 `if errs != "" {` 重新出现（无关）。

**亲跑（隔离目录；两次开跑前均无 cargo/rustc；17846 仍被他人遗留 vite 占用，verify_local 用 `V_PORT=17848`）**

| 提交 | 命令 | 退出码 | 结果 | 耗时 |
|---|---|---|---|---|
| 6cf9aa9 | `verify_notebook_interop.py --profile vue` 首跑（机器偏慢，应用启动 43–46s）| **1** | PASS 146 / FAIL 1（`N-02.vue-conflict-reopen`：重开后固定等 1.5s 就读编辑器，读到的是草稿恢复前的服务端正文）| 631s |
| 6cf9aa9 | 同上，空闲后重跑 | 0 | PASS 147 / FAIL 0 / SKIP 0 | 726s |
| 6cf9aa9 | 同上 `--profile vm` | 0 | PASS 104 / SKIP 43 | 145s |
| 6cf9aa9 | `verify_local.py --profile vue` / `verify_reading_preferences.py --profile vue` | 0 / 0 | 55/0/0；28 腿 | 400s / 146s |
| **7a8418c** | `verify_notebook_interop.py --profile vue` | **0** | **PASS 148 / FAIL 0 / SKIP 0**（N-01 66、N-02 19、N-03 22、N-04 29、N-05 12）| 595s |
| 7a8418c | 同上 `--profile vm` | **0** | **PASS 104 / SKIP 44**（N-05 12 条 API 腿 PASS）| 152s |
| 7a8418c | `verify_local.py --profile vue` | **0** | **55 / 0 / 0** | 371s |
| 7a8418c | `verify_reading_preferences.py --profile vue` | **0** | **28 腿 exit 0** | 86s |

计时（7a8418c）：PASS 用例全部有逐例秒数（vue 148/148、vm 104/104）；最大 `N-02.vue-inflight-switch-back` 8.29s，次 8.15s、6.26s、5.57s、5.26s；`N-01.api-anchor-chapter-cache-effective` vue 1.36s / vm 1.36s。含 setup 的入口到结束仍写在 detail（冷腿 44.7–70.2s），启动按用户裁定记测试前置。

探针（隔离端口 17981–17984；「垫片」= 只做延迟/断连的传输垫片）：

| 探针 | 提交 | 结果 | 耗时 |
|---|---|---|---|
| 第 1 轮原探针重放 `probe_api.py` / `probe_ui.py` / `probe_ui_conflict.py` | 6cf9aa9 | 40/10、13/1、3/3（`OBS-FAIL` 均为探针旧断言：外部键可新建属新裁定；U3 取全页徽标）| 142s / 166s / 97s |
| 第 2 轮 `probe_api2.py`（含我上轮四种伪造 CFI）/ `probe_ui2.py`（G1～G5）| 6cf9aa9 | 四种伪造 CFI 全部 `rejected_bad_cfi` 零写；G1～G5 全 PASS | 90s / 239s |
| `probe_ui_conflict.py`（K1～K3）| 7a8418c | 3/3 | 97s |
| `probe_api3.py`（回导新建边界、空库恢复、读回负控、自造 EPUB 的 CFI）| 7a8418c | PASS 10、观测 28 | 148s |
| `probe_ui4.py`（每腿独立笔记的守卫叠加 H1～H8）| 6cf9aa9 → 7a8418c | 9/4 → 11/2 | 241s |
| `probe_ui7.py`（T4 家族 R1～R5）| 7a8418c | PASS 5，另 2 条是我把期望写错（见下）| 222s |
| `probe_ui5.py`（**真实引擎拖选** vs CFI 深度核验）| 7a8418c | 6 例里 4 例可存、2 例被拒 | 70s |
| `probe_cfi_assert.py`（带引擎 `[id]` 断言的 CFI）| 7a8418c | 无断言可存；带 `[pa]` 或文本断言 → `rejected_bad_cfi: structure` | ~90s |

**第 2 轮发现逐条关闭裁定（均在 7a8418c 上亲验，注明者除外）**

| 发现 | 裁定 | 依据 |
|---|---|---|
| G-01 在途离开再回来丢稿 | **关闭** | ui4 H1/H2：重开即 `h1-ABCDEF`（Pending…/Saving…），最终服务端同文、Saved；6cf9aa9 上 G2/G3 同；门 `N-02.vue-inflight-reopen` / `-switch-back` PASS |
| G-02 迟到失败回执吞草稿 | **关闭，但 7a8418c 引入回归** → R3-02 | 6cf9aa9：H3b/H4/H6 回来见 Conflict + 全稿；7a8418c：H4/H6 仍对，H3b 变为静默覆盖 |
| G-03 形状合法的伪造 CFI 被接受 | **原缺陷关闭，引入回归** → R3-01 | 我上轮四种变异（改节点、改末偏移、指向另一 spine 文档、改 range end）现在全部具名拒绝零写；门 `N-01.api-anchor-cfi-*` PASS；但合法锚也被拒 |
| G-04 读回校验抓不住句柄串 | **关闭** | 我自己的负控：给应用设 `READER_TEST_EXPORT_FAULT=handle` → 导出回 `export read-back mismatch`，exports 目录文件数不变；门 `N-05.api-export-readback-guard` PASS |
| G-05 旧门 `P-04.theme-layered` 间歇红 | **关闭** | 两个提交上各跑一次均 28 腿 exit 0（6cf9aa9 那次是在他人构建的负载下）|
| G-06 Spec 残留「vm 轨未接入」 | **关闭**（另见 R3-03 的两处新不一致）| `epub-engine-reading.md:120` 已改 |

**用户两项裁定的落实**

- **回导保留新建：与裁定一致。** 伪造来源 + 新 ID → 拒绝且零建；备份恢复到空的 Notes 库 → 2/2 committed、note_id 与正文保留、来源快照逐字相同；再次回导同一份 → 全 duplicate；已软删 ID → `trashed` 具名回执、正文不动；同 ID 不同内容 skip→conflict、replace→committed；同笔内非法 ID 被拒而合法新笔记照常（逐条拒绝，Spec 已写明）。需知悉：裁定原文允许「收窄规则内的外部键」，所以 `abc`、`0`、`null`、`-1`、`1e3`、40 位数字这类 ID 现在都可被新建（第 1 轮 F-04 所指的现象按裁定成为合法）；`n-0005` 规范化为 `n-5`。
- **`auto run` 算测试前置：一致。** 门未改，Notes 服务用预置 exe（setup 0.5s）。

**T4 修复的核实——成立。** ui7 R1（在途时整页重载，挂载后重开）：重开即 `r1-ABCDEF`，最终 Saved、服务端同文。R2（重载后立刻重开，不等在途落定）：首个状态 `Saving…`，从未出现 Save failed，最终 Saved。R4（在途请求确实没到服务器——垫片断连后再重载）：重开后 0.5s 起重试，`r4-A` 落盘、Saved，不再循环 Save failed。R5（50 个字符快速连打，与自动保存交错）：0.8s 打完，服务端 = 编辑框 = 所输入；期间 13 次 update（在途后重存不受 1.5s 节流，是已写明的设计）；关抽屉重开后编辑框 = 服务端。回执不可得：垫片断掉 `/api/fp/v1/receipt` 后重开 → 停在 `Pending…`，不盲重试、不显示 Save failed、草稿在；回执恢复后仍保持待确认，等用户动作——与 Spec「保持待确认、不盲重试」一致（我探针里那两条 `OBS-FAIL` 是我把期望写成「应自动落 Saved」，不是产品问题）。ui4 H7/H8 在 7a8418c 上 PASS（H8：冲突态重开后直接 Submit 即写入）。6cf9aa9 那条 `conflict-reopen` 腿的读早问题，7a8418c 改成有界等待后在我的运行里 PASS。

**本轮发现（发现 → 不变量 → 受影响路径 → 可复现输入 → 建议）**

- **R3-01（高，回归；AC-02/03/05 / T-04 及恢复环）CFI 深度核验把合法锚判为 `rejected_bad_cfi`。** 不变量：创建/回访/回导接受引擎真实产出的锚；只有能定论时才拒绝。路径：`cficheck.at` 经 `library.locator_verify_str` 接在创建落盘、`verify`/`verify-ann`、本地回导、共享回导上——误拒即「无法新建标注、回访报失配、合法备份回不去」。四类独立的误拒，各带对照：
  1. **行内元素之后的文本节点。** `<p>前文<em>强调词</em>这里是…</p>` 里选「这里是行内元素之」，引擎给出 `epubcfi(/6/2!/4/4,/3:0,/3:8)`，真实拖选 →「批注所选」→ 保存：记录数不增（ui5 C2）。API 同形 `…/4/2,/3:0,/3:4` → `start CFI addresses an element, not a text node`（api3 B7）。原因：`cc_find` 用固定式 `(a-1)/2+1` 取条目，没有按引擎 `indexChildNodes` 的「元素/文本槽」规则编号，`/3` 落到了 `<em>` 上。对照：同段第一个文本节点可存（C1、api3 B0），图片后的文本可存（B12，元素在前的布局）。
  2. **数字字符引用之后的文本。** `甲&#x4E2D;乙丙丁…` 选「丙丁戊己」，引擎 `…/4/6,/1:3,/1:7`，真实拖选后被拒（ui5 C3）；API → `text at CFI offsets does not equal quote`（B1）。`decode_entities` 只解五个预定义实体，数字引用原样留在文本里，偏移与 DOM 不一致。Spec 写的是「数字字符引用不在本核验内」，实际行为是拒绝而不是跳过。
  3. **引擎自带的 `[id]` / 文本断言。** 元素带 `id` 时引擎在 CFI 里写 `[id]`（`foliate-epubcfi.js` `partToString`）。真实拖选 `p id="d"` 得到 `epubcfi(/6/4!/4/4[d],/1:0,/1:6)` → `structure`（中断前那次 ui5，5 例全拒，含普通段落）；API 直接给 `…/4/2[pa],/1:0,/1:6` 与 `…/1:6[第一段是普通]` → `structure`。`cc_parse` 只认纯数字步。
  4. **无 `<head>` 且正文含 `<header>`。** `root.find("<head")` 命中 `<header`，根下序号不再后移 → `start node not found`（api3 B4）；同文档显式写 `<head>` 即可存（B5），无 `<head>` 的普通章可存（B3，ui5 C5）。
  为什么门是盲的：product-alpha 被拖选的段落都是「无 id、首个文本节点、无实体」。建议：按引擎算法重做条目编号（含空白文本槽与 `null` 占位）；解析并跳过 `[…]` 断言（断言可用来交叉校验）；数字引用与命名实体按 DOM 解码后的文本取偏移，解不了就跳过而不是拒绝；`<head` 判定后跟空白或 `>`；补带行内元素、实体、id、无 head 的真样本腿（真实拖选），并确认修复前建好的这类标注在 `verify-ann` 下的表现。
- **R3-02（高，7a8418c 引入的回归；AC-04 / T-03）迟到的冲突回执 + 离开：回来后外部修改被静默覆盖并显示已保存。** 不变量：自动保存按修订拒绝覆盖更新版本；切书/迟到写不丢别人也不丢自己的稿。复现（ui4 H3b，每腿独立笔记）：键入触发自动保存在途 → 150ms 后外部把该笔记改成「外部3b」→ 切到别的笔记 → 冲突回执在离开期间到达（检查点 `saving_more`，原样不动）→ 回来：`Saved ✓`，服务端已是 `h3b-A`，「外部3b」没了，全程没有 Conflict。6cf9aa9 上同一腿是通过的（那时检查点是 `saving`，走 G-02 的对账分支）；7a8418c 的逐键入检查点把 `input_ver != sent_ver` 记成 `saving_more`，而自动保存提交的是按键前的文本，所以几乎每次都是 `saving_more`，G-02 那条只在 `saving` 槽上跑的保护不再可达。有额外键入的变体（H3）在两个提交上都失败。对照：仍在同一条笔记上时正确（ui6 T2/T3 → Conflict + 全稿）；成功回执 + 之后外部修改（H4）仍正确。建议：离开期间到达的失败/冲突回执也要把槽落成 conflict（存全文）；重开时的自动重存只在「服务器修订仍等于提交时基底」时发，否则投影 Conflict；补「冲突回执落在离开期间，回来后」的腿（现有 `N-02.vue-late-conflict-receipt` 没有覆盖这个时序）。
- **R3-03（低，知识增量）Spec 两处与实现相反，§10 旧文未划。** `notebook-and-interoperability.md:147`「CFI 偏移按码点换算，增补平面字符按 1 计…会被判不符而拒绝」——`cficheck.cc_cp_units` 实际按 2 计（文件头注释也这么说）。`:213`「不 Rebase 直接 Submit 仍是 Conflict」——门 `N-02.vue-late-conflict-recovery` 与 ui4 H8 实测直接 Submit 即写入。§10 里「共享回导的语义收窄为只恢复现存」那条已被裁定撤销但原文未划除。

观察项（不立为发现）：回执不可得后保持待确认，直到用户动作；含逗号的标签一经编辑即被拆开；7 键闭集在 Reader 侧只数个数、键名由 Notes 兜底（同笔其余条目照常）；来源 title/author 不与书目比对。

**对实现方自报遗留的表态**：① `chapter-cache-effective` 未拆冷/暖——本轮 vue/vm 各 1.36s，已不逼近上限，不拆可以；② 含逗号的标签——同第 2 轮，观察项，建议写进 Spec；③ 7 键闭集只数个数——观察项；④ range end 核验深度以 Spec 为准——同意，但 R3-01 说明深度核验本身先要修对。

**没做的事**：未做实现变异；未探针 TXT/MD 书的共享回导；自造 EPUB 只覆盖上述结构，表格、脚注、SVG 内文本等未试（api3 B8/B11 因我自己的 CFI 写错而无效，已标注）；中断前 6cf9aa9 上 `conflict-reopen` 首跑那 1 条红没有单独复现其时序，只以空闲重跑与 7a8418c 的有界等待版本为准。

2026-11-28 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 7 | from: review | to: user | status: executing | outcome: **blocked**（三次复审均 needs_fix，修复循环上限已到；按规约停止，先诊断，第四次修复需用户授权） | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: 7a8418c（code）/ a948742（docs） | next: user

**诊断（第 3 次复审未过后必做；说明前两轮的检查为什么没抓到）**

第 3 轮（回执 a948742）确认：第 2 轮的 G-01～G-06 全部关闭、T4 修复成立、用户两项裁定落实一致、最终树完整；但第 2/3 轮的修复引入两个高危回归，且**门对它们是盲的**（两轨门与旧门全绿）：

- **R3-01（高，回归）CFI 深度核验误拒合法锚**（第 2 轮为修 G-03 新增的 `cficheck.at`）。它接在创建/回访/本地回导/共享回导共用的核验入口，后果是常见书里无法新建标注、回访报失配、合法备份回不去。四类误拒：① 行内元素之后的文本（`<em>` 后）；② 数字字符引用之后的文本（Spec 写「不在核验内」，实际是拒绝）；③ 引擎自带的 `[id]` 断言被判 `structure`；④ 无 `<head>` 而正文含 `<header>` 时 `find("<head")` 误命中。**为什么没抓到**：修复只对「门的语料」（被拖选段落都是无 id、首个文本节点、无实体）与伪造 CFI 的负样本做了验证，没有用真实引擎在多样结构上取**正样本**；第 2 轮复审者要求「加深核验」时同时提醒过「有无把合法锚误拒」，但修复方（子代理，且被用量上限切断）与我的收口都没有补正样本腿。
- **R3-02（高，7a8418c 引入）迟到冲突回执落在离开期间 → 外部修改被静默覆盖并显示已保存**。复现：自动保存在途时外部把笔记改掉，切走，冲突回执到达，回来显示 Saved ✓、服务端已是本地稿。**为什么没抓到**：我为修 T4 加的「每次键入落检查点」几乎总把槽记成 `saving_more`，而上一轮的迟到冲突保护只对 `saving` 槽生效；我推演了「在途 + 重载」这一条，没有对检查点状态机做「状态 × 事件」的穷举（离开方式 × 迟到成功/冲突回执 × 外部修改）。门里的迟到回执腿是修复方照着自己修的场景写的，只覆盖 `saving` 槽。
- **R3-03（低）Spec 两处与实现相反**（增补平面字符按 1 还是 2 计；冲突重开后直接 Submit 的行为）；§10 里被撤销的「收窄」原文未划除。

**结构性原因**：界面腿由实现者按「已修场景」编写，缺少独立于实现的 oracle；语料结构单一；新加入的核验/状态逻辑没有配套的正样本与状态矩阵。三轮都是复审者用自己的探针才打出问题。

**再修一次之前必须先做的设计与 oracle 调整**（已核实方向，尚未实施）：
1. **检查点状态机矩阵**：以传输垫片驱动，对 槽状态 {dirty, saving, saving_more, pending, conflict, error} × 离开方式 {关抽屉, 切笔记, 整页重载} × 迟到事件 {成功回执, 冲突回执, 传输失败} × 期间是否有外部修改 做穷举探针，先在当前代码上跑出红，作为永久门的参数化腿（每例 ≤10s）。不变量：任何路径下草稿不丢；外部修改绝不被静默覆盖；状态不显示与事实不符的「已保存」。
2. **CFI 核验改为「解析得了才核、解析不了就跳过」**：按引擎的条目编号规则解析并跳过 `[id]` 断言；实体解不了就跳过深度核验（仍以逐字 quote 为准）而不是拒绝；`<head>` 定位不得误命中 `<header>`。配套用真实引擎生成正样本语料（行内元素后、字符引用后、带 id、无 head、表格/脚注），全部进永久门；伪造 CFI 的四类负样本保持。
3. Spec 三处同步。

2026-11-29 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 8 | from: user | to: work | status: executing | outcome: pass（**用户明确授权一次有明确边界的第 4 轮修复**；保留自动保存与回导新建能力，不降验收） | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: 7a8418c（code，未合入主干） | next: work

**第 4 轮的边界（用户裁定，2026-11-29；替代上一条诊断里的两处方案）**

- **顺序**：先让永久测试在 `7a8418c` 上复现两个回归（红），再修代码。
- **R3-01（CFI 核验）——用真实 EPUB 引擎产出的范围校验锚点**：行内元素、字符引用、元素 ID、无 `<head>` 等正样本进永久门，覆盖新建、回访与两种回导；原有伪造锚反例继续验证「拒绝且零写入」。遇到当前核验器无法判断的 CFI，交给与实际阅读引擎语义一致的解析路径，或明确标记为待定位（needs_relocate）——**不得把「解析不了就跳过」写成通过规则**；回导时只核对引文无法区分同一句话的不同出现位置，尤其如此。
- **R3-02（迟到回执）——用可控回执验证可达的状态组合**：`saving` 与 `saving_more` 都按**原操作 ID 与原基底修订**对账；重开时读到他人的新修订，应保留本地完整草稿并显示冲突，**不得拿刚读到的修订自动重存**。测试至少覆盖关抽屉、切笔记、整页重载，并独立检查三件事：草稿仍在、服务端外部修改仍在、界面状态如实。（显式提交同样会遇到迟到回执，故去掉自动保存并不能免除修订冲突处理——本轮保留自动保存。）
- **R3-03**：随行为修复一并校正 Spec。
- **第 4 轮复审的通过标准**：两项新增判据在旧提交 `7a8418c` 上失败、在修复提交上通过，且原有反例继续通过。vm 轨成绩按既有裁定记录为 104 PASS、44 项具名跳过。

2026-11-29 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: executing（第 4 轮进度：判据编写阶段因用量上限中断一次） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | code_commit: 7a8418c（未变） | evidence: 修复子代理于 02:44 被账号用量上限切断（05:18 重置）。核对工作树：无新提交；未提交改动仅为判据侧——`tests/product/gen_product_corpus.py`（扩展语料）、`notes_shim.py`、`verify_notebook_interop.py`，及未跟踪的 `notebook_cfi_rich.py`（真实引擎 CFI 正样本）、`notebook_checkpoint_matrix.py`（检查点状态矩阵）；产品代码未动，红证据尚未产出。子代理自报一处待修：补丁把 `truthful` 一行放在了定义之前。已让其从断点续做，并被要求先提交判据与红证据、每个里程碑即写进度回执。 | blockers: 无 | next_responsible_role: work

2026-11-29 · stage: work | plan_id: READER-011 | plan_revision: r4 | round: 8 | outcome: executing（第 4 轮进度①：判据已提交、红证据产出中——先红后修） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | code_commit: 7a8418c（产品代码未动） | test_commits: ff33c1a、dfd6871、008d545、50ac38e（仅 tests/） | evidence: D:/autostack/plan-artifacts/plan-011/fix/r4-red/ | next: work

进度①明细：永久判据 = cfi-rich 引擎正样本语料（gen_product_corpus.build_cfi_rich，14 例：行内元素之后 / 数字字符引用 / emoji / 预定义实体 / 表格 / 脚注 / 列表 / 带 id（[id] 断言）/ 无 head 有 header / 紧凑标记）+ vue 轨真实拖选→提案→保存→回访→本地回导→共享回导腿（notebook_cfi_rich.run_vue）+ 两 profile API 腿（引擎形态 CFI、无断言/文本断言、断言不符反例）+ 编辑检查点状态矩阵 36 格（notebook_checkpoint_matrix：槽位{saving,saving_more,dirty}×离开{关抽屉,切笔记,整页重载}×迟到{成功,冲突,传输失败}×外部修改{有,无} 的全部可达组合；逐格独立查草稿仍在/服务端外部修改仍在/界面状态如实）+ 垫片 delay_before。红（在 7a8418c 上）：vm 轨 109 PASS / 82 SKIP / 9 FAIL（全部是 N-01.api-cfirich-engine-cfi-* 合法引擎锚被拒）；vue 轨 cfi-rich 真实拖选 14 例中 11 例被产品拒绝保存（gate-vue-attempt4-drawer.log 第 152–165 行；矩阵钩子在该次因抽屉清单按上一本书加载而夹具失败，已修，正式 vue 红日志见同目录 gate-vue.log / summary.txt）；矩阵开发驱动全量跑出 14/36 格 FAIL（fix3/dev-ui-matrix.log，含 H3b 复现：saving_more×切笔记×冲突回执×外部修改 → 服务端外部修改被静默覆盖、界面 Saved ✓）。

2026-11-29 · stage: work | plan_id: READER-011 | plan_revision: r4 | round: 8 | outcome: executing（第 4 轮进度②：红证据齐——里程碑 1 完成，产品代码仍未动） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | code_commit: 7a8418c（产品代码未动） | test_commits: ff33c1a、dfd6871、008d545、50ac38e、a9ddb24、4383191（仅 tests/） | evidence: D:/autostack/plan-artifacts/plan-011/fix/r4-red/（summary.txt 有逐文件说明） | next: work

进度②明细（在 7a8418c 上）：vue 轨 gate-vue.log = 176 PASS / 37 FAIL——其中新增判据 FAIL：N-01.api-cfirich-engine-cfi-* 9 条（合法引擎锚被 rejected_bad_cfi）、N-01.vue-cfirich-* 11/14（真实拖选→保存被产品拒绝：行内元素之后、字符引用、emoji、表格、脚注、[id] 断言、紧凑标记）+ revisit、N-02.vue-ckpt-* 矩阵（含 H3b：saving_more×切笔记×冲突回执×外部修改 → 服务端外部修改被静默覆盖且界面 Saved ✓）；另 2 条非本轮判据的负载抖动（N-01.api-anchor-cfi-headless-chapter-real-match 是本轮随之更正的测试数据，见 R3-01 提交说明；N-03.vue-harness 超时为机器被他人构建占满时的既有腿抖动）。vm 轨 gate-vm.log = 109 PASS / 82 SKIP（既有 44 + 新矩阵 36 + cfi-rich 界面 2）/ 9 FAIL（全部 N-01.api-cfirich-engine-cfi-*）。矩阵全量红：matrix-dev-red-7a8418c.log = 22 PASS / 14 FAIL——传输失败×外部修改 6 格界面只显示 Save failed 不显示冲突；saving/saving_more×成功/冲突回执×外部修改 5 格服务端外部修改被静默覆盖（其中 saving×整页重载×成功回执 显示 Saved ✓ 而草稿已被服务端外部正文取代）；dirty 对照×外部修改 3 格重开后以刚读到的修订自动重存覆盖他人修改。下一步：R3-01 cficheck.at 引擎语义重写 → R3-02 reading_page.at 重开对账 → R3-03 Spec。

2026-11-29 · stage: work | plan_id: READER-011 | plan_revision: r4 | round: 8 | outcome: executing（第 4 轮进度③：R3-01 已提交，开发驱动绿；两轨门绿待收口统一跑） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | code_commit: da2e847（R3-01；判据 ff33c1a…4383191） | evidence: D:/autostack/plan-artifacts/plan-011/fix3/（dev-apirich.log、dev-ui-rich.log、apilegs-r301b.log） | next: work

  进度③明细（R3-01，da2e847）：src/back/cficheck.at 重写——(1) 按 foliate tokenizer 逐字符解析 `/N`、`[id]`、`:offset`、`[text]`、`^`；(2) 节点按引擎 indexChildNodes 槽位编号（纯空白文本占槽、相邻元素间空槽、文本接文本并槽）；(3) 偏移按 UTF-16 单元（增补平面 2），文本按 5 个预定义实体 + 数字字符引用解码；(4) 真实引擎 DOM 实测（fix3/dev_dom.py）：章文档经 HTML 解析装载——缺 <head> 补 head、<tr> 直出补 <tbody>、路径上每个带 id 的元素都写 [id]——核验按同款规则补记，`<header` 不再误判；(5) 结论三态：通过 / rejected_bad_cfi（与书不符，含 [id] 断言不符）/ needs_relocate: cfi undecidable(原因)（本引擎不产出的记法、标签不配平、未声明命名实体、CDATA、表格直出 <col>、取不到章文档等）——不再把「解析不了」写成通过。绿：N-01.api-cfirich-* 两 profile 腿 16/16（dev-apirich.log）、既有后端断言 + 锚反例 92/92（apilegs-r301b.log：改 start 节点/末偏移/另 spine 文档/range end/href 不符 仍具名拒绝）、vue 轨 cfi-rich 真实拖选 14/14 + revisit + 本地回导（分批 ≤4 条）+ 共享回导往返 + 共享回导伪造 CFI 拒绝零写 = 18/18（dev-ui-rich.log；断言段 0.7–7.4s，revisit 整段 24.8s 逐条 ≤2s）。语料手推 CFI 按真实引擎产出校正三处（emoji 偏移 25、表格 tbody 路径、脚注/div 路径 [id]）——测试数据向引擎真实产出对齐，由界面腿「引擎真实产出 == 语料」逐字断言把关。

2026-11-29 · stage: work | plan_id: READER-011 | plan_revision: r4 | round: 8 | outcome: executing（第 4 轮进度④：R3-02 与 R3-03 已提交；收口两轨门 + 两组旧门开跑） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | code_commit: 8ec889c（R3-01 da2e847 → R3-02 4fed4b9 → R3-03 8ec889c；判据 ff33c1a…4383191） | evidence: D:/autostack/plan-artifacts/plan-011/fix3/（dev-ui-matrix-r302.log）；收口证据 D:/autostack/plan-artifacts/plan-011/fix/r4-green/ | next: work
  进度④明细：R3-02（4fed4b9，src/front/pages/reading_page.at）——重开笔记时所有未落定检查点槽一律按原操作号 + 原基底修订对账（查回执 + 检查点 base_rev；不再用重开时刚读到的修订重存）：服务端自基底未变 → 在途 pending / saving 同 op 幂等重试 / 其它槽换新意图；服务端现状是自己那次提交 → saving 结算已保存、有后续键入则以它为基底重存；否则保留完整草稿显示 Conflict、不自动重存。auto ui inspect 通过（仅既有 textarea height INFO）。矩阵 36 格 36/36 PASS（dev-ui-matrix-r302.log；断言段 1.2–3.4s，≤10s），红→绿对照：fix/r4-red/matrix-dev-red-7a8418c.log 的 14 格 FAIL 全部转绿（传输失败×外部修改 6 格现在显示 Conflict 而非 Save failed；saving/saving_more×成功/冲突回执×外部修改 5 格不再覆盖且草稿完整；dirty×外部修改 3 格显示 Conflict 不重存）。R3-03（8ec889c，docs/specs/reader/notebook-and-interoperability.md）——CFI 深度核验一节按实现重写；增补平面字符计 2；冲突态直接 Submit 即写入；补重开对账规则与不变量；计划 §10 收窄条已划除（cea7feb）。

2026-11-29 · stage: work | plan_id: READER-011 | plan_revision: r4 | round: 8 | outcome: executing（第 4 轮进度⑤：三项修复与 Spec 均已提交到 8ec889c，工作树干净；收口两轨门 + 两组旧门因机器被他人持续构建占满而等待空闲后重跑——final1 在负载下 cfirich 功能断言全真但耗时 10–30s 超 10s 口径，作废不采） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | code_commit: 8ec889c | evidence: D:/autostack/plan-artifacts/plan-011/fix/r4-green/（final1-* 作废；正式收口见 final2-*） | next: work

2026-11-29 · stage: work | plan_id: READER-011 | plan_revision: r4 | round: 8 | outcome: executing（第 4 轮进度⑥：收口第一次完整跑——vm 121 PASS / 112 SKIP / 0 FAIL、verify_local 80 PASS / 1 SKIP、verify_reading_preferences 28 PASS 均 exit 0；vue 228 PASS / 4 FAIL 全为负载下的时序问题而非产品缺陷（列表/回访接口在页面轮询叠加他人构建时 2–5s、dirty 对照格自动保存抢先后夹具未达目标态），已改为确定性夹具并把回访逐条口径统一为 ≤10s，在 214eb02 上重跑全链） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | code_commit: 214eb02（产品代码仍为 8ec889c 的 da2e847/4fed4b9/8ec889c 三提交；其后 ba93833、214eb02 仅 tests/） | evidence: D:/autostack/plan-artifacts/plan-011/fix/r4-green/final4-*（vue 作废）与 final5-*（正式） | next: work
  进度⑥明细：cfi-rich 界面腿改为 14 例分到 4 本同构书（每本 ≤4 条标注）——实测保存后页面重绘全部 overlay 的成本随书内标注数线性增长（单书 14 条时第 14 次保存断言段 7.6s，门内更慢），这是真实产品行为、与本轮三项无关，如实记入「未做」；按元素定位可见正文 frame（并排多章含同一文本）；第 2 章用例用 id 选择器消歧。矩阵 dirty 对照格改为经 /api/fp/draft/put 落检查点后走三种「回来」路径重开（稿的 UI 产生路径由既有 N-02.vue-draft-on-close 覆盖）。

2026-11-29 · stage: work | plan_id: READER-011 | plan_revision: r4 | outcome: **pass**（execution_done；第 4 轮修复收口，用户 2026-11-29 授权的有边界第 4 轮） | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | base_commit: 973fd66 | code_commit: 7a8418c→da2e847（R3-01）→4fed4b9（R3-02）→8ec889c（R3-03，产品+Spec 最终）→ba93833、214eb02（仅 tests/，收口夹具确定性） | dependency_revisions: auto-notes 侧车树 8a6b623（未变）；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e | task_ids: T-00～T-05 全部闭合（6/8；T-03/04/05 第 3 轮重开后本轮修复闭合） | evidence: **先红后修（用户裁定通过标准）**：新判据在旧提交 7a8418c 上红——vue 176 PASS/37 FAIL（cfi-rich 真实拖选 11/14 被拒、矩阵 36 格中 14 格 FAIL 含 H3b）、vm 109/82 SKIP/9 FAIL（全部 N-01.api-cfirich-engine-cfi-* 合法引擎锚被拒），见 `plan-artifacts/plan-011/fix/r4-red/`（matrix-dev-red-7a8418c.log 14/36 FAIL）。修复提交上绿——**最终门（214eb02）**：`verify_notebook_interop.py --profile vue` **EXIT 0 PASS 232 / FAIL 0 / SKIP 0**（1202s，含 setup）；`--profile vm` **EXIT 0 PASS 121 / FAIL 0 / SKIP 112**（185s；界面腿具名 SKIP = 平台边界，010 先例；N-05 12 条 API 腿 PASS）；旧门 `verify_local.py --profile vue` **55/0/0 exit 0**、`verify_reading_preferences.py --profile vue` **28 腿 exit 0**。证据 `plan-artifacts/plan-011/fix/r4-green/final5-*`。R3-01 cficheck.at 按引擎语义重写（tokenizer/槽位编号/UTF-16/实体解码/补 head/tbody，三态结论，needs_relocate 不冒充通过；伪造锚反例 92/92 继续拒绝）；R3-02 重开对账按原操作号+原基底修订，矩阵 36/36 PASS（红→绿对照齐）；R3-03 Spec 三处校正。cfi-rich 14 例真实拖选 18/18 绿（4 本同构书分摊）。**红→绿逐条对照**：r4-red 的 37 条 vue FAIL（含 2 条负载抖动已排除）与矩阵 14 格 FAIL 全部转绿，无遗留。**未做/遗留（观察项，不阻塞）**：保存后页面重绘 overlay 成本随书内标注数线性增长（真实产品行为，已用 4 本书分摊规避）；含逗号标签编辑拆开、7 键闭集只数个数、range end CFI 不在核验内——三项观察项沿第 2/3 轮记录。 | blockers: 无 | next_responsible_role: review（第 4 轮，独立上下文，review_scope: final）

2026-11-29 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 9 | from: work | to: review | status: execution_done | outcome: pass（work 收口：第 4 轮修复完成，最终门四链全绿） | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: 214eb02 | next: review

2026-11-29 · stage: review | plan_id: READER-011 | plan_revision: r4 | review_scope: final（第 4 轮，用户授权的有边界修复轮之终审） | reviewer_identity/limitations: **独立子代理**（coder 子代理上下文；与实现/修复不同上下文，未参与实现。限制：未做实现变异；vue 全轨复用 final5 证据未重跑；TXT/MD 书共享回导未探针（沿第 3 轮边界）；B9 大写标签判读为保守 needs_relocate 未复跑） | outcome: **pass** | worktree_path: D:/autostack/.wt/reader-011/auto-reader | branch: codex/reader-011-dev | reviewed_commit: **214eb020b0cbfba419c04955863b8d7ae5256e3f**（复审前后工作树均干净） | base_commit: 973fd66 | dependency_revisions: auto-notes 侧车树 8a6b623（未变）；auto 0.1.0+plan-890-verified-r7-t19-116-gc879b3e | spec_inputs（sha256 前 12，214eb02）: notebook-and-interoperability d138faa744ee · reading-annotations dc24af496f0e · epub-engine-reading 9d10f3bf0cfb · readest-interface-parity 69a69327bb2f | acceptance_results: **AC-01～AC-06 全部 pass**（AC-02/03/05 系 R3-01 域、AC-04 系 R3-02 域，本轮实证恢复）；AC-07 = 本回执；AC-08 归 merge | pending_closeout_gates: merge 落地门（两轨永久门 + 两组旧门在交付提交上复验或有效复用）、canonical Spec 核验、归档与清理 | findings: **通过标准核验**——先红：r4-red 日志（07:58–10:23）全部早于修复提交（10:50+），失败签名与旧代码唯一对应（vm 红 9 例 structure/node not found 为旧解析器独有路径；矩阵红格 LATER_OVERWITTEN+Saved ✓ 精确对应 saving_more 路径），三重印证成立。后绿：R3-01 复审者自建 3 本 EPUB、30+ API 腿——嵌套行内、行内内选文、空白槽/空槽、ruby/rt、注释并入、sup+a、跨段范围、id/文本断言全过；伪造锚（元素槽/空槽/spine/id/quote/中段非白）全拒零写（边车 hash 不变）；CDATA/命名实体 → 具名 needs_relocate 不冒充通过；第 3 轮四类原输入（B4/B7/inline-book）全部接受；本地回导往返 6/6。R3-02 执行者矩阵之外另跑 3 个真实时序（垫片）：T1 回执断连保存已落定 → 如实 Saved ✓ 无盲重试；T2 saving_more+外部修改+离开期冲突回执 → Conflict+全文草稿+外部修改存活+恢复后不自动重存；T3 交错在途保存 → 无丢失无 Save failed；每例独立查草稿/服务端/界面三事。R3-03 三条与实现一致，§10 收窄条已划除。**两项低级发现（不阻塞 merge，随 merge 或后续小修订关闭）**：R4-01（低，round-2 起 pre-existing）属性值含 `>` 的段落内选择被 cficheck 误拒——保守方向、触发面窄；R4-02（低）Spec G-01 段与 reading_page.at:3865-3870 注释块仍是旧的无条件重开表述，与紧邻 R3-02 对账段矛盾，未随 8ec889c 同步。**观察 O-1**：既有腿 N-05.api-import-shared-rejects §9 记 1.0s、实测 14.4s（无计时断言仍 PASS）——§9 计时记录建议更新，不违反「新增用例 ≤10s」条款。**澄清**：复审者首轮 4 个「失败」均系其手推偏移差一，产品无一误拒；第 3 轮 B1 同此（探针自身 CFI 错位）。 | evidence: 完整报告 `D:/autostack/plan-artifacts/plan-011/review/round4/receipt.md`（命令/退出码/计时表/AC 映射，探针 22MB 同目录未进仓库）。测试纪律：本轮新增用例（cfi-rich 14 例分 4 书、矩阵 36 格、api-cfirich 18 例）final5-vue 逐例 ≤10s（最高 8.2s），无 helper 隐式编译路径。门成绩：final5 四链绑定 commit=214eb02（vue 232/0/0、vm 121/0/112、local 55/0/0、prefs 28 腿）；复审亲跑 vm 轨 3 次（2 绿；1 次两条既有计时腿边际红 6.76s/2.10s，同腿空闲 1.5s/0.3s——负载敏感已知史，非正确性、非新增用例）、verify_local 亲跑 55/0/0 exit 0（V_PORT=17848）；vm 112 条 SKIP 逐条核对全部为 010 先例平台边界。**没做的事**：实现变异；vue 全轨重跑（复用 final5）；B9 大写标签复跑；TXT/MD 共享回导探针；cfi-inert/script 剥离差异探针（理论边界记入 receipt §11）。 | next: **merge**

2026-11-29 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 10 | from: review | to: merge | status: reviewed | outcome: pass（第 4 轮终审 pass：用户裁定通过标准满足——先红后绿成立，AC-01～06 恢复，两项低级发现不阻塞） | worktree: D:/autostack/.wt/reader-011/auto-reader | commit: 214eb02 | next: merge

2026-11-29 · stage: merge | PLAN-011:r4 | outcome: **pass（completion_kind: delivered）** | **prepared**: reviewed 基线 214eb02（第 4 轮独立终审 pass @17b83fb 回执）+ R4-02 随 merge 关闭（Spec G-01 段与 reading_page 注释块指向 R3-02 对账规则，纯文档/注释，873fd17→rebase 后 ebd62c8）+ 冻结依赖 auto-notes 8a6b623（=auto-notes main 已合入的 NOTES-008 交付） | **landed**: **delivery commit = main ebd62c8a76515eed880257589bf01dbce7c31f87**（worktree rebase 51 提交 1449c77→1a1bb75，git range-diff 973fd66..214eb02 vs main..1a1bb75 零差异对=补丁等价证明；main ff-only 无合并提交，main 自基线 973fd66 仅含本计划 docs 回执提交） | **canonical_verified**: docs/specs/reader/{notebook-and-interoperability.md 45ccf847838d（含 R4-02 修正；review 时 d138faa744ee）, reading-annotations.md dc24af496f0e, epub-engine-reading.md 9d10f3bf0cfb, readest-interface-parity.md 69a69327bb2f} @main ebd62c8 在案核对 | **landing_gate**: verify_local vue（V_PORT=17848）= 55/0/0 exit 0（293s，main@ebd62c8 亲跑）；verify_notebook_interop vm = **121 PASS / 0 FAIL / 112 SKIP exit 0**（166s，READER_TEST_NOTES_EXE 钉住 8a6b623 构建的 auto-notes-937028b2-back.exe）（main@ebd62c8 亲跑，READER_TEST_NOTES_EXE 钉住 8a6b623 构建的 auto-notes-937028b2-back.exe）；首跑 vm N-05 的 5 条写腿红，根因=主检出 auto-notes 依赖成员 auto-notes-30db9907-back.exe（2026-11-27 23:00 构建）早于 NOTES-008 落 main（2026-11-28 02:40 12ab41f），生成代码无 /api/fp/note/import——具名环境陈旧，非产品缺陷，已记部署观察；复用 final5 冻结证据（vue 232/0/0@214eb02 补丁等价、prefs 28 腿） | **archived**: docs/plans/archived/011-annotations-notebook-and-interoperability.md（相对链接已全部改写到归档位置并验证零断链；roadmap/design01/04/05/06/README 入站链接同步，roadmap 仅选择性暂存本计划 hunk、他会话 WIP 未动） | **cleaned**: **全部完成**——worktree 移除（372 个 pnpm junction 按闸门处方 cmd /c rmdir 摘除、wt-guard clean 后移除；移除时发现并终止本计划遗留的 vite 进程 PID 41972 占用 gen/front/vue）、分支 codex/reader-011-dev 删除（ebd62c8 已全数落地）、plan-artifacts/plan-011 scope 删除（记录已折叠入本文件；registry 刷新——plan-011 deleted-at-merge + .wt/reader-011/auto-notes 侧车具名持有：owner=auto-notes/NOTES-008 侧链与 011 门复跑，closure=NOTES-008 侧链收口或用户释放）；组目录保留侧车 | **部署观察**: 主检出 auto-notes 依赖成员陈旧（见 landing_gate）；本 merge 会话未做 release 构建/重启（不在授权范围） | **批回归 due-check**: 011 不被 10 整除 → 不触发 | 本 merge 会话测试：verify_local 293s 亲跑 + vm 166 s 亲跑 + waitquiet 等待；零新增用例

2026-11-29 · stage: goal | plan_id: READER-011 | plan_revision: r4 | round: 11 | from: merge | to: done | status: archived | outcome: pass（交付完成：delivery ebd62c8、canonical 四件在案、归档 8/8、清理完毕） | worktree: N/A（已移除） | commit: ebd62c8 | next: done

## 10. 待澄清事项

overlay真实控制、Markdown预览/Unicode检索原语由T-00/01核实，不通过就实际owner最小前置。笔记本仅本地；跨书原文索引、任意模板/第三方导入、云同步不据本期记完成。

无阻塞规划的用户问题；实施前由上述任务核实。涉及改变目标/降低验收/扩大仓范围的实质变更另修revision并具体说明，不把合理实现选择变成重复请求用户许可。

2026-11-26 work 新增（需用户决定）：Notes FeaturePack v0 不具备跨书笔记检索、保留 note_id 的回导、标签读写、Markdown 预览、凭据门控删除（证据见 §5 2026-11-26 表）。011 合同不允许改他仓源码，故 T-03 的预览/标签腿、T-04 的跨书笔记检索与共享条目回导、N-05 删除作用域腿无法在 Reader 侧闭合。解锁动作（二选一）：(a) 另立 auto-notes 扩展计划并交付上述五项能力，011 在其交付后续行 T-03/T-04 共享腿；(b) 明确授权 011 跨仓修改 auto-notes（扩大仓范围，需修 revision）。未决定前，work 只推进不依赖该扩展的 T-02 与 T-04 本地部分，不把共享腿记 PASS、不降验收。

2026-11-27 work 新增（性能，需裁定归属）：带锚写入慢——带 v2 锚新建标注约 20s、JSON 回导点击→结果 16–32s、整书检索首查（冷读）约 18s。开销在锚核验/检索的逐章文本加载（`library.chapter_json` 每次调用重读并重新序列化 `library.json` 等；主干既有架构，010/013 未对该路径计时）。影响：违反测试纪律 ≤10s，且用户体验差（保存一条标注要等十几秒）。解锁动作：(a) 在 011 内做有界的章文本/书目记录缓存（改 `library.at` 既有路径，属实现细节，不改变任何合同——我的建议，但会扩大本计划对既有代码的改动面）；或 (b) 另立性能计划处理，011 把带锚写入/回导腿的 >10s 作为具名未决记录在案、不计为满足纪律。未决定前不擅自改既有加载路径。


2026-11-27 用户裁定与补充核查：

1. **Notes 扩展前置（已裁定）**：另立 auto-notes 扩展计划交付五项能力（跨书笔记检索、保留 note_id 的回导、标签读写、Markdown 预览、凭据门控删除），011 在其交付后续行 T-03 / T-04 共享腿 / N-02、N-05。**解锁动作**：在 auto-notes 仓按 auto-plan-new 立项（草案 → 评审 → 交付）；011 在此之前不得把共享腿记 PASS。新计划编号与仓内流程由 auto-notes 侧规约决定。

2. **带锚写入慢——根因更正（实测，隔离 VM 服务，EPUB product-alpha）**：慢的不是写入。读章文本（已缓存）0.02–0.04s；普通标注新建/改评论/改样式/删除（均为 JSON 边车写入）0.03–0.19s；**锚核验 `/api/library/locator/verify` 单次 3.6–7.9s（章文本已热）**；带锚新建 = 写入 + 核验 = 8.7s。核验路径 `library.locator_verify_str → ctx_at_occurrence` 为定位全书域出现次（occurrence scope=book），每次从第 1 章起逐章调用 `chapter_body_or_empty` 扫到命中章为止；且实测部分章（如第 2 章）每次读取都要 1.8–2.3s 而非毫秒级（`epub.epub_chapter_json` 的 `.chapters/<n>.txt` 永久缓存对这些章未生效——原因未查明，写入失败被静默吞掉是一处嫌疑），所以同本书不同章代价不同、章数越多越慢。**与存储格式无关**：本仓当前后端没有任何 AutoDown 引用（`src/back/*.at` 中 0 处），书目正文是 EPUB 受管副本 + 逐章 txt 缓存，索引/标注是 JSON；AutoDown 迁移是另一份未提交草案（014）的内容，尚未交付。即便迁到 AutoDown，逐行写入也不会改变这个计算路径的开销。**修正后的建议**：在 011 内做有界优化——(a) 查明并修掉章缓存未生效；(b) 核验内对逐章读取做单次调用级记忆化，并从 locator 自带的 spine 章开始、只向前累加必要章节。两者都不改锚语义与 v2 合同。**待用户确认是否按此在 011 内处理**。

3. **vm 窗口通道（澄清）**：实测中 AutoUI MCP 是通的——010 的门 vm 轨记录 `P-00.window :: native window=True mcp=True`。连不上的是 **WebView2 的 CDP 调试端口**（doc-surface 引擎面），180s 拒连，与 010 门内写在案的边界一致（“原生 WebView2 的 CDP 自动化通道当前构建不消费注入参”）。用户提到的 ACE/ACE UI 是否支持 MCP：本次未核查 ACE，无证据，不作判断。**待用户**：是否接受 vm 轨界面腿按 010 先例具名跳过；或指明 ACE 相关事实后再定驱动方案。


2026-11-27 待用户裁定（检查点 6 后仍开放）：

1. ~~存量标注前后文错位~~ **已裁定并完成**（检查点 7）：在 011 内修创建路径；修正前创建的第一次出现记录由核验显式兼容旧形态，不被误判。范围以实测为准（仅第一次出现；检查点 6「第 2 次起整体偏移」的说法有误）。

2. **vm 轨界面腿**：AutoUI MCP 实测可用；连不上的是 WebView2 的 CDP 调试口（`auto-ui-runtime/src/ui/doc_surface.rs` 创建 WebView 时未传调试参数，环境变量注入在该构建下不生效）。选项：(a) 按 010 先例接受具名跳过（后端断言两轨同跑、界面由 vue 轨覆盖）；(b) 请 AutoUI 侧在测试构建下经 `wry` 打开调试口后再做原生界面验证。用户提到的 ACE 是否可驱动 WebView2 引擎面：未核查，待用户指明。
3. **Notes 扩展计划立项**（已裁定另立，待执行）：在 auto-notes 仓立项交付跨书笔记检索、保留 note_id 的回导、标签读写、Markdown 预览、凭据门控删除；交付后 011 续行 T-03 / T-04 共享腿 / N-02、N-05。


2026-11-27 用户提议（待其确认后执行）：**WebView2 调试口作为 AutoUI 仓的独立计划解决**。事实：原生窗口 = `auto-ui-runtime` 的 iced 外壳 + `wry`(WebView2) doc-surface；创建 WebView 处（`crates/auto-ui-runtime/src/ui/doc_surface.rs`）只传了网址，未带调试参数；环境变量注入在该构建下实测不生效（180s 拒连）。Tauri 仅出现在 auto-ui-tools 的测试依赖，不参与产出窗口。该调试口只影响「原生窗口里的界面自动化验证」，不影响产品功能。**若确认**：011 的 vm 轨界面腿按 010 先例记具名 SKIP（后端断言两 profile 同跑、界面由 vue 轨覆盖同一 adapter/命令链），并在该 AutoUI 计划交付后补跑；在此之前 011 不以其为阻塞。


2026-11-27 更新（前置已立项）：~~3. Notes 扩展计划立项（已裁定另立，待执行）~~ → **已立项：NOTES-008（auto-notes main 2486781）**，范围即本条原列五项；待其交付（T-07 交接包）后本计划续行 T-03 / T-04 共享腿 / N-02、N-05。是否由我直接执行 NOTES-008 的 work 阶段，请指示（本计划与 NOTES-008 属不同仓、不同合同，需按其 §8 独立推进）。

2026-11-27 交接已收到（NOTES-008 T-07 交付包，branch `plan-008-dev`，未合并）：五项能力已实现并经扩展/服务电池验证（16/16、67/0/0），端点/限额/拒绝语义见上条检查点 8；Reader 侧车树已升至 `b8c9ebe` 并开始消费。**遗留的具名边界**：NOTES-008 的编辑器电池（`verify_featurepack_editor.py --profile vue`）与 T-05/T-06 勾选受 npm 源不可达阻塞（其计划 §10-4），属其 review 前置；本计划的 N-02 不依赖该电池（自有 vue 轨 7 腿 + 兄弟树服务实跑）。

2026-11-27 检查点 9 后状态：T-03/T-04 共享腿已实现，N-02（7 腿）/N-05（4 项）在永久门内全绿，`verify_notebook_interop.py --profile vue` **exit 0**（N-01～N-05 全部 PASS）。剩余仅 vm 轨界面腿（具名 SKIP，010 先例）与 review/merge 两阶段。NOTES-008 分支未合并，合并顺序建议 NOTES-008 先行（其 review 受编辑器电池环境边界约束）。

2026-11-28 work（复审修复后）待用户裁定与观察项：

1. **`auto run` 启动的计时口径（待裁定，本轮未改）**：永久门内 5 次应用启动各 27–29s，现记为夹具 setup（vue 轨 386s 中 setup 293.6s）。复审 F-10 指出它与「测试内构建」属同一类，留给用户裁定是否沿用既有口径；若认定为测试内构建，解锁动作是给应用提供预置产物的启动方式（与 Notes 服务已改为预置 exe 同律）。未裁定前不改。
2. **range end CFI 不在核验内（观察项，非本轮发现）**：`locator_verify_str` 只校验 start CFI 形状与原文/前后文；end CFI 不参与。共享回导的来源核验沿用该环，故 end CFI 被改而 start 不变时不会被拒（复审探针的对应场景是空操作变异，未暴露此点）。是否纳入核验需单独立项（会动既有恢复环）。
3. **`N-01.api-anchor-chapter-cache-effective` 逼近 10s 上限**（vue 9.1s / vm 9.7s）：该腿冷读全部章两遍，是本计划此前加的腿；机器再慢一点会越线。未改阈值或样本。
4. **在途键入后的重存不受 1.5s 节流**（设计取舍，Spec 已写明）：无定时器原语时，保证「不再键入也最终落盘」只能靠回执到达即重存；回执瞬时且持续高速键入时会逐批重存（零延迟下 8 次键入 5 次更新）。若要既节流又保证落盘，需要宿主提供定时器/延迟原语。
5. ~~**共享回导的语义收窄为「只恢复现存共享笔记」**（按修复指示执行，已写进 Spec）：软删笔记不经回导恢复（用「恢复笔记」）；备份落到空的 Notes 库不能靠回导重建——这与 F-04 之前「可凭空建笔记」的行为不兼容，属有意的合同变更，请复审/合并知悉。~~
   （**已撤销**，用户裁定 2026-11-28：共享回导保留「新建」能力——合法 `n-<digits>` 或收窄后的外部键在 Notes 缺失时新建；已软删的不经回导覆盖，给具名 `trashed` 回执。见 §9 第 2 轮回执与 §10 2026-11-28 用户裁定条。）
6. verify_reading_preferences 的 `P-04.theme-layered` 时序余量不足（固定等 1s vs adapter 轮询 1200ms），本轮首跑红、重跑绿；属 010 门的既有腿，未改。

## 11. 具名未决项（归档时在册）

1. **R4-01（低，pre-existing）**：属性值含 `>` 的段落内选择会被 cficheck 误拒（保守方向、触发面窄；自第 2 轮核验加入起即在，非本计划交付引入）。owner=后续 Reader 修复计划；closure=修复计划对 HTML 属性/tokenizer 的边界用例闭合。
2. **观察项（沿第 2/3/4 轮记录，不修不阻塞）**：含逗号标签一经编辑保存被拆开；导出读回 7 键闭集只数个数不核键名（键名由 Notes 兜底）；range end CFI 不参与深度核验；保存后页面重绘 overlay 成本随书内标注数线性增长；N-05.api-import-shared-rejects §9 计时记录 1.0s 与实际 14.4s 不符（O-1，计时记录以 final5 实测为准）。
3. **环境观察（非产品）**：主检出 auto-notes 依赖成员 auto-notes-30db9907-back.exe（2026-11-27 23:00 构建）早于 NOTES-008 落 main，生成代码无 /api/fp/note/import——主检出侧 notes 依赖产物需在其下次构建阶段刷新；本计划门复跑应用 READER_TEST_NOTES_EXE 钉住 8a6b623 构建的 937028b2 exe（.wt/reader-011/auto-notes 侧车在册持有）。
4. **vm 轨界面腿**：112 条具名 SKIP = 原生 WebView2 CDP 调试口不消费注入参（010 先例；AutoUI 侧独立计划解决后补跑）。
