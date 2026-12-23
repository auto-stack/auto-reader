---
plan_id: READER-016
status: archived
delivered: true
delivery_commit: a7ee91142e5fcaa38724e66225b79b2a509f3ad0
feature_name: 全格式阅读引擎与有声书配对
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-23
plan_revision: 1
current_step: 10
total_steps: 10
base_branch: main
base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7
depends_on: [READER-007, READER-009, READER-012, READER-014]
supersedes_spec_components: [docs/specs/reader/real-library.md, docs/specs/reader/library-workspace.md, docs/specs/reader/epub-engine-reading.md, docs/specs/reader/reading-annotations.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/document-formats.md, docs/specs/reader/audiobook-pairing.md]
touched_goals: []
---

# READER-016 · 全格式阅读引擎与有声书配对

## 0. 变更摘要

统一规划漫画、Kindle 系列、FB2、存档网页与有声书配对。按实际内容验证格式，沿用受管原件、定位、搜索和批注。每个格式单独核对能力，避免把某种格式通过的阅读用例推广到其他格式。此为拟实施合同。

## 1. 目标

- 同时导入漫画、小说和存档网页，能逐书看到成功、重复或失败原因。打开正文、目录、脚注、封面和图片，重开仍回到同一页或原句。
- CBZ、CBR 可按页、双页、从右向左及连续条漫阅读。MOBI、AZW、AZW3、FB2、压缩 FB2、HTML、HTM、MHTML、MHT 支持本地无 DRM 内容。支持结构明确的 ZIP 书籍容器，混合容器显示可选择的成员。
- EPUB 可配对本地 MP3、M4A、M4B。区分外置录音、EPUB 内嵌旁白与合成语音，配错、解除及缺失音轨都能继续读书。
- 同步核查 EPUB、TXT、Markdown 的目录与版式能力，保住 PDF 和 AutoDown 已有位置与笔记。

## 2. 架构方案

1. 选择器及路径只收集文件意图。服务核原件类型、目录与预算，再分发给重排、固定版式或音轨适配器。采用统一的格式能力清单，包含读取、目录、原文搜索、文本选区、批注、页书签、旁白和配对。客户端据此展示操作，服务端再次核验。
2. 继续使用单一 `book_id` 和受管原件摘要。新增可重建的格式投影，记录格式版本、来源摘要、解析器版本、资源清单、目录到章节或物理页的映射。展示层不具备任意文件访问权。正文抽取和定位由服务从原件校验。
3. 016 拥有格式、媒体索引、配对和最小试听。015 负责阅读壳与交互，017 负责播放控制、进度跟随和合成语音，018 消费检索与批注定位。019 和 020 负责网络目录、传输以及相应第三方服务。016 提供分页与轨道消费者。各自先用对接样本验证，真实跨计划任务由提供方和消费方共同复跑。
4. 并行只适用于独立模块和样本。`library.at`、`uploads.at`、`bookshelf.at`、`reading_page.at`、引擎适配器和资源清单由各计划约定单一写入顺序。先冻结 015 窗格及格式能力字段与 017 播放接口，避免同时重写同一文档宿主。

## 3. 技术栈

Reader 保留 `.at` 业务、AutoUI 文档宿主与只读离线引擎资产。现有 Foliate 固定版本为 `3d7941954a98b136316a795e8200d60c9643b141`。按 [产品资产构建入口](../../../tests/product/prepare_product_assets.py) 记录实际引擎、受管适配器、许可与文件摘要。需要原生解析时沿 012 的独立组件方式验证适用工具和两种后端。CBR 读取器、MOBI/KF8 文本抽取、音频元数据和网页净化库先做许可、资源及平台可用性试验。应用不依赖 Readest 检出、探针或外部阅读器。

## 4. 需求分析与背景调查

依据 [产品设计 §3～7](../../design/01-product-design.md)、[跨计划设计](../../design/10-readest-delivery.md)、[路线 016](../../roadmap-v0.6.md#reader-016)、[能力分工](../../research/readest/ownership.md#reader-016)、[代码地图 §4](../../research/readest/code-map.md)、[006 格式矩阵](../../research/readest/capability-matrix.md)、[书库规范](../../specs/reader/real-library.md)、[PDF 页契约](../../specs/reader/pdf-reading.md) 和 [AutoDown 规范](../../specs/reader/autodown-reading.md)。用户要求逐计划列出可定位的 Readest 实现与统一生图稿。实施合同已冻结。后续按已有授权处理 Reader 与必要依赖，不推送或改动他人工作。

当前 [本地导入](../../../src/back/library.at) 的 `import_book_named_json` 只分发 PDF、EPUB、TXT、Markdown、AutoDown 和专用书包。[上传端](../../../src/back/uploads.at) 的 `valid_name`、[浏览器选择器](../../../src/front/file_host.ts) 和 [书架](../../../src/front/pages/bookshelf.at) 的 `book_picker_filters` 也各有格式限制。普通书外层上限 30 MiB，PDF 另有限制。批量导入与封面替换的旧验证不能直接覆盖新格式。

[引擎适配器](../../../src/assets/engine-assets/engine-adapter.js) 的 `mountProbe` 把取回的文件命名为 `product.epub` 后交给 `makeBook`。虽然仓内已有 [漫画](../../../src/assets/engine-assets/foliate-comic-book.js)、[MOBI](../../../src/assets/engine-assets/foliate-mobi.js)、[FB2](../../../src/assets/engine-assets/foliate-fb2.js) 和 [固定版式](../../../src/assets/engine-assets/foliate-fixed-layout.js) 模块，书库、服务核验及两端入口还未接通。生产改动落在受管资产与构建来源，历史测试副本不代表正式应用。

## 5. 详细设计

[图 17 格式例外](../../design/reader-ui/17-import.png) · [按操作放大](../../design/reader-ui/index.html#17-import)。左上、右上、左下、右下依次为压缩包选书、坏页恢复、网页净化提示、替换音轨。F-01 在 ZIP 中只导入勾选项。F-02 坏页允许重试或跳过，仍能回到原页。网页净化提示要解释删除的内容类别。F-06 替换音轨前可试听，取消后原映射不变。

### 设计图与操作路径

[统一图册](../../design/reader-ui/index.html#09-formats) · [09 多格式阅读](../../design/reader-ui/09-formats.png) · [01 书架](../../design/reader-ui/01-library.png) · [02 导入](../../design/reader-ui/02-library-states.png) · [03 正文](../../design/reader-ui/03-reading.png) · [05 PDF](../../design/reader-ui/05-pdf.png) · [07 夜读](../../design/reader-ui/07-night.png) · [24 格式补充状态](../../design/reader-ui/24-format-states.png)（原型来源说明见图册 README 图 24 注，T-01 已登记）。

| 参考区域 | 读者动作与需要核对的状态 | 用例 |
|---|---|---|
| 09 左上、05 | 封面独页、双页装订方向、缩略图跳页、放大、页书签和旋转恢复 | F-02 |
| 09 右上、07 | 长条漫画纵向滚动、跨图无缝衔接、窄屏和深色、坏页反馈 | F-02 |
| 09 左下、01～03 | 多格式选择、重复项、部分成功、选 ZIP 成员，进入目录与正文 | F-01、03～05 |
| 09 右下、03 | 有声书文件选择、锚章对照、未配对章节、试听、确认及解除 | F-06 |
| 24 左上～右下、17 | 能力清单裁剪纯图像页工具、缺音轨/未配对继续读、parser_version 失配重定位、混合导入逐书回执 | F-01、06、07 |

09 左下 AZW3 的“格式不支持”仅示意单个不受支持的变体。合法、无保护的 KF8 文件应成功导入，实机失败说明必须写明具体原因。所有新增和改版状态必须先用内置生图工具出稿，统一放入 `docs/design/reader-ui/`，登记图册、提示词与版本，并在本节引用。图 17 覆盖 ZIP 多书选择、异常恢复、网页净化提示和音轨替换。新增变体先补图。沿用书架、正文和工具的图标、字号层级与宿主主题约定，漫画页色保留原图。验收使用实机截图、任务和读回值。

### Readest 调用路径与 Reader 落点

以下永久链接定位 v0.12.16 的 `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3`。应用源码以 `apps/readest-app/src/` 为根，原生参照另注明。RDT 编号省略前缀。

| 功能与对照行 | 必查的 Readest 调用 | Reader 拟接入的实际路径与差异 |
|---|---|---|
| 服务识别和分发 C04-015 | [importBook · bookService.ts L500](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookService.ts#L500) → [DocumentLoader.open · document.ts L524](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L524)。重开另看 [readerStore 创建 DocumentLoader · readerStore.ts L273](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/store/readerStore.ts#L273) 与 [BookDoc 结构 · document.ts L116](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L116) | 新增 `src/back/formats.at`，串联 `uploads.at:finish_book` 与 `library.at:import_book_named_json`。导入和重开复用类型识别与能力清单。浏览器 `choose`、原生 `FileDialog` 及路径提示共用同一公布列表，未知类型拒绝。F-01 |
| ZIP 和 FBZ C04-014、004 | [openZipEntries · document.ts L273](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L273) → [makeZipLoader · document.ts L339](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L339) → [isFBZ 分支 · document.ts L596](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L596)，另核 [ZIP 扩展登记 · constants.ts L67](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/constants.ts#L67) | 先识别 EPUB/FBZ/CBZ 结构再决定是否展示成员。明确单书自动选入，多书按读者勾选分别提交。FBZ 必须匹配真实 FB2 成员，不回退到首项。通用图片 ZIP 自动转漫画在参考版缺完整证据，作为扩展核查。F-01、04 |
| CBZ、CBR 与页序 C04-005 | [makeComicBook 分支 · document.ts L581](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L581) → [trackWidePages · spread.ts L103](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/spread.ts#L103)、[measureWidePages · spread.ts L77](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/spread.ts#L77)，原生 [get_comic_page_sizes · comic_parser.rs L25](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src-tauri/src/comic_parser.rs#L25) | 新增 `src/back/comic.at`，从合法图片条目产生有序页清单和尺寸。使用 `foliate-comic-book.js:makeComicBook`，按页加载。CBR 全文阅读是额外目标，固定版的 ZIP 解析与缩略图记录不能证明可读 RAR。CBR 读取器另验并产生相同页接口。F-02 |
| 双页、RTL、条漫 C02-029 | [setCoverSpread · spread.ts L135](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/spread.ts#L135) → [固定版式属性写入 · FoliateViewer.tsx L838](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/FoliateViewer.tsx#L838) → [getScrollGapAttr · webtoon.ts L6](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/webtoon.ts#L6)，对照 [条漫接缝测试 · fixed-layout-webtoon-seam.browser.test.ts L97](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/__tests__/document/fixed-layout-webtoon-seam.browser.test.ts#L97) | `foliate-fixed-layout.js:FixedLayout` 与 `reading_page.at` 对接页序、缩放、拖动和连续滚动。封面单页、宽页独占，横排只改变视觉配对。缩略图、进度、书签永远指向原始页，窄屏切单页不跳位置。F-02 |
| MOBI、AZW、AZW3 C04-002～003 | [isMOBI 与 MOBI.open · document.ts L612](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L612)，原生 [parse_mobi_metadata · mobi_parser.rs L60](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src-tauri/src/mobi_parser.rs#L60)、[extract_mobi_cover_full · mobi_parser.rs L96](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src-tauri/src/mobi_parser.rs#L96) | 读 `foliate-mobi.js:isMOBI/MOBI.open` 的 MOBI6、KF8 和混合容器分支。新增 `src/back/reflow_formats.at` 产出书目、正文、脚注与资源映射，两端按检测出的体裁渲染，保留原文件名和摘要。封面损坏不冒充正文损坏。受保护内容具名拒绝。F-03 |
| FB2 与压缩 FB2 C04-004 | [isFBZ · document.ts L484](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L484)、[makeFB2 调用 · document.ts L627](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L627) → [computeBookNav · index.ts L137](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/nav/index.ts#L137) | `foliate-fb2.js:makeFB2` 解析展示，服务按 XML 层次、内部图片 ID、脚注和编码建目录与文本投影，禁止外部实体访问。F-04 |
| HTML、HTM、MHTML、MHT C04-009 | [HTML 分派 · document.ts L545](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L545) → [makeHtmlBook · html.ts L38](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/html.ts#L38) → [parseMhtml · mhtml.ts L68](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/mhtml.ts#L68)、[inlineMhtmlImages · mhtml.ts L124](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/mhtml.ts#L124) → [buildHtmlBook · htmlBook.ts L66](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/htmlBook.ts#L66) | 新增 `src/back/web_archive.at`，在断网环境用文档正文和包内资源生成净化投影。保留标题、内部锚和插图，去掉活动内容。若正文提取失败，只可退到已经净化且可核验的页面。URL 抓取交 019。F-04 |
| EPUB、TXT 和 Markdown C04-001、007～008 | [MD 与 TXT 分派 · document.ts L539](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/libs/document.ts#L539) → [TxtToEpubConverter · txt.ts L135](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/txt.ts#L135) 或 [makeMarkdownBook · md.ts L24](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/md.ts#L24)，另查 [groupTocSubitems · grouping.ts L62](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/nav/grouping.ts#L62) 与 [isBookNavCacheCurrent · index.ts L93](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/nav/index.ts#L93) | `importers.at:is_heading`、`library.at:toc_json/chapter_json` 提供可嵌套目录投影和 Markdown 书目、脚注。保留旧章号、段落与原件，避免转换导致旧书签失效。`epub.at` 核嵌入字体、SVG 封面和既有脚注边界。F-05 |
| 原文、范围和回访 C04-015，复用 C03-001、011、013、020 | [getCFI 调用 · useTextSelector.ts L501](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useTextSelector.ts#L501) → [resolveCfi · readest.ts L217](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/annotation/providers/readest.ts#L217)，阅读位置另看 [useProgressAutoSave · useProgressAutoSave.ts L9](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useProgressAutoSave.ts#L9) | `locator.at:locator_emit`、`library.at:reader_locator_select/put_reading_json` 与 `searchv2.at:search_book_v2_json` 共享格式定位。`importann.at:im_why`、`exportv2.at:export_annotations_v2_json` 同步处理新字段，按原件复核。引擎构造的章节位置不能自动当作 EPUB CFI。F-03～05、07 |
| 章节配对 C04-011、C05-022 | [对话框读取文件 · AudiobookPairingDialog.tsx L250](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/audiobook/AudiobookPairingDialog.tsx#L250) → [parseAudiobookFile · metadata.ts L64](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/audiobook/metadata.ts#L64) → [buildSequentialAudiobookMappings · mapping.ts L45](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/audiobook/mapping.ts#L45) → [replacePairedAudiobook · storage.ts L91](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/audiobook/storage.ts#L91) | 新增 `src/back/audio_pairing.at` 和阅读页配对入口。取真实音轨时长和 M4B 章节表，选一个书章和音章，按相对序号生成建议，越界保持未配对。读者预览、试听、确认后写本地配对，替换失败保留旧映射。F-06 |
| 旁白和网络消费者 C04-001、012～013 | [MediaOverlayTTS · MediaOverlayTTS.ts L71](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/mediaOverlay/MediaOverlayTTS.ts#L71)、[openAudiobookSession · openAudiobook.ts L104](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/audiobook/openAudiobook.ts#L104)、[openPseStreamBook · pseStream.ts L77](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/opds/pseStream.ts#L77) | 016 读 EPUB 旁白时段与文本锚，向 017 交付轨道和片段。按页、按时间段取资源的接口供 019/020 调用。播客及 OPDS 在线服务另验，不以本地样本计入。F-06、07 |

### 读写约束

- 接收文件先在暂存区核对实际字节、格式和成员，再发布受管原件、投影和书目。压缩文件按原始大小、条目数、逐项与总解压字节、图片解码像素和同时在用资源限制。T-00 按大书样本冻结精确预算和分类错误，覆盖路径、网页和桌面。阻止越界路径、链接、重名及不明确的嵌套解包。读取音轨或漫画不可将整体载入页面内存。
- 重复导入同一原件沿用查重与显式强制导入规则。容器内独立书按实际成员字节摘要查重，另记外层来源。取消停止后续项。失败保留已成功的书，不覆盖原件和注释。模拟写入中断后重启，核实未发布的对象可识别、已发布的书可打开。
- 新位置按格式、原件摘要、解析版本和资源 ID 记录。文本锚加原句、前后文及范围，图片锚加原页索引和页内归一化位置，音轨锚加轨道摘要和毫秒偏移。显示页码只在 UI 加一。不同版本投影无法唯一对应时提示重新定位。旧 EPUB、TXT、MD、PDF、AutoDown 仍走原定位器。
- 本地批注与 JSON 回导必须复核来源。与 Notes 协商格式支持后才能写入新类型共享来源，未授权或不支持时保持本地草稿并说明原因。纯图像页只有页书签，没有虚假文字工具。DOCX/RTF 的 C04-010 是基线外候选，未列入完成条件。

### T-00/T-01 冻结参数、能力清单与跨计划接口（2026-12-23）

执行基线核实：计划原 `base_commit` 为 `ed89488`；因 015 已交付并归档至 `main`（`9c631da`）且 §2/§5 依赖 015 阅读壳与选区链，本计划实施工作树 `D:/autostack/.wt/reader-016/auto-reader`（分支 `codex/reader-016-dev`）以 `9c631da` 为实际起点。原 base_commit 字段保留用于溯源。只读 Readest 提交 `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3` 经 `git show` 核验 §5 全部 41 处行号命中目标函数/分支。

冻结预算（所有入口共用，边界单位 = 字节 / 条目 / 像素；服务端与上传票据同码）：

| 预算项 | 冻结值 | 边界与失败码 |
|---|---|---|
| 非 PDF 外层出版物（含 ZIP/CBZ/FBZ/MOBI/FB2/HTML/MHTML） | 30 MiB（31,457,280 B） | `size == 上限` 接收，`上限 + 1` 拒绝 `too_large`；PDF 仍 64 MiB 拒绝 `file_limit`；空文件拒绝 `empty_file` |
| ZIP/RAR 条目总数 | 4096 条 | 原始中央目录逐条核验（不依赖 zip crate 折叠重名），超限 `entry_count` |
| 单项非图片解压字节 | 24 MiB（25,165,824 B） | `size == 上限` 允许，`上限 + 1` 拒绝 `entry_limit`（解压硬闸不信任声明） |
| 单张图片解压字节 / 解码像素 | 16 MiB / 40,000,000 px | 超限分别 `image_limit` / `pixel_limit`；PNG/JPEG 全量解码核验，GIF/BMP/WEBP 头与完整性检查 |
| 单压缩包累计解压字节 / 压缩比 | 128 MiB / 单项 1 MiB 以上 200:1 | `archive_total_limit` / `ratio_limit`（解压前拒绝，不写索引） |
| 路径与重名 | 无 `..`、绝对路径、盘符冒号、反斜杠、NUL、链接或大小写重名 | 拒绝 `unsafe_member` / `duplicate_member`；原始中央目录遍历保证重名不被库吞掉 |
| 漫画页数 / 文本章数 | 10,000 页 / 4,096 章 | `page_limit` / `too_many_chapters`；坏图页在原页号保留失败状态可重试/跳过，全部图片损坏才拒绝 |
| 网页/MHTML 单 part / 总 part | 32 MiB / 2,048 个 | 超出拒绝；`Content-Location` 与 `cid:` 资源按首次出现去重并记录 `duplicate_resources`，不发起任何外部请求 |
| 音轨配对 | MP3/M4A/M4B 时长须 >0 且 ≤24h；路径引用读取，单文件流式 sha256 | 错误扩展名或元数据无效拒绝 `format_mismatch` / `audio_invalid`；试听与播放经 Range 流式端点，不入页面整文件内存 |

- 扩展名与内容错配规则：跨容器家族错配拒绝 `format_mismatch`（如 `.epub` 内非 EPUB ZIP、MOBI 内容冒充 `.txt` 等；`.mobi/.azw/.azw3` 与 `.html/.htm` 与 `.mhtml/.mht` 家族内按真实内容解析，保留用户原扩展名与格式记录）；大小写后缀（如 `.MOBI`、`.CBZ`）统一小写后判定通过。
- 统一格式能力清单（存于 `<data>/format-books/<bid>.json` 并经 `GET /api/library/books/:id/formats-capabilities` 与书目读回暴露）：字段 `read`、`toc`、`search`、`text_selection`、`annotation`、`page_bookmark`、`spread_rtl`、`webtoon`、`narration`、`pairing`。EPUB/TXT/MD/PDF/AutoDown 维持既有合同并补对应能力清单；MOBI/AZW/AZW3/FB2/FBZ 全文本能力为 true、`page_bookmark` false；HTML/HTM/MHTML/MHT 文本能力 true；CBZ/CBR 仅 `read/toc/page_bookmark/spread_rtl/webtoon` 为 true，`search/text_selection/annotation` 为 false（服务端同样拒绝对纯图像页写文字批注）。
- 冻结定位字段：扩展 `reader-locator` v1 新 `kind`：`fmt_text`（非 EPUB 文本，含 `resource.spine_index`/`resource.href`（服务投影资源 ID `sec-N`）、空 `cfi`、逐字 `quote`/`context`/`occurrence`，以及 `format`、`parser_version`）、`page_image`（漫画页书签/页内点，含 0 基 `page_index`、归一化十进制字符串 `nx`/`ny`）与 `audio_point`（含 `track_sha256`、整数 `start_ms`）。`parser_version` 失配或原件 `source_hash` 不符返回 `needs_relocate`，绝不自动跳第一处；旧 EPUB/TXT/MD/PDF/AutoDown 锚路径不变。
- 与 015 阅读壳对接：016 复用 `reading_page.at` 文档表面与命令队列；非 EPUB 格式通过 `/api/reader/epub/open` 同源会话接口（扩展校验非 PDF 的书目 `source_hash`）装载 `native-host.html` + `engine-adapter.js`；adapter 从 URL 读取真实 `fmt` 与格式元数据装载，不再硬编码 `product.epub`。015 窗格/位置消费侧不变；纯图像页 adapter 不挂文字选区工具。
- 与 017 音轨/旁白接口冻结：配对清单与旁白索引均为 JSON（`version:1`、`book_id`、`source_hash`、`tracks:[{track_index, path_or_resource, format(mp3|m4a|m4b), track_sha256, duration_ms, chapters:[{index,title,start_ms,end_ms}], missing:bool}]`、`mappings:[{book_chapter(1基), resource_id, track_index, audio_chapter_index, start_ms, end_ms}]`、`narration:{tracks, segments:[{chapter_index, text_href, text_id, track_index, start_ms, end_ms}]}`、`revision`）。017 按 `(track_sha256, start_ms, end_ms)` 与 `resource_id` 消费片段；016 提供试听端点与最小试听播放，播放控制/进度跟随/TTS 由 017 实现。
- 与 Notes 共享来源协商（§10 待澄清项处置）：新格式本地批注与 JSON 回导先完整本地闭环；写入 Notes 共享正文前须逐项核验 Notes 来源类型授权，未获授权或类型不支持时保持本地草稿并返回具名说明（不伪称已同步、不阻塞本地读写）。此项按 §10 规则记为已明确的本地优先边界。
- T-00 解析器、许可与工具冻结：MOBI6/KF8/FB2/HTML/MHTML/SMIL/MP3/MP4 元数据与净化全部由自包含 sidecar `src/back/reader_formats/engine.rs`（`reader016-fmt-1`）实现，crate 固定 `libloading =0.8.9`、`roxmltree =0.18.1`、`encoding_rs =0.8.44`、`zip =3.0.0`、`png =0.18.1`、`zune-jpeg =0.5.15`、`html5ever =0.27.0`、`markup5ever_rcdom =0.3.0`、`base64 =0.22.1`（均经 `cargo check --offline` 实测可离线解析）。CBR 使用随应用受管资产分发的 UnRAR 6.24 `unrar.dll`（`RAR_DLL_VERSION=8`，SHA-256 `82c85d0c099e3db20bae426f9476fba0b328296013d15c347ea63b6ee0893735`，UnRAR license 允许再分发，许可全文 `LICENSE-unrar.txt`，digest 绑定于 `manifest.json` 且运行前再校验；HTTP `.dll` 请求显式拒绝）。运行时不依赖 Calibre、7-Zip、ffmpeg 或 Readest 检出；它们只在显式样本生成/对照阶段使用（Calibre 6.24 生态 `ebook-convert` 生成 MOBI 源文件、PyAV 18.0.0 / `imageio-ffmpeg` ffmpeg 7.1 生成音频并对 M4B 章节做独立 oracle）。

### 规范增量

| ID | 交付时更新的路径 | 变更前 → 变更后 | 验收 |
|---|---|---|---|
| SD-01 | `docs/specs/reader/real-library.md`、`docs/specs/reader/library-workspace.md` | 有限后缀和逐书导入 → 内容识别、容器内选择、能力清单及逐书回滚 | AC-01 |
| SD-02 | 新建 `docs/specs/reader/document-formats.md`，更新 `docs/specs/reader/epub-engine-reading.md` | 单 EPUB 文件装载 → 按格式和资源投影分发，保留 EPUB 兼容、图像页与新文本锚 | AC-02、03 |
| SD-03 | `docs/specs/reader/reading-annotations.md` | 旧格式选区核验 → 新类型来源、局部锚及回导验证，旧文件可读 | AC-03、05 |
| SD-04 | 新建 `docs/specs/reader/audiobook-pairing.md` | 无配对 → 书章与音轨索引、试听、替换、解除和失效策略 | AC-04 |
| SD-05 | `docs/specs/reader/readest-interface-parity.md` | 现有书架与正文 → 漫画、配对与各格式能力提示，附两端实机证据 | AC-05 |

另在交付时更新设计 10、路线 016、图册和逐行能力分工，分别记录格式、动作、平台及失败边界。

## 6. 测试设计

所有用例未执行。work 使用自制或允许再分发的样本，为每种格式独立准备书名、作者、章节树、资源摘要、预期原句或页序、时轴清单。Vue 与 Windows 原生 VM / AV 各自从书架实际选择导入、读回和重启，旧 API 测试仅作补充。review 在同一版本独立复演，merge 再核受影响组合。

| ID | 样本和操作 | 通过依据与负控 | AC |
|---|---|---|---|
| F-01 | 路径、浏览器字节和桌面多选混合导入。含大小写后缀、两书 ZIP、重复项、空包、扩展名错配、超限和取消 | 列出每项结果，成员与独立导入去重，摘要逐字节一致。每项预算核边界、边界前后一个单位。拒写再启动无幽灵书目，其他书完好 | AC-01 |
| F-02 | CBZ、CBR 分别含封面、页 1/2/10、跨幅、末单页及损坏图。单双页、RTL、缩放拖动、条漫、关书重开 | 对拍实际页序和页书签。用色带检查分数缩放接缝，重组不漏页或重复，坏页能识别并继续。长条滚动核可见窗口的解码量及离开后的资源释放 | AC-02 |
| F-03 | MOBI6、AZW、中文 AZW3、混合 KF8 和大书。跳目录、脚注、搜同句第二处、选区标注、导出再回导 | 预期编码、图文与锚点一致。坏封面要降级，损坏正文和不支持的受保护文件拒绝。相同书名但不同原件不得复用锚 | AC-03 |
| F-04 | FB2、FBZ、HTML、HTM、MHT、MHTML 逐个打开目录、图、脚注，选区搜索及批注回访 | 断网保留包内资源。重复资源名、外部实体、活动内容或不明来源不得触发外部请求与执行。正文提取不确定时保留可核验内容或明确失败 | AC-03 |
| F-05 | EPUB 嵌入字体、SVG 封面、TXT 复合章题和 Markdown 元数据、脚注。用旧书库和旧段落批注升级再冷开 | 显示目录与样本树一致，旧锚仍命中。原文变更有明确提示，未改源书。核 PDF 旧页书签与 AutoDown 旧卡片位置 | AC-03、05 |
| F-06 | EPUB 配对 MP3、M4A 和含多章的 M4B，缺序章并偏移一章。选择锚、试听、确认、换文件失败、解除。另测含旁白 EPUB | 逐段对拍毫秒起止与章 ID，开头和结尾多余章节保持未配对。错误替换不丢旧配置，移走音轨仍能读。解除不动用户原件。017 真消费片段时复测 | AC-04 |
| F-07 | 两端快速在漫画、文本、音轨之间切换，模拟断流、旧回执、书目移除、错来源及缺资产。测试 1200×800、480×900、375 宽、明暗和键盘 | 捕获首屏、正文、失败、恢复的实机图与状态。关闭后取消在途页请求、释放解码与试听资源。错来源拒写。每个支持动作有实证，每个不支持动作无误导入口 | AC-05 |

模板从实施树根运行。`$out` 是本轮新目录，`$auto`、`$toolchain` 为核验过的 CLI 和工具目录，`$inputs` 为 T-01 建立的样本、工具、宿主和资产摘要清单。`$p` 取 `vue`、`vm`，`$server` 独立取 `rust`、`vm`。新增 `verify_document_formats.py` 按格式、操作和平台收齐结果，漏项、空集和跳过必需动作都返回失败。

```powershell
python -B tests/product/verify_import_transport.py --auto-bin $auto --server $server --toolchain-root $toolchain --out-dir "$out/import-$server"
python -B tests/product/verify_epub_product.py --profile $p --auto-bin $auto --out-dir "$out/epub-$p"
python -B tests/product/verify_document_formats.py --profile $p --inputs $inputs --out-dir "$out/formats-$p"
```

工作阶段记录实际依赖提交、可重建命令、各样本内容摘要、内存和耗时、操作证据及服务读回。旧 PDF 和 AutoDown 验证分别沿 [012 报告](../../reports/reader-012-pdf.md) 和 [014 报告](../../reports/reader-014-autodown.md) 重建相应输入。以受影响的路径复演，不复用历史通过数量。资产清单比对须包含既有 PDF 文件和新格式依赖。

## 7. 验收标准

| ID | owner_stage | 通过条件 |
|---|---|---|
| AC-00 | work | 阅读壳、播放器和服务能力已对接样例，所有新界面已有生图参照，冻结解析器、许可和预算。关键依赖未决时相关任务不能完成 |
| AC-01 | work | F-01 三条入口导入、去重、失败回滚及资源限制均通过 |
| AC-02 | work | F-02 两种漫画均实际可阅读，页序、条漫、缩放、书签和重开正确 |
| AC-03 | work | F-03～05 每种目标文本格式均有真实正文、搜索、定位和批注回访，旧格式继续兼容 |
| AC-04 | work | F-06 三种音频与旁白索引、试听、解除、失败保留通过，017 可据清单接入 |
| AC-05 | work | F-05、07 两端状态、资源释放、回归和来源校验有实证，网络及播放能力单列 |
| AC-06 | review | 独立复演 AC-00～05，逐项核验指定版本，不以底层库存在或其他格式通过代替 |
| AC-07 | merge | 合并验证、规范、图册、报告、归档和实际清理结果均可追踪 |

## 8. 执行步骤

计划簿记在主检出。拟用 `D:/autostack/.wt/reader-016/auto-reader`、`codex/reader-016-dev`，实施和独立复审顺序使用同一树。开始时核实实际工作位、基线与依赖。任务跟踪器可用时按下列 ID 登记责任、前置和结果。

- [x] T-00 · work · 无前置。核 §5 固定源码与本机依赖。用 CBR、KF8、FB2、MHTML 和 M4B 样本试验双端读取、许可、资源限额、书库写入与 015/017 接口。AC-00。
- [x] T-01 · work · 依赖 T-00。按 §5 先补设计图，冻结格式字段、能力表、定位和样本。新增 `tests/product/verify_document_formats.py`，建立 F-01～07 及拒绝对照。AC-00。
- [x] T-02 · work · 依赖 T-01。实现 `formats.at`、`valid_name`、`import_book_named_json`、选择器与 ZIP 事务，跑 F-01。SD-01、AC-01。
- [x] T-03 · work · 依赖 T-02。实现 `comic.at` 与 `mountProbe` 的固定版式分支，核页序、条漫、资源回收 F-02。SD-02、AC-02。
- [x] T-04 · work · 依赖 T-02。新增 `reflow_formats.at`、`web_archive.at`，扩展 `toc_json`、`locator_emit` 与搜索、批注和回导。F-03～05、SD-02～03、AC-03。
- [x] T-05 · work · 依赖 T-01。新增 `audio_pairing.at` 与配对界面，串行接入阅读页，输出真实音轨时轴和试听证据。F-06、SD-04、AC-04。
- [x] T-06 · work · 依赖 T-03～05。重建受管资产和双端样本，跑 F-01～07 与受影响旧格式回归，写 `docs/reports/reader-016.md`。SD-05、AC-05。
- [x] T-07 · review · 依赖 T-06。暂停写入，独立复演并在 `docs/reviews/reader-016-r*.md` 记录提交与裁决。AC-06。
- [x] T-08 · merge · 依赖 T-07。合并后复验共同入口、规范增量与导航，记录交付提交并归档。AC-07。
- [x] T-09 · merge · 依赖 T-08。核主干、留存样本与原始证据，按保护检查处理本计划工作树并如实登记清理结果。AC-07。

## 9. 复审记录

- 2026-12-22 · stage: new | plan_id: READER-016 | plan_revision: 1 | outcome: pass | next: work T-00。仅完成草案，以本计划 §1～8 和 §4 固定提交为输入。实施、验收和独立复审均待执行。

- 2026-12-23 · stage: work | plan_id: READER-016 | plan_revision: 1 | task: T-00 | outcome: pass | next: T-01。worktree=`D:/autostack/.wt/reader-016/auto-reader`，branch=`codex/reader-016-dev`，实际基线 `9c631da`（含已交付 015；原 `base_commit=ed89488` 保留溯源）。① Readest 固定提交 `3cc39ad7` 的 §5 全部 41 处行号经 `git show` 逐行核验命中（证据 `plan-artifacts/reader-016/t00/readest-source-lines.json`）。② 工具与许可探针：离线依赖 `cargo check --offline` 11.67s 通过；自包含 sidecar `engine.rs` 在 scratch 驱动 `dep-probe` 中 `cargo run --offline` 编译 4.67s、全样本断言探针运行约 1.2s，**42/42 PASS、0 FAIL**（驱动日志 `plan-artifacts/reader-016/t00/probe-run.log`）。③ CBR 实证：纯 Python RAR4 stored 多页生成器（带正确 13B 主头、`LONG_BLOCK` 32B 文件头与 CRC）生成 7 图 CBR（33,161 B），`unrar.dll`（v8，SHA-256 `82c85d0c…` 匹配）经单遍 `UCM_PROCESSDATA` 回调按上限流式提取逐字节与源一致，独立 `7z t`（23.01）校验通过；CBZ/CBR `comic_project` 均约 90–130ms 输出同序 7 页（`0-cover,1,2,3-wide,4-bad,5,10`），第 5 页损坏图原位标记 `ok:false`，其余 6 页 PNG 全量像素解码尺寸正确，坏页重试具名 `bad_page`、好页重试成功。④ MOBI 实测：Calibre 生成 MOBI6(`book6.mobi` v6 PalmDOC)、AZW(v6)、中文 KF8(`chinese.azw3` v8)、组合容器(`combo.mobi` boundary=9) 及 777KB 大书，sidecar 解析原句/脚注/章节标题正确（组合容器选中 KF8 part），DRM 加密位补丁负控具名 `drm_protected`。⑤ 文本与网页：FB2/FBZ（精确选 `content/real.fb2` 不回退首项）、HTML、GBK `HTM`、MHTML/MHT（CID 与 Content-Location 映射、重复资源去重计数）原句命中且 XHTML 无 `<script>`/on* /外部 URL；XXE DTD 拒绝 `unsafe_xml`。⑥ 音频与旁白：MP3 3 个与 M4A 2 个时长在生成窗口内（3239/3631/4127ms、3400/3800ms）；含 4 章 `chapters.m4b` 解出 0/4000/8000/12000ms 边界与 PyAV 18 独立章节 oracle 逐毫秒一致；`media-overlay.epub` 提取 1 轨 3 段 SMIL（含文本锚与毫秒偏移）。⑦ ZIP/负控预算与分类码实测：空包 `empty_archive`、越界 `unsafe_member`、原始中央目录重名 `duplicate_member`、炸弹 `entry_limit`、非内容后缀错配拒绝、无图 CBZ `no_images`、无 FB2 成员 FBZ `fbz_member_missing` 全部命中。⑧ 预算、能力清单、locator 新 kind、015 表面与 017 音轨 JSON 接口已冻结于 §5 上表；Notes 新类型共享来源按 §10 规则采用本地优先边界（未获 Notes 类型协商支持前保持本地草稿并具名说明）。测试纪律：上述编译与样本生成均在显式准备/探针阶段执行；探针本体为一次性命令非产品测试函数，后续正式 F-01～07 用例由 T-01 在 `verify_document_formats.py` 中落地并按 ≤10.000s/叶计量。

- 2026-12-23 · stage: work | plan_id: READER-016 | plan_revision: 1 | outcome: execution_done | work_tasks: 7/7 (T-00..T-06 complete) | current_step: 7 / total_steps: 10 | next: T-07 final independent review. worktree=`D:/autostack/.wt/reader-016/auto-reader`，branch=`codex/reader-016-dev`，base `9c631da`（原 `base_commit=ed89488` 溯源保留），work 交接 HEAD=`5d43f707072a7c263f74b70cc1b707b41236e177`（含实现、测试、规范、报告与固化截图证据，工作树提交时 `git status` 干净）。 正式预构建：`prepare_document_build.py` 干净无 `--skip` 全量 `b08`（`resource_wait_s=160.0s`、gen-vue 305.220s、cargo dev 40.594s、Vite 23.305s、AV 158.392s）；正式统一双端 `verify_document_formats.py`（`script_sha256=875fb105…`、`harness_sha256=55059711…`、`inputs_sha256=46c1b2b5…`、`binary_sha256=555e8cc1…` 双轨一致）：`vm` 26/26 PASS（7 父组全 PASS、not_run=0、最大外层叶 9.7371s、统一总墙钟 152.518s），`vue` 26/26 PASS（最大外层叶 5.6883s、总墙钟 86.894s），两轨 `--collect` 独立复核均 exit=0，`--self-test` 8/8 反例 PASS。旧回归预构建实测：`verify_import_transport` 新增 `--server-bin` 零构建 30/30 PASS（exit 0）、PDF 三组 11+7+5=23/23 PASS（三组 `collect` 均 exit 0）、AutoDown API 16/16 与浏览器 6/6 PASS；旧 `verify_epub.py` 双档各 21/22（仅旧 `zipfx.zip` 期望码 `unsupported` 与 016 容器内容级具名码 `zip_no_books` 之差，包仍拒绝且零写入），旧 `verify_reading_preferences.py` 双档各 25/28（`P-02` 三项 UI 切域步进腿失败，已实测后端偏好 API 正常、016 对抽屉代码零 diff，详见报告 §6 归因，未改旧 oracle）。`verify_epub_product.py`/`test_reader_import_budget.py` 因体内 `auto run -r vm` 退役构建车道未原样运行，按 015 §5 先例登记并以预构建组覆盖。详见工作树 `docs/reports/reader-016.md` 与 `docs/plans/evidence/016/`。待 review 门：AC-06 独立终审；待 merge 门：AC-07 合并、`roadmap-v0.6.md` 与 `ownership.md` 归档链接更新、归档与 `wt-guard` 清理。

- 2026-12-23 · stage: review | review_scope: final | plan_id: READER-016 | plan_revision: 1 | outcome: needs_fix | reviewed_commit: 5d43f707072a7c263f74b70cc1b707b41236e177 | review_doc: `docs/reviews/reader-016-r1.md` @ `2504a78a93a25940b808e71f8b93c694498bcb16` | affected: AC-03, AC-05, AC-06（SD-02, SD-05） | reviewer: Kimi Code 独立 reviewer 子代理（独立上下文，非实现会话） | next: status 回 `executing`，reopen T-05/T-06 修复 016 `format-adapter-016.js` 悬浮 `pairBar`（z-index:56）遮挡 015 样式抽屉 `全局默认` 导致点击打开配对且 `P-02` 双端 3 项失败（Finding F-01）；修复后更新资产绑定与永久 UI 断言，新跑统一双端（全叶 ≤10s）及 `verify_reading_preferences.py --inputs` 双轨 28/28，修正报告 §6.3 归因后回 `execution_done` 交独立复审；work 自有 AC-00/01/02/04 本次独立复演通过（统一 vm/vue 各 26/26、最大外层 9.6131s/6.7063s，import_transport 30/30、AutoDown API 16/16），`verify_epub` 的 `zip_no_books` 具名码裁定非阻断可接受，T-08/T-09 与 AC-07 仍留 merge。

- 2026-12-23 · stage: work | plan_id: READER-016 | plan_revision: 1 | outcome: execution_done | task: repair-round-1 (reopened T-05/T-06) | work_tasks: 7/7 (T-00..T-06 complete) | current_step: 7 / total_steps: 10 | handoff_commit: 9ff18b7fb2986ab5516a59a8465e175b39876594 | next: T-07 r2 final independent review（review_scope: final，复验 F-01 与 AC-03/AC-05/AC-06 及 SD-02/SD-05）
  - r1 Finding F-01（review r1 `needs_fix` @ `5d43f707072a7c263f74b70cc1b707b41236e177`，review 文档 `docs/reviews/reader-016-r1.md` @ `2504a78a93a25940b808e71f8b93c694498bcb16`）已修复：根因为 016 `pairBar` 原 `right:10px;top:8px;z-index:56` 覆盖 015 抽屉 `全局默认`（`z-30`）；修复为左下 `left:12px;bottom:64px;z-index:20` 且仅 EPUB 挂载，`manifest.json` 与 `b08` 资产/delivery 已同步（后端二进制 sha 未变）。撤回此前报告中「与 016 无关」的错误归因，详见更新后 `docs/reports/reader-016.md` §6.3。
  - 工作树提交链新增修复提交 `73cd5ab4d25cec8c2f4f8fadcb0957fa62ce8e4a`（代码/测试/harness/SD 规范/ownership），报告与固化证据提交 `9ff18b7fb2986ab5516a59a8465e175b39876594`；提交后工作树 `git status --porcelain` 为空。新增永久防遮挡叶 `F-07d`（1200/480/375 三视口 elementFromPoint 自命中、重叠面积 0、无 force 鼠标点击切 global 域不开配对再切回本书域），并加固 harness `free_port` 过滤 Chromium 受限端口（修复 OS 抽到 6666 致 `ERR_UNSAFE_PORT` 的环境偶发）。
  - 最终同脚本同 harness 正式统一双轨：固定脚本+端口过滤 harness 版本下 `vm` **27/27 PASS**（父组 7/7 PASS，not_run=0，最大外层叶 **8.7374s**，统一总外层墙钟 141.368s，占用检查 `resource_wait_s=0.024s`），`vue` **27/27 PASS**（最大外层叶 **4.9577s**，总墙钟 79.085s，`resource_wait_s=0.02s`），两轨 `--collect` 独立复核与报告生成前重跑均 exit=0，`--self-test` **8/8 PASS**。四重绑定哈希：`script_sha256=bfcbefc1527573e7f9e10f427086d328d7f3094e5ab347efaa7f5746ad1ec8a7`、`harness_sha256=0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`、`inputs_sha256=e638357b75877acd69a50ebdb50fc74ddbacb4e6f065c5bc4a38ace0da114b7c`、`binary_sha256=555e8cc1dc7d40def30bac26960b8430f36606bd6461f1a5de5a86316f474095`。所有历史超 10s/失败尝试均保留记录于报告 §5.3。
  - F-01 修复后旧偏好回归 `verify_reading_preferences.py --inputs` 双轨各 **28/28 PASS（exit 0）**：`vue` 77.934s（目录 `runs/repair1-prefs-vue`）、`vm` 56.563s（目录 `runs/repair1-prefs-vm`），运行所用 `delivery.json` sha 与上述统一批一致（`e638357b75877acd69a50ebdb50fc74ddbacb4e6f065c5bc4a38ace0da114b7c`）；28 条 case/outcome 明细与 summary sha256 已固化在 `docs/plans/evidence/016/unified-summary.json`。非阻断项同步闭合：SD-01 补 `zip_no_books` 具名码、SD-05 更新左下入口与层级说明、`ownership.md` 受控分类与汇总行重算一致。
  - 测试纪律与资源记录：正式批外层包装器按占用纪律等待他方测试/编译任务清零并 CPU<65%（≤10s 切片轮询、≤30s 进度日志，不停止任何他方进程）；外层机器占用等待 `resource_wait_s` 实测 `vm` **476.735s**、`vue` **6.588s**（与统一脚本内 `cargo/rustc` 等待 `vm` 0.024s、`vue` 0.02s 分开记录于报告 §5 与 `unified-summary.json`）。冻结边界：017 播放/TTS、019/020 在线源、Notes 未授权共享类型本地优先、`verify_epub.py` 对 `zip_no_books` 码集合差异（r1 已裁定非阻断可接受）维持原合同。

- 2026-12-23 · stage: review | review_scope: final | plan_id: READER-016 | plan_revision: 1 | outcome: pass | reviewed_commit: 9ff18b7fb2986ab5516a59a8465e175b39876594 | review_doc: [docs/reviews/reader-016-r2.md](../../reviews/reader-016-r2.md) @ `b7f7b1566c58dc4ed96bbb66ad7949d14f482960` | affected: AC-06（闭合 r1 Finding F-01 对应 AC-03/AC-05 与 SD-02/SD-05；AC-00～AC-05 全闭合，T-00～T-07 完成，AC-07 与 T-08/T-09 留 merge） | reviewer: Kimi Code 独立 reviewer 子代理（独立上下文，非实现会话） | next: Plan `status` 置 `reviewed`、T-07 勾选 `[x]`（`current_step: 8`），交 merge T-08/T-09 合并复验、规范/路线图/ownership 归档链接发布（保留主检出 `roadmap-v0.6.md` 用户 WIP）、归档与 wt-guard 保护清理。r1 F-01 经 reviewer 三视口自写脚本独立复演闭合（重叠面积 0、无 force 点击切 global 且服务端 `global.font_size` 落盘 `None→17`、非 EPUB 零 `pairBar`）；reviewer 本轮亲测 `F-07d` 单叶 vm 7.5778s/vue 3.3249s（≤10s）、相邻受影响叶 F-06c/F-07a/F-07c 双轨全 ≤10s、`verify_reading_preferences` 双轨各 28/28 PASS（48.2946s/52.3006s）与 `--self-test` 8/8；完整 27 叶统一双轨复用 work `r9` 同哈希冻结证据（27/27、最大外层 8.7374s/4.9577s，已核回执哈希并复跑 CLI `--collect` exit 0，非 reviewer 亲跑全量批）。


- 2026-12-23 · stage: merge | checkpoint: prepared | plan_id: READER-016 | plan_revision: 1 | outcome: pass | reviewed_commit: 9ff18b7fb2986ab5516a59a8465e175b39876594 | next: rebase + ff-only land。主检出 Plan 为 `status: reviewed`、r2 `review_scope: final` verdict `pass`（`docs/reviews/reader-016-r2.md` @ `b7f7b1566c58dc4ed96bbb66ad7949d14f482960`）；worktree HEAD `b7f7b156…` 为 `reviewed_commit` 纯文档后代（`src`/`tests`/`docs/specs`/`pac.at` 零 diff），工作树 `git status` 干净，`wt-guard.ps1` 返回 `wt-guard: clean`。
- 2026-12-23 · stage: merge | checkpoint: landed | plan_id: READER-016 | plan_revision: 1 | outcome: pass | delivery_commit: a7ee91142e5fcaa38724e66225b79b2a509f3ad0 | next: canonical_verified。rebase 到当前 `main`（`aaf3703`）前后工作树均 clean、`wt-guard.ps1` clean；`git range-diff 9c631da..b7f7b15 aaf3703..a7ee911` 全部提交 `=` 等价（共 10 个提交，映射示例：`reviewed` 原 `9ff18b7fb2` 的 rebase 后对应提交为 `5fb222e4bb83712bf630e311eb43f0675c1a2ff8`，逐提交 old→new 全量映射见报告 §9）；`git merge --ff-only codex/reader-016-dev` 成功，`main` 落地提交 `a7ee91142e5fcaa38724e66225b79b2a509f3ad0`，落地后 `main` 自测 `--self-test` 8/8 PASS（0.305s）且用户未提交 WIP/未跟踪文件零变化。
- 2026-12-23 · stage: merge | checkpoint: canonical_verified | plan_id: READER-016 | plan_revision: 1 | outcome: pass | delivery_commit: a7ee91142e5fcaa38724e66225b79b2a509f3ad0 | next: archived。落地树 `src`/`tests`/`docs/specs`/`pac.at` 与被审 `reviewed_commit` 逐字一致（`git diff` 为 0）；11 项受管源码/测试/canonical spec 在 `main` 上的 SHA-256 已实测核对（其中 `format-adapter-016.js` `81d30f9036076f5e…`、`verify_document_formats.py` `bfcbefc1527573e7…` 与送审脚本哈希完全一致）；SD-01～05 canonical spec（`supersedes_spec_components` 5 份与 `new_spec_components` 2 份）均存在且头部 `状态：current-state` 与实现一致，无冲突文档状态；`specs.json` 未触碰。
- 2026-12-23 · stage: merge | checkpoint: archived | plan_id: READER-016 | plan_revision: 1 | outcome: pass | delivery_commit: a7ee91142e5fcaa38724e66225b79b2a509f3ad0 | next: cleaned（T-09 保护清理，完成后单独提交 cleaned 回执并勾选 T-09）。`git mv` 归档至 `docs/plans/archived/016-document-formats.md`；frontmatter `status: archived`、`delivered: true`、`delivery_commit: a7ee91142e5fcaa38724e66225b79b2a509f3ad0`、`current_step: 10`（`plan_revision: 1`、`base_commit` 溯源保留）；T-00～T-08 `[x]`（9/10），T-09 显式留 `[ ]` 待清理。同步发布 `docs/reports/reader-016.md`（追加 §9 合并记录）、`docs/roadmap-v0.6.md` 016 行与状态行（用户第 12～13 行 WIP 保留在工作区未提交）、`docs/README.md`、`docs/design/10-readest-delivery.md`、`docs/design/reader-ui/README.md` 与 `index.html`（016 `done: true` 自动指向 `plans/archived/`）、`docs/research/readest/ownership.md` 链接（分母与分类数字不变）、两份新 spec 头部计划链接，并修正归档 Plan 内相对链接为 `../../reviews/...`。历史 review r1 正文记录当时活跃路径的文字属历史原貌保留。

- 2026-12-23 · stage: merge | checkpoint: cleaned | plan_id: READER-016 | plan_revision: 1 | outcome: pass（cleaned，T-00～T-09 10/10 完成，`current_step: 10` / `total_steps: 10`） | cleaned_facts: 分支顶端 `a7ee91142e5fcaa38724e66225b79b2a509f3ad0`（rebase 落地提交）经 `git merge-base --is-ancestor` 核实已完整落在 `main`（归档提交 `3ec5b893c91e8d46ef177b1079d4a71d1abcf00e` 之上）；移除前 fresh `wt-guard.ps1` 返回 `wt-guard: clean — D:\autostack\.wt\reader-016\auto-reader 下无任何 reparse point` 且 `git status --porcelain` 为空；工作树经非 `--force` 的 `git worktree remove` 移除、已合并分支 `codex/reader-016-dev` 经 `git branch -d` 安全删除、空组目录 `D:/autostack/.wt/reader-016` 已删除（resolved path 校验位于组内且无 reparse point）。 | scratch_and_retention: 自有 scratch `D:/autostack/plan-artifacts/reader-016/` 原 `267604` 文件、`10705538147` 逻辑字节已全部删除（`active_scope_removed=true`，剩余 0 字节）；他方 `D:/autostack/plan-artifacts/plan-016`、共享 `plan-012`（含预编译二进制所在 target）与其他 agent 进程均未触碰。 | evidence_zip: 具名留存 `D:/autostack/plan-artifacts/.retention/receipts/reader-016-evidence.zip`（SHA-256 `0dff32bb4ebf2e2dbf96299c716ca557473b5ad10424f35172a2c513450926a4`，279 个文件，未压缩 571527 B、zip 266252 B；含 b08 `delivery.json`/`prep-meta.json`、r9 双轨全部 54 份 `receipt.json` 与 `summary.unified.json`/`summary.json`/日志、`r9-dual-results.json` 外层占用门等待、修复后偏好双轨 28/28 `summary.json`、`merge-facts.json` rebase 映射与 reviewer r2 JSON 证据、复跑脚本快照），登记于 `policy.json` `merge_closeouts`/`last_merge_closeout` 与 `receipts/reader-016-scope-cleanup.json`；具名 hold 释放条件：READER-021 跨计划终验复核通过或 AutoReader owner 明确确认无需重放后删除该 zip（zip 在 `.retention/receipts/` 非活跃 scratch 目录）。全部正式截图（28 张）、逐叶耗时/哈希 `unified-summary.json`、报告与 r1/r2 Review 已在 git `main` 固化。落地后代码/测试/规范与被审树逐字一致，按纪律复用 r9 与 r2 证据，另在 `main` 实测 `--self-test` 8/8 PASS 与本次 `index.html` `node --check` PASS。
## 10. 待澄清事项

- ~~T-00 CBR 许可与可行性~~（2026-12-23 已闭合）：UnRAR 6.24 `unrar.dll` 官方许可允许随软件再分发且禁止逆向压缩算法，许可文本与 SHA-256 已绑定入库；完整 7 图 CBR 全页提取/像素解码/页序/重试已在 sidecar 验证，双后端（Rust 与 VM）产品内 `format_engine` 挂载在 T-02 编译链路实测（VM 侧使用同一 `reader_formats` sidecar ABI，与 012/015 同源）。
- Reader 与 015、017 在 T-00 用混合方向漫画、旁白 EPUB 和缺音轨样本确认接口，明确加载、取消和释放责任。依赖受阻时保留具体样本、维护仓和下一次验证条件。
- Reader 与 Notes 在 T-01 用新类型定位和错版本核验授权、快照与读回。未具备协商支持的共享类型逐项标注，不能影响旧书和本地批注。如需收缩格式、改变既有合同或调整用户已定预算，由产品负责人明确裁定后升版。
