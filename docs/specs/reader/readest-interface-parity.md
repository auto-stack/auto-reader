# readest-interface-parity
状态：delivered · 2026-11-05 · 来源 [READER-008](../../plans/archived/008-readest-workspace-and-library-parity.md)（[design03 §7](../../design/03-readest-workspace-and-library.md)）。

READER-012 的 PDF 试验和按格式排版见文末提案。早期版本记录仅说明各自范围。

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

## PDF 工作区与按格式排版（READER-012 r2 · SD-04 提案）

本节对应 AC-01、AC-04、AC-06。参考 Readest v0.12.16 的 RDT-C04-006、C04-015、
C02-028、C02-038 及 [后继批次设计](../../design/04-readest-follow-on-program.md)
列出的格式复用子项。以下是当前实现与待验收的观察点。试验需在 Reader 服务显式设置
`AUTO_READER_PDF_PROBE=1`。数据与支持范围见 [PDF 阅读规范](pdf-reading.md)。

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
