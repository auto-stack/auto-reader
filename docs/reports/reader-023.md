# READER-023 验证与交付报告 · 互动古籍与五分钟学习计划

- **计划**：[`docs/plans/023-interactive-classics-and-study-plan.md`](../plans/023-interactive-classics-and-study-plan.md)
- **分支 / 基线**：`codex/reader-023-dev`（基于 `main@33b71417cf0b249b27035990d97ea655cf1e3172`）
- **日期**：2026-12-26
- **Cargo 依赖变更**：**0**（`git diff main -- Cargo.lock` 为 0 行）

## 1. 交付内容

| 路径 | 职责 |
|---|---|
| `src/back/classics_study.at` | 五分钟学习计划（`read_through`/`deep_mastery` 预算估算、单元去重打卡、有效读速更新、保留已完成单元顺延）与 SM-2 四档定点整数复习引擎（`ef_x100 >= 130`） |
| `src/back/classics_notes.at` | 四类古籍注层（`gloss`/`translation`/`variant`/`commentary`）、三类署名（`reader`/`editor`/`ai`）、AI 草案幂等复用、报疑提校状态机与 `expected_base_revision` 并发冲突拒写 |
| `src/back/classics_graph.at` | 有向跨书平行引文双向反查（拒自环）、防剧透人物档案（`max_chapter` 裁剪与 `hidden_future_count`）、编年时间线三视图（`by_book`/`by_character`/`by_time`，保留未定年「待考」）、幂等示例种子 `seed-demo` |
| `src/back/api.at` | 接入 20 个 `/api/classics/*` HTTP 端点 |
| `src/front/pages/classics_hub.at` | `/classics` 四页签工作区（学习计划与复习 / 注层与报疑 / 跨书引文 / 人物与编年），复用宿主语义主题变量，支持浅/深主题与窄屏 |
| `src/front/app.at` | 注册 `/classics` 路由，新增侧边栏「古籍研读」与移动端底栏「研读」入口 |
| `docs/design/reader-ui/26-classics-study.png` | 1536×1024 2×2 原型图（Playwright HTML/CSS 渲染，来源已在 `docs/design/reader-ui/README.md` 披露） |
| `docs/specs/reader/classics-study-and-graph.md` | SD-01 规格文档 |
| `docs/specs/reader/autodown-reading.md` | SD-02 互链更新 |
| `tests/product/verify_classics_study.py` | 永久产品验证脚本（`V-01`–`V-05` Vue、`V-06` Desktop AV） |

## 2. 构建与关键修复记录

- `s01` 清单：`D:/autostack/plan-artifacts/reader-023/build/s01-delivery.json`
  - `gen-vue`：`rc=0`（`690.146s`）
  - `cargo-dev`：`rc=0`（`74.350s`）
  - `vite-dev`：`rc=0`（`46.831s`，`classics_hub.js` `839.82 kB`）
  - `av-all-routes`：`rc=0`（`587.035s`，`av.prepared=true`）
- 构造与排障记录：
  1. 将 `src/back/classics_{study,notes,graph}.at` 中的 14 处内联 `= if ... else ...` 表达式改为仓库惯用的 `var ...; if ... { ... } else { ... }` 语句。
  2. 将上述三文件中的 32 处跨行函数调用压平为单行，消除固定工具 `tool-94fe5f566.exe` 解析跨行参数列表时的 2.4 GB 内存死循环。
  3. 将 `src/back/classics_study.at` 中 4 处直接对 `it.<field>`（`serde_json::Value`）做比较/加法的位置先绑定到 `int` 局部变量，解决 `E0308`/`E0369`。
  4. 首次 `gate-vue-final` 中 `V-01` 失败原因为测试断言漏算 `u-02`（`500 字 / 300s = 100 cpm`）将 `chars_per_min` 由 `110` 平滑更新至 `105`；修正测试断言并兼容 Pillow 14 `get_flattened_data()` 后重跑通过。

## 3. 验证与回归结果（全量 59/59 PASS）

| 套件 | 结果 | 耗时 | 证据文件 |
|---|---|---|---|
| `gate-vue-final`（`verify_classics_study.py --profile vue`） | **5/5 PASS**（每条 ≤ 10.000s：`V-01` 0.332s / `V-02` 0.393s / `V-03` 0.395s / `V-04` 0.390s / `V-05` 4.955s） | `6.465s` | [`evidence/023/gate-vue-final/summary.json`](../plans/evidence/023/gate-vue-final/summary.json) |
| `gate-vm-final`（`verify_classics_study.py --profile vm --case V-06`） | **1/1 PASS**（真实 Windows Desktop AV WebView2 + `av-evidence.json`） | `6.529s` | [`evidence/023/gate-vm-final/summary.json`](../plans/evidence/023/gate-vm-final/summary.json) |
| `reg-021-final`（`verify_reader_platforms.py --profile vue`） | **7/7 PASS** | `22.732s` | [`evidence/023/reg-021-final/summary.json`](../plans/evidence/023/reg-021-final/summary.json) |
| `reg-020-final`（`verify_sync_integrations.py --profile vue`） | **7/7 PASS** | `12.077s` | [`evidence/023/reg-020-final/summary.json`](../plans/evidence/023/reg-020-final/summary.json) |
| `reg-019-final`（`verify_sources_backup.py --profile vue`） | **9/9 PASS** | `10.890s` | [`evidence/023/reg-019-final/summary.json`](../plans/evidence/023/reg-019-final/summary.json) |
| `reg-import-final`（`verify_import_transport.py --server rust`） | **30/30 PASS** | — | [`evidence/023/reg-import-final/results.json`](../plans/evidence/023/reg-import-final/results.json) |

## 4. 工件与证据 SHA-256

| 工件 | SHA-256 |
|---|---|
| `s01-delivery.json` | `d71421a08dab3d145fcebcf9d2eee0bd9f866f76d8ec4e96168a0958e2528dee` |
| `s01-ac86e22d-back.exe` | `48c07229eaafeabfe4065ca5f06ec73f80f6f0d043a9e72f5cf2c513db550af4` |
| `evidence/023/gate-vue-final/summary.json` | `133383ce941ef740fcec6bb84c713dc31a24f1f96c25c1447f3a5ca5dedd6993` |
| `evidence/023/gate-vm-final/summary.json` | `a259c7057c83b8f250fdd970aa593aac3de5700ee785186dc17f19b1bb0a85c7` |
| `evidence/023/reg-021-final/summary.json` | `deeb3d9f198c8d4813d482814e25fa4f152fd211d40936852fec1b5c7cedd1c5` |
| `evidence/023/reg-020-final/summary.json` | `41a8e5c47edb2d37b823b9025d22306330489f8177596aa059f24acda79b25a7` |
| `evidence/023/reg-019-final/summary.json` | `62056814fcebf4014a5d926a512486206210e2afbf909f274562a596000bba4e` |
| `evidence/023/reg-import-final/results.json` | `074563233b28a0739354788c3d4f744211e30b21095b5c0ca4ad2e0368d151d3` |

## 5. 视觉目视核验

- `v05-classics-study-1200x800.png`（浅色 `luma=247.7`）：侧栏「古籍研读」高亮，中文标题衬线渲染清晰，试点示例 `《史记》本纪与列传` 与 CJK 新建计划 `《庄子·内篇》晨读` 并列无重叠。
- `v05-classics-dark-1200x800.png`（深色 `luma=19.8`，与浅色差值 `227.9`）：语义主题切换完整，卡片描边与文字对比清晰。
- `v05-classics-notes-1200x800.png`：四类注层筛选按钮、`variant · editor` 与 `gloss · ai` 标签及 `《静夜思》` 异文对照/依据来源完整呈现。
- `v05-classics-graph-1200x800.png`：`按原书 / 按人物 / 按时间` 三视图切换、`防剧透：前 10 章` 裁剪 `周亚夫` 后续传记且隐藏剧透内容、编年时间线显示 `未定年待考：1`。
- `v05-classics-portrait-375x812.png`：窄屏自动换行，横向溢出 `<= 1px`，无裁切。
- `v06-vm-av-desktop.png`：真实 Windows Desktop AV WebView2 成功打开并渲染 `epub_a` 第一章（注：宿主既有 `native-host.html` 浮动「有声书配对」按钮与宽表重叠属既有界面现象，本期未改动）。

## 6. 范围说明与遗留边界

- 本期通过 `app.at` 侧栏「古籍研读」与移动端底栏「研读」提供全局 `/classics` 入口；**未**改动 `bookshelf.at` / `reading_page.at`，避免侵入既有阅读器主页面并保持 `reading_page` AV 验证稳定。
- 跨书引文、人物生平与编年时间线采用手动维护 + 本地内置试点种子；AI 补注为本地可审计草案接口，不向未授权第三方外发正文。
- 计划中原 `V-07`（Desktop AV）在脚本 `verify_classics_study.py` 内编号为 `V-06`；回归 suites 独立保存于 `reg-021/020/019/import-final`。
