# Reader 012 · PDF 阅读、笔记和原文定位

[PDF 阅读规范](../specs/reader/pdf-reading.md) · [界面对照](../specs/reader/readest-interface-parity.md) · [实机图册](../design/reader-ui/index.html) · [能力矩阵](../research/readest/capability-matrix.md#reader-012-pdf)

**r2 · 8/8**，本地 main 交付 `ff75afa65b01767e6db00f5e1fd45fdcb79a6404`。[归档计划](../plans/archived/012-pdf-product-reading-and-page-locators.md) · [独立终审](../reviews/reader-012-r2.md)

## 可用范围

从书架导入无口令的文本 PDF 或支持的图像扫描件。Reader 保留原件，用物理页记录进度和书签。读者可在目录与缩略图之间切换、直接跳页、缩放、切换单双页、拖动页面或选择文字。单页文本选区会交给服务从受管原件复算。Notes 保管共享正文和修订，Reader 保存页内位置。可在 Notes 修改后回到同页同句的第二处，支持逐书 JSON 导出和回导。

扫描件可阅读和加页书签。没有文字层时不提供文字检索、摘录或 OCR。本期不处理加密 PDF、跨页批注、全套编解码器、朗读和原件改写。单文件 16 MiB、最多 512 页，实际支持的图像和文本边界见规范。缓存样本的 JS 堆测量不能作为整个进程内存上限。

书架、导入、详情、偏好、阅读、批注与笔记、古籍卡片和窄屏夜览使用七组设计图和四幅本地插画做视觉对照。图册保存 22 张实机图和来源版本。图册描述界面设计演进，下面的用例在本次开发构建上独立执行。

## 交付来源

- 产品快照 `c8e60873c9d16d2c5a5dd76c5969a3eb281ccd65`。后续 `55da48ec3c4da536b85109509efd2cd1a460874d` 仅补充抽屉的长期回归。Reader 服务 SHA-256 为 `8ca60cfedf21aab9b0bdc2293ce79b426d56708e3d042e8f0176d6f67fb98982`，Vue 清单为 `030f0ffc403a8c7f8d923a5fc443723721eb0a5d545addec4ec06ed2534793b3`。
- [AutoUI 216](../../../auto-ui/docs/plans/archived/216-reader-ace-vue-routes-and-document-surface.md) 交付 `fcaead4fa`，独立补签 `319c81ca4`，归档 `9f08ad3c8`。工具 `94fe5f566` 的 SHA-256 为 `1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a`。固定 AutoLang `1dfc38494c` 及配对 AutoWeb，未用更新的锁文件组合代替。
- [AutoOS 104](../../../auto-os/docs/plans/archive/104-reader-pdf-notes-dev-service.md) 按书发放七项开发授权，保留默认五项。Notes 主干 `e49ec762d` 交付嵌入编辑器 0.2.1，将输入传给 Reader。Notes 服务保持 `70cc02828` 的后端，SHA-256 为 `2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd`。实际 Notes 主界面使用已校验的三份开发资源。没有修改系统正式策略或子模块指针。
- PDF.js 6.2.108、Hayro 0.7.0/t00.1、同源 worker、解码器、字体和许可见[引擎清单](../../src/assets/engine-assets/manifest.json)。清单 SHA-256 为 `2f5a11cca4c037bd9ff7c567c3d0b1687a233766a10c412065e75937944c9b8d`。上游许可证文本按原字节保留，包括行尾空格。

## 执行与复演

所有时长单位为秒。外层时长含启动、断言、子进程退出和清理。各用例独立执行，上限 10.000 秒。发现阶段与清理阶段未单独计时。准备、负载等待、只读汇总和测试分开记录。未运行整仓或跨仓联合套件，不把并行耗时相加。ACE、AutoLang 1402/1399 和 AutoScape 在不同时间占用机器，浏览器按可用资源串行复测。保留未通过尝试。

本机证据根目录为 `C:/Users/zhaop/.codex/reader-artifacts/plan-012`。使用 `delivery14.json` 和 `ready14.json` 固定相同的开发输入。逐例运行方法见[分组复验](../specs/reader/pdf-reading.md#分组复验)。`final14.time` 为外层实测，`final14-preflight.log` 单独记录资源等待。网页通过真实上传和鼠标拖选，桌面启动实际 AV 和 WebView2。各组严格校验缺项、重复、脚本与输入摘要、退出码、日志及计时。

开发准备的生成、Rust dev、Vue dev 分别为 127.449、19.544、13.066 秒。文本与扫描 PDF 的 AV 路由准备分别用时 73.589、93.788 秒。EPUB、TXT、Markdown 路由分别为 88.082、102.653、99.587 秒。共 23 个独立 PDF 用例，无缺项和跳过。

### 最终开发构建 joint14

| 执行入口 | 用例 | 验收内容 | 外层秒 | 结果 |
|---|---|---|---:|---|
| service | D-01 | 资源摘要与缺件、活动内容、坏页、加密和页数边界，失败后原件与书目不变 | 1.428 | 通过 |
| service | D-01-bytes | 文件字节边界，超限拒绝与合法对照 | 1.610 | 通过 |
| service | D-01-leases | 满 32 个会话仍能异窗写入及读回书签，第 33 个被拒绝，释放后恢复 | 1.363 | 通过 |
| service | D-02 | 真实目录、缩略图、双页几何、旋转文本检索和窄屏平移 | 3.275 | 通过 |
| service | D-02-scan | 扫描件页书签、重启和无文字能力声明 | 2.032 | 通过 |
| service | D-02-cache | 24 页跨组切换，画布和缩略图限额、worker 退出及撤权 | 2.636 | 通过 |
| service | D-03 | 四处同句、旋转基线与已知样本比对，伪造坐标、坏版本和旧修订拒绝 | 1.066 | 通过 |
| service | D-04 | 双窗隔离，关闭页面释放 worker、拒绝迟到写入，另一窗保持可用 | 1.630 | 通过 |
| service | D-04-formats | 四格式受管正文、原件和重复导入对照 | 0.798 | 通过 |
| service | D-05 | 丢回包、同 ID 编辑及冲突草稿、跨书拒绝、回导拒绝另一个有效锚点和假书名作者、删除 | 5.393 | 通过 |
| service | D-05-main | 真实选区与 Notes 主界面修改，服务重启后匹配新修订与第二处原文 | 3.330 | 通过 |
| vue | web-routes | 真实上传、书架、详情、阅读、退出撤权和偏好重载 | 6.778 | 通过 |
| vue | web-controls | 双页、缩放、旋转、窄屏夜览和查找，验证页面几何 | 4.436 | 通过 |
| vue | web-scan | 扫描页能力与冷恢复 | 5.315 | 通过 |
| vue | web-lifetime | 两个标签页独立文档和 worker，一页离开后另一页可操作 | 6.545 | 通过 |
| vue | web-notes | Reader 和 Notes 主界面实际编辑，两次冷开在 150% 恢复同一条笔记 | 5.573 | 通过 |
| vue | exchange | 共享 JSON 文件真实导出与重导、重复及错版保护 | 3.959 | 通过 |
| vue | highlights | 拖选两处相同原文，取消、保存、回访不混淆 | 5.563 | 通过 |
| vm | D-02-text | 桌面文本页目录、缩放、搜索和书签，独立读回 | 5.299 | 通过 |
| vm | D-02-scan | 桌面扫描页书签，检查文本功能关闭和恢复 | 4.281 | 通过 |
| vm | desktop-lifetime | 独立桌面进程与 WebView2，两份授权和 worker，关闭后拒绝旧访问 | 4.636 | 通过 |
| vm | desktop-exchange | 桌面导出、回导、重复及拒绝错误版本 | 4.650 | 通过 |
| vm | revisit | 两个独立 WebView2 用户目录，Notes 主界面改文及冷启动恢复页内原文 | 8.850 | 通过 |

- `final14-service/report.json` · SHA-256 `f4a8e5cd0e2fb03fc80f5f9c1d20d48ce1f482a954c10bec791ff14a68307563`
- `final14-vue/report.json` · SHA-256 `41ed4dbefda0027208ca80691767cebb18a4478c8533eccb3659985a98fee751`
- `final14-vm/report.json` · SHA-256 `6e146fca5626f2d9518b7a4e02fbcc6466c0c4a71b7ca6cef2b70f57d4c0d636`

### 旧格式和 Notes

- 完整网页从空库经上传读回原件，离开后再打开，TXT 3.607、Markdown 3.503、EPUB 4.079。后者两次验证注释抽屉开合后原来的正文节点仍然连接，修复前 joint13 同例在 3.498 秒断言失败。
- 实际 AV 书架卡片进入正文，TXT 3.139、Markdown 4.378、EPUB 4.489。EPUB 读回 WebView2 原文并返回详情。旧 EPUB 在离开后仍保留服务记录，PDF 的关闭和撤权单独验证。未将原 iced N-04.vm-import-down-note 的历史跳过折算为通过。
- EPUB 保存、Notes 主界面修改及冷启动验证同 ID、CFI 和黄色高亮 7.646。断开 Notes 后导入真实备份 5.587，页面给出服务不可达提示，前后本地注释 SHA-256 同为 `2d63abf905bc3cf17cc75010b06619ef776052827ac461b0f570cafe8a9de021`。对应 `interop-legacy/joint14-epub/evidence.json`，摘要 `66ee63667833ff332afa8cd1c32e025a9c36e48f830151885ea89810d810e1bd`。
- 旧接口 110 项 5.489，EPUB 22 项 0.871，EPUB 与 PDF 丢回包守卫 1.835、1.658，8 路导出 1.202。N-05 共 12 项，前三轮 10.328、10.427、10.155 超时，原脚本第四次含清理 9.707。额外旧定位 7 项 0.574，适配器实物 0.181。同 ID 合法换文与改变定位、书名、作者的拒绝对照 0.958。旧例回执 `interop-legacy/recheck14-os104/joint-api-delivery.json`，摘要 `1d2c7bc1a0b6635b55d5306ca22a78e2f134a2add9d8407cb991514bd02cdf93`。
- 上面两份相对路径位于 `D:/autostack/plan-artifacts/plan-012/reader-check` 下。复演脚本、输入校验、截图及新旧回执同目录保存，使用隔离服务和临时授权。

### 已知限制和失败记录

- 旧版 EPUB 共享笔记直接从原文选区创建且从未保存本地批注时，抽屉可能提示“来源批注已删除”。旧状态以是否存在同源本地批注判断，不能区分从未创建和后来删除。共享笔记仍能编辑并定位，正文以 Notes 读回为准。嵌入编辑器部分按钮仍使用英文。
- 笔记输入与真实选区首次复验发现 AST 值转换、可选书签字段、颜色值和组件中继问题。旧版请求缺少样式时为 HTTP 400。补齐后又复现打开抽屉销毁阅读容器，原文不可见。以显式输入中继、稳定容器标识和现有黄色高亮修复。未通过修改生成的 Rust 或 Vue 解决。
- joint9 因不支持的 JSON 操作未能编译。joint10 开展服务验证时新增了满载书签和来源互换的失败对照。joint11 工作区和冷回访曾因浏览器退出超过 10 秒，网页整组保留失败记录。joint12 生成目录缺少本地 Vite，恢复独立依赖后重新准备。joint13 的 23 项 PDF 已通过，旧 EPUB 抽屉问题使该版未送审。早期各项另见计划第 9 节。历史超时反映同机编译负载影响，最终实测时长不是低配置设备的保证。

## 合入和清理回执

独立终审提交 `fc2b72c1c24131adb139a58fec060030fc2e674b`。复审 34/34 通过，覆盖 23 项 PDF、6 项旧格式、2 项 EPUB 联动及 3 项补充检查。桌面冷回访外层 9.9804544 秒，接近 10 秒上限。使用同一份开发输入，未以新编译或其他版本替换。窄屏暗色桌面观察使用真实 WebView2 的模拟视口。

`main` 快进至 `ff75afa65b01767e6db00f5e1fd45fdcb79a6404`，归档提交 `50eadd3c81e069e7d4cf31317a1590e0ad6f48a0`。规范、计划和报告导航已核，产品源码、测试、资源和清单与受审树一致。本轮没有推送远端。合入前后核对原有未提交文档的新增行与未跟踪文件，均保持不变。

两处独立工作树均通过 wt-guard，用 Git 移除了已合入的 Reader 实施树、相邻的 Notes 工作树及 Reader 开发分支。空分组目录仍在。自动审批以 `blocked by policy` 拒绝了部分清理，包括空目录、早先的桌面临时目录、AutoOS 104 日志及 AutoUI 216 的三处构建缓存。其余临时文件清理已暂停。保留时间波动与旧 EPUB 来源提示的复演输入，并在本机留存登记中按 reader-012、reader-014、os-104、ui-216 分别注明范围。归档与验证已完成，磁盘清理尚未全部完成。
