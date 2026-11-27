---
plan_id: READER-011
status: execution_done
feature_name: 精确标注、笔记本与本地互操作
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-28
plan_revision: 4
current_step: 6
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

把已有批注抽屉升级为Readest式精确标注工具与本地笔记本，补行内样式、筛选检索、可恢复的笔记编辑及结构化导入导出。只交付本地能力，不用同步入口代替同步实现。 当前drafting/r4、0/8；**本轮只规划，不实施**。本期是[Readest里程碑路线](../roadmap-v0.6.md)中的一个工作包，不单独宣称大多数能力/界面已覆盖。

## 1. 目标

真实范围上渲染三类标注样式/五个预设色及受控自定义色；旧本地annotation_id与新共享note_id分别稳定的编辑/删除/回访；复用Notes的本地笔记本、单书/跨书检索和本应用JSON回导，保持v1/v2兼容。

非目标：不做云同步、系统URI注册、ReadEra/Moon+第三方导入、手写、任意Jinja模板、正则搜索和锚范围可变编辑；这些均保留后继。书签/摘录与全局批注的高级语义不凭本期普通标注计完整。

## 2. 架构方案

主导仓auto-reader；预定唯一实施/内检/顺序复审树为 D:/autostack/.wt/reader-011/auto-reader，分支 codex/reader-011-dev，尚未建立。work先按届时有效规则核准实际工作位/提交，计划簿记留主检出，不接管009或013当前写入。实施与独立上下文复审顺序使用同一权威树；本轮不创建工作树或改动产品。

阅读面复用 [READER-013](archived/013-notes-featurepack-host.md) 的 EPUB 捕获、共享编辑器与来源回访。旧本地标注沿用 v1/v2；共享笔记的正文、修订与保存回执归 Notes，Reader 持有定位、展示样式和书目。跨书检索由 Reader 组合已授权的笔记查询与本地书目/旧标注；若 v0 的按书分页不足以覆盖验收，T-01 给出 Notes 查询扩展前置。

UI拥有宿主/原生输入/布局/生命周期，语言/HTTP/字节等能力按实际复现定责；本计划只修改Reader，若缺必要接口，T-00/01明确最小owner前置及交付提交，不能在本合同中默许改他仓源码。框架候选计划先核现有匹配避免重复取号。跨仓环境覆盖→兄弟clone→主检出，不建junction/symlink。OS装配另做精确pin交付。

## 3. 技术栈

.at业务、AutoUI双profile、既有VM HTTP/受管资产/JSON持久化、doc-surface与固定引擎桥；平台JS/TS只在既有端口/引擎适配边界。沿官方vendor/themes与宿主family+mode，正文偏好与壳主题分层，不手改生成Rust/Vue或主题快照。非框架改动不跑auto-lang cargo/docs_gen。

## 4. 需求分析与背景调查

2026-11-05用户授权：008几乎做完，规划后续几个计划；延续复刻Readest大多数能力和界面目标。本轮可写计划/目标设计/路线/导航及本地文档提交，不启动应用/实现/新代理/chat，不虚构预算、模型角色或实施授权。

起草base=3bd4b420317194975b81837a4740bab77abe0345，当前main；代码/Specs为起草观察，实施时重新冻结交付cohort。008位于[归档](archived/008-readest-workspace-and-library-parity.md)，但同会话review、未完整双端门、原生多选/二进制通道等仍有缺口。后续是否就绪看实际验收及精确交付，不按archive/计数判定。当前[书库Spec](../specs/reader/library-workspace.md)和[界面Spec](../specs/reader/readest-interface-parity.md)含delivered+pending口径，009负责据实校正；本轮不改canonical Spec。

现有annotations update只允许kind/comment/tags，换锚语义=删除+新建；v2保旧字段并带canonical locator。现有search是精确子串≤2000章/≤50结果、诚实truncated；导出主要为MD。标注工具栏/笔记本/多色range覆盖没有独立现行合同，adapter没有显式addAnnotation/draw-annotation消费，须T-00核实际引擎接缝，不从foliate库存在推断产品已实现。

2026-11-10补充授权与核查：用户要求评估Notes FeaturePack讨论对既定未实施计划的影响。已读取引用聊天及OS-067、NOTES-006 r2、READER-013 r2、READER-011 r3的当前合同/代码；本轮只修订计划与目标设计/导航，不实施或宣称产品验证。原起草源hash保留为历史，work须重核最新交付。此前用户提供的AGENTS指令已撤回，不沿用旧“必须main实现”的限制。

Readest参考固定v0.12.16@3cc39ad7，见[代码地图](../research/readest/code-map.md)、[矩阵](../research/readest/capability-matrix.md)与[UI研究](../research/readest/ui-study.md)；是固定版本证据，不宣称最新。研究检出D:/autostack/readest只读；原始006工件已清理。执行参考先证独立未登录、真实profile/cookies零接触，沿008 v4隔离与断网，不运行用户云会话。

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

本计划消费 READER-013 r2 和 NOTES-006 r2 的固定交付。首包产品验收由 [OS-067](../../../auto-os/docs/plans/067-notes-featurepack-product-closure.md) 承接。013 的基础 EPUB 高亮与来源回访先交付，本计划继续扩展三式五色、复杂筛选和互操作，既有 AC/N 用例全部保留。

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

所有新增Spec/模块/测试路径为提案，T-01冻结并在work沉淀；本轮不写canonical Spec/旧ledger/生成index。设计导航见[后继批次设计](../design/04-readest-follow-on-program.md)，新增功能仅按本期RDT子范围更新矩阵，不把部分包装成整行完整。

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

本期RDT子范围见[批次设计映射表](../design/04-readest-follow-on-program.md)；T-00逐行补参考状态、已到/未到与可查证据。服务/平台/未实现高级项不得悄自排除分母；不预报覆盖率。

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
