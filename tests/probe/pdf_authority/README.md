# READER-012 T-00 原件与页内范围探针

这是只读的本地可行性验证。只使用本目录的两份自制 PDF。示例从实施工作树根运行，构建和测试分开。测试使用同一次构建记录的 SHA-256。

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
- 不注册 HTTP 端点，不把文件名交给客户端，不写书库或标注。正式接线还要由 Reader 绑定受管原件、会话与授权，受检生成服务需能可靠分发解析依赖并返回定位数据。未经认证的 PDF 不应直接传给本探针。
