---
plan_id: READER-015
status: execution_done
feature_name: 专业阅读体验与排版
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-23
plan_revision: 1
current_step: 7
total_steps: 10
base_branch: main
base_commit: a882a1728a06a75c6fd1da39be767c05bafceb91
depends_on: [READER-010, READER-011, READER-012, READER-014]
supersedes_spec_components: [docs/specs/reader/reading-preferences.md, docs/specs/reader/epub-engine-reading.md, docs/specs/reader/pdf-reading.md, docs/specs/reader/readest-interface-parity.md, docs/specs/reader/notes-featurepack-host.md]
new_spec_components: [docs/specs/reader/reading-sessions-and-statistics.md]
touched_goals: []
---

# READER-015 · 专业阅读体验与排版

## 0. 变更摘要

合并阅读打磨、专业排版、双书与统计。保留 010 的全局和本书偏好、011 的范围批注、012 的 PDF 物理页和 014 的卡片定位。先核实 009 转交的 43 条历史验收记录，再补当前版证据。以下均为拟实施合同，尚未改变产品。

## 1. 目标

读者在同一处引文切换直排、繁简、字体和夜读，重开仍可回到原句。需要对读时，左右两本书各自记住位置。需要专注时，键盘、标尺、自动滚动和朗读不争抢输入。读完能核对今天的有效阅读时间。PDF 可稳定浏览更大的实书并保存跨页原文。

## 2. 架构方案

- 阅读页持有窗口和面板。新增每个阅读窗格独立的会话，键为 `book_id + source_hash + pane_id + session_id`。命令与回执再带递增序号，切书先撤销旧窗格的定时器、事件、工作线程及待写进度。首版同一本书只开一个可写窗格。
- 统一的偏好解析产出重排、固定版式和普通文本各自可消费的设置。变换只作用于显示。原件、引用和检索依据继续由 Reader 服务核验。Notes 保有正文、草稿、修订和共享回执。
- 015 维护阅读页、焦点和会话接口。016 提供格式能力，017 接收选区、朗读及暂停事件，018 处理笔记和书库统计入口，020 处理跨端，021 核设备输入及全局体验。各方先冻结调用样例，各自实现独立模块。`reading_page.at`、`library.at`、引擎适配器、宿主路由和资产清单按文件串行集成，每次更新重测共同路径。

## 3. 技术栈

Reader 的 `.at` 服务与 AutoUI 页面，离线 Foliate 3d794195、PDF.js 6.2.108、Hayro 0.7 原件核验。Vue 与 Windows 原生 VM 的 AV / WebView2 都要实际展示正文。沿用 [主题合同](../specs/theme-adoption.md) 的宿主外壳与正文纸色分层。工具和图像只用于研究与测试。新增简繁转换、字体容器、公式或代码渲染依赖先记录版本、许可、离线资产和替换边界。

## 4. 需求分析与背景调查

依据 [产品设计 §3～7](../design/01-product-design.md)、[跨计划设计](../design/10-readest-delivery.md)、[路线 015](../roadmap-v0.6.md#reader-015)、[能力分工](../research/readest/ownership.md#reader-015)、[固定版对照](../research/readest/capability-matrix.md) 和 [009 §12.2](archived/009-workspace-delivery-and-import-seams-closure.md)。用户要求为七项计划标明源码参照，设计图集中留存并先于 UI 实施。本次仅编制计划，后续按已授权范围在 Reader 和必要依赖仓工作，不推送。主检出只记计划，共享仓其他改动原样保留。

- [阅读页](../../src/front/pages/reading_page.at) 的 `.PrefEnum`、`.PrefReset`、`.ToggleHelp` 已连通偏好和帮助，CJK 槽有状态显示。现有泛用纸色和 TXT/MD 档位需保留。[引擎适配器](../../src/assets/engine-assets/engine-adapter.js) 的 `onKey` 只处理方向和翻页键，`prefsCss` 关掉强制覆盖仍会生成段落规则。
- [PDF 服务](../../src/back/reader_pdf/engine.rs) 目前限 16 MiB、512 页，`check_range` 按单页复算。外层 [书库](../../src/back/library.at) 和 [上传](../../src/back/uploads.at) 还有传输限制。[012 终审](../reviews/reader-012-r2.md) 仅证明当时的 34 项，桌面回访 9.9804544 秒接近 10 秒限时。011 旧原生界面跳过项须在当前宿主复测。
- Readest 只读基准为 v0.12.16，提交 `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3`。下表链接直达该提交的函数或调用处。行为和测试思路可借鉴，React、Tauri、账户及其存储结构不直接接入 Reader。仅按固定版本的已发布功能计数，新增体验另记。

## 5. 详细设计

[图 16 排版细节](../design/reader-ui/16-layout.png) · [按操作放大](../design/reader-ui/index.html#16-layout)。左上、右上、左下、右下依次为宽表与公式、跨页标注、纸色编辑、窄窗切书。V-03 用宽表与公式核对横向浏览和重排。V-07 按同一条跨页批注检查起止原文，不能产生两条重复记录。V-01 检查自定义色取消后恢复原值。V-05 在窄屏切换两本书，无法恢复的一侧支持手动定位。

### 设计图与交互

[统一图册](../design/reader-ui/index.html#08-reading) · [08 专业阅读](../design/reader-ui/08-reading.png) · [03 正文](../design/reader-ui/03-reading.png) · [04 工具](../design/reader-ui/04-tools.png) · [05 PDF](../design/reader-ui/05-pdf.png) · [07 夜读](../design/reader-ui/07-night.png)。

| 对应区域 | 实施前要标定的交互 | 用例 |
|---|---|---|
| 08 左上、03、04 | 直排、字体与版式预览，切换方向或取消后原句位置，抽屉关闭后的焦点 | V-01～03 |
| 08 右上、05 | 第二本书的入口、活动窗格、滚动联动开关和窄窗切书，PDF 工具只影响当前文档 | V-05、07 |
| 08 左下 | 按日期核对时长、书目明细、空日与清除确认 | V-06 |
| 08 右下、07 | 专注模式的进入、暂停、退出，夜读下的标尺、快捷键和翻页热区 | V-04、08 |

所有新增或改版状态先用内置生图工具出稿，集中存到 `docs/design/reader-ui/`，在图册登记提示词、适用状态和版本，并在本节引用后再写界面。图 16 补充宽表、公式、跨页浮条、颜色编辑与窄窗恢复。其余未覆盖状态按同一规则补图。参考真实书的文字、控制命名及可达路径以本节和实际数据为准。验收另存实机截图与操作证据。

补充图 [23 阅读细节补充](../design/reader-ui/23-reading-states.png) · [图册定位](../design/reader-ui/index.html#23-reading-states)（分支 `codex/reader-015-dev` 先行提交，merge 后入主检出路径）：左上对应 V-01/V-02 的 TTC 字面/WOFF2、缺失字体回退、简繁与横竖排/方向预览及取消零写入；右上对应 V-04 的阅读标尺、单源自动推进、互斥与退出路径；左下对应 V-06 的空日、按书明细与可取消清除确认；右下对应 V-07 的跨页浮条拒绝后草稿保留、零部分写入和大书导入限额反馈。本运行时未暴露 imagegen 工具，图 23 按 08/16 同一视觉 token 用 HTML/CSS 原型渲染并在图册 README 与 `plan-prompts.json` 明示非 AI 生图，其余既有生图稿原样复用。

### Readest 调用路径与 Reader 落点

编号均省略 `RDT-`。表中 `app/reader`、`utils` 等路径相对于上游 `apps/readest-app/src/`。Reader 端前端目录为 `src/front/pages/`，服务为 `src/back/`，引擎为 `src/assets/engine-assets/`。

| 功能与对照行 | Readest 要跟读的调用 | Reader 的具体实现与差异 |
|---|---|---|
| 全局与单书、栏宽、栏高、滚动重叠、百分比页边距和重置 C02-001～006、009～011、037、057～058 | [LayoutPanel 的分页器属性 · LayoutPanel.tsx L294](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/settings/LayoutPanel.tsx#L294) → [setViewSettings · readerStore.ts L425](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/store/readerStore.ts#L425) → [FoliateViewer 重排 · FoliateViewer.tsx L1019](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/FoliateViewer.tsx#L1019) | `reading_page.at` 的 `.PrefInt/.PrefScope` → `prefs.at` 的 `valid_values_doc/build_effective/prefs_reset_json` → `engine-adapter.js` 的 `prefsAttrs/applyPrefs`。书级 > 全局 > 旧态 > 默认，取消覆盖时真正移除相应段落规则。保留窄窗自动降栏。V-01 |
| 字体、主题、纹理与 CSS C02-007～008、012～016、035～036 | [ThemePanel · ThemePanel.tsx L50](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/settings/ThemePanel.tsx#L50) → [getStyles · style.ts L1115](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/style.ts#L1115)，另查 [AtmosphereOverlay · AtmosphereOverlay.tsx L7](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/AtmosphereOverlay.tsx#L7) | `.PrefFontImport` 与 `prefsFamilyChain` 接独立 CJK 字体、TTC 字面选择及 WOFF2。正文编辑前景、背景、纹理，允许局部样式预览和还原。氛围层仅播放主动选择的本地媒体，失焦暂停。拒绝未经许可的外部资源与活动脚本。应用外壳沿用宿主主题，三层 CSS、云字体和脚本执行单列差异。V-01 |
| 直排、RTL、简繁、注音、割注、边框与对话 C02-021～024、051、056 | [getDocTransformHandler · FoliateViewer.tsx L315](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/FoliateViewer.tsx#L315) → [transformContent · transformService.ts L4](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/transformService.ts#L4) → [simpleccTransformer · simplecc.ts L4](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/transformers/simplecc.ts#L4)、[warichuTransformer · warichu.ts L127](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/transformers/warichu.ts#L127)，核 [getPageProgressionRTL · document.ts L682](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L682) | 在 `engine-adapter.js` 的文档装载与 `canonicalQuoteOfRange` 之间新增显示区间到原文节点的映射。正文变体、注音与标点不重写原件。按书写方向调整键盘、进度和边框。映射歧义提示重新选择，不将显示字串写成原文。V-02 |
| 图片、宽表、代码、公式、脚注和目录 C02-017～020、025～026 | [ImageViewer · ImageViewer.tsx L41](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/ImageViewer.tsx#L41)、[handleTablePress · FoliateViewer.tsx L669](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/FoliateViewer.tsx#L669) → [TableViewer · TableViewer.tsx L19](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/TableViewer.tsx#L19)，另查 [manageSyntaxHighlighting · highlightjs.ts L46](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/highlightjs.ts#L46)、[parseNoteMarkdown · noteMarkdown.ts L27](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/noteMarkdown.ts#L27)、[FootnotePopup · FootnotePopup.tsx L73](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/FootnotePopup.tsx#L73) | 在 `viewerOpenAt` 旁增加反色、图像操作、隔离的宽表视图和脚注浮窗。目录显示层级与当前章。只处理代码文本和受限数学标记，失败显示原式。上游公式证据限笔记，正文 MathML 另做 Reader 用例，笔记渲染与 018 同测。V-03 |
| 翻页、手势、快捷键 C02-027、038～041、059 | [KeyboardShortcutsSettings · KeyboardShortcutsSettings.tsx L53](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/settings/KeyboardShortcutsSettings.tsx#L53) → [processKeyEvent 调用 · useShortcuts.ts L110](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useShortcuts.ts#L110)，[shouldClaimTurnGesture · turnGestureArena.ts L48](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/turnGestureArena.ts#L48) → [applyPageTurnAttributes · useCapturedTurn.ts L92](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useCapturedTurn.ts#L92) | `settings.at` 管理绑定、冲突与还原。`onKey` 及 PDF 按键处理共享动作表。输入框、IME、选区和拖图优先。验证关闭、推移、滑动和翻卷，低动态偏好停动画。V-04 |
| 沉浸、进度、续读 C02-030～031、045、048 | [StickyProgressBar · StickyProgressBar.tsx L19](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/StickyProgressBar.tsx#L19)、[openLastBooks 分支 · page.tsx L780](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/page.tsx#L780) → [useProgressAutoSave · useProgressAutoSave.ts L9](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useProgressAutoSave.ts#L9) | `bookshelf.at` 启动时按用户设置恢复上本书。`reading_page.at` 增页眉脚字段、章刻度、剩余量和全屏退出。不可用的系统信息留空。关闭或切书前刷写可核验锚点，书已移除时回书架。V-04 |
| 专注 C02-052～055，跨引 C05-025～028 | [buildLineBoxes · readingRuler.ts L78](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/readingRuler.ts#L78) → [snapReadingRulerToAnchor · readingRuler.ts L345](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/readingRuler.ts#L345)，[useParagraphMode · useParagraphMode.ts L45](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useParagraphMode.ts#L45)、[RSVPOverlay · RSVPOverlay.tsx L203](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/rsvp/RSVPOverlay.tsx#L203)、[useAutoScroll · useAutoScroll.ts L41](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useAutoScroll.ts#L41) | 新增 `reading_focus.at` 和正文层行框接口。标尺贴合可见列，逐段与速读按原文位置推进，自动滚动支持调速和暂停。重排后重新取行框。只有一个自动推进源，朗读接管先暂停。V-04 |
| 双书 C05-023 | [appendBook · useBooksManager.ts L47](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useBooksManager.ts#L47) → [setParallel · parallelViewStore.ts L14](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/store/parallelViewStore.ts#L14) → [docRelocateHandler · FoliateViewer.tsx L612](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/FoliateViewer.tsx#L612) | 阅读页双窗格各用独立 `reader_session_put`，焦点决定键盘目标。默认独立，用户明确选择对应章节才能联动。上游章节内比例仅作导航建议，目标窗格重新取真实锚，禁止回声。跨格式 EPUB/PDF 是额外验证项。V-05 |
| 时长与日历 C05-024 | [ReadingStatsTracker · ReadingStatsTracker.tsx L29](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/ReadingStatsTracker.tsx#L29) → [TrackerCore.onPage · trackerCore.ts L29](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/statistics/trackerCore.ts#L29) → [flush · trackerCore.ts L51](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/statistics/trackerCore.ts#L51) | 新增 `reading_stats.at`，仅活动窗格计时。隐藏、空闲、关闭先结算，事件按会话及序号去重。单调时钟计时，按本地日期切分，支持按书查看、清除，确认前可以取消。日历为本地扩展，跨设备由 020 负责。V-06 |
| PDF 大文件、反差及跨页 C02-028、C04-006 | [configurePDFWorker · document.ts L224](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L224)、[getPDFPageColors · style.ts L1839](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/style.ts#L1839)、[makeCrossDocSelection · useTextSelector.ts L245](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useTextSelector.ts#L245)、[高分屏画布测试 · pdf-canvas-memory-cap.test.ts L148](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/__tests__/document/pdf-canvas-memory-cap.test.ts#L148) | `pdf-host.js` 的 `sheet/show/verifySource` 按页取文本与几何，`pdf.at` 的 `pdf_range/pdf_source_ok` 和 `reader_pdf/engine.rs` 的 `check_range` 逐段独立核验。保留全体页段，避免只验首页。视图尺寸与画布栅格预算分离。V-07 |

### 跨页数据与边界

页内旧版 `pdf_text` 继续照原格式读写。新增版本保存有序页段，每段含页索引、旋转、原文区间与引文，书 ID 和原件摘要绑定整组。共享写入前由 Reader 在 `sharedio.at` 完整核验每页，Notes 明确接受新版本和回访协议。任何一段失败整条拒绝，旧服务保留未发送草稿并明确提示。重启和 JSON 回导复用同一路径，扫描页只开放图像页操作。口令文档仅考虑读者主动提供有效口令且引擎正式支持的情形，未核实支持之前保持具名拒绝。OCR 单列扩展。

在 T-00 以现有限制、超过 16 MiB 的真实扫描书、超过 512 页的文本书及超过 30 MiB 的外层传输样本，测量原件加载、峰值常驻内存、画布与图片解码。冻结可重放的大文件样本与新限额，写明单位、各入口和超过限额的反馈。服务、路径导入、浏览器字节入口及桌面选择器使用同一规则。扩大文件上限前先验证分页取用与释放，不能通过取消限制获验收。上游工作线程的图片缩小策略本身无法解决服务读入整个文件的问题。

### 规范增量

| ID | 交付时更新的路径 | 变更前 → 变更后 | 验收 |
|---|---|---|---|
| SD-01 | `docs/specs/reader/reading-preferences.md`、`docs/specs/reader/epub-engine-reading.md` | 现有档位和数值重排 → 新字体、局部主题、方向和原文映射，旧值不回写升级 | AC-01 |
| SD-02 | `docs/specs/reader/readest-interface-parity.md` | 旧工具条与单窗格 → 各格式可用控制、焦点、窄屏和主题证据 | AC-02、05 |
| SD-03 | 新建 `docs/specs/reader/reading-sessions-and-statistics.md` | 单会话定位 → 双窗格隔离、事件去重、统计与清除 | AC-03 |
| SD-04 | `docs/specs/reader/pdf-reading.md`、`docs/specs/reader/notes-featurepack-host.md` | 页内唯一锚与固定上限 → 大书限额、有版本页段、整组复核与旧服务反馈 | AC-04 |

交付时另更新设计 10、路线 015、图册和能力分工。平台专属 C02-032～034、042～044、046～047、049～050、060 交 021，漫画 C02-029 交 016。记录保留的产品差异，不把整行自动标为完成。

### T-00/T-01 冻结接口、限额与预算（2026-12-23 实测后冻结）

1. **PDF 限额（单位写明）**：单文件最大字节 `67,108,864`（64 MiB）、物理页数上限 `2048` 页；非 PDF 书籍保留 30 MiB（`31,457,280` 字节）与旧 `too_large` 行为。PDF 超字节统一返回 `code="file_limit"`、超页统一 `code="page_limit"`（路径导入、上传票据 begin/finish、服务核验一致；原始流超限由受管 raw 通道拒绝且 finish 不落脏书目）。改造点含 `engine.rs`、`pdf.at`（`pdf_matches` 与文案）、`library.at` 路径导入预检（PDF 分流在通用 30 MiB 前判扩展名）、`uploads.at` `limit_for` 按文件名扩展名区分 PDF。页内正文流预算：`MAX_STREAM_TOTAL` 由 32 MiB 升至 `134,217,728`（128 MiB 全页解码内容流合计），`MAX_PAGE_STREAM` 由 4 MiB 升至 `8,388,608`（8 MiB）；`MAX_TEXT` 64 KiB/页、图像 16,777,216 像素、页边长 4096 pt、画布像素 `w*h <= 16,777,216` 且 `max(w,h) <= 8192` 全部不变（视图尺寸与画布栅格预算继续分离）。PDF.js `rangeChunkSize` 设为 `1,048,576`（1 MiB），受管 `original.pdf` 哈希校验按 `(路径, 大小, mtime)` 缓存（≤8 项，键不符重算），消除每个 206 Range 块重哈希整本书的根因；8 秒 `cleanupTimer` 装载预算保留。
2. **限额边界与行为迁移**：保留 64 MiB−1、64 MiB、64 MiB+1 与 2048/2049 页上下对照；旧 16 MiB−1、16 MiB 仍合法，**16 MiB+1 与 513 页由拒绝迁移为合法**，旧 D-01/D-01-bytes/service 脚本同步改为新边界上下对照并在 SD-04 记录迁移。每个新日常用例（含大书用例）外层实测 ≤10.000 秒（用户 2026-11-14 测试纪律优先于 §6“单独计量”的歧义读法：单独计量指单独记录耗时，不豁免 10 秒上限）；大样本生成、后端/Vite 编译与 AV 路由准备全部放在显式预测试准备阶段，测试体内零构建。
3. **大书资源预算**：64 MiB 大书导入+浏览+跨页核验期间 Reader 后端进程峰值 RSS 相对启动后基线增量 ≤256 MiB；首屏 PDF 表面从导航到正文画布就绪 ≤6.0 秒（低于 8 秒超时）；关书后 PDF 租约释放、视图销毁且 PDF.js worker 终止（以新 32 会话池不被旧会话占用及 CDP/租约读回核验）。跨页组单次服务核验在预热后 ≤2.0 秒。实测超预算必须优化或具名失败，不改预算数字。
4. **跨页来源 v2（不改 Notes 冻结 schema，已用真实 Notes 二进制验证）**：`source` 7 键（`book_id, source_hash, title, author, quote, chapter, locator`），`locator` 3 键（`kind="pdf_segments", v=2, value`）。`value` 为紧凑 JSON 字符串：`{"kind":"pdf_segments","version":2,"pages":[{"p":页索引,"r":旋转,"s":UTF8起,"e":UTF8止,"q":引文,"o":页内序号,"x":前缀,"y":后缀,"f":[首字坐标],"l":[末字坐标]},...]}`，UTF-8 ≤1024 字节；`2 ≤ 页段数 ≤ 16` 且 `p` 严格递增；`chapter` 为首段 `p+1`；`source.quote` 为各段 `q` 以 `
` 精确连接且 ≤256 UTF-8 字节（超出报 `locator_limit`/`quote_limit` 并在前端保留草稿）。每段复用 v1 `check_range` 全项校验（旋转、逐字区间、前后文、出现序号、坐标），混入无文字扫描页、替换任一页、错坐标、错摘要或旧会话整条拒绝，旧 `pdf_text` v1 字节格式与行为不变。Notes 冻结校验实测已接受该信封且 `get`/`update`/`import` 无损（证据 `t00/t00-probe-results.json`）。
5. **窗格会话与命令接口（T-01 冻结）**：窗格 ID `pane_id ∈ {"p1","p2"}`（默认 `p1`），会话键为 `(book_id, source_hash, pane_id, session_id)`，另有每窗格持久单调 `epoch`（存 `data/reading-panes.json`，备份协议写入）和每会话单调命令 `seq`。`POST /api/reader/pane/open` 入参 `{pane_id, book_id, source_hash, engine}` 返回 `{ok, session_id, pane_id, epoch}`：同 `pane_id` 开新会话先撤销旧 `session_id`（从活动会话移除、清理其命令队列、释放租约并使旧回执失效）；同一本书已有另一可写窗格打开时拒绝 `same_book_writable`。`POST /api/reader/pane/close` `{session_id}` 撤销会话；此后命令与回执拒绝。`POST /api/reader/pane/command` `{session_id, op, payload}`（白名单 `goto|prefs|display|focus|settings|flow|annotate|unannotate`）校验活动会话后分配递增 `seq`，返回 `{ok, seq, epoch}`。引擎面轮询响应增加 `active`（会话被撤销即 `false`，适配器立即清理定时器、监听器和推进源）和 `epoch`。回执/进度写 `POST /api/reader/pane/event` `{session_id, epoch, event_seq, type, payload}` 校验当前活动 `(session_id, epoch)` 且 `event_seq` 严格递增，旧会话、旧 epoch 或旧 `event_seq` 拒绝 `stale_session_or_seq`。双书模式阅读页只用一个 `doc-surface` 装载 `/api/reader/asset/dual-host.html?...`（左右两个独立子表面：EPUB/文本用独立 `mountProbe` 或受管容器、PDF 用独立 `pdf-host.html` iframe，键鼠只投给活动窗格；窄屏显示两书切换标签与“位置未找到/手动定位”），桌面 AV 与 Vue 均不依赖两个原生 `doc-surface` 同时存在。
6. **专注与推进**：`src/back/reading_focus.at` 管快捷键绑定/冲突/还原（`settings.at` 为偏好设置页入口或保留其面板，绑定数据经后端模块校验持久化到 `data/keybindings.json`；`settings.at` 同步展示/编辑冲突与还原）；`onKey` 与 `pdf-host.js` 按键共享同一动作表解析语义（输入框、IME `isComposing`/`keyCode==229`、选区与拖图优先）。专注推进源 `ruler|paragraph|rsvp|autoscroll` 互斥，任何时刻至多一个活动推进计时器，TTS/朗读接管事件先暂停当前推进；隐藏、切书、关窗或会话撤销立即停止推进。
7. **阅读统计**：`src/back/reading_stats.at` 仅存时长/日期统计（不含正文、进度或笔记）。事件携带 `(session_id, event_seq)` 去重，按单调增量与墙上时间上限取小计入本地日期（跨午夜按日期切分，空闲/隐藏/后台/非活动窗格不计），仅活动且可见窗格计时。清除需显式确认参数，仅删除统计文件/记录，绝不触碰书目、进度文件和 Notes。测试时钟仅在隔离测试服务进程显式设置环境变量时启用，正常路径用服务时钟。

## 6. 测试设计

均未执行。work 在隔离书库绑定实际 CLI、工具、依赖、书目样本与摘要。用 Vue 和 Windows 原生 AV 真键鼠走完路径，保留任务视频或截图、原件和旧数据摘要、服务读回、资源曲线及耗时。review 在同一树独立复演。merge 复跑合并后的受影响组合。

| ID | 输入与操作 | 必需结果与反例 | AC |
|---|---|---|---|
| V-01 | 两本 EPUB、旧 TXT/MD 和用户字体。修改全局值，覆盖其中一本，重置、删字体并冷开 | 查实际字形、行框和列数。另一书保留全局值，丢失字体有提示，取消预览零写入。样式导入带远程引用被阻断 | AC-01 |
| V-02 | 将带重复句、注音、割注的中文书第二处原句加批注，切换简繁和直排，再开 RTL 样本 | 比对原句、CFI 和前后文，左右次序正确。人为错锚必须提示不能恢复，禁止误落第一处 | AC-01 |
| V-03 | 长表、代码、图片、公式、脚注与三级目录。打开浮层，复制并回原段 | 表格末列可达、代码可选，公式仅显示一份，错误原式可见。脚注返回焦点正确，目录层级与原件相符 | AC-01 |
| V-04 | 重绑快捷键，中文输入中按键，切换沉浸、翻页、标尺、逐段、速读、自动滚动与重开 | 输入无误翻，退出可达，拖选不触发翻页，隐藏或切书后不再推进。移除上本书后启动不循环 | AC-02 |
| V-05 | 打开两个内容有重句的文档，分别写笔记，换焦点、联动、缩窄、关左侧并注入旧位置回执 | 两书进度、草稿、来源和重启位置独立。旧序号拒绝，联动只发生一轮。附 EPUB 与 PDF 对照 | AC-03 |
| V-06 | 可控时钟跨午夜，两窗格切换，空闲、后台和重复上报，先取消再确认清除 | 对拍预先列明的有效秒数与日期归属，不双计。清除统计不改书、进度和笔记 | AC-03 |
| V-07 | 走两种导入，边界前一点、边界值和越界样本。缩放、旋转、跨页选取、Notes 改文、冷开及回导 | 大书需实际读到尾页，采集内存峰值和关书后工作线程数。替换第二页或混入扫描页整条拒绝，不产生部分共享记录，旧页锚仍可用 | AC-04 |
| V-08 | 实机录制 1200×800、480×900、375 宽、明暗、大字、IME、键盘。复查 009 移交清单及 012 旧版本回归 | 对照冻结稿和真实参考的主要区域、密度、焦点与读回。逐条写当前判定及所属计划，不能由旧截图推定通过。损坏记录、错误会话及缺图需被测试发现 | AC-05 |

从实施树根运行。`$auto` 是已核验 CLI 绝对路径，`$out` 指向本轮全新工件目录，`$inputs` 和 `$notesUI` 是按 [012 报告](../reports/reader-012-pdf.md) 重新构建的输入清单与 Notes 页面。新增脚本由 T-01 建立，按场景分批加入真实断言。下列模板中的 `$p` 分别取 `vue`、`vm`。

```powershell
python -B tests/product/verify_reading_preferences.py --profile $p --auto-bin $auto --out-dir "$out/prefs-$p"
python -B tests/product/verify_epub_product.py --profile $p --auto-bin $auto --out-dir "$out/epub-$p"
python -B tests/product/verify_professional_reading.py --profile $p --inputs $inputs --out-dir "$out/reading-$p"
```

另按 `tests/product/run_pdf_group.py` 的 `GROUPS` 枚举 service、vue、vm 的全部旧用例。每个 `$group` 的每个 `$case` 独立运行 `python -B tests/product/run_pdf_group.py --profile $group --inputs $inputs --notes-ui $notesUI --out-dir "$out/pdf-$group" --case $case`，同组最后以 `--collect` 替换 `--case $case` 聚合。保持旧组单项 10 秒预算，新增大书测试单独计量。旧边界调整须保留原阈值上下的对照并记录行为迁移。没有实际正文的旧原生 SKIP 不抵扣新用例。

## 7. 验收标准

| ID | owner_stage | 通过条件 |
|---|---|---|
| AC-00 | work | 两端基线、样本、图稿和接口已冻结。每项未决机制有可行证据或具名阻塞，阻塞未清不得进入对应实现 |
| AC-01 | work | V-01～03 覆盖重排、资源与复杂内容，原书和既有定位可复核 |
| AC-02 | work | V-04 真输入下各模式可进可退，无按键、翻页和计时冲突 |
| AC-03 | work | V-05～06 双书隔离与时长逐事件对拍成功 |
| AC-04 | work | V-07 及全部受影响旧 PDF、Notes 对照通过，资源不超冻结预算 |
| AC-05 | work | V-08 和旧版回归通过，分域记录 009 当前处理结果、证据与未覆盖的设备范围 |
| AC-06 | review | 独立上下文在精确提交、相同工具和样本上复验 AC-00～05，必需路径无失败或跳过 |
| AC-07 | merge | 合并后组合复测通过，规范、图册、报告、归档及清理按实登记 |

## 8. 执行步骤

主检出记账。拟在 `D:/autostack/.wt/reader-015/auto-reader`、`codex/reader-015-dev` 顺序实施和独立复审。开始时核实实际路径、分支、基线和依赖。在任务跟踪器可用时逐项登记以下 ID、责任、依赖与证据。

- [x] T-00 · work · 无前置。复查 009 §12.2、012 报告和 §5 上游入口，完成大书、颜色与共享页段可行性试验，冻结样本和预算。AC-00。
- [x] T-01 · work · 依赖 T-00。补齐并引用各状态设计图。冻结 `reading_page.at` 窗格接口，新增 `tests/product/verify_professional_reading.py` 及 V-01～08 样本、反例与清单。AC-00。
- [x] T-02 · work · 依赖 T-01。实现 `prefs.at`、`.PrefFontImport`、`prefsCss`、原文映射及浮层。运行 V-01～03，更新 SD-01。AC-01。
- [x] T-03 · work · 依赖 T-02。在 `onKey`、`settings.at` 与新增 `reading_focus.at` 接入专注、沉浸和续读。V-04、SD-02、AC-02。
- [x] T-04 · work · 依赖 T-03。改 `reader_session_put` 的消费端，新增 `src/back/reading_stats.at`，核对双窗格、统计及旧回执。V-05～06、SD-03、AC-03。
- [x] T-05 · work · 依赖 T-01 及 Notes 新来源支持。扩展 `pdf-host.js`、`pdf.at`、`engine.rs`、`sharedio.at` 及上传限制，串行整合共享会话。V-07、SD-04、AC-04。
- [x] T-06 · work · 依赖 T-02～05。运行 V-08、旧组及全新样本，逐步核对 009 历史项，写 `docs/reports/reader-015.md`。AC-05。
- [ ] T-07 · review · 依赖 T-06。暂停写入，独立复验并在 `docs/reviews/reader-015-r1.md` 记录提交与裁决。AC-06。
- [ ] T-08 · merge · 依赖 T-07。主干合并验证，核 SD-01～04 和文档导航，归档并保留实际剩余任务。AC-07。
- [ ] T-09 · merge · 依赖 T-08。核交付提交和工件留存，按仓库保护检查处置本计划工作树，登记清理实况和计数。AC-07。

## 9. 复审记录

- 2026-12-22 · stage: new | plan_id: READER-015 | plan_revision: 1 | outcome: pass | next: work T-00。仅完成草案，依据本计划 §1～8 和 §4 固定版本。尚未实施、复审或验收。
- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: executing（T-00 开始） | owner: 本会话 auto-plan-goal（PLAN-015，无其他活动 dispatcher；已核 `git worktree list` 无 015 树） | worktree: `D:/autostack/.wt/reader-015/auto-reader` | branch: `codex/reader-015-dev` | base_commit: `a882a1728a06a75c6fd1da39be767c05bafceb91`（`base_commit` 前值为起草时主线 ed89488，本计划文件与 015 设计图均在 `a882a17` 入册，故实施基线取实际 main HEAD；原起草基线保留于本条说明） | siblings: `../auto-notes` 独立工作树 `codex/reader-015-notes-dev` @ `380ee25`（`380ee25` 为 012 后端 `70cc02828` 的后代且 `src/front/components` 与 `e49ec762d` 零差异），`../auto-down` 分离头 `7bb7b35` | scratch: `D:/autostack/plan-artifacts/plan-015` | main_dirty_note: 主检出他人未提交的 07～09 设计/路线/古籍材料改动原样保留，不在本计划提交内暂存 | dependencies_verified: 010（9e89fce）、011（ebd62c8）、012（ff75afa，r2 8/8）、014（cbd2f57）归档回执均在册 | next: T-00 限额测量、Notes 跨页来源协商、样本与预算冻结。
- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: **T-01 pass（AC-00 补充关闭）** | design: 图 23 四态已入图册 `index.html`/`README.md`/`plan-prompts.json` 并在 §5 引用后才开始 UI 实现（分支提交 `5222372`） | prep_and_harness: 提交 `tests/product/prepare_reading_build.py`（显式预测试构建：快照、`gen-vue`、012 固定 Cargo.lock dev cargo、Vite、确定性 fixture 缓存、种子库、多书 AV 路由、全部 SHA-256 绑定清单）、`gen_reading_fixtures.py`（20 个文件跨两次独立生成 **0 哈希差异**；24.661 MiB 纯 CJK 栅格页 0 文字层、精确 64 MiB−1/64 MiB/64 MiB+1、2048/2049 页、TTC 2 字面、WOFF2、坏字体魔数样本）、`verify_professional_reading.py` 与 `reading015_harness.py`（叶用例 V-01～08 父组映射、外层实测 ≤10s 门、`NOT_RUN` 非零不计 PASS、逐例回执严格 `--collect`、缺项/重复/哈希漂移拒绝）。排错留痕：pnpm junction 需 `symlinks=False` 物化为普通目录（`lowlight`/`hast-util-to-html` 缺失已修）；AV `/settings` 路由不受预编译支持（已从 AV 路由表移除，012 亦只编书架/正文）；AV 路由按项目身份绑定（对快照 `cwd` 准备并运行，项目身份一致）；AV 后端数据根必须与私有种子目录一致且脚本后发送 `Back
` 并关闭 stdin（否则框架等 EOF 超时） | case_id_registry: 为控制每叶 ≤10s，在父 V-01～V-08 下细分为 22 个叶 ID（V-01a/b/c、V-02a/b/c、V-03a/b、V-04a/b、V-05a/b/c、V-06a/b、V-07a/b/c/d、V-08a/b/c），验收仍按 8 个父组 worst-of 汇总并在 §6 兼容默认全量入口 | evidence: 预构建清单 `plan-artifacts/plan-015/builds/t01a-delivery.json`；`--self-test` 五项反例全 PASS（篡改 binary sha 拒绝 `PREP_STALE`、空回执 collect 非零、合成齐集形状通过、10.001s 判红、多余回执判红）；`V-05a` 真实服务窗格合同 PASS 外层 **0.891486 s**（同书双可写拒绝、旧会话 `active:false`、旧 epoch/event_seq 拒绝、关会话后命令拒绝）；AV 桌面真实 WebView2 EPUB 表面 3.347s 就绪/1.078s 干净退出、PDF 2.923s 就绪/0.979s 退出（探针留证） | next: T-02 运行 V-01～03 并闭环至 AC-01。
- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: **T-00 pass（AC-00）** | worktree: `D:/autostack/.wt/reader-015/auto-reader`（`codex/reader-015-dev`） | dependencies: 010 `9e89fce`、011 `ebd62c8`、012 `ff75afa`（r2 8/8）、014 `cbd2f57` 回执核实；Notes 工作树 `380ee25`（为 `70cc02828` 后代、组件与 `e49ec762d` 同字节），AutoDown `7bb7b35` | toolchain: 012 固定 `tool-94fe5f566.exe`（sha256 `1559f541…`）、`ui216-land` AutoLang/AutoWeb 源树与 `Cargo.lock`（首次离线解析漂移 13 个包版本，改绑 012 lock 后热 target dev 编译 **22.973 s**；首次 `gen-vue` **161.412 s**；Vite dev **21.305 s**；PDF 与基线 AV 路由准备 59～72 s/个） | baseline_checks: 预构建产物跑 `run_pdf_group.py`：service `D-01` 1.468s PASS、`D-01-bytes` 1.485s PASS，vue `web-routes` 5.503s PASS，桌面 WebView2 `D-02-text` 6.401s PASS、`desktop-lifetime` 5.821s PASS（初始两次失败均留证：`--project` 快照/工作树身份不一致导致 `ace.prepared: project identity` 及缺 `ACE_NODE_DESKTOP_*` 环境，非产品失败；后续统一路由对权威工作树准备）。占用实测 CPU 48～82%、另有他仓 rustc 任务时串行运行 | samples_frozen: `plan-015/samples/` 下 `scan-real-pages-78p.pdf`（31.529 MiB、真实纯图像报告页原流×2、sha256 `72f37961…`）、`scan-real-pages-117p.pdf`（47.294 MiB、×3、sha256 `8ab5bf92…`）、`text-1200p.pdf`（1200 页、sha256 `2797188d…`）、`cross-4p.pdf`（含旋转页/重复句跨页，3404 B、sha256 `82c9b01c…`），另实测真实报告 25.73 MiB（sha256 `3273485b…`，仅外部参照不入仓）；永久测试样本由准备阶段确定性重建并以清单 SHA-256 绑定，不引用用户私人目录 | limit_rootcause: 实测 PDF.js 64 KiB range 分块下 16 MiB/512 页文件 8 s `cleanupTimer` 内未出正文画布（大量 206 循环请求）；根因为 `pdf_matches` 每次 Range 请求整文件 `hash.file_sha256`（约 0.10～0.15 s/请求），且外层 `library.at` 30 MiB 先于 PDF 16 MiB 拦截 >30 MiB 扫描件（实测 31.53/47.29 MiB 报 `too_large`、25.73 MiB 报 `file_limit`、1200 页报 `page_limit`）。新限额、缓存/分块、预算及旧阈值迁移见 §5 冻结表 | notes_negotiation: 真实 Notes 服务（二进制 sha256 `2feb2c0b…`）实测 v2 `pdf_segments`（326 B locator value）capture/get 原文一致、update 后 source 不变、receipt committed、`import` 新 ID committed、第 8 顶层键精确拒绝；Reader 当前 v1 capture 成功、v2 拒绝 `invalid_locator` 且 `/api/fp/draft` 草稿原样保留，错来源 `import-shared` 整笔拒绝零写入。故 **T-05 的 Notes 来源支持无需改 Notes 仓**（`notes.fpack/1` 既有不透明来源面已满足），T-05 依赖解除 | 009_handoff: 机器清单落 `docs/plans/evidence/015/009-reparent-triage.json`（家族行合计 43 = 26+1+3+4+5+2+2；S11 dark×2 与 dark22 叶重叠，唯一叶 41，另纳 3 个历史收敛兄弟叶共覆盖 44 个独立叶；W-08 六叶全部由 015 当前路径在 T-06 出新证据，其余家族保留原 owner/021 复核） | design: 图 23 四态补齐并登记图册/README/prompts（如实标注 HTML 原型渲染，非 imagegen），T-01 引用后才开始 UI 实现 | next: T-01 预构建器、多书样本与 AV 路由准备、`verify_professional_reading.py` V-01～08 骨架与冻结窗格后端骨架。

- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: **T-02 pass（AC-01）** | impl: `prefs.at` 扩至 30 键（新增 `text_variant/writing_mode/direction/paper_color/ink_color/bg_texture/ruby_mode/warichu_mode`），`override_font=false` / `override_layout=false` 真移除对应 CSS 规则；字体导入支持 TTC 服务端按 `face_index` 提取为独立 TTF（重建表偏移与 OpenType 校验和，避开 OTS `ttcf` 拒绝）与 WOFF2 直导（`font/woff2`）、`inspect-face` 字面枚举、缺字体回退提示；`reader-transform.js`（opencc-js 显示变体 + 原文 UTF-16 偏移映射 + 歧义拒绝 + 同步窗口恢复原节点计算 CFI/quote/occurrence）、`reader-rich.js`（宽表隔离视图与 TSV 复制、Prism 消毒着色同文本、KaTeX 失败显原式 + MathML、脚注焦点返还、三级目录当前章）、图像反色 `viewer.invert` 与 `viewerOpenAt` 的 `ov.__show` 修复、`sectionTextCache` 按 book WeakMap 隔离。vendored 离线资产记入 `manifest.json` 与 `vendor-015.json`：opencc-js 1.4.2（MIT AND Apache-2.0）、KaTeX 0.16.47（MIT）、Prism 1.30.0（MIT），逐文件 SHA-256 与许可文本齐全。另修复 Notes/共享路径相关既有缺陷（如 `StaticUI` 目录列表、PDF 文件 sha256 缓存消除 Range 重哈希根因——后者随 t03a 编译复验） | SD-01: 工作树已更新 `docs/specs/reader/reading-preferences.md` 与 `epub-engine-reading.md`（30 键表、TTC/WOFF2、原文映射、富内容边界、离线版本/许可/替换边界） | evidence: delivery `plan-artifacts/plan-015/builds/t02a-delivery.json`（快照 `plan-015/ws/t02a`）双档各 8 叶全 PASS 且外层 ≤10.000s：`vue` V-01a 3.004s、V-01b 3.232s、V-01c 2.682s、V-02a 5.003s（第 2 处原句原文 quote/CFI/occurrence=2、双高亮批注、冷重启读回、服务端章正文未改）、V-02b 3.105s、V-02c 2.658s、V-03a 2.729s、V-03b 3.146s；`vm`（桌面 AV + WebView2 真实表面）同一最新 `vm_engine_page` 统一流程下 8/8 PASS：V-01a 5.546s、V-01b 5.730s、V-01c 5.168s、V-02a 7.586s、V-02b 5.417s、V-02c 5.102s、V-03a 5.349s、V-03b 5.711s（回执 `plan-artifacts/plan-015/t02/vm-coherent-*/receipts/` 与 `t02/r3/r4-*`） | branch_commit: 工作树分支提交 `5a2d1c2`（含未编译验证的 T-03/T-04/T-05 后端草稿，下一批 `gen-vue`+cargo 统一验证） | next: T-03 快捷键冲突/交换、专注推进/标尺/沉浸/RTL 方向键与续读（V-04、SD-02）。
- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: **T-03 pass（AC-02）** | impl: `reading_focus.at`（8 动作全量绑定/单字符大小写冲突具名拒绝 `binding_conflict` + `conflict_action`/零写入、`replace=true` 交换保留 8 键无重复、全量/单项 `reset`、损坏文件 `fallback+corrupted`；`focus-prefs` 持久化 `resume_last_book/last_book_id/auto_speed` 校验 1..120，开书经 `epub/open` 与 `pdf/open` 自动记录 `last_book_id`）；`settings.at` 两步候选键重绑（避免 suspending Promise 阻塞 Vue 模型回写）+ 冲突横幅/交换/取消/全部还原 + 续读开关；`reader-focus.js` 单源互斥模式（`activeTimers ≤ 1`，ruler 行框贴合与重锚）、IME `isComposing`/`keyCode=229`/输入框/非折叠选区守卫、RTL 方向键对调（计算样式判定）与 LTR 恢复、`ar:tts-start` 接管暂停、hidden/pagehide 停止、沉浸进出/焦点返还/时钟电量字段留空、`active:false` 会话撤销自动 `dispose`；阅读页专注按钮与 `/api/reader/command/focus`；书架启动按 `resume_last_book` 恢复、书已移除清空记录留书架且 Web `sessionStorage` 防会话内循环 | SD-02: `docs/specs/reader/readest-interface-parity.md` 已更新 | evidence: 预构建交付 `plan-artifacts/plan-015/builds/t03b-delivery.json` 统一双档全量报告 `plan-artifacts/plan-015/full/r13-vue/report.json`（PASS 22/22，`--collect` 复验 rc=0）与 `r15-vm/report.json`（PASS 22/22，`--collect` rc=0），runner/harness/inputs SHA-256 三者逐字一致 | V-04 实测: `vue` V-04a 3.579s、V-04b 5.340s；`vm` V-04a 5.153s、V-04b 5.995s（均 ≤10.000s 外层实测；`vm` 在 AV 预编译宿主真实 WebView2 正文表面完成，settings 页 UI 在预构建 Vite 面实测，表面按键/重绑/IME 守卫在 `vm` 实机表面实测） | next: T-04 双窗格/双书与统计收口。
- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: **T-04 pass（AC-03）** | impl: `reading_panes.at` 窗格 epoch/同书唯一可写/旧会话旧序号拒绝与撤销后 `active:false` 引擎自清理；`dual-host.html` 左右独立同源子 iframe（EPUB+EPUB、EPUB+PDF），`reading_page.at` 双书入口与 `engine_host.ts` 双窗格 iframe 挂载/卸载关闭窗格会话，焦点活动窗格、显式联动单轮无回声（目标抑制窗防回声）、窄屏切书、关窗格与手动定位；`reading_stats.at` 去重/单调与墙上取小/30s 上限/跨午夜切分/全局单活动会话/按日按书查询/`confirm=true` 清除且零触碰书/进度/笔记/原件；书架统计面板（日期/按书/空日/取消后确认清除）与生产心跳（`performance.now()` + 本地日期，活动可见窗格 tick，撤销发 `stop`） | SD-03: 新建 `docs/specs/reader/reading-sessions-and-statistics.md` | evidence: 同上双档统一全量 `r13-vue`（`--collect` PASS）与 `r15-vm`（`--collect` PASS） | V-05/V-06 实测: `vue` V-05a 0.824s、V-05b 2.831s、V-05c 2.365s、V-06a 0.932s、V-06b 4.712s；`vm` V-05a 0.909s、V-05b 6.281s（联动单轮 `linkRounds=1`）、V-05c 5.908s（旧回执拒绝、跨格式对照、PDF 冷开恢复第 2 页）、V-06a 0.913s（跨午夜 2s+5s 切分逐事件对拍）、V-06b 6.781s（清除前后书/进度/标注哈希不变 + 实机表面心跳与停止结算） | next: T-05 大 PDF 限额与跨页来源旧组复测收口。
- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: **T-05 pass（AC-04）** | impl: PDF 限额统一 64 MiB（`67,108,864` 字节，`file_limit`）与 2048 页（`page_limit`），非 PDF 仍 30 MiB `too_large`；`library.at` PDF 分流先于通用 30 MiB，`uploads.at` `limit_for(kind,name)` 及 `begin` PDF 超限 `file_limit`；`engine.rs` `MAX_PAGE_STREAM` 8 MiB、`MAX_STREAM_TOTAL` 128 MiB，`pdf_file_verified` 按 `(路径,大小,mtime)` 缓存哈希（≤64 项）消除 206 Range 重哈希根因，`open_doc_cached` LRU ≤2，`rangeChunkSize` 1 MiB；跨页 `pdf_segments` v2（2..16 段 `p` 严格递增、每段 `check_range` 全项校验、`f/l` 几何、`b/h` 绑定书与摘要、合并 quote `
` 连接 ≤256B、`value` ≤1024B）无需改 Notes 冻结 schema；前端 `pdf-host.js` 跨页拖选/整组拒绝码（`page_gap`/`no_text`/`quote_limit`）保草稿与跨页标签/多段高亮回访 | SD-04: `pdf-reading.md`、`notes-featurepack-host.md` 已更新（限额迁移表与跨页 v2） | evidence: 交付 `plan-artifacts/plan-015/t03c-pipeline/builds/t03c-delivery.json`；统一 `unified-vue` 与 `unified-vm` V-07a/b/c/d 全 PASS 且 ≤10s（含 64 MiB−1/精确/+1 路径与票据两入口、2048/2049、1200 页末页真实渲染与首屏/后端 RSS 增量预算、真实鼠标跨页拖选存 Notes 单记录、错第二页 `quote_range` 与混纯扫描页 `no_text` 整组拒绝、v1 页锚不变、JSON 导出回导、冷重启与 worker/租约释放）。旧 PDF `run_pdf_group.py` service 11/11、vue 7/7、vm 5/5 全 PASS 且 `--collect` 全 exit=0（报告 `t03c-pipeline/runs/legacy-pdf/*/report.json`） | next: T-06 V-08、009 与旧版回归收口。
- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: **T-06 pass（AC-05）→ execution_done** | impl: 旧回归发现并修复真实产品缺陷：`reading_page.at` 20 处偏好/字体 POST handler 对 A2R 双重编码字符串响应直接 `find("\"ok\":true")` 恒假，导致 UI 偏好保存成功却不发引擎命令（已统一经 `unwrap_resp` 解包判定，写入 SD-01 说明）；009 清单复核与实机视口证据落盘 | evidence: 统一 `t03c-pipeline/runs/unified-vue/report.json`（PASS 22/22、`problems=[]`、`--collect` rc=0）与 `unified-vm/report.json`（PASS 22/22、`problems=[]`、`--collect` rc=0），`script_sha256`/`harness_sha256`/`inputs_sha256` 双报告一致；旧 PDF 23 例全 PASS；`verify_reading_preferences.py --inputs`（新增零 `auto run` 预构建模式）`vue` 28/28 PASS、`vm` 28/28 PASS（在预编译 AV 的 WebView2 内完整跑 UI 腿，无平台 SKIP 抵扣）；预构建非 `--auto` `verify_epub.py` 22/22 PASS；`--self-test` 5/5 PASS（0.56s）。旧 `verify_epub_product.py` 因体内多轮 `auto run` 与退役 `-r vm` 不符合测试纪律未直接执行旧入口，差异与等价预构建覆盖如实写入报告 §5。009 当前判定：`docs/plans/evidence/015/009-current-triage.json`（家族行合计 43、名义唯一 41、加 3 兄弟共 44 独立叶；W-08 六叶全部当前实测 PASS，其余家族保留 owner 或交 021 复核不冒充新 PASS） | report: `docs/reports/reader-015.md` | reviewed_candidate: `0f8d8a758685ea00a96176ce3fe8e47775e733de`（实现提交 `33d9ee4ca19a0f28f0d603c7498b0084bcead703`，`0f8d8a7` 为其文档/证据直接后代，`src`/`tests` 零改动；工作树 `codex/reader-015-dev` 干净） | next: T-07 暂停实施写入，独立上下文终审 AC-00～05。
- 2026-12-23 · stage: review | plan_id: READER-015 | plan_revision: 1 | review_scope: final | outcome: **needs_fix**（final r1，AC-03 未过：F-01 PDF 手动定位静默无效且 V-05 零断言覆盖；AC-00/01/02/04 满足，AC-05 预构建替代范围内满足） | reviewed_commit: `0f8d8a758685ea00a96176ce3fe8e47775e733de`（纯文档提交 `bb61e7b15e4c82eb4e254a4b9b3d1c66d6937c9a` 仅新增 `docs/reviews/reader-015-r1.md`，`src/tests` 零改动） | review_evidence: reviewer 独立重放 9 叶（vue V-01b/V-04b/V-07a/V-07d/V-08c、vm V-02a/V-05b/V-05c/V-07c）全 PASS 且外层 ≤7.531648s，`--collect` vue/vm exit=0 且 problems=[]，`--self-test` 5/5 PASS（0.436s）；F-01 实机点击 `manualLocate(3)` PDF 仍停第 1 页且定位条被隐藏（EPUB 对照 section=1 正常） | formal_review: `docs/reviews/reader-015-r1.md`（分支提交 `bb61e7b`） | finding: F-01（`dual-host.html:127-137` PDF 分支派 `keydown` 而 `pdf-host.js` 监听 `change` 且 `window.show` 未导出；需修 `manualLocate`、V-05 永久断言并同步 SD-03） | next: status 回 `executing`，reopen T-04 交 work 修复 F-01，完成后回 `execution_done` 再交独立 final review r2；merge 待收尾门见 Review §10。
- 2026-12-23 · stage: work | plan_id: READER-015 | plan_revision: 1 | outcome: **F-01 修复完成，T-04 重验勾回，回 `execution_done`** | fix: `dual-host.html` `manualLocate` 改为 PDF 写 `#page` 后派真实 `change` 事件（不再派 `keydown`、不再调未导出的 `window.show`）、EPUB 调 `view.goTo(ch-1)`；先校验正整数与 `#page.max`/章节数上界，轮询确认子表面真实位置到达目标后才隐藏定位条并置 `lastManual.ok=true`，越界/超时 `ok=false` 且保留定位条显示失败提示。永久正反断言落 V-05b（EPUB 填 2 跳节 1 隐条、填 999 拒）、V-05c（PDF 填 3 到页 3 隐条、填 999 拒且留页 3，恢复冷开断言实际保存的第 3 页），并硬化 V-07c/V-07d 为无条件断言；SD-03 同步 2000ms 抑制窗、`#page` `change` 与到达确认合同 | fix_commits: F-01 修复 `c784509`（代码+测试+SD-03）及测试稳定性修正 `ed6fc6d008d52356bd37d96fede478af6b1bbff4`（V-05c 在验证旧 EPUB 子页 `disposed` 后重载 p1 子帧至 `r1b` 新会话，消除失效面每 200ms 周期 `showManualLocate` 干扰；连跑验证双档全 PASS） | evidence: F-01 未改 `.at`/Rust 后端，复用 t03c 预编译二进制与 `ui-t03c`，JS 资产同步入 `manifest.json`（SHA `f84ab2…`）并生成 `t03d-delivery.json`。全新统一全量 `t03c-pipeline/runs/final-f01-vue/report.json`（22/22 PASS、最大叶 6.630s）与 `final-f01-vm/report.json`（22/22 PASS、最大叶 7.451s），三哈希一致且 `--collect` 独立复验 exit=0、`problems=[]`；旧 PDF 23 例以重准备的 `legacy-pdf-prep-f01/inputs.json`（绑定当前工作树 AV）实测 service 11/11（`legacy-pdf-f02/service`）、vm 5/5（`legacy-pdf-f02/vm`）、vue 7/7（`legacy-pdf-f02-vue-r3/vue`）全 PASS，`--collect` 全部 exit=0（历史 shutdown/worker close 负载抖动失败目录原样保留）。预构建偏好 `--inputs`（`prefs-r2` 双档 28/28）、预构建 `verify_epub.py`（22/22）、`--self-test`（5/5）因对应二进制/UI/脚本零改动直接复用 | report: `docs/reports/reader-015.md` | reviewed_candidate: `24938bebbb059e6e6abec47490db8b57ae604226`（`ed6fc6d` 之上的纯文档提交，`src`/`tests` 零 diff，工作树干净，r1 Review `bb61e7b` 与历史回执全部保留） | next: T-07 暂停写入，交原独立 reviewer 做 final review r2。

## 10. 待澄清事项

- Reader 与 AutoUI 在 T-00 分别复测桌面双文档、IME、释放、大文件传输与原件复算。任一端不可行，记录最小复现、负责仓和依赖提交，待真实消费通过再继续对应任务。
- Reader 与 Notes 在 T-00 以正确两页、错第二页和旧页内三种数据验证版本协商、回导及保留草稿。未达成前 T-05 保持待办。若必须改变既有契约或收缩目标，由产品负责人明确裁定并升版。
- 对曾转交的 009 验收，T-00 按当前测试逐条识别已修复、仍可复现、属于其他计划及历史工具失效。Reader 当前受影响路径在 T-06 必须有新证据。未解决的跨计划项保留负责人及其对应验收，交 021 复核。
