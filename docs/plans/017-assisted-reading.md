---
plan_id: READER-017
status: executing
feature_name: 智能辅助阅读
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-24
plan_revision: 2
current_step: 0
total_steps: 10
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

### T-00 冻结参数与能力边界（2026-12-24）

执行基线核实：原 `base_commit` 为 `ed89488`，因 015、016 已交付归档至 `main`，实施工作树 `D:/autostack/.wt/reader-017/auto-reader`（分支 `codex/reader-017-dev`）以 `e2dd062e317367130577d3c481daff19e2b762ac` 为实际起点；原 `base_commit` 字段保留溯源。Readest 固定提交 `3cc39ad7` 经 `git show` 逐行核验 §4/§5 全部 46 处链接行号均在界内且命中目标函数/分支（证据 `D:/autostack/plan-artifacts/reader-017/t00/readest-source-lines.json`）。

两端启动与预构建纪律：沿用 016 预构建车道，新增 `tests/product/prepare_assisted_build.py`（显式预测试构建阶段，dev Rust 后端 + dev Vite + 固定 tool `tool-94fe5f566.exe` 预编译 AV 路由，产物绑定 `delivery.json` 各 sha256）与 `tests/product/verify_assisted_reading.py --profile vue|vm --inputs <delivery.json> --out-dir <新目录>`。`vue` = Chromium（真实 DOM/Audio/渲染）驱动预构建 Vite 前端与 EPUB/PDF 引擎页；`vm` = 桌面 AV WebView2（`--internal-vm-exec-ace` 预编译路由缓存 + CDP 真实 `native-host.html`/`pdf-host.html`/阅读页）配同一预构建 dev Rust 后端。正式用例体内零 Cargo/rustc/Vite 构建，外层单叶（含 setup/浏览器/cleanup）≤10.000s。旧笔记回归 `verify_notebook_interop.py` 默认按其既有车道在显式准备后运行、历史 SKIP 单列；**plan_revision 2 修订**：若当前 `auto` 工具链按其退役合同拒绝脚本硬编码的 `auto run -r vm`（`ace.ui/vm-retired`）或 `--server=vm`（`ace.backend/vm-retired`）且 `windows-run-renderers.md` 禁止回退或隐式替换，则保持旧脚本与 oracle 零改动、留存原始拒绝/启动失败证据，N-01～N-05 如实记为未执行（非 PASS、非实测 SKIP，脚本预置历史 SKIP 规则仅作源码摘录单列），沿用 015/016 退役车道先例以预构建 `--inputs` 受影响回归（如 `verify_reading_preferences.py` 与 `verify_document_formats.py`）与本计划 `V-06` 真实 Notes 测试覆盖并交独立 review/merge 核对。

**系统声音与宿主能力实测结论（T-00）**：
- 宿主 Web Speech（`speechSynthesis`）在 Chromium headless 实测 `getVoices().length == 0`，WebView2/无头环境的声音与边界事件不可靠，因此不作为主链唯一声音源；015 `reader-focus.js` 监听 `ar:tts-start` 抢占自动滚动的约定保留，本地朗读开始时真实派发该事件。
- 本机 Windows 系统离线语音：WinRT `Windows.Media.SpeechSynthesis.SpeechSynthesizer` 实测 6 个已装声音（en-US: David/Zira/Mark；zh-CN: Huihui/Yaoyao/Kangkang），单句 `SynthesizeTextToStreamAsync` 实测 10～40ms 产出合法 RIFF/WAVE 非静音 PCM（例：两句 149,006 B）；`windows=0.58.0`（features: `Foundation`, `Foundation_Collections`, `Media`, `Media_Core`, `Media_SpeechSynthesis`, `Media_Devices`, `Storage_Streams`, `Win32_Foundation`）、`flate2=1.1.10`、`ureq=2.12.1` 均经 `cargo build --offline` 实测可离线编译。`MediaDevice::GetDefaultAudioRenderId(Default)` 实测返回非空端点 ID，用于播放前核音频输出设备在场。最终可听播放由引擎内 `<audio>` 元素加载本机 `/api/reader/assist/tts-audio` WAV 完成，必须有真实 `playing` 事件与 `currentTime` 推进；三态失败分别具名：`voice_unavailable`（无该声音）、`audio_permission_denied`（`play()` 被拒或权限拒绝）/ `audio_device_unavailable`（无端点）、`audio_missing`（音频文件丢失/`<audio>` error）。禁用声音或任一失败下绝不产生假 `playing` 状态。
- 016 录音交接：消费 `audio_pairing.at` 已冻结清单（`tracks[].track_sha256`、`duration_ms`、`chapters[].start_ms/end_ms`、`mappings[].book_chapter/resource_id/track_index/start_ms/end_ms`、`narration.segments[].track_index/start_ms/end_ms/text_href/text_id`）及既有 Range 流式端点 `/api/reader/audio/stream?book_id=&track_index=`，用 `<audio>` 的 `src`、`currentTime`（秒）、`playbackRate`、`timeupdate`/`ended` 控制播放与逐段跟随；缺轨/解除配对保留原句锚位置并具名提示。017 接管播放控制，不改动 016 配对存储合同。
- 外部服务与平台分列（收费/真实个人数据外发不启用）：
  - 本地词典容器首批实测：**StarDict**（`.ifo`+`.idx`+`.dict` 或 DictZip `.dict.dz` RA 分块原始 deflate，支持非空/多字段 `sametypesequence` 与可选 `.syn`）与**无用户口令加密 MDict**（`.mdx` v2，`Encrypted="0"` 直接支持，`Encrypted="2"` 经 RIPEMD-128 key-info 解扰支持；块压缩支持 `0` 无压缩、`2` zlib；`1` LZO 压缩块因本批无真实 LZO 压缩样本可正向核对而具名拒绝 `mdx_compress_unsupported`（`comp_type:1`），不冒称 LZO 解压能力；口令加密位 `encrypt & 1 != 0`（含 `Encrypted="1"`/`Yes`）具名拒绝 `mdx_encrypted_password`，无 `.mdd` 图片包导入；支持 `Encrypted="0"` 与 `Encrypted="2"`（无口令 RIPEMD-128 密钥派生）；含 `@@@LINK=` 重定向与环拒绝 `mdx_link_loop`）。测试样本全部为自制（CC0）并附样本生成器哈希；Readest 仓内 `.slob`（`!-1SLOB` 头）与 `.bgl`（`12 34 00 02` 头）只读作格式拒绝样本，不入产品资产。
  - 非首批容器与系统词典显式拒绝/平台分列：DICT/dictd、SLOB、BGL、Yomitan、rdict 各自有独立样本、许可/来源说明与字节/结构探测，统一返回 `dict_container_unsupported` 并带具名字段 `container`（`dictd|slob|bgl|yomitan|rdict`）与原因，绝不伪装已导入。平台词典按 Readest `systemDictionary.ts` 合同：macOS/iOS/Android 为支持平台入口，Windows 实测隐藏且后端返回 `system_dict_unsupported`（`platform:"windows"`），不弹假窗、不外发。
  - 在线词典/百科：免费无密钥真实服务 **Free Dictionary API**（`api.dictionaryapi.dev`，CC BY-SA 3.0，返回音标/释义/发音 mp3 URL，实测 200，不存在词实测 404）与 **有道词典公开 JSON**（`dict.youdao.com/jsonapi`，实测 200，网页/词条释义）、百科 **百度百科开放词条接口**（`baike.baidu.com/api/openapi/BaikeLemmaCardApi`，实测 200，返回 `title/desc/card/abstract` 摘要数据，按词条缺失字段如实降级并显示来源）。Wikipedia/Wiktionary 适配器按标准 MediaWiki API 实现：本机直连 `en.wikipedia.org`、`en.wiktionary.org`、`zh.wikipedia.org` 实测多次 6～10s 超时（curl exit 28），如实记为当前网络不可达证据；MediaWiki 在线适配器代码已实现，但本批未执行本地 MediaWiki 夹具正向解析叶，`ownership.md` 对应行保持 `需复验`、绝不把代码骨架或未跑夹具标成在线成功（网络不可达与未执行夹具事实均如实登记）。网页模板提供 URL 模板（`{q}` 占位），默认只构造 URL 供用户显式点击打开，抓取模式同样须外发授权并清洗 HTML。
  - 翻译两个获准服务：**MyMemory 公共机器翻译**（`api.mymemory.translated.net/get`，免费匿名额度、费用 0，返回 `responseData.translatedText/match` 与 `quotaFinished/responseStatus`，实测 200）与 **自定义 OpenAI 兼容端点**（`custom_openai`，OpenAI `/chat/completions` schema、自定义模板、模型名、额度与超时单独配置，测试使用本机 127.0.0.1 真实 HTTP 兼容端点，明确登记 `loopback_openai_compatible` 与费用 0，不冒充外部商业 LLM）。本机未发现运行中的 Ollama/LM Studio（11434/1234/8000 均拒绝连接）。

**统一预算与合同冻结**：

| 项目 | 冻结值 / 合同 |
|---|---|
| 选区临时查词 | trim 后非空且 ≤2048 字符（超出 `quote_too_long`）；纯图页/无文字段返回 `no_text` 并禁用文本动作，不造文字。动作请求必带 `session_id`、`book_id`、`source_hash`、`sel_seq`、`request_id`、`action` |
| 来源复核与 Notes 约束 | EPUB 选区沿用 `reader_locator_select` 提案 + `locator_emit` + `locator_verify_core`；EPUB 问答引用直接用真实 `epub_range` CFI 定位器，每条返回前必须过 `locator_verify_core == ""` 且 `locator.quote == quote`（较原表 `assist_anchor` 更强的原件 CFI 核验）。TXT 临时查词/上下文用助读 `txt_para` 锚（含 `book_id`/`source_hash`/`chapter`/`occurrence`/`quote`/`before`/`after`，后端在受管章正文重算第 `occurrence` 次出现窗口逐字比对，`source_hash` 或窗口篡改拒绝），查词 `source_verified:true`，因基线 `valid_locator_document`/`spine_href_of` 不支持 `txt` canonical 文本定位器，`txt_para` 本身 `save_source_enabled:false`；TXT 生词写 Notes 采用行级核验的 `locator="" + para_ch/para_pi` 段锚（后端验证 `para_pi` 在界且该行逐字含 `quote`，`vocab_revisit` 与 `note-preview` 复核同一行，Notes 收到匹配的 `para_index` 与 `source.quote`；`source_verified` 省略默认 0，显式 `source_verified:1` 核验不过返回 `source_verify_failed`）。PDF 选区沿用 `pdf-host.js:proposal()` + `pdf_range(...,"verify",...)` 复核给查词 `source_verified:true`，非 canonical reader-locator 故 PDF 存来源关闭。写 Notes 走 `fp_note_capture`（quote ≤256 字符、locator ≤1024 字节，超限本地 `note_source_limit` 拒绝）；脚注无法反查允许临时查词（`source_verified:false`）且后端拒绝写来源/Notes（`source_unverified`） |
| 词典导入预算与事务 | 文件组总字节 ≤256 MiB；词条 ≤2,000,000；单词条释义原文 ≤512 KiB；单解压块 ≤64 MiB（超限分别 `dict_size_limit`、`entry_too_large`、`dict_block_limit`）。StarDict 缺 `.ifo`/`.idx`/`.dict[.dz]` 为 `dict_missing_group`，`.ifo` 非法 `stardict_ifo_invalid`，`idxfilesize` 或偏移/长度越界 `stardict_idx_mismatch`；MDX 头非法 `mdx_header_invalid`，口令加密 `mdx_encrypted_password`，块/校验损坏 `mdx_block_corrupt`，链接环 `mdx_link_loop`。暂存于 `<data>/dictionary-staging/<import_id>`，全量索引解析与校验通过后才原子换名到 `<data>/dictionaries/lib/<dict_id>/` 并提交 `registry.json`；失败清理暂存且原库哈希不变。卸载从注册表禁用/移除并调用 sidecar 清出进程内 MDX 索引缓存（`dict_cache_stats` 可核 `cached_entries` 减少） |
| 词典查询顺序与候选 | `lookup_candidates`：trim 原词 → lower / 首字母大写 / 大写 → 常见英语词形（复数 `-s/-es/-ies`、动词 `-ed/-ing` 及去 `e`、副词 `-ly` 等，按语言过滤）→ 拉丁变音符折叠；原拼写优先于词形，大小写折叠在前。提供方按设置顺序执行、支持仅重试单源（`only_provider`）、禁用/重置；外部调用前必先核授权或持久启用态。条目渲染为纯文本或 DOMParser 白名单标签（无属性、无 `script/iframe/on*`，音频经后端缓存同源 `<audio>`），外部内容只作数据 |
| 网络默认关闭与授权 | `<data>/assist-settings.json` `network_enabled` 默认 `false`；联网提供方默认未启用。授权分持久启用（按 provider，可重置/撤销）与一次性令牌（`grant_consume` 原子改名消费，重放返回 `grant_already_used`）。首次外发确认数据含 `provider`、接收方 host、用途、`text_kind`（`selection` 或 `selection_context`）与**真正要发送的完整文本**及 sha256。`selection_only`（仅发送选区，图 18 默认勾选）只发送 `quote`；语境词典确需前后文时必须显式 `selection_context` 授权，否则后端本地拒绝 `context_not_granted`、零字节外发。`network_enabled=false` 时一切非 loopback 外发在本地拒绝 `network_disabled`（本地 loopback 自定义端点单独开关 `allow_loopback_providers`，默认 false）。loopback 判定经严格 URL authority 解析（仅 http/https、剥除/识别 userinfo 后 host 必须精确等于 `127.0.0.1`/`localhost`/`::1` 且不得带 userinfo，`[::1]` 括号正确解析；`127.0.0.1@<外机>`、`127.0.0.1.evil` 等一律非 loopback）；预览显示 host 复用同一解析器。一次性令牌先核 `.sha` 摘要文件存在再解析字段，损坏 JSON/缺失摘要具名拒绝（`grant_corrupt`/`grant_payload_mismatch`）绝不 panic 断连 |
| 外部 HTTP 原语 | sidecar `ureq` Agent：timeout 原语 clamp 1000..20000ms（默认词典 8000ms、翻译配置层同限）、响应体上限 2 MiB（TTS 音频 32 MiB）；**重定向不自动跟随（`redirects(0)`）**——3xx 交回上层按非成功状态处理，防止获准 loopback/主机请求经跨主机 302 跳到未授权地址外发正文；错误分类 `network_timeout`/`network_error`/`http_status`/`body_limit`，非 2xx 不抛未捕获异常 |
| 翻译与双语 | 提供商单独存 `src_lang`/`tgt_lang`（逐书记住）、`model`、`prompt_template`、`monthly_char_limit`（0=不按本地额度截断，上游 `quotaFinished` 或 HTTP 429/quota 文案触发 `quota_exhausted`）、`timeout_ms`、`usage_chars/usage_month`。结果缓存键 `sha256("017-tr-v1|"+provider_id+"|"+model+"|"+src+"|"+tgt+"|"+sha256(text))`，缓存于 `<data>/assist-cache/tr/<key>.json`（读时校验内部 sha，损坏即弃旧重取并记 `cache_rebuilt`）。限额或失败时保留原文与问题、返回已译部分及未完成 id 列表，**绝不暗中切换供应商**；重试只提交指定失败段 id。双语正文/目录跳过 `pre/code/math/.katex/script/style`；正文译段用原块元素的 `data-assist-trans` 属性 + CSS `::after { content: attr(data-assist-trans); display:block; }` 独立显示（零新增 DOM 元素节点、不改 CFI、不进 DOM 选区与 `textContent` 搜索、原文从不隐藏），切换语言/关闭/切章清空属性与临时样式；PDF 固定版式用 `pdf-host` 内旁栏 `data-pdf-assist-trans` 呈现，不改文字层 |
| 防剧透问答与语境 | 默认取证上限 `max_chapter = current_chapter`（1 基，夹在 `1..=chapter_count`），无已保存进度（`progress_ch_of<=0`）时默认读者在章 1 故 `max_chapter` 夹紧为 1；有进度记录时夹在 `min(current_chapter, 进度章)`；合法 `scope_token` 在 `book_id` 匹配且 `max_chapter_allowed` 有效时生效并夹在 `1..=chapter_count`，损坏令牌文件忽略不生效；且**只检索 `chapter <= max_chapter` 的章缓存正文**（不为提示而扫描未读章）；检索审计日志记录 `max_chapter`、`chapters_searched`、`chunk_count`、各块 sha256。引用逐条回验 `quote` 在该章出现、上下文/位次匹配且 `locator_verify_core == ""`，失配丢弃并计 `dropped_citations`。无证据返回 `has_evidence:false` 与具名无依据提示（可显式确认扩大范围，用户显式确认端点 `expand_scope` 才允许超进度范围）。问答零 Notes 写入（模块不调用任何 `fp_note_*` 写接口）。`use_llm=1` 问答 LLM 外发携带检索引文上下文，须按 `selection_context` 粒度授权；未授权/网络关闭/请求失败时保留原文 extractive 答案并返回合法 JSON `llm_check`（具名原因字符串或 `llm_checked` 对象，绝不出坏 JSON）且零外发。语境词典取选区前后各 ≤600 字符构造 `before/after`，优先走获准语境提供方，未授权/离线时返回本地词典释义+原句上下文并标 `context_mode:"local_offline"` |
| 朗读会话与缓存 | 播放以单调 `assist_gen` 隔离回调；句锚 `{sentence_id, spine_index, sentence_index, quote, context_before, context_after, occurrence, cfi}` 以原文句为准。发音替换（词→读法映射表）、跳过括号文本、双语朗读（原文/译文/双语交替）只改变音频输入文本，不改句锚或 CFI。TTS 缓存键含 `book_id+source_hash+voice_id+rate+engine_version+sha256(audio_text)`，落盘 `<data>/assist-tts-cache/<key>.wav` 并伴随 `<key>.sha`；读取时重算 sha 不符或 RIFF/非静音校验失败即删缓存重合成并返回 `cache_rebuilt:true`。本地语速通过 `playbackRate` 即时生效。句首在 `<audio>` `playing` 实际触发时记 `last_spoken` 并持久化 `<data>/read-aloud/<book_id>.json`（冷重启可读回恢复），临时高亮用独立 Overlayer key（不落批注、不改 CFI）并同时重绘；睡眠计时支持秒数（`sleep_seconds`）与本句结束（`sleep_after_sentence`），触发即完全停止并清计时器。切书先停播、清声道 src、`load()`、清定时器与 Overlayer 高亮、递增 `assist_gen`。章离线下载仅当源 `allow_download=true` 开放，逐句 `.part` 校验后原子发布 `complete:true` 清单，未完成绝不标离线可用 |
| 生词卡与 Notes 意图 | 存储 `<data>/vocabulary.json`（`version:1`，`write_with_backup` 原子写）。卡身份键 `(lang, lemma_lower, sense_key)`（`sense_key` 为规范化首义项或显式义项标签，故「同词异义」可分卡、「按语言、原形、义项来源去重」成立）；例句按 `(card_id, book_id, source_hash, locator_or_occurrence)` 去重，不同出处同词追加例句（`examples` 多条可追溯）。复习字段 `level/due_at/reviews/last_grade` 独立于摘录持久化，`again`/`good` 立即落盘冷重开可读。`vocab_add` 的 `source_verified` 省略默认 0；显式 `source_verified=1` 必须经真实来源核验（EPUB `ac_verify_locator` 含 quote 一致、PDF `pdf_source_ok`、TXT `para_pi` 行级含 `quote`），不一致返回 `source_verify_failed` 不落假已核验卡；`format` 如实记录书籍格式。回书中先按来源类型复核（EPUB canonical 定位器、PDF 原件复核、TXT 同 `para_pi` 行含 `quote` 且 `source_hash` 一致），`source_hash` 或行/上下文不符返回 `needs_relocate:true` 并保留原句摘录。写 Notes 前必须先生成预览（原文与译文/词义分栏文本、source 预览与 `intent_id`），未确认零 Notes 调用；确认后把 `operation_id`（每保存意图持久于 `<data>/vocab-note-intents.json`，重启不变）在首次发送前落盘，调用 `fp_note_capture`（新 `attempt_id` 每次），`notes_unreachable` 记 `pending` 可重试；重试沿用同一 `operation_id` 并先用 `fp_note_receipt` 对账，确保 Notes 侧至多一条。预览与正文均标注译文/AI 摘要归属，Notes 七键 `source` 仍只含原文来源 |
| 查询/播放并发隔离 | 后端 sidecar `Mutex` 状态表按 `(session_id, action_group)` 维护 `max_sel_seq` 与 `active_request_id`；新选区使 `sel_seq` 递增，`sel_seq < max_sel_seq` 的旧请求返回 `stale_request` 且不覆盖最近结果文件。取消动作将 `request_id` 加入有界取消集（上限 1024），HTTP 请求完成前再查取消位。前端亦核对 `activeReqId` 与 `selSeq` 双丢弃迟到响应。切书/关闭面板触发取消并清空旧临时 UI |

### plan_revision 2 修订说明（2026-12-24 · 响应 r1 独立终审）

r1 终审（`reviewed_commit=c0f3391b…`，`verdict: needs_fix`）指出 §5 冻结表若干字面与基线核心能力/实测边界不一致且属于实质合同变化，不能只凭 SD 注释放行。经主代理核对，采用正式 Plan 修订将 `plan_revision` 由 `1` 升为 `2`，§5 表格与 §6 车道条款已在上方正文就地更新为当前唯一有效合同。修订要点：① TXT 查词来源锚由基线不支持的 `txt_range`（经 `locator_verify_core`）明确为经章内出现序窗口核验的 `txt_para`（查词复核），TXT 写 Notes 使用真实核验的 `para_ch/para_pi` 段锚（段行逐字含 `quote` 且 revisit/preview 同口径复核），EPUB 问答引文明确使用比原 `assist_anchor` 更强的真实 `epub_range` CFI；② MDX LZO 由「自写支持+真实样本核对」修订为具名拒绝 `mdx_compress_unsupported`（无真实 LZO 样本），并明确 `Encrypted` 支持 `0`/`2`、口令位拒绝与无 `.mdd`；③ MediaWiki 明确本地夹具正向叶未执行、`需复验`；④ HTTP 原语重定向由 `≤3` 改为 `redirects(0)` 防跨主机跳转绕过外发授权，timeout clamp 落实 1000..20000ms；⑤ 补入 loopback 严格 authority 解析（禁 userinfo 冒充）、`pch=0` 默认第 1 章夹紧、QA `use_llm` `selection_context` 粒度与失败合法 JSON 降级、生词 `source_verified` 默认 0 与真实核验要求。代码层同时修复 r1 F-01～F-06 根因（非仅修订文本）：userinfo 绕过、QA `llm_info` 坏 JSON、生词假段锚/默认值、`V-04a` 非法进度夹具与静默未断言、`V-06d` 超时余量及损坏 grant/scope 文件 panic。修订后重跑官方完整预构建与双端全 36 叶正式批并重新固化全部证据，交 r2 独立复审（`plan_revision: 2` 绑定）。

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
- [x] T-01 · work · 依 T-00。接入 `showSelBar`、脚注、PDF 选区与来源复核，验证改选和撤销。V-01，AC-01。
- [ ] T-02 · work · 依 T-01。实现 `dictionaries.at` 及查词、词库管理，读回索引与离线结果。V-02，AC-01。
- [ ] T-03 · work · 依 T-01。实现 `translation.at` 和 `reading_query.at`，核验双语及带出处的问答。V-03～04，AC-02。
- [x] T-04 · work · 依 T-01，录音联测依 016 配对接口。完成 `read_aloud.at`、跟随、计时和释放。V-05，AC-03。
- [ ] T-05 · work · 依 T-02、T-03。贯通 `vocabulary.at`、复习和 `fp_note_capture`。V-06，AC-04。
- [ ] T-06 · work · 依 T-04、T-05。双端冻结版本复跑，记录图文和未覆盖行，准备 SD-01～04。V-01～07，AC-01～04。
- [ ] T-07 · review · 依 T-06。停止实施写入，在同一工作树独立复演并形成 `docs/reviews/reader-017-r1.md`。AC-05。
- [ ] T-08 · merge · 依 T-07 通过。核验合入组合、更新交付文档，记录提交并归档。AC-06。
- [ ] T-09 · merge · 依 T-08。核主干、留存具名证据并按 `wt-guard` 保护检查清理工作树与 scratch。AC-06。

## 9. 复审记录

- 2026-12-24 · stage: work | plan_id: READER-017 | plan_revision: 1 | task: T-00（进行中探针与合同冻结） | outcome: progress | worktree=`D:/autostack/.wt/reader-017/auto-reader`，branch=`codex/reader-017-dev`，实际基线 `e2dd062`（原 `base_commit=ed89488` 溯源保留）；`total_steps` 由 9 调整为 10（按 015/016 先例增列 T-09 保护清理步，可执行合同不变）。已完成：46 处 Readest 固定提交行号核验（全中，JSON 证据在 `plan-artifacts/reader-017/t00/`）；WinRT 6 声音/10～40ms WAV/PCM 非静音与 `MediaDevice` 默认输出端点探针通过；`windows=0.58.0`、`flate2=1.1.10`、`ureq=2.12.1` 离线 cargo 编译通过且 `ureq` HTTPS 实调 Free Dictionary API（200）与 MyMemory（200 真实中文译文）；Chromium headless `speechSynthesis` 声音数=0；Wikipedia/Wiktionary 直连超时如实登记；词典/翻译/授权/句锚/生词意图/并发隔离预算与错误码冻结于 §5 T-00 表。机器占用检查：启动时无其他 cargo/rustc/测试进程。待 T-00 收尾项：预构建 `delivery.json` 生成后在真实 AV WebView2 与 Chromium 内核对 `<audio>` WAV 播放与 016 配对音轨流交接。

- stage: new | plan_id: READER-017 | plan_revision: 1 | outcome: pass | next: work T-00。依据七计划讨论、先生成再引用的界面要求、Reader `ed89488` 与 Readest `3cc39ad7` 起草。仅完成草案，尚无产品验收结果。

## 10. 待澄清事项

- T-00 由 Reader 与宿主负责人核实两端系统语音及独占播放能力，提交可听样本和切换记录后确定支持项。缺宿主接口时先交接依赖，词典与本地复习可继续。
- 外部服务由 Reader 负责人登记许可、配额、离线策略和测试凭据来源。真实计费或真实数据外发由产品负责人确认后才启用。缺配置保留受限结论，不降低成功验收要求。
- 016 负责人提供配对版本、章节时间轴及失效样例后解锁录音联测。新的词典容器按解码能力逐个决定，未通过样本不得列为可导入。

- 2026-12-24 · stage: work | plan_id: READER-017 | plan_revision: 1 | task: T-00 | outcome: pass | next: T-01。T-00 冻结项全部收口：46 处 Readest 固定提交行号命中、WinRT 6 声音/RIFF WAV/输出端点探针、词典/翻译/授权/句锚/生词意图/并发隔离预算与错误码冻结于 §5 表；外部真实服务可达边界（Wikipedia/Wiktionary 直连超时、测试期 FreeDict 媒体音频路径上游 404）与 `loopback_openai_compatible` 模拟端点均登记于 SD-01 §10 与报告，合同未放宽。
- 2026-12-24 · stage: work | plan_id: READER-017 | plan_revision: 1 | task: T-01 | outcome: pass | next: T-02。范围 V-01（AC-01）。`showSelBar` 浮条查词/翻译/朗读、重复句第 2 处 CFI/occurrence、原生 `reader-rich` 脚注弹窗挂接临时查词（`data-footnote-popup`、未核验 `source_unverified` 与禁用存来源）、PDF `pdf_range` 复核、TXT `txt_para` 章内窗口核验（与冻结表 `txt_range` 字面差异在 SD-01 §2 和报告 §11 明示）、扫描纯图页 `no_text` 不造文字与 `stale_request` 并发隔离均已实现并实测。
- 2026-12-24 · stage: work | plan_id: READER-017 | plan_revision: 1 | task: T-02 | outcome: pass | next: T-03。范围 V-02（AC-01）。`dictionaries.at` 导入事务/注册表/候选/多源顺序/单源重试/发音白名单代理与设置页四卡完成；StarDict/DictZip 与 MDX（含 `Encrypted=2`、外部 `eng-nld` 与 Longman 真实样本）通过，5 类非首批容器具名 `dict_container_unsupported`，网络默认 0 与一次性令牌精确绑定（url+body sha、`text_kind`、`grant_already_used`）实证。
- 2026-12-24 · stage: work | plan_id: READER-017 | plan_revision: 1 | task: T-03 | outcome: pass | next: T-04。范围 V-03～V-04（AC-02）。`translation.at`（MyMemory 真实外部 + `custom_openai` loopback 兼容端点、模板/额度门/缓存 sha 重建/取消及 HTTP 阻塞原语 `block_in_place` 并发根修）与 `reading_query.at`（进度裁剪/审计/CFI 引文核验/二次确认 `scope_token`）及语境 `selection_context` 授权完成；双语 `data-assist-trans` 零新增 DOM 隔离显示、原文与 CFI 不变。
- 2026-12-24 · stage: work | plan_id: READER-017 | plan_revision: 1 | task: T-04 | outcome: pass | next: T-05。范围 V-05（AC-03）。WinRT 系统离线 WAV + `<audio>` 真实播放/倍速/句锚持久化冷重启恢复/睡眠定时/`pron_map`/跳括号/坏缓存重建/三态具名失败零假播放与 016 配对音轨 Range 流式交接、离线章原子清单与 `download_capability_disabled` 完成。
- 2026-12-24 · stage: work | plan_id: READER-017 | plan_revision: 1 | task: T-05 | outcome: pass | next: T-06。范围 V-06（AC-04）。`vocabulary.at` 去重/异义分卡/多出处/复习冷重启/修订 `needs_relocate` 保留摘录与预览确认分栏（`【原文】`+`【词义/译文】`）、先 `fp_note_receipt` 后 `fp_note_capture` 的持久 `operation_id` 幂等对账完成；真实 Notes 上游 + Relay 503 歧义注入重试对账 Notes 恰 1 条且 `source.quote` 仅原文。
- 2026-12-24 · stage: work | plan_id: READER-017 | plan_revision: 1 | task: T-06 | outcome: execution_done | work_tasks: 7/7 (T-00..T-06 complete) | current_step: 7 / total_steps: 10 | next: T-07 final independent review。worktree=`D:/autostack/.wt/reader-017/auto-reader`，branch=`codex/reader-017-dev`，实际基线 `e2dd062`（原 `base_commit=ed89488` 溯源保留），work 交接 HEAD=`c0f3391b820e27dbd32f75705c1dc487ef927ede`（含实现、测试、SD-01～04、ownership、报告与固化双端证据，工作树 `git status` 干净）。 正式完整预构建：`prepare_assisted_build.py --sync`（无 `--skip-seed` 全量含新 `gen-vue`、dev cargo、Vite、seed 与 AV 路由预编译，预构建进程总墙钟 468.468s；`timings_seconds` gen_vue 202.779s / cargo_dev 13.306s / vite_dev 16.234s；AV `ace.prepared` 源码戳一致）。正式统一双端 `verify_assisted_reading.py`（官方 `a01-delivery.json` 完整 36 叶无筛选，`script_sha256=ecdf95aa43d91bf8c7770befcfc7da2f33d6d0d5cfc7cf38da2a6f51c07709da`、`harness_sha256=0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`、`inputs_sha256=f839d4c61078e0d191c709e1383b0f0234e7db67977f70d4535f8f254c4d5d6e`、`binary_sha256=a783998d6883c2268618994a5e17c52e0ad133f71436003a82531a8bbfb5d61c` 两端完全一致）：`vue` 36/36 PASS（7 父组全 PASS、not_run=0、最大外层叶 4.9593s、统一总墙钟 88.241s、批前 `resource_wait_s=0.038s`），`vm` 36/36 PASS（7 父组全 PASS、not_run=0、最大外层叶 7.9684s、统一总墙钟 164.636s、批前 `resource_wait_s=0.04s`），两端全部单叶 `outer_wall_s <= 10.000s`，两轨独立目录回放 `--collect` 均 exit=0，`--self-test` 9 项反例全 PASS。日测体内零 cargo/rustc/gen-vue/vite。 旧回归按计划 §6 原样尝试 `verify_notebook_interop.py`（脚本零改动）：当前工具链 Windows 已退役其硬编码的 `auto run -r vm`（实测 exit code 2、0.013s，`ace.ui/vm-retired: use -r av on Windows`）与 `--server=vm`（离线 pnpm store 验证通过后仍报 `ace.backend/vm-retired: AUTO_BACKEND_IMPL=vm is retired on Windows`），按 `auto-man/docs/specs/cli/windows-run-renderers.md` 禁止回退/隐式替换，原矩阵 N-01～N-05 未执行（记为未执行/阻断而非 PASS 或实测 SKIP；脚本预置历史 SKIP 规则原文摘录附于证据 `evidence-meta.json` 供范围核对）。按 016 已归档先例（`verify_epub_product.py` 等退役 `auto run -r vm` 车道登记后以预构建组覆盖并经 r2 pass），受影响面以预构建 `--inputs` 零构建车道覆盖：`verify_reading_preferences.py` 与 `verify_document_formats.py` 双端——prefs-vue exit 0 status=None 分布 `{"PASS": 28}` 车道墙钟 50.735s；prefs-vm exit 0 status=None 分布 `{"PASS": 28}` 车道墙钟 57.064s；docfmt-vue exit 0 status=PASS 分布 `{"expected": 27, "receipts": 27, "pass": 27, "fail": 0, "not_run": 0}` 车道墙钟 138.276s；docfmt-vm exit 1 status=FAIL 分布 `{"expected": 27, "receipts": 27, "pass": 25, "fail": 2, "not_run": 0}` 车道墙钟 206.523s；docfmt-vm-full2（完整重跑） exit 1 status=FAIL 分布 `{"expected": 27, "receipts": 27, "pass": 25, "fail": 2, "not_run": 0}` 车道墙钟 160.267s。详见工作树 `docs/reports/reader-017.md`（§5 逐叶、§9 退役登记与替代回归明细）与 `docs/plans/evidence/017/`。待 review 门：AC-05 独立终审（含裁定上述退役登记与替代覆盖）；待 merge 门：AC-06 合并复验、`roadmap-v0.6.md`（保留用户 WIP）与归档/导航/ownership 链接发布、`wt-guard` 保护清理。

- 2026-12-24 · stage: review | review_scope: final | plan_id: READER-017 | plan_revision: 1 | outcome: needs_fix | reviewed_commit: c0f3391b820e27dbd32f75705c1dc487ef927ede | review_doc: `docs/reviews/reader-017-r1.md` @ `88cbe1af2841580e220ab0886bb90111c98ce42c` | affected: AC-01～AC-05（重点 AC-02 网络总开关与 QA、AC-04 Notes 来源/回访；T-00/T-02/T-03/T-05/T-06 reopen，T-01/T-04 暂保留 `[x]`，work_tasks 重算 2/7、current_step 0；T-08/T-09 与 AC-06 仍留 merge） | reviewer: Kimi Code 独立 reviewer 子代理（独立上下文，非实现会话） | next: status 回 executing，bounded repair 修复 F-01 is_loopback_url userinfo 误判绕过 network_enabled=0、F-02 use_llm=1 未授权 llm_info 坏 JSON、F-03 vocab_add source_verified 默认 1/para_pi 不核验致假段锚写 Notes 且即时 needs_relocate、F-04 V-04a 进度写入非法枚举静默失败与 pch=0 回退直搜未读章，保留 reviewer V-06d 首跑 outer 10.3499s 超线记录（重测 7.9884s）后重跑干净完整双轨 ≤10s；T-00 txt_range/txt_para、LZO、MediaWiki 夹具等冻结字面差异由主代理走正式 Plan 修订（bump plan_revision 并重新绑定受影响证据）或按原字面补齐。reviewer 亲跑全量 vue 36/36 PASS（max 4.2164s、wall 88.794s、resource_wait 130.436s）、全量 vm 35/36 collector PASS（V-06d 10.3499s、wall 178.24s、resource_wait 26.512s）；旧 verify_notebook_interop.py 退役车道处理裁定非阻断；docfmt-vm 非 PASS 叶经 reviewer 4 叶 5 次定向复跑全 PASS 且 ≤8.408s（016 超时/瞬时计数裁定非阻断）。

- 2026-12-24 · stage: revision | plan_id: READER-017 | plan_revision: 2 (from 1) | outcome: contract_revision_for_review | next: bounded repair verification + full official prebuild + fresh dual-profile formal runs, then r2 review with new `reviewed_commit` | reason: r1 `needs_fix`（`c0f3391b…`，Review `docs/reviews/reader-017-r1.md` @ `88cbe1af…`）要求 F-01～F-06 代码修复与 `txt_range`/`txt_para`、LZO、MediaWiki 夹具、HTTP 重定向、QA 引文/段锚字面差异走正式 Plan 修订重绑证据；本次仅修订上述列明条款并同步执行代码根修，AC-01～AC-06 编号与分母、`total_steps: 10` 不变，`status` 暂保持 `executing` 待修复正式证据完成后回 `execution_done`。
