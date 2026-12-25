# reader/notes-featurepack-host — 共享笔记 FeaturePack 宿主契约（READER-013 SD-01/SD-04）

状态：current-state · 2026-11-15（READER-013 work T-02/T-06/T-07/T-08 沉淀；
计划 r2～r5 合同 + 双端 R-01～05 实测收口）。联合收口归属
auto-os PLAN-067；Notes 服务/组件契约见
auto-notes/docs/specs/notes/featurepack-service-and-editor.md（冻结
notes.fpack/1）。

## 范围与归属

- Reader 作为**宿主**消费 Notes FeaturePack：采集已验证来源、承载编辑
  组件、按书查询并显示/回访共享笔记。正文唯一写入 Notes；Reader 本地
  仅持草稿检查点（见下）。纯书签与旧 v1/v2 本地注释归 reading-annotations
  规范，不经本面。
- 宿主不实现第二套传输/草稿协议：状态/身份/事件函数消费
  `notesfp.fp_host`（fp_state_next / fp_draft_key，点路径形态）。

## 固定包与版本锚

- READER-012 使用 auto-notes `e49ec762dba30f08221097174d5127ef874fe509`
  的 `notesfp` 0.2.1 组件。跨检出按 git blob 核对，`fp_editor.at` 为
  `2e69ba09`，`fp_host.at` 为 `40f4e6cf`，`pac.at` 和 `package.at` 分别为
  `3a736388`、`cce8165b`。服务与组件独立定版。
- 服务发现/授权：生产入口经 OS（pac daemon 声明 `015-notes`；凭据取
  自身受管面，cred 不进页面/日志）。客户端基址键序冻结：
  `015_NOTES_DAEMON` > `NOTES_DAEMON`（测试/独立覆盖）> 缺省
  17819（仅开发降态）；非默认端口必须实测验证不被回退掩盖
  （verify 门 R2-0：默认端口零监听断言）。

## 来源与身份（捕获）

- 7 键闭集来源由 **Reader 后端代理组装**（front 只发选区提案与意图）：
  book_id=book:<id>、source_hash（受管书目真实 sha256，哨兵 v1 拒绝）、
  title、author（空 → 「未知」占位）、quote（1..=256，>256 具名拒绝）、
  chapter（>0 才带）、locator。浏览器/引擎自述不作为来源依据。
- locator 映射（T-06 冻结，服务约束 12/12 实测）：EPUB=
  canonical reader-locator JSON **value 原文 ≤1024**（实测 590 字符被
  服务原样接受）、kind=canonical kind、v=1；TXT/MD 段锚=kind=reader_para
  + 段锚文档（quote 须在本章正文逐字在场——服务端复核）。>1024 读者侧
  具名拒绝，不截断不降级。
- **PDF 跨页来源 v2（READER-015 SD-04 增量）**：`source` 仍为 7 键闭集，`locator`
  为 `{kind:"pdf_segments", v:2, value}`。`value` 为 `{"kind":"pdf_segments","version":2,
  "b","h","pages":[{p,r,s,e,q,o,x,y,f,l}...]}` 紧凑 JSON（≤1024 UTF-8 字节），2..16 段且
  `p` 严格递增；`source.quote` 为各段 `q` 以 `"\n"` 连接且 ≤256 UTF-8 字节，`chapter` 为首段
  `p+1`。Reader 在 `pdf.at` `pdf_source_ok` 与 `sharedio.at` 共享导入前通过 `engine.rs`
  `op=verify` 逐段复算 `check_range` 与 `f/l` 几何并核对 `quote`/`chapter`；任何一段不符
  整条拒绝且不产生部分共享记录。旧 `pdf_text`（`v=1`）映射不变。Notes 冻结
  `notes.fpack/1` schema 不需改动即可接收、更新（正文改文不动 source）与回导该信封。
- 操作身份：operation_id **每意图**分配（形态
  `rdr.<book_id>.<create|edit>.c<seq>-<now_ms>`：点号分隔——管道字符被
  冻结服务拒绝（invalid_request）；时间毫秒后缀——纯计数器随页面重载
  归零，重启后新意图与已 committed 同号 op 碰撞（request_conflict），
  T-08 实测修正），同意图重试复用（检查点携带），成功/Rebase 换新；
  attempt_id 每次调用新建。同 op 异载荷 → 服务 request_conflict（原样
  诚实投影）。

## 草稿检查点（Reader 自持，非 Notes scratch 面）

- 存储：`<AUTO_READER_DATA>/fp_drafts/`，draft_key=
  `fpdraft|local|reader|<target>|<instance>`；分列
  text/state/op/base_rev/input_ver；64KiB 槽上限；verified_write 读回
  校验；文件名冒号消毒（Windows 实测）。
- 时点：出站前落盘（丢回包/关页同操作恢复重试）、冲突态落盘（保输入）、
  抽屉打开/编辑器打开时恢复（持久 saving → 投影 pending，同 op 查询/
  重试）；成功/显式 Discard 清槽。恢复臂跨冷重启持久（R5-4/R03-U3）。

## 列表、回访与高亮

- 按书分页：seq 降序游标循环（响应无 next_cursor 时末条 seq 作下游标，
  空页即止，40 页=4000 条护栏）；每次抽屉打开/显式刷新全量重拉
  （r4 冻结语义；>100 条实测两页循环、抽屉全量渲染）。
- 来源回访：note source.locator → canonical 走
  `/api/library/locator/verify` 环核验 → 匹配才 engine goto +
  `annotate` 命令高亮（note_id 稳定标识，fpHighlights 会话注册表，
  section load 重放重绘——重排/重开不丢）；canonical resource.spine_index
  为 1 基（提案环 +1 入库，verify 同口径，goto 索引=spine-1）。
  reader_para 段锚走章节装载路径。失配/越界诚实 needs_relocate +
  原摘录（不跳第一处、不静默；越界反例 reason= rejected_bad_locator:
  locator occurrence miss 实测在案）。
- 命令面：`POST /api/reader/command/annotate`（value 须 epubcfi( 前缀 +
  note_id 非空，具名拒绝；v1 调用方透传不变）。

## 故障语义（R-03/R-04 实测面）

- 失败分类：响应缺失 **或 err_code 为空**（框架 500 信封——Notes 不可达
  时代理回 `{"error":…}`）→ 传输臂：fp_state error + 「Notes 服务未
  响应——已检查点，可重试或重开恢复」，保检查点同 op；具名业务错误 →
  保存失败：<err_code>（permission_denied / revision_conflict /
  request_conflict / invalid_* 各自诚实显示）。传输臂不要求 Rebase
  （Rebase 换新 op 会破坏同意图重放——T-08 实测修正）。
- revision_conflict：冲突横幅（Server revision + 服务器正文 + 输入保留）
  → Rebase 认领服务器修订 → 再次提交为新意图。
- 服务不可达可继续读（Reader 本地面不依赖 Notes）；错版 interface 占用
  诚实失败、零误杀（R4-2 族）。
- 切书/切笔记 generation 守卫：列表按书隔离（未授予书具名拒，零交叉
  污染）；迟到/过期结果失效。

## 双轨 UI 接面（T-08 实测约束）

- VM 轨 Http.post 结构化体必须 `json.from_value({...})`——裸对象字面量
  在原生解释器轨丢参（400 missing param，N-005-A-2/N-r8-1 族的应用侧
  对策，双轨同源 31 处既有用法）；vue codegen 将其编译为
  JSON.stringify（行为等价）。
- 原生窗口自动化：`auto run -r vm --server vm`（分体：前端 VM 窗口 ↔
  后端 VM over HTTP，绕开 A2R 发射链在案缺口）+ `AUTOUI_MCP_PORT`
  （AutoUI MCP 驱动 iced UI）+ doc-surface WebView2 经
  `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS` 注入 CDP 调试端口驱动引擎
  选区（同一 engine-adapter 链）。前置：auto-ui-tool 须以
  `--features auto-ui-runtime/doc-surface` 构建（缺省构建 doc-surface
  投影臂不存在——表面静默缺席，无错误）；`AUTO_READER_ENGINE_ASSETS`
  须绝对路径（分体模式后端 cwd 不同，相对路径资产 404）。
- 书架重挂载（路由往返）不重读书目——外部门导入后须重启窗口或经产品
  导入流（路径导入）触发（T-08 观察项，owner=宿主面后续）。

## 永久验证入口

- `python tests/annotations/verify_featurepack_host.py --profile vue|vm`：
  API 基础腿（R-2 生产键/零监听、R-3 授予对照、R-4 故障对照、R-5 G5
  回执持久）+ UI 完整腿 R-01～05（真实选区→创建→Notes 侧修订→冷重启
  读新修订→回访定位；同文异处/同处同文/断包重试仅一条；编辑传输恢复/
  冲突 Rebase/关窗恢复/切书守卫；≥100 条分页/外部修改刷新/本地注释
  隔离）。生产输入形态：OS 供给脚本受管凭据 + 发布件 notes-service.exe
  + 仅生产键注入。Notes 主窗口 edit 输入按 NOTES-006 已裁定边界引用其
  Vue 证据，服务端 update 端点执行同一状态变更。
- T-03 基线：23/23（t03_verify_host.log）；T-08 双端成绩见计划 §5/§9
  （t08_vue_*.log / t08_vm_*.log）。

## READER-017 SD-03 辅助输出预览确认、正文分栏与幂等意图对账

状态：current-state · 2026-12-24 · 主责计划 [READER-017](../../plans/archived/017-assisted-reading.md)。沿用本规范宿主 `fp_host` / FeaturePack 正文与修订归属合同（Notes 持正文唯一真源），本节仅冻结 017 生词/辅助输出写入 Notes 的入口流程。

- **预览先行、未确认零写**：把生词或助读输出写入 Notes 前，必须先调用 `/api/reader/assist/vocab/note-preview`（`card_id` + `example_id`）生成预览：含分栏 `preview_text`（`【原文】` 段在前、`【词义/译文】` 段在后，并标注辅助/译文归属）以及来源预览和持久 `intent_id`。预览接口本身只读意图与词库状态，响应 `notes_written:false`；未确认前对 Notes 的 `capture` 写调用必须为 0（`V-06b` API 层与 `V-06d` UI 预览态均实测上游 Notes 条数与 `capture` 次数为 0）。
- **拒绝未核验来源与超限截断**：`source_verified=0`（临时查词、脚注临时查词、显式省略核验落 0 的记录等未获核验来源）的例句预览直接返回 `{ok:false, code:"source_unverified"}`（查词层对 PDF range 与 TXT `txt_para` 另给 `source_verified:true` 但 `save_source_enabled:false` 的 UI 来源入口边界；生词库内 PDF 例句经 `pdf_source_ok`、TXT 段锚例句经 `para_pi` 行级复核核验 `source_verified`）。`quote` 超 Notes 256 字符上限时不做截断降级，本地返回 `note_source_limit`；EPUB/PDF locator 序列化超过 Notes 1024 字节上限同样返回 `note_source_limit`。用户确认按钮仅在成功生成预览后可用。
- **正文与七键 `source` 严格分离**：确认写入后，Notes 笔记的 `body` 存预览确认的辅助分栏文本（原文段与词义/译文段并列，包含「小溪释义甲」等释义内容）；但共享来源对象 `source.quote` **只含逐字原文**（等于定位器原句 `quote`），`source.book_id` 为 `"book:" + book_id`，译文、词义解释和 AI 辅助说明绝不混入 `source.quote`（`V-06b` 直接调用上游 Notes `/api/fp/v1/list` 核对 `body` 与 `source.quote`）。
- **持久意图与固定 `operation_id`**：意图记录持久于 `<data>/vocab-note-intents.json`（`write_with_backup`，重启进程不变）。首次发送前落盘固定 `operation_id` 并将状态置 `pending`；同一 `intent_id` 的每次重试沿用同一 `operation_id`，每次新 capture 尝试只更换 `attempt_id`。已 `confirmed` 意图再次请求幂等返回既有 `note_id`。
- **回执先行对账与至多一条**：`note-save` 在每次发送 capture **之前**先调 `fp_note_receipt(operation_id)`：若上游已存在该 `operation_id` 的回执（含上次请求在上游已提交但响应丢失/被网关替换为 5xx 的情形），直接取回执 `note_id` 记 `confirmed` 返回，**不再发送第二条 capture**。只有对账未命中才调用 `fp_note_capture`；失败保持 `pending` 并记录简短错误码/详情供重试。实测经真实上游 Notes 服务前加 `NotesRelay`：上游已 200 提交 `note_id` 后代理向 Reader 返回 503，首次 `note-save` 返回 `pending` 且上游恰 1 条；再次 `note-save` 经回执对账收敛 `confirmed`、Relay 记录的 `capture` POST 总数仍为 1、上游 Notes 列表仍恰 1 条且两次 `note_id`/`operation_id` 一致（`V-06b`）。
- **生词 `source_verified` 与 TXT 段锚一致性（`plan_revision: 2`）**：`vocab_add` 省略 `source_verified` 时默认 0（未核验），`note-preview` 一律以 `source_unverified` 拒绝；显式 `source_verified:1` 必须真实通过来源核验（EPUB `ac_verify_locator` 含 quote 一致、PDF `pdf_source_ok`、TXT `para_pi` 行级含 `quote`），核验失败返回 `source_verify_failed` 不落假已核验卡。TXT 段锚写 Notes 时 `note-preview` 复核同一 `para_pi` 行含 `quote` 后传真实 `para_ch/para_pi` 与 `loc_param=""`，使上游 Notes 的 `source.locator`（`reader_para`）`para_index` 与 `source.quote` 指向同一原文行（`V-06a` 实测 `para_pi=999` 被拒且零虚假 Notes 写入、合法段锚写入 `para_index` 与 `quote` 一致）；TXT `vocab_revisit` 按同段行与 `source_hash` 复核，不一致才返回 `needs_relocate:true` 并保留摘录。
- **UI 确认链与原文回访解耦**：阅读壳生词 tab 的「写笔记/加入笔记」先弹 `#as-note-preview-box` 展示分栏预览且不写 Notes，用户点击「确认写入」后才触发 `note-save`，写入后 Notes 侧恰新增 1 条（`V-06d`）。原书修订或摘录上下文篡改导致回访失败时，词库返回 `needs_relocate:true` 并保留 `kept_excerpt` 原句，不通过删除或改写共享 Notes 笔记来掩盖失配（`V-06c`）。


## READER-020 SD-03 Notes 健康可达性与跨端边界

- 跨设备同步拉取结束时，宿主调用 `<NOTES_DAEMON>/api/health`（优先 `015_NOTES_DAEMON`）实时探测 Notes 服务可达性：返回 `200` 记 `notes_status: "reachable"`，否则诚实记 `notes_status: "waiting_notes_service"`（绝不阻断本地阅读、也不覆盖本地批注或伪造共享同步成功）。
- 同步载荷中绝不包含任何 Notes 正文或 `NOTES_FP_CRED` 凭据。
