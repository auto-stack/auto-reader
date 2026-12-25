# READER-018 · 高级书库与知识笔记 — 阶段交付报告（work 中）

> 状态：**已通过独立终审（r10 `PASS`）并归档合入 `main`**。
> 计划：[READER-018（已归档）](../plans/archived/018-library-and-notebook.md)。独立复审：[r10 PASS](../reviews/reader-018-r10.md)。
> 截至报告时最终冻结汇总见 §65–§66；§1–§64 为历史阶段记录。
>
> **最新速览（§65–§66，r10 `PASS`）**：在用户授权下已在 `D:/autostack/auto-jade` 实现并合入 **PLAN-059**（`main` `16cd065`，`jade.ref-intake/1`），彻底解除 AC-04 外部前置阻塞；r1–r8 原生功能缺口及 r9 复审发现的 4 `MAJOR` + 7 `MINOR`（含真实深色模式壳层修复、批注操作行防裁切换行、首轮批量 undo schema 与提交顺序、元数据来源落盘顺序、正则预算触发、多页签草稿断言等）均已修复并重新构建（`n01-delivery.json`，`inputs_sha256: f0cc88d707d0b171bfc78bf883f6093125adac749c73c17304718642d26cd00e`）。最终实测：**`gate-final-vue` 32/32 PASS（120.448s，全部 ≤7.535s）**、**`gate-final-vm`（真实桌面 AV WebView2）V-07 PASS（7.876s）**、**`perf-acceptance`（3 轮千书）`budget_pass: true`（冷载中位 0.2968s / 热查询中位 ≤0.6457s / RSS 19.0 MB）**、**`reg-notebook-api` 110/110 PASS（9.867s）**。独立只读复核 `r10` 在提交 `7f652bd3763d8b20449dc9d2267c8c3c2129a180` 上给出 **`PASS`**。历史遗留 `--server vm` 脚本在 Windows 已随运行时退役（`ace.service/vm-retired`），已在 §65.2 明确登记替代验证覆盖。

## 1. 已落地范围

| 任务 | 实现 | 主要证据（scratch 或永久 gate） |
|---|---|---|
| T-00 | 71 处 Readest 引用存在性/行号校验 `docs/plans/evidence/018/t00/readest-refs.json`；千书 fixture（书名/同句/系列 0/2/10/为空/小数）；预算与选型记录在计划 §5「T-00 冻结」 | 计划 §5/§9；`gate V-01/03` |
| T-01 | `shelves.at` 规则树 + `library-shelves.json` v1（preview/save_rule/delete_rule/set_parent 环拒绝/set_sort，exclusive）；扩展 13 排序键；`libview.build_view_cache18` 与 `book_store` 双排序、智能书架；书架头部规则行/次排序 | `test_shelves_api.py`；Vue `t01-smoke`（`docs/plans/evidence/018/t01-smoke/`）；gate V-01 |
| T-02 | `library-metadata.json` v2 parsed/override 有效值；metadata GET/save/refresh/batch-refresh；`export-original` 原件副本 sha 读回；`cover-hidden` 标量路由；view-extras meta；隐藏封面网格/列表；详情页元数据行、导出原书、隐藏/显示封面；书架「刷新元数据」按钮 | `test_metadata_api.py`、`ui_t02_detail_smoke.py`、`ui_hidden_cover_smoke.py`；`docs/plans/evidence/018/t02-*/`；gate V-02 |
| T-03 | `library_search.at` 单书 `ls1` 分段索引 `library-search/<book>/manifest|seg-*|state`；manage status/rebuild/start/step/cancel（可恢复）；`search-all` 最多 200 条/40MiB/跳过原因/UTF-8 字节区间；书架「跨书搜索」面板结果摘要与 `GsOpen` 精确跳转 + 段落标记 | `test_search_api.py`、`ui_search_flow.py`；`t03-smoke`；gate V-03 |
| T-04 | 独立 `excerpt` kind；`annotations-clear {confirm:0|1}` 计数零写入→确认只删 highlight/comment 保留 bookmark/excerpt；注释抽屉摘录按钮、类型/颜色筛选、上/下条、清除确认块 | `test_annclear_api.py`、`ui_annclear_smoke.py`；`t04-annclear-smoke`；gate V-04 |
| T-05 | `<data>/notebook-sources.json` v1 四态 `unknown|linked|deleted|direct`；observe/mark/state 路由；`FpEditStart` 改走 observe 不再由缺失反推删除；`FpCreateSubmit` 成功 mark direct；来源状态四态文案 | `test_notebook_source_api.py`；gate V-05；UI 未实机验证 |
| T-06 | `annotation_exchange.at` Readest JSON / Moon+ `.mrexpt` / ReadEra `.bak` 解析→quote 章段出现序候选→唯一匹配才交 `import_annotations_json`；歧义/无候选 `manual_required` 零写入；preview-file/import-file 文本 fallback；注释抽屉外部预览/导入按钮；`quote_ref.at` create/resolve/revoke/deep-link 错误码与重验；`cite_landing.at` `/cite/:ref` 落地再核验并跳段落；`quote_card.at` 4 布局 HTML 预览/另存读回 | `test_exchange_api.py`、`test_mrexpt_api.py`、`test_readera_api.py`、`test_quote_ref_api.py`、`test_quote_card_api.py`、`ui_exchange_smoke.py`、`ui_cite_landing_smoke.py`；gate V-06 |
| T-07 | `tests/product/verify_library_notebook.py` 永久 gate（不编译，manifest 校验）：V-01..V-07；`--profile vue` 7/7 PASS；SD-01/03/04/05 增量与 SD-02 新规范 `docs/specs/reader/library-search-index.md` | `docs/plans/evidence/018/gate-prelim-r5/summary.json`；gate-run7 表见 §3 |

## 2. 关键产物和契约增量

- 新增后端模块：`shelves.at`、`libmeta.at`、`library_search.at`、`notebook_source.at`、`annotation_exchange.at`、`quote_ref.at`、`quote_card.at`。
- 新增前端：`bookshelf` 规则行/次排序/跨书搜索/刷新元数据；`book_detail` 元数据/导出原书/隐藏封面；`reading_page` 摘录+筛选+确认清除、外部交换预览/导入；`cite_landing.at` 与 `/cite/:ref` 路由。
- 规范：`docs/specs/reader/library-search-index.md`（新 SD-02）；SD-01/03/04/05 的 READER-018 增量节（含明确未完成边界）。

## 3. 最近永久 gate 实测（gate-run7，profile vue）

命令：

```
python -B tests/product/verify_library_notebook.py --profile vue \
  --inputs D:/autostack/plan-artifacts/reader-018/build/n01-delivery.json \
  --out-dir D:/autostack/plan-artifacts/reader-018/t00/gate-run7
```

| 叶 | 行为摘要 | 结果 | 耗时 |
|---|---|---|---:|
| V-01 | 1000 书规则预览/oracle 对照、save/eval、exclusive、坏规则/组环零写、set_sort prefs、view-extras 1000 | PASS | 4.195s |
| V-02 | md frontmatter refresh、parsed/override、hidden→view-extras、batch-refresh、export-original sha | PASS | 3.596s |
| V-03 | 中断 cancel/start 续建、1000 ready、分页/字节区间、book filter、stale/removed、restore | PASS | 5.754s |
| V-04 | excerpt、clear confirm=0 零写→confirm=1 只清 highlight/comment、保留 ID | PASS | 2.265s |
| V-05 | 来源四态机转移、direct 保持、冷重启保持 | PASS | 1.997s |
| V-06 | Readest/Moon+/ReadEra preview/import、歧义零写、quote-ref、quote-card preview/save/sha | PASS | 4.720s |
| V-07 | 3 书缩库 Vue：1200×800 / 375×812 无横向溢出+截图、阅读页正文 | PASS | 4.350s |

- 总计 **26.877s**，7/7 PASS，全部 ≤10s（新叶规则）。
- 证据 summary：`docs/plans/evidence/018/gate-prelim-r5/summary.json`；V-07 截图见 `gate-prelim-r2/`。
- 早前自测/冒烟（scratch、非统一永久批）：`t00`..`t06` 各 smoke、`test_*_api.py` 全部 PASS；它们不计作 AC-06 独立复演。

## 4. 未完成与风险（不得忽略）

- T-07 未完成：`--profile vm` **尚未驱动真实 AV**（脚本当前仅记录 profile；V-07 UI 叶仍是 Chromium），V-07 缺 IME、规则编辑器交互、暗色、重开错误、抽屉焦点；V-01 尚无独立 oracle 的完整排序全序矩阵。
- T-06：quote card 仅 HTML，缺 PNG 像素渲染、字体加载、模板变量白名单、可切换预览 UI；二维码位图、`autoreader://` 系统协议注册与真正授权模型未做；人工选择歧义候选的 UI 未做。
- T-04：选区范围调整（替代记录核验后撤旧）、动作重排、颜色不透明度/复制保换行、上/下条实点回访未完成。
- T-05：多页签/在途保存与修订冲突冲突 UI、Notes 主窗改文、Jade 显式引用交接/撤销授权（缺外部能力时应按计划 §10 登记最小前置，**不得伪称成功**）。
- T-02：在线元数据查找、逐字段来源预览、设置搜索定位、外部书目链接、离线坏图写失败反例未完成。
- T-03：正则/近似等高级检索、搜索面板分页、逐书 skipped 渲染未完成。
- AC-01～AC-05 尚未逐条闭合；AC-06 独立复审尚未进行；AC-07 合并/归档未进行。**不能据此声称 goal 完成。**

## 5. 2026-12-25 后续进展与 Jade 前置核查

- 本报告 §4 所述“多页签/冲突未验证”已被后续 scratch live Notes 冒烟部分补充（证据 `docs/plans/evidence/018/t05-nbtabs-smoke/`）：两页签打开/切换与未提交稿恢复；外部 revision 冲突出现 `Conflict` 并保留本地草稿；`Rebase`→`Submit` 后 server body=冲突草稿 revision 4；经 note/update 模拟主窗口改文后切走再切回显示新正文。该证据仍为 scratch、不入永久 gate。
- **Jade 前置核查（2026-12-25）**：检查 `D:/autostack/auto-jade` 当前检出，后端 `src/back/api.at` 只有本地 Wiki API（ws_root/tree/read_wiki/read_source/write_wiki/search_wiki/create_page/daily_note 等），模块只有 api/drafts/lifecycle/util/wsys；未发现“接收授权 Notes 引用、最小出处、幂等 receipt、撤销”的公共入口或授权 scope。按计划 §10：AC-04 的 Jade 腿未闭合，V-05 的 Jade 接收/拒绝/冷回访不得计为通过，不用本地导出或 create_page/write_wiki 伪装交接。已登记最小前置：Jade 公共接入层（认证 scope 的 receive-reference 端点、receipt、撤销、稳定引用解析、示例与授权凭据），补齐后另行实现与验证。

## 6. 第 26 轮修订（独立 gap audit 后）

- 独立只读 gap audit 的结论：现有 gate 7/7 只说明所写断言通过，AC-01～AC-05 均尚未被完整证据支撑，AC-04 因 Jade 缺前置受阻。审计指出 `shelves.at` 仅保存 exclusive 标记、`eval_rule` 忽略 kind/priority（真实功能缺口）。
- 已修 `src/back/shelves.at:shelves_get_json`：exclusive 规则按 priority DESC、created_at ASC、shelf_id ASC 逐书分配，先命中者拥有该书，后续 exclusive 只看到剩余（其余为 0）；常规 rule 仍可重叠。开发 API 检查（scratch `test_exclusive_api.py`）：同规则 total=334；A(9)=334、B(1)=0、常规 C=334；新增 priority 20 的 D 后 D=334、A/B=0、C=334，exclusive 集合互不相交且并集=334。
- gate 增 **V-01b** 叶（`tests/product/verify_library_notebook.py`）：1000 书、同规则两个 exclusive 9 与 20 + 常规规则；断言高优先=total、低优先=0、常规=total、exclusive union 无重叠。gate-run11（profile vue）**8/8 PASS**：V-01 4.339s、V-01b 5.027s、V-02 3.935s、V-03 5.831s、V-04 2.226s、V-05 1.911s、V-06 4.750s、V-07 4.358s，总 32.377s；summary 在 `docs/plans/evidence/018/gate-prelim-r8/`。
- 已修 V-07 checked 标签错误（原 `vue-shelves-1000` 实际是 3 书缩库）→ `vue-shelves-shrunk-3`；V-07 截图仍仅固化的 r2 目录有，r5/r7/r8 的 summary 不冒充有截图。本报告 §3 的 gate-run7 数字保留为历史，**最新为 gate-run11**。
- 审计仍列出的未闭合项保持有效：V-01 无独立全序 oracle/批量状态/删除恢复/冷重启；V-02 metadata 仅 happy path 且无最终构建像素/负例；V-03 API-only 无 Notes 授权与点击；V-04 无范围替代等；V-05 永久 gate 仅 synthetic note ID，真实 Notes smoke 是 scratch；V-06 无重放/错书/截断/手动选择/位图；vm 真 AV 未做。不得以 gate 通过替代 AC 结论。

## 7. 第 27 轮修订：V-02 负例/不变量补强

- V-02 增补：batch-refresh apply 后 b1 的 override `人工丛书`/cover_hidden 保留、parsed 仍星河；`export-original` 的 sha 等于 `managed_path` 源文件 sha（原件未被导出修改）；不存在书 refresh 返回 ok:false、metadata bytes 不变；把 metadata 写坏为 `{not-json` 后 GET/save 都拒绝且 bytes 保持，复原后 GET 正常。
- 最新 gate-run12（profile vue）**8/8 PASS**：V-01 4.475s、V-01b 4.702s、V-02 3.999s、V-03 5.616s、V-04 2.258s、V-05 1.946s、V-06 4.730s、V-07 4.390s，总 32.116s；summary `docs/plans/evidence/018/gate-prelim-r9/`。§6 的审计未尽项仍全部保留；本节不改变“gate 通过 ≠ AC 通过”。

## 8. 第 28 轮修订：exchange 重放幂等

- 修复 gap audit 的“导入可重放”缺口：`exchange_import_json` 原每次 `str.uuid()`，重导同文件会加重复标注；现用 `ax_import_id(book_id,e)="xch-"+ac_sha256(book_id|ext_type|ext_id)`（Readest export id / Moon+ entry id / ReadEra note_uri），重导同格式同 ID。开发检查：首次 added=2；同 payload 再 import(skip) `dups:2,added:0` 且 annotations 仍 2 条同 ID；import(replace) 仍 2 条同 ID；Moon+/ReadEra 回归 PASS。
- gate V-06 加入同 payload 重导后条数/ID 稳定断言。最新 gate-run13（profile vue）**8/8 PASS**：V-01 4.458s、V-01b 4.666s、V-02 3.941s、V-03 5.786s、V-04 2.201s、V-05 1.935s、V-06 5.988s、V-07 4.358s，总 33.333s；summary `docs/plans/evidence/018/gate-prelim-r10/`。
- 仍未测：同 ID 内容变更时 replace 的冲突路径、错书、截断容器、人工选候选、位图/二维码。§6 的其它审计未尽项保持不变，不能以 8/8 gate 通过替代 AC。

## 9. 第 29 轮修订：exchange 错书拒绝

- 三个交换解析器携带 source_title（Readest book.title / Moon+ block line1 / ReadEra data.user_title）；preview 与 import 对非空 source_title 与目标书 title 做大小写无关比较，不等返回 ok:false + `wrong book: payload source title does not match book`，零写入。
- `test_exchange_api.py` 增 wrong-book preview/import（payload book.title=Other Book）断言；Moon+/ReadEra 回归通过。gate V-06 增此两断言。最新 gate-run14 8/8 PASS：V-01 4.167s、V-01b 4.524s、V-02 3.818s、V-03 5.559s、V-04 2.019s、V-05 1.806s、V-06 6.076s、V-07 4.087s，总 32.056s；summary `docs/plans/evidence/018/gate-prelim-r11/`。
- 仍未测：截断容器、同 ID 内容变化 replace、人工选候选 UI、位图/QR；source_title 为空时不做错书检查。§6 其余审计未尽项不改，不把 gate 通过当 AC 通过。

## 10. 第 30 轮修订：冲突 replace 与截断容器

- gate V-06 补：同 deterministic ID 但 note 改动 → skip 返回 ok:true+1 conflict 且 server 保持原 comment；replace 返回 replaced=1、2 条不变、comment=已改。写 20B 截断 `.bak` → preview-file/import-file 均 ok:false，annotation IDs 前后一致、截断文件 sha 不变。
- 最新 gate-run15（profile vue）8/8 PASS：V-01 4.585s、V-01b 3.994s、V-02 3.119s、V-03 4.362s、V-04 1.512s、V-05 1.098s、V-06 5.389s、V-07 3.639s，总 27.698s；summary `docs/plans/evidence/018/gate-prelim-r12/`。
- 仍缺：歧义候选人工选择 UI、PNG/二维码位图、ReadEra 字段完整语义；§6 其余审计未尽项仍保留，不以 8/8 宣称 AC。

## 11. 第 31 轮修订：引文卡 UI 与 V-06 拆分

- 注释抽屉动作行新增「卡·经典 / 卡·居中 / 卡·封面 / 卡·册页」→ `.QcSave` 调 quote-card/save，ann_note 显示保存路径。Vue 冒烟（3 书缩库 md 页，annotation excerpt/card node）：点经典→文件存在含 original/card node/data-layout="classic"；点居中→另一文件含 data-layout="centered"；pageerrors[]；证据 `docs/plans/evidence/018/t06-quote-card-ui-smoke/`。
- gate-run16 后 V-06 到 8.755s 临近 10s；已拆分 V-06（交换预览/import/重导/错书/冲突replace/截断）与 V-06b（quote-ref + quote-card），两叶均把 fixture shrink 为 1 书。最新 gate-run18（profile vue）**9/9 PASS**：V-01 4.796s、V-01b 5.392s、V-02 4.175s、V-03 6.709s、V-04 2.489s、V-05 2.148s、V-06 1.853s、V-06b 1.818s、V-07 5.160s，总 34.540s；summary `docs/plans/evidence/018/gate-prelim-r14/`。
- 仍未做：真实预览渲染/切布局（按钮仅保存）、PNG 位图、二维码位图、人工选候选 UI；§6 审计其余项（AC 未全证据化/全序 oracle/范围替代等）保持有效。gate 通过不宣称 AC-06 通过。

## 12. 第 32 轮修订：gate V-05b 接入真实 Notes 服务

- 新 leaf V-05b：gate 启动预编译 notes-service.exe（NOTES_TEST_MODE=1、隔离 NOTES_DATA_DIR、policy cred scope 仅 `book:<bid>`），确认 health notes.fpack/1；通过 Backend 的 NOTES_DAEMON/NOTES_FP_CRED：bid capture 成功得 nid/rev1，bid2 capture `permission_denied`；list 见 nid/body；update expected_revision=1 后 get body=revised；bid2 list 拒/空；Backend 冷重启后同一 nid/revised body 仍读到。
- gate-run19（profile vue）**10/10 PASS**：V-01 5.222s、V-01b 5.253s、V-02 4.219s、V-03 6.353s、V-04 2.626s、V-05 2.069s、V-05b 2.943s、V-06 1.926s、V-06b 1.887s、V-07 4.863s，总 37.361s；summary `docs/plans/evidence/018/gate-prelim-r15/`。
- 补了“永久 gate 只有 synthetic note id”的缺口；真 Notes 的 UI 多页签/冲突仍是 scratch（t05-nbtabs-smoke）。Jade 前置仍阻塞，AC-04 未闭合；§6 审计其它未尽项保持不变。

## 13. 第 33 轮修订：V-03b Vue 跨书搜索点击回访 gate

- V-03b（3 本 md 缩库）：API 建索引 search-all total=3 → Vue 书架跨书搜索面板，摘要「命中 3 处」→ 点 API 第一结果标题《…》→ URL 含 /chapter/，等待「已跳转：第 1 章 …」，`.para-marked`≥1，sessionStorage jump 槽清空，pageerrors[]。修：第一结果原为 txt 书致阅读页停在“正在打开…”→ 3 本全选 md，点击按 API 标题匹配，等待 15s。
- gate-run20（profile vue）**11/11 PASS**：V-01 4.613s、V-01b 5.628s、V-02 4.176s、V-03 5.840s、V-03b 4.763s、V-04 2.323s、V-05 1.981s、V-05b 2.807s、V-06 1.953s、V-06b 1.840s、V-07 4.267s，总 40.191s；summary 与 v03b 截图 `docs/plans/evidence/018/gate-prelim-r16/`。
- 仍未做：Notes 授权检索在 gate 内没有（Notes UI 为 scratch）、V-03 stale/removed 不经 UI 点击、scanned/旧修订等；不宣称 AC-02 闭合。

## 14. 第 34 轮修订：人工选候选导入 API

- `annotation_exchange.at` 增 `exchange_import_core_json` + `exchange_import_manual_json` 与 `POST /api/library/annotation-exchange/import-manual {book_id,payload,on_conflict,choices_json}`；choices_json=[{index,chapter_number,para_idx,occurrence}]，仅当选择确在 preview 候选列表才接受；普通 import 仍以空 choices 保持原 API。
- scratch test_exchange_api：歧义 preview/import（零写仍 2 条）→ 选 candidates[0] 后 import-manual ok:true added=1 → annotations 3 条含 quote='a'；其它 replay/错书/冲突/截断回归 PASS。gate V-06 增加 manual-choice 成功断言。
- gate-run21（profile vue）**11/11 PASS**：V-01 4.250s、V-01b 4.656s、V-02 3.912s、V-03 5.736s、V-03b 6.753s、V-04 2.249s、V-05 1.982s、V-05b 3.340s、V-06 1.847s、V-06b 1.654s、V-07 4.530s，总 40.909s；summary `docs/plans/evidence/018/gate-prelim-r17/`。
- 仍缺：人工选候选 UI、错误 choice 拒绝/多候选端到端 UI；§6 其余审计项不改变；不宣称 AC-05 通过。

## 15. 第 35 轮修订：人工选候选 UI 闭环

- 新 route `import-manual-file {book_id,path,on_conflict,choices_json}`；reading_page 增 `ex_manual List`：DoExchangePreview 对非 matched 条目把前 8 个 candidates 展示为按钮（选第 N 条 · 章/段/序 · 标题），点击 `.DoExchangeManual` 构造 choices_json 调 import-manual-file，成功显示“人工匹配导入完成：已导入 N 条…”并重载 anns。
- Vue 冒烟：歧义 payload('a') preview 显示歧义 1 与 3 个候选按钮 → 点第一候选 → 完成已导入 1 条 → API annotations ('highlight','a','manual amb')；pageerrors[]；证据 `docs/plans/evidence/018/t06-exchange-manual-ui-smoke/`。
- gate-run22（profile vue）11/11 PASS：V-01 4.254s、V-01b 4.767s、V-02 3.924s、V-03 5.768s、V-03b 4.320s、V-04 2.234s、V-05 1.893s、V-05b 3.348s、V-06 1.826s、V-06b 1.608s、V-07 4.028s，总 37.970s；summary `docs/plans/evidence/018/gate-prelim-r18/`。
- 仍缺：多歧义条目的累计选择/UI（当前一个按钮只提交单个 choice，若仍 manual_required 会提示但选择上下文清空）、PNG/二维码。§6 审计其余项继续保持；不宣称 AC-05 通过。

## 16. 第 36 轮修订：V-04 锚不可变/替代记录断言

- V-04：对已有 excerpt ID 调 annotations-styled op=update 并伪传 para_idx=1/quote=original → 记录 quote 仍原 q0、para_idx 仍 0；新建 highlight 于 para1/original 得不同 annotation_id，旧 excerpt 锚同时仍有效；以 no-such-quote-xyz 建新 highlight 被拒且 annotations ID 列表前后不变（坏范围零写）。
- gate-run23（profile vue）11/11 PASS：V-01 4.575s、V-01b 5.164s、V-02 4.051s、V-03 5.522s、V-03b 5.637s、V-04 2.543s、V-05 1.894s、V-05b 2.710s、V-06 1.693s、V-06b 1.597s、V-07 4.290s，总 39.676s；summary `docs/plans/evidence/018/gate-prelim-r19/`。
- 仍缺：真实选区拖动/范围编辑器 UI、动作顺序、颜色不透明度、复制保换行、上下条实点回访；本轮为 API 级替代记录契约证据，不宣称 AC-03 闭合。

## 17. 第 37 轮修订：上一条/下一条实点回访

- scratch Vue smoke（md 书 2 annotations：para0 excerpt、para1 highlight）：打开注释抽屉点「下一条」→ `已跳转：第 1 章 ¶0`；重开抽屉再点「下一条」→ `¶1`；重开点「上一条」→ `¶0`；pageerrors[]。截图/summary `docs/plans/evidence/018/t04-prevnext-smoke/`。
- 仍未并入永久 gate；真实选区拖改/范围编辑器、动作排序、颜色不透明度、复制保换行仍缺。此前 gate-run23 结果未变。

## 18. 第 38 轮修订：V-04b 上下条实点回访进入永久 gate

- V-04b（3 本缩库）：API 建 para0 excerpt 与 para1 highlight → Vue 注释抽屉「下一条」→ `已跳转：第 1 章 ¶0`；重开抽屉「下一条」→ `¶1`；重开「上一条」→ `¶0`；pageerrors[]。
- gate-run24（profile vue）**12/12 PASS**：V-01 4.256s、V-01b 5.115s、V-02 3.955s、V-03 5.797s、V-03b 4.693s、V-04 2.706s、V-04b 4.546s、V-05 1.895s、V-05b 2.736s、V-06 1.753s、V-06b 1.584s、V-07 4.255s，总 43.291s；summary `docs/plans/evidence/018/gate-prelim-r20/`。
- 仍缺：真实鼠标选区拖改/范围编辑器 UI、动作排序、颜色不透明度、复制保换行；AC-03 未闭合，其余审计项不变。

## 19. 第 39～40 轮：独立 r1 正式复审 needs_fix 与首轮修复

- 独立 reviewer-018-r1 对 `bfbba2ef8ba316fcc7c13f6fc22d1b17e6840ba8` 给出 final verdict **needs_fix**（AC-01～05 均 FAIL/partial；Jade 前置阻塞；详见 `docs/reviews/reader-018-r1.md`）。重跑已提交 gate：12/12 PASS 44.011s。
- 首轮修复（`49bb367`）：删除 V-06b duplicate/dead return + 虚假 checked 标签；V-05b 现在真重启 Notes 服务（terminate→重开同 NOTES_DATA_DIR/新端口→health→新 Backend）并冷读同一 nid revised body 成功。gate-run25（profile vue）12/12 PASS：V-01 4.537s、V-01b 4.774s、V-02 4.012s、V-03 5.798s、V-03b 5.391s、V-04 2.687s、V-04b 4.325s、V-05 1.771s、V-05b 3.202s、V-06 1.773s、V-06b 1.614s、V-07 4.102s，总 43.986s；summary `docs/plans/evidence/018/gate-prelim-r21/`。
- r1 其余 findings 未修：Jade、授权 Notes 搜索、range-edit 工作流、同名书/错书加强、PNG/QR、在线元数据、全序 oracle/撤销、高级搜索、vm AV、多歧义 UI 累积。当前仍需再次修订/复审。

## 20. 第 41 轮修订：V-05b 授权 Notes 检索 + V-01b 计时

- V-05b 真 Notes 服务上增 `/api/fp/note/search`：query `gate live` 空 book_ids → ok:true total≥1 且 items 含 nid；无命中 query → ok:true total=0；book_ids_json=[bid2]（未授权）→ ok:false 或 total=0 零泄露。这回应 r1 finding #2 的部分证据（授权 Notes 搜索经真服务）。
- V-01b 把 fixture 先筛为 80 书（40 reading），再验 exclusive 分配；计时抖动仍大（上轮 1.705s，本轮 9.169s 仍 PASS）。
- gate-run28（profile vue）12/12 PASS：V-01 5.334s、V-01b 9.169s、V-02 5.805s、V-03 7.200s、V-03b 4.372s、V-04 2.647s、V-04b 4.623s、V-05 2.365s、V-05b 3.994s、V-06 2.080s、V-06b 1.854s、V-07 4.313s，总 53.756s；summary `docs/plans/evidence/018/gate-prelim-r22/`。
- 仍缺：主 `search_all_json` 仅原文索引，Notes UI 搜索仍 scratch；r1 其余 findings 保持未修，不宣称 AC-02 闭合。

## 21. 第 42 轮修订：错书保护加强（空标题/作者）

- 三格式 payload 结果增 `source_author`（Readest book.author；ReadEra user_authors→doc_authors；Moon+ 无作者留空）。preview/import：source_title 空 → `wrong book: payload source title missing`；标题不等 → wrong book；非空 author 与 rec.author 不等 → `wrong book: payload source author does not match book`。Readest/Moon+/ReadEra 原样例仍通过。
- test_exchange_api 增空标题 preview 失败、Wrong Author preview 失败；gate V-06 同。gate-run29（profile vue）12/12 PASS：V-01 4.814s、V-01b 1.799s、V-02 3.975s、V-03 6.174s、V-03b 6.896s、V-04 2.713s、V-04b 5.722s、V-05 2.070s、V-05b 4.375s、V-06 1.813s、V-06b 1.784s、V-07 4.672s，总 46.807s；summary `docs/plans/evidence/018/gate-prelim-r23/`。
- 残留：同 title 同 author 的两本书在 payload 无 unique ID 时仍无法区分（错书保护非无条件），需另设 unique provenance；其余 r1 findings 未修。

## 22. 第 43 轮修订：多歧义条目累计选择 UI

- reading_page 增 `ex_choices str`：DoExchangePreview 清空；DoExchangeManual 每次追加候选 {index,chapter_number,para_idx,occurrence}，以 `[`+ex_choices+`]` 调 import-manual-file；若仍 manual_required 显示「仍需人工匹配」且候选按钮保留；成功时清空 ex_choices/ex_manual 并 reload。
- Vue 冒烟：2 条歧义 `a` entries → preview 歧义 2 → 点第一条候选 → 仍需人工匹配且候选按钮仍在 → 点第二条候选 → 「人工匹配导入完成：已导入 2 条」→ API annotations 两条 ('highlight','a','amb one'/'amb two')，pageerrors[]；证据 `docs/plans/evidence/018/t06-exchange-multi-ui-smoke/`。
- gate-run30（profile vue）12/12 PASS：V-01 4.396s、V-01b 1.710s、V-02 4.117s、V-03 6.380s、V-03b 4.656s、V-04 2.694s、V-04b 4.528s、V-05 2.521s、V-05b 4.082s、V-06 1.934s、V-06b 1.719s、V-07 4.345s，总 43.082s；summary `docs/plans/evidence/018/gate-prelim-r24/`。
- r1 其余 findings（Jade、PNG/QR、高级搜索、在线元数据、全序 oracle、vm AV 等）仍开放；不宣称 AC-05 闭合。

## 23. 第 44 轮修订：V-01c 有序 oracle（title asc）

- 新 V-01c：前 20 书缩库；set_sort title/none/asc=true；Vue 书架 `共 20 本`；读 DOM 中卡片 id 顺序（仅保留 oracle id）与 `workspace_fixture.expected(selected, sort='title', asc=True)` 全序相等。
- gate-run31（profile vue）**13/13 PASS**：V-01 4.002s、V-01b 1.596s、V-01c 2.660s、V-02 4.075s、V-03 5.620s、V-03b 4.068s、V-04 2.581s、V-04b 4.494s、V-05 1.948s、V-05b 3.302s、V-06 1.794s、V-06b 1.551s、V-07 4.926s，总 42.617s；summary `docs/plans/evidence/018/gate-prelim-r25/`。
- 只覆盖 title asc；其他排序键/方向、批量 lifecycle、撤销、冷重启测时仍未覆盖；AC-01 未闭合。

## 24. 第 45 轮修订：V-01d 多排序键有序 oracle

- V-01d（20 书缩库）：逐场景 set_sort → 强制 about:blank→重开书架（同 URL 的 page.goto 不会重新载入 store，最初导致旧排序伪装通过）→ 读 DOM id 顺序与 workspace_fixture.expected 比较：imported asc、recent asc、title desc 三场景全序相等。
- gate-run32（profile vue）**14/14 PASS**：V-01 4.143s、V-01b 1.604s、V-01c 2.918s、V-01d 4.071s、V-02 4.044s、V-03 7.163s、V-03b 4.149s、V-04 2.835s、V-04b 4.798s、V-05 2.908s、V-05b 3.370s、V-06 3.094s、V-06b 1.912s、V-07 4.555s，总 51.564s；summary `docs/plans/evidence/018/gate-prelim-r26/`。
- 已覆盖 title asc/imported asc/recent asc/title desc；其余排序键、批量 lifecycle、撤销、冷测时仍缺；AC-01 未闭合。

## 25. 第 46 轮修订：V-05b 真 Notes stale-revision 冲突与统一批占用失败记录

- V-05b 增 stale 修订冲突断言：update 到 rev2 后，以 expected_revision=1 调 note/update → ok:false + err_code revision_conflict；随后 note/get body 仍为 `gate live note revised`。单叶 `--case V-05b` PASS 3.605s（**更正（r2）**：try5 summary 生成早于 checked 标签更新，故该 summary 的 checked 列表未列 stale-conflict label；实际断言已执行并通过。含该 label 的可信证据为后续 gate-run34/36 r27/r28 与 reviewer r2 replay）。
- 统一 gate-run33 失败（证据保留 `docs/plans/evidence/018/gate-run33-failed-occupancy/summary.json`）：V-01d elapsed 12.532s（>10s，断言未失败），其余叶 PASS。运行时发现外部 6-7 个 rustc/cargo 作业（auto-ui-tools build、ace-a2x-ts/ace-av-core test 等）；连续 4 次 ≤55s 占用等待仍 busy，按 test-discipline 未擅自停止他人的作业，也不将此次 union 当通过；全量重跑 pending。此次属于环境占用/计时待办，不是断言回归。

## 26. 第 47 轮修订：占用清空后 gate-run34 重跑通过

- 外部 rustc/cargo 占用经多次 ≤60s 有界等待后清空（最后一次等待 31.3s 后 remaining=0）；随即重跑统一 gate → **gate-run34 14/14 PASS**：V-01 5.862s、V-01b 1.660s、V-01c 5.110s、V-01d 3.605s、V-02 3.984s、V-03 5.751s、V-03b 4.501s、V-04 3.342s、V-04b 4.723s、V-05 2.472s、V-05b 4.690s、V-06 1.790s、V-06b 1.659s、V-07 4.548s，总 53.697s；summary `docs/plans/evidence/018/gate-prelim-r27/`。
- 该 run 覆盖 V-05b 新增 stale revision_conflict 断言；gate-run33 的超时失败记录保留在 `docs/plans/evidence/018/gate-run33-failed-occupancy/`。此前的 gate-run32 是上一完整 pass；r1 findings 仍未修完，Review 仍 needs_fix。

## 27. 第 48 轮修订：V-01d 五场景与 gate-run36（两次占用超时后重跑通过）

- V-01d 场景扩为 imported asc、recent asc、title desc、imported desc、recent desc；单叶 PASS 6.271s。
- gate-run35 出现计时型失败：V-01c 10.666s、V-01d 23.846s（均 elapsed>10，断言未失败）；失败 summary 保留 `docs/plans/evidence/018/gate-run35-failed-occupancy/`。占用回落 0 后立即重跑 **gate-run36 14/14 PASS**：V-01 4.420s、V-01b 1.602s、V-01c 2.727s、V-01d 5.303s、V-02 3.972s、V-03 6.442s、V-03b 4.323s、V-04 2.877s、V-04b 6.172s、V-05 2.285s、V-05b 3.556s、V-06 1.780s、V-06b 1.786s、V-07 4.842s，总 52.087s；summary `docs/plans/evidence/018/gate-prelim-r28/`。
- 共享机器占用已两次导致计时失败；最终复审前仍需降负载敏感度。r1 findings 其他项未修，Review 仍 needs_fix。

## 28. 第 49 轮：独立 r2 focused re-review（修复验证，final 仍 needs_fix）

- reviewer-018-r2（独立只读、冻结 reviewed_commit `30f4be6…`）只复核 r1 修复项 A–F；未改文件/未提交。他观察 rustc/cargo 占用=0 后重跑 gate：**14/14 PASS，47.827s，最大 case 6.035s**（`docs/plans/evidence/018/review-r2/summary.json`），与 r28 标签一致。结论：**A–F 修复多数已验证，但 final r2 仍 `needs_fix`**（r1 其余 finding 未修）。
- 分项：A V-06b 死代码/标签 **CLOSED**；B 真 Notes 重启+授权搜索+stale conflict 断言 VALIDATED，但 r1 #2 仍 partial（API-only，无 Notes UI click/revoked）；C 空标题/作者校验 PARTIAL（仅 Readest preview 负例；同 title 同/空 author 可绕过；Moon+ author 恒空）; D 多歧义累计/原子流程 VALIDATED，r1 #11 literal partial（仍 scratch 非 gate；on_conflict 固定 skip；同 index 重复点击 last-wins 无提示）；E V-01d 五场景 VALIDATED，r1 #7 partial（仅 primary secondary none，10 键/批量/撤销/测时未覆盖）；F gate-run36 VERIFIED（47.827s replay，run33/35 timing-only 保留）。
- 报告 Top block 的轮次/节号已修正（第49轮、§19–§27、r2）；§25 单叶 summary 标签 overclaim 已更正指向 r28/review-r2。r2 文档：`docs/reviews/reader-018-r2.md`。
- 下一步建议：先解决 Jade 前置/范围决策（外部 API 或新 revision）；可行动实现优先 range-edit workflow、unique provenance、深链/元数据/高级搜索/vm AV/其余排序和批量。

## 29. 第 54 轮修订：T-04 range-edit 替代工作流（partial）

- reading_page 增 `ann_orig_quote`/`ann_orig_occ`、编辑态按钮「另存新范围（替代旧锚）」与 `.AnnReplaceRange`：校验 occ/quote（范围未变则提示用保存注释）→ 用当前 .ann_ch/.ann_pi 与新 quote/occ 创建新记录 → 回读 GET 核验 new id+quote+occurrence → 成功后才 delete 旧 `.ann_edit_id` 并重载。无效 quote 失败路径显示「新范围保存被拒，旧锚保留：quote not found in paragraph (occurrence)」，API 仍 1 条且 old id/quote 原样；合法新 quote 后 1 条为新 id，旧 id 不在列表，comment/occ 保留；pageerrors[]；证据 `docs/plans/evidence/018/t04-range-replace-smoke/`（scratch）。
- 此前两轮因他人 rustc/cargo 占用挂起 rebuild；占用清零后首次 light rebuild 的页面报 `source.syntax: unexpected token in an on handler assignment <field> = <expr>`：定位为 handler 内 `try { let de = ...; dok = ... } catch` 分号复合语句（属前端源码语法限制）→ 改多行并修 PowerShell 引号拼接 → 第二次 rebuild 成功，smoke PASS。
- gate-run37（profile vue）**14/14 PASS**：V-01 4.229s、V-01b 1.352s、V-01c 2.579s、V-01d 4.498s、V-02 3.910s、V-03 5.840s、V-03b 4.130s、V-04 2.717s、V-04b 4.501s、V-05 1.861s、V-05b 3.944s、V-06 1.731s、V-06b 1.581s、V-07 4.244s，总 47.117s；summary `docs/plans/evidence/018/gate-prelim-r29/`。
- 仍 partial：只支持同章同段 quote/occurrence 调整（无章/段移动 UI、无鼠标选区拖拽），仍 scratch 非永久 gate；r1 #3/AC-03 未闭合。

## 30. 第 55 轮修订：V-04c range-edit 替代工作流进永久 gate

- 新 V-04c（3 本 md 缩库）：API 建 old highlight（quote `Fixture book 0001.`）→ Vue 注释抽屉「编辑」→ 摘录改 `no-such-quote-xyz` 点「另存新范围（替代旧锚）」→ 断言「旧锚保留」且 API 仍 1 条 old_id/quote 原样；改回合法 `Fixture book 0001` 再点替代 → 断言「已另存新范围」、仍 1 条但 new id ≠ old_id、quote 更新、comment/occ 保持、old id 撤下；pageerrors[]；截图 `docs/plans/evidence/018/gate-prelim-r30/v04c-range-replaced.png`。
- gate-run38（profile vue）**15/15 PASS**：V-01 4.039s、V-01b 1.524s、V-01c 2.651s、V-01d 5.065s、V-02 4.015s、V-03 6.035s、V-03b 4.338s、V-04 2.924s、V-04b 5.048s、V-04c 4.369s、V-05 1.984s、V-05b 3.537s、V-06 1.792s、V-06b 1.699s、V-07 4.499s，总 53.519s；summary `docs/plans/evidence/018/gate-prelim-r30/`。
- 仍 partial：仅支持同章同段 quote/occurrence 调整，无章/段移动 UI 和真实鼠标拖选；无失败后自动清理未核验 new/多步取消确认。r1 #3 / AC-03 未闭合，其余 r1 findings 保持开放。

## 31. 第 56 轮修订：range-edit 支持章/段输入（V-04c 扩展，union pending）

- reading_page 增 `ann_orig_ch/ann_orig_pi`、`ann_ch_input/ann_pi_input` 与 `.AnnRangeChInput/.AnnRangePiInput`；编辑态对话框显示「替代范围：章 / 段」inputs（placeholder 章/段）。AnnReplaceRange 校验章≥1/段≥0，范围未变比较扩为 quote+occ+ch+pi，create 与 GET 回读核验都使用新 ch/pi。
- scratch Vue smoke（bundle 经 light rebuild 成功）：invalid quote 仍保留 old_id；同段合法替换产生新 id；再次编辑把段改 1/quote 改 `original` 点替代 → 产生另一 new id（异于前 new/old），API 仍 1 条，quote original/para_idx 1/chapter 1/comment/occ 保留，pageerrors[]。证据 `docs/plans/evidence/018/t04-range-replace-smoke/`。
- V-04c leaf 扩展同一步骤：单叶 `--case V-04c` PASS 4.725s（`docs/plans/evidence/018/v04c-cross-para-try2/summary.json`）。但当时外部 rustc/cargo 占用 3–5，连续 5 次 ≤60s 边界等待仍 busy，**统一 gate-run39 未启动**；最新完整 gate 仍为改动前的 gate-run38。
- 仍 partial：无真实鼠标拖选；create→verify→delete 是跨 HTTP 调用非事务；r1 #3 / AC-03 未闭合。

## 32. 同轮补充：占用清零，gate-run39 通过

- 占用清零后补跑 `gate-run39`（含章/段 range-edit 扩展）：**15/15 PASS**：V-01 4.854s、V-01b 1.629s、V-01c 3.072s、V-01d 5.659s、V-02 4.096s、V-03 5.352s、V-03b 4.406s、V-04 2.189s、V-04b 4.104s、V-04c 5.019s、V-05 1.971s、V-05b 4.046s、V-06 1.903s、V-06b 1.666s、V-07 4.722s，总 54.688s；summary `docs/plans/evidence/018/gate-prelim-r31/`（含 v04c 截图）。此前 pending 已关闭。
- 仍 partial：无真实鼠标拖选、跨 HTTP 替代非事务、无多步取消确认；r1 #3 / AC-03 未闭合，其余 r1 findings 仍开放。

## 33. 第 57 轮修订：V-05c 授权 Notes UI 搜索 + next_cursor 缺字段修复

- 新 V-05c（单 md 缩库 + 真 Notes 服务、policy scoped book）：capture note quote `original` text `gate ui search note`；Vue 阅读页点「共享笔记」→ placeholder `检索全部笔记…` 填 `gate ui search` → 点「检索」。首次失败暴露真实 UI bug：pageerror `object key is absent: next_cursor`（Notes `/fp/note/search` 在 has_more=false 时省略 next_cursor，reading_page NbSearch/NbMore 的 try 仍无条件读取）。修复：仅 `if .nb_total > .nb_items.len()` 时读 `e.next_cursor`（两处）。light rebuild 后 V-05c PASS 7.413s：nb_msg `命中 1 条，已显示 1 条` → 点结果（title original）→ FP body textarea == `gate ui search note`；pageerrors[]。
- gate-run40（profile vue）**16/16 PASS**：V-01 4.303s、V-01b 1.677s、V-01c 2.676s、V-01d 6.016s、V-02 4.218s、V-03 6.888s、V-03b 5.013s、V-04 2.744s、V-04b 4.660s、V-04c 4.730s、V-05 2.047s、V-05b 3.530s、V-05c 5.283s、V-06 1.951s、V-06b 1.644s、V-07 4.479s，总 61.859s；summary `docs/plans/evidence/018/gate-prelim-r32/`。
- 仍 partial：授权 Notes UI 搜索命中/打开正文已实证，但 locator jump/权限撤销后行为、分页 NbMore 仅 code/API 层；V-05c 有调试打印行。r1 #2 未完全闭合，其余 r1 findings 仍开放。

## 34. 第 58 轮修订：V-05c 清理与 gate-run41 通过

- 删除 V-05c 调试 print 行并加 `v05c-notes-ui-search.png` 截图。占用清零后 gate-run41（profile vue）**16/16 PASS**：V-01 4.245s、V-01b 1.575s、V-01c 2.744s、V-01d 4.825s、V-02 3.913s、V-03 6.080s、V-03b 5.118s、V-04 2.751s、V-04b 4.532s、V-04c 4.584s、V-05 1.724s、V-05b 3.216s、V-05c 4.705s、V-06 1.884s、V-06b 1.521s、V-07 4.141s，总 57.558s；summary `docs/plans/evidence/018/gate-prelim-r33/`（含截图）。前次 gate-run40 证据保留。
- r1 #2 仍 partial（revoked/locator/NbMore 未覆盖）；其余 r1 findings 保持开放。

## 35. 第 59 轮修订：V-06c 多歧义累计选择 UI 进永久 gate

- 新 V-06c（1 本 md 缩库）：Readest payload 2 条歧义 `a`（comments amb one/amb two）→ Vue 注释面板外部预览断言 `歧义 2` → 点「选第 0 条」→ 断言仍「仍需人工匹配」且候选按钮保留 → 点「选第 1 条」→ 「人工匹配导入完成」→ API annotations quote='a' comments == [amb one, amb two]；pageerrors[]；截图 `docs/plans/evidence/018/gate-prelim-r34/v06c-multi-choice-import.png`。r1 #11 的 scratch-only 已解决。
- gate-run42（profile vue）**17/17 PASS**：V-01 4.072s、V-01b 1.518s、V-01c 2.559s、V-01d 4.514s、V-02 3.964s、V-03 5.851s、V-03b 4.136s、V-04 2.674s、V-04b 4.316s、V-04c 5.222s、V-05 2.264s、V-05b 4.112s、V-05c 5.441s、V-06 1.926s、V-06b 1.602s、V-06c 4.239s、V-07 4.088s，总 62.498s；summary `docs/plans/evidence/018/gate-prelim-r34/`。
- 仍残余：on_conflict 在手动 UI 固定 skip（无冲突策略选择）、重复选同 index last-wins 无提示；AC-05 未闭合，其余 r1 findings 仍开放。

## 36. 第 60 轮修订：手动匹配冲突策略切换 + V-06c replace 场景

- reading_page 增 `ex_manual_mode = "skip"`，预览且 ex_manual 非空时显示 toggle「人工冲突：跳过/覆盖」；`.SetManualMode(v)` 更新，`.DoExchangeManual` 将 import-manual-file 的 on_conflict 从硬编码 skip 改为 `.ex_manual_mode`；DoExchangePreview/success 后重置 skip。
- Smoke：首轮 2 条歧义累计选择导入 amb one/amb two 后，第二轮同 ext ids、notes 改 UPDATED 触发 conflict → 点「人工冲突：覆盖」→ 选 idx0/idx1 → API comments 均变 UPDATED（覆盖生效）；pageerrors[]；截图 `multi-choice-replace.png`。
- V-06c 永久 gate 追加同一第二 pass；gate-run44（profile vue）**17/17 PASS**：V-01 4.337s、V-01b 1.595s、V-01c 2.573s、V-01d 4.754s、V-02 3.986s、V-03 5.944s、V-03b 4.060s、V-04 2.737s、V-04b 4.592s、V-04c 4.713s、V-05 2.067s、V-05b 3.403s、V-05c 4.810s、V-06 1.941s、V-06b 1.573s、V-06c 5.115s、V-07 4.221s，总 62.421s；summary `docs/plans/evidence/018/gate-prelim-r35/`。
- 残余：重复选同 index 仍 last-wins 无提示；AC-05 未闭合，其余 r1 findings 仍开放。

## 37. 第 62 轮修订：选后移除同 index 候选按钮，防重复 last-wins

- `.DoExchangeManual` 在追加 ex_choices 后过滤 `.ex_manual`（保留 `cix != idx`）：选中条目的候选按钮消失，其他待选条目候选仍在；防止再次点击同 index 追加第二个 choice（旧行为 last-wins 无提示）。
- V-06c 增断言：预览时 `选第 0 条` 存在；第一次选择后 `仍需人工匹配` 且 `选第 1 条` 存在、`选第 0 条` 计数为 0；第二次选择成功。外部 rustc/cargo 16→8→0 有界等待后 rebuild 919.3s（重负载），smoke PASS。
- gate-run45（profile vue）**17/17 PASS**：V-01 4.269s、V-01b 1.613s、V-01c 2.653s、V-01d 5.290s、V-02 3.923s、V-03 6.130s、V-03b 4.188s、V-04 2.790s、V-04b 4.737s、V-04c 4.942s、V-05 1.938s、V-05b 4.033s、V-05c 5.044s、V-06 1.888s、V-06b 1.643s、V-06c 5.164s、V-07 4.137s，总 64.382s；summary `docs/plans/evidence/018/gate-prelim-r36/`。
- r1 #11 的重复选择/冲突策略残余已永久 gate 覆盖；AC-05 仍缺 PNG/QR/OS 深链等，未闭合；其他 r1 findings 仍开放。

## 38. 第 63 轮修订：V-01e 增加四个排序键的独立 oracle

- 新 V-01e（20 书缩库）：逐次 set_sort primary=author/size/created/format、secondary=none、asc=true → about:blank→重开书架 → DOM 卡片 id 全序与 Python oracle 比对：author natural_key(author)+book_id、size=size+book_id、created=created_at+book_id、format=lower(format)+book_id。4 场景通过。
- gate-run46（profile vue）**18/18 PASS**：V-01 4.359s、V-01b 1.687s、V-01c 2.678s、V-01d 5.279s、V-01e 4.795s、V-02 4.318s、V-03 5.572s、V-03b 4.554s、V-04 2.833s、V-04b 4.843s、V-04c 4.867s、V-05 1.788s、V-05b 3.228s、V-05c 4.750s、V-06 1.691s、V-06b 1.704s、V-06c 5.143s、V-07 4.240s，总 68.329s；summary `docs/plans/evidence/018/gate-prelim-r37/`。
- 已覆盖 title/recent/imported asc+desc、author/size/created/format asc；仍缺 updated/series/published/progress/pages/time_remaining、secondary sort、batch lifecycle/undo/delete-restore、冷热测时；AC-01 未闭合，其余 r1 findings 仍开放。

## 39. 第 64 轮修订：V-01f series/published/pages 有序 oracle（缺失置末）

- 新 V-01f（20 书缩库）：逐次 set_sort primary=series/published/pages、secondary=none、asc=true → about:blank→重开书架 → DOM id 全序与独立 Python oracle 比较。series：非空按 natural_key(series)+数值 series_index（空 index 置末）+book_id，缺失 series 按 book_id 置末；published：非空按 _published.lower()+book_id，缺失置末；pages：_pages>0 按数字+id，缺失置末。3 场景全序一致，pageerrors[]。
- gate-run47（profile vue）**19/19 PASS**：V-01 4.268s、V-01b 1.600s、V-01c 2.686s、V-01d 4.873s、V-01e 5.175s、V-01f 4.068s、V-02 3.939s、V-03 6.271s、V-03b 4.270s、V-04 2.706s、V-04b 4.685s、V-04c 4.928s、V-05 1.937s、V-05b 3.422s、V-05c 5.183s、V-06 2.388s、V-06b 1.725s、V-06c 5.623s、V-07 4.401s，总 74.148s；summary `docs/plans/evidence/018/gate-prelim-r38/`。
- 已覆盖 title/recent/imported asc+desc、author/size/created/format/series/published/pages asc；仍缺 updated/progress/time_remaining、secondary sort、batch lifecycle/撤销/删除恢复、冷热测时；AC-01 未闭合，其余 r1 findings 仍开放。

## 40. 第 65 轮修订：V-01g 补齐 updated/progress/time_remaining，13 主排序键全覆盖

- V-01g（20 书缩库，reading JSON + catalog last_opened_at）：独立 oracle 计算 updated=max(_meta_upd,created_at,last_opened_at,reading.updated_at)；progress=reading 时 chapter_number*100/chapter_count 裁剪 0..100，否则 0；time_remaining=words<=0 缺失置末，否则 prog<=0→words 或 words*(100-prog)/100。3 场景 DOM 全序一致，pageerrors[]；单叶 PASS 3.608s。
- gate-run48（profile vue）**20/20 PASS**：V-01 4.202s、V-01b 1.614s、V-01c 2.700s、V-01d 5.355s、V-01e 3.964s、V-01f 3.687s、V-01g 3.711s、V-02 3.945s、V-03 5.790s、V-03b 4.172s、V-04 2.773s、V-04b 4.799s、V-04c 5.016s、V-05 1.937s、V-05b 3.363s、V-05c 4.944s、V-06 1.845s、V-06b 1.608s、V-06c 5.078s、V-07 4.640s，总 75.143s；summary `docs/plans/evidence/018/gate-prelim-r39/`。
- **13 个 primary 排序键 asc ordered oracle 全部覆盖**（V-01c/d/e/f/g；title/recent/imported 还覆盖 desc）。仍缺 secondary sort、批量 lifecycle/undo/delete-restore、冷热服务测时；AC-01 未闭合，其余 r1 findings 仍开放。

## 41. 第 66 轮修订：V-01h secondary sort asc/desc

- 新 V-01h：10 本同名书（i=0,31,…,279，title=同名书2）→ title+author asc / title+none asc / title+author desc（asc2 同主方向）；DOM id 全序 == Python oracle（author natural_key(author)+book_id，desc 全反向）；并断言 author-asc ≠ none-asc、author-asc ≠ author-desc。3 场景通过，pageerrors[]。
- gate-run49（profile vue）**21/21 PASS**：V-01 4.326s、V-01b 1.613s、V-01c 2.651s、V-01d 4.634s、V-01e 3.976s、V-01f 3.443s、V-01g 3.562s、V-01h 3.291s、V-02 4.079s、V-03 6.204s、V-03b 4.397s、V-04 2.954s、V-04b 4.803s、V-04c 5.117s、V-05 2.033s、V-05b 3.359s、V-05c 4.984s、V-06 1.794s、V-06b 1.659s、V-06c 5.257s、V-07 4.468s，总 78.604s；summary `docs/plans/evidence/018/gate-prelim-r40/`。
- 已覆盖 13 primary asc + title/recent/imported desc + secondary author asc/desc + secondary none differs；仍缺批量 lifecycle/undo/删除恢复、冷热服务测时；AC-01 未闭合，其余 r1 findings 仍开放。

## 42. 第 67 轮修订：V-01i 与删除/恢复的 catalog 可逆性修复

- Probe 发现真实 bug：DELETE /api/library/books/:id 移除 catalog entry，restore 仅恢复书 → tags/status/groups/override 丢失。修复：catalog.at 增 `catalog_snapshot_removed_json`/`catalog_restore_removed_json`，快照到 `<data>/library-catalog-trash.json`；db.library_remove 删除前 snapshot，db.library_restore 成功后回填 entry、若已存在不重复；trash 清理。light rebuild + cargo build（sha e08bfec9…）。
- 新 V-01i：4 书，2 本 unread → bulk set_status finished → 反操作 unread 与原完整 entry 相等；DELETE 后 books/catalog 都隐藏且 trash 有 entry；POST restore 后 books 回书、catalog entry 与删除前完整相等、trash 无该 entry；Backend 冷重启仍一致。单叶 PASS 1.138s。
- gate-run50（profile vue）**22/22 PASS**：V-01 4.555s、V-01b 1.950s、V-01c 3.334s、V-01d 5.365s、V-01e 4.419s、V-01f 3.538s、V-01g 3.623s、V-01h 3.199s、V-01i 1.680s、V-02 3.771s、V-03 5.864s、V-03b 3.945s、V-04 2.500s、V-04b 4.673s、V-04c 4.703s、V-05 1.756s、V-05b 3.189s、V-05c 4.809s、V-06 1.654s、V-06b 1.598s、V-06c 5.003s、V-07 5.367s，总 80.495s；summary `docs/plans/evidence/018/gate-prelim-r41/`。
- 残余：delete 的 `cover_cleanup_old` 仍删生成封面文件（fixture cover 为空未覆盖），真实封面恢复可能丢失；全选跨页、冷热测时未覆盖；AC-01 未闭合，其余 r1 findings 仍开放。

## 43. 第 68 轮修订：V-01i 删除/恢复保留封面字节

- 修复：`catalog_entry_remove_json` 不再调用 `cover_cleanup_old`，保留 `covers/<bid>-uuid.ext`，restore 后仍能取回同一封面（孤儿封面清理待显式 purge）。
- V-01i 增：fake PNG 写入 → catalog/cover op=set → entry cover 非空、cover_source=user、磁盘字节匹配 → DELETE → restore → catalog entry 完整相等且封面文件字节仍在 → Backend 冷重启后仍一致。重建 light+cargo（binary sha 83e9cc97…），单叶 PASS 1.732s。
- gate-run51（profile vue）**22/22 PASS**：V-01 4.721s、V-01b 1.699s、V-01c 3.237s、V-01d 4.894s、V-01e 4.456s、V-01f 3.393s、V-01g 3.652s、V-01h 3.181s、V-01i 1.827s、V-02 4.473s、V-03 5.920s、V-03b 4.710s、V-04 2.748s、V-04b 4.784s、V-04c 5.257s、V-05 2.063s、V-05b 4.059s、V-05c 5.146s、V-06 1.956s、V-06b 1.840s、V-06c 5.504s、V-07 4.739s，总 84.259s；summary `docs/plans/evidence/018/gate-prelim-r42/`。
- 残余：全选跨页、冷载/热查/索引/峰值测时未覆盖；cover 孤儿无 purge；AC-01 未闭合，其余 r1 findings 仍开放。

## 44. 第 69 轮修订：V-01j 全选跨页+批量确认；StaticUI 避开 Chromium unsafe port

- V-01j：49 书缩库（2 页，每页 48）；Vue 书架 `共 49 本`、`第 1 / 2 页` →「选择」→「全选当前结果」→ `已选 49 本` →「下一页」→ `第 2 / 2 页` 且仍 `已选 49 本` →「标为在读」→ 确认提示 `确认对 49 本书执行：标为在读` →「确认操作」→ 轮询 API catalog：49 本全部 reading；pageerrors[]。单叶 PASS 3.423s。
- gate-run52 新基础设施问题：V-03b StaticUI 随机端口为 5060 → Chromium `net::ERR_UNSAFE_PORT`（2.093s ERROR，非断言）。修 `reading015_harness.StaticUI`：bind 若 port 在 CHROMIUM_RESTRICTED_PORTS 则 close 重选，最多 200 次；失败 raise。失败 summary 保留 `docs/plans/evidence/018/gate-run52-failed-unsafeport/`。
- gate-run53（profile vue）**23/23 PASS**：V-01 4.547s、V-01b 1.611s、V-01c 2.703s、V-01d 4.787s、V-01e 4.280s、V-01f 3.590s、V-01g 3.588s、V-01h 3.172s、V-01i 1.726s、V-01j 4.020s、V-02 3.940s、V-03 5.774s、V-03b 4.073s、V-04 2.583s、V-04b 4.599s、V-04c 4.724s、V-05 2.045s、V-05b 3.300s、V-05c 4.944s、V-06 1.812s、V-06b 1.564s、V-06c 5.123s、V-07 4.251s，总 82.756s；summary `docs/plans/evidence/018/gate-prelim-r43/`。
- 全选跨页结果+批量确认已 gate 验证；仍缺冷载/热查/索引/峰值测时及其他 r1 findings；AC-01 未闭合。

## 45. 第 70 轮：独立 r3 focused re-review（修复验证，final 仍 needs_fix，新失败路径 bug）

- reviewer-018-r3（独立只读，reviewed_commit `c96c6f0…`）重跑 gate → **23/23 PASS，86.580s，最大 6.074s**；证据 `docs/plans/evidence/018/review-r3/summary.json`，文档 `docs/reviews/reader-018-r3.md`。结论：r2 后修复多数验证，final 仍 `needs_fix`。
- 分项：range-edit ch/pi 正常流程 VALIDATED 但 #3 partial（只测 paragraph move；无 mouse drag；非事务）；Notes UI 搜索 + next_cursor guard VALIDATED（revoked/locator/NbMore UI 未测）；手动冲突 toggle/候选移除 VALIDATED（#11 core；skip 路径与 transport failure caveat）；sort oracles VALIDATED（13 primary asc、desc 子集、secondary author/none；partial-progress time_remaining 未测）；V-01j/StaticUI safe-port VALIDATED；gate-run53 VERIFIED。
- **New issue**：catalog 在 DELETE 后损坏时 restore：书已恢复且 removed.jsonl 记录已清，却返 `ok:false`；修好 catalog 后重试返 `no removed records`，catalog 条目仍缺失。需要生命周期失败顺序修复和 fault/retry test。
- 仍开放：Jade PREREQ（公共 API/范围修订决策）、生命周期失败顺序、#4 unique provenance、#5 PNG/QR/OS 深链、#6 在线元数据、#8 高级搜索、#9 vm/AV、#10 Notes UI conflict/multi-tab/revocation、#7 true undo/全矩阵/冷热测时。

## 46. 第 71 轮修订：修复 r3 restore 失败顺序 + V-01i fault→修复→重试

- `db.library_restore` 增 restore 前 `catalog_get_json()` 只读 precheck：若 catalog 损坏返回 ok:false，**不调用 restore_book_json**，removed 日志、trash、书状态均不变；修好 catalog 后可重试并正常回填/恢复。中途新增独立 helper 被 `auto-lang` API assembly 类型诊断拒绝（`catalog.at: type str is not part of this source profile`；重命名无效），改复用 `catalog_get_json` 后 light rebuild 成功；cargo 新 binary sha 79074838…。
- V-01i 增 fault 场景：再次 DELETE → `library-catalog.json` 写 `{broken` → restore 返回 ok:false、书仍 hidden、trash 仍有 target → 复原 goodcat → restore ok:true、书回、catalog entry==target_entry、封面字节仍一致、trash 清 target；随后冷重启仍一致。单叶 PASS 1.643s。
- gate-run54（profile vue）**23/23 PASS**：V-01 4.520s、V-01b 1.668s、V-01c 2.633s、V-01d 4.925s、V-01e 4.628s、V-01f 3.499s、V-01g 3.910s、V-01h 3.402s、V-01i 1.935s、V-01j 4.111s、V-02 4.155s、V-03 5.945s、V-03b 4.325s、V-04 2.850s、V-04b 4.704s、V-04c 4.888s、V-05 1.881s、V-05b 3.333s、V-05c 4.992s、V-06 1.904s、V-06b 1.620s、V-06c 5.142s、V-07 4.341s，总 85.311s；summary `docs/plans/evidence/018/gate-prelim-r44/`。
- r3 的失败路径场景已 gate 闭合且可重试；仍残余：snapshot 自身损坏未覆盖 fault/retry，冷载/热查/测时、Jade、unique provenance、PNG/QR/OS、在线元数据、高级搜索、vm、Notes conflict/revoke 与其它 r1 项。

## 47. 第 72 轮修订：V-01i 损坏 trash snapshot 的 precheck/fault/retry

- `db.library_restore` 在 catalog_get_json 预检后、restore_book_json 前新增 trash snapshot 只读形状检查（`"books":[` 存在、trim 结尾 `]}`, JSON parse try）。首次尝试因 AutoLang `json.parse("{broken")` 不抛异常而放过（失败 summary 保留 `docs/plans/evidence/018/v01i-trash-fault-first-try-failed/`）；强化 raw shape 检查后 rebuild（binary sha 2af83f71…）通过。
- V-01i 新增第三循环：正常 restore+冷重启后再 DELETE → 写坏 trash → restore false、书 hidden、catalog 无 target → 修好 trash → retry ok、catalog entry==target_entry、封面字节一致、trash target 清除；原 catalog invalid 故障/重试仍保留。单叶 PASS 1.667s。
- gate-run55（profile vue）**23/23 PASS**：V-01 4.221s、V-01b 1.857s、V-01c 5.025s、V-01d 5.417s、V-01e 5.073s、V-01f 3.399s、V-01g 3.562s、V-01h 3.292s、V-01i 1.860s、V-01j 3.906s、V-02 3.859s、V-03 5.598s、V-03b 4.141s、V-04 2.555s、V-04b 4.439s、V-04c 4.701s、V-05 1.806s、V-05b 3.860s、V-05c 4.999s、V-06 1.888s、V-06b 1.729s、V-06c 5.251s、V-07 4.526s，总 86.964s；summary `docs/plans/evidence/018/gate-prelim-r45/`。
- r3 的 catalog invalid、trash invalid 两个故障路径均已 gate 闭合；仍开放：冷载/热查/测时、Jade、unique provenance、PNG/QR/OS 深链、在线元数据、高级搜索、vm、Notes conflict/revoke 等；AC-01 未闭合。

## 48. 第 73 轮修订：1000 书冷/热/峰值描述性测量

- 占用=0 时测一次（`measure_v01_perf.py`，1000 书 fixture；无 SLA、非 gate 时限断言）：backend startup 0.2547s；cold books 0.0792 / warm median 0.0853s；cold/warm catalog 0.0604/0.0576s；view-extras 0.6584/0.9854s；shelves 0.0046/0.0038s；index build 4.0212s；search cold 0.5524/warm 0.5573s（total/searched_books=1000）；peak RSS 20.94MB；单次共享机器、噪声明显。
- evidence `docs/plans/evidence/018/perf-v01-r1/summary.json`；补上测量记录但**不声明预算通过**，不加入永久 gate；仍然需要稳定多轮/预算裁决定义才能作性能接受。
- r1/r2/r3 其他 findings 仍开放。

## 49. 第 74 轮修订：import 侧错书负例 + V-04c 标签纠正

- V-06 增 import 直测：空 title payload 与 Wrong Author payload 经 `/api/library/annotation-exchange/import` 同样 ok:false（错误含 title missing/author），annotations 仍为 2；确认 preview 与 import 双门一致。V-06 单叶 PASS 1.124s。
- V-04c checked label `chapter-paragraph-move-new-id-survives` 更正为 `paragraph-move-new-id-survives`（仅证明 paragraph 0→1，不夸称 chapter move）。
- gate-run56（profile vue）**23/23 PASS**：V-01 4.029s、V-01b 1.598s、V-01c 2.933s、V-01d 5.055s、V-01e 4.435s、V-01f 3.516s、V-01g 3.551s、V-01h 3.365s、V-01i 2.009s、V-01j 4.307s、V-02 4.077s、V-03 5.755s、V-03b 3.890s、V-04 2.494s、V-04b 4.496s、V-04c 4.703s、V-05 1.922s、V-05b 3.129s、V-05c 4.654s、V-06 1.855s、V-06b 1.725s、V-06c 5.073s、V-07 4.149s，总 82.720s；summary `docs/plans/evidence/018/gate-prelim-r46/`。
- 残余：错书 equal-title/same-author 仍无 unique provenance、该标签纠错不补 chapter move 测试；其它 r1 findings 未修。

## 50. 第 75 轮：独立 r4 focused re-review（修复验证，final 仍 needs_fix，新残余语义缺口）

- reviewer-018-r4（独立只读，reviewed_commit `d54470a…`；manifest 2137b5b6…，binary 2af83f71…）fresh replay **23/23 PASS，83.898s，max 5.488s**；证据 `docs/plans/evidence/018/review-r4/summary.json`，文档 `docs/reviews/reader-018-r4.md`。
- A–D 验证：catalog/trash 两种注入故障的 precheck/retry VALIDATED；V-06 import 端负例 VALIDATED；V-04c label 已纠正（不再声称 chapter move）；描述性性能证据 VALIDATED（无 SLA、非 gate）；gate-run56/清单/binary hash 一致，失败 summary 保留。
- **新残余 gap（pre-existing）**：DELETE 后若 trash 文件被删除或替换为合法空 `{"version":1,"books":[]}`，precheck 通过 → restore 返回 ok:true，书回到 `/api/library/books` 但 catalog entry 缺失，removed.jsonl 已被消耗；格式化(pretty)合法 JSON trash 被严格 raw-shape 检查拒绝。
- final 仍 `needs_fix`：Jade 前置、unique provenance、PNG/QR/OS 深链、在线元数据、高级搜索、vm/AV、Notes conflict/revoke、完整 range-edit、sort/undo/cold-warm acceptance 等未修。

## 51. 第 76 轮修订：pending removed 却无 snapshot target 的 restore 拒绝；V-01i empty/missing 场景

- `db.library_restore` precheck 扩展：解析 trash books 得 `has_target`；检查 `removed.jsonl` 是否存在 `{"book_id":"<id>","removed_at":` pending 记录；**pending && !has_target → ok:false 'removed catalog snapshot missing before restore'**，在 restore_book_json 前返回，不消耗 removed、不隐藏→恢复书、不动 catalog。trash 不存在/为空同为 has_target=false。
- V-01i 新增：DELETE 后把 trash 替换为紧凑合法空 `{"version":1,"books":[]}` → restore ok:false 含 snapshot missing、书仍 hidden、catalog 无 target；写回 goodtrash → retry ok、entry==target_entry、封面字节一致、trash 清 target。再 DELETE 后删除整个 trash 文件 → 同样拒绝 → 写回 goodtrash → retry ok。首次试跑因测试 json.dumps 带空格，被 raw shape 拒成 snapshot invalid；改用紧凑 JSON 后 PASS（测试侧）。
- light rebuild+cargo build（binary sha da2e13a6…）；V-01i 单叶 PASS 1.478s。gate-run57（profile vue）**23/23 PASS**：V-01 4.185s、V-01b 1.412s、V-01c 2.618s、V-01d 4.272s、V-01e 3.520s、V-01f 3.061s、V-01g 3.046s、V-01h 3.116s、V-01i 1.644s、V-01j 3.551s、V-02 3.804s、V-03 4.530s、V-03b 3.701s、V-04 2.257s、V-04b 4.205s、V-04c 4.507s、V-05 1.621s、V-05b 3.133s、V-05c 4.969s、V-06 1.729s、V-06b 1.446s、V-06c 4.919s、V-07 4.161s，总 75.407s；summary `docs/plans/evidence/018/gate-prelim-r47/`。
- r4 的 empty/absent snapshot 缺口已 gate 闭合；pretty-printed 合法 trash JSON 仍被 raw-shape 拒绝（internal writer compact）。其他 r1/r2/r3/r4 findings 保持开放。

## 52. 第 77 轮修订：V-05c 增真 Notes UI 冲突→Rebase→Submit

- V-05c 扩：搜索命中打开正文==`gate ui search note` 后取 note 当前 rev，API 外部更新正文为 `external edit: server truth`；等 1600ms（UI 感知外部修订）→ fill `FP body`=`CONFLICT DRAFT keep me` 触发 draft autosave → 断言页面出现 `Conflict` 与服务器正文、textarea 草稿保留 → 点 Rebase → 等 500ms → Submit → 轮询 note/get 直到 body==draft；截图 `v05c-notes-conflict-resolved.png`。首跑不等待 1600ms 未出现 Conflict（测试时序，8s 超时）；加等待后单叶 PASS 6.794s。
- gate-run58（profile vue）**23/23 PASS**：V-01 4.149s、V-01b 1.067s、V-01c 2.163s、V-01d 4.455s、V-01e 3.767s、V-01f 2.949s、V-01g 3.188s、V-01h 2.797s、V-01i 1.668s、V-01j 3.522s、V-02 3.890s、V-03 4.752s、V-03b 4.035s、V-04 2.373s、V-04b 4.219s、V-04c 4.527s、V-05 1.858s、V-05b 3.069s、V-05c 7.415s、V-06 1.577s、V-06b 1.246s、V-06c 4.688s、V-07 4.168s，总 77.542s；summary `docs/plans/evidence/018/gate-prelim-r48/`。
- r1 #10 的冲突展示/服务器正文/草稿保留/Rebase+Submit 已 gate 覆盖；仍缺 Notes UI 多页签重排/切换（scratch）、权限撤销、在途保存/迟到回执、Jade 授权引用；其他 findings 仍开放。

## 53. 第 78 轮：独立 r5 focused re-review（A partial，新 whitespace pending 绕过）

- reviewer-018-r5（独立只读，reviewed_commit `67386ec…`）fresh replay **23/23 PASS, 71.063s**（V-01i 1.463s，V-05c 6.834s）；文档 `docs/reviews/reader-018-r5.md`，证据 `docs/plans/evidence/018/review-r5/summary.json`。final 仍 needs_fix。
- A PARTIAL：新绕过为 removed-log 行是合法 JSON 但带空格/重排键时，raw pending 子串漏检 → 空 snapshot restore 仍 ok:true/catalog 缺失。B VALIDATED：V-05c 冲突是真实 stale-rev 冲突（外部 note/update 当前 rev→等1600ms→fill draft→Conflict+server body→draft保留→Rebase+Submit→note/get body=draft）；截图是 resolved Saved 无 antecedent Conflict 截图；V-05c 7.415s/6.834s 接近 10s，try6 no-wait fail scratch 12.395s 未入库。C 描述性 perf 未变/无 SLA。D manifest/binary/run58/screenshot 对应验证；"r4 gap closed" 需限定 canonical removed-log。
- r5 仍开放：Jade prerequisite、unique provenance、PNG/QR/OS、online metadata、advanced search、vm/AV、Notes multi-tab/revoke/in-flight/late receipts、range-edit transaction、sort/undo acceptance。

## 54. 第 78 轮修订：结构化 removed-log pending 检测 + V-01i whitespace/reordered 回归

- `db.library_restore` 的 pending 检测改为 `removed.jsonl` 逐行 trim → `json.parse` → `"" + e.book_id == id`（不依赖 raw 子串，接受合法 whitespace/键重排）；json parse 合法即可，语法非法由后续 restore_book fail-closed。
- V-01i fault5：DELETE 后把 removed 行 key 逆序并用 `json.dumps(... separators=(', ', ': '))` 写空格 JSON，trash 写成紧凑空；restore 必须 ok:false 'snapshot missing'、书 hidden、catalog 无 target；写回 goodtrash → retry ok、entry==target_entry/封面字节一致、trash 清 target。单叶 PASS 1.901s。
- light rebuild+cargo build（binary sha 12015cc3…）；gate-run59（profile vue）**23/23 PASS**：V-01 4.214s、V-01b 0.892s、V-01c 2.024s、V-01d 4.253s、V-01e 3.400s、V-01f 3.373s、V-01g 3.208s、V-01h 3.170s、V-01i 1.890s、V-01j 4.003s、V-02 3.752s、V-03 5.006s、V-03b 3.796s、V-04 2.481s、V-04b 4.501s、V-04c 4.626s、V-05 1.747s、V-05b 3.252s、V-05c 7.374s、V-06 1.717s、V-06b 1.563s、V-06c 4.950s、V-07 4.350s，总 79.542s；summary `docs/plans/evidence/018/gate-prelim-r49/`。
- r5 A 绕过已 gate 回归；残余 pretty-printed 合法 trash raw-shape 拒绝；V-05c 接近 10s 上限仍需关注；其它 findings 未修。

## 55. 第 79 轮修订：pretty-printed trash 接受 + gate-run60 timing-only 失败（pending）

- r5 残余修复：`library_restore` 用 `ttr.trim()` 构造 `tcomp`（去空格/换行/制表）后做 `"books":[`/`]}` 形状检查，原始 `trraw` 仍交 json.parse。合法 pretty JSON trash 现被接受。V-01i 加 DELETE→写indent=2 trash→restore ok、entry==target_entry、封面字节一致、trash清target。light rebuild+cargo build（binary sha f3ba3844…），V-01i 单叶 PASS 1.922s。
- gate-run60 失败（timing-only）：V-06c 19.398s >10s；运行时外部 rustc/cargo 3→14→4，连续 7 次 ≤60s 有界等待后仍 4 个（ace-core age_component test 等）。未在占用下重跑；失败 summary `docs/plans/evidence/018/gate-run60-failed-occupancy/`，**gate-run60 重跑 pending**。
- 当前最新完整 pass 仍是 gate-run59。其余 r1–r5 findings 未变；pretty 残余已修，V-05c 近 10s 限仍 flake 风险。

## 56. 第 80 轮修订：占用清零后 gate-run61 重跑通过

- 占用清零后补跑含 pretty-trash 修复的统一 gate：**gate-run61 23/23 PASS**：V-01 4.333s、V-01b 1.542s、V-01c 3.472s、V-01d 4.747s、V-01e 3.938s、V-01f 3.453s、V-01g 3.457s、V-01h 3.142s、V-01i 2.123s、V-01j 3.974s、V-02 3.936s、V-03 5.382s、V-03b 4.476s、V-04 2.596s、V-04b 4.422s、V-04c 4.621s、V-05 1.784s、V-05b 3.199s、V-05c 7.421s、V-06 1.985s、V-06b 1.563s、V-06c 5.082s、V-07 4.176s，总 84.824s；summary `docs/plans/evidence/018/gate-prelim-r50/`。
- gate-run60 timing-only 失败 summary 保留；本轮 gate-run61 通过关闭 pending。V-05c 7.421s 仍接近 10s，flake 风险未消；其它 r1–r5 findings 保持开放。

## 57. 第 81 轮修订：V-05b 真 Notes policy 撤销→拒绝→恢复→重新授权

- V-05b 增动态 revocation：保存 policy raw → 写 entries[] → `/api/fp/note/search` 与 note/get 必须 ok:false → 写回原 policy → 同 search 必须 ok:true 且 items 含 nid。验证 Notes 每次请求读 policy（不以缓存冒充撤销）；单叶 PASS 2.157s（含此前真服务重启/stale conflict/授权搜索）。
- gate-run62（profile vue）**23/23 PASS**：V-01 4.795s、V-01b 1.626s、V-01c 2.775s、V-01d 4.668s、V-01e 4.168s、V-01f 3.519s、V-01g 3.405s、V-01h 3.215s、V-01i 2.137s、V-01j 4.112s、V-02 4.028s、V-03 5.942s、V-03b 4.166s、V-04 2.772s、V-04b 4.779s、V-04c 4.785s、V-05 1.925s、V-05b 3.319s、V-05c 7.648s、V-06 1.882s、V-06b 1.631s、V-06c 5.078s、V-07 4.341s，总 86.716s；summary `docs/plans/evidence/018/gate-prelim-r51/`。
- r1 #2 的 revocation 现已真服务/API gate 覆盖；Notes UI 的 revoked 视图、multi-tab、in-flight/late receipt 仍未覆盖；V-05c 7.648s 接近 10s，flake 风险。其它 findings 未修。

## 58. 第 82 轮：独立 r6 focused re-review（B new issue，A/C/E validated，final 仍 needs_fix）

- reviewer-018-r6（独立只读，reviewed_commit `2fd5508…`）review doc `docs/reviews/reader-018-r6.md`，证据 `docs/plans/evidence/018/review-r6/summary.json`（probe_ab.json）。A VALIDATED：结构化 pending；reordered/spaces/CRLF 与空 trash → snapshot missing，retry 恢复；非 entry JSON 小伪阳性零副作用。C VALIDATED：policy entries[] 后 search/get/list permission_denied 无 marker，恢复 policy reauthorize；仍缺 UI revoked/multi-tab/in-flight。E 描述性 perf 未变。D 身份/证据相符但 reviewer fresh replay **21/23,142.226s**：V-01d 19.402s、V-05c 10.868s 仅 elapsed>10 失败，功能标签全完成且占用起零后有 cargo；非 fresh pass；再证 timing 脆弱。
- **B NEW ISSUE**：语法合法但 schema-incomplete `{"version":1,"books":[{"book_id":T}]}`（缺 cover 等）通过 has_target → restore_book 已先成功、catalog commit 才失败（missing cover），留下 book present/catalog 缺 target/removed.jsonl 清空/trash 不变的半状态。要求 snapshot entry 在 restore_book 前通过完整 catalog-entry schema validation。
- final 仍 needs_fix（Jade、unique provenance、PNG/QR/OS、online metadata、advanced search、vm/AV、Notes multi-tab/revoke UI/in-flight、range-edit transaction、sort/undo）。

## 59. 第 82 轮修订：V-01i schema-level valid_catalog preflight + r6 B 回归

- `db.library_restore` 导入 `valid_catalog`；catalog ok 后解析 cg 得 groups/prefs（用 `json.encode`，后端无 stringify），遍历 trash trb；对匹配 id 的 entry 构造临时 catalog `{version:1,groups,gbooks:[entry],prefs}`，调用 `valid_catalog(cand)`。仅 err=="" 才 set has_target；否则 trbad→在 restore_book 前返回 `snapshot invalid`（零副作用）。
- V-01i fault6：DELETE 后把 trash 写成 `{"version":1,"books":[{"book_id":target}]}`（syntax 合法缺 cover 等）→ restore ok:false 'snapshot invalid'；书仍 hidden、catalog 无 target、removed.jsonl 仍含 target；写回 goodtrash→retry ok、entry==target_entry/封面字节一致、trash 清 target。light gen 后一次 vite crash 3221225477 → 删除 ui 目录、仅重跑 vite 成功；cargo 初因 stringify 不存在失败→改 json.encode 后成功；binary sha d50ba160…；V-01i 单叶 PASS 2.017s。
- gate-run63（profile vue）**23/23 PASS（重负载，时间紧）**：V-01 4.279s、V-01b 1.864s、V-01c 5.224s、V-01d 7.496s、V-01e 9.197s、V-01f 4.175s、V-01g 3.973s、V-01h 4.364s、V-01i 1.972s、V-01j 4.021s、V-02 4.071s、V-03 5.432s、V-03b 6.169s、V-04 2.760s、V-04b 5.120s、V-04c 5.299s、V-05 1.965s、V-05b 3.976s、V-05c 8.306s、V-06 3.125s、V-06b 2.184s、V-06c 6.389s、V-07 4.456s，总 105.817s；summary `docs/plans/evidence/018/gate-prelim-r52/`。
- r6 B 绕过已 gate 回归；V-01e 9.197s、V-05c 8.306s 接近 10s，timing flake 风险升高；其它 r1–r6 findings 仍开放。

## 60. 第 83 轮：独立 r7 focused re-review（r6 B 最小 entry 关闭，但 R7-1 新误拒）

- reviewer-018-r7（独立只读，reviewed_commit `c6c2cf7…`；no full fresh replay，isolated temp-fixture probe，occupancy zero）review doc `docs/reviews/reader-018-r7.md`。r6 B 最小 entry 绕过已关闭：missing fields/invalid cover/tags/unknown key 在 restore_book 前拒、状态不变，retry good 成功。
- **R7-1 NEW ISSUE（false rejection）**：valid_catalog_prefs 仍限制 sort_by title|recent|imported、filter_format all|epub|txt|md|ad，而 catalog API/canonical 接受 13 个 sort_by 与 pdf；探针在 d50ba160 上 POST prefs sort_by=author→ok:true，DELETE→valid trash，restore → ok:false snapshot invalid（书 hidden、catalog 无 target、removed/trash intact）；改回 title→retry ok exact。filter_format=pdf 同样误拒；默认 prefs 正常，因此 V-01i gate 漏。需对齐 validator 或 entry-only 校验 + 高级 prefs 回归。
- B coverage PARTIAL（gate-run63 summary 23/23 105.817s 与源一致，但 “r6 B fixed” 仅指最小 entry/default prefs，过宽）；C 结构化 pending/policy revocation/perf 未变 VALIDATED。duplicate raw JSON key 被 parse+encode 归一的 minor caveat。final 仍 needs_fix。

## 61. 第 83 轮修订：R7-1 prefs enum 对齐 + V-01i advanced-prefs restore 回归

- `jsonx.valid_catalog_prefs` 的 sort_by 接受全部 13 个 extended key（与 catalog.prefs_enum_ok 一致），filter_format 增 pdf（all|epub|pdf|txt|md|ad），避免 API/持久化接受的高级 prefs 令有效 snapshot 误拒。
- V-01i 加 advanced prefs：POST /api/library/catalog/prefs sort_by=author, filter_format=pdf → GET catalog prefs 断言 → DELETE target → restore 必须 ok:true、entry==target_entry、封面字节一致、prefs 仍 author。单叶 PASS 2.623s。
- light rebuild+cargo build（binary sha 90b61537…）；gate-run64（profile vue）**23/23 PASS**：V-01 4.782s、V-01b 1.702s、V-01c 4.444s、V-01d 4.938s、V-01e 4.417s、V-01f 3.579s、V-01g 3.573s、V-01h 3.353s、V-01i 2.493s、V-01j 4.149s、V-02 3.975s、V-03 6.469s、V-03b 4.272s、V-04 2.767s、V-04b 4.668s、V-04c 4.911s、V-05 1.947s、V-05b 3.470s、V-05c 7.700s、V-06 1.853s、V-06b 1.585s、V-06c 5.085s、V-07 4.547s，总 90.679s；summary `docs/plans/evidence/018/gate-prelim-r53/`。
- R7-1 已 gate 回归；其它 prefs 组合未穷尽、其余早先 findings（不含已修 R7-1）仍未修（Jade、unique provenance、PNG/QR/OS、在线元数据、高级搜索、vm/AV、Notes multi-tab/revoke UI/in-flight、range-edit transaction、sort/undo、cold/warm acceptance）；V-05c 7.700s 近 10s。

## 62. 第 84 轮：独立 r8 focused re-review（R7-1 VALIDATED/closed；仅文档措辞需修）

- reviewer-018-r8（独立只读，reviewed_commit `9a6ae07…`，HEAD clean，no full replay/rebuild）review doc `docs/reviews/reader-018-r8.md`；probe 证据 `docs/plans/evidence/018/review-r8/probe.json`。隔离 probe：catalog.prefs_enum_ok 与 jsonx.valid_catalog_prefs 集合完全一致（sort13/13, formats6/6, missing0, extra0）；20 cycles DELETE→restore 覆盖全部 13 sort × 6 format（含 pdf、author/pdf），exact entry/cover/prefs retained incl filter_format；非法 unknown_sort/docx/TITLE/empty 仍拒、prefs 不变；篡改 catalog 为 unknown_sort/docx → restore enum error 零副作用，修复 retry ok。A VALIDATED。
- B VALIDATED（V-01i post-restore 只断言 sort_by=author，不断言 filter_format；probe 补；unit fixture 默认 valid、bad view/type/extra 仍拒，无新增 invalid enum unit）。C prior validations 未变；文档-only：report §61/plan §9 “所有 r1–r7 findings 仍未修” 与已修 R7-1矛盾，本轮回改为“其余早先 findings（不含已修 R7-1）”；r7 “introduces” 建议 “newly identifies”。D gate64/report/scratch 一致 23/23 90.679s V-05c7.700s。
- R7-1 修复 VALIDATED/closed；无新代码阻塞；overall final 仍 needs_fix for earlier items（Jade、unique provenance、PNG/QR/OS、online metadata、advanced search、vm/AV、Notes revoked/multi-tab/in-flight、range-edit transaction、sort/undo、cold/warm acceptance）。

## 63. 第 85 轮修订：V-05b Notes 撤销断言 hardening（r6 C 建议）

- V-05b 撤销分支加严：search/get/list 除 ok:false 外必须 err_code==permission_denied，响应不得含 note 正文 `gate live note revised` 或 nid；新增自有 book 的 `/api/fp/note/list` 在撤销下也 permission_denied 且无泄漏（此前只测其他书 list）；恢复 policy 后原 search reauthorize 仍断言。单叶 PASS 2.915s。
- gate-run65（profile vue）**23/23 PASS**：V-01 4.507s、V-01b 1.651s、V-01c 3.980s、V-01d 5.449s、V-01e 4.644s、V-01f 3.735s、V-01g 3.656s、V-01h 3.334s、V-01i 2.472s、V-01j 4.489s、V-02 4.237s、V-03 7.284s、V-03b 4.415s、V-04 2.821s、V-04b 4.754s、V-04c 4.857s、V-05 1.855s、V-05b 3.335s、V-05c 7.667s、V-06 2.009s、V-06b 1.759s、V-06c 5.207s、V-07 4.278s，总 92.395s；summary `docs/plans/evidence/018/gate-prelim-r54/`。
- r8 复核 R7-1 VALIDATED/closed 且措辞已纠正；仍未验收：Jade 前置、unique provenance、PNG/QR/OS、在线元数据、高级搜索、vm/AV、Notes multi-tab/revoke UI/in-flight、range-edit transaction、sort/undo、cold/warm acceptance 等。§19–§63 已记录。

## 64. 第 86 轮修订：V-01i invalid enum API 负例（r8 coverage 补齐）

- V-01i 在 advanced prefs restore 成功后增负例：POST `/api/library/catalog/prefs` `sort_by=unknown_sort`（其余合法）→ 必须 ok:false，且 catalog prefs 仍 sort_by=author/filter_format=pdf 不变（补 r8 指出的 invalid enum 无 gate/unit 覆盖）。单叶 PASS 1.752s。
- gate-run66（profile vue）**23/23 PASS**：V-01 4.432s、V-01b 1.658s、V-01c 2.696s、V-01d 4.865s、V-01e 4.938s、V-01f 3.709s、V-01g 3.707s、V-01h 3.474s、V-01i 2.383s、V-01j 4.212s、V-02 4.179s、V-03 6.295s、V-03b 4.291s、V-04 2.742s、V-04b 4.847s、V-04c 5.089s、V-05 1.931s、V-05b 3.471s、V-05c 7.650s、V-06 1.950s、V-06b 1.569s、V-06c 5.037s、V-07 4.778s，总 89.903s；summary `docs/plans/evidence/018/gate-prelim-r55/`。
- r8 指出的 invalid enum coverage gap 已补；其余 findings 仍开放（Jade、unique provenance、PNG/QR/OS、在线元数据、高级搜索、vm/AV、Notes multi-tab/revoke UI/in-flight、range-edit transaction、sort/undo、cold/warm acceptance）。

## 65. 最终交付汇总（r10 `PASS` · 已归档合入）

> 本节汇总 READER-018 最终交付的全部构建产物 SHA、实测证据、r1–r8 缺口闭环映射、规范同步与 Plan §10 有界项。**独立只读复核 `docs/reviews/reader-018-r10.md` 已在提交 `7f652bd3763d8b20449dc9d2267c8c3c2129a180` 上给出 `PASS`。**

### 65.1 冻结产物与 SHA

| 产物 | 位置 / 引用 | SHA-256 / Commit |
|---|---|---|
| Reader 后端二进制 | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/n01-0066dd52-back.exe` | `2d8767bb75709d22b099c67dca3bb0d96c206a6307b480ea8d52e428a26f01ea` |
| AutoJade `PLAN-059` (`jade.ref-intake/1`) | `D:/autostack/auto-jade` (`main`) | commit `16cd065`（独立复审 `docs/reviews/PLAN-059-review.md` r2 `PASS`） |
| AutoJade 后端二进制 | `D:/autostack/auto-jade/rust-workspace/auto-jade-a1a50636-back/bin/debug/auto-jade-a1a50636-back.exe` | `d45090a400be8198e2172ffaec48ae440eb354ee152b80db9ed990046710fe70` |
| Delivery Manifest | `D:/autostack/plan-artifacts/reader-018/build/n01-delivery.json` | `inputs_sha256: f0cc88d707d0b171bfc78bf883f6093125adac749c73c17304718642d26cd00e` |

- 构建过程：先以 `prepare_assisted_build.py --sync` 完成四阶段全绿（`gen-vue` 491.6s、`cargo-dev` 13.9s、`vite-dev` 30.0s、`av-all-routes` 564.1s），修复 `app.at` 深色模式后以 `--sync --skip-cargo` 重建前端与 AV（`gen-vue` 493.2s、`vite-dev` 30.7s、`av-all-routes` 559.8s），并重新绑定 `"jade"`。`Cargo.lock` 未引入任何新外部 crate（纯离线 Rust sidecar `png` + `zune-jpeg`）。

### 65.2 最终验证矩阵

| 套件 | 命令 / 配置 | 结果 | 关键耗时 / 指标 | 仓库证据路径 |
|---|---|---|---|---|
| `gate-final-vue` (`r7`) | `verify_library_notebook.py --profile vue` | **32/32 PASS** (`all_ok: true`) | 总计 `120.448s`，最慢叶 `V-05c` `7.535s`（全部 ≤10.000s）；含真实 `color_scheme='dark'` 像素校验 | `docs/plans/evidence/018/gate-final-vue/summary.json` + 11 张截图 |
| `gate-final-vm` (`r5`) | `verify_library_notebook.py --profile vm --case V-07`（真实桌面 AV WebView2） | **1/1 PASS** (`all_ok: true`) | `7.876s`，生成真实 `av-evidence.json`（10,104B，含帧/状态记录）与渲染截图。注：`av-evidence.json` transition 3 记录的 `book_detail` manifest-route 错误系 `av.stop(graceful=True)` 发送 `Back\n` 关停时触发（EPUB 渲染与截图已完成）；`v07-vm-av-desktop.png` 中 `epub_a` 表格重叠为既有 EPUB/引擎夹具样式，非 READER-018 回归。 | `docs/plans/evidence/018/gate-final-vm/` |
| `perf-acceptance` (`r2`) | `measure_reader018_perf.py`（3 轮千书夹具） | **`budget_pass: true`** | 中位：startup `0.1933s`、cold books `0.1086s`、**cold load `0.2968s` (≤15s)**、**warm books `0.0897s` (≤3s)**、**warm extras `0.6457s` (≤3s)**、index build 1000 `4.1242s`、**warm search `0.5643s` (≤3s)**、**peak RSS `19.0 MB`** | `docs/plans/evidence/018/perf-acceptance/summary.json` |
| `reg-notebook-api` | `notebook_interop_api.{run_api_legs,run_anchor_legs}` + `notebook_cfi_rich.run_api_legs`（干净目录，对 `n01-delivery.json`） | **110/110 PASS** (`failed: 0`) | `9.867s`（记录精确 `inputs_sha256` 与 `backend_sha256`） | `docs/plans/evidence/018/reg-notebook-api/summary.json` |
| 历史 `--server vm` 回归说明 | `verify_library_view_pipeline.py --server vm` / `verify_notebook_interop.py --server=vm` | **平台退役** | Windows 下 `auto.exe` 已退役 `--server vm`（`ace.service/vm-retired`），且 `--server rust` 无法把前端模块 `src/front/libview.at` 当作后端 crate 编译（3 参 `json.stringify` 与字符串键 map 差异）。替代覆盖：`gate-final-vue`（32/32，含千书 oracle `V-01..V-01k`）、`gate-final-vm`（真实桌面 AV `V-07`）与 `reg-notebook-api`（110/110）。 | 历史脚本保持未改动 |

`gate-final-vue` (`r7`) 32 叶完整明细：`V-01` 4.361s、`V-01b` 2.124s、`V-01c` 4.054s、`V-01d` 5.554s、`V-01e` 3.942s、`V-01f` 4.090s、`V-01g` 3.429s、`V-01h` 3.097s、`V-01i` 2.079s、`V-01j` 3.867s、`V-01k` 1.559s、`V-02` 3.869s、`V-02b` 4.762s、`V-03` 5.545s、`V-03b` 4.072s、`V-03c` 2.623s、`V-04` 2.459s、`V-04b` 4.384s、`V-04c` 4.638s、`V-04d` 2.283s、`V-05` 1.810s、`V-05b` 3.130s、`V-05c` 7.535s、`V-05d` 5.537s、`V-05e` 5.069s、`V-05f` 5.033s、`V-06` 1.741s、`V-06b` 1.433s、`V-06c` 4.826s、`V-06d` 4.227s、`V-06e` 2.279s、`V-07` 5.037s。

### 65.3 r1–r8 缺口闭环映射

| r1–r8 原缺口 | 实现位置 | 对应验证叶 |
|---|---|---|
| AC-04 Jade 授权引用契约与真实交接 | `auto-jade` `PLAN-059`（`jade.ref-intake/1`：`health/authorize/receive-ref/receipt/revoke`）+ `src/back/jade_handoff.at`（剥离 `"book:"` 前缀、本地零正文台账、写入错误校验）+ `reading_page.at` 预览/取消/确认/回执/撤销 UI | `V-05d`（冷重启双端回访/撤销/零正文泄漏/越权拒绝/离线拒绝）+ `V-05f`（Vue UI 端到端） |
| 唯一来源防错书（unique provenance） | `src/back/annotation_exchange.at` 提取 `source_hash`/`book_id`/`isbn`/`doc_sha256`/`doc_md5`/`doc_isbn`，同名同作者缺唯一出处拒 `ambiguous_book_provenance`，不匹配拒 `wrong_book_provenance` | `V-06d` |
| PNG 引文卡、QR 位图、模板白名单、深链核验 | `src/back/reader_assist/engine.rs`（纯 Rust ISO 18004 ECC-M v1–v6 QR + 900×520 4 布局 PNG 卡）+ `quote_card.at`（模板变量白名单）+ `quote_ref.at`（`autoreader://cite/<ref_id>` + 重验） | `V-06d`（纯 Python ISO 18004 像素解码还原精确 URL + 4 布局 distinct SHA + 负例）+ `V-06e`（`/#/cite/:ref` 落地/撤销零泄漏） |
| 在线元数据查找与逐字段来源、坏封面图拒写 | `src/back/libmeta.at`（显式 `confirm_online`、OpenLibrary/GoogleBooks JSON 解析、离线 `network_unavailable`、`keep_overrides`、提交后才写逐字段来源文件）+ `catalog.at`（`png`/`zune-jpeg` 完整解码校验）+ `book_detail.at`（应用后即时刷新元数据） | `V-02b` |
| 高级搜索（正则/预算保护/近似/变音/可见跳过原因） | `src/back/reader_assist/engine.rs` + `src/back/library_search.at`（`search_all_v2_json`）+ `bookshelf.at` 模式按钮与 skipped 明细 | `V-03c`（含 `regex_budget_exceeded` 实触与恢复） |
| 原子跨章 range-edit、不透明度、工具栏重排、全局投影、多段保换行 | `src/back/annotations.at`（单写原子 `replace_range_json` + `operation_id` 幂等与参数冲突检测、工具栏 v1 持久化、`annotations_project_json` 纯投影）+ `reading_page.at`（防裁切 `flex-wrap` 操作行）+ `engine-adapter.js` | `V-04c`（UI range-edit 创建/替代/回读截图）、`V-04d`（原子跨章 API + 幂等重放 + 工具栏 + 全局投影） |
| 批量操作真实 `undo_token` 与扩展排序全序矩阵 | `src/back/catalog.at`（`assemble` 合法空库默认快照、`catalog_commit` 成功后才落盘 `catalog-undo.json`、一次性 `undo_token`）+ `bookshelf.at` 撤销按钮 | `V-01k`（含空库首轮批量撤销） |
| Notes UI 多页签、动态撤销横幅、冲突界面 | `reading_page.at`（`permission_denied` 横幅清空结果/正文）+ `V-05c` 先后截图（`v05c-notes-conflict.png` → `v05c-notes-conflict-resolved.png`） | `V-05c`、`V-05e`（无条件双页签切换保草稿 + 动态撤销） |
| 真实桌面 AV（`--profile vm`）与真实深色/移动端/CJK | `tests/product/library_notebook_extra.py:make_case_v07_vm` + `src/front/app.at`（`systemThemeMode()` 驱动 `design.mode`）+ `V-07`（容器与截图像素 RGB `< 80` 断言） | `gate-final-vm` (`V-07`) + `gate-final-vue` (`V-07`) |
| 3 轮千书冷/热/索引/RSS 性能验收 | `tests/product/measure_reader018_perf.py` | `perf-acceptance` (`budget_pass: true`) |

### 65.4 规范文档（SD-01..SD-05）与 Plan §10 有界项

- 已同步更新：`docs/specs/reader/library-workspace.md`（SD-01）、`docs/specs/reader/library-search-index.md`（SD-02）、`docs/specs/reader/reading-annotations.md`（SD-03）、`docs/specs/reader/notebook-and-interoperability.md`（SD-04）、`docs/specs/reader/readest-interface-parity.md`（SD-05）。
- Plan §10 具名有界/延期项：
  - **手写墨迹 / 校对标注**：长尾功能，不在 READER-018 范围内（独立延期，不以本计划归档推定通过）。
  - **OS 级 `autoreader://` 协议处理器注册**：应用内深链解析与授权重验（`open-deeplink` + `/#/cite/:ref`）已交付；操作系统安装期协议注册归属 **READER-021**（系统链接与平台行为）。
  - **AC-06 / AC-07**：独立复核 `docs/reviews/reader-018-r10.md` 已给出 **`PASS`**，计划已归档至 `docs/plans/archived/018-library-and-notebook.md` 并合入 `main`。

## 66. r9 复审发现闭环明细（r10 验证 `CLOSED`）

针对 `docs/reviews/reader-018-r9.md`（reviewed commit `7b7a3e6`，结论 `needs_fix`）：

| 编号 | 级别 | 修复摘要 | 验证 |
|---|---|---|---|
| MAJOR #1 | MAJOR | `src/back/catalog.at`：空库 `prev_snap` 改用 `assemble("[]", "[]", prefs_default_text())`；`catalog-undo.json` 移至 `catalog_commit` 成功后写入并检查返回值（失败时置 `undo_saved: false`、`undo_token: ""`） | `V-01k` PASS（含空库首轮批量→撤销） |
| MAJOR #2 | MAJOR | `src/back/libmeta.at`：延迟全部 `me_save_field_source` 至 `me_set_parsed` 返回 `""` 之后再落盘 | `V-02b` PASS |
| MAJOR #3 | MAJOR | `src/front/pages/reading_page.at`：批注操作行补 `gap-1.5 flex-wrap items-center` 与按钮 `whitespace-nowrap` | 视觉核验 `v04c-range-replaced.png` / `v06c-multi-choice-import.png`：两行清晰换行、零裁切、`PNG 卡` 完整可见 |
| MAJOR #4a | MAJOR | `src/front/kb_capture.ts` + `ports/kb_capture.{web,vm}.at` + `src/front/app.at`：修复真实系统深色模式（`systemThemeMode()` 驱动 `.dark_mode` 避免内联浅色变量覆盖 `html.dark`）；`V-07` 改用 `color_scheme='dark'` 并断言 `#app > div > div` 与截图 `(20,20)`/`(600,400)` 像素均值 RGB `< 80` | `V-07` PASS + 视觉核验 `v07-dark-1200x800.png`（真深色主题） |
| MAJOR #4b | MAJOR | `tests/product/library_notebook_extra.py` (`V-05e`)：移除 `if count >= 2` 保护，强制断言双页签存在且切换后草稿精确等于 `DRAFT-SWITCH-KEEP` | `V-05e` PASS |
| MAJOR #4c | MAJOR | `tests/product/library_notebook_extra.py` (`V-03c`)：加入 `"a"*28 + "c"` 回溯夹具，强制断言 `ok is False and code == 'regex_budget_exceeded'`，随后正常检索恢复 | `V-03c` PASS |
| MINOR #1 | MINOR | `src/front/pages/book_detail.at`：`ApplyCandidateField` 成功后即时从 `r.metadata.effective` 刷新 `.meta_*` / `.cover_hidden` | `V-02b` PASS |
| MINOR #2 | MINOR | `src/back/jade_handoff.at`：`jh_upsert_ledger` 返回值校验（失败返 `ledger_write_failed`） | `V-05d` / `V-05f` PASS |
| MINOR #3 | MINOR | `src/back/annotations.at`：`ann-replace-ops.json` 存储 `chapter_number`/`para_idx`/`occurrence`/`quote`，重放校验参数一致（不一致返 `operation_id conflict`） | `V-04d` PASS |
| MINOR #4 | MINOR | `src/back/quote_card.at`：更新过期顶部注释 | 已核对 |
| MINOR #5 | MINOR | `docs/reports/reader-018.md` §65.2 如实披露 `av-evidence.json` transition 3 关停错误与 `epub_a` 既有夹具表格重叠说明 | 已披露 |
| MINOR #6 | MINOR | `run_notebook_api_reg.py` 清理复用目录并写入精确 `inputs_sha256` | `reg-notebook-api` 110/110 PASS |
| MINOR #7 | MINOR | `docs/plans/018-library-and-notebook.md` frontmatter 更新为 `status: review`；§65.3 区分 `V-04c`（UI）与 `V-04d`（原子 API） | 已更正 |

> 注：外部会话曾于 `gate-final-vue-r6` 期间运行 `cargo`/`rustc` 造成 3 例纯超时（>10s，功能全过）；`r7` 在几乎空闲环境下全量重跑 32/32 PASS（120.448s，最慢 7.535s）。
