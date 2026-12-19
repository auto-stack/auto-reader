---
plan_id: READER-014
status: archived
delivered: true
delivery_commit: cbd2f57caf4ffe9552237f73b82bfc36ea5786b6
updated_at: 2026-12-20
feature_name: AutoDown 书包、章节通读与卡片阅读
plan_revision: 2
current_step: 5
total_steps: 5
---

# READER-014 · 在 AutoReader 阅读 AutoDown 书籍

**已归档 · 5/5**　[交付报告](../../reports/reader-014-autodown.md) · [第三次终审](../../reviews/reader-014-r2.md) · [阅读规格](../../specs/reader/autodown-reading.md)

读者从本地书库打开一部经典，按原书目录通读，在当前段切换到学习卡，退出后再回到原文位置。首轮用《管晏列传》《学而》和《长恨歌》做双端实读，交付时覆盖全部十二种。

**输入合同**：[AutoDown 书籍源格式 v1](../../../auto-reader-books/docs/design/13-autodown-book-format.md) · [十二本真实书包](../../../auto-reader-books/books/README.md)。当前检出中内容仓位于 `auto-reader/auto-reader-books`，构建和测试允许显式传入其目录。正式解析器属于相邻的 `../auto-down` 仓库。使用独立工作树接入真实内容仓。证据见第 9 节。

**实施前基线。** auto-down 的 PLAN-087（`docs/plans/archived/087-autodown-book-reading-profile.md`）负责书籍语法、章与卡投影、持久锚点和 Vue／原生只读组件协议。现有 Reader 打开 TXT／MD 时在 `reading_page.at` 的 `scroll-pane` 中显示段落，EPUB 在 `doc-surface` 中使用 Foliate。Web 选择器只列 TXT、MD 和 EPUB，当前手动路径的 `.ad` 会被 `format_of` 识别为 TXT。本计划为 `.ad` 和书包增加专用入口，并在阅读页消费 AutoDown 的 `autodown` 只读组件。既有 Demo 的 `autodown { content: … }` 可作为最小挂载参照。

| 步骤 | 改动与依赖 | 验收 |
|---|---|---|
| T-01 固定解析契约 | 与 AutoDown 约定读单章、按 ID 取段/句群、列卡、取卡和输出阅读视图的接口。用内容仓 Python 原型生成可比对结果。确认 JS 与原生可消费同一解析语义 | 两个后端对《学而》段内五卡、《史记》跨段两锚、唐诗作者、缺卷和坏引用给出一致结果。发布时固定解析器版本 |
| T-02 导入与目录 | 在现有 `src/back/importers.at`、`library.at`、`catalog.at` 的书籍导入路径增加书包适配。读取 `book.json` 与按顺序的 `sourceFile`。作品、修订和持久章 ID 分开存储，支持卷首、分部、缺卷及旧书包的 `.md` 入口 | 导入 12 本，重复导入同一修订复用记录。重启仍有目录与来源；缺文件、错误摘要或不可解析章节可识别，不产生成功导入的残缺书籍 |
| T-03 章节通读 | 把 PLAN-087 T-04 的只读组件接到 `src/front/pages/reading_page.at`，通过章与卡投影和选区／跳转接口按章加载。原书标题参与导航，学习卡题和锚点只在相关功能中使用 | 在 Vue、原生 VM 各从书架打开《史记》读两段，确认无卡题插入；《学而》首段仍为一段；诗行、作者和卷首显示正确。现有 TXT/MD、EPUB 继续按原入口打开 |
| T-04 卡片阅读与回到原文 | 同一章树投影为卡片；按声明顺序上下翻卡，支持由卡跳回首段、由当前段选中相交卡。多卡共段时优先用段内选区或当前卡，位置仍不唯一时给出候选 | 《学而》首段依次读五张卡，《长恨歌》完整读五张，普通短诗读一张。学习模式跳过“表略”和编目说明；点击“回到原文”仍可看到它们 |
| T-05 定位、回归与发布前验证 | 在 `src/back/locator.at`、进度和批注接缝中增加带格式判别的 AutoDown 定位。存作品、修订、章 ID、段或句群 ID，卡进度另存卡 ID。划线另存引文与前后文，复用现有注释记录。跨修订迁移有歧义时可查看旧版或重新定位 | 重启回到同章同卡；前插一段、改卡题后，书签与笔记仍命中原段。重跑全库对拍和旧格式回归，在 Web、原生记录真实读、切卡、跳回与重启的结果 |

**实施顺序。** T-01 与 T-02 的书包发现、版本和目录部分可并行。书包发现与目录可在 PLAN-087 期间开发。T-03、T-04 的双端实读依赖 PLAN-087 T-04 的组件交付，正式接入用 T-05 验收过的版本。T-05 的本地进度与查找可提前用夹具开发。共享笔记后续通过 READER-011／013 的 Notes 接缝接入。本批终点是可以在本地真实阅读并稳定回到原文，AI 推送、社区和公开上架另行规划。

[PLAN-087 主检出登记补丁](../evidence/014/auto-down-087.patch)包含计划、目录登记和下一个候选号。

**首批回归材料。** 内容仓的 `books/shiji/chapters/062.ad` 和 `books/lunyu/chapters/001.ad` 覆盖两类卡声明。`books/tangshi/chapters/001.ad` 与 `250.ad` 覆盖整首和长诗拆段。`books/shiji/chapters/016.ad` 与 `043.ad` 覆盖表略及缺卷。每个源文件旁边都有同名只读 Markdown 供核对。十二本书的预期学习卡数、章数和段锚数见内容仓 `books/index.json`。


## 9. 实施与验收记录

2026-12-20 · r2 · executing · 0/5。用户授权并行推进 012 和 014，分别在独立工作树验证，再核对共用入口。014 工作树为 D:/autostack/.wt/reader-014/auto-reader，分支 codex/reader-014-dev，基线 6222c1e。AutoDown 087 已归档。先核既有解析语义与当前 ACE 渲染器，再按 T-01 至 T-05 逐项实测。[古籍阅读与学习卡界面设计](../../design/reader-ui/README.md)。

### 2026-12-20 · 第一轮实现与复验

**stage: work · r2 · executing。** 实施提交 fd7097d、e61fa63，测试修正 941ddaa。当前工作位 D:/autostack/.wt/reader-014/auto-reader，分支 codex/reader-014-dev。合并前在隔离目录核对共同入口。012 与 014 的合并试验不会改变工作位。正式归档需解决独立复审中发现的个案。

- T-01 解析器。AutoDown PLAN-087，@autodown/engine 0.5.0，auto-down 48cd962。Rust book_reading.rs 与当前解析器源 SHA-256 均为 d88ca178a3bd3a993d2628748c15045ca901591a8c60f114a40a8566fcfc81f7。verify-book-reading.mjs 实际双端核对 1,594 章、11 份卷首、8,946 卡、26,796 段、3,697 句群、19 非学习单元。准备 1.978 s，调用 6.140 s。
- T-02/05 数据验证。READER_BOOKS 指向主检出 auto-reader-books。READER_TEST_API 绑定 plan-014/api2.exe（b1dda7da46b79908edf87d76c2ae98f31f8d6f754eefcc060904fca528e8ce03 的实际身份以本轮文件 SHA 与 JUnit 对照为准）。gen-vue 121.172 s，增量构建 5.74 s。python -m pytest -q tests/product/test_autodown_reader.py，15/15，27.71 s。逐本核验 1,605 份文件正文、卡 ID、标题与定位。各例 0.211～3.529 s。初次红楼梦 30.92 s，经延后行内投影和复用连接修正为 3.270 s。独立复审发现无持久锚点卡需防止误入库，待核与修复。
- T-03/04 Web。AutoUI 79bb6e3a6，gen-vue 119.766 s，Vite 开发准备 10.11 s。python -m pytest -q tests/product/test_autodown_browser.py，4/4，20.12 s。《学而》5.481 s、《长恨歌》5.015 s、《管晏列传》5.590 s、句选标注 3.910 s。保留早期 12.33 和 13.52 s 的失败；静态文件服务改为持久连接。独立复审另发现跨段卡选后段回原文时首段定位偏移，未计通过。
- 原生集成。真实 CardClick → AdStudy → AdRead，《学而》第三卡重启返回 xy-u003，唐诗、史记分别为 p0002、guan-origin。原生惰性处理器类型不一致以显式 []str 修复。宿主编译在内的整次运行 30.986～48.589 s，单独记入集成记录，不按短用例计绿。
- 当次记录在 D:/autostack/plan-artifacts/plan-014 下的 autodown-api.xml、autodown-web-final.xml、engine-proof.log、native-7、native-8、native-tangshi、native-shiji。表内结果不替代缺少的反例、原有格式回归和独立终审。

### 2026-12-20 · 第一次独立复审

**stage: review · final · needs_fix**，reviewed_commit 941ddaa，复审记录 1c5303a（014 工作树 docs/reviews/reader-014-r2.md）。保留 T-01 和 T-03 的实测，重开 T-02、T-04，T-05 要求修复后回归。F-01 在跨段卡内选中后段再回原文，仍停在后段。F-02 未提供首段锚的卡会先导入成功，打开时章节为空。两例均交实施树修复。联合候选 ui-combined + joint-db44f838-back.exe 已另做两轮旧书打开，TXT 5.241 s，MD 3.775 s，EPUB 8.050 s，先前的两次 EPUB 超时 30.611 和 28.564 s 保留。


### 2026-12-20 · 第二次独立复审及文件选择回归

**stage: review · r2 · final · needs_fix**。复审提交 59c13f8，审查对象 3e64d8f。T-01、03、04 成立。T-02 的入库路径和 T-05 的最终回归仍待核对。上一轮以 API 预置书架，遗漏了从文件对话框开始的真实上传。

- 82367c2 修复跨段卡返回首段和无锚卡入库。用相同输入先在旧版复现 F-01、F-02，修后独立复演通过。3e64d8f 补充解析器、修订和定位规范。工具 79bb6e3a6，准备 gen-vue 157.123 s、开发服务 7.572 s、开发 UI 16.152 s。r2-api.exe SHA-256 bd848253c23c93f8729639406818c1ccd10f973fe1775d21544dad2ed29df274。r2-api-tests.xml 16/16，32.356 s，最慢史记 4.055 s。r2-web-tests.xml 5/5，26.198 s，学而 5.773 s、长恨歌 5.440 s、管晏列传 6.095 s、选句 3.561 s、行宮跨段 5.231 s。早期首屏超时 60.35/22.34 s 保留。原始解析器双端复核 8.378 s。原生回原文手动重放总计 74.609 s，含宿主 72.973 s，p0003 → p0002，未作短时通过。
- F-03 在 3e64d8f 实际过滤器中没有 .ad，上传测试代理未保留二进制类型。绕过筛选再现书名含 file: 前缀和回执误报。a150018 修复并于 9d32d22 补实测。gen-vue 187.567 s，开发 API 12.846 s，Vite 16.511 s。r3-api.exe c4601139ce80cdf02dcfa8eda3f51447285375cfb3f4598f37e0f054ea9c6bdb。test_choose_and_read_single_ad 从空库选择唐诗 001.ad，核对书名 001、来源、原件和学习卡进度。首次 6.612 s 在进入阅读超时，调整 Windows 静态文件传输后 5.584 s 通过。见 plan-014/r3-old-chooser.xml、r3-old-response.log、r3-chooser-v2.xml。第一轮整组 16 项 API 行为成立但唐诗、红楼超 10 s，浏览器多项首屏超时，保留失败。等待复测和独立复审。

### 2026-12-20 · 第三轮实施冻结

**stage: work · r2 · execution_done · 5/5。** 实施位 codex/reader-014-dev，冻结提交 9d32d22a20a0aca069cf4e582a60ce52986e42dd。产品 a150018704dba6da2d3a53785a8d9590e2b72b63，规格增量 3e64d8f。已交独立评审。依赖 AutoDown 087、AutoUI 216 候选与 Notes 既有接口，验证所用工具和指纹见上文与评审。OS 组合版本未改动。

| 任务 | 判据和证据 | 结果 |
|---|---|---|
| T-01 | 双端对拍 1,605 个单元、8,946 张卡。坏引用和合法修正独立对照 0.696 s | 一致 |
| T-02 | 12 包逐本核对、重复、旧入口、不可读章、两种无锚卡及选取真实单章、书名与原字节 | 通过 |
| T-03 | Vue 和原生《管晏列传》《学而》《长恨歌》，核对诗行、段、原书标题。另验旧入口 | 通过 |
| T-04 | 同段五卡、跨段首锚和候选、短诗、跳过非学习单元。原生《行宮》由后段回 p0002 | 通过 |
| T-05 | 保存、重启、旧版定位与注释、改题和修订、原生手动实读。原生宿主编译耗时单列。旧格式在下述联合构件核对 | 通过 |

开发环境的分项验证记录位于 D:/autostack/plan-artifacts/plan-014。各项计时含对应启动及清理，发现与清理未单独计时。第一轮整组失败保留，分项复跑无跳过。本轮未启动跨项目统一回归。

- tests/product/test_autodown_reader.py，r3-api-tests.xml，16 项、63.894 s。重开与定位 0.521，异常书包和旧格式 0.267，按 lunyu、mengzi、zhuangzi、shijing、shishuo、shiji、zuozhuan、tangshi、honglou、sanguo、shuihu、xiyou 顺序为 0.809、0.631、0.661、4.869、1.544、6.546、5.276、12.087、17.918、3.502、5.116、3.322 s。旧修订 0.300，无锚连续卡 0.431 s。独立评审员复测两项超限原例，唐诗 5.662 s、红楼 5.326 s，含导入准备各 5.978、5.596 s。
- tests/product/test_autodown_browser.py，保留整组 64.874 s 中 4 项失败、190.410 s 中 5 项失败及首轮学而 41.507 s。逐项有效结果如下。学而 5.855 s、史记 6.487 s、选句 4.830 s 分别见 r3-release-lunyu-2.xml、r3-release-shiji.xml、r3-release-selected.xml。唐诗 8.681 s 见 r3-web-tests.xml，F-01 7.745 s 见 r3-web-repeat.xml，F-03 5.584 s 见 r3-chooser-v2.xml。独立真实文件选择复验 5.854 s，含导入 6.340 s。
- AutoUI 1ee09f867 的 plan216_reader_browser.py。Reader d19b9b3 + a150018 以独立联合源码生成四页 184.997015 s，dev API 27.412559 s，Vite 29.291064 s。API SHA-256 f93a1adfbffbea9f76a85366cce430dfe4ed69f93b9cadcdb2993335f63573bb，前端清单 b345010abfd881da03471d8f34ba5be04a44047936a8c069e18776fabc957e86。见 plan-012/reader-check/compat3-txt.log、compat3-md.log 和 compatprobe-epub.log。每次经真实文件选择、原字节核对，读两次正文并两次返回书架。TXT 6.552936 s、MD 6.024022 s、EPUB 6.583309 s。EPUB 两个独立会话，早期 51.388223、6.474455 和 7.423668 s 超时保留。按实际页面来源等候精确 API 响应后，仅加请求、响应、页面错误观察。此记录只证明联合版兼容，不代表 012 或 216 正式交付。

### 2026-12-20 · 第三次独立终审

**stage: review · r2 · final · pass**。reviewed_commit 9d32d22a20a0aca069cf4e582a60ce52986e42dd。评审提交 b2038b8e7e7daf58b271c63d92573b8e465c13b7 只改 docs/reviews/reader-014-r2.md。独立评审人已确认 F-01、F-02、F-03 关闭。已核 16 项 API、6 项 Web 各自合格的计时及原生实际操作回执。相同字节的独立单章改名会改变受管清单，产生 edition_conflict，保留旧书。五项合同、解析器身份、三个规格文件及合并边界保持冻结。

### 2026-12-20 · 主干交付与归档

**stage: merge · r2 · landed · archived**。在独立评审通过后将 6222c1e..b2038b8 变基至主干 2b387f9。git range-diff 的 10 条均为等价补丁。原 9d32d22 对应 e3e64e408f44ddfc58fd434afff1c6aed865023a，复审提交对应 cbd2f57caf4ffe9552237f73b82bfc36ea5786b6。git merge --ff-only 后复查 main 的业务、规格、测试、包描述、vendor 与受审源无差异，未修改 OS 组合。沿用冻结证据。合并阶段仅做文档、等价、链接和工作树核对。未新建用例，未重跑统一回归。

### 2026-12-20 · 清理回执

归档提交 bcf26306ea3f660543fa5d7c3ecb0a4c753393af。核实受审代码已合入、工作树含忽略项均干净。D:/autostack/wt-guard.ps1 确认无重解析点后移除 reader-014/auto-reader、已合入分支及空组目录。本次只校验 8 份文档的 149 个本地链接，0.009544 s，格式检查通过。未重复运行产品测试。

保留一项具名资料，已登记 D:/autostack/plan-artifacts/.retention/policy.json 的 auto-reader/READER-014。012 对旧版 EPUB 和共同导入入口的回归仍有未解决差异，需保留隔离前后的版本、原生和浏览器验证记录到联合复验完毕。该数字目录有同号历史记录，不得清理其他项目文件。
