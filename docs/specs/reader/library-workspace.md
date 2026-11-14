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
