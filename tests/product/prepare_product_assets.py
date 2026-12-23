#!/usr/bin/env python3
"""prepare_product_assets.py — READER-007 T-03 产品固定资产打包（T-01 §1 冻结）。

用途：从只读 readest foliate-js 检出和仓内固定的宿主、适配器及 PDF 资产重建「应用自有受管资产」到仓库内固定目录
    src/assets/engine-assets/（git 跟踪、随 app 分发），产出 manifest 记录 hash。
    app 运行时只依赖该目录，不依赖 D:/autostack/readest 检出、PROBE_ASSETS_DIR
    或 tests/probe 目录（AC-02「断网和移走probe资产路径后重开仍用」）。

用法：python tests/product/prepare_product_assets.py
        [--readest D:/autostack/readest]
        [--out-dir src/assets/engine-assets]   # 缺省仓库内固定目录

产物（每次运行确定性重写，hash 可重算）：
  foliate-*.js / foliate-vendor-*.js   引擎扁平化 flat 重写（vendor 引用一致化）
  engine-adapter.js                    产品 adapter（消费 /api/reader/*）
  native-host.html                     原生表面装载页（WebView2 doc-surface）
  foliate-pdf.js / pdfjs/ / polyfill   本仓离线发行件（含许可，复制前逐项核验）
  manifest.json                        每文件 sha256 + engine revision + 内容指纹
"""
import argparse
import hashlib
import json
from pathlib import Path

ENGINE_REVISION = "foliate-js@3d7941954a98b136316a795e8200d60c9643b141"

# Reader owns the shell, adapter and PDF fork. Rebuilding upstream Foliate
# must not roll these back to the historical READER-007 test fixtures.
PRODUCT = Path(__file__).resolve().parents[2] / "src/assets/engine-assets"
PDF_PIN = "6cf62b6099da025e6e9abc3828d6469e3bcb69671f1c90edd21c815d9980cde6"


def pinned_assets():
    manifest = json.loads((PRODUCT / "manifest.json").read_bytes())
    pins = {name: digest for name, digest in manifest["files"].items()
            if name.startswith("pdfjs/") or name in (
                "foliate-pdf.js", "adoptedStyleSheets.js", "LICENSE-construct-style-sheets-polyfill.md")}
    # Check the complete set, including licenses. A missing file must not
    # disappear from the new manifest just because it is absent on disk.
    if hashlib.sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest() != PDF_PIN:
        raise SystemExit("PDF asset manifest differs from the pinned distribution")
    for name, digest in pins.items():
        source = PRODUCT / name
        if not source.is_file() or sha256_file(source) != digest:
            raise SystemExit("missing or changed PDF asset: " + name)
    return pins, manifest["pdfjs"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


def flat_rewrite(src_text):
    """与探针 prepare_engine_assets.py 相同的扁平化重写（T-02 固化）。"""
    text = src_text.replace("'./", "'./foliate-")
    text = text.replace("'./foliate-vendor/", "'./foliate-vendor-")
    return text.replace("import 'construct-style-sheets-polyfill'", "import './adoptedStyleSheets.js'")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--readest", default="D:/autostack/readest")
    ap.add_argument("--out-dir", default="src/assets/engine-assets")
    ap.add_argument("--adapter", default="",
                    help="产品 adapter 源（缺省使用仓内正式 engine-adapter.js）")
    args = ap.parse_args()

    src = Path(args.readest) / "packages/foliate-js"
    if not (src / "view.js").is_file() or not (src / "vendor/zip.js").is_file():
        raise SystemExit(f"readest foliate-js missing: {src}")

    pins, pdfjs = pinned_assets()
    # Read all inputs before overwriting anything, including in-place runs.
    files = {name: (PRODUCT / name).read_bytes() for name in pins}
    for name in ("native-host.html", "pdf-host.html", "pdf-host.js", "pdf-host.css", "reader-landscape.png",
                 "reader-pine.png", "reader-river.png", "reader-plum.png", "format-adapter-016.js", "assist-engine-017.js"):
        files[name] = (PRODUCT / name).read_bytes()
    vendor_prov_path = PRODUCT / "vendor-015.json"
    if vendor_prov_path.is_file():
        vprov = json.loads(vendor_prov_path.read_text("utf-8"))
        for name, digest in vprov["files"].items():
            src_f = PRODUCT / name
            if not src_f.is_file() or sha256_file(src_f) != digest:
                raise SystemExit("missing or changed 015 vendor asset: " + name)
            files[name] = src_f.read_bytes()
        files["vendor-015.json"] = vendor_prov_path.read_bytes()
        for authored in ("reader-transform.js", "reader-rich.js", "reader-focus.js", "dual-host.html"):
            ap = PRODUCT / authored
            if ap.is_file():
                files[authored] = ap.read_bytes()
    adapter = Path(args.adapter) if args.adapter else PRODUCT / "engine-adapter.js"
    files["engine-adapter.js"] = adapter.read_bytes()
    for source in src.glob("*.js"):
        if source.name != "pdf.js":
            files["foliate-" + source.name] = flat_rewrite(source.read_text("utf-8")).encode()
    for source in (src / "vendor").glob("*.js"):
        files["foliate-vendor-" + source.name] = source.read_text("utf-8").encode()

    out = Path(args.out_dir)
    fingerprints = {}
    for name, data in sorted(files.items()):
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.read_bytes() != data:
            target.write_bytes(data)
        fingerprints[name] = sha256_file(target)
    manifest = {
        "schema_version": 1,
        "engine_revision": ENGINE_REVISION,
        "scope": "reader-007-product-assets",
        "files": fingerprints,
        "pdfjs": pdfjs,
    }
    if "vendor-015.json" in fingerprints:
        vprov = json.loads((out / "vendor-015.json").read_bytes())
        manifest["vendor_015"] = {"provenance": "vendor-015.json", "files_count": len(vprov["files"]) + 1}
    result = json.dumps(manifest, ensure_ascii=False, indent=2)
    (out / "manifest.json").write_text(result + "\n", encoding="utf-8", newline="\n")
    print(result)


if __name__ == "__main__":
    main()
