# Readest式工作区与书库日用设计

状态：frozen（T-00/T-01 冻结，2026-11-05）；日期：2026-11-05；对应[READER-008](../plans/archived/008-readest-workspace-and-library-parity.md)。本文件含008实施前目标与后附冻结协议；已有实现不等于全部验收通过。当前差距及后继见[04批次设计](04-readest-follow-on-program.md)，现实现以Spec/代码和具体回执区分。

## 1. 本里程碑目标

目标同时包括Readest的大多数能力与主要界面。007交付EPUB阅读/定位基础，008首先让用户在真实书库和阅读工作区中获得接近Readest的布局、信息层级和日用操作；后续再补阅读增强、多格式、辅助阅读/书源与备份同步。每项功能与界面任务分别验收，不把“用了同一引擎”当作已经复刻产品。

参考沿006固定Readest v0.12.16（3cc39ad7），主要源码与能力见[UI研究](../research/readest/ui-study.md)、[矩阵](../research/readest/capability-matrix.md)。主分支候选另列；旧截图已清理，执行T-00重新生成隔离参考，不能直接以旧文件名作为现存证据。

## 2. 对照页面与状态

| 目标面 | 用户应看到/完成什么 | 必需状态 |
|---|---|---|
| 书库头部与内容 | 书架/分组入口、搜索、导入、视图与排序；真实封面网格和列表 | 空库、加载中、失败、普通网格、列表、筛选无结果 |
| 图书详情与菜单 | 封面、题名/作者/格式/状态、继续阅读、编辑、分组/标签与移除 | 有/无/坏封面、编辑/取消/保存失败、更多操作 |
| 导入面 | 真实文件选择、队列、逐书结果、取消/重试 | 成功/重复/坏书/不支持/取消、导入到当前组 |
| 批量选择面 | 选择范围/数量、分组/标签/状态/可恢复移除 | 单选/多选/全选匹配结果、部分失败与恢复 |
| 阅读工作区 | 正文为中心；书名/返回/常用工具；目录/搜索/笔记侧栏与外观入口 | 侧栏收起/三页切换、选区操作、批注编辑/删除/回访、字号重排 |
| 外观与响应式 | 同一组件语义、宿主主题策略，正文阅读偏好单独明确 | 宽/窄、明暗、宿主族切换、大字号、键盘与IME |

不在此草案凭空决定Readest有某种常驻左侧栏；T-00按参考实物冻结页面区域和状态。库与阅读壳可采用不同模式，但导航、主要动作和返回路径连贯。AutoReader名称保持，视觉通过官方主题token实现，不编辑vendor/themes或另造主题引擎。

## 3. 核心路径

1. 用户选一批本地文件，看到每书成功/重复/失败；成功项带真实封面和元数据出现，失败可重试，取消只停后续未开始项。
2. 在书库搜索/筛选/排序、切网格列表、建立分组和标签；打开任意书并阅读后返回原分组/查询/视图位置。
3. 详情改题名作者或本地封面，取消无写入，保存失败有明确提示；原书文件、book_id、指纹和注释不因改标题丢失。
4. 多选过滤结果批量归组/打标/设状态/移除；显示作用范围与逐书结果，恢复后原书/注释关系完整。
5. 进入阅读，目录/搜索/笔记与选区操作可达；真实创建/编辑/删除/回访后改变字号，仍能选择和回到同一原文。返回书架时保留检索上下文。

## 4. 数据与反馈

原始BookRecord、受管原件、source_hash、Locator与annotation_id是稳定源。新增组织/覆盖元数据/偏好侧写到版本化catalog，最终schema/API由008 T-01冻结；标题/分组名不能作主键。书目tags与注释tags分开，分组删除不删书，不把最近打开等同读完。

封面缺失与解码失败都用明确题名作者fallback，不用随机封面冒充真实图。不根据章节数制造页数/剩余时长，不根据假数据画完成率。加载失败、真实空库、筛选空结果、队列部分失败是不同状态，均有可理解的恢复操作。

批导入继承原单书事务；不承诺整批跨文件原子性。新catalog坏数据/写失败保原件/备份和旧书库，不回落空数组覆盖用户记录。旧书无新sidecar时以默认偏好显示，不要求重新导入或整库迁移。

## 5. 视觉与交互验收

最小参考组合：1200×800与480×900、明/暗、同语言/语料/书目数/对应页面状态。每个参考状态记录Readest构建、屏幕尺寸/缩放、数据、区域、关键控制、间距/密度和任务结果；T-00在写源码前冻结测量容差与对照表。

每组必须同时有实际产品运行截图、geometry/可见性与真实操作结果。截图相似但死按钮、错书封面、筛选错误或保存失败，均不能通过；业务通而页面仍是旧占位壳也不算界面对齐。渲染后端字形差异单列，不以任意全屏像素百分比代替区域/行为判据。

原生文档表面必须服从组件布局、遮挡/隐藏、模态和焦点，不能盖住工具栏/菜单。键盘导航、中文IME、大字号/窄屏、系统无障碍按两端实际能力取证，DOM ARIA或纯后端读回不替代原生输入。007低级finding不自动豁免新入口的编辑/删除/回访证据。

主题沿theme-adoption：壳follow宿主family+mode，独立默认不被无意改变；正文sepia/dark等偏好有清楚优先级。至少验证Auto与另一已注册族的明暗往返及solarized-light既有腿，内容封面/图片不能被当作壳背景改色。

## 6. 本期边界与后继

008交付简单分组/书目标签/排序筛选与批操作，不把它们标为完整智能书架；不实现跨书全文索引、递归/监视/网络导入。阅读侧整理既有入口与工作区，并以本轮真实操作证明正确，不一次追加完整字体/多栏/所有高亮样式/统计等功能。

后继里程碑工作依次讨论：阅读设置/笔记本/图片与快捷键的Readest交互增强；PDF/漫画及Kindle/FB2等格式；词典/翻译/TTS/双书对照；OPDS/本地备份与多设备同步。各期需绑定固定矩阵ID、明确实际覆盖和剩余差距，未交付能力不从里程碑分母移除。

## 7. 参考冻结与能力图（T-00，2026-11-05）

### 7.1 参考身份与隔离（冻结）

| 项 | 冻结值 | 证据 |
|---|---|---|
| Readest 版本 | v0.12.16（tag），源码 3cc39ad7a，D:/autostack/readest 只读 | 源码 git HEAD 实测一致 |
| 参考运行二进制 | 官方 `Readest_0.12.16_x64-portable.exe`，SHA256 `683a620d4ee883c2d15c500cbe0ca82e42900510276e557df33289e3b7265f74`（与 006 exe-provenance 双算一致） | plan-artifacts/reader-008/ref/ 重下载后 sha256sum 复算 |
| 隔离 | v4 配方：exe 旁空 Settings.json（portable）**+ 子进程 %APPDATA%/%LOCALAPPDATA%/TMP 重定向 + WEBVIEW2_USER_DATA_FOLDER 独立 + HTTP(S)_PROXY/ALL_PROXY=127.0.0.1:9 黑洞 + WebView `--proxy-server` 黑洞** | v4 实测：空库未登录态（「登录以同步书库」可见）、portable base 零字节同步 |
| **v2/v3 隔离缺口事故（登记）** | portable 不重定向 Tauri Roaming 状态（.window-state.json/.persisted-scope 写入用户真实配置，11:07/11:15）与 auth cookie（Local/com.bilingify.readest/.cookies 读取）→ v2/v3 实例以用户云会话拉取 538 本云书至隔离目录（1.6GB，11:18 已 kill + 全部清除；用户 Books/设置零改动；已知边界按 006 ui-study §0 同类登记） | reader-008/ref 运行日志 + 清理令 |
| 语料 | tests/product/gen_product_corpus.py 冻结语料（product-alpha/beta + negative-malformed，hash 在 corpus-manifest.json）——与 Reader 门同源 | 生成实跑 2026-11-05 |
| 规格冻结源 | 参考 state/区域/任务映射=本节 §7.3；观察通道=PrintWindow（物理像素，进程 DPI-aware）；操作通道=UIA pattern（见 7.4 限制） | pw_capture/uia_driver |

### 7.2 环境能力核查（T-00 ④，全部实测）

| 能力 | 现状 | 结论/前置 |
|---|---|---|
| VM 轨原生文件对话框 | `dialog_open/dialog_save`（natives 2927/2928）单文件，parented（auto-ui host_adapters/dialog.rs PLAN-804）；本仓可消费 | **单文件选择 vm 轨可用**；多选 = DialogHostProvider 仅有 open/save 单文件缝，rfd `pick_files` 未暴露——**owner 前置（auto-ui 仓）**：provider 增多选入口 + native + 生成映射；未交付前 vm 多选实现不启动（计划 §5.3/T-01 条款），AC-02 vm 多选腿按 owner 前置登记 |
| Vue 轨对话框 | `dialog_open` 在 vue codegen 为 S 层抛错桩（auto-ui-tools vue.rs 桩名单）——**vue 轨无原生对话框** | 前置在本仓交付：`ports/file_host.web.at` + `src/front/file_host.ts`（engine_host.ts 同款 JS/TS 适配边界，计划 §3 授权）→ web `<input type=file multiple>` 真实系统选择器；配套后端字节导入端点（§8.3）——web File 无本机路径（安全边界），字节上传诚实记录 `original_path=file:<name>` |
| 拖放 | vm 轨 `on_native_drop` 事件已交付（PLAN-488，NativeDropData.files=多路径表）；vue 轨无对应映射 | vm 轨接 on_native_drop→导入队列（真实多文件通道）；拖放真实输入证据归输入族会话 |
| WebView CDP | **不可用**（007 T-05 已录 GAP 再证）：`--remote-debugging-port` 在 cmdline 但 156.0.4314.50/.58 均不监听（DevToolsActivePort 不生成）；Playwright chromium 156.0.8078.4 同机同开关对照正常；宿主非提升——非 5645 提升白名单问题，属 WebView2 运行时对 switch 覆盖的加固 | Readest 参考观察走 PrintWindow；Reader vm 轨 UI 腿继续 MCP+数据面；vue 轨 UI 腿走 Playwright 自有 chromium（007 既有形态） |
| 桌面输入会话 | 2026-11-05 工作时段桌面处于锁屏（LogonUI 在前台）：SendInput/真实键鼠不可用；UIA Invoke/LegacyIAccessible.DoDefaultAction 对 Readest web 内容静默吞没（部分 a11y 态） | **Readest 交互参考态（S02～S12）与一切真实键鼠证据待解锁会话**；驱动脚本已就绪（uia_driver/pw_capture/readest_boot v4）；空库态（S01）已捕获 |

### 7.3 参考状态表（冻结；S01 已实测捕获，S02～S12 区域判据沿 006 ui-study 耐久结论 + 源码结构，解锁后逐态采集复核）

| ID | 状态 | 进入操作 | 关键区域/控制（宽 1200×800 逻辑） | 任务 oracle |
|---|---|---|---|---|
| S01 | 空库（未登录） | 全新 portable 启动 | 顶部搜索框占位「搜索书籍…」；右上 导入/全屏/主题/菜单 图标组；中央 hero「开启你的书库」+拖放提示+主按钮「导入书籍」+「登录以同步书库」链接 | v4 隔离下必为未登录空库；截图像 + 文本/区域匹配 |
| S02 | 封面网格 | 导入 ≥2 本成功 | 顶部搜索常驻；书目卡片网格（封面图为真实 EPUB 声明资源）；卡片=封面+题名+进度角标；无封面书=题名首字占位 | library.json 538 不适用——参考库=冻结语料集合；卡片题名与导入集一致 |
| S03 | 列表视图 | 视图菜单切列表 | 行=封面缩略+题名+作者+进度 | 切换后同集合不同布局；视图模式持久 |
| S04 | 搜索/筛选 | 搜索框输入「product」 | 下拉/结果即时过滤 | 命中数=集合内匹配数（oracle=语料清单） |
| S05 | 批量选择 | 进入选择模式/多选 | 卡片复选态+批量操作条（分组/标签/删除） | 选中数与操作条计数一致 |
| S06 | 详情 | 卡片菜单→详情/信息 | 封面+题名+作者+格式+进度+操作组（继续阅读/编辑元数据/移除） | 元数据与导入源一致 |
| S07 | 编辑元数据 | 详情→编辑 | 表单（题名/作者/封面）+取消/保存 | 取消无写入；保存后详情更新 |
| S08 | 导入结果 | 多选导入（含重复/坏书） | 逐书成功/失败反馈（toast/列表） | malformed 拒绝且不留死卡 |
| S09 | 阅读-目录 | 打开书→目录侧栏 | 左侧栏：参考模式（参考物=章节树+当前位置高亮）；顶部书名/返回/工具 | 章节跳转真实发生 |
| S10 | 阅读-搜索 | 书内搜索重复句 | 搜索面板+结果摘录+跳转 | 命中数=语料清单重复句次数（alpha 重复句甲=3） |
| S11 | 阅读-笔记/选区 | 选区→批注 | 选区弹层（高亮/笔记/复制/搜索…）；笔记侧栏列表 | 批注落盘后侧栏可见（006 U03 实测形态） |
| S12 | 外观/主题 | 阅读设置 | 字号/字重/字体/亮暗+色彩预设 | 即时重排生效（16→20 实测形态） |
| S01n/S02n/S09n | 窄屏 480×900 | 窗口缩至 ≤487 逻辑 px | 移动布局：顶栏←返回、抽屉化侧栏 | 006 U07 实测形态：布局切换阈值 ~487px |

判据规则（冻结）：不以全屏像素百分比比相似；按区域存在性/次序/相对尺寸（±10% 逻辑 px）、可见文本/图标语义、控制可达性、真实任务结果判定。渲染后端字形差异（WebView2 vs chromium vs iced 文本栈）单列不扣分。Reader 侧界面对齐以「区域+层级+任务」判等，不逐像素复刻。

### 7.4 Reader 端对照采集（同表任务在双端各跑一遍）

Reader 侧采集口径：vue 轨 = Playwright 自有 chromium 视口 1200×800/480×900 + 真实 CDP 输入（本机已装 chromium-1248，锁屏可用）；vm 轨 = 原生窗口 AUTO_VM_WINDOW=1200x800 + MCP 树/截图 + 数据面 oracle。全部使用 AUTO_READER_DATA 隔离目录与冻结语料。视觉对照（W-11）在两轨各出一组实际运行截图，按 §7.3 判据与 Readest 参考逐态比对。

## 8. Catalog 协议冻结（T-01，2026-11-05）

### 8.1 侧车文件与身份

- 路径：`<data>/library-catalog.json`（version:1 单文件；<data> 同 library.json）。
- 覆盖封面目录：`<data>/covers/<book_id>.<ext>`（png/jpeg/webp，magic byte 嗅探，单文件 ≤8MiB）。
- 稳定身份：一切以 `book_id`（既有 uuid）关联；title/分组名不作主键；`source_hash`/受管原件/Locator/annotation_id 语义不动；书目 tags 存 catalog，与注释 tags 不同名空间。
- 写协议：沿用 write_with_backup（备份/暂存/读回提交）；不声称断电原子性。损坏/未知版本/坏键 → **具名错误返回 + 原件保留 + 服务不落盘**；前端显式错误条（绝不空数组回落）。缺文件 = 默认视图合法初态。

### 8.2 Schema v1（字段全集；未知顶层键拒绝）

```
{"version":1,
 "groups":[{"group_id","name","created_at"}],
 "books":{"<book_id>":{"cover":"","cover_source":"",       // ""=无；extracted|user
      "title_override":"","author_override":"",           // 用户覆盖，空=未覆盖
      "tags":[],"group_ids":[],
      "status":"unread|reading|finished",                 // finished 仅显式动作
      "last_opened_at":0,"added_order":1}},
 "prefs":{"view_mode":"grid|list","sort_by":"title|recent|imported","sort_asc":true,
      "filter_status":"all|unread|reading|finished",
      "filter_format":"all|epub|txt|md","filter_group":"","query":""}}
```

缺省规则：无 books 条目 = 全默认（unread/无组/无覆盖）；prefs 缺项 = 默认（grid/title/asc/all/all/all/""）。

### 8.3 端点（全部 JSON 字符串表面，形参名=body/query 字段，经 db 面委托）

| 端点 | 语义 |
|---|---|
| GET /api/library/catalog | `{"ok":true,"catalog":{…}}`；损坏 → `{"ok":false,"error":…}`（原件保留） |
| POST /api/library/catalog/metadata | `{book_id,title,author}`（空串=清除覆盖）；书须存在 |
| POST /api/library/catalog/cover | `{book_id,path,op:set|clear}`：受控拷贝/清空；返回 `{"ok":true,"cover_uri":…}`；path 不存在/类型/超限具名拒绝 |
| GET /api/library/cover/:bid | 封面字节 FileResponse（covers/ 提取或用户替换；无 → 404，UI 用题名作者 fallback 块，不造图） |
| POST /api/library/catalog/groups | `{op:create|rename|delete,group_id,name}`；delete 只删组与成员关系，书不动 |
| POST /api/library/catalog/books | `{op:set_status|add_tags|remove_tags|add_groups|remove_groups|set_groups|touch_opened, book_ids_json, arg_json}` → `{"results":[{"book_id","ok","error"}]}`；未知 book_id 逐本具名失败 |
| POST /api/library/import-bytes | `{name, bytes_json, author, force}`：vue 轨文件选择配套（**JSON 整数数组字节传输**，PLAN-714 list 形——b64→str 实测二进制损坏，T-02 探针记录；受管副本落盘=既有事务复用，`original_path=file:<name>`）；字节导入上限 8MiB（路径导入仍 30MiB） |
| 批量导入队列 | **客户端队列**：逐本调既有 /api/library/import（vm）或 import-bytes（vue）；取消=停发后续未开始项；导入到当前组=成功后 POST catalog/books add_groups——不新增服务端批事务 |

### 8.4 查询/排序/筛选与 profile

- 范围：**全库客户端查询**（无服务端分页）；结果总数恒为全集合口径；筛选=状态/格式/分组可与搜索组合；排序键=题名自然数序（digit-aware）/最近阅读（last_opened_at desc，0 沉底）/导入顺序（added_order），tie-break=book_id。
- 1000 条合成 metadata 验证样本（T-08 实测冻结样本口径，不等于大书全文性能保证）；冻结预算（VM 计量 ~10× 已计入）：catalog GET ≤500ms；客户端 查询+排序+筛选 ≤800ms/次；封面解码 ≤100ms/张；批量 ≥1 本/3s（≤2MiB EPUB）；启动 catalog 冷载 ≤500ms；取消响应 ≤500ms。超预算=不通过，不得悄提额。
- 导入时封面提取：EPUB manifest cover-image/OPF cover 元数据命中 → 提取入 covers/（cover_source=extracted）；无/坏 → cover=""（fallback 块），不错配他书；页数/剩余时间一律不造。

### 8.5 状态与阅读工作区数据

- `status` 显式三态：导入=unread；**打开书=reading（touch_opened，同时 last_opened_at=now）；finished 仅用户显式设置**——打开≠读完。
- prefs 冷重启保留；库→阅读→返回保留 查询/筛选/排序/滚动/选中分组（会话内前端态）。
