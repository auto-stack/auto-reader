# reader/notebook-and-interoperability — 精确标注、笔记本与本地互操作（READER-011 SD-01）

状态：proposed · 2026-11-27 建立，2026-11-28 随 T-03/T-04 共享腿、第 1 轮复审修复
（F-01～F-13）与第 2 轮复审修复（G-01～G-06、共享回导保留新建）更新。范围：旧本地标注域的样式、检索 v2、三格式导出与本应用 JSON 回导；共享笔记域的
Reader 笔记本视图（编辑/自动保存/标签/来源状态/删除恢复）、跨书检索、导出快照与保留
`note_id` 的回导。两项均已随本计划交付并由永久门覆盖（见「永久验证入口」）；未到达的
子范围见「边界与未到达」。

## 范围与归属（双轨所有权）

| 数据/操作 | 旧本地标注 / 纯书签 | 共享笔记（note_id） |
|---|---|---|
| 正文、修订、保存回执 | 逐书边车 `annotations/<book_id>.json` 的 `comment` | 只经 Notes 服务（Reader 不建第二份权威正文） |
| 定位、样式、书目 | Reader（v1/v2 锚 + 样式） | Reader：来源快照随笔记存于 Notes（7 键闭集）；Reader 不另存 `annotation_id → note_id` 映射，来源状态按 `source.quote` + locator CFI 对照本书标注列表求得 |
| 编辑/删除/导出/回导 | 本文合同 | 正文经 Notes 合同；删除 = 软删共享笔记（`state=trashed`，正文保留、可恢复），只删 Reader 范围样式（删本地标注）与删除书目是各自独立的操作，互不联动；回导见「共享回导」 |
| 检索 | 本文检索 v2 | Notes 跨书检索（NOTES-008 `search`），Reader 代理并按授权范围裁剪 |

边车仍是逐书 JSON、单写入者、`write_with_backup` 尽力协议（不冒充断电原子性）。
记录 `annotation_id` 服务端分配或回导保留，创建后不变；范围（锚）不可变——
换范围 = 删除 + 新建；编辑评论/标签/样式不改 `locator` 与 `annotation_id`。

## 样式与版本（SD-02 同源）

记录级可选对象 `style = {"kind": "highlight"|"underline"|"squiggly", "color": <名|#rrggbb>}`。

- 五预设色（Readest v0.12.16 同名同值）：red `#f87171`、yellow `#facc15`、
  green `#4ade80`、blue `#60a5fa`、violet `#a78bfa`；自定义色 `#rrggbb`，
  大写归一为小写后接受。
- 无样式 = 不带对象（旧 v1/v2 记录字节形态不变）；`bookmark` 不携带样式。
- 文件版本按**整份记录**推导（创建/更新/删除三个写分支同律）：含任一样式记录 →
  `version: 3`（旧客户端具名拒绝，不静默丢样式）；无样式但含任一 v2 锚 → `2`；
  全无 → `1`。删除记录后按剩余记录重新推导（末枚样式删除后回落 2/1；末枚锚删除后
  回落 1）。
- `update` 携带样式即替换（kind/color 皆空 = 原样保留）；存量带样式记录改书签
  具名拒绝（不静默丢弃）。样式非法（kind 枚举外、色值非预设/非 hex）具名拒绝零写入。
- 写端点：`POST /api/library/annotations-styled`（`annotations-v2` 形态 + `style`/`color`）。

## 检索 v2（`POST /api/library/search-v2`）

入参 `{book_id, query, match_case(0|1), whole_words(0|1), ch_from, ch_to, offset, limit}`。

- 大小写：0 = Unicode 简单折叠（`lower`）；1 = 精确。
- 整词：命中两侧须为边界符——空白、ASCII 标点、中日韩标点；行首/行尾视为边界；
  ASCII 字母/数字/下划线为词字符。**CJK 不做分词**：汉字连续串内部的命中不计整词。
- 同段多处逐命中（非重叠）；`start`/`end` 为命中在 trim 后段文本中的 UTF-8 字节偏移。
- 章域闭区间（0 = 不限该侧）；`total` 为章域内命中总数（非截断值）；`next_offset`
  为 -1 表示无下一页；`truncated` 仅表示章域被扫描上限截短。
- 限额：`query` ≤200 字节、`limit` 1..200（0 = 50）、扫描 ≤2000 章。
- 旧端点 `/api/library/search`（大小写敏感、每段一条、≤50）语义不变。

## 导出（`POST /api/library/export-v2`）

`{book_id, format: "md"|"txt"|"json"}`，写 `<data>/exports/<book_id>-annotations-<uuid8>.<ext>`：

- `md`：既有 Markdown 形态（标题/作者/书目 ID/来源指纹/`annotation_id:`/v2 定位行）
  + 跨段 quote 逐行引用前缀 + `样式：kind · color` 行。
- `txt`：纯文本逐行键值（无模板、不执行用户脚本）。
- `json`：`{"schema":"reader-annotations-export","version":1,"app":"auto-reader",
  "exported_at":N,"book":{book_id,source_hash,title,author},"shared_notes_status":S,
  "annotations":[canonical 记录],"shared_notes":[…]}`。`shared_notes_status` ∈
  `ok|none|unauthorized|unavailable`：Notes 可达且有本书共享笔记 = `ok`（带
  `shared_notes`）；本书无共享笔记 = `none`；Notes 不可达 = `unavailable`；凭据未获
  该书授权 = `unauthorized`。后三种状态省略 `shared_notes` 键——**不静默缺键**。
  响应 `{ok, path, count, format, shared_notes_status, shared_count}`；界面在
  `unavailable`/`unauthorized` 时明示「共享笔记未包含」及原因，不显示为完整导出。
- `shared_notes[]` 条目：`note_id`、`title`、`body`、`revision`，以及
  `tags_json`（JSON 数组**文本**）与 `source`（来源快照 7 键对象的 JSON**文本**）。
  序列化逐键/逐项取值（`"" + <JsonValue>` 对数组/对象得到的是内部句柄数字串而不是
  JSON，不得用于导出）。落盘后重新解析读回：本地记录条数、共享笔记条数须与产出一致，
  且每条 `source`/`tags_json` 可解析——不一致具名失败（`export read-back mismatch`）。
- 本地标注为零但本书有共享笔记：`json` 形态**仍产出文件**（`annotations: []` +
  `shared_notes`）；`md`/txt` 及无共享笔记时回 `{ok:true, path:"", count:0,
  message:"no annotations", shared_notes_status}`。
- 旧端点 `/api/library/export`（Markdown）不变。

## 本应用 JSON 回导（`POST /api/library/import-annotations`、`/import-annotations-file`）

`{book_id, payload|path, on_conflict: "skip"|"replace"}`，仅旧本地标注域。

- 整体伪造：schema/版本未知、书目 ID 或 `source_hash` 不符、截断/不可解析、
  载荷 >8 MiB → 具名拒绝零写入。
- 逐条伪造：quote/CFI 不可核（v2 走恢复环核验——含 CFI 深度核验：spine 位置、节点
  存在、文本与 quote 绑定；v1 走段锚逐字核验）、章域外、非法样式、书签带样式、载荷内
  ID 重复 → **整笔拒绝零写入**，`errors[]` 逐条具名（写入面单笔原子，不做部分落盘）。
- `annotation_id` 保留。与现存同 ID：canonical 全等（抹平时间戳）= 重复跳过；
  不同 = 冲突——`skip`（缺省）跳过并列入 `conflicts[]`；`replace` 以载荷覆盖并
  保留现存 `created_at`。
- 第三方格式（含 Readest 原生 JSON）不在本合同内，按“未知 schema”拒绝。

## 共享回导（`POST /api/library/import-shared`、`/import-shared-file`）

Reader 代理 `/api/fp/note/import` **不对外暴露**（已移除）：Notes 的导入会按调用方给定
的 `note_id` 建笔记，裸代理等于绕过来源核验凭空建笔记。共享回导的唯一入口是这两个
端点——同一份核验，文件端点读文件后走同一函数。

`{book_id, payload|path, on_conflict: "skip"|"replace", operation_id, attempt_id}`。
回导的语义是**可恢复的备份**（用户裁定 2026-11-28）：既恢复/覆盖现存笔记，也允许把
备份里合法、而 Notes 库中已不存在的笔记**新建**回来。

- 限额（Reader 侧、核验之前拒绝）：载荷 ≤8 MiB、条数 ≤200（与 Notes 导入合同一致）；
  `on_conflict` 非 `skip|replace`、`operation_id`/`attempt_id` 为空 → 具名拒绝。
- note_id 形态：`n-<数字>`（Notes 分配形态；比对时去前导零）或收窄规则内的外部键
  `[A-Za-z0-9._:-]{1,64}`（不含 `..`）。按 Notes 侧状态分流：
  - 现存于本书共享笔记清单 → 恢复/覆盖（duplicate / conflict / replace）；
  - Notes 库中不存在 → **新建**（来源逐字核验照常）；
  - 已软删除 → 具名 `trashed` 回执，不经回导覆盖（用「恢复笔记」找回）；
  - 被别的笔记占用、非字符串、非法形态、载荷内重复 → 该条具名 `invalid`，**其余条目
    照常**（逐条拒绝，不再整笔拒绝）。
- 来源核验（每条）：`source` 须为 7 键闭集的 JSON 文本；`book_id` = 本书；`source_hash`
  = 本书当前指纹；`source.quote` 与 locator 自带 `quote` **逐字同一**；`source.chapter`
  （在场时）= locator 的 `resource.spine_index`；段锚（`reader_para`）quote 在章正文内；
  canonical locator（EPUB）过恢复环核验（书指纹/章/原文/前后文 + CFI 深度核验，见下节）。
  来源不符的条目具名拒绝、零写。
- 条目形状：缺 `source`/`body`/`note_id`、`body` 非字符串或 >16384 字节、`tags_json`
  非数组文本、元素非字符串、>10 个或单个 >32 字节 → 具名 `invalid`（不再 500）。
  `tags_json` 空串按 `[]`（回导会按载荷替换整组标签）。
- 通过核验的条目交 Notes `/api/fp/v1/import`（保留 note_id；`on_conflict`
  skip/replace；同 operation_id 幂等重放）。Reader 把 Reader 侧回执与 Notes 的逐条回执
  汇总为 `{ok, imported, committed, duplicate, conflict, invalid, denied, trashed, items[]}`：
  有 `invalid` 或 `permission_denied` 时 `ok:false`（`err_code: shared_import_incomplete`）；
  `trashed` 只计数不算错误；上游 `ok:false` 原样透传；Notes 不可达 = `notes_unreachable`。
  界面按计数如实显示（「共享回导：写入 a · 重复 b · 冲突 c」；有无效/未授权时标
  「未完成」，不显示「完成」）。

## CFI 深度核验（恢复环核验的第二层，本地回导 / 共享回导 / 创建落盘 / 回访共用）

入口 `library.locator_verify_str`：既有核验（书指纹、章 href、原文在场、前后文、start CFI
前缀）通过后，对 `epub_range` 的 canonical locator 追加（`cficheck.at`）。核验与真实阅读
引擎（foliate `epubcfi.js`）**同一语义**（第 4 轮复审 R3-01/R3-03 重写；此前把引擎产出的
`[id]` 断言判成结构错误、不认行内元素之后的文本节点、不认数字字符引用、`<header` 误判为
`<head>`，合法锚被拒）：

1. **记法**：按引擎 tokenizer 逐字符解析——`/N` 步进、步进后的 `[id]` 元素断言、`:offset`
   字符偏移、位置后的 `[text]` 文本断言、`^` 转义；range 形态
   `epubcfi(父路径!父路径内文档部分,起点[,终点])`（包步须为 6）。`~时间` `@空间` `;参数`、
   多段文本断言等本引擎不产出的记法 → **不可判定**（见下）。
2. **spine 位置**：第一个 `!` 前的偶数步 /2 必须等于 `resource.spine_index`（起点、终点各自
   校验）。
3. **节点**：引擎渲染 DOM = 章文档经 **HTML 解析**装载——原始 XHTML 没有 `<head>` 时补一个
   （根下元素序号后移一位；`<header` 不是 `<head>`）；`<tr>` 直接出现在 `<table>` 里时补
   `<tbody>`。核验按同款规则补记后，从根元素起按偶数步逐层取第 n/2 个子元素；带 `[id]` 断言
   的步（引擎对路径上每个带 id 的元素都写），元素的实际 id 必须与之相同（引擎对带 id 的步
   按 id 取元素；断言不符即与书不符，拒绝）。末步（奇数 a）是目标元素子节点的**槽位**，按
   引擎 `indexChildNodes` 编号：`[before(0)][first(1，仅当首子为元素)]`，其后每个子节点各占
   一槽——**纯空白文本节点同样占槽**；相邻元素之间有一个空槽（元素 2、空 3、元素 4）；相邻
   文本节点（被注释隔开）并入同一槽。槽内须是文本；指向元素/空槽 → 拒绝。偶数末步（元素
   边界）= 该元素起点，取其首个文本槽、偏移 0。
4. **文本绑定**：偏移按 **UTF-16 单元**计（增补平面字符计 **2**，与 JS/DOM 口径一致）。文本
   按引擎 DOM 口径解码：5 个 XML 预定义实体 + **数字字符引用**（`&#NNN;` `&#xHH;`）。同
   一文本槽内 `b..b'` 逐字等于 quote；跨节点时 start 节点自 b 起的文本是 quote 的前缀、
   end 节点至其偏移的文本是 quote 的后缀；偏移不得越出节点文本。`[text]` 断言：起点侧须是
   quote 的前缀、终点侧须是 quote 的后缀。start 自带收尾偏移而同时给出 end CFI、非正长度
   范围、缺收尾偏移 → 拒绝。

结论三态：**通过**（`""`）；**与书不符** → `rejected_bad_cfi: …`（`match:false`，零写）；
**不可判定** → `needs_relocate: cfi undecidable(原因)`（具名；**不写成通过**）——本引擎不产出
的记法、章文档标签不配平（HTML 解析会改写结构）、未声明的命名实体、内部 DTD 实体、CDATA、
表格里直出 `<col>`（会补 `<colgroup>`）、元素边界无首文本、取不到章文档等。写入路径（创建
落盘 / 本地回导 / 共享回导）对非空结论一律具名拒绝且零写；回访 `verify-ann` 给出
`match:false` 与原因。

## 引擎 overlay（SD-03 同源）

库内 v2 锚标注以 `ann:<annotation_id>` 为键登记 overlay，经既有 `annotate`/`unannotate`
命令队列驱动；`annotate` 载荷携带 `style`（`""` = highlight）与 `color`。保存、删除、
冷启动（服务端会话建立之后）重放；已删条目按原 CFI `unannotate`，重启不复活。
**改样式同样重发**：登记面记 `<id>|<cfi>|<style>|<color>`，与登记面不同的条目先对旧 CFI
`unannotate` 再以新样式 `annotate`——抽屉里改样式后 overlay 即时更新，无需整页重载。
TXT/MD 面板无行内 span 能力，整段底色不冒充范围样式（具名平台缺口 N-002-A-1 仍在）。

## 双轨 UI（SD-04 同源）

- 注释对话框：三式按钮（高亮底色/下划线/波浪线）+ 五预设色 + 自定义 `#rrggbb`。
- 选区浮条（EPUB 引擎面）：选区回传成功后浮现于选区上方——复制、三式、五预设色；
  点样式即以当前提案经正式写端点创建标注并立即落墨；点击浮条以外即收起，同一选区
  不自动重现。无自定义色入口（在对话框里改）、无 Readest 的搜索/词典/翻译/朗读动作。
- 注释抽屉：卡片显示样式标签；导出格式 MD/TXT/JSON；回导入入口（路径 +
  「导入（冲突跳过）」「导入（冲突覆盖）」两个明确选择；拒绝原因显示在抽屉）。
  导出提示带共享笔记状态（含条数 / 本书无共享笔记 / 未包含及原因）。
- 检索抽屉：`Aa 区分大小写`、`整词`、章域（起/止）、「下一页」、扫描上限截短提示。
- vm 轨界面腿：`-r vm` 的原生窗口为 iced 渲染、**不含浏览器**（auto-ui 的 doc-surface
  特性默认不编译），EPUB 引擎/overlay/选区在该窗口内无对应能力——引擎面界面腿在
  vm 轨具名 SKIP，界面证据来自 vue 轨（用户裁定 2026-11-28，见「边界与未到达」）。

## 笔记本（READER-011 T-03，消费 NOTES-008 扩展）

- 入口：阅读页「共同笔记」抽屉。组成 = 跨书检索 + 本书共享笔记列表 + 共享编辑器
  （纯文本 / 受限 Markdown 预览）+ 标签 + 来源状态 + 删除/恢复。
- 跨书检索：Reader 代理 `POST /api/fp/note/search` → Notes `/api/fp/v1/search`——授权
  范围由 Notes 按 policy 裁剪（空 `book_ids_json` = 全部授权范围；显式书集只保留授权
  内；范围外的书及其笔记不出现）；`query` ≤200 字节；分页 `cursor`=上一页末条 seq、
  `limit` 1..100；响应 `items`（note_id/revision/title/body/tags/state/seq/book_id）+
  `total` + 可选 `next_cursor`。Reader 不做本地二次过滤、不把截断结果冒充全集。
- 标签：打开笔记时按数组逐项取值回填输入框（逗号形态），并记住该服务端形态；
  **输入未改动时不发替换请求**（原样点「保存标签」= 零写，服务端标签不变）；改动后
  以 `tags_json` 整组替换（`/api/fp/note/tags`，≤10×32），响应里的标签同样逐项解析
  回填；`expected_revision` 不符 → `revision_conflict`，界面明示且不改本地输入。
- 自动保存：**输入事件驱动的前沿节流**（相邻两次间隔 ≥1.5s 触发一次条件更新；本页
  无定时器原语，故不做 debounce）。复用既有提交臂：出站前落本地检查点、`revision_conflict`
  → conflict（保输入 + 显示服务器修订 + Rebase 后新意图）、传输失败 → error 且输入/
  检查点保留。新建仍走显式 Submit（不把半成品写入）。
- 保存状态真实（fp_host 守卫合同在宿主落实）：提交时捕获笔记 ID、generation、输入版
  与 draft_key；回执只对**提交时的那一版输入**生效——其后又有键入则保持 dirty、不清
  检查点、换新意图立即重存（服务端最终含全部输入，落盘前界面不显示 Saved）；切到别的
  笔记后到达的回执一律丢弃（不把另一条标成已保存、不动其修订与检查点）；同一条笔记
  关抽屉再打开（草稿即从本次提交写的检查点恢复）且输入版未变时，回执照常生效。
  注意：**在途键入后的重存不受 1.5s 节流**——本页无定时器原语，回执到达时若已有更新
  的输入，立即重存是保证「不再键入也最终落盘」的唯一办法；代价是回执瞬时且持续高速
  键入（快于回执往返）时会逐批重存（实测垫片零延迟下 8 次键入触发 5 次更新），常规
  键入速度下链在首个回执后即断开、回到 1.5s 节流。
- 离开在途笔记不丢稿（第 2 轮复审 G-01）：保存在途（saving）时切换笔记/关闭抽屉同样
  落检查点——输入版未变 = 检查点文本即已提交版（`saving`）；其后又有键入 = 检查点含
  在途键入的**全文**（`saving_more`）。检查点的**全文**为准（它是离开时的最新稿）；
  重开时的处置不按槽类型无条件重试/重存，一律按「重开对账（第 4 轮复审 R3-02）」条
  以原操作号 + 原基底修订结算。
  重开后界面在全部落盘前不显示 Saved。
- 成功回执结算前比对服务端正文（第 2 轮复审 G-02）：ack 只说明「提交那一刻」写入成功；
  回执回来时若服务端正文已被别人改掉，两种时序都按**冲突**投影（Conflict + 服务器正文 +
  草稿全文保留，由用户 Rebase 决定），不清稿、不显示 Saved：① 仍在同一条笔记上；
  ② 已切到别的笔记后回执才到——此时把该笔记的检查点落成 conflict，回来即见。
  其余情况：切走后到达的成功回执只清除「检查点文本即已提交版且服务端仍是它」的槽，
  `saving_more` / dirty / conflict 等任何一代草稿都不动；失败/冲突回执一律不清槽。
  冲突态检查点存**当前全文**（提交后又键入的内容也在内）。回到该笔记时看到 Conflict +
  全文，不会无痕变成服务端正文、状态 idle。
  冲突态重开即**新意图**：不复用检查点里的旧 operation_id（对账落成的冲突槽里是已提交
  过的 op，复用会被 Notes 判 request_conflict）。冲突态下直接 Submit 以**冲突面修订**为期望
  修订写入（即覆盖服务端那次修改；Rebase 只是认领最新修订，效果相同）——一次 Submit 即
  写入，不会仍是 Conflict。
- 重开对账（第 4 轮复审 R3-02）：重开笔记时，**所有**未落定槽（`saving` / `saving_more` /
  `dirty` / `error` / `pending`）一律按「原操作号 + 原基底修订」对账——查该 op 的回执，并与
  检查点落盘时的 `base_rev`（B）和本次读到的服务端修订（R）比较，**不以刚读到的修订自动
  重存**：R == B → 服务端自基底未变（在途则 pending；否则 `saving` 同 op 幂等重试，其它槽
  换新意图重存）；R 等于自己那次提交的回执修订 → `saving` 结算为已保存，有后续键入则以 R
  为基底重存余下部分；否则（他人新修订，或回执不可得且无法证明服务端现状是自己的）→
  **保留完整草稿并显示 Conflict**。不变量：任何路径草稿不丢、他人修改不被静默覆盖、界面
  不显示与事实不符的 Saved（`saving` × 整页重载 × 迟到成功回执 × 他人修改 曾显示 Saved 而
  草稿已被服务端正文取代；`saving_more`/`dirty` × 他人修改 曾以新修订重存覆盖）。
- 检查点：切换笔记/关闭抽屉时落 `data/fp_drafts/`（64KiB 槽，键
  `fpdraft|local|reader|note:<id>|edit`，含 text/state/op/base_rev/input_ver）；重开笔记
  恢复未提交稿；提交成功清槽。冲突态恢复时以**本次取到的服务器修订/正文**为冲突面
  （Rebase 认领它）——重开后一次 Rebase+Submit 即写入，不再必然二次冲突。
- 来源状态：打开笔记时按 `source.book_id` 取本书标注列表，`source.quote`（及 locator
  CFI）不在其中 → 界面明示「来源批注已删除（笔记保留）」；笔记正文不因来源消失而删除。
  无来源/旧形态记录保持空白，不猜状态。
- 删除/恢复：`/api/fp/note/delete|restore`（软删 state=trashed；revision 前置；越权
  `permission_denied`）。作用域仅共享正文；旧本地标注与纯书签不受影响。

- 检查点随键入落盘（第 3 轮复审）：整页重载没有「离开」钩子，故编辑槽每次输入都写检查点
  （在途时记 `saving_more`，重开按新意图重存）；新建槽在未提交/待确认/出错时同样随键入落盘。
- 重开「待确认」槽先对账（第 3 轮复审）：同 op 重试前先查回执——`committed` 即按确认
  结算（清槽、取回执修订）；`not_observed` 才以检查点里的原始修订重试；回执不可得则保持
  待确认、不盲重试。否则会以当前服务器修订重试已提交的 op，被 Notes 判为同键异义
  （`request_conflict`），界面反复显示「保存失败」。

## 故障语义

- 坏样式/未知版本/非法色值的边车：读面具名拒绝、文件原样保留、界面不绘制任何 overlay；
  还原后读回与重绘恢复。回导被拒时文件 hash 不变、计数不变。
- Notes 不可达：捕获/更新/检索/列表/回导约 2s 内具名 `notes_unreachable`，边车零写；
  JSON 导出仍成功但 `shared_notes_status: unavailable`（界面明示共享笔记未包含）；
  本地检索与 MD/TXT 导出不受影响。凭据未获该书授权：共享面 `permission_denied`，
  导出标 `unauthorized`。
- 共享回导：Reader 侧拒绝的条目逐条具名 `invalid`、零写，其余条目照常；有 `invalid` /
  `permission_denied`（Reader 侧或 Notes 逐条回执）→ `ok:false`
  （`shared_import_incomplete`）+ 计数；已软删 ID → `trashed` 计数、不影响 `ok`。

## 边界与未到达（不计完成）

- vm 轨引擎面界面腿：具名 SKIP（平台边界，见「双轨 UI」）；后端断言与 N-05 API 腿两
  profile 同跑，界面由 vue 轨覆盖同一 adapter/命令链（用户裁定 2026-11-28）。
- 共享回导的新建有界：只对合法形态且 Notes 库中不存在的 note_id 生效；已软删笔记不经回导
  覆盖（走「恢复笔记」）；被别的笔记占用的 ID 具名拒绝。
- 性能：带锚写入慢已定位并修正（锚核验改章内 + 链接表缓存命中修正，见
  [epub-engine-reading](epub-engine-reading.md)）；整书检索首查的章文本冷读仍是既有成本。
- 锚核验口径（用户裁定 2026-11-27）：book 作用域出现位次由引擎算出、后端不复核全书，
  只在所在章内核验原文与前后文。创建路径的前后文窗口缺陷已修（第一次出现的前文曾恒空），
  新标注存正确前后文；修正前创建的第一次出现记录是旧形态，核验显式兼容。
- TXT/MD 书籍（`reader_para` 段锚来源）的共享回导路径只经 API 断言覆盖，无界面腿。
- NOTES-008 自身的编辑器电池归属其计划，不在本合同内。

## 永久验证入口

- `python tests/product/verify_notebook_interop.py --profile vue|vm --auto-bin <auto> --out-dir <隔离>`
  ——N-01（范围样式与身份；含改样式 overlay、CFI 深度核验）、N-02（笔记本：保存/自动
  保存/在途键入与在途离开重开/迟到写与迟到失败回执/传输失败/冲突与冲突重开/预览/草稿/
  标签/来源删除/删除恢复/冷读回）、N-03（检索与筛选；含跨书检索与越权书不出现）、
  N-04（导出回导及拒绝；含共享回导文案与本地回导 CFI 拒绝）、N-05（分域/主 UI 重读/导出
  快照逐字段与读回校验/回导回执/新建·软删·混入非法 ID/拒绝面/条数上限/故障语义）。
  vue 轨全绿（`exit 0`）；vm 轨界面腿具名 SKIP（同一边界），后端断言与 N-05 两 profile
  同跑。每条断言逐例计时（≤10s）；冷重启腿的 detail 另记「含 setup 的入口到结束耗时」。
- 测试前置（不在测试内构建）：Notes 后端用**预置的** debug exe——环境变量
  `READER_TEST_NOTES_EXE` 显式指定，或兄弟树 `auto-notes/rust-workspace` 的
  `<target-dir>/debug/auto-notes-*-back.exe`；缺失/陈旧 = 具名准备失败
  （`PREP_MISSING/PREP_STALE`，回构建阶段 `cargo build -p <member>`）。
  需要慢/断 Notes 的界面腿经传输垫片 `tests/product/notes_shim.py`（只做延迟/断连，
  默认纯透传）。
- 测试专用故障注入（默认不设 = 无任何影响）：应用环境变量 `READER_TEST_EXPORT_FAULT=handle`
  让共享导出故意退回「句柄数字串」序列化，永久门据此证明导出的读回校验能抓住它
  （`N-05.api-export-readback-guard`：导出具名失败 `export read-back mismatch` 且不留
  坏文件）。只影响导出序列化这一处，不触及任何写路径。
- 第 2 轮复审修复的永久腿：`N-01.api-anchor-cfi-*`（8 条：四种形状合法但与书不符的
  CFI、偏移漂移、跨节点真样本、跨节点 end 伪造）与 `N-01.api-anchor-local-import-
  forged-cfi-rejected-zero-write`（本地回导同入口）；`N-05.api-import-shared-
  trashed-named` / `-creates-missing` / `-mixed-ids` / `-export-readback-guard`；
  `N-02.vue-inflight-reopen` / `-inflight-switch-back` / `-late-conflict-receipt`。
- `python tests/product/verify_annotation_editor.py --auto-bin <auto> --out-dir <隔离>`
  ——注释投影（含 CFI/样式字段）13 例。
- `python tests/annotations/verify_local.py --profile vue|vm`——v1/v2 兼容与旧端点回归。


## READER-018 SD-04 来源状态、第三方标注交换与受控引用（部分交付）

### 来源可核验状态（T-05）

`<data>/notebook-sources.json` v1 按 note_id 存 `state ∈ linked|direct|deleted|unknown`，不保存 Notes 正文。
`POST /api/library/notebook-source/observe {note_id,has_match}`：has_match=1→linked（此前 direct 保持 direct）；
无匹配时只有此前已证明的 linked（或 deleted 再缺）→deleted，否则 unknown，永不从“同句缺失”反推删除。
`POST /api/library/notebook-source/mark {note_id,state}`（创建后 direct；FpCreateSubmit 成功从 `note.note_id` 标记）、
`GET /api/library/notebook-source/state?note_id=`。reading page `FpEditStart` 在 quote(+CFI) 对照后调用 observe，
模板标签 Covered「来源批注在架/来自原文/来源批注已删除（笔记保留）/来源状态无法核对（笔记保留）」。
冷重启后状态仍存（永久 gate V-05）。

### 第三方标注交换（T-06）

`src/back/annotation_exchange.at` + `POST /api/library/annotation-exchange/preview`（`{book_id,payload}`）：
- Readest JSON：`$format=readest-annotations`；type annotation→highlight、excerpt→excerpt、bookmark→bookmark；
  text→quote、note→comment；style/color 经 `canonical_style` 校验保留。
- Moon+ `.mrexpt` 明文：3 行头后 `\n#\n` 分块；marker(13)="0" 时 note=line11、quote=line12；纯高亮→excerpt、
  带 note→comment。字段缺失/未知标记优雅跳过。
- ReadEra `.bak` zip：`zip.list_json` 寻找根或任意子目录 `library.json`（≤8MiB），读 `docs[].citations/bookmarks` 的
  `note_body`→quote、`note_extra`→comment（citations 为 excerpt/comment，bookmarks 为 bookmark）。
- 所有外部条目按 quote（原文大小写准确）在本书章/段/出现序枚举候选：唯一候选→以新 uuid 建 v1 段锚记录，
  组装 `reader-annotations-export`（book_id 与当前 source_hash）交既有 `import_annotations_json` 逐条核验；
  多候选/无候选→`{ok:false,code:"manual_required",manual:[{index,status,quote,candidates:[...]}]}` 且零写入。
- `preview-file`/`import-file {book_id,path[,on_conflict]}` 支持 `.bak` zip 或文本 JSON/.mrexpt 文件路径。
  UI：注释抽屉输入 `导出文件路径` 后「外部格式预览/外部导入(冲突跳过/冲突覆盖)」；预览显示 `<fmt>：共 N 条 ·
  可自动匹配 X · 歧义 Y · 未匹配 Z（未写入）`，成功显示已导入/重复/替换计数并重载标注。
- 自产 Reader 导出回导路径仍走既有 `import-annotations-file`（同一 `import_annotations_json` 核验门）；第三方
  entry 的 CFI/xpointer 不直接写入本地 locator，而以按本书记录重新核验的段锚替代。

### 受控引用 ID / 深链（T-06）

`<data>/quote-refs.json` v1 由 `POST /api/library/quote-ref/create {book_id,annotation_id}` 产生 `cite-<uuid>`：
存 book_id、annotation_id、source_hash、quote、chapter_number、para_idx、occurrence、created_at、revoked_at；
`url` 与 `qr_text` 同为 `autoreader://cite/<ref_id>`（不含原句）。`POST /api/library/quote-ref/revoke {ref_id}`
写 revoked_at。`GET /api/library/quote-ref/resolve?ref_id=` 重新查书、比对当前 source_hash、按当前 chapter
正文核 quote+occurrence；失败仅回 code（revoked/not_found/edition_changed/book_missing/chapter_missing/
anchor_mismatch），错误对象不含 quote。

## READER-018 终版交付增量（2026-12-25）

### AutoJade 授权引用交接（AC-04 · `jade.ref-intake/1`）

- 依赖 AutoJade `PLAN-059`（已独立复审 `PASS`、归档并合入 `auto-jade` `main` 提交 `16cd065`）。
- Reader 侧 `src/back/jade_handoff.at`（账本 `<data>/jade-handoffs.json`，**不存 Notes 正文**）暴露：
  - `POST /api/jade/authorize {book_id}`
  - `POST /api/jade/handoff/preview {book_id, note_id}`（只读预览，`will_send_body: false`，零 Jade 调用）
  - `POST /api/jade/handoff/send {book_id, note_id, operation_id, confirm, cite_ref_id}`（未确认返回 `confirmation_required`；确认后获取实时 `grant_epoch`、剥离 `"book:"` 前缀、仅发送引用与最小出处，绝不发 `body`/`note_body`）
  - `POST /api/jade/handoff/receipt {receipt_id}`（向 Jade 查询收据并重核本地书目 `source_hash` 与章/引文，冷重启可回访；已撤销返回 `revoked` 零引文泄露）
  - `POST /api/jade/handoff/revoke {receipt_id, reason}`
  - `GET /api/jade/handoffs`
- 阅读页「共享笔记」抽屉提供「交给 Jade → 取消交接 / 确认交给 Jade → 核验回执 / 撤销引用」完整闭环（`V-05d`、`V-05f`）。
- 共享笔记 UI 在策略撤权（`permission_denied`）时显式展示撤权横幅并清空显示内容与正文，零残留泄露；恢复策略后可重新检索（`V-05e`）。

### 唯一书目来源校验（AC-05）

- `annotation_exchange.at` 在 Readest/Moon+/ReadEra 三格式中提取可选唯一来源字段（`source_hash`/`book_id`/`isbn`/`doc_sha256`/`doc_md5`/`doc_isbn`）。
- 来源哈希/ID/ISBN 不匹配 → `wrong_book_provenance` 零写入；当书库中存在多本同名同作者书且载荷缺少唯一来源标识 → `ambiguous_book_provenance` 零写入；匹配则正常导入（`V-06d`）。

### PNG 引文卡、二维码、模板白名单与深链重授权（AC-05）

- `POST /api/library/quote-card/save-png {book_id, annotation_id, layout, qr_text}`：纯 Rust `png` crate 渲染 900×520 RGBA PNG（`classic|centered|cover|page` 四种差异布局），可选右下角嵌入可扫二维码，写后读回 SHA-256 校验。
- `POST /api/library/quote-ref/qr-png {ref_id, scale}`：纯 Rust ISO/IEC 18004 Byte/ECC-M QR 编码器渲染独立二维码 PNG（仅编码 `autoreader://cite/<ref_id>`），门测以纯 Python 解码像素逐字核对 URL。
- `POST /api/library/quote-card/template-preview {book_id, annotation_id, template, ref_url}`：白名单变量 `quote|title|author|comment|chapter|ref_url` 与过滤器 `trim|upper|lower`，拒绝 `<script`、`file://`、`onerror=` 及未知 `{{...}}`（`template_disallowed`）。
- `POST /api/library/quote-ref/open-deeplink {url}`：严格校验 `autoreader://cite/<ref_id>` 协议无穿越/参数篡改，支持 `AUTO_READER_CITE_AUTH_DENY` 策略重授权拒绝；任何失败态与 `/#/cite/:ref` 着陆页均只显示错误码、零原句泄露（`V-06d`、`V-06e`）。

**已知边界（Plan §10）**：操作系统级 `autoreader://` 协议处理器注册归属 `READER-021`。


## READER-020 SD-03 跨设备来源映射与外部单向导出边界

- **Notes 正文零离机**：跨设备同步引擎（`sync_objects.at`）仅经白名单同步 `notes_map`（`note_id`/`book_id`/`source_hash`/`locator`/`updated_at`），绝不将 Notes 共享正文写入远端存储。共享正文与权限仍完全归属 Notes FeaturePack 通道。
- **外部单向导出**（`reader_exports.at`）：支持 `readwise`、`pagebound`、`hardcover`、`notion` 单向交付。预览（`/api/library/exports/preview`）零网络外发；推送必须显式携带 `confirm: true`（否则 `confirmation_required`），并按 `(service, operation_id)` 在 `export-receipts.json` 幂等记账；`pagebound` 强制收窄为 `{title, status, progress_pct}`，绝不发送摘录或正文。
- **KOReader Sync**（`reader_kosync.at`）：仅对可逆 EPUB 章/段锚点（`/body/DocFragment[ch]/body/p[pi]`）双向互通；非 EPUB 或不透明定位串具名拒绝（`irreversible_locator`）。
