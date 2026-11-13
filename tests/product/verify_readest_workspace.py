#!/usr/bin/env python3
"""verify_readest_workspace.py — READER-008 正式工作区/书库门（T-02 建立）。

统一入口（计划 §6，W-01～12 必需集）：

    python tests/product/verify_readest_workspace.py \\
        --profile vue|vm --auto-bin <固定 auto.exe> --out-dir <全新自有隔离> [--server rust|vm] [--port N] [--keep]

- W-01～12 在 REQUIRED 清单注册唯一 ID；0 选择/缺项/重复/GAP/FAIL/not_run
  一律非零；完整真实集合全 PASS 才 exit0。
- 数据/API 腿（T-02）：import-bytes 合法/拒绝对照、逐书结果、封面身份
  （字节 sha256 一致）、catalog 读写回环、坏数据具名拒绝 + 原件保留。
- UI 腿（T-03/04/06/07 闭合）：未闭合前诚实 not_run（exit 3）。
- 语料 = tests/product/gen_product_corpus.py 冻结语料（hash 可重算）。
- 当前生产者仍为数据/API腿；profile分别选取Rust/VM后端，UI必需叶继续not_run。
- 端口默认动态选择；显式占口立即非零，不接管他人实例。数据目录按profile独立。

退出码：0=全部必需用例通过；1=FAIL/GAP/缺项/重复；2=环境不可用；
       3=有用例 not_run（功能未闭合，不得冒充通过）。
"""
import argparse
import base64
import hashlib
import json
import os
import shutil
import socket
import stat
import struct
import subprocess
import sys
import time
import urllib.request
import zlib

from workspace_contract import (COHORT_FIELDS, REQUIRED_LEAVES, validate_cases,
                                validate_report)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PORT = 17827
BASE = f"http://127.0.0.1:{PORT}"
PROFILE = None
TOOLCHAIN_ROOT = ""
UI_TOOL = ""

RECORDS = []


def record(case, outcome, detail=""):
    """outcome ∈ PASS | FAIL | GAP | not_run（计划 §6 四态）。"""
    RECORDS.append({"case": case, "profile": PROFILE, "outcome": outcome, "detail": str(detail)[:240]})
    print(f"{outcome:8s} {case}" + (f" :: {str(detail)[:180]}" if detail else ""))


# ─────────────────────── W-01～12 必需用例清单（READER-008 §6） ───────────────────────

REQUIRED = {
    "W-01": {"data": True, "task": "T-00",
             "desc": "Readest 参考身份/隔离状态逐一采集（ref/ screens + runlog；锁屏期 S01 先行）"},
    "W-02": {"data": True, "task": "T-02/03",
             "desc": "真实多文件导入：合法/重复/坏书/不支持/取消，逐书结果 + original_path 登记 + 字节身份"},
    "W-03": {"data": True, "task": "T-02/04",
             "desc": "封面提取/替换/坏图 fallback + 元数据覆盖取消/保存 + 冷重启正确，源书指纹不改"},
    "W-04": {"data": True, "task": "T-03",
             "desc": "1000 metadata 网格/列表 + 检索/排序/筛选全库 oracle + 三态区分（UI 腿 T-03）"},
    "W-05": {"data": True, "task": "T-04",
             "desc": "分组/标签/阅读状态持久化 + 稳定 ID + 删组不删书 + 冷读回（UI 腿 T-04）"},
    "W-06": {"data": True, "task": "T-05",
             "desc": "过滤结果多选/全选、批移组/打标/标状态/移除恢复逐书结果（UI 腿 T-05）"},
    "W-07": {"data": False, "task": "T-06",
             "desc": "阅读工作区真实 UI 闭环（编辑/删除/回访/返回书架状态保留）——T-06"},
    "W-08": {"data": False, "task": "T-07",
             "desc": "两尺寸/键盘/IME/无障碍/geometry——T-07（真实输入会话）"},
    "W-09": {"data": True, "task": "T-07",
             "desc": "主题独立/宿主 family+mode 往返（含 solarized-light 回归面）——UI 腿 T-07"},
    "W-10": {"data": True, "task": "T-08",
             "desc": "catalog 坏/空/未知版本/写失败、批取消、缓存丢失重建——数据腿 T-02 起步"},
    "W-11": {"data": True, "task": "T-09",
             "desc": "全部参考状态视觉+交互判据对照——T-09（解锁会话）"},
    "W-12": {"data": True, "task": "T-09",
             "desc": "新旧双端门聚合 + 变异→还原——T-09"},
}


def parent_of(case):
    return case.split(".", 1)[0]


def aggregate(profile):
    # Exact required leaves, duplicate rejection, and per-profile identity.
    # The former root-presence rule accepted twelve invented PASS children.
    return validate_cases(RECORDS, profile)


# ─────────────────────── HTTP 助手 ───────────────────────

def http(method, path, body=None, timeout=60):
    url = BASE + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return None, str(e).encode()


def _unwrap(st, raw):
    """VM HTTP 对 str 返回值做 JSON 字符串封装（book_store.at 在册双层编码）——
    解析后若仍是 str 则再解一次。"""
    try:
        v = json.loads(raw.decode("utf-8", "replace"))
    except Exception:
        return {"_raw": (raw or b"")[:200].decode("utf-8", "replace")}
    for _ in range(2):
        if isinstance(v, str):
            try:
                v = json.loads(v)
            except Exception:
                break
    if not isinstance(v, dict):
        return {"_value": v}
    return v


def jget(path, timeout=60):
    st, raw = http("GET", path, timeout=timeout)
    return st, _unwrap(st, raw)


def jpost(path, body, timeout=120):
    st, raw = http("POST", path, body=body, timeout=timeout)
    return st, _unwrap(st, raw)


def wait(fn, deadline, step=1.5):
    t0 = time.monotonic()
    while time.monotonic() - t0 < deadline:
        try:
            if fn():
                return True
        except Exception:
            pass
        time.sleep(step)
    return False


# ─────────────────────── 语料 ───────────────────────

def ensure_corpus(out_dir):
    corpus_dir = os.path.join(out_dir, "corpus")
    if not os.path.exists(os.path.join(corpus_dir, "product-alpha.epub")):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", "product",
                            "gen_product_corpus.py"), "--out-dir", corpus_dir],
                           capture_output=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print(r.stdout[-400:], r.stderr[-400:])
            sys.exit(2)
    return corpus_dir


def tiny_png():
    """确定性 4x4 红色 PNG（封面替换测试用，非语料封面）。"""
    w = h = 4
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    row = b"\x00" + b"\xff\x00\x00" * w
    raw = row * h
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))



def cover_epub(out_dir):
    """确定性最小 EPUB（声明 cover-image → PNG）；008 W-03 专用，不动 007 语料。"""
    import zipfile
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    w = h = 6
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    row = b"\x00" + b"\x10\x40\x80" * w
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(row * h)) + chunk(b"IEND", b""))
    container = ("<?xml version=\"1.0\"?><container version=\"1.0\" "
                 "xmlns=\"urn:oasis:names:tc:opendocument:xmlns:container\">"
                 "<rootfiles><rootfile full-path=\"OEBPS/content.opf\" "
                 "media-type=\"application/oebps-package+xml\"/></rootfiles></container>")
    opf = ("<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
           "<package xmlns=\"http://www.idpf.org/2007/opf\" version=\"3.0\" unique-identifier=\"id\">"
           "<metadata xmlns:dc=\"http://purl.org/dc/elements/1.1/\">"
           "<dc:identifier id=\"id\">urn:uuid:12345678-0080-4008-8008-008000000008</dc:identifier>"
           "<dc:title>封面书甲</dc:title><dc:creator>作者乙</dc:creator>"
           "<meta property=\"dcterms:modified\">2026-11-05T00:00:00Z</meta></metadata>"
           "<manifest><item id=\"cover-image\" href=\"cover.png\" "
           "media-type=\"image/png\" properties=\"cover-image\"/>"
           "<item id=\"c1\" href=\"c1.xhtml\" media-type=\"application/xhtml+xml\"/>"
           "<item id=\"nav\" href=\"nav.xhtml\" media-type=\"application/xhtml+xml\" "
           "properties=\"nav\"/></manifest>"
           "<spine><itemref idref=\"c1\"/></spine></package>")
    c1 = ("<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
          "<html xmlns=\"http://www.w3.org/1999/xhtml\"><head><title>c1</title></head>"
          "<body><h1>封面书甲</h1><p>封面提取验证章。</p></body></html>")
    nav = ("<?xml version=\"1.0\" encoding=\"UTF-8\"?>"
           "<html xmlns=\"http://www.w3.org/1999/xhtml\"><head><title>nav</title></head>"
           "<body><nav epub:type=\"toc\" xmlns:epub=\"http://www.idpf.org/2007/ops\">"
           "<ol><li><a href=\"c1.xhtml\">封面书甲</a></li></ol></nav></body></html>")
    p = os.path.join(out_dir, "w03-cover.epub")
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container)
        z.writestr("OEBPS/content.opf", opf)
        z.writestr("OEBPS/c1.xhtml", c1)
        z.writestr("OEBPS/nav.xhtml", nav)
        z.writestr("OEBPS/cover.png", png)
    return p


def catalog_books_of(r):
    """catalog 响应 → books 列表（unwrap 形态兼容）。"""
    c = r.get("catalog")
    if isinstance(c, dict):
        return c.get("books", [])
    if isinstance(c, list):
        return c
    v = r.get("_value")
    if isinstance(v, dict):
        return v.get("books", [])
    return []


# ─────────────────────── W-02：导入族（数据/API 腿） ───────────────────────

def w02(out_dir, corpus_dir):
    alpha = os.path.join(corpus_dir, "product-alpha.epub")
    beta = os.path.join(corpus_dir, "product-beta.epub")
    bad = os.path.join(corpus_dir, "negative-malformed.epub")
    alpha_sha = hashlib.sha256(open(alpha, "rb").read()).hexdigest()

    # 合法 TXT（字节导入）
    txt_bytes = "W02 探针书：目录侧车字节导入链。".encode("utf-8")
    st, r = jpost("/api/library/import-bytes", {
        "name": "w02-probe.txt", "content_text": txt_bytes.decode("utf-8"),
        "author": "", "force": False})
    ok = st == 200 and r.get("code") == "ok" and r.get("book_id")
    record("W-02.import-txt", "PASS" if ok else "FAIL", f"st={st} code={r.get('code')}")
    txt_bid = r.get("book_id", "")

    # original_path 诚实登记 + 受管副本逐字一致
    st, bk = jget(f"/api/library/books/{txt_bid}")
    op = bk.get("original_path", "") if isinstance(bk, dict) else ""
    mp = bk.get("managed_path", "") if isinstance(bk, dict) else ""
    managed_ok = os.path.exists(mp) and open(mp, "rb").read() == txt_bytes
    record("W-02.original-path-label", "PASS" if op == "file:w02-probe.txt" else "FAIL",
           f"original_path={op!r}")
    record("W-02.managed-bytes", "PASS" if managed_ok else "FAIL", f"managed={mp!r}")

    # 文本通道对EPUB的具名拒绝 = 既有边界行为（988交付后，EPUB字节真实通道为
    # uploads传输套件：W-02.binary-transport-suite 叶由 verify_import_transport
    # gate生产）。本叶断言：content_text通道拒绝EPUB且不落假书。
    st, r = jpost("/api/library/import-bytes", {
        "name": "product-alpha.epub",
        "content_text": "binary-gap-probe",
        "author": "", "force": False}, timeout=60)
    refused = st == 200 and r.get("code") == "unsupported_bytes_epub" and not r.get("book_id")
    record("W-02.legacy-text-epub-refused", "PASS" if refused else "FAIL",
           f"named_refusal={refused} code={r.get('code')}（真实EPUB字节通道见"
           f"binary-transport-suite叶）")
    alpha_bid = ""
    # 路径导入腿：EPUB 经 /api/library/import（真实本机路径，vm/vue 通用）
    st, r = jpost("/api/library/import", {"path": alpha, "author": "", "force": False}, timeout=300)
    ok = st == 200 and r.get("code") == "ok"
    record("W-02.import-epub-path", "PASS" if ok else "FAIL", f"st={st} code={r.get('code')}")
    alpha_bid = r.get("book_id", "")
    st, bk = jget(f"/api/library/books/{alpha_bid}")
    mp = bk.get("managed_path", "") if isinstance(bk, dict) else ""
    mp_sha = hashlib.sha256(open(mp, "rb").read()).hexdigest() if mp and os.path.exists(mp) else ""
    record("W-02.epub-bytes-identity", "PASS" if mp_sha == alpha_sha else "FAIL",
           f"managed_sha={mp_sha[:16]}… src_sha={alpha_sha[:16]}…")

    # 重复（同内容再导 → duplicate，不产生第二本）
    st, r = jpost("/api/library/import", {"path": alpha, "author": "", "force": False}, timeout=300)
    dup = st == 200 and r.get("code") == "duplicate" and r.get("existing_id") == alpha_bid
    record("W-02.duplicate-refused", "PASS" if dup else "FAIL",
           f"code={r.get('code')} existing={r.get('existing_id', '')[:12]}")

    # 坏书拒绝（malformed container 经 web 通道 = EPUB 字节 GAP 具名拒绝；
    # malformed 结构性拒绝由路径导入腿 queue-per-book 覆盖 epub_invalid）
    st, r = jpost("/api/library/import-bytes", {
        "name": "negative-malformed.epub",
        "content_text": "binary-gap-probe",
        "author": "", "force": False})
    refused = st == 200 and r.get("code") == "unsupported_bytes_epub" and not r.get("book_id")
    record("W-02.malformed-refused", "PASS" if refused else "FAIL", f"code={r.get('code')}")

    # 不支持格式 / 路径成分 / 空 b64 具名拒绝
    st, r = jpost("/api/library/import-bytes", {"name": "x.pdf", "content_text": "xx", "author": "", "force": False})
    ok1 = r.get("code") == "unsupported"
    st, r = jpost("/api/library/import-bytes", {"name": "../evil.txt", "content_text": "xx", "author": "", "force": False})
    ok2 = r.get("code") == "invalid_path"
    st, r = jpost("/api/library/import-bytes", {"name": "e.txt", "content_text": "", "author": "", "force": False})
    ok3 = r.get("code") == "empty_file"
    record("W-02.named-refusals", "PASS" if (ok1 and ok2 and ok3) else "FAIL",
           f"unsupported={ok1} path-component={ok2} empty={ok3}")

    # 批队列（客户端逐书）：beta + 重复 alpha + 坏书 → 逐书结果
    results = []
    for nm, p in (("product-beta.epub", beta), ("product-alpha.epub", alpha),
                  ("negative-malformed.epub", bad)):
        st, r = jpost("/api/library/import", {"path": p, "author": "", "force": False}, timeout=300)
        results.append({"name": nm, "code": r.get("code"), "bid": r.get("book_id", "")})
    ok = (results[0]["code"] == "ok" and results[1]["code"] == "duplicate"
          and results[2]["code"] not in ("ok",))
    record("W-02.queue-per-book", "PASS" if ok else "FAIL",
           " | ".join(f"{x['name']}:{x['code']}" for x in results))
    return {"txt": txt_bid, "alpha": alpha_bid}


# ─────────────────────── W-03：封面/元数据（数据/API 腿） ───────────────────────

def w03(out_dir, corpus_dir, bids):
    alpha_bid = bids["alpha"]
    # EPUB 封面提取（008 自带封面书——007 冻结语料无声明封面，诚实 fallback）
    cov_book = cover_epub(out_dir)
    st, r = jpost("/api/library/import", {"path": cov_book, "author": "", "force": False}, timeout=120)
    cov_bid = r.get("book_id", "") if r.get("code") == "ok" else ""
    st, cat = jget("/api/library/catalog")
    entry = None
    for it in catalog_books_of(cat):
        if it.get("book_id") == cov_bid:
            entry = it
    has_cov = bool(entry and entry.get("cover"))
    cov_uri = entry.get("cover", "") if entry else ""
    st2, raw = http("GET", "/api/library/cover/" + cov_bid)
    record("W-03.epub-cover-extracted", "PASS" if has_cov else "FAIL", f"cover={cov_uri!r}")
    # 封面字节可取且为图（HTTP 200 + PNG 魔数）
    png_magic = raw[:4] == b"\x89PNG"
    record("W-03.cover-bytes", "PASS" if (has_cov and st2 == 200 and png_magic) else "FAIL",
           f"st={st2} magic_ok={png_magic} len={len(raw)}")
    cov_before = hashlib.sha256(raw).hexdigest() if st2 == 200 else ""

    # 用户封面替换（字节身份）
    png = tiny_png()
    png_path = os.path.join(out_dir, "user-cover.png")
    open(png_path, "wb").write(png)
    st, r = jpost("/api/library/catalog/cover", {"book_id": alpha_bid, "path": png_path, "op": "set"})
    set_ok = st == 200 and r.get("ok") and r.get("cover", "").endswith(".png")
    st2, raw2 = http("GET", "/api/library/cover/" + alpha_bid)
    ident = hashlib.sha256(raw2).hexdigest() == hashlib.sha256(png).hexdigest()
    record("W-03.user-cover-bytes", "PASS" if (set_ok and st2 == 200 and ident) else "FAIL",
           f"set={set_ok} st={st2} bytes_ident={ident}")

    # 坏类型拒绝（txt 当封面）+ 缺文件拒绝
    bad_path = os.path.join(out_dir, "not-image.txt")
    open(bad_path, "w").write("not an image")
    st, r = jpost("/api/library/catalog/cover", {"book_id": alpha_bid, "path": bad_path, "op": "set"})
    ok1 = st == 200 and not r.get("ok") and "不支持的封面类型" in r.get("error", "")
    st, r = jpost("/api/library/catalog/cover", {"book_id": alpha_bid, "path": os.path.join(out_dir, "missing.png"), "op": "set"})
    ok2 = st == 200 and not r.get("ok")
    record("W-03.cover-refusals", "PASS" if (ok1 and ok2) else "FAIL",
           f"bad-type={ok1} missing={ok2}")

    # 覆盖元数据保存/清除 + 源书记录不动
    st, r = jpost("/api/library/catalog/metadata", {"book_id": alpha_bid, "title": "覆盖题名甲", "author": "覆盖作者乙"})
    save_ok = st == 200 and r.get("ok")
    st, cat = jget("/api/library/catalog")
    entry = None
    for it in cat.get("catalog", {}).get("books", []):
        if it.get("book_id") == alpha_bid:
            entry = it
    saved = entry and entry.get("title_override") == "覆盖题名甲" and entry.get("author_override") == "覆盖作者乙"
    st, bk = jget(f"/api/library/books/{alpha_bid}")
    src_title = bk.get("title", "") if isinstance(bk, dict) else ""
    record("W-03.metadata-override", "PASS" if (save_ok and saved and src_title) else "FAIL",
           f"saved={saved} src_title={src_title[:20]!r}")
    # 清除（空串）+ 封面 clear
    st, r = jpost("/api/library/catalog/metadata", {"book_id": alpha_bid, "title": "", "author": ""})
    st, cat = jget("/api/library/catalog")
    entry = None
    for it in cat.get("catalog", {}).get("books", []):
        if it.get("book_id") == alpha_bid:
            entry = it
    cleared = entry and entry.get("title_override") == ""
    st, r = jpost("/api/library/catalog/cover", {"book_id": alpha_bid, "path": "", "op": "clear"})
    st2, raw3 = http("GET", "/api/library/cover/" + alpha_bid)
    record("W-03.override-clear-cover-clear", "PASS" if (cleared and st2 == 404) else "FAIL",
           f"cleared={cleared} cover_st={st2}")
    # 源书 source_hash/原件不动
    st, bk = jget(f"/api/library/books/{alpha_bid}")
    mp = bk.get("managed_path", "") if isinstance(bk, dict) else ""
    still = hashlib.sha256(open(mp, "rb").read()).hexdigest() if mp and os.path.exists(mp) else ""
    alpha_sha = hashlib.sha256(open(os.path.join(corpus_dir, "product-alpha.epub"), "rb").read()).hexdigest()
    record("W-03.source-untouched", "PASS" if still == alpha_sha else "FAIL",
           f"managed_sha={still[:16]}…")


# ─────────────────────── W-10（catalog 数据腿：坏数据/兼容） ───────────────────────

def w10(out_dir):
    data_dir = os.path.join(out_dir, "reader-data-" + PROFILE)
    cp = os.path.join(data_dir, "library-catalog.json")

    # ── round59 r4（§12.1.2）：W-10 后四腿——须在书仍在册时先跑
    # （trio 的 recovery 会以空 books 收尾），trio 保持殿后不改序。 ──
    prefs_body = {"view_mode": "grid", "sort_by": "title", "asc": True,
                  "filter_status": "all", "filter_format": "all",
                  "filter_group": "", "query": ""}
    try:
        st, r = jget("/api/library/books")
        all_books = (r.get("books") or []) if isinstance(r, dict) else []
        n_books = len(all_books)
        pick = next((b for b in all_books
                     if os.path.exists(str(b.get("original_path", "")))), None)
        require_pick = pick is not None
        bid = str(pick["book_id"]) if pick else ""
        u_named = u_kept = u_refused = u_restored = False
        if require_pick:
            # ── W-10.unknown-version-preserved：真数据面专腿（corrupt腿为
            # 空库version:9）——现网catalog改version=99：具名拒绝+字节逐字
            # 保留+prefs写拒绝+原样还原恢复。 ──
            orig = open(cp, "rb").read()
            doc = json.loads(orig.decode("utf-8"))
            doc["version"] = 99
            mut = json.dumps(doc, ensure_ascii=False)
            open(cp, "w", encoding="utf-8").write(mut)
            st, r = jget("/api/library/catalog")
            u_named = st == 200 and isinstance(r, dict) and not r.get("ok") \
                and "version" in str(r.get("error", ""))
            u_kept = open(cp, "rb").read() == mut.encode("utf-8")
            st, r = jpost("/api/library/catalog/prefs", prefs_body)
            u_refused = st == 200 and isinstance(r, dict) and not r.get("ok")
            after_bytes = open(cp, "rb").read()
            u_kept2 = after_bytes == mut.encode("utf-8")
            open(cp, "w", encoding="utf-8").write(orig.decode("utf-8"))
            st, r = jget("/api/library/catalog")
            u_restored = st == 200 and isinstance(r, dict) and r.get("ok")
            uv_ok = u_named and u_kept and u_refused and u_kept2 and u_restored
            record("W-10.unknown-version-preserved",
                   "PASS" if uv_ok else "FAIL",
                   f"named={u_named} kept={u_kept} write_refused={u_refused} "
                   f"kept_after_write={u_kept2} restored={u_restored}")

            # ── W-10.write-failure-preserved：sidecar只读→prefs写具名拒绝+
            # 字节不变+GET仍真数据（错误不变假空库）+.bak备份在册+恢复权限后
            # 写成功（008 oracle：写失败前后catalog/原件/注释hash不变）。 ──
            before = open(cp, "rb").read()
            os.chmod(cp, stat.S_IREAD)
            # 幂等写抑制（17e6b62）会短路同值prefs——用不同值逼出真实写路径
            wf_prefs = dict(prefs_body, view_mode="list", sort_by="recent",
                            asc=False, query="w10-write-failure")
            st, r = jpost("/api/library/catalog/prefs", wf_prefs)
            wf_err = str((r or {}).get("error", (r or {}).get("message", "")))[:60] if isinstance(r, dict) else ""
            wf_refused = (st != 200 or not (isinstance(r, dict) and r.get("ok"))) and wf_err != ""
            wf_kept = open(cp, "rb").read() == before
            st, r = jget("/api/library/catalog")
            wf_read_ok = st == 200 and isinstance(r, dict) and r.get("ok")
            st, r = jget("/api/library/books")
            wf_not_empty = len((r.get("books") or []) if isinstance(r, dict) else []) == n_books
            wf_bak = os.path.exists(cp + ".bak")
            os.chmod(cp, stat.S_IREAD | stat.S_IWRITE)
            st, r = jpost("/api/library/catalog/prefs", prefs_body)
            wf_recovered = st == 200 and isinstance(r, dict) and r.get("ok")
            record("W-10.write-failure-preserved",
                   "PASS" if (wf_refused and wf_kept and wf_read_ok and wf_not_empty and wf_recovered) else "FAIL",
                   f"refused={wf_refused} err={wf_err!r} kept={wf_kept} read_ok={wf_read_ok} "
                   f"not_fake_empty={wf_not_empty} bak={wf_bak} recovered={wf_recovered}")

            # ── W-10.original-annotation-identities：v1锚（live_para裸切+trim
            # 语义镜像）create→无关catalog写（prefs+同册metadata覆盖）前后：
            # 注集合快照恒等+注文件磁盘hash恒等（008 oracle：注释hash不变）。 ──
            st, r = jget(f"/api/library/chapter?book_id={bid}&number=1")
            ch = r if isinstance(r, dict) else {}
            body = str(ch.get("body", ""))
            paras = body.split("\n")
            pi = next((i for i, ln in enumerate(paras) if ln.strip()), -1)
            quote = paras[pi].strip()[:24] if pi >= 0 else ""
            st, r = jpost("/api/library/annotations", {
                "book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight",
                "chapter_number": 1, "para_idx": pi, "occurrence": 1,
                "comment": "W-10 identity probe", "tags_json": "[\"w10\"]",
                "quote": quote, "locator_json": ""}, timeout=120)
            ann_cnt = (r or {}).get("count", 0) if isinstance(r, dict) else 0
            created = isinstance(r, dict) and r.get("ok") and ann_cnt >= 1
            ann_file = os.path.join(data_dir, "annotations", bid + ".json")
            h0 = hashlib.sha256(open(ann_file, "rb").read()).hexdigest() if os.path.exists(ann_file) else ""
            st, r = jget(f"/api/library/annotations?book_id={bid}")
            snap0 = json.dumps(r, ensure_ascii=False, sort_keys=True)
            jpost("/api/library/catalog/prefs", prefs_body)
            jpost("/api/library/catalog/metadata", {"book_id": bid, "title": "W-10扰动题名", "author": "w10"})
            st, r = jget(f"/api/library/annotations?book_id={bid}")
            snap1 = json.dumps(r, ensure_ascii=False, sort_keys=True)
            h1 = hashlib.sha256(open(ann_file, "rb").read()).hexdigest() if os.path.exists(ann_file) else ""
            ann_err = str((r or {}).get("error", (r or {}).get("message", "")))[:80] if isinstance(r, dict) else ""
            record("W-10.original-annotation-identities",
                   "PASS" if (bool(created) and snap0 == snap1 and h0 == h1) else "FAIL",
                   f"created={bool(created)} ann_count={ann_cnt} ann_err={ann_err!r} anchor_pi={pi} "
                   f"set_identical={snap0 == snap1} file_identical={h0 == h1}")

            # ── W-10.cache-loss-rebuild（殿后：meta删除对该册终结）——meta
            # 边车=章解析缓存（读路径不重解析，library.at:341/499 设计注记），
            # 丢失→toc诚实降级"[]"（不造假索引）+库册数/读完好；重建路径=同源
            # force重导入（产品无静默重建——dedup拒原书，force产独立新册，meta
            # 边车重建且同源toc一致）。 ──
            st, r = jget(f"/api/library/books/{bid}/toc")
            toc0 = json.dumps(r, ensure_ascii=False, sort_keys=True)
            sidecars = [os.path.join(data_dir, bid + ".meta.json"),
                        os.path.join(data_dir, bid + ".epubmeta.json")]
            sidecar = next((p2 for p2 in sidecars if os.path.exists(p2)), "")
            had_meta = bool(sidecar)
            if had_meta:
                os.remove(sidecar)
            st, r = jget(f"/api/library/books/{bid}/toc")
            toc1v = r.get("_value") if isinstance(r, dict) and "_value" in r else r
            degraded = had_meta and toc1v in ([], "[]", "")
            st, r = jget("/api/library/catalog")
            lib_intact = st == 200 and isinstance(r, dict) and r.get("ok")
            st, r = jget("/api/library/books")
            lib_count_kept = len((r.get("books") or []) if isinstance(r, dict) else []) == n_books
            src = str(pick.get("original_path", ""))
            st, r = jpost("/api/library/import", {"path": src, "author": "", "force": True}, timeout=300)
            new_bid = str((r or {}).get("book_id", "")) if isinstance(r, dict) else ""
            rebuilt_meta = bool(new_bid) and any(
                os.path.exists(os.path.join(data_dir, new_bid + sfx))
                for sfx in (".meta.json", ".epubmeta.json"))
            st, r = jget(f"/api/library/books/{new_bid}/toc") if new_bid else (0, None)
            toc2 = json.dumps(r, ensure_ascii=False, sort_keys=True)
            record("W-10.cache-loss-rebuild",
                   "PASS" if (degraded and lib_intact and lib_count_kept and rebuilt_meta and toc2 == toc0) else "FAIL",
                   f"had_meta={had_meta} honest_degrade={degraded} lib_intact={lib_intact} "
                   f"count_kept={lib_count_kept} force_reimport_meta={rebuilt_meta} "
                   f"toc_rebuilt_match={toc2 == toc0}")
        else:
            for case in ("W-10.unknown-version-preserved", "W-10.write-failure-preserved",
                         "W-10.original-annotation-identities", "W-10.cache-loss-rebuild"):
                record(case, "FAIL", "no book with on-disk original_path to anchor the legs")
    except Exception as w10exc:
        for case in ("W-10.unknown-version-preserved", "W-10.write-failure-preserved",
                     "W-10.original-annotation-identities", "W-10.cache-loss-rebuild"):
            if not any(rec["case"] == case for rec in RECORDS):
                record(case, "FAIL", f"first failure: {w10exc!r}"[:240])

    # 未知版本/坏 JSON 具名拒绝 + 原件保留 + 服务不写
    st, r = jget("/api/library/catalog")
    ok0 = st == 200 and r.get("ok")
    open(cp, "w", encoding="utf-8").write('{"version":9,"groups":[],"books":[],"prefs":{}}')
    st, r = jget("/api/library/catalog")
    named = st == 200 and not r.get("ok") and "version" in r.get("error", "")
    kept = open(cp, encoding="utf-8").read() == '{"version":9,"groups":[],"books":[],"prefs":{}}'
    st, r = jpost("/api/library/catalog/prefs", {"view_mode": "list", "sort_by": "title", "asc": True,
                                                 "filter_status": "all", "filter_format": "all",
                                                 "filter_group": "", "query": ""})
    refused = st == 200 and not r.get("ok")
    kept2 = open(cp, encoding="utf-8").read() == '{"version":9,"groups":[],"books":[],"prefs":{}}'
    record("W-10.corrupt-named-refusal", "PASS" if (ok0 and named and kept and refused and kept2) else "FAIL",
           f"default_ok={ok0} named={named} kept={kept} write_refused={refused} kept_after_write={kept2}")
    # 空文件 = 损坏具名
    open(cp, "w", encoding="utf-8").write("")
    st, r = jget("/api/library/catalog")
    ok_empty = st == 200 and not r.get("ok") and "为空" in r.get("error", "")
    record("W-10.empty-file-named", "PASS" if ok_empty else "FAIL", f"err={r.get('error', '')[:40]!r}")
    # 修复（合法文档）→ 服务恢复
    good = json.dumps({"version": 1, "groups": [], "books": [], "prefs": {
        "view_mode": "grid", "sort_by": "title", "sort_asc": True, "filter_status": "all",
        "filter_format": "all", "filter_group": "", "query": ""}}, ensure_ascii=False)
    open(cp, "w", encoding="utf-8").write(good)
    st, r = jget("/api/library/catalog")
    recovered = st == 200 and r.get("ok")
    record("W-10.recovery-after-fix", "PASS" if recovered else "FAIL", f"ok={r.get('ok')}")
    return {"catalog_path": cp, "data_dir": data_dir}


# ─────────────────────── 永久门叶生产者（T-03）：独立执行冻结gate，按显式映射回填必需叶 ───────────────────────
# 每个映射表项对应gate源码里的真实断言（见各verify_*.py）；gate缺case/非PASS/未运行
# → 对应叶FAIL。不得静默not_run、不得沿用旧成绩、不得以计算腿冒充UI腿。

GATE_VIEW_PIPELINE_MAP = {
    # verify_library_view_pipeline.py：真实1000件夹具+生产libview纯函数在VM/Rust服务
    # 中执行，ordered book_id 全序列与独立Python自然token oracle逐一相等。
    # scenario 顺序由源码决定：sort×asc 6种（title/imported/recent）→7查询→组合。
    'scenario-0': ['W-04.natural-title-asc'],
    'scenario-1': ['W-04.natural-title-desc'],
    'scenario-2': ['W-04.added-asc'],
    'scenario-3': ['W-04.added-desc'],
    'scenario-4': ['W-04.recent-asc'],
    'scenario-5': ['W-04.recent-desc'],
    'scenario-6': ['W-04.query-full-oracle'],
    'scenario-7': ['W-04.stable-same-title'],
    'scenario-8': ['W-04.query-full-oracle'],
    'scenario-9': ['W-04.query-full-oracle'],
    'scenario-10': ['W-04.query-full-oracle'],
    'scenario-11': ['W-04.no-match'],
    'scenario-12': ['W-04.no-match'],
    'scenario-13': ['W-04.combined-filter'],
}

GATE_READ_CONTRACT_MAP = {
    # verify_library_read_contract.py：canonical/版本/变异/恢复控制后，真实生成1000件
    # 合法夹具并经生产服务实际读取：全1000唯一book_id集合 + 第0/499/999章冷读回 +
    # 全1000原件与metadata复验。actual-1000-index/actual-chapter-*为夹具合法性与
    # 服务端真实读回的断言 → W-04.valid-1000-fixture。
    'actual-1000-index': ['W-04.valid-1000-fixture'],
    'actual-chapter-0': ['W-04.valid-1000-fixture'],
    'actual-chapter-499': ['W-04.valid-1000-fixture'],
    'actual-chapter-999': ['W-04.valid-1000-fixture'],
}

GATE_CACHED_VIEW_MAP = {
    # verify_cached_library_view.py：真实1000件+生产缓存/分页纯函数在VM服务执行。
    # page-low/high-clamped与page-2..21=21页全导航夹紧断言 → page-boundaries。
    'page-low-clamped': ['W-04.page-boundaries'],
    'page-high-clamped': ['W-04.page-boundaries'],
    'empty-library': ['W-04.empty-library'],
    # 坏库/坏目录/缓存缺失/损坏/截断均具名拒绝并恢复 → load-error。
    'bad-library-restored': ['W-04.load-error'],
    'bad-catalog-restored': ['W-04.load-error'],
    'cache-missing-restored': ['W-04.load-error'],
    'cache-corrupt-restored': ['W-04.load-error'],
    'cache-truncated-restored': ['W-04.load-error'],
}
GATE_BULK_MAP = {
    # verify_catalog_bulk_contract.py：193选中批量状态、标签/组增删、
    # 混合存在/缺失逐书失败、稀疏重复、孤儿项、坏/未知catalog/坏index/备份写失败
    # 拒写并恢复 → W-06数据腿。touch-opened暂不映射（见unmapped清单）。
    'status-193': ['W-06.batch-status'],
    'tags-add-remove': ['W-06.batch-tag'],
    'groups-add-remove-set': ['W-06.batch-group'],
    'mixed-existing-missing': ['W-06.batch-failure-recovery'],
    'duplicate-sparse': ['W-06.batch-failure-recovery'],
    'orphan-not-updated': ['W-06.batch-failure-recovery'],
    'bad-catalog-restored': ['W-06.batch-failure-recovery'],
    'unknown-catalog-restored': ['W-06.batch-failure-recovery'],
    'bad-index-restored': ['W-06.batch-failure-recovery'],
    'backup-failure-restored': ['W-06.batch-failure-recovery'],
}
GATE_TRANSPORT_MAP = {
    # verify_import_transport.py：30场景真实两端传输套件（含EPUB字节上传/取消/
    # 越界/票据/损坏/孤儿回收/封面三格式）→ 声明叶binary-transport-suite整族。
    'txt': ['W-02.binary-transport-suite'],
    'markdown': ['W-02.binary-transport-suite'],
    'epub': ['W-02.binary-transport-suite'],
    'duplicate': ['W-02.binary-transport-suite'],
    'bad_utf8': ['W-02.binary-transport-suite'],
    'bad_epub': ['W-02.binary-transport-suite'],
    'begin_rejections': ['W-02.binary-transport-suite'],
    'book_wire_limit': ['W-02.binary-transport-suite'],
    'cover_wire_limit': ['W-02.binary-transport-suite'],
    'size_mismatch': ['W-02.binary-transport-suite'],
    'cancel_pending': ['W-02.binary-transport-suite'],
    'cancel_received': ['W-02.binary-transport-suite'],
    'cancel_inflight': ['W-02.binary-transport-suite'],
    'disconnect': ['W-02.binary-transport-suite'],
    'ticket_reuse': ['W-02.binary-transport-suite'],
    'unknown_handle': ['W-02.binary-transport-suite'],
    'corrupt_ticket': ['W-02.binary-transport-suite'],
    'corrupt_bytes': ['W-02.binary-transport-suite'],
    'expiry': ['W-02.binary-transport-suite'],
    'cover_png': ['W-02.binary-transport-suite'],
    'cover_jpeg': ['W-02.binary-transport-suite'],
    'cover_webp': ['W-02.binary-transport-suite'],
    'cover_bad_magic': ['W-02.binary-transport-suite'],
    # round48接线：cover写失败恢复=具名拒绝+旧封面字节/catalog双保持+备份还原
    # （set与clear两路径均断言，合取映射）
    'cover_catalog_write_failure': ['W-02.binary-transport-suite',
                                    'W-03.cover-write-recovery'],
    'cover_clear_write_failure': ['W-02.binary-transport-suite',
                                  'W-03.cover-write-recovery'],
    'cover_clear': ['W-02.binary-transport-suite'],
    'book_size_boundary': ['W-02.binary-transport-suite'],
    'cover_size_boundary': ['W-02.binary-transport-suite'],
    'cancel_late_receive': ['W-02.binary-transport-suite'],
    # round48接线：inflight取消=真实receiving态观察+中途cancel+防伪提交+
    # 原件/staging双保持（verify_import_transport源码语义精确同构）
    'cancel_inflight': ['W-02.binary-transport-suite', 'W-02.inflight-cancel'],
    'orphan_expiry': ['W-02.binary-transport-suite'],
}

GATE_UI_VM_MAP = {
    # verify_workspace_ui_vm.py：原生真实会话UI腿（W-04显示/预算 + W-05分组标签
    # 状态持久化/稳定ID/删组不删书/冷重启身份 + W-06选择/批量跨页全选/取消/
    # 移除恢复，T-03/T-04/T-05）。'$exit'为会话退出探针，不映射必需叶。
    'cold-load-budget': ['W-04.cold-load-budget'],
    'grid-full-library': ['W-04.grid-full-library'],
    'list-full-library': ['W-04.list-full-library'],
    'warm-query-budget': ['W-04.warm-query-budget'],
    'warm-sort-budget': ['W-04.warm-sort-budget'],
    'warm-filter-budget': ['W-04.warm-filter-budget'],
    'group-create-rename': ['W-05.group-create-rename'],
    'membership': ['W-05.membership'],
    'tags-state': ['W-05.tags-state'],
    'restart-identities': ['W-05.restart-identities'],
    'group-delete-keeps-books': ['W-05.group-delete-keeps-books'],
    'select-filtered-all-pages': ['W-06.select-filtered-all-pages'],
    'batch-remove-restore': ['W-06.batch-remove-restore'],
    'batch-cancel': ['W-06.batch-cancel'],
    'real-selection-save': ['W-07.real-selection-save'],
    'edit-revisit': ['W-07.edit-revisit'],
    'delete-revisit': ['W-07.delete-revisit'],
    'save-reselect': ['W-07.save-reselect'],
    'return-library-preserves-state': ['W-07.return-library-preserves-state'],
    'reading-shell-theme-independent': ['W-09.reading-shell-theme-independent'],
    'theme-restart': ['W-09.theme-restart'],
    # W-08 UI腿（round59/60起）：AX窗口身份+系统树/两尺寸geometry精确rect/
    # 键盘TAB通道；ime-composition=环境域具名（ui-vm门如实落FAIL/PASS）。
    'system-accessibility': ['W-08.system-accessibility'],
    'wide-geometry': ['W-08.wide-geometry'],
    'narrow-geometry': ['W-08.narrow-geometry'],
    'wide-keyboard-focus': ['W-08.wide-keyboard-focus'],
    'narrow-keyboard-focus': ['W-08.narrow-keyboard-focus'],
    'ime-composition': ['W-08.ime-composition'],
}
# W-11 状态矩阵（S01~S12 × wide/narrow × light/dark）：ui-vm门以
# 'S{n:02d}-{width}-{mode}'为case名如实落四态；域阻塞叶（宿主dark/picker/
# 投影）按门内具名pending落FAIL，不静默not_run。
for _s in range(1, 13):
    for _w in ('wide', 'narrow'):
        for _m in ('light', 'dark'):
            GATE_UI_VM_MAP[f'S{_s:02d}-{_w}-{_m}'] = [f'W-11.S{_s:02d}-{_w}-{_m}']

GATE_PRODUCERS = [
    dict(name='view-pipeline', script='verify_library_view_pipeline.py',
         server_arg=True, toolchain=False, case_map=GATE_VIEW_PIPELINE_MAP),
    dict(name='read-contract', script='verify_library_read_contract.py',
         server_arg=True, toolchain=True, case_map=GATE_READ_CONTRACT_MAP),
    dict(name='cached-view', script='verify_cached_library_view.py',
         server_arg=False, toolchain=False, case_map=GATE_CACHED_VIEW_MAP),
    dict(name='bulk-contract', script='verify_catalog_bulk_contract.py',
         server_arg=True, toolchain=True, case_map=GATE_BULK_MAP),
    dict(name='transport', script='verify_import_transport.py',
         server_arg=True, toolchain=True, case_map=GATE_TRANSPORT_MAP),
    dict(name='ui-vm', script='verify_workspace_ui_vm.py',
         server_arg=False, toolchain=False, case_map=GATE_UI_VM_MAP, profiles=('vm',),
         extra_args=lambda: ['--ui-tool', UI_TOOL]),
    # 旧门整门叶（2026-11-09 cohort修复轮接线，52d2054/19b4d78/d24a288/
    # 8f9d33b）：007 EPUB门vm档（数据/资源/迁移族在009 cohort绿，UI族=
    # CDP工具链域GAP具名，P-02资产两腿/P-09旧例两case/P-12证据年龄FAIL）
    # + 059主题合同门vm腿（FB具名拒绝/FR重开采纳绿；F腿派生哨兵+导航
    # =069派发域具名）。整门exit0才PASS——旧门未收敛=叶如实FAIL。
    dict(name='epub-gate-vm', script='verify_epub_product.py',
         server_arg=False, toolchain=False, case_map={},
         whole_gate_leaf='W-12.epub-gate',
         extra_args=lambda: ['--profile', 'vm']),
    # 旧读门vue档（2026-11-09 round43接线）：verify_epub_product vue轨=
    # 007旧读界面（vue全绿面：ui-mount/product-ui/footnote/search-jump等
    # playwright真实UI；round43 epub-gate-vue-01实测 29 PASS/3 FAIL）。
    # 整门exit0才PASS——P-03.reflow-selection/P-04.ui-create两真实选区域
    # FAIL=具名产品面，待诊断修复后转绿。
    dict(name='epub-gate-vue', script='verify_epub_product.py',
         server_arg=False, toolchain=False, case_map={},
         whole_gate_leaf='W-12.old-reader-gate',
         extra_args=lambda: ['--profile', 'vue']),
    # PLAN-082: native-only picker producer uses ordinary FileDialog controls.
    # The cross-profile aggregate retains the same eight native leaves; Vue
    # File/byte authorization is checked by its existing browser/transport gates.
    # No human picker waits, direct import writes or synthetic accepted events.
    dict(name='picker-gate', script='picker_session.py',
         server_arg=False, toolchain=False,
         case_map={'picker-mixed-batch': ['W-02.picker-mixed-batch'],
                   'small-batch-budget': ['W-02.small-batch-budget'],
                   'picker-duplicate-bad': ['W-02.picker-duplicate-bad'],
                   'picker-cancel': ['W-02.picker-cancel'],
                   'picker-png': ['W-03.picker-png'],
                   'picker-jpg': ['W-03.picker-jpeg'],
                   'picker-webp': ['W-03.picker-webp'],
                   'picker-cancel-w03': ['W-03.picker-cancel']}),
    # W-01 参考绑定腿（round57）：008 已闭参考物料（ref/ 23→26张点名牌架 +
    # Readest v0.12.16 双算sha + v4隔离 + 离线采集）对本 cohort 的再核验。
    # 纯文件核验：身份=二进制sha/尺寸+屏册精确点名；隔离=fs_scope锁portable+
    # 零用户路径泄露；离线=updater双端点采集期失败。无UI无桌面依赖。
    dict(name='w01-gate', script='verify_reference_collection.py',
         server_arg=False, toolchain=False,
         case_map={'reference-identity': ['W-01.reference-identity'],
                   'reference-isolation': ['W-01.reference-isolation'],
                   'reference-offline': ['W-01.reference-offline']}),
    # W-03 metadata×2 UI腿（round57）：详情页编辑模态全MCP驱动（无OS对话框、
    # 无人工等待）——取消=题名/作者/受管字节零变化；保存=q冷重启(exit0)后
    # catalog override在册+详情页渲染有效题名+受管字节不动。oracle 独立读。
    dict(name='metadata-gate', script='verify_metadata_ui.py',
         server_arg=False, toolchain=False,
         case_map={'metadata-edit-cancel': ['W-03.metadata-edit-cancel'],
                   'metadata-save-restart': ['W-03.metadata-save-restart']}),
    # W-09壳侧宿主面接线（round48）：宿主family×mode矩阵（F=solarized/dark
    # follow壳哨兵、FR=Auto/dark重开、SL=solarized/light含像素±2）→
    # host-family-mode-roundtrip；SL→solarized-light。F-derive（阅读派生
    # 哨兵=auto-ui种子链域）独立成case不映射，失败可见不洗白。
    dict(name='theme-gate', script=os.path.join('..', 'test_059_theme.py'),
         server_arg=False, toolchain=False,
         case_map={'F': ['W-09.host-family-mode-roundtrip'],
                   'FR': ['W-09.host-family-mode-roundtrip'],
                   'SL': ['W-09.host-family-mode-roundtrip',
                          'W-09.solarized-light']},
         whole_gate_leaf='W-12.theme-gate',
         extra_env=lambda: {'T59_LEGS': 'F,FB,FR,SL'}),
]


def run_gate_producers(out_dir, auto_bin, server):
    """逐个独立执行冻结gate（自带服务/夹具/finally清理），解析results并映射必需叶。

    gate以子进程运行于 <out>/gates/<name>/；任何非零退出/缺case/非PASS都使映射叶FAIL。
    gate级状态进报告meta（不进RECORDS——RECORDS只承载声明的必需叶）。
    """
    gates_dir = os.path.join(out_dir, "gates")
    os.makedirs(gates_dir, exist_ok=False)
    gate_meta = {}
    for spec in GATE_PRODUCERS:
        name = spec["name"]
        if spec.get("profiles") and PROFILE not in spec["profiles"]:
            continue
        gout = os.path.join(gates_dir, name)
        cmd = [sys.executable, os.path.join(HERE, spec["script"]),
               "--auto-bin", auto_bin, "--out-dir", gout]
        if spec["server_arg"]:
            cmd += ["--server", server]
        if spec["toolchain"]:
            cmd += ["--toolchain-root", TOOLCHAIN_ROOT]
        for extra in spec.get("extra_args", lambda: [])():
            cmd += [extra]
        genv = dict(os.environ, AUTO_UI_TOOL_BIN=UI_TOOL)
        _ee = spec.get("extra_env", {})
        genv.update(_ee() if callable(_ee) else _ee)
        began = time.monotonic()
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                                  timeout=1800, env=genv)
        except subprocess.TimeoutExpired:
            proc = None
        elapsed = time.monotonic() - began
        # 逐case真值解析：门含具名pending（环境/域阻塞）时整体必非零，
        # 若仅exit==0才解析会把绿case一并误标FAIL（baseline-04实证：
        # grid/warm/S01绿叶被误杀）。改为results.json在场即逐case映射；
        # 门整体退出码仍入gate_meta，缺case/超时/无results仍全FAIL。
        cases = {}
        if proc is not None:
            res_path = os.path.join(gout, "results.json")
            if os.path.exists(res_path):
                with open(res_path, encoding="utf-8") as f:
                    gate_res = json.load(f)
                raw = gate_res.get("results", gate_res.get("records", []))
                if isinstance(raw, dict):
                    cases = {k: v.get("outcome") for k, v in raw.items()
                             if isinstance(v, dict)}
                else:
                    cases = {item.get("case"): item.get("outcome") for item in raw}
        mapped = {}
        for case_id, leaves in spec["case_map"].items():
            for leaf in leaves:
                mapped.setdefault(leaf, []).append((case_id, cases.get(case_id)))
        for leaf, pairs in sorted(mapped.items()):
            failed = [c for c, o in pairs if o != "PASS"]
            record(leaf, "PASS" if not failed else "FAIL",
                   f"gate={name} cases={len(pairs)} failed_cases={failed} elapsed={elapsed:.1f}s")
        unmapped = sorted(set(cases) - set(spec["case_map"])
                          - {"unicode-fold", "execution", "exit"})
        gate_meta[name] = dict(exit=(proc.returncode if proc is not None else "timeout"),
                               cases=len(cases), elapsed_seconds=round(elapsed, 1),
                               mapped_leaves=sorted(mapped), unmapped_cases=unmapped)
        if spec.get("whole_gate_leaf"):
            # 旧门整门叶：旧oracle的门语义=整体判定（严格聚合器自身exit码），
            # 非逐case映射。leaf=门exit0且无任何case非PASS；非PASS清单入detail
            # （GAP=工具链域具名，FAIL=待修面——如实落FAIL，不拆散冒充绿）。
            wgl = spec["whole_gate_leaf"]
            bad_cases = sorted(c for c, o in cases.items() if o != "PASS")
            record(wgl, "PASS" if (proc is not None and proc.returncode == 0
                                   and not bad_cases) else "FAIL",
                   f"gate={name} exit={gate_meta[name]['exit']} "
                   f"cases={len(cases)} non-PASS={len(bad_cases)} 首几={bad_cases[:4]}")
        print(f"[gate:{name}] exit={gate_meta[name]['exit']} cases={len(cases)} "
              f"elapsed={elapsed:.1f}s unmapped={unmapped[:8]}")
        if proc is None or proc.returncode != 0:
            tail = ((proc.stderr or "") + (proc.stdout or ""))[-300:] if proc else "timeout"
            gate_meta[name]["error_tail"] = tail
            print(f"[gate:{name}] FAILED tail={tail!r}")
    return gate_meta


# ─────────────────────── W-12 完整聚合门（008合同 T-09） ───────────────────────
# 新旧双端门聚合 + 缺case/错cohort/占口/数据变异红→还原对照：聚合非零有区分力
# →还原绿。对照必须打在真实校验器（workspace_contract）/真实服务/真实字节上，
# 不得以计算腿冒充；域阻塞叶（picker/IME/宿主dark/投影）照实FAIL，不降门槛。

def _w12_probe(port, path, timeout=30):
    """端口参数化探针（W-12自带服务与占口对照用，不动全局BASE）。"""
    url = f"http://127.0.0.1:{port}{path}"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, _unwrap(r.status, r.read())
    except urllib.error.HTTPError as e:
        return e.code, _unwrap(e.code, e.read())
    except Exception as e:
        return None, {"_err": str(e)[:120]}


def _w12_raw(port, path, timeout=30):
    """字节探针（cover sha oracle用）。"""
    url = f"http://127.0.0.1:{port}{path}"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception:
        return None, b""


def _w12_post(port, path, body, timeout=120):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, _unwrap(r.status, r.read())
    except urllib.error.HTTPError as e:
        return e.code, _unwrap(e.code, e.read())
    except Exception as e:
        return None, {"_err": str(e)[:120]}


def _w12_spawn_service(auto_bin, server, port, data_dir, log_path):
    tmp = os.path.join(data_dir, "TMP")
    os.makedirs(tmp, exist_ok=True)
    env = dict(os.environ, AUTO_READER_DATA=data_dir, TEMP=tmp.upper(), TMP=tmp.upper(),
               AUTO_READER_ENGINE_ASSETS=os.path.join(ROOT, 'src/assets/engine-assets'),
               AUTO_READER_PUBLIC_BASE=f"http://127.0.0.1:{port}")
    for name in ('lang', 'ui', 'man', 'down', 'web'):
        env['AUTO_' + name.upper() + '_ROOT'] = os.path.join(os.path.dirname(ROOT), 'auto-' + name)
    env.pop('AUTO_HTTP_STEP_BUDGET', None)
    env.pop('AUTO_HTTP_REQUEST_TIMEOUT_MS', None)
    logf = open(log_path, "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen([auto_bin, "service", "--server", server, "-B", str(port)],
                            cwd=ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    return proc, logf


def run_w12_controls(out_dir, auto_bin, server, gate_meta):
    """W-12 对照组：聚合器/COHORT真语义红→还原 + 占口 + 实际数据变异。"""
    # ── ① 缺例/重复：validate_cases真语义——还原态ok，缺例/重复必须非ok+具名
    def full_pass():
        return [dict(case=c, profile=PROFILE, outcome='PASS', detail='w12-control')
                for c in sorted(REQUIRED_LEAVES)]

    ok_full, _, _ = validate_cases(full_pass(), PROFILE)
    miss_recs = [r for r in full_pass() if r['case'] != sorted(REQUIRED_LEAVES)[0]]
    ok_miss, f_miss, _ = validate_cases(miss_recs, PROFILE)
    miss_named = any(f[0] == 'missing' for f in f_miss)
    record('W-12.missing-case-red-restore',
           'PASS' if (ok_full and not ok_miss and miss_named) else 'FAIL',
           f'还原ok={ok_full} 缺例非ok={not ok_miss} finding=missing:{miss_named}')
    dup_recs = full_pass()
    dup_recs.append(dict(dup_recs[0]))
    ok_dup, f_dup, _ = validate_cases(dup_recs, PROFILE)
    dup_named = any(f[0] == 'duplicate' for f in f_dup)
    record('W-12.duplicate-case-red-restore',
           'PASS' if (not ok_dup and dup_named) else 'FAIL',
           f'重复非ok={not ok_dup} finding=duplicate:{dup_named}')

    # ── ② 错cohort：validate_report真语义——同cohort ok，异cohort必须非ok+具名
    cohort = {n: f'w12-{n}' for n in sorted(COHORT_FIELDS)}
    rep = dict(profile=PROFILE, records=full_pass(), cohort=dict(cohort))
    ok_same, _, _ = validate_report(rep, cohort, PROFILE)
    bad = dict(cohort)
    bad['auto_sha256'] = 'WRONG-COHORT-BINARY'
    ok_bad, f_bad, _ = validate_report(rep, bad, PROFILE)
    wc_named = any(f[0] == 'wrong_cohort' for f in f_bad)
    record('W-12.wrong-cohort-red-restore',
           'PASS' if (ok_same and not ok_bad and wc_named) else 'FAIL',
           f'同cohort ok={ok_same} 异cohort非ok={not ok_bad} finding=wrong_cohort:{wc_named}')

    # ── ③ 占口：显式端口被占→服务不得接管（探针不通+日志具名）→释放→同端口可服务
    w12_dir = os.path.join(out_dir, "w12")
    os.makedirs(w12_dir, exist_ok=True)
    blocker = socket.socket()
    blocker.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    blocker.bind(('127.0.0.1', 0))
    bport = blocker.getsockname()[1]
    blocker.listen(1)
    occ_data = os.path.join(w12_dir, "occupied-data")
    os.makedirs(occ_data)
    proc, logf = _w12_spawn_service(auto_bin, server, bport, occ_data,
                                    os.path.join(w12_dir, "occupied-service.log"))
    try:
        time.sleep(6.0)
        st, _ = _w12_probe(bport, '/api/library/books', timeout=8)
        took_over = st == 200
        log_tail = open(os.path.join(w12_dir, "occupied-service.log"),
                        encoding='utf-8', errors='replace').read()[-400:]
    finally:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        proc.wait()
        logf.close()
    blocker.close()
    # 还原：释放后同端口服务可起（真服务green）
    rst, _ = _w12_probe(bport, '/api/library/books', timeout=5)
    restored_free = rst is None  # 端口确已释放（无监听）
    proc2, logf2 = _w12_spawn_service(auto_bin, server, bport, occ_data,
                                      os.path.join(w12_dir, "restored-service.log"))
    up2 = False
    try:
        t0 = time.monotonic()
        while time.monotonic() - t0 < 60:
            st2, _ = _w12_probe(bport, '/api/library/books', timeout=8)
            if st2 == 200:
                up2 = True
                break
            time.sleep(1.5)
    finally:
        subprocess.run(["taskkill", "/PID", str(proc2.pid), "/T", "/F"], capture_output=True)
        proc2.wait()
        logf2.close()
    record('W-12.occupied-port', 'PASS' if (not took_over and up2) else 'FAIL',
           f'占口未接管={not took_over} 还原同端口服务up={up2} '
           f'释放后无监听={restored_free} 占口日志尾={log_tail[-120:]!r}')

    # ── ④ 数据变异：真实服务+真实字节——catalog变异具名拒绝+原件保留；
    # cover字节变异经独立sha256 oracle检出；还原后读回全等（绿）
    dm_data = os.path.join(w12_dir, "mutation-data")
    os.makedirs(dm_data)
    dm_port = 0
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind(('127.0.0.1', 0))
        dm_port = s.getsockname()[1]
    proc3, logf3 = _w12_spawn_service(auto_bin, server, dm_port, dm_data,
                                      os.path.join(w12_dir, "mutation-service.log"))
    try:
        up3 = False
        t0 = time.monotonic()
        while time.monotonic() - t0 < 60:
            st3, _ = _w12_probe(dm_port, '/api/library/books', timeout=8)
            if st3 == 200:
                up3 = True
                break
            time.sleep(1.5)
        cover_epub_path = cover_epub(w12_dir)
        st, r = _w12_post(dm_port, '/api/library/import',
                          {"path": cover_epub_path, "author": "", "force": False})
        bid = r.get('book_id', '') if isinstance(r, dict) else ''
        imported = up3 and st == 200 and r.get('code') == 'ok' and bid
        cp = os.path.join(dm_data, "library-catalog.json")
        st, cat = _w12_probe(dm_port, '/api/library/catalog')
        cat_ok0 = st == 200 and cat.get('ok')
        orig_cat = open(cp, encoding='utf-8').read() if os.path.exists(cp) else ''
        # cover字节变异→独立sha256 oracle经产品服务端点检出（健康catalog窗口
        # 先做——baseline-04实证：catalog篡改窗口内cover端点404，腿序错误；
        # baseline-06实证：cover uri来源=catalog books列表（w03同款），
        # books/<bid>详情响应无cover字段→guard曾短路不执行变异）
        st, catc = _w12_probe(dm_port, '/api/library/catalog')
        cov_uri = next((it.get('cover', '') for it in catalog_books_of(catc)
                        if it.get('book_id') == bid), '')
        cover_path = os.path.join(dm_data, cov_uri) if cov_uri else ''
        stc, raw0 = _w12_raw(dm_port, f'/api/library/cover/{bid}')
        cover_sha0 = hashlib.sha256(raw0).hexdigest() if stc == 200 else ''
        cover_mutated = False
        cover_sha1 = ''
        if cover_path and os.path.exists(cover_path) and cover_sha0:
            oc = open(cover_path, 'rb').read()
            open(cover_path, 'wb').write(oc[:-1] + bytes([oc[-1] ^ 0xFF]))
            stc, rawm = _w12_raw(dm_port, f'/api/library/cover/{bid}')
            cover_mutated = (stc == 200
                             and hashlib.sha256(rawm).hexdigest() != cover_sha0)
            open(cover_path, 'wb').write(oc)
            stc, raw1 = _w12_raw(dm_port, f'/api/library/cover/{bid}')
            cover_sha1 = hashlib.sha256(raw1).hexdigest() if stc == 200 else ''
        cover_restored = bool(cover_sha0) and cover_sha1 == cover_sha0
        # catalog变异（版本篡改）→具名拒绝+字节保留→还原读回ok（绿）
        open(cp, 'w', encoding='utf-8').write('{"version":9,"groups":[],"books":[],"prefs":{}}')
        st, cat = _w12_probe(dm_port, '/api/library/catalog')
        cat_named = st == 200 and not cat.get('ok') and 'version' in cat.get('error', '')
        cat_kept = open(cp, encoding='utf-8').read() == '{"version":9,"groups":[],"books":[],"prefs":{}}'
        open(cp, 'w', encoding='utf-8').write(orig_cat)
        st, cat = _w12_probe(dm_port, '/api/library/catalog')
        cat_restored = st == 200 and cat.get('ok')
        record('W-12.data-mutation-red-restore',
               'PASS' if (imported and cat_ok0 and cat_named and cat_kept
                          and cover_mutated and cover_restored
                          and cat_restored) else 'FAIL',
               f'import={imported} baseline_ok={cat_ok0} catalog具名拒绝={cat_named} '
               f'字节保留={cat_kept} cover变异检出={cover_mutated} '
               f'cover还原sha等={cover_restored} catalog还原ok={cat_restored}')
    finally:
        subprocess.run(["taskkill", "/PID", str(proc3.pid), "/T", "/F"], capture_output=True)
        proc3.wait()
        logf3.close()

    # ── ⑤ new-workspace-gate：工作区族全部映射叶PASS（逐叶真值；门退出码仅
    # 作detail上下文——ui-vm门含具名pending族，整体非零会保持到域阻塞闭合）
    non_pass = sorted(r['case'] for r in RECORDS
                      if r['outcome'] != 'PASS' and r['case'].split('.', 1)[0] in
                      ('W-02', 'W-03', 'W-04', 'W-05', 'W-06', 'W-07', 'W-09', 'W-10'))
    exits = {n: m.get('exit') for n, m in sorted(gate_meta.items())}
    record('W-12.new-workspace-gate', 'PASS' if not non_pass else 'FAIL',
           f'非PASS叶数={len(non_pass)} 首几={non_pass[:5]} 门退出={exits}')


# ─────────────────────── 主流程 ───────────────────────

def main():
    global PORT, BASE, PROFILE, TOOLCHAIN_ROOT, UI_TOOL
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", choices=("vue", "vm"), required=True)
    ap.add_argument("--server", choices=("rust", "vm"), help="default: rust for vue, vm for vm")
    ap.add_argument("--port", type=int, default=0, help="0 selects an unused local port; occupied explicit ports fail")
    ap.add_argument("--auto-bin", default="D:/autostack/auto-man/target/debug/auto.exe")
    ap.add_argument("--toolchain-root", default="D:/autostack/plan-artifacts/plan-009/t01/toolchain-target")
    ap.add_argument("--ui-tool", default="D:/autostack/plan-artifacts/plan-009/t02/ui-068-handoff/reader-p068-ui.exe")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    PROFILE = args.profile
    TOOLCHAIN_ROOT = args.toolchain_root
    UI_TOOL = args.ui_tool
    server = args.server or ("rust" if PROFILE == "vue" else "vm")
    if not 0 <= args.port <= 65535:
        ap.error("--port must be between 0 and 65535")
    # Fail before starting a child, rather than contacting another instance or
    # silently falling back to a different acceptance endpoint.
    with socket.socket() as port_check:
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            port_check.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        port_check.bind(('127.0.0.1', args.port))
        PORT = port_check.getsockname()[1]
    BASE = f"http://127.0.0.1:{PORT}"
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=False)
    data_dir = os.path.join(out_dir, "reader-data-" + PROFILE)
    os.makedirs(data_dir)
    tmp = os.path.join(out_dir, 'TMP')
    os.makedirs(tmp)
    corpus_dir = ensure_corpus(out_dir)

    env = dict(os.environ, AUTO_READER_DATA=data_dir, TEMP=tmp.upper(), TMP=tmp.upper(),
               AUTO_READER_ENGINE_ASSETS=os.path.join(ROOT, 'src/assets/engine-assets'),
               AUTO_READER_PUBLIC_BASE=BASE)
    for name in ('lang', 'ui', 'man', 'down', 'web'):
        env['AUTO_'+name.upper()+'_ROOT'] = os.path.join(os.path.dirname(ROOT), 'auto-'+name)
    # Use the delivered limits. Historical 300s/billion-step overrides cannot
    # turn a timeout into an accepted product result.
    env.pop('AUTO_HTTP_STEP_BUDGET', None)
    env.pop('AUTO_HTTP_REQUEST_TIMEOUT_MS', None)
    logf = open(os.path.join(out_dir, "service.log"), "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen([args.auto_bin, "service", "--server", server, "-B", str(PORT)],
                            cwd=ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        up = wait(lambda: jget("/api/library/books")[0] == 200, 90)
        if not up:
            record("W-02.backend", "FAIL", "service not ready in 90s")
            record("W-03.backend", "FAIL", "service not ready")
            record("W-10.backend", "FAIL", "service not ready")
        else:
            record("W-02.backend", "PASS", f"service ready on {PORT}")
            bids = w02(out_dir, corpus_dir)
            w03(out_dir, corpus_dir, bids)
            w10(out_dir)
    finally:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        proc.wait()
        logf.close()
    # Gates run after the main service is torn down: each gate spawns its own
    # service on its own port and owns its full lifecycle.
    gate_meta = run_gate_producers(out_dir, args.auto_bin, server)

    # W-12 对照组：聚合器/cohort红→还原+占口+实际数据变异+new-workspace-gate。
    # 在not_run sweep之前落record，使缺例计数只反映真实未生产者。
    run_w12_controls(out_dir, args.auto_bin, server, gate_meta)

    # A successful API child never closes its unexecuted UI siblings. Keep the
    # exact leaves visible until their real producers are attached.
    present = {r['case'] for r in RECORDS}
    for case in sorted(REQUIRED_LEAVES - present):
        record(case, "not_run", "required producer not executed in this run")

    # W-12.full-required-set：其前全部必需叶唯一、无缺例、无not_run/FAIL/GAP
    # （收敛追踪器——域阻塞叶在册时如实FAIL，不降门槛）。
    pre = [r for r in RECORDS if r['case'] != 'W-12.full-required-set']
    pre_cases = [r['case'] for r in pre]
    outstanding = sorted({c['case'] for c in pre if c['outcome'] != 'PASS'}
                         | (REQUIRED_LEAVES - set(pre_cases)))
    record('W-12.full-required-set', 'PASS' if not outstanding else 'FAIL',
           f'在册非PASS/缺例={len(outstanding)} 首几={outstanding[:6]}')

    ok, findings, not_run = aggregate(PROFILE)
    with open(os.path.join(out_dir, 'results.json'), 'w', encoding='utf-8') as report:
        json.dump(dict(profile=PROFILE, backend=server, port=PORT, records=RECORDS,
                       ok=ok, findings=findings, not_run=not_run, gates=gate_meta),
                  report, ensure_ascii=False, indent=2)
    print(f"\naggregate: ok={ok} findings={len(findings)} not_run={not_run}")
    for f in findings:
        print("  finding:", f)
    if not_run:
        sys.exit(3)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
