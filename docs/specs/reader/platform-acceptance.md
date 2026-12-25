# 平台适配与产品终验规范（READER-021 / SD-04）

版本：2026-12-26 · 关联计划：`READER-021` · 上游对照基线：Readest `v0.12.16`（commit `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3`）

## 1. 受测平台与发布边界

| 目标 | 实际状态 | 验证范围 | 限制声明 |
|---|---|---|---|
| Windows Vue Chromium | **已实测** | `1200×800` 明暗双主题、`480×900`/`375×812`/`360×620` 窄屏布局、平台适配、应用锁、无障碍审计、多窗口围栏、离线清单、匿名诊断 | 窄屏视口仅证明响应式布局，**不构成 iOS/Android 实机签收** |
| Windows Desktop AV WebView2 | **已实测** | `V-08` 真实桌面窗口打开并渲染 `epub_a`，留存 `av-evidence.json` 与截图 | 既有 `av.stop(graceful=True)` transition-3 退出提示与 `epub_a` 长表样式重叠已单列披露 |
| 电子墨水软件风格 | **已实测（仅 CSS）** | `grayscale contrast-125` + `reduced_motion` + 偏好持久化 | `capabilities.eink_hardware_refresh: false`，**不算硬件全刷/消残影通过** |
| macOS / Linux / iOS / Android / 电子墨水真机 | **硬件/平台延后（`需复验`）** | 见 §5 延后清单 | 未在实机验证，禁止标为已签收 |

## 2. 平台宿主 API 契约（`<data>/platform-v1/`）

共 14 条 `/api/library/platform/*` 端点（零新增 Cargo crate）：

| 方法与路径 | 说明与安全/诚实性约束 |
|---|---|
| `GET/POST /api/library/platform/prefs` | 读写 `eink_mode`、`high_contrast`、`reduced_motion`、`screen_reader_hints`、`locale`（仅 `zh-CN` / `en-US` / `ar`，非法值拒 `invalid_locale`）、`keep_awake`、`always_show_status_bar`、`safe_area_*`（钳位 `0..120`）；返回诚实能力 `{platform: "windows", eink_hardware_refresh: false, system_biometric: false}` |
| `GET /api/library/platform/lock` | 返回 `{configured, locked, system_biometric: false}`，永不返回 PIN 或哈希 |
| `POST /api/library/platform/lock/set` | 4 位 ASCII 数字校验（拒 `invalid_pin_format`），加盐 SHA-256 落盘；修改/清除已配 PIN 须校验 `current_pin` |
| `POST /api/library/platform/lock/state` | 仅允许置 `locked: true`；传 `locked: false` 拒 `pin_required`（防绕过解锁） |
| `POST /api/library/platform/lock/unlock` | 校验 PIN 哈希；错码拒 `invalid_pin` |
| `GET/POST /api/library/platform/diagnostics` | 默认 `enabled: false`，`zero_network: true`，支持主动开启与随时撤回 |
| `GET /api/library/platform/diagnostics/preview` | 严格白名单 `{app_version, platform, locale, eink_mode, high_contrast, reduced_motion, book_count}`，零书名/路径/正文/引文/查询/凭据 |
| `POST /api/library/platform/session/claim` | 按 `book_id` 递增单调 `window_epoch` 并持久化于 `window-sessions.json` |
| `POST /api/library/platform/session/save-progress` | 若 `window_epoch < 当前 epoch`，拒 `stale_window_session`（零覆盖写入），冷重启后围栏仍生效 |
| `POST /api/library/platform/open-with` | 走 `import_book_named_json` 受控导入；重复文件返回 `duplicate` + `existing_id`，缺失/坏文件具名拒绝 |
| `GET /api/library/platform/offline-manifest` | `exclude_prefixes: ["/api/"]`，仅列静态资源，并逐书实测 `fs.exists(managed_path)` 输出 `available_offline` |
| `POST /api/library/platform/update-check` | 本地 `local-dev` 渠道，`updater_disabled: true`；`simulate_failure: true` 返回 `update_failed_preserved` 且 `rollback_preserved: true` |

## 3. 锁屏、隐私与响应壳约束

- `pf_locked == true` 时，`app.at` 渲染全屏 `#app-lock-screen`，不挂载侧边栏、书架、详情或阅读面，DOM 中零书名/正文泄漏。
- 窄屏（`< 768px`）显示移动端顶栏与 `#mobile-bottom-nav`；桌面（`>= 768px`）隐藏 `#mobile-bottom-nav` 并显示侧边栏。
- 诊断信息永不自动外发；用户可在设置页先「查看内容」再决定开关。

## 4. 257 行固定对照矩阵审计不变量

`tests/product/verify_reader_platforms.py`（`V-07`）强制校验：
1. `docs/research/readest/ownership.md` 精确包含 `257` 个唯一 `RDT-C0x-yyy` ID（`242` 主行 + `15` 跨引）。
2. 所有分类属于五类受控词表（`主操作已有`、`部分实现`、`未见入口`、`需复验`、`范围待定`），顶部汇总表与各节实际行数精确一致。
3. 12 项硬件/OS 延后条目（`RDT-C01-045/054`、`RDT-C02-032/033/034/042/043/046/047/050/060`、`RDT-C05-039`）必须保持 `需复验`，严禁将模拟端/CSS 证据误报为真机硬件通过。

## 5. 显式硬件与平台延后清单（Plan §10）

- **操作系统安装包与扩展**：macOS / Linux / iOS / Android 安装包、OS 级文件关联/注册表、`autoreader://` 系统协议注册、Windows 资源管理器 COM 缩略图与预览面板、移动端桌面小组件。
- **硬件与系统权限**：真实电子墨水屏硬刷/消残影/FOUC 实测、系统生物识别（Windows Hello / TouchID / FaceID）、设备亮度与方向锁定、WakeLock / 常显状态栏、游戏手柄与实体音量键、iPad 分屏、移动端边缘手势与系统返回键、iOS 后台恢复。
- **辅助技术与多语言**：NVDA / VoiceOver / TalkBack 真实读屏器播报验收、D-pad 导航、35 语言全量 UI 翻译字符串。
- **线上基础设施**：公开托管 HTTPS 域名与可安装 PWA Service Worker、线上签名自更新通道、Sentry 在线崩溃上报。
