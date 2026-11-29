# Readest后继批次：从书库落地到完整阅读器

状态：proposed；2026-11-10；coverage v8。对应READER-009～013与Notes FeaturePack计划；本文件是后续执行边界和里程碑衔接，不是实现结果。当前实现以Specs与代码为准；008的交付证据不足与Spec头部delivered并存，须按实际逐腿事实区分。

## 1. 当前判断与顺序

008的真实封面、书库检索/组织、详情及批量操作已进入代码，用户可继续准备下一批工作。FeaturePack影响详见[05计划影响核对](05-notes-featurepack-plan-impact.md)。归档计划仍含同会话终审、全门exit3、原生多选/EPUB web字节缺口和未完整的参考/两端验收；本轮不能宣称008全部标准已完成，也不接管原执行者持续写入。

| 计划 | 主结果与正式合同 | 进入条件 |
|---|---|---|
| 009 | [交付与导入接缝收口](../plans/009-workspace-delivery-and-import-seams-closure.md)：真多选/二进制保真、1000 metadata、W-01～12完整双端、独立复审 | 先交接008最新实际证据，只修仍缺项；必要UI/语言前置实际交付 |
| 010 r2 | [排版/图片/控制](../plans/010-reading-typography-and-controls-parity.md)：原排版范围不变，补已交付共享笔记的重排/焦点/草稿接缝 | 仍依009，不新增013硬前置；已交付范围按P-05验证 |
| 011 r4 | [标注/笔记本/互操作](../plans/archived/011-annotations-notebook-and-interoperability.md)：Reader范围样式/本书视图，Notes共享正文/编辑/查询/回导，旧本地兼容 | 已交付归档（2026-11-29）；共享T-03依013/NOTES006/OS067链与NOTES-008扩展交付 |
| 012 r2 | [PDF正式阅读](../plans/012-pdf-product-reading-and-page-locators.md)：原渲染/页定位范围，PDF共享笔记仍走Notes，D-05跨应用回访 | 011后先核提取与typed PDF来源协议；缺服务支持须Notes/必要OS前置 |
| 013 r2 | [EPUB共享笔记首包](../plans/013-notes-featurepack-host.md)：真实来源/每意图ID/公共草稿/分页、基础高亮与回访 | OS067 M1/M3与NOTES006服务/组件；不等待010/011 |

010/011/012分别drafting r2/r4/r2、0/8；009执行中、013执行中r2。状态与进度以各Plan最新回执为准，本次没有产品实现/测试新成绩。准备可只读穿插，实际Reader写入按有效工作位规约隔离并交接，不能并发编辑同一权威树；独立review在各计划同一权威树暂停实现写入后，用独立上下文进行，不另建同步复审副本。UI/语言最小前置先核已有计划再在真实owner仓登记，本轮不代取框架号、不扩大应用合同仓范围。

若008执行者在交接前已关闭部分欠项，009引用精确提交和证据，避免重做；若全部关闭且无新增缺口，009先needs_replan核必要性，不能用一份空计划计交付。新功能计划不能靠009起草就提前放行。

## 2. 功能ID与界面状态映射

以下均为RDT-前缀，表示本期子范围。未达部分维持部分/缺失/待验证，当前矩阵旧分布并不是最新覆盖率。

| 计划/功能ID | 本期真正交付的范围 | 仍留后继的范围 | 本期必需参考界面/任务 |
|---|---|---|---|
| 009：C01-001/015/017/025/028/038/039/049及008既有行 | 已实现书库面补真多选/二进制导入、真实封面选择、全库检索/批操作等原验收；不计为新增书库高级功能 | 嵌套/智能书架、全排序键/丛书、文件夹监视/网络源 | S01～S12及窄屏，系统选择器、逐书队列、千条结果/分页、详情和阅读返回；编辑/删除/回访、IME/无障碍/宿主题 |
| 010：C02-001/002/004～012/016/017/037/040/045/057～059（交付态 2026-11-17：子范围已实现+两端门证据，见 plan §9 work pass 回执与 §6 冻结表；引擎 UI 原生面=命名 SKIP 边界归后继） | 1/2/4栏、字体与局部TTF/OTF导入、数值字号/间距/边距、样式覆盖、继承重置、图片查看/保存、常用阅读控制；RTL仅守旧不自动计新支持 | 完整字体容器/云字体、所有手势/快捷键自定义、竖排/ruby/公式/宽表、CSS编辑/EPUB脚本、页眉统计 | 字体/布局/覆盖开关及作用域面板、图片查看浮层、帮助/章节跳转；更改/取消/重置/缺字体/失败/冷重启 |
| 011：C03-001/002/003/009/010/011/012/013/014/015/020/025/026/027（work 交付态 2026-11-28：三式五色/自定义色 range overlay 与改样式重绘、contains/大小写/整词/章域检索、MD/TXT/JSON 导出、本应用 JSON 回导、Notes 共享编辑组成的本书笔记视图（自动保存/检查点/标签/来源状态/删除恢复）、跨书笔记检索、保留 note_id 的回导（可恢复的备份：现存笔记恢复/覆盖、库中缺失的合法 ID 新建、已软删者具名回执；来源逐字核验 + CFI 深度核验）**已实现并经永久门验证**，见 §7 与 plan §9；vm 轨引擎面界面腿为平台边界具名 SKIP） | 选择放大镜/吸词所有行为、完整同步笔记本、regex/跨书原文索引、第三方导入、任意模板、KOReader定位、全清/手写等未明确功能；023未做全清不计完成；抽屉按章分组/色样式筛选、检索结果分组与命中高亮 | 选区工具条/样式浮层、笔记本/保存失败/草稿/冲突、检索分组和导出预览、回导冲突及错锚拒绝 |
| 012：C04-006/015、C02-028/038及C03格式复用子项 | PDF离线渲染/文本层、缩略图/页目录、缩放平移/单双页、搜索/文本标注/页书签与typed页锚 | OCR、TTS、密码解密、全部解码变体/平台颜色、PDF编辑/手写；扫描图片不冒充可选文本 | PDF目录/缩略图/页码/缩放/手型与文本切换、扫描无文本态、选择标注、损坏/密码/超限和冷恢复 |

C02-024/037等守旧行与复合行不得仅凭回归成功标新增完整；011中的C03-014/015是受限本地子集，非任意模板/第三方兼容。010安全规则保持活动脚本拒绝，C02-016仅覆盖出版方样式控制部分。每计划T-00补逐条已到/未到/真实参考和证据，work交付后才修改矩阵实际状态。

## 3. 数据与接缝

书库身份/受管原件/catalog保持Reader单源。010新增偏好作用域不能重写原书；011保旧v1/v2本地标注，新增共享正文/note_id/revision/回执走Notes，Reader仅持格式定位/显示样式与本书组织视图；012新增PDF页/文本锚独立于EPUB CFI并映射Notes来源协议，导出/回导按格式核验。原文quote/context、source_hash与annotation_id仍是可靠回访和互操作的基础。

009解决公开多选/二进制通道，010解决真实排版应用/反馈和资源授权，011组合range渲染/Notes共享编辑、查询和导入信任，012解决离线worker依赖和权威PDF提取。上述是待实证机制，不因底层库或仓内文件存在就算产品接口已具备。UI拥有宿主/输入/生命周期，语言/HTTP及提取原语按复现owner前置，Reader拥有产品数据/交互/核验。

所有写入和出版机制先冻结资源边界及成功/拒绝/取消/清理状态，使用原件hash、实际页面几何/文本及独立冷读回作oracle；不能只用命令accepted或HTTP预写证明UI完成。

## 4. 界面与验证

固定Readest v0.12.16，不跟随最新主分支漂移。每计划T-00重建对应参考状态，宽1200×800/窄480×900、明暗及宿主family+mode，沿008区域±10%及控制/任务判据；新增参考先冻结再实现，不以渲染字形差异或主题品牌差异掩盖功能/布局缺失。

真实picker/键鼠、选区/编辑/保存/删除、回访/重启和失败恢复必须实证；原生输入、系统无障碍和WebView几何单列。根case一条PASS不等于全部腿完成。008原W-12的API变异补录与全量UI/旧门/错tool负控分开，22条查询延迟与1000条目标分开。独立review按精确revision/commit/cohort执行，不能同会话pass后归档掩盖pending。

执行Readest参考前先核独立未登录/断网和进程配置，不读真实用户cookies/配置或同步云书；只使用自制/可再分发书籍。原始工件可清理，但清理前保参考、命令/预期实际、hash与限制的耐久摘要。

## 5. 后继里程碑仍要推进

这些计划不会覆盖Readest大多数全部域，尤其C05～07仍有实质缺口。012之后优先正式拆CBZ/漫画固定版式、MOBI/AZW3/FB2/HTML等格式；词典/百科/Web/翻译/AI按公共查询接口规划、加入笔记走Notes，TTS按朗读/系统能力立项；双书对照、统计/高级阅读、剩余CJK/复杂出版物和书库长尾按更新矩阵安排。随后OPDS/传输与本地备份，再有离线/冲突模型的同步和第三方/自托管适配；共享笔记正文同步由Notes负责，Reader不做第二套正文同步。

013已正式登记为共享首包；后续扩展本轮不取新号。每批交付重新评估差距与依赖，不把本地核心无限延后给服务/平台限制；服务受限与未验证不能从固定257发布分母悄剔除。009 T-00继续提交各域里程碑目标/主要界面必需任务及具名例外提案，需裁定部分明确列出，不能把“大多数”自行解释为过半即完成；终验按功能、界面和平台三套实证核查。

## 6. READER-010 本域冻结表（T-00 · 2026-11-17 · tree reader-010@base aef6733）

### 6.1 基线与 cohort

- 权威树 `D:/autostack/.wt/reader-010/auto-reader`，分支 `codex/reader-010-dev`，base=main aef6733（013 交付 5a6415a 之后的 docs 提交）。
- 交付 cohort 沿 013 终审冻结三角：cohort auto CLI/auto-ui（09bd4caf，auto-ui-tool doc-surface 构建，`.wt/reader-013/cohort/`）；隔离 notes-service.exe 2e5e2898（NOTES-007 r1）。`auto build`（rust 发射链）缺口在案（013 §10，owner=engine 线），VM 轨跑 `auto run --server vm` 形态不受阻。
- 环境在案：013 收口期机器劣化相位（窗口启动死亡）由用户裁定豁免其界面测试；010 两端 UI 门按届时机器健康执行，复发则按证据如实记 blocked/waiting，不冒充通过。

### 6.2 当前运行核实（代码为准）

- 引擎 = foliate-js fork@3d794195 + engine-adapter.js。分页器受控属性面（foliate-paginator.js:1501 observedAttributes）：`flow / gap / column-gap / margin-top|bottom|left|right / max-inline-size / max-block-size / max-column-count`；`setStyles(css)` 向每章文档注入样式（:4295）。默认 `--_max-inline-size:720px`、`--_max-column-count:2`；生效栏数 = min(设置值, ceil(hostSize/maxInlineSize))（:2270-2277）→ **窄屏自动降栏由引擎自带**，无需自建降栏策略（T-01 冻结：不另写降栏规则）。
- 实际默认栏数口径裁决：paginator 默认 2 栏（宽窗）；007 epub-engine-reading Spec 的「单列」为旧口径，008 界面 Spec「双栏」与运行一致。本计划以运行=2 栏为基线事实，Spec 修正随 SD-02 落地。
- adapter 现状：`applySettings` 仅映射 font_size small/medium/large→85%/120% 字号、theme sepia/dark 配色、layout narrow/medium/wide→max-inline-size 480/640/800px；命令 ops=goto/settings/flow/annotate/unannotate；键盘 ArrowLeft/Right、PageUp/Down 在宿主窗+章节 iframe 两级挂载，**无输入焦点守卫**（010 T-04 补）。
- 旧持久化：`reading/<book_id>.json`（font_size 三枚举/line_height 两枚举/可选 layout/theme/locator v2），读侧 jsonx.valid_state+枚举核（library.at:994），写侧备份/暂存/提交协议（library.at:1106）；会话命令 `cmds/<sid>.json` seq 单调。TXT/MD 走 scroll-pane 段落面（class 枚举排版），EPUB 走引擎面。
- 013 已交付共享入口（P-05 冻结清单）：阅读页「共同笔记」抽屉（ToggleFp/FpSeed/FpListLoad/FpEditStart/FpRevisit）、「批注所选」canonical locator 捕获、annotate/unannotate 高亮命令 + load 重放重绘（adapter fpHighlights）。013 未交付能力（生产注入链等）仍归 OS-067，不阻断 010，也不因 010 通过而宣称 FeaturePack 通过。

### 6.3 Readest 参考冻结（v0.12.16 portable，SHA 683a620d…，源码 3cc39ad7，只读 D:/autostack/readest）

- 设置字段源（apps/readest-app/src/types/book.ts:246-355）：BookLayout{margin*Px、gapPercent、columnGapPx、scrolled、maxColumnCount、maxInlineSize…}；BookStyle{paragraphMargin、lineHeight、wordSpacing、letterSpacing、textIndent、fullJustification、hyphenation、overrideFont、overrideLayout…}；BookFont{serifFont/sansSerifFont/monospaceFont/defaultFont/defaultCJKFont、defaultFontSize=16、minimumFontSize、fontWeight=400}。
- CSS 应用参考（apps/readest-app/src/utils/style.ts getFontStyles/getParagraphLayoutStyles）：字体——html 变量（--serif/--sans-serif/--monospace/--font-size/--min-font-size/--font-weight）+ html,body{font-size px !important; font-weight}+ 字体族链（overrideFont 才 !important 并 revert 清扫正文族、归一 p/li/div/pre/dd 尺寸）；段落——p/blockquote/dd/inline-only-div{line-height、word-spacing px、letter-spacing px、text-indent em、hyphens}+ 段 margin em + `--default-text-align: justify|start`（overrideLayout 才 !important）。
- ImageViewer 参考（app/reader/components/ImageViewer.tsx + ui-study §2 实测）：全屏查看器 = 缩放 +/−（fit 相对 scale + 真实像素徽标）、适屏/实际尺寸、全屏、保存/分享、题注（alt 描述）、上一张/下一张图库导航；损坏图具名错误。
- 面板参考（settings/LayoutPanel+ControlPanel、footerbar FontLayoutPanel）：字体面板=默认/最小字号、字重、衬线/无衬线/等宽/CJK 槽、管理自定义字体（本地导入）、覆盖书籍字体开关；布局面板=边距、行距/段距/字距/词距/缩进、对齐/连字符、栏数、覆盖书籍排版开关、滚动/分页；控制=翻页/章节前后、工具栏显隐、快捷键帮助（Arrow 翻页、Shift+J/P/V 等在 UI 提示在册）。
- 参考状态判据沿本文件 §4：宽 1200×800/窄 480×900、明暗、±10% 区域/文本语义/真实任务。本计划新增冻结状态 = 字体面板展开/更改/重置/缺字体错误、布局面板展开/更改/重置、图片浮层（打开/缩放/保存/图库前后/关闭）、快捷键帮助、覆盖开关两态、冷重启恢复。008 遗留的深色参考采集缺口（W-11 re-parented）不在本计划冒充补齐。

### 6.4 域内边界（不宣称）

TTS/翻译/双书对照/统计/自定义壳主题/任意 CSS/活动脚本/移动手势/云字体容器/同步=非目标（沿计划 §1）；竖排/ruby/公式/宽表不据本期算支持；RTL 仅守旧；数值排版**应用于引擎重排面**（EPUB 出版物），TXT/MD scroll-pane 沿既有 class 枚举+主题（面板可开，引擎外字段具名「不适用面」，Spec 声明）。


## 7. READER-011 本域冻结表（work · 2026-11-27 建立，2026-11-28 复审修复后交付态 · tree reader-011 分支 codex/reader-011-dev）

### 7.1 基线与 cohort

- 权威树 `D:/autostack/.wt/reader-011/auto-reader`，分支 `codex/reader-011-dev`，base=main 973fd66；auto-notes 侧车树 `8a6b623`（NOTES-008 交付，= main 尖端；只读，`dep notesfp` 解析）。
- 工具：`auto` 0.1.0+plan-890-verified-r7-t19-116-gc879b3e；依赖根 `AUTO_{MAN,DOWN,LANG,UI,WEB}_ROOT` 指向主检出（`.wt/auto-ui` 存在但无已构建 auto-ui-tool，ui 须取主检出）。010 门的 cohort 回退路径 `.wt/reader-013/cohort` 已不存在。
- `auto build` 仍停在 010/013 在案的 fp_* db.rs 一致性门；页面 SFC 经 dev-server codegen 产出。工具宿主偶发 `run_ui/build_ui: tool host closed`（启动期有界重试）。

### 7.2 运行核实（代码为准）

- 核验深度（第 2 轮复审 G-03 后）：恢复环核验在书指纹/章 href/原文/前后文之上追加 CFI 深度核验（`cficheck.at`：结构、spine 位置、节点存在、文本与 quote 按 UTF-16 单元绑定）——本地回导、共享回导、创建落盘、回访同一入口；无法定论时跳过，能定论才拒绝。
- 标注边车：逐书 JSON、无数据库；`rec_json/reemit` 白名单重发——新字段必须同批穿透。记录级可选 `style={kind,color}`；文件版本按整份记录推导：含样式 3、含 v2 锚 2、全无 1（创建/更新/删除三分支同律）。
- 引擎 overlay：`engine-adapter.js` 的 `draw-annotation` 监听 + `annotate/unannotate` 命令队列（轮询 1200ms）原本只服务 013 共享笔记回访；现按 `style` 分派三式，库内标注以 `ann:<annotation_id>` 登记，保存/删除/冷启动（建会话后）重放。
- 选区回传：`/api/reader/locator` 路由自 010 起四参必填而消息未带——主干上 EPUB 选区提案一直 400（本轮修正）。
- 检索：旧端点大小写敏感、每段一条、≤50；v2 `split` 定位 + UTF-8 字节偏移，热查与旧检索同量级，章域限定毫秒级；整书首查冷读约 18s。
- 带锚写入：原约 20s 的真因是锚核验逐章重扫 + 链接表缓存判定恒假（`find(...) == 0`）；修正后新建 0.09s、浮条一键创建约 3.4s（余为引擎侧位次计算）。book 作用域位次改为信任引擎（Readest 同理），核验只在所在章内做。
- 语言/工具事实：`to`、`format`、`ext`、`shared` 为保留标识符；拼接链每步 ≤2 操作数；vue codegen 下处理器裸语句不调用（须带括号）；vue 轨空串 `to_int()` 得 null；`auto trans` 仅对 `src/back/` 下文件真实转译。**`"" + <JsonValue>` 对数组/对象得到的是内部句柄数字串而不是 JSON 文本**——导出来源快照/标签、界面回填标签都必须逐键/逐项取值（复审 F-02/F-03 根因）；`json.len` 对对象给键数、对数组给元素数。第 2 轮修复再得：`from`/`to` 作形参名同样编不过（unexpected token）；**split 结果的循环变量上直接取 `.len()`/`substr` 与 str 不同口径**（多字节文本被按字符数截短）——须先落成形参类型的局部量（`var pc str = pc0`）；跨元素范围的 CFI 是引擎自己的 range 形态 `epubcfi(父路径!相对起点,相对终点)`，不是 EPUB 规范的双 parent 形态；`auto trans` 不查括号配平，后端改动后用 `auto service --server vm` 做一次真实编译检查。

### 7.3 Readest 参考冻结（v0.12.16，源码 3cc39ad7，只读 D:/autostack/readest）

- 样式 `highlight|underline|squiggly`；五预设 red `#f87171` / yellow `#facc15` / green `#4ade80` / blue `#60a5fa` / violet `#a78bfa`（services/constants.ts:304-310）；自定义色 `[{hex,label?}]`；按样式绑定色。
- 绘制：`draw(Overlayer.highlight,{color})`；underline/squiggly `strokeWidth=2`，note 另加 bubble。
- HighlightOptions：三枚 30px 样式钮、16px 色点条、长按 2200ms 标签预览、「应用到全书所有出现」开关；选区即现浮条（复制/高亮/批注/搜索/词典/翻译/朗读/校对）。
- SearchOptions：scope `book|section`；mode `contains|whole-words|regex|nearby-words`；`matchCase`、`matchDiacritics`。
- BooknoteView：筛选 `all|notes`、300ms 防抖检索、按色/样式排除、按章分组。
- 导出：`markdown|text|json`（json 为 Readest 自有格式），选项含标题/作者/日期/封面/章节标题/上下文/笔记/页码与深链。
- 界面判据沿 §4：宽 1200×800 / 窄 480×900、明暗 ±10%；参考须未登录、断网、真实 profile 零接触。

### 7.4 声明边界（不宣称）

- 本轮新增状态判据：选区浮条（复制/三式/五色，一键创建）、对话框样式控件、三式 overlay 的像素级落墨（shadow DOM 组签名 + 截图精确色像素）与改样式即时重绘、相交/跨段范围、重排/重启后恢复、删除不复活、检索选项与结果计数、跨书检索与越权书不出现、三格式导出内容、回导冲突与拒绝、共享笔记的保存/自动保存在途键入/迟到写/传输失败/冲突重开、标签读写、删除/恢复。
- **未到达**（不计完成）：浮条的搜索/词典/翻译/朗读动作与长按色标签预览、抽屉按章分组与色/样式筛选、检索结果分组与命中高亮、Readest 原生 JSON 兼容、同步笔记本、正则/邻近词、第三方导入、任意模板、KOReader 定位。Notebook 的已到子集 = 本书共享笔记视图 + 跨书检索 + 自动保存/检查点 + 标签 + 来源状态 + 删除恢复 + 受限 Markdown 预览；完整同步笔记本仍归后继。
- 证据：vue 轨界面腿 + 两 profile 同跑的后端断言与 N-05 API 腿。vm 轨（原生窗口，iced 渲染、不含浏览器——doc-surface 特性默认不编译）的引擎面界面腿为平台边界具名 SKIP（用户裁定 2026-11-28），非调试口缺口。**本表为 work 交付态的冻结**（T-00～T-05），review/merge 归后续阶段。

[总设计](01-product-design.md) · [路线](../roadmap-v0.6.md) · [规划入口](../README.md)
