# reader/reading-preferences（SD-01，READER-010 提案）

状态：proposed · 2026-11-17（READER-010 T-01 冻结；merge 时随交付发布为
canonical）。范围：阅读排版/字体偏好的版本化存储、作用域解析、旧字段兼容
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

## 各格式的排版入口（READER-012 r2 提案）

[`reading_page.at`](../../../src/front/pages/reading_page.at)按格式决定“Aa”抽屉中的控件。

| 格式 | 可见选项 | 生效与恢复 |
|---|---|---|
| TXT、Markdown | 正文字号（小号、中号、大号）、行间距（紧凑、舒适）、栏宽（窄、中、宽）、纸张颜色（亮、米、暗） | 当次阅读立即更新正文样式。真实书通过 `/api/library/progress` 将四个枚举与当前阅读位置一并保存。隐藏 EPUB 专属的字体、段落、版面和作用域控件 |
| EPUB | 字体、段落、版面、本书覆盖、全局默认及分面板重置，保留栏宽与纸张颜色 | 引擎继续接收 `prefs` 与 `settings`。行距、段距、缩进在界面显示为存储整数除以 10 后的一位小数。默认值 16、10、0 对应 1.6、1.0em、0.0em，存储值不变 |
| PDF 试验 | 专用缩放、单双页、手型和选区工具，隐藏“Aa” | 文件保持固定版式。阅读进度、缩放和分页模式见 [PDF 阅读规范](pdf-reading.md) |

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
