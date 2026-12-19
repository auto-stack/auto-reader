# AutoReader 路线图：覆盖 Readest 的能力与界面

更新：2026-12-13；Readest coverage v8。保留文件名以兼容旧链接，以下是当前里程碑路线，不承诺所有能力在一个版本或一份计划中交付。

## 1. 目标与当前决策

本里程碑目标是复刻 Readest 的大多数已发布能力及主要界面。功能覆盖、界面交互和平台实证分别验收，不能以引擎能显示正文、换一套颜色或完成若干计划代替产品覆盖。

**READER-012 已核实可行性，当前核对 T-01 前置。** Reader 核实受管原件和页定位，Notes 保存共享正文与来源。009、010、011、013 已按各自范围交付。设计分工见[FeaturePack 影响核对](design/05-notes-featurepack-plan-impact.md)。

[执行顺序与状态表](design/06-reader-notes-execution-sequence.md)列出交付提交、历史限制和当前前置。[READER-014](reports/reader-014-autodown.md) 已交付本地书包、通读和学习卡。

## 2. 已交付基线与证据边界

| 工作 | 交付事实 | 适用边界 |
|---|---|---|
| [001 真实书库](plans/archive/001-real-library.md)、[002 本地注释](plans/archive/002-reading-annotations.md)、[003 最小 EPUB](plans/archive/003-epub-reflow.md) | 受管书籍、TXT/MD、最小 EPUB、搜索/注释/导出与恢复 | 旧计数差异保留，不将历史文本行阅读器当作当前 EPUB 产品面 |
| [004 测试归属](plans/archive/004-reader-test-ownership-migration.md)、[005 独立阅读](plans/archive/005-standalone-epub-and-ui-acceptance.md) | 应用自有驱动、图片/链接/脚注与双端基础门 | 旧原生工具缺口按当时证据解释，不能泛化成新界面已经通过 |
| [006 Readest 调研](plans/archive/006-readest-deep-research.md) | 固定 v0.12.16（3cc39ad7）；257 行发布对照、源码/UI研究与路线建议 | 盘点完整不等于每行均实机通过；原始 plan-artifacts 已清理，研究摘要仍在 |
| [UI026 探针](https://github.com/auto-stack/auto-ui/blob/master/docs/plans/archived/026-reader-engine-embedding-and-locator-probe.md) | 指定 Vue 全链与原生嵌入实验 | 有条件 go 的历史结论保留，原生后继由029承担 |
| [UI029 接缝收口](https://github.com/auto-stack/auto-ui/blob/master/docs/plans/archived/029-reader-native-input-and-surface-closure.md) | 归档路径在案；landing 65bb455f；独立复审与交付由007 T-00核实（其记录12/12） | 这是已交付依赖，归档头部execution_done/10/12仍滞后；旧executing/9/12导航失效，不代表未来全部UI能力已具备 |
| [007 正式 EPUB 产品化](plans/archive/007-epub-product-reader-and-locator-compatibility.md) | 独立 review pass、产品阅读面和 Locator 兼容落地；归档链5000d89/4c93d1d | 头部12/13与归档回执计数不齐，不据计数重判交付；直接编辑/删除及原生 UI 自动化证据仍有具名边界 |
| [008 主界面与书库](plans/archived/008-readest-workspace-and-library-parity.md) | 已有书库/详情/批操作实现，main归档记录在案；头部archived、9/12 | T-10同会话自审、聚合exit3及必需腿未运行/字节与多选缺口；不认定双端全门和独立终审已经通过，009收口 |
| AutoOS/059 主题采纳 | 官方 themes 快照、宿主 family+mode 跟随与正文配色优先级 | 008必须沿用[主题合同](specs/theme-adoption.md)，不另造主题系统 |

007最终复审绑定source 14b818f；gate-final4 31 PASS、verify_epub 22/22、auto test 7/7、standalone Vue 28/28、verify_local Vue 50/50及 oracle-b headed smoke 的适用范围见归档。原生工具/CDP、schema drift、run_ui 生命周期限制不能因此自动转绿。008受影响的新入口必须生成新证据；旧工件缺失时重建，不引用已删除文件作为当前可查证据。

现实现以 [Specs](specs/reader/epub-engine-reading.md)与代码为准；若历史头部仍有 review pending 等滞后文案，以具体独立复审/交付记录区分。新计划仅提出 Spec 增量，不在起草阶段修改 canonical Spec 或改写旧合同。

## 3. 正式后继计划与依赖

| 顺序/计划 | 范围和退出结果 | 前置/下一入口 |
|---|---|---|
| [009 交付与导入接缝收口](plans/archived/009-workspace-delivery-and-import-seams-closure.md) | 两端真多选/EPUB与封面字节保真、1000 metadata、W-01～12完整视觉/任务和独立复审；Spec与交付事实一致 | 已交付 ffde2bf，转交项见 §12.2 |
| [010 排版、图片与阅读控制](plans/archived/010-reading-typography-and-controls-parity.md) | 字体/数值排版/1-2-4栏/出版方样式、全局与书级偏好、图片查看保存及常用控制；重排保持原文 | 已交付 9e89fce |
| [011 标注、笔记本与互操作](plans/archived/011-annotations-notebook-and-interoperability.md) | range样式、本书笔记视图与旧本地兼容；共享编辑/正文/revision/查询/回导走Notes，保原功能目标 | 已交付 ebd62c8，依赖 NOTES-008 8a6b623 |
| [012 PDF正式阅读与页定位](plans/012-pdf-product-reading-and-page-locators.md) | PDF离线依赖、缩略图/目录/缩放/单双页、文本选择搜索标注、页书签/typed locator与冷恢复 | 执行中 r2，1/8，等待框架交付及服务与授权核对 |
| [013 EPUB共享笔记首包](plans/archived/013-notes-featurepack-host.md) | 新共享笔记捕获、同组件编辑、按书分页、基础高亮/精确回访、草稿/回执 | 已交付 5a6415a，OS-067 按 013 T-08 证据边界联合收口 |
| [014 书包与学习卡](plans/archived/014-autodown-books-and-card-reading.md) | 十二部经典、通读、章卡切换、原文定位和修订回访 | 已交付 cbd2f57，r2、5/5。见[独立复审](reviews/reader-014-r2.md) |


### 后续尚未取号的工作包

1. **CBZ/漫画与更多格式**：以012的固定版式契约为基础，单独交付页序/单双页/RTL/webtoon/缩放和恢复；再MOBI/AZW3/FB2/HTML等，逐格式核阅读/选区/标注深度，不只扩后缀。
2. **辅助阅读与剩余阅读增强**：词典/百科/Web/翻译/AI公共查询（明确加入笔记才保存至Notes）、TTS播放/声音/文本跟随/恢复、双书对照；阅读统计、CJK/竖排/ruby、复杂表格公式、快捷键自定义等按矩阵剩余差距分包。可按稳定接口与格式计划穿插，仍保持单写者。
3. **高级书库、书源与备份**：嵌套/智能分组、更多排序/丛书、文件夹/网络导入、OPDS/calibre/自建源、传输及本地备份迁移，补取消/离线/重复/恢复。
4. **同步及生态**：书籍/位置/偏好队列、离线/冲突/重试、自托管/第三方适配；共享笔记正文队列由Notes负责，Reader只同步自身阅读/来源/样式数据。先有备份与身份/冲突协议，再真实服务成功链，账号入口不计同步可用。
5. **终验与发布**：逐行重核固定发布矩阵和所有主要界面/任务、双端/升级/错误/恢复；Notes/Jade及OS精确组合pin按系统协同交付；共享正文归Notes，阅读数据归Reader。

上述候选仍属于本里程碑，是否落地以各自产品验收为准。

## 4. 交付边界与当前 PDF 前置

008的归档、Spec delivered头部和实际验收须分开：归档T-10明确同会话自审，不是原合同要求的独立上下文；work回执是21 PASS+1 GAP、9个not_run、exit3。W-12后补是API坏JSON/恢复5/5，尚不代表完整双端旧门/错tool/UI变异。W-04实际22/1000经HTTP，212ms为22条catalog；累计137本也不能替代1000条真实全库验证。旧回执将它们称完成的概括不覆盖具体缺证事实。

009 按 r4 收口，交付 ffde2bf。传输复验 30/30，合并组合复验仍有 43 项失败记录。按归档 §12.2 查对应责任方和后续实测，不能从归档直接推定原始视觉、性能与输入目标均通过。

012 的 T-00 已经用 AutoWeb rust_sidecar 在生成服务中复算受管 PDF 的页、原文与坐标。从书架进入 PDF，Notes 主界面改文后重开能回到第 2 处同文。两次退出均已撤销会话，桌面单轮达标，仍有超时。[AutoUI PLAN-216](../../auto-ui/docs/plans/216-reader-ace-vue-routes-and-document-surface.md) 的候选工具已生成四个 Vue 路由并接通文档端口。取得交付并通过双端整链验证后再冻结格式、定位与资源限额，保留坏样本、旧格式和 D-05 的 Notes 主界面回访。

## 5. “大多数能力及界面”的里程碑终验

固定功能基线仍为[矩阵](research/readest/capability-matrix.md)257行发布能力（259减2），候选/主分支/code-only与已发布分开。各计划在T-00逐项冻结本期RDT子范围，简单分组不计嵌套智能规则整行完成，新增入口不计底层功能新增。每批交付后以实际证据更新状态；102行旧待验证和4行待裁定排除不能沿用为当前实测结论，更不能擅自剔出分母。

界面单列页面—状态—操作对照表，覆盖书库/阅读器/目录/检索/笔记/偏好/多格式/辅助阅读/源与同步设置。截图与可执行任务同时成立才算通过。允许AutoOS宿主主题、平台字形与必要导航差异，但差异须解释，不以品牌色掩盖层级、密度和流程缺失。

“大多数”尚无用户裁定的数值比例；不擅自设50%即达标。本路线先推进明确范围，各批次按实际交付补齐固定分母、各域及主要界面的里程碑完成目标和具名例外，需用户裁定的部分单列，后续扩展前解决；不能最后改口径。服务条件受限、Linux发行版前置、移动/电子墨水适配分别列出，不把无法体验等同支持或自动排除。里程碑不能仅凭009～012完成、计划数量或归档状态宣布完成。

## 6. 工程与兼容纪律

书库、book_id/source_hash、受管原件和annotation_id归Reader；EPUB引擎/Locator v1-v2兼容沿007合同，TXT/MD保留。008已引入library-catalog.json v1；坏数据不伪装空库，不破坏原书及注释。010偏好、011旧本地样式/共享笔记映射、012页锚及Notes来源版本分别先冻结兼容协议。应用业务保持.at，不手改生成Rust/Vue。

UI拥有宿主/输入/桥/生命周期，Reader拥有产品UI/业务/数据/验收，语言/网络缺口按实测owner另立前置。跨仓按环境覆盖→兄弟clone→主检出解析，禁止junction/symlink；非框架修改不跑auto-lang cargo/docs_gen。Readest检出仅作固定版本只读研究，运行时不依赖它。

Notes 首包已由 OS-067、NOTES-006 和 READER-013 联合收口。Jade 知识组织及全量旧库迁移另期。应用交付与 OS 组合版本更新分开处理。

[README](../README.md) · [规划入口](README.md) · [总设计](design/01-product-design.md)
