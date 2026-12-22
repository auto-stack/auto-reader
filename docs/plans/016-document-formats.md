---
plan_id: READER-016
status: drafting
feature_name: 全格式阅读引擎与有声书配对
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-22
plan_revision: 1
current_step: 0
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

Reader 保留 `.at` 业务、AutoUI 文档宿主与只读离线引擎资产。现有 Foliate 固定版本为 `3d7941954a98b136316a795e8200d60c9643b141`。按 [产品资产构建入口](../../tests/product/prepare_product_assets.py) 记录实际引擎、受管适配器、许可与文件摘要。需要原生解析时沿 012 的独立组件方式验证适用工具和两种后端。CBR 读取器、MOBI/KF8 文本抽取、音频元数据和网页净化库先做许可、资源及平台可用性试验。应用不依赖 Readest 检出、探针或外部阅读器。

## 4. 需求分析与背景调查

依据 [产品设计 §3～7](../design/01-product-design.md)、[跨计划设计](../design/10-readest-delivery.md)、[路线 016](../roadmap-v0.6.md#reader-016)、[能力分工](../research/readest/ownership.md#reader-016)、[代码地图 §4](../research/readest/code-map.md)、[006 格式矩阵](../research/readest/capability-matrix.md)、[书库规范](../specs/reader/real-library.md)、[PDF 页契约](../specs/reader/pdf-reading.md) 和 [AutoDown 规范](../specs/reader/autodown-reading.md)。用户要求逐计划列出可定位的 Readest 实现与统一生图稿。草拟阶段只写本合同。后续按已有授权处理 Reader 与必要依赖，不推送或改动他人工作。

当前 [本地导入](../../src/back/library.at) 的 `import_book_named_json` 只分发 PDF、EPUB、TXT、Markdown、AutoDown 和专用书包。[上传端](../../src/back/uploads.at) 的 `valid_name`、[浏览器选择器](../../src/front/file_host.ts) 和 [书架](../../src/front/pages/bookshelf.at) 的 `book_picker_filters` 也各有格式限制。普通书外层上限 30 MiB，PDF 另有限制。批量导入与封面替换的旧验证不能直接覆盖新格式。

[引擎适配器](../../src/assets/engine-assets/engine-adapter.js) 的 `mountProbe` 把取回的文件命名为 `product.epub` 后交给 `makeBook`。虽然仓内已有 [漫画](../../src/assets/engine-assets/foliate-comic-book.js)、[MOBI](../../src/assets/engine-assets/foliate-mobi.js)、[FB2](../../src/assets/engine-assets/foliate-fb2.js) 和 [固定版式](../../src/assets/engine-assets/foliate-fixed-layout.js) 模块，书库、服务核验及两端入口还未接通。生产改动落在受管资产与构建来源，历史测试副本不代表正式应用。

## 5. 详细设计

[图 17 格式例外](../design/reader-ui/17-import.png) · [按操作放大](../design/reader-ui/index.html#17-import)。左上、右上、左下、右下依次为压缩包选书、坏页恢复、网页净化提示、替换音轨。F-01 在 ZIP 中只导入勾选项。F-02 坏页允许重试或跳过，仍能回到原页。网页净化提示要解释删除的内容类别。F-06 替换音轨前可试听，取消后原映射不变。

### 设计图与操作路径

[统一图册](../design/reader-ui/index.html#09-formats) · [09 多格式阅读](../design/reader-ui/09-formats.png) · [01 书架](../design/reader-ui/01-library.png) · [02 导入](../design/reader-ui/02-library-states.png) · [03 正文](../design/reader-ui/03-reading.png) · [05 PDF](../design/reader-ui/05-pdf.png) · [07 夜读](../design/reader-ui/07-night.png)。

| 参考区域 | 读者动作与需要核对的状态 | 用例 |
|---|---|---|
| 09 左上、05 | 封面独页、双页装订方向、缩略图跳页、放大、页书签和旋转恢复 | F-02 |
| 09 右上、07 | 长条漫画纵向滚动、跨图无缝衔接、窄屏和深色、坏页反馈 | F-02 |
| 09 左下、01～03 | 多格式选择、重复项、部分成功、选 ZIP 成员，进入目录与正文 | F-01、03～05 |
| 09 右下、03 | 有声书文件选择、锚章对照、未配对章节、试听、确认及解除 | F-06 |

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

工作阶段记录实际依赖提交、可重建命令、各样本内容摘要、内存和耗时、操作证据及服务读回。旧 PDF 和 AutoDown 验证分别沿 [012 报告](../reports/reader-012-pdf.md) 和 [014 报告](../reports/reader-014-autodown.md) 重建相应输入。以受影响的路径复演，不复用历史通过数量。资产清单比对须包含既有 PDF 文件和新格式依赖。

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

- [ ] T-00 · work · 无前置。核 §5 固定源码与本机依赖。用 CBR、KF8、FB2、MHTML 和 M4B 样本试验双端读取、许可、资源限额、书库写入与 015/017 接口。AC-00。
- [ ] T-01 · work · 依赖 T-00。按 §5 先补设计图，冻结格式字段、能力表、定位和样本。新增 `tests/product/verify_document_formats.py`，建立 F-01～07 及拒绝对照。AC-00。
- [ ] T-02 · work · 依赖 T-01。实现 `formats.at`、`valid_name`、`import_book_named_json`、选择器与 ZIP 事务，跑 F-01。SD-01、AC-01。
- [ ] T-03 · work · 依赖 T-02。实现 `comic.at` 与 `mountProbe` 的固定版式分支，核页序、条漫、资源回收 F-02。SD-02、AC-02。
- [ ] T-04 · work · 依赖 T-02。新增 `reflow_formats.at`、`web_archive.at`，扩展 `toc_json`、`locator_emit` 与搜索、批注和回导。F-03～05、SD-02～03、AC-03。
- [ ] T-05 · work · 依赖 T-01。新增 `audio_pairing.at` 与配对界面，串行接入阅读页，输出真实音轨时轴和试听证据。F-06、SD-04、AC-04。
- [ ] T-06 · work · 依赖 T-03～05。重建受管资产和双端样本，跑 F-01～07 与受影响旧格式回归，写 `docs/reports/reader-016.md`。SD-05、AC-05。
- [ ] T-07 · review · 依赖 T-06。暂停写入，独立复演并在 `docs/reviews/reader-016-r1.md` 记录提交与裁决。AC-06。
- [ ] T-08 · merge · 依赖 T-07。合并后复验共同入口、规范增量与导航，记录交付提交并归档。AC-07。
- [ ] T-09 · merge · 依赖 T-08。核主干、留存样本与原始证据，按保护检查处理本计划工作树并如实登记清理结果。AC-07。

## 9. 复审记录

- 2026-12-22 · stage: new | plan_id: READER-016 | plan_revision: 1 | outcome: pass | next: work T-00。仅完成草案，以本计划 §1～8 和 §4 固定提交为输入。实施、验收和独立复审均待执行。

## 10. 待澄清事项

- T-00 由 Reader 确认 CBR 读取器的许可和两个后端的可用性，验证压缩包、图片、音频与大书预算。必须以完整 CBR 多页样本证明可行，只有缩略图时记录依赖或重新规划，不能据此关闭 AC-02。
- Reader 与 015、017 在 T-00 用混合方向漫画、旁白 EPUB 和缺音轨样本确认接口，明确加载、取消和释放责任。依赖受阻时保留具体样本、维护仓和下一次验证条件。
- Reader 与 Notes 在 T-01 用新类型定位和错版本核验授权、快照与读回。未具备协商支持的共享类型逐项标注，不能影响旧书和本地批注。如需收缩格式、改变既有合同或调整用户已定预算，由产品负责人明确裁定后升版。
