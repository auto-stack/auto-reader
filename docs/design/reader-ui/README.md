# AutoReader 阅读界面设计

[打开离线图册](index.html) · [直接看新计划设计](index.html#08-reading) · [统一交互与主题规则](../10-readest-delivery.md)

图册收录 22 张生图设计稿和 22 张实机截图。用上方按钮选择实机、首轮或新计划，左右方向键翻页，点击大图查看原图。新计划可用操作名称放大局部，点“整张”返回。每张图有独立地址。离线复制时请保留整个 `reader-ui` 目录，计划链接依赖仓库相对路径。

## 015～021 的界面设计

2026-12-22。08～14、16～22 每张按左上、右上、左下、右下排列，15 按从左至右排列。十四张四格图与一张竖屏图共 59 个视图，均由内置生图工具生成。见[十五份提示词](plan-prompts.json)。图稿随计划一同评审，尚未实施。

| 设计图 | 视图与操作 | 计划 |
|---|---|---|
| [08 排版与对读](08-reading.png) · [图册](index.html#08-reading) | 直排与版心、双书对照、阅读统计、专注控制 | [READER-015](../../plans/archived/015-reading-and-typography.md) |
| [09 格式与漫画](09-formats.png) · [图册](index.html#09-formats) | 双页漫画、纵向条漫、格式导入、音轨配对 | [READER-016](../../plans/archived/016-document-formats.md) |
| [10 智能助读](10-assist.png) · [图册](index.html#10-assist) | 选词查词、双语与问答、朗读控制、生词复习 | [READER-017](../../plans/archived/017-assisted-reading.md) |
| [11 书库与笔记](11-notebook.png) · [图册](index.html#11-notebook) | 智能书架、跨书搜索、笔记编辑、引文导出 | [READER-018](../../plans/018-library-and-notebook.md) |
| [12 书源与备份](12-sources.png) · [图册](index.html#12-sources) | 导入目录、在线书库、传输队列、恢复预览 | [READER-019](../../plans/019-sources-and-backup.md) |
| [13 同步与冲突](13-sync.png) · [图册](index.html#13-sync) | 服务选择、同步队列、冲突决策、第三方连接 | [READER-020](../../plans/020-sync-and-integrations.md) |
| [14 平台适配](14-platforms.png) · [图册](index.html#14-platforms) | 窄屏书架、夜读、电子墨水、辅助设置 | [READER-021](../../plans/021-platforms-and-parity.md) |
| [15 手机竖屏](15-portrait.png) · [图册](index.html#15-portrait) | 竖屏书架、夜读选区、排版抽屉 | [READER-021](../../plans/021-platforms-and-parity.md) |
| [16 排版细节](16-layout.png) · [图册](index.html#16-layout) | 宽表与公式、跨页标注、纸色编辑、窄窗切书 | [READER-015](../../plans/archived/015-reading-and-typography.md) |
| [17 格式例外](17-import.png) · [图册](index.html#17-import) | 压缩包选书、坏页恢复、网页净化提示、替换音轨 | [READER-016](../../plans/archived/016-document-formats.md) |
| [24 格式补充状态](24-format-states.png) · [图册](index.html#24-format-states) | 纯图像页与能力清单、缺音轨与未配对、版本失配重定位、混合导入逐书回执 | [READER-016](../../plans/archived/016-document-formats.md) |
| [18 助读设置](18-services.png) · [图册](index.html#18-services) | 导入本地词典、发送选区确认、翻译额度、离线语音设置 | [READER-017](../../plans/archived/017-assisted-reading.md) |
| [25 助读补充状态](25-assist-states.png) · [图册](index.html#25-assist-states) | 临时查词与候选词、单段翻译重试与扩范围确认、朗读三态失败、Notes 预览重试与重定位 | [READER-017](../../plans/archived/017-assisted-reading.md) |
| [19 笔记管理](19-notes.png) · [图册](index.html#19-notes) | 元数据差异、批注导入冲突、清除批注确认、交给 Jade | [READER-018](../../plans/018-library-and-notebook.md) |
| [20 传输恢复](20-recovery.png) · [图册](index.html#20-recovery) | 目录授权、取消传输、恢复失败、深色传输队列 | [READER-019](../../plans/019-sources-and-backup.md) |
| [21 设备授权](21-devices.png) · [图册](index.html#21-devices) | 授权范围、同步暂停、失联重试、断开服务 | [READER-020](../../plans/020-sync-and-integrations.md) |
| [23 阅读细节补充](23-reading-states.png) · [图册](index.html#23-reading-states) | 字体字面与简繁方向、专注单源互斥、统计空日与清除确认、跨页拒绝与草稿保留 | [READER-015](../../plans/archived/015-reading-and-typography.md) |
| [22 安装与离线](22-offline.png) · [图册](index.html#22-offline) | 应用锁、离线书架、更新失败、诊断偏好 | [READER-021](../../plans/archived/021-platforms-and-parity.md) |
| [26 互动古籍与学习计划](26-classics-study.png) | 五分钟学习计划与间隔复习、类型化注层与报疑提校、跨书平行引文对读、人物页与《史记》编年时间线三视图 | [READER-023](../../plans/023-interactive-classics-and-study-plan.md) |

**使用规则**　所有界面稿统一放在这里。先在对应计划里引用覆盖该任务的图号和分区，再实现界面。若缺关键状态或要改变布局，先用生图补稿，保留原图，按下一个空闲图号登记生成提示词、图册和计划链接。实机截图放在 `screens/` 并记录版本、视口与任务。统一排版、间距、语义色及返回路径见[设计 10](../10-readest-delivery.md)。

**看图时请注意**　图 08 的日历和统计数字、图 11 的书名作者和摘录均为模拟排版，引用必须来自实际原书。图 09 中的格式错误只表达单项失败。图 12 的恢复和图 13 的冲突在真正提交前须让用户确认。图 14 表达布局层次，手机竖屏比例以图 15 为参考。各图侧栏展示当前任务所需的局部操作，不据此变更全局路由或重复设计不同侧栏。


**图 23 来源说明（2026-12-23 · READER-015）**　图 08 与图 16 已覆盖直排、双书、统计日历、自动滚动、宽表公式、跨页成功浮条、纸色取消/应用与窄窗手动定位。图 23 补齐上述四张未单独呈现的交互状态。当前运行时未向执行代理暴露内置 imagegen 生图工具，为遵守“先设计稿、后写界面”且如实标注来源的规则，本图按 08/16 同一暖纸、松绿、宋体正文与无衬线控件规范，用固定 HTML/CSS 稿经 Playwright Chromium 渲染（1536×1024，2×2 网格），不是 AI 生图。完整 HTML 原型与提示词登记在 `plan-prompts.json` 的 `23-reading-states` 键，实机验收另存产品运行截图，绝不以本原型替代实机结果。图中文字、书名、时长和数量仅为排版示意。

> **图 24 来源说明（2026-12-23 · READER-016 T-01）**　图 09 与图 17 已覆盖漫画双页/条漫、格式导入、音轨配对以及 ZIP 选书、坏页恢复、网页净化提示、替换音轨。图 24 补齐纯图像页能力清单工具裁剪、缺音轨/未配对继续读、parser_version 失配重定位和混合导入逐书回执四个新增状态。当前运行时未向执行代理暴露内置 imagegen 生图工具，按 015 图 23 同一先例用固定 HTML/CSS 稿经 Playwright Chromium 渲染（1536×1024，2×2 网格），不是 AI 生图。原型与说明登记在 plan-prompts.json 的 `24-format-states` 键；实机验收另存产品运行截图，不以本原型替代。

> **图 25 来源说明（2026-12-24 · READER-017）**　图 10 与图 18 已覆盖查词弹层、双语与问答侧栏、朗读播放条、生词复习卡以及词典导入、发送选区确认、翻译额度、离线语音设置。图 25 补齐脚注临时查词禁用存来源、无匹配候选词、单段翻译失败仅重试、防剧透问答无依据与显式扩大范围确认、朗读三类具名异常（`voice_unavailable` / `audio_permission_denied` 或 `audio_device_unavailable` / `audio_missing`）与 016 音轨丢失位置保留、Notes 分栏预览与断连沿用同一意图重试、原书修订需重新定位保留摘录共四组补充状态。当前运行时未向执行代理暴露内置 imagegen 生图工具，按 015 图 23 与 016 图 24 先例用固定 HTML/CSS 稿经 Playwright Chromium 渲染（1536×1024，2×2 网格），不是 AI 生图。原型渲染说明登记在 `plan-prompts.json` 的 `25-assist-states` 键；实机验收另存产品运行截图并成对核查，不以本原型替代实机结果。

> **图 26 来源说明（2026-12-26 · READER-023）**　图 26 覆盖 Stage 3「古籍研读」四组核心界面：五分钟学习计划与 SM-2 四档回忆复习、互动类型化古籍注层与报疑提校（《静夜思》`看`/`明` 异文对照）、跨书平行引文双向对读（《棋经十三篇》↔《孙子兵法》）、人物页与《史记》编年时间线三视图（`按原书 / 按人物 / 按时间`）。内置 `gemini-nano-banana-3` 生图服务返回 HTTP 503 容量不足，按 015 图 23、016 图 24 与 017 图 25 同一先例，用固定 HTML/CSS 稿经 Playwright Chromium 渲染（1536×1024，2×2 网格），不是 AI 生图，也不替代实机验收截图。

## 首轮设计与实机对照

实机截图来自 012 与已交付的 014 的联合开发版本。书架、详情、偏好、古籍与 PDF 来自 Reader 实际页面，选区和冷回访来自桌面文档窗口。截图取自不同轮次的隔离测试书库，EPUB 在翻页动画结束后截取。主界面沿用 Auto 主题默认紫色，独立文档和卡片使用松绿。主干已交付 014、整套改版和 PDF，双端证据见 [012 归档](../../plans/archived/012-pdf-product-reading-and-page-locators.md)。

这组设计稿用于确定排版、导航和操作层次。图中书名、正文、封面、进度与数量仅作排版示意，正式界面从本地书库、当前版本和阅读位置取值。界面只展示可用操作。效果图不能替代产品截图或验收结果。

2026-12-20 更新。书架、列表、选择、长书名、TXT、Markdown 与古籍来自 a584719 生成的四页应用。TXT 和 Markdown 用临时中文短文复核左对齐与单章章序。375 像素宽的古籍工具栏五个操作在同一行。PDF 窄屏和双页取自 b6bcd98 的应用加 5833584 的文档宿主。另保留之前的 EPUB、共享笔记、偏好设置与 PDF 任务截图。每张图只代表当时的可见状态，性能与验收以 [012 的复验记录](../../plans/archived/012-pdf-product-reading-and-page-locators.md)为准。

| 设计稿 | 界面与操作 |
|---|---|
| [书架](01-library.png) | 封面网格、书名与作者、搜索、排序、筛选、导入入口 |
| [书库各状态](02-library-states.png) | 详情、章节、编辑、列表、多选、确认、空库、导入反馈 |
| [正文](03-reading.png) | 文本与 EPUB、章节目录、选区、进度与导航 |
| [阅读工具](04-tools.png) | 搜索、标注、共享笔记、字体、排版和偏好设置 |
| [PDF](05-pdf.png) | 缩略图、目录、跳页、缩放、阅读模式和笔记 |
| [古籍](06-classics.png) | 章节通读、切卡、引用和回到原文 |
| [窄屏与夜读](07-night.png) | 小屏书架、夜间阅读和插图查看 |

## 实现原则

让封面和正文主导页面。在书架突出导入和搜索，筛选和管理操作退到第二层。进入阅读时保留返回路径，专属格式使用各自的工具。窄屏允许工具行换行，抽屉限制在可视区内。使用 Auto 主题的语义颜色，保留宿主明暗和用户的书级偏好。独立阅读面以暖纸、墨色与松绿为默认参考，琥珀色用于高亮。错误、选中和不可用状态同时使用文字或形状识别。

由内置 imagegen 生成。[七张原始提示词](prompts.json) · [空书架山水、松鹤、青山、梅枝四张插画提示词](illustrations.json)
