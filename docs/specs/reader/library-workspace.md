# library-workspace
状态：delivered · 2026-11-05 · 来源 [READER-008](../../plans/archived/008-readest-workspace-and-library-parity.md)（[design03](../../design/03-readest-workspace-and-library.md)）。

## 书库工作区（T-03/T-04/T-05 交付）
真实书库以 book_id 单源关联 catalog 侧车（library-catalog.json v1）。头部：搜索（题名/作者/标签）、排序（自然序题名/最近阅读/导入顺序）、状态/格式/分组筛选循环、网格/列表视图切换。四态区分：空库 hero / 筛选空 / catalog 错误条 / 正常集合。

## catalog 侧车协议
路径 `<data>/library-catalog.json`（version:1）。schema：groups（group_id/name/created_at）+ books（cover/cover_source/title_override/author_override/tags/group_ids/status/last_opened_at/added_order）+ prefs（view_mode/sort_by/sort_asc/filter_*）。写入=canonical 重序列化 + valid_catalog 词法门 + write_with_backup。未知键/坏版本/损坏 → 具名错误 + 原件保留（不空数组回落）。

## 批量操作
选择模式（卡片角标勾选/全选当前结果/清除）；批量加标签/标状态/移除（可恢复）/移入分组。参数 book_ids_json/arg 为 `["<id>]` 转义 JSON（**内层引号必须转义**——uuid 被误解析为科学计数数字的 T-04 缺陷修复）。

## 导入
路径导入（/api/library/import，TXT/MD/EPUB，30MiB 闸）+ 字节导入（/api/library/import-bytes，TXT/MD content_text 严格 UTF-8，original_path=file:<name>）。旧 content_text JSON 通道不传 EPUB 二进制；Vue 文件选择使用有界原始字节 upload ticket，支持 TXT/MD/EPUB，文件名登记为 file:<name>，不把浏览器 File 伪装为本机绝对路径。封面提取（EPUB cover-image/EPUB2 meta → covers/<bid>.<ext>）。用户封面（covers/<bid>.<ext>，magic byte 嗅探 png/jpeg/webp ≤8MiB，受控拷入/清除）。


## File selection boundary (PLAN-082)

Native VM book import opens the official AutoUI FileDialog in multipleFiles mode
for txt/md/markdown/epub. Cover replacement uses singleFile for png/jpg/jpeg/webp.
Ordinary directory, checkbox, confirm and cancel controls produce component
accepted/cancelled/error events; native import no longer waits on a system file
dialog. The accepted envelope is adapted to the existing name/path/local_id
contract. Import transactions, duplicate detection, named bad-file results,
30MiB book and 8MiB cover limits remain owned by Reader. Opening a selector does
not start an import; cancellation leaves the catalog and managed bytes intact.
Recoverable selector errors keep the selector open for correction.
Cover writes and their readback keep replacement/clear controls busy until
completion or failure; moving selection to a callback must not admit a second
selection while the preceding accepted handler is parked.

Vue retains the browser File picker and bounded raw-byte upload capability. Its
picker-mode port rejects native event payloads; it does not convert local paths
into browser authorization. FileDialog's browser generation compatibility is not
a browser directory-provider claim. The native widget is mounted only while its
selector is open, and is released after its terminal callback.

Cover URLs include the unique managed cover filename as a version query. This
invalidates native/browser image caches when the same book receives new bytes;
reopening the detail or library card uses that same catalog-derived version.
The detail image has an explicit usable cover size in both renderers.

The permanent unattended producer is tests/product/picker_session.py. It chooses
through ordinary current MCP controls, then checks independent book/catalog API
readback, cold managed bytes, unchanged originals, exact counts, duplicate IDs,
named bad/cancel results, original 240-second budget and decoded cover pixels.
It preserves all eight producer case keys, including picker-jpg; the canonical
aggregate leaf for that key is W-03.picker-jpeg. These picker results do not
establish READER-009's unrelated workspace/reading/visual acceptance.

## Data-integrity legs (READER-009 r4 closure, 2026-11-14)

The catalog version freeze gate is enforced on every write path: prefs writes
route through the same `catalog_raw_or_err` gate as reads, so an unknown-version
or corrupt sidecar is refused by name on read AND write with the original bytes
preserved verbatim (W-10.unknown-version-preserved, W-10.corrupt-named-refusal).
A write failure at the filesystem level (read-only sidecar) returns the named
`catalog 写入失败 rc=<rc>` error and leaves catalog bytes, book count and the
`.bak` backup untouched; restoring permissions recovers writes
(W-10.write-failure-preserved). Per-book annotation stores
(`<data>/annotations/<book_id>.json`) are never touched by unrelated catalog
writes — annotation set snapshot and sidecar file hash stay identical across
prefs and metadata-override operations
(W-10.original-annotation-identities). Chapter-parse sidecars are per-format:
`<book_id>.meta.json` (txt/md) and `<book_id>.epubmeta.json` (epub). A lost
sidecar degrades honestly (toc `[]`, chapter `索引缺失`/`内容缺失` — no fake
data) while library.json, catalog and managed bytes stay intact; a lost sidecar
is rebuilt by re-importing the same source with `force: true`, which produces an
independent book with a fresh sidecar and identical toc
(W-10.cache-loss-rebuild). Permanent producers: the `w10()` section of
tests/product/verify_readest_workspace.py.

The import-feedback visual state (S08 light, both sizes) is driven through the
native FileDialog component channel by the W-11 harness section of
tests/product/verify_workspace_ui_vm.py; dark variants remain on the host
family+mode theme chain (READER-009 §12.2 registry).

## READER-016 SD-01 内容识别、容器成员选择、能力清单与逐书回滚

- 支持后缀扩展为 `txt/md/markdown/epub/pdf/ad` 加 `cbz/cbr/mobi/azw/azw3/fb2/fbz/html/htm/mhtml/mht/zip`；`file_host.ts` 的 `accept`、`uploads.at:valid_name`、书架 `book_picker_filters` 与服务端公布同一列表，路径导入（`/api/library/import`）、上传票据完成（`/api/library/import-upload`）与桌面 `FileDialog` 多选三入口最终汇入 `library.import_book_named_json` / `uploads.finish_book`。
- 非既有直分格式进入 `formats.at` → sidecar `format_engine("probe")` 按字节内容（ZIP 结构、RAR 魔数、`BOOKMOBI`、`FictionBook` 根、HTML/MIME 头、ID3/MPEG 同步、`ftyp`）判定真实类型与预算。`.mobi/.azw/.azw3`、`.html/.htm` 等扩展家族内按内容解析；跨家族容器错配（如 PNG 字节命名 `.epub`、非 `.epub` 后缀装 EPUB ZIP）具名拒绝。后缀大小写统一忽略。
- 冻结预算（所有入口同码）：非 PDF 外层 30 MiB（31,457,280 B，`==` 允许、`+1` 返回 `too_large`；PDF 独立 64 MiB 返回 `file_limit`）；条目总数 4,096（`entry_count`）；单项非图片解压 24 MiB（`entry_limit`）；单图解压 16 MiB / 解码像素 40,000,000（`image_limit`/`pixel_limit`）；单包总解压 128 MiB / 单项 1 MiB 以上压缩比 200:1（`archive_total_limit`/`ratio_limit`）。原始中央目录逐条扫描核验路径越界（`..`、盘符、绝对路径、反斜杠、NUL）、链接、大小写重名（`unsafe_member`/`duplicate_member`），不依赖 zip 库对重名的折叠行为；无书籍成员的非图书 `.zip` 以内容级具名码 `zip_no_books` 拒绝（`ok:false`、零书目写入）。FBZ 只匹配通过 `<FictionBook>` 根验证的真实 `.fb2` 成员，绝不回退首项。
- `.zip` 通用容器：单本书成员自动选入；多本返回 `need_selection` 和已核验 `members`（name/size/sha256/format），书架弹出可编辑勾选列表（支持全选/清空/每行成员路径/取消），提交到 `/api/library/import-zip-members` 或上传保留票据接口 `/api/library/import-upload-members`；遇到 `need_selection` 的上传票据状态退回 `received` 保留字节直到选定或过期清理。逐成员独立暂存解压、按成员字节 sha256 核对与去重、记录外层来源（`original_path` 形如 `zip:<外层>!<成员>`）；失败项不撤销已成功项，取消停止后续项。嵌套通用 ZIP 拒绝 `nested_zip`。
- 受管原件写入 `books/<hash>/original.<ext>` 并以 sha256 读回核对，可重建投影写入 `<data>/format-proj/<bid>/` 与边车 `<data>/format-books/<bid>.json`（`verified_write`），全部成功后才追加 `library.json`；投影/元数据/索引任一写失败即清理并回滚，拒写后重启不产生幽灵书目。容器内独立书按内层成员字节摘要与独立导入互相去重。
- `GET /api/library/books/:id/capabilities`（及冻结别名 `GET /api/library/books/:id/formats-capabilities`）返回顶层元信息与 `capabilities` 子对象 `{read,toc,search,text_selection,annotation,page_bookmark,spread_rtl,webtoon,narration,pairing}`。服务端在写端点再次核验：漫画纯图像页拒绝文字高亮/批注（`capability_denied`），只允许带 `page_image` 定位的页书签。


## READER-018 SD-01 规则书架、扩展排序与元数据三层（部分交付）

- 规则书架 sidecar `<data>/library-shelves.json` v1：`{version,hierarchy:[{group_id,parent_id}],rules:[{shelf_id,name,kind:"rule"|"exclusive",priority,rule,created_at,updated_at}],prefs:{primary,secondary,asc,asc2}}`。规则树 AND/OR（深度≤6、子节点≤16），叶 `{field:author|tag|status|format|series,cmp:eq|contains|starts_with|ends_with,value≤64 bytes}`。`POST /api/library/shelves/op` body `{payload}` 的操作：`preview`（读取过滤结果 ID 串/count，零写入）、`save_rule`、`delete_rule`、`set_parent`（祖先循环拒绝且原文件字节不变）、`set_sort`（返回新 `prefs`）；`GET /api/library/shelves` 返回规则逐条 evaluation（ids 换行串/count）。
- 排序：`GET /api/library/view-extras` 返回 `meta.{book_id}:[series,series_index,published,pages,words,updated_at,cover_hidden,progress,reading_updated]`。`libview.build_view_cache18` 的行与卡面可用排序键扩展：title/recent/imported/author/updated/created/series/size/format/published/progress/pages/time_remaining；主/次排序及 asc/asc2；缺字段统一排最后。`bookshelf.at` 头部显示主排序、次排序、规则书架「智能书架：名称+count」可点击 `.FilterRule(sid)` 向 store 下发命中 ID 列表。
- 元数据（READER-018 T-02）：`<data>/library-metadata.json` v2，`books:[{book_id,parsed:{series,series_index,published,publisher,pages,words,language,isbn,description},override:{同上+cover_hidden},updated_at}]`；有效值 = override 非空/数值>0 优先，否则 parsed；`series_index` 保留 "0"/"2.5" 字面。路由：`GET /api/library/metadata?book_id=`、`POST /api/library/metadata/save`（payload=JSON 字符串）、`/refresh`（对 md frontmatter/PDF chapter_count 等解析并回逐字段 changes）、`/batch-refresh`（≤200 书，逐本 status changed|unchanged|refused，apply=true 写 parsed）、`POST /api/library/books/:id/export-original`（另存 `<data>/exports/originals/<book_id>-<uuid8>.<fmt>` 并 sha256 读回核对）、`POST /api/library/metadata/cover-hidden {book_id,hidden}`（标量；仅改 override.cover_hidden 保留其馀 override）。
- 封面：`build_view_cache18` 给每张卡无条件写 `cover_hidden:true|false`；网格隐藏封面显示文字卡，列表显示首字面板，两视图一致（注：当前值由输入 override 决定，暂无在线元数据源）。
- 已实测：1000 书 fixture 上 rule preview=190 条（独立 oracle 同数）、exclusive、坏规则/组环 byte-preserve、set_sort prefs、view-extras 1000；md 导入→frontmatter refresh→override 生效→hidden→batch refresh→export-original sha；详情页导出原书/隐藏封面→返回书架卡无 img。永久 gate 的 V-01/V-02 覆盖上述 API 路径（见 §9）。

## READER-018 终版增量（2026-12-25）

- **书架排序与全选矩阵**：13 个主排序键（asc 全序 + `title/recent/imported` desc + 5 扩展键 desc 偏好）及次排序（`author` asc/desc、缺失置末）经独立 Python oracle 验证（`V-01c`–`V-01h`、`V-01k`）；49 书跨两页全选与批量确认通过（`V-01j`）。
- **可逆批量操作与删除/恢复事务**：
  - `POST /api/library/catalog/books` 写入 `<data>/catalog-undo.json` 并返回 `undo_token`；`POST /api/library/catalog/undo {undo_token}` 原子恢复批操作前快照并消费令牌，重复使用拒绝零写（`V-01k`）。
  - 删除前快照写入 `library-catalog-trash.json` 并保留封面文件；恢复前完成 catalog 可读性、`valid_catalog` schema（对齐全部 13 个 `sort_by` 与 `pdf` 枚举）与结构化 `removed.jsonl` pending 预检，任一失败均零副作用拒绝且修复后可重试（`V-01i`）。
- **在线元数据查找与逐字段来源**：
  - `POST /api/library/metadata/lookup-online {book_id, query, confirm_online}`：未确认返回 `consent_required`（零网络请求）；支持 OpenLibrary（`docs[]`）与 GoogleBooks（`items[]`），测试经 `AUTO_READER_META_PROVIDER_URL` 指向隔离 loopback 服务；离线/不可达返回 `network_unavailable` 零写入。
  - `POST /api/library/metadata/apply-fields {book_id, source, fields_json, keep_overrides}`：仅应用选定字段，保留已有人工 override，在 `library-metadata-sources.json` 记录逐字段来源（`GET /api/library/metadata/sources`），绝不修改受管原件 `source_hash`。
  - 详情页提供「联网查找元数据（需确认）」按钮、候选版本列表、外部链接只读预览（不自动打开）与逐字段应用（`V-02b`）。
- **封面解码校验**：`POST /api/library/catalog/cover` 经 Rust `png`/`zune-jpeg` 完整解码校验，坏图/截断 PNG 返回 `bad_cover_image` 零写入（`V-02b`）。
- **性能基线**：千书固定样本 3 轮干净测量记录见 `docs/plans/evidence/018/perf-acceptance/summary.json`（核对 009 移交预算：冷载 ≤15s，热查/排序 ≤3s）。

**已知边界**：规则树图形化拖拽编辑器仍为后续体验优化项；当前通过 API 与书架规则入口操作。

## READER-019 SD-02 书源与传输面板、授权确认与队列恢复

- 书架新增「书源与传输」面板（`#sources-panel`），含三页签：
  - **文件夹导入**：路径输入、包含子目录开关、目录授权确认弹层（`#folder-grant-modal`，明确只读副本不删原文件）、候选预览、按树分组导入、开启/关闭监视、撤销授权。分组写入失败时保留已入库书籍并标 `imported_group_pending`，支持通过 `retry-group` 仅重试分组写入。
  - **在线书库**：添加/浏览 OPDS 或 Calibre-Web 目录、订阅更新、逐本下载入库；PSE 在线流式条目显式标为「在线流式」，不误报为离线已下载原件。
  - **传输与剪藏**：网页/小说 URL 预览与剪藏入库、持久化传输队列刷新、取消传输二次确认（`#transfer-cancel-modal`，说明已完成书籍保留在书架）、失败重试及 LocalSend 接收/拒收动作。
- 详情与后端契约见 [sources-and-backup.md](sources-and-backup.md)。
