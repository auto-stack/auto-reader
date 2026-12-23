# Spec：全格式阅读引擎与格式投影（READER-016 SD-02）

状态：current-state · 2026-12-23 · 主责计划 [READER-016](../../plans/archived/016-document-formats.md)。保留 [epub-engine-reading](epub-engine-reading.md)、[PDF 阅读规范](pdf-reading.md) 与 [AutoDown 阅读规格](autodown-reading.md) 的既有定位与表面合同。

## 1. 解析器、资产与运行时边界

- 服务侧格式探测、预算、解包、文本抽取与净化由自包含 Rust sidecar `src/back/reader_formats/engine.rs`（解析器版本 `reader016-fmt-1`，ABI 函数 `format_engine(op, path, input)`，经 `rust_sidecar` 模块 `reader_formats` 同时供给 Rust 与 VM 后端）执行，版本与离线 crate 锁定于 `pac.at` 和 Cargo.lock。
- CBZ/FBZ 解压使用受管 `zip` crate（硬字节上限不信任头声明）；CBR（RAR）使用随应用受管资产分发的 UnRAR 6.24 `unrar.dll`（`RAR_DLL_VERSION=8`，SHA-256 `82c85d0c099e3db20bae426f9476fba0b328296013d15c347ea63b6ee0893735`）。许可是 UnRAR license（允许随软件再分发解压库；禁止用于开发 RAR 压缩算法），全文 `engine-assets/LICENSE-unrar.txt`，SHA-256 与文件摘要绑定于受管资产 `manifest.json`，sidecar 内固定期望值常量与 `format_dll_version` 的 `sha256_match` 自检，运行读取 CBR 前再次校验摘要（不符拒绝 `unrar_digest_mismatch`）。`reader_asset_ok` 显式拒绝 `.dll` 的 HTTP 请求。
- 应用运行时不依赖 Readest 检出、探针、Calibre、7-Zip、ffmpeg 或外部阅读器进程；外部转换器/编码器只在显式预测试准备阶段生成或核对样本。MOBI 展示用仓内 `foliate-mobi.js`（`MOBI.open` 支持 MOBI6/KF8 与组合容器按 EXTH `boundary` 选 KF8），FB2/FBZ 用 `foliate-fb2.js`（FBZ 展示字节由服务端按核验成员提供），漫画用 `foliate-comic-book.js:makeComicBook` + `foliate-fixed-layout.js`，HTML/MHTML 用服务端净化投影构建 Foliate 兼容 reflowable book。

## 2. 单 book_id、受管原件与可重建投影

- 每本书保持单一 `book_id` 与 `source_hash`；MOBI/AZW/AZW3、CBZ/CBR、FB2、HTML/HTM/MHTML/MHT 的 `source_hash` 为外层受管原件 `"sha256:"+sha256(bytes)`。FBZ 的 `source_hash` 为所选真实 FB2 成员未压缩字节摘要（与直接导入该 FB2 互认同源去重），外层压缩包 sha256 另存元数据 `outer_sha256` 并在每次读服务/章节前重算核对（不符报内容缺失）。
- 格式边车 `<data>/format-books/<bid>.json`（version 1）记录 `format/family/source_hash/outer_sha256/size/chapter_count/hrefs/parser_version/proj_dir/member/title/author/rtl/pre_paginated` 及 `toc_s/pages_s/sanitize_s`；投影文件在 `<data>/format-proj/<bid>/`，可删除重建，展示层无任意文件系统访问权。
- `toc_json` 对新格式按元数据每章一条输出 `{number,title,level}`（`number` 1 基连续，`toc.len() == chapter_count`）；`chapter_json` 对漫画返回对应原始页占位文本条目（页图经漫画页端点读取），对重排/网页格式每次读取先核对受管原件 `sha256` 与元数据 `outer_sha256` 一致（不符报内容缺失），首次由 sidecar `reflow_chapter` 从**受管原件**计算 canonical 块行正文与标题，并将服务端规范结果原子写入投影目录 `ch_<N>.body.v1.json` 供后续同哈希读取复用（不接收页面正文输入，拒绝慢速逐次整本重解析；原投影 `ch_<N>.xhtml` 供 HTML/MHTML 章节端点与资源渲染）。资源 ID 为服务端权威的 `sec-<N>`（存于元数据 `hrefs` 管道串），`spine_href_of` 对新格式返回该资源 ID。

## 3. 引擎表面分派与格式能力

- `reading_page` 对非 PDF 的上述新格式沿用 Foliate 文档表面会话 `/api/reader/epub/open`（校验非 PDF 引擎绑定）与 `native-host.html` / `engine_host.ts`；`epub_open_url` 在表面 URL 附带 `fmt`，`engine-adapter.js` 先从 `/api/library/books/<bid>` 读服务端书目 `format` 再经 `format-adapter-016.js:openFormatBook` 分派，不再把文件固定命名 `product.epub`；`reader_document_response` 按格式给正确 MIME。
- 脚本与外部请求防线：服务侧 HTML/MHTML 净化剥离 `script/style/iframe/object/embed` 等子树、`on*` 事件、`javascript:`/外链、外部 `src` 与 CSS `url()`，优先提取非空 `<article>` 再 `<main>` 否则 `<body>` 并记录 `extraction/fallback_body`；图像映射到内部 `fmtres:<file>`，adapter 渲染前替换为同源应用 `/api/reader/format-media/<bid>/<name>` 绝对 URL。adapter 的 `hardenSectionSanitizer` 在渲染 DOM 与字符串路径再次拦截非受管图像/媒体 `src`、`javascript:` href 和活动嵌入。MHTML 解析 `multipart/related` 头与折叠行、base64/quoted-printable、CID 与 `Content-Location`（相对主 HTML part 路径解析），同名/同 CID 资源按首次保留并计 `duplicate_resources`，绝不发起外部请求。
- FB2 外部实体与 DTD：含 `<!DOCTYPE`/`<!ENTITY` 直接拒绝 `unsafe_xml`；`roxmltree` 以 `allow_dtd:false` 解析。XHTML 序列化严格转义文本/属性、非 void 元素闭合，void 元素自闭合，保持 XML 可解析。
- 漫画工具（`foliate-fixed-layout.js`）：单页 `spread="none"`，双页 `spread="auto"`，封面与宽高比 ≥1.2 宽页 `pageSpread="center"` 独页独占；`book.dir`/`renderer.rtl` 控制 RTL 装订方向；条漫 `flow="scrolled"` + `scroll-direction="vertical"` + `scroll-gap="0"` 零接缝连续滚动；缩放经 `scale-factor` 百分比（支持分数如 137%）。切模式前取当前可见原始页索引，切换后 `view.goTo(原页)` 保位；`book.sections.length` 始终等于原始页数（含坏页位），缩略图、进度与书签指向原始页索引。纯图像页不挂文字选区回调与文字查看器，工具栏只提供页操作。坏图页在原索引保留 `ok:false` 并在浏览器显示内置占位 SVG `comic-bad-page.svg` 与坏页徽标，提供“重试本页”（sidecar 从受管原件重新解出并全解码该成员，仍坏具名 `bad_page`）和“跳过/下一页”。
- 关闭与撤销：`view.close` 包装统一中止在途 `fetch` AbortController、暂停并卸载 `<audio src>`、清理配对草稿（尽力 keepalive 取消）、销毁漫画 blob URL 与移除 adapter 浮层；会话撤销轮询与 `pagehide` 均走同一 `view.close()` 路径。

## 4. 引擎/资源接口

- `GET /api/library/books/:id/capabilities`（亦提供冻结别名 `GET /api/library/books/:id/formats-capabilities`，同一实现）：返回顶层书目格式元信息及 `capabilities` 子对象，子对象含统一能力清单（见 `real-library.md` SD-01）。
- `GET /api/reader/comic/meta?book_id=`：页清单与每页解码尺寸/ok 状态；`GET /api/reader/comic/page/:bid/:idx`：按原始页索引返回图片字节（坏页返回占位 SVG）；`POST /api/reader/comic/retry`（`book_id,page_index`）重试解码并原子更新页投影。
- `GET /api/reader/format-doc/:bid/:n`：HTML/MHTML 第 n 章净化 XHTML（校验路径非任意文件）；`GET /api/reader/format-media/:bid/:name`：`media_` 前缀白名单媒体字节；`GET /api/reader/format-member/:bid`：FBZ 已核验成员 FB2 字节；`GET /api/reader/web-sanitize?book_id=`：净化类别统计与中文类别解释 `explanation`。
- `reader-locator` v1 新 kind 与验证规则见 [reading-annotations.md](reading-annotations.md#reader-016-sd-03)。
