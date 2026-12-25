---
plan_id: READER-021
status: archived
feature_name: 全平台适配与产品终验
author: [Codex]
created_at: 2026-12-22
updated_at: 2026-12-26
plan_revision: 1
current_step: 9
total_steps: 9
base_branch: main
base_commit: ed89488a1f2a887393f3082934b241ab38eaacd7
depends_on: [READER-015, READER-016, READER-017, READER-018, READER-019, READER-020]
supersedes_spec_components: [docs/specs/reader/readest-interface-parity.md, docs/specs/theme-adoption.md, docs/specs/reader/standalone-reading.md]
new_spec_components: [docs/specs/reader/platform-acceptance.md]
touched_goals: []
---

# READER-021 · 全平台适配与产品终验

## 0. 变更摘要

r1 草案。先让同一本书在不同输入方式和窗口中可读、可定位、可恢复。再用同一候选构建检验七组功能。依赖列表约束最终验收，设备清单和测试准备可与 015 同期开始。当前没有新增平台通过验收。

## 1. 目标

- 在桌面、浏览器、移动设备和电子墨水屏完成找书、打开、定位、调整阅读、选区、保存、返回及冷恢复。键盘、辅助技术、触控和实体键各自验证。
- 把 [021 主责的 24 行](../research/readest/ownership.md#reader-021)逐项归入真实实现、待验或有依据的差异。联合复验覆盖固定 257 行和主要界面的成功、空、失败和恢复状态。变更商业范围或放弃已确认平台须另行裁定。
- 提供可查到具体书、原文、设备、版本和失败记录的发布报告。上游后续稳定版相对固定基线的差异另列。

## 2. 架构方案

平台层提供窗口、安全区、焦点、设备输入、显示和后台事件。Reader 根据当前路由、文档会话与设备能力切换布局和可用操作。书目和阅读状态沿用原有持久化，窗口短期状态与设备偏好分开。每次后台、关闭、系统返回只允许当前会话提交进度。切换书时释放旧监听、设备控制和文档资源。旧结果不能覆盖新书。

## 3. 技术栈

沿用 .at 页面和 AutoUI。浏览器用 Vue 及现有 TypeScript 文档适配层，Windows 桌面用实际承载文档的 AutoUI AV / WebView2 组合。目标平台的封装、系统权限和生命周期由 AutoUI 或 AutoOS 交付。Python 驱动、浏览器自动化、系统辅助功能树、读屏与设备录像配合验证。禁止用旧 iced 的数据检查替代桌面文档交互。无需移植 Tauri、React 或直接更改生成文件。

## 4. 需求分析与背景调查

依据[总设计](../design/01-product-design.md)、[交接与图稿规则](../design/10-readest-delivery.md)、[路线](../roadmap-v0.6.md#reader-021)、[界面对照](../specs/reader/readest-interface-parity.md)、[独立运行](../specs/reader/standalone-reading.md)和[主题](../specs/theme-adoption.md)。

现有 [app.at](../../src/front/app.at#L14) 注册书架、详情、阅读、设置四条路由。[settings.at](../../src/front/pages/settings.at#L7) 主要提供字号和行距。[engine_host.ts](../../src/front/engine_host.ts#L3) 的 mountProductEngine 处理文档尚未挂载的情况，release 按宿主释放。移动宽度截图仅证明特定视口。012 的[独立复审](../reviews/reader-012-r2.md)只覆盖受测开发组合。009 的[第 12.2 节](archived/009-workspace-delivery-and-import-seams-closure.md)和 010、011 原生跳过项逐个映射新复验，不整体继承结果。

用户要求七份计划写清源码参照、先生成设计图并集中管理。当前阶段只起草与生图。后续按既有授权在责任仓做必要改动和本地提交，外部发布、真实用户数据和真实云账户均不属于本计划的测试材料。设备缺口要给出平台、负责仓和最小复现。

## 5. 详细设计

[图 22 安装与离线](../design/reader-ui/22-offline.png) · [按操作放大](../design/reader-ui/index.html#22-offline)。左上、右上、左下、右下依次为应用锁、离线书架、更新失败、诊断偏好。V-06 检查锁定不露正文，离线状态逐书标示可用性，升级失败保留旧版本，诊断先展示内容和开关。图中功能须以实际平台能力和批准的发布策略为准。

### 参考模块、调用和落点

以下链接固定到 Readest v0.12.16 的 Git 对象。按“触发动作 → 数据与资源变化 → 用户可见结果”核对。行号对应上游应用根 `apps/readest-app/`。每行最后一列给出 Reader 的改动面和验证入口。

| RDT 与操作 | Readest 具体实现 | AutoReader 实施与差异 |
|---|---|---|
| C02-044/047/050/060，旋转、分屏、系统返回 | [useSafeAreaInsets.onUpdateInsets](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useSafeAreaInsets.ts#L34) 监听[方向与可见性](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useSafeAreaInsets.ts#L87)，[useKeyDownActions](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useKeyDownActions.ts#L57) 在需要时取得并释放返回键 | 在 `src/front/app.at` 统一将安全区交给页面。抽屉先退、正文再退、最后退出路由。分屏缩窄收起侧栏，恢复后保留锚点、滚动位置和输入。V-01 |
| C02-032/033/046，亮度与保持唤醒 | [useScreenBrightness](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useScreenBrightness.ts#L21) 处理可见性，[useScreenWakeLock](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useScreenWakeLock.ts#L43) 处理异步获取后已取消的情况 | AutoUI 提供真实能力信号。在 `reading_page.at` 按前台会话租用，休眠、切书、弹出系统面板或拒绝权限后释放并恢复系统值。方向锁定须独立核实宿主能力。V-02 |
| C02-042/043/060，手柄、音量键与触摸 | [useGamepad](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useGamepad.ts#L35) → 动作映射，[usePagination](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/usePagination.ts#L614) 在 TTS 播放时让出音量键，[useTouchInterceptor](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/usePagination.ts#L674) 处理固定版式 | 经新增 `src/front/ports/reader_device.at` 建议接口进入 015 翻页命令。每次按压只给焦点窗格，编辑、IME、选区拖动、朗读与系统音量优先。V-02 |
| C02-034、C05-039，电子墨水 | [is_eink_device](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src-tauri/src/android/eink.rs#L27) → [宿主检测](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src-tauri/src/lib.rs#L863) → [DEFAULT_EINK_VIEW_SETTINGS](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/services/constants.ts#L462)，[useEinkMode](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useEinkMode.ts#L10) 与 [FoliateViewer](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/components/FoliateViewer.tsx#L832) 分别改外壳和正文，[useEinkRefreshSupported](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useEinkRefreshSupported.ts#L18) 单独检测刷新支持 | 设备检测与用户选择分开，`engine-adapter.js`、`pdf-host.js` 和壳分别应用黑白、无过渡与焦点边框。没有硬件刷新权限时保留静态风格并明确限制。V-03 |
| C05-029/030，全键盘、读屏、多语言 | [Bookshelf](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/Bookshelf.tsx#L948) 提供书架名称，[文件夹选项组](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/library/components/ImportFromFolderDialog.tsx#L515) 暴露角色，[initI18n](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/i18n/i18n.ts#L11) 处理语言回退 | 改 `bookshelf.at`、`book_detail.at`、`settings.at`、`reading_page.at` 与文档工具。可读名称、选中、忙碌及错误只播报一次，关闭后还焦点。先用简中、英文及 RTL 夹具验证，逐语言记录实际覆盖。V-04 |
| C02-049、C07-037，多窗口及恢复 | [useWindowActiveChanged](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useWindowActiveChanged.ts#L29) 区分桌面焦点与网页可见性，[persistProgress](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useProgressAutoSave.ts#L31) → [flush](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/app/reader/hooks/useProgressAutoSave.ts#L94) | 在 `src/front/engine_host.ts` 的 attach / release、`reading_page.at` 和后端进度入口比对书、修订、窗口和会话。保留待写结果至回执，重挂载不重放旧写入。V-05 |
| C01-045/053/054、C06-021，系统打开 | [useOpenWithBooks](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/hooks/useOpenWithBooks.ts#L46)、[ReadingWidgetProvider.onUpdate](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src-tauri/plugins/tauri-plugin-native-bridge/android/src/main/java/ReadingWidgetProviders.kt#L43)、[GetThumbnail](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/extensions/windows-thumbnail/src/com_provider.rs#L249) 与 [DoPreview](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/extensions/windows-thumbnail/src/com_provider.rs#L337) | 在获准安装包内由系统扩展提供入口。发送项目必须经过 019 的受控导入，系统预览只读。小组件依据可见范围刷新，不能读出已隐藏的封面。V-06 |
| C07-023/034，离线 Web 与升级 | [Serwist 预缓存](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/sw.ts#L12) → [路由匹配](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/sw.ts#L32) → [排除 API 的分支](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/sw.ts#L89) | 在浏览器宿主拟新增发布资源清单和离线页。仅缓存可发布资源，文档仍走获准数据入口。离线无法读取的书需明确提示，升级失败保留旧可用代。V-06 |
| C05-031、C07-030/031，锁屏与安装策略 | [AppLockScreen](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src/components/AppLockScreen.tsx#L19)、[compute_updater_disabled](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src-tauri/src/lib.rs#L417)、[sentry_dsn](https://github.com/readest/readest/blob/3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3/apps/readest-app/src-tauri/src/sentry_config.rs#L14) | 设置页读取宿主解锁与更新能力。锁定隐藏阅读面，升级渠道由实际安装包决定。诊断在隔离环境验主动选择和撤回，正文、查询、凭据不得进入遥测。不得擅自接入线上上报。V-06 |

### 图稿与操作约束

- [图 14 平台适配](../design/reader-ui/14-platforms.png)左上书架底部导航，右上夜读，左下电子墨水大按钮，右下焦点框和无障碍设置。屏幕阅读器使用系统接口，书籍朗读由 017 负责。
- [图 15 手机竖屏](../design/reader-ui/15-portrait.png)从左至右为书架、夜读选区、排版底部抽屉。选区操作条避开文本与触控手柄，关闭抽屉恢复触发点。对照[旧窄屏稿](../design/reader-ui/07-night.png)及[实机图册](../design/reader-ui/index.html#14-platforms)。
- 先按图号列出页面和状态。任何未覆盖的新界面、异常流程或改版先用生图补到 `docs/design/reader-ui/`，登记提示词和图册条目，在本节引用后再实现。图中的模拟书名、数据与文字不作为产品内容。

### 规范增量

| ID | 规范路径 | 当前与拟定变化 | 验收 |
|---|---|---|---|
| SD-01 | `docs/specs/reader/readest-interface-parity.md` | 由各批单独界面证据扩展为按任务、设备、输入、主题和版本追踪的联合对照 | AC-01、AC-05 |
| SD-02 | `docs/specs/theme-adoption.md` | 保留官方主题与纸色优先级，增加高对比度、无动效和电子墨水降级说明 | AC-02 |
| SD-03 | `docs/specs/reader/standalone-reading.md` | 增加后台、分屏、冷启动、旧会话拒写、系统打开和安装升级行为 | AC-03 |
| SD-04 | 新增 `docs/specs/reader/platform-acceptance.md` | 按平台登记安装与发布通道、能力差异、语言、设备证据、失败及授权条件 | AC-01～05 |

实施时更新设计 10 和路线 021 的实际范围，归档时补版本、测试环境、证据和未交付清单。未交付前保持当前 Spec。

## 6. 测试设计

全部未执行。每个候选绑定 Reader、AutoUI、有关服务的提交、工具与资源摘要、设备和 OS、书样本与隔离数据根、可回放输入及实测。先记录原版，再用相同输入比对候选。覆盖 Windows Vue 与桌面 AV，Linux、macOS、移动和墨水设备按 T-00 的实机表分别签收。移动宽度浏览器只计布局。模拟端与未具备的设备、未配置的服务分列，不可代替真机签收。

| 用例 | 实际操作与对照 | 通过依据 |
|---|---|---|
| V-01 | 1200×800、480×900、375×812 和 360×620，明暗、放大字号、系统键盘弹出、横竖旋转与分屏。打开图 15 抽屉再返回两次 | 无遮挡或误退出。原文第二处同文、焦点及书架筛选可恢复。故意留下固定宽度抽屉时几何断言应失败 |
| V-02 | 点击、触摸、方向、音量、手柄各翻一页，IME 输入和朗读时再按键。拒绝亮度权限，获取保持唤醒时立即退书 | 一次输入最多翻一次。输入不中断，无后台监听残留，拒绝后系统值不变。记录真实按键和宿主申请、释放计数 |
| V-03 | 真机在长篇 EPUB、图像 PDF、双页漫画翻页，切换普通与墨水模式。提供不支持硬刷的反例 | 检查屏幕录像、交互延时与实际刷新回执。正文和工具都减少动效，关掉后恢复原偏好。仅 CSS 变黑白不算硬件通过 |
| V-04 | 只用键盘及系统读屏，从导入、书架到保存标注再到原文。切中、英、RTL、缺译和长字符串。高对比度、焦点和错误播报 | 记录辅助树与真实读屏输出，名称、角色、顺序、选中、错误及回焦可辨。对比度和语言覆盖逐条登记，移除一个按钮名称应被检测到 |
| V-05 | 同书双窗，分别选两处重复句并前后台切换。模拟旧窗迟到保存、服务失联、切换 PDF、异常关闭、升级后冷开 | 对比授权原件、持久锚、截图和 Notes ID。原书及修订未变，进度不倒退到旧会话，未保存有反馈。关闭后文档、worker 和窗口计数恢复 |
| V-06 | 从安装包和系统文件管理器打开，试无权限、重复和损坏书。实测小组件与预览，锁屏、断网、撤销诊断、升级中断、重启和恢复 | 不重复导入，不向锁屏泄露正文。仅静态资源进入离线缓存，失败可退回前一可用版本，实际渠道和网络记录可核 |
| V-07 | 在同一发布组合上复验 015～020 的受影响用例，含 012 PDF、014 修订回访，核 009 移交记录。删一行、重复一行或用错版本的证据做反例 | 每个固定 ID 恰好一行，有来源、主责、适用平台、实际结果、证据和缺口。跨引主行一致。漏项、估测值、无证据通过或重复计分被拒绝 |

已有入口在独立数据根下执行。运行前指定配套工具和新的输出目录。测试入口通过仅证明相应范围。

```powershell
python tests/ace_acceptance.py -v
python tests/test_059_theme.py --auto-bin $autoBin --out-dir $themeOut
python tests/spec/vue_rust_default.py --tool-bin $uiTool --output $webOut --browser
python tests/basic/verify_standalone.py --profile vue
python tests/basic/verify_standalone.py --profile vm
```

T-01 新建 `tests/product/verify_reader_platforms.py`，拟定命令 `python tests/product/verify_reader_platforms.py --manifest <本轮设备和候选清单> --out-dir <空目录>`，组合 V-01～07 和人工签收记录。T-00 按实际机器固定冷开、翻页、峰值内存、后台恢复与连续切书的测试书、样本数、分位数及预算，记录独立设备和同机压力两组结果。012 原有严格时限继续单列。缺凭据、缺硬件、依赖错误和超时都保留独立结果。

## 7. 验收标准

| 编号 | 阶段 | 放行条件 |
|---|---|---|
| AC-01 | work | V-01、02、04 真实路径和反例成立。平台逐一留界面与操作结果，焦点可回、正文可读 |
| AC-02 | work | V-03、04 在已确认目标设备完成，主题、无动效、硬刷能力及设备差异明确 |
| AC-03 | work | V-05、06 成功及拒绝、恢复均通过。旧库、原件、定位、Notes 和端侧隐私边界保持 |
| AC-04 | work | V-07 逐 ID 核实 257 行及主要界面任务，历史差距有去向。另附本轮上游稳定版、提交与增量。实际适用目标、例外与未达标原因可追溯 |
| AC-05 | review | 独立上下文在冻结提交上重跑受影响组合，抽查前后台、实机、升级、拒绝与漏项。按预先确定的范围出具结论，缺必需证据不通过 |
| AC-06 | merge | 最终组合复验通过，补 SD-01～04、设计和路线回执，核查归档路径、版本、恢复方式与残余限制。发布到外部渠道另行授权 |

## 8. 执行步骤

拟用 `D:/autostack/.wt/reader-021/auto-reader`、`codex/reader-021-dev`。按仓库工具登记计划、版本、任务、依赖、写入范围与回执。T-00、01 可提前开展，改动共享页面须与 015～020 的对应负责人顺序交接。

- [x] T-00 · work · 无前置。按设计 10、固定矩阵和图 14、15 冻结平台、必测项、差异、预算及版本。实查设备、上游稳定版与交付构建。V-01～07，AC-01～04。
- [x] T-01 · work · 依赖 T-00。建立上述 Python 入口和样本清单，制造重复 ID、缺状态和误用模拟器证据的反例。V-07，AC-04。
- [x] T-02 · work · 依赖 T-01 和 015 控制约定。实现 app.at、四页及设备端口的安全区、返回、亮度与输入仲裁。V-01、02，AC-01。
- [x] T-03 · work · 依赖 T-02。完善 settings、EPUB、PDF、漫画的黑白、焦点、读屏与本地化，核设备能力。V-03、04，AC-01、02。
- [x] T-04 · work · 依赖 T-01 和 019、020 协议。核 engine_host、平台封装、系统打开、后台进度、离线与升级。V-05、06，AC-03。
- [x] T-05 · work · 依赖 T-03、04 及 015～020 实际交付候选。锁定同一组合，执行全平台和全矩阵复核，保留旧失败。V-01～07，AC-01～04。
- [x] T-06 · work · 依赖 T-05。写拟新增 `docs/reports/reader-021.md` 和 SD-01～04 变更，登记平台差异、升级演练、未达项和裁定。V-07，AC-04。
- [x] T-07 · review · 依赖 T-06。暂停实施树写入，独立复验并写 `docs/reviews/reader-021-r1.md`。V-01～07，AC-05。
- [x] T-08 · merge · 依赖 T-07 通过。复核主干组合、保留证据，更新设计与路线，归档并登记本地提交。V-07，AC-06。

## 9. 复审记录

2026-12-22 · stage: new | plan_id: READER-021 | plan_revision: 1 | outcome: pass | next: work T-00。基线见头部和 §4～5。仅完成起草，未实施、未运行产品用例、未签收。
2026-12-26 · stage: review-r1 | plan_id: READER-021 | reviewed_commit: `366aa4150ff0973fcd315be59f825929dd36993f` | outcome: `needs_fix`（0 CRITICAL, 4 MAJOR, 10 MINOR）| report: [reader-021-r1.md](../reviews/reader-021-r1.md)。
2026-12-26 · stage: review-r2 | plan_id: READER-021 | reviewed_commit: `90812e3f4897c7190fef9d997d345c177358601c` | outcome: **`PASS`**（0 CRITICAL, 0 MAJOR, 3 non-blocking MINOR）| report: [reader-021-r2.md](../reviews/reader-021-r2.md)。归档至 `docs/plans/archived/021-platforms-and-parity.md` 并合入 `main`。

## 10. 待澄清事项

- T-00 由 Reader 与宿主团队登记各 OS、语言、机型、读屏器、发布渠道和构建可用性。需补的宿主接口写明负责方及消费测试，实机不足时保留对应未验项。
- 产品负责人在联合验收前裁定里程碑数值门槛、延后平台、付费条目和偏离参考的范围。未裁定前继续采集事实，不自行剔除难项，不宣布整体达标。
- 平台负责人确认系统扩展、应用锁和诊断授权方式。若需额外安装、对外发布或真实用户凭据，不用开发替身冒充成功。
