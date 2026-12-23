# READER-015 · 专业阅读体验与排版交付报告

- 计划：`READER-015`（`docs/plans/archived/015-reading-and-typography.md`，原路径 `docs/plans/015-reading-and-typography.md`）
- 分支 / 提交：`codex/reader-015-dev`，交付候选提交 `ed6fc6d008d52356bd37d96fede478af6b1bbff4`
- 预构建输入清单：`D:/autostack/plan-artifacts/plan-015/t03c-pipeline/builds/t03d-delivery.json`（清单 SHA-256 `74e124ef6b2c02fd3f6dfe6db65d186ab7498e56efff2c65d10bb684eb644a2a`）
- 预构建后端二进制：`C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/t03a-bd3be5da-back.exe`（SHA-256 `96b076560c9f20c8fe69e9a75e09573fcd85c7aee9edd1ea99e6082e7df67e25`）
- 预构建 UI 清单：`D:/autostack/plan-artifacts/plan-015/t03c-pipeline/builds/ui-t03c.json`（SHA-256 `8da2728ee6c501815ffd18463d645291d76cc05d8453c22b1e35457e23e1bf90`）
- 离线引擎资产目录：`D:/autostack/plan-artifacts/plan-015/ws/t03a/src/assets/engine-assets`（`manifest.json` SHA-256 `f84ab207483105095cb7813c36d3f7441d5df1a5adb0c9dbae19f3f8926a3541`，共 21 个冻结 fixture 文件）

## 1. 交付范围与规格增量

本计划实现并在 `vue`（预构建后端 + 预构建 Vite 页面）与 `vm`（预编译 AV 桌面宿主 + 真实 WebView2 正文表面）上验证：

1. **排版、字体与显示变换（SD-01，AC-01）**：30 键偏好全集；`override_font=false` / `override_layout=false` 真移除对应段落/字体 CSS 规则；自定义纸色/前景色/`grain` 纹理预览与取消还原；TTC 服务端按 `face_index` 提取为独立 sfnt TTF、WOFF2 直导与 MIME、缺字体文件回退提示；`opencc-js` 简繁显示变体只改 `Text.data` 并在原文偏移映射窗口内计算 CFI/逐字 quote/occurrence（第 2 处重复句原文不漂移、冷重启回访、映射歧义拒绝）；横竖排与 LTR/RTL 方向及方向键对调；离线 Prism 代码着色（同文本）、原生 MathML + 受限 KaTeX（坏式显原式）、宽表隔离浏览末列可达与 TSV 复制、图像反色、脚注浮窗焦点返还、三级目录当前章。
2. **快捷键、专注、沉浸与续读（SD-02，AC-02）**：8 动作共享动作表（EPUB 与 PDF 同源解析）；设置页两步候选键重绑、冲突具名拒绝/交换替换/单项与全部还原；IME `isComposing`/`keyCode=229`、输入框与非折叠选区守卫；`ruler`/`paragraph`/`rsvp`/`autoscroll` 互斥单计时器（`activeTimers ≤ 1`）、TTS 事件接管暂停、页面隐藏与关页停止；沉浸进出与不可用系统字段留空；服务端会话撤销后旧表面轮询 `active:false` 自动清理计时器与监听；`resume_last_book` 启动续读及书已删除后留在书架清空记录不循环。
3. **双窗格会话、双书对照与阅读统计（SD-03，AC-03）**：`reading_panes.at` 窗格 epoch、同书唯一可写窗格、旧会话/旧 epoch/旧 `event_seq` 拒绝；`dual-host.html` 双同源子 iframe（EPUB+EPUB、EPUB+PDF）、独立草稿与位置、焦点活动窗格、显式联动单轮无回声、窄屏切书、关窗格与手动定位；`reading_stats.at` 事件去重、单调/墙上取小与单次上限、跨午夜切日、全局单活动会话、按日/按书查询与显式确认清除（清除前后书/进度/标注/目录文件哈希不变），生产心跳与空日/清除 UI。
4. **大 PDF 限额与跨页来源 v2（SD-04，AC-04）**：PDF 上限 64 MiB / 2048 页（非 PDF 仍 30 MiB）、单页/整书内容流 8 MiB / 128 MiB、PDF.js `rangeChunkSize` 1 MiB、按 `(路径,大小,mtime)` 缓存原件哈希消除 206 块重哈希根因；跨页 `pdf_segments` v2 信封不改 Notes 冻结 schema，每段独立 `check_range` + `f/l` 几何核验，合并 quote `\n` 连接 ≤256B、locator value ≤1024B；跨页存 Notes 仅一条记录、错第二页/混纯扫描页/页序非递增整条拒绝零部分记录、v1 页锚不变、JSON 导出回导与冷开、关书后租约/worker 释放。

规格更新（SD-01～SD-04）：

- `docs/specs/reader/reading-preferences.md`（30 键、TTC/WOFF2、显示变体与原文映射、富内容与 vendored 离线登记）
- `docs/specs/reader/epub-engine-reading.md`（支持边界更新、显示变换与原文映射、`sectionTextCache` 隔离与 `viewerOpenAt` 修复）
- `docs/specs/reader/readest-interface-parity.md`（SD-02 快捷键/专注/沉浸/续读子集表）
- 新建 `docs/specs/reader/reading-sessions-and-statistics.md`（SD-03 窗格/双书/统计规范）
- `docs/specs/reader/pdf-reading.md` 与 `docs/specs/reader/notes-featurepack-host.md`（SD-04 限额迁移表与跨页 v2）

离线 vendored 新增依赖（全部在仓内、SHA-256 绑定于 `manifest.json`/`vendor-015.json`，零外网请求）：

| 包 | 版本 | 许可 | 用途与替换边界 |
|---|---|---|---|
| `opencc-js`（含 OpenCC 字典） | 1.4.2 | MIT AND Apache-2.0 | 显示层 `s2t`/`t2s` 变换；接口 `Converter({from,to})(text)`，不写回原件 |
| `katex` | 0.16.47 | MIT | 受限 TeX 显示（离线 woff2 字体）；坏式显原式，原生 MathML 不依赖它 |
| `prismjs` | 1.30.0 | MIT | 代码块着色（core+python/rust/sql/typescript/javascript/json）；消毒仅留 `span.token`，文本不变 |

## 2. 测试纪律与预构建耗时表

本计划遵守 2026-11-14 测试纪律：日常测试体内零 `auto run`、零 `cargo`、零 `npm`、零隐式编译；所有二进制生成、`gen-vue`、cargo dev 编译、Vite 打包、样本生成、种子库导入与 AV 预编译路由均在显式准备脚本 `tests/product/prepare_reading_build.py`（以及仅改前端设置页后的显式 `gen-vue`+Vite 重建和 `settings.at` 变更后的显式 AV 缓存重准备）中完成。每个新日常用例（含 64 MiB 边界与 1200 页大书用例）外层实测（从外层 Python 子进程启动前到退出，含 setup、业务与 cleanup）要求 `≤10.000 s`；「大书单独计量」按单独记录耗时字段执行，不豁免 10 秒上限。

| 阶段 | 实测秒数 | 说明 |
|---|---:|---|
| `gen-vue`（t03c 后端基线 + t03d JS 资产同步，F-01 未改 `.at`/Rust） | 164.281 | 全部 `.at` 前端/后端转译（显式准备，测试体零调用，exit=0） |
| Vite 前端打包（t03c `ui-t03c`，F-01 未改前端页面 bundle） | 15.067 | `prepare_reader_ui.mjs` dev bundle |
| AV 预编译路由（t03c/t03d） | 132.799 | `/` + EPUB A + cross PDF 具体路由 |
| 旧组 text/scan AV 路由准备 | 145.978 | `prepare_pdf_group_inputs.py`（绑定工作树项目身份） |
| 统一 `vue` runner 外层调用墙钟 | 210.657 | 含 runner 内部占用门等待 |
| 统一 `vm` runner 外层调用墙钟 | 215.865 | 含 runner 内部占用门等待 |
| 预构建偏好 `vue` / `vm` 墙钟 | 47.720 / 50.580 | `verify_reading_preferences.py --inputs` 各 28/28 PASS |
| `gen-vue`（t03a 初始全量基线，含后端） | — | 初始全量转译参考（后端 `.at` 后续未再改） |
| `cargo build --offline` | — | 012 固定 Cargo.lock + 热 target，dev profile |
| `prepare_reader_ui.mjs`（Vite dev bundle） | — | 预构建 Vue 产物与 gzip 清单（`prepare_ui_only` 后因设置页改同步重跑，见交付记录） |
| 样本确定性生成 | — | 21 个样本（含 64 MiB−1/精确/+1、2048/2049、1200 页、混合文字/扫描页、TTC/WOFF2/坏字体） |
| 种子库与 AV 预编译路由（首轮） | — | `/` + EPUB A + cross PDF 具体路由；T-05 改 `settings.at` 后 AV 缓存曾报 `source changed` 具名拒绝，随后在显式准备阶段全新缓存重准备并 PASS |
| 统一 `vue` 测试+聚合总墙钟 | 72.099 | 内含外部 cargo/rustc 占用等待 `1.703 s`（回执 `occupancy_at_end` 记录） |
| 统一 `vm` 测试+聚合总墙钟 | 122.460 | 内含外部 cargo/rustc 占用等待 `1.723 s`（回执 `occupancy_at_end` 记录） |

- `V-05a` 等纯服务叶亦按同一外层 `≤10.000 s` 计时。
- 测试工具链固定：012 `tool-94fe5f566.exe`（SHA-256 `1559f541…`）、012 固定 `Cargo.lock`（避免离线解析漂移 13 个包版本）、`Notes` 服务二进制（SHA-256 `2feb2c0b…`，未改 Notes 仓后端）、PDF.js `6.2.108`、Hayro `0.7.0/t00.1`、Foliate `3d794195`。
- 机器占用与历史失败留痕：统一运行器在测试前检查 `cargo.exe`/`rustc.exe` 占用并做有界等待，回执记录 `resource_wait_s`、`occupancy_at_end` 和 `total_run_and_collect_wall_s`。预构建准备中因 AV `/settings` 路由不受预编译支持（已从 AV 路由表移除，`settings.at` 页面在 `vue` 预构建 Vite 面上实测）、`reading_focus.at` 中 `List` 下标赋值触发文法回退（已改写为纯标量/字符串模式）、`mod` 保留字参数名（已改名）等失败均保留在 `plan-artifacts/plan-015/builds/t03a-build*.log`，未删日志。

## 3. 新叶回执与 ≤10 秒门（V-01～V-08）

### 3.1 父组聚合

- `vue`：`PASS`，problems=`[]`；父组：V-01 PASS、V-02 PASS、V-03 PASS、V-04 PASS、V-05 PASS、V-06 PASS、V-07 PASS、V-08 PASS
- `vm`：`PASS`，problems=`[]`；父组：V-01 PASS、V-02 PASS、V-03 PASS、V-04 PASS、V-05 PASS、V-06 PASS、V-07 PASS、V-08 PASS
- 汇总状态计数：`vue` PASS 22/22，`vm` PASS 22/22；`NOT_RUN`、`PREP_FAIL`、`SKIP` 抵扣均为 0（脚本无 SKIP 抵扣逻辑，`NOT_RUN` 返回非零 exit=3）。
- 灵敏度反例 `--self-test`：`PASS`（反例项：{"tamper_rejected": true, "empty_collect_fails": true, "wellformed_synthetic_passes_shape": true, "over_10s_rejected": true, "unexpected_receipt_rejected": true}）

### 3.2 `vue` 逐叶实测（外层 ≤10s）

| 叶 ID | 状态 | 外层秒数 | setup/body/cleanup (s) | 关键测量摘要 |
|---|---|---:|---|---|
| V-01a | PASS | 3.148 | 1.768 / 0.505 / 0.279 | {"line_height_on": "36px", "line_height_ratios": [2.0, 1.6], "preview_bg": "rgb(242, 230, 208)", "prefs_fin… |
| V-01b | PASS | 4.559 | 3.071 / 0.531 / 0.333 | {"custom_font_ff": {"fam": "ar-f18f3c219-a4ad-4dbb-b83b-e4dcbb77be51, \"Microsoft YaHei\", \"PingFang SC\",… |
| V-01c | PASS | 3.046 | 1.637 / 0.248 / 0.318 | {"remote_css_dom": {"links_count": 1, "text_has_marker": true}, "vendored_assets_loaded": true} |
| V-02a | PASS | 4.710 | 1.797 / 1.835 / 0.309 | {"baseline_msg": {"text_quote": "温故而知新可以为师矣", "occurrence": 2}, "s2t_para_text": "後段引文：溫故而知新可以爲師矣，此處爲第二次出現，… |
| V-02b | PASS | 3.154 | 1.676 / 0.499 / 0.296 | {"ambiguity_case": {"reason": "ambiguous_mapping", "ok": false, "ran": false, "dispAfter": "axyzb", "okRes"… |
| V-02c | PASS | 3.329 | 1.640 / 0.407 / 0.309 | {"key_actions_probe": {"rtlLeft": "next_page", "rtlRight": "prev_page", "ltrBodyDir": "ltr", "ltrLeft": "pr… |
| V-03a | PASS | 2.728 | 1.545 / 0.227 / 0.268 | {"last_col_visible": {"txt": "r1c12", "inside": true, "scrollLeft": 273}, "image_invert": {"style": "invert… |
| V-03b | PASS | 3.252 | 1.646 / 0.568 / 0.286 | {"rich_stats": {"prism": "1", "tokens": 12, "codeText": "def add_one(x):\n    return x + 1\nresult = add_on… |
| V-04a | PASS | 3.423 | 0.980 / 1.156 / 0.592 | {"guard_and_key": {"nav_after_ruler": 1, "lineBoxes": 27}, "settings_ui": "PASS"} |
| V-04b | PASS | 5.539 | 1.089 / 3.356 / 0.300 | {"revoke_cleanup": {"disp": true, "focusDisp": true, "timers": 0, "cmdTimer": null}, "resume_auto_opened_ur… |
| V-05a | PASS | 0.804 | 0.153 / 0.059 / 0.002 | {"closed_active_ok": true} |
| V-05b | PASS | 3.383 | 0.219 / 2.115 / 0.259 | {"link_single_round": {"later": {"rounds": 1, "p1sec": 1, "p2sec": 1, "active": "p1"}, "offSec": 0, "cur": … |
| V-05c | PASS | 3.038 | 0.147 / 1.858 / 0.265 | {"pdf_manual_locate": {"target_page": 3, "positive_hidden": true, "negative_kept_visible": true}, "pdf_cold… |
| V-06a | PASS | 0.925 | 0.176 / 0.101 / 0.002 | {"day_book_ms": {"d22_a": 5000, "d23_a": 44000, "d23_b": 0}} |
| V-06b | PASS | 4.607 | 0.206 / 3.326 / 0.305 | {"stats_ui_cancel_then_confirm": "PASS", "live_heartbeat": {"total_ms": 1012, "active": 1}} |
| V-07a | PASS | 6.630 | 0.213 / 5.796 / 0.007 | {"codes": {"path_m": "ok", "path_e": "ok", "path_p": "file_limit", "up_begin_64": "ok", "up_begin_over": "f… |
| V-07b | PASS | 2.007 | 0.403 / 1.008 / 0.003 | {"big_book": {"first_screen_s": 0.3692, "rss_delta_mib": 13.18, "page": "1200"}} |
| V-07c | PASS | 2.520 | 0.208 / 1.369 / 0.263 | {"cross_note": {"label": "跨页 第 3–4 页", "locator_bytes": 418, "quote": "mma third page unique body.Gamma end… |
| V-07d | PASS | 2.977 | 1.138 / 1.214 / 0.005 | {"lease_and_cold": {"workers_before": 1, "workers_after": 0, "note_id": "n-1", "draft_kept": true}} |
| V-08a | PASS | 2.696 | 0.897 / 0.858 / 0.259 | {"viewports_and_overlays": {"wide1200": {"table_box": [72, 80, 1128, 273.0], "toc_max_depth": "3"}, "narrow… |
| V-08b | PASS | 2.260 | 0.892 / 0.381 / 0.296 | {"w08_current": {"wideGeo": {"w": 1200, "h": 800, "vw": 1200, "vh": 800, "ok": true}, "narrow": {"navDelta"… |
| V-08c | PASS | 3.202 | 0.133 / 1.866 / 0.299 | {"missing_font_detected": {"warn": "字体文件缺失，已回退默认字体", "visible": true, "text": "字体文件缺失，已回退默认字体"}, "corrupt_s… |

### 3.3 `vm` 逐叶实测（外层 ≤10s）

| 叶 ID | 状态 | 外层秒数 | setup/body/cleanup (s) | 关键测量摘要 |
|---|---|---:|---|---|
| V-01a | PASS | 5.782 | 4.236 / 0.589 / 0.324 | {"line_height_on": "36px", "line_height_ratios": [2.0, 1.6], "preview_bg": "rgb(242, 230, 208)", "prefs_fin… |
| V-01b | PASS | 5.679 | 4.162 / 0.532 / 0.315 | {"custom_font_ff": {"fam": "ar-f18f3c22b-8648-49a6-961f-cf01734df8ba, \"Microsoft YaHei\", \"PingFang SC\",… |
| V-01c | PASS | 5.091 | 4.021 / 0.157 / 0.308 | {"remote_css_dom": {"links_count": 1, "text_has_marker": true}, "vendored_assets_loaded": true} |
| V-02a | PASS | 6.938 | 3.918 / 2.061 / 0.293 | {"baseline_msg": {"text_quote": "温故而知新可以为师矣", "occurrence": 2}, "s2t_para_text": "後段引文：溫故而知新可以爲師矣，此處爲第二次出現，… |
| V-02b | PASS | 5.569 | 4.117 / 0.531 / 0.287 | {"ambiguity_case": {"reason": "ambiguous_mapping", "ok": false, "ran": false, "dispAfter": "axyzb", "okRes"… |
| V-02c | PASS | 5.343 | 3.991 / 0.418 / 0.286 | {"key_actions_probe": {"rtlLeft": "next_page", "rtlRight": "prev_page", "ltrBodyDir": "ltr", "ltrLeft": "pr… |
| V-03a | PASS | 5.121 | 3.855 / 0.336 / 0.301 | {"last_col_visible": {"txt": "r1c12", "inside": true, "scrollLeft": 203.5}, "image_invert": {"style": "inve… |
| V-03b | PASS | 5.415 | 3.815 / 0.646 / 0.316 | {"rich_stats": {"prism": "1", "tokens": 12, "codeText": "def add_one(x):\n    return x + 1\nresult = add_on… |
| V-04a | PASS | 5.035 | 3.826 / 0.250 / 0.319 | {"guard_and_key": {"nav_after_ruler": 1, "lineBoxes": 27}, "settings_ui": "service_and_surface_verified_on_… |
| V-04b | PASS | 5.844 | 3.729 / 1.461 / 0.003 | {"revoke_cleanup": {"disp": true, "focusDisp": true, "timers": 0, "cmdTimer": null}} |
| V-05a | PASS | 0.875 | 0.150 / 0.078 / 0.003 | {"closed_active_ok": true} |
| V-05b | PASS | 7.155 | 0.161 / 6.019 / 0.290 | {"link_single_round": {"later": {"rounds": 1, "p1sec": 1, "p2sec": 1, "active": "p1"}, "offSec": 0, "cur": … |
| V-05c | PASS | 6.935 | 0.137 / 5.872 / 0.309 | {"pdf_manual_locate": {"target_page": 3, "positive_hidden": true, "negative_kept_visible": true}, "pdf_cold… |
| V-06a | PASS | 1.066 | 0.238 / 0.222 / 0.002 | {"day_book_ms": {"d22_a": 5000, "d23_a": 44000, "d23_b": 0}} |
| V-06b | PASS | 7.451 | 0.240 / 6.553 / 0.003 | {"stats_clear_contract_vm": "PASS", "live_heartbeat": {"total_ms": 1044, "active": 1}} |
| V-07a | PASS | 6.816 | 0.178 / 6.025 / 0.011 | {"codes": {"path_m": "ok", "path_e": "ok", "path_p": "file_limit", "up_begin_64": "ok", "up_begin_over": "f… |
| V-07b | PASS | 5.072 | 0.419 / 3.965 / 0.004 | {"big_book": {"first_screen_s": 0.3503, "rss_delta_mib": 13.64, "page": "1200"}} |
| V-07c | PASS | 5.563 | 0.154 / 4.500 / 0.276 | {"cross_note": {"label": "跨页 第 3–4 页", "locator_bytes": 418, "quote": "mma third page unique body.Gamma end… |
| V-07d | PASS | 6.211 | 4.254 / 1.334 / 0.006 | {"lease_and_cold": {"workers_before": 1, "workers_after": 0, "note_id": "n-1", "draft_kept": true}} |
| V-08a | PASS | 6.312 | 3.811 / 1.586 / 0.280 | {"viewports_and_overlays": {"wide1200": {"table_box": [72, 80, 1128, 290.5], "toc_max_depth": "3"}, "narrow… |
| V-08b | PASS | 6.988 | 5.677 / 0.381 / 0.301 | {"w08_current": {"wideGeo": {"w": 1200, "h": 800, "vw": 1200, "vh": 800, "ok": true}, "narrow": {"navDelta"… |
| V-08c | PASS | 6.012 | 0.132 / 4.971 / 0.290 | {"missing_font_detected": {"warn": "字体文件缺失，已回退默认字体", "visible": true, "text": "字体文件缺失，已回退默认字体"}, "corrupt_s… |

## 3.4 会话报告（测试纪律指定两表）

模块行内 Tests/Cleanup 列为**各串行叶回执阶段耗时求和**（非并发求和，非用 union 总数冒充）；union 总墙钟、聚合与资源等待单列。资源等待与 union 运行分开记录。

| Test module / actual scope | Result and executed/excluded counts | Preparation/build | Discovery | Tests | Cleanup | Total wall time |
|---|---|---:|---:|---:|---:|---:|
| 预测试显式准备（`prepare_reading_build.py` gen-vue/cargo/Vite/样本/种子/AV） | 全部准备一次完成（显式预构建，测试体零构建） | 见 §2 各阶段分列 | 0.277（`--list` 22 叶） | 0（不计入测试体） | 0（准备阶段内自洁） | 见 §2 各阶段分列 |
| 新叶套件 `verify_professional_reading.py --profile vue`（22 个叶；setup 合计 21.634s 计入下方 Tests 说明） | PASS 22 / 执行 22 / 排除 0（FAIL 0、NOT_RUN 0、PREP_FAIL 0） | 0（预构建复用，无体内构建） | 0.277（共享发现入口） | 50.918（含各叶 setup 求和） | 5.254（各叶 cleanup 求和） | 72.099（含 `--collect` 与资源等待 1.703s）
| 新叶套件 `verify_professional_reading.py --profile vm`（22 个叶；setup 合计 55.223s 计入下方 Tests 说明） | PASS 22 / 执行 22 / 排除 0（FAIL 0、NOT_RUN 0、PREP_FAIL 0） | 0（预构建复用，无体内构建） | 0.277（共享发现入口） | 103.710（含各叶 setup 求和） | 4.528（各叶 cleanup 求和） | 122.460（含 `--collect` 与资源等待 1.723s）

| New case ID | What behavior and oracle it tests | Profile | Actual elapsed seconds | Result / <=10s gate |
|---|---|---|---:|---|
| V-01a | 全局/书级覆盖、取消覆盖真移除段落规则、纸色自定义取消零写入与重置 | vue | 3.147930 | PASS / PASS ≤10.000s |
| V-01a | 全局/书级覆盖、取消覆盖真移除段落规则、纸色自定义取消零写入与重置 | vm | 5.781963 | PASS / PASS ≤10.000s |
| V-01b | TTF/WOFF2/TTC 字面导入选择、缺字体提示回退、坏字体拒绝与真实字形加载 | vue | 4.558703 | PASS / PASS ≤10.000s |
| V-01b | TTF/WOFF2/TTC 字面导入选择、缺字体提示回退、坏字体拒绝与真实字形加载 | vm | 5.679074 | PASS / PASS ≤10.000s |
| V-01c | 远程 CSS link/@import 剥除、零外网请求与离线 vendored 资产加载 | vue | 3.045796 | PASS / PASS ≤10.000s |
| V-01c | 远程 CSS link/@import 剥除、零外网请求与离线 vendored 资产加载 | vm | 5.090671 | PASS / PASS ≤10.000s |
| V-02a | 短语级简繁切换下第二处重复原句加批注：原文字串、CFI、前后文与冷开回访 | vue | 4.710234 | PASS / PASS ≤10.000s |
| V-02a | 短语级简繁切换下第二处重复原句加批注：原文字串、CFI、前后文与冷开回访 | vm | 6.937522 | PASS / PASS ≤10.000s |
| V-02b | 直排显示、注音割注开关不改原文文本、映射歧义提示且不执行原文写入 | vue | 3.153769 | PASS / PASS ≤10.000s |
| V-02b | 直排显示、注音割注开关不改原文文本、映射歧义提示且不执行原文写入 | vm | 5.569383 | PASS / PASS ≤10.000s |
| V-02c | RTL 方向与动作映射解析及人为错锚服务端具名拒绝 | vue | 3.329265 | PASS / PASS ≤10.000s |
| V-02c | RTL 方向与动作映射解析及人为错锚服务端具名拒绝 | vm | 5.343243 | PASS / PASS ≤10.000s |
| V-03a | 宽表隔离浏览末列可达、图像反色缩放操作与复制返回焦点 | vue | 2.727941 | PASS / PASS ≤10.000s |
| V-03a | 宽表隔离浏览末列可达、图像反色缩放操作与复制返回焦点 | vm | 5.120545 | PASS / PASS ≤10.000s |
| V-03b | 代码高亮可选、原生 MathML 与受限公式单份显示/坏式原式回退、脚注与三级目录 | vue | 3.252465 | PASS / PASS ≤10.000s |
| V-03b | 代码高亮可选、原生 MathML 与受限公式单份显示/坏式原式回退、脚注与三级目录 | vm | 5.415095 | PASS / PASS ≤10.000s |
| V-04a | 快捷键重绑/冲突拒绝/还原、IME 组合输入不误翻、动作表一致 | vue | 3.423137 | PASS / PASS ≤10.000s |
| V-04a | 快捷键重绑/冲突拒绝/还原、IME 组合输入不误翻、动作表一致 | vm | 5.035153 | PASS / PASS ≤10.000s |
| V-04b | 专注标尺/逐段/速读/自动滚动单源互斥、朗读接管先暂停、隐藏/切书停止、沉浸与续读 | vue | 5.538575 | PASS / PASS ≤10.000s |
| V-04b | 专注标尺/逐段/速读/自动滚动单源互斥、朗读接管先暂停、隐藏/切书停止、沉浸与续读 | vm | 5.844456 | PASS / PASS ≤10.000s |
| V-05a | 窗格会话服务合同：开/关/epoch 单调、同书唯一可写、旧会话旧序号拒绝 | vue | 0.803568 | PASS / PASS ≤10.000s |
| V-05a | 窗格会话服务合同：开/关/epoch 单调、同书唯一可写、旧会话旧序号拒绝 | vm | 0.875323 | PASS / PASS ≤10.000s |
| V-05b | 双书 UI 隔离、焦点决定键盘目标、草稿与进度独立、显式章节联动单轮无回声、窄屏切书 | vue | 3.383057 | PASS / PASS ≤10.000s |
| V-05b | 双书 UI 隔离、焦点决定键盘目标、草稿与进度独立、显式章节联动单轮无回声、窄屏切书 | vm | 7.154525 | PASS / PASS ≤10.000s |
| V-05c | 注入旧位置回执拒绝、跨格式 EPUB/PDF 窗格对照与冷开位置恢复 | vue | 3.038076 | PASS / PASS ≤10.000s |
| V-05c | 注入旧位置回执拒绝、跨格式 EPUB/PDF 窗格对照与冷开位置恢复 | vm | 6.935468 | PASS / PASS ≤10.000s |
| V-06a | 可控时钟跨午夜、双窗格切换/空闲/后台/重复事件逐事件对拍有效秒数与日期 | vue | 0.925461 | PASS / PASS ≤10.000s |
| V-06a | 可控时钟跨午夜、双窗格切换/空闲/后台/重复事件逐事件对拍有效秒数与日期 | vm | 1.066055 | PASS / PASS ≤10.000s |
| V-06b | 统计日历与按书明细/空日展示、先取消后确认清除，书/进度/笔记不变 | vue | 4.607223 | PASS / PASS ≤10.000s |
| V-06b | 统计日历与按书明细/空日展示、先取消后确认清除，书/进度/笔记不变 | vm | 7.450903 | PASS / PASS ≤10.000s |
| V-07a | 路径与上传两种导入在 64 MiB-1/64 MiB/64 MiB+1 的一致码与零脏书/原件不变 | vue | 6.629985 | PASS / PASS ≤10.000s |
| V-07a | 路径与上传两种导入在 64 MiB-1/64 MiB/64 MiB+1 的一致码与零脏书/原件不变 | vm | 6.816473 | PASS / PASS ≤10.000s |
| V-07b | 2048/2049 页边界、旧 512/513 迁移、1200 页大书末页真实核验与限额预算 | vue | 2.006964 | PASS / PASS ≤10.000s |
| V-07b | 2048/2049 页边界、旧 512/513 迁移、1200 页大书末页真实核验与限额预算 | vm | 5.072471 | PASS / PASS ≤10.000s |
| V-07c | 大书表面浏览至尾页、真实跨页选取存 Notes、错第二页/混扫描页整条拒绝、旧页锚可用 | vue | 2.519986 | PASS / PASS ≤10.000s |
| V-07c | 大书表面浏览至尾页、真实跨页选取存 Notes、错第二页/混扫描页整条拒绝、旧页锚可用 | vm | 5.562553 | PASS / PASS ≤10.000s |
| V-07d | 跨页 JSON 导出回导/冷开/Notes 改文、错改拒绝、草稿保留与关书后租约/worker 释放预算 | vue | 2.976832 | PASS / PASS ≤10.000s |
| V-07d | 跨页 JSON 导出回导/冷开/Notes 改文、错改拒绝、草稿保留与关书后租约/worker 释放预算 | vm | 6.210727 | PASS / PASS ≤10.000s |
| V-08a | 1200×800、480×900、375 宽、明暗、大字、焦点恢复、抽屉不遮挡 | vue | 2.695855 | PASS / PASS ≤10.000s |
| V-08a | 1200×800、480×900、375 宽、明暗、大字、焦点恢复、抽屉不遮挡 | vm | 6.311709 | PASS / PASS ≤10.000s |
| V-08b | 009 W-08 六叶当前实测及转交清单分域当前判定与证据边界 | vue | 2.260281 | PASS / PASS ≤10.000s |
| V-08b | 009 W-08 六叶当前实测及转交清单分域当前判定与证据边界 | vm | 6.988000 | PASS / PASS ≤10.000s |
| V-08c | 损坏记录、错误会话及缺图/缺字体变异必须被产品或测试发现 | vue | 3.202010 | PASS / PASS ≤10.000s |
| V-08c | 损坏记录、错误会话及缺图/缺字体变异必须被产品或测试发现 | vm | 6.011970 | PASS / PASS ≤10.000s |

## 4. 旧 PDF 23 例分组与限额阈值迁移（`run_pdf_group.py`）

旧阈值迁移已同步修改 `tests/pdf_workspace.py`、`tests/probe/pdf_authority/service.py` 并在 SD-04 记录对照：

- 字节：64 MiB−1、64 MiB、16 MiB、16 MiB+1 均合法导入且原件不变；64 MiB+1 返回 `file_limit` 且零书目脏记录（非 PDF 超 30 MiB 仍 `too_large`）。
- 页数：2048 页合法、2049 页 `page_limit`；旧 512 页与旧拒绝的 513 页均作为合法对照显式导入。
- 页内容流：超限样本由 4 MiB+1 迁移至 8 MiB+1（8 MiB 上限），`4 MiB+1` 不再拒绝。

### 旧 PDF service 组（11 例）

- 聚合状态：**PASS**，problems=[]
- 报告原路径（未拷贝/未改回执）：`D:\autostack\plan-artifacts\plan-015\t03c-pipeline\runs\legacy-pdf-f02\service\report.json`（`--collect` 复核 exit=0）

| 用例 | 状态 | 外层秒数 | exit |
|---|---|---:|---:|
| D-01 | PASS | 1.293 | 0 |
| D-01-bytes | PASS | 4.321 | 0 |
| D-01-leases | PASS | 1.244 | 0 |
| D-02 | PASS | 2.348 | 0 |
| D-02-scan | PASS | 2.321 | 0 |
| D-02-cache | PASS | 2.598 | 0 |
| D-03 | PASS | 0.868 | 0 |
| D-04 | PASS | 1.815 | 0 |
| D-04-formats | PASS | 0.636 | 0 |
| D-05 | PASS | 5.282 | 0 |
| D-05-main | PASS | 3.045 | 0 |

### 旧 PDF vue 组（7 例）

- 聚合状态：**PASS**，problems=[]
- 报告原路径（未拷贝/未改回执）：`D:\autostack\plan-artifacts\plan-015\t03c-pipeline\runs\legacy-pdf-f02-vue-r3\vue\report.json`（`--collect` 复核 exit=0）

| 用例 | 状态 | 外层秒数 | exit |
|---|---|---:|---:|
| web-routes | PASS | 5.202 | 0 |
| web-controls | PASS | 4.046 | 0 |
| web-scan | PASS | 4.602 | 0 |
| web-lifetime | PASS | 4.460 | 0 |
| web-notes | PASS | 5.334 | 0 |
| exchange | PASS | 3.592 | 0 |
| highlights | PASS | 5.423 | 0 |

### 旧 PDF vm 组（5 例）

- 聚合状态：**PASS**，problems=[]
- 报告原路径（未拷贝/未改回执）：`D:\autostack\plan-artifacts\plan-015\t03c-pipeline\runs\legacy-pdf-f02\vm\report.json`（`--collect` 复核 exit=0）

| 用例 | 状态 | 外层秒数 | exit |
|---|---|---:|---:|
| D-02-text | PASS | 5.842 | 0 |
| D-02-scan | PASS | 4.217 | 0 |
| desktop-lifetime | PASS | 4.505 | 0 |
| desktop-exchange | PASS | 4.608 | 0 |
| revisit | PASS | 8.263 | 0 |



## 5. 旧偏好 / EPUB 回归与测试纪律处理

计划 §6 旧脚本中的 `verify_reading_preferences.py` 与 `verify_epub_product.py` 默认通过 `auto run` 启动（测试体内隐式构建前端/后端/AV，且 `auto run -r vm` 已退役、其原生窗口缺 WebView2 `doc-surface`，历史上靠大量平台边界 SKIP 计账）。

- `verify_reading_preferences.py` 已增加可选 `--inputs <delivery.json>` 预构建模式：在预构建后端二进制与预构建 Vite 产物（或 `vm` 预编译 AV 的真实 WebView2 内导航到预构建页面路由）上完整运行 P-01～P-05 原 UI 腿，零 `auto run`，不抵扣平台 SKIP。实测汇总：

| 回执目录 | 配置 | 结果 |
|---|---|---|
| `D:/autostack/plan-artifacts/plan-015/t03c-pipeline/runs/prefs-r2/prefs-vm` | profile=vm mode=prebuilt-inputs exit=0 | 28/28 PASS（非 PASS 计数 0） |
| `D:/autostack/plan-artifacts/plan-015/t03c-pipeline/runs/prefs-r2/prefs-vue` | profile=vue mode=prebuilt-inputs exit=0 | 28/28 PASS（非 PASS 计数 0） |


- EPUB 导入预算/坏包旧回归 `tests/epub/verify_epub.py` 使用非 `--auto` 模式直接连接预构建二进制（8080 隔离实例）运行 E-01～E-05，零编译：

- 预构建 `tests/epub/verify_epub.py`（非 `--auto` 入口，零编译）：exit=`0`，用时 `0.288 s`。日志尾部：` ok
PASS E-05 reject plain zip (non-epub ext)
PASS E-05 reject no container
PASS E-05 reject empty spine
PASS E-04 oversize rejected
PASS range check placeholder

== verify_epub[vue] PASS=22 FAIL=0 ==`


- 旧 `verify_epub_product.py` 全脚本深度耦合多轮 `auto run` 子进程、`verify_epub.py --auto` 编译入口与退役原生窗口 MCP 启动参数，未在「测试体零构建」纪律下直接执行其旧 `auto run` 入口；其对应的 EPUB 装载/重排/目录/脚注/批注/原句锚与导入预算当前证据由本报告第 3 节 `V-01～V-03` 双档真实正文表面用例、上述 `--inputs` 偏好门及预构建 `verify_epub.py` 承担，并如实登记这一入口差异而非伪报旧脚本 exit=0。

## 6. 009 §12.2 移交清单当前判定（V-08b）

- 计数口径与 T-00 冻结一致：7 个家族行合计 43（26+1+3+4+5+2+2）恰等于名义 43；S11 dark×2 与 `theme_chain` dark22 叶 ID 重叠，唯一叶 ID 为 41；另纳 3 个历史兄弟叶（`W-11.S12-wide-dark`、`W-11.S12-narrow-dark`、`W-08.ime-composition`）后合计判定 **44 个不同叶 ID**（机读结果 `docs/plans/evidence/015/009-current-triage.json`）。
- **015 新证据关闭（6 叶，当前实测全 PASS，非引用旧截图）**：`W-08.wide-keyboard-focus`、`W-08.narrow-keyboard-focus`、`W-08.wide-geometry`、`W-08.narrow-geometry`、`W-08.system-accessibility`、`W-08.ime-composition`。证据来自 V-04a/V-04b（IME、快捷键与守卫）及 V-08a/V-08b（1200×800 与 480×900 几何、键盘目标、焦点进入对话框、具名按钮、`role=dialog`/`aria-label`、IME 组合态不翻页不切换模式），V-08a 实机截图留存在对应回执工件目录。
- **保留原负责人 / 交 021 复核（不伪造新 PASS）**：
  - `theme_chain`（26 家族叶，与 S11 dark 重叠 2）：auto-ui 宿主主题种子链跨计划项，未解决的暗色宿主种子链交 021 复核；S12 两个 dark 历史自然转绿叶保留兄弟复核记录，不由旧截图推定。
  - `s11_selection`（4 家族叶，2 叶与 theme_chain 重叠）：S11 选区弹层归 011 选区/批注面，当前阅读选区浮条/批注另由 V-02/V-03 证据覆盖，暗色 S11 宿主部分归 theme_chain/021。
  - `cold_budget`（1）：框架 perf（round27-①A 裁定预算不修）保留原 owner；本报告另记录大书首屏与冷开实测值供参照。
  - `write_503`（3）：995 后写路径 owner 保留。
  - `cdp_007`（2）：007 侧旧 CDP 工具链门缺口保留历史 owner/021 复核；015 自身 `vm` 用例已在当前预编译 AV + CDP 架构上真实连上 WebView2 并跑通全部表面断言（工具链本身在当前架构可用）。
  - `auto_flip`（2）：随上游家族转绿才翻转，上游保留原 owner 时不单独记 PASS。
- 未覆盖设备范围：Linux/移动、物理电纸书/墨水屏硬件刷新节奏、手柄与实体翻页器、TTS 语音引擎本体、跨设备同步统计、系统全局快捷键均未在本版验收范围内（平台与全局终验归 021，跨设备归 020，漫画格式归 016）。

## 7. 设计与实机对照

设计稿引用：图 08（专业阅读）、图 16（宽表/公式/跨页/纸色/窄窗恢复）、图 23（TTC/WOFF2 与缺字体回退、专注互斥与退出、统计空日/明细/取消清除确认、跨页拒绝保草稿——按 015 §5 明示为 HTML/CSS 原型渲染，非 imagegen，与 08/16 视觉 token 一致）。实机截图与独立读回：V-08a 在 1200×800、480×900、375 宽及暗纸色/大字下留存宽表浮层与三级目录抽屉实机截图并核验浮层不越界、末列可达、关闭焦点路径与目录 `aria-current`；V-01/V-02 以计算样式和 DOM 原文核验纸色取消、真移除覆盖与第 2 处原句。

## 8. r1 终审 F-01 修复与 r2 送审边界

- r1 独立终审（`bb61e7b15e4c82eb4e254a4b9b3d1c66d6937c9a`，`docs/reviews/reader-015-r1.md`）裁决 `needs_fix`，唯一阻断项 **F-01**：`dual-host.html` 的 PDF 手动定位错误派发 `keydown`（`pdf-host.js` 监听 `change`）并调用未导出的 `window.show`，随后未确认位置即隐藏定位条，V-05 无断言覆盖。
- F-01 修复提交：`c784509`（`dual-host.html` PDF 改派真实 `change` 事件、EPUB 走 `view.goTo(ch-1)`，先校验正整数与 `#page.max`/章节数上界，轮询确认子表面真实位置到达目标后才隐藏定位条并置 `lastManual.ok=true`，越界/超时 `ok=false` 且保留定位条与失败提示）及测试修正提交 `ed6fc6d008d52356bd37d96fede478af6b1bbff4`（V-05b/V-05c 永久正反实机按钮断言；V-07c 共享篡改回导与 V-07d 错 quote/租约释放硬化为无条件断言；`docs/specs/reader/reading-sessions-and-statistics.md` 同步 2000ms 抑制窗、`#page` `change` 与到达确认合同）。V-05c 在验证旧 EPUB 子页 `disposed` 自清理后，将 p1 子帧重载到 `r1b` 新会话避免失效面每 200ms 周期性 `showManualLocate` 干扰 p2 定位条断言；手动定位把保存页推进到第 3 页后，冷开恢复断言对应更新为实际保存的第 3 页。
- r1 后交付证据：F-01 只改 `dual-host.html` 与测试脚本，未改 `.at`/Rust 后端，故后端预编译二进制与 `ui-t03c` Vite 产物哈希不变；JS 资产经显式同步更新快照与工作树 `manifest.json`（SHA-256 见 §头部与 `t03d-delivery.json`）。统一双档全量在 `t03d-delivery.json` 上全新跑出：`final-f01-vue` 22/22 PASS（最大叶 6.630s）与 `final-f01-vm` 22/22 PASS（最大叶 7.451s），`script_sha256`/`harness_sha256`/`inputs_sha256` 三哈希完全一致，二者 `--collect` 独立复验 exit=0、`problems=[]`。
- 旧 PDF 23 例：因 `manifest.json` 更新及 `reading_page.at` mtime 晚于旧 AV 准备，显式重跑 `prepare_pdf_group_inputs.py` 生成 `legacy-pdf-prep-f01/inputs.json`（text/scan AV 全新准备 rc=0），随后全部三组在新的代码/资产摘要下实测：service 11/11 PASS（`legacy-pdf-f02/service`，`--collect` exit=0）、vm 5/5 PASS（`legacy-pdf-f02/vm`，`--collect` exit=0）、vue 7/7 PASS（`legacy-pdf-f02-vue-r3/vue`，`--collect` exit=0）。历史尝试（`legacy-pdf-f01` 的 D-02 浏览器 shutdown 10.06s 与 vm 旧 AV `source changed`、`legacy-pdf-f02` 及 `legacy-pdf-f02-vue-r2` 的 `web-lifetime` 2s worker close 等待在高负载尖峰超时）全部原目录保留未覆盖；低负载（CPU 19%）下 `web-lifetime` 单测 4/4 PASS 且整组 7/7 PASS，三组各自报告内 `common` 与回执哈希自洽、`--collect` 全 exit=0。
- 直接复用的预构建证据（对应后端二进制、`ui-t03c` Vite bundle、`verify_reading_preferences.py` 与 `verify_epub.py` 在 F-01 中零改动，故无需重跑）：`prefs-r2`（`verify_reading_preferences.py --inputs` 双档各 28/28 PASS）、预构建非 `--auto` `verify_epub.py`（22/22 PASS）、`self-test`（5/5 灵敏度反例 PASS）。
