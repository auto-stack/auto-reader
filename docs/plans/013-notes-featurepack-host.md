---
plan_id: READER-013
status: executing
feature_name: EPUB 摘录接入 Notes FeaturePack
author: [Codex]
created_at: 2026-11-07
updated_at: 2026-11-09
plan_revision: 1
current_step: 1
total_steps: 5
supersedes_spec_components: []
new_spec_components: [docs/specs/reader/notes-featurepack-host.md]
touched_goals: []
---

# READER-013 · EPUB 摘录接入 Notes FeaturePack

## 0. 变更摘要

让读者从 EPUB 真实选区创建共享笔记，重启后读到从 Notes 修改的内容，可靠回到原句。

[AutoOS 总计划](../../../auto-os/docs/plans/065-notes-featurepack-v0.md) · [Notes 服务与组件](../../../auto-notes/docs/plans/006-featurepack-service-and-editor.md) · [后续完整标注工作区](011-annotations-notebook-and-interoperability.md)

## 1. 目标

首版交付范围见 AC-01、AC-02。动态加载、跨进程 UI、AutoLens、图片/公式、词典/AI、知识库加工以及 ACE/AGE 切换留给后续计划。

## 2. 架构方案

Reader 采集、验证及解释锚，挂载 Notes 编辑组件，按书查询并显示高亮。服务持有正文和修订；临时草稿按实例交给组件管理。纯书签继续由 Reader 管理。

## 3. 技术栈

reading_page、doc-surface、reader-locator、现有 annotations v1/v2 与固定版本的 Notes 组件。

## 4. 需求分析与背景调查

本次授权起草计划。2026-11-07 基线 cd95ca64；docs/specs/reader/{reading-annotations,epub-engine-reading}.md、src/back/{annotations,locator}.at、src/front/pages/reading_page.at、src/assets/engine-assets/engine-adapter.js。READER-011 现有样式、检索和导入导出目标独立验收。

## 5. 详细设计

从真实选区取得原句、CFI、上下文、book_id 和 source_hash，校验后调用捕获；按书/章展示 Notes 返回的条目。接回访事件后重新验证来源，失效或歧义时显示原摘录和需重定位。处理中显示待保存，收到提交回执后呈现持久高亮。服务不可达时仍可阅读并恢复未提交草稿。

首批只处理新建 EPUB 共享笔记。保留旧 v1/v2 本地标注、导出和纯书签；旧条目明确标为本地，保持既有编辑路径。新条目用 note_id，只在服务写正文。全量迁移另行排期；将来按 book_id/source_hash/annotation_id 映射并核对回执后移交所有权。011 可直接消费共享笔记；本切片无需等待 010/011 的完整交付。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/reader/notes-featurepack-host.md | 从现有单应用或探针边界扩展为第 2、5 节的产品契约 | 固定真实宿主行为与数据归属 | AC-01/02 |

## 6. 测试设计

V-01 / AC-01：准备重复句 EPUB，在产品窗口真实选择第二处并保存，关闭 Reader，从 Notes 更新，重新开书点回访；换版反例不可跳错。V-02 / AC-02：准备旧边车，断开/恢复服务、切书重开并重试，检查旧文件和新笔记计数。

上述为拟验用例，owner_stage 为 work。第 8 节所列新脚本由对应任务建立，约定从本仓根运行 `python <脚本路径>`，默认使用隔离目录，双端用例分别记录 Vue 与 VM 结果，断言失败或缺少必需用例返回非零。最终复审复演风险用例，记录所用提交和实测结果。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 真实选中重复原句的第二处，保存后本书列表只有一个新条目；Notes 修改后重启读取新修订，回访仍为第二处。来源变化时保留原摘录并提示重定位。 |
| AC-02 | work | 服务中断/丢回包可恢复草稿、重试去重；旧本地注释与书签仍可回访和导出；共享笔记正文没有进入逐书注释文件。Vue 与原生 VM 分别验证。 |
| AC-03 | review | 在同一实现版本独立复演 V-01/02，证据绑定应用、引擎和服务版本。 |
| AC-04 | merge | 按评审版本交付，核对 SD-01 与实测边界，归档回执。 |

## 8. 执行步骤

拟实施位置 D:/autostack/auto-reader 独立 clone，main。从 T-01 开始，work 核实实际基线。跨仓依赖按具体交付任务推进，OS 汇总验收位于两子计划之后。

| ID | owner_stage | 依赖 | 工作与验证 | 验收 |
|---|---|---|---|---|
| T-01 | work | 无 | [x·基线面] 从 locator.at 与 reading_page.at 记录双端真实选区、重排后回访与旧注释基线，准备重复句 EPUB 和旧边车，复用 tests/annotations/verify_local.py。[基线记录 2026-11-09] 选区面=TapParagraph（段落点击→ann_quote 产品接缝，reading_page.at:2066）与引擎 ann_locator（v2 canonical locator 直传）；回访=AnnRevisit；旧注释基线=verify_local.py A-02（≥20 持久回访/稳定 id/重复句 occurrence）。重复句 TXT 夹具（「第X章」切分）经 /api/library/import-bytes 制备——book id 解析与全量 EPUB 夹具下轮完成。 | AC-01/02 |
| T-02 | work | T-01、OS-T-01、NOTES-006 服务与组件已可消费 | 在 reading_page.at 挂载编辑器，绑定选区、确认状态、按书列表和回访；恢复挂载时重读修订，区分旧本地条目。[实施中 2026-11-09] 已落地：pac.at `dep notesfp`（../auto-notes/src/front/components，组件=48e0fc9 FpNoteEditor）；back 代理四端点（/api/fp/note/{capture,get,list,update}——NOTES_DAEMON/NOTES_FP_CRED env，pathx.json_escape，os-config VM 先例）；reading_page 共同笔记抽屉（选区→用当前选区→创建提交→按书列表→点条目载入编辑实例→冲突保输入/Rebase）。运行形态：reader back=**auto service --server vm**（rust-emission 装配在案缺口——本仓 origin/main 同失败、engine adapter 契约缺 as_int 标量形态 + type_of 类属，owner=engine/适配线；VM 服务路径=reader harness N-003-8 绕行同款，ready 实证）+ vite 前端。冒烟（plan-artifacts/plan-065/reader_smoke.py）**7/8 PASS**：S-1..S-5 栈全绿；R-1a 抽屉、R-1b 编辑实例、**R-2a UI 捕获 200 ok 落库（NET-RESP 实证：页面→vite 代理→back 代理→notes 全链）**、R-2b 列表区、R-3a notes 直查、R-3b notes 侧改文、R-4a 重进读页显示新修订全 PASS。R-4b（reload 后抽屉行点击）受 reload 后列表瞬时失败（列表失败：undefined——proxy 正常时 curl 同调用 ok，疑点=VM back 出站连接在 reload 竞态下瞬断）暂阻，行点击探针编排下轮收口。实测裁定三条：请求键字符集（中文文本不可入 operation_id——fp-c 计数器形态）、facade .json() 单层解码（页面单 parse）、front json.encode 不落 vue codegen（结构化参数下沉代理+json_escape 手工引号）。 | AC-01/02 |
| T-03 | work | T-02、OS-T-02 | 拟建 tests/annotations/verify_featurepack_host.py，从真实 Vue/VM 产品入口执行 V-01/02，检查独立服务读回、重复句定位、原边车及故障恢复。 | AC-01/02 |
| T-04 | review | T-03 | 复核提交与 V-01/02 实测，重新核查两项产品断言。 | AC-03 |
| T-05 | merge | T-04 通过 | 交付对应仓版本与规范，记录复用者可引用的提交。 | AC-04 |

## 9. 复审记录

2026-11-07 · stage: new · READER-013 r1 · outcome: pass（草案）· next: work T-01。新增 T-01～05、AC-01～04；实施及产品验证均待执行。

2026-11-09 · stage: work | plan_id: READER-013 | plan_revision: r1 | outcome: pass（T-01 基线面+T-02 实施中）| worktree: D:/autostack/auto-reader（独立 clone，main）| branch: main | base_commit: bc208e8 | code_commit: 待 T-02 收口提交 | dependency_revisions: auto-notes@48e0fc9（组件）、auto@0.1.0+plan-890-r7-t19 | task_ids: T-01（基线面）、T-02（实施中） | evidence: reader_smoke.py S-1..S-5+R-1a（栈+抽屉）；blocked 解除路径=VM 服务（§8 T-02 行在案） | blockers: rust-emission 装配缺口（engine owner，在案不阻塞本计划运行形态） | next_responsible_role: work（T-02 收口）

## 10. 待澄清事项

跨仓组件导入与正式服务接线以 OS-T-01 的实测决定。遇到需要更改旧引擎私有接口的情形，向 AutoUI 提交最小反例并评估单独立项。首版以构建时嵌入为验收边界。
