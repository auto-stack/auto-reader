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
