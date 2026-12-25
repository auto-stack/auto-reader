# READER-019 交付报告 · 书源、传输与数据管理（r2 复审冻结版）

日期：2026-12-26  
工作树：`D:/autostack/.wt/reader-019/auto-reader`（分支 `codex/reader-019-dev`）  
状态：r1 全部 3 项 `MAJOR` 与 5 项 `MINOR` 已修复，重建并重跑三套终版门禁全部通过，冻结待 `reviewer-019-r2` 复审（AC-05）

## 1. 构建与输入指纹（无新增 Cargo 依赖）

所有新增 Rust 能力仅使用 `Cargo.lock` 既有依赖（`ureq:=2.12.1`、`roxmltree:=0.18.1`、`html5ever:=0.27.0`、`markup5ever_rcdom:=0.3.0`、`zip:=3.0.0`、`sha2:=0.10.9`、`base64:=0.22.1`、`flate2:=1.1.10`）。

| 制品 | 路径 / 说明 | SHA-256 |
|---|---|---|
| Delivery Manifest | `D:/autostack/plan-artifacts/reader-019/build/s01-delivery.json` | `0c3ad6e1a4ac0decf7e10d60be339d444518a8f11c4283895bda5d6e04af8dae` |
| Reader Backend Binary | `C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-4e66575f-back.exe` | `12fc68161cea8e8102edbc39e7525eb384c719c09bb4a3e2ebd3189f44b2419b` |
| `source_fingerprint` | `s01` snapshot | `67a7ded5ce9ffca996a47765528fe946ec044a2c88af8cef725c9632f275bbe7` |
| `assist_engine_sha` (manifest 字段) | `s01-delivery.json` 中固定元数据字段（来自 prepare 模板） | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` |
| `src/back/reader_assist/engine.rs` (磁盘实际 SHA) | 实际源码字节 SHA-256（与 `ws/s01` 一致） | `ad1c794697714180820cadd5feaf43e1d95e639b88049c89839f2e63226e9cef` |
| `engine_manifest` | `ws/s01/src/assets/engine-assets/manifest.json` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` |
| UI bundle | `D:/autostack/plan-artifacts/reader-019/build/ui-s01.json` | `3cb0c74fd44be76bd1f2177a6f896b58ca2ec985981e216a62072f4d5fb23d5a` |
| AV routes | `D:/autostack/plan-artifacts/reader-019/build/s01-av-all/av-routes-v1.json` | `ee3edbe0be75af40967b5df7aed3b380272a0c8b750504785aa1be8af44ffc17` |

构建耗时（4 阶段全部 `rc=0`）：`gen_vue=561.086s`、`cargo_metadata_offline=1.609s`、`cargo_dev=7.531s`、`vite_dev=28.003s`、`av_all_routes=573.017s`。

## 2. r1 → r2 复审修复摘要

| r1 编号 | 等级 | 修复落点与措施 | 验证 |
|---|---|---|---|
| **MAJOR #1** | MAJOR | `src/front/pages/bookshelf.at` 将 `#sources-panel` 中全部 5 处 `store.Init()` 改为 `store.Reload()` | `V-06d` 经 UI 授权并导入文件夹，无刷新直接断言新书出现 |
| **MAJOR #2** | MAJOR | `src/back/reader_assist/engine.rs` 新增 `r19_rewrite_removed_paths_to_{rel,abs}` 并接入 `backup_create` / `backup_restore` / `data_root_migrate` | `V-05` 独立解包断言 ZIP 内 `removed.jsonl` 仅含相对 `books/...`；恢复后实调 `restore` 并确认路径落在 `restore_dir` 内且章节可读 |
| **MAJOR #3** | MAJOR | 强化 `V-05` 并在排查中捕获 `r19_backup_included_rel` 漏包 `*.meta.json` / `*.epubmeta.json` / `library-catalog-trash.json` / `format-books/` / `format-proj/` / `managed-audio/` / `prefs/` / `tr-book-prefs/` / `ann-replace-ops.json` 的真实缺陷；改用真实 `/api/library/annotations` PDF 页书签、两份 AutoDown 修订（`r1`/`r2`），并对全部恢复书校验 `managed_path` 归属、原件 SHA-256、章节/PDF 会话打开、目录 `cover` 字段解析与已移除书恢复 | `V-05` 全部通过（`0.658s`） |
| **MINOR #1** | MINOR | `src/back/source_opds.at` 新增 `pse_upsert` 保留并发流，`opds_pse_page_json` 转发宿主目录凭据，`opds_pse_cancel_json` 清理暂存 `.img`；`V-02` 将鉴权检查移至 `/pse/` 之前 | `V-02`（`0.828s`）含断页/越界拒绝与暂存清理验证 |
| **MINOR #2** | MINOR | `bookshelf.at` 增加 OPDS 条件「下一页」按钮与网页剪藏章节勾选开关（接入 `SrcWebImport`）；新增 `V-06d` 覆盖 `#transfer-cancel-modal` 与键盘 `Tab` 焦点 | `V-06d`（`1.754s`） |
| **MINOR #3** | MINOR | `engine.rs` 对预检/恢复 ZIP 读取增加 `.take(remaining.saturating_add(1))` 有界保护；修复 `r19_canon` 对不存在目录的 Windows `\\?\` 前缀差异，在恢复与迁移中拒绝 `tgt_c == cur_c \|\| tgt_c.starts_with(&cur_c)` | `V-05b` 实测嵌套子目录 `library/nested-restore` 被 `target_must_be_isolated` 拒绝 |
| **MINOR #4** | MINOR | 本报告明示 `assist_engine_sha`（manifest 字段）与实际 `engine.rs` SHA-256，补充 `av-evidence.json` / `epub_a` 既有已知边界说明；更新 `019-sources-and-backup.md` frontmatter 为 `status: review` | 本文件与 `019-sources-and-backup.md` |
| **MINOR #5** | MINOR | `V-01` 增加 `chapter_count == 2` 与源文件磁盘 SHA-256 一致性校验；`V-02` 增加下载 EPUB 章节打开与 PSE 坏页/越界测试 | `V-01`（`0.651s`）、`V-02`（`0.828s`） |

## 3. 验收与验证矩阵（r2b 终版）

### 3.1 `gate-vue-r2b-final`（`verify_sources_backup.py --profile vue`）
- 证据：`docs/plans/evidence/019/gate-vue/summary.json`
- 结果：**9/9 PASS**，总耗时 `10.088s`，最大单叶 `V-06b` `3.274s`（均远低于 `10.000s` 门限），`all_ok: true`。

| 用例 | AC | 耗时 | 关键实测断言 |
|---|---|---|---|
| `V-01` | AC-01 | `0.651s` | 同名异书（受管原件 SHA 与源盘字节一致）、字节去重、坏 EPUB 拒绝、多章 AutoDown 单书保持（`chapter_count == 2`）、按树分组、`AUTO_READER_FAIL_GROUP_WRITE=1` 后 `retry-group` 零重复、监视补扫/关闭、撤销授权、原目录 SHA 零改动 |
| `V-02` | AC-02 | `0.828s` | 真实回环 OPDS/Calibre Basic Auth（`401` 拒绝）、翻页与循环分页拒绝、订阅同步两次零重复、已下载 EPUB 实开章节、坏附件拒绝、PSE 强制鉴权+在线流式（`online_stream: true`, `downloaded_offline: false`）+断页/越界拒绝+取消后零新增请求并清理暂存 |
| `V-03` | AC-02 | `1.269s` | 3 章小说预览并仅选 1/3 章生成 EPUB（第 2 章缺席、零 `<script>` 与 `onclick=`/`onmouseover=`）、坏章返回 `chapter_fetch_failed` 零残书、跨域 302 剥离 `Authorization`、系统分享收件箱一次性幂等消费 |
| `V-04` | AC-02 | `0.954s` | 双实例实时 Reader Backend LocalSend 传输（拒收零入库并清暂存；接收 SHA 一致且幂等）、中断任务重启 `reconcile` 转 `paused`、回环 ABS 两分集同步/播放会话/离线下载/独立进度回传 |
| `V-05` | AC-03 | `0.658s` | 混合库（TXT/MD/EPUB 重复句批注/PDF 真实页书签/两份 AutoDown 修订 `r1` 与 `r2`/封面/阅读进度/已移除书 + `host-creds.json` 秘密）打包 `reader-backup/v1`；独立解包验证零凭据、零 Notes 正文、`removed.jsonl` 相对路径、逐项 SHA 校验；隔离恢复后重开校验全部路径归属 `restore_dir`、原件 SHA 逐字节一致、全部章节/PDF 会话打开、真实页书签、`catalog.cover` 文件解析与已移除书恢复 |
| `V-05b` | AC-03 | `0.237s` | 拒绝覆盖活动库与活动库嵌套子目录（`library/nested-restore`）、坏清单、路径穿越 `../evil.txt`、摘要篡改、悬空批注引用、空间不足、`fail_stage: "before_commit"` 中断切换；活动库字节完全不变 |
| `V-06` | AC-03 | `0.463s` | `AUTO_READER_DATA` 覆盖拒绝虚假迁移；隔离 HOME 无 env 覆盖时预览/取消→确认迁移→重启生效新根；可重建缓存扫描清理且原件/批注/`exports/` 备份无损 |
| `V-06b` | AC-04 | `3.274s` | Vue 1200×800 明暗双主题（暗色容器与像素亮度均 < 80）、480×900 窄屏零横向溢出、CJK IME 组合输入、目录授权弹层、设置页预检失败横幅、零 `pageerror` |
| `V-06d` | AC-04 | `1.754s` | `#sources-panel` 实点授权并导入文件夹，无刷新书架直接呈现新书 `ui-folder-book`；`#transfer-cancel-modal` 二次确认取消传输；`Tab` 键盘焦点有效；零 `pageerror` |

### 3.2 `gate-vm-r2b-final`（`verify_sources_backup.py --profile vm --case V-06c`）
- 证据：`docs/plans/evidence/019/gate-vm/summary.json`、`av-evidence.json`、`v06-vm-av-desktop.png`
- 结果：**V-06c PASS**，`6.266s`，`all_ok: true`（真实桌面 AV WebView2 渲染并留存帧证据）。
- **既有已知披露**（同 READER-018 r10，非 019 回归）：`av-evidence.json` 记录 `av.stop(graceful=True)` 发送 `Back\n` 关闭窗口时产生的 transition 3 `/book/...` manifest-route 退出提示；`v06-vm-av-desktop.png` 含既有 `epub_a` 长表与浮动按钮重叠。

### 3.3 `gate-import-r2b-final`（`verify_import_transport.py --server rust`）
- 证据：`docs/plans/evidence/019/gate-import/results.json`
- 结果：**30/30 PASS**（无导入传输回归）。

## 4. 复演命令

```powershell
Set-Location D:\autostack\.wt\reader-019\auto-reader
python -B tests/product/verify_sources_backup.py --profile vue --inputs D:/autostack/plan-artifacts/reader-019/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-019/gate-vue-r2b-final
python -B tests/product/verify_sources_backup.py --profile vm --inputs D:/autostack/plan-artifacts/reader-019/build/s01-delivery.json --out-dir D:/autostack/plan-artifacts/reader-019/gate-vm-r2b-final --case V-06c
python -B tests/product/verify_import_transport.py --server rust --server-bin C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-4e66575f-back.exe --engine-assets D:/autostack/plan-artifacts/reader-019/build/ws/s01/src/assets/engine-assets --out-dir D:/autostack/plan-artifacts/reader-019/gate-import-r2b-final
```

## 5. 已知边界（Plan §10）

- 维持受管副本语义，不沿用上游原地阅读或删除源文件传播。
- 登录态剪藏、浏览器扩展、邮件转发、Calibre 插件直推、付费可信配对、凭据同步、以及 OS 级系统分享接收端（`READER-021`）保留为显式后续差距，未计为全行完成。
- 备份恢复遵循显式隔离新目录切换，不提供静默覆盖活动库。
