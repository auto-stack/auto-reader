# 互动古籍与五分钟学习计划

READER-023 · 本地古籍研读、学习计划与知识图谱规格。本文补充[AutoDown 书包、通读和学习卡](autodown-reading.md)与[平台适配规格](../../plans/archived/021-platforms-and-parity.md)，对应前端入口 `/classics`（[classics_hub.at](../../../src/front/pages/classics_hub.at)）及后端三模块（[classics_study.at](../../../src/back/classics_study.at)、[classics_notes.at](../../../src/back/classics_notes.at)、[classics_graph.at](../../../src/back/classics_graph.at)）。

## 存储与故障保护

全部状态位于 `<data>/classics-v1/`，与原书内容及阅读历史严格解耦，绝不就地改写底本：

| 文件 | 所属模块 | 内容 |
|---|---|---|
| `study-plans.json` | `classics_study.at` | 五分钟学习计划、预算参数、已完成单元集合、漏读顺延记录 |
| `study-reviews.json` | `classics_study.at` | SM-2 四档间隔回忆复习卡与复习参数 |
| `typed-notes.json` | `classics_notes.at` | 四类古籍注层（`gloss` / `translation` / `variant` / `commentary`）与署名来源 |
| `errata-proposals.json` | `classics_notes.at` | 报疑与提校提案、基准修订与审订决断记录 |
| `cross-refs.json` | `classics_graph.at` | 有向跨书引文与平行表述关系 |
| `characters.json` | `classics_graph.at` | 人物档案、双段简介（`bio_early` / `bio_full`）与可见章次列表 |
| `timeline.json` | `classics_graph.at` | 编年事件（含 `year_known` 标志与精度字段，保留未定年「待考」记录） |

- 所有创建/写入操作均先调用 `mkdirs(...)` 再通过 `write_with_backup(...)` 原子落盘并校验返回值 `!= 0`，失败统一返回 `{"ok":false,"code":"persist_failed",...}`。
- 任一 JSON 文件损坏不可解析时，对应读取/写入接口均 fail-closed 返回 `corrupt_*` 错误码，绝不静默清空既有数据。

## HTTP API 契约（20 个 `/api/classics/*` 端点）

| 方法 | 路径 | 说明 |
|---|---|---|
| `GET` | `/api/classics/study/plans` | 列出全部学习计划及实时计算的预算/覆盖率指标 |
| `POST` | `/api/classics/study/plan` | 创建学习计划（`read_through` / `deep_mastery`），校验数值边界 |
| `POST` | `/api/classics/study/log-unit` | 单元打卡（按 `unit_id` 去重，不重复计数），有效读速（`elapsed_sec >= 30 && chars_read >= 20`）平滑更新 `chars_per_min` |
| `POST` | `/api/classics/study/reschedule` | 按 `missed_days`（`1..365`）顺延 `target_days`，完整保留已完成单元 |
| `GET` | `/api/classics/reviews` | 查询复习卡（支持 `book_id` 与 `due_only` + `now_day` 过滤） |
| `POST` | `/api/classics/review/add` | 新建复习卡（按 `(book_id, chapter_id, target_id)` 幂等去重） |
| `POST` | `/api/classics/review/rate` | 执行定点整数 SM-2 四档评分（`again` / `hard` / `good` / `easy`） |
| `GET` | `/api/classics/notes` | 查询类型化古籍注释（支持 `book_id`、`kind`、`role` 过滤） |
| `POST` | `/api/classics/note/add` | 添加注释；`author_role="ai"` 按 `(book_id, revision, target_id, kind)` 幂等复用既有草案 |
| `POST` | `/api/classics/note/delete` | 按 `note_id` 删除注释 |
| `GET` | `/api/classics/errata` | 查询报疑与提校提案（支持 `book_id`、`status` 过滤） |
| `POST` | `/api/classics/errata/submit` | 提交报疑（拒绝 `original_quote == proposed_text` 的 `no_change_proposed`） |
| `POST` | `/api/classics/errata/decide` | 审订提案（`accept` / `record_variant` / `pending` / `reject`），带 `expected_base_revision` 并发冲突拒写 |
| `GET` | `/api/classics/xrefs` | 双向查询跨书引文（传 `book_id` 时返回 `direction`: `outgoing` / `incoming`） |
| `POST` | `/api/classics/xref/add` | 添加跨书引文（拒绝完全同锚自引用 `self_reference_rejected`） |
| `GET` | `/api/classics/characters` | 查询人物页（`max_chapter > 0` 启用防剧透裁剪与未来人物隐藏统计） |
| `POST` | `/api/classics/character/upsert` | 新增或更新人物双段简介与出现章次 |
| `GET` | `/api/classics/timeline` | 编年时间线三视图（`by_book` / `by_character` / `by_time`） |
| `POST` | `/api/classics/timeline/add` | 新增或更新编年事件（支持 `year_known=false` 保留未定年「待考」） |
| `POST` | `/api/classics/seed-demo` | 幂等加载试点样书示例（《史记》《静夜思》《棋经十三篇》↔《孙子兵法》、周亚夫与细柳营） |

## 关键算法与不变量

### 1. 五分钟学习计划预算

- `read_through`：`review_reserve_min = 0`，`net_read_min = max(1, daily_minutes)`。
- `deep_mastery`：`review_reserve_min = (daily_minutes * 3) / 10`（整数向下取整），`net_read_min = max(1, daily_minutes - review_reserve_min)`。
- `daily_chars_budget = max(1, net_read_min * chars_per_min)`；`est_study_days = ceil(rem_chars / daily_chars_budget)`；`avail_study_days = ceil(target_days * study_days_per_week / 7)`；`feasible = est_study_days <= avail_study_days`。

### 2. 定点整数 SM-2 间隔复习

初始值 `reps=0, interval_days=0, ef_x100=250, lapses=0`，难度系数下限固定为 `ef_x100 >= 130`：

| 评分 | `reps` | `interval_days` | `ef_x100` | `lapses` |
|---|---|---|---|---|
| `again` | `0` | `1` | `max(130, ef - 20)` | `+1` |
| `hard` | `reps + 1` | `1`（首轮）或 `max(1, (iv * 12) / 10)` | `max(130, ef - 15)` | 不变 |
| `good` | `reps + 1` | `1`（第 1 轮）、`6`（第 2 轮）、`max(1, (iv * ef + 50) / 100)`（后续） | 不变 | 不变 |
| `easy` | `reps + 1` | `4`（首轮）或 `max(2, (iv * ef * 13 + 500) / 1000)` | `ef + 15` | 不变 |

每次评分后 `due_day = now_day + interval_days`。

### 3. 报疑提校状态机与并发冲突保护

- 新建提案状态为 `open`，要求 `original_quote != proposed_text`。
- 审订时强制比对 `expected_base_revision == base_revision`：不匹配返回 `revision_conflict` 且**不修改**原提案。
- 终态提案（`accepted` / `variant_recorded` / `rejected`）不可再次转移状态（含 `pending`），统一返回 `already_decided`；仅 `open` / `pending` 可决断为 `accept`、`record_variant`、`pending` 或 `reject`，且非 `accept` 决断清空 `resolved_revision`。

### 4. 防剧透人物裁剪与编年时间线三视图

- `max_chapter > 0` 时：
  - `first_chapter > max_chapter` 的人物不返回，并计入 `hidden_future_count`。
  - `chapters_csv` 仅保留 `<= max_chapter` 的章次；若原列表含未来章次，则 `spoiler_clamped = true` 并仅返回 `bio_early`。
- `max_chapter <= 0` 时返回全部人物、`hidden_future_count = 0`、`spoiler_clamped = false` 与完整 `bio_full`。
- 时间线三视图：`by_book` 按 `chapter_num` 升序；`by_character` 按 `character_name` 过滤并按年代排序；`by_time` 将已定年事件按 `year_num * 1000 + chapter_num` 升序排列，未定年事件（`year_known=false`）固定排在末尾并计入 `undated_count`（前端标为「待考」）。

## 前端界面（`/classics`）

- 侧边栏入口「古籍研读」与移动端底栏入口「研读」均路由至 `/classics`（图 [26-classics-study.png](../../design/reader-ui/26-classics-study.png)）。
- 四个页签：`学习计划与复习`、`注层与报疑`、`跨书引文`、`人物与编年`；全部使用宿主语义主题变量（`bg-background` / `bg-card` / `text-foreground` / `border-border` / `bg-primary`），支持浅色、深色与 `375×812` 窄屏无横向溢出。
