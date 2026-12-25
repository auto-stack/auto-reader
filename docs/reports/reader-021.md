# READER-021 交付报告 · 全平台适配与产品终验（r2 复审冻结版）

日期：2026-12-26  
工作树：`D:/autostack/.wt/reader-021/auto-reader`（分支 `codex/reader-021-dev`，基线 `main` `fff356c252033e2fd1191df5a553137b3f210b93`）  
状态：`reader-021-r1`（`docs/reviews/reader-021-r1.md`）全部 **4 项 `MAJOR`** 与主要 **`MINOR`**（`MINOR-1/2/3/4/6/8/9`）已修复，完成全量 4 阶段重建、5 套终版门禁验证（全部通过）及 5 张实拍截图目视核验，冻结待 `reviewer-021-r2` 复审（AC-05）。

## 1. 构建与制品指纹（零新增外部 Cargo crate）

- 仓库 `git diff main -- Cargo.lock` 为 **0 字节**；生成工作区 `ws/s01/rust-workspace/Cargo.lock` 保持 **550 个包**，相对 `READER-020` 仅生成后端包名由 `s01-0972ab47-back` 变为 `s01-9bbb441f-back`（零新增第三方依赖）。
- 4 阶段全量重建全部 `rc=0`（未使用 `--skip-seed`）：`gen-vue: 724.829s`、`cargo-dev: 23.402s`、`vite-dev: 33.280s`、`av-all-routes: 625.284s`。

| 制品 | 路径 / 说明 | SHA-256 |
|---|---|---|
| Delivery Manifest | `D:/autostack/plan-artifacts/reader-021/build/s01-delivery.json` | `17da178dac598d5e9920917238681936bd812e74eb82fe7a92336dc8f8452a84` |
| Reader Backend Binary | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-9bbb441f-back.exe` | `181229d8fb5cfc46bcb0f437c2d372ae3eecd5cd6a74094f7a65e1d43b6e7d7d` |
| `source_fingerprint` | `s01` snapshot | `2b31bc5a37cd3e610a8102a146dfc4f127e4ecc44ebb07eb8da5749f0e0b1e9c` |
| UI bundle | `D:/autostack/plan-artifacts/reader-021/build/ui-s01.json` | `26614ba2f77c7e8d8645fa6452ff02da18b5b281ed636b335e16402b7fbe5959` |
| `engine_manifest` | `D:/autostack/plan-artifacts/reader-021/build/ws/s01/src/assets/engine-assets/manifest.json` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` |
| AV routes | `D:/autostack/plan-artifacts/reader-021/build/s01-av-all/av-routes-v1.json` | `d0b4a85341de24ce237eb6e266d611b5fe5c7d4aa0568b058e259e3d01b46a58` |
| Workspace `Cargo.lock` | `D:/autostack/plan-artifacts/reader-021/build/ws/s01/rust-workspace/Cargo.lock`（550 包） | `a236aed4231b82401a9ca544edbc614f292ac59f3af80c2486d6d2e58adee338` |
| `assist_engine_sha`（模板字段） | `s01-delivery.json` 固定模板元数据字段 | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` |
| `src/back/reader_assist/engine.rs`（磁盘实际 SHA） | 工作树实际源码字节 SHA-256 | `fac6e46d783aa07b08fa41eb2ea9abb3b3d1bc46a3d1805356c6b3ae9f74e125` |
| `gate-vue/summary.json` | `docs/plans/evidence/021/gate-vue/summary.json` | `f514cf42adf06658fb14114698a6497a06200c21eaec9c04a7ee773906ef243c` |
| `gate-vm/summary.json` | `docs/plans/evidence/021/gate-vm/summary.json` | `2036a2b2d049531161e3b40c961f4996ac6bcf2d32cc745c4094ac80de3d0ebc` |
| `reg-020/summary.json` | `docs/plans/evidence/021/reg-020/summary.json` | `af0b6e5d41136d90144ce3af24379b49919599feea6c79def13c007cda6490fd` |
| `reg-019/summary.json` | `docs/plans/evidence/021/reg-019/summary.json` | `54efadad9fc43c62d13d5faf7278007eac563f3ba92c3b06fe976e79ed8efef9` |
| `reg-import/results.json` | `docs/plans/evidence/021/reg-import/results.json` | `f99dfde2a0e98f67311559f3e051679fd7ec27859a04e431f4f925ecfe3759ac` |

## 2. r1 → r2 复审修复摘要

| r1 编号 | 等级 | 修复落点与措施 | 验证 |
|---|---|---|---|
| **MAJOR-1** | MAJOR | `src/back/platform_host.at`：全部 `mkdirs` 与 `write_with_backup` 均校验 `!= 0` 并具名返回 `pf_err("persist_failed", ...)`，彻底消除静默写失败吞错 | 代码审计 + 全套回归 |
| **MAJOR-2** | MAJOR | `src/front/pages/reading_page.at`：每次挂载生成唯一 `pf_win_id = "win-" + Time.now_ms()`，新增 `r21_save_progress` 将全部 7 处 `/api/library/progress` 写入接入 `/api/library/platform/session/save-progress`；`src/back/platform_host.at`：严格校验 `window_id` 非空/一致、拒绝 `window_epoch < 0` 或有活跃会话时 `<= 0`、损坏 `window_epoch` 失败封闭返回 `corrupt_window_sessions` | `V-05`（含同 epoch 伪造 `window_id` 拒写、`window_epoch: 0` 拒写、冷重启围栏保留） |
| **MAJOR-3** | MAJOR | `src/front/book_store.at` 新增 `app_locked` 与 `SetAppLocked(bool)`；`src/front/app.at` 仅在 `!.pf_locked` 时执行 `store.Init()` 并仅在 `.PfUnlock` 成功后触发 `store.Init()`（锁屏期间零请求 `/api/library/books`）；`src/front/pages/settings.at` `.PfLockNow` 成功后立即调用 `store.SetAppLocked(true)` 即时锁屏无需重载 | `V-06`（Playwright 请求拦截断言锁屏期间零 `/api/library/books` 请求 + 解锁后正常拉取 + `立即锁定` 无重载瞬时进锁屏） |
| **MAJOR-4** | MAJOR | `src/front/pages/settings.at`：保存并透传 `pf_keep_awake`/`pf_status_bar`/`pf_sa_*`（不再用默认值覆盖），解析并校验 `.PfToggle`/`.PfLocale`/`.PfDiagToggle` 返回码（失败保留旧值并展示错误文案），新增 `.pf_cur_pin` 输入框接入 `.PfSetPin` / `.PfClearPin` | `V-03`（预置 `safe_area_top=16/bottom=32/left=8/right=12/keep_awake=true/always_show_status_bar=false`，UI 切换后断言全部完整保留）+ `V-06`（UI 填 `current_pin` 清除 PIN） |
| **MINOR-1** | MINOR | `platform_offline_manifest_json` 与 `platform_diag_preview_json` 在 `books_json() == ""` 或解析失败时具名返回 `corrupt_library`，不掩盖损坏索引 | 代码审计 |
| **MINOR-2** | MINOR | `platform_lock_set_json` 与 `platform_lock_unlock_json` 检查 `pf_sha256` 空输出并返回 `hash_failed` | 代码审计 |
| **MINOR-3** | MINOR | `src/front/app.at` 在 `#app-shell-root` 应用 `motion-reduce` 类（`pf_rm == true` 时）；注：`locale` / `screen_reader_hints` 当前为偏好持久化与提示开关（无 35 语言全量翻译字典，已诚实记录） | `V-03` 断言 `grayscale` + `contrast-125` + `motion-reduce` 开关与移除 |
| **MINOR-4** | MINOR | `src/front/book_store.at` 新增 `offline_ready_n`/`offline_total_n` 与 `RefreshOfflineManifest`；`src/front/pages/bookshelf.at` 徽章改为实时展示 `本机可读 (8/8)` 或缺失计数 | 目视核验 `v01-desktop-dark-1200x800.png` 与 `v01-portrait-375x812.png` 均显示 `本机可读 (8/8)` |
| **MINOR-6** | MINOR | 修正本报告 §4 对 `v08-vm-av-desktop.png` 重叠位置的精确描述（`有声书配对` 浮动按钮在左下角与 `r2c1` 重叠，右侧蓝块与 `列12`/`r1c12` 重叠） | 本报告 §4 |
| **MINOR-8** | MINOR | 修正 `verify_reader_platforms.py` `V-07` docstring 为 `4 explicit negative controls`；补强 `V-03`/`V-05`/`V-06` 断言覆盖 | `verify_reader_platforms.py` |
| **MINOR-9** | MINOR | `platform_lock_set_json` 轮换已有 PIN 时保留既有 `locked` 状态（`keep_locked = has_existing && was_locked`） | `V-06` 实测锁定态轮换 `2468 → 1357` 后 `locked` 仍为 `true` 且旧 PIN 拒解 |

## 3. 验证与回归矩阵（5 套全绿）

全部 4 套基于 `Inputs` 的套件均严格绑定 `inputs_sha256: 17da178dac598d5e9920917238681936bd812e74eb82fe7a92336dc8f8452a84` 与 `backend_sha256: 181229d8fb5cfc46bcb0f437c2d372ae3eecd5cd6a74094f7a65e1d43b6e7d7d`；`reg-import` 直接绑定 `s01-9bbb441f-back.exe`。

| 套件 | 入口与参数 | 结果 | 总耗时 / 最慢叶 | 仓库证据路径 |
|---|---|---|---|---|
| `gate-vue-r2c-final` | `verify_reader_platforms.py --profile vue` | **7/7 PASS** (`all_ok: true`) | `22.179s` / `V-03` `5.819s` (≤ `10.000s`) | `docs/plans/evidence/021/gate-vue/summary.json` |
| `gate-vm-r2-final` | `verify_reader_platforms.py --profile vm --case V-08` | **1/1 PASS** (`all_ok: true`) | `6.186s` | `docs/plans/evidence/021/gate-vm/` |
| `reg-020-r2-final` | `verify_sync_integrations.py --profile vue` | **7/7 PASS** (`all_ok: true`) | `11.713s` / `V-06b` `5.212s` (≤ `10.000s`) | `docs/plans/evidence/021/reg-020/summary.json` |
| `reg-019-r2-final` | `verify_sources_backup.py --profile vue` | **9/9 PASS** (`all_ok: true`) | `10.390s` / `V-06b` `3.398s` (≤ `10.000s`) | `docs/plans/evidence/021/reg-019/summary.json` |
| `reg-import-r2-final` | `verify_import_transport.py --server rust` | **30/30 PASS** (`passed: true`) | 30 条记录全绿 | `docs/plans/evidence/021/reg-import/results.json` |

### `gate-vue-r2c-final` 逐叶明细

| 叶 | AC | 耗时 | 实测摘要 |
|---|---|---:|---|
| `V-01` | AC-01 | `3.951s` | `1200×800` 明暗双主题、`480×900`/`375×812`/`360×620` 零横向溢出、`#mobile-bottom-nav` 响应显隐、2000px 负向溢出反控、`narrow_viewports_layout_only: true` |
| `V-02` | AC-01 | `3.076s` | 诚实 Windows 能力、`safe_area_*` 钳位 `0..120`、非法 locale 非破坏拒绝、CJK IME 组合无误跳 |
| `V-03` | AC-02 | `5.819s` | UI 切换 `eink_mode`/`high_contrast`/`reduced_motion` 持久化且**不覆盖预置 `safe_area_*`/`keep_awake`/`always_show_status_bar`**、重载应用 `grayscale contrast-125 motion-reduce`、关闭重载移除；`eink_hardware_refresh: false, software_css_only: true` |
| `V-04` | AC-01/02 | `4.110s` | `Tab` 焦点、`/` 与 `/settings` 按钮可访问名称、无名按钮负向反控、`zh-CN`/`en-US`/`ar` 切换与 `zz-ZZ` 拒绝 |
| `V-05` | AC-03 | `0.363s` | 单调 `window_epoch`（`1→2`）、旧 epoch 拒写、**同 epoch 异 `window_id` 伪造拒写**、**活跃会话下 `window_epoch: 0` 拒写**、冷重启保留进度与围栏 |
| `V-06` | AC-03 | `4.850s` | 加盐 SHA-256（无明文）、**锁定态轮换 PIN 保持 `locked: true`**、**锁屏期间零 `/api/library/books` 网络请求**、锁屏隐匿书名并拒旧/错 PIN、**`立即锁定` 无重载瞬时进锁屏**、**UI 填 `current_pin` 清除 PIN**、`open-with` 去重/拒缺文件、离线清单排除 `/api/` 并检缺失文件、诊断默认关/撤回/严格白名单、更新模拟失败保当前版 |
| `V-07` | AC-04 | `0.010s` | 257 行固定对照矩阵审计（242 主行 + 15 跨引）+ 4 项负向反控全通过 |

## 4. 257 行对照矩阵汇总与截图目视核验

基线：Readest `v0.12.16`（commit `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3`），排除 `RDT-C04-010`、`RDT-C05-035`、`RDT-C08-001` 后固定 **257** 行（`242` 主行 + `15` 跨引），汇总为 `主操作已有 48`、`部分实现 136`、`未见入口 52`、`需复验 16`、`范围待定 5`（详见 [ownership.md](../research/readest/ownership.md)）。

全部 5 张 r2 实拍截图已通过 `read_file` 高分辨率目视核验：
- `gate-vue/v01-desktop-dark-1200x800.png`：真实深色模式，侧边栏、4 列书架、动态离线徽章 `本机可读 (8/8)` 清晰无裁切。
- `gate-vue/v01-portrait-375x812.png`：窄屏 2 列响应式书架、顶栏与 `本机可读 (8/8)` 徽章整洁无横向溢出（`#mobile-bottom-nav` 位于可滚动容器底部，随滚动可见）。
- `gate-vue/v03-eink-settings-1200x800.png`：`高对比度：开`、`减少动画：开`、`电子墨水模式：开` 三按钮均已置开，整页呈 `grayscale contrast-125` 灰度高对比渲染，且新增 `当前 PIN（修改/清除时填）` 输入框排版整齐。
- `gate-vue/v06-applock-1200x800.png`：全屏锁屏界面居中显示锁图标、提示语、PIN 输入框与解锁按钮，零侧边栏、零书名、零正文泄漏。
- `gate-vm/v08-vm-av-desktop.png`：真实 Windows Desktop AV WebView2 正常渲染 `epub_a` 第一章内容。

**既有已知披露（同 READER-018/019/020，非 021 回归）**：
- `gate-vm/av-evidence.json` 在 `av.stop(graceful=True)` 关停窗口时记录既有 transition-3 `/book/...` 退出提示。
- `v08-vm-av-desktop.png` 中 `epub_a` 夹具宽表与**左下角** `有声书配对` 浮动按钮（`r2c1` 处）及右侧蓝色矩形（`列12`/`r1c12` 处）存在既有样式重叠。

## 5. 规范增量（SD-01～SD-04）与平台诚实边界（Plan §10）

- 规范：`docs/specs/reader/platform-acceptance.md`（SD-04 新增）、`docs/specs/reader/readest-interface-parity.md`（SD-01 更新）、`docs/specs/theme-adoption.md`（SD-02 更新）、`docs/specs/reader/standalone-reading.md`（SD-03 更新）。
- 本轮实测签收目标仅限 **Windows Vue Chromium** 与 **Windows Desktop AV WebView2**。
- **未宣称通过的延后项**（全部严格保持 `需复验` 或 `范围待定`）：12 项 `READER-021` 硬件/OS 项（`RDT-C01-045/054`、`RDT-C02-032/033/034/042/043/046/047/050/060`、`RDT-C05-039`）、系统读屏器（NVDA/VoiceOver/TalkBack）、D-pad、系统生物识别、35 语言全量翻译、PIN 输入掩码（AutoUI 当前无 `type: "password"` 支持）、macOS/Linux/iOS/Android 安装包、OS 级文件关联与 `autoreader://` 协议注册、公开托管 HTTPS PWA、线上签名自更新通道、Sentry 在线崩溃上报。
