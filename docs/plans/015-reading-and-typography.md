---
plan_id: READER-015
status: drafting
feature_name: 专业阅读体验与排版
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-22
plan_revision: 1
current_step: 0
total_steps: 10
base_branch: main
base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7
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

- [ ] T-00 · work · 无前置。复查 009 §12.2、012 报告和 §5 上游入口，完成大书、颜色与共享页段可行性试验，冻结样本和预算。AC-00。
- [ ] T-01 · work · 依赖 T-00。补齐并引用各状态设计图。冻结 `reading_page.at` 窗格接口，新增 `tests/product/verify_professional_reading.py` 及 V-01～08 样本、反例与清单。AC-00。
- [ ] T-02 · work · 依赖 T-01。实现 `prefs.at`、`.PrefFontImport`、`prefsCss`、原文映射及浮层。运行 V-01～03，更新 SD-01。AC-01。
- [ ] T-03 · work · 依赖 T-02。在 `onKey`、`settings.at` 与新增 `reading_focus.at` 接入专注、沉浸和续读。V-04、SD-02、AC-02。
- [ ] T-04 · work · 依赖 T-03。改 `reader_session_put` 的消费端，新增 `src/back/reading_stats.at`，核对双窗格、统计及旧回执。V-05～06、SD-03、AC-03。
- [ ] T-05 · work · 依赖 T-01 及 Notes 新来源支持。扩展 `pdf-host.js`、`pdf.at`、`engine.rs`、`sharedio.at` 及上传限制，串行整合共享会话。V-07、SD-04、AC-04。
- [ ] T-06 · work · 依赖 T-02～05。运行 V-08、旧组及全新样本，逐步核对 009 历史项，写 `docs/reports/reader-015.md`。AC-05。
- [ ] T-07 · review · 依赖 T-06。暂停写入，独立复验并在 `docs/reviews/reader-015-r1.md` 记录提交与裁决。AC-06。
- [ ] T-08 · merge · 依赖 T-07。主干合并验证，核 SD-01～04 和文档导航，归档并保留实际剩余任务。AC-07。
- [ ] T-09 · merge · 依赖 T-08。核交付提交和工件留存，按仓库保护检查处置本计划工作树，登记清理实况和计数。AC-07。

## 9. 复审记录

- 2026-12-22 · stage: new | plan_id: READER-015 | plan_revision: 1 | outcome: pass | next: work T-00。仅完成草案，依据本计划 §1～8 和 §4 固定版本。尚未实施、复审或验收。

## 10. 待澄清事项

- Reader 与 AutoUI 在 T-00 分别复测桌面双文档、IME、释放、大文件传输与原件复算。任一端不可行，记录最小复现、负责仓和依赖提交，待真实消费通过再继续对应任务。
- Reader 与 Notes 在 T-00 以正确两页、错第二页和旧页内三种数据验证版本协商、回导及保留草稿。未达成前 T-05 保持待办。若必须改变既有契约或收缩目标，由产品负责人明确裁定并升版。
- 对曾转交的 009 验收，T-00 按当前测试逐条识别已修复、仍可复现、属于其他计划及历史工具失效。Reader 当前受影响路径在 T-06 必须有新证据。未解决的跨计划项保留负责人及其对应验收，交 021 复核。
