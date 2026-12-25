# Spec：auto-reader 真实导入、书库存储与位置恢复（READER-001 实现态）

状态：implemented（READER-001 T-00~T-04 交付；Phase 2 修复 T-05~T-10
2026-10-05 交付（SD-02~05）；Phase 3 修复 T-11~T-16 2026-10-06 交付
（SD-06~10）；Phase 4 修复 T-17~T-21 2026-10-06 交付（SD-11~15，本版；
T-22 终审 pass，F-12 混排视口恢复与 10MiB 成功导入两项显式未验收））；
权威来源为本文件 + 代码与测试证据。变更须经计划复审。

下述 TXT、Markdown 与 EPUB 规则保留。PDF 的受管导入、页索引与状态文件见本文
READER-012 SD-02和 [PDF 阅读规范](pdf-reading.md)。

AutoDown 书包、单章导入、修订身份及目录规则见 [READER-014 阅读规格](autodown-reading.md)。

## 1. 模块与职责

| 模块 | 职责 | 边界 |
|---|---|---|
| src/back/pathx.at | 纯 .at 路径拼装/解析、JSON 转义、逐级建目录 | 只用双轨已映射 native；多字节安全（replace 链/find+substr 渐进切片，禁逐字节走查） |
| src/back/hashx.at | 内容指纹 ph1（source_hash） | 纯 .at；for-in 码点折叠（char_at 索引 VM 轨仅首字符有效，禁用）；非密码学 |
| src/back/importers.at | TXT/Markdown 章节切分（JSON 字符串面 + 内部 ChapterData） | 不改原文；EPUB 属 READER-003 |
| src/back/library.at | 书库存储、导入事务、去重、可恢复移除、阅读状态 | 无进程内缓存；JSON 字符串表面；单写入者/数据目录 |
| src/back/api.at + db.at | /api/library/* 端点（thin 体，db 委托） | 端点类型住 api.at；JSON 字符串返回 |
| src/front/book_store.at + pages/* | 合并书架（真实/Demo 徽标）、导入对话框、按段阅读、Locator 保存/恢复 | 前端不导入 back 模块；HTTP JSON 面 |

## 2. 数据布局（数据目录）

`AUTO_READER_DATA` env → `USERPROFILE/.autoreader` → `./.autoreader-data`。

```
library.json          {"version":1,"books":[BookRecord...]}（索引）
library.json.bak      上一次提交前的索引备份（写入读回校验；AC-05）
library.json.tmp      暂存物（提交前写并读回校验；与最终提交内容一致）
removed.jsonl         移除登记（JSONL；restore 后行剔除，清理经读回校验）
reading/<book_id>.json        ReadingState（覆写前 .bak，备份读回校验）
books/<hash 目录>/original.<ext>      受管副本主槽位（内容寻址）
books/<hash 目录>/d<N>/original.<ext> 隔离槽位（d1..d64，碰撞/损坏时分配）
```

BookRecord（library.json 内）：`book_id(uuid) source_hash(ph1) title author
format(txt|md) original_path managed_path size chapter_count import_version(=1)
created_at(epoch 秒整数，见 §6)`。字段以 record_json 实际输出为准。
**整数元数据协议（F-15 修正，SD-13）**：size/chapter_count/import_version/
created_at 必须为整数字面量（小数/指数如 1.5/1e2 拒绝）——jsonx.valid_index
在备份、资产与索引任何改写前统一校验（所有读改入口共享），错误形态拒绝时
索引与已有资产逐字保留；合法整数记录与空数组正常导入。

写协议（所有持久化写共用，F-06 落地）：运行时**无 rename/delete 原语**
（T-00 映射集），协议为「已验证的暂存-提交-恢复」尽力保证，**不冒充断电级
原子性**——`verified_write` 写后必读回逐字比较（write_text 对目录等失败
形态会静默返回 rc=0，t05 探针实测）；目标已存在时先写 .bak 并读回校验
（备份失败/现内容为空/目标被目录占位一律中止，目标零触碰），.tmp 暂存读回
通过后才提交正式文件，提交读回不符时尽力从 .bak 还原。

## 3. 导入事务（POST /api/library/import）

1. 校验：路径非空 → 存在 → 非目录 → size>0（空文件拒绝）。
2. 解码门（双轨）：`File.read_text_range` 头部 64KB envelope `total==-1`
   → decode_error；全文 `read_text` 长度 ≠ file_size → decode_error
   （非法 UTF-8 双轨均使 read_text 回 ""）。
3. 指纹（候选索引，F-02 修正）：`ph1:<size>:<fold>`（逐行：行字节长+
   前 64 字符码点，模 1e9+7；外拼 size）。ph1 同值**只作候选**——对每个
   同指纹记录读其受管副本与本次全文**逐字比较**：相等才判 duplicate
   （existing_id 指向已有书目）；不等即碰撞，不误判重；副本缺失（记录在
   文件失）无法证实同文，同样不判重。`force=true` 创建独立档案。
4. 受管资产槽位（F-02/F-03 修正）：候选顺序 = 主槽 `books/<hash 目录>/
   original.<ext>` → `d1` → … → `d64`；首个「不存在」或「内容与本次全文
   逐字相等」的槽位命中（相等即复用，中断幂等语义，无重写）。内容不符的
   资产永不复用（碰撞不串文、损坏不误用）；新分配槽位写入后**读回校验**
   （F-03：新写入读回与源一致才允许建索引记录）。
5. 章节计数：importers.parse_book_json（txt 规则：第X章/节/回 ≤60B、
   Chapter N ≤60B、序章/楔子/引子/尾声 ≤20B；md 规则：`# `/`## ` 开新章，
   ### 留正文；章头前内容成"开篇"章；无章头 → 单章以文件主名为题）。
6. 索引追加 + 经写协议落盘；失败不落索引（无进程内状态）。

错误码：`ok | duplicate | invalid_path | is_dir | empty_file |
decode_error | io_error`。编码错误不给假成功；备份失败/索引写入失败时
索引保持原状（写协议中止，见 §2）。

索引加载语义（F-06 修正）：**缺文件**才初始化为空表；存在但为空（0 字节）、
解析失败（畸形/截断）、`version` ≠ 1（含 v0 旧形）、缺 books 或记录缺
字段——一律 refuse-to-load（books_json 返回 ""，调用方以 io_error 或
显式错误拒绝，消息含「人工迁移」），**保留原件逐字不变**，不静默清空、
不自动改写、不把损坏索引当新库覆盖（t06 规格实测）。迁移为人工动作；
library.json.bak 供回退。

## 4. 端点（JSON 字符串返回——双层编码，前端二次解析）

| 方法+路径 | 语义 |
|---|---|
| GET /api/library/books | 书目索引全文（`{"version":1,"books":[...]}`） |
| POST /api/library/import | 导入（body {path, author?, force?} → ImportOutcome JSON） |
| GET /api/library/books/:id | 单条记录；未找到返回 `""`（哨兵） |
| DELETE /api/library/books/:id | 可恢复移除：索引剔除 + removed.jsonl 登记；受管副本与用户原文件不动 |
| POST /api/library/books/:id/restore | 从 removed.jsonl 恢复 |
| GET /api/library/books/:id/toc | `[{"number":n,"title":t}]`（受管副本按需重切） |
| GET /api/library/chapter?book_id=&number= | 单章 JSON；缺失返回 title=内容缺失/章节不存在占位 |
| GET /api/library/progress?book_id= | ReadingState；无记录 `""` |
| POST /api/library/progress | 写状态（body {book_id, payload, para_text}；payload 为状态 JSON 字符串经 jsonx.valid_state 词法门，para_text 为顶层内容锚点字段经 §5 核对；拒绝全族以 `{"ok":false,"message"}` 返回，与成功响应同构） |

错误消息历史形态（纯字符串）仅剩端点加载层；`/api/library/progress` 写
端点自 Phase 2 起统一 `{"ok":bool,"message"}`（框架绑定缺参为 HTTP 400
`{"error":...}` 形态）。写端点用 POST（VM HTTP 层 PUT+str 返回丢响应体，
T-02 实测）。**直连客户端请求体必须 ASCII 安全（\u 转义）**——VM HTTP
层把原始多字节请求体按非 UTF-8 解码（§6；浏览器经 vite 代理不受影响）。

## 5. Locator v1 与 ReadingState（Phase 3 内容锚点语义）

```json
{"book_id":"<uuid>","chapter_number":N,"paragraph_index":M,
 "para_hash":"sig1:<长度>:<行数>","para_text":"<段文本逐字全文>",
 "quote_prefix":"<可选≤64>","font_size":"medium|small|large",
 "line_height":"comfy|compact","updated_at":0}
```

- 段落 = 正文按 `\n` 切分去空行后的行序（idx = 原文行号）；
  `paragraph_index = -1` 表示章级书签（无内容锚点）。
- **内容锚点（F-08/F-10 修正，SD-06/SD-07）**：`para_text` 存段文本
  **逐字全文**，作为内容证明——**任何长度/行数签名（sig1 等）都不构成
  内容证明**（等长替换必碰撞，实测复现；r3 文本的「字节/字符双口径
  跨轨可用」表述自本版废止）。锚点核对 = 字符串相等（跨轨安全的唯一
  比较形态）；para_hash 仅作格式兼容位随 payload 发送，不参与内容判定。
- **写侧词法门**（put_reading_json + jsonx，F-09 修正）：payload 经
  `jsonx.valid_state` 词法校验——真实结构、已知键类型精确（整数键必须
  整数字面量：数字串/浮点/null/bool 拒绝）、已知键重复拒绝（含转义
  归一后重复）、合法空白与转义属性名兼容、尾随逗号拒绝；payload 内夹带
  para_text 拒绝（内容锚点由顶层 body 字段承载）。语义校验：book_id
  严格相等（藏无关字段无效）、chapter ∈ [1, 记录章节数]、paragraph ∈
  {-1} ∪ {指向本章非空行且 para_text 与该行逐字相等}、font/line 枚举、
  quote_prefix ≤64。任一拒绝不落盘、不触碰上一有效状态。
- **存储形态**：后端拥有文件形态——校验通过后构建规范 JSON（已知字段 +
  注入的 para_text；段级定位注入、章级书签不注入），经备份/暂存/提交
  协议（§2）落盘。
- **读侧容错**：状态文件存在但为空/解析失败 → 读回 ""（不冒充有效状态），
  损坏文件原样保留供诊断。
- **读侧入场门**（get_reading_json，F-14 修正，SD-12）：读状态即校验——
  jsonx.valid_state 词法（类型/重复键/结构）→ book_id 与请求 book_id
  **严格相等** → 必需字段（chapter_number/paragraph_index/font_size/
  line_height/updated_at）在位且枚举合法 → 否则返回 "" 且原件逐字保留
  （错书态/缺字段态/数字串态不冒充有效状态）。前端恢复另守身份（存储态
  book_id ≠ 路由即弃用）。**缺失判别用属性存在性**（`x != nil` 编译为
  宽松 `!= null`，覆盖 Vue undefined；F-13 修正，SD-11）——禁止把字符串
  "undefined"/"null" 归一为哨兵：合法正文含这些字面量时保存与恢复逐字
  成立（旧 sig1 缺锚点态仍诚实提示）。
- **恢复语义**（reading.at，F-05/F-08 修正）：章节号一律以路由为准（显式
  /chapter/N 入口不被旧状态覆盖）；恢复须「保存章节 == 打开章节 + 段在场
  + 存储态 para_text 与当前段落逐字相等」齐备才标记「已恢复」；**缺内容
  锚点（旧 sig1 态）/内容失配/段失位**分别给诚实提示，不标记、不假恢复。
  保存须响应含 `"ok":true` 才显示成功，失败给可重试提示。
- **恢复滚动（F-12，r8 落地 / r9 双轨出证；SD-09/SD-14 的「占比估算 v1」自本版废止）**：
  正文列为 scroll-pane；reading_page 每个段落带**稳定子 key**（`p<行号>`，
  PLAN-781 `scroll-anchor` DSL，Vue/VM 双轨同源）；恢复路径在「保存章节 ==
  打开章节 + 段在场 + para_text 逐字相等」齐备后，把目标段以
  **`scroll_to_child`（元素级 intent）** 入队，滚动由产品自行完成——不再
  使用「累计字符占比 × 可滚动跨度」估算（混排构型下占比≠排版高度，实测
  目标落 pane 外）。**验收 oracle = 目标段 rect 与 `[data-scroll-pane]` 的
  正面积交集（V-20）**：Vue 轨 = Playwright `tests/real-book.spec.ts` T-R10
  （已由 fixme 转正）；VM 轨 = 原生驱动 `tests/review/reader001_r8_native_vm_restore.py`
  的 `autoui_visibility`（¶50 正面积可见）+ pane offset>2000（深位）+ ¶100
  尾部反差。框架原语 owner=auto-lang PLAN-781（已归档），app 不越权改核心。
- 设计文档（design/01-product-design.md §3）的 Locator v1 exact_quote/
  text_offset 字段由 para_text + paragraph_index 承接，升级不改变存储
  键名（import_version 可扩展）。
- settings（font_size/line_height）随状态持久化；前端排版偏好先读状态、
  退回 storage。

## 6. 已登记能力边界（不伪装）

- **身份算法**：TXT/MD 保留 ph1；EPUB 采用完整 SHA-256。PLAN-956 已补齐
  hash.file_sha256 的 Rust 映射，不再以框架缺少 SHA-256 解释 ph1 的选择。
  ph1 为**候选索引**，前 64 字符采样折叠存在**确定性碰撞**（等长、每行前
  64 字符相同而行尾不同的文件必同值——非小概率事件，Phase 2 实测复现）；
  去重与资产复用一律经完整逐字内容核对（§3），碰撞内容隔离到独立槽位，
  不串文、不误判重。
- **10MiB 长文导入（原阻断项；r8 关闭、r9 复验）**：PLAN-781 交付宿主可信
  预算配置——`AUTO_HTTP_STEP_BUDGET`（可配至 4e9，`run_fresh_server.sh` 注入
  1e9）与 `AUTO_HTTP_REQUEST_TIMEOUT_MS`（300000）。**成功导入为已验收门**：
  10MiB / 2001 章 t04 **19 PASS / 0 FAIL**（章数对账 + 首/中/末章逐字前缀）+
  deep 全章 oracle（`tests/spec/t26_deep_10mib_verify.py`，EXIT=0，重启前后
  两轮逐字 + 受管副本 SHA256==原件）。默认 10M 指令预算下的**显式拒绝**仍是
  负例保护（错误保护 ≠ 成功门）。
- **handler 合成是「整 handler 编译期门」（N-r8-2，r9 定案）**：VM 轨 handler
  内对 `let` 变量重赋值（身份守卫 `pr = null` 即实例）会使**整个 handler**
  编译失败；框架把未产出 prolog 的导出按 Plan 423 P5 判毒丢弃（**判定正确**，
  否则运行期从指令中间进入栈失衡）。框架侧原缺陷是**失败静默**（合成失败只进
  未接线的 `log::warn`）；auto-lang PLAN-886 后恒出 stderr：`[SYNTH-FAIL]
  handler synthesis failed: <原因>` 与 `[CODEGEN] dropping poisoned export
  '<name>': entry <addr> is not FN_PROLOG (byte, code_len, ±4 窗口)`。
  **app 纪律**：handler 内可变绑定一律 `var`；「页面挂载但 Init 不执行/内容空」
  先看 stderr 的 `[SYNTH-FAIL]`。早期"模块名 `reading` 触发 outlet"结论已撤销
  （污染期误读）。
- **N-r8-2b（Vue codegen int 降档，维持）**：文件级 fn 形参不进 int 证明集，
  `/` 裸发射且 `as int` 退化为 `Number()` 不截断 → 后端 int 参数严格拒 float
  （进度 PUT 400）。app 侧用除法自由环（`pct_of` / `pct_bookshelf` /
  `pct_detail`）规避；跨仓 codegen 债。
- **N-r8-1 / N-r8-3（预存，非本仓门）**：①VM 轨导入对话框 store→`Http.post`
  裸记录体缺参（400 `missing param path`，Vue 轨同路径正常）——验收驱动改走
  library HTTP（与 UI 点段/导入传输等价）；②`autoui_action` press 派发的
  handler 内 `router.push` 为 no-op（书卡为 col onclick、MCP 无 col 点击原语）
  ——原生导航经 `AUTOUI_TEST_FIXTURES=1` 的 fixture trigger 承担（仅导航、
  不注入恢复行为）。
- **默认 Vue + Rust 后端**：PLAN-956 补齐动态 JSON、类型谓词、UUID、
  字节窗口与 ZIP/hash 等能力；pac.at 声明 `api: "rust"`，`auto run` 使用
  真实 Rust API。显式 VM 对拍使用 `auto run --server=vm`；原生 VM 前端
  使用 `auto run -r vm --server=vm --no-merge`，不依赖 merged 模式。
- **VM HTTP 请求体多字节损坏**：写端点请求体必须 ASCII 安全（\u 转义，
  标准 JSON；读回 json.parse 正常还原）。响应体正常 UTF-8。
- **VM HTTP 空响应竞态 + vite 进程树稳定性**（Phase 2 新登记）：响应体
  偶发丢失（服务端日志 200 有时延、客户端空体）；keep-alive 复用下更
  频密，浏览器全流程负载后观测过 `pnpm run dev` 退出带崩整个 `auto run`
  （code -1）。测试纪律 = 每请求新连接（spawnSync curl）+ 空响应重试 +
  每套件全新服务器。跨仓候选。
- **VM 测试装置对含 `use` 的模块编译失败且 CLI 退出 0**（Phase 2 新登记）：
  含 #[test] 的模块被迫零 `use` 或迁脚本规格；测试门必须「失败输出与
  退出码」同时成立。
- **document/window 等 DOM 透传仍为 Vue 轨单轨能力**（毒化实测维持）；
  但程序化滚动自 Phase 3 起有双轨路径——PLAN-656 scroll 控制器族
  （scroll_controller/scroll_to/scroll_by/scroll_state + onscroll，Vue=JS
  helper、VM=native+renderer intent），泛用列可用；缺的是**元素级定位**
  intent（无 child-anchor）——恢复滚动现以「占比估算定位 v1」实现（§5）。
- **MSYS 环境变量路径转换按进程不一**（Phase 3 登记）：MSYS 启动的
  auto.exe 会把 POSIX 形态 env 路径转为 Windows 形态，node/python 不会
  ——跨进程测试的数据目录定位须按进程分别核对（r4 复审 N-1）。
- **Vue 轨缺失字段拼接得 "undefined" 字符串**（Phase 3 登记）：`"" +
  obj.missing` 在 Vue 为字符串 "undefined"、在 VM 为 raise——跨轨守卫须
  双形态归一（reading.at 恢复路径已归一）。
- created_at/updated_at 为 epoch 秒整数；time 原语已接线，PLAN-956 对拍同时
  检查时钟字段类型，不能把恒零或错误类型当作跨轨时钟差异抹去。
- ph1 折叠只取每行前 64 字符码点（行长字节信息单独入折）。

## 7. 前端纪律（T-03 实测，违反即坏）

- widget 内局部 fn 不支持（parse error）——逻辑内联于 handler，纯计算
  下沉文件级 fn。
- 文件级 fn 的参数名禁与 widget model 变量同名（codegen 误加 `.value`
  → undefined）。
- f-string 插值内不放二元 `+`（被吞）；嵌套 if/else 配对不可靠（else 挂
  内层）——用独立正卫栅格。
- `json.from_value` 在 Vue 轨未映射（ReferenceError 被 catch 吞）；Http.post
  实参用裸映射字面量，且不得嵌套在 json.parse 实参位（codegen 静默失败）。
  store 层一律裸映射（AddBook/ImportBook/SetProgress 同款）。
- /api/library/* 响应双层编码：Http.get_json 后需再 json.parse。
- 路由为 hash 模式（`#/book/<uuid>/chapter/<n>`）；UI 测试导航须带 `#`。

## 8. 验证资产（r9 全量重跑；构建绑定见复审记录）

- 模块单测（`#[test]`，自包含零 use）：`auto test` → **6/6**。
- 脚本规格（VM 脚本轨；**失败输出与退出码同时判**，日志 %TEMP%/tNN-spec.log）：
  t01（34）/ t02（38）/ t03（26）/ t04（14）/ t05（23）/ t06（91=56+35 S13）/
  t07（67，章 meta 索引 parity）= **293 检查 0 FAIL**。
- 应用级 HTTP（全新隔离目录 + `auto run --server=vm`；直连请求体 ASCII 转义）：
  t01（39）/ t02（26）/ t04（**19 PASS/0 FAIL**，含 10MiB 成功门）= **84 检查**。
- 复审驱动（数据目录名须 `reader001-review-*`；每份配全新服务器）：
  `reader001_repro.py` → **8**；`reader001_r3_repro.py` → **12**；
  `reader001_r4_repro.py` → **8**；`reader001_r5_repro.py` → **5**；
  `reader001_r6_repro.py` → **24**；`reader001_r7_repro.py` → **14**
  （全部 pass 记录、0 fail；r7 为独立向量：信封/record 准入、fail-closed、
  i32 边界、重复恢复幂等）。
- UI（Playwright，每套件全新服务器；`PW_CHROMIUM` 可覆盖浏览器可执行）：
  `tests/real-book.spec.ts` → **11/11**（T-R10 混排视口恢复转正，V-20 正面积
  几何门）；`tests/smoke.spec.ts` → **10/10**。
- 原生 VM 轨（PLAN-781 通道，AutoUI MCP + fixture trigger 导航）：
  `tests/review/reader001_r8_native_vm_restore.py` → **16 记录 / 0 fails**
  （boot → 导入 → 保存 → 冷重启 → 导航 → ¶50 正面积可见 + pane 深位 + ¶100 反差）。
- 干净数据目录启动：`bash tests/spec/run_fresh_server.sh`。
- 运行时绑定（**READER-005 T-00/T-06 重绑定，现行权威**；r9 值只证明其
  冻结版本）：`auto` = `0.1.0+plan-890-verified-r7-t19-2-gbe740b6`，
  SHA256=`e7dd7df1be8f4d341a4f356e59dd887efe374245dacff92570e4c63c5246dcf8`；
  `auto-ui-tool` SHA256=`4d2198b8bceba015c9f46157691fac2380cce720d0a5914fdec03c1cb39db47d`
  （004 重建后未漂移）。工具发现序 = `AUTO_UI_TOOL_BIN` env → 已安装
  tool（协议核验）→ 开发解析；错误 tool 启动即具名失败 exit 1。
- 独立启动（005 R-01 实测）：`auto run --server=vm`（Vue+VM）与
  `auto run -r vm --server=vm`（VM 全轨分离）双 profile 后端 books 200；
  占口 = 后端 bind 具名失败（os error 10048）且既有实例不受影响（CLI
  进程可能滞留——失败非零门由驱动 deadline 承担）。永久聚合门：
  `python tests/basic/verify_standalone.py --profile vue|vm`
  （R-01..06，vue 28 checks / vm 27 checks，0 FAIL 基线 2026-11-01）。
- 原两项显式未验收（10MiB 成功导入、F-12 混排入 pane）**已于 r8/r9 关闭**，
  证据见计划 §9 的 r8/r9 回执；不再保留"未验收"残留表述。

## 验收驱动与夹具归属（READER-004 交付，应用测试单源）

本仓拥有并维护两组验收资产（原 PLAN-781 交付于 auto-lang `scripts/tools/` 与
`test/fixtures/`，READER-004 迁入；语言仓源位已退役，不保留双份实现）：

- **10MiB 导入预算驱动** `tests/spec/test_reader_import_budget.py` + 夹具
  `tests/fixtures/reader-import-budget/`（生成器 `gen_fixtures.py` 确定性重建，
  大文件与 `manifest.json` 为本地生成产物不入库）。用例 v17_txt/v17_md/
  v17_cold_restart/v19_low_budget（含 v19_bad_encoding）/v14_dual_instance/
  v15_boot/w03_corrupt；退出码 0=全过、2=有 FAIL、3=环境不可用。
- **原生验收驱动（框架正对照）** `tests/native/test_native_reader_acceptance.py`
  + 夹具 `tests/fixtures/native-reader-acceptance/{save-restore,scroll-geometry}/`
  （框架 120 行正对照 app，非真实 Reader 源码副本）。默认 required 集含
  r1_smoke/v07_dual/v12_故障控制/v10_v11_v13_几何/v08_save/v09_cold_restore/
  v08_reader_current_state/v_anchor_native；`v12_injected_fail` 反控不在默认集。
- **执行入口与依赖**：两驱动均显式接收 `--auto-bin`（导入驱动亦接受 `AUTO_BIN`
  环境变量）——auto 二进制属必要运行依赖，不等同依赖语言仓源码；Reader 根与
  夹具位置按脚本自身位置解析，`--app-dir`/`--reader-dir` 显式覆盖保留，可从
  任意 cwd 运行。原生驱动的 MCP 请求面（call/snapshot/press/screenshot）由
  驱动内轻量适配承接，请求/截图/错误信封语义与框架通用客户端一致；不导入
  auto-lang 源码树或 autoui-verifier 技能目录。
- 历史合同与证据（PLAN-781 计划/报告、r8/r9 验收记录）留 auto-lang 原仓归档，
  仅作历史出处；本节为当前唯一权威归属与入口声明。

## EPUB 分派与共存（SD-02，READER-003 交付）

- `.epub` 扩展名 → EPUB 导入事务（docs/specs/reader/epub-reflow.md）；
  分派点在存在性/大小检查之后、UTF-8 预检之前（二进制容器）。
- EPUB 记录同索引同形态（book_id uuid、format "epub"、import_version 1、
  source_hash `sha256:<hex>` 前缀区分算法）；TXT/MD 记录的 `ph1` 语义与
  逐字核对去重不变，两格式互不影响。
- EPUB 的目录/章读取经 `.epubmeta.json` 边车 + 惰性解压（非 TXT 的
  `<book_id>.meta.json` 章 meta 索引路径）；移除/恢复语义共用。
- 阅读状态（Locator v1 + settings）对 EPUB 章节同样生效：章节号=spine
  序、段落=章文本行、para_text 逐字锚；E-02 已实证（verify_epub）。

## 阅读状态扩展（READER-002 阶段A，向后兼容）

- Locator v1 + settings 基础上，reading 状态新增**可选键** `layout`（narrow|medium|wide，阅读列宽）与 `theme`（light|sepia|dark，阅读沉浸面底色）：词法门（jsonx.known_state_key）按 str 判别+重复拒绝；写侧出现才枚举校验并写入 canonical 态，**缺位不写键**（旧存储形态逐字节兼容，001 回归 t01/t02 绿）；读侧在场才核枚举，坏值拒绝冒充有效状态。
- 消费面：reading_page 以可选键缺位=默认（medium/light）渲染；保存沿既有 POST /api/library/progress 面（payload 可选键直传）。
- 注释/书签/搜索/导出的现实现规范见 [reading-annotations.md](reading-annotations.md)（SD-01，阶段A 交付）。
## Locator v2 与版本化（READER-007 T-05 交付，方案甲同文件版本化）

- **阅读状态可选顶层 `locator`**（canonical reader-locator v1，SD-01）：
  写侧经恢复环核验（身份链/逐字 quote/作用域位次/上下文窗口重算）通过才
  canonical 入存储态；缺省入参**前向延续**存量 locator（settings-only
  保存不清位锚）；存内 locator 在场但不可重发 → 具名拒绝保原件（不静默
  丢锚、不假保存）。payload 内夹带 locator 拒绝（顶层参数承载，防双写
  歧义——para_text 同款）。
- **注释记录可选 `locator` 对象**：create 携带（恢复环核验 + 与 v1 锚
  同一性：同 quote 同章）或 op=anchor 存量追加（唯一映射证明：v1 锚现场
  逐字可核 + locator 核验 + 同一性）；不可映射/多义/失配具名拒绝保留
  v1，无整库改写。reemit/record_emit canonical 重发不丢锚；不可重发 =
  具名拒绝整笔写（方案乙白名单丢锚教训内建防御）。update 不接受改锚
  （锚字段不可变）。
- **版本管理**：annotations 文件 version 1→2——仅因存在任一 v2 锚升 2，
  末枚 v2 锚删除回落 1（字节兼容旧客户端）；旧客户端对 version:2 具名
  拒绝（refuse-to-load 不误解不静默丢）。词法门（jsonx.valid_ann_locator/
  valid_locator_document）：schema 字面量/嵌套形态/限额/已知键重复拒绝。
- **三环核验**：录入环 `/api/reader/locator`（七级校验，canonical
  context 服务器从章缓存正文计算——不信任引擎自述）；恢复/回访环
  `/api/library/locator/verify`（locator 文档）与
  `/api/library/locator/verify-ann`（按注释记录取锚）——身份链/资源身份
  （spine + 权威 href）/逐字 quote/作用域位次/上下文窗口重算比对，失配
  → needs_relocate 具名原因（「CFI 指另一处重复句但 quote 相同」由
  context 失配识别，不跳第一处）。CFI 本体为引擎载荷（受管 adapter 唯一
  转换接缝，后端只做形状核验，不引入第二解析器）。
- 出现计数口径：v2 书界 = 非重叠精确子串（split 单次 native）；v1 段锚
  保持滑动窗口径（READER-002 t10 S11 钉死）——双口径并存且各自钉死。

## 原生 Rust 后端与数据一致性（PLAN-956）

pac.at 默认 `api: "rust"`，Vue 使用完整 A2R 业务服务；`--server=vm` 保留为
显式诊断/对拍轨。动态 JSON 形参以 `JsonValue` 标注，跨模块共享 helper 以
pub/use 明示，修改调用方列表的参数以 mut 明示。inflatex 参考实现保留并编译。

TXT/MD 与 EPUB 的新记录使用 time.now_sec()，既有记录（含历史零值）保持原值。
native 结果先绑定局部变量再传入多参数 helper；当前 VM 在嵌套 time.now_sec()
实参位有栈参数错位边界（语言侧 D-956-2），Reader 不依赖该形态。对拍使用新鲜
数据，强制创建时间为正整数后才规范化时钟，旧身份与文件数据不作迁移重写。

已存在的 ph1 身份采用有符号 32 位乘加回绕后取带符号余数。实现通过安全
分解在两轨产生同一结果，不依赖后端默认 int 宽度；原 VM 数据身份不变。
黄金值：xiaoshuo.txt(194 bytes) = ph1:194:579665286；notes.md(105 bytes)
= ph1:105:-789863654；plain.txt(68 bytes) = ph1:68:177246895。ph1 仍仅为
候选指纹，完整内容核对与碰撞隔离不变。EPUB 仍以完整 SHA-256 标识。

`tests/spec/backend_parity.py` 是永久实际服务对拍入口：同源夹具、独立数据根、
无 API 重试/后端替换，比较响应状态/业务 JSON、落盘字节与冷重启恢复。
仅规范化生成 ID、导出文件名、具名时钟字段与数据根；不得抹平 source_hash、
错误、章节或状态差异。--generated-main 核验全部 42 条正式路由。

默认 CLI 冷启动门为 `tests/spec/vue_rust_default.py --tool-bin <配套工具> --output
<新隔离目录> [--browser]`（Windows，Python 3.12+）。复制并校验产品输入，
使用全新 Cargo 目标根，实际执行不带 server 覆盖的 auto run；验证 Vite proxy、
原生 Rust 监听进程、相对引擎资源原字节及中文章节。--browser 增加真实书架与
阅读页断言，使用 tests/package.json 的 Playwright。该门覆盖构建时间不得误算
成服务 ready 时间的冷构建路径，产物与数据只写 --output。
浏览器依赖可安装在工作树外，以 --browser-module-root 指定；该门在启动前
预检 Playwright 与浏览器可运行性，缺依赖不能计页面验证通过。

## PDF 受管导入与物理页索引（READER-012 r2 · SD-02）

本节对应 AC-02、AC-03。服务默认接受受支持的 PDF。`AUTO_READER_PDF_PROBE` 留空或设为 `1` 时启用，设为 `0` 可关闭。
关闭时，文件选择器仍可能列出 PDF。Web 上传在申请票据时拒绝该扩展名，
有效本地路径在 PDF 分支返回 `unsupported`。已登记的 PDF 也无法新开阅读会话。

1. 原生选择和路径导入走 `POST /api/library/import`。Web 文件依次经
   `/api/library/uploads/begin`、`/api/library/uploads/:handle`、
   `/api/library/import-upload`，记录来源为 `file:<原文件名>`，标题取原文件名去扩展名。
   两路在 [`import_book_named_json`](../../../src/back/library.at) 汇合。
2. 通用文件检查先拒绝空文件、目录和大于 30 MiB 的书。按扩展名忽略大小写分派，
   `.pdf` 在 UTF-8 文本预检前进入 [`pdf_import`](../../../src/back/pdf.at)。
   PDF 自有 16 MiB 限制。超过 16 MiB 且未超过通用限制时返回 `file_limit`，
   超过通用限制时返回 `too_large`。TXT、Markdown、EPUB 保留各自的分派和指纹规则。
3. 检查必需离线文件，解析原件，校验页树、对象、图像与内容流，取得页数和
   `sha256:<64 位小写十六进制>`。摘要命中已有书目且 `force=false` 时返回
   `duplicate` 和 `existing_id`。强制导入分配新的 `book_id`，可共用同一份原件。
4. 受管文件位于 `<data>/books/sha256-<摘要>/original.pdf`。仅在文件不存在时复制。
   比对受管路径、大小和原件摘要，已有副本不符返回 `wrong_source`，保留现场。
   校验后才向 `library.json` 添加记录。索引写入沿用 `write_with_backup`。
   索引失败可能留下未被引用的副本，不能承诺跨文件原子提交。

| 位置 | PDF 字段及含义 |
|---|---|
| `library.json` | `format=pdf`，`import_version=1`，`chapter_count` 为物理页数。作者留空时登记为“未知”。格式筛选接受 `pdf` |
| `/api/library/books/:id/toc` | 按记录的页数生成“第 1 页”到“第 N 页”。文件内目录与页标签由 PDF.js 另读 |
| `/api/library/chapter` | 合法页返回页标题、空正文和零字数，仅为旧接口提供页项。实际渲染和文本核验从受管 PDF 读取 |
| `<data>/books/sha256-<摘要>/pdf-page-<book_id>.json` | 每个书目独立保存 `pdf_page` 进度和页书签。按书目分隔强制导入的同内容副本。无共享笔记正文，沿用备份、暂存与读回校验 |

阅读页经 `/api/reader/pdf/open` 建立专用会话。原件读取再次验证引擎、书目、
受管路径与摘要。PDF 不借用 EPUB CFI、TXT 段落锚点或章节正文字数判断可选文本。
能否选择由当前页面的文本层决定，能否保存共享笔记还须通过原件核验。

## READER-016 SD-01 内容识别、容器成员选择、能力清单与逐书回滚

- 支持后缀扩展为 `txt/md/markdown/epub/pdf/ad` 加 `cbz/cbr/mobi/azw/azw3/fb2/fbz/html/htm/mhtml/mht/zip`；`file_host.ts` 的 `accept`、`uploads.at:valid_name`、书架 `book_picker_filters` 与服务端公布同一列表，路径导入（`/api/library/import`）、上传票据完成（`/api/library/import-upload`）与桌面 `FileDialog` 多选三入口最终汇入 `library.import_book_named_json` / `uploads.finish_book`。
- 非既有直分格式进入 `formats.at` → sidecar `format_engine("probe")` 按字节内容（ZIP 结构、RAR 魔数、`BOOKMOBI`、`FictionBook` 根、HTML/MIME 头、ID3/MPEG 同步、`ftyp`）判定真实类型与预算。`.mobi/.azw/.azw3`、`.html/.htm` 等扩展家族内按内容解析；跨家族容器错配（如 PNG 字节命名 `.epub`、非 `.epub` 后缀装 EPUB ZIP）具名拒绝。后缀大小写统一忽略。
- 冻结预算（所有入口同码）：非 PDF 外层 30 MiB（31,457,280 B，`==` 允许、`+1` 返回 `too_large`；PDF 独立 64 MiB 返回 `file_limit`）；条目总数 4,096（`entry_count`）；单项非图片解压 24 MiB（`entry_limit`）；单图解压 16 MiB / 解码像素 40,000,000（`image_limit`/`pixel_limit`）；单包总解压 128 MiB / 单项 1 MiB 以上压缩比 200:1（`archive_total_limit`/`ratio_limit`）。原始中央目录逐条扫描核验路径越界（`..`、盘符、绝对路径、反斜杠、NUL）、链接、大小写重名（`unsafe_member`/`duplicate_member`），不依赖 zip 库对重名的折叠行为；无书籍成员的非图书 `.zip` 以内容级具名码 `zip_no_books` 拒绝（`ok:false`、零书目写入）。FBZ 只匹配通过 `<FictionBook>` 根验证的真实 `.fb2` 成员，绝不回退首项。
- `.zip` 通用容器：单本书成员自动选入；多本返回 `need_selection` 和已核验 `members`（name/size/sha256/format），书架弹出可编辑勾选列表（支持全选/清空/每行成员路径/取消），提交到 `/api/library/import-zip-members` 或上传保留票据接口 `/api/library/import-upload-members`；遇到 `need_selection` 的上传票据状态退回 `received` 保留字节直到选定或过期清理。逐成员独立暂存解压、按成员字节 sha256 核对与去重、记录外层来源（`original_path` 形如 `zip:<外层>!<成员>`）；失败项不撤销已成功项，取消停止后续项。嵌套通用 ZIP 拒绝 `nested_zip`。
- 受管原件写入 `books/<hash>/original.<ext>` 并以 sha256 读回核对，可重建投影写入 `<data>/format-proj/<bid>/` 与边车 `<data>/format-books/<bid>.json`（`verified_write`），全部成功后才追加 `library.json`；投影/元数据/索引任一写失败即清理并回滚，拒写后重启不产生幽灵书目。容器内独立书按内层成员字节摘要与独立导入互相去重。
- `GET /api/library/books/:id/capabilities`（及冻结别名 `GET /api/library/books/:id/formats-capabilities`）返回顶层元信息与 `capabilities` 子对象 `{read,toc,search,text_selection,annotation,page_bookmark,spread_rtl,webtoon,narration,pairing}`。服务端在写端点再次核验：漫画纯图像页拒绝文字高亮/批注（`capability_denied`），只允许带 `page_image` 定位的页书签。

## READER-019 SD-01 多源汇入、数据目录解析与整库快照身份

- 授权文件夹导入（`source_folders.at`）、OPDS/Calibre 下载（`source_opds.at`）、网页剪藏 EPUB（`source_web.at`）与 LocalSend 接收确认（`source_transfers.at`）全部汇入既有 `library.import_book_named_json` 事务与去重规则；AutoDown 书包目录传 `source_name = ""` 以保持整包单书导入，绝不拆分章节。
- `library.data_dir()` 解析顺序升级为：`AUTO_READER_DATA` 环境变量 > 经验证的 `~/.autoreader-root.json`（要求 `migrated_verified == true` 且目标目录存在 `restore-verified.json` 或 `library.json`）> 默认 `~/.autoreader`（或 `./.autoreader-data`）。`data_dir_info_json()` 公开 `env_override` 状态，防止环境变量激活时发生虚假迁移。
- 整库备份与隔离恢复使用 `reader-backup/v1` ZIP 与相对 `managed_path` 重写（详规见 [sources-and-backup.md](sources-and-backup.md)），禁止用普通导入重建整库 ID，也不以单文件 `.bak` 冒充整库恢复。


## READER-020 SD-01 副本映射、离线发件队列与损坏索引同步门禁

- 跨设备同步（详规见 [sync-and-integrations.md](sync-and-integrations.md)）在 `<data>/sync-v1/` 维护独立于 `library.json` 的副本映射（`replica-map.json`）、持久化发件队列（`journal.json`）、按 `(target_id, account_epoch)` 隔离的连续游标（`cursors.json`）以及版本化批注墓碑（`ann-tombstones.json`）。
- 同步启动前强制执行 `sync_check_library_intact()`；若 `<data>/library.json` 损坏或版本号不符，立即以 `corrupt_index` 中止且零远端 `PUT`。
- 远端书籍拉取一律经暂存目录与 `import_book_named_json` 事务发布，受管副本与源件 SHA-256 一致；远端移除后在 `replica-map.json` 置 `remote_deleted_paused: true`，本机原件保留且后续同步不自动回传。
