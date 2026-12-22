---
plan_id: READER-017
status: drafting
feature_name: 智能辅助阅读
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-22
plan_revision: 1
current_step: 0
total_steps: 9
base_branch: main
base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7
depends_on: [READER-012, READER-014]
supersedes_spec_components: [docs/specs/reader/epub-engine-reading.md, docs/specs/reader/notes-featurepack-host.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/assisted-reading.md]
touched_goals: []
---

# READER-017 · 智能辅助阅读

## 0. 变更摘要

r1 草案，尚未实施。将查词、翻译、辅助问答、朗读和生词复习放进同一阅读流程。定位、翻译结果和播放进度各有明确归属。支持同一段内两次出现同一句话时，查第二处、听第二处、保存后仍回到第二处。

## 1. 目标

- 在正文或脚注内选择词句，就地查看离线释义、在线百科或译文。查询失败仍能继续读。
- 开关全文双语时保留原段结构与全部原文定位。向当前书提问时能查到可回访的证据，人物与术语分析可限定在已读范围。
- 从选区开始听读，切换声音、倍速、逐句跟随和定时停止，重开后从同一句恢复。将查过的词和原句存成复习卡，也可以显式加入 Notes。

## 2. 架构方案

阅读壳由 015 管理。017 提供选区动作和听读面板，适配器只负责取选区和展示。Reader 后端从已登记原件复核来源，再把允许的最小文本交给本地或获准的外部服务。016 提供有声书配对、录音与章节映射，017 接管播放与跟随。018 管理笔记视图，Notes 持有共享正文和修订。020 管理跨端队列，021 核实移动、系统词典及后台播放的平台差异。

## 3. 技术栈

沿用 Auto 业务层、Vue 和桌面 AV 文档宿主、受管 Foliate、PDF.js 及 Notes FeaturePack。系统声音与音频会话先做双端能力测试，网络供应商通过受控后端适配。若宿主缺少音频、焦点或系统调用，记录 AutoUI 或 AutoOS 最小接口、测试及交付版本，再接入。禁止手改生成的 Rust、Vue 文件。Readest 只读研究，不引入其账号、私有服务或运行时依赖。

## 4. 需求分析与背景调查

[共同设计](../design/10-readest-delivery.md) · [路线](../roadmap-v0.6.md#reader-017) · [逐行归属](../research/readest/ownership.md) · [研究 §5.6、5.8](../research/readest/code-map.md) · [选区界面](../specs/reader/readest-interface-parity.md) · [共享来源](../specs/reader/notes-featurepack-host.md) · [PDF 边界](../specs/reader/pdf-reading.md)

- 当前 [EPUB 浮条](../../src/assets/engine-assets/engine-adapter.js#L349)提供复制、标注和选色。[Reader](../../src/back/library.at#L2734)处理选区提案，[PDF](../../src/assets/engine-assets/pdf-host.js#L145)仅允许可校验单页原文。仓内存在 Foliate 的 TTS 文件，还缺从工具栏到播放和停止的整条流程。
- 对应 RDT-C05-001～021、032、036～038 及 C03-028。C05-007 语境词典在参考发布范围内。C05-035 问答仅有代码，[生产环境禁用 AI 面板 · SettingsDialog.tsx L127](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/settings/SettingsDialog.tsx#L127)。人物分析、术语索引与生词复习均作扩展验收，不能补入 v0.12.16 的 257 行。
- 草案仅登记本仓方案。按既有授权可协调必要跨仓修改，实施时逐项确认依赖的实际提供者。任何收费服务、外部账号、真实藏书或笔记上传都不由此草案自动授权。测试采用自制语料和隔离配置。

## 5. 详细设计

[图 18 助读设置](../design/reader-ui/18-services.png) · [按操作放大](../design/reader-ui/index.html#18-services)。左上、右上、左下、右下依次为导入本地词典、发送选区确认、翻译额度、离线语音设置。导入词典后核对语种、条目和本机可用性。首次外发前展示真正要发送的选区、接收方与用途。拒绝后仍可本地查词。配额不足保留原文，切换离线声音要先确认本机可用。

### 界面与交互

[辅助阅读设计图](../design/reader-ui/10-assist.png) · [正文](../design/reader-ui/03-reading.png) · [工具](../design/reader-ui/04-tools.png) · [夜读](../design/reader-ui/07-night.png) · [图册定位](../design/reader-ui/index.html#10-assist) · [生成提示词](../design/reader-ui/plan-prompts.json)

图 10 以第三章的 brook 为例。选中该词查“小溪”，切到双语显示后提问，再朗读第二句，最后在生词本按“再想想”或“记住了”。V-01～06 以同一本自制小书复现此流程，另设同文干扰句。发音按钮、语速、计时和学习进度必须反映实际运行状态。

| 图位 | 任务与交互 | 失败和恢复 |
|---|---|---|
| 左上 · 查词 | 保留选区与脚注层，按来源展示音标、释义、发音和加入生词本。窄屏改底部面板 | 无匹配给出候选词，离线仅查本地，关闭后焦点归还原句 |
| 右上 · 双语和问答 | 译文紧邻原段，问答列出章节与引文，点来源短暂标明原句 | 失败后保留原文和问题，允许仅重试该段。无证据明确提示 |
| 左下 · 朗读 | 当前句、上句、下一句、暂停、声音、倍速和睡眠计时。缩起保留播放条 | 无声音、权限缺失或音频丢失分别提示，允许切源或退出 |
| 右下 · 复习 | 正面词与原句，揭示后显示释义。记住、再练、回书中、加入笔记分别执行 | 同词同源避免重复，原书修订后保留摘录并报告需重新定位 |

所有受影响界面先查图册。词典导入、服务授权、配额、设置、异常等新增或改版状态若缺图，实施前统一用生图补齐，原图和提示词放到 [reader-ui](../design/reader-ui/README.md)，更新图册并将实际路径与状态写入本计划后再开发。对照信息顺序、操作与反馈，真实文字和可用状态由程序决定。

### Readest 代码参照与 Reader 实施

下列链接固定至 3cc39ad7，均位于 `apps/readest-app/src/`。箭头表示阅读代码和移植行为的顺序。Reader 的新增文件为拟建路径。

| 任务及 RDT | 上游路径、符号和关键职责 | Reader 改动与检验 |
|---|---|---|
| T-01 · C03-028、C05-001 | [Annotator.dictionarySelection · Annotator.tsx L464](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/annotator/Annotator.tsx#L464) 获取选区上下文，[getFootnoteSelectionCfi · FootnotePopup.tsx L292](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/FootnotePopup.tsx#L292) 将脚注局部范围转回原书，[useDictionaryResults · DictionaryResultsView.tsx L101](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/annotator/DictionaryResultsView.tsx#L101) 承载查询 | 扩展 `engine-adapter.js` 的 `showSelBar` 和 `pdf-host.js` 的 `proposal`，在 `src/back/api.at` 注册辅助请求。沿用 `reader_locator_select` 与 `locator_verify_core` 校验。脚注无法反查时允许临时查词，禁用存来源。V-01 |
| T-02 · C05-004、005 | [groupBundlesByStem · dictionaryService.ts L158](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/dictionaryService.ts#L158) 与 [importDictionaries · dictionaryService.ts L669](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/dictionaryService.ts#L669) 处理多文件包，[createStarDictProvider · starDictProvider.ts L90](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/providers/starDictProvider.ts#L90) 和 [createMdictProvider · mdictProvider.ts L536](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/providers/mdictProvider.ts#L536) 分离索引与词条，[importPluginDictionaries · import.ts L310](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/plugins/import.ts#L310) 辨别独立插件路径 | 新建 `src/back/dictionaries.at` 和设置页导入器。首批实测 StarDict、无加密 MDict。DICT、SLOB、BGL、Yomitan、rdict 各列独立样本、许可与可用性，不兼容时明确拒绝。校验文件组后暂存，完成索引再公布，卸载释放资源。V-02 |
| T-02 · C05-001～003、006、032 | [getEnabledProviders · registry.ts L143](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/registry.ts#L143) → [buildLookupCandidates · lookupCandidates.ts L21](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/lookupCandidates.ts#L21) → [provider.lookup · DictionaryResultsView.tsx L343](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/annotator/DictionaryResultsView.tsx#L343)。另查 [wikipediaProvider.lookup · wikipediaProvider.ts L26](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/providers/wikipediaProvider.ts#L26)、[createWebSearchProvider · webSearchProvider.ts L27](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/providers/webSearchProvider.ts#L27) 和 [invokeSystemDictionary · systemDictionary.ts L130](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/systemDictionary.ts#L130) | 提供有序、可取消的本地词典、百科、维基词典、网页模板与平台词典适配。先原词再词形，重试单一来源。外部应用需要系统支持，用户可重置。词条按允许的文本、图片和音频渲染。V-02 |
| T-03 · C05-009～013、037、038 | [TranslatorPopup.translate · TranslatorPopup.tsx L132](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/annotator/TranslatorPopup.tsx#L132) → [activeTranslator.translate · useTranslator.ts L121](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useTranslator.ts#L121)，[isTranslatorAvailable · index.ts L58](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/translators/providers/index.ts#L58)、[buildCustomTranslator · index.ts L13](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/translators/custom/index.ts#L13)、[renderPrompt · prompts.ts L24](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/translators/custom/prompts.ts#L24) 分别处理可用性、自定义适配和模板 | 新建 `src/back/translation.at`。提供商单独记录语言、额度、超时、授权和实际结果，用两种获准服务验证切换，其中含自定义兼容端点。逐书记住语言和快捷键意图，限额时停止，不能暗中切服务。V-03 |
| T-03 · C05-011、037 | [resolveTranslationSourceNodes · useTextTranslation.ts L127](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useTextTranslation.ts#L127) → [翻译队列 · useTextTranslation.ts L343](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useTextTranslation.ts#L343) → [createTranslationTargetNode · useTextTranslation.ts L421](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useTextTranslation.ts#L421)，[getCacheKey · cache.ts L147](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/translators/cache.ts#L147) 区分结果 | 按章和段分批处理正文及目录，跳过代码、预格式、公式。用独立显示层关联译段，排除在原文选区、CFI 和搜索之外。切换原文显隐、语言或取消后清理旧层。PDF 固定版式用旁栏。V-03 |
| T-03 · C05-007、035 扩展 | [buildSelectionContext · contextDictionary.ts L74](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/contextDictionary.ts#L74) → [lookupInContext · contextDictionary.ts L147](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/dictionaries/contextDictionary.ts#L147)。问答另参 [chunkSection · CfiChunker.ts L140](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/reedy/retrieval/CfiChunker.ts#L140)、[BookRetriever.search · BookRetriever.ts L63](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/reedy/retrieval/BookRetriever.ts#L63)、[buildLookupTool · lookupPassage.ts L96](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/reedy/tools/lookupPassage.ts#L96) 和 [spoilerFreeSkill · spoilerFree.ts L3](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/reedy/skills/builtins/spoilerFree.ts#L3) | 新建 `src/back/reading_query.at`。按当前位置裁剪取证范围再检索，逐条回验引文。生成的人物、地名、术语解释带可点原文。用户显式改变范围才能纳入未读章节。问答不自动写入笔记。V-04 |
| T-04 · C05-014、018、019、036 | [handleTTSSpeak · useTTSControl.ts L910](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useTTSControl.ts#L910) → [ttsSessionManager.claim · useTTSControl.ts L1005](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useTTSControl.ts#L1005)，[preprocessSSMLForTTS · useTTSControl.ts L782](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useTTSControl.ts#L782)、[initTTSForSection · TTSController.ts L837](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/TTSController.ts#L837)、[dispatchSpeakMark · TTSController.ts L2418](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/TTSController.ts#L2418) 分别处理发音、分节及标记 | 拟建 `src/front/ports/read_aloud.at`。以原句锚点为基准，发音替换、跳过括号和双语朗读只改音频输入。声音标记投射为瞬时强调，暂停与重排均可重绘，停播清空。V-05 |
| T-04 · C05-015～017、020、021 | [WebSpeechClient.speak · WebSpeechClient.ts L160](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/WebSpeechClient.ts#L160)、[NativeTTSClient · NativeTTSClient.ts L39](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/NativeTTSClient.ts#L39)、[OpenAICompatibleSpeechProvider.synthesize · openaiCompatible.ts L155](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/providers/openaiCompatible.ts#L155)、[MediaOverlayTTS 路径 · TTSController.ts L901](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/TTSController.ts#L901)。对照 [computeTTSCacheKey · cache.ts L72](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/providers/cache.ts#L72)、[setSleepTimer · TTSSessionManager.ts L264](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/TTSSessionManager.ts#L264) 与 [stopActive · TTSSessionManager.ts L158](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/TTSSessionManager.ts#L158) | 分别验证本地、经配置的合成服务、016 录音旁白。试听、倍速、睡眠、重复区间和按章下载按能力展示。缓存键包含书版本、声音、语速、引擎版本和文本摘要。对照 [ReadestVoiceProvider · readest.ts L137](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/tts/providers/readest.ts#L137) 的权益态，不承诺接入其付费音色。V-05 |
| T-05 · C05-008、扩展复习 | [baseFormCandidates · gloss.ts L58](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/wordlens/gloss.ts#L58) 与 [planGlosses · planner.ts L58](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/wordlens/planner.ts#L58) 处理词形和提示密度，[wordlens-dictionary · Annotator.tsx L980](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/annotator/Annotator.tsx#L980) 连接词镜与查询 | 在 `src/front/pages/reading_page.at` 复用查词入口，阅读层可开关词义提示。新增 `src/back/vocabulary.at`，按语言、原形和来源去重。复习数据与 AutoDown 原书卡片分开管理。V-06 |

### 数据与生命周期

1. 查询请求持有书目、原件指纹、格式定位、选区序号、语言和动作。只接受当前窗口、当前书、当前请求的结果。关闭或改选时撤销旧任务。查词不改阅读进度或批注，网络默认关闭，启用前显示服务、文本范围和用途。外部内容作为数据处理，不执行指令或内嵌脚本。
2. 播放以独占会话编号和章节序号隔离回调。记录上一次实际发声的句锚，声音不可用时保留位置。换书先停播并清理旧定时器、声道、临时高亮和句柄。下载仅在服务许可时开放，逐章校验后发布。不把未完成音频列为离线可用。
3. 生词卡保留原句和出处，词义、学习状态与修订独立。相同词在不同出处可追踪多个例句。加入笔记前由读者预览。通过 [fp_note_capture](../../src/back/api.at#L681) 以既有来源和意图提交，原文与译文分栏。重试沿用同一意图，不改变七键来源合同或 Notes 权限。扫描图页无可核验文字时禁用文本动作。
4. 外部商用音色与服务、设备后台、第三方字典容器均记录平台和供应商。无权限、无设备、格式拒绝、只跑模拟服务分别登记。主链不能用菜单截图或模拟返回值代替。

### 规范增量

| 增量 | 目标路径 | 现行 → 拟交付 | 验收 |
|---|---|---|---|
| SD-01 | `docs/specs/reader/assisted-reading.md`（新增） | 缺统一契约 → 查询、授权、词库、双语、问答、播放与复习的状态和失败语义 | AC-01～04 |
| SD-02 | `docs/specs/reader/epub-engine-reading.md` | 正文选区和批注 → 增加译文隔离、脚注查询与瞬时跟随 | AC-01～03 |
| SD-03 | `docs/specs/reader/notes-featurepack-host.md` | 原文捕获 → 增加读者确认后将辅助输出放入正文的流程，来源仍只含原文 | AC-04 |
| SD-04 | `docs/specs/reader/readest-interface-parity.md` | 基础浮条 → 新动作、窄屏、禁止态和恢复证据 | AC-05 |

仅在实际交付时更新对应设计、路线和逐行证据，扩展项另表。

## 6. 测试设计

全部待执行。拟建 `tests/product/verify_assisted_reading.py`，在隔离书库依次运行 `python -B tests/product/verify_assisted_reading.py --profile vue --out-dir <新目录>` 与 `--profile vm` 同参命令。T-00 确认并记下两端启动命令、工具版本、服务授权和设备声音。用真实 Vue 与桌面 AV 窗口操作，桌面引擎脚本参照 [PDF 双端驱动](../../tests/pdf_workspace.py)。旧笔记回归执行 `python -B tests/product/verify_notebook_interop.py --profile vue --auto-bin <auto> --out-dir <新目录>`，另跑 vm，历史 SKIP 单列。

| 用例 | 夹具与操作 | 可复查结果及反例 |
|---|---|---|
| V-01 | EPUB 重复句第二处、脚注、TXT 段落、可选 PDF 和纯图页。快速改选再切书 | 比对选区、后端重算锚点和回访原句。延迟返回第一处结果不得覆盖第二处，图页不造文字 |
| V-02 | 自制中英词典多文件包、缺索引包、词形变化、百科和网页查询，断网后重开 | 正确词条、来源、发音和无匹配可见，坏包不覆盖原库。网络记录证明本地模式零外发 |
| V-03 | 含目录、嵌套强调、公式和代码的双语 EPUB，单句切源、全文显隐、额度耗尽、取消重开 | 原句和 CFI 前后一致，代码不译、原文不会消失。记录两个真实获准服务的结果及费用提示，模拟故障单列 |
| V-04 | 自制小说前后两章同名人物，限制进度为第一章，再询问未出现的术语 | 检索输入与输出引用均不含后章，引用能跳回第二处同文。无依据时不捏造出处，查询前后 Notes 数量不变 |
| V-05 | 三句有明确停顿的中英文、录音旁白，播放中调速、跳句、重排、切书、定时停止、离线重开 | 对照系统输出录音、标记时刻、原句截图与冷读位置。停止后无旧音频和高亮，坏缓存重建，禁用声音时无假播放 |
| V-06 | 重复加入、同词异义、复习和重开。主动保存，断开 Notes 再恢复并重试 | 对照卡片数量、原句及笔记 ID。确认前无写入，重试只出现一条，Notes 改文后仍可回到原处 |
| V-07 | 1200×800、375×812，明暗两态，键盘及输入法 | 图位与真实截图成对，窄屏可退出、焦点可恢复。保留选择、正文、原有高亮和未提交草稿 |

## 7. 验收标准

- AC-01（work，V-01～02）本地双词典和在线词典、百科均有成功与失败证据。外部系统能力按平台分列。
- AC-02（work，V-03～04）划词、全文双语、语境解释与本书问答可用，原文可核验，未授权内容不外发。
- AC-03（work，V-05）实际发声和跟随一致，换书、暂停、恢复、下载和停止均可验证。016 配对播放需要真实交接。
- AC-04（work，V-06）复习与显式写 Notes 各自可重开、可回访。
- AC-05（review，V-01～07）独立上下文复演冻结提交，核查每项结果、范围差异和图册。不得把付费或平台未测条目标完整。
- AC-06（merge）合入组合复跑受影响用例，核对 SD-01～04、交付报告、导航和证据后归档。

## 8. 执行步骤

拟在 `D:/autostack/.wt/reader-017/auto-reader` 使用 `codex/reader-017-dev`。启动时记录真实基线、任务归属和交付依赖。与 015、016、018 对 `reading_page.at`、适配器、路由及公共规范的更改按单一写入者顺序接入，专属模块可并行。

- [ ] T-00 · work · 无前置。核对 `api.at`、声音与服务能力，冻结样本、UI 图位、权限和预期，建立上述驱动与 V-01～07 清单。AC-01～05。
- [ ] T-01 · work · 依 T-00。接入 `showSelBar`、脚注、PDF 选区与来源复核，验证改选和撤销。V-01，AC-01。
- [ ] T-02 · work · 依 T-01。实现 `dictionaries.at` 及查词、词库管理，读回索引与离线结果。V-02，AC-01。
- [ ] T-03 · work · 依 T-01。实现 `translation.at` 和 `reading_query.at`，核验双语及带出处的问答。V-03～04，AC-02。
- [ ] T-04 · work · 依 T-01，录音联测依 016 配对接口。完成 `read_aloud.at`、跟随、计时和释放。V-05，AC-03。
- [ ] T-05 · work · 依 T-02、T-03。贯通 `vocabulary.at`、复习和 `fp_note_capture`。V-06，AC-04。
- [ ] T-06 · work · 依 T-04、T-05。双端冻结版本复跑，记录图文和未覆盖行，准备 SD-01～04。V-01～07，AC-01～04。
- [ ] T-07 · review · 依 T-06。停止实施写入，在同一工作树独立复演并形成 `docs/reviews/reader-017-r1.md`。AC-05。
- [ ] T-08 · merge · 依 T-07 通过。核验合入组合、更新交付文档，记录提交并归档。AC-06。

## 9. 复审记录

- stage: new | plan_id: READER-017 | plan_revision: 1 | outcome: pass | next: work T-00。依据七计划讨论、先生成再引用的界面要求、Reader `ed89488` 与 Readest `3cc39ad7` 起草。仅完成草案，尚无产品验收结果。

## 10. 待澄清事项

- T-00 由 Reader 与宿主负责人核实两端系统语音及独占播放能力，提交可听样本和切换记录后确定支持项。缺宿主接口时先交接依赖，词典与本地复习可继续。
- 外部服务由 Reader 负责人登记许可、配额、离线策略和测试凭据来源。真实计费或真实数据外发由产品负责人确认后才启用。缺配置保留受限结论，不降低成功验收要求。
- 016 负责人提供配对版本、章节时间轴及失效样例后解锁录音联测。新的词典容器按解码能力逐个决定，未通过样本不得列为可导入。
