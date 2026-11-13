# FileDialog UI 同步验证（2026-11-13）

本记录是本次同步的实施内检，非 READER-009 独立终审或整个009交付声明。

## 来源与使用位置

- AutoUI 提交：`3219e7bcc6fe10029cfb4a14d92db21f5d9de869`（master）。
- Reader 实施基线：`f6ab049ab65e16de0f84a900a84a38400ee3e05f`，分支`codex/reader-009-dev`；主检出的main尚未包含该选择器接入，未把009整支合入main。
- `vendor/file-dialog/{file_dialog.at,package.at,pac.at}`与上述UI提交逐字节一致；未增加Reader专属选择算法。
- 新组件由现有书架“导入书籍”（multipleFiles）及详情“替换封面”（singleFile）消费，无业务代码变更。
- UI工具SHA256：`ac2405b5489a4c714549d3949422c391974e9d5dd597da576987ca3910f26b97`。组件依赖新版宿主的弹层样式、sizeLabel和方形复选框显示，运行时不能只升级.at副本。
- source-discovery roots：UI=上述提交；lang=`598fa1847878661e5636cbbd34769859a66d8017`；web=`8b1742a0f84c24173768265cb999a648039d1e2b`；down=`58ea33f699efa5cb1194473a2d45dcec51006842`；man源=`54fe4070bdbd06015ea4521074479ae2e2f8b14f`。
- 实测CLI SHA256：`e762cec894a52f94ebb16da3499b7889ed8861ff8df4633418c31034d1022385`；工具二进制与源发现版本分账。

## 功能验证：8/8 PASS

运行Reader原有`tests/product/picker_session.py`，指定新UI工具和上述五仓roots，使用全新隔离书库。只读截图观察包装器在正常确认前保存真实弹层，选择、导入、API及字节断言仍由原门执行，没有直接注入路径结果、预导入书籍或改验收阈值。

```powershell
# 五仓 AUTO_*_ROOT 按上述来源显式设置；在本Reader实施树中执行
python tests/product/picker_session.py --auto-bin D:/autostack/auto-man/target/debug/auto.exe --ui-tool D:/autostack/auto-ui/target/debug/auto-ui-tool.exe --out-dir <新的隔离输出目录>
```

| 原有叶子 | 结果与独立证据 |
|---|---|
| picker-mixed-batch | PASS；TXT/MD/EPUB受管字节与源一致，坏EPUB无假书，库精确3本，逐项结果可见 |
| small-batch-budget | PASS；端到端7.27秒，选择约6.64秒；原预算240秒保持 |
| picker-duplicate-bad | PASS；重复书身份不变，仅新增1本，坏文件不入库，总数4本 |
| picker-cancel | PASS；取消并立即重开取消，catalog、原件及受管字节保持 |
| picker-png | PASS；HTTP与受管PNG字节身份一致，实际解码截图颜色比例门通过 |
| picker-jpg | PASS；JPEG相同独立字节/解码断言通过 |
| picker-webp | PASS；WebP相同独立字节/解码断言通过 |
| picker-cancel-w03 | PASS；原封面及catalog不变，具名取消 |

原始结果：`D:/autostack/tmp/file-dialog-reader-sync/acceptance/results.json`，SHA256 `c9c10f0c901c81e80a2e3a64b7bcf04eeb716060f58b0ca477237fed57c04039`；同目录`ui-sync-manifest.json`记录精确roots与工具hash，`mcp-trace.json`记录实际输入动作。可持久复查的摘要为本目录`receipt.json`。

## 真实界面与未闭合观察

![Reader书籍多选](books-picker.png)
![Reader封面单选](cover-picker.png)

四点布局已进入Reader真实原生产品窗口：图标导航、独立复选框列、过滤与类型同行、单页隐藏翻页区；确认结果正常进入原有业务。

**视觉验收尚有缺口：**本机实窗截图中部分标签/文件名出现缺绘，例如“名称/大小/显示隐藏文件”或部分文件名字符。额外隔离会话中等待两秒并通过Tab重绘后仍可观察到，MCP树保留完整文本和选中状态，文件身份与业务结果正确。根因尚未定位，不将功能8/8等同于文字渲染完全通过；本次没有更改字体/图形缓存等更广运行时算法。

额外复核材料：`D:/autostack/tmp/file-dialog-reader-sync/visual/{initial,settled,repaint}.png`及其`mcp-trace.json`。这里记录可见缺口，不把它归为系统对话框焦点问题或未经证实的环境原因。

本次没有运行Reader009其他矩阵、浏览器和Linux产品门，没有修改用户书库或结束其他会话。原门按其既有方式清理自有测试进程，不将这项清理记为NVM-05正常退出证据。
