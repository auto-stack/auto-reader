# reader/epub-engine-reading（SD-01，READER-007 交付）

状态：current-state · 2026-11-04（READER-007 work T-01～T-09 沉淀；final
review 待 T-11）。范围：正式 EPUB 阅读表面（doc-surface 引擎）的入口、
支持边界、资源/安全边界、会话与 Locator v2 契约。设计冻结契约见
docs/design/02-epub-engine-reading.md。

## 正式入口与表面

- 正式书架/路由 → reading_page 对 EPUB 书自动装载应用自有固定资产与受管
  原件（doc-surface 组件 + engine-adapter）；不依赖 tests/probe、
  D:/autostack/readest、PROBE_* env、驱动注入或旁路服务（P-02 离线 +
  资产独立实证）。
- 引擎 = foliate-js fork@3d794195（MIT，readest 扁平化 flat 重写为应用
  自有受管资产，manifest 记录 hash）+ 应用自有 engine-adapter（T-03）。
- TXT/MD 保持 scroll-pane 文本面；EPUB 走引擎面（T-03 起为正式面，
  旧文本面不再用于 EPUB——SD-05 表面变更随附）。

## 支持边界

- 支持：无 DRM EPUB3 重排版的正文结构 + 基本出版物 CSS、内置/受管图、
  目录/跨章/脚注往返、单列分页/连续滚动、字号/列宽/主题、精确选区/
  高亮/批注/恢复。
- 非本期：复杂版式/竖排/公式/任意 CSS、PDF/漫画/Kindle、TTS、同步、
  系统深链、Linux/移动——不静默丢内容而显示已支持。

## 受管资源与安全边界（T-08 实证）

- 资产服务仅两源：本书受管内容（原件/章缓存/媒体）+ 固定引擎资产
  （root 钉应用自有资产目录，`AUTO_READER_ENGINE_ASSETS` 可覆盖）；
  未知名/越界/跨书路径具名 404（P-09.resource-gate）。
- 书内活动脚本拒绝（T-08 交付）：受管 adapter 为唯一转换接缝——
  ①`loadContent()` 数据面剥内联 `<script>`/`on*` 处理器（srcdoc 写入
  前置剥除）；②`load()` URL 面对冲（blob 重写）；③离屏面
  （createDocument）剥除；④loader `transformTarget` allow=false 拒独立
  脚本资源。门腿实证：crafted 脚本 EPUB 装载后 `window.__pwned` 缺席。
- 引擎预算：导入 30MiB/spine≤4096/单资源 12MiB（继承不变）+ 装载 ≤15s
  + 选区回传 ≤5s + 冷恢复 ≤30s + 清理 ≤10s + 驱动 ≤600s。

## 会话与命令

- `POST/GET /api/reader/session`（书存在 + source_hash 一致 + engine
  非空；sessions.json 备份协议）；`GET /api/reader/surface-url`（最近
  会话装载 URL）；`POST/GET /api/reader/command`（goto/settings/flow
  命令队列，seq 单调递增）；`POST /api/reader/locator`（选区录入环）。
- 选区录入环（服务器权威）：会话/书/源版本/资源（spine + 权威 href）/
  逐字 quote/occurrence 书界在界/CFI 形状七级校验；canonical context 由
  服务器从章缓存正文计算（不信任引擎自述）；产出 canonical
  reader-locator v1 提案（locator-proposals/<sid>.json，非用户数据）。

## Locator v2（方案甲，SD-02/03 协同）

- 定位锚 = canonical reader-locator v1：`schema/version/kind(epub_range)/
  book_id/source_hash/resource{spine_index,href}/engine{...}/
  range{start[,end]}/quote/context{before,after}/occurrence{scope,index}/
  created_at`。主键纪律 = CFI + 逐字 quote/context + 显式作用域
  occurrence；百分比/裸偏移不作主键。
- 版本管理：annotations 文件 1→2（仅因存在 v2 锚升 2，末枚删除回落 1
  字节兼容）；ReadingState 无全局版本（可选顶层 locator 键）；书
  import_version 不变。
- 三环核验（全部不信任引擎自述）：录入环（七级校验 + context 重算）、
  恢复环（readback 比对，失配 → needs_relocate 不跳第一处）、回访环
  （verify-ann oracle 匹配才 goto）。

## 共享来源捕获与回访（READER-013 SD-03）

- 已验证来源捕获：共享笔记的锚来自**选区录入环提案**（服务器权威
  canonical locator，同上三环纪律）——Reader 后端代理以提案组装
  notes.fpack/1 的 7 键来源（source_hash/title/author 取受管书目，
  引擎/页面自述不作来源）。映射冻结：服务 locator.value = 完整
  canonical JSON（≤1024，实测 590 字符被接受）、kind=canonical kind、
  v=1；TXT/MD 段锚=kind=reader_para + 段锚文档（quote 逐字在场服务端
  复核）。>1024 具名拒绝，不截断不降级。
- 共享来源回访（与 verify-ann 并行的第二环）：note source.locator →
  `/api/library/locator/verify` 环核验 → 匹配才 engine goto +
  annotate 命令高亮（note_id 稳定标识；fpHighlights 注册表 + section
  load 重放重绘，重排/重开不丢、remove-first 不重影）。canonical
  resource.spine_index 1 基（提案环 +1 入库、verify 同口径、goto=
  spine-1）。失配/越界诚实 needs_relocate + 原摘录（实测反例：spine
  越界 canonical → rejected_bad_locator: locator occurrence miss），
  不跳第一处、不静默。
- 原生 doc-surface 自动化（T-08 冻结前置；**2026-11-28 更正**）：分体原生窗口
  （`auto run -r vm --server vm`）在当前构建里**不含** WebView2 子表面——
  `auto-ui-runtime` 的 doc-surface 模块由 `doc-surface` 特性门控，缺省构建不编译
  且 autostack 各仓无启用方，窗口是纯 iced 渲染。因此 EPUB 引擎面在该窗口内没有
  对应能力，vm profile 的引擎面界面腿是平台边界（具名 SKIP，用户裁定 2026-11-28），
  不是 CDP 注入参的问题。下列为**启用该特性后**才成立的运行条件（归后继）：
  自动化经 `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` 注入的 CDP 端口驱动同一
  engine-adapter 链；auto-ui-tool 须带 `auto-ui-runtime/doc-surface` feature 构建
  （缺省构建该投影臂缺席、表面静默不出现）；`AUTO_READER_ENGINE_ASSETS` 在分体
  模式须绝对路径（后端 cwd 不同——相对路径资产 404）。

## 版本化排版偏好命令与应用（READER-010 SD-02）

- 会话命令新增 `op=prefs`（POST /api/reader/command/prefs）：payload 为
  docs/specs/reader/reading-preferences.md 字段表的已校验字段子集
  （canonical 紧凑对象；服务器同一严格门，未知键/越界/类型错具名拒绝）。
  既有 goto/settings/flow/annotate/unannotate 语义不变。
- 引擎应用（adapter applyPrefs）：字体/段落组 → setStyles 注入（html,body
  font-size px !important、font-weight、字体族链含 CJK 槽与 custom:<fid>
  @font-face；override_font 才清扫正文族并归一 p/li/div/dd 尺寸；段落
  line-height/word-spacing/letter-spacing/text-indent/hyphens/对齐，override_layout
  才 !important）；版面组 → 分页器属性（margin-*/max-column-count/column-gap/
  max-inline-size）与 flow。窄屏降栏由分页器 divisor 公式自带（设置值与
  ceil(hostSize/maxInlineSize) 取小），不另写策略。
- 保位 oracle：字段应用经分页器属性/样式通道重排，同一 quote/context/
  occurrence 的回访核验（verify 环）为准，命令 accepted 不作生效证明。
- 身份保持：显示偏好变更不改书目/source_hash/语义锚；重排/切书/图片模态
  开闭后共享高亮回访同句、未提交输入保留、迟到事件不串书（fpHighlights
  load 重放重绘不变）。
- 图片查看（引擎面）：adapter 拥有浮层（缩放 fit 相对百分比/适屏/实际
  尺寸/图库前后/关闭）；受控保存经章缓存 images[] 位次映射取 uri res 段
  → /api/library/images/save（字节复制读回校验，原图不动）；img 点击
  另发 image_open 事件（会话级 reader-image/<sid>.json，审计/观测面，
  零注释/阅读态写入）。输入焦点守卫：事件目标为输入控件/contenteditable
  或 IME 组合中不触发阅读导航。

## 库内标注 overlay：消费、清理与重排恢复（READER-011 SD-03，work 沉淀 2026-11-27）

状态：proposed（vue 轨已验；vm 轨引擎面界面腿为平台边界具名 SKIP——原生窗口
不含浏览器，见 [notebook-and-interoperability](notebook-and-interoperability.md)「双轨 UI」）。范围：既有 `annotate`/`unannotate` 命令队列
从“仅共享笔记回访”扩展到库内标注的持久 overlay。

- 命令面：`POST /api/reader/command/annotate` 追加可选 `style`（`""`|highlight|underline|
  squiggly，非法具名拒绝）；`value` 仍为 canonical range CFI，`note_id` 为稳定键。
- 库内标注以 `ann:<annotation_id>` 为键；保存成功、抽屉删除、冷启动（**服务端会话建立
  之后**——早于建会话即 `rejected_no_session`）由页面重放本书 v2 锚标注。
- 适配器 `draw-annotation` 按 `annotation.style` 分派 `Overlayer.highlight/underline/
  squiggly`（缺省/未知回 highlight）；登记表条目携带 color/style，section `load` 重放同式重绘。
- 清理：已删条目按其原 CFI `unannotate`（foliate 以 `value` 为删除键）——重排、重启、
  删除后不复活、不留影。
- 选区浮条：适配器在选区回传成功（录入环响应 `ok:true`）后显示浮条（宿主内绝对定位，按
  section iframe 与宿主矩形换算）；一键创建经 `annotations-styled`，响应回传
  `annotation_id`，适配器即时 `addAnnotation` 并登记；页面打开抽屉时重拉标注并入登记面。
- 选区回传：`locator_select` 消息须携带路由要求的 `img_index/alt/natural_width/
  natural_height`（文本选区取零值）。READER-010 起路由四参必填而消息未带，当前工具下
  EPUB 选区提案一直 400——本节随 011 修正。
- 锚核验（READER-11 调整，用户裁定 2026-11-27）：`locator_verify_str` 只在 locator 所在章内核验，
  不再从第 1 章逐章重数全书出现位次。book 作用域位次由引擎从当前渲染面算出（与 Readest
  信任 CFI 同理），后端在章内单遍扫描找前后文都对得上的出现；resource/section 作用域仍
  精确定位第 N 次。`needs_relocate` 文案（原文不在资源内 / 前文不匹配 / 后文不匹配 /
  href 不符）与调整前逐条一致。实测（product-alpha）：核验 0.07s、带锚新建 0.09s
  （调整前 8.7s，冷基线 15.4s）。
- 上下文窗口修正（READER-11，用户裁定在 011 内修创建路径）：`nth_occurrence_window`
  对章内第一次出现曾在累加首段之前退出循环、位置停在 0——前文恒空、后文取自章首偏移
  （长度与截取同为字节口径，第 2 次起本就正确）。创建路径已修正：新 locator 的
  `context.before/after` 是正确窗口；k 越界（≥ 段数）直接判未命中。
- 存量兼容：修正前创建的 locator，其第一次出现的 context 是旧形态（before 空、
  after = 章首偏移 n 处起 ≤64 字节）。核验在正确窗口未命中时显式还原该旧形态比对
  （`legacy_ctx_hit`，第 2 次起沿用同函数），存量标注不被误判 needs_relocate；
  旧形态不再由任何路径新产生。
- 链接表缓存（READER-11 修正）：`epub_links_json` 的命中判定 `find("\"links\":") == 0`
  恒假，链接表从不命中、每读一章重新解压重建（含超大章的书每读数秒）。现按真实文件头
  判定；逐章读取 0.02–0.32s。
- 选区提案（READER-11 修正）：按引擎序号单调更新（`POST /api/reader/locator` 追加
  `seq`；`seq=0` 视为最新）。引擎每次选区异步回传数秒，连续两次选区先发后到曾覆盖
  新提案，「批注所选」读到上一次选区。后到的旧序号不再覆盖。
- 边界：仅 v2 锚（EPUB）标注可绘制；v1 段锚与 TXT/MD 面板无范围 overlay
  （N-002-A-1 具名平台缺口不变）；点击已有 overlay 打开对应条目、精确 CFI 回访未做。
