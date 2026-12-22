#!/usr/bin/env python3
"""READER-015 deterministic sample generator (pre-test stage only).

Every archive/PDF/font is written without wall-clock fields so two runs
produce byte-identical files (verified by SHA-256 in fixtures.json).
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import zlib
import zipfile

import fitz
from fontTools.ttLib import TTFont, TTCollection

QUOTE_REPEAT = "温故而知新可以为师矣"
QUOTE_SHARED = "人不知而不愠"
PDF_Q1 = "Repeated bridge quote"
PDF_Q2 = "Rotated cross segment"
PDF_L0 = [
    "Alpha page start and context one.",
    "Repeated bridge quote first place.",
    "Middle filler line between two spots.",
    "Repeated bridge quote second place.",
    "Alpha page end.",
]
PDF_L1 = ["Beta rotated page start.", "Rotated cross segment here.", "Beta page end."]
PDF_L2 = ["Gamma third page unique body.", "Gamma end."]
PDF_L3 = ["Delta fourth page unique body.", "Delta end."]


FIXED_ID = b"0123456789abcdef0123456789abcdef"


def canonical_pdf_bytes(doc, deflate=True, garbage=4):
    # MuPDF randomizes the second trailer /ID value per save; replace both
    # fixed-width 32-byte hex slots in place (offsets and length unchanged).
    raw = bytearray(doc.tobytes(deflate=deflate, garbage=garbage))
    m = re.search(rb"/ID\s*\[\s*<[0-9A-Fa-f]{32}>\s*<[0-9A-Fa-f]{32}>\s*\]", bytes(raw))
    if m is None:
        raise RuntimeError("PDF trailer ID not found")
    replacement = b"/ID[<" + FIXED_ID + b"><" + FIXED_ID + b">]"
    raw[m.start():m.end()] = replacement
    return bytes(raw)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def png_solid(width, height, rgb):
    raw = b"".join(b"\x00" + bytes(rgb) * width for _ in range(height))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def xhtml_doc(title, inner, rtl=False):
    d = ' dir="rtl"' if rtl else ""
    return f'''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"{d}>
<head><meta charset="utf-8"/><title>{title}</title><link rel="stylesheet" type="text/css" href="style.css"/></head>
<body{d}><section{d}>{inner}</section></body></html>'''.encode("utf-8")


def make_epub(path, title, creator, chapters, nav_items, extra_opf="", extra_head="", page_prog=""):
    # chapters: list of (filename, title, bytes)
    pp = f' page-progression-direction="{page_prog}"' if page_prog else ""
    manifest = [
        '<item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="pic" href="images/pic.png" media-type="image/png"/>',
    ]
    spine = []
    for i, (fn, _, _) in enumerate(chapters):
        manifest.append(f'<item id="ch{i + 1}" href="{fn}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="ch{i + 1}"/>')
    opf = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="BookId">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="BookId">urn:reader015:{title}</dc:identifier><dc:title>{title}</dc:title>
<dc:language>zh-CN</dc:language><dc:creator>{creator}</dc:creator>
<meta property="dcterms:modified">2024-01-01T00:00:00Z</meta>
</metadata>
<manifest>{''.join(manifest)}</manifest>
<spine toc="ncx"{pp}>{''.join(spine)}</spine>
{extra_opf}</package>'''.encode("utf-8")
    nav_lis = "".join(
        f'<li><a href="{href}">{label}</a>{sub}</li>' if not href.startswith("#leaf") else ""
        for href, label, sub in nav_items
    )
    nav = xhtml_doc("目录", f'<nav epub:type="toc" id="toc"><h1>目录</h1><ol>{nav_lis}</ol></nav>')
    ncx_points = []
    for i, (fn, t, _) in enumerate(chapters):
        ncx_points.append(f'<navPoint id="np{i + 1}" playOrder="{i + 1}"><navLabel><text>{t}</text></navLabel><content src="{fn}"/></navPoint>')
    ncx = f'''<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="urn:reader015:{title}"/></head>
<docTitle><text>{title}</text></docTitle><navMap>{''.join(ncx_points)}</navMap></ncx>'''.encode("utf-8")
    css = b"body { line-height: 1.6; } .warichu { font-size: 0.8em; } pre { font-family: monospace; } table { border-collapse: collapse; } td, th { border: 1px solid #888; padding: 4px; }\n"

    def zinfo(name):
        zi = zipfile.ZipInfo(name, date_time=(2024, 1, 1, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_STORED if name == "mimetype" else zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        return zi

    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zinfo("mimetype"), b"application/epub+zip")
        z.writestr(zinfo("META-INF/container.xml"), b'<?xml version="1.0" encoding="utf-8"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr(zinfo("OEBPS/content.opf"), opf.replace(b"</package>", extra_head.encode("utf-8") + b"</package>") if extra_head else opf)
        z.writestr(zinfo("OEBPS/nav.xhtml"), nav)
        z.writestr(zinfo("OEBPS/toc.ncx"), ncx)
        z.writestr(zinfo("OEBPS/style.css"), css)
        z.writestr(zinfo("OEBPS/images/pic.png"), png_solid(32, 20, (20, 90, 160)))
        for fn, _, data in chapters:
            z.writestr(zinfo("OEBPS/" + fn), data)


def rich_ch1():
    wide_cells = "".join(f"<th>列{j}</th>" for j in range(1, 13))
    wide_rows = "".join("<tr>" + "".join(f"<td>r{i}c{j}</td>" for j in range(1, 13)) + "</tr>" for i in range(1, 5))
    inner = f'''
<h1 id="c1">第一章 山居与论语</h1>
<p>子曰：学而时习之，不亦说乎？有朋自远方来，不亦乐乎？</p>
<p>前段引文：{QUOTE_REPEAT}，此处为第一次出现。</p>
<p>旁注示例 <ruby>温<rt>wēn</rt></ruby> 与割注 <span class="warichu">割注原文留旁</span> 同章显示。</p>
<p>汉字变体测试：皇后在后门理发，头发随之变。简体转为繁体时后位不同。</p>
<p>后段引文：{QUOTE_REPEAT}，此处为第二次出现，专供冷开回访。</p>
<h2 id="s1">第一节 长表与代码</h2>
<table id="wide-table"><thead><tr>{wide_cells}</tr></thead><tbody>{wide_rows}</tbody></table>
<pre id="code-block"><code class="language-python">def add_one(x):
    return x + 1
result = add_one(41)</code></pre>
<h3 id="s1a">第一小节 公式与脚注</h3>
<p>原生公式：<math id="native-math" xmlns="http://www.w3.org/1998/Math/MathML"><mfrac><mi>a</mi><mi>b</mi></mfrac></math></p>
<p>受限公式：<span class="tex-math" data-tex="a^2 + b^2 = c^2">a^2 + b^2 = c^2</span></p>
<p>错误公式：<span class="tex-math" data-tex="\\frac{{1}}{{">\\frac{{1}}{{</span></p>
<p>脚注引用<a id="fnref1" href="#fn1" epub:type="noteref">[1]</a>，指向本章末注。</p>
<aside id="fn1" epub:type="footnote"><p>脚注正文：山居笔记引注一。</p></aside>
<p><img src="images/pic.png" alt="蓝方块插图" width="32" height="20"/></p>
<p>章末收束句：山静似太古，日长如小年。</p>
'''
    return xhtml_doc("第一章 山居与论语", inner)


def make_mixed_pdf(out):
    mx = fitz.open()
    x0 = mx.new_page(width=420, height=540)
    x0.insert_text((40, 80), "Mixed alpha page start with unique text.", fontsize=11)
    x1 = mx.new_page(width=420, height=540)
    tmp = fitz.open()
    tp = tmp.new_page(width=420, height=540)
    tp.insert_text((40, 80), "Pure raster middle scan page.", fontsize=11)
    pix = tp.get_pixmap(dpi=96, colorspace=fitz.csGRAY)
    jpg = pix.tobytes("jpeg", jpg_quality=85)
    x1.insert_image(x1.rect, stream=jpg)
    tmp.close()
    x2 = mx.new_page(width=420, height=540)
    x2.insert_text((40, 80), "Mixed omega page end with unique text.", fontsize=11)
    mx.set_metadata({"creationDate": "D:20240101000000Z", "modDate": "D:20240101000000Z"})
    path = out / "mixed-text-scan-3p.pdf"
    path.write_bytes(canonical_pdf_bytes(mx, deflate=False))
    with fitz.open(path) as chk:
        assert len(chk) == 3 and chk[0].get_text().strip() and not chk[1].get_text().strip() and chk[2].get_text().strip()
    return path


def make_pdfs(out):
    cross = out / "cross-4p.pdf"
    d = fitz.open()
    for lines, rot in ((PDF_L0, 0), (PDF_L1, 90), (PDF_L2, 0), (PDF_L3, 0)):
        p = d.new_page(width=420, height=540)
        for j, line in enumerate(lines):
            p.insert_text((40, 80 + j * 26), line, fontsize=11)
        p.set_rotation(rot)
    d.set_metadata({"creationDate": "D:20240101000000Z", "modDate": "D:20240101000000Z"})
    cross.write_bytes(canonical_pdf_bytes(d))

    big = out / "text-1200p.pdf"
    bd = fitz.open()
    last_lines = None
    for i in range(1200):
        p = bd.new_page(width=420, height=595)
        lines = [f"Page {i + 1} marker line {j}: regular reading text." for j in range(10)]
        p.insert_text((36, 48), "\n".join(lines), fontsize=10)
        if i == 1199:
            p.insert_text((36, 400), "Last page unique anchor sentence.", fontsize=10)
            last_lines = "".join(lines) + "Last page unique anchor sentence."
    bd.set_metadata({"creationDate": "D:20240101000000Z", "modDate": "D:20240101000000Z"})
    big.write_bytes(canonical_pdf_bytes(bd))

    # Page-count boundary pair 2048 / 2049 (tiny content streams keep import fast).
    for target in (2048, 2049):
        pth = out / f"text-{target}p.pdf"
        seed_doc = fitz.open()
        sp = seed_doc.new_page(width=300, height=400)
        sp.insert_text((20, 50), "Boundary page line.", fontsize=10)
        full = fitz.open()
        cur = fitz.open(stream=canonical_pdf_bytes(seed_doc), filetype="pdf")
        while len(full) < target:
            remaining = target - len(full)
            if remaining >= len(cur):
                full.insert_pdf(cur)
            else:
                full.insert_pdf(cur, from_page=0, to_page=remaining - 1)
        full.set_metadata({"creationDate": "D:20240101000000Z", "modDate": "D:20240101000000Z"})
        pth.write_bytes(canonical_pdf_bytes(full))
        full.close()
        seed_doc.close()

    # Byte boundary trio 64 MiB -1 / exact / +1 built from a small valid PDF padded
    # with trailer whitespace before startxref (same method as 012 D-01-bytes).
    mixed_path = make_mixed_pdf(out)
    base_bytes = cross.read_bytes()
    head, marker, rest = base_bytes.rpartition(b"startxref")
    limit = 64 * 1024 * 1024
    for label, size in (("64mib-minus1", limit - 1), ("64mib-exact", limit), ("64mib-plus1", limit + 1)):
        pth = out / f"pdf-{label}.pdf"
        with open(pth, "wb") as f:
            f.write(head)
            spaces = size - len(base_bytes)
            block = b" " * (1024 * 1024)
            while spaces >= len(block):
                f.write(block)
                spaces -= len(block)
            if spaces:
                f.write(b" " * spaces)
            f.write(marker + rest)
        with fitz.open(pth) as chk:
            assert len(chk) == 4 and chk[0].get_text().find("Alpha") >= 0
        assert pth.stat().st_size == size

    # Deterministic raster-only scan book > 16 MiB: real CJK text rendered to
    # grayscale pixmaps and re-embedded as JPEG images (zero text layer).
    scan = out / "scan-raster-150p.pdf"
    sd = fitz.open()
    for i in range(150):
        p = sd.new_page(width=595, height=842)
        body = "\n".join(f"第 {i + 1} 页扫描行 {j}：山居秋暝空山新雨后，天气晚来秋。明月松间照清泉石上流。" for j in range(14))
        rc = p.insert_textbox(fitz.Rect(36, 40, 560, 800), body, fontsize=12, fontname="china-s")
        assert rc > 0
    sd.set_metadata({"creationDate": "D:20240101000000Z", "modDate": "D:20240101000000Z"})
    pages_img = fitz.open()
    for pg in sd:
        pix = pg.get_pixmap(dpi=130, colorspace=fitz.csGRAY)
        jpg = pix.tobytes("jpeg", jpg_quality=92)
        np = pages_img.new_page(width=595, height=842)
        np.insert_image(np.rect, stream=jpg)
    pages_img.set_metadata({"creationDate": "D:20240101000000Z", "modDate": "D:20240101000000Z"})
    scan.write_bytes(canonical_pdf_bytes(pages_img, deflate=False, garbage=4))
    with fitz.open(scan) as chk:
        assert len(chk) == 150 and all(len(pg.get_text().strip()) == 0 for pg in chk)
    assert scan.stat().st_size > 16 * 1024 * 1024, scan.stat().st_size
    return {
        "cross": cross,
        "big1200": big,
        "pages2048": out / "text-2048p.pdf",
        "pages2049": out / "text-2049p.pdf",
        "pdf_minus1": out / "pdf-64mib-minus1.pdf",
        "pdf_exact": out / "pdf-64mib-exact.pdf",
        "pdf_plus1": out / "pdf-64mib-plus1.pdf",
        "scan_large": scan,
        "mixed_pages": mixed_path,
        "last_pdf_text": "".join([f"Page 1200 marker line {j}: regular reading text." for j in range(10)]) + "Last page unique anchor sentence.",
    }


def make_fonts(out):
    kdir = Path(r"D:/autostack/plan-artifacts/plan-012/reader-check-fp021/joint14/node_modules/katex/dist/fonts")
    faces = []
    for src_name, fam, out_name in (
        ("KaTeX_Main-Regular.ttf", "AR Test Serif Alpha", "alpha.ttf"),
        ("KaTeX_Main-Bold.ttf", "AR Test Sans Beta", "beta.ttf"),
    ):
        ft = TTFont(str(kdir / src_name))
        for rec in ft["name"].names:
            if rec.nameID in (1, 4, 6, 16):
                rec.string = fam.encode("utf-16-be") if rec.isUnicode() else fam.encode("latin-1", "replace")
        ft.recalcTimestamp = False
        p = out / out_name
        ft.save(str(p))
        faces.append(str(p))
        ft.close()
    ttc = TTCollection()
    ttc.fonts = [TTFont(faces[0]), TTFont(faces[1])]
    for ft in ttc.fonts:
        ft.recalcTimestamp = False
    ttc_path = out / "faces.ttc"
    ttc.save(str(ttc_path))
    woff2 = out / "sample.woff2"
    woff2.write_bytes((kdir / "KaTeX_Main-Regular.woff2").read_bytes())
    (out / "bad-font.woff2").write_bytes(b"NOTWOFF2-invalid-bytes")
    (out / "bad-font.ttf").write_bytes(b"NOT-A-TTF")
    return {
        "ttf_alpha": out / "alpha.ttf",
        "ttf_beta": out / "beta.ttf",
        "ttc": ttc_path,
        "woff2": woff2,
        "bad_woff2": out / "bad-font.woff2",
        "bad_ttf": out / "bad-font.ttf",
    }


def generate_all(out_dir, font_source_dir=None):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    nav_a = [
        ("ch1.xhtml", "第一章 山居与论语", '<ol><li><a href="ch1.xhtml#s1">第一节 长表与代码</a><ol><li><a href="ch1.xhtml#s1a">第一小节 公式与脚注</a></li></ol></li></ol>'),
        ("ch2.xhtml", "第二章 秋水", ""),
    ]
    ch2_a = xhtml_doc("第二章 秋水", "<h1>第二章 秋水</h1><p>秋水共长天一色，落霞与孤鹜齐飞。第二处独立段落供切章核对。</p>")
    make_epub(out / "epub_a.epub", "山居论语A", "Reader015", [
        ("ch1.xhtml", "第一章 山居与论语", rich_ch1()),
        ("ch2.xhtml", "第二章 秋水", ch2_a),
    ], nav_a)

    ch1_b = xhtml_doc("论语集注 卷一", "<h1>集注卷一</h1><p>集注曰：学之为言效也。</p><p>人不知而不愠，不亦君子乎。集注旁解。</p><p>对读第二句：己所不欲，勿施于人。</p>")
    ch2_b = xhtml_doc("集注卷二", "<h1>集注卷二</h1><p>温故而知新，可以为师矣。集注第二章独立句。</p>")
    make_epub(out / "epub_b.epub", "论语集注B", "Reader015B", [
        ("ch1.xhtml", "集注卷一", ch1_b),
        ("ch2.xhtml", "集注卷二", ch2_b),
    ], [("ch1.xhtml", "集注卷一", ""), ("ch2.xhtml", "集注卷二", "")])

    ch1_rtl = xhtml_doc("RTL sample", "<h1>RTL chapter</h1><p>مرحبا بالعالم هذه فقرة اختبار الاتجاه</p><p>Right to left flow marker sentence.</p>", rtl=True)
    make_epub(out / "epub_rtl.epub", "RTL方向样本", "Reader015RTL", [("ch1.xhtml", "RTL chapter", ch1_rtl)], [("ch1.xhtml", "RTL chapter", "")], page_prog="rtl")

    remote_ch = '''<?xml version="1.0" encoding="utf-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><meta charset="utf-8"/><title>Remote CSS</title>
<link rel="stylesheet" href="https://remote-style.invalid/book.css"/>
<style>@import url("https://remote-style.invalid/a.css");</style></head>
<body><p>Remote style should not leave origin. 原文样式拒绝测试句。</p></body></html>'''.encode("utf-8")
    make_epub(out / "epub_remote_css.epub", "远程样式样本", "Reader015Remote", [("ch1.xhtml", "Remote CSS", remote_ch)], [("ch1.xhtml", "Remote CSS", "")])

    (out / "legacy.txt").write_text("纯文本第一段：山居秋暝，空山新雨后。\n\n纯文本第二段：明月松间照，清泉石上流。\n", encoding="utf-8")
    (out / "legacy.md").write_text("# Markdown 样本\n\n正文段落 `code` 与**加粗**。\n\n```python\nprint('ok')\n```\n", encoding="utf-8")

    pdfs = make_pdfs(out)
    fonts = make_fonts(out)

    paths = {
        "epub_a": out / "epub_a.epub",
        "epub_b": out / "epub_b.epub",
        "epub_rtl": out / "epub_rtl.epub",
        "epub_remote_css": out / "epub_remote_css.epub",
        "legacy_txt": out / "legacy.txt",
        "legacy_md": out / "legacy.md",
        **{k: v for k, v in pdfs.items() if isinstance(v, Path)},
        **fonts,
    }
    facts = {
        "quote_repeat": QUOTE_REPEAT,
        "quote_shared": QUOTE_SHARED,
        "pdf_q1": PDF_Q1,
        "pdf_q1_occurrence": 2,
        "pdf_q2": PDF_Q2,
        "pdf_q2_page": 1,
        "pdf_q2_rotation": 90,
        "pdf_page0_text": "".join(PDF_L0),
        "pdf_page1_text": "".join(PDF_L1),
        "big_pdf_pages": 1200,
        "big_pdf_last_page": 1200,
        "big_pdf_last_text": pdfs["last_pdf_text"],
        "big_pdf_last_quote": "Last page unique anchor sentence.",
        "wide_table_columns": 12,
        "ruby_reading": "wēn",
        "warichu_text": "割注原文留旁",
        "footnote_text": "脚注正文：山居笔记引注一。",
        "tex_valid": "a^2 + b^2 = c^2",
        "tex_invalid": "\\frac{1}{",
        "opencc_src": "皇后在后门理发，头发随之变。",
        "opencc_dst": "皇后在後門理髮，頭髮隨之變。",
        "pdf_max_bytes": 64 * 1024 * 1024,
        "pdf_max_pages": 2048,
    }
    manifest = {
        "files": {k: {"path": v.resolve().as_posix(), "sha256": sha_file(v), "bytes": v.stat().st_size} for k, v in sorted(paths.items())},
        "facts": facts,
    }
    (out / "fixtures.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    m = generate_all(args.out_dir)
    print(json.dumps({"out": str(args.out_dir), "count": len(m["files"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
