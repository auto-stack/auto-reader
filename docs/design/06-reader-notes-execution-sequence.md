# Reader / Notes / FeaturePack：接下来的实施顺序与状态

日期：2026-11-10。按本地计划正文/最新回执汇总，不重跑产品、不改变任务完成数或提交其他会话计划。表内revision含尚未提交的本地草案；是否产品完成仍看完整验收与精确交付。Reader扫描基线main@b77d086，009最新round47仍partial。

## 1. 当前工作与首包状态

| 计划 | 当前本地状态 | 已有结果 / 仍缺什么 | 下一步 |
|---|---|---|---|
| [READER-009 交付与导入收口](../plans/009-workspace-delivery-and-import-seams-closure.md) | executing/r3，头部3/8 | 已有实际导入/千条等定向成果；round47仍有工具版本消费回归、write503/派发族和完整双端验收缺口，未交付 | 沿既有scope固定cohort/实际owner回归，不加入FeaturePack新依赖 |
| [OS-065 Notes首包基础](../../../auto-os/docs/plans/archived/065-notes-featurepack-v0.md) | archived/r1，头部2/5 | 已归档的候选契约/基础实现；不等于正常产品入口、原生编辑和EPUB精确回访全通过 | 不重开，剩余由067承接 |
| [OS-067 首包产品入口与联合收口](../../../auto-os/docs/plans/067-notes-featurepack-product-closure.md) | drafting/r1，0/7；本地未提交新计划 | 已有计划审核F-01～08和执行合同，无本轮新增产品成绩 | **先T-01：生产consumer/包版本/配置/授权/接口冻结（M1）** |
| [NOTES-006 共享服务与编辑器](../../../auto-notes/docs/plans/006-featurepack-service-and-editor.md) | executing/r2，1/8；r2本地修订未提交 | 旧API/组件局部可用；r2要求补每意图ID、持久草稿/迟到回包、原生真实输入及测试隔离，旧skip不算全绿 | M1后T-06字段/参数冻结，再T-02服务、T-07公共草稿/请求适配、T-03主应用消费、T-08双端 |
| [READER-013 EPUB首包宿主](../plans/013-notes-featurepack-host.md) | executing/r2，0/8；r2本地修订未提交 | 代理/抽屉已有部分实现；真实来源、基础高亮/第二处回访、分页、恢复和完整双端尚待闭合 | 可先补T-01基线；M1及Notes字段后T-06，消费Notes T-07后T-02/07，再T-03/08 |

相关原生前置[UI068](../../../auto-ui/docs/plans/068-reader-native-async-routing-and-system-accessibility.md)当前executing/r3、8/9，仍不能视为全部交付；[UI069](../../../auto-ui/docs/plans/archived/069-vm-synthetic-input-value-write-and-route-commit-closure.md)与[LANG995](../../../auto-lang/docs/plans/archive/995-vm-json-natives-perf-and-hazard-closure.md)已归档，但009 round47消费复演仍有新回归。框架计划归档和Reader消费通过分开，本轮不接管框架实现。

## 2. 建议执行顺序（按接口里程碑，不按号码串行）

1. **阅读链继续009；FeaturePack先OS067 T-01。** 两条逻辑线可按独立工作位准备，不能同时改同一Reader权威树。009不等待Notes服务。
2. **Notes先产出可消费服务/组件。** NOTES006 T-06冻结来源、操作ID、草稿与组件参数；T-02实现服务和拒绝/回执；T-07交公共适配，T-03主应用接入；T-08补完整双端。OS067 T-02接真实启动/授权与跨进程单实例，T-03修联合脚本/隔离/必需skip非零。
3. **Reader013接入同一包。** T-01基线可先准备；T-06消费M1/Notes字段，再T-02/07实现真实捕获、草稿、来源回访和基础高亮/分页。T-03消费OS067 T-02的生产入口，T-08完成真实EPUB→Notes主UI修改→重开同原句的双端全链。Notes/Reader各自可先独立复审，不等待OS整份归档才开工。
4. **OS067做联合验收与首包交付。** T-04消费两子计划T-08，T-05沉淀真实契约/三仓版本，T-06独立终审，T-07交付。由此给011一个真实首包基线；不把OS065归档替代这些步骤。
5. **010按009交付继续；011等阅读与共享两侧就绪再做共享工作区。** 010不硬等013；011 T-00/01可只读核查，T-03共享功能须010、013/Notes精确交付与首包联合通过，并补必要Notes查询/导入扩展。
6. **012再进入PDF正式产品化。** 先提取/worker整链可行性与typed PDF来源协议；服务若不支持须Notes/必要OS最小扩展先交付，不另建PDF笔记库。

此接力无“013等OS整份完成、OS又等013”的循环。独立Reader代码工作必须按各Plan工作位和写权交接，逻辑可准备不等于允许并发写同一树。

## 3. 之后的Reader / Notes计划

| 计划 | 当前本地状态 | 路线位置与前置 |
|---|---|---|
| [READER-010 排版/图片/控制](../plans/010-reading-typography-and-controls-parity.md) | drafting/r2，0/8；本次提交 | 009后，增加已交付共享入口的重排/焦点/草稿兼容，不扩大到共享附件保存 |
| [READER-011 标注/笔记本/互操作](../plans/archived/011-annotations-notebook-and-interoperability.md) | 已交付归档（2026-11-29，main ebd62c8） | 在另一会话r3上续补，**本次只提交[r3→r4隔离增量](../plans/evidence/011/README.md)**；共享正文/编辑/查询/回导走Notes，原功能目标保留 |
| [READER-012 PDF正式阅读](../plans/012-pdf-product-reading-and-page-locators.md) | drafting/r2，0/8；本次提交 | 011后，PDF来源/页锚由Reader核验，笔记通过Notes；D-05验证主应用修改后回访 |
| [NOTES-002 快速卡片/附件/剪贴板](../../../auto-notes/docs/plans/002-quick-card-assets.md) | drafting/r2，0/5 | 正式依赖仍为已交付001；建议首包后对齐FeaturePack附件/来源契约，再做图/公式捕获接入；本轮未擅改其依赖/范围 |
| [NOTES-003 入口与知识交接](../../../auto-notes/docs/plans/003-entry-and-knowledge-adapters.md) | drafting/r2，0/5 | 正式依赖002；建议再做Launcher/小组件/Jade稳定引用，不把共享笔记复制为另一套权威库 |

Notes已有基础[001 Inbox](../../../auto-notes/docs/plans/archived/001-durable-inbox.md)、[004 独立原生编辑](../../../auto-notes/docs/plans/archived/004-standalone-native-editing.md)、[005 当前SDK写入确认](../../../auto-notes/docs/plans/archived/005-current-sdk-file-write-confirmation.md)归档，不因FeaturePack重构重开；它们不代替006的新验收。002/003仍有旧v0.6-dev工作位等历史描述，开工前由原计划T-00核当前代码与公共协议，不能照抄旧检出路径。

011缺少的保留note_id导入、跨书查询、通用Markdown预览/标签/自动保存扩展按T-01实证后由Notes立最小前置，本轮不擅占新号或宣称006 v0已支持。CBZ/其他格式、公共词典翻译/AI/TTS、AutoLens、知识组织、备份同步继续在总路线中；它们未取号且不是本次已实施计划。

## 4. 本次提交边界

本次只提交Reader侧可独立识别的010/012合同、011本轮增量补丁、总设计/批次/影响核对/路线/导航以及本表。013、011工作文件、号源、Notes006/OS067等其他会话未提交计划、产品/测试源码和未跟踪材料保持原样，不自动push或更新OS gitlink。表内其他仓计划只读统计，不代其提交。

[里程碑路线](../roadmap-v0.6.md) · [FeaturePack影响审核](05-notes-featurepack-plan-impact.md)
