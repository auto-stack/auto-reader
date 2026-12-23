#!/usr/bin/env python3
"""Deterministic CC0 self-made fixtures for READER-017 (assisted reading).

Never bundles third-party copyrighted dictionaries. Every dictionary, book and
PDF is generated from inline constants so license/provenance is unambiguous.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gen_reading_fixtures import make_epub, xhtml_doc, png_solid  # noqa: E402

REPEAT_EN = "The brook winds past the old stone bridge."
REPEAT_CN = "同一句暗号在溪边响起。"


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def write_file(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def build_books(out: Path, files: dict):
    ch1 = (
        f'<h1>第一章 溪口</h1>'
        f'<p id="p1">林岚在清晨离开山口，带着一只旧布包，沿溪岸向小村走去。</p>'
        f'<p id="p2">{REPEAT_EN} She paused to listen to the water. {REPEAT_EN}</p>'
        f'<p id="p3">村民说溪边住着一位编竹篓的老人，他每日黄昏都去看水位。</p>'
        f'<p id="p4">A mountain stream flows beside the village and keeps the fields green.</p>'
        f'<p id="p5">脚注说明溪流的词源：<a id="fnref1" href="#fn1" epub:type="noteref" role="doc-noteref">1</a> 与延伸解释。</p>'
        f'<aside epub:type="footnote" id="fn1" role="doc-footnote"><p id="fnbody">brooklet 在脚注里表示细小的溪流支流，仅供临时查词。</p></aside>'
    )
    ch2 = (
        f'<h1>第二章 断桥</h1>'
        f'<h2 id="h2t">断桥旧闻</h2>'
        f'<p id="p6">断桥下的水声比往年更急，<em>林岚</em>停下脚步查看石上的刻痕。</p>'
        f'<pre id="codeblock"><code>const brook = 1; function keepCode() {{ return brook; }}</code></pre>'
        f'<p id="mathp">公式 <span class="katex">a² + b² = c²</span> 保持原样。</p>'
        f'<p id="p7">Nested text <em>keeps its emphasis</em> and <strong>bold words</strong> in a quiet sentence near the stream.</p>'
        f'<p id="p8">第二处暗号之前，水面忽然平静。{REPEAT_CN}水面又起了风。{REPEAT_CN}</p>'
    )
    ch3 = (
        f'<h1>第三章 青玉简</h1>'
        f'<p id="p9">后来林岚才揭开身世：她竟是守灯人的继任者，肩负守护玄铁令的使命。</p>'
        f'<p id="p10">青玉简藏在断桥之下，上面刻着失落的符文。</p>'
        f'<p id="p11">{REPEAT_EN}</p>'
        f'<p id="p12">Final chapter closing sentence about the quiet valley and distant bells.</p>'
    )
    epub = out / "assist.epub"
    make_epub(
        epub, "溪边暗号", "自制作者",
        [("ch1.xhtml", "第一章 溪口", xhtml_doc("第一章 溪口", ch1)),
         ("ch2.xhtml", "第二章 断桥", xhtml_doc("第二章 断桥", ch2)),
         ("ch3.xhtml", "第三章 青玉简", xhtml_doc("第三章 青玉简", ch3))],
        [("ch1.xhtml", "第一章 溪口", '<ol><li><a href="ch1.xhtml#p3">村民旧事</a></li></ol>'),
         ("ch2.xhtml", "第二章 断桥", ""),
         ("ch3.xhtml", "第三章 青玉简", "")],
    )
    files["assist.epub"] = {"path": epub.as_posix(), "sha256": sha256_bytes(epub.read_bytes()), "size": epub.stat().st_size,
                            "title": "溪边暗号", "repeat_en": REPEAT_EN, "repeat_cn": REPEAT_CN}

    txt = out / "assist-txt.txt"
    txt_body = (
        "第一章 河畔\n"
        "林岚把旧布包放在青石上，听见远处的溪流声。\n\n"
        "A quiet brook runs beside the meadow in spring.\n\n"
        "她抬头看见渡口亮起了第一盏灯。\n\n"
        "第二章 渡口\n"
        "渡口的木船靠在岸边，船夫收起长篙。\n\n"
        "暮色落在水面，村庄升起炊烟。\n"
    )
    txt.write_bytes(txt_body.encode("utf-8"))
    files["assist-txt.txt"] = {"path": txt.as_posix(), "sha256": sha256_bytes(txt.read_bytes()), "size": txt.stat().st_size}

    import fitz
    pdf = fitz.open()
    page = pdf.new_page(width=595, height=842)
    page.insert_text((60, 90), "A brook runs under the wooden bridge near the village.", fontsize=14, fontname="helv")
    page.insert_text((60, 130), "The morning light falls on the quiet water.", fontsize=14, fontname="helv")
    page2 = pdf.new_page(width=595, height=842)
    page2.insert_text((60, 90), "A second page holds a small stream in sunlight.", fontsize=14, fontname="helv")
    pdf_path = out / "assist-text.pdf"
    pdf.save(str(pdf_path), deflate=True, garbage=3)
    pdf.close()
    files["assist-text.pdf"] = {"path": pdf_path.as_posix(), "sha256": sha256_bytes(pdf_path.read_bytes()), "size": pdf_path.stat().st_size}

    spdf = fitz.open()
    spage = spdf.new_page(width=595, height=842)
    spage.insert_image(fitz.Rect(60, 60, 520, 400), stream=png_solid(460, 340, (90, 120, 160)))
    sp_path = out / "scan-only-017.pdf"
    spdf.save(str(sp_path), deflate=True)
    spdf.close()
    files["scan-only-017.pdf"] = {"path": sp_path.as_posix(), "sha256": sha256_bytes(sp_path.read_bytes()), "size": sp_path.stat().st_size}


def make_stardict_group(root: Path, stem: str, bookname: str, entries: list[tuple[str, str]], seq: str = "h", dz: bool = False, chlen: int = 128, extra_syn: bool = False):
    """entries: list of (headword, payload_text). For seq 'h' payload is HTML; for 'mh' tuple text passes."""
    d = root / stem
    d.mkdir(parents=True, exist_ok=True)
    entries_sorted = sorted(entries, key=lambda kv: kv[0].lower().encode("utf-8"))
    idx_b = bytearray()
    dict_b = bytearray()
    for word, payload in entries_sorted:
        wb = word.encode("utf-8") + b"\x00"
        if seq == "m" or seq == "h":
            rb = payload.encode("utf-8")
        elif seq == "mh":
            m_part, h_part = payload.split("\u0001", 1)
            mb = m_part.encode("utf-8")
            hb = h_part.encode("utf-8")
            rb = struct.pack(">I", len(mb)) + mb + hb
        else:
            raise ValueError(seq)
        idx_b.extend(wb)
        idx_b.extend(struct.pack(">II", len(dict_b), len(rb)))
        dict_b.extend(rb)
    ifo_txt = (
        f"StarDict's dict ifo file\nversion=3.0.0\nbookname={bookname}\nwordcount={len(entries_sorted)}\n"
        f"idxfilesize={len(idx_b)}\nsametypesequence={seq}\nlang=en\n"
    )
    (d / f"{stem}.ifo").write_text(ifo_txt, encoding="utf-8")
    (d / f"{stem}.idx").write_bytes(bytes(idx_b))
    if dz:
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        parts = []
        for off in range(0, len(dict_b), chlen):
            chunk = bytes(dict_b[off:off + chlen])
            parts.append(co.compress(chunk) + co.flush(zlib.Z_FULL_FLUSH))
        tail = co.flush(zlib.Z_FINISH)
        if tail:
            parts[-1] += tail
        chcnt = len(parts)
        sub_data = struct.pack("<HHH", 1, chlen, chcnt) + b"".join(struct.pack("<H", len(c)) for c in parts)
        extra = b"RA" + struct.pack("<H", len(sub_data)) + sub_data
        xlen = len(extra)
        hdr = b"\x1f\x8b\x08\x04" + b"\x00\x00\x00\x00" + b"\x00\xff" + struct.pack("<H", xlen) + extra
        trailer = struct.pack("<II", zlib.crc32(bytes(dict_b)) & 0xFFFFFFFF, len(dict_b) & 0xFFFFFFFF)
        (d / f"{stem}.dict.dz").write_bytes(hdr + b"".join(parts) + trailer)
    else:
        (d / f"{stem}.dict").write_bytes(bytes(dict_b))
    if extra_syn:
        brook_i = next(i for i, (w, _) in enumerate(entries_sorted) if w == "brook")
        syn_b = b"creek\x00" + struct.pack(">I", brook_i)
        (d / f"{stem}.syn").write_bytes(syn_b)
    return d


def build_dicts(out: Path, groups: dict):
    sd_a_entries = [
        ("brook", '<div class="gloss"><b>小溪</b>；山涧 <i>n.</i> a small stream</div>'),
        ("stream", '<div>溪流；水流 <i>n.</i> flowing water</div>'),
        ("river", '<div>河流；大江 <i>n.</i> natural flowing water</div>'),
        ("bridge", '<div>桥；桥梁 <i>n.</i> bridge over water</div>'),
        ("stone", '<div>石头；石料</div>'),
        ("lamp", '<div>灯；灯火</div>'),
        ("village", '<div>村庄；村落</div>'),
        ("happy", '<div>快乐的；幸福的</div>'),
        ("run", '<div>跑；奔跑</div>'),
        ("wood", '<div>树林；木材</div>'),
    ]
    p_a = make_stardict_group(out / "sd-a-src", "sd-ec-a", "自制英汉词典甲", sd_a_entries, seq="h", extra_syn=True)
    groups["stardict_a"] = {
        "format": "stardict", "name": "自制英汉词典甲", "dir": p_a.as_posix(),
        "files": sorted(x.name for x in p_a.iterdir() if x.is_file()),
        "lang": "en", "expect_ok": True, "provenance": "self-made CC0", "license": "CC0-1.0",
    }
    sd_b_entries = []
    # Long HTML payloads force entries to span multiple 128-byte DictZip chunks.
    for i in range(36):
        sd_b_entries.append((f"word{i:02d}", f"m{i:02d} 第{i:02d}号词义说明\u0001<div>词条 {i:02d} 附加<b>HTML</b>释义，长度填充用以跨 DictZip 分块：{('padding-' * 6)}</div>"))
    sd_b_entries += [
        ("brook", "山中小溪（第二本地词典乙）\u0001<div><b>乙库释义</b>：brook 为山间小溪，与甲库来源区分</div>"),
        ("creekbank", "溪岸（跨块测试词条）\u0001<div>跨块测试 <b>cross-chunk</b> 词条定义" + "附加说明" * 40 + "</div>"),
    ]
    p_b = make_stardict_group(out / "sd-b-src", "sd-ec-b-dz", "自制双字段英汉词典乙", sd_b_entries, seq="mh", dz=True, chlen=128)
    groups["stardict_b_dz"] = {
        "format": "stardict", "name": "自制双字段英汉词典乙", "dir": p_b.as_posix(),
        "files": sorted(x.name for x in p_b.iterdir() if x.is_file()),
        "lang": "en", "expect_ok": True, "provenance": "self-made CC0", "license": "CC0-1.0",
    }

    def copy_group(src: Path, dst_name: str, omit=(), mutate=None):
        dst = out / dst_name
        dst.mkdir(parents=True, exist_ok=True)
        for f in src.iterdir():
            if f.is_file() and f.name not in omit:
                (dst / f.name).write_bytes(f.read_bytes())
        if mutate:
            mutate(dst)
        return dst

    bad_missing = copy_group(p_a, "sd-bad-missing", omit={"sd-ec-a.dict"})
    groups["sd_bad_missing"] = {"format": "stardict", "dir": bad_missing.as_posix(),
                                "files": sorted(x.name for x in bad_missing.iterdir()), "expect_ok": False, "expect_code": "dict_missing_group", "provenance": "self-made CC0"}

    def bad_ifo_size(dst: Path):
        p = dst / "sd-ec-a.ifo"
        t = p.read_text("utf-8")
        t = t.replace(f"idxfilesize={sum(1 for _ in [])}", "idxfilesize=0")
        import re
        t = re.sub(r"idxfilesize=\d+", lambda m: f"idxfilesize={int(m.group(0).split('=')[1]) + 1}", t)
        p.write_text(t, encoding="utf-8")

    bad_idx = copy_group(p_a, "sd-bad-idxsize", omit={"sd-ec-a.syn"}, mutate=bad_ifo_size)
    groups["sd_bad_idx"] = {"format": "stardict", "dir": bad_idx.as_posix(),
                            "files": sorted(x.name for x in bad_idx.iterdir()), "expect_ok": False, "expect_code": "stardict_idx_mismatch", "provenance": "self-made CC0"}

    def bad_ifo_body(dst: Path):
        (dst / "sd-ec-a.ifo").write_text("StarDict's dict ifo file\nversion=3.0.0\nwordcount=3\nidxfilesize=1\nsametypesequence=h\n", encoding="utf-8")

    bad_ifo = copy_group(p_a, "sd-bad-ifo", omit={"sd-ec-a.syn"}, mutate=bad_ifo_body)
    groups["sd_bad_ifo"] = {"format": "stardict", "dir": bad_ifo.as_posix(),
                            "files": sorted(x.name for x in bad_ifo.iterdir()), "expect_ok": False, "expect_code": "stardict_ifo_invalid", "provenance": "self-made CC0"}

    # Unsupported containers (self-made headers/payloads).
    uns_root = out / "unsupported-src"
    slob_d = uns_root / "slob-sample"
    write_file(slob_d / "mini.slob", b"!-1SLOB" + b"\x00" * 64 + b"slob-body")
    groups["slob"] = {"format": "slob", "container": "slob", "dir": slob_d.as_posix(),
                      "files": ["mini.slob"], "expect_ok": False, "expect_code": "dict_container_unsupported", "expect_container": "slob", "provenance": "self-made CC0 SLOB magic header", "license": "CC0-1.0"}
    bgl_d = uns_root / "bgl-sample"
    write_file(bgl_d / "mini.bgl", b"\x12\x34\x00\x02" + b"\x00" * 60 + b"bgl-body")
    groups["bgl"] = {"format": "bgl", "container": "bgl", "dir": bgl_d.as_posix(),
                     "files": ["mini.bgl"], "expect_ok": False, "expect_code": "dict_container_unsupported", "expect_container": "bgl", "provenance": "self-made CC0 Babylon magic header", "license": "CC0-1.0"}
    yom_d = uns_root / "yomitan-sample"
    yom_d.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(yom_d / "yomitan-mini.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("index.json", json.dumps({"title": "自制 Yomitan 样本", "format": 3, "revision": "1"}))
        z.writestr("term_bank_1.json", json.dumps([["brook", "", "", [], 0, ["小溪"], 1, ""]]))
    groups["yomitan"] = {"format": "yomitan", "container": "yomitan", "dir": yom_d.as_posix(),
                         "files": ["yomitan-mini.zip"], "expect_ok": False, "expect_code": "dict_container_unsupported", "expect_container": "yomitan", "provenance": "self-made CC0 Yomitan v3 schema sample", "license": "CC0-1.0"}
    dd_d = uns_root / "dictd-sample"
    write_file(dd_d / "sample.index", b"brook\tAAA=\tKAA=\n")
    write_file(dd_d / "sample.dict.dz", b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff\x03\x00\x00\x00\x00\x00\x00\x00\x00")
    groups["dictd"] = {"format": "dictd", "container": "dictd", "dir": dd_d.as_posix(),
                       "files": sorted(x.name for x in dd_d.iterdir()), "expect_ok": False, "expect_code": "dict_container_unsupported", "expect_container": "dictd", "provenance": "self-made CC0 dictd layout sample", "license": "CC0-1.0"}
    rd_d = uns_root / "rdict-sample"
    write_file(rd_d / "plugin.rdict", b"RDICT-PLUGIN\x00\x01\x00sample")
    groups["rdict"] = {"format": "rdict", "container": "rdict", "dir": rd_d.as_posix(),
                       "files": ["plugin.rdict"], "expect_ok": False, "expect_code": "dict_container_unsupported", "expect_container": "rdict", "provenance": "self-made CC0 rdict plugin sample", "license": "CC0-1.0"}


def build_mdx_bytes(title: str, entries: list[tuple[str, str]], encrypted: str = "0", utf16: bool = False, split_key_blocks: int = 1, split_record_blocks: int = 1) -> bytes:
    enc_name = "UTF-16" if utf16 else "UTF-8"
    enc_flag = encrypted
    header_text = (
        f'<Dictionary GeneratedByEngineVersion="2.0" RequiredEngineVersion="2.0" Format="Html" '
        f'KeyCaseSensitive="No" StripKey="Yes" Encrypted="{enc_flag}" Encoding="{enc_name}" Title="{title}" Language="UTF-8"/>'
    )
    header_bytes = header_text.encode("utf-16-le") + b"\x00\x00"
    out = bytearray(struct.pack(">I", len(header_bytes)) + header_bytes)
    out.extend(struct.pack(">I", zlib.adler32(header_bytes) & 0xFFFFFFFF))

    # Order entries for key blocks.
    ents = sorted(entries, key=lambda kv: kv[0].lower())
    # Lay out records into record blocks by cumulative uncompressed offsets.
    rec_blobs = [val.encode("utf-8") for _, val in ents]
    offsets = []
    acc = 0
    for b in rec_blobs:
        offsets.append(acc)
        acc += len(b)
    global_offsets = offsets
    total_unp = acc

    # Partition keys into key blocks and record data into record blocks.
    nkb = max(1, split_key_blocks)
    kb_keys = [ents[i * len(ents) // nkb:(i + 1) * len(ents) // nkb] for i in range(nkb)]

    kb_packed_list = []
    kinfo_unp = bytearray()
    key_index = 0
    for bi, group in enumerate(kb_keys):
        kb_unp = bytearray()
        for w, _ in group:
            kb_unp.extend(struct.pack(">Q", global_offsets[key_index]))
            kb_unp.extend(w.encode("utf-8") + b"\x00")
            key_index += 1
        co = zlib.compress(bytes(kb_unp), 9)
        packed = b"\x02\x00\x00\x00" + struct.pack(">I", zlib.adler32(bytes(kb_unp)) & 0xFFFFFFFF) + co
        kb_packed_list.append(packed)
        first_k = group[0][0].encode("utf-8")
        last_k = group[-1][0].encode("utf-8")
        kinfo_unp.extend(struct.pack(">Q", len(group)))
        kinfo_unp.extend(struct.pack(">H", len(first_k)) + first_k + b"\x00")
        kinfo_unp.extend(struct.pack(">H", len(last_k)) + last_k + b"\x00")
        kinfo_unp.extend(struct.pack(">QQ", len(packed), len(kb_unp)))

    kb_all = b"".join(kb_packed_list)
    co_ki = zlib.compress(bytes(kinfo_unp), 9)
    ki_pack = b"\x02\x00\x00\x00" + struct.pack(">I", zlib.adler32(bytes(kinfo_unp)) & 0xFFFFFFFF) + co_ki
    if encrypted == "2":
        # Apply inverse of fast_decrypt (keystream XOR is symmetric because prev uses ciphertext bi):
        # decrypt: t = ror(bi,4) ^ prev_cipher ^ (i&0xff) ^ key[i%16]; prev_cipher = bi.
        # inverse: bi = t ^ prev_cipher ^ i ^ key -> plaintext byte p maps to cipher bi where
        # p = ror(bi,4) ^ prev ^ i ^ key -> ror(bi,4) = p ^ prev ^ i ^ key -> bi = rol(p ^ prev ^ i ^ key, 4).
        # keyin uses bytes 4..8 of ki_pack; compute key via hashlib? ripemd128 not in stdlib -> only use for test via openssl? Skip encrypt=2 writer here (probed externally with mini/mdict-en-en).
        raise ValueError("use external sample for encrypt=2")

    # Record blocks: chunk concatenated records by uncompressed byte ranges (unaligned cross-block).
    nrb = max(1, split_record_blocks)
    all_rec_bytes = b"".join(v.encode("utf-8") for _, v in ents)
    rec_packed_list = []
    unp_lens = []
    step = max(1, len(all_rec_bytes) // nrb)
    for off in range(0, len(all_rec_bytes), step):
        chunk = all_rec_bytes[off:off + step]
        co = zlib.compress(chunk, 6)
        packed_r = b"\x02\x00\x00\x00" + struct.pack(">I", zlib.adler32(chunk) & 0xFFFFFFFF) + co
        rec_packed_list.append(packed_r)
        unp_lens.append(len(chunk))
    rec_info_raw = b"".join(struct.pack(">QQ", len(p), u) for p, u in zip(rec_packed_list, unp_lens))
    rec_all_packed = b"".join(rec_packed_list)

    # Key header
    kh = struct.pack(">QQQQQ", nkb, len(ents), len(kinfo_unp), len(ki_pack), len(kb_all))
    out.extend(kh)
    out.extend(struct.pack(">I", zlib.adler32(kh) & 0xFFFFFFFF))
    out.extend(ki_pack)
    out.extend(kb_all)

    rh = struct.pack(">QQQQ", len(rec_packed_list), len(ents), len(rec_info_raw), len(rec_all_packed))
    out.extend(rh)
    out.extend(rec_info_raw)
    out.extend(rec_all_packed)
    return bytes(out)


def build_mdics(out: Path, groups: dict):
    # Build record payload list with a long cross-block entry and redirect entry.
    long_text = '<div class="long-entry">跨记录块测试释义-' + "A长B短C溪D流" * 4500 + '-END-MARKER</div>'
    entries = [
        ("meadow", '<div class="mdx-entry">草甸；牧场 <i>n.</i></div>'),
        ("meadow-field", "@@@LINK=meadow"),
        ("bank", '<div class="mdx-entry">河岸；溪畔</div>'),
        ("valley", '<div class="mdx-entry">山谷；溪谷</div>'),
        ("creeklet", '<div class="mdx-entry">小溪支流</div>'),
        ("longtest", long_text),
        ("zest", '<div class="mdx-entry">热情；风味</div>'),
        ("amber", '<div class="mdx-entry">琥珀；琥珀色</div>'),
        ("brook", '<div class="mdx-entry">MDX 库中的 brook：小溪（第三独立本地词典）</div>'),
    ]
    mdx_dir = out / "mdx-src"
    mdx_dir.mkdir(parents=True, exist_ok=True)
    mdx_bytes = build_mdx_bytes("自制 MDX 测试词典", entries, encrypted="0", split_key_blocks=2, split_record_blocks=3)
    (mdx_dir / "selfmade.mdx").write_bytes(mdx_bytes)
    groups["mdict_a"] = {
        "format": "mdict", "name": "自制 MDX 测试词典", "dir": mdx_dir.as_posix(),
        "files": ["selfmade.mdx"], "expect_ok": True, "provenance": "self-made CC0", "license": "CC0-1.0",
        "long_text_sha256": sha256_bytes(long_text.encode("utf-8")), "long_text_len": len(long_text.encode("utf-8")),
    }

    # Password-encrypted header flag negative.
    pass_dir = out / "mdx-pass-src"
    pass_dir.mkdir(parents=True, exist_ok=True)
    (pass_dir / "pass.mdx").write_bytes(build_mdx_bytes("口令加密拒绝样本", entries[:3], encrypted="3"))
    groups["mdx_pass"] = {"format": "mdict", "dir": pass_dir.as_posix(), "files": ["pass.mdx"],
                          "expect_ok": False, "expect_code": "mdx_encrypted_password", "provenance": "self-made CC0 (flag header only)", "license": "CC0-1.0"}

    # Corrupt MDX truncated.
    corrupt_dir = out / "mdx-corrupt-src"
    corrupt_dir.mkdir(parents=True, exist_ok=True)
    (corrupt_dir / "broken.mdx").write_bytes(mdx_bytes[:len(mdx_bytes) - 500])
    groups["mdx_corrupt"] = {"format": "mdict", "dir": corrupt_dir.as_posix(), "files": ["broken.mdx"],
                             "expect_ok": False, "expect_code": "mdx_block_corrupt", "provenance": "self-made CC0 truncated", "license": "CC0-1.0"}

    hdr_dir = out / "mdx-badhdr-src"
    hdr_dir.mkdir(parents=True, exist_ok=True)
    bad_hdr_bytes = bytearray(mdx_bytes)
    bad_hdr_bytes[12] ^= 0xFF
    (hdr_dir / "badhdr.mdx").write_bytes(bytes(bad_hdr_bytes))
    groups["mdx_bad_hdr"] = {"format": "mdict", "dir": hdr_dir.as_posix(), "files": ["badhdr.mdx"],
                             "expect_ok": False, "expect_code": "mdx_header_invalid", "provenance": "self-made CC0 bad header bytes", "license": "CC0-1.0"}

    # Loop @@@LINK= redirect.
    loop_dir = out / "mdx-loop-src"
    loop_dir.mkdir(parents=True, exist_ok=True)
    (loop_dir / "loop.mdx").write_bytes(build_mdx_bytes("重定向环测试", [("loopa", "@@@LINK=loopb"), ("loopb", "@@@LINK=loopa"), ("plain", "<div>普通词条</div>")], encrypted="0", split_key_blocks=1, split_record_blocks=1))
    groups["mdx_loop"] = {"format": "mdict", "dir": loop_dir.as_posix(), "files": ["loop.mdx"],
                          "expect_ok": True, "lookup_query": "loopa", "expect_lookup_code": "mdx_link_loop", "provenance": "self-made CC0", "license": "CC0-1.0"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, required=True)
    args = ap.parse_args()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    files: dict = {}
    groups: dict = {}
    build_books(out, files)
    build_dicts(out, groups)
    build_mdics(out, groups)
    manifest = {
        "schema": "reader017-fixtures/v1",
        "license": "CC0-1.0 self-made",
        "files": files,
        "dict_groups": groups,
        "constants": {"repeat_en": REPEAT_EN, "repeat_cn": REPEAT_CN},
    }
    (out / "assisted-fixtures.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote assisted fixtures:", out.as_posix(), "files=", len(files), "groups=", len(groups))


if __name__ == "__main__":
    main()
