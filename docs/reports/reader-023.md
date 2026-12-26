# READER-023 验证与交付报告 · 互动古籍与五分钟学习计划

- **计划**：[`docs/plans/archived/023-interactive-classics-and-study-plan.md`](../plans/archived/023-interactive-classics-and-study-plan.md)
- **分支 / 基线**：`codex/reader-023-dev`（基于 `main@33b71417cf0b249b27035990d97ea655cf1e3172`）
- **日期**：2026-12-26
- **Cargo 依赖变更**：**0**（`git diff main -- Cargo.lock` 为 0 行）
- **复审记录**：[`r1` (`needs_fix`)](../reviews/reader-023-r1.md) → [`r2` (**`PASS`**, `b9032f5`)](../reviews/reader-023-r2.md)。

## 1. 交付内容

| 路径 | 职责 |
|---|---|
| `src/back/classics_study.at` | 五分钟学习计划（`read_through`/`deep_mastery` 预算估算、单元去重打卡、有效读速更新、保留已完成单元顺延）与 SM-2 四档定点整数复习引擎（`ef_x100 >= 130`）；7 处 JSON 加载器均校验 `version == 1` 与数组形态 |
| `src/back/classics_notes.at` | 四类古籍注层（`gloss`/`translation`/`variant`/`commentary`）、三类署名（`reader`/`editor`/`ai`）、AI 草案幂等复用、报疑提校状态机（终态不可重开、非 `accept` 清空 `resolved_revision`、`expected_base_revision` 并发冲突拒写）；6 处 JSON 加载器均校验 `version == 1` 与数组形态 |
| `src/back/classics_graph.at` | 有向跨书平行引文双向反查（含章次去重与拒自环）、防剧透人物档案（兼容前导零章号 `max_chapter` 裁剪与 `hidden_future_count`）、编年时间线三视图（精确 CSV 词元匹配、稳定插入排序、保留未定年「待考」）、幂等示例种子 `seed-demo`；6 处 JSON 加载器均校验 `version == 1` 与数组形态 |
| `src/back/api.at` | 接入 20 个 `/api/classics/*` HTTP 端点 |
| `src/front/pages/classics_hub.at` | `/classics` 四页签工作区（学习计划与复习 / 注层与报疑 / 跨书引文 / 人物与编年），`Refresh()` 全量汇总 7 个端点错误码，新增「按人物」筛选栏（对接 `character_name`），复用宿主语义主题变量 |
| `src/front/app.at` | 注册 `/classics` 路由，新增侧边栏「古籍研读」与移动端底栏「研读」入口 |
| `docs/design/reader-ui/26-classics-study.png` | 1536×1024 2×2 原型图（Playwright HTML/CSS 渲染，来源已在 `docs/design/reader-ui/README.md` 披露） |
| `docs/specs/reader/classics-study-and-graph.md` | SD-01 规格文档 |
| `docs/specs/reader/autodown-reading.md` | SD-02 互链更新 |
| `tests/product/verify_classics_study.py` | 永久产品验证脚本（`V-01`–`V-05` Vue、`V-06` Desktop AV） |

## 2. `r1` 复审修复摘要

| 编号 | 修复内容 |
|---|---|
| `MAJOR-1` | `classics_hub.at` `Refresh()` 对全部 7 个端点校验 `ok == true` 与异常，汇总失败端点错误码至 `.err`（不再静默吞错）。 |
| `MAJOR-2` | `classics_hub.at` Tab 4 在 `by_character` 视图下展示人物筛选栏（`#classics-tl-char-filter`），对接 `/api/classics/timeline?character_name=...`。 |
| `MAJOR-3` | `classics_notes.at` 终态提案（`accepted`/`variant_recorded`/`rejected`）无条件拒绝再次流转（含 `pending`），非 `accept` 决断强制清空 `resolved_revision`；同步更新 SD-01 规格。 |
| `MAJOR-4` | `verify_classics_study.py` 将 `wait_for_text()` 改为超时即抛出 `AssertionError`；`待考` 断言限定至事件卡标题；新增 `corrupt_*`、`persist_failed`、`plan_not_found`、`invalid_xref_params`、`accept`/`reject`/`pending`/终态锁、前导零防剧透、精确 CSV 词元筛选及 Tab 1–4 实点交互断言。 |
| **额外捕获的真实缺陷** | 上述 `corrupt_*` 负向测试实测发现 `a2r_std::json::parse` 遇到损坏 JSON 时返回 `Value::Null` 而非抛异常，导致原加载器静默返回空列表。已为全部 19 处加载器补充 `version == 1` 与 `json.encode(d.<field>).substr(0, 1) == "["` 强校验（同时闭合 `MINOR-8`）。 |
| `MINOR-2/3/4/5/6/9` | `classics_graph.at` 补齐章次去重、前导零章号解析、精确 CSV 词元匹配及稳定插入排序；`classics_hub.at` 修正 SM-2 卡片标题为「SM-2 回忆复习卡（含全部已建卡）」；对齐计划 §1 的 `T-04` 范围表述。 |

## 3. 构建记录（`s01`）

- 清单：`D:/autostack/plan-artifacts/reader-023/build/s01-delivery.json`
  - `gen-vue`：`rc=0`（`515.673s`）
  - `cargo-dev`：`rc=0`（`19.813s`）
  - `vite-dev`：`rc=0`（`56.426s`）
  - `av-all-routes`：`rc=0`（`676.571s`，`av.prepared=true`）

## 4. 验证与回归结果（全量 59/59 PASS）

| 套件 | 结果 | 耗时 | 证据文件 |
|---|---|---|---|
| `gate-vue-final`（`verify_classics_study.py --profile vue`） | **5/5 PASS**（每条 ≤ 10.000s：`V-01` 0.620s / `V-02` 0.399s / `V-03` 0.684s / `V-04` 0.511s / `V-05` 6.399s） | `8.613s` | [`evidence/023/gate-vue-final/summary.json`](../plans/evidence/023/gate-vue-final/summary.json) |
| `gate-vm-final`（`verify_classics_study.py --profile vm --case V-06`） | **1/1 PASS**（真实 Windows Desktop AV WebView2 + `av-evidence.json`） | `9.239s` | [`evidence/023/gate-vm-final/summary.json`](../plans/evidence/023/gate-vm-final/summary.json) |
| `reg-021-final`（`verify_reader_platforms.py --profile vue`） | **7/7 PASS** | `22.942s` | [`evidence/023/reg-021-final/summary.json`](../plans/evidence/023/reg-021-final/summary.json) |
| `reg-020-final`（`verify_sync_integrations.py --profile vue`） | **7/7 PASS** | `12.128s` | [`evidence/023/reg-020-final/summary.json`](../plans/evidence/023/reg-020-final/summary.json) |
| `reg-019-final`（`verify_sources_backup.py --profile vue`） | **9/9 PASS** | `11.064s` | [`evidence/023/reg-019-final/summary.json`](../plans/evidence/023/reg-019-final/summary.json) |
| `reg-import-final`（`verify_import_transport.py --server rust`） | **30/30 PASS** | — | [`evidence/023/reg-import-final/results.json`](../plans/evidence/023/reg-import-final/results.json) |

## 5. 工件与证据 SHA-256

| 工件 | SHA-256 |
|---|---|
| `s01-delivery.json` | `d1e2b6ca67e7f54381040749323088221acf56d3477a980ff526bb6fd89e7bbf` |
| `s01-ac86e22d-back.exe` | `da57aa312f8667537acc6fd70cbf6e63912f3b2a7a89fd302944fadec89be001` |
| `evidence/023/gate-vue-final/summary.json` | `921868e7e57ae580d1ea23c1f427a9fa6017ac13c4b5624be6c71120a1092f91` |
| `evidence/023/gate-vm-final/summary.json` | `aadce8af77747f26974bd5a4e41536f602058d92763ebca817bdf74a13ae6108` |
| `evidence/023/reg-021-final/summary.json` | `cfeb4fca6e77be85bf17ce2b2c27ab1dafa70fd1f6a3f1e0f497472e89a972b8` |
| `evidence/023/reg-020-final/summary.json` | `76d073e52a2d1d91a23eaf280ac171872a69baeedbd3c4208b34f434eb19bdfd` |
| `evidence/023/reg-019-final/summary.json` | `b67267edc38b6f35a904d69d0666de94350aff59b8c358db01b36398cd949fbe` |
| `evidence/023/reg-import-final/results.json` | `b2d6dc0095a91b83a594ff3c3d8782dc1c98708eb6bc51cfb5202a6c34d385d1` |

## 6. 视觉目视核验

- `v05-classics-study-1200x800.png`：侧栏「古籍研读」高亮，`《史记》本纪与列传` 已打卡 `1/82`、顺延 `2` 天、覆盖 `1%`，SM-2 卡显示 `interval 1d · EF 250` 与「已评分（good），下次间隔已更新」。
- `v05-classics-notes-1200x800.png`：四类注层筛选、`variant · editor` / `gloss · ai` 标签及 `《静夜思》` 报疑提校卡片（`open`）完整清晰。
- `v05-classics-graph-1200x800.png`：`按原书 / 按人物 / 按时间` 三视图切换、`防剧透：前 10 章` 裁剪 `周亚夫` 后续传记，底部完整显示第 3 条 `年份待考` / `细柳营确切今址考辨（待考）` 事件卡。
- `v05-classics-dark-1200x800.png`：语义深色主题完整，文字/边框对比清晰。
- `v05-classics-portrait-375x812.png`：窄屏自动换行，横向溢出 `<= 1px`，无裁切。
- `v06-vm-av-desktop.png`：真实 Windows Desktop AV WebView2 正常渲染 `epub_a` 第一章（宿主既有 `native-host.html` 浮动「有声书配对」按钮与宽表重叠属既有界面现象，本期未改动）。

## 7. 范围说明与遗留边界

- 本期经 `app.at` 侧栏「古籍研读」与移动端底栏「研读」提供全局 `/classics` 入口；未改动 `bookshelf.at` / `reading_page.at`，保持最小侵入与 `reading_page` AV 编译稳定性。
- 跨书引文、人物生平与编年时间线采用手动维护 + 本地内置试点种子；AI 补注为本地可审计草案接口，不向未授权第三方外发正文。
- 后续可扩展点（非阻塞）：`classics_hub.at` 的注释删除与报疑「驳回/待审」按钮、非示例书本的表单参数化录入（当前后端接口均已完整支持）。
