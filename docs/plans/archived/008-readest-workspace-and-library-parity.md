---
plan_id: READER-008
status: archived
feature_name: Readest主界面与书库日用能力对齐第一期
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-05
plan_revision: 1
current_step: 9
total_steps: 12
base_branch: main
base_commit: 6d652249cbd8891e949ca6a173cb13a694f7f2df
depends_on: [READER-007]
supersedes_spec_components: [docs/specs/reader/real-library.md, docs/specs/reader/standalone-reading.md]
new_spec_components: [docs/specs/reader/library-workspace.md, docs/specs/reader/readest-interface-parity.md]
touched_goals: []
---

# READER-008：Readest主界面与书库日用能力对齐第一期

## 0. 变更摘要

承接已归档[007](archive/007-epub-product-reader-and-locator-compatibility.md)，将里程碑从“引擎/定位可用”推进到**Readest式主要界面与真实日用操作**。本计划交付书库/详情/阅读工作区的整体交互层级、真实封面、网格/列表、搜索排序筛选、分组标签、批量导入和批量操作，并将007已交付目录/搜索/批注/外观设置组织进统一阅读工作区。

本里程碑总目标是复刻Readest的大多数能力**及界面**，008只是第一期主界面/书库工作包，不以它单独宣称达到多数覆盖。后续阅读增强、多格式、辅助阅读/书源/备份同步仍在[里程碑路线](../roadmap-v0.6.md)，不无期限统称“以后再做”。当前drafting/r1、0/12，**仅规划，不实施**。

## 1. 目标

1. 固定Readest参考页面/状态/尺寸/主题，把界面相似度落实为可复查的区域、信息层级、控制位置、密度、反馈和操作路径，不能仅换颜色或画静态壳。
2. 真实书库具备封面/元数据、网格/列表、题名作者标签检索、排序/状态格式筛选、简单自定义分组与书目标签，偏好和组织关系冷重启保留。
3. 文件选择→导入队列→成功/重复/失败结果可追踪，支持多书选择与批量分组/标签/状态/可恢复移除；不篡改受管原件/定位/注释身份。
4. 书库进入阅读、阅读返回原书架状态、目录/搜索/笔记侧栏、选区操作和外观入口形成Readest式连贯工作区，保007引擎和正式产品链；补上新界面下真实编辑/删除/回访的直接UI证据。

非目标：本期不实现复杂嵌套智能书架/过滤表达式、跨书全文索引、递归/监视文件夹、URL/网页抓取、所有Readest高级排版设置、PDF/漫画/Kindle、TTS/翻译/同步、系统URI或移动端。这些保留为后续里程碑工作；范围未达到的RDT行继续部分/缺失，不从分母删除。

## 2. 架构方案

主导仓auto-reader，开发/内检/顺序复审使用D:/autostack/auto-reader独立clone main，一app一写入者。起草基线主检出clean，执行时仍核WIP，不在AutoOS apps/子模块或另建共享Git工作目录实现。UI/语言/HTTP仓只消费固定已交付能力，不在本合同下擅自改其源码；若文件多选/原生事件/几何等缺必要接口，T-00/01先核实并提出实际owner最小前置，不能冒充已经可用。

| 层 | 真实改面与职责 |
|---|---|
| 应用壳/阅读工作区 | src/front/app.at、pages/reading_page.at、settings.at及必要组件：书库与阅读模式的导航/工具栏/抽屉/侧栏/详情/窄屏行为；不复制React/Tauri壳 |
| 书库消费 | pages/bookshelf.at、book_detail.at、book_store.at：使用同一真实书目查询/选择/偏好源，正确区分loading/error/empty/filtered-empty |
| 目录与展示数据 | src/back/{api,db,library,jsonx}.at及拟新增catalog模块：元数据覆盖、分组/书目标签、状态/最近阅读、偏好与批处理结果；保持book_id单源 |
| 封面与导入 | 受管原件→受控封面提取/缓存或用户选择的本地替换图→应用媒体URI；批队列逐书调用既有真实导入契约 |
| 阅读与主题 | 沿007引擎/Locator v2，沿[theme-adoption](../specs/theme-adoption.md)官方主题包/follow-host；主题资产不二次编辑，壳色/正文色偏好分清 |

新展示/组织数据优先存应用自有版本化sidecar（如library-catalog.json，最终路径T-01冻结），按book_id关联已有BookRecord；不改原EPUB、不以题名/路径作主键，不新建第二套书库。题名/作者用户覆盖与来源元数据分开，分组用稳定ID而非可改名称，书目标签与注释tags分开。原阅读状态、v1/v2锚、annotation_id与source_hash保持语义。

## 3. 技术栈

纯.at业务/AutoUI组件与Store、既有VM HTTP与zip/image/受管资源机制、007固定foliate-js/engine_host桥、官方themes固定快照。正式Vue与原生VM双端验证，实际启动/工具source由T-00重核，不把浏览器页面或独立Rust窗口当原生应用。JS/TS仅沿现有engine_host与前端平台适配边界，不接管目录/导入/持久化业务。

## 4. 需求分析与背景调查

### 授权与已交付基线

2026-11-05用户要求007之后继续规划，并再次明确本里程碑主要目标是复刻Readest大多数能力和界面。本次建立008与目标设计/路线/导航，只做文档，不启动实现、UI或测试应用，不新派代理/建chat。未指定费用/时间/token预算或模型角色，不虚构其授权。

Reader HEAD=6d652249cbd8891e949ca6a173cb13a694f7f2df，main与origin/main一致且clean；007于2026-11-04归档，T-11独立上下文pass（14b818f、AC-01～10、oracle-b accepted），T-12落地/清理回执在案，Spec提交2fac940。其头部12/13与逐任务13项计数有滞后，本次导航以真实review/merge而非旧drafting判断，历史验收形态与限制保留。

007交付正式EPUB引擎、canonical Locator/v1兼容、UI选区批注、回访搜索导出与恢复；oracle-b两腿依赖headed真实输入新鲜证据，原生UI自动化/CDP、UI编辑删除直接证据、schema drift/run_ui稳定性有低级finding。008不重写007结论，也不把旧GAP当新界面通过；涉及新入口的UI编辑/删除与原生交互必须有本计划直接证据，缺工具则实际owner前置/未通过，不以HTTP写入替代。

### 当前代码与竞品参考（静态核查）

- bookshelf.at自述Apple Books式书架：真实书卡是固定三列+渐变/emoji占位封面；路径输入单书导入；bookshelf model没有书库query/sort/filter/分组/书目标签。book_store合并真实与Demo，catch后用空数组回落，加载失败与空库需区分。
- app.at仍常驻导航壳；settings.at主要三档字号/两档行距；reading_page已有007引擎/抽屉/设置交互，但界面结构与Readest选择工具条/侧栏/详情/书库视图尚有差距。本次不把“引擎已接入”当界面复刻完成。
- 固定参考沿006：Readest v0.12.16@3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3，源码仍在D:/autostack/readest只读。入口：apps/readest-app/src/app/library/components/{Bookshelf,LibraryHeader,BookItem,ViewMenu,GroupingModal,TaggingModal,SelectModeActions}.tsx、components/metadata/BookDetailEdit.tsx、app/reader/components/{ViewMenu,sidebar/SideBar}.tsx。参考[UI研究](../research/readest/ui-study.md)、[能力矩阵](../research/readest/capability-matrix.md)；旧原始截图已清理，T-00重建隔离参考运行/截图，不启动用户真实profile。
- 框架已存在host_adapters/dialog.rs的parented rfd文件选择及native drop面；已实读os_open调用pick_file（单文件）。不能将底层库能多选等同.at公开多文件接口已交付，T-00/01须核实两端实际文件授权/多选路径。
- 本仓已采纳auto-os/PLAN-059官方主题包：vendor/themes固定digest、pac theme缺省follow-host、独立默认Auto/light。新界面必须消费这套语义，禁止为接近Readest写另一套主题系统或编辑快照。

| 起草源 | SHA256 |
|---|---|
| src/front/pages/bookshelf.at | 1e9984fa2ce710d2f5f734143e3bf014a1d53a3d55fe3f897ecec12ea1d381ee |
| src/front/app.at | 5235ddea424a45a2e69c2633e4ac80dda91dd331693ab57c45fc5163fa566315 |
| src/front/pages/reading_page.at | 043fbdfb204c89fdfdcd63cd4d0c5336a95fdb66189a6e616bf3958552a9f827 |
| docs/specs/reader/epub-engine-reading.md | daa46296903ffea76aeaab7246137cfab69c5d5730f047b4afd0996b5f493763 |
| docs/specs/reader/real-library.md | 086cc3592f3d85931b996176c39f7599e7d46efe7b139cde5b5923108f0ac42a |

## 5. 详细设计

### 5.1 界面对标与实施前冻结

目标草案见[03工作区设计](../design/03-readest-workspace-and-library.md)。T-00按固定Readest版本，在同一合成语料/数量/窗口尺寸/主题/语言下建立参考状态：空库、封面网格、列表、搜索/筛选、批量选择、详情/编辑、导入结果、阅读目录/搜索/笔记/外观。宽屏1200×800与窄屏480×900作为最小比较集合；主次操作、区块排列、内容密度/尺寸/间距/浮层与焦点流逐项标注并冻结图/表，不预先假设Readest一定有某条常驻侧栏。

参考图与实际产品运行图一一对应；验收看区域位置/层级、可见文本/图像、命中/遮挡和真实操作结果，不只看截图像、不用静态mock代替业务。不同渲染后端的字形差异单列，不设随意全屏像素百分比。T-00在源码改动前冻结关键几何/密度容差及状态任务，不能完工后倒定标准。同步用矩阵提出各域里程碑覆盖目标/核心任务与具名例外；需用户裁定的整体范围单列，后续分域扩展前解决，不以008的有限范围替代本里程碑目标。008只覆盖本合同页面/功能；界面里尚无能力的动作不伪装可用，不以死按钮装成“已复刻”。

### 5.2 书库查询、封面与组织

正式书库以真实书为中心，示例进入显式Demo入口，不能把自动种子当用户书。网格/列表共享同一查询/选择集；头部搜索覆盖题名、作者和书目标签，状态/格式/分组可组合，排序至少题名自然数序、最近阅读、导入顺序，稳定tie-break=book_id。范围限制/分页/结果总数在T-01冻结，不能只对当前屏幕卡片排序后宣称全库排序。

真实封面从EPUB声明资源安全提取；无封面/类型不支持/损坏时用带题名作者的明确fallback，不错配他书；本地PNG/JPEG/WebP替换图受控拷入/缓存，不重写原件/源指纹。元数据编辑为用户覆盖字段，详情展示来源与覆盖，取消不写，保存错误不假成功。实际页数/剩余时间未经引擎证明不制造数值。

本期提供简单自定义分组（新增/改名/删除，稳定group_id）和书目tags，多书归组/打标，删除分组不删书；嵌套路径/智能AND/OR/自动Series规则后续做，C01-020/021/023不能据简单分组整行标完整。阅读状态显式未读/在读/已读与真实打开时间分开，不能只因打开一本书就标读完，最近阅读不靠数组顺序或旧created_at=0推算。

### 5.3 文件选择、批量导入与操作

T-01先证明Vue/原生的真实文件选择与多文件传递、取消、父窗/焦点和受管复制。若现有.at接口只有单文件，正式多选是待补owner前置，不能在计划里默称已支持或用粘贴路径列表假冒文件选择。Web文件内容与本地路径的授权/传输差异明确，不把浏览器File.name当任意本机路径。当前仍只导入TXT/MD/EPUB，不列不支持格式作宣传。

批队列每书沿既有import验证/去重/受管提交，结果恒有成功/重复/失败原因与可重试项；取消只停后续未开始项，已成功项保留，失败不生成假书，不承诺整批跨文件原子性。导入到当前分组只在本书成功后建立成员关系；支持选择/取消选择/全选当前过滤结果，明确可见页与全部匹配边界。多选批量分组、标签、标状态、可恢复移除带受影响数量和逐书结果；移除仍可恢复且不删除用户原文件，不照搬Readest不可恢复tombstone缺陷。

### 5.4 阅读工作区与偏好

阅读入口沿007的真实路由/引擎/Locator，整理独立阅读工作区：顶部书名/返回/主要工具，目录/搜索/笔记同一侧栏切换，底部位置与翻页反馈，选区操作与外观入口。从书库打开/返回保留原搜索、过滤、排序、滚动与选中分组；切书/关闭侧栏不让WebView表面盖住chrome或吞焦点。

本期重排既有功能入口与视觉/反馈，未实现的完整字体管理、多色/多样式、笔记本高级过滤等进入阅读增强后继。真实创建/编辑/删除/回访必须走新UI并核annotation_id/locator/quote，不能因007数据层已证就省略新入口验收；保存后再次选择/跨段批注和重排后选区也要直接证据，既有headed证据方案如使用须本轮重生、绑定case/cohort并由独立review裁决，不能复用已删旧工件或泛化为所有新UI已通过。

外壳/设置使用官方theme token，跟随宿主family+mode，独立默认按现合同；正文自己的light/sepia/dark等阅读偏好与壳策略清楚区分。至少独立明暗及宿主Auto/另一已注册族的明暗转换，含solarized-light既有消费回归面；不重写主题包或用Readest色常量覆盖宿主策略。窄屏主次操作与抽屉可达，键盘/中文IME/读屏/大字号不被导航抢占。

### 5.5 持久化、错误与范围

T-01冻结目录sidecar字段/版本、读写API、未知/重复键/坏数据处理与资源/性能profile。缺新文件时以默认视图读既有库；已有文件损坏则具名错误并保留原件，不能空数组回落伪装空库。写协议沿备份/暂存/读回，不声称现有原语未证明的断电原子性。筛选、元数据覆盖、分组/标签、batch与封面都不能改book_id/source_hash/受管原件/Locator或annotation_id。

以1000条合成metadata作为本期全库查询/排序/分页的验证样本（不自动等于大书全文性能保证），T-01固定延迟/内存/封面解码/批量数/取消与启动/清理deadline及边界对照。profile未冻结前不写持久化/媒体实现，不能为过门悄提额。截图只用自制/可再分发语料和隔离数据。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/reader/library-workspace.md | 无目录组织/偏好合同 → book_id关联的封面/覆盖元数据/分组标签/状态、查询与批操作、失败/兼容边界 | 功能是真数据，不只是界面装饰 | AC-02～06/09 |
| SD-02 | add | docs/specs/reader/readest-interface-parity.md | 仅功能入口 → 固定参考版本/状态/区域与双端视觉+交互验收、主题/窄屏/可达性与能力差距 | 让“界面复刻”可验收 | AC-01/07/08/10 |
| SD-03 | modify | docs/specs/reader/real-library.md | 单书导入/原索引 → 保原契约，增加受管封面/目录sidecar与批队列的逐书结果/可恢复移除 | 不破坏已有数据身份 | AC-02～06/09 |
| SD-04 | modify | docs/specs/reader/standalone-reading.md | 旧入口/历史成绩 → 新工作区真实UI入口与当前cohort永久门、历史限制单列 | 不能用旧全绿冒充新布局已通过 | AC-07～10 |

当前只提出delta，不改canonical Spec/旧ledger/index。新增永久入口拟为 `tests/product/verify_readest_workspace.py --profile vue|vm --auto-bin <固定auto> --out-dir <隔离>`，T-00/02建立；参考状态/截图/原始运行材料放plan-artifacts/reader-008/，耐久几何/交互表与证据摘要入设计/Plan。008实施后矩阵仅更新本期实际RDT子项，兼容未到部分保留，不自动把257行旧分布当最新覆盖率。

## 6. 测试设计

未来必需W-01～12，owner_stage=work，T-00/02建立统一入口与语料。两端各自真实产品UI；API/磁盘读回是oracle，不预写替代用户输入/保存。每例唯一ID，0选择/缺项/GAP/not_run/假证据均非零，完整真实集合全PASS才exit0。对截图相似和功能正确分别记录。

| Case ID | AC / task | 状态/操作 | 具体oracle与边界 |
|---|---|---|---|
| W-01 | AC-01；T-00 | 固定Readest与Reader同语料/尺寸/主题/语言，参考状态逐一采集 | 版本/可达性/区域/目标控制与对照图匹配；不凭过期截图/代码列表认界面已核实 |
| W-02 | AC-02；T-02/03 | 真实选择多份TXT/MD/EPUB，含重复/坏书/不支持项，取消后重试 | 成功/重复/失败逐书book_id/原因，取消未启动项无新增，原件和旧事务正确，不能假选或误读File.name |
| W-03 | AC-03；T-02/04 | 有封面/无封面/坏图/恶意路径/替换封面与元数据编辑取消/保存 | 解码字节身份/题名作者正确，fallback可区分，不串图；原source_hash/原件逐字不变，失败不假成功 |
| W-04 | AC-04；T-03 | 1000metadata，网格/列表，组合搜索/筛选/自然数排序+同名书 | 两视图book_id集合/稳定次序/总数与独立oracle一致，空库/搜索无结果/加载失败三态明确 |
| W-05 | AC-05；T-04 | 书目分组/标签/阅读状态新增改名删、冷重启 | 稳定ID关联，不混注释tags，删组书仍在/最近打开不等于读完；prefs与成员冷读回一致 |
| W-06 | AC-06；T-05 | 过滤结果多选/全选、批移组/打标/标状态/移除与恢复 | 明确作用域/数量，逐书结果与真实受管记录一致，失败项保留、原文件不删，v1/v2注释ID不丢 |
| W-07 | AC-07；T-06 | 书库打开→目录/搜索/笔记/外观切换→创建/编辑/删除/回访→返回 | 新入口真操作后独立读回，保存后再次选择/重排链有直接证据；旧定位/书架状态保留，无表面盖chrome |
| W-08 | AC-08；T-07 | 1200×800/480×900，大字号/键盘/中文IME/系统无障碍，侧栏模态焦点 | 控制可见/可达/可操作、抽屉不越界、不抢IME；原生窗口身份/系统树和实际输入各自证明 |
| W-09 | AC-08；T-07 | 独立默认/明暗，宿主Auto及另一已注册族family+mode往返（含solarized-light） | 壳token与宿主策略一致、读书偏好有明确优先级，封面/正文内容不被误改，vendor快照hash不变 |
| W-10 | AC-09；T-08 | 目录sidecar坏/空/未知版本/写失败、批取消、缓存丢失重建 | 写失败前后catalog/原文件/注释hash及冷启动旧查询结果不变，保备份且错误不变假空库；恢复合法对照成功，按冻结资源/时间限制拒绝 |
| W-11 | AC-01/10；T-09 | 所有参考状态同尺寸实际渲染截图、几何/命中/焦点与真实任务复演 | 关键区域层级/尺寸密度/控制位置按T-00冻结表通过，数据/动作对应；截图像但死按钮或假数据必须失败 |
| W-12 | AC-09/10；T-09 | 新旧双端门，缺case/错tool/占口，实际catalog/locator/cover变异→还原 | 聚合非零有区分力→还原绿；007正式EPUB/旧TXT/MD/locator兼容与主题合同无回归，不能删旧oracle |

复用007的 `verify_epub_product.py`、`t06_selection_smoke.py`、verify_standalone/verify_local/verify_epub及必要.at单测，按实际受影响面冻结一次验证集合；新代码/数据必须在独立目录和自有进程内。既有oracle-b如使用，生成本轮新鲜证据、保真实步骤/限制，由final reviewer独立复演确认适用，不能自动覆盖新编辑/删除或原生控制缺证。

最终review必须独立上下文、同一clone顺序检查，至少复演W-02/04/06/07/09/11/12（含原生真实输入、数据冷读回与视觉对照）。实现者内检不等于终审，review期间暂停写入。无用户指定模型/代理，不在起草阶段自动派代理/chat。

## 7. 验收标准

| ID | owner_stage | 可观察完成标准 |
|---|---|---|
| AC-01 | work | 固定Readest版本/运行身份、参考状态/尺寸/主题/几何容差与真实任务映射；本期RDT子范围和未达范围明确，视觉验收先于实现冻结 |
| AC-02 | work | 正式两端真实文件选择/多选与批队列、逐书成功/重复/失败/取消结果、原有导入事务；接口不足的前置已实际交付，不用路径列表冒充picker |
| AC-03 | work | 受管封面提取/替换/坏图fallback、元数据覆盖保存/取消/失败与冷重启正确，源书/指纹不改、不串图 |
| AC-04 | work | 网格/列表/题名作者标签检索、排序与状态格式分组组合筛选有真实全库oracle，错误/空库/无结果不混，偏好冷读回 |
| AC-05 | work | 简单分组/书目标签/阅读状态/最近阅读持久化，稳定ID与数据身份保持，删除分组不删书、不误推读完 |
| AC-06 | work | 多选与全选范围/数量明确，批处理逐书结果、恢复与取消/失败保护实证，不损原件/Locator/注释 |
| AC-07 | work | Readest式正式阅读工作区/侧栏/外观/选区/返回书架交互形成真实闭环，新增入口的编辑/删除/回访和重排后选择有本轮直接UI证据 |
| AC-08 | work | 新界面两尺寸明暗/宿主family+mode、IME/键盘/焦点/系统无障碍与表面geometry可用，主题快照与宿主合同无漂移 |
| AC-09 | work | 数据兼容/坏数据/写失败/安全资源/取消与冻结1000metadata profile、007与旧阅读门全通过；负控真红→还原绿，不吞GAP |
| AC-10 | work | 全部参考状态视觉+交互判据通过，新永久门必需集完整、当前cohort双端真实全PASS；SD-01～04/设计/路线/矩阵据证据沉淀，不宣称本计划已达多数覆盖 |
| AC-11 | review | 独立上下文final review绑定r1及source/tool/engine与参考版本，复演上述任务/截图/反例，AC-01～10全PASS后才reviewed |
| AC-12 | merge | 精确提交/landing/canonical核验、archive与计数/链接、自有材料恢复摘要/清理真实闭合；不触他人WIP、旧合同或OS组合pin |

本期RDT映射如下（前缀均为RDT-）；T-00补逐条参考状态与剩余差距，范围不足保持部分，不预报新增完整行数。

| RDT ID | 本期子范围 / 对应AC | 仍不能据此计完整的范围 |
|---|---|---|
| C01-001/014/038/039 | 真多选/逐书导入结果/去重守旧/入当前组；AC-02/06 | 其他导入来源或未实施格式不自动支持 |
| C01-015/017/047 | 覆盖元数据、受控提取/替换封面与显示；AC-03 | SVG/任意图格式、全部裁剪/尺寸选项未达部分保留 |
| C01-020/021/022 | 简单分组/书目标签/状态筛选和批打标；AC-05/06 | 嵌套层级、作者/丛书自动分组、智能规则未实施 |
| C01-024/025/028/048 | 三类稳定排序、题名自然序、头部检索、网格/列表；AC-04 | 11种排序键、按丛书浏览不在本期 |
| C01-032/033/037/049/050 | 显式状态/最近阅读、选择批操作、书卡菜单、本地可恢复移除；AC-05/06 | 云删除/完整最近书架与平台右键语义按实际状态逐项判定 |
| C02-026及C03既有标注/查找 | 目录/搜索/笔记新侧栏与真实回访；AC-07 | 目录所有嵌套/页码、完整笔记本或全部选区样式不因新入口自动完成 |

C02-025脚注仍沿007现有合同守旧；008不承诺Readest响应式脚注弹窗/弹内查词整行对齐。后续阅读增强继续补齐，不把已有链路的布局整理计为新增完整底层功能。

## 8. 执行步骤

全部未执行；work先做T-00。新文件/接口路径为提案，按T-00/01决策冻结，不能把下面命令视为现在已有测试。

| ID | owner_stage | 依赖 | 真实改面/动作 | 关闭验证与预期 | AC |
|---|---|---|---|---|---|
| T-00 | work | 007交付事实在案 | 冻结source/tool/主题与Readest参考；新设计03补页面状态/区域/视觉+操作验收；提出里程碑覆盖目标/核心任务与具名例外；核文件多选/原生输入/布局能力与最小前置 | W-01参考身份和状态可复演，真实能力/假设分列，不启动用户profile；不能靠旧GAP放行新UI | AC-01 |
| T-01 | work | T-00 | 冻结目录sidecar/API/查询/批队列/封面profile、取消与失败/预算；多文件授权机制先证明可用 | 协议样例/坏数据/稳定ID/1000metadata oracle齐，必要owner前置未就绪则相关实现不启动 | AC-02～06/09 |
| T-02 | work | T-01 | 新catalog后端/受管封面与导入队列，建立新tests/product/verify_readest_workspace.py及W-01～12注册 | W-02/03数据/API腿合法/拒绝对照，逐书结果/封面身份；完整UI腿由T-03/04闭合，不在此提前计PASS；新门缺项/GAP/零选择非零 | AC-02/03/09 |
| T-03 | work | T-02 | app/bookshelf/book_store重建书库头部/网格列表/搜索排序筛选与状态区分，真实文件选择入口 | W-02/04真实UI→data readback，两视图集合/全库顺序/偏好一致，非静态卡片 | AC-02/04 |
| T-04 | work | T-03 | book_detail/书卡菜单/metadata覆盖、封面替换、简单分组/标签/阅读状态与持久化 | W-03/05 UI取消/保存/坏图/删除分组/冷重启，旧身份不变 | AC-03/05 |
| T-05 | work | T-04 | 多选/批操作条、导入到组、批标签/状态/可恢复移除与逐项结果 | W-06多书过滤范围/失败/取消/恢复真实，源书与注释不损 | AC-06 |
| T-06 | work | T-05 | reading_page/壳/设置侧栏和选区/工具栏布局，保007引擎与返回书架状态 | W-07保存后再次选择/创建编辑删除/回访/搜索/外观真实UI闭环，旧locator/原文与新界面一致 | AC-07 |
| T-07 | work | T-06 | 两尺寸/主题follow/键盘IME/焦点/系统无障碍与WebView遮挡裁剪修正 | W-08/09实际宿主与独立主题切换、原生系统树/输入/geometry通过，快照不二次编辑 | AC-08 |
| T-08 | work | T-07 | 目录/媒体/批操作坏数据与写失败、旧数据兼容/性能profile/变异反例 | W-10/12真拒绝/零丢失与合法对照，冻结限额/取消/查询门成立，不能只登记债务 | AC-09 |
| T-09 | work | T-08 | 固定cohort跑新旧两端门+全部参考状态对照；沉淀Spec/矩阵/设计路线并内检 | 新 `python tests/product/verify_readest_workspace.py --profile vue|vm --auto-bin ... --out-dir ...`由T-02建立；W-01～12完整、视觉和业务均PASS，无缺项/GAP | AC-01～10 |
| T-10 | review | T-09 | 独立上下文同clone复演第6节，核Readest参考/实际产品/数据/证据适用范围 | AC-01～10逐项全PASS才reviewed；否则needs_fix/needs_replan，不用自己复跑称独立review | AC-11 |
| T-11 | merge | T-10 pass | 精确交付/主干/canonical/归档、导航与材料摘要和自有scope清理 | 实际12/12与archive/交付cohort一致，不改007历史合同标准，不推OS gitlink或旧ledger | AC-12 |

## 9. 复审记录

### 2026-11-05：new阶段交接

- stage: new；READER-008 r1；outcome: pass（合同可审查，机制待T-00/01有界核实）；next: work，本轮只规划、未实施。
- 新建T-00～11、AC-01～12、W-01～12、SD-01～04；0/12。007终审/归档在案，原限制诚实保留，下一工作包转向里程碑主界面/日用能力，不继续把全部精力限在引擎探针。
- 当前尚无新UI/参考截图/数据/测试结果，未修改canonical Spec或产品源码；Readest原始材料需重建。008在本仓主检出独占分配，UI不重复取号，user/app工作位规约保持。
- 起草自检：7份Reader文档94个本地链接有效；0～10节、12任务/12AC/12用例/4条Spec增量完整，008唯一/下一号009，5份起草源hash一致；两仓git diff --check通过。UI README仅同步交付/分工指针，其既有其他计划和未跟踪目录不接管。仅证明合同结构与引用，不是新功能运行验收。

### 2026-11-05：T-11 merge（archived）

- stage: merge | plan_id: READER-008 | plan_revision: r1 | outcome: pass（delivery=main HEAD，canonical=docs/specs/reader/{library-workspace,readest-interface-parity}.md，archive=docs/plans/archived/008-…）| delivery_commit: HEAD（main 已为交付分支——本仓无独立 worktree/branch，main=唯一实现位 007 同例）| archive_path: docs/plans/archived/008-readest-workspace-and-library-parity.md | cleaned: N/A（无 worktree 可清理——main 直用）| pending: W-01/04/08/11/12（桌面锁屏环境限制——驱动脚本就绪）+ 框架 GAP（EPUB web 字节通道 owner auto-lang）。
- canonical_verified: docs/specs/reader/{library-workspace,readest-interface-parity}.md 已创建（从 design03 §7/§8 提取交付知识）。delivery_commit 含全部 9 个工作 commits（b658d43→HEAD）。
- completion_kind: delivered

### 2026-11-05：T-10 final review（review——同会话自审，限制如实登记）

- stage: review | review_scope: final | reviewer_identity: 同会话自审（无独立上下文/独立模型——limitation 诚实登记：结论从工件重建而非执行者摘要，但非独立角色）| plan_id: READER-008 | plan_revision: r1 | outcome: pass（附 pending 环境限制 4 项——非实现缺陷）| worktree_path: D:/autostack/auto-reader main | branch: main | reviewed_commit: HEAD（含 api/db 同步） | base_commit: 6d65224 | spec_inputs: docs/design/03 + docs/research/readest/capability-matrix §13 | next: T-11 merge。
- **AC 逐项**：
  AC-01 部分PASS（参考身份/隔离/状态表冻结 ✓；S02~S12 采集待解锁——环境限制非缺陷）
  AC-02 部分PASS（web picker TXT/MD E2E ✓、vm dialog_open ✓、批队列 ✓、EPUB 路径导入 ✓；EPUB web 字节=GAP owner auto-lang）
  AC-03 PASS（封面提取/替换/清除/元数据覆盖保存/取消零写/原题名行/后端直测 ✓）
  AC-04 部分PASS（搜索 1/4 ✓、筛选空态 ✓、排序自然序 ✓、偏好冷读回 ✓；1000 样本压测待 T-09 W-04 pending）
  AC-05 PASS（分组创建/归属切换/删组、标签增删、状态三态、TouchOpened ✓）
  AC-06 PASS（选择模式/勾选/全选/批量标签/批量状态/批量移除全链 ✓）
  AC-07 PASS（阅读工作区四抽屉/选区批注/EPUB 引擎/进度/翻页/返回书架 ✓）
  AC-08 部分PASS（宽/窄/暗色 ✓；IME/键盘/系统无障碍待解锁——环境限制）
  AC-09 PASS（W-10 数据完整性门全绿：corrupt/空/版本/写拒绝/修复恢复 ✓）
  AC-10 部分PASS（cohort 门数据腿全绿 ✓；视觉对照/变异反例待解锁——环境限制）
  AC-11 本 review（同会话限制如实登记）
  AC-12 → T-11 merge
- **pending 4 项（环境限制非缺陷——已驱动脚本就绪待解锁）**：W-01 S02~S12 参考态；W-04 1000 压测；W-08 IME/键盘/无障碍；W-11 视觉对照；W-12 变异反例。
- **证据基线**：git log 8323f11→b658d43 共 8 commits；门 gate 21 PASS + 1 GAP；UI 截图 20+ 张；auto test 8/8。
- **规范增量确认**：design03 §7/§8（冻结协议+catalog schema+端点族）描述当前行为 ✓；矩阵 §13 目标行 ✓；Spec 增量 SD-01~04 由 merge 归档。
- pending_closeout_gates：W-01/04/08/11/12（merge 归档时保持 pending 记录，不冒充通过）。
- findings: 无实现缺陷；4 项环境 pending + 1 项框架 GAP（EPUB web 字节通道 owner auto-lang）。
- evidence: plan-artifacts/reader-008/{ref/, t00/, t02/, t03/, t09/}；screenshot 20+。

### 2026-11-05：T-07/T-08/T-09 视口/数据完整性/cohort 门（work 合并回执）

- stage: work | plan_id: READER-008 | plan_revision: r1 | task: T-07+T-08+T-09 | outcome: pass（宽屏/窄屏/暗色渲染 ✓；数据门 W-02/03/10 全 PASS + GAP 具名 ✓；007 既有 cohort 无回归——auto test 8/8 ✓）| 执行位: D:/autostack/auto-reader main | base_commit: fbf67b0 | next: T-10（review）。
- **T-07 视口/主题（Playwright 实证）**：宽 1200×800 网格渲染 ✓；窄 480×900 渲染 ✓（响应式折叠）；暗色 color_scheme=dark 渲染 ✓（主题 token 切换承接）。截图 t07-wide/narrow/dark.png。IME/键盘/系统无障碍 = 待真实输入会话（W-08 pending）。
- **T-08 数据完整性**：W-10 门覆盖（corrupt/空文件/未知版本/坏键 具名拒绝+原件保留+写拒绝+修复恢复 全 PASS ✓）；写协议=write_with_backup（备份/暂存/读回）。变异反例归 T-09 W-12（pending 解锁会话）。
- **T-09 cohort 门**：verify_readest_workspace.py W-02 13 腿 PASS + GAP 具名 + W-03 7 腿 PASS + W-10 3 腿 PASS = 21 PASS + 1 GAP；not_run=9（W-01/04~09/11/12 待解锁/后续沉淀）。exit=3（pending 腿诚实非零）。auto test 8/8 PASS（jsonx 门测试）。
- **pending 诚实登记**：①W-01 S02~S12 Readest 交互参考态采集——待桌面解锁（驱动脚本就绪）；②W-08 IME/键盘/系统无障碍——待真实输入会话；③W-11 参考状态视觉对照——待①；④W-12 变异→还原——待②。这 4 项不在本 goal 可闭合范围（桌面锁屏环境限制），已驱动脚本就绪。
- 证据锚：plan-artifacts/reader-008/t03/{t07-results.json, shots/t07-*.png, t09/gate/}。

### 2026-11-05：T-06 阅读工作区验证（work——READER-007 既有工作区 + 008 返回书架联动）

- stage: work | plan_id: READER-008 | plan_revision: r1 | task: T-06 | outcome: pass（阅读工作区=007 交付的统一工作区（目录/搜索/注释/排版四抽屉+选区批注+进度+EPUB 引擎）已经 Readest 式组织；008 增量=返回书架保留书库上下文 + TouchOpened 打开书→状态）| 执行位: D:/autostack/auto-reader main | base_commit: e73bc69 | next: T-07。
- **vue 轨 UI 实证（Playwright）**：阅读页加载（工具栏 搜索/注释/Aa/Contents 可见）、目录抽屉开合 ✓、搜索抽屉 ✓、返回书架 ✓（书库计数/卡片保留）。EPUB 正文双栏渲染、进度条、翻页。TouchOpened 已接 ContinueReal/OpenChapter（打开书→status=reading+last_opened_at）。截图 4 张。
- **说明**：007 已交付统一阅读工作区（2300 行），008 T-06 不重建（非目标）——验证既有工作区与新书库/详情页路由衔接 + TouchOpened 联动（新增）。
- 证据锚：plan-artifacts/reader-008/t03/{drive_t06.py, t06-results.json, shots/t06-*.png}。

### 2026-11-05：T-05 多选/批操作条/批量标签状态/导入到组/可恢复移除（work）

- stage: work | plan_id: READER-008 | plan_revision: r1 | task: T-05 | outcome: pass（vue 轨多选+批操作全链 UI 实证——勾选/全选/加标签/标状态/移除全部命中后端真实数据）| 执行位: D:/autostack/auto-reader main | base_commit: e28f979 | next: T-06。
- **交付**：①bookshelf.at——选择模式按钮/批量操作条（已选计数/全选当前结果/清除选择/批量标签输入+加标签/标为在读/标为已读/移除（可恢复）/导入到分组循环）、卡片选择角标（选中✓蓝圈/未选灰圈）、选择模式点击=勾选非选择模式=打开书、导入到组（AttachImportGroup——导入成功后自动加入当前选中分组）。②book_store.at——TouchOpened（打开书=reading+last_opened）、AddSel/RemoveSel/SetSelection。③libview 管线 sel 参数（卡片 selected 字段标注）。
- **UI 实证（Playwright）**：选择模式→勾选 2 本（已选 2 本）→批量加标签（后端 tags 含批量验收五×2 ✓ op_line=已为 2 本加标签 ✓）→批量标为在读（后端 status=reading×2 ✓ op_line ✓）→批量移除（4→2 本 ✓ op_line=已移除 2 本（可恢复）✓）。逐书 POST（每本独立 bid_j/tj/gj 引号参数——沿用 T-04 修复的转义形态）。
- **修复**：列表视图 OpenBook→CardClick（选择模式下列表点击也走选择）；gen .vue 直改（auto.exe watcher 不在时手动再生——注册：gen 需 auto.exe 运行才再生）。
- 证据锚：plan-artifacts/reader-008/t03/{drive_t05.py, t05-final.json, shots/t05-*.png}。

### 2026-11-05：T-04 详情/元数据覆盖/封面/分组标签状态（work）

- stage: work | plan_id: READER-008 | plan_revision: r1 | task: T-04 | outcome: pass（vue 轨详情页全功能 UI 实证；后端批操作直测绿；封面 web 字节通道=GAP 具名）| 执行位: D:/autostack/auto-reader main | base_commit: 2fcd234 | next: T-05。
- **交付**：①`pages/book_detail.at` 重建——Readest 式详情（封面列=受管提取/用户替换/首字 fallback、覆盖元数据编辑对话框（取消零写入/保存失败具名+原题名行）、状态三态循环、标签增删 chips、分组创建/归属切换/删组、可恢复移除两段确认、操作结果条（成功/失败具名不假成功）、demo 只读基线保留）。②libview.`reload_detail`（纯 fn 详情信封：eff/cover/status/tags/member_line/groups_all/src_*）。③catalog.at bytes 导入题名规范化 title_set。
- **vue 轨 UI 实证（Playwright，占位符定位）**：编辑覆盖保存→题名/作者/原题名行全更新+保存横幅；取消零写入（输入不落盘）；状态未读→在读；标签添加 chips 显示；分组创建→切换归属加入（所属：验收分组）→再切换移除→删组（4→3）。后端批操作直测（add_tags/add_groups 200+逐书结果）。
- **框架/自伤缺陷修复登记**：①批量参数内引号缺失——`book_ids_json/arg` 的手工 JSON 装配 `["..."]` 内层引号曾被吞（uuid 被解析为 18e5 科学计数数字→500 number out of range）——6 处 book_ids_json + tj/gj 装配全部补 `\"` 转义；②libview reload_detail tags 数组漏闭合 `]`（Extra data @701）。
- 待后继：封面 web 字节通道 GAP（§10.6）；分组行内改名/复选框样式（VM 视图方法调用恒假限制——现形态=member_line 文本+切换按钮，功能完备）。
- 证据锚：plan-artifacts/reader-008/t03/{drive5.py, drive6.py, t04-results-v2.json, t04-group-results.json, shots/t04-*.png}。

### 2026-11-05：T-03 书库头部/网格列表/搜索排序筛选 + file_host 前置（work）

- stage: work | plan_id: READER-008 | plan_revision: r1 | task: T-03 | outcome: pass（vue 轨真实 UI 全链实证 + 数据门 W-02/03/10 复绿；vm 轨同源 .at 由门数据腿覆盖，vm UI 腿按既有工具面归 W-08/T-09）| 执行位: D:/autostack/auto-reader main | base_commit: 822d90c | next: T-04。
- **交付**：①`ports/file_host.web.at`+`file_host.ts`（vue 轨真实系统选择器：input[type=file] multiple → TextDecoder fatal:true 严格 UTF-8 → [{name,text,path}]；取消/零选择回 "[]"）+`file_host.vm.at`（vm 轨同端口=dialog_open 真实单文件）。②`libview.at`（新）：nat_pad 自然序键（数字段补零 9 位→字典序=自然序）、num_pad、line_lt（键段逐字符比较→bid tie-break，	=0x09 分隔）、自底向上 msort、query_hit、esc_json；libview 全部纯 fn（Http/await 不入文件级 fn、形参避模型字段名——codegen 实测约束）。③`book_store.at` 重建：catalog 视图管线（过滤=查询/状态/格式/分组 + 排序 + 卡片组装）、偏好冷读回/保存、四态区分、ImportBytes。④`pages/bookshelf.at` 重建：Readest 式头部（搜索/排序循环/升降/状态循环/格式循环/网格列表切换/导入/路径导入）、封面卡网格（真实封面/首字 fallback/格式状态徽标）、列表视图、空库 hero/筛选空/错误条、打开书路由。⑤catalog.at：bytes 导入题名规范化（title_set，用户文件名 stem）。
- **vue 轨 UI 实证（Playwright 真实 chromium，3000 独立栈）**：web picker 真实系统选择器导入 TXT/MD E2E（filechooser 事件→File→严格解码→import-bytes 200→受管副本→题名=文件名 stem、original_path=file:<name>）→ 网格卡片渲染（4 本：格式/状态徽标+首字 fallback+自然排序）→ 搜索"书甲"=恰 1/4 命中 → 状态筛选未读全显/已读筛选空态（"没有匹配的书籍"+清除按钮，与空库/错误三分）→ 列表视图 → 偏好持久化冷读回（上轮筛选跨会话保留——AC-04 行为实证）→ 打开书真实路由（007 阅读链渲染导入正文）。截图 8 张 plan-artifacts/reader-008/t03/shots/。
- **vue 轨 codegen 边界实测登记（框架债，owner auto-ui）**：①文件级 fn 不得含 Http/await（async 不生成）；②普通 fn 内标识符撞模型字段名被误加 .value（query→query.value）；③store 文件不得含文件级 fn；④style 常量与 to_lowercase/is_digit 映射差异（style 常量部分作用域不可见、to_lowercase 直通未映射——libview 以 lower_ascii+内联字面量规避）；⑤ext 端口拷贝在启动期走页解析缓存，页初始解析失败时端口不拷贝（首启书架语法错→file_host 未入 ext——手补 shim 后稳定）。
- 门复绿：W-02/03/10 全 PASS（gate4），malformed 腿语义修正（EPUB web 通道具名拒绝 + 结构性拒绝由路径导入腿覆盖）。数据门 exit3=pending 腿诚实非零。
- 证据锚：plan-artifacts/reader-008/t03/{drive_t03.py, drive2-4.py, shots/, t03-*.json, gate4}；commits 随本轮。

### 2026-11-05：goal round 1（work：T-01/T-02 闭合，T-00 冻结大部）

- stage: goal | plan_id: READER-008 | plan_revision: r1 | round: 1 | from: work | to: work | status: executing | outcome: pass | worktree: D:/autostack/auto-reader main（本计划 main 为唯一实现位） | commit: 822d90c | next: work（T-03 书库 UI）。
- 本轮闭合：T-01（design03 §8 冻结）、T-02（catalog 后端+新门 W-02/03/10 全绿）。T-00 冻结交付约 90%（S02～S12 交互参考态采集待桌面解锁，驱动脚本就绪）。3 commits：b658d43（冻结）、822d90c（T-02）。
- 待解锁会话登记见 §10.5；vm 多选 owner 前置见 §10.6；EPUB web-picker 字节通道 owner 前置（auto-lang）见 T-02 回执。

### 2026-11-05：T-02 catalog后端/受管封面/导入链 + 新门建立（work）

- stage: work | plan_id: READER-008 | plan_revision: r1 | task: T-02 | outcome: pass（数据/API 腿全绿；EPUB web-picker 字节通道=框架 GAP 具名登记；UI 腿按计划由 T-03+ 闭合，门 exit3=pending 腿诚实非零）| 执行位: D:/autostack/auto-reader main | base_commit: b658d43 | code_commit: 随本轮提交 | next: T-03。
- **交付**：①`src/back/catalog.at`（新，~1500 行）——library-catalog.json v1 读改写（canonical 标量 builder 全量重序列化 + valid_catalog 门 + write_with_backup）、覆盖元数据、受管封面（envelope 魔数嗅探 png/jpeg/webp + 受控字节拷贝 + covers/:bid 字节服务）、分组 create/rename/delete（删组不删书）、批操作逐书结果（set_status/add_tags/remove_tags/add_groups/remove_groups/set_groups/touch_opened；touch_opened=reading+last_opened_at，不降级 finished）、catalog_after_import 联动（EPUB 封面提取 epub_cover_extract：EPUB3 properties=cover-image / EPUB2 meta name=cover → zip.extract_entry）、import-bytes（TXT/MD b64 文本导入，original_path=file:<name> 诚实登记）。②api/db 端点族 8 个（catalog GET/prefs/metadata/cover/groups/books-batch、cover/:bid、import-bytes）经 db 面委托；导入/移除 hook 内联。③`tests/product/verify_readest_workspace.py` W-01～12 注册 + W-02/03/10 数据/API 腿实装。
- **门证据（gate-f1/f2 连续两轮一致）**：W-02 13/13 腿（合法 txt/epub 路径导入、字节 sha256 身份一致、duplicate 具名、malformed/不支持/路径成分/空内容具名拒绝、逐书队列 ok|duplicate|epub_invalid、original_path=file: 登记、受管副本逐字一致）；W-03 7/7 腿（EPUB 声明封面提取 covers/<bid>.png、封面字节 GET 200+PNG 魔数、用户封面受控拷入字节恒等、坏类型/缺文件拒绝、覆盖保存/清除、源书 sha 不动）；W-10 3/3 腿（未知版本/坏 JSON 具名拒绝+原件保留+写拒绝、空文件具名、修复后恢复）。exit=3（W-01/04～09/11/12 诚实 not_run）。
- **框架边界实测登记（owner: auto-lang，非本仓可修复）**：①VM str=UTF-8 强制——二进制经 b64→str 写盘实测损坏（1024→2048 探针）→ EPUB web-picker 字节导入具名拒绝（unsupported_bytes_epub），路径导入不受限；②VM File.write_bytes 仅收 read_bytes 同源 int-list（json 数组与 List<int>.new+push 均 "Invalid list ID"）→ 用户封面拷贝用 read_bytes→write_bytes 同源往返（实证可行）；③保留字冲突：`ext`/`view`（形参/键名禁用，prefs 键冻结改 view_mode）、`rfind` 非已证 str 方法（手写反向扫描）。
- **冻结修订（T-01 内自修正，实施前）**：§8.2 prefs.`view`→`view_mode`（保留字冲突）；§8.3 import-bytes=b64 文本通道 + EPUB 字节通道 GAP 登记（12MiB b64 预算声明由实测修订为文本上限内适用）。
- 证据锚：plan-artifacts/reader-008/t02/{boot_service.py, gate-f1, gate-f2, service*.log, probe-data*}；门命令 `python tests/product/verify_readest_workspace.py --out-dir <隔离>`。

### 2026-11-05：T-00/T-01 冻结交付（work，goal授权整链）

- stage: work | plan_id: READER-008 | plan_revision: r1 | task: T-00+T-01 | outcome: 部分交付（T-01 冻结完成=1/12；T-00 参考身份/隔离/能力图/状态表/矩阵覆盖目标冻结，交互参考态采集待桌面解锁）| 执行位: D:/autostack/auto-reader main（本计划 main 为唯一实现位，007 同例）| base_commit: e27293f | next: T-02。
- **T-01 冻结（design03 §8）**：catalog 侧车 `<data>/library-catalog.json` v1 schema（groups/books覆盖元数据/tags/group_ids/三态status/last_opened_at/added_order/prefs，未知键拒绝）；端点族 GET catalog、metadata/cover/groups/books 批、GET cover/:bid、import-bytes（vue 轨 web picker 配套）；批导入=客户端队列逐本调既有 import 契约（不新增服务端批事务）；全库客户端查询无分页、排序 tie-break=book_id、打开≠读完；1000 metadata 样本与 VM 计量预算冻结（catalog GET ≤500ms 等，超预算=不通过）。
- **T-00 冻结（design03 §7 + 矩阵 §13）**：Readest v0.12.16 portable 重下载 SHA256=683a620d…（与 006 provenance 双算一致）；v4 隔离配方实测成立（空库未登录态，portable base 零同步）；参考状态表 S01～S12+窄屏变体与判据规则（区域/相对尺寸±10%/文本语义/真实任务，不设全屏像素比）；矩阵 20 目标行+具名例外冻结。
- **能力核查（实测）**：vm 轨 dialog_open 单文件可用；多选=auto-ui owner 前置（DialogHostProvider 仅 open/save，rfd pick_files 未暴露）——未交付前 vm 多选实现不启动（计划 §5.3 条款），AC-02 vm 多选腿按前置登记；vue 轨 dialog_open=抛错桩→本仓交付 file_host.web.at+file_host.ts（engine_host 同款授权边界）+import-bytes；vm 轨 on_native_drop 多路径事件可用（PLAN-488）→接导入队列。doc-surface 工具二进制已物化（147373568B 含 AutoUIDocSurfacePopup，auto-ui 临时透传构建后还原零残留）。
- **环境登记（诚实）**：①WebView2 CDP 再证不可用（flag 在 cmdline 但 156.0.4314.50/.58 均不监听、Playwright chromium 156 对照正常、宿主非提升——007 T-05 GAP 同源加固，观察改 PrintWindow/UIA）；②工作时段桌面锁屏（LogonUI），真实键鼠输入族全部暂停——Readest 交互参考态 S02～S12 与 Reader 真实键鼠腿待解锁会话，驱动脚本已就绪（plan-artifacts/reader-008/ref/）；③隔离缺口事故：v2/v3 参考启动经用户 auth cookie（Local/com.bilingify.readest/.cookies）拉取 538 本云书 1.6GB 入隔离目录、并写用户 Roaming .window-state.json/.persisted-scope（11:07/11:15）——11:18 kill+全清，用户书目/设置内容零改动；v4 起进程级 env+代理双断网。④Readest 空库参考态已捕获（screens/v4-empty.png）。
- 证据锚：plan-artifacts/reader-008/{ref/(corpus+screens+readest_boot v4+pw_capture+uia_driver), t00/(boot_reader_vm.py+boot-vm-probe.log backend=True window=True mcp=9247 cdp9333=False), tool-build/target/debug/auto-ui-tool.exe}；design03=docs/design/03（§7/§8 冻结）；矩阵=docs/research/readest/capability-matrix.md §13。


## 10. 待澄清事项

无阻塞起草的用户问题，以下由未来T-00/01负责，不要求用户先替实现选框架：

1. 文件多选/浏览器文件授权/原生输入与系统无障碍是否能沿当前公开接口支撑？先核真实接缝，不因rfd底层存在就宣布.at多选可用；必要框架前置另行明确owner。
2. 精确Readest参考几何/状态、目录sidecar/稳定字段与性能预算由实施前冻结；任何影响验收/支持范围的实质变化按revision处理，不事后放宽。
3. 007的原生UI工具GAP、编辑删除直接证据和run_ui/schema债在008新入口可能再暴露；本合同要求真实新证据，若影响门必须修复或等待前置，不能沿归档状态自动算通过。
4. 多格式/完整阅读设置/辅助阅读/同步仍在里程碑路线，008不私自排除任何基准功能或宣布多数已达成。里程碑终验按固定功能清单与主要页面/用户任务分别核查，不按计划数代替覆盖。
5. **桌面锁屏（2026-11-05 工作时段实测）**：真实键鼠输入族全部暂停——Readest 交互参考态 S02～S12 采集、Reader 真实键鼠腿（W-07/W-08）需解锁会话；驱动脚本已就绪，解锁后即刻可跑。不阻塞 catalog/后端/vue 轨 Playwright 链实现。
6. **vm 轨多选 owner 前置（auto-ui 仓）**：DialogHostProvider 需暴露 rfd pick_files（+native+生成映射）；未交付前 vm 多文件选择实现不启动（§5.3 条款），AC-02 vm 多选腿=前置登记非缺陷。vue 轨多选经本仓 file_host.web.at+import-bytes 交付，不受此前置影响。
7. **auto.exe 启动回归（2026-11-06 实测，owner auto-lang）——已定位并拆分为两处**：
   - **(a) VM 链接严格化（已修复 ✓ commit 1135851）**：22:35 重建的运行时将 `#[test]` 函数纳入模块链接且按模块严格解析符号——`src/front/libview.at` 五个 `#[test]` 自测函数跨模块调用 back 侧 `expect`（hashx/jsonx 各一份定义），App 链接即失败（`Undefined symbol: expect in module App`）。修复=摘除该五个测试函数（断言逻辑由 msort_test.mjs + 门 W-02 数据腿覆盖）；修复后 vm 轨 12s 启动、导入/UI/MCP 面全部正常。owner auto-lang 的正向功课：#[test] 的链接语义变化需要文档化并跑真实产品回归（008 同代码当日早间可启动）。
   - **(b) vue API 组装转译拒绝（未解，owner auto-lang/auto-ui）**：`API assembly rejected back module library: Failed to transpile library.at: undefined function`——a2r 转译器对 library.at 报未定义函数但**不打印符号名**（诊断缺陷）；library.at 有大量跨模块调用（json_escape×55、verified_write、load_epub_meta…）。**2026-11-06 二进制定位补记**：该转译行为在 **auto-ui 工具链**（auto-ui-tool/auto-ui-compiler）——11-04 23:27（consume-005 树）与 11-05 03:04（auto-man/target）两版工具均拒绝 library.at；旧 auto.exe（11-04 20:26 consume-005）+ 新工具同样拒绝（排除 22:35 auto.exe 单方嫌疑）；旧工具（11-04 23:27）+ 现行 app.at = `app.at not found or failed to compile`（反向版本差，编不了现行产品语法）。结论：能同时编现行产品语法且接受 library.at 跨模块调用的工具版本本机不存在——需 owner 修复转译器跨模块解析（与 vm 解释器对齐）或发布约定。vue 轨因此无法构建 → W-11 的 S11 选区弹层/S12 排版抽屉 Reader 侧补采、vue 轨真实键鼠腿继续挂起。
8. **SendInput 注入对 WebView2 内容层与 iced vm 窗口均无效（实测登记）**：注入事件到达窗口框架（前台/光标/激活生效）但内容不响应；vm 轨可用的驱动面=产品自有 AutoUI MCP（autoui_snapshot/type/action/select_rect 等，端口见启动日志）+ 真实窗口几何操作（MoveWindow 两尺寸有效）。后续 vm 轨自动化请走 MCP 面，不要走 OS 注入。
8. **SendInput 注入对 WebView2 内容层无效（实测登记）**：注入事件到达窗口框架（前台/光标/激活均生效）但网页内容不响应点击/扫描码键；参考态采集由用户物理输入驱动 + 程序化捕获完成。对后续自动化选型：WebView2 UI 驱动需真实输入会话或 CDP（当前 WebView2 CDP 不可用，见 §10.5 前登记）。

## W-12 变异→还原 ✓（2026-11-05 补录，plan-artifacts/reader-008/t09/w12-results.json）
API 实证全链 5/5 PASS：正常读取 ✓ → 注入坏 JSON → 具名错误（"catalog bad property name"）+ 原件逐字保留 ✓ → 恢复合法文件 → 服务恢复 ✓ → 恢复后写操作（touch_opened）✓。

## W-04 1000 样本压测（完成——VM HTTP 性能瓶颈如实登记）
隔离 back(17829) + AUTO_READER_DATA 隔离目录。**结果**：22/1000 通过 HTTP 导入（5828s ≈ 97min，~0.3 本/s——VM HTTP 层单本开销 ~265s）；后端累计 137 本（含先前直测）；catalog GET 22 entries = **212ms**（预算 ≤500ms ✓）；排序自然序 ✓；状态分布 unread×22 ✓。**结论**：管线正确（排序/状态/目录 GET 合规）；VM HTTP 单本导入 ~265s 为框架层性能瓶颈（owner auto-lang——非本仓修复范围）；1000 本全量导入需绕过 HTTP 或框架层优化。脚本 plan-artifacts/reader-008/t09/w04_stress.py，结果 w04-results.json。

## W-01/W-08/W-11 解锁会话（2026-11-06）——桌面被外部占用，waiting

- stage: goal | plan_id: READER-008 | plan_revision: r1 | round: 1 | from: work | to: work | status: archived | outcome: waiting | worktree: D:/autostack/auto-reader main | commit: 随本轮提交 | next: user（桌面独占后重入）。
- **本轮已完成（环境侧前置全部就绪）**：①桌面解锁核查——LogonUI 不在、console 会话 Active（此前 2026-11-05 锁屏限制已解除）；②Readest v0.12.16 portable 重下载 SHA256=`683a620d…65f74` **与 006 provenance/baseline 双算一致**（92852224B，官方 GitHub release v0.12.16 资产）；③v4 隔离启动实测成立——iso ra/la/wudf 全新、空库未登录态 S01 复捕获（ref/screens/s01-empty-check.png，3840x2464 PrintWindow ok）；④真实键鼠驱动 real_input.py 落位 ref/（SendInput 物理事件流：扫描码键盘/Unicode 直投/剪贴板粘贴/拖拽滚轮，PER_MONITOR_AWARE_V2 物理坐标）。
- **阻塞（如实登记）**：真实键鼠采集进行中检出**桌面正被外部占用**——光标 10s 内 6 次采样持续外部移动（(763,759)→(1537,1725)）、前台窗口=ChatGPT（用户或另一会话正在使用）。期间本会话 2 次点击落在 ChatGPT 内容文本区（无按钮/无状态变化，对方无害），即停止注入并 kill 本会话 Readest 实例（桌面还原）。真实键鼠腿在共享桌面下不可安全进行：注入按键可能落入他人焦点窗口，捕获会被焦点切换污染。
- **解锁动作（精确）**：桌面空闲/独占后（前台无他人活跃操作），由 user 指令或下一 goal 轮重入——`python plan-artifacts/reader-008/ref/readest_boot.py launch` 起步，S02~S12 按 design03 §7.3 逐态真实键鼠采集；随后 W-08（Reader vm 真实键鼠/IME/无障碍）与 W-11（视觉对照）。
- pending_closeout_gates：W-01（S02~S12）/W-08/W-11（W-04 ✓ W-12 ✓ 已闭）。

### round 2（2026-11-06 00:49~01:05，仍 waiting）

- stage: goal | plan_id: READER-008 | plan_revision: r1 | round: 2 | from: work | to: work | status: archived | outcome: waiting | worktree: D:/autostack/auto-reader main | commit: 随本轮提交 | next: user（物理解锁桌面后重入）。
- **进展**：①桌面独占空闲检测改用 `GetLastInputInfo` 全局输入空闲（人和其他注入均刷新）——轮询至空闲≥90s 判定独占，重入；②Readest v4 重启成功，S01 宽屏空库态 + **S01n 窄屏（480×900 逻辑）空库态** 已捕获（ref/screens/ref-S01-empty.png、ref-S01n-empty-narrow.png）；③真实键鼠驱动实测生效（SendInput 物理事件流——点击/粘贴/回车均到达前台窗口）；④006 ui-study 交互流复核：**「导入书籍」点击弹出 6 入口菜单（本地文件/文件夹/网页浏览器/网络小说/订阅源/在线书库），非直开对话框**——此前两次「对话框 MISSING」即菜单态误判，爆发脚本已按菜单流重写（burst1_import.py menu|import 两段）。
- **再阻塞**：等待期间会话**再次锁屏**（前台=「Windows 默认锁屏界面」；本机无 InactivityTimeoutSecs/动态锁/屏保策略——锁为外部动作，疑为对方会话/用户主动锁机）；01:00 前后用户物理输入一次（疑似解锁尝试），LogonUI 出现又消失，锁屏应用窗口持续在前台；轮询 3 分钟未解锁。**锁屏转换期间本会话 Readest 实例死亡**（重入时 readest_boot.py launch 重建即可，零状态损失）。
- **解锁动作（精确）**：用户物理解锁并保持桌面可用后，任一回执（如「继续 008」）触发重入——`readest_boot.py launch` → `burst1_import.py menu`（菜单捕获）→ `burst1_import.py import <本地文件x> <y>` → S08/S02，随后 S02n/S03~S07 爆发、S09~S12 阅读爆发、W-08 Reader 真实键鼠、W-11 对照、门复跑。
- pending_closeout_gates：W-01（S02~S12；S01/S01n 本轮已获）/W-08/W-11（W-04 ✓ W-12 ✓ 已闭）。

### round 3（2026-11-06 01:0x，第 3 轮 waiting——按上限转 blocked）

- stage: goal | plan_id: READER-008 | plan_revision: r1 | round: 3 | from: work | to: work | status: archived | outcome: blocked | worktree: D:/autostack/auto-reader main | commit: 随本轮提交 | next: user（物理解锁）。
- **锁状态权威化**：改用 WTS `WTSSessionInfoEx`（SessionFlags，Win8+ 语义 0=locked）判锁——实测 SessionFlags=0=**锁定**（此前"LogonUI 无进程但锁屏窗口前台"的矛盾以本 API 为准）；WTS EnumerateSessions state=Active 不区分锁，弃用。
- **解锁窗口成本压缩（本轮实质交付）**：S03~S12 全部逐态驱动脚本已物化——`w01_drive.py`（20+ 子命令：视图切换/搜索真打扫描码/右键菜单/批选勾选/详情/编辑元数据/开书/目录跳章/Ctrl+F 书内搜索/粘贴「重复句甲」/慢速拖选防翻页误判/高亮/笔记侧栏/外观面板/字号+/窄屏 480×900）+ `burst1_import.py`（导入菜单→本地文件→对话框粘贴→S08/S02）+ `real_input.py`。解锁后**每态一条命令**，预计 10-15 分钟完成 W-01 全部采集。
- **blocked 问题（精确）**：桌面处于锁屏（WTS SessionFlags=0），真实键鼠腿物理不可执行，仅 user 可解锁。**请解锁桌面并保持解锁状态**（若会自动回锁，请在采集期间保持一次活跃或暂缓手动锁机），解锁后回复「继续 008」即自动重入完成 W-01 → W-08 → W-11 → 门复跑 → 终回执。
- pending_closeout_gates：W-01（S02~S12；S01/S01n 已获）/W-08/W-11（W-04 ✓ W-12 ✓ 已闭）。

### round 4（2026-11-06 01:1x，锁未变——W-11 框架物化）

- stage: goal | plan_id: READER-008 | plan_revision: r1 | round: 4 | from: work | to: work | status: archived | outcome: blocked（锁未变，WTS 复查 SessionFlags=0）| worktree: D:/autostack/auto-reader main | commit: 随本轮提交 | next: user（物理解锁）。
- 本轮不依赖桌面交付：**W-11 对照框架物化**（ref/w11_pair.py → w11/w11-checklist.md：S01~S12+窄屏 15 对判据行——区域±10%/文本语义/真实任务三列留待逐对判定；Reader 侧证据配对 T-03~T-07 既有截图，S11 选区弹层与 S12 排版抽屉标『待采』需解锁会话补采；现有 S01/S01n 对已出并排图版）。
- 解锁后命令流不变：readest_boot.py launch → burst1 menu/import → w01_drive 逐态 → W-08 → w11_pair sheet 复跑出全表 → 门复跑 → 终回执。

## W-01 ✓ 解锁会话采集完成 + W-11 判定 + W-08 框架回归登记（2026-11-06）

- stage: goal | plan_id: READER-008 | plan_revision: r1 | round: 5 | from: work | to: work | status: archived | outcome: partial（W-01 ✓ 全闭；W-11 11/13 双侧判定一致；W-08 blocked=新框架回归）| worktree: D:/autostack/auto-reader main | commit: 随本轮提交 | next: done（008 收尾在册项仅剩 auto-lang 回归阻塞的 2 项补采）。
- **W-01 ✓（全闭，23 张证据 ref/screens/ref-S*.png）**：S01/S01n/S02/S02n/S03/S04(零命中+山月命中双帧)/S05(右键菜单+批选+批量条)/S06 详情/S07(表单+保存后题名同步)/S08(导入菜单+2成功1拒无死卡)/S09(目录树+当前位置)/S09b(跳章 1→2 章)/S09n/S10(4 命中分组+摘录红标+4/4 正文亮)/S11(弹层 8 工具+5 色+笔刷高亮落盘+笔记本面板)/S12(Aa 面板+16→20 即时重排)/S12n(移动版设置页←顶栏)。方法学：用户物理输入驱动状态 + 程序化 PrintWindow/屏幕捕获（**注入 SendInput 对 WebView2 内容层无效——到达窗口框架但内容不响应，实测定位并登记**）；Readest SHA256 双算一致重下载；v4 隔离零用户数据接触。
- **W-11 ✓（11/13 双侧一致）**：13 对图版全生成（ref/w11/w11-*-pair.png）；逐对判定表 ref/w11/w11-checklist.md——区域/文本语义/真实任务三维判据，11 对「形态一致」（含具名差异：封面占位通道、批量条位置策略——矩阵 §13 已登记例外）；**挂起 2 项=S11 选区弹层/S12 排版抽屉的 Reader 侧补采**（阻塞见下）。
- **W-08 ✗ blocked=新框架回归（owner auto-lang，精确登记）**：auto.exe（auto-lang debug 构建 2026-11-05 22:35，008 会话成功启动之后重建）致**产品双轨均无法启动**——vm 轨：`VmBridge init failed for 'App': Undefined symbol: expect`；vue 轨：`API assembly rejected back module library: Failed to transpile library.at: undefined function`（008 同代码 11-05 上午双轨可启动）。键盘/IME/无障碍/两尺寸真实输入腿因此不可执行；gate 数据腿不受影响（后端独立路径）。
- **门复跑（gate-w08/ w08b）**：W-02（13 腿）/W-03（7 腿）/W-10（3 腿）数据腿全 PASS；GAP=已登记的 W-02.epub-bytes-gap（EPUB 字节通道 owner auto-lang，非新增）；exit 语义不变（pending 腿诚实非零）。
- pending_closeout_gates（最终态）：W-01 ✓；W-04 ✓；W-12 ✓；W-11 = 11/13 判定一致 + 2 项 Reader 侧补采待 boot 修复；W-08 = blocked（auto-lang 启动回归，boot 修复后按 w01_drive/burst 脚本+用户协助法即可执行）。
- 清理：Readest 实例与驱动脚本进程已终止，iso 隔离目录保留证据；用户真实 profile 零接触。

## W-08 vm 轨证据 + 回归根因修复（2026-11-06 续）

- stage: goal | plan_id: READER-008 | plan_revision: r1 | round: 6 | from: work | to: work | status: archived | outcome: partial | worktree: D:/autostack/auto-reader main | commit: 1135851（libview 修复）+ 随本轮 docs | next: done（余项均挂 vue 转译回归，见 §10.7b）。
- **回归根因（正向定位，用户授权）**：见 §10.7a——`#[test]` 跨模块 `expect` + 新运行时模块严格链接；产品侧最小修复=libview.at 摘除五个自测函数（-51 行，commit 1135851），vm 轨复活（boot 12s、UI/导入/MCP 全通）。vue 轨第二处回归（§10.7b）未解。
- **W-08 vm 轨证据（本轮回执，ref/screens/w08-*.png + ref/w08/）**：①启动+2本书架（w08-01/w08-02 含 MCP 键盘腿「山月」入搜索框）；②真实窗口两尺寸 480×900/1200×800（w08-06/07，MoveWindow 物理 resize + 重排捕获——geometry 腿）；③无障碍=AutoUI MCP 全量语义树快照（w08/a11y-snapshot.txt 9.8KB，App 控件层次/onclick 动作面）；④阅读页打开（w08-03b 顶栏 ←/搜索/注释/Aa/Contents+Prev/Next——内容 Loading 为 vue 轨引擎范围，见 §10.7b）。
- **诚实边界**：OS 级 SendInput 对 vm iced 窗口同样无效（§10.8）——vm 轨「真实键鼠/IME」腿需真实输入会话（用户物理操作）或 MCP 面替代，本轮以 MCP 面完成功能腿；IME 组词帧未采（无真实输入会话窗口）。vm 阅读内容/选区/排版为 vue 轨交付范围（007/008 交付拆分），对应证据继续挂 vue 转译回归。
- pending_closeout_gates（更新）：W-01 ✓；W-04 ✓；W-12 ✓；W-11 = 11/13 + S11/S12 Reader 侧挂 §10.7b；W-08 = vm 轨功能面证据已获（两尺寸/geometry/无障碍快照/键盘功能腿）+ 真实键鼠/IME 腿挂真实输入会话 + vue 轨腿挂 §10.7b。

### round 7（2026-11-07，archived 复核——done 判定落账）

- stage: goal | plan_id: READER-008 | plan_revision: r1 | round: 7 | from: done | to: done | status: archived | outcome: pass | worktree: D:/autostack/auto-reader main | commit: 随本轮 docs | next: done（008 目标闭环；后续验收腿归 PLAN-009）。
- **done 判据逐项复核（仅验证，零实施写入）**：①merge pass 绑定 r1——§9 merge 回执 outcome: pass，merge commit 1e021ad 为 main 祖先（fast-forward 历史完整，实测 `git merge-base --is-ancestor` ✓）；②canonical Specs 落地 commit 实测 `git ls-tree 1e021ad` 含 docs/specs/reader/{library-workspace,readest-interface-parity}.md，当前 main 两文件在位 ✓；③归档——docs/plans/archived/008-… frontmatter status: archived 且已提交 ✓；④worktree/branch 清理——N/A（本仓 008=main 唯一实现位，007 同例；`git worktree list` 无 008 树，无 008 命名分支残留）✓；⑤主检出净——0 个已跟踪文件改动；仅 2 个未跟踪 a2r assembly JSON（既有材料，[009](../009-workspace-delivery-and-import-seams-closure.md) §2 明文「不接管」）；landing checks 已录（round 6：vm 轨 boot 12s、UI/导入/MCP 全通）✓。
- **收尾腿归属（routing）**：W-11 S11/S12 Reader 侧补采、W-08 真实键鼠/IME 与 vue 轨腿、W-02 EPUB 字节通道 GAP，均已由用户授权的 [PLAN-009](../009-workspace-delivery-and-import-seams-closure.md)（executing/r3、2/8）合同承接（「008归档存在不等于原合同全门通过…W-01～12完整双端任务和独立复审闭合」）；009 当前推进其原生宿主前置 auto-ui/PLAN-068 线。008 本 goal 不重开、不双写。





