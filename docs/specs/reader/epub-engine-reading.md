# reader/epub-engine-reading（SD-01，READER-007 交付；READER-015 增量）

状态：current-state · 2026-12-23（含 READER-015 T-02 SD-01 显示变换/方向/富内容增量；
007 原文其他部分保持）。范围：正式 EPUB 阅读表面（doc-surface 引擎）的入口、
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
  目录/跨章/脚注往返、分页/连续滚动、字号/列宽/主题、精确选区/高亮/批注/恢复；
  READER-015 起另支持显示层直排（`writing-mode: vertical-rl`）、`direction` LTR/RTL
  与方向键对调、简繁显示变体（`text_variant`，原文偏移映射与原文锚核验）、纸色/前景色
  /微纹理、注音显隐与割注括号模式、宽表隔离视图、Prism 代码着色（同文本）、受限
  KaTeX + 原生 MathML 公式（失败显原式）、脚注浮窗（焦点返还）与三级目录（SD-01）。
- 非本期：固定版式 EPUB/复杂原版排版无损复刻、OCR、PDF 漫画化、Kindle DRM、TTS
  引擎本体（015 只处理朗读事件对专注推进的接管）、同步、系统深链、Linux/移动——
  不静默丢内容而显示已支持。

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

## 显示变换、方向与原文映射（READER-015 SD-01）

- 适配器在 `engine-adapter.js` 装载后挂载三个模块：`reader-transform.js`
  （显示文字变体与偏移映射）、`reader-rich.js`（宽表/代码/公式/脚注/三级目录）、
  `reader-focus.js`（共享快捷键动作表、专注推进、标尺与沉浸，详见 SD-02/SD-03）。
- 原文不被显示变换重写：变体只改 `Text.data` 并在同步选区窗口内恢复原节点文本计算
  CFI 与逐字 quote/context/occurrence；服务端录入环（七级校验 + context 重算）与
  回访环（`locator_verify_str` / `verify-ann`）继续在原文章节缓存上核验。因此
  简繁切换、直排或 RTL 后，服务端持久化的仍是原文 CFI 与原文 quote；人为篡改 CFI、
  quote 或 occurrence 时核验返回失配/`needs_relocate`，不会误落第一处重复句。
- 偏移映射歧义（变长替换块内部边界）具名拒绝并要求重选，不把显示字串当原文提交。
- `override_font=false` 与 `override_layout=false` 在 `prefsCss` 中**完全不生成**
  对应段落/字体规则（真移除，V-01 以计算样式验证出版方 CSS 恢复），翻页/重排后
  直排与方向属性由合并后完整 `prefs` 重新计算；窄屏自动降栏逻辑不变。
- `sectionTextCache` 按 `book` 键隔离（`WeakMap` 以 book 对象为键），同一页面先后
  或同时打开两本书不会串章文本。
- 阅读器查看器 `viewerOpenAt` 位于 `mountProbe` 闭包内时通过 `ov.__show` 调用内部
  显示函数，支持 `invert` 图像反色开关与关闭焦点返还；修复了 010 遗留的局部 `show`
  未定义 `ReferenceError`。

## READER-016 SD-02 多格式表面分派与 EPUB 兼容保留

EPUB 入口、CFI/Locator 兼容、内嵌脚本拒绝与 015 显示变换保持不变；EPUB 仍传 `product.epub` 语义名（adapter 按格式给正确文件名/MIME 且 `reader_document_response` 对 EPUB 给 `application/epub+zip`），内嵌字体与 SVG 封面走 Foliate 原装载链并在 F-05 实测。非 EPUB 的新格式（MOBI/AZW/AZW3、FB2/FBZ、HTML/HTM/MHTML/MHT、CBZ/CBR）经 `format-adapter-016.js` 按服务端书目 `format` 与能力清单装载，详见 [document-formats](document-formats.md) 与 [audiobook-pairing](audiobook-pairing.md)。EPUB 内嵌 Media Overlays（SMIL `<par>` 文本锚与 `clipBegin/clipEnd`）由 sidecar 解析为 017 可消费的轨道/片段索引，不在本计划改写 EPUB 正文原件。

## READER-017 SD-02 助读选区、译文隔离、脚注与瞬时跟随

状态：current-state · 2026-12-24 · 主责计划 [READER-017](../../plans/archived/017-assisted-reading.md)。本节为 017 对 EPUB 表面的增量；007/015/016 的 CFI/Locator v2、显示变换与格式分派合同不变。

- **选区与来源动作**：EPUB 正文选区仍由 `engine-adapter.js` 经 `reader_locator_select` 产生会话提案并落盘；助读浮条（`[data-sb-assist="lookup|translate|read"]`）与引擎内助读面板（`[data-assist-panel]`）消费同一提案与 `locator_verify_core` 复核。查词 `quote` 必须等于该定位器的原文逐字 `quote` 且 `source_hash` 相符才给 `save_source_enabled:true`；重复句第 1/2 处按章内出现序与 CFI 区分，错 occurrence 定位与 query 不一致返回 `quote_mismatch`。旧 `sel_seq` 请求迟到返回 `stale_request`，不覆盖新选区结果（`V-01a`、`V-01b`、`V-01f`）。
- **译文隔离（不污染正文 DOM/选区/CFI）**：EPUB 正文双语译段不写新元素节点，只写在原块元素 `data-assist-trans` 属性上，由注入 CSS `[data-assist-trans]::after { content: attr(data-assist-trans); display: block; ... }` 显示；失败段写 `data-assist-trans-error` 属性，不清除原文也不隐藏原文。译段因此不进 DOM `textContent` 搜索、不进入 DOM Selection 文本、不改变 foliate 文本节点偏移与 CFI。跳过 `pre/code/math`（含 `.katex`）与 `script/style` 等代码/公式节点。切换目标语言、关闭双语、`assist_clear` 或切章移除全部 `data-assist-trans`/`data-assist-trans-error` 属性并清理临时样式；重开原文或显隐切换后原句文本与 CFI 前后一致（`V-03b`）。目录项翻译与正文译段分离；PDF 固定版式不走 `data-assist-trans`，由 `#assist-pdf-side` 旁栏呈现。
- **脚注弹窗内查词**：保留 `reader-rich.js` 原生脚注弹窗（`[data-ar-footnote-popup]`）的正文片段抽取、关闭按钮与焦点归还；017 不再另开 detached `<foliate-view>`，只给可见原生脚注弹窗标记 `data-footnote-popup="1"` 并监听弹窗内非折叠选区做临时查词（`locator_json=""`，`source_verified:false, save_source_enabled:false`）。UI 禁用「加入生词本/写笔记」，后端对未核验例句 `note-preview` 拒 `source_unverified`（`V-01c`）。
- **TXT 段落来源边界（`plan_revision: 2`）**：TXT 临时查词用助读 `txt_para` 锚在受管章正文重算出现序和前后文窗口核验后给 `source_verified:true`（`txt_para` 本身 `save_source_enabled:false`，因核心 `locator_verify_core` 不支持 TXT canonical 文本定位器）；TXT 生词写 Notes 另走经行级逐字核验的 `para_ch/para_pi` 段锚（详见 [assisted-reading](assisted-reading.md) §2 与 [notes-featurepack-host](notes-featurepack-host.md) SD-03 增量）。
- **瞬时朗读高亮与问答跳转不写批注/不改 CFI**：朗读句级高亮以独立绘制层 `[data-assist-hl]` 叠加在显示表面，暂停保留高亮、停播/切书/`assist_clear` 清除；播放前后书内批注计数不变（`V-05a`/`V-05b`）。问答引文回跳用引文自带 CFI 定位原文并用临时跳转高亮 `[data-assist-jump-hl]` 标出（定时自动清除），不写批注、不改持久阅读 locator；原句 CFI 复核在跳回前后保持一致（`V-04a`、`V-04b`）。
