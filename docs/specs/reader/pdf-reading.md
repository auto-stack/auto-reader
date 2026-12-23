# PDF 阅读、页书签与原文定位

**READER-012 r2 · SD-01；READER-015 SD-04（2026-12-23 随 015 交付发布）。** 本文对应 AC-01 至 AC-06。
Reader 默认启用 PDF。未部署完整资源的环境可通过 `AUTO_READER_PDF_PROBE=0` 关闭。
测试使用隔离的 `AUTO_READER_DATA`。导入和打开都必须通过服务校验。

## 支持范围与文件检查

目标样本为无口令文本 PDF 和图像扫描 PDF。仓内对照样本为
[`text.pdf`](../../../tests/probe/pdf_authority/fixtures/text.pdf) 与
[`scan.pdf`](../../../tests/probe/pdf_authority/fixtures/scan.pdf)。
图像页可阅读和加页书签。当前没有 OCR、口令解密、手写或 PDF 编辑；
READER-015 起增加**有序跨页文本选区来源 v2**（见下文「跨页来源 v2」）。
文本层可见和选区可核验是两项能力。只有原件可复算的单页选区（v1）或
经逐段原件核验的跨页选区（v2）能成为共享笔记来源。

[导入与会话](../../../src/back/pdf.at)使用[原件解析器](../../../src/back/reader_pdf/engine.rs)
检查文件头、结尾标记、加密、页树、对象与页内容流。无 `Contents` 的空白页可以保留。
有此键但流损坏、引用缺失或数组中部分成员无法读取时返回 `invalid_page`。
结构错误、加密和命中活动内容检查分别返回 `invalid_pdf`、`encrypted`、`active_content`。
检查涵盖脚本、附加动作、嵌入文件字典及启动、提交表单、外部跳转等指定动作。
书目与原件如何登记见[真实书库](real-library.md)。

| 检查阶段 | 当前代码的限制 | 超限反馈 |
|---|---|---|
| 文件与页数 | PDF 最多 64 MiB（`67,108,864` 字节），1 至 2048 个物理页；非 PDF 书籍仍为 30 MiB（`31,457,280` 字节）并返回 `too_large` | `file_limit`、`page_limit`，空页树为 `invalid_pdf` |
| 页面与图像 | 原件渲染尺寸的宽和高均大于 0 且不超过 4096，单个图像对象最多 16,777,216 像素 | `page_size`、`image_limit`，图像缺少有效尺寸字段为 `invalid_image` |
| 结构遍历 | 文件对象数上限 100,000，遍历预算 500,000 项，内联嵌套深度上限 32 | `object_limit` |
| 页内容流 | 解码后单页合计最多 8 MiB（`8,388,608`），整书最多 128 MiB（`134,217,728`） | `stream_limit` |
| 页面显示 | 单张画布每边最多 8192 像素，面积最多 16,777,216 像素 | 提示改用适页，已有页面可用时保留上次视图 |
| 文本核验 | 每页最多 64 KiB 的 UTF-8 字形文本，摘录最多 256 字节，选区 JSON 与完整文本定位值各最多 1024 字节 | `text_limit`、`quote_range`、`locator_limit` |

解码后检查流长度不能保证峰值内存上限。阅读器依次渲染一页或两页正文，
缩略图每组最多八页。24 页对照书按第 1、9、17、24、1 页切换，每次只保留一组八张缩略图和一个文档 worker。
抽样中缩略图为 103 × 132 像素，主画布为 512 × 658 像素。该检查观测实际画布、worker 与 JS 堆，
不保证 PDF.js 内部解码器和整个进程的内存峰值。

## 离线资源与会话

[资源清单](../../../src/assets/engine-assets/manifest.json)记录各文件的 SHA-256、
PDF.js `pdfjs-dist@6.2.108` 的 legacy 构建及许可路径。宿主页、脚本和样式走
`/api/reader/asset/`。PDF.js、worker、文本层样式、JBIG2、OpenJPEG、QCMS、
CMap、标准字体和 ICC 文件走同源 `/api/reader/pdf-assets/`。
资源来自 `src/assets/engine-assets`，隔离试验可通过 `AUTO_READER_ENGINE_ASSETS` 指定资源根。
导入和打开时检查必需文件非空及资源目录存在，缺失返回 `missing_pdf_asset`。
逐文件摘要核对由独立资源检查承担。运行时存在性检查无法发现所有损坏或缺项。

[宿主页](../../../src/assets/engine-assets/pdf-host.html)将脚本、worker 和网络连接限制在同源。
[阅读器](../../../src/assets/engine-assets/pdf-host.js)关闭 XFA 和 PDF.js 动态求值，
渲染时禁用文档自带的批注层。内置目录仅解析文件内部目标，不执行脚本或打开外链。

| 顺序 | Reader 接口 | 身份与结果 |
|---|---|---|
| 打开 | `POST /api/reader/pdf/open` | 传入 `book_id`、`source_hash`。核对书目、受管路径、原件摘要和所需资源后签发 `pdf-<uuid>` 会话，绑定 `pdfjs@6.2.108` |
| 挂载 | `GET /api/reader/pdf/surface?session_id=…` | 返回绑定本次会话的 `pdf-host.html?session=…`。宿主页再向 `GET /api/reader/session` 核对会话和引擎 |
| 读取 | `GET /api/reader/pdf/:session_id/:bid/file` | 只返回当前会话对应的受管 `original.pdf`。失效或跨书请求取不到文件。通用 `/api/reader/document/:bid/file` 排除 PDF |
| 定位 | `POST /api/reader/pdf/range` | 传入 `session_id`、`book_id`、`source_hash`、`op` 和字符串 `input`。会话或原件不符返回 `wrong_session_or_source` |
| 关闭 | `POST /api/reader/pdf/close` | 按 `session_id` 释放，允许重复关闭。通用会话写接口不能复活 PDF 会话 |

会话只在服务进程内保存。文档会话与短期的单书状态锁分开计数，各有 32 个槽。读取刷新活跃时间，
每次访问表时清除空闲满 180 秒的记录。宿主页每 45 秒续期。服务重启须重新打开。
挂载、请求与搜索的时间约束见[界面对照](readest-interface-parity.md)。

返回书架、Vue 卸载和宿主页 `pagehide` 都有关闭路径。宿主页清理时中止请求与计时器，
取消页面、文本层和缩略图任务，释放可见画布，清空高亮，调用 PDF.js 装载任务的
`destroy()`。强制关窗可能没有 `pagehide`。验收时另行观察 worker 退出、旧会话失效、
迟到写入被拒及另一窗口仍能翻页，不能仅由关闭应答推定资源已回收。

## 两种定位值

**页进度与书签。** `op=resume` 无记录时返回 `found=false`、`revision=0`。
`op=position` 提交 `kind=pdf_page`、`version=1`、`engine=pdfjs@6.2.108`、
`book_id`、`source_hash`、`page_index`、`rotation`、`zoom`、`spread`、
`bookmarks`、`revision`。物理页索引从 0 起，页标签只供显示。双页模式记录左页。
书签为严格递增、无重复、范围合法的物理页索引数组。缩放保存为 `fit`、`width`
或界面支持的数值字符串。此记录不保存页内拖动偏移、摘录或笔记正文。

页记录最多 4096 字节。读写均检查书籍、摘要、原件页数、文件自带旋转和版本。
新修订必须等于当前修订加一。同一服务内按书串行读写。遇到 `stale_position`
或 `state_busy` 时，宿主页重读书签并重放这次增删意图，最多尝试三次。
恢复出错时本次视图停写进度并禁用书签，保留原记录。写入失败报告 `page_write_failed`。

**文本选区（v1 页内）。** 页内定位要求选区在同一页内、摘录非空且首尾无空白；跨页选区走文末「跨页来源 v2」。
`op=resolve` 接收下表的 `selection`，由 Reader 重新读取受管原件，
返回字符串 `value`、逐字 `quote` 和从 1 起的物理页号 `chapter`。
`value` 解码后为 `kind=pdf_text`、`version=1` 以及 `range`。
`op=verify` 接收完整的 `value`，重新计算并比对几何位置。两种定位值都拒绝未知字段和版本。

| 字段 | 核验规则 |
|---|---|
| `range.selection.version` | 固定为 `hayro-0.7.0/t00.1`，独立于外层定位版本和 PDF.js 版本 |
| `book_id`、`source_hash`、`page_index`、`rotation` | 均位于 `selection`。原件摘要、物理页和文件自带旋转必须吻合。旋转只取 0、90、180、270 度 |
| `start`、`end`、`quote` | 宿主页将 DOM 的 UTF-16 位置换算为页内 UTF-8 字节偏移。Reader 在按解释顺序拼接的字形文本上逐字核对半开区间 `[start,end)` |
| `prefix`、`suffix`、`occurrence` | 前后各取至多 12 个 Unicode 标量。页内出现序从 1 起，计入重叠匹配 |
| `range.geometry.first`、`last` | 首末字形的基线原点。以旋转后页面左上角为原点，横纵分别除以页宽和页高，再乘一百万并四舍五入。越界或复算不符即拒绝 |

当前提取器只接受可映射为单个 Unicode 标量的填充字形。没有文本、无法映射或绘制模式
不支持时分别报告 `no_text`、`unmapped_glyph` 或 `unsupported_glyph`。上下文、出现序、
旋转、版本或几何不符均停止该次操作。回访还须在 PDF.js 文本层重建相同范围并核对
摘录和旋转，不能改跳同文的第一处。共享写入、回执和导入约束见[阅读注释](reading-annotations.md)。

## 大书限额迁移、缓存与资源预算（READER-015 SD-04，T-05）

- **限额与边界迁移表（旧值 → 新值）**：

| 项 | 012 旧值与行为 | 015 新值与行为 | 测试迁移 |
|---|---|---|---|
| PDF 文件字节 | 16 MiB：`16 MiB` 合法、`16 MiB+1` `file_limit` | 64 MiB：`64 MiB−1`、`64 MiB` 合法，`64 MiB+1` `file_limit`；`16 MiB`、`16 MiB+1` 均合法 | `pdf_workspace.check_file_budget` 改为路径实导 `64MiB` 与 `16MiB` 合法、`64MiB+1` 拒 `file_limit`，上传票据 `begin` 验证 `64MiB−1`/`16MiB+1` 合法与 `64MiB+1` `file_limit`（及非 PDF `>30MiB` `too_large`），拒绝项零脏书；`probe/pdf_authority/service.py` 改测 `64MiB+1` 非 PDF 头得 `file_limit`、`16MiB+1` 非 PDF 头越过字节门后得 `invalid_pdf`（`64MiB−1` 完整导入另由 V-07a 实导覆盖） |
| 物理页数 | 512 页：`512` 合法、`513` `page_limit` | 2048 页：`512`、`513` 合法，`2048` 合法、`2049` `page_limit` | `check_assets` 改为 `2048/2049` 上下对照并增加显式 `513` 页合法导入断言 |
| 外层路径导入顺序 | 通用 30 MiB 预检先拦截 `>30 MiB` PDF（报 `too_large`） | 扩展名为 `.pdf` 的分流在通用 30 MiB 之前，直接走 `64 MiB` 规则 | V-07a 及 T-00 基线复测 |
| 上传票据 | `limit_for(kind)` 仅按 kind 限 30 MiB | `limit_for(kind, name)`：PDF 名 `.pdf` 在 `begin` 超限返回 `code="file_limit"`，`begin` 声明 64 MiB 合法、`64 MiB+1` 拒绝；原始 octet-stream 接收受 `max_file_bytes=max_wire_bytes=64 MiB` 约束，超限由受管 raw 通道拒绝且 `finish` 不落脏书目 | V-07a |
| 页内容流 | 单页 4 MiB、整书 32 MiB | 单页 8 MiB、整书 128 MiB | `check_assets` 流超限样本改为 `8 MiB+1` |

- **PDF.js 分块与原件哈希缓存**：`pdf-host.js` `getDocument` 的 `rangeChunkSize` 设为
  `1,048,576`（1 MiB）。`engine.rs` `pdf_file_verified(path, source)` 对受管原件的
  `sha256:<hex>` 校验按 `(路径, 大小, mtime)` 缓存（最多 64 项，任一文件属性变化即重读重算），
  消除每个 206 Range 块整文件重哈希的根因；`pdf.at` `pdf_matches` 走该缓存函数。页解析文档缓存
  `open_doc_cached` 按 `(path, size, mtime)` 保存至多 2 个 `Arc<Pdf>` 条目（LRU），缓存命中不重读文件；
  每次核验仍逐页执行 `check_range` 的原件字形/几何校验，缓存不放宽核验。
- **会话与页面流预算不变项**：`MAX_TEXT` 仍为每页 64 KiB UTF-8，摘录合并后 ≤256 UTF-8 字节，
  页面最大边长 4096 pt、单图 16,777,216 像素；显示画布栅格仍 `w*h ≤ 16,777,216` 且 `max(w,h) ≤ 8192`，
  视图尺寸与画布预算继续分离。首次表面装载 8 秒 `cleanupTimer` 保留（015 冻结预算要求正文画布
  首屏从导航到就绪 ≤6.0 秒）。
- **大书资源与释放预算（015 冻结）**：64 MiB 大书导入+浏览期间 Reader 后端峰值 RSS 相对启动基线
  增量 ≤256 MiB；关书后 PDF 会话租约释放（`pdf/range` 携带旧 `session_id` 返回 `wrong_session_or_source`、
  `/api/reader/session` `found:false`）、视图销毁且 PDF.js worker 终止（`dispose()` 调 `loading.destroy()` 并
  关闭文件句柄与监听，`document.body.dataset.disposed="1"` 可观测）。

## 跨页来源 v2（`pdf_segments`，READER-015 SD-04）

- **版本与信封**：页内 `pdf_text`（`version=1`、`locator.v=1`）原格式与行为完全不变。新增跨页版本
  `kind="pdf_segments"`、`version=2`，`locator` 仍为 3 键 `{kind:"pdf_segments", v:2, value:<紧凑 JSON 字符串>}`；
  `source` 仍为冻结 7 键（`book_id="book:<id>"`、`source_hash`、`title`、`author`、`quote`、`chapter`、`locator`），
  **Notes 端 `notes.fpack/1` 冻结 schema 无需修改**（已在 T-00 用冻结 Notes 二进制实测 capture/get/update/import 无损）。
- **`value` 结构**：紧凑 JSON，UTF-8 ≤1024 字节：
  `{"kind":"pdf_segments","version":2,"b":"<book_id>","h":"sha256:<64hex>","pages":[<段>,...]}`。
  `b`/`h` 由服务端在 `resolve` 时写入（绑定书目与原件摘要，防跨书/跨版拼接复用），非客户端自述。
- **每段结构**：存储段含 `p`（0 基物理页索引）、`r`（旋转 0/90/180/270）、`s`/`e`（页内 UTF-8 半开字节区间
  `[s,e)`）、`q`（该段逐字原文引文）、`o`（页内出现序，从 1 起，重叠匹配计入）、`x`/`y`（前后各至多 12 个
  Unicode 标量上下文）、`f`/`l`（首末字形的百万分比页坐标，与 v1 `geometry.first/last` 同口径）。
  输入 `resolve` 用段请求 `{"kind":"pdf_segments","version":2,"pages":[{"p","r","s","e","q","o","x","y"}...]}`，
  请求体 ≤2048 字节，**不接受** `b/h/f/l` 等未知键（`serde(deny_unknown_fields)`）。
- **整组约束（任一失败整组拒绝，零部分输出）**：
  - 段数 `2..=16`（`locator_limit`）；`p` 严格递增（`page_order`；非相邻但递增且中间页被跳过亦允许保留段序，宿主页 DOM 拖选路径要求展开页连续，缺页报前端 `page_gap` 不提交）。
  - 每段独立复用 v1 `check_range` 全项校验（旋转、UTF-8 区间与逐字 quote、前后文 `context`、出现序 `occurrence`、首末字坐标 `f/l`；混扫无文字页报 `no_text`，错页/超页 `wrong_page`，上下文或区间不符 `quote_range`/`context`）。
  - `source.quote` = 各段 `q` 用单个换行 `"\n"` 精确连接，非空且 UTF-8 ≤256 字节（超出 `quote_limit`）；`source.chapter` = 首段 `p + 1`。
  - `op=verify` 入参为完整 `value`（≤1024 字节）：重新核验 `b`（书）、`h`（摘要）与原件当前摘要一致、页段顺序与逐段 `check_range` 及 `f/l` 几何，输出同样的 `{ok, value, quote, chapter}`。`pdf.at` `pdf_source_ok` 用该结果比对 `source.quote` 与 `chapter`，`sharedio.at` 在共享导入前对每条来源复核，旧服务保留本地未发送草稿并明确提示。
  - `api.at` `fp_note_capture` 仅允许 PDF 书使用 `pdf_text` / `pdf_segments`，非 PDF 书提交具名拒绝 `invalid_locator`。
- **宿主页行为**：跨页拖选必须两端点均落在已展开文字层页内；`proposal()` 生成 `SegReq` 后先本地预检
  （端点未映射 `unmapped_endpoint`、跨未展开页 `page_gap`、无文字扫描页 `no_text`、单段超限 `locator_limit`、
  合并 quote 超 256B `quote_limit`），失败时置 `window.__pdfLastReject` 并在底部状态栏明示、不启用保存或提交
  时保留原草稿（`fp/draft/put` 检查点不在拒绝路径被清除）。编辑器 `#excerptPage` 对跨页来源显示
  「跨页 第 X–Y 页」。回访与重绘通过 `verifySource` 核验后把各段映射为 PDF.js Range 列表同时高亮，
  在跨页列表/导出回导/Notes 改文后复用同一 `verify` 路径。

## 验收任务

| 任务 | 需要独立观察的结果 |
|---|---|
| D-01 | 离线打开文本和扫描样本，核对像素与正文。缺 worker 或解码器、坏页、加密或超限时，检查错误、索引、原件和恢复后的正常导入 |
| D-02 | 在两端操作目录、缩略图、跳页、缩放、单双页、手型、搜索和扫描页书签，核对宽窄明暗状态下的几何与能力反馈 |
| D-03 | 实际拖选第二处重复句，缩放和冷启动后回到同页同范围。错书、错版、错页、错误上下文或坐标均应拒写 |
| D-04 | 双窗口、快速切书、关闭后重启，检查资源回收与旧请求隔离。保留 TXT、Markdown、EPUB 及旧注释互操作回归 |
| D-05 | PDF 选区保存后，在 Notes 主界面修改正文，重开 Reader 复核同一标识、新修订和原文。另查丢回包、冲突草稿、权限及导出回导 |

## 复验入口

以下命令均从 Reader 的实施目录运行，使用开发构建。每次调用只验证一个用例。正式测试不编译前端、业务服务、桌面提供程序或路由。

| 入口 | 用例与可观察证据 |
|---|---|
| [服务及文档宿主页](../../../tests/pdf_workspace.py) | D-01、D-01-bytes、D-01-leases、D-02、D-02-scan、D-02-cache、D-03、D-04、D-04-formats、D-05、D-05-main。逐项读回范围、物理页、进度、文件和 Notes 条目 |
| [完整 Vue 外壳](../../../tests/product/verify_pdf_product.py) | web-routes、web-controls、web-scan、web-lifetime、web-notes。由真实书架进入文档，两标签页分离验证、关闭页面后撤销访问 |
| [多条高亮及回导](../../../tests/product/pdf_interactions.py) | highlights 与 exchange。真实拖选两处同句，验证取消、重启恢复、重复回导、版本不符时原条目不变 |
| [桌面控件](../../../tests/native/pdf_controls.py) | D-02-text、D-02-scan。使用独立导入的文本和扫描件，进入真实 AV 窗口操作目录、书签、搜索、缩放，再从服务独立读回 |
| [桌面并发与回导](../../../tests/native/pdf_product.py) | desktop-lifetime、desktop-exchange。检查双窗口独立文档、关闭与继续翻页，以及共享笔记导出与回导 |
| [旧格式网页](../../../tests/product/pdf_legacy.py)和[桌面](../../../tests/native/legacy_reader.py) | TXT、Markdown、EPUB 正文，网页离开后再次打开，桌面使用预编译路由 |
| [桌面冷回访](../../../tests/native/pdf_revisit.py) | 两次启动，使用两个 WebView2 用户目录。真实选区和 Notes 主界面修改，150% 缩放复核新修订、原始位置和离开后的会话 |

[Web 准备](../../../tests/product/prepare_reader_ui.mjs)接收已经生成的项目、未占用的输出目录和依赖目录，按文件生成资产清单。[桌面准备](../../../tests/native/prepare_pdf_desktop.py)需分别指定
`--fixture text` 和 `--fixture scan`、`--project`、`--tool`、`--binary` 及全新的 `--cache`。预构建与测试须保持项目绝对路径、源文件、后端、工具和路由散列一致。桌面提供程序使用 `ACE_NODE_DESKTOP_ROOT` 和准备时记录的 `ACE_NODE_DESKTOP_PREPARED_RUSTC`。由已校验清单恢复 AV 程序，禁用运行时惰性编译。缺失或失效的工件要在独立准备阶段重新生成。

PDF 工作区、原格式回归和上游组件的通过条件分别核对。单个用例计时包含进程启动、等待、读回及清理。一次成功回访只证明该运行组合的能力。

### 分组复验

[分组运行器](../../../tests/product/run_pdf_group.py)每次运行一个用例，同一组的用例共用独立目录。全部运行后用 `--collect` 只读校验输入、脚本、回执和日志，再写分组报告。每个用例的外部耗时从启动 Python 子进程前算到它退出，包含服务、浏览器、数据准备和清理。内部检查和外部计时均须成功，时限为 10 秒。缺项、重复、零选择、超时和退出码非零都令整组失败。已完成的用例不能覆盖。失败日志原样保留，新一轮另建目录。原格式回归和独立终审分别记录。

```powershell
python -B tests/product/run_pdf_group.py --profile service --inputs inputs.json --notes-ui $NotesUI --out-dir runs/service --case D-01
python -B tests/product/run_pdf_group.py --profile vue --inputs inputs.json --notes-ui $NotesUI --out-dir runs/vue --case web-routes
python -B tests/product/run_pdf_group.py --profile vm --inputs inputs.json --notes-ui $NotesUI --out-dir runs/vm --case revisit
# 其余用例依 GROUPS 中的名称逐一运行。收齐一组后执行对应汇总。
python -B tests/product/run_pdf_group.py --profile vm --inputs inputs.json --notes-ui $NotesUI --out-dir runs/vm --collect
```

输入清单是 JSON 对象，每个键有 `path` 和小写 `sha256` 两个字段，按已核对的准备记录填写。三组共用 `binary`、`chrome`、`notes`、`grant`，依次指向 Reader、Chromium、Notes 可执行文件和 AutoOS 104 的 `scripts/reader_notes_dev.py`。Vue 另需 `ui` 指向与前端目录同名的 .json 清单。桌面需 `tool` 指向 AutoUI 工具，`text`、`scan` 分别指向预构建的 av-routes-v1.json。Notes 前端目录内的三份文件独立校验。保留 report.json、逐项日志及各用例输出目录。

开发环境绑定 auto-notes `70cc02828ca74af1d766de7926e2365cb973ef29` 隔离构建的服务，SHA-256 为 `2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd`。八份后端源码和生成记录一致，服务包含十项扩展操作。AutoOS 104 保留原有五项默认授权，PDF 测试按书签发七项权限，允许回导与删除。不同书籍的授权不可混用。未修改系统发布策略及子模块固定版本。
