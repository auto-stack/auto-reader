# Spec：有声书配对、音轨索引与旁白交付（READER-016 SD-04）

状态：current-state · 2026-12-23 · 主责计划 [READER-016](../../plans/archived/016-document-formats.md)。016 交付格式、媒体索引、配对与最小试听/预览；播放控制、进度跟随、TTS 与锁屏控制归 017。

## 1. 支持音轨与元数据

- 支持无 DRM 本地 MP3、M4A、M4B（按扩展名与字节头/MP4 `ftyp` 核验，错配拒绝 `format_mismatch`/`audio_invalid`）。MP3 通过帧头与 Xing/Info 头或流式逐帧累加计算真实毫秒时长（流式 sha256 与 1 MiB 块哈希，不将整文件载入页面内存）；MP4/M4B 通过流式 box 头遍历读取 `moov/mvhd`（及 `mdhd` 兜底）时长并解析 `udta/chpl` Nero 章节（`start` 100ns 单位换算毫秒），无章节表或无效章节时回退整条单音章 `{start_ms:0,end_ms:duration_ms}`。时长须 >0 且 ≤24h。所有音轨内部时间轴使用整数 `start_ms/end_ms`（毫秒），`end_ms > start_ms` 且不超过时长。
- 音轨文件来源两种：`origin_kind="path"` 只引用用户本地路径文件（路径音轨绝不删除或移动）；`origin_kind="managed"` 来自浏览器上传 kind=`audio`（上限 512 MiB）流式接收后复制到 `<data>/managed-audio/<sha256>.<ext>`。上传票据走与图书一致的 staging/原子 commit/cancel tombstone 纪律。

## 2. 存储与配对模型

- 持久文件 `<data>/audio-pairings/<book_id>.json`：`{version:1, book_id, source_hash, revision, updated_at, tracks:[{track_index(0基), name, format(mp3|m4a|m4b), path, origin_kind, track_sha256, size, duration_ms, chapters:[{index(轨内0基),title,start_ms,end_ms}]}], mappings:[{book_chapter(1基), resource_id, track_index, audio_chapter_index, start_ms, end_ms}], narration:{...}}`；草稿在 `<data>/audio-pairing-drafts/<book_id>.json`（含唯一 `draft_id` UUID）。写入均经 `verified_write` 原子写并带备份。
- 配对顺序映射算法对齐 Readest `buildSequentialAudiobookMappings`：将输入音轨按序展开为音章平面表 `A`（轨序优先、轨内章序），书章按目录序为 `B`。锚点给出 `(anchor_chapter(1基书章), anchor_track_index, anchor_audio_chapter(轨内0基))`，换算全局音章锚索引 `a0`，`offset = (anchor_chapter-1) - a0`。对每个音章全局索引 `g`：目标书章 0 基 `b = g + offset`，若 `0 <= b < |B|` 生成 `{book_chapter:b+1, resource_id, track_index, audio_chapter_index, start_ms, end_ms}`，越界音章保留在 `unmapped_audio`；未出现在映射中的书章列入 `unmapped_book`（1 基章号数组）。因此开头多余音章、结尾多余音章或多余书章都显式保持未配对，不拉伸强配。

## 3. 接口与状态迁移

- `GET /api/reader/audiobook?book_id=`：返回 `{ok,found,source_hash,source_stale,revision,tracks,mappings,narration}`。对每个音轨现场检查存在性、字节大小与 SHA-256（`track_sha256`），缺失或字节变更标 `missing:true` 与 `error ∈ missing|size_mismatch|digest_mismatch`；音轨缺失不影响书目与正文章节读取。即使未配对，EPUB 书也实时返回内嵌旁白 `narration`（`tracks` 含轨道资源、`track_sha256`、大小；`segments` 含 `chapter_index/spine_item_idref/text_href/text_id/text_src/track_index/audio_href/start_ms/end_ms`）。
- `POST /api/reader/audiobook/probe-paths`（`paths_json` 数组字符串）批量探测返回每条 `{ok, track|code}` 供选择预览。
- `POST /api/reader/audiobook/prepare`（`book_id, tracks_json, anchor_chapter, anchor_track_index, anchor_audio_chapter`）：先**完整探测所有候选音轨**，任一失败返回具名错误且不写草稿、不改动旧配对文件；全部成功才写草稿并返回 `draft_id`、候选 `tracks/mappings` 及 `unmapped_book/unmapped_audio`。因此草稿预览阶段旧映射不变。
- 试听/播放流：`GET /api/reader/audio/preview?book_id=&draft_id=&track_index=` 仅从匹配的草稿记录读取服务端持有的路径，核对 sha256 后以 `http.file_response` 提供（支持 Range 字节流）；`GET /api/reader/audio/stream?book_id=&track_index=` 仅从已保存配对读取。两个端点都不接受客户端文件路径参数；文件缺失或 sha 不符返回 404，不返回错误字节。
- `POST /api/reader/audiobook/confirm`（`book_id, draft_id`）：核对草稿属于本书、`draft_id` 匹配且草稿 `source_hash` 等于当前书目 `source_hash`（不符拒绝 `stale_draft`/`source_changed`，旧映射保留）；成功后 `revision+1` 原子写入配对文件、删除草稿。替换失败不丢旧配置。
- `POST /api/reader/audiobook/cancel-draft`（`book_id, draft_id`）：只删除匹配草稿，不改已保存映射。
- `POST /api/reader/audiobook/unpair`（`book_id, book_chapter`）：`book_chapter=-1` 清空全部映射，否则只删该书章映射，`revision+1` 写回；不删除或修改任何用户音轨原件。
- 上传音轨导入：`POST /api/reader/audio/import-upload`（`handle`）走 `uploads.finish_audio` 复制到受管目录并返回 `{path, track}` 供配对选用。

## 4. 与 017 交接

017 读取 `GET /api/reader/audiobook` 的 `tracks`/`mappings`/`narration`：外置音轨按 `mappings` 中 `(track_index, start_ms, end_ms)` 定位音轨区间，`track_sha256` 与 `track_index` 经 `/api/reader/audio/stream` 取字节；内嵌旁白按 `narration.segments` 的 `(track_index, start_ms, end_ms)` 播放片段并按 `text_href`/`text_id` 对齐文本锚（片段区间由 SMIL `clipBegin/clipEnd` 直接给出）。`mappings` 未覆盖的书章与 `unmapped_audio` 中的音章不伪造映射；`missing:true` 或 `source_stale:true` 时 017 不得假定音轨可播，应提示重新配对。
