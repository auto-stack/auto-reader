# reader/notebook-and-interoperability — 精确标注、笔记本与本地互操作（READER-011 SD-01）

状态：proposed · 2026-11-27 建立，2026-11-28 随 T-03/T-04 共享腿与复审修复（F-01～F-13）
更新。范围：旧本地标注域的样式、检索 v2、三格式导出与本应用 JSON 回导；共享笔记域的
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
- 逐条伪造：quote/CFI 不可核（v2 走恢复环核验，v1 走段锚逐字核验）、章域外、
  非法样式、书签带样式、载荷内 ID 重复 → **整笔拒绝零写入**，`errors[]`
  逐条具名（写入面单笔原子，不做部分落盘）。
- `annotation_id` 保留。与现存同 ID：canonical 全等（抹平时间戳）= 重复跳过；
  不同 = 冲突——`skip`（缺省）跳过并列入 `conflicts[]`；`replace` 以载荷覆盖并
  保留现存 `created_at`。
- 第三方格式（含 Readest 原生 JSON）不在本合同内，按“未知 schema”拒绝。

## 共享回导（`POST /api/library/import-shared`、`/import-shared-file`）

Reader 代理 `/api/fp/note/import` **不对外暴露**（已移除）：Notes 的导入会按调用方给定
的 `note_id` 建笔记，裸代理等于绕过来源核验凭空建笔记。共享回导的唯一入口是这两个
端点——同一份核验，文件端点读文件后走同一函数。

`{book_id, payload|path, on_conflict: "skip"|"replace", operation_id, attempt_id}`。
回导的语义是**恢复/覆盖既有共享笔记**，不是新建：

- 限额（Reader 侧、核验之前拒绝）：载荷 ≤8 MiB、条数 ≤200（与 Notes 导入合同一致）；
  `on_conflict` 非 `skip|replace`、`operation_id`/`attempt_id` 为空 → 具名拒绝。
- **只回导已存在的 note_id**：取本书当前共享笔记清单（与回导同一凭据的授权可见范围）
  比对；不存在、非字符串形态（数字/null）、含空白或路径分隔符、载荷内重复 → 逐条
  具名 `invalid`，整笔零写入。Reader 不经回导自授新 ID。
- 来源核验（每条）：`source` 须为 7 键闭集的 JSON 文本；`book_id` = 本书；`source_hash`
  = 本书当前指纹；`source.quote` 与 locator 自带 `quote` **逐字同一**；`source.chapter`
  （在场时）= locator 的 `resource.spine_index`；段锚（`reader_para`）quote 在章正文内；
  canonical locator（EPUB）过既有恢复环核验（书指纹/章/CFI 形状/原文/前后文）。
  任一条不符 → 整笔拒绝零写入，`errors[]` 逐条具名。
- 条目形状：缺 `source`/`body`/`note_id`、`body` 非字符串或 >16384 字节、`tags_json`
  非数组文本、元素非字符串、>10 个或单个 >32 字节 → 具名 `invalid`（不再 500）。
  `tags_json` 空串按 `[]`（回导会按载荷替换整组标签）。
- 通过核验的条目交 Notes `/api/fp/v1/import`（保留 note_id；`on_conflict`
  skip/replace；同 operation_id 幂等重放）。Reader 把 Notes 的逐条回执汇总为
  `{ok, imported, committed, duplicate, conflict, invalid, denied, items[]}`：
  有 `invalid` 或 `permission_denied` 时 `ok:false`（`err_code: shared_import_incomplete`）；
  上游 `ok:false` 原样透传；Notes 不可达 = `notes_unreachable`。界面按计数如实显示
  （「共享回导：写入 a · 重复 b · 冲突 c」；有无效/未授权时标「未完成」，不显示「完成」）。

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
- 检查点：切换笔记/关闭抽屉时落 `data/fp_drafts/`（64KiB 槽，键
  `fpdraft|local|reader|note:<id>|edit`，含 text/state/op/base_rev/input_ver）；重开笔记
  恢复未提交稿；提交成功清槽。冲突态恢复时以**本次取到的服务器修订/正文**为冲突面
  （Rebase 认领它）——重开后一次 Rebase+Submit 即写入，不再必然二次冲突。
- 来源状态：打开笔记时按 `source.book_id` 取本书标注列表，`source.quote`（及 locator
  CFI）不在其中 → 界面明示「来源批注已删除（笔记保留）」；笔记正文不因来源消失而删除。
  无来源/旧形态记录保持空白，不猜状态。
- 删除/恢复：`/api/fp/note/delete|restore`（软删 state=trashed；revision 前置；越权
  `permission_denied`）。作用域仅共享正文；旧本地标注与纯书签不受影响。

## 故障语义

- 坏样式/未知版本/非法色值的边车：读面具名拒绝、文件原样保留、界面不绘制任何 overlay；
  还原后读回与重绘恢复。回导被拒时文件 hash 不变、计数不变。
- Notes 不可达：捕获/更新/检索/列表/回导约 2s 内具名 `notes_unreachable`，边车零写；
  JSON 导出仍成功但 `shared_notes_status: unavailable`（界面明示共享笔记未包含）；
  本地检索与 MD/TXT 导出不受影响。凭据未获该书授权：共享面 `permission_denied`，
  导出标 `unauthorized`。
- 共享回导：Reader 侧拒绝 → `ok:false` + 逐条 `errors[]`，零写；Notes 逐条回执含
  `invalid`/`permission_denied` → `ok:false`（`shared_import_incomplete`）+ 计数。

## 边界与未到达（不计完成）

- vm 轨引擎面界面腿：具名 SKIP（平台边界，见「双轨 UI」）；后端断言与 N-05 API 腿两
  profile 同跑，界面由 vue 轨覆盖同一 adapter/命令链（用户裁定 2026-11-28）。
- 回导的 note_id 形态约束：只恢复当前凭据可见的**现存**共享笔记（软删笔记不在清单内，
  不经回导恢复——用「恢复笔记」）。
- 性能：带锚写入慢已定位并修正（锚核验改章内 + 链接表缓存命中修正，见
  [epub-engine-reading](epub-engine-reading.md)）；整书检索首查的章文本冷读仍是既有成本。
- 锚核验口径（用户裁定 2026-11-27）：book 作用域出现位次由引擎算出、后端不复核全书，
  只在所在章内核验原文与前后文。创建路径的前后文窗口缺陷已修（第一次出现的前文曾恒空），
  新标注存正确前后文；修正前创建的第一次出现记录是旧形态，核验显式兼容。
- TXT/MD 书籍（`reader_para` 段锚来源）的共享回导路径只经 API 断言覆盖，无界面腿。
- NOTES-008 自身的编辑器电池归属其计划，不在本合同内。

## 永久验证入口

- `python tests/product/verify_notebook_interop.py --profile vue|vm --auto-bin <auto> --out-dir <隔离>`
  ——N-01（范围样式与身份；含改样式 overlay）、N-02（笔记本：保存/自动保存/在途键入/
  迟到写/传输失败/冲突与冲突重开/预览/草稿/标签/来源删除/删除恢复/冷读回）、
  N-03（检索与筛选；含跨书检索与越权书不出现）、N-04（导出回导及拒绝；含共享回导
  文案）、N-05（分域/主 UI 重读/导出快照逐字段/回导回执/拒绝面/条数上限/故障语义）。
  vue 轨全绿（`exit 0`）；vm 轨界面腿具名 SKIP（同一边界），后端断言与 N-05 两 profile
  同跑。每条断言逐例计时（≤10s）；冷重启腿的 detail 另记「含 setup 的入口到结束耗时」。
- 测试前置（不在测试内构建）：Notes 后端用**预置的** debug exe——环境变量
  `READER_TEST_NOTES_EXE` 显式指定，或兄弟树 `auto-notes/rust-workspace` 的
  `<target-dir>/debug/auto-notes-*-back.exe`；缺失/陈旧 = 具名准备失败
  （`PREP_MISSING/PREP_STALE`，回构建阶段 `cargo build -p <member>`）。
  需要慢/断 Notes 的界面腿经传输垫片 `tests/product/notes_shim.py`（只做延迟/断连，
  默认纯透传）。
- `python tests/product/verify_annotation_editor.py --auto-bin <auto> --out-dir <隔离>`
  ——注释投影（含 CFI/样式字段）13 例。
- `python tests/annotations/verify_local.py --profile vue|vm`——v1/v2 兼容与旧端点回归。
