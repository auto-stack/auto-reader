# READER-025 验证与 A2R 原生桌面探针报告

- **计划**：[`docs/plans/archived/025-cross-platform-tts-and-a2r-probe.md`](../plans/archived/025-cross-platform-tts-and-a2r-probe.md)
- **分支 / 基线**：`codex/reader-025-cross-platform-probe`（基于 `main@5a455d7587d0b172779a1c7555be709de3073d0e`，`v0.1.0`）
- **日期**：2027-01-01
- **Cargo 依赖变更**：**0**（无新增依赖，仅增加 `#[cfg(windows)]` / `#[cfg(not(windows))]` 条件编译）
- **发布动作**：按计划**未打 `v0.1.1` 标签、未发布 AutoPacs**（等待用户依据本探针报告拍板 `v0.1.1` / `v0.2.0` 发行范围）。

---

## 一、跨平台 TTS 隔离与诚实降级（T-01）

| 文件 | 修改内容 |
|---|---|
| `src/back/reader_assist/engine.rs` | 将既有 WinRT `render_device()`、`audio_check_json()`、`tts_voices_json()`、`tts_synth()` 用 `#[cfg(windows)]` 原样隔离（Windows 行为与输出 JSON 字节级不变）。新增零依赖 `#[cfg(not(windows))]` 实现：`render_device()` 探测 `pactl info` 或 `/proc/asound/cards`；`linux_tts_cli()` 按序搜索 `PATH` 中的 `espeak-ng`、`espeak`、`flite`（不以仅直播、不产 WAV 的 `spd-say` 伪装）；存在时合成临时 WAV 并复用同一 `analyze_wav`、静音守卫与原子写缓存路径；缺失时如实返回 `tts_engine_unavailable`（`"platform":"linux","engine":"none"`）。 |
| `src/back/assist_hub.at` | `tts_capabilities()` 改由 `tts_voices` 的 `ok == true` 推导 `capabilities.local_winrt.available`（不再硬编码 `true`）；`tts_synth_entry()` 在无离线引擎时（`ac.tts_engine_available == false`）优先返回具名 `tts_engine_unavailable`。 |
| `docs/specs/reader/assisted-reading.md` | 更新 §7 与 §10 记录跨平台 TTS 条件编译、Linux CLI 探测与 `sidecar.rs` 目标条件依赖边界。 |

> **上游 `sidecar.rs` 备注**：`auto-lang/crates/auto-generation-core/src/sidecar.rs` 目前将 `rust_sidecar.deps` 无条件写入 `[dependencies]`，尚不支持 `[target.'cfg(windows)'.dependencies]`。在 Linux 构建生成后的 `*-back/Cargo.toml` 时，需将 `windows = { ... }` 行移至 `[target.'cfg(windows)'.dependencies]`（本期在 Spark 脚本内验证可行，未修改 `auto-lang`）。

---

## 二、双端 release 编译与 HTTP 实测（T-02）

### 1. Windows (`x86_64-pc-windows-msvc`)

- **便携启动器**：`cargo build --release --manifest-path launcher/Cargo.toml` → 0 警告，`3.53s`，`auto-reader 0.1.0`。
- **后端 release**：`tool-94fe5f566.exe gen-vue` + `cargo build --release --offline -j 2`（冷编译 `31m 43s`）：
  - 二进制：`win-check-ws-82bbbac1-back.exe`
  - 大小：`38,268,416` B
  - SHA-256：`1db241dd414b8ce9966946b25a6421fbc773cedfe3bb5b0ce4baa2a08a12a06d`
- **HTTP 烟测**（`AUTO_HTTP_PORT=18925`、`AUTO_READER_DATA=<temp>`，`WIN_VERIFY_OK`）：
  - `GET /api/library/books` → `200`：`{"version":1,"books":[]}`
  - `GET /api/classics/study/plans` → `200`：`{"ok":true,"plans":[]}`
  - `GET /api/reader/assist/tts/capabilities` → `200`：`"platform":"windows"`, `"engine":"winrt-speechsynthesis"`, `"audio_render_available":true`, `"local_winrt":{"available":true,...}`，完整返回全部 6 个本机声音（David / Zira / Huihui / Yaoyao / Kangkang / Mark）。

### 2. Spark (`aarch64-unknown-linux-gnu`)

- **便携启动器**：`cargo build --release --manifest-path launcher/Cargo.toml` → 0 警告，`2.58s`，`auto-reader 0.1.0`，SHA-256 `1afdc74cc2ba3e455743430142973f95accd7684d17f68f27566360e761601b7`。
- **后端 release**：Spark `auto-ui-tool`（`auto-ui@8909a68b`）`gen-vue`（6 路由零报错）+ 将 `windows = ...` 迁至 `[target.'cfg(windows)'.dependencies]` + `cargo build --release`（冷编译 `2m 14s`，`r1` 修复后增量重编 `28.47s`，554 crate）：
  - 二进制：`ws-2002e500-back`（`ELF 64-bit LSB pie executable, ARM aarch64, dynamically linked`）
  - 大小：`38,654,192` B（`r1` 修复前 `38,643,848` B）
  - SHA-256：`14075b03d2c6edc0f44b58537455bf8bd45e304b3e7023dc314a3ba36276a9c3`（`r1` 修复前 `2312f770ca0f2da09a789147e2579eb217372cc0b67785cd584f4323e3f5822f`）
- **HTTP 烟测**（`AUTO_HTTP_PORT=18925` / `18926`、`AUTO_READER_DATA=<temp>`，`SPARK_VERIFY_OK` / `R2_SPARK_VERIFY_OK`）：
  - `GET /api/library/books` → `200`：`{"version":1,"books":[]}`
  - `GET /api/classics/study/plans` → `200`：`{"ok":true,"plans":[]}`
  - `GET /api/reader/assist/tts/capabilities` → `200`：`"system":{"ok":false,"code":"tts_engine_unavailable","platform":"linux","engine":"none","audio_render_available":true,"render_endpoint_id":"linux-audio-default","voices":[]}`，`"capabilities":{"local_winrt":{"available":false,...}}`
  - `POST /api/reader/assist/tts/synthesize`（`{"input_json":"{\"text\":\"hello\"}"}`）→ `200`：`{"ok":false,"code":"tts_engine_unavailable","error":"tts_engine_unavailable","message":"本机未安装离线语音合成引擎（espeak-ng / espeak / flite）"}`（零 panic，诚实报错）。
- **环境备注**：Spark 上原 `git clone https://github.com/auto-stack/auto-reader.git` 因 HTTP/2 断流未完成，本次验证改用 `reader-025-src.tar` 上传至隔离目录完成。Spark 上仅安装 `/usr/bin/spd-say`，未安装 `espeak-ng`/`espeak`/`flite`，故未在正向 WAV 合成路径上实测（正向路径需在装有上述任一工具的 Linux 机器上另验）。

---

## 三、A2R 原生桌面编译探针结果（T-03）

### 探针命令与产物

- **工作目录**：`D:/autostack/plan-artifacts/reader-025/a2r-probe/src-copy`（零修改仓库文件，重写相对路径指向本机兄弟仓）
- **命令**：`auto.exe gen -r rust -o generated`（`AUTO_VM_MERGE=0`，`AUTO_UI_TOOL_BIN=C:/Users/zhaop/.cache/pacs-018-bin/auto-ui-tool.exe`）
- **耗时与结果**：**16s，`RC=0`**，产出 `generated/Cargo.toml`（2,020 B）、`generated/src/main.rs`（2,021,737 B / 1,995,037 字符 / 28,759 行）及 5 个 sidecar `.rs` 文件。
- **好消息**：`PLAN-052` 多路由（`__ROUTES`）**已正常发射全部 6 个路由**（`/`、`/book/:id`、`/book/:id/chapter/:ch`、`/settings`、`/classics`、`/cite/:ref`）。

### 实测阻塞清单（6 类 concrete gaps）

| # | 类别 | 探针实测证据 | 严重度 | 修复归属 / 难度 |
|---|---|---|---|---|
| 1 | **`doc-surface` 与 `PLAN-022` 冲突** | `reading_page.at` 的 2 处 `doc-surface (url: .surface_url, height: 640)` 被 A2R 降级为 `<col>` 并触发 **2 ×** `prop 'url' not in the recognized vocabulary on <col>`。更关键的是：`auto-ui` 的 `doc_surface.rs` 目前仅 `#[cfg(all(windows, feature = "doc-surface"))]`（Win32 `WS_POPUP` + **WebView2**），Linux 无实现；且 `auto-pacs` `PLAN-022`（`release-build.md`）明确**禁止 WebView 桌面外壳**。 | **架构级 BLOCKER** | 若要符合 `PLAN-022` 双端准入，需为 EPUB/PDF/AutoDown 建设**纯原生 Iced 排版渲染表面**（或由 AutoPacs 明确裁定文档引擎嵌入例外）。 |
| 2 | **10 处 `use.web` `.wait` 无法下降** | `generated/src/main.rs` 含 **10 ×** `compile_error!("native Rust .wait requires a direct call to an imported API endpoint")`，覆盖 `pickCoverFile`、`pickLocalFiles`、`pickFontFile`、`transferLocalFile`、`cancelActiveTransfer`、`mountProductEngine`、`mountDualSurface` 等（另有 `book_store.at` 5 处 `list_books().wait`）。 | **HIGH** | 需将 `ports/*.vm.at` 迁移为原生 Rust 文件对话框/传输/阅读表面调用，或拆分前后端调用面。 |
| 3 | **12 处 A2R 词表拒绝的控件属性** | `compile_error!` 共 **22 处**（除上方 10 处 `.wait` 外）：**8 ×** `<col src=...>`、**2 ×** `<col url=...>`（即 `doc-surface`）、**1 ×** `<input disabled=...>`、**1 ×** `<col scroll-anchor=...>`。 | **MEDIUM** | 可在 `auto-reader` `.at` 层重构部分组件，或补齐 `auto-ui` A2R 词表。 |
| 4 | **189 × `Http.` 与 227 × `json.` 未下降** | `generated/src/main.rs` 仍残留 **189 处** `Http.` 与 **227 处** `json.` 原始调用（非 `auto_ui_runtime::ui::native_http` / `a2r_std::json`），且前端与后端函数混入同一 `main.rs`（含 `use crate::library::...`、`pdf_surface_url` 等）。 | **HIGH** | 需对齐 `auto-calendar`/`auto-calc` 的独立 `desktop/` 封装 + `auto_web`/A2R `api_impl` 进程内直连或双端 IPC，工作量显著大于小应用。 |
| 5 | **2 个 `bps` 依赖模块转译失败跳过** | `notesfp/fp_editor.at`：`expected statement, found '{' (31:183)`；`themes/themes.at`：`` `pub` is not part of this source profile (11:1) ``（导致 `FpNoteEditor` 引用 33 处无定义、`themes` 未内联）。 | **MEDIUM** | 需修复 `auto-ui` / `auto-notes` 的 A2R 兼容语法或提供原生主题注入（参考 `auto-calc` 的 `NativeThemeCarrier`）。 |
| 6 | **独立 `Cargo.toml` 无 workspace 根 + `sidecar` 无 `cfg(windows)`** | `cargo check --offline` 直接退出 `101`：`error inheriting 'a2r-std' from workspace root`；且 `windows = '=0.58.0'` 被无条件注入 `[dependencies]`，跨平台需 `sidecar.rs` 支持 `[target.'cfg(windows)'.dependencies]`。 | **MEDIUM** | `auto-reader` 侧可参照 `auto-calc/desktop/Cargo.toml.in` 自带独立 manifest + `[target.'cfg(windows)'.dependencies]`；长期应由 `auto-lang` `sidecar.rs` 根治。 |

---

## 四、给用户的 `v0.1.1` / `v0.2.0` 路线决策建议

| 选项 | 范围 | 预估工作量 | 能否通过当前 AutoPacs `PLAN-022` 准入 |
|---|---|---|---|
| **A（推荐，务实双端原生）** | 新增独立 `desktop/` 原生 Iced 宿主（复用 `auto-reader` 后端服务进程内/本地 API + **纯原生段/图/PDF 位图渲染视图**，Windows/Linux 同套 UI，零 WebView/零浏览器）；先以 EPUB/TXT/MD/AutoDown/PDF/古籍研读核心阅读为主，暂缓 `foliate-js` 复杂 HTML 特效 | **L2（2–3 个独立 Plan）** | **可以**（完全符合 `PLAN-022` 双端原生 release 规范） |
| **B（申请文档引擎例外）** | 迁往 A2R 原生壳 + 补齐 Linux WebKitGTK `doc-surface`，并向 `auto-pacs` 申请将文档渲染引擎（foliate-js/PDF.js）登记为 `PLAN-022` 受控动态内容例外 | **L2（需跨 `auto-ui` + `auto-pacs` + `auto-reader` 三仓）** | 需先修订 `release-build.md` 例外条文 |
| **C（先仅发内部/GitHub 便携版）** | 直接用本次已双端验证通过的 `launcher/` + Vue 后端发布 GitHub Release `v0.1.1`（Windows x64 + Linux arm64），不提交 AutoPacs 签名索引 | **L0（数分钟）** | **不能**（`native-desktop.mjs` 硬拒 `web/index.html`） |

**建议**：先合入本次 `READER-025` 跨平台 TTS 修复（Windows/Spark 后端已双绿），然后由你拍板按 **选项 A** 规划 `READER-026`（纯原生阅读视图与 A2R `desktop/`），还是先按 **选项 C** 发一版 GitHub 双端便携包、或按 **选项 B** 补齐三仓例外协议。
