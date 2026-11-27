# readest-interface-parity
状态：delivered · 2026-11-05 · 来源 [READER-008](../../plans/archived/008-readest-workspace-and-library-parity.md)（[design03 §7](../../design/03-readest-workspace-and-library.md)）。

## 参考冻结
Readest v0.12.16 portable（SHA256 683a620d…）+ v4 全隔离配方（env 重定向 + 代理黑洞）。参考状态表 S01～S12+窄屏变体（design03 §7.3）。判据：区域/相对尺寸±10%/文本语义/真实任务（不设全屏像素比）。

## 阅读工作区（007 交付 + 008 验证）
统一阅读工作区：工具栏（←/搜索/注释/Aa 排版/Contents 目录）、EPUB 引擎双栏渲染、进度条+翻页、四抽屉、选区→批注、返回书架保留上下文。

## 视口/主题
宽 1200×800 网格三列 / 窄 480×900 响应式折叠。暗色 = 主题 token 切换（follow 宿主 family+mode，独立默认 light——PLAN-059 合同）。正文阅读偏好（light/sepia/dark）与壳策略分清（007 交付）。

## pending（桌面锁屏环境限制——非实现缺陷）
W-01 S02~S12 Readest 交互参考态采集；W-04 1000 样本压测；W-08 IME/键盘/系统无障碍；W-11 参考状态视觉对照；W-12 变异→还原。驱动脚本就绪（plan-artifacts/reader-008/t03/）。

## Delivery state at READER-009 r4 closure (2026-11-14)

Reference binding re-verified on the 009 cohort: Readest v0.12.16 portable
SHA256 `683a620d…65f74` (92852224 B) plus the full 26-screen named inventory
under `plan-artifacts/reader-008/ref/screens/` (isolated portable fs_scope,
offline capture — updater endpoints failed during collection). Visual matrix
delivery state: S01–S12 light variants plus all narrow-light states pass; every
dark variant, S11 (selection popups) and S08-dark remain registered as
re-parented obligations in READER-009 §12.2 — dark rides the host family+mode
theme seed chain (auto-ui), S11 rides the annotation/selection plan (011). The
S08 light import-feedback state is driven and asserted through the native
FileDialog component channel (W-11 harness section).

## 排版/图片/控制界面对齐（READER-010 SD-03 交付态 2026-11-17）

- 排版抽屉重构为三面板 + 作用域：字体（衬线/无衬线/等宽槽、字号/最小
  字号/字重步进、覆盖出版方字体、受管字体导入与行内选择/移除）、段落
  （行距/段距/字距/词距/缩进步进、两端对齐/连字符）、版面（1/2/4 栏、
  分页/滚动、四边边距/栏距/行宽、覆盖出版方排版）；本书覆盖/全局默认
  作用域切换与分面板/整体重置（回归全局层）。阅读主题与 TXT/MD 栏宽
  沿既有行（阅读态承载，壳分层不变）。
- 顶栏新增 ？ 帮助抽屉：列实际可达通道（引擎面翻页键+输入守卫、按钮
  面、正文中交互），不虚标未绑定键；快捷键自定义/手柄/实体键仍非本期。
- TXT/MD 图片行移出可点击段落（点击只开查看浮层）；TXT/MD 浮层=适屏/
  50/75/92vw 字面档位 + 图库前后 + 受控保存；EPUB 引擎面浮层由 adapter
  承担（同能力，zoom 为 fit 相对百分比 + 实际尺寸徽标语义）。
- 参考状态锚：docs/design/04-readest-follow-on-program.md §6.3（ViewSettings
  字段源、getFontStyles/getParagraphLayoutStyles CSS 语义、ImageViewer、
  面板控件清单）；本计划新增冻结状态 = 三面板展开/更改/重置、缺字体
  错误、图片浮层、帮助抽屉、覆盖开关两态、冷重启恢复（门证据
  verify_reading_preferences.vue exit0 28/28 + vm exit0 数据面）。
- 原生 WebView2 表面的 CDP 自动化通道当前构建不消费注入参——vm profile
  引擎 UI 腿以命名边界记 SKIP（verify_local vm 先例），vue profile 全绿
  承担同一 adapter/命令链；原生面自动化归后继（013 t08 形态专属套件）。

## 标注/检索/导出交互对齐（READER-011 SD-04 交付态 2026-11-27，work 沉淀）

范围：Readest v0.12.16 的 HighlightOptions / SearchOptions / 导出对话框在本产品的
**实际子集**；未到达的参考状态逐项列出，不把子集记为整行完整。

| 参考状态 | 本产品 | 证据 |
|---|---|---|
| 三式标注（highlight/underline/squiggly） | 已到：对话框内三式按钮 | verify_notebook_interop N-01.vue-create |
| 五预设色 + 自定义色 | 已到：五色按钮 + `#rrggbb` 输入（Readest 为色点条与长按标签预览——形态不同） | N-01.vue-create |
| 选区工具条跟随选区浮现 | 已到（子集）：浮条 = 复制 + 三式 + 五色，点样式即创建并落墨；搜索/词典/翻译/朗读/校对、长按色标签预览、「应用到全书」**未到** | N-01.vue-selbar |
| 相交/跨段范围 | 已到（引擎选区） | N-01.vue-intersect / crosspara |
| 重排、重启后 overlay 恢复、删除不复活 | 已到（vue 轨） | N-01.vue-reflow / cold / noresurrect |
| 注释抽屉按章分组、按颜色/样式筛选 | **未到**：卡片显示样式标签，无筛选器 | — |
| 检索：整书/章域、包含/整词、区分大小写 | 已到（Readest 另有正则/邻近词、变音符——本期非目标） | N-03.vue-* |
| 检索结果分组与可定位命中 | 部分：结果行可点击跳章；未按章分组、不高亮命中处 | N-03.vue-jump |
| 导出 md/txt/json | 已到（Readest 的模板、封面、深链等选项为非目标） | N-04.vue-export-* |
| 导入（Readest 原生 JSON） | **未到且非兼容**：仅本应用 JSON 回导；Readest 格式按未知 schema 拒绝 | N-04.vue-import-reject |
| Notebook（多标签、摘录、自动保存） | **未到**：依赖 Notes FeaturePack 扩展 | — |

双轨：以上“已到”项证据均来自 vue 轨；vm 轨（原生窗口）引擎 UI 腿未接入永久门。
