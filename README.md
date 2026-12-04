# auto-reader

图书阅读器，使用 AutoLang / AutoUI 开发的独立应用。

主题采纳（auto-os/PLAN-059，2026-11-04）：官方主题包固定快照
`vendor/themes`（0.2.0，`dep themes`）+ `use themes.themes: Auto` + App
`design { theme: "Auto" }`；壳面语义 token 随包，pac `theme` 键缺省 =
follow 宿主；阅读配色经 READER-007 引擎命令端口按"显式书级选择 > 应用
模式派生"接入。合同页 [docs/specs/theme-adoption.md](docs/specs/theme-adoption.md)，
宿主主合同 auto-os `docs/specs/shell/host-theme-policy-and-delivery.md`，
批次页 auto-os `docs/specs/apps/product-theme-batch-059.md`。

更新：2026-11-03。001真实TXT/Markdown书库与定位已交付；003的最小EPUB数据面已落地；002 r4以本地A（搜索、注释、Markdown导出）收尾；004验收驱动归属迁移已交付；**005 EPUB实际阅读与双端验收已交付归档**——EPUB图片真实显示（应用自有稳定媒体服务 `/api/reader/media/...`，双射扁平名防碰撞、12MiB 提取闸、诚实错误行）、书内链接/脚注/跨章往返（chips + V-20 入 pane 逐字 oracle）、真实 UI 注释/搜索/导出/恢复双端验收（`python tests/basic/verify_standalone.py --profile vue|vm` 聚合门 vue 28/28、vm 27/0，R-01..06 含毁损反例）。原生轨 UI 写传输受两项在册框架缺口阻断（见下 N-005-A-1/A-2），UI 创建/编辑面由 Vue 轨承载；Notes 交接继续留 AutoOS TODO。

**当前规划（2026-11-05）**：006调研、UI029接缝收口及[READER-007正式EPUB产品化](docs/plans/archive/007-epub-product-reader-and-locator-compatibility.md)已有独立复审/交付记录。007头部12/13与归档回执的计数差异，以及原生工具/部分直接UI证据限制，见[路线](docs/roadmap-v0.6.md)，不只凭归档判断全部交互通过。

[READER-008](docs/plans/archived/008-readest-workspace-and-library-parity.md)已落地书库/详情/批操作并归档，完整双端验收、独立复审及原生多选/字节导入仍有在册缺口。本轮新建[009交付收口](docs/plans/009-workspace-delivery-and-import-seams-closure.md)→[010排版与图片控制](docs/plans/010-reading-typography-and-controls-parity.md)→[011标注笔记本](docs/plans/archived/011-annotations-notebook-and-interoperability.md)→[012 PDF](docs/plans/012-pdf-product-reading-and-page-locators.md)，其中009已进入执行，010～012本次修订；参见[批次设计](docs/design/04-readest-follow-on-program.md)。旧测试成绩不替代新界面/格式验收。

2026-11-10 FeaturePack影响复核：[010 r2](docs/plans/010-reading-typography-and-controls-parity.md)补排版与共享草稿/来源接缝；[011 r4](docs/plans/archived/011-annotations-notebook-and-interoperability.md)复用Notes共享编辑/查询/正文；[012 r2](docs/plans/012-pdf-product-reading-and-page-locators.md)补PDF来源与跨应用回访。[013 r2](docs/plans/013-notes-featurepack-host.md)首包在途，009原收口不增加依赖。详见[计划影响核对](docs/design/05-notes-featurepack-plan-impact.md)；当前是规划修订，不代表首包/新功能已通过验收。

本次011的r3→r4增量以[独立补丁](docs/plans/evidence/011/README.md)提交，未把另一会话r3或013草稿一并提交；三仓后续顺序/状态见[执行汇总](docs/design/06-reader-notes-execution-sequence.md)。

## 运行

使用包含语言仓 PLAN-956 与配套 auto-web/auto-ui 修复的工具链，从本仓根执行：

```sh
# 默认 Vue 前端 + 原生 Rust API（pac.at 声明 api: "rust"）
auto run

# 显式 VM HTTP 后端，用于诊断与行为对拍
auto run --server=vm

# 原生 VM 前端 + VM HTTP 后端
auto run -r vm --server=vm --no-merge -B 17825

# 严格前端生产构建
auto build -r vue
```

Rust 路径执行转译后的真实业务；没有通过解释器桥接或空 API 脚手架替代后端。
`--no-merge` 仅选择分离模式。PLAN-955 确认过的首个准入错误是 `type_of`，
不是跨模块 `json_escape` 失效；PLAN-956 补齐类型谓词、动态 JSON、标准库映射、
路径参数与返回/借用处理，并保留未知函数的具名拒绝。

前端端口：`17824`（vite 监听 IPv6 回环 `localhost` 可达）。后端端口：`17825`。

工具发现顺序为 `AUTO_UI_TOOL_BIN` 显式路径、安装/配置的工具、开发检出的
`auto-ui/target/{debug,release}`。CLI 与工具需使用包含 PLAN-956 的配套构建；
旧二进制不能消费新能力。显式工具路径缺失时应具名失败，不静默回落。

数据目录：`AUTO_READER_DATA` 环境变量优先，缺省 `~/.autoreader`。测试/复现请用
隔离目录：`bash tests/spec/run_fresh_server.sh`。

**登记中的启动限制**（跨仓框架差距，见 `docs/research/20261005-t00-runtime-capability.md` §12，不以本仓修复顶替）：

- 原生 VM + HTTP 使用上列显式命令，避免误用 merged 形态；默认 Vue + Rust 不依赖该运行模式。
- ≥1MiB 长文导入超 AutoVM 指令预算缺省上限——PLAN-781 交付宿主可配
  `AUTO_HTTP_STEP_BUDGET`（1..=4e9）后已解阻：`tests/spec/run_fresh_server.sh`
  统一注入 1e9 步 + `AUTO_HTTP_REQUEST_TIMEOUT_MS=300000`，10MiB 成功导入
  见测试表 t04；缺省 10M 语义不变。

共享 StyleKit 已固定在 `vendor/stylekit`，无需相邻 auto-lang 示例目录。

## 测试

| 入口 | 命令 | 覆盖 |
|---|---|---|
| 模块单测 | `auto test` | hashx 1 + jsonx 3 + pathx 2 = 6（importers 另由脚本 t03 与 HTTP 覆盖） |
| 后端规格（脚本） | `auto tests/spec/t01_library_spec.as`（34）/ `t02_reading_spec.as`（38）/ `t03_importers_spec.as`（26）/ `t04_library_spec.as`（14）/ `t05_collision_spec.as`（23）/ `t06_integrity_spec.as`（91）/ `t07_meta_index_spec.as`（67，PLAN-781 阶段 E 章 meta 索引 parity） | 293 检查；读取 `%TEMP%/tNN-spec.log` 的 PASS/FAIL 与进程退出码 |
| HTTP 驱动 | `python tests/spec/t01_http_verify.py`（39）/ `t02_http_verify.py`（26，额外 emoji 用例可能 SKIP；须在 t01 之后同实例跑——需 ≥1 本书）/ `t04_http_verify.py`（17，10MiB 成功导入 + 2001 章对账 + 首/中/末章逐字） | 套件使用新实例及隔离目录，驱动与服务器共享 `AUTO_READER_DATA`；10MiB 断言=成功门（r8，预算 profile 下） |
| 10MiB deep oracle | `python tests/spec/test_reader_import_budget.py --auto-bin <auto.exe>`（或 `AUTO_BIN` 环境变量；READER-004 自 auto-lang 迁入，原 PLAN-781 交付；`--reader-dir` 缺省=本仓根） | TXT/MD 全章逐字 + 冷重启复扫 + 低预算拒写 + 双实例 + 坏编码/boot fail-fast + 损坏章负例；自管实例与端口 |
| 原生验收（框架正对照） | `python tests/native/test_native_reader_acceptance.py --auto-bin <auto.exe> --app-dir <本仓> --data-dir <隔离父目录> --out-dir <证据目录>`（READER-004 自 auto-lang 迁入；`--case` 可选，缺省 required 集不含 `v12_injected_fail` 反控） | 真实窗口几何（scroll-geometry 夹具）：假几何负例/裁剪/锚点互操作/原生锚点；save-restore 夹具真实保存/冷恢复；双实例隔离/启动失败/端口占用/超时故障控制；pid↔端口身份与进程收割 |
| 复审回归 | `python tests/review/reader001_repro.py` / `reader001_r3_repro.py` / `reader001_r4_repro.py` / `reader001_r5_repro.py` / `reader001_r6_repro.py` / `reader001_r7_repro.py`（同目录） | 8/12/8/5/24/14 检查全部 PASS（r6 恢复准入 24 项含 i32 边界/小数/未知键正负对照）；目录名须以 `reader001-review-` 开头；旧r2缺参400不代表语义校验 |
| 原生 VM 验收 | `python tests/review/reader001_r8_native_vm_restore.py` | `-r vm --no-merge` 原生 iced 窗口（AutoUI MCP 通道）：冷重启后恢复定位 ¶50 可见（autoui_visibility 正面积交集）+ pane offset 深位置 + ¶100 反差 |
| UI（Playwright） | `cd tests && npx playwright test real-book.spec.ts`（11，含 T-R10 V-20 几何门）/ `smoke.spec.ts`（10）/ `basic/standalone_ui.spec.ts`（3，005 R-02/R-03 图像+链接 UI oracle） | 需同一隔离 `AUTO_READER_DATA`、`PW_CHROMIUM`（指向 ms-playwright 已装全量 chrome——1.62.1 对应 headless_shell-1234 本机缺失且 CDN 不可达，T-09 修订门）；每套件前确认实例为全新启动（长跑实例有在册 N-2 劣化） |
| **005 聚合门（永久入口）** | `python tests/basic/verify_standalone.py --profile vue`（28 checks）/ `--profile vm`（27 checks） | 自管生命周期；R-01..06 全覆盖（启动+失败控制、图像字节+UI 解码、链接解析+UI V-20、verify_local 全量、负例+verify_epub、毁损反例→oracle 真实失败→还原对照）；端口预检（17824/17825 必须空闲）；`--auto-bin`/`AUTO_BIN` 绑定 CLI |
| 原生 005 验收（vm 全轨） | `python tests/native/test_native_standalone_ui.py --auto-bin <auto.exe>`（37 records，3 具名 GAP=在册框架缺口） | split vm+vm 真实窗口：图像截图像素 oracle（红/蓝真解码互异）、chips 渲染、TOC/抽屉真实按压、type_text model 回写、冷重启恢复；scroll-pane 按压失配与 VM Http.post 记录体缺参为**在册框架缺口**（具名 GAP，不计 FAIL）——修复后重跑即转正 |
| ACE 桌面验收 | `python tests/ace_acceptance.py -v` | `auto-ui-tool --internal-vm-exec-ace src/front/app.at` 隔离 `AUTO_READER_DATA` 种子库/目录冷启动、`build_view_cache` + `page_view`、prefs 加载及 `AUTO_UI_ENGINE=vm` 拒绝 |

测试纪律：夹具只进隔离目录；失败检查「输出与退出码」同时成立（`auto test`
对单文件编译失败曾退出 0——CLI 缺陷已登记，脚本规格以日志 `fails=0` 与
退出码双重判据）。

2026-10-29：READER-001 r9已完成最终复审并归档，N-r8-2根因已定案为app的 `let pr` 非法重赋值及框架静默诊断可见性，应用修复与语言886均已有交付记录。原生恢复驱动16/16、Vue混排几何门、10MiB成功导入和main landing证据见[归档001](docs/plans/archive/001-real-library.md)。早期r7/r8的needs_fix或未验收描述保留为历史，不作为当前状态；这不抹去上列其他运行栈/导入驱动限制。

## 来源与组合

来源提交、路径与文件 hash 见 `SOURCE-IMPORT.json`。首次导入提交保留在 `source-sync` 分支；完整 v0.5 恢复后从该基线导入差异，再与产品开发线合并。

AutoOS 通过 [`apps/auto-reader`](https://github.com/auto-stack/auto-os/tree/main/apps/auto-reader) submodule 固定本仓版本；教学 Demo 保留在来源仓。

## 当前计划与开发

- [001：真实书库与定位](docs/plans/archive/001-real-library.md)：archive/r9、32/32，保持历史。
- [003：最小EPUB数据面](docs/plans/archive/003-epub-reflow.md)：merge 24c9838已有交付回执；图片显示/书内链接与完整UI门留005。
- [002：本地阅读、注释与导出](docs/plans/archive/002-reading-annotations.md)：r4按用户裁决仅本地A收尾；Notes联动已移OS TODO，不再作为本地交付前置。
- [004：验收驱动与夹具归属迁移](docs/plans/archive/004-reader-test-ownership-migration.md)：已交付；夹具与HTTP保存链覆盖有明确边界。
- [005：EPUB实际阅读与双端验收收口](docs/plans/archive/005-standalone-epub-and-ui-acceptance.md)：archived/r1、9/9 已交付（final review pass 4efdccf；工作链 246cbfd..7953234）。
- [006：Readest详细调研与路线再设计](docs/plans/archive/006-readest-deep-research.md)：archived/r1、10/10——基线/矩阵/代码地图/UI 实测/决策/报告交付于 docs/research/readest/，总设计与路线二次修订完成（coverage v2）；后续 P1~P6 建议见决策 §5。不直接实现产品功能；Readest 源码检出 D:/autostack/readest 保留为只读研究基线。
- [007：正式EPUB阅读面与定位兼容](docs/plans/archive/007-epub-product-reader-and-locator-compatibility.md)：已交付归档，独立review pass；正式引擎与Locator v1/v2兼容，证据边界见路线。
- [008：Readest主界面与书库日用对齐](docs/plans/archived/008-readest-workspace-and-library-parity.md)：实现/归档在案，完整原合同验收仍待收口，不能只凭archived认定全PASS。
- [009 交付与导入收口](docs/plans/009-workspace-delivery-and-import-seams-closure.md)：当前状态与FeaturePack修订见[规划入口](docs/README.md)。
- [010 排版与阅读控制](docs/plans/010-reading-typography-and-controls-parity.md)：当前状态与FeaturePack修订见[规划入口](docs/README.md)。
- [011 标注笔记本](docs/plans/archived/011-annotations-notebook-and-interoperability.md)：已交付归档（2026-11-29，main ebd62c8）；历史状态与FeaturePack修订见[规划入口](docs/README.md)。
- [012 PDF正式阅读](docs/plans/012-pdf-product-reading-and-page-locators.md)：当前状态与FeaturePack修订见[规划入口](docs/README.md)。

当前总设计/路线为coverage v8：009收口→010排版控制→011标注笔记本→012 PDF→CBZ与更多格式/辅助阅读→书源备份/同步→覆盖审计。另有013共享首包与Notes/OS协同，所有计划不等于“大多数”目标完成；功能与主要页面分别验收。

[总设计](docs/design/01-product-design.md) · [路线图](docs/roadmap-v0.6.md) · [规划入口](docs/README.md)。003旧frontmatter和002历史任务计数存在滞后，以实际交付回执及Spec区分范围，本轮不修改归档。

计划簿记在主检出，实施/顺序复审按各Plan及当前有效规约使用唯一权威工作位；不接管他人WIP。OS apps/auto-reader仅保留组合pin。本轮仅审核并修订010～012，009/013执行工作原样保留，不修改产品源码/数据、canonical Spec或旧ledger；框架新增能力按实际owner另立最小前置，不切走或覆盖他人WIP。应用交付与OS装配分开，Linux仍有发行版前置。

## Rust / VM 回归入口（PLAN-956）

`tests/spec/backend_parity.py` 启动两套独立后端，使用相同夹具与请求序列，
比较 HTTP 状态、业务 JSON 和持久化文件字节，并冷重启验证恢复。命令参数
`--rust-command` / `--vm-command` 是真实可执行命令的 JSON 数组；
`--generated-main` 指向实际生成的 Rust main.rs，用于核对 42 条正式路由；
`--output` 必须是新的隔离目录。驱动不会改写生成代码或替换运行后端。
只规范化生成 ID、明确的时钟字段、导出文件名和隔离数据根；source_hash、
章节内容、状态及错误信息均参与比较。ph1 保持历史 signed-i32 回绕定义，
原 Rust i64 数学结果不能拿来替换已存在的书库身份。

默认 CLI 冷启动与页面验收：
`python tests/spec/vue_rust_default.py --tool-bin <配套auto-ui-tool.exe> --output <新隔离目录> --browser`。
该入口保留默认 Rust 选择，使用新构建缓存，验证真实监听进程、引擎资源与中文阅读页。
