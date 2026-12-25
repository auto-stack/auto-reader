# reading-annotations — 本地阅读体验、注释与导出（READER-002 阶段A + READER-005 双端 UI 收口）

状态：current-state（阶段A 实际交付面 + 005 r1 真实 UI 验收扩展）。来源：READER-002 r3（phase review PASS on 1ea4dfd，phase merge 沉淀）；READER-005 r1（final review pass，2026-11-01）。B 阶段（Notes 真实交接/离线待发/幂等回执）尚未实现，不在此文档宣称。

PDF 来源与定位见文末 READER-012 SD-03。下列旧本地注释模型不用于保存 PDF 共享正文。

AutoDown 的段与句群定位、卡片选文及跨修订回访见 [READER-014 阅读规格](autodown-reading.md)。

## 注释锚模型（格式无关）

- 注释记录：`annotation_id`（服务端 `str.uuid()` 分配，创建后不变）、`kind`（bookmark|highlight|comment）、`chapter_number`、`para_idx`（原行号口径，与前端 split_paragraphs 同式：空行占位不产段）、`quote`（锚段 trim 后行文本的**逐字子串**）、`occurrence`（段内第几次出现，1-based 重叠计数）、`comment`（≤2000）、`tags`（≤10×≤32 非空串）、`created_at`/`updated_at`（epoch 秒，服务端 `time.now_sec()`）。
- 锚核验在服务端：创建时章可达、段行在界非空、quote 为段文本逐字子串、`count_occurrences(para, quote) >= occurrence`（滑窗 substr 逐位比较——find 偏移不喂 substr，多字节/字节口径错位防御，t10 S11 回归钉死）；不满足诚实拒绝（`{"ok":false,"message"}`），不静默换锚。
- update 只允许 kind/comment/tags；锚字段（chapter/para/quote/occurrence/created_at/annotation_id）不可变。换锚 = 删除 + 新建。
- 回访重定位：消费面按同式重算（段落文本变化 → quote 出现序不足 → `needs_relocate` 诚实态，原摘录保留，绝不静默跳错）；源版本变化后新建旧锚被拒绝（t10 S10）。

## 存储

- per-book 边车 `<AUTO_READER_DATA>/annotations/<book_id>.json`：`{"version":1,"book_id","source_hash","updated_at","annotations":[...]}`（服务器拥有文件形态）。
- 词法门 `jsonx.valid_annotations`：结构/类型精确/重复键拒绝/kind 枚举/tags 上限/长度上限；坏文件 refuse-to-load（读侧 `ok:false` 诚实报错，原件保留，不冒充空集）。
- 写协议沿 001 put_reading：严格校验 → write_with_backup（.bak/暂存/提交，全读回校验）→ 失败不落盘；空现文件拒绝覆写。
- 端点：`GET /api/library/annotations?book_id=`、`POST /api/library/annotations`（op=create|update|delete；用户文本一律顶层字段直传，多字节传输安全与 progress 同源）。

## 全文搜索

- `POST /api/library/search {book_id, query}`：段粒度**精确子串**（不做大小写折叠——VM 无 to_lower 映射，双轨一致性优先）；para_idx 与段模型同口径；上限扫描 ≤2000 章、结果 ≤50（`truncated` 如实标注）；空 query/缺书诚实拒绝。

## Markdown 导出（本地离线交付，≠真实接收）

- `POST /api/library/export {book_id}` → `<data>/exports/<book_id>-annotations-<uuid8>.md`：书名/作者/书目 ID/来源指纹（source_hash）/导出时间/注释数，每条注释含章节+段 locator、原句（blockquote）、段内出现序注、批注、标签、annotation_id。
- verified_write + 读回校验；空集合诚实 `count:0 path:""`（无文件产生）。文件导出是 A 阶段离线能力，不等同于 Notes 真实接收（B 阶段另账）。

## 双端 UI 边界（Vue + 原生 VM 同源 reading_page）

- 快捷键裁决：**无全局键盘 handler**（AutoUI 无可靠 document focus 查询面）；搜索 onenter、注释对话框按钮、widget 级触发——输入框/IME 组词不被抢（ui_checks L-U03 实测键入不导航）。
- 搜索抽屉（结果点击 JumpTo：跨章先装载序列再 `scroll_to_child(p<idx>)` 锚点定位）；注释抽屉（回访跳转/编辑/删除/导出按钮/需重定位徽标——徽标仅对当前章核对，未核章不做未证断言）；注释对话框（quote 预填整段可编辑截取、occurrence 序号、comment/tags）。
- 点段=记位置（001 Locator v1 行为不变）；注释入口在当前段动作行「＋ 注释/书签」。
- 排版偏好扩展：`layout`（narrow|medium|wide 阅读列宽）与 `theme`（light|sepia|dark 沉浸面底色）随 reading 状态持久化（见 real-library.md SD-02 扩展节）。

## 双端 UI 验收现状（READER-005 r1）

- Vue 轨：注释创建/编辑/删除/回访/导出、搜索、恢复全流程真实 UI 驱动
  （Playwright ui_checks 11/11 + standalone_ui 3/3 + real-book 11/11）。
  输入回写 = 真 oninput handler（str 形参——VM 事件通道按 handler 名
  送达；`NoOp` 会丢值，005 修复）。
- 原生轨：注释抽屉/编辑对话框真实按压可达（MCP），type_text 经事件通道
  回写 model（state_changes 证明）；图像/链接/chips 渲染 + 冷重启恢复 +
  annotation_id 稳定由 `tests/native/test_native_standalone_ui.py`
  永久承载（37 records）。原生 **UI 写传输**受两项在册框架缺口阻断：
  ①VM 前端 `Http.post` 记录体缺参（400 missing param，N-r8-1 族）；
  ②直连多字节请求体劣化（001 在案）——创建/编辑的 UI 面由 Vue 承担，
  原生以 state_changes（写意图）+ 服务端锚定数据契约 oracle 承载；
  框架修复后重跑驱动即转正（驱动 GAP 判定内置）。
- scroll-pane 子树按压失配（004 在案）T-04 定责矩阵收口：同窗同刻
  chrome/抽屉/TOC 行按压 ok，子树内全失败——工具侧 styled_vtree↔typed
  view path 分歧（mcp_server.rs find_view_by_path），非 driver/产品。

## 具名平台缺口（owner 框架侧，不阻塞本规范交付面）

- N-002-A-1：无内联子串样式 span/富文本 widget（两轨同缺）——高亮以
  段级标记+chip 承载，注释身份/回访不受影响。
- N-002-A-2：原生 VM 轨 text_input IME composition 事件面——005 实测
  type_text/键入经真 oninput handler 双轨回写正常（SearchInput 等同款）；
  IME 组合键面差异仍未专项实测。
- N-003-8（003 在案，**前提已失效**）：`auto run --server=vm` flattener
  zip 编译失败为陈旧 auto-ui-tool 宿主误判（004 定案）——当前
  CLI+tool 双 profile 直连正常；verify_local vm 轨的原生 SKIP 前提由
  005 原生驱动承载转正。
- N-005-A-1（005 在案）：scroll-pane 子树 MCP 按压 path 分歧（见上）。
- N-005-A-2（005 在案）：VM 前端 Http.post 记录体缺参 + 多字节直连体
  劣化（见上）。
- vue codegen 两缺陷（005 实测，owner=auto-ui）：文件级 fn 形参与 widget
  model 字段同名 → 形参被误加 `.value`；style 三元 model 引用分支被发
  空串。应用以改名/字面量嵌套三元等价回避。

## 永久验证入口

- `python tests/annotations/verify_local.py --profile vue|vm [--auto]`：A-01..04 面（3 格式导入、20+ 注释、重复句 occurrence、诚实拒绝、导出独立解析、损坏诚实、layout/theme 持久、冷重启 annotation_id 稳定、Playwright UI 面）。基线成绩（005 r1，CLI e7dd7df1/tool 4d2198b8）：vue 50/50、vm 49+原生面由 005 驱动承载。
- `python tests/native/test_native_standalone_ui.py --auto-bin <auto.exe>`：原生注释抽屉/对话框按压、type_text model 回写、导出/删除数据契约、冷重启恢复（005 交付）。
- `auto tests/spec/t10_annotations_spec.as`：服务端规格 69 检查（CRUD/occurrence/锚点拒绝/损坏容错/搜索/导出/layout-theme/源改版/CRLF+多字节计数）。

## 精确 range 新形态与版本化导出（READER-007 T-05/T-07 交付）

- v2 记录 = v1 字段恒在场（回退面，跨段/引擎选区诚实章级 pi=-1）+ 可选
  canonical `locator` 对象（SD-02 语义）。create 经
  `/api/library/annotations-v2` 携带（恢复环核验 + 同一性通过才落盘）；
  op=anchor 为存量 v1 追加（唯一映射证明才生成）；锚字段不可变。
- 永久门：`tests/product/verify_epub_product.py` P-04（重复句第 2 处/
  跨段范围真实 UI 选区→canonical locator→v2 落盘→verify-ann 匹配→
  编辑/删除）、P-05.v2-anchor（唯一映射锚定/已锚拒绝/TXT 不可映射/
  多义 context 错位 needs_relocate）、P-08.mutation-matrix（身份链/
  资源身份/位次/上下文六变异具名拒+零写入）。
- 导出：v2 记录追加「定位（v2）：spine=N cfi=<start.cfi>
  occurrence=scope#idx」行（canonical 字段直取，独立可解析；纯 v1 记录
  无此行不伪造定位）——P-07.export 独立解析门 PASS。

## 共享笔记入口归属与双写隔离（READER-013 SD-02）

- 入口归属：本规范的 v1/v2 本地注释、书签、导出与回访路径**保持不变**
  （旧条目编辑/回访/导出走既有端点）；共享笔记（Notes FeaturePack）是
  独立入口（「共同笔记」抽屉），其产品契约归 notes-featurepack-host.md。
- 身份与正文归属：共享条目以 Notes 分配的 `note_id` 为稳定标识；正文
  **唯一写入 Notes 服务**——逐书边车 `<data>/annotations/<book_id>.json`
  不含共享正文、共享操作身份（`rdr.<book_id>.*`）或共享 note_id
  （verify_featurepack_host R04-U4b 独立读回断言）。旧本地条目继续
  携带 annotation_id，由边车与导出承载（导出「已导出 N 条」只计本地）。
- 操作身份（共享面）：operation_id 每意图分配
  （`rdr.<book_id>.<create|edit>.c<seq>-<now_ms>`，跨重启唯一——纯计数
  器随页面重载归零会与已 committed 同号 op 冲突，T-08 实测修正），
  attempt_id 每次新；同意图重试复用同 op（服务端意图重放幂等）。
- 传输/冲突分类（共享面，T-08 冻结）：响应缺失或 err_code 为空（框架
  500——Notes 不可达）→ 传输臂（保检查点同 op 重试，不要求 Rebase）；
  具名业务错误原样诚实投影（revision_conflict → 冲突横幅 + Rebase）。
- 回访面：共享条目回访走 notes-featurepack-host 的 verify 环
  （`/api/library/locator/verify`），与本规范本地注释的 verify-ann 环
  相互独立、互不混用。

## 样式、检索 v2、三格式导出与本应用回导（READER-011 SD-02，work 沉淀 2026-11-27）

状态：proposed（work T-02/T-04 本地部分与 T-03/T-04 共享腿均已交付；永久门两 profile 通过，
vm 轨引擎面界面腿为平台边界具名 SKIP）。完整合同见
[notebook-and-interoperability](notebook-and-interoperability.md)，本节只列对上文既有规则的增量：

- 记录新增可选 `style = {"kind": highlight|underline|squiggly, "color": 预设名|#rrggbb}`；
  五预设 red/yellow/green/blue/violet（Readest v0.12.16 同值），自定义色小写归一。
  无样式记录字节形态不变；`bookmark` 不带样式。
- 文件版本按**整份记录**推导：`3` = 含任一样式记录（旧客户端具名拒绝），`2` = 含任一
  v2 锚，`1` = 全无；创建/更新/删除三个写分支同律——末枚样式记录删除后回落 2/1，
  末枚锚删除后回落 1。`jsonx.valid_annotations` 接受 1|2|3 并校验样式对象（封闭键集、
  枚举、色值）。
- 「update 只允许 kind/comment/tags」扩展为 **kind/comment/tags/style**；锚字段
  （chapter/para/quote/occurrence/created_at/locator）与 `annotation_id` 仍不可变。
  新写端点 `POST /api/library/annotations-styled`；`/annotations`、`/annotations-v2` 不变。
- 检索 v2 `POST /api/library/search-v2`：大小写折叠/整词/章域/逐命中/分页；上文
  「全文搜索」一节描述的旧端点语义不变。整词口径：两侧为边界符（空白/ASCII 标点/
  中日韩标点），CJK 不分词。
- 导出 v2 `POST /api/library/export-v2`：md（既有形态 + 跨段逐行引用 + 样式行）、
  txt、json（`reader-annotations-export` v1）。上文「Markdown 导出」的旧端点不变。
- 回导 `POST /api/library/import-annotations[-file]`：保留 `annotation_id`；任何伪造
  整笔拒绝零写入；同 ID 全等 = 重复，不同 = 冲突（skip/replace）。仅旧本地标注域。
- 性能（READER-11 实测修正）：带锚写入慢的真因是锚核验逐章重扫 + 链接表缓存从不命中，
  不是写入也不是存储格式（标注边车写入 0.03–0.19s）。修正后锚核验 0.07s、带锚新建
  0.09s。回导耗时随之为每条一次章内核验；浮条一键创建约 3.4s，余下是引擎侧位次计算。
  整书检索首查（章文本首次装载）与长章读取仍是既有的冷读成本。

## PDF 来源、共享笔记与页书签（READER-012 r2 · SD-03）

本节对应 AC-03、AC-05。Reader 默认支持 PDF。服务未配置 Notes 时仍可阅读、搜索、保存页进度与书签，打开书籍不会自动请求未授权的 Notes 列表。
定位结构和原件复算规则见 [PDF 阅读规范](pdf-reading.md)。旧段落锚、EPUB CFI、
本地 `annotation_id` 及其导出路径保持原义，不把旧记录自动转换成共享笔记。

### 来源与回访

- 阅读器将单页选区提交到 `/api/reader/pdf/range` 的 `resolve` 操作。Reader 用
  受管原件复算页内 UTF-8 范围、逐字摘录、前后文、重复出现序、页面旋转与字形位置。
  跨页选择、纯图像页、无法核对的字形或原件不符都不能生成文本批注。
- [`fp_note_capture`](../../../src/back/api.at) 从书目取得标题、作者和摘要，
  使用 `pdf_source_ok` 再次核验定位值、摘录及页号。PDF 只能使用 `pdf_text`，
  其他格式不得携带该类型。服务协议沿用 `notes.fpack/1`。
- 来源含 `book_id=book:<uuid>`、`source_hash`、`title`、`author`、`quote`、
  `chapter` 和 `locator`。其中 `chapter=page_index+1` 是物理页号。
  显示标签不参与寻址。`locator.kind=pdf_text`、`locator.v=1`，
  `locator.value` 是带 `version=1`、提取器版本和几何坐标的完整 JSON 字符串。
- 从“本书笔记”按 `note_id` 读取最新修订。回访时检查书目、摘要、定位类型与版本，
  向 Reader 提交 `verify`，再在当前文本层重建并高亮同一范围。缩放、换页或重开后
  应以原文核对结果为准。命中相同句子的其他位置视为定位错误。

新选择使用临时预览。关闭或放弃编辑后撤去预览，保留已存范围。可见页按
共享标识分别复核、重建高亮。同一页的两处相同引文可以各自标注。迟到的页面
结果不得覆盖当前页。未能连接 Notes 时仍可翻页，打开笔记面板后提示服务状态。

### 正文、草稿与重试

Notes 管理共享正文、`note_id`、`revision`、授权和操作回执。Reader 管理文档来源和
当前选区的显示。共享正文不复制进本地注释文件或页进度文件。
页书签仅在 Reader 的 `pdf_page.bookmarks` 中增删，扫描页同样可用，无需创建 Notes 条目。

[PDF 编辑器](../../../src/assets/engine-assets/pdf-host.js)每次创建或编辑意图分配一个
`operation_id`，发送时生成独立的 `attempt_id`。修改和移至回收站前核对来源与修订，
请求携带 `expected_revision`。遇到并发修改时提示冲突，保留可复制的输入。
关闭编辑器时保存已修改的草稿。保存遭遇版本冲突时，原始快照保持不变，用户仍可在关闭后取回本次输入。发送前先写入 `saving` 检查点。
草稿正文存入 Reader 的 `/api/fp/draft/` 接口管理的槽位，键以
`fpdraft|local|reader|pdf:<book_id>|` 开头。浏览器本地存储只登记键和存在标记。
未确认的请求重试前按同一操作标识查询回执，已提交则清理检查点，未确认则按原意图重试。
强制结束窗口前尚未写入检查点的输入不在此恢复承诺内。

### 共享 JSON 往返

沿用 [READER-011 互操作规范](notebook-and-interoperability.md)。
`POST /api/library/export-v2` 的 `format=json` 记录 `shared_notes_status`，
获取成功时在 `shared_notes` 中保存共享标识和序列化的来源。Markdown 与 TXT
导出仍处理本地标注。PDF 阅读器在“本书笔记”中提供“导出与回导”。导出成功后显示条数和本地文件路径。回导允许选择跳过或替换冲突。替换前须确认，随后显示逐条回执。
同一路径和冲突策略的中断重试保留相同的操作标识。

导出文件继续使用八位 UUID 片段，取随机尾段。写前发现路径已存在则返回错误。
连续导出不能覆盖先前的文件。新文件未通过读回校验时，仅清除本次未通过的出件。

`POST /api/library/import-shared` 和 `/api/library/import-shared-file` 进入
[`sh_import`](../../../src/back/sharedio.at)，校验目标书和每条共享来源，
对 PDF 核验书名、作者、外层版本、原件摘要、页号、定位值及逐字摘录。
已有笔记还要用 `note_id` 核对 Notes 返回的来源。即使另一处有完全相同的原文且位置有效，
`replace` 也不能把已有条目移到新位置。
载荷上限为 8 MiB、200 条。无效条目不写入，其他合格条目可继续提交给 Notes，
结果按逐条回执汇总。冲突策略为 `skip` 或 `replace`，回收站条目返回 `trashed`。
不得用本地标注回导绕过 Notes 的身份、权限或修订规则。

## READER-016 SD-03 新格式来源、局部锚与回导验证（旧文件可读）

- 仍沿用 `reader-locator` `version:1`（`schema:"reader-locator"`）与 JSON 词法门 `jsonx.valid_ann_locator` / `valid_locator_document`，新增三种 `kind`（不把引擎生成的非 EPUB 位置伪装成 `epubcfi(...)`）：
  - `fmt_text`（MOBI/AZW/AZW3/FB2/FBZ/HTML/HTM/MHTML/MHT 文本）：含 `resource.spine_index`（1 基章号）、`resource.href`（服务端 `sec-N` 资源 ID）、`range.start.cfi` 恒为空串、`quote`（服务端章正文逐字非空子串）、`context.before/after`（服务端从章正文重算，不信引擎自报）、`occurrence{scope:"book",index}`、`created_at` 及必填顶层 `format` 与 `parser_version`（当前 `reader016-fmt-1`）。
  - `page_image`（漫画页书签/页内点）：`resource.spine_index = page_index+1`、`resource.href = "page-<page_index>"`、顶层整数 `page_index`（0 基）与归一化十进制字符串 `nx`/`ny`（`"0"`、`"1"` 或 `"0.<digits>"`），`quote` 为空串，`occurrence` 固定 `{scope:"resource",index:1}`。
  - `audio_point`（音轨偏移点）：`track_sha256`（64 位小写 hex）与非负整数 `start_ms`，`resource.spine_index=1`、`resource.href="audio"`，`occurrence` 同上。
- 录入环：`reader_locator_select` 对非 EPUB 重排/网页格式放行并沿用会话/书/源版本/章域/quote 长度/逐字出现核验与 seq 单调提案门；`loc` 由服务端 `fmt_text_locator` 装配，`cfi` 忽略不写库。批注创建（含 `annotations-styled` 与 `annotations-v2`）经 `locator_verify_str` 与 `locator_cross_err`（quote 与 `spine_index == chapter_number` 同一性）；纯图像漫画仅允许带 `locator_json` 的 `bookmark`，其他 kind 拒绝 `capability_denied`。
- 回访环 `locator_verify_str` → `locator_verify_core`：新 kind 走 `locator_emit` canonical 重建；`fmt_text` 额外核对 `source_hash`、`format` 与当前投影 `parser_version`（`parser_version` 不一致返回 `needs_relocate: parser_version mismatch`，不静默跳第一处），章正文由受管原件现取并复用原句/前后文/occurrence 验证；`page_image` 核对页号/资源 href/原件摘要与归一化范围；`audio_point` 核对本地配对中该轨道摘要与毫秒偏移范围。`locator_verify_str` 只对 `epub_range` 追加 `cfi_deep_err`，绝不把非 EPUB 锚送进 EPUB CFI 解析器。
- 导出与回导：`exportv2` 与 `importann` 经同一 `locator_emit`/`locator_verify_str`；Markdown 导出读到 `range.start.cfi` 为空串安全输出。JSON 回导到不同书或源摘要已变的书按原件复核拒绝（整条或具名原因，不错绑他书）；跨 `parser_version` 变更不冒称旧 CFI。旧 EPUB/TXT/MD/PDF/AutoDown 锚格式与读取路径不变，冷升级后原 locator 与 PDF 页状态/AutoDown 卡片锚均可复核。
- Notes 共享边界（§10 协商结论）：新格式本地批注与 JSON 回导闭环完整；向 Notes 写入新类型共享来源前须具备类型协商与授权支持，未获支持时保持本地草稿并具名说明（不伪称共享成功、不阻塞本地读写）。


## READER-018 SD-03 独立摘录、确认清除与批注筛选（部分交付）

- 批注 kind 增 `excerpt`（`annotations.kind_ok` 与 `jsonx.valid_annotations` 放行）：与 highlight/comment 同走 v1 段锚或 v2 locator 的逐字校验；样式对象仍 `{kind:highlight|underline|squiggly,color:五个预设色名或 #rrggbb}`，bookmark 仍不得带样式。
- `POST /api/library/annotations-clear {book_id, confirm:0|1}`：
  - confirm=0 返回 `{ok,confirm_required:true,would_clear,kept,count,cleared:0}` **零写入**；
  - confirm=1 仅删 highlight/comment，保留 bookmark 与 excerpt；逐条 `record_emit` 重排后用 `rebuild_and_write` 提升版本；共享 Notes 不在本地文件、始终不触碰；
  - 已实测 reject/restore/count/ids 不变：清除前后 bookmark/excerpt 的 annotation_id 保留，重开不复活。
- reading_page 注释抽屉：kind 按钮新增「摘录」；筛选按钮循环 `类型：all|highlight|comment|bookmark|excerpt` 与 `颜色：all|red|yellow|green|blue|violet`（`ann_pass` 过滤渲染）；`上一条/下一条` 调用 `AnnPrevNext` 跳转到下一条的 chapter/para；「清除批注」弹确认：文案 `清除本书 N 条本地批注？书签、摘录与共享笔记不受影响。`，取消不改动，确认后显示 `已清除 N 条批注（书签、摘录保留）` 并重新读取 anns/paragraphs。
- `annotation_exchange.at` 的标题/摘录转换属 SD-04；此处不重述。

## READER-018 终版增量（2026-12-25）

- **单事务范围替换**（`POST /api/library/annotations-replace-range`）：单次 `write_with_backup` 原子完成“校验新范围（支持跨章、跨段移动）→ 分配新 ID → 撤下旧 ID”，失败零写入旧锚保留；支持 `operation_id` 幂等防重与 `opacity`（0.1..=1.0）校验。阅读页 `.AnnReplaceRange` 已改用该事务端点。
- **工具栏顺序与透明度持久化**（`GET/POST /api/library/annotation-toolbar`）：持久化 `<data>/annotation-toolbar.json` v1（白名单动作 `copy|highlight|underline|squiggly|excerpt|note|jade`、去重拒绝未知动作、`opacity` 0.1..=1.0）。
- **同文高亮投影**（`GET /api/library/annotations-project?book_id=&chapter=`）：为带 `global_text` 标签的标注在本章内纯视图投影所有同文命中，零写入、不伪造额外持久化锚。
- **多段复制保留换行**：`engine-adapter.js` 选区复制以 `'\n'` 连接跨段文本，写入剪贴板保持换行。
- **上一条/下一条实点回访**：已入永久门 `V-04b`。

**已知边界（Plan §10）**：手写笔迹重排锚（`inkAnchoring`）与校对正则替换（`proofread`）保留为后续独立计划项，不计入普通标注验收。
