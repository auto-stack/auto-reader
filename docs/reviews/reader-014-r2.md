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
