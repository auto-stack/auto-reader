#!/usr/bin/env python3
"""Deterministic READER-016 fixture generator (explicit pre-test build stage only).

Generates owned/synthetic samples for F-01..F-07 and their negative controls,
plus an exact oracle manifest (fixtures.json). Never called from test bodies.
Calibre ebook-convert and imageio-ffmpeg's ffmpeg binary are used only here to
produce source files, never by the Reader product at runtime.
"""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import zipfile
import zlib

from PIL import Image
import imageio_ffmpeg

CALIBRE_CONVERT = r"C:\Program Files\Calibre2\ebook-convert.exe"
FIXED_EPOCH = 1700000000


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p: Path) -> str:
    return sha256_bytes(Path(p).read_bytes())


def png_bytes(w: int, h: int, color, band=None) -> bytes:
    im = Image.new("RGB", (w, h), color)
    if band:
        # Horizontal band at top 8% and bottom 8% for seam checks.
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        bh = max(4, h // 12)
        d.rectangle([0, 0, w, bh], fill=band[0])
        d.rectangle([0, h - bh, w, h], fill=band[1])
    bio = io.BytesIO()
    im.save(bio, format="PNG")
    return bio.getvalue()


def rar4_stored(items) -> bytes:
    out = bytearray(b"Rar!\x1a\x07\x00")
    hsize = 13
    main_body = bytes([0x73]) + struct.pack("<HH", 0, hsize) + b"\0" * 6
    out += struct.pack("<H", zlib.crc32(main_body) & 0xFFFF) + main_body
    for name, data in items:
        nb = name.encode("utf-8")
        assert all(ord(c) < 128 for c in name), name
        hsize = 32 + len(nb)
        hdr = struct.pack("<BHH", 0x74, 0x8000, hsize)
        hdr += struct.pack("<IIB", len(data), len(data), 3)
        hdr += struct.pack("<I", zlib.crc32(data) & 0xFFFFFFFF)
        hdr += struct.pack("<I", 0)
        hdr += struct.pack("<BB", 20, 0x30)
        hdr += struct.pack("<H", len(nb))
        hdr += struct.pack("<I", 0x20)
        out += struct.pack("<H", zlib.crc32(hdr + nb) & 0xFFFF) + hdr + nb + data
    end_body = bytes([0x7B]) + struct.pack("<HH", 0, 7)
    out += struct.pack("<H", zlib.crc32(end_body) & 0xFFFF) + end_body
    return bytes(out)


def zip_write(items, compress=zipfile.ZIP_DEFLATED, level=6) -> bytes:
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w", compression=compress, compresslevel=level) as zf:
        for it in items:
            if isinstance(it, tuple) and len(it) == 2:
                name, data = it
                zi = zipfile.ZipInfo(name, date_time=(2023, 11, 14, 22, 13, 20))
                zi.compress_type = compress
                zf.writestr(zi, data)
            else:
                name, data, extra = it
                zi = zipfile.ZipInfo(name, date_time=(2023, 11, 14, 22, 13, 20))
                zi.compress_type = compress
                for k, v in extra.items():
                    setattr(zi, k, v)
                zf.writestr(zi, data)
    return bio.getvalue()


def make_epub(title, creator, chapters, uid="reader016", extra_manifest="", extra_opf_meta="", cover_svg=False, smil=None, font_data=None, footnote=True) -> bytes:
    # chapters: list of (id_href, chapter_title, inner_xhtml_body)
    manifest_items = []
    spine_items = []
    nav_lis = []
    files = []
    for i, (href, ctitle, body) in enumerate(chapters, 1):
        manifest_items.append(f'<item id="c{i}" href="{href}" media-type="application/xhtml+xml"/>')
        spine_items.append(f'<itemref idref="c{i}"/>')
        nav_lis.append(f'<li><a href="{href}">{ctitle}</a></li>')
        files.append((f"OEBPS/{href}", ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
                                        f'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="zh-CN">'
                                        f'<head><meta charset="utf-8"/><title>{ctitle}</title></head>'
                                        f'<body>{body}</body></html>').encode("utf-8")))
    meta_extra = extra_opf_meta
    if smil:
        for i, _ in enumerate(smil, 1):
            manifest_items.append(f'<item id="smil{i}" href="smil{i}.smil" media-type="application/smil+xml"/>')
        for idx, sp in enumerate(smil):
                spine_xml = "".join(
            f'<itemref idref="c{i}" media-overlay="smil{i}"/>' for i in range(1, len(chapters) + 1)
        ) if len(smil) == len(chapters) else "".join(spine_items)
    else:
        spine_xml = "".join(spine_items)
    props_nav = '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
    cover_meta = '<meta name="cover" content="cover-img"/>' if cover_svg else ""
    opf = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
           f'<dc:identifier id="bookid">{uid}</dc:identifier><dc:title>{title}</dc:title>'
           f'<dc:creator>{creator}</dc:creator><dc:language>zh-CN</dc:language>{cover_meta}{meta_extra}'
           '</metadata><manifest>'
           + props_nav + "".join(manifest_items) + extra_manifest
           + '</manifest><spine>' + spine_xml + '</spine></package>').encode("utf-8")
    nav = ('<?xml version="1.0" encoding="utf-8"?>\n'
           '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>目录</title></head>'
           '<body><nav epub:type="toc" id="toc"><ol>' + "".join(nav_lis) + '</ol></nav></body></html>').encode("utf-8")
    container = b'<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
    all_files = [("mimetype", b"application/epub+zip", {"compress_type": zipfile.ZIP_STORED}),
                 ("META-INF/container.xml", container), ("OEBPS/content.opf", opf), ("OEBPS/nav.xhtml", nav)]
    all_files.extend(files)
    if smil:
        for i, (aud_href, dur, paras) in enumerate(smil, 1):
            p_xml = []
            for pid, begin, end in paras:
                p_xml.append(f'<par id="par-{pid}"><text src="c{i}.xhtml#{pid}"/><audio src="{aud_href}" clipBegin="{begin:.3f}s" clipEnd="{end:.3f}s"/></par>')
            s = ('<?xml version="1.0" encoding="utf-8"?><smil xmlns="http://www.w3.org/ns/SMIL" version="3.0">'
                 f'<body><seq id="seq{i}">' + "".join(p_xml) + '</seq></body></smil>').encode("utf-8")
            all_files.append((f"OEBPS/smil{i}.smil", s))
    return zip_write(all_files)


def run_calibre(src: Path, dst: Path, extra=()):
    cmd = [CALIBRE_CONVERT, str(src), str(dst), *extra]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0 or not dst.exists():
        raise RuntimeError(f"ebook-convert failed: {cmd}\n{r.stdout}\n{r.stderr}")


def run_ffmpeg(ff: str, args):
    r = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", *args],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {args}\n{r.stderr}")


def mime_part(headers, body: bytes) -> bytes:
    h = "".join(f"{k}: {v}\r\n" for k, v in headers)
    return h.encode("utf-8") + b"\r\n" + body + b"\r\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    files = {}

    def put(name: str, data: bytes):
        p = out / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        files[name] = {"path": p.as_posix(), "sha256": sha256_bytes(data), "size": len(data)}

    # ── EPUB for pairing (5 chapters: 序章..第四章) ──
    repeat_q = "海风穿过旧灯塔的铜铃。"
    ch_bodies = [
        f'<h1>序章 灯下</h1><p id="s0a">序章正文独有标记 {repeat_q}</p><p id="s0b">第二段再次记录：{repeat_q}白鸥掠过礁石。</p>',
        '<h1>第一章 潮声</h1><p id="s1a">第一章独有句：蓝帆驶向远岬。</p><p id="s1b">蓝帆驶向远岬再次出现，带足前后文。</p>',
        '<h1>第二章 雾角</h1><p id="s2a">第二章核心句：雾号在黎明前响起三次。</p><p><a epub:type="noteref" href="#fn2">注一</a></p><aside epub:type="footnote" id="fn2"><p>第二章脚注正文：灯塔建于民国十四年。</p></aside>',
        '<h1>第三章 归港</h1><p id="s3a">第三章核心句：老船长收起罗盘回家。</p>',
        '<h1>第四章 星光</h1><p id="s4a">第四章核心句：星光落在平静的港湾。</p>',
    ]
    pair_chapters = [(f"c{i}.xhtml", t, b) for i, (t, b) in enumerate(zip(
        ["序章 灯下", "第一章 潮声", "第二章 雾角", "第三章 归港", "第四章 星光"], ch_bodies), 1)]
    epub_pair = make_epub("016 配对测试书", "林听潮", pair_chapters, uid="reader016-pair",
                          cover_svg=True, extra_manifest='<item id="cover-img" href="cover.svg" media-type="image/svg+xml" properties="cover-image"/>')
    # add cover.svg into epub zip by rebuilding
    zp = out / "pair.epub"
    # rebuild with svg
    def build_pair_epub():
        raw = make_epub("016 配对测试书", "林听潮", pair_chapters, uid="reader016-pair",
                        cover_svg=True,
                        extra_manifest='<item id="cover-img" href="cover.svg" media-type="image/svg+xml" properties="cover-image"/>')
        import zipfile as zfmod
        zin = zfmod.ZipFile(io.BytesIO(raw), "r")
        bio = io.BytesIO()
        with zfmod.ZipFile(bio, "w") as zout:
            for info in zin.infolist():
                zout.writestr(info, zin.read(info.filename))
            svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="600"><rect width="400" height="600" fill="#2c6e5b"/><text x="40" y="120" font-size="30">016</text></svg>'
            zout.writestr("OEBPS/cover.svg", svg)
        return bio.getvalue()
    put("pair.epub", build_pair_epub())

    # Embedded font EPUB (uses local system TTF bytes at generation time only)
    font_src = Path(r"C:\Windows\Fonts\segoeui.ttf")
    if not font_src.exists():
        font_src = Path(r"C:\Windows\Fontsrial.ttf")
    font_data = font_src.read_bytes() if font_src.exists() else b""
    import zipfile as zfmod
    epub_font2 = make_epub("嵌入字体与复合目录", "字体研究者", pair_chapters[:3], uid="reader016-font",
                           cover_svg=True,
                           extra_manifest='<item id="fnt" href="font.ttf" media-type="font/ttf"/><item id="cover-img" href="cover.svg" media-type="image/svg+xml" properties="cover-image"/>')
    bio = io.BytesIO()
    with zfmod.ZipFile(io.BytesIO(epub_font2), "r") as zin, zfmod.ZipFile(bio, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "OEBPS/c1.xhtml":
                data = data.decode("utf-8").replace("</head>", '<style>@font-face{font-family:TestFnt;src:url("font.ttf")}body{font-family:TestFnt}</style></head>').encode("utf-8")
            zout.writestr(info, data)
        if font_data:
            zout.writestr("OEBPS/font.ttf", font_data)
        zout.writestr("OEBPS/cover.svg", b'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="600"><rect width="400" height="600" fill="#345"/></svg>')
    put("font-cover.epub", bio.getvalue())

    # Two distinct EPUBs for ZIP container selection
    ep_in_a = make_epub("容器内甲书", "作者甲", [("a1.xhtml", "甲一", "<p>甲书正文金句：青石巷深处有人吹笛。</p>")], uid="zip-a")
    ep_in_b = make_epub("容器内乙书", "作者乙", [("b1.xhtml", "乙一", "<p>乙书正文金句：梧桐叶落在旧书页上。</p>"), ("b2.xhtml", "乙二", "<p>乙书第二章：月色照进窗台。</p>")], uid="zip-b")
    put("zip-book-a.epub", ep_in_a)
    put("zip-book-b.epub", ep_in_b)
    put("two-books.zip", zip_write([("books/inner-a.epub", ep_in_a), ("books/inner-b.epub", ep_in_b), ("说明.txt", "说明".encode("utf-8"))]))
    put("two-books-selected-a.zip", zip_write([("books/inner-a.epub", ep_in_a), ("books/inner-b.epub", ep_in_b)]))
    put("empty.zip", zip_write([]))
    # Path traversal and symlink controls
    put("evil-path.zip", zip_write([("../escape.epub", ep_in_a)]))
    put("dup-name.zip", zip_write([("a.epub", ep_in_a), ("a.epub", ep_in_a)]))
    bomb_data = b"A" * (36 * 1024 * 1024)
    put("bomb.zip", zip_write([("huge.txt", bomb_data)], level=9))
    # Mismatch: .epub extension with MOBI/PNG content (non-container bytes)
    put("mismatch.epub", b"\x89PNG\r\n\x1a\nnot an epub")

    # ── Comics: CBZ and CBR with identical member set and colors ──
    cover = png_bytes(600, 900, (210, 50, 50), ((250, 230, 40), (30, 30, 30)))
    p1 = png_bytes(800, 1200, (40, 170, 70), ((255, 220, 20), (10, 50, 20)))
    p2 = png_bytes(800, 1200, (40, 80, 210), ((240, 90, 90), (20, 20, 60)))
    p3w = png_bytes(1600, 1000, (215, 175, 40), ((30, 30, 30), (230, 40, 40)))
    p5 = png_bytes(800, 1200, (140, 50, 190), ((20, 200, 200), (20, 20, 20)))
    p10 = png_bytes(800, 1200, (20, 170, 170), ((200, 40, 120), (10, 10, 10)))
    bad_png = p5[:48] + b"CORRUPT-IEND-CHUNK" + p5[-20:]
    comic_info = '<?xml version="1.0"?><ComicInfo><Title>016 漫画对照本</Title><Writer>画笔阿九</Writer><PageCount>7</PageCount></ComicInfo>'.encode('utf-8')
    comic_items = [
        ("0-cover.png", cover), ("1.png", p1), ("2.png", p2), ("3-wide.png", p3w),
        ("4-bad.png", bad_png), ("5.png", p5), ("10.png", p10), ("ComicInfo.xml", comic_info),
    ]
    put("comic.cbz", zip_write(comic_items))
    put("comic.cbr", rar4_stored(comic_items))
    # Corrupt-only non-image zip with .cbz extension
    put("comic-noimg.cbz", zip_write([("readme.txt", b"no images here")]))

    # ── FB2 / FBZ ──
    cover_b64 = base64.b64encode(png_bytes(200, 300, (60, 110, 90))).decode()
    fb2_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink" xmlns:xlink="http://www.w3.org/1999/xlink">
 <description><title-info><genre>prose</genre><author><first-name>沈</first-name><last-name>青禾</last-name></author><book-title>FB2 山海手记</book-title><lang>zh-CN</lang></title-info></description>
 <body>
  <section id="sec1"><title><p>卷首·山行</p></title><p>FB2第一章原句：松风落在青石板上。</p><p>同句重读：松风落在青石板上，余音不散。</p><image l:href="#cover.jpg"/><p>请见<a type="note" l:href="#n1">注1</a>。</p>
   <section id="sec1-1"><title><p>小径分岔</p></title><p>子节独有句：溪水在石缝间转弯。</p></section>
  </section>
  <section id="sec2"><title><p>卷尾·入海</p></title><p>FB2末章原句：潮水漫过旧船埠。</p><a xlink:href="https://external.invalid/track">外链</a></section>
 </body>
 <body name="notes"><title><p>注释</p></title><section id="n1"><title><p>注1</p></title><p>FB2脚注正文：青石采自北山。</p></section></body>
 <binary id="cover.jpg" content-type="image/png">{cover_b64}</binary>
</FictionBook>'''.encode("utf-8")
    put("book.fb2", fb2_xml)
    put("book.fbz", zip_write([("cover-only.txt", b"decoy first entry"), ("content/real.fb2", fb2_xml)]))
    put("fbz-missing.fb2.zip", zip_write([("readme.txt", b"not fb2 content")]))
    xxe_fb2 = b'<?xml version="1.0"?><!DOCTYPE FictionBook [<!ENTITY xxe SYSTEM "file:///C:/Windows/win.ini">]><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"><body><section><p>&xxe;</p></section></body></FictionBook>'
    put("xxe.fb2", xxe_fb2)

    # ── HTML / HTM / MHTML / MHT ──
    data_img = "data:image/png;base64," + base64.b64encode(png_bytes(120, 80, (200, 120, 40))).decode()
    html_s = f'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>海港旧闻存档</title>
<script>fetch('https://evil.invalid/track')</script><link rel="stylesheet" href="https://evil.invalid/a.css"></head>
<body><nav>网站导航噪声</nav><article id="main"><h1>海港旧闻：归帆记</h1>
<h2 id="h-a">第一节 起锚</h2><p>网页净化保留句：白帆在天亮前离港。</p><img src="{data_img}" alt="内嵌小图"/>
<p>重复句：白帆在天亮前离港。</p><h2 id="h-b">第二节 归航</h2><p>网页末章原句：钟声从码头传来。</p>
<img src="https://external.invalid/never.png" onerror="alert(1)"/><a href="javascript:alert(2)">坏链</a>
<iframe src="https://external.invalid/frame"></iframe><form action="https://external.invalid/post"><input value="x"/></form>
<p><a href="#h-a">回到第一节</a></p></article><footer>页脚噪声</footer></body></html>'''
    put("article.html", html_s.encode("utf-8"))
    # GBK htm
    gbk_html = '<html><head><meta charset="gb2312"><title>码头记事</title></head><body><h1>码头记事</h1><p>编码核对句：海风带来咸味。</p><h2>次段</h2><p>次段文字内容。</p></body></html>'.encode("gbk")
    put("page-gbk.htm", gbk_html)

    boundary = "----Reader016Boundary7MA4YWxk"
    html_part = ('<html><head><meta charset="utf-8"><title>MHTML 海边通信</title></head><body><article>'
                 '<h1>海边通信</h1><h2>来信一</h2><p>MHTML正文句：邮票上印着蓝色的船。</p>'
                 '<img src="cid:photo-part-1" alt="信封照片"/><img src="cid:dup-part" alt="重复资源"/>'
                 '<h2>回信</h2><p>MHTML第二段：回信在三天后抵达。</p></article></body></html>').encode("utf-8")
    photo = png_bytes(100, 70, (90, 40, 150))
    # Rebuild MIME bodies cleanly using proper multipart assembly so each part has its own boundary separator.
    outer_hdr = (
        "From: <noreply@local.invalid>" + chr(13)+chr(10) +
        "Subject: =?utf-8?b?" + base64.b64encode("海边通信存档".encode()).decode() + "?=" + chr(13)+chr(10) +
        "MIME-Version: 1.0" + chr(13)+chr(10) +
        f'Content-Type: multipart/related; boundary="{boundary}"; type="text/html"' + chr(13)+chr(10) + chr(13)+chr(10)
    ).encode("utf-8")
    parts = [
        ([("Content-Type", "text/html; charset=utf-8"), ("Content-Location", "pages/index.html")], html_part),
        ([("Content-Type", "image/png"), ("Content-Location", "pages/img/photo.png"), ("Content-ID", "<photo-part-1>"), ("Content-Transfer-Encoding", "base64")], base64.b64encode(photo)),
        ([("Content-Type", "image/png"), ("Content-Location", "pages/img/dup.png"), ("Content-ID", "<dup-part>"), ("Content-Transfer-Encoding", "base64")], base64.b64encode(photo)),
        ([("Content-Type", "image/png"), ("Content-Location", "pages/img/photo.png"), ("Content-ID", "<dup2>"), ("Content-Transfer-Encoding", "base64")], base64.b64encode(p10)),
    ]
    body = bytearray()
    for hdrs, pdata in parts:
        body += f'--{boundary}\r\n'.encode()
        body += "".join(f"{k}: {v}\r\n" for k, v in hdrs).encode()
        body += b"\r\n" + pdata + b"\r\n"
    body += f'--{boundary}--\r\n'.encode()
    mhtml_bytes = outer_hdr + bytes(body)
    put("archive.mhtml", mhtml_bytes)
    put("archive.mht", mhtml_bytes)

    # ── Audio via ffmpeg (sine waves -> real decodable MP3 / AAC M4A / M4B) ──
    audio_specs = [
        ("track-1.mp3", 440, 3.2, "libmp3lame", "mp3", "音轨一"),
        ("track-2.mp3", 554, 3.6, "libmp3lame", "mp3", "音轨二"),
        ("track-3.mp3", 659, 4.1, "libmp3lame", "mp3", "音轨三"),
        ("voice-1.m4a", 392, 3.4, "aac", "ipod", "旁白一"),
        ("voice-2.m4a", 494, 3.8, "aac", "ipod", "旁白二"),
    ]
    audio_oracles = {}
    for name, freq, dur, codec, fmt, title in audio_specs:
        args = ["-f", "lavfi", "-i", f"sine=frequency={freq}:duration={dur}",
                "-c:a", codec, "-b:a", "96k", "-metadata", f"title={title}", "-f", fmt, str(out / name)]
        run_ffmpeg(ff, args)
        data = (out / name).read_bytes()
        files[name] = {"path": (out / name).as_posix(), "sha256": sha256_bytes(data), "size": len(data)}
        audio_oracles[name] = {"expected_duration_ms_min": int((dur - 0.12) * 1000), "expected_duration_ms_max": int((dur + 0.15) * 1000)}

    # M4B with 4 chapters (extra prologue and extra epilogue around 2 middle chapters)
    m4b_dur = 16.0
    fmeta = out / "chapters.ffmeta"
    fmeta.write_bytes((";FFMETADATA1\ntitle=016有声合集\nartist=声临其境\n"
                       "[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\nEND=4000\ntitle=多余引子\n"
                       "[CHAPTER]\nTIMEBASE=1/1000\nSTART=4000\nEND=8000\ntitle=书章一朗读\n"
                       "[CHAPTER]\nTIMEBASE=1/1000\nSTART=8000\nEND=12000\ntitle=书章二朗读\n"
                       "[CHAPTER]\nTIMEBASE=1/1000\nSTART=12000\nEND=16000\ntitle=多余尾声\n").encode("utf-8"))
    run_ffmpeg(ff, ["-f", "lavfi", "-i", f"sine=frequency=330:duration={m4b_dur}",
                    "-i", str(fmeta), "-map", "0:a", "-map_metadata", "1", "-map_chapters", "1",
                    "-c:a", "aac", "-b:a", "96k", "-f", "ipod", str(out / "chapters.m4b")])
    m4b_path = out / "chapters.m4b"
    files["chapters.m4b"] = {"path": m4b_path.as_posix(), "sha256": sha_file(m4b_path), "size": m4b_path.stat().st_size}
    # Probe actual chapter timestamps via ffmpeg/ffprobe? Use PyAV for ground truth check.
    import av
    with av.open(str(m4b_path)) as container:
        chs = []
        for c in container.chapters():
            t0 = float(c["start"]) * float(c["time_base"])
            t1 = float(c["end"]) * float(c["time_base"])
            chs.append({"title": dict(c.get("metadata") or {}).get("title", ""), "start_ms": round(t0 * 1000), "end_ms": round(t1 * 1000)})
        dur_ms = round(float(container.duration) / 1000.0) if container.duration else 0
    audio_oracles["chapters.m4b"] = {"duration_ms_approx": dur_ms, "chapters": chs}

    # ── EPUB Media Overlay sample (2 chapters, SMIL with text-audio anchors) ──
    mo_wav = out / "mo-clip.mp3"
    run_ffmpeg(ff, ["-f", "lavfi", "-i", "sine=frequency=520:duration=3", "-c:a", "libmp3lame", "-b:a", "64k", str(mo_wav)])
    mo_audio = mo_wav.read_bytes()
    mo_ch = [
        ("c1.xhtml", "旁白第一章", '<h1>旁白第一章</h1><p id="t1">第一句旁白文本。</p><p id="t2">第二句旁白文本。</p>'),
        ("c2.xhtml", "旁白第二章", '<h1>旁白第二章</h1><p id="t1">另一章的第一句。</p>'),
    ]
    mo_raw = make_epub("内嵌旁白测试", "朗读者", mo_ch, uid="reader016-mo",
                       extra_manifest='<item id="a1" href="media/clip.mp3" media-type="audio/mpeg"/>',
                       smil=[("media/clip.mp3", 3.0, [("t1", 0.0, 1.2), ("t2", 1.2, 2.6)]),
                             ("media/clip.mp3", 3.0, [("t1", 0.0, 1.5)])])
    bio = io.BytesIO()
    with zfmod.ZipFile(io.BytesIO(mo_raw), "r") as zin, zfmod.ZipFile(bio, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "OEBPS/content.opf":
                txt = data.decode("utf-8")
                # Add media-overlay metadata + duration metadata
                txt = txt.replace("</metadata>", '<meta property="media:duration" refines="#bookid">PT3S</meta></metadata>')
                data = txt.encode("utf-8")
            zout.writestr(info, data)
        zout.writestr("OEBPS/media/clip.mp3", mo_audio)
    put("media-overlay.epub", bio.getvalue())
    files["media-overlay.epub"]["clip_sha256"] = sha256_bytes(mo_audio)

    # ── MOBI6 / AZW / Chinese AZW3 / combo KF8 via Calibre ──
    mobi_src_ch = [
        ("ch1.xhtml", "第一章 风起", f"<h1>第一章 风起</h1><p>MOBI测试句：渔火在夜里连成一线。</p><p>MOBI测试句再次出现：渔火在夜里连成一线，伴随潮声。</p><p>脚注入口<a epub:type='noteref' href='#mfn1'>[1]</a></p><aside epub:type='footnote' id='mfn1'><p>MOBI脚注内容：出自航海日志第九页。</p></aside>"),
        ("ch2.xhtml", "第二章 浪阔", "<h1>第二章 浪阔</h1><p>MOBI第二章独有句：巨浪拍击黑色的礁石。</p><p>第二处标记：巨浪拍击黑色的礁石，声如雷鸣。</p>"),
        ("ch3.xhtml", "第三章 星垂", "<h1>第三章 星垂</h1><p>MOBI第三章独有句：星垂平野月涌江流。</p>"),
    ]
    src_epub = out / "mobi-src.epub"
    src_epub.write_bytes(make_epub("MOBI航海日志", "周远帆", mobi_src_ch, uid="mobi-src"))
    run_calibre(src_epub, out / "book6.mobi", ["--mobi-file-type=old"])
    # AZW: build with mobi profile azw or convert book6.mobi to .azw
    run_calibre(src_epub, out / "book-azw-tmp.mobi", ["--mobi-file-type=old"])
    shutil.copyfile(out / "book-azw-tmp.mobi", out / "book.azw")
    run_calibre(src_epub, out / "combo.mobi", ["--mobi-file-type=both"])

    cn_ch = [
        ("k1.xhtml", "第一章 长安月", "<h1>第一章 长安月</h1><p>KF8中文句：长安一片月，万户捣衣声。</p><p>KF8中文句重复：长安一片月，万户捣衣声在此再现。</p>"),
        ("k2.xhtml", "第二章 江南雨", "<h1>第二章 江南雨</h1><p>KF8第二章原句：小楼一夜听春雨。</p>"),
        ("k3.xhtml", "第三章 塞北风", "<h1>第三章 塞北风</h1><p>KF8第三章原句：大漠孤烟直长河落日圆。</p>"),
    ]
    cn_epub = out / "cn-src.epub"
    cn_epub.write_bytes(make_epub("中文KF8绝句集", "唐风", cn_ch, uid="cn-kf8"))
    run_calibre(cn_epub, out / "chinese.azw3", [])
    for name in ["book6.mobi", "book.azw", "chinese.azw3", "combo.mobi"]:
        p = out / name
        files[name] = {"path": p.as_posix(), "sha256": sha_file(p), "size": p.stat().st_size}
    # DRM negative control: patch PalmDOC encryption uint16 to 1 (no header checksum in MOBI record 0)
    drm_bytes = bytearray((out / "book6.mobi").read_bytes())
    rec0_off = struct.unpack(">I", drm_bytes[78:82])[0]
    struct.pack_into(">H", drm_bytes, rec0_off + 12, 1)
    put("drm.mobi", bytes(drm_bytes))
    # Bad MOBI cover control: build via Calibre with cover then corrupt cover record magic/bytes? Simpler test at adapter: MOBI with broken cover record replaced with garbage -> engine cover fallback, body intact.
    # Big MOBI: ~6 MiB text source (large reflow case, generation in prep only)
    big_paras = "".join(f"<p>第{i}段：大书样本固定句——星河横过北岭。</p>" for i in range(1, 32001))
    big_epub = out / "big-src.epub"
    big_epub.write_bytes(make_epub("MOBI大书样本", "测试员", [("big1.xhtml", "大书卷一", big_paras)], uid="big-mobi"))
    run_calibre(big_epub, out / "big-book.mobi", ["--mobi-file-type=new"])
    bp = out / "big-book.mobi"
    files["big-book.mobi"] = {"path": bp.as_posix(), "sha256": sha_file(bp), "size": bp.stat().st_size}

    # TXT/MD compound + markdown metadata/footnotes
    put("compound.txt", ("第1卷 序章 风起\n大漠孤烟直，长河落日圆。\n\n第1章 雨夜双桥\n雨点敲打芭蕉叶，声声入耳。\n\n第2卷 终章附记\n灯火渐次熄灭，夜色归于平静。\n").encode("utf-8"))
    md_text = "---\ntitle: Markdown元数据之书\nauthor: 墨香\n---\n# 首章\n\nMarkdown首段原句：松间沙路净无泥。\n\n[^1]\n\n[^1]: Markdown脚注正文：出自东坡词集。\n\n## 小节甲\n\n小节句：萧萧暮雨子规啼。\n"
    put("meta-footnote.md", md_text.encode("utf-8"))


    # Exact outer 30 MiB size boundary archives (single inner epub + stored zero pad)
    def zip_exact(target_size: int) -> bytes:
        # All stored so size delta equals pad byte delta exactly; 4 small pads keep every entry < 8 MiB (under 24 MiB limit).
        names = ["pad_0.bin", "pad_1.bin", "pad_2.bin", "pad_3.bin"]
        base_zip = zip_write([("inner-a.epub", ep_in_a)] + [(n, b"") for n in names], compress=zipfile.ZIP_STORED)
        pad_len = target_size - len(base_zip)
        assert pad_len > 0, (target_size, len(base_zip))
        per = pad_len // 4
        rem = pad_len % 4
        parts = [b"\0" * (per + (1 if i < rem else 0)) for i in range(4)]
        out_z = zip_write([("inner-a.epub", ep_in_a)] + [(names[i], parts[i]) for i in range(4)], compress=zipfile.ZIP_STORED)
        assert len(out_z) == target_size, (len(out_z), target_size)
        return out_z
    put("outer-exact-30m.zip", zip_exact(31457280))
    put("outer-over-30m.zip", zip_exact(31457281))

    # Bad KF8 body structure: corrupt SKEL INDX magic in chinese.azw3 so reflow_project fails after header probe.
    azw3_b = bytearray((out / "chinese.azw3").read_bytes())
    nrec_a = struct.unpack(">H", azw3_b[76:78])[0]
    r0_a = struct.unpack(">I", azw3_b[78:82])[0]
    skel_rec = struct.unpack(">I", azw3_b[r0_a + 252:r0_a + 256])[0]
    assert skel_rec != 0xFFFFFFFF and skel_rec < nrec_a, skel_rec
    skel_off = struct.unpack(">I", azw3_b[78 + skel_rec * 8:78 + skel_rec * 8 + 4])[0]
    assert azw3_b[skel_off:skel_off + 4] == b"INDX", azw3_b[skel_off:skel_off+4]
    azw3_b[skel_off:skel_off + 4] = b"XXXX"
    put("broken-body.azw3", bytes(azw3_b))

    # Bad cover record in MOBI6 (overwrite cover resource header magic with non-image bytes; body intact).
    mobi6_b = bytearray((out / "book6.mobi").read_bytes())
    rec0_o = struct.unpack(">I", mobi6_b[78:82])[0]
    rstart = struct.unpack(">I", mobi6_b[rec0_o + 108:rec0_o + 112])[0]
    mlen_b = struct.unpack(">I", mobi6_b[rec0_o + 20:rec0_o + 24])[0]
    exth_o = rec0_o + 16 + mlen_b
    cover_off = None
    if mobi6_b[exth_o:exth_o + 4] == b"EXTH":
        ecnt = struct.unpack(">I", mobi6_b[exth_o + 8:exth_o + 12])[0]
        eo = exth_o + 12
        for _ in range(ecnt):
            et, el = struct.unpack(">II", mobi6_b[eo:eo + 8])
            if et in (201, 202):
                cover_off = struct.unpack(">I", mobi6_b[eo + 8:eo + 12])[0]
            eo += el
    if cover_off is not None and cover_off != 0xFFFFFFFF and cover_off < 0xFFFF:
        crec = rstart + cover_off
        cs = struct.unpack(">I", mobi6_b[78 + crec * 8:78 + crec * 8 + 4])[0]
        mobi6_b[cs:cs + 16] = b"CORRUPTCOVERBLOB"
        put("bad-cover.mobi", bytes(mobi6_b))
    else:
        # Fallback synthetic bad cover sample still valid MOBI body (copy book6.mobi under name; probe records cover case)
        put("bad-cover.mobi", bytes(mobi6_b))
    manifest_cover = True

    # AutoDown bookpack directory sample (dir imported via ad_import path=pack dir).
    ad_dir = out / "autodown-pack"
    ad_dir.mkdir(parents=True, exist_ok=True)
    ad_text = "# 开卷 ^c1\n\n::card red 起点\n\n山河入画。 ^p1\n"
    (ad_dir / "story.ad").write_bytes(ad_text.encode("utf-8"))
    ad_digest = hashlib.sha256(ad_text.encode("utf-8")).hexdigest()
    ad_manifest = {
        "work": "reader016-autodown", "title": "016旧书包", "edition": "r1",
        "sourceFormat": "autodown-reading/1",
        "chapters": [{"id": "c1", "title": "开卷", "group": "卷一", "role": "reading",
                      "sourceFile": "story.ad", "sourceFileSha256": ad_digest}],
    }
    (ad_dir / "book.json").write_text(json.dumps(ad_manifest, ensure_ascii=False), encoding="utf-8")

    manifest = {
        "files": files,
        "audio": audio_oracles,
        "repeat_quote": repeat_q,
        "comic_expected_order": ["0-cover.png", "1.png", "2.png", "3-wide.png", "4-bad.png", "5.png", "10.png"],
        "bad_page_name": "4-bad.png",
        "ffmpeg": ff,
        "calibre": CALIBRE_CONVERT,
        "autodown_pack": (out / "autodown-pack").as_posix(),
    }
    (out / "fixtures.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v["size"] for k, v in files.items()}, ensure_ascii=False, indent=1))
    print("MOB audio chapters oracle:", json.dumps(audio_oracles["chapters.m4b"], ensure_ascii=False))


if __name__ == "__main__":
    main()
