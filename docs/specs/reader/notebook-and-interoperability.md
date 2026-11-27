# reader/notebook-and-interoperability — 精确标注、笔记本与本地互操作（READER-011 SD-01）

状态：proposed · 2026-11-27（READER-011 work T-02/T-04 本地部分沉淀；T-03 笔记本与
T-04 共享腿未交付——见「未交付与前置」）。范围：旧本地标注域的样式、检索 v2、
三格式导出与本应用 JSON 回导；共享笔记域只声明归属与前置，不声明已交付。

## 范围与归属（双轨所有权）

| 数据/操作 | 旧本地标注 / 纯书签 | 共享笔记（note_id） |
|---|---|---|
| 正文、修订、保存回执 | 逐书边车 `annotations/<book_id>.json` 的 `comment` | 只经 Notes 服务（Reader 不建第二份权威正文） |
| 定位、样式、书目 | Reader（v1/v2 锚 + 样式） | Reader（待新增 `annotation_id → note_id` 映射；当前无持久映射） |
| 编辑/删除/导出/回导 | 本文合同 | 经 Notes 合同（删除作用域等未冻结） |
| 检索 | 本文检索 v2 | 需 Notes 查询能力（v0 无） |

边车仍是逐书 JSON、单写入者、`write_with_backup` 尽力协议（不冒充断电原子性）。
记录 `annotation_id` 服务端分配或回导保留，创建后不变；范围（锚）不可变——
换范围 = 删除 + 新建；编辑评论/标签/样式不改 `locator` 与 `annotation_id`。

## 样式与版本（SD-02 同源）

记录级可选对象 `style = {"kind": "highlight"|"underline"|"squiggly", "color": <名|#rrggbb>}`。

- 五预设色（Readest v0.12.16 同名同值）：red `#f87171`、yellow `#facc15`、
  green `#4ade80`、blue `#60a5fa`、violet `#a78bfa`；自定义色 `#rrggbb`，
  大写归一为小写后接受。
- 无样式 = 不带对象（旧 v1/v2 记录字节形态不变）；`bookmark` 不携带样式。
- 文件版本：含任一样式记录 → `version: 3`（旧客户端具名拒绝，不静默丢样式）；
  末枚样式记录删除后回落 2/1。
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
  "exported_at":N,"book":{book_id,source_hash,title,author},"annotations":[canonical 记录]}`。

旧端点 `/api/library/export`（Markdown）不变。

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

## 引擎 overlay（SD-03 同源）

库内 v2 锚标注以 `ann:<annotation_id>` 为键登记 overlay，经既有 `annotate`/`unannotate`
命令队列驱动；`annotate` 载荷携带 `style`（`""` = highlight）与 `color`。保存、删除、
冷启动（服务端会话建立之后）重放；已删条目按原 CFI `unannotate`，重启不复活。
TXT/MD 面板无行内 span 能力，整段底色不冒充范围样式（具名平台缺口 N-002-A-1 仍在）。

## 双轨 UI（SD-04 同源）

- 注释对话框：三式按钮（高亮底色/下划线/波浪线）+ 五预设色 + 自定义 `#rrggbb`。
- 选区浮条（EPUB 引擎面）：选区回传成功后浮现于选区上方——复制、三式、五预设色；
  点样式即以当前提案经正式写端点创建标注并立即落墨；点击浮条以外即收起，同一选区
  不自动重现。无自定义色入口（在对话框里改）、无 Readest 的搜索/词典/翻译/朗读动作。
- 注释抽屉：卡片显示样式标签；导出格式 MD/TXT/JSON；回导入入口（路径 +
  「导入（冲突跳过）」「导入（冲突覆盖）」两个明确选择；拒绝原因显示在抽屉）。
- 检索抽屉：`Aa 区分大小写`、`整词`、章域（起/止）、「下一页」、扫描上限截短提示。
- vm 轨（原生窗口 + WebView2 doc-surface）引擎 UI 腿**尚未接入**永久门——
  当前证据仅 vue 轨。

## 故障语义

坏样式/未知版本/非法色值的边车：读面具名拒绝、文件原样保留、界面不绘制任何 overlay；
还原后读回与重绘恢复。回导被拒时文件 hash 不变、计数不变。

## 未交付与前置（不计完成）

- 笔记本（复用 Notes 共享编辑器的本书视图、Markdown 预览、标签、自动保存）、
  跨书笔记检索、保留 `note_id` 的回导、共享笔记删除作用域、N-02/N-05：
  依赖 Notes FeaturePack 扩展（v0 无跨书查询、标签读写、Markdown 预览、
  保留 note_id 的导入、凭据门控删除）——见计划 READER-011 §10。
- 性能：带锚写入慢已定位并修正（锚核验改章内 + 链接表缓存命中修正，见
  [epub-engine-reading](epub-engine-reading.md)）；整书检索首查的章文本冷读仍是既有成本。
- 锚核验口径（用户裁定 2026-11-27）：book 作用域出现位次由引擎算出、后端不复核全书，
  只在所在章内核验原文与前后文。创建路径的前后文窗口缺陷已修（第一次出现的前文曾恒空），
  新标注存正确前后文；修正前创建的第一次出现记录是旧形态，核验显式兼容。

## 永久验证入口

- `python tests/product/verify_notebook_interop.py --profile vue|vm --auto-bin <auto> --out-dir <隔离>`
  ——N-01（范围样式与身份）、N-03（检索与筛选）、N-04（导出回导及拒绝）vue 轨已接入；
  N-02/N-05 与全部 vm 轨腿具名 not_run（依赖未满足/未接入，非零退出）。
- `python tests/product/verify_annotation_editor.py --auto-bin <auto> --out-dir <隔离>`
  ——注释投影（含 CFI/样式字段）13 例。
- `python tests/annotations/verify_local.py --profile vue|vm`——v1/v2 兼容与旧端点回归。
