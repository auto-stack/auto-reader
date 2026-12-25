# READER-019 交付报告 · 书源、传输与数据管理

日期：2026-12-26  
工作树：`D:/autostack/.wt/reader-019/auto-reader`（分支 `codex/reader-019-dev`）  
状态：实施与三套终版门禁全部通过，提交冻结待独立复审（AC-05）

## 1. 构建与输入指纹（无新增 Cargo 依赖）

所有新增 Rust 能力仅使用 `Cargo.lock` 既有依赖（`ureq:=2.12.1`、`roxmltree:=0.18.1`、`html5ever:=0.27.0`、`markup5ever_rcdom:=0.3.0`、`zip:=3.0.0`、`sha2:=0.10.9`、`base64:=0.22.1`、`flate2:=1.1.10`）。

| 制品 | 路径 | SHA-256 |
|---|---|---|
| Delivery Manifest | `D:/autostack/plan-artifacts/reader-019/build/s01-delivery.json` | `07e69f0ceca14e221312c97c49cba2a015f9c97880cb24f15ceb7910222d80ed` |
| Reader Backend Binary | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-4e66575f-back.exe` | `6f7b9616a0c3174c59b367aebdebae2c58d05eb447d2bd9bd90551b97d707c6b` |
| `source_fingerprint` | `s01` snapshot | `b2a951d8d5a15cb3827befffdb50aef6cad23a4e9b4528f5d090ec850f26f556` |
| `assist_engine_sha` | `src/back/reader_assist/engine.rs` | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` |
| `engine_manifest` | `ws/s01/src/assets/engine-assets/manifest.json` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` |
| UI bundle | `D:/autostack/plan-artifacts/reader-019/build/ui-s01.json` | `172f0c0317541ad481e76e35ca8530750cdc1cb93b6510ad98662950d0037b05` |
| AV routes | `D:/autostack/plan-artifacts/reader-019/build/s01-av-all/av-routes-v1.json` | `272f48b92e4e187f05a043b21bd12019c8cc6295516b124a54c18afeed333603` |

构建耗时（4 阶段全部 `rc=0`）：`gen_vue=563.807s`、`cargo_metadata_offline=3.677s`、`cargo_dev=21.536s`、`vite_dev=62.422s`、`av_all_routes=578.146s`。

## 2. 变更清单

- **Rust sidecar** (`src/back/reader_assist/engine.rs`)：新增 14 个受限操作（`folder_scan`、`opds_fetch`、`http_download`、`web_clip_preview`、`web_clip_epub`、`localsend_http`、`abs_http`、`backup_create`、`backup_preflight`、`backup_restore`、`data_root_migrate`、`cache_scan`、`cache_clear`、`b64_write_file`）。修复 `r19_is_autodown_dir` 识别 `book.json`，以及 `r19_localsend_http_op` 解包 `auto_web` 的 JSON 字符串封装。
- **AutoLang 后端**（`src/back/`）：
  - 新增 `source_transfers.at`、`source_folders.at`、`source_opds.at`、`source_web.at`、`source_abs.at`、`library_backup.at`。
  - 修改 `library.at`（`data_dir()` 三级解析 + `data_dir_info_json()`）与 `api.at`（挂载全部 `/api/library/sources/*` 与 `/api/library/backup/*` 端点）。
  - 修复开发与验证期捕获的 2 个真实缺陷：`source_folders.at` 对 AutoDown 目录传 `source_name = ""` 以走 `library.at` 目录分支；`source_transfers.at` / `source_opds.at` 避免 `ext` 保留字冲突与代码生成边界。
- **前端界面**（`src/front/pages/`）：
  - `bookshelf.at`：新增「书源与传输」面板（`#sources-panel`）、目录授权确认（`#folder-grant-modal`）、取消传输确认（`#transfer-cancel-modal`）。
  - `settings.at`：新增「备份、恢复与数据管理」（`#backup-panel`）及校验失败警示横幅（`#backup-preflight-error`）。
- **验证脚本**：`tests/product/verify_sources_backup.py`（支持 `--profile vue` / `--profile vm`）。
- **规范增量（SD-01..SD-04）**：更新 `real-library.md`、`library-workspace.md`、`readest-interface-parity.md`，新增 `sources-and-backup.md`。

## 3. 验收与验证矩阵

### 3.1 `gate-vue-final`（`verify_sources_backup.py --profile vue`）
- 证据：`docs/plans/evidence/019/gate-vue/summary.json`
- 结果：**8/8 PASS**，总耗时 `8.664s`，最大单叶 `V-06b` `3.626s`（均远低于 `10.000s` 门限），`all_ok: true`。

| 用例 | AC | 耗时 | 关键实测断言 |
|---|---|---|---|
| `V-01` | AC-01 | `0.555s` | 同名异书、字节去重、坏 EPUB 拒绝、多章 AutoDown 单书保持、按树分组、`AUTO_READER_FAIL_GROUP_WRITE=1` 后 `retry-group` 零重复、监视补扫/关闭、撤销授权、原目录 SHA 零改动 |
| `V-02` | AC-02 | `0.808s` | 真实回环 OPDS/Calibre Basic Auth（`401` 拒绝）、翻页与循环分页拒绝、订阅同步两次零重复、坏附件拒绝、PSE 在线流式（`online_stream: true`, `downloaded_offline: false`）取消后零新增请求 |
| `V-03` | AC-02 | `1.289s` | 3 章小说预览并仅选 1/3 章生成 EPUB（第 2 章缺席、零 `<script>` 与 `onclick=`/`onmouseover=`）、坏章返回 `chapter_fetch_failed` 零残书、跨域 302 剥离 `Authorization`、系统分享收件箱一次性幂等消费 |
| `V-04` | AC-02 | `0.992s` | 双实例实时 Reader Backend LocalSend 传输（拒收零入库并清暂存；接收 SHA 一致且幂等）、中断任务重启 `reconcile` 转 `paused`、回环 ABS 两分集同步/播放会话/离线下载/独立进度回传 |
| `V-05` | AC-03 | `0.534s` | 混合库（TXT/MD/EPUB 重复句批注/PDF 页书签/AutoDown/封面/阅读进度/已移除书 + `host-creds.json` 秘密）打包 `reader-backup/v1`；独立解包验证零凭据与零 Notes 正文、逐项 SHA 校验、隔离恢复后重开逐项读回 |
| `V-05b` | AC-03 | `0.191s` | 拒绝覆盖活动库、坏清单、路径穿越 `../evil.txt`、摘要篡改、悬空批注引用、空间不足、`fail_stage: "before_commit"` 中断切换；活动库字节完全不变 |
| `V-06` | AC-03 | `0.669s` | `AUTO_READER_DATA` 覆盖拒绝虚假迁移；隔离 HOME 无 env 覆盖时预览/取消→确认迁移→重启生效新根；可重建缓存扫描清理且原件/批注/`exports/` 备份无损 |
| `V-06b` | AC-04 | `3.626s` | Vue 1200×800 明暗双主题（暗色容器与像素亮度均 < 80）、480×900 窄屏零横向溢出、CJK IME 组合输入、目录授权弹层、设置页预检失败横幅、零 `pageerror` |

### 3.2 `gate-vm-final`（`verify_sources_backup.py --profile vm --case V-06c`）
- 证据：`docs/plans/evidence/019/gate-vm/summary.json`、`av-evidence.json`、`v06-vm-av-desktop.png`
- 结果：**V-06c PASS**，`6.528s`，`all_ok: true`（真实桌面 AV WebView2 渲染并留存帧证据）。

### 3.3 `gate-import-final`（`verify_import_transport.py --server rust`）
- 证据：`docs/plans/evidence/019/gate-import/results.json`
- 结果：**30/30 PASS**（无导入传输回归）。

## 4. 复演命令

```powershell
Set-Location D:\autostack\.wt\reader-019\auto-reader
python -B tests/product/verify_sources_backup.py --profile vue --inputs D:/autostack/plan-artifacts/reader-019/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-019/gate-vue-final
python -B tests/product/verify_sources_backup.py --profile vm --inputs D:/autostack/plan-artifacts/reader-019/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-019/gate-vm-final --case V-06c
python -B tests/product/verify_import_transport.py --server rust --server-bin C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-4e66575f-back.exe --engine-assets D:/autostack/plan-artifacts/reader-019/build/ws/s01/src/assets/engine-assets --out-dir D:/autostack/plan-artifacts/reader-019/gate-import-final
```

## 5. 已知边界（Plan §10）

- 维持受管副本语义，不沿用上游原地阅读或删除源文件传播。
- 登录态剪藏、浏览器扩展、邮件转发、Calibre 插件直推、付费可信配对、凭据同步、以及 OS 级系统分享接收端（`READER-021`）保留为显式后续差距，未计为全行完成。
- 备份恢复遵循显式隔离新目录切换，不提供静默覆盖活动库。
