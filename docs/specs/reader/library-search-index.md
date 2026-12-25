# library-search-index

状态：delivered（待终审） · 2026-12-25 · 来源 [READER-018](../../plans/018-library-and-notebook.md) T-00/T-03 与终版交付增量。

## 索引身份与落盘

单书原文全文索引位于 `<data>/library-search/<book_id>/`：

- `manifest.json`：`{version, book_id, index_version:"ls1", parser_revision:"ls1:<format>:v1",
  source_hash, chapters, segments:[{chapter,file,sha256,entries}], state}`。
- `seg-<chapter>.json`：每章按段切分（`entries:[{chapter,para,text}]`），按 UTF-8 字节区间
  报命中的 `start/end`；段序与 `chapter_json` 的 ¶ 编号一致。
- `state.json`（以及 status 返回的 `state`）：
  `{version,force,building,cursor,total,built,skipped,failed,updated_at}`。

`source_hash` 来自 book record。书被改写/重导入后旧索引因 hash 不一致而失效；索引只在
`library.json` 仍存在的 active book 上被搜索；被删/移出书目的目录不会进入结果。

## 生命周期

`POST /api/library/search-index/manage`，body `{payload}` 为 JSON 字符串：

- `status`（或 `GET /api/library/search-index/status`）返回逐书 ready/skipped/missing 计数；
- `rebuild` 从 cursor=0 重新构建（`force` 时重读全部正文）；
- `start` 从上次 cursor 继续（`building:true`）；`step {limit:1..64}` 每步最多处理 limit 章，
  `chapters` 由 `chapter_json_with_record` 单次解析书 record 后得到（避免 O(N²)）；
- `cancel` 保留已建进度、`building:false`，下一次 `start` 从同 cursor 继续；
- 无正文（无文本 / 扫描页等）记 skipped 并带具名 reason；状态可重查。

错误语义：索引分片 sha 校验失败 => `"index segment corrupt; rebuild required"`，不会把
坏分片当空结果静默通过；metadata/索引写失败保持原有错误文本（`ok:false`, `message`）。

## 查询合同

`POST /api/library/search-all`（全部标量）：`query str, match_case int, offset int, limit int, book_ids_json str`。

- query 去除首尾空白后长度 1..200；limit 0 => 50，上限 200；book_ids_json 为空或 JSON
  book_id 数组（只作为过滤上界，不在集合或已删的书不算命中）。
- 只搜带当前有效索引的书：`index_version==ls1`、parser_revision 相同、manifest source_hash
  等于当前书 hash、manifest 声明 sha 与分片一致；另有单次查询 40 MiB 扫描预算，达到后
  `truncated:true` 且停止。
- 返回 `{ok,total,results,next_offset,emitted,offset,limit,searched_books,indexed_books,
  skipped_books,skipped:[{book_id,reason}],truncated,match_case,query}`（无结果为 ok:true）。
- 每条 result：`book_id,title,author,format,chapter_number,chapter_title,para_idx,
  start,end,occurrence,para_text`。`start/end` 是去除首尾空白后的段落文本中、按 UTF-8
  字节计的命中区间（跨标记中文按字节；实测原句 "original" 在 `A complete, distinct,
  managed original.` 为 start=30,end=38）。同一段内多次出现分别计 occurrence。
- 跳过原因包括 `stale`（source_hash/parser_revision 变）、`not_indexed`、`no_text`、
  `corrupt`、`removed`（不在 active library）。跳过计入 `skipped_books` 而不是静默消失。
- 共享笔记**不在**本索引：它们继续走既有 Notes 授权 `/api/fp/note/search` 与阅读页
  的笔记搜索路径，不因此接口泄露未授权内容。

## 高级检索与 UI 入口（`POST /api/library/search-all-v2`）

- 除 `literal` 外新增 `mode = "regex" | "approx" | "diacritic"` 与步数预算 `budget`（默认 50,000）：
  - `regex`：纯 Rust 有界正则引擎（语法错误返回 `invalid_regex`，超预算返回 `regex_budget_exceeded`），不挂起、不影响后续检索。
  - `diacritic`：拉丁变音符号折叠（如 `cafe` 命中 `café`），返回原文精确 UTF-8 `[start, end)` 偏移。
  - `approx`：有界 Levenshtein 模糊词元匹配（如 `reeder` 命中 `reader`）。
- 响应 `skipped` 数组包含 `{book_id, title, reason}`，书架「跨书搜索」面板提供模式切换按钮（字面/正则/近似/忽略变音）并直接渲染被跳过书名与原因（如 `not_indexed`、`stale`、`no_text`、`corrupt`）。
- 点击结果 `click .GsOpen` 把 `{book_id,chapter,para}` 写入会话跳转槽，路由到 book/chapter，阅读页 `Init` 在章节载入后消费并 `JumpTo` 到段落标记。

## 已知边界

- 搜索面板无分页/下页按钮（默认取 limit 50），结果为扁平列表。
- 跨段命中及全书永久高亮视图不在本期内（单章同文投影由 `GET /api/library/annotations-project` 提供，见 [reading-annotations.md](reading-annotations.md)）。
