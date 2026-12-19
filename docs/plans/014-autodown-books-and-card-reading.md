---
plan_id: READER-014
status: executing
feature_name: AutoDown 书包、章节通读与卡片阅读
plan_revision: 2
current_step: 0
total_steps: 5
---

# READER-014 · 在 AutoReader 阅读 AutoDown 书籍

读者从本地书库打开一部经典，按原书目录通读，在当前段切换到学习卡，退出后再回到原文位置。首轮用《管晏列传》《学而》和《长恨歌》做双端实读，交付时覆盖全部十二种。

**输入合同**：[AutoDown 书籍源格式 v1](../../auto-reader-books/docs/design/13-autodown-book-format.md) · [十二本真实书包](../../auto-reader-books/books/README.md)。当前检出中内容仓位于 `auto-reader/auto-reader-books`，构建和测试允许显式传入其目录。正式解析器属于相邻的 `../auto-down` 仓库。运行时接入正在独立工作树实施，验收使用真实内容仓。

**引擎交付与现状。** auto-down 的 PLAN-087（`docs/plans/archived/087-autodown-book-reading-profile.md`）负责书籍语法、章与卡投影、持久锚点和 Vue／原生只读组件协议。现有 Reader 打开 TXT／MD 时在 `reading_page.at` 的 `scroll-pane` 中显示段落，EPUB 在 `doc-surface` 中使用 Foliate。Web 选择器只列 TXT、MD 和 EPUB，当前手动路径的 `.ad` 会被 `format_of` 识别为 TXT。本计划为 `.ad` 和书包增加专用入口，并在阅读页消费 AutoDown 的 `autodown` 只读组件。既有 Demo 的 `autodown { content: … }` 可作为最小挂载参照。

| 步骤 | 改动与依赖 | 验收 |
|---|---|---|
| T-01 固定解析契约 | 与 AutoDown 约定读单章、按 ID 取段/句群、列卡、取卡和输出阅读视图的接口。用内容仓 Python 原型生成可比对结果。确认 JS 与原生可消费同一解析语义 | 两个后端对《学而》段内五卡、《史记》跨段两锚、唐诗作者、缺卷和坏引用给出一致结果。发布时固定解析器版本 |
| T-02 导入与目录 | 在现有 `src/back/importers.at`、`library.at`、`catalog.at` 的书籍导入路径增加书包适配。读取 `book.json` 与按顺序的 `sourceFile`。作品、修订和持久章 ID 分开存储，支持卷首、分部、缺卷及旧书包的 `.md` 入口 | 导入 12 本，重复导入同一修订复用记录。重启仍有目录与来源；缺文件、错误摘要或不可解析章节可识别，不产生成功导入的残缺书籍 |
| T-03 章节通读 | 把 PLAN-087 T-04 的只读组件接到 `src/front/pages/reading_page.at`，通过章与卡投影和选区／跳转接口按章加载。原书标题参与导航，学习卡题和锚点只在相关功能中使用 | 在 Vue、原生 VM 各从书架打开《史记》读两段，确认无卡题插入；《学而》首段仍为一段；诗行、作者和卷首显示正确。现有 TXT/MD、EPUB 继续按原入口打开 |
| T-04 卡片阅读与回到原文 | 同一章树投影为卡片；按声明顺序上下翻卡，支持由卡跳回首段、由当前段选中相交卡。多卡共段时优先用段内选区或当前卡，位置仍不唯一时给出候选 | 《学而》首段依次读五张卡，《长恨歌》完整读五张，普通短诗读一张。学习模式跳过“表略”和编目说明；点击“回到原文”仍可看到它们 |
| T-05 定位、回归与发布前验证 | 在 `src/back/locator.at`、进度和批注接缝中增加带格式判别的 AutoDown 定位。存作品、修订、章 ID、段或句群 ID，卡进度另存卡 ID。划线另存引文与前后文，复用现有注释记录。跨修订迁移有歧义时可查看旧版或重新定位 | 重启回到同章同卡；前插一段、改卡题后，书签与笔记仍命中原段。重跑全库对拍和旧格式回归，在 Web、原生记录真实读、切卡、跳回与重启的结果 |

**实施顺序。** T-01 与 T-02 的书包发现、版本和目录部分可并行。书包发现与目录可在 PLAN-087 期间开发。T-03、T-04 的双端实读依赖 PLAN-087 T-04 的组件交付，正式接入用 T-05 验收过的版本。T-05 的本地进度与查找可提前用夹具开发。共享笔记后续通过 READER-011／013 的 Notes 接缝接入。本批终点是可以在本地真实阅读并稳定回到原文，AI 推送、社区和公开上架另行规划。

[PLAN-087 主检出登记补丁](evidence/014/auto-down-087.patch)包含计划、目录登记和下一个候选号。

**首批回归材料。** 内容仓的 `books/shiji/chapters/062.ad` 和 `books/lunyu/chapters/001.ad` 覆盖两类卡声明。`books/tangshi/chapters/001.ad` 与 `250.ad` 覆盖整首和长诗拆段。`books/shiji/chapters/016.ad` 与 `043.ad` 覆盖表略及缺卷。每个源文件旁边都有同名只读 Markdown 供核对。十二本书的预期学习卡数、章数和段锚数见内容仓 `books/index.json`。


## 9. 实施与验收记录

2026-12-20 · r2 · executing · 0/5。用户授权并行推进 012 和 014，分别在独立工作树验证，再核对共用入口。014 工作树为 D:/autostack/.wt/reader-014/auto-reader，分支 codex/reader-014-dev，基线 6222c1e。AutoDown 087 已归档。先核既有解析语义与当前 ACE 渲染器，再按 T-01 至 T-05 逐项实测。[古籍阅读与学习卡界面设计](../design/reader-ui/README.md)。
