# readest-interface-parity
状态：delivered · 2026-11-05 · 来源 [READER-008](../../plans/archived/008-readest-workspace-and-library-parity.md)（[design03 §7](../../design/03-readest-workspace-and-library.md)）。2026-12-23 追加 READER-015 SD-02 增量（见文末，已随 015 交付发布）。

READER-012 的 PDF 工作区和按格式排版见文末。早期版本记录仅说明各自范围。

## 参考冻结
Readest v0.12.16 portable（SHA256 683a620d…）+ v4 全隔离配方（env 重定向 + 代理黑洞）。参考状态表 S01～S12+窄屏变体（design03 §7.3）。判据：区域/相对尺寸±10%/文本语义/真实任务（不设全屏像素比）。

## 阅读工作区（007 交付 + 008 验证）
统一阅读工作区：工具栏（←/搜索/注释/Aa 排版/Contents 目录）、EPUB 引擎双栏渲染、进度条+翻页、四抽屉、选区→批注、返回书架保留上下文。

## 视口/主题
宽 1200×800 网格三列 / 窄 480×900 响应式折叠。暗色 = 主题 token 切换（follow 宿主 family+mode，独立默认 light——PLAN-059 合同）。正文阅读偏好（light/sepia/dark）与壳策略分清（007 交付）。

## pending（桌面锁屏环境限制——非实现缺陷）
W-01 S02~S12 Readest 交互参考态采集；W-04 1000 样本压测；W-08 IME/键盘/系统无障碍；W-11 参考状态视觉对照；W-12 变异→还原。驱动脚本就绪（plan-artifacts/reader-008/t03/）。

## Delivery state at READER-009 r4 closure (2026-11-14)

Reference binding re-verified on the 009 cohort: Readest v0.12.16 portable
SHA256 `683a620d…65f74` (92852224 B) plus the full 26-screen named inventory
under `plan-artifacts/reader-008/ref/screens/` (isolated portable fs_scope,
offline capture — updater endpoints failed during collection). Visual matrix
delivery state: S01–S12 light variants plus all narrow-light states pass; every
dark variant, S11 (selection popups) and S08-dark remain registered as
re-parented obligations in READER-009 §12.2 — dark rides the host family+mode
theme seed chain (auto-ui), S11 rides the annotation/selection plan (011). The
S08 light import-feedback state is driven and asserted through the native
FileDialog component channel (W-11 harness section).

## 排版/图片/控制界面对齐（READER-010 SD-03 交付态 2026-11-17）

- 排版抽屉重构为三面板 + 作用域：字体（衬线/无衬线/等宽槽、字号/最小
  字号/字重步进、覆盖出版方字体、受管字体导入与行内选择/移除）、段落
  （行距/段距/字距/词距/缩进步进、两端对齐/连字符）、版面（1/2/4 栏、
  分页/滚动、四边边距/栏距/行宽、覆盖出版方排版）；本书覆盖/全局默认
  作用域切换与分面板/整体重置（回归全局层）。阅读主题与 TXT/MD 栏宽
  沿既有行（阅读态承载，壳分层不变）。
- 顶栏新增 ？ 帮助抽屉：列实际可达通道（引擎面翻页键+输入守卫、按钮
  面、正文中交互），不虚标未绑定键；快捷键自定义/手柄/实体键仍非本期。
- TXT/MD 图片行移出可点击段落（点击只开查看浮层）；TXT/MD 浮层=适屏/
  50/75/92vw 字面档位 + 图库前后 + 受控保存；EPUB 引擎面浮层由 adapter
  承担（同能力，zoom 为 fit 相对百分比 + 实际尺寸徽标语义）。
- 参考状态锚：docs/design/04-readest-follow-on-program.md §6.3（ViewSettings
  字段源、getFontStyles/getParagraphLayoutStyles CSS 语义、ImageViewer、
  面板控件清单）；本计划新增冻结状态 = 三面板展开/更改/重置、缺字体
  错误、图片浮层、帮助抽屉、覆盖开关两态、冷重启恢复（门证据
  verify_reading_preferences.vue exit0 28/28 + vm exit0 数据面）。
- 原生窗口（`auto run -r vm`）为 iced 渲染、**不含浏览器**：auto-ui-runtime 的
  doc-surface（wry/WebView2）模块由 `doc-surface` 特性门控，缺省构建不编译、全仓无
  启用方——EPUB 引擎面在该窗口内无对应能力，vm profile 引擎 UI 腿以**平台边界**记
  SKIP（verify_local vm 先例；用户裁定 2026-11-28），vue profile 全绿承担同一
  adapter/命令链；原生面自动化归后继。

## 标注/检索/导出交互对齐（READER-011 SD-04 交付态 2026-11-28，work 沉淀）

范围：Readest v0.12.16 的 HighlightOptions / SearchOptions / 导出对话框 / BooknoteView /
Notebook 在本产品的**实际子集**；未到达的参考状态逐项列出，不把子集记为整行完整。

| 参考状态 | 本产品 | 证据 |
|---|---|---|
| 三式标注（highlight/underline/squiggly） | 已到：对话框内三式按钮 | verify_notebook_interop N-01.vue-create |
| 五预设色 + 自定义色 | 已到：五色按钮 + `#rrggbb` 输入（Readest 为色点条与长按标签预览——形态不同） | N-01.vue-create |
| 选区工具条跟随选区浮现 | 已到（子集）：浮条 = 复制 + 三式 + 五色，点样式即创建并落墨；搜索/词典/翻译/朗读/校对、长按色标签预览、「应用到全书」**未到** | N-01.vue-selbar |
| 相交/跨段范围 | 已到（引擎选区） | N-01.vue-intersect / crosspara |
| 重排、重启后 overlay 恢复、删除不复活 | 已到（vue 轨） | N-01.vue-reflow / cold / noresurrect |
| 编辑样式后 overlay 更新 | 已到：抽屉里改样式即对新样式重绘，无需整页重载 | N-01.vue-style-edit-overlay |
| 注释抽屉按章分组、按颜色/样式筛选 | **未到**：卡片显示样式标签，无筛选器 | — |
| 检索：整书/章域、包含/整词、区分大小写 | 已到（Readest 另有正则/邻近词、变音符——本期非目标） | N-03.vue-* |
| 检索结果分组与可定位命中 | 部分：结果行可点击跳章；未按章分组、不高亮命中处 | N-03.vue-jump |
| 跨书笔记检索 | 已到（子集）：「共同笔记」抽屉内按关键词检索授权范围内全部书的笔记（题名/正文/标签子串）；越权书不出现；无分组/筛选 | N-03.vue-crossbook-search |
| 导出 md/txt/json | 已到（Readest 的模板、封面、深链等选项为非目标）；json 附带共享笔记快照并如实标注其状态 | N-04.vue-export-* |
| 导入（Readest 原生 JSON） | **未到且非兼容**：仅本应用 JSON 回导；Readest 格式按未知 schema 拒绝 | N-04.vue-import-reject |
| 本应用 JSON 回导（含共享笔记） | 已到：冲突跳过/覆盖两个明确选择；共享条目按逐条回执如实汇总（不显示虚假「完成」） | N-04.vue-import-restore / import-conflict / import-shared-summary |
| Notebook（摘录、编辑、自动保存、标签） | 已到（子集）：「共同笔记」抽屉 = 本书共享笔记 + 共享编辑器 + 受限 Markdown 预览 + 自动保存/检查点/冲突 Rebase + 标签 + 来源状态 + 删除/恢复；多标签页式 Notebook 容器与摘录分组**未到** | N-02.vue-* |

双轨：以上“已到”项界面证据均来自 vue 轨；vm 轨（原生窗口，不含浏览器）引擎面界面腿
为平台边界具名 SKIP，后端断言与 N-05 API 腿两 profile 同跑。

## PDF 工作区与按格式排版（READER-012 r2 · SD-04）

本节对应 AC-01、AC-04、AC-06。参考 Readest v0.12.16 的 RDT-C04-006、C04-015、
C02-028、C02-038 及 [后继批次设计](../../design/04-readest-follow-on-program.md)
列出的格式复用子项。PDF 默认启用。数据与支持范围见 [PDF 阅读规范](pdf-reading.md)。

| 界面 | 当前交互 | 待在 Vue 和原生产品窗口分别核对 |
|---|---|---|
| 书架、详情与返回 | 书架点书和详情“继续阅读”走 `/chapter/0`，恢复最近物理页，无记录时打开首页。详情的具体页项走 `/chapter/N`，优先打开所选页 | 校验四种格式混排，重开后页码、缩放和书签一致。点击“← 书架”应关闭对应会话 |
| 阅读区 | [阅读页](../../../src/front/pages/reading_page.at)为 PDF 挂载独立 `doc-surface`，隐藏通用章节与排版工具。Vue 通过 [适配器](../../../src/front/engine_host.ts) 绑定同会话的内嵌页 | 真实页面像素与文本层对齐。快速切书和同书双开时没有串页，挂载失败有反馈 |
| 缩略图、目录与书签 | 缩略图每组最多 8 页。目录读取文件内目标，缺目录时提示使用缩略图。页码从 1 起，文件页标签单独显示 | 点缩略图、目录条目、页书签和直接输入页码应到达同一物理页。越界时保留当前页 |
| 缩放与分页 | 适页、适宽以及 50%、75%、100%、125%、150%、200%、300%。支持 Ctrl 加滚轮切换数值档。双页显示指定页和下一页，末页可单独显示 | 核对横竖页面比例、原件旋转、双页间距和进度。进度按最后可见页计算，书签作用于当前组首页。手型下拖动平移，关闭手型后恢复文本选择 |
| 查找 | 搜索单页内的连续文本，逐页查找整本书，忽略大小写，支持上一个和下一个结果 | 核对当前命中的文字、页码和高亮。查询框上限 100 个字符，每页文本上限 64 KiB，结果最多 200 项。每页结束检查 6 秒搜索预算，达到限制显示部分结果 |
| 扫描页 | 可见页均无正文时隐藏“批注所选”。单页无文本文件还隐藏搜索。多页书保留全书查找，整书无文本时反馈“无文本” | 用纯图像页、混合书与可选文字页对照。图像页允许页书签，不生成文字摘录 |
| 笔记 | 单页选区经原件核验后进入编辑器。显示页码、摘录与可编辑正文，列表支持回访、编辑和移至回收站 | 拖选同页第二处重复句，在 Notes 主界面改文后重开 Reader，核对 [同一来源和新修订](reading-annotations.md) |
| 旧格式对照 | TXT 和 Markdown 只列实际生效的字号、行距、栏宽、纸色。EPUB 保留重排面板 | 按 [阅读偏好](reading-preferences.md) 核对收起、重开、默认值和书级覆盖，确认旧书位置与标注仍可回访 |

### 视口、输入与错误状态

[PDF 宿主页样式](../../../src/assets/engine-assets/pdf-host.css)以文档视口宽度为准。
初始宽度至少 1100px 时展开导航，至少 1180px 时默认展开可用的搜索栏，右侧笔记占用独立列。
880px 及以下导航覆盖正文，跳页后收起。538px 及以下页码组单独成行。
宿主页按 `prefers-color-scheme` 改变工具与背景，页面画布保持白底。
验收应同时观察应用外壳、文档工具和页面本身，单独核对浅色、暗色、宽屏与窄屏。

正文焦点下左右方向键和 PageUp、PageDown 翻页，Ctrl 或 Cmd 加 F 打开可用的搜索栏。
搜索框内 Enter 转下一处，Shift 加 Enter 转上一处。Esc 依次优先关闭笔记、搜索、左侧导航。
输入框、下拉框和输入法组合期间不触发阅读翻页。

Vue 等待文档挂载的请求保留 1200 毫秒，PDF 宿主页首次装载超时为 8 秒。
宿主页经 `request` 发送的单次 API 请求超时为 6 秒，此限制不等于整书渲染时间。
初次装载失败时显示错误并停用工具。页状态损坏时应可继续浏览并保留原记录。
各项验收应记录实际输入、视口、主题、截图、页面几何和独立读回结果。
服务探针、宿主页和产品窗口的结果分开记录。

## 快捷键、专注、沉浸与续读界面对齐（READER-015 SD-02，T-03）

参考 Readest v0.12.16 `KeyboardShortcutsSettings`、`useShortcuts/processKeyEvent`、
`readingRuler`、`useParagraphMode`、`RSVPOverlay`、`useAutoScroll`、`StickyProgressBar`
与书架 `openLastBooks` 分支；只交付下表 Reader 子集，不整行自动标完成。

| 能力 | Reader 实现与差异 | 验证 |
|---|---|---|
| 快捷键动作表与设置页 | 8 个动作固定 ID：`next_page, prev_page, page_down, page_up, toggle_auto_scroll, toggle_focus, toggle_ruler, pause_auto`。默认键依次为 `ArrowRight, ArrowLeft, PageDown, PageUp, a, f, r, p`。持久化于 `<data>/keybindings.json`（`version=1` 全量 8 项，`write_with_backup` 写入）。`GET /api/reader/keybindings` 返回 `{ok, source, corrupted, bindings}`：`source` 在无文件时为 `default`、存在合法文件时为 `custom`（`reset` 写回默认内容后文件仍在，故 `source` 为 `custom` 但 `bindings` 与默认逐项一致）；损坏或非法文件返回 `source:"fallback", corrupted:true` 和完整默认表，不静默半绑定。`settings.at` 设置页展示 8 行当前绑定按钮：点击行末键按钮选中动作（同步 handler 立即提交模型并显示候选键面板，避免 suspending Promise 阻塞模型回写），再点击候选键调用 `/api/reader/keybindings/set` 同步写入；表面端通过真实键盘事件与重绑后的绑定表验证新键生效 | V-04a 双 profile 服务+表面腿；`vue` 另测设置页 UI |
| 冲突、交换与还原 | 单字符键按小写归一判冲突，修饰键 `ctrl/alt` 必须一致。冲突且 `replace=false` 返回 `{ok:false, error:"binding_conflict", conflict_action}` 且零写入。`replace=true` **交换**目标动作与被占动作的旧组合键（8 个动作始终全部有键且无重复组合），不会留下无绑定动作或产生隐式回退冲突。`reset` `action=""` 全部还原默认，`action=<id>` 单动作还原并与现键交换避免冲突。设置页冲突横幅显示冲突动作名，提供「交换并替换」和「取消」 | V-04a |
| 输入、IME、选区与拖图优先 | `reader-focus.js` `resolveKeyAction` 与 `handleKey`：输入框/文本域/下拉/contenteditable 目标、IME `isComposing` 或 `keyCode==229` 不触发；非 Shift 下非折叠选区存在时方向键不翻页（留给选区扩展/原生选择），`e.defaultPrevented` 时不重复处理。EPUB `onKey` 与 PDF 按键处理共用 `reader-focus.js` 的 `resolveKeyAction` 与 `FALLBACK_BINDINGS`（PDF 动态导入或同源预取绑定表），不存在两套不一致动作解析 | V-04a |
| 书写方向与翻页方向键 | 正文计算样式 `direction: rtl`（含 `direction` 偏好 `rtl`、直排 RTL 或 RTL 样本）时，`ArrowLeft` 执行逻辑 `next_page`、`ArrowRight` 执行逻辑 `prev_page`；LTR 恢复 `ArrowLeft=prev_page, ArrowRight=next_page`；`PageUp/PageDown` 语义不随方向对调；用户把方向键显式绑到非翻页动作时按用户绑定执行不强制对调 | V-02c（LTR/RTL 双向断言） |
| 专注推进源互斥 | 模式集合 `none / ruler / paragraph / rsvp / autoscroll`，任一时刻只有一个 `mode`；切换模式先 `clearInterval` 清空全部计时器再按新模式至多启动一个 `setInterval`（`activeTimers ≤ 1`）。标尺模式静态贴合可见文本行框（`computeLineBoxes` 由真实段落 `Range.getClientRects` 行框计算，重排后 `refreshRuler` 按最近行框重锚），行框数 >0 且无计时器。逐段模式 `.ar-cur` 高亮当前段、`.ar-dim` 弱化其余段并随计时推进；速读模式宿主顶部浮层显示原文 token 与序号（token 文本取自原文 `body.textContent` 显示文本只读，不改文档）。自动滚动按 `speed` 调速。`none` 清空计时器、隐藏标尺/速读浮层并清除全部 `.ar-dim/.ar-cur` 类 | V-04b |
| 暂停、朗读接管与隐藏停止 | `pause_auto` 键或「暂停」动作暂停当前推进（`paused:true` 且计时器清零）；朗读接管事件 `window` `ar:tts-start` 先置 `lastTtsPreempted=true` 并暂停推进清零计时器；`document.visibilitychange` 非 visible、`pagehide` 立即停止计时器（`lastReason` 分别为 `hidden`/`pagehide`）。恢复显式调用 `resume()` 才重启单计时器 | V-04b |
| 沉浸模式与退出 | 进入沉浸（`f` 默认键或「沉浸」按钮或命令 `focus` `immersive_on`）设置宿主 `data-ar-immersive="true"` 并显示底部状态条：章节/页标题、章刻度或进度百分比、剩余量，以及退出按钮 `[data-ar-immersive-exit]`（文案 `退出`）。**系统时间/电量等不可用字段留空**（`[data-ar-clock]`、`[data-ar-battery]` 文本恒为 `""`），不伪造读数。退出按钮点击或 `immersive_off` 恢复普通阅读。宿主外壳与正文纸色分层沿用主题合同，未将整条 C02 行标为全完成 | V-04b（EPUB 与 PDF 两侧均有退出按钮） |
| 续读与书已移除 | `focus-prefs.json` 存 `{version:1, resume_last_book, last_book_id, auto_speed(1..120), immersive}`，`GET/POST /api/reader/focus/prefs`。每次经 `/api/reader/epub/open` 或 `/api/reader/pdf/open` 成功开书由服务端更新 `last_book_id`。`resume_last_book=true` 时书架 `.Init` 读取偏好并先查询 `/api/library/books/<last_book_id>` 确认书仍存在：存在则按格式跳 `/book/<id>/chapter/1`（PDF 为 `/chapter/0`）；不存在或查询失败则**留在书架**、经 POST 清空 `last_book_id`、不跳转不循环。Web 轨用 `sessionStorage` 键 `ar-015-resume-done` 保证同一浏览器会话内自动续读只尝试一次（从正文返回书架不弹回） | V-04b（`vue` 含自动跳转、不存在书与实删书不循环三场景；`vm` 核验偏好持久化与真实表面链路） |
| 阅读页专注控制入口 | `reading_page.at` 引擎区新增「标尺 / 逐段 / 速读 / 自动滚动 / 暂停推进 / 沉浸 / 退出沉浸」按钮，经 `/api/reader/command/focus` 将 `{mode}` 以 `op="focus"` 入会话命令队列，EPUB 适配器 `execCmd` 与 PDF 宿主页命令轮询各自消费并只作用于本表面会话；`dual-host.html` 亦可经 `/api/reader/pane/command` 下发 `focus` | V-04b、V-05b |

## READER-016 SD-05 漫画、多格式与音轨配对接口状态

- 书架导入：浏览器 `input.accept` 与桌面 `FileDialog` filters 公布与 `uploads.valid_name` 相同的扩展列表。多书 ZIP 显示勾选面板（成员名/格式摘要 + 每行一个成员的可编辑选择 + 全选/清空/导入选中/取消），逐成员显示“已导入/已存在（重复）/导入失败：原因”，取消显示“未导入”说明；失败码（DRM、越界成员、炸弹超限等）直接显示原因而不伪装成功。
- 阅读工作区：非 EPUB 的新格式进入 015 阅读壳文档表面；`engine-adapter` 在表面内呈现按能力清单裁剪的操作——漫画（CBZ/CBR）工具条含单页、双页、条漫、装订方向（RTL/LTR）、缩放/适屏、页书签、缩略图、重试本页、跳过/下一页、上一页及当前原始页/总页/模式/书签数文本徽标，纯图像页不出现文字选区浮条与文字批注入口；文本新格式保留原有选区高亮浮条与阅读页操作；HTML/MHTML 表面左下角显示净化说明横幅（内容来自 `/api/reader/web-sanitize` 真实统计与类别解释）。
- 有声书配对：EPUB 表面左下工具区（格式徽标上方，`left:12px; bottom:64px`）提供“有声书配对”入口与对话框；入口仅 EPUB 挂载且 `z-index:20` 低于 015 样式抽屉 `z-30`，不遮挡抽屉作用域按钮，抽屉打开时抽屉控件优先命中。支持本地路径列表与浏览器文件选择上传（流式音频票据）、音轨探测（时长与音章数）、书章与音章锚下拉选择、映射预览（含未配对书章与多余音章提示）、换轨前 `<audio controls>` 原生试听、确认生效、取消保留原映射、解除本章/全部以及缺失音轨红色状态提示；面板文案明确“取消保留原映射”“解除不动用户原件”“音轨缺失仍可继续阅读”。
- 视口/主题/键盘与实机证据：漫画与文本/配对表面覆盖 1200×800、480×900 与 375 宽度，明暗设置经 015 会话设置命令应用且不改变当前位置；输入框/文本域聚焦时 ArrowRight 不翻页。两端实机截图、任务读回与独立复审证据见 `docs/reports/reader-016.md`（含工作阶段与复审后修复实测数据）。能力未覆盖项明确不在 UI 冒称：网络播客/OPDS 在线流（019/020）、TTS 合成语音与播放进度跟随/睡眠定时（017）、Notes 未授权新类型共享正文（本地草稿保留）。

## READER-017 SD-04 助读动作、窄屏、禁止态与恢复实证

状态：current-state · 2026-12-24 · 主责计划 [READER-017](../../plans/archived/017-assisted-reading.md)。参考基准为 Readest v0.12.16（固定提交 `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3`）的 `Annotator` 浮条、`DictionaryResultsView`、`FootnotePopup`、`TranslatorPopup` 与词典/服务设置分组；以下为 Reader 自有视觉 token 下的真实交付子集与实机证据，不借对齐之名标全量完成。

| 范畴 | 当前界面与行为 | 实证 |
|---|---|---|
| 选区浮条与查词卡 | EPUB 选区浮条在复制/高亮等既有按钮旁提供 `[data-sb-assist="lookup"]`、`[data-sb-assist="translate"]`、`[data-sb-assist="read"]`。查词卡 `[data-assist-panel]` 展示查询词、本地多源词条（音标/释义/词形来源）、在线源逐源状态、候选词按钮（`[data-suggest-word]`）、发音代理与底部来源状态徽标（`[data-source-verified]` / `data-save-source-enabled`）及「加入生词本」「写笔记」。面板关闭用 `display:none` 保留容器而非销毁节点，Escape 或「×」关闭并归还焦点（`__readerAssistPanelOpen:false`） | V-01b、V-02f、V-07c |
| PDF 查词与双语旁栏 | PDF 宿主页工具条含 `#assist-dict`/`#assist-tr`/`#assist-tts`（无核验文字选区时 `disabled`）与 `#assist-bi`；查词卡在 `#assist-pdf-panel-wrap [data-assist-panel]` 渲染，PDF range 原件复核通过显示 `source_verified:true` 与禁用存来源说明；双语写入右侧旁栏 `#assist-pdf-side`（`hidden` 切换、`aria-pressed` 同步），不改 PDF 文字层 span | V-01d |
| 阅读壳助读抽屉 | 阅读页顶栏 `#as-top-toggle` 开关助读面板；四 tab `#as-tab-lookup`/`#as-tab-qa`/`#as-tab-tts`/`#as-tab-vocab` 切换对应 `#as-pane-*`。查词 tab 支持手动词输入、显式来源提案读入与候选点击；生词 tab 含闪卡（`#as-flash-word-box`、`#as-flash-meaning-box`）、揭示、复习评分与「写笔记→预览（`#as-note-preview-box`）→确认」流程；问答 tab 含范围徽标、引文按钮与扩范围二次确认按钮组 | V-04b、V-04d、V-06d |
| 助读设置四卡 | `/#/settings` 内 `#assist-set-dict-card`（路径输入、格式循环、导入/坏包拒绝状态、启停/卸载）、`#assist-set-consent-card`（目标源选择、仅发选区勾选、发送预览含接收方 host、取消、允许一次签发 `g-` 令牌、用此授权查询一次与重放拒绝）、`#assist-set-quota-card`（月度额度与用量读回/重置）与 `#assist-set-voice-card`（系统声音选择、语速/睡眠、试听 WAV 状态与 `<audio>` src）。已装部数文本在导入后读回正确（修复前端 move 后再读 `drows.len()` 得到 0 的问题） | V-02f、V-07b |
| 网络与来源禁止态 | 网络默认关闭时本地词典仍出词条，在线源显示 `network_disabled`/`provider_not_authorized`（未外发）及「重试此源」「外发授权确认」。未核验来源显示「临时查词 · 禁用存来源（原因）」并禁用加生词/写笔记按钮。坏词典包 UI 显示「导入被拒：<code>」与「原词库未改动」，词典数不变。一次性令牌首次使用与重放二次使用 UI 状态明确不同（重放被拒） | V-01c、V-01d、V-02f、V-02c |
| 翻译失败/重试/防剧透扩范围禁止态 | 单句翻译失败卡保留原文与 `翻译未成功（原文已保留）` 和「仅重试该段」，清除上游故障后点重试成功显示译文。无证据问答只显示「未找到」类无依据提示与「扩范围」入口；点「扩范围」仅弹出确认按钮而不立即查询未读章，点确认后才检索扩大范围并出现可点引文按钮 | V-03e、V-04d |
| 朗读三态失败与恢复 | `audio_permission_denied`、`voice_unavailable`、`audio_device_unavailable`、`audio_missing` 均进入 `error` 态，`playing=false`、音频 `paused`、高亮清零，不出现假播放；语速经 `playbackRate` 即时变化；睡眠计时停止后声道清空且无残留高亮。停止按钮清空 `src` 与 Overlayer/临时高亮且批注数不变 | V-05a、V-05b、V-05e、V-05f |
| 一键清理、切书与会话撤销恢复 | 后端 `/api/reader/assist/command` 下发 `assist_clear` 后前端 `pollOnce` 消费：停播（`stopped`）、关闭查词面板（`__readerAssistPanelOpen:false`）、清双语 `data-assist-trans`/`data-assist-trans-error`、清临时高亮。会话从服务端 `sessions.json` 移除后 `GET /api/reader/command` 返回 `active:false`，适配器置 `window.__reader.disposed === true` 并 `assist017.dispose()` 释放面板/高亮/定时器，之后 `pollOnce()` 返回 `disposed:true` | V-07c |
| 窄屏 375×812、明暗与草稿保护 | 1200×800 下抽屉「×」关闭按钮矩形在视口内且 `elementFromPoint` 中心自命中，`dark` 主题经真实 015 会话命令（`theme:"dark"`）与根 `dark` 类同步生效；QA 未提交草稿跨「生词本→问答」tab 往返保留，输入框内四个方向键不翻页不改草稿。375×812 下抽屉关闭按钮仍在视口内且自命中可点，点击后抽屉收起；375×812 设置页助读四卡单列排布不横向溢出，词典/授权/额度/语音控件可见可用 | V-07a、V-07b |

- **实机截图**：V-01b/c/d/e/g、V-02f、V-03b/e、V-04b/d、V-05a/b/d/e/f、V-06d、V-07a/b/c 在各叶目录 `screenshots/` 保存当前表面 PNG（含 `-vue`/`-vm` 后缀）并计算 SHA-256；代表性固化截图及哈希列于 `docs/reports/reader-017.md` 与 `docs/plans/evidence/017/`。
- **未闭合对齐边界**：Readest 桌面参考端全量 S01～S12 视觉采集/锁屏环境参考态对照仍为 008 起在案遗留项，017 不以本机 Chromium/AV WebView2 实机截图冒充 Readest 参考端像素对齐；词镜（ruby 注释/CEFR）与移动锁屏/车载播放条不在本期界面内。


## READER-018 SD-05 书库与笔记新增界面状态、失败与实机依据（部分）

以下 2026-12-25 增量进入界面（Vue Chromium 实机 + 部分 scratch 截图）：

| 表面 | 新状态/失败 | 实机 |
|---|---|---|
| 书架 | 头部「次排序」按钮、主排序标签、智能书架规则行（`智能书架：<name>` + 命中数）、「刷新元数据」提示行；隐藏封面网格/列表文字卡一致；「跨书搜索」按钮/输入/结果列表/摘要行（已检索 N 本 · 命中 X 处 · 跳过 M 本）及跳转 | t01-smoke、t02-smoke、t02-detail-smoke、t03-smoke、t06 UI scratch |
| 详情 | 元数据行（丛书/序/出版/页/字）、编辑元数据、替换/移除封面、隐藏/显示封面、导出原书；导出回执、隐藏后显示封面与 store.Reload | t02-detail-smoke |
| 阅读页注释抽屉 | 摘录 kind、类型/颜色筛选、上一条/下一条、清除批注与确认（取消/确认）、外部格式预览/导入（skip/replace），并保留旧导出/回导 | t04-annclear-smoke、t06-exchange-ui-smoke |
| 阅读页笔记本 | 来源状态四态文案（来源批注在架/来自原文/来源批注已删除（笔记保留）/来源状态无法核对）；旧笔记首次缺匹配 → unknown | 仅 API/无冷真实 Notes UI 证据，见下 |
| 视口 | 1200×800 与 375×812 书架页无 document 级横向溢出；md 阅读页可加载正文 | gate V-07（`docs/plans/evidence/018/gate-prelim-r2/` 截图） |

## READER-018 终版依据（2026-12-25）

- 书架：13 主排序 + 次排序 + 智能书架规则 + 批量撤回（`UndoLastBatch`）+ 跨书高级搜索模式切换（字面/正则/近似/忽略变音）及跳过书目原因渲染；`V-01c`–`V-01k`、`V-03b`、`V-03c` 覆盖。
- 详情：元数据编辑/导出原书/隐藏封面/「联网查找元数据（需确认）」候选列表、外部链接只读预览与逐字段应用（保留人工覆盖）；`V-02`、`V-02b` 覆盖。
- 阅读页注释抽屉：摘录/筛选/上下条实点/确认清除/单事务跨章范围替换/多歧义累计选择与冲突策略切换/HTML 与 PNG 引文卡按钮；`V-04`–`V-04d`、`V-06`–`V-06e` 覆盖。
- 阅读页共享笔记抽屉：授权检索/点击打开/外部冲突 `Conflict` 截图与 `Rebase` 解决截图/多页签切换草稿保护/策略撤权横幅零泄露/「交给 Jade → 取消/确认 → 回执/撤销」完整闭环；`V-05`–`V-05f` 覆盖。
- 双端与视口：`--profile vue` 覆盖 1200×800 明暗、375×812 窄屏无横向溢出及 CJK IME 组合事件；`--profile vm` 驱动真实桌面 AV（WebView2）预编译路由并留存 `av-evidence.json` 与实机截图。

**已知边界（Plan §10）**：手写笔迹锚、校对正则替换与 OS 级深链协议注册分别保留至后续专项与 `READER-021`。

## READER-019 SD-03 图 12 与图 20 书源、传输与恢复界面

- **书架（`bookshelf.at`）**：实现 `#sources-panel`（文件夹导入 / 在线书库 / 传输与剪藏）、`#folder-grant-modal` 目录授权确认与 `#transfer-cancel-modal` 取消传输确认，支持桌面 1200×800（明暗双主题）、窄屏 480×900 无横向溢出及中文 IME 组合输入。
- **偏好设置（`settings.at`）**：实现 `#backup-panel`（备份、恢复与数据管理），包含创建整库备份、预检备份、确认恢复到新目录、失败警示横幅 `#backup-preflight-error`（固定文案「校验失败 · 原书库未改动」）、查看当前数据根、迁移预检/确认及可重建缓存扫描/清理。明确注明「共享笔记由 Notes 管理，凭据与缓存不进入备份」。
- **双端与实机证据**：
  - Vue：`docs/plans/evidence/019/gate-vue/`（9/9 PASS，10.088s，含 `v06-sources-desktop-1200x800.png`、`v06-sources-dark-1200x800.png`、`v06-sources-narrow-480x900.png`、`v06-backup-desktop-1200x800.png`、`v06-backup-dark-1200x800.png`）。
  - VM 桌面 AV（WebView2）：`docs/plans/evidence/019/gate-vm/`（`V-06c PASS`，6.266s，含 `av-evidence.json` 与 `v06-vm-av-desktop.png`）。
  - 既有导入回归：`docs/plans/evidence/019/gate-import/results.json`（30/30 PASS）。
- **已知边界（Plan §10）**：维持受管副本语义；登录态剪藏、浏览器扩展、邮件、Calibre 直推插件、付费可信配对、凭据同步与 OS 级系统分享接收端（由 `READER-021` 接管）仍为显式后续差距。


## READER-020 SD-04 图 13 与图 21 跨设备同步与冲突界面

- **偏好设置（`settings.at`）**：`.Init` 自动调用 `.SyRefresh()` 加载已连接同步目标、开放冲突、KOSync 状态与 Readwise 配置状态；实现 `#sync-panel`（`WebDAV` / `S3` / `OneDrive` 服务切换、URL/账户、双向/仅上传/仅下载方向切换、可选仅存本机用户名/密钥输入、5 项分类开关、`#sync-connect-modal` 连接确认、暂停/继续、`#sync-disconnect-modal` 断开确认「断开连接？本机书籍将保留。」）、`#sync-conflicts-box` 与 `#sync-integrations-box`（状态展示；远端删除与外部导出交互表单当前经 API 暴露，留作后续 UI 增量）。
- **阅读页（`reading_page.at`）**：实现 `#progress-conflict-banner`，启动时经 `.SyCfLoad()` 加载当前书的开放进度冲突，并排展示本机与远端章/段位置及「保留本机 / 采用远端 / 暂缓」决议按钮；显示 `sy_cf_note` 失败/结果提示，采用远端成功后自动导航至远端章节，决议后横幅收起。
- **双端与实机证据（r2 终版）**：
  - Vue：`docs/plans/evidence/020/gate-vue/`（7/7 PASS，11.478s，最大单叶 `V-06b` 5.024s ≤ 10.000s，含 `v06-sync-desktop-1200x800.png`、`v06-sync-dark-1200x800.png` 实证 `.Init` 自动加载 `webdav · ui-acct`、`v06-sync-narrow-480x900.png` 零横向溢出、`v06-conflict-desktop-1200x800.png` 实证渲染正文与顶部冲突横幅）。
  - VM 桌面 AV（WebView2）：`docs/plans/evidence/020/gate-vm/`（`V-06c PASS`，6.097s，含 `av-evidence.json` 与 `v06-vm-av-desktop.png`）。
- **已知边界（Plan §10）**：本期经自建回环服务验证 WebDAV/S3/OneDrive/KOSync/Readwise/Pagebound 协议适配；远端删除与外部导出交互表单 UI、真实云端 OAuth 账号、Google Drive/iCloud、BookOrbit、CrossPoint、Discord、收费配额及限时公开分享云端服务未计为全量完成。

## READER-021 联合终验增量（2026-12-26）

- **固定 257 行联合审计（`verify_reader_platforms.py` `V-07`）**：`docs/research/readest/ownership.md` 精确覆盖 `257` 个唯一 `RDT-C0x-yyy` 条目（`242` 主行 + `15` 跨引），相对 Readest `v0.12.16`（commit `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3`）排除项（`RDT-C04-010`、`RDT-C05-035`、`RDT-C08-001`）保持不变。
- **当前分类分布**：`主操作已有 48`、`部分实现 136`、`未见入口 52`、`需复验 16`、`范围待定 5`（合计 `257`，其中 `READER-021` 主责 `24` 行：`部分实现 12`、`需复验 12`）。
- **负向反控已证**：审计器实测拒绝缺行（`256` 行）、重复行/同数重复 ID、以及将 `vue`/`windows` 证据误标为 `eink_hardware_refresh: true` 的伪造硬件签收。
- **受测边界**：仅 Windows Vue Chromium 与 Windows Desktop AV WebView2 为实测签收目标；窄屏视口（`480×900`、`375×812`、`360×620`）仅证响应式布局，12 项硬件/OS/扩展项严格保持 `需复验`（详见 [platform-acceptance.md](platform-acceptance.md)）。
