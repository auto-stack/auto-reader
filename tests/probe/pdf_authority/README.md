# READER-012 T-00 原件与页内范围探针

命令行核验器只读。HTTP 与浏览器用例仅在自建临时书库和 Notes 数据目录内写入。只使用本目录的两份自制 PDF。示例从实施工作树根运行，构建和测试分开。测试使用同一次构建记录的 SHA-256。

```powershell
$env:CARGO_TARGET_DIR = "D:/autostack/plan-artifacts/plan-012/rust-api-next/pdf-t00-rust-authority/target"
cargo build --locked --offline --manifest-path tests/probe/pdf_authority/Cargo.toml -j 2
if ($LASTEXITCODE -ne 0) { throw "build failed" }
$binary = "$env:CARGO_TARGET_DIR/debug/reader-pdf-authority-probe.exe"
$hash = (Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash
python -B tests/probe/pdf_authority/verify.py $binary $hash
```

调用方提供受信的样本路径、书 ID 和预期原件哈希。探针从标准输入接收 JSON。resolve 只接受文本范围与来源，重新读取同一份字节并核 SHA-256、物理页、旋转角、逐字内容、前后各最多 12 个字符和出现序，从原件返回首末字形的基线起点。verify 对收到的完整定位重新提取并核对坐标。坐标采用旋转后左上原点、宽高各一百万份。页索引从零开始，出现序从一开始，范围为按绘制顺序拼接的 UTF-8 字节半开区间。展示页标签单独由引擎解析。

- text.pdf 为 MuPDF 生成的两页 420 × 540 pt 文档，第二页顺时针转 90°，页标签分别为 Sample-5 和 Sample-6。两页均有两处同文。MuPDF rawdict 对照的未旋转首末字形横坐标为 42 和 283.893，纵坐标为 118 或 153。scan.pdf 为自制单页图像，不含文字。
- 验证范围限于本样本的单页单字形映射。绘制序与阅读序不同、多字符字形、不可见字形、裁剪、混合方向、多栏、跨页或 PDF.js 插入空白等情形不能由这组结果外推。首末基线点也不能代替完整高亮矩形。文件、页、尺寸和文本预算只用于探针，不构成产品限额或解码资源隔离。
- 入口共用 [engine.rs](../../../src/back/reader_pdf/engine.rs)。Reader 的 pac.at 通过 rust_sidecar 声明该模块和精确依赖，[mod.at](../../../src/back/reader_pdf/mod.at) 提供本地导入声明。生成后要核对模块字节、依赖版本和 Cargo.lock，不能仅凭旧生成目录存在复用二进制。

## 接入 Reader 的有界验证

只在自建隔离目录设置 `AUTO_READER_PDF_PROBE=1`，只使用随附受信夹具。应用默认关闭 PDF 导入，不用这个开关处理外部 PDF。T-00 上限为 1 MiB、5 页、每边 4096 pt、页文本 64 KiB。跨页、非单字形映射、非填充文字和无法精确对应的文本层不在本次证明内。未做恶意输入隔离、解码总预算或正式产品限额裁定。

1. 在独立目录复制当前 pac.at、src/back（含 reader_pdf 子目录），从头执行 AutoWeb 的 `generate_api(project, "rust")`。检查生成的 back 成员 src/reader_pdf.rs 与源文件完全相同，依赖为 hayro-interpret 0.7.0、kurbo 0.13.1、sha2 0.10.9。版本与首轮受检生成器身份见主检出 012 §9。
2. 单独离线构建生成工作区，在准备阶段记录 Reader 后端 SHA-256。Notes 使用 OS-067 绑定服务，浏览器用 Playwright 的 Chromium headless shell。下面的变量均指向准备好的本地文件，测试不会编译或下载依赖。

```powershell
python -B tests/probe/pdf_authority/service.py $reader $readerSha256
python -B tests/probe/pdf_authority/surface.py $reader $readerSha256 $notes $chrome
```

`service.py` 走真实 HTTP 导入和会话。文本与扫描件核对受管副本，旧文档路径及错会话均应拒绝。按第 2 处重复句的已知偏移和独立几何结果验算，变异版本、页号、书、哈希、原文、出现序和坐标。停启后更换临时受管副本应失效，恢复后可验证。关闭旧会话只撤销本会话读权限。

`surface.py` 直接打开服务返回的 PDF 宿主页。鼠标选择第二处原文，点保存后向独立 Notes 服务查证，再经服务 API 修改、停启两服务、新会话缩放至 150% 并从笔记回访。另核扫描页像素和无文本态。两条用例各自计入清理，超过 10 秒即失败。此用例不覆盖完整 Vue 书架、桌面窗口或 Notes 主 UI。
