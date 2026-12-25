# reader/reading-preferences（SD-01，READER-010 提案；READER-015 增量）

状态：canonical · 2026-12-23（READER-010 合同 + READER-015 T-02 增量 SD-01，经 r2 终审随 015
交付发布为 canonical）。范围：阅读排版/字体偏好的版本化存储、作用域解析、旧字段兼容
映射、资源（字体/图片）预算与安全边界、面板语义与引擎应用规则。参考冻结
见 docs/design/04-readest-follow-on-program.md §6。

## 存储与作用域

- 文件：`<data>/prefs/reading-global.json`（全局默认）与
  `<data>/prefs/reading-book-<book_id>.json`（单书覆盖，仅存被覆盖字段）。
  文档形态：`{"schema":"reading-prefs","version":1,"scope":"global"|"book",
  "book_id":"…"(仅 book),"values":{…},"updated_at":<int>}`。写入走
  verified_write（读回校验）；失败不落盘、不假保存。
- 解析优先级（逐字段）：单书覆盖 > 全局默认 > 旧阅读态映射（仅当该字段
  两级均缺位且旧态有值，只读映射**不回写**）> 内置默认。读接口返回
  `{effective, book, global, legacy}` 四层，UI 据此显示来源徽标。
- 版本纪律：`version > 1` 的文档读侧按缺失处理并在响应附
  `unsupported_version:true`（不冒充有效）；写侧仅接受 version=1。
  未知键写入具名拒绝（`rejected_unknown_key`）；非法值/越界具名拒绝
  （`rejected_bad_<key>`），零写入。
- 单书覆盖删除：按字段/按面板删除覆盖键；values 清空后删除覆盖文件。
  分面板重置：font|paragraph|page 三面板键集各自整体回退（书域=删覆盖，
  全局域=回内置默认）。

## 字段表（T-01 冻结；int 全部十进制整数）

| 键 | 类型/范围 | 默认 | 面板 | 引擎应用 |
|---|---|---|---|---|
| font_family | enum: `serif\|sans\|mono\|custom:<font_id>` | serif | 字体 | 字体族链首 + fallback 链 |
| cjk_font | enum: `cjk\|custom:<font_id>` | cjk | 字体 | CJK 槽并入族链 |
| font_size | int 10..32 (px) | 16 | 字体 | html,body font-size !important |
| min_font_size | int 0..24 (px；0=关) | 0 | 字体 | 正文元素 min 归一（overrideFont 时） |
| font_weight | int 100..900 (步 100) | 400 | 字体 | html,body font-weight |
| line_height | int 8..30 (0.1 步，×10) | 16 | 段落 | p/blockquote/dd line-height |
| para_margin | int 0..30 (0.1em 步，×10) | 10 | 段落 | 段 margin-top/bottom em |
| letter_spacing | int -2..5 (px) | 0 | 段落 | letter-spacing px |
| word_spacing | int 0..16 (px) | 0 | 段落 | word-spacing px |
| text_indent | int 0..20 (0.1em 步，×10) | 0 | 段落 | text-indent em |
| justify | bool | true | 段落 | --default-text-align justify/start |
| hyphenation | bool | false | 段落 | hyphens auto/manual |
| columns | enum int 1\|2\|4 | 2 | 版面 | max-column-count |
| column_gap | int 0..120 (px；0=自动) | 0 | 版面 | column-gap（0 不设属性） |
| margin_top/bottom | int 0..128 (px) | 44 | 版面 | margin-top/bottom |
| margin_left/right | int 0..128 (px) | 16 | 版面 | margin-left/right |
| inline_size | int 288..1080 (px) | 640 | 版面 | max-inline-size |
| flow | enum `paged\|scrolled` | paged | 版面 | flow 属性 |
| override_font | bool | false | 字体 | 出版方字体覆盖开关 |
| override_layout | bool | false | 版面 | 出版方排版覆盖开关 |

- 正文主题（light/sepia/dark）**不在本表**——继续由阅读态（reading-state）
  承载，壳主题与正文偏好分层（宿主 family+mode 合同不变）。
- 上表的数值、字体与版面参数由 EPUB 引擎通过分页器属性和 `setStyles` 应用。

## 各格式的排版入口（READER-012 r2）

[`reading_page.at`](../../../src/front/pages/reading_page.at)按格式决定“Aa”抽屉中的控件。

| 格式 | 可见选项 | 生效与恢复 |
|---|---|---|
| TXT、Markdown | 正文字号（小号、中号、大号）、行间距（紧凑、舒适）、栏宽（窄、中、宽）、纸张颜色（亮、米、暗） | 当次阅读立即更新正文样式。真实书通过 `/api/library/progress` 将四个枚举与当前阅读位置一并保存。隐藏 EPUB 专属的字体、段落、版面和作用域控件 |
| EPUB | 字体、段落、版面、本书覆盖、全局默认及分面板重置，保留栏宽与纸张颜色 | 引擎继续接收 `prefs` 与 `settings`。行距、段距、缩进在界面显示为存储整数除以 10 后的一位小数。默认值 16、10、0 对应 1.6、1.0em、0.0em，存储值不变 |
| PDF | 专用缩放、单双页、手型和选区工具，隐藏“Aa” | 文件保持固定版式。阅读进度、缩放和分页模式见 [PDF 阅读规范](pdf-reading.md) |

TXT 和 Markdown 的字号与行距沿用 [偏好设置](../../../src/front/pages/settings.at)
使用的 `br-font-size`、`br-line-height`。设置页提供默认值和预览，阅读中更改这两项也会
更新本机默认值。打开已有书时，书级进度中的字号与行距优先，包括显式保存的中号和舒适。
无记录、无本机偏好时使用中号、舒适和中等栏宽。没有书级纸色时按应用明暗模式选择。
更改纸色只作用于阅读区，不切换应用外壳。

复验时先在一本书中选择中号和舒适，记录段落并退出。将默认值改为大号和紧凑后，
重新打开原书和一本无进度的书，分别核对实际字号、行间距与原书阅读位置。
另在 EPUB 验证行距从 0.9 调至 1.0 时，显示值、保存值和引擎渲染一致。

## 旧字段兼容映射（只读；不强制重写全库）

| 旧键（reading-state/storage） | 旧值 → 新值 |
|---|---|
| font_size | small→13, medium→16, large→19 (px) |
| line_height | compact→12, comfy→16 (×10) |
| layout | narrow→inline_size 480, medium→640, wide→800 |
| theme | 不迁移（留在阅读态） |

- 缺字段 = 用旧默认；旧态缺位/非法 = 内置默认。旧枚举字段本身继续按
  既有合同读写（现有端点/校验不变），迁移映射仅作用于偏好解析层。

## 会话命令与反馈

- 新命令 op=`prefs`：payload 为已校验字段子集（与写入同表校验，逐字段
  具名拒绝）。adapter 按 seq 拉取应用；应用失败（异常）计入状态事件面
  （可见反馈），不假成功。
- A2R 后端对 `str` 返回体采用 JSON 字符串信封（双重编码）；`reading_page.at`
  各偏好/字体/注释/进度 POST handler 必须先经 `libview.unwrap_resp` 解包再
  判断 `"ok":true`（修复直接 `.find("\"ok\":true")` 在双重编码文本上恒假、导致 UI
  偏好保存成功却不向 `/api/reader/command/prefs` 入队引擎命令的缺陷——015
  旧回归预构建复验发现并修复）。
- 样式切换保位：字段应用经分页器属性/setStyles 通道，分页器按内部锚重排
  保位；同一 quote/context/occurrence 的回访核验（verify 环）为 oracle，
  不以命令 accepted 为生效证明。
- 快速连续改值：UI 端仅提交最新有效配置（面板提交即全量有效子集），
  命令队列 seq 单调天然丢弃乱序迟到面；跨书事件由 session 隔离。

## 受管字体资源（本地 TTF/OTF）

- 导入：双轨选择器（vm=FileDialog 事件 / vue=web picker）→ 上传事务
  （uploads begin/receive 同款）→ 服务端校验（扩展名 ttf/otf + sfnt 魔数
  0x00010000/OTTO/true/ttcf + ≤20MiB）→ 落 `<data>/fonts/ar-<ph1>.<ext>`，
  登记 `fonts.json`（font_id=ph1 前缀、显示名=消毒文件基名、hash、时间）。
  非法/超限具名拒绝，原件不动。
- 选择与 fallback：`custom:<font_id>` 经 `@font-face { font-family:
  "ar-<font_id>"; src: url(<base>/api/reader/fonts/<font_id>/file) }` 注入
  引擎文档；族链尾恒挂通用族（serif/sans-serif/monospace），文件缺失 404
  → 引擎自然回退 + UI 具名提示，不假成功。
- 移除：删登记 + 删文件（文件已在场外→具名 `font_file_missing` 仍移登记）。
  不读取任意主机路径，不联网下载，不删用户源字体。
- 字体文件服务：`GET /api/reader/fonts/:fid/file`，id 形状白名单 + 受管
  目录钉死（reader_media 同款双保险）。

## 图片查看与保存（本书受管资源）

- 图库 = 当前章真实图片序列；标题/计数源于真实资源，不跨书、不取任意
  路径。两轨实现面：
  - **TXT/MD（scroll-pane 面）**：页面内 overlay（.at），图库取
    /api/library/chapter images[]（k/uri 后端单源），正文 img 点击按
    res 定位打开；缩放为字面视口档位（适屏/50/75/92vw——动态 px 类不进
    vue JIT）；保存按钮 → images/save。
  - **EPUB（引擎面）**：adapter 拥有的浮层（engine-adapter viewer，
    vm WebView2 与 vue 宿主容器同一实现，无跨文档轮询）；img 点击 →
    章文档 img 序定位 + `image_open` 事件 POST /api/reader/locator
    （会话级最新事件落 reader-image/<sid>.json，零注释/阅读态写入——
    审计/观测面）；缩放为 fit 相对百分比（+25/−25，适屏/实际尺寸）；
    保存经 /api/library/chapter images[]（按位次映射）取 uri 的 res 段
    → images/save。
- 查看：缩放 +/−、复位/适屏、实际尺寸、图库前后、关闭、计数/题注；
  损坏/越界图具名错误（img_err 面既有诚实拒绝码可见）。
- 保存：`POST /api/library/images/save {book_id, res}` → 受管原件字节复制
  至 `<data>/exports/images/<book_id>-<res>`，读回校验；原图 hash 与原书
  不变（只复制不修改）。
- 查看浮层不抢正文滚轮/IME：浮层为容器内 overlay，滚动/缩放仅作用于
  浮层自身；浮层开启时其控件捕获交互，正文键盘导航不受影响（输入焦点
  守卫沿引擎面键盘通则）。

## 阅读控制与焦点

- 引擎面键盘：ArrowLeft/Right、PageUp/Down 翻页（既有）；**输入焦点守卫**
  ——事件目标为 input/textarea/contenteditable 或 IME 组合中不触发导航。
- 页面面：翻页/章节前后按钮、工具栏/抽屉显隐、快捷键帮助抽屉（列实际
  可达通道：按钮 + 引擎键，不虚标未绑定键）。不绑定 document 全局键盘
  假定原生可用（T-00 裁决沿 002）；快捷键自定义/手柄/实体键非本期。

## 与 FeaturePack 共享面（P-05 边界）

- 显示偏好变更不改书目/source_hash/语义锚；Notes draft_key/generation/
  operation_id 不因字号/排版变更重建；重排/切书/图片模态开闭后共享高亮
  回访仍同原句、未提交输入保留、迟到事件不串书（013 交付面的回归腿）。
- Notes 服务不可用时排版/阅读不受阻断（fp 代理面已有具名信封）；草稿
  走共享适配，Reader 不建第二套保存规则。

## READER-015 字段扩展（SD-01，30 键冻结表）

在上述 20 键基础上新增 10 键，全部仍为 `version=1` 平铺 `values`（不升存储版本；
旧客户端读到未知新键按其严格门具名拒绝，旧 20 键值语义不变、不做强制重写升级）。
当前 `prefs.at` 合法键全集为 30 键：

| 新增键 | 类型/枚举 | 默认 | 面板 | 引擎应用 |
|---|---|---|---|---|
| `text_variant` | `none\|s2t\|t2s` | `none` | 字体 | 显示层文字变体（见映射规则，不改原件） |
| `writing_mode` | `horizontal\|vertical` | `horizontal` | 版面 | `writing-mode: horizontal-tb / vertical-rl !important` |
| `direction` | `ltr\|rtl` | `ltr` | 版面 | `direction: ltr / rtl !important`，并驱动键盘方向对调 |
| `paper_color` | `""` 或 `#RRGGBB`（6 位十六进制） | `""` | 版面 | 非空时正文 `background-color` 与渲染器背景色；取消置 `""` 恢复原值 |
| `ink_color` | `""` 或 `#RRGGBB` | `""` | 字体 | 非空时正文文字前景色（局部样式预览/自定义色可取消还原） |
| `bg_texture` | `none\|grain` | `none` | 版面 | `grain` 叠加内联 CSS 微纹理（纯渐变，无外部图像请求） |
| `ruby_mode` | `show\|hide` | `show` | 字体 | `hide` 时 `rt { display:none !important }`（注音节点保留） |
| `warichu_mode` | `inline\|paren` | `inline` | 字体 | `paren` 时 `.warichu` 前后伪元素加 `（` / `）` |

- `font` 面板键集含 `font_family, cjk_font, font_size, min_font_size, font_weight,
  override_font, text_variant, ruby_mode, warichu_mode, ink_color`；`page` 面板键集含
  `columns, column_gap, margin_*, inline_size, flow, override_layout, writing_mode,
  direction, paper_color, bg_texture`；`paragraph` 面板键集含行距/段距/缩进/字距/词距/
  对齐/断字。分面板重置与删除覆盖沿用「清空覆盖文件即删除文件」合同。
- **真移除规则（V-01 实测门）**：`override_font=false` 时 `prefsCss` 不产出任何
  `font-family` 或 `min-font-size` 正文规则（`@font-face` 声明除外），而非仅去掉
  `!important`；`override_layout=false` 时不产出 `line-height / margin-top /
  margin-bottom / text-indent / word-spacing / letter-spacing / hyphens /
  text-align` 段落规则（`--default-text-align` 亦不输出）。`prefsCss` 每次由
  合并后的完整有效配置整体生成，取消预览只重算 CSS，不写存储、不改书目或定位锚。
- **远程样式阻断**：书内 `@import url(http…)`、外链 `<link rel=stylesheet>` 等远程
  CSS 引用由引擎装载门拒绝/剥离，不向外部主机发起请求；纸色/前景色仅接受 `#RRGGBB`
  字面，不接受 `url(...)` 或脚本表达式。
- **局部样式预览与还原**：自定义前景/背景/纹理变更只进入显示层 CSS；点击还原或删除
  单书覆盖后 `effective` 回落全局/默认，`html/body` 计算背景与文字色恢复原值，零写入
  取消预览由预览副本与应用态分离保证。

## 受管字体扩展：TTC 字面、WOFF2 与回退提示（SD-01）

- 支持扩展名 `.ttf` / `.otf` / `.woff2` / `.ttc`，单文件上限仍为 `20,971,520` 字节
  （20 MiB）。魔数：`0x00010000`、`OTTO`、`true` 为 sfnt；`wOF2` 为 WOFF2；
  `ttcf` 为 TTC 集合头（须含合法 TTC 头与字面表偏移，由原生 `font_engine` 解析）。
- **TTC 字面提取**：TTC 不直接作为浏览器 `@font-face` 源（Chromium OTS 拒绝 `ttcf`
  集合），而是在服务端由 `font_engine` 将所选 `face_index` 的表目录抽出，重建各表
  绝对偏移并复算 OpenType head 校验和，写成独立 sfnt `.ttf` 落受管目录后走统一
  `fonts_import_commit`（≤20 MiB 与魔数复核）。因此前端加载到的是普通 `.ttf`，
  不同 `face_index` 对应各自独立 `font_id` 与真实 family。
- 导入入口：
  - 路径导入（含桌面 FileDialog 选路径）：`POST /api/library/fonts/import-face`
    `{path, face_index}`；`face_index < 0` 或越界（≥ `inspect-face` 返回的 `count`）
    具名 `rejected_bad_font: face index out of range`，不落文件。
  - 路径探测：`POST /api/library/fonts/inspect-face` `{path}` 返回 `{ok, count,
    faces:[{index, family}, ...]}`（非 TTC 时 `count=1`）。
  - 字节上传票据：`POST /api/library/fonts/import {handle}` 支持 `ttf/otf/woff2`
    与 `ttc`（票据上传 `ttc` 默认提取字面 `0` 为独立 TTF）。
  - 整路径快捷导入：`POST /api/library/fonts/import-path` `{path}`（TTC 默认字面 0）。
- `GET /api/reader/fonts/:fid/file` 对 WOFF2 返回 `Content-Type: font/woff2`，对提取
  后的 TTF 返回字体 sfnt MIME。字体移除只删受管副本与登记，不动用户源字体。
- **缺失回退可见**：当 `font_family` 或 `cjk_font` 为 `custom:<fid>` 而对应文件接口
  非 2xx（如文件被移走或删除后偏好仍指向该 id），适配器预检失败并在宿主显示
  `[data-ar-font-warning]`「字体文件缺失，已回退默认字体」，同时 `window.__reader.
  fontWarning` 非空，族链尾部仍带通用族 `serif/sans-serif`；文件恢复或更换字体后提示清除。

## 显示文字变体与原文区间映射（SD-01，V-02 合同）

- `text_variant` 取值 `none | s2t | t2s`，转换器为离线 `opencc-js@1.4.2`
  （`Converter({from:'cn',to:'t'})` / `{from:'t',to:'cn'}`，字典离线内嵌，零网络）。
- **只改文本节点 `Text.data`**：不增删元素、不改属性或 CFI 节点路径；跳过
  `script/style/rt/rp/code/pre/kbd/samp` 及带 `data-ar-no-transform` 的子树。原文节点
  字符串与各文本节点的 UTF-16 原→显偏移表并存；切回 `none` 或适配器销毁时按记录精确
  恢复原文本（V-02 已验证恢复后与初始 `textContent` 字节一致）。
- **批注/选区在原文坐标域计算**：选区产生引文或 CFI 的同步窗口内，先把显示 Range 的
  `(node, offset)` 经偏移表映射回原文 `(node, origOffset)`，临时恢复原节点文本完成
  CFI/逐字 quote/occurrence 计算，并在 `finally` 中恢复显示变体文本；写入服务/共享
  来源的 `quote/context/occurrence` 始终是**原文**，绝不写入繁简转换后的显示字串。
- **歧义拒绝**：位于「长度变化的替换块内部」的边界（非块首/块尾精确锚点）标为
  ambiguous，映射函数返回歧义信号，提示读者重新选择边界，不猜测偏移、不误落第一处。
  前后文上下文亦取自原文窗口，保证 `occurrence`（如第 2 处重复句）与原文一致。
- 直排（`writing_mode=vertical` → `vertical-rl`）与 `direction=rtl` 只改 CSS 与键盘
  方向解释；EPUB 原件 `page-progression-direction` 不改写。RTL/直排下左右方向键的
  对调规则见 [readest-interface-parity](readest-interface-parity.md)（SD-02）。

## 复杂正文内容与离线渲染边界（SD-01，V-03 合同）

由 `reader-rich.js` 在引擎宿主侧提供，全部离线执行，不执行书内脚本：

- **宽表**：宽表本体在正文横向滚动；点击/入口打开隔离的表格局部视图（`role=dialog`），
  保留全部列（末列可达）、支持横向滚动与 TSV 复制（写入剪贴板同时记录
  `lastCopyText` 供核验），关闭后焦点回到原触发元素，原段落位置不变。
- **代码**：Prism 高亮只向 `code` 内插入带 `class="token …"` 的 `<span>`，经
  `sanitizeSpans` 白名单消毒（非 span 拆包、非 `class` 属性剥除），渲染后
  `textContent` 与原代码逐字一致，可正常拖选；不执行代码。
- **公式**：正文原生 `<math>` MathML 保留并随字号缩放；受限 TeX 标记经离线 KaTeX
  渲染为 HTML+MathML 双份语义结构但**视觉只显示一份公式**（隐藏重复读屏文本/原式），
  解析失败或超出受限语法的输入原样显示原式文本并计数 `mathErrors`，不抛出未捕获异常。
- **脚注**：点击文内脚注引用打开浮窗显示目标注文，浮窗打开时记录触发元素，关闭后
  `document.activeElement` 回到原脚注引用，正文选区与原句 CFI 不变。
- **三级目录**：目录抽屉按原书 TOC 的嵌套层级渲染（含三级项，`role=tree/treeitem`
  或缩进层级属性），当前章项标 `aria-current="true"`（或等价当前态属性），点击目录
  项跳转对应 spine/锚点，层级与原书 TOC 结构一致。

## 离线第三方组件登记（SD-01 交付核验）

全部位于 `src/assets/engine-assets/`，逐文件 SHA-256 记入 `manifest.json`（`files`
与 `vendor_015`），来源包与版本记录于 `vendor-015.json`：

| 组件 | 版本 | 许可 | 离线资产与替换边界 |
|---|---|---|---|
| opencc-js（含 OpenCC 字典） | 1.4.2 | MIT AND Apache-2.0 | 自包含 `opencc-full.esm.js`（tarball sha256 `acde2ed4…`）；替换边界 `Converter({from,to})(text)`，仅显示层使用 |
| KaTeX | 0.16.47 | MIT | `katex-reader.esm.js`（esbuild 单文件打包 `katex.min.js`）、`katex.min.css`（`fonts/` 路径扁平化为 `katex-font-*`）、20 个 `KaTeX_*.woff2` 与 `LICENSE-katex.txt`；失败回退原式 |
| Prism | 1.30.0 | MIT | `prism-reader.esm.js`（core + python/rust/sql/typescript/javascript/json，esbuild ESM minify）与 `LICENSE-prism.txt`；仅代码文本着色，不改文本 |

字体引擎（TTC 解析/表提取）使用既有 Rust 字体解析依赖（`src/back/reader_pdf/engine.rs`
`font_engine` 的 `inspect` / `extract:<i>` 操作），未引入新的字体渲染网络依赖。


## READER-020 SD-02 可同步偏好与设备本地保留项

跨设备同步（见 [sync-and-integrations.md](sync-and-integrations.md)）对 `preferences.json` 采用严格允许列表净化（`sync_wire_sanitize("prefs", ...)`）：
- **允许同步（便携阅读偏好）**：`font_size`、`line_height`、`theme`、`text_align`、`margin`、`paragraph_spacing`、`letter_spacing`、`writing_mode`、`cjk_variant`、`page_turn_mode`、`updated_at`。
- **强留本机（禁止出站）**：`viewport_*`、`window_*`、`host_mode`、`managed_path`、`original_path`、`local_path`、`data_root` 以及任何凭据/令牌字段（`auth_*`、`*token*`、`*secret*`、`*password*`、`cred_ref` 等）。
- **冲突决议不覆盖本机排版**：在阅读进度冲突中执行 `take_remote` 时，仅更新章节与段落位置，显式保留本机当前 `font_size` 与 `line_height`。
