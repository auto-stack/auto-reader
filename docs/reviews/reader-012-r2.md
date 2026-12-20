---
plan_id: READER-012
plan_revision: 2
review_scope: final
verdict: pass
reviewer: Codex /root/reader_final_r2
reviewed_commit: 27d248bca2d56c8960bf79fe862ee0ae5df31ea8
base_commit: e47132904cbf939455f53464216c5f61b510680a
supersedes_spec_components: [docs/specs/reader/real-library.md, docs/specs/reader/reading-annotations.md, docs/specs/reader/readest-interface-parity.md, docs/specs/reader/notes-featurepack-host.md, docs/specs/reader/reading-preferences.md]
new_spec_components: [docs/specs/reader/pdf-reading.md]
touched_goals: []
---

# READER-012 r2 · 独立终审

2026-12-20，**通过 T-06 和 AC-07**。本次独立实跑 23 个 PDF 用例、6 个旧格式用例、2 个 EPUB 互操作用例和 3 个针对性检查，共 34 项，均通过。最慢的是两次启动 AV 并在 Notes 主界面改文的 `vm/revisit`，含清理 9.9804544 秒，距 10 秒上限仅 0.0195456 秒。未发现阻塞 AC-01 至 AC-06 的问题。交付范围限于下述开发组合和支持的 PDF 类型。T-07、AC-08 留给合入负责人。

## 审查边界与版本

独立复审上下文 `/root/reader_final_r2` 未参与实施。按 `auto-plan-review` 及 `test-discipline` 在 `D:/autostack/.wt/reader-012/auto-reader`、`codex/reader-012-dev` 原实施树复演。入场、落笔前均为上述提交且无未提交改动。本次仅提交这份文档。计划 §9 和完成计数由主检出负责人登记。

- 依据 `docs/plans/012-pdf-product-reading-and-page-locators.md` 的 r2 §1 至 §8，含 Notes 新来源、D-05 和双端产品门。取被审提交中该文件的 Git 原始字节，从 `## 1. ` 起至 `## 9. ` 前，SHA-256 为 `cf3e47942d07e117389d7eba3593faba54f33dd1c12cf11c7e7a0d79ae6fc887`。起草基线 `3bd4b420317194975b81837a4740bab77abe0345`，实施起点见页首，含 READER-011 `ebd62c8a76515eed880257589bf01dbce7c31f87`。送审时已并入 main `4c08392d264ba37e5431e05fe0489dcfad6e0289`。交接状态为 execution_done、6/8。§8 开头关于 T-01 待定的旧句由 §9 后续实测和交付记录更新，收尾时统一时态。
- 产品末次修改 `c8e60873c9d16d2c5a5dd76c5969a3eb281ccd65`，`55da48ec3c4da536b85109509efd2cd1a460874d` 补 EPUB 抽屉回归。`git diff c8e60873..27d248bc -- src pac.at` 为空。送审的 `src` 树为 `a717c95c7f0c8060bf4e3899ee6199fd72743e66`，`pac.at` 对象为 `e62754efd2e357d97263167f3d94eb7f39b7ee92`。与 `D:/autostack/plan-artifacts/plan-012/reader-check-fp021/joint14` 逐一比较 293 项，291 项字节相同，`src/back/reader_pdf/mod.at` 和 `src/back/sharedio.at` 仅换行不同。连同合同摘要、组件对象及工作和复审两轮 23 份记录的输入、脚本、结果及日志核对用时 0.2751598 秒。
- AutoUI 216 工具源 `94fe5f56634c79bb8cb0881ba301b846bbce9d90`，交付 `fcaead4fa69628553b1dabcb1c2585ddbf0563c8`，签收 `319c81ca48a60276dd1c223e0dba715a833036d5`，归档 `9f08ad3c850ff3603dffe9385ca3df7c8072ef23` 已在 master。沿用其开发归档的 AutoLang `1dfc38494c9fbc8087a56a4410f9ed5400b8b4e9`、AutoWeb `10db13179af1f1cf35ba9f5ca7d05bd9e37082f0`、AutoDown `84f67df7be8546eaece576146506f46a5fa128b2`。比对了前两仓归档根清单与提交对象。
- AutoOS 104 的 `1c03a7fb16a0fac0819716d64b0f3d591e1cf7d9`、归档 `396dd1b3432c669ae1a3de5f6fab2af0fcfd669c` 已交付。使用临时单书七项开发授权，未使用任何真实账号。Notes 后端 `70cc02828ca74af1d766de7926e2365cb973ef29`，编辑组件 0.2.1 来自 `e49ec762dba30f08221097174d5127ef874fe509`。独立核对 `fp_host.at`、`fp_editor.at`、`pac.at`、`package.at` 与该提交对象前缀依次为 `40f4e6cf`、`2e69ba09`、`3a736388`、`cce8165b`。Notes 主界面三件资源按 `tests/pdf_workspace.py::NOTES_UI` 重算。
- 对照 [Readest 006 U04](../research/readest/ui-study.md) 的 v0.12.16 `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3` 和[本地设计稿](../design/reader-ui/05-pdf.png)。使用冻结的参考研究，未重启参考应用。Foliate `3d7941954a98b136316a795e8200d60c9643b141`、PDF.js 6.2.108 legacy、Hayro 0.7.0/t00.1。独立核对[离线清单](../../src/assets/engine-assets/manifest.json)全部 239 个文件，含 206 个 PDF 相关文件，零不符。连同上游清单比对 0.1047358 秒。保留 PDF.js、polyfill 等原许可。

### 复演输入的 SHA-256

| 输入 | 摘要 |
|---|---|
| ready14.json | `e0053e6edd9a1fc3951556e98619ecc4630448be367383e01a9ca4b723bb735f` |
| delivery14.json | `8927da89edf55c3b6833197c2c84f38480e904fcfbb2d9c80ea6985bdff6fb33` |
| Reader dev 服务 | `8ca60cfedf21aab9b0bdc2293ce79b426d56708e3d042e8f0176d6f67fb98982` |
| Vue 开发资源清单 | `030f0ffc403a8c7f8d923a5fc443723721eb0a5d545addec4ec06ed2534793b3` |
| AutoUI 工具 | `1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a` |
| AV 文本路由 | `c38f15e32530e6d98249925a681b18d5ff9bd6fb5e9792afa18a29c9a583a3e9` |
| AV 扫描路由 | `30bdb401928f05c0a444520dc1f1c0661e23637dcd07984b3d67812cddccaaee` |
| Chromium | `7f08161bbeb2853ffe1780a9ded4985087f52efb9725d7d8207aabdd42f7cfb9` |
| Notes 服务 | `2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd` |
| OS 单书授权脚本 | `eab467ee120aa89b0840903339e3cf13b56dd1ae7426debbe6b6a8953ab199f4` |
| 引擎清单 | `2f5a11cca4c037bd9ff7c567c3d0b1687a233766a10c412065e75937944c9b8d` |
| text.pdf | `524bad59a3efc2ccb842067a1406bf73ba2031a38674841605f4b77ae75db4bd` |
| scan.pdf | `025a3bf766b4aca17f66bb73080536f0f7fa2925019d8ec18eff5266429d65b9` |
| product-alpha.epub | `28cd1d95ff14126f3ed0aaa2070a38ab228591b5bba3dfe396f707a470ad144e` |

## 验收结果与逐例计时

[实施报告](../reports/reader-012-pdf.md)属于先前证据。下表为本次独立进程的真实外层秒数，含装载、数据准备、子进程、断言、退出及清理。发现和清理未单独分段。复用固定 dev 构建，无编译和发布构建。审读[分组运行器](../../tests/product/run_pdf_group.py)、Web 资源检查、[桌面路由与启动](../../tests/native/pdf_revisit.py)及旧格式入口。路由先核实摘要，`AUTO_AV_LAZY=0`，缺件按准备失败终止。AV 从已导入的书目 UUID 启动，重新导入并核对元数据，隔离书库只恢复受管原件和书目。桌面没用原生文件对话框。选择、编辑、保存和回访由实际输入产生。

定向串行，无全仓或跨仓联合任务。机器预检见到 AutoLang 1399 的 `auto-ape ace-ape --prepare-only`、其他 ACE 编译和测试，逐例检查负载并等待可用窗口，未干预他人进程。`review14-preflight.log` 记录 29 次资源预检及等待合计 22.3138483 秒，与用例分账。附加窄屏检查首次预检因 24,158 页/秒延后，下一次 64 页/秒启动，额外预检未独立计时。各行合计为相应独立进程用时之和，未将整段复审时长计作测试。无超时重试和删除失败记录。

| 模块与本轮范围 | 通过/实跑 | 未跑 | 外层合计秒 | 另计 |
|---|---:|---:|---:|---|
| service · 文档服务与宿主页 | 11/11 | 0 | 22.5879919 | 汇总 0.1191704 |
| vue · 产品页面 | 7/7 | 0 | 31.6829773 | 汇总 0.1094910 |
| vm · AV 与 WebView2 | 5/5 | 0 | 31.5913741 | 汇总 0.2111380 |
| 旧格式 web | 3/3 | 0 | 10.3280537 | 每格式独立进程 |
| 旧格式 verify · AV | 3/3 | 0 | 12.7922205 | 每格式独立进程 |
| EPUB 联动与断连 | 2/2 | 0 | 12.0639696 | 输入预检 0.4080177 |
| 原件探针、窄屏暗色、换书 | 3/3 | 0 | 9.3676072 | 详见逐例表 |

| 入口及用例 | 实测结果与断言 | 外层秒 | ≤10 秒 |
|---|---|---:|---|
| service/D-01 | 关闭能力、缺 worker、缺 OpenJPEG、密码、活动内容、坏流、图像/页宽/流超限及 513 页拒绝，原件不变且零登记，恢复后 512 页可导入 | 1.1992637 | 通过 |
| service/D-01-bytes | 16,777,217 字节拒绝，对照 16,777,216 字节两页正常，源文件摘要保持 | 1.4490965 | 通过 |
| service/D-01-leases | 32 会话满载时异窗书签可写读，第 33 个被拒，释放后复用 | 1.1797949 | 通过 |
| service/D-02 | 缩略图、目录、旋转和双页几何，搜索后拖动平移 | 2.3229436 | 通过 |
| service/D-02-scan | 图像页无文字能力，保存页书签和 125% 缩放，冷开后删除书签 | 1.9758267 | 通过 |
| service/D-02-cache | 24 页按 1、9、17、24、1 切换，单 worker、单主画布、8 张缩略图，退出撤权 | 2.5404694 | 通过 |
| service/D-03 | 独立基线核对四处同文和 90° 旋转，错章、错版与非法页状态拒绝。旧修订失效，备份可读，冷开后坏状态原样保留 | 0.9847942 | 通过 |
| service/D-04 | 双窗关闭一页，观察 worker 销毁、字节访问失效及迟到写入被拒，另一窗可翻页 | 1.6632080 | 通过 |
| service/D-04-formats | PDF、EPUB、TXT、Markdown 受管原件与格式分派，拒跨书及重复登记 | 0.6764304 | 通过 |
| service/D-05 | 送达后丢应答，校验回执仅存一条。异窗冲突稿可恢复，异书授权拒绝，导出重导不能换到另一合法范围、换书名作者或改版本，删除后列表为空 | 5.7198265 | 通过 |
| service/D-05-main | 真实选区经 Notes 主编辑器改文，双服务重启后来源、第二处原文与修订一致 | 2.8763380 | 通过 |
| vue/web-routes | 空库、真实上传、书架、详情及阅读，返回撤权，偏好大号和紧凑重载仍选中 | 4.4001129 | 通过 |
| vue/web-controls | 目录、缩略图、双页、旋转检索、窄屏暗色、缩放与手型位移 | 3.6767224 | 通过 |
| vue/web-scan | 扫描书签冷开，图像页无搜索和批注入口 | 4.3343449 | 通过 |
| vue/web-lifetime | 双标签页各有文档与 worker，关闭后旧写入和文件访问失效，另一页可用 | 6.1764649 | 通过 |
| vue/web-notes | Reader 鼠标拖选，Notes 主应用改文，冷开 150% 回到第二处，修订 1→2 | 4.9663630 | 通过 |
| vue/exchange | 导出文件重导，重复及错版保护，笔记保持 | 3.0565549 | 通过 |
| vue/highlights | 同页两处重复句各自高亮，取消、保存、回访区分 | 5.0724143 | 通过 |
| vm/D-02-text | 目录、标签、双页、检索、拖动、书签及冷启动，磁盘和 API 修订均为 9 | 5.8827389 | 通过 |
| vm/D-02-scan | 蓝色像素 49,549，文字层为空，书签 0 和 125% 缩放冷读一致 | 4.4046880 | 通过 |
| vm/desktop-lifetime | 两进程各有 worker，关闭其一撤权，另一窗仍可读第 2 页 | 5.7027031 | 通过 |
| vm/desktop-exchange | 真实共享 JSON 导出回导，重复及错版保护 | 5.6207897 | 通过 |
| vm/revisit | 两次 AV 启动使用不同 WebView2 目录，主编辑器修改后恢复同一条和第二处原文，两次返回均撤权 | 9.9804544 | 通过 |
| web/epub | 两次开书，开关注释抽屉后同一 Foliate 节点保持连接，两次返回都卸载 | 3.5013981 | 通过 |
| web/txt | 上传及两次打开，恢复第 24 行标记和正文 | 3.3507355 | 通过 |
| web/md | 上传及两次打开，恢复第 24 行标记和正文 | 3.4759201 | 通过 |
| verify/epub | AV 书架进入真实 WebView2，核对原文并离开，保留旧服务记录 | 4.1688991 | 通过 |
| verify/txt | AV 书架进入第 1 章，读到原段 | 4.4695906 | 通过 |
| verify/md | AV 书架进入第 1 章，读到原段 | 4.1537308 | 通过 |
| EPUB 共享选区 | 实际拖选、Notes 修改、双服务冷开，原 CFI、同一 ID 与 `#facc15` 路径高亮可见 | 6.7659547 | 通过 |
| EPUB 失联回导 | 真实备份、停止 Notes、冷开回导提示 `notes_unreachable`，无成功误报，本地和备份不变 | 5.2980149 | 通过 |
| T00-PDF-SERVICE | 伪造坐标、出现序、摘录、页码及摘要拒绝，扫描页拒绝文本。替换受管原件后验证和文件服务均失效，还原后原定位再次通过 | 0.6156158 | 通过 |
| AV 追加窄屏暗色 | 实际 WebView2 模拟 360×620，输入第 2 页，适宽后状态与 90° 画布一致 | 4.4293369 | 通过 |
| Vue 追加切书 | 同页依次开文本、扫描、文本。3 个独立授权，每次返回都观察 worker 1→0、旧读写拒绝，无文本能力不串书 | 4.3226545 | 通过 |

## AC、规范增量与视觉结论

- **AC-01、02、03 通过。** 两页文本与一页扫描走真实入口。D-01、D-03 和原件探针分别核对[书库](../../src/back/library.at)、[会话与页状态](../../src/back/pdf.at)及[独立字形核验](../../src/back/reader_pdf/engine.rs)。缺件、跨书、错页、错误版本和替换原件的对照均生效。SD-01 [PDF 规范](../specs/reader/pdf-reading.md)和 SD-02 [真实书库](../specs/reader/real-library.md)与实际限制和格式分派一致。
- **AC-04 通过。** D-02 和两端产品窗口符合 SD-04 [界面对照](../specs/reader/readest-interface-parity.md)。逐图检查新书架封面、详情页数、设置预览、左侧导航与正文。Vue 1360×850 双页不重叠，360×560 暗色文档工具换行，200% 下第 3/4 个结果位于旋转页。外壳仍为浅色。AV 文档面 1055×640，缩略图 103×132 与 108×84，拖动位移约 140×91。追加模拟暗色后背景由 RGB(255,254,250) 变为 RGB(28,41,40)，适宽第 2 页约 324×252，标签 Sample-6，工具栏宽 360。未声称系统主题、原生外窗尺寸全矩阵或与效果图逐像素一致。
- **AC-05 通过。** D-03 至 D-05 涵盖[文档宿主](../../src/assets/engine-assets/pdf-host.js)、[捕获](../../src/back/api.at)和[共享回导](../../src/back/sharedio.at)。两端独立库中各自的 `n-1` 从修订 1 到 2。150% 回访均为第 1 页第二处，UTF-8 区间 `[50,79)`，首末位置 `[100000,283333]`、`[675936,283333]`。Vue 与 AV 高亮宽分别 381.65、369.94，目视仅第二行同句标黄。Notes 单源与 Reader 页状态、草稿和逐条回执的边界符合 SD-03 [阅读注释](../specs/reader/reading-annotations.md)。
- **AC-06 通过。** D-04、双端旧格式、EPUB 冷回访与断连均通过。本轮断连前后本地摘要同为 `d70c7426ad42880b51d555ca12013188aced9ef8f4531880c162e763334c0003`。[矩阵](../research/readest/capability-matrix.md#reader-012-pdf)只计 C02、C03、C04 有证据的部分。认可补列[Notes 组件版本](../specs/reader/notes-featurepack-host.md)及[按格式排版](../specs/reader/reading-preferences.md)两项实际增量。已核组件对象、输入中继、阅读页先取默认再应用书级值、EPUB 以十分位显示、PDF 隐藏 Aa。允许合入时把「READER-012 r2 提案」改为「READER-012 r2」，「PDF 试验」改为「PDF」，更新计划规范索引和归档导航。未改变目标、分母或另写 specs.json。
- **证据边界。** 复用 `interop-legacy/recheck14-os104/joint-api-delivery.json` 的旧 API 110 项、EPUB 22 项、丢回包两组、连续导出 8 路和 N-05 12 项。复核摘要与时长，未再跑旧 API 全组。旧 N-05 前三次 10.328、10.427、10.155 秒未计通过，随后原脚本 9.707 秒通过。历史 iced VM N-04 跳过仍单列。直接从 EPUB 选区创建而从未存本地批注时仍可能出现来源已删除提示。计时对机器负载敏感。无 OCR、跨页文本标注、加密支持或全进程峰值内存保证。

## 复演方法和凭据

从上述实施树运行，实际标签 `review14`。复跑须使用新目录名。各队列逐一启动独立的 `python -B -u tests/product/run_pdf_group.py --profile <组> --inputs <ready14.json> --notes-ui <开发资源目录> --out-dir <组目录> --case <单例>`。汇总仅核对回执。旧格式用 `web` 或 `verify`，分别传入 `epub`、`txt`、`md`。

~~~powershell
$c='C:/Users/zhaop/.codex/reader-artifacts/plan-012'
$d='D:/autostack/plan-artifacts/plan-012/reader-check'
$id='review14'
& "$c/active14.ps1" service $id 'D-01,D-03,D-05'
& "$c/active14.ps1" vue $id 'web-routes,web-controls,web-scan,web-lifetime,web-notes'
& "$c/active14.ps1" vm $id 'D-02-text,D-02-scan,desktop-lifetime,desktop-exchange,revisit'
& "$c/active14.ps1" vue $id 'exchange,highlights'
& "$c/active14.ps1" service $id 'D-01-bytes,D-01-leases,D-02,D-02-scan,D-02-cache,D-04,D-04-formats,D-05-main'
foreach ($profileName in 'service','vue','vm') { & "$c/one.ps1" $profileName collect $id ready14 }
& "$c/legacy-window14.ps1" web epub $id delivery14 55
$e="$d/interop-legacy/joint14-epub/epub-ui.py"
python -B -u $e 14 $id --prepare-only
python -B -u $e 14 $id
python -B -u $e 14 $id --down
$j=Get-Content "$c/ready14.json" -Raw | ConvertFrom-Json
python -B -u tests/probe/pdf_authority/service.py $j.binary.path $j.binary.sha256
~~~

两次追加检查为 `python -X utf8 -B -u -` 内联调用，复用上述摘要、开发环境和隔离目录。AV 用 `pdf_controls.fixture` 和 `NativeReader` 从文档窗口调用 `set_viewport_size`、`emulate_media`，收起导航和搜索，输入 2 并按 Enter，选择 width，`read_position` 复核并经 Back 退出。Vue 用 `import_pdf` 导入两书，关闭初始授权，`product` 同页依次点击三次书名，`frame_of` 确认会话、书号、可用按钮和 worker，点击返回并验证旧读写。截图见 `review14-extra-narrow/narrow.png` 和 `review14-extra-switch/scan-after-text.png`。

`$c` 下 `review14.time`、`legacy14.time` 保存外层时间。各 `review14-<组>/report.json` 记录脚本摘要、逐条命令及日志校验。与 work 的 `final14` 分开保存。`$d/interop-legacy/joint14-epub` 下另有 EPUB 两项复审输出。

| 报告 | SHA-256 |
|---|---|
| review14-service | `6e100df6f9886f437967afdf85245521c74a7637a5040f834081258db7089f08` |
| review14-vue | `6c6b641450cac24bc4fe9850671fd33fe1109de6609e671cd25fe418fbd4045d` |
| review14-vm | `eee79b6f5f4fe75989ceb42bb81f99c4ea26a71b66c0aa0941de50ba161b5954` |
| epub-ui-14-review14 | `a9f21292ca7f6987d4669f89dfa16fc42f7f66684ee74f4d8bbd96579eeba8d9` |
| epub-down-14-review14 | `adeda4ab319c1ee76945042f1f301bd17c25c27bc6d604fe1c3bc69d4cd069ae` |

合入负责人按被审提交及这份独立文档提交核对祖先关系，再完成 §9、8/8、导航、归档、交付回执和自有工件清理。保留旧验收历史与其他工作树，系统正式策略和 OS 子模块指针不在本次范围。
