---
plan_id: READER-018
status: executing
feature_name: 高级书库与知识笔记
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-24
plan_revision: 1
current_step: 0
total_steps: 10
base_branch: main
base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7
depends_on: [READER-011, READER-012, READER-013, READER-014]
supersedes_spec_components: [docs/specs/reader/library-workspace.md, docs/specs/reader/reading-annotations.md, docs/specs/reader/notebook-and-interoperability.md, docs/specs/reader/readest-interface-parity.md]
new_spec_components: [docs/specs/reader/library-search-index.md]
touched_goals: []
---

# READER-018 · 高级书库与知识笔记

## 0. 变更摘要

r1 草案。把整理、全库检索、标注、笔记和资料导出连成完整路径。以“从一千本书中找到一句话，辨认同文的第二处，在笔记里修改并重新打开原书”为贯穿任务。当前没有完成任何新增验收。

## 1. 目标

- 读者能用层级、丛书、标签和组合规则整理藏书，先核对书目与封面的变化再批量保存。
- 书目、已获授权的笔记、全库原文分别检索。每条正文结果显示书、章或页、上下文与可用的定位动作。
- 可在阅读时按章、色、样式、类型和标签整理标注，编辑草稿，生成引文卡或导出，经过校验再导入其他阅读器的标注。
- Notes 管理共享笔记正文。Jade 接收用户选定的知识条目，保留可回到同一版本原文的来源。

## 2. 架构方案

保留 Reader 的 `book_id`、受管原件和定位协议。书架规则、每书可重建的检索索引和旧标注各自独立。Notes 服务持有正文与修订。Jade 仅通过获准的公共入口接收显式选定的引用。禁止把共享笔记复制入原文索引。状态确认以读回数据、冷启动和实际高亮为准。

## 3. 技术栈

沿用 Auto、已有 catalog、Foliate、PDF.js、AutoDown 定位、Notes FeaturePack 及两端文档宿主。拟建可中断的本地索引层，T-00 对比两端可用数据库与分段索引文件的构建、恢复和中文检索能力后选型。React 组件、上游数据库和云服务只用于研究。引文卡由程序排版真实摘录，生图用于预先设计交互。

## 4. 需求分析与背景调查

[共同设计](../design/10-readest-delivery.md) · [路线](../roadmap-v0.6.md#reader-018) · [逐行归属](../research/readest/ownership.md) · [书库](../specs/reader/library-workspace.md) · [笔记互通](../specs/reader/notebook-and-interoperability.md) · [Notes 宿主](../specs/reader/notes-featurepack-host.md) · [012 已知问题](../reports/reader-012-pdf.md)

- 当前 [page_view](../../src/front/libview.at#L815)支持三种主排序、搜索与分组过滤，书架能批量、详情能编辑书名作者。009 的千条数据回执可参考，主题、冷载和输入等历史移交项需在新组合重新核验。
- [书内检索](../../src/back/searchv2.at#L179)按一本书执行，[NbSearch](../../src/front/pages/reading_page.at#L4480)可查跨书共享笔记。缺跨书正文索引。旧来源判断会把没有创建过同源本地批注的共享笔记显示成已删除，需区分真正删除与从未关联。
- 归属 RDT-C01-014～033、035～039、041、046～051 及 C03-001～027。已交付条目做回归。手写、校对等长尾独立列证，不能以本计划归档推定整行通过。
- 015 提供阅读壳与统计，016 负责新格式的可定位文本，017 提供辅助查询，018 负责书目投影、动作组装、原文检索及笔记。019 提供批量导入和备份，020 提供云端删除、外部同步与 KOReader 传输，021 核对系统链接和平台行为。只起草 Reader 合同，必要跨仓配合沿既有授权，不能擅自对外分享资料。

## 5. 详细设计

[图 19 笔记管理](../design/reader-ui/19-notes.png) · [按操作放大](../design/reader-ui/index.html#19-notes)。左上、右上、左下、右下依次为元数据差异、批注导入冲突、清除批注确认、交给 Jade。在线元数据逐字段对照原书，导入冲突逐项选择。清空范围必须明确，不触碰书签。交接 Jade 时让读者看清目标、摘录和来源。取消或服务拒绝时保留原笔记。

### 先看图再实施

[统一设计图](../design/reader-ui/11-notebook.png) · [书架](../design/reader-ui/01-library.png) · [详情和导入](../design/reader-ui/02-library-states.png) · [批注工具](../design/reader-ui/04-tools.png) · [图册定位](../design/reader-ui/index.html#11-notebook) · [生成提示词](../design/reader-ui/plan-prompts.json)

图 11 的“山雨”示例用于串联四个场景。在两本自制书中分别设置三处和两处命中，核对分组数量、标记、回访和导出内容。设计图中的书名、作者及引文为排版示意。实机以授权书目及真实选区为准，纯文本导出仍须保留。

| 图位 | 读者操作及反馈 |
|---|---|
| 左上 · 智能书架 | 规则树旁实时预览结果和数量，保存前显示改动，取消后保留原筛选和滚动位置 |
| 右上 · 跨书搜索 | 明示搜索对象、已检索书数和跳过原因。按书再按章或页分组，点命中可返回上一结果位置 |
| 左下 · 笔记本 | 目录、筛选和编辑共用抽屉。切换条目保留草稿和焦点，来源与保存回执分开显示 |
| 右下 · 引文卡 | 预览真实原句、书名、作者、出处及导出范围。保存到本地与交给其他应用须为分离操作 |

每处新增或改版 UI 均须先用生图产出设计稿。图 19 补充元数据差异、导入冲突、全清确认与 Jade 交接。未覆盖的窄屏或失败恢复等状态先补图，统一存至 [reader-ui](../design/reader-ui/README.md)，登记提示词、图册和计划引用，再写对应界面。复验需同状态实机截图和用户操作结果。

### 书库与检索实现对照

源码链接固定 Readest v0.12.16，根为 `apps/readest-app/src/`。每行指出上游怎样分工、Reader 在什么位置承担该行为，以及用哪个用例检查。

| 任务及 C01 编号 | 具体 Readest 参照 | 在 Reader 的落点和差异 |
|---|---|---|
| T-01 · 020～023、027 | [BookshelfFilterEditor · BookshelfFilterEditor.tsx L14](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/BookshelfFilterEditor.tsx#L14) → [bookshelfSchema · definitions.ts L141](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookshelves/definitions.ts#L141) → [compileFilter · evaluate.ts L112](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookshelves/evaluate.ts#L112)、[matchBookshelves · evaluate.ts L133](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookshelves/evaluate.ts#L133) 和 [assignBookshelfOwnership · evaluate.ts L146](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookshelves/evaluate.ts#L146) → [presentBookshelf · Bookshelf.tsx L347](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/Bookshelf.tsx#L347) | 从 `catalog_groups_json` 和 `build_view_cache` 扩展，拟建 `src/back/shelves.at`。手动组用 ID 与父 ID，拒绝环。规则是有深度限制的 AND/OR 树，按作者、标签、状态、格式及丛书动态计算。独占书架按显式优先级分配，常规书架可重复展示。V-01 |
| T-01 · 024～026、028、032、035、037、048～050 | [LibrarySortByType · settings.ts L18](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/types/settings.ts#L18) → [resolveEffectiveSecondarySort · libraryUtils.ts L107](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/utils/libraryUtils.ts#L107) → [createBookSorter · libraryUtils.ts L540](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/utils/libraryUtils.ts#L540)。对照 [getBreadcrumbs · libraryUtils.ts L598](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/utils/libraryUtils.ts#L598)、[createBookGroups · libraryUtils.ts L630](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/utils/libraryUtils.ts#L630)、[selectRecentShelfBooks · libraryUtils.ts L568](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/utils/libraryUtils.ts#L568)、[expandBookshelfSelection · libraryUtils.ts L163](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/utils/libraryUtils.ts#L163) 与 [getContextMenuPosition · BookContextMenuPopup.tsx L33](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/BookContextMenuPopup.tsx#L33) | 扩展 `libview.at:page_view`、`bookshelf.at:CardClick`。按全库过滤、主次排序、稳定 ID、分页的顺序处理。题名、作者、更新、创建、丛书、大小、格式、出版日期、进度、页数、剩余时间逐键验证。缺页数或时长排在末尾。右键、键盘、触摸菜单按同一选择集操作。V-01 |
| T-02 · 014、015、018、019、035、036 | [importBook · bookService.ts L500](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookService.ts#L500) 读取 [页数与系列 · bookService.ts L736](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookService.ts#L736)，[parseSeriesPosition · book.ts L207](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/book.ts#L207)、[frontmatterToMetadata · mdFrontmatter.ts L156](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/mdFrontmatter.ts#L156)、[refreshBookMetadata · bookService.ts L1209](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookService.ts#L1209) 处理不同来源 | `library.at:import_book_named_json` 维持原件查重，新增解析结果与用户覆盖分层。保留丛书序 0 和小数。Markdown 元数据不能改变原件和已有定位。批量刷新显示逐项变更及拒绝原因。V-02 |
| T-02 · 016、017、030、031、046、047 | [MetadataService.search · service.ts L24](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/metadata/service.ts#L24) 组合 [GoogleBooksProvider · googlebooks.ts L33](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/metadata/providers/googlebooks.ts#L33) 与 [OpenLibraryProvider · openlibrary.ts L34](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/metadata/providers/openlibrary.ts#L34)。[handleSourceSelection · useMetadataEdit.ts L228](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/metadata/useMetadataEdit.ts#L228) → [saveBookMetadataEdit · bookMetadataEdit.ts L14](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookMetadataEdit.ts#L14)。另参 [hideCovers · BookCover.tsx L52](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/BookCover.tsx#L52)、[getGoodreadsSearchUrl · goodreads.ts L6](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/goodreads.ts#L6) 和 [searchCommands · CommandPaletteProvider.tsx L156](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/command-palette/CommandPaletteProvider.tsx#L156) | 扩展 `book_detail.at:SaveEdit`、`catalog_set_metadata_json`、`catalog_set_cover_json`。在线查找需先确认，按字段预览来源，封面验证后替换或另存，隐藏封面时列表和网格一致。设置搜索仅定位控件，外部书目链接仅预览待打开目标。V-02 |
| T-02 · 033、038、039、041、051 | [handleBookDelete · page.tsx L1177](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/page.tsx#L1177)、[failedImports · page.tsx L1057](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/page.tsx#L1057)、[导入分组选择 · page.tsx L1655](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/page.tsx#L1655)、[exportBook · bookService.ts L1252](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/bookService.ts#L1252) 与 [useDemoBooks · useDemoBooks.ts L13](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/hooks/useDemoBooks.ts#L13) | `bookshelf.at:ImportSelected` 显示失败清单，目标组为提交时快照。详情导出原书先校验副本摘要。移除保留本地恢复，云端动作须有 020 回执。仅在用户选取后导入对应语言的授权样书。V-02 |
| T-03 · 029、C03-011 | [createLibrarySearchSession · LibrarySearchResults.tsx L160](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/LibrarySearchResults.tsx#L160) → [searchLibraryBooks · librarySearchService.ts L463](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/librarySearchService.ts#L463) → [resolveSearchResultCfi · LibrarySearchResults.tsx L360](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/LibrarySearchResults.tsx#L360)。索引参考 [isSearchIndexFresh · librarySearchIndex.ts L79](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/librarySearchIndex.ts#L79)、[writeSearchIndexSection · librarySearchIndex.ts L102](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/librarySearchIndex.ts#L102) 和 [completeSearchIndex · librarySearchIndex.ts L130](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/librarySearchIndex.ts#L130) | 拟建 `src/back/library_search.at`，新增独立全库路由，不改变 `search_book_v2_json` 现有合同。索引按书、版本与解析器区分，命中后由原件复核，返回可回访的格式锚。V-03 |
| T-03 · C03-011、020、021 | [SearchBar.handleSearch · SearchBar.tsx L189](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/sidebar/SearchBar.tsx#L189)、[ChapterSection · SearchResults.tsx L167](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/sidebar/SearchResults.tsx#L167)、[goBack · useBookShortcuts.ts L246](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useBookShortcuts.ts#L246) 与 [goForward · useBookShortcuts.ts L266](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useBookShortcuts.ts#L266) | 扩展 `reading_page.at:DoSearch`、`engine-adapter.js:execCmd` 和 `pdf-host.js:gotoHit`。显示匹配片段、章分组、瞬态高亮及可清除历史。对正则、邻近词和变音符设置可取消的检索，恢复时先核对原件。V-03 |

### 标注、笔记和交换实现对照

| 任务及 C03 编号 | 具体 Readest 参照 | 在 Reader 的落点和差异 |
|---|---|---|
| T-04 · 001、002、006～008、024～027 | [getCaretPosition · crossDocSelection.ts L71](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/crossDocSelection.ts#L71)、[useInstantAnnotation · useInstantAnnotation.ts L20](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useInstantAnnotation.ts#L20)、[reorderToolbar · annotationToolbar.ts L108](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/annotationToolbar.ts#L108)、[applyAnnotationRange · useAnnotationEditor.ts L50](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useAnnotationEditor.ts#L50)、[expandGlobalAnnotation · globalAnnotations.ts L219](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/globalAnnotations.ts#L219) 与 [buildAnnotationIndex · annotationIndex.ts L27](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/annotationIndex.ts#L27) | `showSelBar` 与 015、017 共用动作表。支持吸词、复制保留换行、即时标注、颜色透明度与动作排序。按格式区分跨页能力。扩展 `annotations.at` 存显示规则，同文全标只投影视图。改变选区先核验再创建替代记录，原 ID 禁止移锚。V-04 |
| T-04 · 004、005、009、012、023 | [BookmarkToggler · BookmarkToggler.tsx L22](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/BookmarkToggler.tsx#L22)、[handleDeleteExcerpt · Notebook.tsx L154](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/notebook/Notebook.tsx#L154)、[filteredNotes · BooknoteView.tsx L118](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/sidebar/BooknoteView.tsx#L118)、[handlePrevious · useBooknotesNav.ts L126](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useBooknotesNav.ts#L126) 与 [handleClearAnnotations · Annotator.tsx L2484](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/annotator/Annotator.tsx#L2484) | 书签、摘录、笔记、高亮分开。按章和样式筛选并能回访上一条。清除前显示本书本地标注数，排除书签、独立摘录和共享笔记，确认前零写入。V-04 |
| T-05 · 003、010、012、026、027 | [handleTabChange · Notebook.tsx L129](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/notebook/Notebook.tsx#L129)、[useNotebookDocumentCoordinator · useNotebookDocumentCoordinator.ts L33](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useNotebookDocumentCoordinator.ts#L33) → [flushLoop · notebookDocumentCoordinator.ts L105](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/services/notebookDocumentCoordinator.ts#L105)。借鉴切换时结算和恢复，避免套用上游单书正文库 | 在 `reading_page.at` 的 `FpEditStart`、`FpCheckpointLive`、`NbSearch`、`FpEditSubmit` 和 `FpRevisit` 上组合多页签、筛选、受限 Markdown、自动保存与回源。Jade 接收显式选择的引用，Notes 仍持有正文。V-05 |
| T-06 · 013～015、020 | [filterExportGroups · annotatorUtil.ts L83](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/annotatorUtil.ts#L83) → [renderNoteTemplate · note.ts L274](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/note.ts#L274)。导入经 [getAnnotationProvider · index.ts L25](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/annotation/providers/index.ts#L25)，分别参照 [parseAnnotationExport · readest.ts L146](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/annotation/providers/readest.ts#L146)、[findReadEraTextRange · readera.ts L144](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/annotation/providers/readera.ts#L144)、[convertMrexptEntriesToBookNotes · mrexpt.ts L278](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/annotation/providers/mrexpt.ts#L278)。[旧版 xpointer 检查 · readest.ts L381](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/annotation/providers/readest.ts#L381) 说明跨版风险 | `export_annotations_v2_json` 保留原格式。拟建 `src/back/annotation_exchange.at`，解析 Readest JSON、ReadEra .bak 与 Moon+ .mrexpt，先出预览再由 `import_annotations_json` 核验。无唯一原句时只提供人工匹配。V-06 |
| T-06 · 016、017、019 | [buildAnnotationAppUrl · deeplink.ts L71](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/deeplink.ts#L71) 与 [parseAnnotationDeepLink · deeplink.ts L91](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/deeplink.ts#L91)、[QuoteCardDialog · QuoteCardDialog.tsx L88](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/annotator/QuoteCardDialog.tsx#L88) → [renderQuoteCard · quoteCardRenderer.ts L131](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/quoteCardRenderer.ts#L131) → [quoteCardToPng · quoteCardRenderer.ts L195](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/utils/quoteCardRenderer.ts#L195)、[handleShare · Annotator.tsx L1509](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/annotator/Annotator.tsx#L1509) | `DoExport` 增加四种卡面预览和本地保存。Reader 使用自己的协议与受控引用 ID，打开后重新授权并核验书目、版本、原句。二维码仅编码可撤销引用。分享须经用户显式操作，不默认发布。V-06 |
| T-00 · 018、022 | [createInkAnchoring · inkAnchoring.ts L102](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/utils/inkAnchoring.ts#L102)、[validateReplacementRulePattern · proofreadStore.ts L378](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/store/proofreadStore.ts#L378) | 先验证重排后的笔迹锚、校对后的原文定位和设备输入。交付范围由 §10 单列，不能用荧光笔或修改笔记代替。V-07 |

### 兼容、保存和恢复

1. 新增版本化书架规则文件，以 `group_id` 和 `book_id` 关联现有 catalog v1。保留平级分组、旧排序和标注原文件。未知版本只读并提示，规则无效时保留上次有效视图，不能将全库显示为空。多文件更新先暂存、校验，再发布当前版本。中途中止后从最近完整版本恢复，逐书列出批处理结果。
2. 原文索引按 `book_id + source_hash + parser_revision + index_version` 登记。逐章构建并保存检查点。未完成、已删除、无权限、原件缺失、无文本均不得算完整。移除立即让结果不可用，恢复后按指纹复核。重复句用原文、上下文及出现位次定位。PDF 走原件页内核验，EPUB 走 CFI，AutoDown 使用作品、修订与段 ID。换书或翻页不把瞬时命中写成标注。
3. `annotation_id` 与 `note_id` 继续独立。范围编辑建立新版记录，只有确认新记录可回访后才撤除旧显示，取消或写失败保留原记录。绝不静默重绑 Notes 来源。已有标注 v1～v3 和本应用 JSON 回导保持可用，需新字段时单独版本化并按旧数据冷开检验。
4. 只有出现过可核验关联且存在删除记录才提示“来源批注已删除”。从原文直接创建的共享笔记显示“来自原文”。旧笔记没有确证时显示“关联状态未知”，不从同句缺失反推删除。修订冲突和服务断开保留草稿，迟到回执按笔记和操作 ID 结算。Jade 获得授权的笔记引用和最小出处，正文由 Notes 鉴权读取。不得用本地导出模拟互通。
5. 第三方输入按类型、大小、解包预算和结构逐层检查。只导入匹配记录，冲突显式跳过或替换，保留失败原因并验证重试幂等。模板仅支持登记的变量、格式和过滤器，不执行表达式脚本或加载外部文件。外部服务不可用时本地搜索、阅读、标注和导出仍可用。

### 规范增量

| 增量 | 文件 | 现行 → 拟交付 | 验收 |
|---|---|---|---|
| SD-01 | `docs/specs/reader/library-workspace.md` | 平级、三排序、题名作者覆盖 → 规则、层级、主次排序、元数据预览与批量回执 | AC-01 |
| SD-02 | `docs/specs/reader/library-search-index.md`（新增） | 单书查询 → 原文索引版本、范围、取消、失效和回访 | AC-02 |
| SD-03 | `docs/specs/reader/reading-annotations.md` | 锚不可变、三式标注 → 替代记录、独立摘录、样式与受控清除 | AC-03 |
| SD-04 | `docs/specs/reader/notebook-and-interoperability.md` | 本书抽屉及本应用回导 → 来源状态、笔记视图、第三方输入、引文及受控交接 | AC-04、05 |
| SD-05 | `docs/specs/reader/readest-interface-parity.md` | 基础界面 → 四组新状态、差异、失败及双端实机依据 | AC-06 |

设计、路线和归属表在合入时单独登记事实，已有规格只按实测更新。

### T-00 冻结（2026-12-25）

- **固定源码与基线**：Readest 71 链接全中（50 文件，`3cc39ad7…`）；Reader 实际基线 `d553016`（含已归档 015～017）；图位为 11-notebook / 19-notes（图册条目未标 done）。
- **环境事实**：Windows 上 `--server vm` 已退役；`auto service --server rust` 为开发可用轨。`auto trans` 单文件 ts/rust 不能消费本仓 front 模块（frontend refused）；a2r 编译 `src/front/libview.at` 的探针路径失败，front 视图函数只能经真实 Vue 构建验证：`auto-ui-tool gen-vue` + Vite + cargo dev 的预构建交付（`prepare_assisted_build.py` 可作 018 预构建入口，本轮得 `n01-delivery.json`），每日门不构建。
- **检索选型（T-00）**：采用**按书分段的 JSON 索引文件**（`<data>/library-search/<book_id>/manifest.json` + 逐章 `seg-<chapter>.json`），只依赖 a2r 两端可用 `fs.*`；不新增数据库依赖（无已验证 SQLite FTS/中文分词绑定；`db.at` 是内存示例，不是数据库）。索引身份 `book_id + source_hash + parser_revision("ls1:<fmt>:v1") + index_version("ls1")`；manifest `state=ready|skipped`（`no_text`）；段写后读回校验并在 manifest 存 `ph1` 摘要。检索先复核身份/摘要，任一不符记 `stale`/`corrupt` 并跳过；活跃书集合由 `library.json` 决定（移除书不参与、旧结果不可用）。建索引进度 `state.json` 支持 start/step/cancel/rebuild（cursor 续建）。
- **预算（T-00 冻结）**：沿用 009 移交的 1000 条合法 metadata 首次加载 ≤15s、warm 查询/排序/过滤 ≤3s；018 新增：1000 书固定 fixture 全量索引重建 ≤15s、跨书首查 ≤5s、warm 查 ≤3s。2026-12-25 开发后端（rust，机器有他方构建负载）实测：1000 书（每书 1 章、正文 2 段）首次 rebuild 探针 7.575s 因 force 缺陷跳过索引而作废；修复并改用 `chapter_json_with_record`（书录复用，去掉逐章全量 `books_json` 的 O(N²)）后真正 16 步 force rebuild 2.339s、first search 0.405s、warm 0.385s、status 0.196s；debug 交付二进制修复前实测约 134.5s，修复后待正式重测。此为开发探针结果，不是正式 gate。
- **搜索口径**：query ≤200 字节；limit 0→50 / 1..200；命中返回 book_id、章号/章题、para_idx、start/end（trim 后段文本的 UTF-8 字节偏移）、occurrence（段内 1-based）、para_text；同段逐命中、按活跃书顺序；分页 total/next_offset；`skipped[]` 给 `not_indexed|stale|no_text|corrupt|failed` 原因；`truncated` 仅表示 40MB 扫描预算截断。`search_all_json` 为独立新入口，`searchv2.search_book_v2_json` 原合同不变。共享笔记不进本地索引；既有 `/api/fp/note/search` 继续由 Notes 按其授权范围裁剪。正则/邻近词/变音符高级检索仍待 T-03 后续实现（未在 T-00 放宽合同）。

## 6. 测试设计

均未执行。拟建 `tests/product/verify_library_notebook.py`。在干净隔离目录依次执行 `python -B tests/product/verify_library_notebook.py --profile vue --auto-bin <auto> --out-dir <新目录>` 和 vm 同参命令。桌面使用真实 AV，旧工具跳过项不可替代窗口交互。复用 [千书校验](../../tests/product/verify_library_view_pipeline.py) 和 [笔记回归](../../tests/product/verify_notebook_interop.py)，分别执行 `python -B tests/product/verify_library_view_pipeline.py --server vm --auto-bin <auto> --out-dir <新目录>` 及 `python -B tests/product/verify_notebook_interop.py --profile vue --auto-bin <auto> --out-dir <新目录>`，后者另跑 vm。

| 用例 | 输入和真实操作 | 独立核对及失败对照 |
|---|---|---|
| V-01 | 千本自制书、丛书 0/2/10、空字段及同名书。保存嵌套规则、切主次排序、全选跨页结果、批量改状态、撤除恢复后重启 | 与独立期望 ID 全序和总数比对。构造组环、损坏规则和中途停止，核验旧库、旧标注摘要。记录冷载、热查和峰值 |
| V-02 | 联网查同名异版、逐字段接受、隐藏封面、批量刷新、导入混合清单、详情另存原书 | 核对封面像素、覆盖来源、逐书结果、目标组和另存文件摘要。离线、坏图及写失败不能改原件或抹去人工覆盖 |
| V-03 | 两书相同词句、同段两次、跨标记中文、扫描页、旧修订和移除书。中断重建，跳到第二处再返回 | 独立扫描语料比对命中和位置。冷启动、切章和恢复后核对原句高亮。越权共享笔记、过期和已删书不得泄露。正则超限提示并可继续检索 |
| V-04 | 创建命名书签、摘录、交叉高亮和同文标注，调整范围、按色筛选、重排、取消后确认清除 | 读回 ID、定位及像素。坏范围不覆盖旧锚，重启后删除不复活。清除前后书签、摘录和 Notes 保持不变 |
| V-05 | 对照四种来源状态，切标签时制造在途保存和修订冲突，停服再恢复。Notes 主窗口改文，Jade 接收选定引用再回访 | 验证已关联、确已删、直接来自原文和历史未知。重启仍是同一笔记、第二处原句。越权或接收方离线给出明确结果，未确认零交接 |
| V-06 | 自有及三方真实格式的自制样例，重复导入、错书、歧义同句、截断容器、模板预览及二维码回访 | 核对逐条增量、冲突、拒绝、导出内容和图片可读性。无效引用、撤销或越权均不显示内容，拒绝时原文件摘要不变 |
| V-07 | 1200×800、375×812、明暗和真实输入。逐一回放图位、规则编辑、输入法、错误与重开。手写及校对做限定探查 | 截图与操作同版本。抽屉关闭后焦点正确，批量操作不越界。笔迹和校对另列是否可交付，不计入已通过的普通标注 |

## 7. 验收标准

- AC-01（work，V-01～02）全库规则与排序准确，操作可逆，书目覆盖、封面、导入和原件互不污染。
- AC-02（work，V-03）跨书原文和已授权笔记分别检索，点击结果能精确回访，未覆盖范围可见。
- AC-03（work，V-04）样式、范围、书签、摘录、清除与重排通过，原 ID 和旧版锚保持有效。
- AC-04（work，V-05）来源不误报、保存不串书。Notes 与 Jade 各自有真实成功、拒绝及冷回访证据。
- AC-05（work，V-06）导入可重放，外部格式与自有格式隔离，导出能读回，深链可验证。
- AC-06（review，V-01～07）冻结同一提交并独立复演，核对图册、服务版本及未测项，逐项辨明旧测试限制。
- AC-07（merge）复跑合入组合，SD-01～05、证据和导航一致后交付归档。

## 8. 执行步骤

拟使用 `D:/autostack/.wt/reader-018/auto-reader` 和 `codex/reader-018-dev`。与 015～017、019、020 先协调书架、阅读壳、目录和定位接口，再按单一写入者顺序接入共享文件。独立模块和用例可并行。

- [ ] T-00 · work · 无前置。冻结源码、样例、图位、检索选型、兼容与性能基线，建立新驱动和接收方探查。V-01～07，AC-01～06。
- [ ] T-01 · work · 依 T-00。扩展 `catalog.at`、`libview.at`、`bookshelf.at` 并建 `shelves.at`，完成规则树、全库排序和选择。V-01，AC-01。
- [ ] T-02 · work · 依 T-01。实现 `book_detail.at` 书目差异和原件另存，联测 `ImportSelected` 成功、取消、失败。V-02，AC-01。
- [ ] T-03 · work · 依 T-00 和格式定位接口。新建 `library_search.at`，串联书架、`DoSearch` 和文档命中回访，验证失效。V-03，AC-02。
- [ ] T-04 · work · 依 T-03。接入 `annotations.at` 替代记录、标注导航、工具栏与范围确认。V-04，AC-03。
- [ ] T-05 · work · 依 T-04。修正 `FpEditStart` 来源，完成多页签、冲突、Notes 和 Jade 交接。V-05，AC-04。
- [ ] T-06 · work · 依 T-05。接入 `annotation_exchange.at`、`DoImport`、`DoExport`、卡片与深链。V-06，AC-05。
- [ ] T-07 · work · 依 T-02、T-06。双端重跑并记录实机差异与交付建议，准备 SD-01～05。V-01～07，AC-01～05。
- [ ] T-08 · review · 依 T-07。实施暂停，同工作树独立复演并提交 `docs/reviews/reader-018-r1.md`。AC-06。
- [ ] T-09 · merge · 依 T-08 通过。复验组合和导航、登记提交与残余边界并归档。AC-07。

## 9. 复审记录

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-06（ReadEra 解析，进行中） | outcome: progress | worktree commit `d118920`。`annotation_exchange.at` 增 ReadEra `.bak`（zip）解析：`zip.list_json` 找根或任意子目录的 `library.json`（上限 8MiB）→ `zip.read_text` → `ax_readera_entries` 读 root.docs[].citations/bookmarks 的 note_body/note_extra 映射 excerpt/comment/bookmark；新增 `POST /api/library/annotation-exchange/preview-file {book_id,path}` 与 `/import-file {book_id,path,on_conflict}`，解包后复用同一 quote 候选/唯一锚转换与 `import_annotations_json` 核验（无唯一匹配 manual_required；非 zip/缺 library.json 具名失败）。开发 API 检查 `test_readera_api.py` 全 PASS：329B 自制 zip（条目 some/book/library.json）→ format=readera、count=3/matched=3（comment readera note+"original"→ch1 para1 occ1；excerpt "Fixture book 0001."→ch1 para0 occ1；bookmark "managed original"→ch1 para1 occ1）→import-file added=3，GET kinds=['bookmark','comment','excerpt']；不存在 zip 路径被拒绝。未完成：引文卡四布局/程序排版 PNG/本地保存、受控引用 ID 与深链/二维码撤销、人工选候选匹配 UI、永久 gate（此前 Readest JSON、Moon+ `.mrexpt` 已支持）。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-06（Moon+ 解析，进行中） | outcome: progress | worktree commit `24cfc43`。`annotation_exchange.at` 增 Moon+ Reader `.mrexpt` 明文解析（3 行头后 `\n#\n` 分隔块；标记位 13="0" 时 line 11 为 note、line 12 为原句，否则纯高亮→excerpt；带 note→comment），与 Readest JSON 共用 `ax_payload_entries` 自动识别和同一 preview/import 接口（唯一 quote 段锚才转 import，歧义/无候选 manual_required 零写入）。开发 API 检查 `test_mrexpt_api.py` 全 PASS：199B 自制 mrexpt 2 条 → format=mrexpt、count=2/matched=2（`original`→excerpt ch1 para1 occ1；`Fixture book 0001.`+moon note→comment ch1 para0 occ1）→import added=2，GET kinds=['comment','excerpt']；原 Readest exchange 回归仍 PASS。未完成：ReadEra `.bak`（zip 中 library.json 的 citations/bookmarks）、人工选候选匹配 UI、四种引文卡预览与程序排版 PNG、受控引用 ID/深链/二维码撤销、永久 gate。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-06（交换后端，进行中） | outcome: progress | worktree commits `ffc9982`、`08b73ce`。新增 `src/back/annotation_exchange.at` 与 `POST /api/library/annotation-exchange/preview`、`/import`：解析 Readest JSON 导出（$format=readest-annotations；type=annotation|bookmark|excerpt→highlight|bookmark|excerpt；text 原句、note 批注、style/color 保留为 canonical_style）；逐条在本书正文里按 quote 枚举候选 (chapter_number, para_idx, occurrence)。唯一候选→helper 转换：新 uuid + 段锚+quote+comment+tags+样式，组装 reader-annotations-export 文档交既有 `import_annotations_json` 逐项核验；多候选/无候选→`manual_required` 返回 manual(candidates) 且零写入；非 Readest 载荷拒绝。开发 API 检查 `test_exchange_api.py` 全 PASS（md fixture 1 章 2 段）：预览 2 条均 matched（original→ch1 para1 occ1；Fixture book 0001.→ch1 para0 occ1）→import ok added=2，GET annotations 得 highlight("cross note","original")+excerpt("excerpt note","Fixture book 0001.")；quote "a" 预览 ambiguous=1，import `manual_required` 且仍 2 条；不存在原句 unmatched=1；非 readest 拒绝。当前明确只支持 Readest JSON；ReadEra .bak、Moon+ .mrexpt 专用解析、人工选择匹配 UI、四种引文卡面与程序排版 PNG、受控引用 ID/深链/二维码撤销仍待实现；永久 gate 未建。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-05（来源状态，进行中） | outcome: progress | worktree commit `42ecfbc`。新增 `src/back/notebook_source.at` 与 `<data>/notebook-sources.json` v1（按 note_id 持久记录 state=linked|direct|deleted|unknown，不保存 Notes 正文）：`POST /api/library/notebook-source/observe {note_id,has_match}`（has_match=1→linked，若此前 direct 保持 direct；无 match 时仅此前 verified linked 才降 deleted，否则 unknown）、`POST /api/library/notebook-source/mark {note_id,state}`、`GET /api/library/notebook-source/state?note_id`。reading_page FpEditStart 现在在 quote(+CFI) 对照后调用 observe；对无记录的旧笔记不再由“同句缺失”反推 deleted（暂态 unknown→observe 结果），模板增补 linked/来源批注在架、direct/来自原文 标签；FpCreateSubmit 捕获成功从 `note.note_id` 标记 direct。开发 API 检查 `test_notebook_source_api.py` 全 PASS：从未知 note → observe 1 得 linked → observe 0 得 deleted → 再 1 恢复 linked；mark direct 后始终 direct（含无 match）；文件落盘、冷重启后状态仍 linked/direct。未完成：Notes 真服务端到端与界面显示/回访实机、保存冲突与多页签、Jade 显式引用交接与撤销授权、永久 gate。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-04（界面，进行中） | outcome: progress | worktree commit `cdb8952`。reading_page.at 注释对话框新增「摘录」kind 按钮；注释抽屉新增类型/颜色筛选切换（`.AnnFilterKind`/`.AnnFilterStyle` 配合 `ann_pass` 过滤 .anns 渲染）、上一条/下一条回访按钮（`.AnnPrevNext`）、「清除批注」入口与确认块（confirm=0 显示「清除本书 N 条本地批注？书签、摘录与共享笔记不受影响。」；取消不改动；确认后调用 annotations-clear confirm=1、显示「已清除 N 条批注（书签、摘录保留）」并 reload anns/paragraphs + AnnRedraw）。Vue 实机冒烟（md 书，4 条：bookmark/excerpt(underline blue)/highlight(red)/comment）：抽屉筛选项初始 `类型：all`/`颜色：all`，点击类型→`类型：highlight`、点击颜色→`颜色：red`；清除确认文案与计数显示，取消后 API 仍 4 条，确认后提示已清除 2 条，API 尚存 kinds `['bookmark','excerpt']`，pageerrors[]；截图/summary 固化 `docs/plans/evidence/018/t04-annclear-smoke/`。未完成：上一条/下一条实点回访、范围调整（先核验新记录再撤旧显示）、动作重排、颜色不透明度/复制保换行、逐项跨页能力、以及永久 gate。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-04（后端，进行中） | outcome: progress | worktree commit `4c50065`。注释新增独立 kind `excerpt`（`annotations.kind_ok` 与 `jsonx.valid_annotations` 同步放行；沿用既有 v1/v2 锚与样式核验）。新增 `POST /api/library/annotations-clear {book_id, confirm:0|1}`：confirm=0 只回 `would_clear` 计数、零写入；confirm=1 仅清除本地 highlight/comment（保留 bookmark 与 excerpt；共享 Notes 不在本地文件），重写前逐条 re-emit/version 重算；返回 cleared/kept/count。开发 API 检查 `test_annclear_api.py` 全 PASS：建 bookmark、excerpt、带样式 excerpt、highlight、comment 共 5 条 → confirm=0 `would_clear:2` 且 IDs 顺序不变 → confirm=1 `cleared:2` → 仅剩 ['bookmark','excerpt','excerpt']，bookmark/excerpt IDs 保留、highlight/comment 移除；再次 ask `would_clear:0`。未完成：阅读页清除确认 UI（计数/取消/确认）、按章与样式/颜色筛选、上一条下一条回访、动作重排与颜色不透明度/复制保换行、范围调整（核验新记录后再撤旧显示）、永久 gate。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-02（界面续，进行中） | outcome: progress | worktree commit `9e11f74`。book_detail 增元数据行（丛书/序/出版/页/字）、「导出原书」按钮（POST `/api/library/books/:id/export-original`，显示「原书已另存：<path>」）与「隐藏封面／显示封面」切换；新增标量路由 POST `/api/library/metadata/cover-hidden {book_id, hidden}`（只改 override.cover_hidden，其余 overrides 原样保留）；bookshelf 头部新增「刷新元数据」按钮（调用 batch-refresh，显示检查/变更/拒绝计数）。实机 Vue 冒烟：详情页元数据行 `丛书：山雨集 · 序 2 · 出版 1951-02-02 · 页 101 · 字 50007`；导出回执 `原书已另存：…/exports/originals/d7da87cc-….md`；隐藏后回执 `封面已隐藏（书架网格/列表显示纯文字卡）`、按钮变「显示封面」、API `cover_hidden:true`、回书架该卡 `hasImg:false`、pageerrors[]；截图/summary 固化 `docs/plans/evidence/018/t02-detail-smoke/`。过程中修：`json.from_value({})` 被 a2x 判 empty object literal（改带字段 body）；`json.stringify(...)` 组 payload 传 save 未达（改标量 cover-hidden 路由；save 仍为通用 payload API）；隐藏回到书架仍用旧 cache（改为成功后 `store.Reload()`，实机验证立即生效）。未完成：在线元数据查找/确认/逐字段来源预览、封面替换的更完整验证、设置搜索定位、外部链接待打开预览、离线/坏图/写失败反例、批量刷新 UI 的独立驱动与永久测试门。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-02（进行中，核心数据层/API） | outcome: progress | worktree commit `87472d3`（`libmeta.at`、api 路由、shelves 消费、卡面 cover_hidden）与 `ae15216`（所有卡补 `cover_hidden:false/true` + 隐藏封面 Vue 冒烟证据）。新增 `src/back/libmeta.at` v2 `library-metadata.json`：`parsed` 层（series/series_index/published/publisher/pages/words/language/isbn/description）与 `override` 层（上列 + cover_hidden）；有效值 override 非空/数值>0 优先，否则 parsed；保留 series_index 原字面（"0"/"2.5"）。API：GET `/api/library/metadata`、POST `/api/library/metadata/save`（payload）、POST `/api/library/metadata/refresh`（重解析 Markdown frontmatter/PDF pages，返回逐项 changes）、POST `/api/library/metadata/batch-refresh`（≤200 书逐项变更/unchanged/refused）、POST `/api/library/books/:id/export-original`（先对比源 sha256，导出副本后再验一致；返回 path/bytes/sha256）。`shelves.meta_lines` 改读 `metadata_effective_lines`，view-extras/view cache/排序有效值跟随 override。隐藏封面：`build_view_cache18` 给每张卡加 `cover_hidden`（true/false），bookshelf grid/list 对隐藏书显示纯标题/作者或首字面板、无 cover/jacket img。开发 API 冒烟 `test_metadata_api.py` 全 PASS：import md→refresh 从 frontmatter 解析 9 字段→save override 生效且 parsed 层不变（series "人工丛书"、index "0"、cover_hidden true）→view-extras meta 反映→batch-refresh（1 unchanged/1 changed）→export-original sha256 与文件一致。隐藏封面 Vue 冒烟（1000 书 v2 fixture，44 hidden）：网格 48 卡中 1 hidden 无 img / 47 非 hidden 均有 img；列表同结果；pageerrors []；截图 `docs/plans/evidence/018/t02-smoke/{grid-hidden,list-hidden}.png`。未完成：在线元数据查找/授权确认/逐字段来源预览、封面替换/隐藏入口的详情 UI、批量刷新 UI 与逐项结果呈现、设置搜索定位、外部书目链接待打开预览、离线/坏图/写失败反例与正式门。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-03（后端/界面进行中，r3 续） | outcome: progress | worktree commits `9721d5d`（跨书搜索 UI + reader landing）、`ef7c410`（force rebuild 修复 + 书录复用优化）。T-03 UI：bookshelf 头部新增「跨书搜索」按钮与面板（输入 query、调用 `/api/library/search-all`、显示「已检索 N 本书 · 命中 X 处 · 跳过 M 本」、逐条结果《书名》章¶段 + 段文），点击结果经 sessionStorage `ar-018-search-jump` 带上 book_id/chapter/para 路由到 `/book/:id/chapter/:ch`；reading_page Init 消费该目标（仅同书同章、真实书）→ 清 session → `JumpTo(ch, para)`（`para-marked` 当前段、`restored_note` 已跳转）。Vue 实机冒烟（1000 书 fixture + 预建索引）：摘要「已检索 1000 本书 · 命中 1000 处 · 跳过 0 本」，首条点击后 URL `#/book/d7da87cc-…/chapter/1`、`已跳转：第 1 章 ¶1`、`.para-marked` 1 个、session 已清、pageerrors []；截图/summary 固化 `docs/plans/evidence/018/t03-smoke/`。更正并修复：上一 bullet 的「rebuild 7.575s」实为 force 缺陷跳过全部索引的扫描（非 rebuild）；state 加 `force` 后 `rebuild` 真正重建（先测 96.41s）；再以 `library.chapter_json_with_record(book_id,rj,number)` 复用 step 已 parse 的 book 记录、去掉逐章 `books_json` 的 O(N²) 后，dev rust release 实测 16 步 force rebuild 2.339s、first search 0.405s、warm 0.385s、status 0.196s。`test_search_api.py` 在修复后再次全 PASS（1000/1000 ready、偏移30/38、stale/移除不泄漏）。未完成：debug 交付二进制重测（修复前 134.5s）、跨账号/Notes 越权与过期实测、正则/邻近词/变音符高级检索、永久 `verify_library_notebook.py` 门与双 profile 正式证据。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-00（冻结）/T-03（后端进行中） | outcome: progress | worktree code commit `194a460`（library_search.at + api routes）。T-00 冻结写入 §5「T-00 冻结（2026-12-25）」：索引选型=按书分段 JSON（manifest+逐章 seg，identity=book_id+source_hash+parser_revision+index_version），预算沿用 009 + 018 新值（1000书 rebuild≤15s、首查≤5s、warm≤3s），并记录开发实测（rebuild 7.575s、first search 4.725s、warm 0.988s、status 0.55s；1000 书每书 1 章 2 段）。T-03 后端：新增 `src/back/library_search.at`：`manifest.json`/`seg-<chapter>.json` + `state.json`（start/step/cancel/rebuild，cursor 续建）；逐章建索引并读回校验，`state=ready|skipped(no_text)`，`stale|corrupt` 不返回旧命中；`POST /api/library/search-index/manage`、`GET /api/library/search-index/status`、`POST /api/library/search-all`（query≤200 字节、limit≤200、分页 total/next_offset、逐命中 occurrence/start/end（UTF-8 字节）、章题/段文本、skipped 原因、searched/indexed 计数、truncated 40MB 预算）。dev rust service 以 1000 书 fixture 验证：初始 counts total=1000 missing=1000 → rebuild 后 ready=1000、missing=0；`search "original"` total=1000、limit200 分页、start30/end38 与独立偏移一致；book_ids_json 过滤命中 2→改 source_hash 后 stale 跳过 → 移除 record 后无该书法（越权/已删不泄漏）；重跑 `test_search_api.py` 全 PASS。未完成：跨书搜索 UI（bookshelf 面板/回访）、越权/过期 Notes 的跨域实测、正则/邻近词/变音符高级检索、永久 `verify_library_notebook.py` 门及双 profile 正式证据。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-01（进行中，r2 增量） | outcome: progress | worktree code commits `591adc3`（`363d86e` 之后）、`0c18485`（引擎资产 manifest 重算哈希）。已把扩展视图接入产品 UI：`book_store.at` 的 Init/Reload/查询/翻页共 5 处 cache 与 15 处 page 调用改用 `build_view_cache18`/`page_view18`（新增 `sort2`、`shelf_filter`；`set_sort` 经新标量路由 POST `/api/library/shelves/sort` 持久化；catalog prefs 的 sort_by 枚举扩到 11 个新键）；`bookshelf.at` 主排序可循环新键、新增「次排序」按钮、新增消费 `/api/library/shelves` 的「智能书架」规则行（显示名称+评估计数，点击按评估出的 ID 集过滤，活动态用 `active_shelf`）。真实 Vue 冒烟（1000 书 fixture，规则命中 190）：LOAD 后智能书架行 `在读·文本 190` 可见，点击后「匹配 190 本」，次排序点一次变为「次排序：作者」，pageerror 空；截图与 summary 已提交 `docs/plans/evidence/018/t01-smoke/`（`68d8dbf`）。前置 `prepare_assisted_build.py --name n01 --sync` 得 `reader-018/build/n01-delivery.json`（含 AV 预编译），其 UI 经 5 次 light gen-vue/vite 重建修掉实机阻塞：`json_text_of` 不能编码任意 JSON（改 `json.stringify`）、`json.parse` 零补位 recent key 会抛（改直接 `.to_int()`）、`sidx_pad` 与 `k1=zero` 触发 a2r 移动后置空（改为不移动的局部复制/缺失列表不改写 k1）。未完成：T-01 规则编辑器与差异预览 UI、永久自动化门（现为 scratch 冒烟）。

- 2026-12-25 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-00/T-01（进行中） | outcome: progress | worktree=`D:/autostack/.wt/reader-018/auto-reader`，branch=`codex/reader-018-dev`，代码提交 `363d86e`（父 `d553016`）。T-00：71 处固定提交链接核验完成；确认 Windows 上 `--server vm` 已退役（`ace.service/vm-retired`），开发用 `auto service --server rust -B …` + 独立 `AUTO_READER_DATA`；`auto trans` 单文件 ts/rust 对本仓前门不适用（frontend refused）。T-01 后端落地：新 `src/back/shelves.at`（`<data>/library-shelves.json` v1：hierarchy/rules/prefs；AND/OR 规则树深度≤6、子数≤16、值≤64 字节；叶 field=author|tag|status|format|series，cmp=eq|contains|starts_with|ends_with；exclusive 按 priority 分配；组环拒绝；损坏/未知版本具名拒绝并保留原文件）与路由 GET `/api/library/shelves`、POST `/api/library/shelves/op`（preview/save_rule/delete_rule/set_parent/set_sort）、GET `/api/library/view-extras`；`src/front/libview.at` 新增 `build_view_cache18`/`page_view18`（旧 build_view_cache/page_view 签名语义不动；新增 11 个排序键、主次排序、缺失值排末尾、shelf 过滤）。实测（rust dev service，1000 书 fixture：丛书 0/2/10/2.5/空、空字段与同名书、200 本 progress、metadata）：preview count=190 与独立 oracle 相同；save_rule→evaluation 190；坏规则与组环拒绝且 shelves 文件 SHA 不变；set_sort 读回；view-extras 1000 条。未完成：索引选型探针与性能基线、永久 `tests/product/verify_library_notebook.py` 驱动、bookshelf/store UI 接线（`book_store.at` 仍调旧 cache/page_view）、`page_view18` 浏览器实机验证（a2r 后端不能编译 front `libview.at`，该探针路径失败；不能据此宣称排序验收通过）。

- 2026-12-24 · stage: work | plan_id: READER-018 | plan_revision: 1 | task: T-00（进行中） | outcome: progress | worktree=`D:/autostack/.wt/reader-018/auto-reader`，branch=`codex/reader-018-dev`，实际基线 `d553016`（原 `base_commit=ed89488` 溯源保留，含已归档 015～017）。已核验计划内 71 处 Readest 固定提交链接：50 个唯一文件均存在、行号均在范围内、SHA 均为 `3cc39ad7…`（JSON 在 `D:/autostack/plan-artifacts/reader-018/t00/readest-refs.json`）。继续完成检索选型、基线与接收方探查。

- stage: new | plan_id: READER-018 | plan_revision: 1 | outcome: pass | next: work T-00。按七计划讨论与先出图后开发要求起草，依据 Reader `ed89488`、Readest `3cc39ad7`。待实施和独立复审。

## 10. 待澄清事项

- T-00 由 Reader 负责人对千书固定样本记录冷载、热查、索引时间、磁盘和内存，核对 009 移交预算。未确定预算前不报性能通过。以两端均可中断和恢复为选型前置。
- Reader、Notes、Jade 和 AutoOS 负责人核实现有公开交接及撤销方式，提供可复验的开发授权、版本和示例后启动真实交接。若缺能力，登记最小前置，禁止用伪成功关闭 AC-04。
- 手写与校对由 Reader、AutoUI 在 T-00 列出重排和触笔可行性证据，再由产品负责人决定纳入修订或保留缺口。云端删除与跨设备行为随 020 核验，系统深链注册由 021 核验，均需按单项留存。
