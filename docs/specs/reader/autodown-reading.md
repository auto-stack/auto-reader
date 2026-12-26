# AutoDown 书包、通读和学习卡

READER-014 r2 · 本地阅读规格。本文补充[书库与恢复](real-library.md)和[本地注释](reading-annotations.md)中的 AutoDown 行为。书库格式值为 `ad`，正文协议为 `autodown-reading/1`。TXT、普通 Markdown 和 EPUB 沿用各自的导入器、阅读组件及定位方式。共享笔记遵循[现有 Notes 接口](notes-featurepack-host.md)。互动古籍五分钟学习计划、SM-2 复习、类型化注层、报疑提校、跨书引文及人物/编年三视图（`/classics`）见[互动古籍与五分钟学习计划](classics-study-and-graph.md)。

## 导入与身份

读者可在本机通过路径导入含 `book.json` 的目录、清单文件或单章 `.ad`。文件选择器支持单个 `.ad` 上传。网页上传清单不会授权服务端读取其他路径。

1. 书包由 `work` 和 `edition` 标识作品与修订。目录先列可选卷首 `frontmatter`，再按 `chapters` 原序排列。目录下标从 1 起，章 ID 独立保存。保留 `group`、`role`、来源相对路径、章摘要和卷首。缺卷或表略的编目说明可以通读。
2. 当前格式每章指定 `id`、`sourceFile` 和 `sourceFileSha256`。Reader 核对路径与书包根、实际副本的 SHA-256 及 UTF-8 内容。单章以源稿摘要构造独立作品号。未声明 `sourceFormat` 的旧版使用 `file` 和 `fileSha256` 对应的 Markdown，旧卷首无摘要时取实际文件哈希，提供章级阅读。单个文件和整包正文均受 30 MiB 上限约束。
3. 在发布书目之前完成每章解析和所有卡片的定位验证。语法错误、失效引用、重复章或目标、错误摘要、缺失文件均会中止。连续卡至少要有一个可定位正文块，第一张或后续任一卡缺少锚点均返回 `invalid_chapter`，说明错误卡 ID，保留原书库。导入和读取共用[同一个适配器](../../../src/back/reader_autodown/engine.rs)，导入省略返回给界面的索引 JSON，仍核验目标区间、UTF-16 边界和卡片首尾锚点。
4. [书包模块](../../../src/back/bookpack.at)按目录号保存受管副本，以受管清单的 SHA-256 作为 `source_hash`。同作品、同修订、同受管摘要的重复导入返回 `duplicate` 和 `existing_id`。同修订不同内容返回 `edition_conflict`。新修订保留独立书目和旧版批注。重启后读取受管文件，再次检查清单与章摘要。原书包移走后仍可读，受管内容损坏时显示内容缺失。

## 从正文切换到卡片

[阅读页](../../../src/front/pages/reading_page.at)向 Vue 和原生的 `autodown` 组件传入同一章节源稿。组件用 `reading_chapter_id` 选择章，`reading_target_id` 定位标题、段或句群，`reading_card_id` 为空时通读全文。卡片模式按声明顺序显示卡题和选文。无学习卡的卷首或说明保留在目录中。卡题不写入原书标题树，段内多张卡不会割裂原文自然段。

- 从有锚选区进入卡片，优先匹配选中范围。多个候选由读者选择，当前落在作者或说明且本章有卡时从第一张开始。
- 切卡时用卡的 `first` 定位。卡内选中后段可以在该段创建批注。点击“通读”或“回到原文”时，重新取当前卡的首锚，清空卡 ID、临时选文及前后文，再保存进度。已保存的批注保留选中锚。
- 《行宮》首卡从 `p0002` 跨至 `p0003`。在第二段选文后返回，目标恢复为 `p0002`。同段多卡按句群定位，例如《学而》第三张返回 `xy-u003`。重启时保留上次保存的章、卡和目标。

## 定位与批注

[定位序列化](../../../src/back/locator.at)沿用 `reader-locator` v1，新增 `kind = autodown_anchor`。章节和卡片中的范围使用 AutoDown 的 UTF-16 左闭右开区间，储存时采用稳定 ID。以下字段共同标识一次定位。

| 字段 | 含义 |
|---|---|
| `book_id`、`source_hash` | 本机书目和该修订受管清单摘要 |
| `resource.work`、`resource.edition`、`resource.href`、`resource.spine_index` | 作品、修订、持久章 ID 和从 1 开始的目录序号 |
| `range.start.target_id`、`range.start.card_id` | 目标段或句群与独立的卡片 ID。通读时卡片 ID 为空 |
| `engine.name`、`engine.revision` | `autodown` 和 `autodown-reading/1` |
| `quote`、`context.before`、`context.after` | 引文及所在段紧邻的前后文，两侧各保留至多 64 个 Unicode 标量。进度和无选文书签可留空 |

以 `POST /api/library/autodown/locate` 验证并生成位置，进度经 `progress-v2` 写入，书签、划线和笔记经 `annotations-styled` 保存。服务端核验章与版本、目标和卡的相交关系、引文与上下文。查看同作品不同修订的批注时，`autodown/related` 返回候选，`autodown/relocate` 先复核原记录，再按章 ID 和稳定锚点在新修订验证。新增前段或修改卡题不改变目标。拆段、失锚或引文不匹配时提示查看原版或重新定位。原批注不被改写。

## 发布基线与复现

[应用清单](../../../pac.at)使用本机路径解析依赖。发布时按下表固定检出并核对内容。更换解析器、只读组件或书包版本须重跑双端对拍。

| 依赖 | 已核版本 |
|---|---|
| AutoDown，含 PLAN-087 | `48cd962fbd4ada8bdc9411ceaf1e5cdd125aace9`，`@autodown/engine` 0.5.0 和 `autodown-core` 0.1.0 |
| AutoUI 受检组件 | `79bb6e3a611773f2bd403e44f1845d943b4fe1e7` |
| auto-reader-books | `f972adfad5daccb88a4808da625957e96e2837d1`，`pilot-03` |

下列 SHA-256 均相对 AutoDown 仓的 `autodown/packages/engine/`。

| 文件 | SHA-256 |
|---|---|
| `rust/src/book_reading.rs` | `d88ca178a3bd3a993d2628748c15045ca901591a8c60f114a40a8566fcfc81f7` |
| `src/parser/book-reading.ts` | `e4b260ec8b80b08d6197da5302e0e028806d804b2b74328a128ff0cd9a49cccf` |
| `src/render/BookReadingView.vue` | `17470afc32db85be5136b6cf8efea8ea679227960a268d4fac146342e460ac55` |
| `dist/parser.js` | `000eb311794f1178afb4183f8d136334da2c6967197d9c806cb148c6e7a0e316` |
| `dist/book-reading-B7Xm_Wf0.js` | `4683a99a0fada3819dea1e5218d52f897d5269478e9d2ba938f49a05fcadee73` |

在引擎目录准备好调试版 `book_reading` 示例和同版 Web parser，运行 `node scripts/verify-book-reading.mjs <内容仓> <parser.js> <book_reading.exe>`。基准为 12 种书，1,594 章、11 份卷首、8,946 张卡、26,796 段锚、3,697 句群锚和 19 项非学习内容。

在 Reader 目录，令 `READER_TEST_API` 指向当前源码生成的调试服务，`READER_TEST_WEB` 指向已生成的 Vue 静态目录，`READER_BOOKS` 指向内容仓。分别运行 [API 回归](../../../tests/product/test_autodown_reader.py) 和 [浏览器回归](../../../tests/product/test_autodown_browser.py)。

```sh
python -m pytest -q tests/product/test_autodown_reader.py
python -m pytest -q tests/product/test_autodown_browser.py
```
