# 从 Readest 到 AutoReader 的第二阶段设计

2026-12-22 · proposed · [总设计](01-product-design.md) · [交付次序](../roadmap-v0.6.md#reader-015) · [257 行归属](../research/readest/ownership.md) · [统一图册](reader-ui/index.html#08-reading)

## 1. 读者要完成的事

用同一个书架打开不同来源的书，按阅读习惯调整版式，查词、听读、记录和检索原文。换设备后可以接着读。书籍缺页、授权到期、同步冲突或服务离线时，读者知道哪些内容已保存，可以保留现有版本并重试。阅读本机已有的书不要求登录外部服务。

基线为 Reader `ed89488`。已有书架、TXT、Markdown、EPUB、PDF、AutoDown 和授权 Notes 回访。012 验收限于其[受测组合](../reviews/reader-012-r2.md)。009 [转交表](../plans/archived/009-workspace-delivery-and-import-seams-closure.md)按任务复核，历史结果与当前实测分列。015、016 之外的后续批次新增范围仍为草案，放入图册不代表功能可用。015 的实现与验收范围以 [015 计划](../plans/archived/015-reading-and-typography.md) 与[交付报告](../reports/reader-015.md)为准；016 的实现与验收范围以 [016 计划](../plans/archived/016-document-formats.md) 与[交付报告](../reports/reader-016.md)为准；跨引与平台/氛围/云同步等未交付差异保留在 [能力分工表](../research/readest/ownership.md#reader-015) 原分母内。

## 2. 从源码追到读者操作

沿用 006 的 [固定源码](https://github.com/readest/readest/tree/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3) 和 [代码地图](../research/readest/code-map.md)。七份计划分别给出函数、行号、数据流、Reader 落点及可观察的结果。复查可在 Reader 根目录使用 `git -C ../readest show 3cc39ad7:apps/readest-app/src/sw.ts`，按计划替换路径。只读固定树，不依赖本机工作区的子模块状态。对上游子模块另核 gitlink、许可及实际文件。分析行为与边界，在 .at、AutoUI 和现有文档适配器内实现。无需把 Readest 接入运行环境。

沿每条路径依次追踪触发操作、状态持有者、文档或服务调用、写回及销毁。记录参考版本是否真的开放，代码存在但无入口、主分支候选、后续版本、AutoReader 独有能力分别登记。对照复验采用专用书库和隔离配置，任何服务只用获准的测试账号、测试书和端点。材料来源和许可证在采用具体依赖前核实。没有实测的项目保留待验。

## 3. 先看设计，再写界面

| 计划与源码映射 | 本轮设计原图 | 读图顺序，左上、右上、左下、右下 |
|---|---|---|
| [015 专业阅读体验与排版](../plans/archived/015-reading-and-typography.md) | [图 08](reader-ui/08-reading.png) · [图 16](reader-ui/16-layout.png) · [图 23](reader-ui/23-reading-states.png) · [图册定位](reader-ui/index.html#08-reading) | 直排与版心、双书对照、阅读统计、专注控制；图 16 宽表/跨页/颜色编辑/窄窗恢复，图 23 字体回退/专注互斥/统计清除/跨页草稿四态 |
| [016 全格式阅读引擎](../plans/archived/016-document-formats.md) | [图 09](reader-ui/09-formats.png) · [图 24](reader-ui/24-format-states.png) · [图册定位](reader-ui/index.html#09-formats) | 双页漫画、纵向条漫、格式导入、音轨配对（已交付归档，r2 pass） |
| [017 智能辅助阅读](../plans/archived/017-assisted-reading.md) | [图 10](reader-ui/10-assist.png) · [图册定位](reader-ui/index.html#10-assist) | 选词查词、双语与问答、朗读控制、生词复习（已交付归档；范围与边界以 017 归档计划、报告及归属表为准） |
| [018 高级书库与知识笔记](../plans/archived/018-library-and-notebook.md) | [图 11](reader-ui/11-notebook.png) · [图册定位](reader-ui/index.html#11-notebook) | 智能书架、跨书搜索、笔记编辑、引文导出（已交付归档，r10 pass） |
| [019 书源、传输与数据管理](../plans/archived/019-sources-and-backup.md) | [图 12](reader-ui/12-sources.png) · [图册定位](reader-ui/index.html#12-sources) | 导入目录、在线书库、传输队列、恢复预览（已交付归档，r2 pass） |
| [020 跨设备同步与开放生态](../plans/archived/020-sync-and-integrations.md) | [图 13](reader-ui/13-sync.png) · [图册定位](reader-ui/index.html#13-sync) | 服务选择、同步队列、冲突决策、第三方连接（已交付归档，r3 pass） |
| [021 全平台适配与产品终验](../plans/archived/021-platforms-and-parity.md) | [图 14](reader-ui/14-platforms.png) · [图册定位](reader-ui/index.html#14-platforms) | 窄屏书架、夜读、电子墨水、辅助设置（已交付归档，r2 pass） |
| [023 互动古籍与五分钟学习计划](../plans/archived/023-interactive-classics-and-study-plan.md) | [图 26](reader-ui/26-classics-study.png) | 五分钟计划/SM-2 复习、类型化注层与提校、跨书引文、防剧透人物与编年三视图（Stage 3，已交付归档，r2 pass · `b9032f5`） |

[图 16～22 的细节和例外状态](reader-ui/README.md)分别归入同一计划。另有[图 15 手机竖屏](reader-ui/15-portrait.png)补充真实手机比例的书架、夜读和排版抽屉。图 14 表达平台差异，两图并用。

1. 每个新增或改版界面，在实现前先查[既有参考](reader-ui/README.md)。在计划中写明用户任务、入口、主状态、退出路径、窄屏和失败表现，直接链接到图号和分区。可以复用明确覆盖该任务的既有生成稿。
2. 缺少新页面、关键状态或显著不同的布局时，先用生图生成并检查设计图。将原图、提示词和用途加入同一目录与图册，更新对应计划引用，再进入该界面的实现。图稿和真正的交付截图分区存放。禁止用设计图填充实机栏。
3. 以上是核心交互稿。具体文案、书籍、价格、进度、状态、目录和数量由真实数据确定。不能把生成稿中文字误差、装饰性控件或尚未接通的服务写进产品。不可用操作需隐藏或说明原因。
4. 验收按同一任务对照生成稿、固定版参考和双端实机。以 1200×800、480×900 为基础，增加 375 窄屏和大字号，明暗及焦点态分别留证。既有可比区域沿用 [03 设计](03-readest-workspace-and-library.md) 的相对尺寸判据，新布局先定区域与预期差异。检查文字截断、正文遮挡、焦点恢复、滚动和返回位置。图片仅说明外观，还要读回数据并验证取消、重试和冷重开。

## 4. 保持一套视觉语言

- 续用 01～07 的阅读层次。正文居中、留足书边，书架突出封面，顶栏保留标题、返回和关键操作。窄屏把辅助面板收进抽屉，避免常驻侧栏挤窄正文。
- 书名与正文示意用宋体，工具和状态用清晰无衬线，正文允许出版方和用户字体。线性图标配文字或无障碍名称。空、进行中、失败和成功的状态不能只靠颜色。
- 图稿纸面暖白、墨色文字、松绿选择、淡金标记。应用外壳继续消费[宿主主题](../specs/theme-adoption.md)的语义颜色，主色可随主题变化。纸色跟随阅读偏好。电子墨水模式另验纯黑白、焦点边框、减少动画和刷新节奏。
- 夜读避免大面积亮色浮层。切换明暗后保留书籍位置、选区和草稿。新控件沿用现有按钮大小、正文边距和面板节奏。出现差异需记录宿主、可读性或内容带来的原因。

## 5. 并行工作与数据交接

| 共享面 | 主责 | 交接要求 |
|---|---|---|
| 阅读页、引擎会话与偏好 | 015 | 先确定书、窗格、会话、选区、页或章锚、关闭信号。016 提供格式能力，017 消费选区与音轨。三方先做各自适配与夹具，修改同一阅读页时指定一位集成人 |
| 导入、格式识别和定位 | 016 | 已冻结格式能力清单、`fmt_text`/`page_image`/`audio_point` 三类 reader-locator v1 kind 与 ZIP 成员勾选接口（见 `specs/reader/document-formats.md`）；019 把来源交给同一导入事务，017 按配对清单消费 `(track_index,start_ms,end_ms)` 与 `track_sha256` 音轨片段。相同句子、异版原文、坏容器和图像页分别测试；格式未知时具名拒绝且不写索引 |
| 查询、翻译与语音 | 017 | 仅在明确的用户操作后发送必要文本。切书、停播或关闭后丢弃迟到结果。共享笔记交给 Notes，018 通过稳定来源组织阅读视图 |
| 书目、索引和笔记呈现 | 018 | 书目仍按 book_id 与 source_hash 识别，标注保留 annotation_id。区分正文命中与笔记命中。共享正文、修订和回执由 Notes 持有，Jade 按授权消费 |
| 传输与备份 | 019 | 提供可验证清单、幂等导入、恢复预览及失败回退。恢复后重新打开历史书、定位与标注，与原件及授权范围比对 |
| 设备同步 | 020 | 以 019 恢复证据为前置。分别处理远端版本、删除标记、并发编辑和本机偏好。不得建立第二份 Notes 正文同步队列 |
| 平台和联合验收 | 021 | 从首批开始登记设备证据，平台能力由真实宿主提供。最终按同一候选构建重核受影响任务。不同版本、只在开发组合可用、未跑的设备与服务均单列 |

共享页面、API、持久化格式、引擎资源清单与 Spec 更新按交接顺序写入。独立任务组可并行验证，跨仓接口通过公开入口及确定版本交接。保留旧读路径和原件。采用更高版本的数据前验证写后读回、异常退出、旧版拒绝行为及恢复。不得手工修改生成代码或主题快照。

## 6. 交付边界

每批将 RDT 编号、参考符号、图号、用户任务、版本、实机结果和剩余差距写入计划回执。对同一能力的跨引行沿用主行证据。全矩阵复核、界面操作验证、平台适配分别统计。015～021 的归档数量不能直接作为对标完成度。90% 等建议值尚未批准。商业模式、额外设备、联网来源及后续新版增量须在影响验收前裁定并保留原始分母。

### 016 音轨与旁白交接子集（2026-12-23 已冻结）

016 向 017 交付 `GET /api/reader/audiobook?book_id=` 单一读面（`tracks` 含真实毫秒时长/音章表/`track_sha256`/`missing`，`mappings` 为按锚相对序号生成且越界留空的章级映射，`narration` 为 EPUB SMIL 片段与 `text_id` 锚），试听与流式播放经 `/api/reader/audio/preview` 与 `/api/reader/audio/stream`。读取接口与生命周期边界详 [audiobook-pairing 规范](../specs/reader/audiobook-pairing.md)；播放控制、进度跟随与 TTS 不在 016 冒称交付。
