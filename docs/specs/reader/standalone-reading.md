# reader/standalone-reading（SD-04，READER-005 交付）

状态：current-state · 2026-11-01（READER-005 r1 merge 沉淀；final review
pass 4efdccf）。范围：本仓独立启动的真实 EPUB 阅读双端验收面——支持
profile、工具身份、应用自有媒体/链接契约与永久用户任务门。

## 启动 profile 与工具身份

- 双 profile（README 同源，R-01 实测）：`auto run --server=vm`（Vue 前端
  + VM HTTP 后端，缺省交付面）与 `auto run -r vm --server=vm`（VM 全轨
  分离模式）。均不要求 Rust 后端（pac.at 不声明 `api: "rust"`）。
- 数据目录 `AUTO_READER_DATA` env 优先；测试/复现用隔离目录。
- 工具身份（2026-11-01 冻结）：`auto`
  `0.1.0+plan-890-verified-r7-t19-2-gbe740b6`
  （sha256 `e7dd7df1be8f4d341a4f356e59dd887efe374245dacff92570e4c63c5246dcf8`）、
  `auto-ui-tool`（sha256 `4d2198b8bceba015c9f46157691fac2380cce720d0a5914fdec03c1cb39db47d`）。
  发现序 `AUTO_UI_TOOL_BIN` → 已安装 tool → 开发解析；缺失路径 = 具名
  失败 exit 1（无静默回落）。
- 长文导入预算 profile：`AUTO_HTTP_STEP_BUDGET=1e9` +
  `AUTO_HTTP_REQUEST_TIMEOUT_MS=300000`（001 交付的宿主可信配置）。

## 应用自有媒体契约（章图）

- URI：`GET /api/reader/media/<book_id>/res_<双射扁平名>` —— 首读/缓存
  命中/冷重启逐字稳定；Vue `<img>`（vite 代理）与原生 `image`
  （AUTO_HTTP_BASE HTTP 展开）同源消费。
- 扁平名：`_`→`__`、`/`→`_`、URL 不安全字符具名转义（`_s_` 等）、其余
  字符诚实拒绝（`img_name_unsupported`）——双射，无碰撞错图面。
- 预算/拒绝：单资源提取 12MiB 闸（`img_too_large`）；提取失败
  `img_extract_failed`（缺条目；`img_missing` 为存在性后守卫）；扩展名
  profile png/jpg/jpeg/gif/bmp/webp（`img_unsupported_type`）——浏览器
  与 iced 公共分母；err 项 UI 可见错误行，书与位置不受损，无半写残留。
- 服务层：`http.file_response`（VM 缺省 HTTP transport：GET/HEAD/单区间
  /条件请求/root 越界 403）；root 钉在目标书受管章节缓存目录，
  `res_` 前缀 + `[A-Za-z0-9._-]` 形状白名单双保险；端点分层
  api.at → db.at → library.at（codegen db.rs 一致性门）。

## 书内链接/脚注契约

- 解析：`xhtml_links` 与正文转换逐 tag 同步进（行号对齐由目标段逐字
  oracle 钉死）；`<n>.links.json` 边车缓存，正文行字节零变更（注释锚/
  Locator v1 兼容）。
- 目标：资源相对 href 以自章 ZIP 目录为基准；spine 全表精确匹配 →
  (章号， 行号)；fragment = 块级元素 id → 收束行号（跨章经目标章 ids
  表）；无 fragment → 章首。
- 拒绝（ch=0，UI 可见提示不跳转）：外部 scheme、越界/缺章、未知
  fragment、非 spine 资源、非 ASCII 文件名（继承 003 边界）。
- UI：链接 chips（可点击 col 外兄弟面，不冒泡点段）+ JumpLink；Vue
  目标段 V-20 正面积入 pane + 原文逐字；原生 chips 渲染 + 抽屉跳转。

## 永久用户任务门（R-01..06）

- 入口：`python tests/basic/verify_standalone.py --profile vue|vm`
  （自管生命周期；端口预检；`--auto-bin`/`AUTO_BIN` 绑定 CLI）。
  基线：vue 28 checks / vm 27 checks，0 FAIL（2026-11-01，上述工具身份）。
- 覆盖：R-01 启动+失败控制（错误 tool 非零、占口失败且既有实例不受
  影响）；R-02 图像（HTTP 字节身份 + UI 真解码：Vue naturalWidth、原生
  截图像素）；R-03 链接（解析全形 + V-20 入 pane 逐字 + 诚实拒绝）；
  R-04 注释/搜索/导出/恢复（verify_local 全量 + 原生驱动
  `tests/native/test_native_standalone_ui.py` 37 records）；R-05 负例
  （预算/缺条目/不支持类型 + verify_epub 22 checks）；R-06 受控反例
  （毁损图片 → oracle 必须真实失败非零 → 还原对照通过——双 profile）。
- 纪律：不以 `img:` 标记、API 预导入或框架夹具替代必需 UI 操作；HTTP/
  磁盘仅作独立读回 oracle；原生 UI 写传输缺口（N-005-A-1/A-2，见
  reading-annotations.md）为具名跨仓债——修复后重跑驱动即转正，不以
  历史 skip 顶替。

## READER-007 产品 profile 与永久验收入口（SD-05，T-09 沉淀）

- **新产品 profile**：EPUB 书经 doc-surface 引擎表面渲染（SD-01），
  TXT/MD 保持本文件的 scroll-pane 文本面；同组件路由换书不重挂引擎为
  已知形态（测试以独立页规避并登记）。历史成绩（本文件上部 005 冻结
  工具/成绩）单列有效——表面已由 READER-007 更新。
- **永久验收入口**：`python tests/product/verify_epub_product.py
  --profile vue|vm --auto-bin <auto> --out-dir <隔离>`——P-01～12 必需
  集（0 选择/缺项/GAP/not_run 非零）；2026-11-04 gate-final4：vue
  aggregate ok=True findings=0 not_run=0（31 PASS 全腿含旧门取证）。
- **旧门 cohort（T-09 冻结跑，2026-11-04）**：verify_standalone vue
  28/28（standalone_ui specs 表面 oracle 已随 SD-05 更新为引擎面：
  R-02 引擎内图像解码/src 互异、R-03 跨章链接→getContents 目标章+
  逐字文本、无效链接不导航；R-06 变异目标改受管原件 zip 图像条目——
  变异红→还原绿）；verify_local vue 50/50；verify_epub 22/22；
  auto test 7/7。vm 原生驱动面 = N-003-8/T-04 已录工具链缺口
  （WebView2 CDP 不开放 + EPUB 文本面部件已由引擎面替换的同源后果）
  ——诚实记录不冒充通过。
- **`auto build` 严格模式 schema drift**：doc-surface/textarea height/
  sidebar props（pristine main 既有，T-03/T-04 表面债）——基于 build
  的旧门入口需 schema 同步（auto-ui owner）或 dev-server 形态；
  verify_local 已加 SFC 现势容错（T-09）。

## Gate consumption state at READER-009 r4 closure (2026-11-14)

Consumption cohort: auto-lang@09119bd3c (PLAN-1027/1028/1042 consumption run
regression-clean), auto-ui@7823ced3, driver e18ce1f8, tool ab7ba483. Module
gates (library-data / library-ui / reading-ui / visual-matrix) replace the
default full-manifest run per READER-009 §12.3; the full manifest runs at plan
closeout and batch regression only. The 43 polished-grade leaves that exceed
the 009 library/workspace seam are registered as re-parented obligations in
READER-009 §12.2 and close with their owning plans.

## READER-021 多窗口围栏、锁屏、系统打开与离线清单（SD-03 增量，2026-12-26）

- **多窗口会话围栏（`window-sessions.json`）**：同书多窗口通过 `POST /api/library/platform/session/claim` 获取单调递增 `window_epoch`；`save-progress` 拒绝任何 `window_epoch < 当前 epoch` 的迟到写入（返回 `stale_window_session`，零覆盖），且进度与围栏状态均在冷重启后保留。
- **应用锁屏**：4 位数字 PIN 经加盐 SHA-256 持久化于 `<data>/platform-v1/lock.json`；锁定期间 `app.at` 仅渲染 `#app-lock-screen`，拒绝无 PIN 解锁（`pin_required`）与错误 PIN（`invalid_pin`）。
- **受控打开与离线清单**：`POST /api/library/platform/open-with` 复用受控导入与去重；`GET /api/library/platform/offline-manifest` 显式排除 `/api/` 前缀并逐书核验 `fs.exists(managed_path)`。
- **本地更新失败回退**：`POST /api/library/platform/update-check` 运行于 `local-dev` 渠道（`updater_disabled: true`），模拟升级失败返回 `update_failed_preserved` 且 `rollback_preserved: true`。
