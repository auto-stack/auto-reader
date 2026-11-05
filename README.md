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

[READER-008](docs/plans/archived/008-readest-workspace-and-library-parity.md)已落地书库/详情/批操作并归档，完整双端验收、独立复审及原生多选/字节导入仍有在册缺口。本轮新建[009交付收口](docs/plans/009-workspace-delivery-and-import-seams-closure.md)→[010排版与图片控制](docs/plans/010-reading-typography-and-controls-parity.md)→[011标注笔记本](docs/plans/011-annotations-notebook-and-interoperability.md)→[012 PDF](docs/plans/012-pdf-product-reading-and-page-locators.md)，均drafting/r1、0/8，只规划不实施；参见[批次设计](docs/design/04-readest-follow-on-program.md)。旧测试成绩不替代新界面/格式验收。

## 运行

安装对应版本的 `auto` CLI 后，从本仓根执行（READER-001 Phase 2 起的可用入口，实测）：

```sh
# Vue 前端 + AutoVM HTTP 后端（真实书库数据面）
auto run --server=vm

# VM 全轨（007 T-00核实的原生窗口+分离后端入口）
auto run -r vm --no-merge -B 17825
```

`--no-merge` 不选择后端；Vue 缺省仍为 Rust。2026-11-06 复核 reader-008
报告：`library.at` 首个被 A2R 拒绝的符号是 VM 专有 native `type_of`，
并非 `json_escape` 等显式跨模块导入。现行二进制使用 `--server vm`
可启动 Vue 与 42 路由的 VM 后端，不需要回退旧二进制或改写 back 模块导入。
错误诊断补全由语言仓 PLAN-955 提供（符号名 + API 包装层模块名）。

前端端口：`17824`（vite 监听 IPv6 回环 `localhost` 可达）。后端端口：`17825`。

**运行依赖身份（READER-005 T-00 冻结，2026-10-31）**：`auto`
`0.1.0+plan-890-verified-r7-t19-2-gbe740b6`（sha256 `e7dd7df1…dcf8`）与
`auto-ui-tool`（sha256 `4d2198b8…b47d`）。工具发现序 = `AUTO_UI_TOOL_BIN`
env 显式路径 → 已安装/配置 tool（协议核验）→ 开发解析（UI owner
`target/{debug,release}`、与 CLI 邻接目录）；`AUTO_UI_TOOL_BIN` 指向缺失
路径时启动即具名失败（exit 1，无静默回落——实测）。两个 profile 均不要求
Rust 后端（`pac.at` 不声明 `api: "rust"`）。后端端口被占用时新实例在日志
中具名报 bind 失败（os error 10048）但进程可能滞留——验收驱动以启动
deadline 判失败并以非零码退出，既有实例不受影响（实测）。

数据目录：`AUTO_READER_DATA` 环境变量优先，缺省 `~/.autoreader`。测试/复现请用
隔离目录：`bash tests/spec/run_fresh_server.sh`。

**登记中的启动限制**（跨仓框架差距，见 `docs/research/20261005-t00-runtime-capability.md` §12，不以本仓修复顶替）：

- 缺省 `auto run`（Vue 前端 + a2r Rust 后端）构建失败（动态 JSON 字段访问等
  a2r 映射未落地），120s 内后端不就绪；`pac.at` 已按 014-weather 先例不声明
  `api: "rust"`。
- 裸 `auto run -r vm` 会进入 VM+VM **merged** 模式；本应用前端数据面走
  HTTP（PLAN-043 裁定），merged 无 HTTP 服务器可达，需使用上列分离入口。
  007 T-00实测 `--no-merge -B 17825` 可启动原生窗口；`--server=vm`组合
  在该cohort仅启动后端，不能据此认定有原生窗口。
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
- [009 交付与导入收口](docs/plans/009-workspace-delivery-and-import-seams-closure.md)：drafting/r1、0/8；本轮只规划。
- [010 排版与阅读控制](docs/plans/010-reading-typography-and-controls-parity.md)：drafting/r1、0/8；本轮只规划。
- [011 标注笔记本](docs/plans/011-annotations-notebook-and-interoperability.md)：drafting/r1、0/8；本轮只规划。
- [012 PDF正式阅读](docs/plans/012-pdf-product-reading-and-page-locators.md)：drafting/r1、0/8；本轮只规划。

当前总设计/路线为coverage v7：009收口→010排版控制→011标注笔记本→012 PDF→CBZ与更多格式/辅助阅读→书源备份/同步→覆盖审计。四份计划不等于“大多数”目标完成；功能与主要页面分别验收。

[总设计](docs/design/01-product-design.md) · [路线图](docs/roadmap-v0.6.md) · [规划入口](docs/README.md)。003旧frontmatter和002历史任务计数存在滞后，以实际交付回执及Spec区分范围，本轮不修改归档。

开发/计划/顺序复审使用D:/autostack/auto-reader独立clone main、一app一写入者；OS apps/auto-reader仅保留组合pin。009～012本轮只规划，不修改产品源码/数据、canonical Spec或旧ledger；框架新增能力按实际owner另立最小前置，不切走或覆盖他人WIP。应用交付与OS装配分开，Linux仍有发行版前置。
