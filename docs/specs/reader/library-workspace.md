# library-workspace
状态：delivered · 2026-11-05 · 来源 [READER-008](../../plans/archived/008-readest-workspace-and-library-parity.md)（[design03](../../design/03-readest-workspace-and-library.md)）。

## 书库工作区（T-03/T-04/T-05 交付）
真实书库以 book_id 单源关联 catalog 侧车（library-catalog.json v1）。头部：搜索（题名/作者/标签）、排序（自然序题名/最近阅读/导入顺序）、状态/格式/分组筛选循环、网格/列表视图切换。四态区分：空库 hero / 筛选空 / catalog 错误条 / 正常集合。

## catalog 侧车协议
路径 `<data>/library-catalog.json`（version:1）。schema：groups（group_id/name/created_at）+ books（cover/cover_source/title_override/author_override/tags/group_ids/status/last_opened_at/added_order）+ prefs（view_mode/sort_by/sort_asc/filter_*）。写入=canonical 重序列化 + valid_catalog 词法门 + write_with_backup。未知键/坏版本/损坏 → 具名错误 + 原件保留（不空数组回落）。

## 批量操作
选择模式（卡片角标勾选/全选当前结果/清除）；批量加标签/标状态/移除（可恢复）/移入分组。参数 book_ids_json/arg 为 `["<id>]` 转义 JSON（**内层引号必须转义**——uuid 被误解析为科学计数数字的 T-04 缺陷修复）。

## 导入
路径导入（/api/library/import，TXT/MD/EPUB，30MiB 闸）+ 字节导入（/api/library/import-bytes，TXT/MD content_text 严格 UTF-8，original_path=file:<name>）。EPUB web 字节通道=框架 GAP（VM str UTF-8 边界，owner auto-lang）。封面提取（EPUB cover-image/EPUB2 meta → covers/<bid>.<ext>）。用户封面（covers/<bid>.<ext>，magic byte 嗅探 png/jpeg/webp ≤8MiB，受控拷入/清除）。
