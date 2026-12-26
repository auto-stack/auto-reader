---
plan_id: READER-023
status: done
feature_name: 互动古籍与五分钟学习计划
author: [Antigravity]
created_at: 2026-12-26
updated_at: 2026-12-26
plan_revision: 1
current_step: 9
total_steps: 9
base_branch: main
base_commit: 33b71417cf0b249b27035990d97ea655cf1e3172
depends_on: [READER-014, READER-018, READER-021]
supersedes_spec_components: [docs/specs/reader/autodown-reading.md]
new_spec_components: [docs/specs/reader/classics-study-and-graph.md]
touched_goals: []
---

# READER-023 · 互动古籍与五分钟学习计划

## 0. 变更摘要

Stage 3 首期计划。在 `READER-014`（AutoDown 书包与学习卡）与 `READER-015`–`021`（Readest 第二阶段全量交付）基础上，落地 [设计 07](../design/07-daizhige-autodown-editions.md)、[设计 08](../design/08-classics-first-ten-and-revisions.md) 与 [设计 09](../design/09-book-storage-learning-and-annotations.md) 的核心互动古籍与学习闭环。全部状态存储于隔离的 `<data>/classics-v1/`，**零新增外部 Cargo crate**。

## 1. 目标

- **五分钟学习计划与间隔复习**：支持按书/章节范围创建 `read_through`（通读）或 `deep_mastery`（深入掌握）计划，按有效阅读速度估算每日新读量与完成天数，支持漏读顺延（保留已完成区间，绝不重复计分），并提供 SM-2 固定点四档回忆复习队列（`again`/`hard`/`good`/`easy`）。
- **互动类型化古籍注释与报疑提校**：支持 `gloss`（注音释义）、`translation`（白话译文）、`variant`（异文）、`commentary`（笺注）四类注层独立开关与署名区分（`reader`/`editor`/`ai`）；支持绑定基准修订、原句与证据的报疑/提校流程（`accept`/`record_variant`/`pending`/`reject`），并发基准修订不匹配时具名冲突拒写。
- **跨书平行引文、人物页与《史记》编年时间线三视图**：支持有向跨书关系（`quotes`/`parallel`/`theme`/`disagrees`）双向反查；支持防剧透人物页（按当前阅读进度裁剪生平与出场）；支持历史事件编年记录与 **按原书 / 按人物 / 按时间** 三视图切换回原文。
- **统一前端入口 `/classics`（「古籍研读」）**：严格对齐 [图 26 互动古籍与学习计划](../design/reader-ui/26-classics-study.png)，经 `app.at` 全局导航（桌面侧栏「古籍研读」/ 移动端底栏「研读」）直达；保持最小侵入，未改动 `bookshelf.at` / `reading_page.at`。

## 2. 架构与存储（`<data>/classics-v1/`）

| 模块 | 持久化文件 | 职责 |
|---|---|---|
| `src/back/classics_study.at` | `study-plans.json`, `study-reviews.json` | 学习计划 CRUD、进度区间去重、漏读顺延、SM-2 四档复习引擎 |
| `src/back/classics_notes.at` | `typed-notes.json`, `errata-proposals.json` | 四类古籍注层 CRUD、AI 草案按 `(book_id, revision, target_id, kind)` 复用、报疑/提校状态机与并发冲突拒写 |
| `src/back/classics_graph.at` | `cross-refs.json`, `characters.json`, `timeline.json` | 跨书引用双向索引、防剧透人物聚合、编年时间线三视图查询（含内置示例种子触发端点 `seed-demo`） |
| `src/front/pages/classics_hub.at` | 路由 `/classics` | 四标签集成工作区：学习计划与复习 / 古籍注层与提校 / 跨书引文 / 人物与编年 |

所有持久化写入必须检查 `mkdirs` 与 `write_with_backup` 返回码（`!= 0` → `persist_failed`），损坏 JSON 必须失败封闭返回具名错误码（不伪装空集合）。

## 3. 设计稿约束

- [图 26 互动古籍与学习计划](../design/reader-ui/26-classics-study.png)（Playwright HTML/CSS 原型渲染，1536×1024，暖纸 `#FAF7F2` / 墨黑 `#1F2421` / 松绿 `#2E5E4E` / 淡金 `#E8C56E`，遵守 `docs/design/reader-ui/README.md` 的 23–25 同款来源披露规则）：
  - 左上：五分钟学习计划进度条、每日预算、逾期一键顺延与 SM-2 四档回忆复习卡；
  - 右上：四类注层独立开关、`《静夜思》` 底本 vs 课标异文对照与报疑/审订操作；
  - 左下：`《棋经十三篇·得算篇》` ↔ `《孙子兵法·计篇》` 跨书平行引文双向对读卡；
  - 右下：`按原书 / 按人物 / 按时间` 三视图切换、`周亚夫` 防剧透人物卡与 `细柳营` 编年时间线。

## 4. 验收标准与验证用例

| 用例 | 内容与负向反控 | 对应 AC |
|---|---|---|
| `V-01` | 学习计划创建（`read_through` vs `deep_mastery`）、预算估算、区间打卡去重（重复打卡不双倍计数）、漏读顺延保留已完成、非法参数/坏计划 ID 拒绝、冷重启持久化 | AC-01 |
| `V-02` | SM-2 复习卡创建、到期队列、4 档评分（`again` 重置、`hard`/`good`/`easy` 间隔递增、`EF >= 130`）、非法评分拒绝、冷重启持久化 | AC-01 |
| `V-03` | 四类古籍注层创建/筛选/删除、AI 草案按 `(book_id, revision, target_id, kind)` 幂等复用与署名标识；报疑提校绑定基准修订、`record_variant`（《静夜思》`看`/`明`）、并发基准不匹配拒 `revision_conflict`（零覆盖） | AC-02 |
| `V-04` | 跨书平行引文（《棋经十三篇》↔《孙子兵法》）双向反查、防自环/缺引用字段拒绝；人物页防剧透（`max_chapter` 裁剪未来出场与传记）；《史记》编年时间线 `by_book`/`by_character`/`by_time` 三视图及待考未定年事件保留 | AC-03 |
| `V-05` | Vue UI（`1200×800` 浅/深双主题 + `375×812` 窄屏零横向溢出 + 4 标签实点交互 + 种子导入 + CJK IME 安全 + 零 `pageerror`），留存截图 | AC-04 |
| `V-06` | `verify_reader_platforms`（7/7）、`verify_sync_integrations`（7/7）、`verify_sources_backup`（9/9）、`verify_import_transport`（30/30）无回归 | AC-05 |
| `V-07` | `--profile vm` 真实 Windows Desktop AV WebView2 渲染验证与 `av-evidence.json` | AC-05 |

每条 Vue 用例耗时 `<= 10.000s`。

## 5. 执行步骤

- [x] T-00 · work · 冻结 `26-classics-study.png` 与 `<data>/classics-v1/` 契约（零新增 Cargo crate）。
- [x] T-01 · work · 实现 `src/back/classics_study.at` 与对应 `/api/classics/study/*` 端点。V-01、V-02，AC-01。
- [x] T-02 · work · 实现 `src/back/classics_notes.at` 与对应 `/api/classics/notes/*`、`/api/classics/errata/*` 端点。V-03，AC-02。
- [x] T-03 · work · 实现 `src/back/classics_graph.at` 与对应 `/api/classics/xrefs/*`、`/api/classics/characters/*`、`/api/classics/timeline/*` 端点。V-04，AC-03。
- [x] T-04 · work · 实现 `src/front/pages/classics_hub.at`，接入 `app.at` `/classics` 路由及桌面侧栏「古籍研读」/移动端底栏「研读」全局入口（未修改 `bookshelf.at`/`reading_page.at`，保持最小侵入并保留 `reading_page` AV 编译稳定性）。V-05，AC-04。
- [x] T-05 · work · 编写 `tests/product/verify_classics_study.py`，完成四阶段 `s01` 构建与全部 6 个测试/回归套件，目视核验截图。V-01～V-06（脚本用例编号）及全量回归，AC-01～05。
- [x] T-06 · work · 编写 `docs/specs/reader/classics-study-and-graph.md`（SD-01）、更新 `docs/specs/reader/autodown-reading.md`（SD-02）、撰写 `docs/reports/reader-023.md`。
- [x] T-07 · review · 冻结提交并执行独立只读终审：`r1`（`7f323f43`，`needs_fix`）→ 修复全部 4 MAJOR 与真实 JSON fail-closed 缺陷 → `r2`（`b9032f5e`，**`PASS`**）。报告：[`docs/reviews/reader-023-r1.md`](../../reviews/reader-023-r1.md)、[`docs/reviews/reader-023-r2.md`](../../reviews/reader-023-r2.md)。
- [x] T-08 · merge · 终审 `PASS` 后归档至 `docs/plans/archived/023-interactive-classics-and-study-plan.md`，合入 `main`、清理工作树并推送。

## 6. 复审记录

2026-12-26 · stage: new | plan_id: READER-023 | outcome: approved | next: work T-00。
2026-12-26 · stage: review-r1 | commit: `7f323f43d5886aac8987339816400a797596387e` | verdict: `needs_fix` (`0 BLOCKER`, `4 MAJOR`, `10 MINOR`) | report: `docs/reviews/reader-023-r1.md`。
2026-12-26 · stage: review-r2 | commit: `b9032f5e32664fe72125be36ae8c2c58d3e8ff6f` | verdict: **`PASS`** (`0 BLOCKER`, `0 MAJOR`, 59/59 PASS, `Cargo.lock` 0 diff) | report: `docs/reviews/reader-023-r2.md` | next: archive, merge `--no-ff`, cleanup, push。

## 7. 已知边界

- 跨书引文、人物生平与编年时间线首期支持读者/编辑手动维护与本地内置试点种子（《静夜思》《棋经十三篇》《孙子兵法》《史记·细柳营》）；自动化大规模古籍编目、公网多人社区同步与历史地图接入属后续计划。
- AI 补注在本期以本地可审计草案接口落地（标明 `author_role: "ai"` 与 `source_basis`），不擅自向未授权第三方 LLM 外发正文。
