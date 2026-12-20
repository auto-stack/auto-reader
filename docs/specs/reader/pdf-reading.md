# PDF 阅读、页书签与原文定位

**READER-012 r2 · SD-01。** 本文对应 AC-01 至 AC-06。
Reader 默认启用 PDF。未部署完整资源的环境可通过 `AUTO_READER_PDF_PROBE=0` 关闭。
测试使用隔离的 `AUTO_READER_DATA`。导入和打开都必须通过服务校验。

## 支持范围与文件检查

目标样本为无口令文本 PDF 和图像扫描 PDF。仓内对照样本为
[`text.pdf`](../../../tests/probe/pdf_authority/fixtures/text.pdf) 与
[`scan.pdf`](../../../tests/probe/pdf_authority/fixtures/scan.pdf)。
图像页可阅读和加页书签。当前没有 OCR、跨页批注、解密、手写或 PDF 编辑。
文本层可见和选区可核验是两项能力。只有原件可复算的单页选区能成为共享笔记来源。

[导入与会话](../../../src/back/pdf.at)使用[原件解析器](../../../src/back/reader_pdf/engine.rs)
检查文件头、结尾标记、加密、页树、对象与页内容流。无 `Contents` 的空白页可以保留。
有此键但流损坏、引用缺失或数组中部分成员无法读取时返回 `invalid_page`。
结构错误、加密和命中活动内容检查分别返回 `invalid_pdf`、`encrypted`、`active_content`。
检查涵盖脚本、附加动作、嵌入文件字典及启动、提交表单、外部跳转等指定动作。
书目与原件如何登记见[真实书库](real-library.md)。

| 检查阶段 | 当前代码的限制 | 超限反馈 |
|---|---|---|
| 文件与页数 | PDF 最多 16 MiB，1 至 512 个物理页 | `file_limit`、`page_limit`，空页树为 `invalid_pdf` |
| 页面与图像 | 原件渲染尺寸的宽和高均大于 0 且不超过 4096，单个图像对象最多 16,777,216 像素 | `page_size`、`image_limit`，图像缺少有效尺寸字段为 `invalid_image` |
| 结构遍历 | 文件对象数上限 100,000，遍历预算 500,000 项，内联嵌套深度上限 32 | `object_limit` |
| 页内容流 | 解码后单页合计最多 4 MiB，整书最多 32 MiB | `stream_limit` |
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

**文本选区。** 宿主页要求选区在同一页内，摘录非空且首尾无空白。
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
