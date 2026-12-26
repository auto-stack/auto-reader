---
plan_id: READER-024
status: done
feature_name: AutoPacs v0.1.0 便携打包与首次发行（Windows x64）
author: [Antigravity]
created_at: 2026-12-27
updated_at: 2026-12-27
base_branch: main
base_commit: 7757336
---

# READER-024 · AutoPacs v0.1.0 便携打包与首次发行（Windows x64）

## 1. 目标

为 `auto-reader` 增加符合 AutoPacs 方案 A / PLAN-011 规范的零依赖便携启动器、打包脚本与 Release 构建钩子，发布 `v0.1.0`（`windows/x86_64`，`user-zip`）。

- **关联 AutoPacs 计划**：`auto-pacs` `PLAN-012`（`docs/plans/012-auto-reader-release.md`）。
- **平台范围**：本期仅发布 `windows/x86_64`（`src/back/reader_assist/engine.rs` 无条件依赖 WinRT `windows = '=0.58.0'`）。

## 2. 交付文件

- `pac.at`：版本号 `0.1.0`，补全 `description`/`icon`/`category`/`title`/`title_zh` 与 `pacs { ... }` 元数据块（保留 `name: "book-reader"`）。
- `launcher/Cargo.toml`、`launcher/src/main.rs`：零依赖跨平台便携启动器（`--version`、`--help`、`--self-check`、`--port`、`--data-dir`、`--no-open`），拉起 `auto-reader-back.exe`（含 `AUTO_READER_ENGINE_ASSETS`）并提供静态前端 + `/api/*` 反向代理（64 MiB 请求体上限）。
- `scripts/package-portable.mjs`：通过 `auto-pacs/scripts/package-payload.mjs` 组装并校验便携载荷（含 `auto-reader.exe`、`auto-reader-back.exe`、`web/`、`engine-assets/`、`pac.at`），输出 Plan A 四件套。
- `scripts/build-release.ps1`：`release-dual-platform.ps1` 产品构建钩子，在临时目录重写相对依赖路径后完成 `gen-vue`、`cargo build --release --offline`、Vite 生产构建及便携打包。

## 3. 执行步骤

- [x] T-01 · 更新 `pac.at` 并验证 `atom-metadata.mjs inspect-pac pac.at`（`id: "auto-reader"`, `version: "0.1.0"`, `repository_url: "https://github.com/auto-stack/auto-reader"`）。
- [x] T-02 · 新增 `launcher/` 便携启动器并通过 `cargo build --release`（0 警告，`314,368 B`，`auto-reader 0.1.0`）。
- [x] T-03 · 新增 `scripts/package-portable.mjs` 与 `scripts/build-release.ps1`（`A2X_RT_BUDGET=536870912` 适配 `web/` + 279 个 `engine-assets/` 文件；临时工作区放在 `ws/rel-auto-reader` 复用 `../node_modules` 零符号链接）。
- [x] T-04 · 预打标端到端构建与解包 `--self-check`：`auto-reader-0.1.0-windows-x86_64-7757336b66b6.zip`（`33,317,644 B`，`sha256: f183c2e11085421d41d4007be9659a9f1ef57b38024129ce3246c8f9d5d011c3`），`verified: true`，`AUTOREADER_SELF_CHECK_OK version=0.1.0`。
- [x] T-05 · 独立只读复审（`PASS`，`55a286b`，报告：[`docs/reviews/reader-024-r1.md`](../../reviews/reader-024-r1.md)）、归档、合入 `main`、推送并打附注标签 `v0.1.0`。
