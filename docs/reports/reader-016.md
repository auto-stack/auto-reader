# READER-016 交付报告：全格式阅读引擎与有声书配对

## 0. 计划、工作位与实现提交

- 计划：`READER-016`（`docs/plans/archived/016-document-formats.md`（原活跃路径已归档），`plan_revision: 1`；原 `base_commit=ed89488` 保留溯源）。
- 实际起点：`9c631da`（已交付并归档的 READER-015 及收尾提交所在 `main`）。工作树：`D:/autostack/.wt/reader-016/auto-reader`；分支：`codex/reader-016-dev`。
- 工作阶段实现/测试/规范提交（review r1 基线为 `5d43f70`）：
  - 后端 sidecar、格式与配对模块、API/DB 路由、受管资产：`14da4e92425dceee04fce55db611fd95544f10dc`（`14da4e9`）
  - 书架导入勾选与阅读页新格式标志：`9b619086232ef1e87298d1cd48e55c2c8a52fbb6`（`9b61908`）
  - 样本生成器、显式预构建与统一双端测试入口：`e736babcbba09f05e58c784f0328f98762800bbb`（`e736bab`）
  - SD 规范、设计 10、归属表与图 24：`8973a0787f849c157ed29c15042a46196c25dc4f`（`8973a07`）
  - `verify_import_transport.py` 预编译直跑模式 `--server-bin`：`4057ffd63df205706159734a92a0929b9ba96671`（`4057ffd`）
  - work 交付报告与首轮固化证据：`5d43f707072a7c263f74b70cc1b707b41236e177`（`5d43f70`，review r1 的 `reviewed_commit`）
- **review r1 Finding F-01 修复提交**：`73cd5ab4d25cec8c2f4f8fadcb0957fa62ce8e4a`（`pairBar` 左下移位与层级下调、仅 EPUB 挂载、新增永久叶 `F-07d`、SD-05/SD-01/`ownership.md` 同步与汇总对齐）。本报告与更新后的实机证据包（`docs/plans/evidence/016/`）在此之上作为后续文档提交送审；`reviewed_commit` 由独立复审记录并固定。

## 1. 交付范围与 AC-00～05（work 阶段）结果摘要

| AC | 覆盖内容 | work 实测结果 |
|---|---|---|
| AC-00 | 阅读壳/播放器对接、设计图、解析器/许可/预算与 015/017 接口冻结 | 已闭合（T-00 §5 冻结表 + §9 T-00 回执；图 24 与解析器/许可/预算一致；r1 独立复核 PASS） |
| AC-01 | F-01 三条入口导入、去重、失败回滚、ZIP 勾选与资源限制 | F-01a/b/c 双端全 PASS；旧 `verify_import_transport` 30/30 PASS；r1 反例 24 MiB ±1 `entry_limit` 通过 |
| AC-02 | F-02 CBZ/CBR 可读、页序、单双页/RTL/条漫、缩放、书签、坏页与重开 | F-02a/b/c 双端全 PASS |
| AC-03 | F-03～05 新文本格式正文/目录/搜索/定位/批注回访与旧格式兼容 | F-03a～g、F-04a～e、F-05a/b 双端全 PASS；F-01 遮挡修复后旧 EPUB 偏好双端 28/28 PASS（见 §6.3） |
| AC-04 | F-06 MP3/M4A/M4B 与旁白索引、试听、确认、错换/取消保留与解除 | F-06a/b/c 双端全 PASS；r1 反例音频草稿与 Range 206 通过 |
| AC-05 | F-05、07 双端状态、资源释放、旧回归与来源校验 | F-05、F-07a/b/c/**F-07d** 双端全 PASS；旧 PDF 23/23、AutoDown 22/22、transport 30/30、偏好 **28/28 + 28/28 PASS**；EPUB 旧脚本 `zip_no_books` 码集合差异如实记录于 §6.2 |
| AC-06 / AC-07 | 独立复审与合并/归档/清理 | r1 为 `needs_fix`（F-01），修复完成交 r2 独立终审；merge 待终审 pass 后执行 |

## 2. 依赖、许可与供应链身份

- 运行时解析/解压全部在自包含 sidecar `src/back/reader_formats/engine.rs`（`parser_version=reader016-fmt-1`），由 `pac.at` 的 `rust_sidecar` 单模块 `reader_formats` 同时供给 Rust 与 VM 后端。`engine.rs` 单文件自包含，不依赖未复制的 sibling `.rs`。
- 运行时**不**依赖 Calibre、7-Zip、ffmpeg、Readest 检出或外部阅读器进程；Calibre `ebook-convert`、ffmpeg/PyAV 18 与 `7z t` 仅用于显式预测试样本生成或独立样本校验。M4B 章节由 PyAV 18 `container.chapters()` 独立读取作 oracle 对拍。

### Cargo.lock 中相关 crate 解析版本与 checksum（SHA-256）

| crate | 版本 | checksum |
|---|---:|---|
| `base64` | `0.22.1` | `72b3254f16251a8381aa12e40e3c4d2f0199f8c6508fbecb9d91f575e0fbb8c6` |
| `encoding_rs` | `0.8.44` | `89253175e704ab869b04f9db224d38630e0211a53841a79181deae0889e169f5` |
| `html5ever` | `0.27.0` | `c13771afe0e6e846f1e67d038d4cb29998a6779f93c809212e4e9c32efd244d4` |
| `libloading` | `0.8.9` | `d7c4b02199fee7c5d21a5ae7d8cfa79a6ef5bb2fc834d6e9058e89c825efdc55` |
| `markup5ever_rcdom` | `0.3.0` | `edaa21ab3701bfee5099ade5f7e1f84553fd19228cf332f13cd6e964bf59be18` |
| `png` | `0.18.1` | `60769b8b31b2a9f263dae2776c37b1b28ae246943cf719eb6946a1db05128a61` |
| `roxmltree` | `0.18.1` | `862340e351ce1b271a378ec53f304a5558f7db87f3769dc655a8f6ecbb68b302` |
| `sha2` | `0.10.9` | `a7507d819769d01a365ab707794a4084392c824f54a7a6a7862f8c3d0892b283` |
| `zip` | `3.0.0` | `12598812502ed0105f607f941c386f43d441e00148fce9dec3ca5ffb0bde9308` |
| `zune-jpeg` | `0.5.15` | `27bc9d5b815bc103f142aa054f561d9187d191692ec7c2d1e2b4737f8dbd7296` |

- 生成的 `Cargo.lock` SHA-256：`2417845e6bcd77a8236f280edc60f51cd17ff633a18f8dee631ce0f6fa263f39`（由固定种子 lock 经 `cargo build --offline` 解析生成）。
- UnRAR 6.24 `unrar.dll`（`RAR_DLL_VERSION=8`）SHA-256：`82c85d0c099e3db20bae426f9476fba0b328296013d15c347ea63b6ee0893735`；许可全文 `LICENSE-unrar.txt` SHA-256 `6ecc1687808b7d66b24f874755abfed7464d9751ed0001cd4e8e5d9bf397ff8a`（UnRAR license 允许再分发解压库、禁止逆向压缩算法）。DLL 摘要由 sidecar 常量与 `manifest.json` 双重绑定，读取前再验（不符 `unrar_digest_mismatch`）；HTTP 请求 `.dll` 返回 404。
- 钉住工具 `tool-94fe5f566.exe` SHA-256：`1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a`（与 `r15.DEFAULT_TOOL_SHA` 一致，准备前强制校验）。
- 受测预编译后端二进制 SHA-256：`555e8cc1dc7d40def30bac26960b8430f36606bd6461f1a5de5a86316f474095`；UI 清单 SHA-256 `2d6cba709da926dec7be1bb84f8c51aa7999b89adf0aa741c19a95233918a2c7`；资产清单 SHA-256 `47f3762438cc7d28c371a935bcbba5b08ee1b86f99b9be1e592afcc8696f8ad3`；AV 路由清单 SHA-256 `c4d4e6969ee167595e3297cf625b0dffcff0f5081352ebf9edaf2bc28323bf27`。

## 3. 样本与内容摘要（T-01/T-06 确定性生成）

016 样本由 `tests/product/gen_document_fixtures.py` 确定性生成（除 Calibre MOBI 转换容器字节外，ZIP/CBZ/RAR4/HTML/MHTML/MP3/文本结构在固定参数下生成；文件 sha256 记录于 `fixtures.json` 与 `delivery.json` 并每次 `Inputs` 校验）：

| 样本键 | 字节数 | SHA-256 |
|---|---:|---|
| `archive.mht` | 9134 | `fa642612c9b97ab43be0add6ded9f1dca522c96123e031b46600d91ac7d6bcd2` |
| `archive.mhtml` | 9134 | `fa642612c9b97ab43be0add6ded9f1dca522c96123e031b46600d91ac7d6bcd2` |
| `article.html` | 1255 | `731c8793b568ba4cd592b33b7864e5f9c60a89001de5e9000672fc3160e419f1` |
| `bad-cover.mobi` | 10272 | `b4aab3ed6eaf2db5db395c0b9c2872130555e9aa96af22d0b384c43fca99f783` |
| `big-book.mobi` | 777848 | `12e745d9ea3faadeac6cd85ffe2923bd600165f649d82e09b27ebeb2681c29a6` |
| `bomb.zip` | 36811 | `f6e1656343daacd93cb32eae4057cdcaa28491cfa1fd67a236ddd735d59caecd` |
| `book.azw` | 10272 | `bce55cf42b6d97b631c6f8d2f6d9d27dddbf31fad1de2291b3c8f0962e11d7fc` |
| `book.fb2` | 2327 | `f0c0885f1436a177865d58ff97686eaf2c3f466caeae924e590a0953554a18e3` |
| `book.fbz` | 1165 | `25bdf2d7ad4afa9615ee3061f299992bd87e2af395fd6f725eab4c8f39fd3d2e` |
| `book6.mobi` | 10272 | `b4aab3ed6eaf2db5db395c0b9c2872130555e9aa96af22d0b384c43fca99f783` |
| `broken-body.azw3` | 12650 | `d49592384033630805f5de57204ef831abf0d6eb98fd07a848486689a09a2b36` |
| `chapters.m4b` | 197007 | `cd7390ad62f837a254a4973b99d48055e4aec6ac887488bd77334065ea6b3630` |
| `chinese.azw3` | 12650 | `967962f0d4405f8790c29895320407328dc2b40f5d81c7bdb876ad1bef5a7d2e` |
| `combo.mobi` | 23088 | `84335553390fd5edee509892dd3fe49782182166787cd84c549a565f64bb06dd` |
| `comic-noimg.cbz` | 134 | `e33dafdeaaae2bf1a6ad6ae018a1ef0b64daeb10bc1c40fea710c4a2232e3a74` |
| `comic.cbr` | 33161 | `1515fe0c514d850d7f6856d1b2b43d9be0d09fe02a15954e9e61f6ea1f3ecb78` |
| `comic.cbz` | 2356 | `1c3df6d72c8c38cbc056b3f87b7e3747ab3bbba84526fe17d353d9e1b213a438` |
| `compound.txt` | 186 | `8f58781e6782c2b7c27d6a7aca18a238abaa4956bfda12ab963eb458a04bebe0` |
| `drm.mobi` | 10272 | `6a5c70f1d826950b553d2010c68eb96b6df8bf1f50546ba647a61a3e7a46ffec` |
| `dup-name.zip` | 2668 | `491344aa19314db1db9365dbf2234b2c2247462dc624686e3a11b92fcce7a774` |
| `empty.zip` | 22 | `8739c76e681f900923b900c9df0ef75cf421d39cabb54650c4b9ad19b6a76d85` |
| `evil-path.zip` | 1361 | `15b63e9e4f05e3a6213e05e57c1d4a197e3116398ea8e058ac573f34fa25e8a6` |
| `fbz-missing.fb2.zip` | 135 | `f5b6a244a79a04b74a24eafe1ef67878ebf5b89f7e93f427759770e9dcf37e78` |
| `font-cover.epub` | 963090 | `0370ebbb14e425c22c2ac0e6816582a4e1587a69e8607d87150e5da983921a86` |
| `media-overlay.epub` | 27201 | `42686751361f427b4a53d25bb39e36ecea787a911b1f2275d6a12ddcf9799378` |
| `meta-footnote.md` | 222 | `d757930271ab0a41f6bb2478690a0633635a314eae1732961e2637deebf505c9` |
| `mismatch.epub` | 19 | `fc3b25fae2aefcb9d05d8293537b7f777a2fe01284d6da811d381a69a69815df` |
| `outer-exact-30m.zip` | 31457280 | `6af98af615929664c78b79c87f0bb634527fb1ff3de8505dfd2ddcda25a34da3` |
| `outer-over-30m.zip` | 31457281 | `95fbbd2d37c8d410edb271e74f6626c7ec8d46548fba41ccd47b38336add5cef` |
| `page-gbk.htm` | 169 | `d211e017f6d811bc8a62728612ccaecbc6c1c53758f1320f9c2bb465fa77d4de` |
| `pair.epub` | 3669 | `7cfb75c6d55e06b30f27ae65637ecd39bb23e1b68188d2965e9b05ab96a8d8c2` |
| `track-1.mp3` | 39248 | `bb62d351cf1b54711f7578dde4c3668a263bd104d370c6072b8d2998aab6f0cd` |
| `track-2.mp3` | 43950 | `fa2d097ede019e499afb6617352da7037d4a918f1774a38444739161f388fb0c` |
| `track-3.mp3` | 49906 | `7ed7a3a358251a4d10766b3bd9de70b6867e9aa2064e3d00d9b01c0213dc7c93` |
| `two-books-selected-a.zip` | 2819 | `1f15561462aa81416e270bf546c35c76d6fe2c305402a0b1ad58d01fe4c3c21f` |
| `two-books.zip` | 2923 | `8a0c7a215d895a93c487e8904f4409d890bc8e6b77aec638dbb3bd96f7636493` |
| `voice-1.m4a` | 42647 | `a67e5a3f3b0c1f59e48fdf874896aac3b5b06169077446fb3c6de0954b5408b7` |
| `voice-2.m4a` | 47494 | `974c179163c036893a76ce806efeca28fd6395be776ccc50bcda0aedc27b497c` |
| `xxe.fb2` | 217 | `0cdea4a4488a6b5db9bc6a40fb6adfc643c2a5a96482f233e7b4317693a36d4a` |
| `zip-book-a.epub` | 1499 | `fdf8e1228fd9db7e80fa9e1dda232a6d31192ade6c64d2708bfe47e935fa867d` |
| `zip-book-b.epub` | 1857 | `d11a0d6bd3b10cd3d122fa164486d36020682de776a773a3cd239080a14ac3db` |

AutoDown 目录样本（`autodown_pack`，路径导入入口识别 `book.json`）：

- `book.json`：309 B，SHA-256 `04e734e79ed191799055eeed0110c8dd9c7f55b3cd33215da8d98dae67ac9580`
- `story.ad`：53 B，SHA-256 `66e5452454565af375450a5af1d6fa8f95abaa736d9df096e87653c50d9183f6`

## 4. 显式预构建、资产同步与测试纪律

1. 干净全量预构建命令（无任何 `--skip-*` 或 `--resume`）：
   `python -u -B tests/product/prepare_document_build.py --out-root D:/autostack/plan-artifacts/reader-016/builds/b08 --name d01`
   - 启动前机器 `cargo.exe`/`rustc.exe` 占用检查与有界等待：`resource_wait_s=160.0s`；准备总墙钟 `734.836s`（`prep-meta.json` `rc=0`）。
   - 各显式阶段实测：`gen-vue` 305.220s（rc=0）、`cargo build --offline` dev 40.594s（rc=0）、Vite dev bundle 23.305s（rc=0）、015 样本缓存未命中生成 10.764s、016 样本生成 10.487s、种子库导入（14 本种子全 `code=ok`）与精简 AV 路由预编译（`/`、`epub_a/chapter/1`、`cross/chapter/0`）158.392s（`av-all-routes rc=0`）。
   - 精简 AV 路由说明：015 最小路由惯例（`prepare_reading_build.py` 注释），测试通过 `/` 书架或 `/book/...` 路由外，直接在 WebView2 目标内加载后端返回的真实 `native-host.html` 会话表面 URL。
2. `b08` 准备完成后，为收尾坏页/模式修复及 review r1 F-01 `pairBar` 位置/层级/EPUB-only 修复，在快照 `src/assets/engine-assets/` 中同步更新了相应 JS（含 `format-adapter-016.js`）与 `manifest.json` 摘要，并同步 `delivery.json` 的 `engine_manifest`/`source_fingerprint` 字段；**未**再改动 `.at`/Rust 源码或重编后端二进制（二进制 sha 与干净 cargo 产物一致）。报告生成前重新实测核对工作树 `src` 与快照 `src` 共 **345/345 文件 SHA-256 完全一致**（含上述 JS），每次 AV 启动的 `ace.prepared` 严格源哈希检查均通过，前端 Vite 产物与后端二进制未变。当前 `delivery.json` SHA-256 为 `e638357b75877acd69a50ebdb50fc74ddbacb4e6f065c5bc4a38ace0da114b7c`。
3. 测试体零构建：`verify_document_formats.py` 每个叶子在独立 Python 子进程内只启动预编译后端二进制（`Backend`）、预构建 Vite 静态服务（`StaticUI`）或预编译 AV 路由 WebView2（`AVSession`）与 Chromium；无 cargo/rustc/npm/`auto run`/隐式 ensure-built 路径。统一入口在批前执行机器 `cargo/rustc` 占用检查（记录于各轨 `occupancy`：`resource_wait_s` 与起止 `count`）。
4. 外层计时：统一入口对每个叶子测量子进程 Popen 到退出的外层墙钟（含 Python 启动、后端启动、页面挂载、正文断言与清理），≤10.0s 才判 PASS；子进程硬超时 35s 仅作卡死保护。回执包含 `script_sha256`/`harness_sha256`/`inputs_sha256`/`binary_sha256`，汇总器拒绝缺失绑定、混合哈希或回执 case 字段不符。清理采用单次 `taskkill /T /F` 批杀后端/AV/WebView2/Playwright node 子进程并 `os._exit` 跳过解释器慢退出（各叶 `cleanup_s` 稳定在 0.33～0.54s，不留孤儿进程）。

## 5. 统一入口 `verify_document_formats.py` 正式结果

- 命令模板：`python -B tests/product/verify_document_formats.py --profile <vm|vue> --inputs <b08>/d01-delivery.json --out-dir <全新目录>`；两轨完成后均另跑 `--collect` 独立复核（报告生成前再次重跑 `--collect` 复核，`collect_rc` 均为 `0`/`0`）。
- 脚本与输入绑定：`script_sha256=bfcbefc1527573e7f9e10f427086d328d7f3094e5ab347efaa7f5746ad1ec8a7`，`harness_sha256=0682d4ec403d61a0351e9e279f79acbc5a348c377b56409e664a43c0d3c2e262`，`inputs_sha256=e638357b75877acd69a50ebdb50fc74ddbacb4e6f065c5bc4a38ace0da114b7c`，`binary_sha256=555e8cc1dc7d40def30bac26960b8430f36606bd6461f1a5de5a86316f474095`；双轨与当前工作树脚本逐字一致。
- `--self-test` 在报告生成前重跑：**PASS（8/8）**。

| profile | 正式回执目录（scratch，merge 清理前） | 叶 PASS/expected | 父组状态 | not_run | 最大外层叶(s) | 统一总外层墙钟(s) | 统一占用等待 resource_wait_s(s) | `--collect` |
|---|---|---|---|---:|---:|---:|---:|---|
| `vm` | `r9-vm-r1`（D:/autostack/plan-artifacts/reader-016/runs/r9-vm-r1） | 27/27 | 7/7 PASS | 0 | 8.7374 | 141.368 | 0.024 | exit 0 |
| `vue` | `r9-vue-r1`（D:/autostack/plan-artifacts/reader-016/runs/r9-vue-r1） | 27/27 | 7/7 PASS | 0 | 4.9577 | 79.085 | 0.02 | exit 0 |

- 外层统一占用门与计时分解（按测试纪律单列等待与测试时间）：统一入口自身的 `cargo/rustc` 检查等待分别为 `vm` 0.024s、`vue` 0.02s（起止 count 均 0）；外层包装器在启动统一入口前另做了全机他方测试/编译/AV 任务检查与 ≤10s 切片有界等待，等待期间不启动任何测试子进程、不停止任何他方进程——`vm` 外层占用等待 **resource_wait_s=476.735s**（其中等待他方 `test_navigation_preview.py --prepare` 等任务清零约 470.217s，启动时 CPU 23.7%），`vue` 外层占用等待 **resource_wait_s=6.588s**（启动时 CPU 23.3%）。两轨统一执行总外层墙钟分别为 **141.368s**（`vm`）与 **79.085s**（`vue`），运行期间采样 CPU 均值/峰值分别为 **38.84%/50.1%** 与 **41.94%/53.1%**。上述 `summary.unified.json` 为统一入口 `--collect` 覆写精简 `summary.json` 前的完整汇总快照，已将其文件 sha 一并存入 `unified-summary.json`。

### 5.1 自测反例（`--self-test`）

8/8 PASS：`baseline_pass`（全绿基线通过）、`over_10s_rejected`（10.001s 拒）、`missing_leaf_not_run`（缺叶 exit 3 / NOT_RUN）、`empty_evidence_rejected`（空证据拒）、`unexpected_receipt_rejected`（多余回执拒）、`empty_collect_rejected`（空集拒）、`mixed_script_rejected`（混入不同 `script_sha256` 回执拒）、`wrong_case_rejected`（回执 `case` 与目录/键不符拒）。

### 5.2 逐叶外层墙钟表（秒；全部 ≤10.000s，共 27 叶）

| 叶 | 父组 | VM 外层(s) | VM 子体内(s) | Vue 外层(s) | Vue 子体内(s) | 双端状态 |
|---|---|---:|---:|---:|---:|---|
| F-01a | F-01 | 2.0943 | 0.7120 | 2.0029 | 0.7697 | PASS |
| F-01b | F-01 | 6.3801 | 4.9737 | 3.7144 | 2.3806 | PASS |
| F-01c | F-01 | 2.1009 | 0.8005 | 2.1019 | 0.8617 | PASS |
| F-02a | F-02 | 7.4915 | 6.2079 | 4.0397 | 2.7763 | PASS |
| F-02b | F-02 | 7.6476 | 6.2566 | 3.1725 | 1.8806 | PASS |
| F-02c | F-02 | 5.7430 | 4.3885 | 2.3405 | 0.9906 | PASS |
| F-03a | F-03 | 1.6267 | 0.3513 | 1.8009 | 0.3833 | PASS |
| F-03b | F-03 | 8.1128 | 6.7703 | 4.8336 | 3.5082 | PASS |
| F-03c | F-03 | 2.6065 | 1.3837 | 2.6388 | 1.3561 | PASS |
| F-03d | F-03 | 5.2667 | 3.8334 | 2.2900 | 0.9772 | PASS |
| F-03e | F-03 | 2.6065 | 1.3370 | 2.8989 | 1.4753 | PASS |
| F-03f | F-03 | 8.4222 | 7.1055 | 4.9577 | 3.5486 | PASS |
| F-03g | F-03 | 7.1106 | 5.7327 | 3.5588 | 2.2544 | PASS |
| F-04a | F-04 | 5.5614 | 4.1789 | 2.3752 | 1.0527 | PASS |
| F-04b | F-04 | 8.7374 | 7.3269 | 4.8860 | 3.5032 | PASS |
| F-04c | F-04 | 5.5202 | 4.0195 | 2.1153 | 0.8287 | PASS |
| F-04d | F-04 | 5.6788 | 4.1560 | 2.2532 | 0.9550 | PASS |
| F-04e | F-04 | 5.4100 | 4.0026 | 2.2601 | 0.9003 | PASS |
| F-05a | F-05 | 6.3467 | 4.9131 | 3.0055 | 1.6658 | PASS |
| F-05b | F-05 | 2.3071 | 0.9895 | 2.1207 | 0.8764 | PASS |
| F-06a | F-06 | 1.6150 | 0.2737 | 1.4810 | 0.1794 | PASS |
| F-06b | F-06 | 1.5215 | 0.1621 | 1.3432 | 0.1168 | PASS |
| F-06c | F-06 | 6.4626 | 5.1266 | 3.0488 | 1.7650 | PASS |
| F-07a | F-07 | 6.9418 | 5.6061 | 2.8383 | 1.5166 | PASS |
| F-07b | F-07 | 3.8073 | 2.5332 | 3.6655 | 2.4248 | PASS |
| F-07c | F-07 | 7.2417 | 5.8276 | 3.5575 | 2.2064 | PASS |
| F-07d | F-07 | 6.9666 | 5.5481 | 3.7455 | 2.2993 | PASS |

说明：所有 VM 叶均为真实 WebView2 表面（`AVSession` 经书架单卡预编译路由进入 WebView2 后，在真实 WebView2 CDP 页面上加载目标表面或书架/阅读页；`F-01b` VM 实测书架路径导入弹窗与 ZIP 勾选流程）。重开断言在 VM 上对同一文档做 `page.reload()` 全页冷重载，在 Vue 上走新会话表面 URL。大书 `F-03g` 在真实运行中的 `native-host` 引擎页内调用正式产品 `openFormatBook` MOBI 装载器解析受管原件字节并校验 Foliate `createDocument()` DOM 原句与章节数。`F-07d` 为 r1 修复新增的永久回归叶：在 1200×800、480×900、375×800 三视口下检查抽屉 `全局默认`/`本书覆盖` 的 `elementFromPoint` 自命中、与配对入口重叠面积为 0，并以**无 force 的真实鼠标点击**中心点验证切到 global 域且不弹出配对面板、再切回本书域。

### 5.3 历史尝试与外部负载记录（不隐瞒超 10s 尝试）

| 尝试批次 | 轨道与脚本 | 结果与外层耗时 | 说明 |
|---|---|---|---|
| review r1 独立重跑（reviewer 上下文） | `vm`/`vue`，26 叶（尚无 `F-07d`），脚本在 `5d43f70` | `vm` 26/26 PASS（最大 **9.6131s**），`vue` 26/26 PASS（最大 **6.7063s**），`--collect` 均 exit 0 | reviewer 独立实测，证明除 F-01 外 26 叶满足 ≤10s 门 |
| work `formal-r2-b08-vm` | `vm`，27 叶，脚本 `b959a340…` | 其余 26 叶全 PASS（最大约 9.223s），`F-07d` 功能断言 PASS 但外层 **16.3021s**（body 13.0663s） | 旧版 `F-07d` 每视口截图共 3 张且含盲等，在 WebView2 下耗时偏高；据此对 `F-07d` 做不删任何断言的纯提速 |
| work `formal-r6-b08-vm` | `vm`，27 叶，脚本 `e2749270…` | 17/27 外层 ≤10s，10 叶功能断言 PASS 但外层 **10.3167～12.591s**（如 `F-07d` 12.591s、`F-02a` 12.1434s）；批次总体 `status=FAIL` | 运行期外部其他 agent 常驻 `auto-ui-tool` 等负载将 CPU 推至 70～80%，body 与启动同步膨胀；这些慢尝试如实保留不删除 |
| work `formal-r6-b08-vue`（旧脚本中间轮） | `vue`，27 叶，脚本 `e2749270…` | 27/27 PASS（最大 **7.1225s**） | 其后 `F-07d` 纯提速改了脚本哈希，故不作为最终送审双轨，改用最终同脚本同 harness 双轨（见本节 §5 汇总表） |
| work `r8-vm-r1` | `vm`，27 叶，脚本 `bfcbefc1…`、harness `55059711…` | 全部 27 叶外层均 ≤10s（最大 **9.9055s**）；26/27 功能 PASS，`F-03d` 因 `net::ERR_UNSAFE_PORT` 失败（外层 7.2392s） | 外层占用门控等到干净窗（`resource_wait_s=490.1s`、启动 CPU 37.1%）；失败根因是 OS 临时端口抽到 6666（Chromium 内置禁用的 IRC 端口），非产品缺陷。已在 harness `free_port()` 加 Chromium 官方受限端口过滤，测试断言/oracle 零改动 |
| work `r8-vue-r1` | `vue`，27 叶，脚本 `bfcbefc1…`、harness `55059711…` | **27/27 PASS**（最大 **5.354s**，`--collect` exit 0） | 同上旧 harness 哈希；为保双轨 `harness_sha256` 完全一致，最终送审双轨在过滤受限端口后的新 harness 上重跑 |
| **最终送审正式双轨（本节 §5 表）** | `vm` 与 `vue` 同脚本 `bfcbefc15275…` | **`vm` 27/27（最大 8.7374s）、`vue` 27/27（最大 4.9577s）**，双轨 `--collect` exit 0 | `F-07d` 外层实测 VM **6.9666s**、Vue **3.7455s**；统一占用 `cargo/rustc` 计数为 0 |

### 5.4 实机截图证据（已复制入仓 `docs/plans/evidence/016/screenshots/`）

以下 **28 张**为最终双轨实机截图原件（含 `F-07d` 抽屉无遮挡实证图各 1 张；SHA-256、字节数与源路径逐张记录于 `docs/plans/evidence/016/unified-summary.json` `screenshots` 字段，报告以仓内相对链接引用，merge 清理 scratch 后仍可查看）：

| 用例 | profile | 实机截图（仓内链接） | SHA-256 | 画面内容核对 |
|---|---|---|---|---|
| F-02a | `vm` | [链接](../plans/evidence/016/screenshots/f02-cbz-webtoon-vm.png) | `096b28682d500954…` | CBZ 条漫连续色带页真实着色渲染与漫画工具栏 |
| F-02b | `vm` | [链接](../plans/evidence/016/screenshots/f02-cbr-bad-page-vm.png) | `e9516f20946ba134…` | CBR 坏页工具栏状态与红色“第 5 页图片损坏”提示 |
| F-02b | `vm` | [链接](../plans/evidence/016/screenshots/f02-cbr-reopen-vm.png) | `e9c6fdf05ecdc76f…` | CBR 冷重开后页数与书签目标 |
| F-02c | `vm` | [链接](../plans/evidence/016/screenshots/f02-bookmark-capability-vm.png) | `631a086b45bd03c4…` | CBZ 页书签与纯图像页能力界面 |
| F-03g | `vm` | [链接](../plans/evidence/016/screenshots/f03-big-mobi-surface-vm.png) | `b6981907ad2c38cf…` | 大 MOBI 正式装载器核验后的运行引擎表面 |
| F-04a | `vm` | [链接](../plans/evidence/016/screenshots/f04-fb2-image-surface-vm.png) | `479eaca1304f36b0…` | FB2 正文、内嵌插图与脚注链接真实渲染 |
| F-04d | `vm` | [链接](../plans/evidence/016/screenshots/f04-fbz-member-surface-vm.png) | `9073591fd3cb976e…` | FBZ 核验成员正文与 Foliate 表面 |
| F-04e | `vm` | [链接](../plans/evidence/016/screenshots/f04-html-sanitize-banner-vm.png) | `831b0a7d2234bd12…` | HTML 净化后标题正文与底部净化类别说明横幅 |
| F-06c | `vm` | [链接](../plans/evidence/016/screenshots/f06-pairing-dialog-vm.png) | `28ec2ea64e4da4f8…` | 有声书配对面板（音轨时长、映射、锚定与确认/取消/解除按钮） |
| F-07a | `vm` | [链接](../plans/evidence/016/screenshots/f07-rapid-switch-vm.png) | `e4add831c815cf51…` | 快速切换后的目标格式表面与格式徽标 |
| F-07c | `vm` | [链接](../plans/evidence/016/screenshots/f07-narrow-375-dark-vm.png) | `dd18d00950efe6aa…` | 375 窄宽与暗色主题表面 |
| F-07c | `vm` | [链接](../plans/evidence/016/screenshots/f07-narrow-480-pairing-vm.png) | `367ad18ba24b9efa…` | 480×900 窄宽与配对面板输入焦点 |
| F-07c | `vm` | [链接](../plans/evidence/016/screenshots/f07-wide-1200-light-vm.png) | `4774baa8aeeeef6c…` | 1200×800 明亮主题正文首屏 |
| F-07d | `vm` | [链接](../plans/evidence/016/screenshots/f07d-drawer-clean-1200x800-vm.png) | `421a1a4fcd87da95…` | 样式抽屉打开时配对入口位于左下（z-index:20），抽屉全局/本书域按钮完全无遮挡 |
| F-02a | `vue` | [链接](../plans/evidence/016/screenshots/f02-cbz-webtoon-vue.png) | `94b796fc4589b65a…` | CBZ 条漫连续色带页真实着色渲染与漫画工具栏 |
| F-02b | `vue` | [链接](../plans/evidence/016/screenshots/f02-cbr-bad-page-vue.png) | `4271298d56384d23…` | CBR 坏页工具栏状态与红色“第 5 页图片损坏”提示 |
| F-02b | `vue` | [链接](../plans/evidence/016/screenshots/f02-cbr-reopen-vue.png) | `ea5b06f5c90f1c96…` | CBR 冷重开后页数与书签目标 |
| F-02c | `vue` | [链接](../plans/evidence/016/screenshots/f02-bookmark-capability-vue.png) | `febca682d71d5011…` | CBZ 页书签与纯图像页能力界面 |
| F-03g | `vue` | [链接](../plans/evidence/016/screenshots/f03-big-mobi-surface-vue.png) | `0bf6c7b31fd80236…` | 大 MOBI 正式装载器核验后的运行引擎表面 |
| F-04a | `vue` | [链接](../plans/evidence/016/screenshots/f04-fb2-image-surface-vue.png) | `219f512a48d3f069…` | FB2 正文、内嵌插图与脚注链接真实渲染 |
| F-04d | `vue` | [链接](../plans/evidence/016/screenshots/f04-fbz-member-surface-vue.png) | `ba1dfde50cb391cf…` | FBZ 核验成员正文与 Foliate 表面 |
| F-04e | `vue` | [链接](../plans/evidence/016/screenshots/f04-html-sanitize-banner-vue.png) | `4dc6b815a0204c84…` | HTML 净化后标题正文与底部净化类别说明横幅 |
| F-06c | `vue` | [链接](../plans/evidence/016/screenshots/f06-pairing-dialog-vue.png) | `37d24563cc124202…` | 有声书配对面板（音轨时长、映射、锚定与确认/取消/解除按钮） |
| F-07a | `vue` | [链接](../plans/evidence/016/screenshots/f07-rapid-switch-vue.png) | `9d28d8e2f6cb3241…` | 快速切换后的目标格式表面与格式徽标 |
| F-07c | `vue` | [链接](../plans/evidence/016/screenshots/f07-narrow-375-dark-vue.png) | `07d19ab02f08e7e3…` | 375 窄宽与暗色主题表面 |
| F-07c | `vue` | [链接](../plans/evidence/016/screenshots/f07-narrow-480-pairing-vue.png) | `7c194ff536e77da0…` | 480×900 窄宽与配对面板输入焦点 |
| F-07c | `vue` | [链接](../plans/evidence/016/screenshots/f07-wide-1200-light-vue.png) | `34d0ee474d883cc4…` | 1200×800 明亮主题正文首屏 |
| F-07d | `vue` | [链接](../plans/evidence/016/screenshots/f07d-drawer-clean-1200x800-vue.png) | `9a426121243071b8…` | 样式抽屉打开时配对入口位于左下（z-index:20），抽屉全局/本书域按钮完全无遮挡 |

截图 SHA-256 完整值见 `unified-summary.json` 与各叶 `receipt.json` `details`。

## 6. 受影响旧格式与旧合同回归

所有旧回归均绑定 `b08` 预编译二进制与资产，测试过程零构建；运行前均检查机器 `cargo/rustc` 占用。review r1 已独立重跑并通过的项在表内标明；`verify_reading_preferences.py` 为 F-01 修复后最新亲跑结果。

| 回归组 | 命令/模式 | 结果 | 耗时与门禁 |
|---|---|---|---|
| AutoDown API | `READER_TEST_API=<b08 二进制> READER_BOOKS=D:/autostack/auto-reader/auto-reader-books pytest -q tests/product/test_autodown_reader.py` | **16/16 PASS**（exit 0；r1 reviewer 亦独立重跑通过） | 46.69s（包装外层 47.602s） |
| AutoDown 浏览器 | 同上 + `READER_TEST_WEB=<ui-d01>` `test_autodown_browser.py` | **6/6 PASS**（exit 0） | 37.38s（包装外层 37.841s） |
| 012 PDF `service` 组 | `run_pdf_group.py --profile service --inputs <b08 delivery>` 逐例 + `--collect` | **11/11 PASS**（`collect_rc=0`） | 单例 1.277～7.358s（均 ≤10s） |
| 012 PDF `vue` 组 | `run_pdf_group.py --profile vue` 逐例 + `--collect` | **7/7 PASS**（`collect_rc=0`） | 单例最大 6.352s（均 ≤10s） |
| 012 PDF `vm` 组 | `prepare_pdf_group_inputs.py --project <b08 快照>`（`AUTO_UI_ACE_VUE=1`）后用快照内 `run_pdf_group.py --profile vm` | **5/5 PASS**（`collect_rc=0`） | 组内计秒 5.03～9.948s（均 ≤10s，`run_pdf_group` 门 PASS）；外层包装器单例最大 10.019s（如实记录） |
| 009 导入线协议/票据 `verify_import_transport.py` | 新增 `--server-bin` 预编译直跑：`--server rust --engine-assets <b08 assets>` | **30/30 PASS**（exit 0，`passed=true`，`source_unchanged=true`；r1 reviewer 独立重跑 30/30） | 整脚本 30 例总墙钟约 9.74s（同一实例内顺序执行） |
| 003 EPUB `verify_epub.py`（非 `--auto`） | 每档独立全新 8080 预编译实例单次运行 | 各 **21 PASS / 1 FAIL**（差异为错误码集合未含新具名码 `zip_no_books`，见 §6.2；r1 reviewer 裁定非阻断可接受） | 每档 0.38～0.42s |
| 偏好 `verify_reading_preferences.py`（**F-01 修复后**） | `verify_reading_preferences.py --profile <vue\|vm> --inputs <修复后 b08 delivery>` 全新目录 | **`vue` 28/28 PASS（exit 0）**、**`vm` 28/28 PASS（exit 0）** | Popen 外层总墙钟：`vue` **77.934s**、`vm` **56.563s**（修复前为各 25/28） |

### 6.1 012 PDF `vm` 组准备根说明

旧 `prepare_pdf_desktop.py` 在 `cwd=--project` 下执行 `--prepare-av-routes`，`pac.at` 中 `dep notesfp` 为相对路径 `../auto-notes/src/front/components`，而 `reading_page` 的 `FpNoteEditor` 组件包又需经 `gen-vue` 物化。直接在未经 `gen-vue` 的实施工作树根 `D:/autostack/.wt/reader-016/auto-reader` 上运行旧准备脚本会因 `FpNoteEditor` 组件包缺席而失败（两次失败准备日志均保留）。未创建任何 junction/symlink；改为对已跑过 `gen-vue` 的同源 `b08` 快照执行准备（176.343s，`rc=0`），并用该快照内的 `run_pdf_group.py`（`ROOT` 与 `common` 资产/辅助脚本哈希与回执完全一致）跑 `vm` 组，结果 5/5 PASS、`collect` exit=0。首次外层 `run_pdf_group` 漏带 `ACE_NODE_DESKTOP_ROOT`/`ACE_NODE_DESKTOP_PREPARED_RUSTC` 导致 5 例 `PREP_MISSING`，补齐环境变量后在全新目录跑出上述 5/5 PASS；首次失败回执目录亦原样保留。

### 6.2 `verify_epub.py` 唯一差异项（已精确定性，review r1 裁定非阻断可接受）

- 旧脚本 E-05 对 `zipfx.zip`（仅含非图书成员 `a.txt`）的断言为成员判断：`check(rr.get('code') in codes, ...)`，其中可接受集合 `codes = {"decode_error", "epub_invalid", "unsupported"}`（`tests/epub/verify_epub.py:246-250`）。009 时代 `.zip` 被扩展名前置拒绝返回 `unsupported`；016 §5 冻结规则已将 `.zip` 纳入受支持书籍容器族，并对无书籍成员的压缩包返回内容级具名业务码。实测该请求真实响应为：
  `{"ok": false, "code": "zip_no_books", "message": "压缩包内没有可识别的书籍成员", "book_id": "", "existing_id": ""}`
  该包仍被明确拒绝、无书目写入（零新增 `book_id`），只是具名码由扩展名前置的 `unsupported` 变为内容级 `zip_no_books`，不在旧脚本的 3 码集合内。其余 21 项（E-01 导入/目录/正文/图片标记与媒体 URI、重开一致、E-02 进度锚保存读回、duplicate/force、E-05 缺 container 与空 spine 拒绝、E-04 超限拒绝等）全部 PASS。未修改旧脚本 oracle。按 r1 reviewer 非阻断建议，`zip_no_books` 具名码已同步写入 `docs/specs/reader/real-library.md` 与 `library-workspace.md` 的 SD-01 文本。

### 6.3 review r1 Finding F-01（配对入口遮挡抽屉 `全局默认`）根因、修复与红→绿闭合

**更正此前错误归因**：本报告 r1 版（`5d43f70`）曾把 `verify_reading_preferences.py` `P-02` 三项失败归因于「既有/基线脚本交互问题、不由 016 改动引起」。独立 review r1（`docs/reviews/reader-016-r1.md`，提交 `2504a78`，`reviewed_commit=5d43f707072a7c263f74b70cc1b707b41236e177`）用实机反例证伪了该结论，裁决 `needs_fix` 并开出阻断项 Finding F-01。此处撤回原错误归因，记录已证实的根因与闭合证据。

- **已证实根因（r1 实测几何与代码定位）**：016 在 `src/assets/engine-assets/format-adapter-016.js` 注入的 `pairBar` 原为 `position:absolute;right:10px;top:8px;z-index:56;` 并对所有格式 `host.appendChild(pairBar)`（EPUB 下含 `data-pair-open` 按钮）。015 样式抽屉在 `reading_page.at` 为 `z-30`（`z-index:30`）、右侧宽 320px，其 `全局默认` 按钮在 1200×800 下 rect 为 `x=1112,y=72,w=64,h=24`（中心 `(1144,84)`）。`pairBar`（rect `x=1106,y=64,w=84,h=29`）与 `全局默认` 横向重叠 100%、纵向覆盖约 19px（约 79% 面积），`z-index:56 > 30` 使其截获命中：`document.elementFromPoint(1144,84)` 命中 `有声书配对` 按钮；在该中心 `page.mouse.click(1144,84)`（无 force）实际打开了 `[data-pair-panel="1"]` 配对面板而不触发 `.PrefScope("global")`。后果链：点击后域仍是 `book`，步进器写入 `book.font_size=20` 而 `global.font_size` 仍为 `None`，导致 `P-02` 的 `scope-priority`、`panel-reset-fallback`、`legacy-mapping` 三项连锁失败（修复前 `vue`/`vm` 均 **25/28**）。480×900 下中心 `(424,177)` 同样被覆盖。
- **修复内容（提交 `73cd5ab4d25cec8c2f4f8fadcb0957fa62ce8e4a`）**：
  - `format-adapter-016.js`：`pairBar` 改为 `position:absolute;left:12px;bottom:64px;z-index:20;`（移到引擎表面左下工具区格式徽标上方，远离右上抽屉区；`z-index:20 < 30` 保证即使抽屉覆盖到该区域时抽屉也优先命中），并改为**仅 `fmt === 'epub'` 时 `host.appendChild(pairBar)`**（非 EPUB 不再挂空浮层；非 EPUB 的左下净化横幅与 `pairBar` 互斥不会同屏重叠）。`manifest.json` 内该 JS 的 SHA-256 与快照 `b08` 资产及 `delivery.json` 已同步更新（后端二进制未变）。
  - 新增永久回归叶 **`F-07d`**：在 `1200×800`、`480×900`、`375×800` 三视口下逐一断言 `全局默认` 与 `本书覆盖` 中心 `elementFromPoint` 自命中且与配对按钮矩形重叠面积 `overlapArea == 0`，并用**无 force 的 `page.mouse.click`** 点击两按钮中心，断言 `全局默认` 切为激活态（`bg-primary`）时配对面板不弹出、再点击 `本书覆盖` 切回本书域。实测红→绿：修复前逻辑（旧右上位置）下该几何/点击断言必然命中失败（r1 已在 1200×800 与 480×900 独立证实命中配对按钮并打开面板），修复后三视口全部通过，且 `F-07d` 最终外层墙钟 VM **6.9666s**、Vue **3.7455s**（≤10s）。
  - 旧偏好脚本红→绿复测：在同一 `b08` 预编译二进制与修复后资产上，亲跑 `verify_reading_preferences.py --inputs` 全新输出目录（`runs/repair1-prefs-vue`、`runs/repair1-prefs-vm`）：**`vue` 28/28 PASS、exit=0（77.934s）**，**`vm` 28/28 PASS、exit=0（56.563s）**，`P-01`～`P-05` 全部 28 条记录 `outcome=PASS`（运行所用 `delivery.json` sha 与本次正式统一批同为 `e638357b75877acd69a50ebdb50fc74ddbacb4e6f065c5bc4a38ace0da114b7c`；全部 28 条 case/outcome 与 summary sha256 已固化在 `docs/plans/evidence/016/unified-summary.json` `reading_preferences_after_fix`）。
  - 规范与非阻断项同步：SD-05（`readest-interface-parity.md`）入口位置描述更新为左下工具区并写明 `z-index:20` 低于抽屉 `z-30`、抽屉控件优先命中；SD-01（`real-library.md`、`library-workspace.md`）补写无书 `.zip` 具名拒绝码 `zip_no_books`；`docs/research/readest/ownership.md` 静态分类统一为受控词 `部分实现` 并按 6 桶列重新核算汇总行/合计行一致。
- **修复后仍保留的边界**：配对面板本体 `pairPanel`（`top:46px;right:8px;z-index:75`）仅在用户主动点击“有声书配对”后弹出，属于模态操作面板而非被动常驻浮层；本次 F-01 的被动遮挡路径（未打开配对框时遮挡抽屉）已彻底消除并由 `F-07d` 与偏好 28/28 双轨实证。

### 6.4 其余 §6 模板脚本的处置（不伪报 exit=0）

- `verify_import_transport.py` 原默认车道（`auto service`）会由测试脚本体内触发服务构建/编译，且硬编码 `ROOT.parent/{auto-lang,auto-ui,auto-web}` 兄弟目录（工作树父目录无此布局）。本次为其新增可选 `--server-bin` 预编译模式（原默认参数与车道代码原样保留，仅 `--server-bin` 显式传入时启用），零构建跑通全部 **30/30** 个 `REQUIRED` 用例，覆盖 `book_size_boundary`（30MiB ±1）、`cover_size_boundary`、begin 拒绝、大小不符、分块上传、pending/received/inflight 取消、断连、票据重用、未知 handle、坏票据、坏字节、过期、孤儿清理与封面全组边界。
- `verify_epub_product.py`（仅 `auto run -r vm`/`auto run --server=vm` 入口）与 `tests/spec/test_reader_import_budget.py`（体内 `auto run -r vm`）：与 015 报告 §5 相同，因体内隐式构建与 `auto run -r vm` 退役原生窗口面而不作为日常零构建测试入口执行；其 EPUB 导入/目录/正文/锚与导入预算合同由上述预构建 `F-01a/b/c`、`F-05a/b`（嵌入字体 EPUB、SVG 封面、旁白 EPUB、TXT/MD 兼容与冷升级、PDF 旧页锚、AutoDown 卡锚）、`F-03` 检索定位批注和 `verify_epub.py` 21 项承担，并在此如实登记入口差异。

## 7. 规范增量（SD-01～05）与图册/设计落点

| SD | 落点文件与锚点 | 核验要点 |
|---|---|---|
| SD-01 | `docs/specs/reader/real-library.md`、`library-workspace.md` 016 SD-01 段 | 内容识别与后缀规则、容器成员勾选、统一能力清单、成员字节去重、失败回滚、24 MiB/30 MiB 预算与无书 `.zip` 具名码 `zip_no_books` |
| SD-02 | 新建 `docs/specs/reader/document-formats.md`，并更新 `epub-engine-reading.md` | 单 `book_id` 与受管原件/投影分离、sidecar 自包含边界、分派与 MIME、漫画/FBZ/网页表面与资源接口、新 `fmt_text` 定位；F-01 修复后 EPUB 排版作用域兼容已恢复并由 28/28 实证 |
| SD-03 | `docs/specs/reader/reading-annotations.md`（锚点 `reader-016-sd-03`） | `fmt_text`/`page_image`/`audio_point` 字段、词法门、恢复环与 `parser_version` 失效、纯图像页写侧能力闸、JSON 回导来源核验 |
| SD-04 | 新建 `docs/specs/reader/audiobook-pairing.md` | MP3/M4A/M4B 元数据与章节、`draft_id` 隔离、顺序偏移映射与未配集合、Range 试听/播放、确认原子替换、解除/缺轨策略与 017 消费字段 |
| SD-05 | `docs/specs/reader/readest-interface-parity.md`（`READER-016 SD-05`） | 书架/ZIP 勾选/漫画工具栏/配对入口（左下 `left:12px;bottom:64px`、`z-index:20`、仅 EPUB 挂载）的能力驱动呈现、双端实机证据指针与未支持动作不伪入口 |

- 另更新 `docs/design/10-readest-delivery.md`（016 交付与共享接口状态）、`docs/research/readest/ownership.md`（016 的 13 行分母保留，静态分类统一为受控词 `部分实现` 并标注 ABS/TTS/017 边界，汇总表 6 桶与行数、合计行重算一致）。`docs/roadmap-v0.6.md` 的 016 行状态与 `ownership.md` 内计划链接在 merge 阶段随归档统一改为 `plans/archived/...`。
- 图 24：`docs/design/reader-ui/24-format-states.png`（1536×1024，已读图核对清晰美观；因运行时无内置 imagegen，按 015 图 23 先例用 HTML/CSS + Playwright 原型渲染并在图册 README 如实标注非 AI 生图），已登记 `plan-prompts.json`、`index.html`（`planned` 第 5 项）与图册 `README.md`。

## 8. 与 015/017/019/020 和 Notes 的交接及已知边界

- 与 015 阅读壳：非 PDF 新格式通过扩展后的 `/api/reader/epub/open` 同源会话与 URL `fmt` 参数装载 `native-host.html` + `engine-adapter.js`；015 窗格/进度/统计服务未改结构。`reading_page.at` 仅加 2 行 `.is_epub` 分支标志让新格式复用文档表面分支。F-01 修复后 016 被动浮层不再遮挡 015 样式抽屉作用域按钮。
- 与 017 音轨/旁白：017 读取 `GET /api/reader/audiobook?book_id=` 的 `tracks`（含 `track_sha256/duration_ms/chapters/missing/path_or_resource`）、`mappings`（`book_chapter/resource_id/track_index/audio_chapter_index/start_ms/end_ms`）与 `narration`（EPUB 内嵌旁白 SMIL 段，含 `text_href`/`text_id` 与 `start_ms/end_ms`）；字节流走 `/api/reader/audio/stream`（不接受客户端任意路径）。播放控制、进度跟随、TTS、锁屏/外部播放与 ABS 网络音频均不在 016 范围，归 017。
- 与 019/020：OPDS/在线书源、播客在线流、跨设备同步与传输队列不在本地 016 样本内；网络源（PSE/在线播客）归 019/020 另验，本计划不以其底层接口存在冒充通过。
- 与 Notes 共享来源：新格式本地批注与 JSON 导入导出已全闭环并在 `import-annotations` 校验原件/来源不符拒写；在 Notes 未协商开放新定位类型的共享来源授权前，新格式共享捕获保持本地优先边界（不伪称已同步）。`export-v2` 的 `shared_notes_status` 显式返回状态字段。
- 平台范围：实测为 Windows 桌面 Chromium（vue 轨）与 WebView2 AV（vm 轨）；Linux、移动端、实体电纸书刷新硬件与全局硬件按键未覆盖（归 021 范围）。
- 证据留存：全部 28 张正式实机截图、逐叶耗时/哈希汇总、修复后偏好 28/28 记录与样本 sha 已固化在 `docs/plans/evidence/016/` 与本报告；按仓库留存政策（`plan-artifacts` merge 即全删，仅具名持有例外），`D:/autostack/plan-artifacts/reader-016/` 下的构建快照与运行 scratch 在 T-09 经保护检查后清理并在 Plan §9 登记实际结果。

## 9. 合并与交付收尾记录

- 合并门身份：Plan `plan_revision: 1`、r2 终审 `pass`（`review_scope: final`），`reviewed_commit`（rebase 前原 SHA）`9ff18b7fb2986ab5516a59a8465e175b39876594`，其 rebase 后等价对应提交 `5fb222e4bb83712bf630e311eb43f0675c1a2ff8`；终审 Review 文档 [docs/reviews/reader-016-r2.md](../reviews/reader-016-r2.md)（纯文档提交 `b7f7b1566c58dc4ed96bbb66ad7949d14f482960`，另有首轮 [docs/reviews/reader-016-r1.md](../reviews/reader-016-r1.md) `needs_fix` 历史原样保留）。正式 Review/报告/截图证据随被审分支一并落地，截图 28 张与 `unified-summary.json` 均在 `docs/plans/evidence/016/`。
- 检查点 `prepared` 与 `landed`：rebase 前 `wt-guard.ps1` clean，rebase 到 `main`（`aaf3703`）后 `git range-diff` 全部 `=` 等价（无补丁差异），`git merge --ff-only codex/reader-016-dev` 快进落地 `delivery_commit` = **`a7ee91142e5fcaa38724e66225b79b2a509f3ad0`**（落地时 `main` 上核验，Plan 归档提交在本节后续单列）。rebase 前后代码/测试/规范树与被审提交逐字一致（`git diff reviewed landed -- src tests docs/specs pac.at` 为 0），故既有 r9 双轨统一测试与 reviewer r2 实测证据按测试纪律有效复用，无需重跑。
- 合并落地后主干核验：在 `main` 上运行 `python -B tests/product/verify_document_formats.py --self-test` → **8/8 PASS**（外层 0.305s，exit 0），且用户未提交 WIP（含 `docs/design/00-intro.md`、`docs/roadmap-v0.6.md` 第 12～13 行）与未跟踪文件集合前后完全一致。
- 检查点 `canonical_verified`：`src`/`tests` 与 7 份 canonical `SD-*` spec 在落地 `main` 上的 SHA-256 全部实测记录并核对；`format-adapter-016.js` SHA-256 `81d30f9036076f5e7f3b817ec631a15fe262c0637f1dc2562d0a4d90c3f57cd0`、`manifest.json` SHA-256 `47f3762438cc7d28c371a935bcbba5b08ee1b86f99b9be1e592afcc8696f8ad3`、`verify_document_formats.py` SHA-256 `bfcbefc1527573e7f9e10f427086d328d7f3094e5ab347efaa7f5746ad1ec8a7`（与 `script_sha256` 完全一致）；SD-01～05 正文「状态：current-state」与实现一致，无遗留 `specs.json`。
- 检查点 `archived`：Plan 已 `git mv` 至 `docs/plans/archived/016-document-formats.md`，frontmatter 含 `status: archived`、`delivered: true`、`delivery_commit: a7ee91142e5fcaa38724e66225b79b2a509f3ad0`、`current_step: 10`；`docs/roadmap-v0.6.md`、`docs/README.md`、`docs/design/10-readest-delivery.md`、`docs/design/reader-ui/README.md` 与 `index.html`（016 `done=true`）、`ownership.md` 与两份新 spec 计划链接全部指向 `plans/archived/`，相对链接逐一解析存在。
- 检查点 `cleaned`（T-09，commit 见本报告归档分支最新提交）：分支 `codex/reader-016-dev` 顶端 `a7ee91142e5fcaa38724e66225b79b2a509f3ad0` 已核实全部祖先落在 `main`；工作树移除前 fresh `wt-guard.ps1` clean（无 reparse point）且 `git status` 干净，经 `git worktree remove`（非 force）移除；分支经 `git branch -d codex/reader-016-dev` 删除；空组目录 `D:/autostack/.wt/reader-016` 已删除。自有 scratch `D:/autostack/plan-artifacts/reader-016/` 原 **267604 个文件 / 10705538147 B** 全部删除（`active_scope_removed=true`，剩余 0）；他方 `plan-artifacts/plan-016`、共享 `plan-012` 缓存/二进制与其他 agent 进程原样未动。主检出他人未提交 WIP（`docs/roadmap-v0.6.md` 用户新增行与 `docs/design/00-intro.md`）仍未暂存保留。具名证据留存：`.retention/receipts/reader-016-evidence.zip`（SHA-256 `0dff32bb4ebf2e2dbf96299c716ca557473b5ad10424f35172a2c513450926a4`，279 文件，未压缩 571527 B / zip 266252 B；含 r9 全部 54 份回执与汇总快照、b08 `delivery.json`、外层占用门等待记录、偏好 28/28 摘要与复跑脚本），已登记 `policy.json` `merge_closeouts` 与 `receipts/reader-016-scope-cleanup.json`，具名释放条件为 READER-021 终验复核或 owner 确认释放。归档 Plan `status: archived`、`delivered: true`、`delivery_commit: a7ee91142e5fcaa38724e66225b79b2a509f3ad0`，T-00～T-09 **10/10 `[x]`**，`current_step: 10`；`index.html` 内联脚本 `node --check` exit 0。

### 9.1 rebase old→new 提交映射（`range-diff` 全部 `=`）

| rebase 前提交 | rebase 后提交（含 `delivery_commit`） |
|---|---|
| `14da4e92425dceee04fce55db611fd95544f10dc` | `87ee459c6fc4d04abbca7d93e0276d48c9af2c40` |
| `9b619086232ef1e87298d1cd48e55c2c8a52fbb6` | `e5bde4c69c4a453d454574bf76a36614e8e500ca` |
| `e736babcbba09f05e58c784f0328f98762800bbb` | `8b61770edccf4027ac5e700b145985f896599cb9` |
| `8973a0787f849c157ed29c15042a46196c25dc4f` | `e1c34871cf07a7bc40541271de3c58900af29bbf` |
| `4057ffd63df205706159734a92a0929b9ba96671` | `7ddfad96c7c70cb14b3c6c04e04ea6f0c86d2421` |
| `5d43f707072a7c263f74b70cc1b707b41236e177` | `20ccac74c48a1b23b44d83a51e9bd778b3755362` |
| `2504a78a93a25940b808e71f8b93c694498bcb16` | `27c19de7e4e31b4d74764c3a4ee47f05cde65ad1` |
| `73cd5ab4d25cec8c2f4f8fadcb0957fa62ce8e4a` | `f1f3baa5fef4f5bebaccf56088a0451d3b2fd207` |
| `9ff18b7fb2986ab5516a59a8465e175b39876594` | `5fb222e4bb83712bf630e311eb43f0675c1a2ff8` |
| `b7f7b1566c58dc4ed96bbb66ad7949d14f482960` | `a7ee91142e5fcaa38724e66225b79b2a509f3ad0` |
