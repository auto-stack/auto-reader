# READER-021 交付报告 · 全平台适配与产品终验（r1 复审冻结版）

日期：2026-12-26  
工作树：`D:/autostack/.wt/reader-021/auto-reader`（分支 `codex/reader-021-dev`，基线 `main` `fff356c252033e2fd1191df5a553137b3f210b93`）  
状态：Phase A + Phase B 实现、5 套验证与回归套件全部通过、5 张实拍截图目视核验完成、SD-01～SD-04 与 257 行对照矩阵已更新，冻结待独立复审（`reviewer-021-r1`，AC-05）。

## 1. 构建与制品指纹（零新增外部 Cargo crate）

- 仓库 `git diff main -- Cargo.lock` 为 **0 字节**；生成工作区 `ws/s01/rust-workspace/Cargo.lock` 保持 **550 个包**，相对 `READER-020` 仅生成后端包名由 `s01-0972ab47-back` 变为 `s01-9bbb441f-back`（零新增第三方依赖）。
- 4 阶段构建全部 `rc=0`：`gen-vue: 722.229s`、`cargo-dev: 36.401s`、`vite-dev: 34.083s`、`av-all-routes: 634.621s`。

| 制品 | 路径 / 说明 | SHA-256 |
|---|---|---|
| Delivery Manifest | `D:/autostack/plan-artifacts/reader-021/build/s01-delivery.json` | `94d4baa6703d9a7c97ea89db58f8ba3bbf697c8cc9503c5829b21ee15b7ee8da` |
| Reader Backend Binary | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-9bbb441f-back.exe` | `352c4b0d798b48eaceb59a1d77f402d48fe9b11dda9d19765722fc7b2ea0b1cb` |
| `source_fingerprint` | `s01` snapshot | `993a4bd0eb9424c0cc1f672c3aed57fb39ff666128b96d460e4eb21359f0e4e2` |
| UI bundle | `D:/autostack/plan-artifacts/reader-021/build/ui-s01.json` | `0cc1fcf4e055749380e0e72564d5e1b6d3c8fbd2346a5e062c0f1ca77689def9` |
| `engine_manifest` | `D:/autostack/plan-artifacts/reader-021/build/ws/s01/src/assets/engine-assets/manifest.json` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` |
| AV routes | `D:/autostack/plan-artifacts/reader-021/build/s01-av-all/av-routes-v1.json` | `a52a1d27225ef9c6a02374681f96d1e19216bdc96d3438a870f4ad741b6d9574` |
| Workspace `Cargo.lock` | `D:/autostack/plan-artifacts/reader-021/build/ws/s01/rust-workspace/Cargo.lock`（550 包） | `a236aed4231b82401a9ca544edbc614f292ac59f3af80c2486d6d2e58adee338` |
| `assist_engine_sha`（模板字段） | `s01-delivery.json` 固定模板元数据字段 | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` |
| `src/back/reader_assist/engine.rs`（磁盘实际 SHA） | 工作树实际源码字节 SHA-256 | `fac6e46d783aa07b08fa41eb2ea9abb3b3d1bc46a3d1805356c6b3ae9f74e125` |
| `gate-vue/summary.json` | `docs/plans/evidence/021/gate-vue/summary.json` | `867908c0fd2e922a9908a23caca9350261b190c9d7b744fe3d8f5dc6ceb3bd21` |
| `gate-vm/summary.json` | `docs/plans/evidence/021/gate-vm/summary.json` | `68d028e8f4b39c23c1f28b53a5e3e9fe38112e157281062355db6db446b711e0` |
| `reg-020/summary.json` | `docs/plans/evidence/021/reg-020/summary.json` | `a9fa2efd9f995e8aca438f87e600cbe2693bb0ab17a231c07646fe1534aa6227` |
| `reg-019/summary.json` | `docs/plans/evidence/021/reg-019/summary.json` | `78d9b844b7354db7323774c7cb576e1311cf15a6fe00af06a082606be19d829b` |
| `reg-import/results.json` | `docs/plans/evidence/021/reg-import/results.json` | `f20dac542f72c51ea17c5cc3260b0fb52fc9f92999f669cf8b8d1d2d8b27b44a` |

## 2. 验证与回归矩阵（5 套全绿）

全部 4 套基于 `Inputs` 的套件均严格绑定 `inputs_sha256: 94d4baa6703d9a7c97ea89db58f8ba3bbf697c8cc9503c5829b21ee15b7ee8da` 与 `backend_sha256: 352c4b0d798b48eaceb59a1d77f402d48fe9b11dda9d19765722fc7b2ea0b1cb`；`reg-import` 直接绑定 `s01-9bbb441f-back.exe`。

| 套件 | 入口与参数 | 结果 | 总耗时 / 最慢叶 | 仓库证据路径 |
|---|---|---|---|---|
| `gate-vue-r3` | `verify_reader_platforms.py --profile vue` | **7/7 PASS** (`all_ok: true`) | `20.086s` / `V-03` `4.763s` (≤ `10.000s`) | `docs/plans/evidence/021/gate-vue/summary.json` |
| `gate-vm-final` | `verify_reader_platforms.py --profile vm --case V-08` | **1/1 PASS** (`all_ok: true`) | `6.620s` | `docs/plans/evidence/021/gate-vm/` |
| `reg-020-final` | `verify_sync_integrations.py --profile vue` | **7/7 PASS** (`all_ok: true`) | `11.269s` / `V-06b` `4.565s` (≤ `10.000s`) | `docs/plans/evidence/021/reg-020/summary.json` |
| `reg-019-final` | `verify_sources_backup.py --profile vue` | **9/9 PASS** (`all_ok: true`) | `10.106s` / `V-06b` `3.393s` (≤ `10.000s`) | `docs/plans/evidence/021/reg-019/summary.json` |
| `reg-import-final` | `verify_import_transport.py --server rust` | **30/30 PASS** (`passed: true`) | 30 条记录全绿 | `docs/plans/evidence/021/reg-import/results.json` |

### `gate-vue-r3` 逐叶明细

| 叶 | AC | 耗时 | 实测摘要 |
|---|---|---:|---|
| `V-01` | AC-01 | `4.021s` | `1200×800` 明暗双主题（暗色容器与像素 RGB < 80）、`480×900`/`375×812`/`360×620` 零横向溢出、`#mobile-bottom-nav` 响应显隐、2000px 注入负向溢出反控捕获成功、`narrow_viewports_layout_only: true` |
| `V-02` | AC-01 | `3.034s` | 诚实 Windows 能力（`eink_hardware_refresh: false`, `system_biometric: false`）、`safe_area_*` 钳位 `0..120`、非法 locale `xx-BAD` 非破坏性拒绝、CJK IME 组合输入无误跳 |
| `V-03` | AC-02 | `4.763s` | UI 切换 `eink_mode` / `high_contrast` / `reduced_motion` 持久化、重载后 `#app-shell-root` 应用 `grayscale contrast-125`、关闭重载后彻底移除；明确标注 `software_css_only: true, eink_hardware_refresh: false` |
| `V-04` | AC-01/02 | `3.992s` | `Tab` 焦点进入文档、`/` 与 `/settings` 全部可见按钮具备可访问名称、注入无名按钮负向反控捕获成功、`zh-CN`/`en-US`/`ar` 切换持久化与 `zz-ZZ` 拒绝 |
| `V-05` | AC-03 | `0.328s` | 双窗抢占单调 `window_epoch`（`1` → `2`）、当前窗写入成功、旧窗迟到写入拒 `stale_window_session`、冷重启后进度与围栏同时保留 |
| `V-06` | AC-03 | `3.938s` | 4 位 PIN 加盐 SHA-256（磁盘 `lock.json` 无明文）、禁无 PIN 绕过解锁、锁屏隐匿书名正文、错 PIN 拒绝、解锁显示 `本机可读`、清除 PIN 须校验当前码；`open-with` 导入/去重/缺文件拒绝；离线清单排除 `/api/` 并实时检测原件缺失；诊断默认关闭/开关撤回/严格匿名白名单/零隐私泄漏；更新模拟失败保留当前版本 |
| `V-07` | AC-04 | `0.010s` | 257 行固定对照矩阵审计通过（242 主行 + 15 跨引）；全部 4 项负向反控通过（缺行 256 拒绝、重复行拒绝、同数 257 重复 ID 拒绝、模拟端误标硬件刷新拒绝） |

## 3. 257 行对照矩阵刷新汇总

基线：Readest `v0.12.16`（commit `3cc39ad7a558e6612e1a8135058fbd6f3c90b3e3`），排除 `RDT-C04-010`、`RDT-C05-035`、`RDT-C08-001` 后固定 **257** 行（`242` 主行 + `15` 跨引），详见 [ownership.md](../research/readest/ownership.md)。

| 计划 | 行数 | 主操作已有 | 部分实现 | 未见入口 | 需复验 | 范围待定 | 其中跨引 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 015 专业阅读体验与排版 | 55 | 18 | 29 | 6 | 2 | 0 | 4 |
| 016 全格式阅读引擎 | 13 | 0 | 13 | 0 | 0 | 0 | 0 |
| 017 智能辅助阅读 | 26 | 3 | 18 | 2 | 2 | 1 | 0 |
| 018 高级书库与知识笔记 | 59 | 17 | 31 | 11 | 0 | 0 | 0 |
| 019 书源、传输与数据管理 | 37 | 8 | 17 | 12 | 0 | 0 | 7 |
| 020 跨设备同步与开放生态 | 43 | 2 | 16 | 21 | 0 | 4 | 3 |
| 021 全平台适配与产品终验 | 24 | 0 | 12 | 0 | 12 | 0 | 1 |
| **合计** | **257** | **48** | **136** | **52** | **16** | **5** | **15** |

## 4. 截图目视核验与既有已知披露

全部 5 张截图已通过 `read_file` 高分辨率目视核验：
- `gate-vue/v01-desktop-dark-1200x800.png`：真实深色模式，侧边栏、4 列书架、`本机可读` 徽章清晰无裁切。
- `gate-vue/v01-portrait-375x812.png`：窄屏 2 列响应式书架、顶栏与 `本机可读` 徽章整洁无横向溢出（`#mobile-bottom-nav` 位于长滚动容器底部，视口外随滚动可见）。
- `gate-vue/v03-eink-settings-1200x800.png`：`高对比度：开`、`减少动画：开`、`电子墨水模式：开` 三按钮均已置开，整页呈 `grayscale contrast-125` 灰度高对比渲染（`设置应用锁` 按钮同步变灰）。
- `gate-vue/v06-applock-1200x800.png`：全屏锁屏界面居中显示锁图标、提示语、PIN 输入框与解锁按钮，零侧边栏、零书名、零正文泄漏。
- `gate-vm/v08-vm-av-desktop.png`：真实 Windows Desktop AV WebView2 正常渲染 `epub_a` 第一章内容。

**既有已知披露（同 READER-018/019/020，非 021 回归）**：
- `gate-vm/av-evidence.json` 在 `av.stop(graceful=True)` 关停窗口时记录既有 transition-3 `/book/...` 退出提示。
- `v08-vm-av-desktop.png` 中 `epub_a` 夹具宽表与右下浮动按钮存在既有样式重叠。

## 5. 规范增量（SD-01～SD-04）

- **SD-04（新增）**：`docs/specs/reader/platform-acceptance.md`
- **SD-01（更新）**：`docs/specs/reader/readest-interface-parity.md`
- **SD-02（更新）**：`docs/specs/theme-adoption.md`
- **SD-03（更新）**：`docs/specs/reader/standalone-reading.md`

## 6. 平台与硬件诚实边界（Plan §10）

- 本轮实测签收目标仅限 **Windows Vue Chromium** 与 **Windows Desktop AV WebView2**。
- **未宣称通过的延后项（全部保留 `需复验` 或 `范围待定`）**：
  - 12 项 `READER-021` 硬件/OS 项：`RDT-C01-045`（桌面小组件）、`RDT-C01-054`（Windows 资源管理器 COM 预览/缩略图）、`RDT-C02-032`（亮度调节）、`RDT-C02-033`（方向锁定）、`RDT-C02-034`（电子墨水硬件模式）、`RDT-C02-042`（手柄翻页）、`RDT-C02-043`（实体音量键）、`RDT-C02-046`（保持亮屏实机）、`RDT-C02-047`（常显状态栏实机）、`RDT-C02-050`（iPad 分屏）、`RDT-C02-060`（移动端手势/返回键）、`RDT-C05-039`（e-ink 硬件刷新/闪屏抑制）。
  - 系统级读屏器（NVDA/VoiceOver/TalkBack）、D-pad、系统生物识别、35 语言全量翻译、macOS/Linux/iOS/Android 安装包、OS 级文件关联与 `autoreader://` 协议注册、公开托管 HTTPS PWA Service Worker、线上签名自更新通道、Sentry 在线崩溃上报。
