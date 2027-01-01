---
plan_id: READER-025
status: done
feature_name: WinRT/Linux 跨平台 TTS 修复、Spark Linux 编译验证与 A2R 原生桌面探针
author: [Antigravity]
created_at: 2027-01-01
updated_at: 2027-01-01
base_branch: main
base_commit: 5a455d7587d0b172779a1c7555be709de3073d0e
---

# READER-025 · WinRT/Linux 跨平台 TTS 修复、Spark Linux 编译验证与 A2R 原生桌面探针

## 1. 目标与范围

因 AutoPacs `PLAN-021`/`PLAN-022`（2026-12-28）已硬拒绝含 `web/index.html` 的 Vue/浏览器启动器打包且要求应用本体完成原生 release 编译，本期**不打 `v0.1.1` 标签、不发布 AutoPacs**，仅交付：

1. 将 `src/back/reader_assist/engine.rs` 中无条件依赖 WinRT `windows = '=0.58.0'` 的 TTS 实现用 `#[cfg(windows)]` 隔离（Windows 行为完全不变），并补齐零新增依赖的 `#[cfg(not(windows))]` Linux 降级实现（探测 `espeak-ng`/`espeak`/`flite` 生成真实 WAV 并走同一 `analyze_wav` / 静音校验 / 原子缓存路径；缺失时诚实返回 `tts_engine_unavailable`）。
2. 在 Windows 本机与 Spark（`linux/aarch64`）上分别验证便携启动器与生成的 Rust 后端 release 编译及真实 HTTP 接口返回（`tts/capabilities`、`tts/synthesize`、`/api/library/books`、`/api/classics/plans`）。
3. 在隔离临时目录对 `auto-reader` 执行一次真实的 **A2R 原生桌面编译探针**，摸清多路由、`use.web` 端口、`notesfp`、`doc-surface`、`rust_sidecar` 条件依赖与 `PLAN-022` 准入之间的全部具体缺口，输出可决策报告供用户拍板 `v0.1.1` / `v0.2.0` 发行范围。

## 2. 执行步骤

- [x] T-01 · 跨平台 TTS 隔离与诚实降级（`src/back/reader_assist/engine.rs`、`src/back/assist_hub.at`、`docs/specs/reader/assisted-reading.md`）。
- [x] T-02 · Windows 与 Spark（`linux/aarch64`）release 编译及 HTTP 实测验证。
- [x] T-03 · 隔离目录 A2R 原生桌面编译探针与缺口评估报告（`docs/reports/reader-025-cross-platform-and-a2r-probe.md`）。
- [x] T-04 · 独立只读复审（`PASS`），留证 `docs/reviews/reader-025-r1.md`。
- [x] T-05 · 归档计划、更新 `docs/README.md`、合入 `main`、清理工作树并推送 `origin main`。

## 3. 复审记录

- `r1`（`a52048f`）：`needs_fix`（1 `MAJOR`：`espeak-ng --voices` `id`/`gender` 解析与 `voice_sel` 校验不匹配；6 `MINOR`），见 [`docs/reviews/reader-025-r1.md`](../../reviews/reader-025-r1.md)。
- `r2`（`b7ea050`）：**`PASS`**（0 `BLOCKER` / 0 `MAJOR` / 1 non-blocking nit），全部 `r1` 发现项已闭合且 Spark 增量重编与 HTTP 烟测通过，见 [`docs/reviews/reader-025-r2.md`](../../reviews/reader-025-r2.md)。
