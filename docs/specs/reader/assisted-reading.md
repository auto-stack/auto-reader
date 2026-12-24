# Spec：智能辅助阅读（READER-017 SD-01）

状态：current-state · 2026-12-24 · 主责计划 [READER-017](../../plans/017-assisted-reading.md)。保留 [epub-engine-reading](epub-engine-reading.md)、[notes-featurepack-host](notes-featurepack-host.md)、[readest-interface-parity](readest-interface-parity.md)、[pdf-reading](pdf-reading.md) 与 [audiobook-pairing](audiobook-pairing.md) 的既有边界；本文给出助读子系统当前实现的状态、预算、授权、失败与来源契约。

## 1. 范围与模块归属

- 后端助读模块：`src/back/assist_common.at`（公共锚/窗口/引擎桥/来源辅助）、`assist_settings.at`（`assist-settings.json` 设置与一次性授权）、`dictionaries.at`（词典导入事务/注册表/多源查词/候选/发音代理）、`translation.at`（翻译配置/额度/缓存/批次/取消/双语块与语境词典）、`reading_query.at`（防剧透检索/引文核验/范围令牌/审计）、`vocabulary.at`（生词卡/复习/来源重定位/Notes 预览与意图）、`assist_hub.at`（locator 构造、PDF 核验、助读命令队列、TTS/缓存/离线下载/播放状态与 016 配对计划读面）。
- Rust sidecar 桥：`src/back/reader_assist/engine.rs` 经后端 `assist_engine(op, a, b)` 调用，负责 StarDict/MDX 解析与索引缓存、词典二进制/压缩块读取、MD5/RIPEMD-128 密钥派生、`@@@LINK` 跳转、WinRT `Windows.Media.SpeechSynthesis` 合成、WAV/RIFF 与 sha 校验、`ureq` HTTP 原语、文件暂存/原子改名、定位 CFI 计算与请求/授权令牌状态表。词法范围之外的高内存解析不在前端执行。
- HTTP 面：`src/back/api.at` 注册 `/api/reader/assist/*`（`#[api]` POST `input_json` 包裹或 preview/取消/note-save 扁平字段，GET query 由 api codegen 生成，不手写覆盖 `api.rs`）。封装错误统一 `{ok:false, code, message}` 或 `fp_err` `{ok:false, err_code, err_detail}`，调用方不得对 `null` 直接拼接字符串。
- 前端表面：`src/assets/engine-assets/assist-engine-017.js`（EPUB `native-host.html` 与 PDF `pdf-host.html` 助读面板、选区动作、脚注挂接、双语伪元素层、TTS `<audio>` 会话、命令轮询 `pollOnce` 与释放）；`src/front/pages/reading_page.at`（阅读壳助读抽屉：查词/问答/朗读/生词四 tab 与预览确认、二次确认扩范围）；`src/front/pages/settings.at`（助读四卡：本地词典、在线授权、翻译额度、语音试听）。
- 与相邻计划的边界：阅读壳与显示偏好归 015；EPUB 正文与批注定位合同归 007/015；PDF 页文字与定位权威归 012/016；有声书配对存储与音轨流端点归 016，017 只消费配对清单与 `/api/reader/audio/stream` 播放；共享笔记正文与修订归 Notes，Reader 只走宿主 `fp_note_capture`/`fp_note_receipt`；跨设备同步队列与移动端平台核验归 020/021。

## 2. 选区、来源复核、并发隔离与临时查词

- 动作身份：选区/查词/语境请求携带 `session_id`、`book_id`、`source_hash`、`sel_seq`、`request_id`。sidecar 按 `(session_id, action_group)` 槽位记录 `max_sel_seq` 与 `active_request_id`；`sel_seq < max_sel_seq` 的旧请求返回 `stale_request` 且不写最近结果文件，前端同时核对 `activeReqId` 与 `selSeq` 丢弃迟到响应（`V-01f`）。取消按 `request_id`/`batch_id` 进有界取消集（上限 1024）。
- 选区临时查词输入：trim 后非空（空或纯图页无文字返回 `no_text`），上限 2048 个 Unicode 字符（sidecar `char_len` 精确按 `chars().count()` 计，超限 `quote_too_long`；不按字节数误判 CJK）。
- EPUB 来源：沿用 `reader_locator_select` 会话提案（只接受匹配会话且序号未落后的提案）→ 后端 `ac_build_anchor_json` 以 foliate DOM 文本重算 `epubcfi` → `locator_verify_core` 与 `locator_verify_str`（含 CFI 深度核验 `cfi_deep_err`）。query 与 locator 原书 quote 不逐字一致返回 `source_verified:false` 且 `source_verify_reason:"quote_mismatch"`，`source_hash` 不符亦关闭存来源。通过核验时 `source_verified:true, save_source_enabled:true`。
- PDF 来源：`pdf-host.js:proposal()` 单页逐字范围（≤256 字节、去首尾空白限制沿用 012）经 `pdfRangeFetch('resolve')` 与 `/api/reader/assist/pdf/verify`（`pdf_range(..., "verify", ...)`）原件复核；`/lookup` 对 PDF 书用请求会话 `session_id` 再执行 `pdf_range("verify")` 并比对 `quote`，通过则 `source_verified:true`。因 PDF range 值不是 reader-locator v1 canonical 文档，`locator_verify_core` 不背书，故 `save_source_enabled:false`，UI 禁用「加入生词本/写笔记」（宁缺毋假，不把 PDF 临时值当 EPUB 锚写入 Notes）。纯图页/未映射选区 `proposal()` 返回空并禁查词按钮。
- 脚注来源：脚注文本不是原书正文同位置逐字选区，脚注弹窗内临时查词传 `locator_json=""` → `source_verified:false, save_source_enabled:false`（`临时查词 · 禁用存来源`）。UI 禁用加生词与写笔记按钮；后端 `vocab/note-preview` 对 `source_verified=0` 的例句返回 `source_unverified`。
- TXT 段落来源（与 §5 冻结表的字面差异如实登记）：使用助读作用域 `kind="txt_para"`（`book_id`、`source_hash`、`chapter`、`occurrence`、`quote`、`before`、`after`），由 `ac_verify_locator` 在受管章正文重算第 `occurrence` 次出现的 `ac_window_at` 前后文窗口并逐字比对，`source_hash` 或上下文/位次篡改返回源错误或 `needs_relocate: txt_para context mismatch`，通过时查词 `source_verified:true`。基线 `jsonx.at:valid_ann_locator` 白名单与 `locator_verify_core` 的 `spine_href_of` 不支持 `txt` 文本定位器（冻结表所写的 `kind="txt_range"` 无法通过基线核心核验），故 TXT `txt_para` 不作 canonical reader-locator 写 Notes，`save_source_enabled:false`；TXT 原生段锚（`chapter_number`/`paragraph_index`/`para_text`）归 `library.at` 阅读状态合同。此项在 `ownership.md` 与交付报告中标为未完全覆盖边界，不冒充完整。

## 3. 词典容器、导入事务与查询

- 首批可导入：`stardict`（`.ifo` + `.idx` + `.dict` 或 `.dict.dz`，DictZip 经 sidecar 解压）与 `mdict`（MDX/MDD 索引词条，无口令密钥派生支持 `Encrypted="1"` 与 `Encrypted="2"`，外部真实 `Encrypted="2"` Longman 样本实测导入与查词；设口令样本具名 `mdx_encrypted_password`）。支持 `@@@LINK` 内部跳转并做跳数/环检测（`mdx_link_loop`）。
- 非首批容器与压缩：DICT/dictd（无 `.ifo` 的 `.index+.dict` 组）、SLOB、BGL、Yomitan（zip 内 `index.json` 特征）、rdict 各自按字节/结构探测后返回 `dict_container_unsupported` 并带 `container`（`dictd|slob|bgl|yomitan|rdict`）与原因，绝不伪装导入成功。MDX 压缩类型 LZO（`comp_type=1`）无真实 LZO 压缩样本可验，具名拒绝 `mdx_compress_unsupported`（`comp_type:1`）——**未用真实 LZO 样本做正向解压验证**。Windows 系统词典入口隐藏且后端返回 `system_dict_unsupported`（`platform:"windows"`），macOS/iOS/Android 平台词典未在目标设备验证（见 `ownership.md` C05-003）。
- 导入预算与事务：文件组总字节 ≤256 MiB（268,435,456 B）、词条数 ≤2,000,000、单词条释义 ≤512 KiB（524,288 B）、单解压块 ≤64 MiB（67,108,864 B），超限分别为 `dict_size_limit`/`entry_too_large`/`dict_block_limit`。StarDict 缺文件 `dict_missing_group`、`.ifo` 非法 `stardict_ifo_invalid`、`idxfilesize`/索引越界 `stardict_idx_mismatch`、词库损坏 `stardict_dict_corrupt`；MDX 头/块错误走对应具名码。
- 事务与卸载：先复制到 `<data>/dictionary-staging/<import_id>`（目标已存在 `staging_exists`，路径越界 `unsafe_path`），全量索引/结构校验通过才原子换名到 `<data>/dictionaries/lib/<dict_id>/` 并原子更新 `registry.json`（`write_with_backup`）。失败清理暂存且原注册表 SHA-256 不变（返回 `registry_unchanged:true`）。卸载/删除词典移除注册表项与受管副本、保留用户原始源文件，并调用 `dict_unload` 释放 sidecar 内 MDX/StarDict 缓存（`dict_cache_stats` 的 `cached_entries` 下降可核）。查询/注册表写入失败不留下半注册条目（`registry_write_failed`）。
- 查询顺序与候选：`dict_candidates_json` 原词 trim → lower / 首字母大写 / 全大写 → 常见英语词形（复数 `-s/-es/-ies`、动词 `-ed/-ing` 及去 `e`、副词 `-ly` 等，按语言过滤）→ 拉丁变音符折叠；原拼写与精确形优先。`online_order_json` 控制提供方顺序，`only_provider` 支持仅重试单源。`!any_found` 时 `suggestions_for` 返回候选词，前端 `[data-suggest-word]` 按钮点击后以该词重新查词。禁用某源或关闭网络总开关后本地词典仍离线可查。
- 条目渲染与发音：词条 HTML 经 DOMParser 白名单净化为纯文本/安全标签（剥 `script/iframe/style` 与 `on*`/危险属性），外部内容只作数据。在线发音音频只从 `https://api.dictionaryapi.dev/` 前缀经 `/api/reader/assist/dict-audio` 拉取：其它域直接拒绝（非 200），白名单 URL 先过 `authorize_request` 再经 `http_save_file` 下载（上游非 2xx 返回失败不落 `.mp3`，不把 404 HTML 当音频），落盘 `<data>/assist-tts-cache/dict-audio/<sha>.mp3` 后以 `audio/mpeg` 同源服务。**实测环境边界**：本次交付验证期间 `api.dictionaryapi.dev` 词条 JSON 正常（`brook` 等 200 返回 `audio_url`），但其 `/media/pronunciations/` 音频 URL 对多个常见词均返回上游 404，故正向发音播放验证了白名单拦截、缓存命中服务与上游实时状态如实记录，未冒称上游实时音频 200。

## 4. 网络默认关闭与精确授权

- `<data>/assist-settings.json`：`network_enabled` 默认 0，各在线词典/翻译持久 flag（`free_dict_enabled`、`youdao_dict_enabled`、`baidu_baike_enabled`、`mymemory_enabled` 等）默认 0，`allow_loopback_providers` 默认 false。`/settings/reset-network` 将网络总开关复位关闭；复位后在线查询返回 `network_disabled`/`provider_not_authorized` 且 `external_sent:false`。
- 持久启用模式：按 provider 独立 flag（`grant_mode:"provider_flag"`），撤销或关总开关立即生效，不需要每次弹窗。
- 一次性令牌模式：预览端点（`consent/preview-dict`、`consent/preview-translate` 等）返回 `grant_id`（`g-` 前缀）及 `provider`、接收方 host、用途、`text_kind` 与完整请求内容。令牌文件落 `<data>/assist-grants/<grant_id>.json` 并伴随 `.sha` 完整性哈希；`authorize_request` 校验：
  - 非 loopback 且 `network_enabled=0` → `network_disabled`（`network_sent:false`，零外发）；loopback 且 `allow_loopback_providers=0` 且无有效令牌 → `loopback_disabled`；
  - `grant_id` 格式非法 → `bad_grant_id`；令牌文件已被消费或不存在 → `grant_already_used`；
  - 请求 `provider` 与令牌不一致 → `grant_provider_mismatch`；
  - 令牌 `text_kind == "selection"` 但调用方为 `selection_context` → `context_not_granted`（仅发选区授权不含前后文）；
  - `sha256(url + "\n" + body)` 与预览 `request_sha256` 不符 → `grant_request_mismatch`；
  - 通过后调用 sidecar `grant_consume` 原子改名消费并核 `.sha`，消费失败/并发重复消费返回 `grant_already_used`（原子语义保证同一令牌至多成功外发一次，`V-02c`）。
- 网页模板 `web_template`：`{q}` 占位 URL 模板默认 `mode:"open_url"`，返回 `action:"open_external_on_click"` 与构造好的 URL，`external_sent:false`（`V-02c`），由用户显式点击后交由系统打开；不在后台偷抓网页。

## 5. 翻译、双语隔离、额度与取消

- 两个获准服务（费用均 0，证据来源分列）：
  - `mymemory`：MyMemory 公共机器翻译 `https://api.mymemory.translated.net/get`（匿名免费额度，外部真实服务；返回 `responseData.translatedText` 与 `quotaFinished`/`responseStatus`；T-00 与 `V-03a` 实调 200 并拿到中文译文）。`mymemory_enabled` 需显式开启或有效一次性授权。
  - `custom_openai`：OpenAI `/chat/completions` 兼容自定义端点（`co_base_url`、`co_model`、`co_timeout_ms`、自定义 `prompt_template` 模板变量渲染、独立月度字符额度 `co_monthly_char_limit` 与 `co_usage_chars`）。门控测试使用本机 `127.0.0.1` 真实 HTTP 服务器，明确登记 `loopback_openai_compatible`（loopback 模拟服务，不冒充外部商业 LLM，费用 0）；本机 11434/1234/8000 未发现运行中的 Ollama/LM Studio。
  - DeepL / Google / Azure / Yandex 未交付适配，对应 `RDT-C05-009` 保持 `部分实现` 并在 `ownership.md` 写明差距。
- 缓存：键为 `sha256("017-tr-v1|" + provider + "|" + model + "|" + src + "|" + tgt + "|" + sha256(text))`，落 `<data>/assist-cache/tr/<key>.json`，内含 `integrity = sha256("tr-int-v1|" + key + "|" + translated + "|" + provider)`。读取重算不匹配或解析失败即删除坏缓存文件、按未命中重新请求并返回 `cache_rebuilt:true`（`V-03d` 篡改缓存实测重建且重新请求 1 次）。
- 额度门与限流：发送前检查 `monthly_char_limit`（`0` 表示不按本地额度截断），若 `used + 文本长度 > lim` 返回 `quota_exhausted` 且 `external_sent:false`，批次停止且不切源（`V-03c` 实测精确停在 1 个 loopback 请求后不再发送）。HTTP 429、MyMemory `quotaFinished`/`responseStatus` 额度耗尽信号同样映射 `quota_exhausted` 并记录 `batch_stopped_reason:"quota_exhausted"`。失败行返回 `{id, ok:false, code, message}`，`completed_ids`/`failed_ids` 区分已译/未译，支持仅提交失败段重试成功；单句卡片保留原文并显示 `翻译未成功（原文已保留）：<code>` 与「仅重试该段」按钮，重试成功后在同一卡片区显示译文（`V-03e`）。
- 取消与迟到：`translation_cancel` 经 `req_cancel` 将 `batch_id` 加入取消集；批次逐段循环检查 `cc.cancelled` 后停止并记 `batch_stopped_reason:"cancelled"`、剩余段 `pending:true`/`code:"cancelled"`（`V-03d`）。已写成功的磁盘缓存段不受取消影响；关闭/切章清临时译文属性。
- 语言与偏好：逐书记住源/目标语言与开关意图（`translation_book_pref_get/set`），切换服务时更新 `active_provider` 并记录结果，不因错误自动换源。
- 双语显示层：正文译段写在原块元素属性 `data-assist-trans` 上，由注入 CSS `[data-assist-trans]::after { content: attr(data-assist-trans); display:block; ... }` 渲染；失败段写 `data-assist-trans-error`（不覆盖已成功的 `data-assist-trans`）。属性方案**零新增正文 DOM 元素、不进 DOM 选区、不进 `textContent` 搜索、不改 CFI、原文节点从不隐藏**。跳过 `pre, code, math`（含 `.katex`）与 `script/style`、非正文 `aside`（按正文块集合筛选）。目录标题按 TOC 项批量请求并在面板/目录辅助位呈现；PDF 固定版式用 `pdf-host.html` 的 `#assist-pdf-side`（`data-pdf-assist-side`）旁栏与 `[data-pdf-assist-trans]` 呈现，不改 PDF 文字层。切语言/关闭/`assist_clear`/切章移除全部 `data-assist-trans` 与 `data-assist-trans-error` 属性及临时样式。

## 6. 防剧透问答、范围令牌与语境词典

- 取证裁剪：默认 `max_chapter` 为请求 `current_chapter` 夹在 `1..=chapter_count`，且不超过当前阅读进度（无有效 `scope_token` 时）；只为 `chapter <= max_chapter` 的章构造 passage/chunk（块记录 `chapter`、`start_line`、`sha256`），绝不为提示预扫未读章正文。检索审计落盘并经 `GET /api/reader/assist/query/audit?book_id=` 返回 `max_chapter`、`chapters_searched`、`retrieval_input_text` 与 `chunks`；`V-04a` 以未读章独有词校验检索输入零未读章词元。
- 引文核验：每个候选引文用 `ac_build_anchor_json` 生成真实 `epub_range` CFI 定位器，逐条过 `locator_verify_core == ""` 且 `locator.quote` 与候选 `quote` 完全一致才收进 `citations`；失败丢弃并累加 `dropped_citations`。`answer` 的摘录段来自已核验 `citations` 的 `quote`，无证据时 `has_evidence:false, citation_count:0, citations:[]` 并给具名无依据提示与 `can_expand_scope:true`（有未读章时）。引文按钮携带定位回跳原书位置并画临时高亮（不改 CFI/批注）。问答实现不调用任何 `fp_note_*` 写接口，返回 `notes_written:false`（`V-04a` 前后 Notes 条数不变）。
- 扩范围二次确认：未确认直接请求超范围返回 `scope_confirm_required`。显式确认端点 `/api/reader/assist/query/expand`（`confirm:1`，并给 `requested_chapter`）签发 `sg-` 令牌写入 `<data>/assist-scope-grants/<tok>.json`（含 `book_id` 与 `max_chapter_allowed`，文件损坏/他书不匹配不生效）；持有有效 `scope_token` 的查询 `max_chapter` 取 `min(tmax, chapter_count)`（下限 1）。前端「扩范围」按钮只弹二次确认（确认前不重查未读章），点击「确认扩范围」签发令牌后才重新提问并显示引文按钮（`V-04d`）。
- 语境词典：`context_lookup_run` 接收 `word` 与 `before/after`（窗口各裁剪至 ≤600 字节窗口且不越 UTF-8 边界；空词 `no_text`）。在线语境走 `custom_openai` 兼容端点并要求 `text_kind="selection_context"` 授权：`selection` 令牌返回 `context_not_granted` 零请求，`selection_context` 令牌实发 1 次包含前后文的外发请求（`V-04c`）。`mode:"local"` 或未授权自动模式下回退本地词典释义与原句窗口，返回 `context_mode:"local_offline"`、`external_sent:false`、零外发请求。

## 7. 朗读（TTS）、跟读交接与离线下载

- 本地声音：Windows WinRT `Windows.Media.SpeechSynthesis` 系统声音（本机实测 6 个：en-US David/Zira/Mark、zh-CN Huihui/Yaoyao/Kangkang），合成前核 `MediaDevice::GetDefaultAudioRenderId(Default)` 音频输出端点在场（无端点 `audio_device_unavailable`），坏声音在合成/校验阶段返回 `voice_unavailable`。Chromium headless 内 `speechSynthesis.getVoices()` 为 0 属浏览器环境事实，正式朗读以 WinRT WAV + `<audio>` 链路交付而非 Web Speech 空声音。
- 音频输入变换：`tts_audio_text_for` 应用 `pron_map_json`（词→读法）与 `tts_skip_paren`（跳过括号内容）只改 `audio_text`，不改原句锚 `quote`/句 id/CFI。TTS 缓存键为 `sha256("017-tts-v1|local|" + book_id + "|" + source_hash + "|" + voice_id + "|" + rate_x100 + "|winrt-ss-1|" + sha256(audio_text))`，落 `<data>/assist-tts-cache/<key>.wav` 与 `<key>.sha`（`write_with_backup`）；读取经 `tts_verify_cache` 重算 sha 与 RIFF/非静音校验，失败删旧重合成并返回 `cache_rebuilt:true`（`V-05c`）。
- 播放与真状态：后端返回缓存 WAV 文件 URL，由引擎内 `<audio data-assist-audio>` 加载 `/api/reader/assist/tts-audio?...`（或配对音轨流 URL）播放，必须有真实 `playing` 事件且 `currentTime` 推进才记 `state="playing"`。句首 `playing` 写 `last_spoken` 并经 `/api/reader/assist/read-aloud/state` 持久化到 `<data>/read-aloud/<book_id>.json`，冷重启 GET 读回恢复（`V-05b`）。本地语速经 `audio.playbackRate` 即时生效，同时更新 `rate_x100` 状态与后续合成键。
- 失败三态与禁止假播放：`voice_unavailable`（禁用/不存在声音）、`audio_permission_denied`（`<audio>.play()` 抛 `NotAllowedError`）、`audio_device_unavailable`（无默认输出设备）与 `audio_missing`（音频文件缺失、`<audio>` `error`/`NotSupportedError` 或 016 音轨缺失）全部进入 `T.state="error"`、`T.playing=false`、音频 `paused` 且清临时高亮，绝不伪造 `playing`（`V-05e` 用一次性 `NotAllowedError` Promise 拒绝走真实 `handlePlayPromise` 分支 + 坏声音名两类验证）。
- 会话隔离、高亮与计时：单调 `assist_gen` 与 `currentToken` 丢弃旧播放回调；朗读高亮用独立临时绘制层 `[data-assist-hl]`，不写入批注存储（`V-05a`/`V-05b` 批注计数前后不变）。睡眠定时支持秒数 `sleep_seconds` 与本句结束 `sleep_after_sentence`：秒数触发 `stopTts("sleep_timer")` → `T.state="stopped", T.stop_reason="sleep_timer"`，清声道 `src`/`load()`、清计时器与高亮（`V-05b` 在语速 70% 下音频未自然结束前触发验证）。暂停保留当前句高亮，切句/跳句更新句锚，切书先停播并清理定时器与高亮。
- 016 录音旁白交接：`read_aloud_pairing_plan` 只读消费 016 `audio_pairing.at` 冻结清单（`tracks[].track_sha256`、`duration_ms`、`chapters`、`mappings` 与 SMIL `narration.segments`），输出 `paired_segments`/`narration_segments` 供 `source_kind="paired_audio"`/`"narration"` 播放；播放用 `<audio>` `src` 指向既有 Range 流式端点并按 `start_ms`/`end_ms` 定位与推进（`V-05f`），缺轨标记 `missing` 时具名报错并保留原句锚，017 不改写 016 配对文件。
- 离线章下载：`tts_download_chapter` 对非本地源先核自定义语音配置 `allow_download`（非 1 返回 `download_capability_disabled`，`V-05g`）。本地逐句写入 `.part` 并校验 WAV/sha 后原子发布 `<data>/assist-offline-tts/<hash>.json` 清单（`complete:true`）；任一句空文本/合成失败即中止发布且不覆盖旧 `complete:true` 清单，`offline_available` 只在完整清单在场时为 true（`V-05g`）。跨设备音频缓存同步归 020 未交付。
- BYO 自定义语音端点：提供 `tts/custom-config`（`base_url`/`enabled`/`allow_download`）与授权预览入口，当前测试覆盖能力门（未开放下载 `download_capability_disabled`）；BYO 云端 TTS 正向合成播放未在本批实测，对应 `ownership.md` C05-017 保持 `部分实现`。Readest 付费精品语音（C05-016）属商业服务未接入（`范围待定`），系统锁屏/车载后台控制未在移动设备验证（C05-014/015 保持部分或需复验口径）。

## 8. 生词卡、复习与 Notes 预览/幂等意图

- 存储与去重：`<data>/vocabulary.json`（`version:1`，`write_with_backup` 原子写并留 `.bak`）。卡身份 `(lang, lemma_lower, sense_key)`：`sense_key` 取规范化首义项或显式义项标签——同词同义不同书/不同出处合并到同一卡并追加 `examples`，同词异义（不同 `sense_key`）分卡。例句键含 `(card_id, book_id, source_hash, locator_or_occurrence)` 防同源重复追加。复习字段 `level/due_at/reviews/last_grade` 与 `again`/`good` 评分立即原子落盘，冷重启进程后读回保持（`V-06a`）。整个生词增查与复习过程零 Notes 写。
- 来源与重定位：保存例句记录 `source_verified`（1/0）与 `locator_json`（核验通过后的 canonical 定位器）。回书中/复习前 `locator_verify_core` 复核：原书 `source_hash` 变化或上下文被篡改返回 `needs_relocate:true`（附 `reason`）并保留原句 `kept_excerpt`，不误跳新位置；恢复原文后复核重新通过（`V-06c`）。
- Notes 预览确认合同：前端按钮或 API 先调 `vocab/note-preview`（`card_id`, `example_id`），生成带 `【原文】` 与 `【词义/译文】` 分栏的 `preview_text`（译文/释义段标明辅助归属）与持久 `intent_id`，响应 `notes_written:false`。未确认前 `fp_note_capture` 调用次数严格为 0（`V-06b`/`V-06d` 实测）。`source_verified=0` 拒绝预览（`source_unverified`）；原文 `quote` 超过 Notes 256 字符上限不截断降级直接返回 `note_source_limit`；EPUB/PDF `locator` 超 Notes 1024 字节上限同样 `note_source_limit`。
- 幂等意图与对账：确认调 `vocab/note-save`（`intent_id`）。意图状态与固定 `operation_id` 持久于 `<data>/vocab-note-intents.json`（重启不变；`vocab_note_intent_for_send` 在首次发送前落盘 `operation_id` 与 `pending`）。发送顺序：**先调 `fp_note_receipt(operation_id)` 对账**——若服务端已存在该 `operation_id` 回执，直接取 `note_id` 收敛为 `confirmed` 而不再发新 capture；无回执才生成新 `attempt_id` 调 `fp_note_capture(attempt_id, operation_id, ...)`。写入正文 `body` 为预览确认的 `preview_text` 分栏文本；Notes 七键 `source` 中 `source.quote` 只含逐字原文（`== locator.quote`），`source.book_id` 为 `"book:" + book_id`，释义/译文绝不混入 `source.quote`（`V-06b` 直接核对上游 Notes `list` 返回的 `source.quote` 与 `body`）。
- 歧义提交恢复：`fp_note_capture` 返回非成功（含上游已提交但网关/代理回 5xx 的歧义失败）时意图保持 `pending` 并记 `last_error`（`ecode: edetail`），不谎报成功也不盲目换 `operation_id`；用户/测试重试同一 `intent_id` 时先经 `fp_note_receipt` 命中已提交回执而收敛 `confirmed`，上游 Notes 中始终恰 1 条（`V-06b` 用 `NotesRelay` 在上游真实 200 提交后向 Reader 返回 503 注入歧义并实测重试对账成功）。`status:"confirmed"` 意图再次调用直接返回已确认结果，不重复写入。

## 9. 主要具名错误码索引（实现中真实返回）

- 来源与定位：`source_hash_mismatch`、`source_unverified`、`source_verify_failed`、`quote_mismatch`（`source_verify_reason` 字段）、`locator_build_failed`、`wrong_session_or_source`、`pdf_verify_rejected`；底层 CFI 核验返回 `locator_verify_core`/`cfi_deep_err` 的既有拒绝原因串。
- 并发与取消：`stale_request`（sidecar 与后端双检）、`request_cancelled`、`cancelled`（批次项/批停止原因）、`stale_assist_gen`。
- 词典导入与容器：`missing_dir`、`missing_file`、`dict_not_found`、`dict_missing_group`、`stardict_ifo_invalid`、`stardict_idx_mismatch`、`stardict_dict_corrupt`、`dict_size_limit`、`entry_too_large`、`dict_block_limit`、`mdx_header_invalid`、`mdx_encrypted_password`、`mdx_block_corrupt`、`mdx_compress_unsupported`（LZO 未验样本）、`mdx_link_loop`、`dict_container_unsupported`（带 `container`）、`dict_id_conflict`、`staging_exists`、`unsafe_path`、`unsafe_remove`、`system_dict_unsupported`（`platform:"windows"`）、`registry_write_failed`。
- 授权与网络：`network_disabled`、`loopback_disabled`、`provider_not_authorized`、`bad_grant_id`、`grant_already_used`、`grant_provider_mismatch`、`grant_request_mismatch`、`grant_payload_mismatch`、`context_not_granted`、`bad_consent`、`network_timeout`、`network_error`、`http_status`（带真实 `status` 于 HTTP 原语层；FreeDict 404 映射为 `found:false, code:"not_found", status:404, external_sent:true`）、`body_limit`、`provider_bad_json`、`provider_error`、`redirect_limit`。
- 查询与语境：`no_text`、`empty_query`、`empty_word`、`quote_too_long`（>2048 字符）、`quote_not_in_chapter`、问答无证据非错误（`has_evidence:false`）。
- 翻译与双语：`unknown_translator`、`provider_config_missing`、`quota_exhausted`、`bad_quota_limit`、`bad_timeout`、`bad_template_mode`、`segment_too_long`、`config_write_failed`、`cancelled`。
- 问答与范围：`scope_confirm_required`、`scope_grant_write_failed`、`scope_already_within_progress`；无证据扩范围候选不产生 `ok:false` 主答案（`ok:true, has_evidence:false`）。
- 朗读与下载：`voice_unavailable`、`audio_permission_denied`、`audio_device_unavailable`、`audio_missing`、`tts_synth_failed`、`tts_synth_silent`、`bad_rate`、`bad_sleep_timer`、`custom_tts_disabled`、`download_capability_disabled`、`bad_payload_json`。
- 生词与 Notes：`card_not_found`、`example_not_found`、`intent_not_found`、`empty_word`、`bad_grade`、`source_unverified`、`note_source_limit`、`vocab_write_failed`、`intent_write_failed`、`config_write_failed`、`state_write_failed`、`manifest_write_failed`、`capture_ok_without_note_id`（`note-save` 内部 last_error 标记）。
- 通用：`book_not_found`、`bad_method`、`bad_batch_id`、`command_too_large`、`bad_assist_command`、`pref_write_failed`、`settings_write_failed`、`state_write_failed`、`io_error`、`fs_error`、`pref` 参数错误。所有具名码均表示已拒绝或已降级并给出可读状态，不静默伪造成功。

## 10. 未覆盖、平台与商业边界汇总

1. **MDX LZO 压缩（`comp_type=1`）**：无真实 LZO 压缩 MDX 样本，代码路径具名拒绝 `mdx_compress_unsupported`，未做正向解压验证。
2. **五类非首批词典容器**：`dictd`/`slob`/`bgl`/`yomitan`/`rdict` 只做识别与具名拒绝，不解析其词条正文；许可证与文件来源说明随夹具清单留存。
3. **外部真实服务可达性**：Free Dictionary API 词条 JSON 可达（`brook` 200、虚构词 404 映射 `not_found`），但其媒体音频路径本次测试期上游 404；有道 JSON 与百度百科词条接口实测可达，百度百科词条缺字段按返回降级且词条不存在时 `found:false`；Wikipedia/Wiktionary 标准 MediaWiki 适配器代码存在，但本机直连 `en/zh.wikipedia.org`、`en.wiktionary.org` 多次超时，**未获在线成功证据**（sidecar `selftest` 仅含 RIPEMD-128 向量，本批测试未跑本地 MediaWiki 夹具正向叶），相关行保持部分/复验口径。
4. **系统词典与平台集成**：Windows 后端明确返回 `system_dict_unsupported`；macOS/iOS/Android 系统词典未在目标平台验证。外部查词应用重置/URL scheme（C05-032）以 `web_template` URL 构造与持久设置重置部分覆盖，平台应用唤起与协议重置未全验。词镜（ruby 式注音/CEFR/语言包，C05-008）未交付。
5. **翻译与语音商业项**：DeepL/Google/Azure/Yandex 未交付；付费 Readest 精品语音未接入（范围待定）；BYO 自定义 TTS 云端合成正向音频未实测；移动设备锁屏控制、车载控制、后台播放未在真机验证。
6. **Notes 来源范围**：仅 `locator_verify_core` 通过的 canonical 定位器（EPUB CFI 等）允许 UI 一键写来源；PDF range 与 TXT `txt_para` 虽可后端复核来源用于查词，UI/保存开关仍禁用写来源（TXT 冻结表 `txt_range` 与基线核心白名单差异见 §2）。跨设备词典/生词/TTS 音频同步不在 017 范围。
