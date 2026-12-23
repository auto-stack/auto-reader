---
plan_id: READER-016
plan_revision: 1
review_scope: final
verdict: needs_fix
reviewed_commit: 5d43f707072a7c263f74b70cc1b707b41236e177
reviewed_at: 2026-12-23
---

# READER-016 · 独立终审 r1（final）

- **裁决**：**`needs_fix`**（第 1 轮 final review）。`AC-00`、`AC-01`、`AC-02`、`AC-04` 的 work 自有行为与测试纪律经本次独立复演闭合（统一 `vm`/`vue` 各 **26/26 PASS**，最大外层叶分别 **9.6131s** 与 **6.7063s**，`--collect` 均 exit 0，绑定哈希与输入身份完全一致）；我自设计的 5 组区分性反例中定位/批注能力闸/DLL 禁读/24 MiB ±1 预算/音频草稿与 Range 流 **全部符合预期**；`verify_import_transport` **30/30 PASS**、AutoDown API **16/16 PASS**。但 **AC-05 不满足，并连带影响 AC-03「旧格式继续兼容」与 SD-02/SD-05 的 EPUB 兼容承诺**：存在 1 个已实机复现的 **016 自身引入的 UI 遮挡回归（Finding F-01）**——016 新增的 `有声书配对` 悬浮入口覆盖在 015 排版抽屉的 `全局默认` 按钮上方并截获点击，导致真实鼠标点击「全局默认」反而打开配对对话框、书/全局域无法切换；work 报告 §6.3 将旧偏好 `P-02` 三项失败归因于「既有/基线脚本交互问题、不由 016 改动引起」的结论被本次反例证伪。
- **下一步路由**：主检出权威计划 `docs/plans/016-document-formats.md` 的 `status` 由主代理（唯一计划写入者）置回 **`executing`**；建议 reopen 受影响任务 **T-05**（配对入口 UI 落点与遮挡）与 **T-06**（双端集成、SD-05、旧回归复跑与报告归因修正），T-00～T-04 保留完成，`current_step` 按实际重开任务重算（如重开 T-05/T-06 则对应 `current_step: 5`）；**T-07 保持 `[ ]`**，T-08/T-09 保持 `[ ]`。`reviewed_commit` 固定为 `5d43f707072a7c263f74b70cc1b707b41236e177`。work 在同一工作树修复并更新受影响资产/预构建绑定与永久回归断言后重新进入 `execution_done`，交独立 review 复验 F-01 与受影响叶；保留首轮记录与全部既有回执。

## 1. 终审身份、独立性与边界

- **Reviewer 身份**：Kimi Code 独立 reviewer 子代理（与实现会话分离的全新上下文；非实现会话、非对实现会话的 resume、非实现内自检）。模型为 Kimi（运行环境未披露具体模型版本号），**不是人类评审员**；`review_scope: final`。
- **能力与上下文限制**：本次终审在共享提交工作树内执行源码阅读、哈希核验、预编译二进制/资产的真实测试运行与自设计反例重放；按授权不执行重编译、不修改 `src/`、`tests/` 或测试 oracle、不合并分支。平台证据限本机 Windows Chromium（`vue`）与 WebView2 AV（`vm`）；Linux、移动端、电纸书刷新与硬件按键不在本次覆盖（归 021）。模型可能存在漏检未覆盖交互路径的限制，因此除 26 叶外额外执行了后端/浏览器区分性反例。
- **加载的技能合同**：`C:/Users/zhaop/.agents/skills/auto-plan-review/SKILL.md`、`C:/Users/zhaop/.agents/skills/auto-plan-work/references/test-discipline.md`（2026-11-14 用户裁定）、`C:/Users/zhaop/.agents/skills/auto-plan-new/references/verification-contract.md`（本机当前安装版，仓库未冻结技能文件哈希）。
- **写入边界**：review 全程未改动工作树任何代码、测试或规范文件；唯一写入并提交到工作树的文件为本文件 `docs/reviews/reader-016-r1.md`（纯文档独立提交）。所有重放输出与脚本写入新建目录 `D:/autostack/plan-artifacts/reader-016/review-r1/` 与 `.../review-r1-scratch/`，未覆盖 work 的 `runs/formal-b08-*` 或 `legacy-runs/*`。未创建任何 junction/symlink，未停止任何他人进程；端口 8080 临时实例在测试前后均核实端口空闲并由本人 `finally` 回收。主检出 `D:/autostack/auto-reader` 全程只读（其 `docs/roadmap-v0.6.md` 原有用户未提交改动 `M` 原样保留、未触碰）。

## 2. 冻结基线核实（开始前与提交前两次核对）

| 项 | 核实值与结果 |
|---|---|
| 工作树 / 分支 | `D:/autostack/.wt/reader-016/auto-reader` / `codex/reader-016-dev` |
| 精确 `reviewed_commit` / HEAD | `5d43f707072a7c263f74b70cc1b707b41236e177`；开始时、全部重放后、提交本文件前 `git rev-parse HEAD` 均等于该值，`git status --porcelain` 为空 |
| 实施起点 base | `9c631da`（含已交付 READER-015）；`git merge-base --is-ancestor 9c631da HEAD` 为真；`git diff 9c631da..5d43f707` 共 6 个实现/测试/规范提交（`14da4e9`、`9b61908`、`e736bab`、`8973a07`、`4057ffd` 及交接报告 `5d43f70`） |
| 计划 frontmatter / 溯源 | 主检出 `D:/autostack/auto-reader/docs/plans/016-document-formats.md`：`status: execution_done`、`plan_revision: 1`、`base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7`（保留溯源）、`current_step: 7` / `total_steps: 10`、T-00～T-06 `[x]`、T-07～T-09 `[ ]`、`touched_goals: []`；计划文件 SHA-256 开始与结束均为 `7e8d0af22f434b12f038cc7a90ed2f2766b9b85e752f1ad469c03d77e3b6ff4d`（review 未写） |
| `supersedes_spec_components`（5 路径全存在且与 SD 对应） | `docs/specs/reader/real-library.md`（SD-01 段，行 414）、`library-workspace.md`（SD-01 段，行 78）、`epub-engine-reading.md`（SD-02 段，行 185）、`reading-annotations.md`（SD-03 段，行 206）、`readest-interface-parity.md`（SD-05 段，行 133） |
| `new_spec_components`（2 路径均新建存在） | `docs/specs/reader/document-formats.md`（SD-02，30 行）与 `docs/specs/reader/audiobook-pairing.md`（SD-04，28 行）。注：本仓 spec 文件采用正文「状态：…」行而非 YAML frontmatter `status`；两新文件均为 `状态：current-state · 2026-12-23`，其余被 supersede 文件保持原有 `implemented`/`current-state`/`delivered` 状态行并附 016 增量节 |
| `specs.json` | 工作树内 `find` 0 个文件，`git log -S specs.json` 无新增写入，确认未创建/写入 |
| 被测源与快照一致性 | 快照 `D:/autostack/plan-artifacts/reader-016/builds/b08/ws/d01/src` 与工作树 `src` 逐文件重算 SHA-256：**345/345 文件一致、0 差异、0 缺失**。`git diff 5d43f707 -- src tests pac.at` 在提交 Review 前为空 |

## 3. 依赖与预构建输入身份（本次亲算，非仅引用 work 报告）

权威交付清单 `D:/autostack/plan-artifacts/reader-016/builds/b08/d01-delivery.json`，其文件 SHA-256 = `46c1b2b51baca048d4e87f27080289c1c8867faa19b5ba968d51c9fc846e8882`（`profile: "dev"`，非 release）。

| 组件 | 路径/身份 | 本次核验 |
|---|---|---|
| 预构建后端二进制 | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/d01-bcc1705c-back.exe` | SHA-256 `555e8cc1dc7d40def30bac26960b8430f36606bd6461f1a5de5a86316f474095`，与 `delivery.json` 完全一致 |
| Vite UI 清单与目录 | `ui-d01.json` / `ui-d01` | 清单 SHA `2d6cba709da926dec7be1bb84f8c51aa7999b89adf0aa741c19a95233918a2c7` 匹配；清单内 **104/104** 文件 SHA 逐一匹配、0 不符 |
| 离线引擎资产与 `manifest.json` | 快照 `src/assets/engine-assets` | 清单 SHA `b0fa92a5ea2b66d318acdfb7fb657af8ae7f7358ad5cdc7d1d44a40d0d2161c2` 匹配；**277/277** 清单文件在快照与工作树两处 SHA 全部匹配。UnRAR `unrar.dll` SHA-256 实测 `82c85d0c099e3db20bae426f9476fba0b328296013d15c347ea63b6ee0893735`（`RAR_DLL_VERSION=8`）；`LICENSE-unrar.txt` SHA-256 `6ecc1687808b7d66b24f874755abfed7464d9751ed0001cd4e8e5d9bf397ff8a` |
| 其余绑定工具/运行时 | Notes 服务、AV 工具、Chromium、grant 脚本、AV 路由、Cargo.lock、Notes UI 3 文件 | 本次亲算 SHA-256 全部与 `delivery.json` 匹配（工具 `1559f541…`、Notes `2feb2c0b…`、Chrome `7f08161b…`、grant `eab467ee…`、Cargo.lock `2417845e…`、AV 路由 `c4d4e696…`） |
| 样本与种子 | `delivery.json` `fixtures` 62 项、种子库 14 本、AV 预编译缓存 | 62/62 样本 SHA-256 逐一匹配；`h.Inputs(delivery)` 构造与 `_verify()` 全量校验在测试前真实执行通过 |
| Cargo 解析版本核对 | `Cargo.toml` 直接依赖 `=0.22.1`（base64）等 | `Cargo.toml` 固定 `zip = "=3.0.0"`、`png = "=0.18.1"`、`base64 = "=0.22.1"` 等；`Cargo.lock` 同时含直接依赖 `base64 0.22.1`（checksum `72b3254f…` 与报告一致）与传递依赖 `base64 0.23.1`，报告表列的是直接依赖版本，准确 |
| 脚本绑定哈希 | 工作树 `tests/product/verify_document_formats.py` 与 `reading015_harness.py` | `script_sha256 = 875fb105c1ec01315a560731694354249403d427da2cf05b12392df76e2b7b55`；`harness_sha256 = 55059711357083227ced543e051343bf13ddd4fd2824e1c4a41c1cd5e3d6584f`。双端统一运行与全部 52 份回执的四个绑定哈希完全一致 |

**关于 work 披露的「准备后 JS 资产同步」身份评估**：work 在 `b08` 准备后同步了快照 `src/assets/engine-assets/` 中的 `format-adapter-016.js`、`engine-adapter.js` 与 `manifest.json` 并更新 `delivery.json` 的 `engine_manifest` 字段。本次实测：① 重算快照全树 `tree_fingerprint`（与 `prepare_reading_build.py:68` 同算法）= `8663d25d07dd45a99b405ffafa28e1ded7059cf5b37e4dd7c10b311ec566b4cf`，与 `delivery.json` `source_fingerprint` **完全一致**；② 快照 `src` 与工作树 `src` 345/345 一致；③ 二进制与 Vite 产物未变且哈希匹配；④ `Inputs._verify()` 每次子进程启动前强制校验 `manifest.json` 哈希及其内全部 277 个资产文件哈希，全部通过。因此输入身份链可审计、闭合，**无需因此重新预构建**。

## 4. 可达隐式构建与测试纪律审计

结论：**本次核验的日常预构建统一入口与偏好 `--inputs` 入口不存在可达隐式构建；未发现 release 路径用于日常验证；新叶计时完备且均 ≤10.000s。**

1. **调用链与零构建**：`verify_document_formats.py` 外层 `main()` 先执行 `h.Inputs(str(args.inputs))` 预检（缺/旧资产抛 `PrepStale`，无现场编译分支），再逐叶启动 `python -B verify_document_formats.py ... --case <leaf> --child` 子进程。全文检索 `verify_document_formats.py` 与 `reading015_harness.py` 的所有 `subprocess`/`Popen` 点：仅启动预编译后端二进制（`Backend`）、预编译 Notes 二进制、预编译 AV 工具（`tool --internal-vm-exec-ace src/front/app.at`）、外层自调子进程 `sys.executable -B` 与回收自有进程树的 `taskkill`；**0 处 `cargo`/`rustc`/`npm`/`auto run`/`gen-vue`/ensure-built**。`CaseContext`/`open_engine`/`boot_vm_page`/`StaticUI` 均直接消费预构建 `ui-d01`、预编译后端和 `engine_assets`。
2. **AV 缓存未命中/错误恢复分支**：`AVSession`（`reading015_harness.py:570-584`）强制 `AUTO_AV_LAZY="0"`、`AUTO_AV_CACHE_DIR=<预编译缓存>`、`AUTO_UI_AV_ROUTES_SHA256=<绑定哈希>`，若 14s 内找不到对应 `native-host`/`pdf-host`/`dual-host` WebView2 表面目标则停止进程并抛具名 `AssertionError`（行 610-612）；后端 6s 内未监听抛 `PrepStale`（行 252）。无惰性编译回退。`vm` 叶在真实 WebView2 页面上打开产品 `native-host.html` 引擎表面（通过 `open_engine` 调 `/api/reader/epub/open` 获取同源会话 URL 后 `page.goto` 到目标格式 URL；书架入口 `F-01b` 经预编译 `"/"` 路由挂载），`F-07b` 的 `vm` 轨道走 DOM/HTTP 断言在同一 WebView2 会话页执行。
3. **计时口径**：外层对每个叶子 `subprocess.run` 从子进程启动前计时到子进程退出后结束（`outer_wall_s`），包含 Python 启动、`CaseContext`/`Inputs` 校验、`Backend` 启动、全部操作/断言与清理。子进程回执另记录 `prep_s`、`child_body_s`、`cleanup_s`（并写入 `details.timing_phases`）与 `child_internal_wall_s`。细微口径说明：`CaseContext.__init__`（含 `Inputs` 哈希校验）发生在 `t_prep0` 打点之前，故回执 `prep_s` 仅计 `Backend.__enter__`（约 0.11～0.16s），但 `CaseContext` 初始化完整落在 `outer_wall_s` 内，且 52 份回执 `outer_wall_s`/`prep_s`/`child_body_s`/`cleanup_s`/`timing_phases` **无一缺失**，外层计时门严格按 `outer_wall_s > 10.0` 判 FAIL，纪律满足（列为非阻断计时说明）。
4. **预构建与 profile**：`prepare_document_build.py` 为独立显式准备脚本（不会被测试体调用）；`b08` 实际执行命令无 `--skip-*`/`--resume`（见 `prep-meta.json` `cmd`），`profile: "dev"`、`cargo build --offline`（debug target）、`NODE_ENV=development` Vite dev。`prepare_document_build.py` 提供 `--skip-*` 可选参数属显式人工准备开关，不影响 `b08` 干净准备事实。

## 5. AC-00～AC-07 与 SD-01～SD-05 证据映射

### 5.1 验收标准映射

| AC | owner_stage | 本次独立核验的代码与测试证据 | 本次状态 |
|---|---|---|---|
| AC-00（解析器/许可/预算/015、017 接口与图册冻结） | work | §5「T-00/T-01 冻结参数…」与 `engine.rs` 常量（`PARSER_VERSION="reader016-fmt-1"`、`MAX_BOOK_BYTES=31_457_280`、`MAX_ENTRY_UNP=25_165_824`、`MAX_IMAGE_UNP=16_777_216` 等）、`unrar.dll` digest 与许可文件核验一致；`/api/library/books/:id/capabilities` 与 `/formats-capabilities` 同一实现且返回一致（CE-2 实测 `alias_same=True`）；定位三种新 kind 在 `locator.at`/`library.at` 与 SD-03 一致；图 24 存在且读图清晰，已在 README/`plan-prompts.json`/`index.html` 登记并如实声明为 HTML/CSS 渲染（非 imagegen） | PASS（图 24 非 AI 生图属如实披露边界，见 §9 非阻断说明） |
| AC-01（三入口导入/去重/回滚/ZIP 勾选与资源限制） | work | 代码：`src/back/formats.at`、`uploads.at`、`library.at`、`src/front/pages/bookshelf.at`、`src/front/file_host.ts`；`engine.rs:860-912` 原始中央目录/路径/重名/24 MiB/16 MiB/128 MiB/200:1 检查与 `zip_read_entry` 解压硬闸。测试：`F-01a/b/c`（26 叶注册表含全部叶子，`--list` 实测 26 行）在 reviewer 重跑 `vm`/`vue` 全 PASS（三入口、ZIP 勾选与取消、部分成功、成员字节查重、冷重启无幽灵项、30 MiB ±1 `too_large`、bomb/unsafe/duplicate 拒绝）。另本次自设计 CE-4 独立验证 **24 MiB 非图片解压字节 ±1**：`25,165,824 B` 导入 `ok`（书目 +1），`25,165,825 B` 拒绝 `entry_limit`（书目 +0） | PASS |
| AC-02（CBZ/CBR 页序/单双页/RTL/条漫/缩放/书签/坏页/重开） | work | `format-adapter-016.js` 漫画工具条与 `comic.at`/`comic/meta`/`comic/page`；`F-02a/b/c` 双端 reviewer 重跑全 PASS：7 页自然序 `0-cover,1,2,3-wide,4-bad,5,10`、单/双页与 RTL 保原页 `pageIndex=2`、条漫 `flowAttr=scrolled`/`scrollGap=0`/`scaleFactor=137`、像素探针红色封面 RGB≈(210,50,50)、坏页（index 4）重试仍坏保留原页、跳过到 5、缩略图跳 2、关闭 `disposed=true` 且 `page_requests_inflight=0`/`tracked_controllers=0`、冷重开书签在原页 2 命中；CE-2 另证纯图像页 `page_image` 定位 `match:true` | PASS |
| AC-03（MOBI/AZW/AZW3/FB2/FBZ/HTML/网页正文、目录、搜索、定位、批注回访与旧格式兼容） | work | `F-03a`～`g`、`F-04a`～`e`、`F-05a/b` 双端 reviewer 重跑全 PASS（各文本格式正文中英文/中文原句、FBZ 精确选 `real.fb2` 不回退诱饵且 `format:"fbz"`、跨容器同成员字节查重为 `duplicate`、KF8/MOBI6 组合容器与坏封面降级/DRM `drm_protected` 拒绝、HTML 净化横幅与零外网、旧 EPUB 嵌入字体/SVG 封面、TXT/MD、旧库冷升级与 PDF/AutoDown 旧锚）；CE-1 在 `chinese.azw3` 独立验证 `fmt_text` 录入/核验与失配重定位全部通过。**但「旧格式继续兼容」在 EPUB 阅读页排版偏好作用域切换上被 016 悬浮配对按钮破坏（Finding F-01）**，旧 `verify_reading_preferences.py` `P-02` 双端失败且根因为 016 遮挡 | **FAIL（受 F-01 影响）** |
| AC-04（MP3/M4A/M4B 与旁白索引、试听、确认、失败保留、解除、017 清单） | work | `audio_pairing.at` 与 SD-04 一致；`F-06a/b/c` 双端 reviewer 重跑全 PASS（缺序/多余未配、M4B 章界 0/4000/8000/12000ms 与 PyAV oracle 对拍、错换/取消不动旧配对文件、解除不动用户文件、移走音轨 `missing:true` 且正文可读、SMIL 旁白 1 轨 3 段精确毫秒与 `text_id`）。本次 CE-5 另证：跨书草稿 confirm 拒绝 `stale_draft`、同书新草稿取代旧草稿后旧 `draft_id` confirm 拒绝 `stale_draft` 且不落盘、`Range: bytes=100-199` 返回 **HTTP 206** 与 `Content-Range: bytes 100-199/43950`、100 字节与源文件切片逐字节一致。017 真实播放消费片段的跨计划联合复测按 §6 明确留给 017 阶段（非 016 自有闭合项） | PASS（work 自有部分；017 联合消费复测列非阻断后续） |
| AC-05（F-05/07 两端状态、资源释放、回归与来源校验） | work | `F-05a/b`、`F-07a/b/c` reviewer 双端重跑全 PASS（快速切换 `format016` 与 `bookId` 正确、旧 `seq` 不覆盖新提案、错 `source_hash`/跨书/删书/旧会话 `locator` 拒、跨书 JSON 回导拒、`.dll` 与缺资产 404、1200/480/375 与暗色/输入框按键守卫）；`verify_import_transport` 30/30、AutoDown API 16/16 本次重跑通过。**但受影响旧回归 `verify_reading_preferences.py --inputs` 双端 `P-02` 3 项失败（本次亲跑 `vue` 25/28），且已证明由 016 悬浮 `pairBar` 遮挡 `全局默认` 引起（Finding F-01），不满足「回归有实证」且无已知未解决必检失败项的终审前提** | **FAIL（Finding F-01）** |
| AC-06（独立终审复演 AC-00～05） | review | 本 Review 独立执行（非实现上下文）；因 F-01 未闭合，不能授予 final pass | FAIL / `needs_fix` |
| AC-07（合并、规范、图册、报告、归档与清理可追踪） | merge | 留交 merge 阶段（合并复验、规范/图册链接发布、路线图与 ownership 归档链接、归档与 `wt-guard` 清理） | PENDING（merge-owned） |

### 5.2 SD-01～SD-05 规范增量核验

| SD | 交付路径与状态行 | 与批准合同和实际行为核对 | 本次状态 |
|---|---|---|---|
| SD-01 | `real-library.md`（行 414）、`library-workspace.md`（行 78），原有状态行 + 016 段 | 后缀集合、三入口汇入、内容识别与错配、冻结预算表、`.zip` 单选/多选/票据退回 `received`/嵌套 `nested_zip`/成员 sha 去重、回滚清理、能力清单 10 字段与服务端 `capability_denied` 均与代码/F-01/CE-2/CE-4 一致。可选细化（非阻断）：把非书 `.zip` 的具名拒绝码 `zip_no_books` 写进 SD-01 文本便于后续脚本对齐 | 一致（通过） |
| SD-02 | 新建 `document-formats.md`（`状态：current-state`），更新 `epub-engine-reading.md`（行 185） | sidecar 自包含/UnRAR 绑定与 `.dll` 禁 HTTP、单 `book_id` 与 FBZ 成员 sha `source_hash`+`outer_sha256`、投影/缓存与 `sec-N`、MIME 与 `format-adapter-016.js` 分派、HTML 净化与 MHTML `duplicate_resources`、FB2 XXE 拒绝、漫画页操作与 `view.close` 释放、资源端点均已核实。`epub-engine-reading.md` 声称「EPUB …保持不变」，而 016 `pairBar` 实际遮挡 EPUB 排版抽屉 `全局默认`（F-01），该兼容陈述当前与产品行为冲突 | 部分不一致（随 F-01 修复后复核） |
| SD-03 | `reading-annotations.md`（行 206，锚 `reader-016-sd-03`） | `fmt_text`/`page_image`/`audio_point` 字段与 `locator.at:339`/`library.at:3735+` 一致：`fmt_text` 录入 `cfi` 恒 `""`、核验走 `locator_emit` canonical 重建并核 `source_hash`/`format`/`parser_version`/逐字 `quote`/context/occurrence；`context` 或 `parser_version` 或 `source_hash` 变更均返回 `needs_relocate: ...`（CE-1 实测 4 项全部 `match:false`）；纯图像页写端点返回 `capability_denied` 且零写入（CE-2 实测）；跨书 JSON 回导拒绝与 Notes 未授权保持本地草稿边界一致 | 一致（通过） |
| SD-04 | 新建 `audiobook-pairing.md`（`状态：current-state`） | 与 `audio_pairing.at` 核对：路径引用不删用户原件、managed 上传受管复制、MP3/MP4 元数据与时长、平面音章顺序偏移算法、草稿 `<data>/audio-pairing-drafts/<bid>.json` 含 `draft_id` 与原子写、先全探测再写草稿、`stale_draft`/`source_changed` 保护、Range 流端点不接收客户端路径且 sha 核对后 206 流式返回、解除与缺轨策略、017 消费字段均一致（F-06 双端 + CE-5 实证） | 一致（通过） |
| SD-05 | `readest-interface-parity.md`（行 133） | 书架导入勾选/逐书回执、漫画工具条与纯图像页能力裁剪、HTML 净化横幅、多视口/明暗/键盘与未支持能力（019/020 在线源、017 TTS/播放跟随、Notes 未授权共享正文）均如实描述。SD-05 写「EPUB 表面右上提供“有声书配对”入口」：右上入口本身存在，但其当前 `z-index:56` 实现遮挡 015 抽屉 `全局默认` 并造成误触打开配对，与 §5「015 窗格/位置消费侧不变」冲突 | 不一致（受 F-01 影响，位置约束需明确） |

## 6. 本次 reviewer 亲自执行的检查（区分 work 既有证据）

以下全部输出均写入 reviewer 新建目录 `D:/autostack/plan-artifacts/reader-016/review-r1/`（work 的 `runs/formal-b08-*`、`legacy-runs/*` 原样未动）。

### 6.1 机器占用检查与有界等待

每次统一运行与预构建消费测试前均用 PowerShell `Get-Process cargo,rustc` 检查，结果均为 **0** 个编译进程（本机无占用，未停止任何进程）；runner 自身 `wait_build_idle` 亦记录：统一 `vm` `resource_wait_s=0.026`（`occupancy_at_start.count=0`，`end_count=0`），统一 `vue` `resource_wait_s=0.034`（`end_count=0`）。`vm` 与 `vue` **严格串行**执行（未并发跑任何测试套件）， runner 内置轮询间隔 ≤3s 并打印等待进度。

### 6.2 测试纪律指定会话报告表（区分本次实测与复用）

下表全部行均为**本次 reviewer 亲跑实测**；work 既有数据单独列在 §6.6 复用对照，绝不混充本次运行。

| Test module / actual scope | Result and executed/excluded counts | Preparation/build | Discovery | Tests | Cleanup | Total wall time |
|---|---|---|---|---|---|---|
| `verify_document_formats.py --list`（工作树 cwd） | 列出 26 叶（`F-01a`..`F-07c`），exit 0 | 0s（预构建已就绪，脚本内无构建） | 0.280166s（整脚本外层墙钟，内部未分打点） | 未执行产品叶 | 未观测（进程直接退出） | 外层 0.280166s |
| `verify_document_formats.py --self-test`（工作树 cwd） | 8/8 反例检查 PASS（含 `over_10s_rejected` 10.001s 拒、缺叶 exit 3、混哈希拒、错 case 拒等），exit 0 | 0s（合成回执内存测试） | 含于外层，未单独观测 | 含于外层，未单独观测 | 未观测（进程直接退出） | 外层 0.272358s（另一次早期运行实测 0.369s） |
| 统一 `verify_document_formats.py --profile vm` 26 叶完整预构建运行 | **PASS 26 / FAIL 0 / NOT_RUN 0 / 预期 26**，父组 `F-01`～`F-07` **7/7 PASS**；无排除叶 | 0s 现场构建（预构建复用；子进程内 `prep_s` 求和 3.5065s） | 未单独计时（`--list` 单列） | 子进程 `child_body_s` 求和 105.8301s（不含启动/Inputs 等内部开销） | 子进程 `cleanup_s` 求和 18.8521s | runner 总墙钟 **154.193s**（`total_outer_wall_s`）；26 叶外层 `outer_wall_s` 求和 154.1554s；另加 occupancy wait 0.026s；runner exit 0 |
| 统一 `vm` 随后 `--collect`（同 reviewer 目录） | `expected=26, receipts=26, pass=26, fail=0, not_run=0` | 0s | 未观测 | 未重跑产品 | 未观测 | 未单独观测（含于组合命令，约 <1s） |
| 统一 `verify_document_formats.py --profile vue` 26 叶完整预构建运行 | **PASS 26 / FAIL 0 / NOT_RUN 0 / 预期 26**，父组 **7/7 PASS**；无排除叶 | 0s 现场构建（子进程 `prep_s` 求和 3.4975s） | 未单独计时 | 子进程 `child_body_s` 求和 44.7282s | 子进程 `cleanup_s` 求和 15.5286s | runner 总墙钟 **91.762s**；26 叶外层 `outer_wall_s` 求和 91.7223s；occupancy wait 0.034s；runner exit 0 |
| 统一 `vue` 随后 `--collect`（同 reviewer 目录） | `expected=26, receipts=26, pass=26, fail=0, not_run=0` | 0s | 未观测 | 未重跑产品 | 未观测 | 未单独观测（约 <1s） |
| `verify_import_transport.py --server-bin <b08 bin> --engine-assets <b08 assets> --server rust --out-dir review-r1/import-transport` | **PASS=30/30**，exit 0（30 例全执行、0 排除） | 0s（预编译 `--server-bin` 零构建模式） | 脚本内固定 30 项，未单独计时 | 未逐例独立打点汇总 | 脚本内自清理，未单独观测 | 整命令外层约 **10s 级**（含在组合 Bash 12.24s 内；逐例回执记 `cover_size_boundary` 1.410s 等） |
| AutoDown API：`READER_TEST_API=<b08 bin> READER_BOOKS=D:/autostack/auto-reader/auto-reader-books python -B -m pytest -q tests/product/test_autodown_reader.py` | **16 passed / 16 expected**（0 skip），exit 0 | 0s（pytest fixture 直接 `Popen` 预编译二进制） | 未单独计时 | pytest 报告 **50.93s**（含 fixture setup/teardown） | 含于 pytest 50.93s，未单列 | Bash 组合段内实测 pytest 50.93s |
| `verify_reading_preferences.py --inputs <b08> --profile vue --out-dir review-r1/prefs-vue` | **25/28 PASS**（`P-01`/`P-03`/`P-04`/`P-05` 组 PASS；`P-02` 组 FAIL，3 条 `case` 失败），exit 1 | 0s（`main_prebuilt` 预构建路径） | 固定 28 条记录 | 逐条 `secs` 见 `summary.json`（如 P-02 三条 5.88/2.55/0.02s） | 含于脚本流程，未单列 | 与上项顺序执行的组合 Bash 总墙钟 **101.717s**（本项约 50s） |
| `verify_epub.py --profile vue`（非 `--auto`，对本人全新 8080 预编译实例） | **PASS=21 / FAIL=1**（共 22 项检查），exit 1；唯一失败 `E-05 reject plain zip (non-epub ext)` | 0s（手工 `Popen` 预编译二进制，`AUTO_HTTP_PORT=8080`） | 固定 22 检查 | 未逐项计时 | 本人脚本 `finally` 回收 PID，端口 8080 测后核实空闲 | 子进程实测 **0.438s**（整 Python 脚本外层 0.466s） |

注：本环境 `--collect` 会把同目录 `summary.json` 重写为 collect 汇总（仅含 `status/exit_code/parents/cases/script_sha256/.../counts/errors`），因此统一 runner 写出的 `total_outer_wall_s` 与 `occupancy` 以原始运行日志 `review-r1/unified-vm.log`、`unified-vue.log` 末行和首行 `[occupancy]` 记录为准（上表已如实按日志值引用），每叶 `outer_wall_s` 与阶段字段在 `leaves/<lid>/receipt.json` 中完整未变。work 的 `runs/formal-b08-*/summary.json` 同样已被 `--collect` 覆盖（顶层 `total_outer_wall_s=None`），其总墙钟值见已提交 `unified-summary.json` 的 `formal_unified` 字段。

### 6.3 逐叶外层 `outer_wall_s` 与子进程阶段时间（本次实测）

全部 26 叶在两个 profile 的 `outer_wall_s` 均非空、>0 且 **≤10.000s**；回执 `status` 全为 `PASS`、`error` 为空、`details` 非空。格式为 `外层s (prep_s/body_s/cleanup_s)`：

| 叶 | 父组 | VM outer (s) (prep/body/clean) | Vue outer (s) (prep/body/clean) | 双端状态 / ≤10s 门 |
|---|---|---|---|---|
| F-01a | F-01 | 2.1548 (0.1172/0.7792/0.2739) | 2.1532 (0.1431/0.7986/0.2305) | PASS / PASS |
| F-01b | F-01 | 7.4885 (0.1376/5.4302/0.9374) | 4.4286 (0.1428/2.5146/0.7585) | PASS / PASS |
| F-01c | F-01 | 2.1130 (0.1145/0.8055/0.2275) | 2.2818 (0.1445/0.9320/0.2280) | PASS / PASS |
| F-02a | F-02 | 8.7060 (0.1459/6.4929/1.0741) | 4.6515 (0.1266/2.8496/0.6406) | PASS / PASS |
| F-02b | F-02 | 9.0722 (0.1436/6.9106/1.0624) | 3.9670 (0.1516/1.9857/0.7089) | PASS / PASS |
| F-02c | F-02 | 7.4601 (0.1285/5.2861/1.0456) | 3.4065 (0.1218/1.4993/0.6579) | PASS / PASS |
| F-03a | F-03 | 1.7181 (0.1153/0.4034/0.2390) | 1.8080 (0.1307/0.2938/0.2333) | PASS / PASS |
| F-03b | F-03 | **9.6131** (0.1532/7.4026/1.0132) | 5.6292 (0.1251/3.7008/0.7094) | PASS / PASS |
| F-03c | F-03 | 2.7154 (0.1227/1.4048/0.2312) | 3.0611 (0.1276/1.5777/0.2495) | PASS / PASS |
| F-03d | F-03 | 6.4366 (0.1211/4.2394/1.0844) | 2.9910 (0.1265/0.9832/0.8221) | PASS / PASS |
| F-03e | F-03 | 2.9332 (0.1456/1.4950/0.2544) | 2.9239 (0.1271/1.4741/0.2499) | PASS / PASS |
| F-03f | F-03 | 9.5745 (0.1646/7.3090/1.0307) | 5.4304 (0.1487/3.5842/0.6805) | PASS / PASS |
| F-03g | F-03 | 8.1986 (0.1539/6.2565/0.7657) | 4.3126 (0.1529/2.4643/0.7225) | PASS / PASS |
| F-04a | F-04 | 6.5736 (0.1237/4.3131/1.0798) | 2.7056 (0.1251/0.9826/0.5820) | PASS / PASS |
| F-04b | F-04 | 9.2247 (0.1338/7.1469/0.9901) | 5.6918 (0.1282/3.7498/0.7491) | PASS / PASS |
| F-04c | F-04 | 6.5800 (0.1329/4.2588/1.1994) | 3.0831 (0.1259/1.1390/0.7247) | PASS / PASS |
| F-04d | F-04 | 7.0302 (0.1207/4.6237/1.2239) | 3.1397 (0.1519/1.0121/0.8719) | PASS / PASS |
| F-04e | F-04 | 6.7094 (0.1525/4.6562/0.8856) | 2.8518 (0.1444/0.9255/0.6610) | PASS / PASS |
| F-05a | F-05 | 7.3602 (0.1396/5.4210/0.7876) | 3.8005 (0.1215/1.8856/0.6662) | PASS / PASS |
| F-05b | F-05 | 2.2147 (0.1127/0.9373/0.2161) | 2.4289 (0.1175/0.8946/0.2598) | PASS / PASS |
| F-06a | F-06 | 1.5523 (0.1464/0.1931/0.2364) | 1.5711 (0.1432/0.1478/0.2592) | PASS / PASS |
| F-06b | F-06 | 1.5494 (0.1489/0.2043/0.2192) | 1.5278 (0.1255/0.0844/0.2454) | PASS / PASS |
| F-06c | F-06 | 7.6355 (0.1466/5.6331/0.8639) | 3.7372 (0.1364/1.8332/0.6961) | PASS / PASS |
| F-07a | F-07 | 7.7490 (0.1455/5.7961/0.7821) | 3.5794 (0.1235/1.6130/0.7470) | PASS / PASS |
| F-07b | F-07 | 3.7375 (0.1158/2.4057/0.2367) | 3.8543 (0.1380/2.2686/0.2957) | PASS / PASS |
| F-07c | F-07 | 8.0548 (0.1237/6.0256/0.8918) | **6.7063** (0.1474/3.5341/1.8789) | PASS / PASS |

最大外层叶：VM **F-03b = 9.6131s**（work 正式运行为 9.7371s），Vue **F-07c = 6.7063s**（work 正式运行为 5.6883s，其最大叶是 `F-03f`）。VM 的 `F-03b`（9.6131s）与 `F-03f`（9.5745s）接近 10s 上限但未超，repair 重跑后应继续关注这两叶的余量。

### 6.4 绑定哈希与四哈希一致性

本次统一 `vm`、`vue` 顶层及全部 52 条叶回执中：
- `script_sha256 = 875fb105c1ec01315a560731694354249403d427da2cf05b12392df76e2b7b55` —— 与期望和工作报告一致，且与工作树当前脚本实算一致；
- `harness_sha256 = 55059711357083227ced543e051343bf13ddd4fd2824e1c4a41c1cd5e3d6584f` —— 一致；
- `inputs_sha256 = 46c1b2b51baca048d4e87f27080289c1c8867faa19b5ba968d51c9fc846e8882` —— 一致；
- `binary_sha256 = 555e8cc1dc7d40def30bac26960b8430f36606bd6461f1a5de5a86316f474095` —— 一致。

### 6.5 我自设计的区分性反例（非照搬 work 叶断言）

均在隔离临时 `AUTO_READER_DATA` 下使用 `b08` 预编译二进制/资产实测，完整机器可读结果在 `review-r1/counterexamples/counterexamples.json`（脚本 `review-r1-scratch/counterexamples.py`）。为使审查文档在 merge 清理 `plan-artifacts` 后仍可独立复演，关键输入与结果如下固化：

| 反例 | 输入与入口 | 期望 | 实测结果 | 判定 |
|---|---|---|---|---|
| **CE-1** `fmt_text` 多字段变异 + 正控 | 导入 `chinese.azw3`（fixture sha `967962f0…`，`format=azw3`）→ `/api/reader/epub/open` + `/api/reader/locator`（`locator_select`, `resource_index=0`, `text_quote="。\nKF8中文句重复：长"`）生成 canonical 定位（`cfi=""`, `parser_version="reader016-fmt-1"`, `context.before="章 长安月\nKF8中文句：长安一片月，万户捣衣声"`）；POST `/api/library/locator/verify` | 未变正控 `match:true`；`context.before`/`context.after`/`parser_version`/`source_hash` 任一变异与跨书核验均 `match:false` 且具名 `needs_relocate`，不自动跳第一处；最后再验原定位仍 `true` | 4 项变异逐一实测：`match:false`，reason 分别为 `needs_relocate: context.before mismatch at claimed occurrence (may point at another occurrence)`、`needs_relocate: context.after mismatch ...`、`needs_relocate: parser_version mismatch`、`needs_relocate: source_hash mismatch (source revised)`；跨书（`book6.mobi`）`match:false`；变异前后正控均 `match:true` | PASS |
| **CE-2** 纯图像 CBZ/CBR 文字批注写闸 + 端点别名 + 正控 | 导入 `comic.cbz` 与 `comic.cbr`；核对 `/capabilities` 与 `/formats-capabilities` 别名；每本分别对 `/api/library/annotations-styled`（`kind=highlight`）与 `/api/library/annotations-v2`（`kind=highlight` 和 `kind=note`）共 6 次尝试写假文字 `quote="不存在的假文字批注"`，前后统计 `/api/library/annotations` 条数；正控 POST 合法 `page_image` 定位（`page_index=2, nx="0.5", ny="0.5"`）核验 | 两本 `text_selection/annotation/search=false`、`page_bookmark=true`；6 次文字写全部具名拒绝且批注数增加 **0**；合法 `page_image` 核验 `match:true` | 6 次全部 `ok:false`、message 均为 `capability_denied: 漫画纯图像页仅支持带页锚的页书签`；两本书批注数均 `0 -> 0`；两个 capabilities 端点返回 `capabilities` 逐字段相等；`page_image` 返回 `{ok:true, match:true}` | PASS |
| **CE-3** HTTP `.dll` 禁读与大小写变体、允许资产正控 | `GET /api/reader/asset/unrar.dll`、`/api/reader/asset/UNRAR.DLL`、`/api/reader/asset/engine-adapter.js` | `.dll` 大小写均 404；允许引擎资产 200 且字节 SHA 匹配 `manifest.json` | `404` / `404` / `200`；`engine-adapter.js` 响应体 SHA-256 与 `manifest.json` 中摘要一致 | PASS |
| **CE-4** 24 MiB 非图片成员 ±1 与 `.zip` 单书自动选入 | 在 reviewer scratch 自造两个 ZIP（成员 `books/exact.fb2`，XML 注释内填非重复 base64 填充）：精确非图片解压 `25,165,824 B`（压缩后外层 18,954,473 B，压缩比约 1.33:1，避开 ratio 干扰）与 `25,165,825 B`；POST `/api/library/import` | `==24 MiB` 接受且书目 +1；`+1 B` 具名 `entry_limit` 拒绝且书目 +0 | 精确档 `code:"ok"`、`format:"fb2"`、书目 `4 -> 5`（+1）；+1 档 `code:"entry_limit"`（message `压缩包成员解压字节超过单项上限`）、书目不变（+0） | PASS |
| **CE-5** 音频跨书草稿/取代草稿/Range 流 | 导入 `pair.epub`（书 A）与 `epub_b`（书 B），用 `track-1.mp3`/`track-2.mp3` 在 A、B 各自 `prepare` 草稿；① 用 A 的 `draft_id` 对 B `confirm`；② 在 A 上 `prepare` 新草稿 D2 后用旧草稿 D1 `confirm`；③ `confirm` D2 后带 `Range: bytes=100-199` 请求 `/api/reader/audio/stream` | ①② 均拒绝 `stale_draft` 且未产生意外配对落盘；③ 206 且字节等于源文件 100..199 切片 | ① `ok:false, code:"stale_draft"`，B `found:false`；② 旧 D1 `ok:false, code:"stale_draft"`，A 仍 `found:false`；当前 D2 `confirm` `ok:true`；③ HTTP **206**，`Content-Range: bytes 100-199/43950`，body 长 100 且与源切片逐字节相同 | PASS |

另对 F-07b 等内部代码疑点核查：`locator_verify_core` 先经 `valid_locator_document` 与 `locator_emit` canonical 重建，非 EPUB 锚不送 `epubcfi` 深检（SD-03 行 213 合同一致）；`fmt_loc_emit_dispatch` 用输入 `parser_version` 重建再与当前投影版本比对，不会吞掉版本失配。

### 6.6 work 既有证据只读对照（非本次重跑）

- `docs/plans/evidence/016/unified-summary.json`（已在 `5d43f70` 提交）记录 work 正式 `b08`：`resource_wait_s=160.0s`、准备总墙钟 `734.836s`、`gen_vue=305.220376s`、`cargo_dev=40.593831s`、`vite_dev=23.304913s`、`fixtures15_gen=10.764s`、`fixtures16_gen=10.487s`、AV 路由编译 `158.392s`（prior prep 证据，本次未重跑构建）。其 `formal_unified` 记录 `vm` 26/26、最大外层 9.7371s、统一总墙钟 152.518s，`vue` 26/26、最大 5.6883s、总墙钟 86.894s；本次 reviewer 独立重跑结果与之同量级且均全 PASS。26 张固化截图文件 SHA-256 与 `unified-summary.json` 清单逐一匹配（0 不符）。
- work 旧回归复用记录（`D:/autostack/plan-artifacts/reader-016/legacy-runs/r2/` 等）：`verify_reading_preferences.py` `r2` `prefs-vue` 与 `prefs-vm` 的 `summary.json` 均为 `mode:"prebuilt-inputs"`、**25/28 PASS**，失败 3 条与本次亲跑 `vue` 完全相同（`P-02.scope-priority` `global=None book=20 eff=20`、`P-02.panel-reset-fallback` `book={'font_size': 20, 'columns': 4} eff=20`、`P-02.legacy-mapping` `legacy={'font_size': 19, 'line_height': 16} put=True`）。work 报告 §6 的 PDF `service` 11/11、`vue` 7/7、`vm` 5/5 与 AutoDown 浏览器 6/6 本次未重跑（留作 work 声称核对与 merge 组合复测参考；本次已独立重跑 `import_transport` 30/30 与 AutoDown API 16/16）。

## 7. 两项旧回归残余的独立裁定

### 7.1 `verify_epub.py` 的 `zipfx.zip`（`zip_no_books` vs `unsupported`）——**非阻断，裁定可接受**

- **本次实测**：在确认 8080 端口空闲后启动本人隔离 `AUTO_READER_DATA` 的 `b08` 预编译二进制，运行 `python -B tests/epub/verify_epub.py --profile vue`（非 `--auto`，exit 1，`PASS=21 FAIL=1`）。唯一 FAIL 为 `E-05 reject plain zip (non-epub ext)`。脚本该处实际断言是集合成员 `rr.get("code") in {"decode_error", "epub_invalid", "unsupported"}`（`tests/epub/verify_epub.py:247`，旧注释写于 009 cohort「`.zip` 扩展名前置拒绝」时期），并非仅等于单个字符串——这点比 work 报告 §6.2 的措辞更精确，但未修改旧 oracle，如实复现失败。
- **实际产品响应**：`{"ok": false, "code": "zip_no_books", "message": "压缩包内没有可识别的书籍成员", "book_id": "", "existing_id": ""}`（`engine.rs:1078` 内容探测后无书籍成员且无图片时返回）。另以只含 `a.txt` 的新 ZIP 在全新实例实测：导入前后书目数 **0 → 0**，零写入。
- **裁定理由**：016 批准 §5 与 SD-01 已将 `.zip` 列为受支持书籍容器族，容器内成员类型核验自然后移到内容级；非书籍 ZIP 仍被明确拒绝（`ok:false`、空 `book_id`、零书目写入）且返回具名业务码 `zip_no_books`，不冒充成功、不写幽灵索引，符合 §5 预算表「所有入口同码」的精神。旧测试把扩展名级拒绝码写死在可接受集合里是 009 扩展名前置策略的历史断言。**该差异不削弱 AC-01，也不构成 AC-03/AC-05 阻断项**，作为已批准规则演进导致的旧脚本具名码预期差异接受。非阻断建议：work 在修复报告时可把 §6.2 的「断言精确字符串」表述修正为「可接受集合不含 `zip_no_books`」，并可在 SD-01 补记 `zip_no_books` 码名。

### 7.2 `verify_reading_preferences.py` `P-02` 三项失败——**阻断（`needs_fix`），证实为 016 自身 UI 回归而非既有脚本问题**

- 本次亲跑 `verify_reading_preferences.py --inputs <b08> --profile vue --out-dir review-r1/prefs-vue` 得 **25/28 PASS**（`P-01`/`P-03`/`P-04`/`P-05` 全 PASS，28 条中仅 `P-02.scope-priority`、`P-02.panel-reset-fallback`、`P-02.legacy-mapping` 3 条 FAIL）；work `r2` 的 `vue`/`vm` 证据同样是 25/28 且明细逐字相同。`P-02.legacy-mapping` 中 `legacy.font_size=19` 与 `put=True` 本身已正确，仅因 `effective` 仍卡在 book 域的 `20` 不在 `(eff0+2, 19)` 内而连锁失败。
- work 报告 §6.3 归因称「016 对 `prefs.at` diff 为 0、对 `reading_page.at` 仅 2 行 `.is_epub`，故为既有/基线交互问题、不由 016 改动引起」。`prefs.at` 0 diff 与 `reading_page.at` 仅 2 行 `.is_epub` 我均已核实为真，后端偏好 API 本身也完全正常（在真实导入的 `epub_a` 上实测 HTTP `set` global `18` + book `19` → `global=18, book=19, eff=19`，`reset` book `font` 后 `book` 无 `font_size` 且 `eff` 回落 `18`）。
- **但 work 漏查了 016 新增的引擎表面 JS 浮层**：`src/assets/engine-assets/format-adapter-016.js`（016 新文件，977 行）中的悬浮配对工具条直接盖住了 `reading_page.at` 抽屉里的 `全局默认` 按钮。实机反证与完整证据见下节 Finding F-01。故该 `P-02` 失败**不能按「非 016 原因」豁免**，它是 016 改动破坏既有 EPUB 阅读壳交互与旧偏好回归的真实产品缺陷。

## 8. Findings（阻断项）

### Finding F-01（阻断 / severity: blocking → `needs_fix`）

- **类型**：批准验收标准未满足（回归与兼容性缺陷）+ 已披露残余的归因错误。非新增范围要求。
- **受影响 AC / SD / 任务**：`AC-05`（回归有实证、两端状态）、`AC-03`（「旧格式继续兼容」在 EPUB 排版作用域控制上受损）；`SD-02`（`epub-engine-reading.md`「EPUB …保持不变」陈述当前被行为违背）与 `SD-05`（`readest-interface-parity.md` 右上配对入口与既有壳控件冲突）；对应重开任务 T-05、T-06。同时违反 Plan §5「与 015 阅读壳对接：…015 窗格/位置消费侧不变」及 AC-05 下无已知未解决必检回归失败项的终审规则（`auto-plan-review` SKILL：final review 从无未解决必检项的工作完成态出发）。
- **Violated invariant / 预期行为**：在 EPUB 阅读页（`/#/book/<id>/chapter/1`）打开 015 排版抽屉后，「全局默认」按钮应可正常被指针命中并响应点击切换到 `global` 作用域，点击它不应触发无关的「有声书配对」对话框；015 既有偏好 UI 控件不应被 016 注入的浮层遮挡或截获点击。
- **相关文件路径与代码位置**：
  - `src/assets/engine-assets/format-adapter-016.js:607-616`：`pairBar` 为 `position:absolute;right:10px;top:8px;z-index:56;` 并 `host.appendChild(pairBar)`，`fmt === 'epub'` 时在其中创建 `<button data-pair-open="1">有声书配对</button>`；同文件 `openPairPanel` 创建的 `pairPanel` 也在 `top:46px;right:8px;z-index:75`。
  - `src/front/pages/reading_page.at:1248-1271`：015 样式抽屉容器为 `col { style: "absolute inset-y-0 right-0 z-30 w-80 ..." }`（实测 `position:absolute; z-index:30; x=880; w=320; top y=56`），其中 `button { onclick: .PrefScope("global") ... text "全局默认" }` 位于右上；`PrefScope` 处理函数在 `5253-5260` 行本身逻辑正确。
- **基线与可复现输入**：
  - 工作树 `5d43f707072a7c263f74b70cc1b707b41236e177`；预编译清单 `D:/autostack/plan-artifacts/reader-016/builds/b08/d01-delivery.json`（二进制 `555e8cc1…`，UI 清单 `2d6cba70…`，引擎资产清单 `b0fa92a5…`，`delivery.json` 文件 sha `46c1b2b5…`）。
  - 书籍：从 `delivery.json` `fixtures.epub_a.path` 导入的真实 EPUB（sha `add2fd7a1fda490ec9dc9037ce8beb56f95d6b7aa6811c8c18645134a6531643`）；`vue` 预构建 Vite `StaticUI` + 预构建后端 + Playwright Chromium（清单 `chrome.path`），viewport **1200×800**（窄屏 **480×900** 亦复现）。
  - 本次 reviewer 落盘的复现产物（scratch，merge 清理前可查阅）：`D:/autostack/plan-artifacts/reader-016/review-r1/p02-overlap/overlap.json`、截图 `drawer-overlap.png`（肉眼可见 `本书覆盖` 右侧本应是 `全局默认` 的位置完全被 `有声书配对` 取代遮挡）、`p02-drawer-audit/audit.json`、`p02-480/drawer-480.png`，以及可执行脚本 `review-r1-scratch/p02_overlap.py`。
- **内联自包含复演步骤**（不依赖 scratch 脚本即可重跑）：
  1. 用 `reading015_harness.Inputs` + `Backend` 启动预编译后端，`h.StaticUI` 启动预构建 `ui-d01`，导入 `fixtures.epub_a` 得 `bid`。
  2. Chromium 打开 `<StaticUI url>/#/book/<bid>/chapter/1`，等待约 3s 加载引擎表面；通过 JS 点击 `textContent.trim()==='Aa'` 的按钮打开排版抽屉（与旧脚本 `open_style_drawer` 同法），等待 `本书覆盖` 可见。
  3. 在页面 JS 中分别找到 `document.querySelector('button[data-pair-open="1"]')` 和 `Array.from(document.querySelectorAll('button')).find(b => b.textContent.trim() === '全局默认')`，读取 `getBoundingClientRect()`，并对后者中心 `(r.x+r.width/2, r.y+r.height/2)` 调 `document.elementFromPoint`。
  4. 用 Playwright `page.mouse.click(cx, cy)` 在该中心执行一次**无 force 的真实鼠标点击**，检查点击后命中的按钮类名与 `document.querySelector('[data-pair-panel="1"]').is_visible()`（或 offsetParent 非空）以及 `/api/library/prefs/reading?book_id=<bid>`。
- **Expected vs Actual（实测值）**：
  - 1200×800 下实测几何：
    - `pairBar` 父容器：`x=1106, y=64, w=84, h=29`，`position=absolute, z-index=56`；`有声书配对` 按钮 rect：`x=1108, y=66, w=80, h=25`（右边界 1188，下边界 91），中心 `(1148, 78.5)`。
    - `全局默认` 按钮 rect：`x=1112, y=72, w=64, h=24`（右边界 1176，下边界 96），中心 `(1144, 84)`。
    - 重叠范围：横向覆盖 `1112..1176`（**100% 宽度**），纵向覆盖 `72..91`（24px 中约 **19px，约 79% 面积**），按钮文字与中心点完全被覆盖。`document.elementFromPoint(1144, 84)` 返回 `<button data-pair-open="1">有声书配对</button>`。
  - **Expected**：`elementFromPoint` 命中 `全局默认` 按钮本身；真实鼠标点击后 `全局默认` 切换为激活样式（`bg-primary`）、`.pref_scope` 变为 `global`、配对面板不打开。
  - **Actual**：`elementFromPoint(1144, 84)` 命中 `有声书配对`；在该点执行 `page.mouse.click(1144, 84)` 后 **`[data-pair-panel="1"]` 配对面板打开（`visible: true`）**，`全局默认` 按钮 `className` 保持非激活的 `... text-foreground hover:bg-accent ...`，未触发 `.PrefScope("global")`。
  - 同一抽屉其余 40 余个按钮在 1200×800 下的 `elementFromPoint` 自检均为 `selfHit: true`（仅 viewport 底部滚动区之外的底部按钮除外，属正常滚动裁剪），唯独顶部右侧 `全局默认` 被 `pairBar` 覆盖。窄宽 **480×900** 下 `全局默认` 中心 `(424, 177)` 同样 `hitText: "有声书配对"`、`selfHit: false`。
  - 后果链：用户或测试点击 `全局默认` 实际打开配对对话框，`.pref_scope` 保持 `"book"`；随后 `stepper` 的 `+2/+1` 写入 `book.font_size`（如 `20`），而 `global.font_size` 为 `None`，导致 `P-02.scope-priority`（`global=None book=20 eff=20`）失败；随后「重置字体面板」重置 book font 但测试期望回落到从未成功设置的全局 `eff0+2`（期望 global 已加 2 到 `18`），`panel-reset-fallback` 与依赖 `effective` 的 `legacy-mapping` 连锁失败。`F-05`/`F-07` 叶通过但 F-07c 暗色主题走的是 `/api/reader/command` 会话命令队列而非抽屉域切换按钮，因此 26 叶全绿未能暴露该 UI 路径。
- **Established cause（已证实原因，非假设）**：016 在 `#epub-engine-host` 内以固定 `right:10px; top:8px; z-index:56` 绝对定位插入 `pairBar`；015 样式抽屉在壳层使用 `z-30`（`z-index:30`）且从 `right:0` 占据 320px 宽度、其顶部作用域按钮正好落在 `top:64~96px, right:0~120px` 区域。`pairBar` 的 `z-index:56 > 30` 使其绘制在抽屉上方并命中测试优先，覆盖 `全局默认`。由于 `format-adapter-016.js` 与 `engine-adapter.js` 在 `native-host` 引擎表面中运行且该表面通过 `DIV#epub-engine-host` 挂在 `reading_page` 抽屉的兄弟节点分支下（`ancestors` 已实测确认两者共享页面顶层祖先而非隔离 iframe 文档），其高 z-index 浮层直接参与壳层 stacking。后端偏好 API 正常、`prefs.at` 与抽屉代码零改动进一步证明根因唯一落在该 016 浮层布局/层级。
- **Sibling paths / controls（受影响或已验证的对照路径）**：
  - 受影响：`vue`（Chromium）与 `vm`（WebView2）均加载同一 `native-host.html` + `format-adapter-016.js`（work `r2` 的 `prefs-vm` 25/28 与 `prefs-vue` 明细完全相同，可佐证 `vm` 同源）；所有 EPUB 书（`fmt === 'epub'` 挂 `data-pair-open` 按钮处）。非 EPUB 格式 `pairBar` 为空容器（无子按钮高度为 0），不遮挡按钮（非阻断观察，但建议非 EPUB 时不挂空浮层或保持透明不挡点击）。
  - 对照：`本书覆盖` 按钮（中心 `x=1072`）在 `pairBar` 左边界（1106/1108）左侧，未被覆盖、可正常点击；后端 `/prefs/reading/set` 与 `/reset` 直调全部正确。
  - 入口绕过：`P-02` 用 `get_by_text("全局默认").first.click(force=True)`，`force=True` 跳过了命中目标检查并把鼠标事件发在坐标上，恰好暴露真实用户同样会点中覆盖层的严重问题（并打开错误对话框）。
- **Minimal follow-up checks（最小修复与关闭 oracle）**：
  1. 调整配对入口定位与层级（例如把配对入口放进不会与 015 抽屉重叠的壳工具区/偏移到抽屉不覆盖的位置，或合理调整抽屉与浮层堆叠顺序并确保抽屉打开时浮层不抢事件），并同步明确 SD-05「右上」位置描述与实现一致；保证在 **1200×800、480×900、375 宽**下打开 EPUB 样式抽屉时：`elementFromPoint` 在 `全局默认` 与 `本书覆盖` 中心均返回对应按钮自身，真实鼠标点击 `全局默认` 后 `.pref_scope` 切到 global 且不打开 `[data-pair-panel="1"]`。同时抽查抽屉顶部其余按钮与常用工具入口无遮挡。
  2. 在统一永久测试（如 F-05 或 F-07 新增/扩展断言，保持叶外层 ≤10s）加入上述 `elementFromPoint` + 真实鼠标点击作用域切换断言，防止后续 JS 浮层回归。
  3. 修改受管 `engine-assets` JS 后同步更新 `manifest.json`、`delivery.json`（`engine_manifest`/`source_fingerprint` 等绑定字段）与资产哈希，确保 `Inputs._verify()` 与快照/工作树一致；若 `.at` 或二进制未变，报告明确说明复用与同步边界（或重跑干净准备）。
  4. 在全新目录独立复跑 `verify_reading_preferences.py --inputs <更新后的预构建 inputs>` 的 **`vue` 与 `vm` 两轨**，要求 **28/28 PASS**（`P-02` 4/4 PASS），并复跑受影响的统一 F 叶（外层 ≤10s）与 `--collect`；更新 `docs/reports/reader-016.md` §6.3 的错误归因。

## 9. 非阻断说明、已披露的边界与合并注意项（与阻断 Findings 分离）

以下各项**不单独导致**本次 `needs_fix`（本次阻断仅因 F-01），但在 repair / merge 时应知悉或顺手处理：

1. **图 24 来源（AC-00 相关已披露边界）**：`docs/design/reader-ui/24-format-states.png`（1536×1024）已读图核对清晰美观、四象限内容与 §5 对应；图册 `README.md` 与 `plan-prompts.json` 明确标注因运行时无内置 imagegen 工具而采用 HTML/CSS + Playwright 原型渲染、「不是 AI 生图」，并登记于 `index.html` `planned` 第 5 项。这与 015 图 23 先例一致且披露诚实，符合 AC-00 的设计参照目的；若后续严格按 §5 行 67「必须先用内置生图工具出稿」字面要求补齐生图稿，属用户/产品负责人裁量，本次不据此判 `needs_fix`。
2. **`ownership.md` 汇总行与行分类标签不同步（非阻断文档一致性）**：`docs/research/readest/ownership.md:12` 汇总行仍为 `| 13 | 0 | 4 | 9 | 0 | 0 | 0 |`（按表头含义即「部分实现 4、未见入口 9」的旧静态计数），但下方 016 节实测 13 行标签为：`部分实现` 3 行、`本地实现待复审` 7 行、`本地子集实施` 3 行、`未见入口` 0 行（3+7+3=13，**13 行分母完整保留**，ABS/TTS/017 边界在各行列明）。请 merge 在更新归档链接时同步核对汇总行计数或归类列口径。
3. **`spec` 链接与「状态」格式（merge 发布责任）**：仓内 specs 以正文「状态：…」行而非 YAML `status` 维护，本次 `document-formats.md`、`audiobook-pairing.md` 已标 `状态：current-state`。两处新 spec 头部链接及 `epub-engine-reading.md` 正文链接、SD 正文链接当前指向活跃路径 `../../plans/016-document-formats.md`；merge 归档时需随计划移动到 `plans/archived/` 一并更新：
   - `docs/research/readest/ownership.md:12` 与 `:88` 的 `../../plans/016-document-formats.md` → `../../plans/archived/016-document-formats.md`（及 016 行的「待复审」静态分类在终审/合并通过后更新）；
   - `docs/roadmap-v0.6.md:49` 的 016 链接与路线状态列（主检出该文件有用户未提交改动，merge 须在保留用户 WIP 的前提下最小补丁更新，不得整文件覆盖）；
   - `docs/design/reader-ui/README.md` 图 17/图 24 行的计划链接、两份新 spec 头部 `../../plans/016-document-formats.md` 链接，以及主检出 Plan `status`（本次 review `needs_fix` → 先置 **`executing`**；修复后复审 `pass` → 置 `reviewed`，归档由 merge 执行）。
4. **未冒称交付的跨计划与共享边界（已核实诚实）**：017 的播放控制/进度跟随/TTS/锁屏控制、017 真实消费片段的跨计划联合复跑（§6 F-06 明确「017 真消费片段时复测」）、019/020 的 OPDS/在线播客/网络 PSE/传输同步、Notes 未协商新定位类型共享正文（保持本地草稿，`export-v2` 显式带 `shared_notes_status`）均在 `audiobook-pairing.md`、`readest-interface-parity.md` SD-05、`reading-annotations.md` SD-03 与报告 §8 清楚划界，未以本地样本或底层库存在冒充通过。Linux/移动端/电纸书硬件归 021。
5. **`--collect` 覆写与计时打点细节**：见 §6.2 注（`summary.json` 被 `--collect` 覆盖后不再含 `total_outer_wall_s`/`occupancy`）与 §4 第 3 点（`prep_s` 不含 `CaseContext` 初始化但 `outer_wall_s` 完整包含）；建议 work/merge 后续保存 `--collect` 前先留存 runner 原始 `summary.json` 或从 runner 日志归档总墙钟，非纪律违规。

## 10. 冻结文档增量与待关闭收尾门

- **本次 Review 冻结文件**：仅新增 `docs/reviews/reader-016-r1.md`（位于 `reviewed_commit = 5d43f707…` 之后的独立纯文档提交，提交 SHA 见文末核验与主代理回执）。不改动 `5d43f707` 实现基线；不写入主检出 Plan 文件、不触碰 `roadmap-v0.6.md` 或其他用户 WIP。
- **规范/图册/设计冻结状态**：SD-01、SD-03、SD-04 的规范文本与实现一致；SD-02 的「EPUB 保持不变」陈述和 SD-05 的「右上配对入口」位置描述需在 F-01 修复后与修复实现一致化（若实现调整入口位置以避让抽屉，SD-05 位置措辞应同步精确）；`10-readest-delivery.md` 与 `ownership.md` 13 行分母已就位（汇总行计数见 §9.2）；图 24 及图册登记已就位（来源披露见 §9.1）。
- **Plan `status` 与 §9 簿记（由主代理统一写）**：本次 final review 结果为 `needs_fix`，主检出 Plan `status` 应写为 **`executing`**（不是 `reviewed`），在 §9 追加一条简洁 `stage: review` 回执记录 `outcome: needs_fix`、`reviewed_commit: 5d43f707072a7c263f74b70cc1b707b41236e177`、Review 路径与提交 SHA、受影响 AC/SD/任务（AC-03/AC-05/AC-06、SD-02/SD-05，Finding F-01）与 next（reopen T-05/T-06 修复配对入口遮挡后回 `execution_done` 再交复审）。T-07 复选框保持 `[ ]`，T-00～T-04 保留完成，`current_step` 按实际重开数重算。
- **Pending closeout gates（留交指定 owner）**：
  - **work（重开阶段）**：修复 `format-adapter-016.js` `pairBar` 遮挡 → 更新资产 manifest/delivery 绑定与永久回归断言 → 更新 `docs/reports/reader-016.md` §6.3 归因与逐叶证据 → 在全新目录重跑统一 `vm`/`vue`（含新断言、全叶 ≤10s、四哈希一致）及 `verify_reading_preferences.py --inputs` 双轨 `28/28` → 回到 `execution_done`。
  - **review（r2 复审）**：绑定新的 `reviewed_commit` 与更新后的预构建输入身份，复验 F-01 几何/真实点击 oracle、`P-02` 双轨 28/28、受影响统一叶与计时，且保留本 r1 历史。
  - **merge（T-08/T-09，AC-07）**：在 `review` final `pass`（Plan `reviewed`）后执行合并、合并树受影响组合复验、规范/图册/报告/路线图与 `ownership.md` 归档链接发布（含 §9.2/9.3 项）、归档计划到 `plans/archived/`、按仓库留存政策保留具名证据（截图与关键回执已入仓 `docs/plans/evidence/016/`）并通过 `wt-guard`/保护检查后清理工作树与 `plan-artifacts/reader-016` scratch、如实登记实际清理结果。主检出 `roadmap-v0.6.md` 的用户 WIP 必须在合并/编辑时妥善保留。

## 11. 提交与基线完整性核验（提交前后记录）

- 写入本文件前：工作树 HEAD = `5d43f707072a7c263f74b70cc1b707b41236e177`，`git status --porcelain` 为空，`git diff 5d43f707 -- src tests pac.at` 为空，主检出计划文件 SHA-256 未变（`7e8d0af2…`）。
- 本文件作为独立纯文档提交单独 `git add docs/reviews/reader-016-r1.md && git commit -m "docs(reader-016): independent final review r1"`；提交后核验 `git diff 5d43f707 <review_commit> --stat` 仅含 `docs/reviews/reader-016-r1.md`、`git diff 5d43f707 <review_commit> -- src tests pac.at` 为空且 `git status --porcelain` 干净。具体提交 SHA 由主代理在 `git rev-parse HEAD` 实测确认（Reviewer 不在提交后再次改动本已提交文件）。
