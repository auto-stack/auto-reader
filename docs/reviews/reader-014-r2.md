# READER-014 r2 · 独立复审

## 第一次终审 · 2026-12-20

| 字段 | 核验结果 |
|---|---|
| plan_id / plan_revision / review_scope | READER-014 / 2 / final |
| verdict | **needs_fix**。重开 T-02、T-04，T-05 保留重启与修订证据，待修复后核对回归。暂不归档 |
| 复审人 | Codex 独立上下文 `/root/review014`。未参与实施。只提交本复审，主计划 §9 由主持人登记 |
| 工作树与分支 | `D:/autostack/.wt/reader-014/auto-reader` · `codex/reader-014-dev`，进场及落笔前均无未提交改动 |
| base | `6222c1e73d254ed0137c9066b4f72e33013eadec` |
| reviewed_commit | `941ddaa16b9c14fa8896b0c0dd71c1f85728ba75`，产品末次变更 `e61fa6360064769170fb7f85f0e8a607f0f63db6`。本次文档提交不改变被审实现 |
| 合同 | 主检出 `491d296e5388ce2dbf437aacc031af75841daf49` 的 `docs/plans/014-autodown-books-and-card-reading.md` T-01 至 T-05，接受实施方直接交接。读到的 §9 仍为 executing 0/5，未把待补的簿记视作验收凭据 |
| 语义摘要 | SHA-256 `5d47a80f4128ebc74190434f67192907e5198bf6752395343c02c11094ff0ef9`。UTF-8、LF，取 `# READER-014 · ` 后至 `## 9.` 前并去首尾空白 |
| 技能 | `auto-plan-review/SKILL.md` SHA-256 `190740984be43036d887bb2523db015300aa80517506b59ea3aa1d992fcf3489`，已按 test-discipline 检查准备和用例计时 |

### 两项可重现的问题

**F-01 · 阻断 T-04，跨段卡选中后段时无法回到首段。** 在已生成的 Vue 页面从书架打开《唐诗三百首》第一章《行宮》。通读显示元稹和两段诗文，点“卡片”后只余卡题与两段诗文，进度为 `p0002 / tangshi-001-s001`。在卡内双击第二段，Playwright 以 `.autodown-book p` 最末元素左上角为原点双击 (48,12)，确认 `GET /api/library/progress?book_id=…` 的 `locator.range.start` 变为 `p0003 / tangshi-001-s001`。点“回到原文”后，作者再次出现，持久化结果却为 `p0003 / ""`。合同要求返回首段，即 `p0002 / ""`。只断言全文出现无法识别这个问题。

[阅读页](../../src/front/pages/reading_page.at) 中 `AdChoose` 写入卡的 `first`，`AdSelected` 将当前目标改为选中段。`AdRead`（2817 行）清卡号后直接保存，沿用了后段目标和选区。修复应从当前卡恢复首锚，清理失效选区，验证再次保存与重新打开仍指向首段。补回归时对照无选区直接返回、段内五卡及跨段选后返回。原生和 Vue 共用该处理器。

**F-02 · 阻断 T-02，导入成功后首次读取即“内容缺失”。** 用 [API 测试](../../tests/product/test_autodown_reader.py) 的 `pack` 各写一份有效摘要的 `book.json` 和 `story.ad`，分别设置不同 `edition`，通过 `add` 导入目录，再用所得 ID 请求 `/api/library/chapter?book_id=…&number=1`。

| 源文，LF 用转义表示 | 实际结果 |
|---|---|
| `# Story ^c1\n\n::card red Begin\n\nspring ^p1\n` | ok，正文可读，卡首尾均为 p1 |
| `# Story ^c1\n\n::card red Begin\n\nspring\n` | ok，章名“内容缺失”，空正文 |
| `# Story ^c1\n\n::card red Begin\n\nspring ^p1\n\n::card blue More\n\nsummer\n` | ok，同样整章丢失，连第一张可读卡也无法加载 |

[书包入口](../../src/back/bookpack.at) 在 `ad_row` 传入 `validate`。[Rust 绑定](../../src/back/reader_autodown/engine.rs) 第 49 行提前返回，跳过第 80–89 行的连续卡锚点校验。`ad_read` 在发布后执行完整索引才发现失败。导入成功必须意味着整章可读。对 Reader 无法定位的卡应在发布前给出明确诊断并保持书库不变，或支持完整读取。覆盖无锚首卡、无锚后卡及合法对照，检查单章入口、重启书库与十二本正例。使用纯 ASCII 复现可避免把另一条解析错误当成通过。

### T-01 至 T-05 证据

| 合同 | 对照与边界 |
|---|---|
| T-01 固定解析契约 | API 绑定 `parseBookChapter`，Vue 及原生经 `autodown` 只读属性消费同一源。复用 `engine-proof.log` 的 1,594 章、11 卷首、8,946 卡、26,796 段、3,697 句群和 19 条非学习项。API 核对《学而》五个句群、史记跨段和坏引用。发布应固定下列实际提交，`pac.at` 本地路径本身不锁版本 |
| T-02 导入与目录 | 12 本依序比对 ID、摘要、源文、Markdown 及每卡选文。重复导入、原文件移除后重启、旧包、缺文件、错摘要、失效引用有对照。F-02 是额外发现的拒绝路径缺口 |
| T-03 双端通读 | Vue 从书架到原书目录、史记两段、学而同段、唐诗诗文。原生四份 `evidence.json` 的 `routes.transitions` 确认从书架入阅读页，`routes.page` 无报错，章体与消息可查。这些状态记录没有逐像素复核原生字形。TXT/MD 已有 API 对照，当前交接的两份 XML 未包含 EPUB 打开回归，复审关闭前补足或引用同基线结果 |
| T-04 卡片与返回 | Vue 覆盖《学而》《长恨歌》前五张和《史记》卡片。原生 `native-shiji` 为 guan-origin、`native-tangshi` 为 p0002，均有 AdStudy 与 AdRead。独立实读《行宮》整诗一卡，F-01 阻止通过。全库卡范围逐字节对照覆盖表略与编目说明的排除 |
| T-05 定位、回归 | 重启、错误摘要拒写、段前插入与改卡题、原版笔记保留、拆段拒绝迁移、Web 选句批注及刷新恢复已有断言。原生 `native-7` 和 `native-8` 为同一书 ID，前者第三卡 xy-u003，后者 AdRead 回到同一锚点。修复影响导入和进度，应复验关联路径。012 集成验证由主持人另行负责 |

### 基线与用时

证据目录为 `D:/autostack/plan-artifacts/plan-014`。工作树与生成区的 13 个已改动 `src/` 文件逐字节一致。AutoUI `79bb6e3a611773f2bd403e44f1845d943b4fe1e7`，AutoDown `48cd962fbd4ada8bdc9411ceaf1e5cdd125aace9`（engine 0.5.0、autodown-core 0.1.0）。Rust 与 TS 书籍解析器及 BookReadingView.vue 三文件与生成区逐字节一致。内容仓 `f972adfad5daccb88a4808da625957e96e2837d1`，pilot-03。复验使用已备 dev `api2.exe` SHA-256 `b1dda7da46b79908edf87d76c2ae98f31f8d6f754eefcc060904fca528e8ce03` 与 `test-web3/assets/reading_page.js` SHA-256 `29e648b44dfc0defd5cae9f7896c663943eb2e95807c2b04b377900e0174377f`。

本轮仅用 Python -B 和既有 service、reader 辅助函数作临时定向观察，无新增仓库测试、无构建、未运行联合回归，无资源等待。下表秒数含服务与临时库清理，阶段按计时点相减。

| 本轮范围 | 执行与结论 | 发现/导入 | 启动准备 | 观察 | 清理 | 总计 |
|---|---|---:|---:|---:|---:|---:|
| Vue《行宮》选后段返回 | 1 次，F-01，首次临时观察含清理超过 10 秒，不作通过证据 | 0.222 | 1.161 | 3.631 | 9.528 | 14.542 |
| API 中文锚点对照 | 1 次，3 种输入。有效锚可读，两个无锚变体触发解析器切片异常，由绑定捕获并拒绝导入 | 0.182 | 0.216 | 0.062 | 0.005 | 0.465 |
| API 连续卡发布后首读 | 1 次，4 种输入。合法对照可读，两个 ASCII 反例触发 F-02，混合文本解析被拒绝 | 0.171 | 0.194 | 0.055 | 0.008 | 0.428 |
| 原生状态、XML、源文件与摘要核对 | 1 次，未跳过 | 未分计 | 0 | 未分计 | 未分计 | 0.057 |

复用实施记录，非本轮重跑。新增 pytest 调用链均直接使用预备工件，未见子进程补建。dev 后端构建尾条 5.74 秒、引擎准备尾条 1.92 秒、Vue 测试目录生成 10.11 秒，均独立于测试。旧版 `autodown-web.xml` 记录《论语》13.524 秒、《唐诗》5.830 秒超时失败，后经 `941ddaa` 修改静态测试服务发送方式。最终结果如下，单例均不超过 10 秒，模块的发现与清理未单独列报。

| 复用模块 | 逐例时长，单位秒 | 合计 |
|---|---|---|
| `autodown-api.xml` · test_autodown_reader | restart_and_anchors 0.473，invalid_packages_and_old_formats 0.211，pilot 各输入 lunyu 0.532、mengzi 0.431、zhuangzi 0.473、shijing 2.946、shishuo 1.074、shiji 3.529、zuozhuan 3.264、tangshi 2.843、honglou 3.270、sanguo 2.242、shuihu 3.505、xiyou 2.495，new_revision_does_not_rewrite_old_marks 0.267 | 15/15，跳过 0，27.596 |
| `autodown-web-final.xml` · test_autodown_browser | read_cards 的 lunyu 5.481、tangshi 5.015、shiji 5.590，selected_sentence_annotation 3.910 | 4/4，跳过 0，20.082 |

### 文档和交接

本轮冻结范围为本地书包导入、章卡阅读、AutoDown 定位与旧修订回访。现有 [书库合同](../specs/reader/real-library.md) 和 [注释合同](../specs/reader/reading-annotations.md) 需有可追溯的现行增量，特别是入口、修订身份和 `autodown_anchor`。当前变更集未包含正式设计增量，主计划负责人另行交接。未批准覆盖现有 EPUB 或 Notes 合同。尚待实施方修复 F-01 与 F-02、补回归和文档证据、按新提交复审，随后才可进行集成和归档。

## 第二次终审 · 2026-12-20

**READER-014 r2 · review_scope = final · verdict = needs_fix**。独立复审人、技能、工作树、分支、基线和合同摘要沿用第一轮。进场和落笔前检出干净，`reviewed_commit = 3e64d8fdd4fe41f2e2079f48675048851ac8c6a7`，产品修复 `82367c21dacdd3b27988f43962ce6521d6c4f17b`。本次仅追加评审记录。主计划 §9 由主持人维护。

### 修复复验与新增问题

- **F-01 已关闭。** `AdRead` 依当前卡 ID 取首锚，重置选区再保存。旧版 `r2-base-web.xml` 4.991 秒重现 p0003 与 p0002 不符。新用例 `test_return_to_first_anchor_after_later_selection` 等待实际进度响应，验证卡内双击 p0003、返回 p0002、清空引文、刷新恢复与“通读”入口。独立回放使用原《行宮》源文件、原首章元数据及仅保留首章的临时目录，实施记录另覆盖整本。
- **F-02 已关闭。** `ad_index` 将提前返回移至目标、区间、锚点检查之后，验证模式只略过 JSON 装配。旧版 `r2-old-api.xml` 1.399 秒重现错误 ok。独立重跑 `test_all_contiguous_cards_are_checked_before_publication`，无锚首卡及后卡经目录、清单、单章均拒绝，报出对应卡 ID，保留原书库；合法书包和单章重启可读。
- **F-03 阻断 T-02 的 Web 选择入口。** 空书库点“导入书籍”，从 Playwright `expect_file_chooser` 取文件控件的 `accept`。受审构建实际值为 `.txt,.md,.markdown,.epub`，缺少已承诺的 `.ad`。[Web 端口](../../src/front/file_host.ts) 第 32 行和生成的 `r2-web/assets/file_host.js` 第 182 行一致。[原生选择器](../../src/front/pages/bookshelf.at) 的扩展名已含 ad，仅改该列表不会改变 Web。强制传入 `books/tangshi/chapters/001.ad` 时还观察到 HTTP 415 和重试 409，[测试代理](../../tests/product/test_autodown_browser.py) 把二进制请求的 Content-Type 固定改成 JSON，不能用此现象推断正式服务拒绝二进制。关闭条件为 Web 书籍选择器列出 .ad 并保留旧格式，代理保留真实上传类型，选中该源文件后核实真实受管单章、打开原文及卡片。避免扩大成允许上传 book.json 或改变封面、字体的筛选规则。

**连续两次未通过的原因。** 首轮用书架内已由 API 导入的图书检查阅读器。第二轮修复了章卡校验和返回位置，但同一批测试仍跳过文件选择器。主计划 §9 需记录这一盲点。补测应从用户实际点击的入口开始，分别验证选择、上传、建档和读取，保留前两项反例。

### 合同与证据

- T-01 与依赖。复核 13 个已改动源文件与构建区一致，[规格](../specs/reader/autodown-reading.md) 的五个解析器及组件 SHA-256 全部匹配。AutoDown、AutoUI 和内容仓的锁定版本沿用第一轮。查阅 `verify-book-reading.mjs` 的逐章、逐卡、非学习内容及诊断断言。`r2-engine.log` 复跑全部十二种，计数与首轮相同，内部 7.784 秒，外层 8.378 秒。
- T-02 至 T-05。F-03 以外的导入、双端原有通读、卡片、批注和跨版对照沿用首轮及本轮复测。新原生 AdRead 集成的证据在本次落笔时尚待交接。旧格式引用 `plan-216/v3-joint-{txt,md}.log` 和 `v3-joint-third-epub.log`（012 的 48118fa 加 014 的 e61fa63），分别 5.241、3.775、8.050 秒。已查脚本对原字节、两次详情进入、文本锚、Foliate 真实正文与两个不同会话的断言。保留早前 EPUB 30.611、28.564 秒失败。014 的产品修复仅影响 AutoDown 专用 Rust 索引和 AdRead，旧格式路径未变；新联合版本由主持人另验。
- 规格增量固定于 `docs/specs/reader/autodown-reading.md`（本机字节 SHA-256 `7922a6fdca06d4e3f963cd107d8720b594e9bacc3b4646c04d3ace1e6f5631ab`）及 `real-library.md`、`reading-annotations.md` 两处入口，补充既有合同，未覆盖原格式。文中 Web 选择器承诺待 F-03 闭环，合并方再确认发布状态和索引。

### 计时与工件身份

本轮定向回放，复用 dev `r2-api.exe`（SHA-256 `bd848253c23c93f8729639406818c1ccd10f973fe1775d21544dad2ed29df274`）与 `r2-web/assets/reading_page.js`（`0b83612984004561c8cff8c86191107637e8b2cbde69c5622e1b4cd034a877e2`）。未构建、无联合执行、无等待。表中用例主体含已有辅助函数内部启动与清理，独立临时目录清理另计。秒数分项单独取近似值。

| 本轮定向范围 | 结果 | 导入 | 准备 | 主体 | 外层清理 | 总计 |
|---|---|---:|---:|---:|---:|---:|
| F-01 单章 Web 回放 | 1 通过 | 0.373 | 0.023 | 6.977 | 0.007 | 7.381 |
| F-02 API 重跑 | 1 通过 | 0.153 | 0.001 | 0.443 | 0.004 | 0.602 |
| F-03 Web 选择器及上传观察 | 1 确认遗漏 | 0.401 | 0.625 | 1.616 | 0.096 | 2.738 |
| 合同、规格链接、源码、依赖和 XML | 1 通过 | 未分计 | 0 | 未分计 | 未分计 | 0.090 |

复用实施结果，准备耗时为生成 157.123 秒、API 7.572 秒、Vue 16.152 秒。模块未单报发现与清理，JUnit 单例包含 setup、call、teardown。旧构建与修复构建均有一次到站超时，分别为 `r2-old-web.xml` 60.363 秒、`r2-web-anchor.xml` 22.345 秒，未到达产品断言，保留失败和 `r2-web-diag.xml` 5.807 秒的诊断记录。

| 复用模块 | 逐例秒数 | 合计 |
|---|---|---|
| `r2-api-tests.xml` | restart 0.694，invalid 0.489，pilot 依次 lunyu 1.107、mengzi 0.864、zhuangzi 1.348、shijing 3.659、shishuo 1.146、shiji 4.055、zuozhuan 3.400、tangshi 3.459、honglou 3.073、sanguo 2.403、shuihu 3.443、xiyou 2.489，new_revision 0.230，F-02 0.433 | 16/16，跳过 0，32.356 |
| `r2-web-tests.xml` | read_cards 的 lunyu 5.773、tangshi 5.440、shiji 6.095，selected_sentence_annotation 3.561，F-01 5.231 | 5/5，跳过 0，26.198 |
