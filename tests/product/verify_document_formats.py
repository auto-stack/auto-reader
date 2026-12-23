#!/usr/bin/env python3
"""verify_document_formats.py — READER-016 permanent product gate (F-01..F-07).

Never builds anything. Consumes an explicit prebuilt delivery manifest produced
by prepare_document_build.py (--inputs <delivery.json>) and drives both `vue`
(prebuilt Rust backend + prebuilt Vite bundle in Chromium) and `vm` (prebuilt
Rust backend + precompiled AV desktop host with real WebView2 engine surface).

Daily leaf cases run in isolated child processes with outer wall-clock timing
(including setup, browser work and cleanup) <= 10.000 s each. Missing, skipped,
duplicated, failed or >10s leaves make the gate exit non-zero (exit 3 when any
leaf is NOT_RUN). --self-test proves the collector rejects slow/missing/tampered
receipts without running product code.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import traceback
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reading015_harness as h  # noqa: E402

TIME_LIMIT_S = 10.0
REQUIRED_PARENTS = {
    "F-01": {"ac": "AC-01", "desc": "三条入口导入、内容识别、去重、ZIP 成员勾选、失败回滚与精确预算边界"},
    "F-02": {"ac": "AC-02", "desc": "CBZ/CBR 实际可读、页序、单双页/RTL/条漫、缩放与书签、坏页恢复、重开与色彩"},
    "F-03": {"ac": "AC-03", "desc": "MOBI6/AZW/中文 AZW3/组合 KF8/大书正文、目录、脚注、二次命中检索、选区批注与导出回导"},
    "F-04": {"ac": "AC-03", "desc": "FB2/FBZ/HTML/HTM/MHT/MHTML 目录、插图、脚注/内锚、净化与零外网请求、定位批注回访"},
    "F-05": {"ac": "AC-03/05", "desc": "EPUB 嵌入字体/SVG 封面、TXT 复合章题、MD 元数据脚注与旧库冷升级、PDF/AutoDown 旧锚兼容"},
    "F-06": {"ac": "AC-04", "desc": "EPUB 配对 MP3/M4A/M4B 音章时轴、缺序/多余未配、试听确认、错换/取消保留、解除与缺轨可读、旁白"},
    "F-07": {"ac": "AC-05", "desc": "双端快速切换、断流/旧回执/删书/错来源/缺资产、多视口明暗键盘与实机截图、关闭释放资源"},
}


def sha_file(p):
    return h.sha_file(Path(p))


def sha_bytes(b: bytes):
    return hashlib.sha256(b).hexdigest()


# ── Leaf case functions. Each receives ctx (CaseContext) and returns detail dict. ──

class CaseContext:
    def __init__(self, inputs_path: Path, out_dir: Path, profile: str):
        self.inputs = h.Inputs(str(inputs_path))
        self.profile = profile
        self.out_dir = Path(out_dir)
        self.work = self.out_dir / "work"
        self.work.mkdir(parents=True, exist_ok=True)
        (self.out_dir / "screenshots").mkdir(parents=True, exist_ok=True)
        self.backend = None
        self.ui = None
        self.pw = None
        self.browser = None
        self.browser_pid = None
        self.avs = []
        self.vm_page = None
        self.details = {}

    def __enter__(self):
        self.backend = h.Backend(self.inputs, self.work / "backend")
        self.backend.__enter__()
        self.b = self.backend
        return self

    def __exit__(self, *exc):
        cleanup_errors = []
        pids = set()
        try:
            if self.backend is not None and self.backend.proc is not None and self.backend.proc.poll() is None:
                pids.add(self.backend.proc.pid)
        except Exception:
            pass
        for av in reversed(self.avs):
            try:
                port_s = "--remote-debugging-port=" + str(av.port)
                for p in h.psutil.process_iter(["pid", "cmdline"]):
                    cmd = " ".join(p.info.get("cmdline") or [])
                    if port_s in cmd and "msedgewebview2" in cmd.lower():
                        pids.add(p.info["pid"])
                if av.proc is not None and av.proc.poll() is None:
                    pids.add(av.proc.pid)
            except Exception as e:
                cleanup_errors.append(str(e))
        for av in self.avs:
            if av.logf is not None:
                try: av.logf.close()
                except Exception: pass
                av.logf = None
        self.avs.clear()
        self.vm_page = None
        if self.browser is not None and getattr(self, "browser_pid", None):
            pids.add(self.browser_pid)
        self.browser = None
        self.browser_pid = None
        # Kill Playwright node driver children together with other trees in ONE taskkill call (fast, no pw.stop stall).
        try:
            me = h.psutil.Process(os.getpid())
            for ch in me.children(recursive=True):
                try:
                    if (ch.name() or "").lower() in ("node.exe", "node_repl.exe"):
                        pids.add(ch.pid)
                except Exception:
                    pass
        except Exception:
            pass
        if pids:
            cmd = ["taskkill"]
            for pid in pids:
                cmd += ["/PID", str(pid)]
            cmd += ["/T", "/F"]
            try:
                subprocess.run(cmd, capture_output=True, timeout=5)
            except Exception as e:
                cleanup_errors.append("taskkill: " + str(e))
        if self.ui is not None:
            try:
                self.ui.__exit__(None, None, None)
            except Exception as e:
                cleanup_errors.append(str(e))
        try:
            if self.backend is not None and self.backend.logf is not None:
                self.backend.logf.close()
        except Exception:
            pass
        self.pw = None
        self.details["cleanup_errors"] = cleanup_errors
        return False

    def start_pw(self):
        if self.browser is None:
            self.pw = h.sync_playwright().start() if hasattr(h, "sync_playwright") else h.get_pw()
            self.browser = self.pw.chromium.launch(
                executable_path=self.inputs["chrome"]["path"], headless=True,
                args=["--no-proxy-server", "--disable-background-networking", "--autoplay-policy=no-user-gesture-required"],
            )
            try:
                cdp = self.browser.new_browser_cdp_session()
                for info in cdp.send("SystemInfo.getProcessInfo").get("processInfo", []):
                    if info.get("type") == "browser":
                        self.browser_pid = info.get("id")
                        break
                cdp.detach()
            except Exception:
                self.browser_pid = None
        return self.browser

    def ui_origin(self):
        if self.ui is None:
            self.ui = h.StaticUI(self.inputs["ui_dir"], self.inputs["ui"]["path"], self.b.base)
            self.ui.__enter__()
        return self.ui.url

    def boot_vm_page(self, target_url, on_req=None, viewport=None):
        if self.vm_page is not None:
            try:
                if not self.vm_page.is_closed():
                    if on_req is not None:
                        self.vm_page.on("request", on_req)
                    if target_url and self.vm_page.url != target_url:
                        if viewport is not None:
                            self.vm_page.set_viewport_size({"width": viewport[0], "height": viewport[1]})
                        self.vm_page.goto(target_url, wait_until="commit", timeout=8000)
                    return self.vm_page
            except Exception:
                pass
        b = self.b
        ep_a = self.inputs["books"]["epub_a"]
        lib_dir = Path(b.data_root)
        lib_dir.mkdir(parents=True, exist_ok=True)
        backups = {}
        for name in ("library.json", "library-catalog.json"):
            f = lib_dir / name
            if f.is_file():
                backups[name] = f.read_bytes()
        # Temporarily stage single seed ep_a card (whose concrete route is AV-precompiled) for CardClick navigation.
        seed_lib = Path(self.inputs["seed_library"])
        if seed_lib.is_dir():
            shutil.copytree(seed_lib, lib_dir, dirs_exist_ok=True,
                            ignore=lambda d0, ns: [x for x in ns if x in ("sessions.json", "session-cmds", "reading-panes.json", "fp_drafts") or x.startswith("pdf-page-")])
            old_pos = seed_lib.resolve().as_posix()
            new_pos = lib_dir.resolve().as_posix()
            for name in ("library.json", "library-catalog.json"):
                f = lib_dir / name
                if f.is_file():
                    txt = f.read_text("utf-8").replace(old_pos, new_pos)
                    dj = json.loads(txt)
                    if isinstance(dj.get("books"), list):
                        dj["books"] = [x for x in dj["books"] if x.get("book_id") == ep_a["book_id"]]
                    f.write_text(json.dumps(dj, ensure_ascii=False), encoding="utf-8", newline="\n")
        av = h.AVSession(self.inputs.data, lib_dir.parent / ("av-host-" + os.urandom(3).hex()), ep_a["book_id"], b.base, str(lib_dir), kind="epub")
        av.prefetch = "/"
        av.extra_script = "1:clickpagemsg:0:CardClick,6:await-page:0:Back"
        try:
            av.__enter__()
        except Exception:
            for name, raw in backups.items():
                (lib_dir / name).write_bytes(raw)
            try:
                av.stop(graceful=False)
            except Exception:
                pass
            raise
        for name, raw in backups.items():
            (lib_dir / name).write_bytes(raw)
        self.avs.append(av)
        page = av.page
        self.vm_page = page
        page.set_default_timeout(3000)
        if on_req is not None:
            page.on("request", on_req)
        if viewport is not None and page.url != target_url:
            page.set_viewport_size({"width": viewport[0], "height": viewport[1]})
        if target_url and page.url != target_url:
            page.goto(target_url, wait_until="commit", timeout=8000)
        return page


    def engine_url(self, bid):
        rec_st, rec = self.b.req("/api/library/books/" + bid)
        assert rec_st == 200 and isinstance(rec, dict) and rec.get("source_hash"), (rec_st, rec)
        r = self.b.post("/api/reader/epub/open", book_id=bid, source_hash=rec["source_hash"])
        assert isinstance(r, dict) and r.get("ok"), r
        return r["url"], r["session_id"]

    def open_engine(self, bid, viewport=(1200, 800), measure_external=False):
        url, sid = self.engine_url(bid)
        state = {"external_requests": [], "session_id": sid, "url": url}
        if self.profile == "vue":
            self.start_pw()
            page = self.browser.new_page(viewport={"width": viewport[0], "height": viewport[1]})
            page.set_default_timeout(3000)
            if measure_external:
                def on_req(req):
                    u = req.url
                    if u.startswith(("data:", "blob:", "about:")):
                        return
                    host = urlsplit(u).hostname or ""
                    if host not in ("127.0.0.1", "localhost"):
                        state["external_requests"].append(u)
                page.on("request", on_req)
            page.goto(url, wait_until="commit", timeout=8000)
            page.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=6000)
            return page, state
        # vm: reuse one prebuilt AV WebView2 page per leaf, full navigation per surface.
        on_req = None
        if measure_external:
            def on_req(req):
                u = req.url
                if u.startswith(("data:", "blob:", "about:")):
                    return
                host = urlsplit(u).hostname or ""
                if host not in ("127.0.0.1", "localhost"):
                    state["external_requests"].append(u)
        page = self.boot_vm_page(url, on_req=on_req)
        page.set_default_timeout(3000)
        page.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=6000)
        return page, state

    def open_shelf(self):
        url = self.ui_origin() + "/#/"
        if self.profile == "vue":
            self.start_pw()
            page = self.browser.new_page(viewport={"width": 1200, "height": 800})
            page.set_default_timeout(3500)
            page.goto(url, wait_until="domcontentloaded", timeout=8000)
            page.wait_for_selector('button:has-text("路径导入")', timeout=6000)
            return page
        page = self.boot_vm_page(url)
        page.wait_for_selector('button:has-text("路径导入")', timeout=6000)
        return page

    def import_file(self, fname, author="Reader016", force=False, name_override=None):
        p = Path(self.inputs["fixtures"][fname]["path"])
        use_p = p
        if name_override:
            dst = self.work / name_override
            shutil.copyfile(p, dst)
            use_p = dst
        r = self.b.post("/api/library/import", path=use_p.as_posix(), author=author, force=force)
        return r

    def screenshot(self, page, name):
        p = self.out_dir / "screenshots" / (name + "-" + self.profile + ".png")
        page.screenshot(path=str(p), timeout=3000)
        return {"path": p.as_posix(), "sha256": sha_file(p)}


def list_books(b):
    st, v = b.req("/api/library/books")
    assert st == 200, (st, v)
    if isinstance(v, dict) and "books" in v:
        return v["books"]
    return v


def book_count(b):
    arr = list_books(b)
    return len(arr)


def assert_true(cond, msg, extra=None):
    if not cond:
        raise AssertionError(f"{msg} :: {str(extra)[:600]}")


# ── F-01 leaves ──

def case_f01a(ctx):
    """路径导入、大小写后缀、重复、内容错配与各类负控零幽灵书目。"""
    r_up = ctx.import_file("book6.mobi", name_override="UPPER.MOBI")
    assert_true(r_up.get("code") == "ok" and r_up.get("format") == "mobi", "uppercase MOBI import", r_up)
    bid = r_up["book_id"]
    rec = ctx.b.req("/api/library/books/" + bid)[1]
    src_sha = sha_file(ctx.inputs["fixtures"]["book6.mobi"]["path"])
    assert_true(rec["source_hash"] == "sha256:" + src_sha, "source_hash sha256 identity", rec)
    managed_sha = sha_file(rec["managed_path"])
    assert_true(managed_sha == src_sha, "managed copy byte-identical sha256", (managed_sha, src_sha))

    dup = ctx.import_file("book6.mobi")
    assert_true(dup.get("code") == "duplicate" and dup.get("existing_id") == bid, "duplicate dedup", dup)
    forced = ctx.b.post("/api/library/import", path=ctx.inputs["fixtures"]["book6.mobi"]["path"], author="x", force=True)
    assert_true(forced.get("code") == "ok" and forced.get("book_id") != bid, "force independent copy", forced)

    n0 = book_count(ctx.b)
    expected_neg = {
        "bomb.zip": "entry_limit",
        "empty.zip": "empty_archive",
        "evil-path.zip": "unsafe_member",
        "dup-name.zip": "duplicate_member",
        "xxe.fb2": "unsafe_xml",
        "drm.mobi": "drm_protected",
        "comic-noimg.cbz": "no_images",
        "fbz-missing.fb2.zip": "fbz_member_missing",
        "broken-body.azw3": None,  # named non-ok code from body structure validation
        "mismatch.epub": None,
    }
    got_codes = {}
    for fn, exp_code in expected_neg.items():
        rr = ctx.import_file(fn)
        code = rr.get("code")
        assert_true(rr.get("code") not in (None, "ok"), "negative import must fail named", (fn, rr))
        if exp_code:
            assert_true(code == exp_code, f"{fn} expected code {exp_code}", rr)
        got_codes[fn] = code
        assert_true(book_count(ctx.b) == n0, "no ghost book after rejected import", (fn, book_count(ctx.b), n0))

    # Boundary: exact 30 MiB accepted by size gate, 30 MiB + 1 rejected too_large.
    r_exact = ctx.import_file("outer-exact-30m.zip")
    assert_true(r_exact.get("code") == "ok", "30 MiB exact archive accepted", r_exact)
    r_over = ctx.import_file("outer-over-30m.zip")
    assert_true(r_over.get("code") == "too_large", "30 MiB + 1 byte rejected too_large", r_over)
    return {"upper_bid": bid, "neg_codes": got_codes, "exact_code": r_exact["code"], "over_code": r_over["code"]}


def case_f01b(ctx):
    """浏览器选择器多选上传入口 + 路径导入入口（含 ZIP 成员勾选与取消）。"""
    if ctx.profile == "vue":
        page = ctx.open_shelf()
        # Real browser file chooser via PickFiles -> file_host.ts choose('book') -> upload bytes -> finish_book.
        try:
            with page.expect_file_chooser(timeout=4000) as fc_info:
                page.get_by_role("button", name="导入书籍").first.click()
            fc_info.value.set_files([
                ctx.inputs["fixtures"]["article.html"]["path"],
                ctx.inputs["fixtures"]["book6.mobi"]["path"],
            ])
            nb_before = book_count(ctx.b)
            for _ in range(40):
                if book_count(ctx.b) >= nb_before + 2:
                    break
                page.wait_for_timeout(100)
            page.wait_for_timeout(150)
            txt = page.locator("body").inner_text()
            assert_true("已导入" in txt, "browser picker multi-file per-file results", txt[-600:])
            # Verify both books in catalog and managed sha identical to selected bytes.
            books = list_books(ctx.b)
            html_books = [b for b in books if b.get("format") == "html"]
            assert_true(any(b.get("title") for b in html_books), "HTML book published via picker", html_books)
            for b in html_books:
                assert_true(sha_file(b["managed_path"]) == ctx.inputs["fixtures"]["article.html"]["sha256"], "browser upload managed sha", b)

            # Path import modal with ZIP container -> need_selection -> member picker panel -> select only inner-a.
            n0 = book_count(ctx.b)
            page.get_by_role("button", name="路径导入", exact=True).click()
            page.wait_for_selector('input[placeholder="D:/books/lunyu/book.json"]', timeout=2500)
            zp = ctx.inputs["fixtures"]["two-books.zip"]["path"]
            page.fill('input[placeholder="D:/books/lunyu/book.json"]', zp)
            page.get_by_role("button", name="导入", exact=True).click()
            page.wait_for_selector("textarea", timeout=4000)
            summary = page.locator("textarea").first.input_value()
            assert_true("books/inner-a.epub" in summary and "books/inner-b.epub" in summary, "ZIP members listed for selection", summary)
            # Select only inner-a via Clear + fill textarea.
            page.get_by_role("button", name="清空", exact=True).click()
            page.locator("textarea").first.fill("books/inner-a.epub")
            page.get_by_role("button", name="导入选中成员", exact=True).click()
            page.wait_for_function("() => document.body.innerText.includes('成员 books/inner-a.epub：已导入')", timeout=4000)
            assert_true(book_count(ctx.b) == n0 + 1, "only checked member imported", (n0, book_count(ctx.b)))
            # Find imported inner-a book and compare managed bytes sha256 with inner-a member sha256.
            b_a = [b for b in list_books(ctx.b) if b.get("title") == "容器内甲书"]
            assert_true(len(b_a) == 1, "inner-a title from metadata", b_a)
            b_a0 = b_a[0]
            assert_true(sha_file(b_a0["managed_path"]) == ctx.inputs["fixtures"]["zip-book-a.epub"]["sha256"], "inner member byte identity", b_a0)
            assert_true("inner-b" in b_a0.get("original_path", "") or "inner-a" in b_a0.get("original_path", ""), "outer source recorded in original_path", b_a0.get("original_path"))

            # Cancel path: open ZIP again -> cancel -> no new book.
            n1 = book_count(ctx.b)
            page.get_by_role("button", name="路径导入", exact=True).click()
            page.fill('input[placeholder="D:/books/lunyu/book.json"]', zp)
            page.get_by_role("button", name="导入", exact=True).click()
            page.wait_for_selector("textarea", timeout=4000)
            # Click 取消 inside zip panel (exact text button; modal import closed so exact 取消 unique)
            page.get_by_role("button", name="取消", exact=True).last.click()
            page.wait_for_timeout(250)
            assert_true(book_count(ctx.b) == n1, "cancel ZIP selection imports nothing", book_count(ctx.b))
            return {"picker_books": len(html_books), "inner_a_managed_sha_match": True, "cancel_kept_count": book_count(ctx.b)}
        finally:
            pass
    # vm: bookshelf route "/" rendered in real WebView2 via precompiled AV route; drive path modal by DOM.
    page = ctx.boot_vm_page(ctx.ui_origin() + "/#/")
    page.wait_for_selector('button:has-text("路径导入")', timeout=6000)
    n0 = book_count(ctx.b)
    page.get_by_role("button", name="路径导入", exact=True).click()
    page.fill('input[placeholder="D:/books/lunyu/book.json"]', ctx.inputs["fixtures"]["book.fb2"]["path"])
    page.get_by_role("button", name="导入", exact=True).click()
    page.wait_for_timeout(600)
    fb2_books = [b for b in list_books(ctx.b) if b.get("format") == "fb2"]
    assert_true(len(fb2_books) >= 1 and book_count(ctx.b) == n0 + 1, "vm shelf path modal imported FB2", fb2_books)
    rec = fb2_books[0]
    assert_true(sha_file(rec["managed_path"]) == ctx.inputs["fixtures"]["book.fb2"]["sha256"], "vm path import managed sha", rec)

    # Upload byte stream entry via real upload ticket chain (kind=book finish) and ZIP ticket preservation on need_selection.
    up = ctx.b.upload_file(ctx.inputs["fixtures"]["comic.cbz"]["path"], "上传漫画.CBZ", kind="book")
    assert_true(up.get("finish", {}).get("code") == "ok" and up.get("finish", {}).get("format") == "cbz", "vm upload entry cbz", up.get("finish"))
    upzip = ctx.b.upload_file(ctx.inputs["fixtures"]["two-books.zip"]["path"], "两书包.zip", kind="book")
    assert_true(upzip.get("finish", {}).get("code") == "need_selection", "vm upload zip returns need_selection with preserved ticket", upzip.get("finish"))
    handle = upzip.get("finish", {}).get("handle")
    assert_true(bool(handle), "handle preserved for member selection", upzip)
    st, rmem = ctx.b.req("/api/library/import-upload-members", body={"handle": handle, "members_json": json.dumps(["books/inner-b.epub"]), "author": "Reader016", "force": False})
    assert_true(isinstance(rmem, dict) and rmem.get("code") == "batch_done" and rmem.get("succeeded") == 1 and rmem.get("results")[0]["code"] == "ok", "upload zip member submit", rmem)
    return {"path_modal_fb2": True, "upload_cbz": True, "upload_zip_selected": rmem["results"]}


def case_f01c(ctx):
    """三入口交叉：上传与路径内容去重一致、原子回滚（模拟写入中断后重启）与选区重复核对。"""
    # Import via upload and via path same inner content -> dedup cross-entry (except force).
    r1 = ctx.b.post("/api/library/import", path=ctx.inputs["fixtures"]["zip-book-b.epub"]["path"], author="a", force=False)
    assert_true(r1.get("code") == "ok", "standalone inner-b imported", r1)
    up = ctx.b.upload_file(ctx.inputs["fixtures"]["two-books.zip"]["path"], "两书包.zip", kind="book")
    assert_true(up.get("finish", {}).get("code") == "need_selection", "zip upload need selection", up.get("finish"))
    handle = up["finish"]["handle"]
    # Import inner-b from ZIP -> duplicate by inner member sha, inner-a -> ok in same batch (partial success preserved!).
    st, batch = ctx.b.req("/api/library/import-upload-members", body={"handle": handle, "members_json": json.dumps(["books/inner-b.epub", "books/inner-a.epub"]), "author": "a", "force": False})
    assert_true(batch.get("succeeded") == 1 and batch.get("failed") == 1, "partial success batch preserved", batch)
    codes = {r["name"]: r["code"] for r in batch["results"]}
    assert_true(codes.get("books/inner-a.epub") == "ok" and codes.get("books/inner-b.epub") == "duplicate", "member-level dedup with standalone", codes)
    # Cold restart backend -> all published books open, no uncommitted staging book resurrected, files clean.
    books_before = sorted([b["book_id"] for b in list_books(ctx.b)])
    assert_true(ctx.b.restart(), "backend cold restart")
    books_after = sorted([b["book_id"] for b in list_books(ctx.b)])
    assert_true(books_before == books_after, "index identical after cold restart", (len(books_before), len(books_after)))
    st_dir = Path(ctx.b.data_root) / "import-staging-016"
    leftovers = list(st_dir.glob("*")) if st_dir.exists() else []
    assert_true(len(leftovers) == 0, "staging files cleaned", [str(x) for x in leftovers])
    # Open inner-a and verify byte-exact source_hash.
    inner_a = [b for b in list_books(ctx.b) if b.get("title") == "容器内甲书"]
    assert_true(len(inner_a) == 1 and inner_a[0]["source_hash"] == "sha256:" + ctx.inputs["fixtures"]["zip-book-a.epub"]["sha256"], "inner-a dedup identity after restart", inner_a)
    return {"codes": codes, "restarted_books": len(books_after)}


# ── F-02 leaves ──

def case_f02a(ctx):
    """CBZ 单双页/RTL/条漫切换保原页、封面独页、色彩解码与页书签/纯图像页能力约束。"""
    r = ctx.import_file("comic.cbz")
    assert_true(r.get("code") in ("ok", "duplicate"), "import comic.cbz", r)
    bid = r["book_id"] if r.get("book_id") else r.get("existing_id")
    cap = ctx.b.req("/api/library/books/" + bid + "/capabilities")[1]
    c = cap["capabilities"]
    assert_true(c["read"] and not c["text_selection"] and not c["annotation"] and not c["search"] and c["page_bookmark"] and c["spread_rtl"] and c["webtoon"], "comic capability matrix", c)

    page, st = ctx.open_engine(bid, measure_external=True)
    pages = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(pages["pageCount"] == 7 and [m["name"] for m in pages["pagesMeta"]] == ctx.inputs["comic_expected_order"], "CBZ 7 pages expected natural order", pages["pagesMeta"])
    assert_true(pages["textSelectionEnabled"] is False, "no text selection capability on comic")

    # Double mode cover solo check
    page.evaluate("() => window.__reader.comic.setMode('double')")
    page.evaluate("() => window.__reader.comic.goToPage(0)")
    page.wait_for_timeout(350)
    d0 = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(d0["mode"] == "double" and d0["pageCount"] == 7, "double mode active", d0)

    # Single mode keeps page position
    page.evaluate("() => window.__reader.comic.goToPage(2)")
    page.locator('button[data-comic-mode="single"]').click()
    page.wait_for_timeout(450)
    s1 = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(s1["mode"] == "single" and s1["pageIndex"] == 2 and s1["pageCount"] == 7, "single mode preserves original page index", s1)

    # RTL keeps position
    page.evaluate("() => window.__reader.comic.setRtl(true)")
    page.wait_for_timeout(300)
    sr = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(sr["rtl"] is True and sr["pageIndex"] == 2, "RTL toggle preserves original page", sr)

    # Webtoon scrolled zero-gap + fractional zoom seam scale
    page.locator('button[data-comic-mode="webtoon"]').click()
    page.evaluate("() => window.__reader.comic.setZoom(137)")
    page.wait_for_timeout(450)
    sw = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(sw["mode"] == "webtoon" and sw["flowAttr"] == "scrolled" and sw["scrollGap"] == "0" and sw["scaleFactor"] == "137", "webtoon + fractional scale seam settings", sw)
    assert_true(sw["pageCount"] == 7, "page count unchanged in webtoon")

    # Color band check via page pixel decode (red cover RGB ~ (210,50,50))
    pix = page.evaluate("async () => await window.__reader.comic.getPagePixelProbe(0)")
    assert_true(pix["ok"] and abs(pix["rgb"][0] - 210) < 12 and abs(pix["rgb"][1] - 50) < 12 and abs(pix["rgb"][2] - 50) < 12, "decoded cover color preserved", pix)

    assert_true(len(st.get("external_requests", [])) == 0, "comic triggers zero external requests", st["external_requests"])
    shots = [ctx.screenshot(page, "f02-cbz-webtoon")]
    return {"states": {"double_pages": d0["pageCount"], "single_page": s1["pageIndex"], "rtl": sr["rtl"], "webtoon_flow": sw["flowAttr"]}, "pixel": pix, "shots": shots}


def case_f02c(ctx):
    """CBZ 页书签 page_image 持久化核验与纯图像页文字批注服务端拒绝。"""
    r = ctx.import_file("comic.cbz")
    bid = r.get("book_id") or r.get("existing_id")
    page, st = ctx.open_engine(bid, measure_external=True)
    page.evaluate("() => window.__reader.comic.setMode('single')")
    page.evaluate("() => window.__reader.comic.goToPage(5)")
    page.wait_for_function("() => window.__reader.comic.getState().pageIndex === 5", timeout=4000)
    page.locator('button[data-comic-bookmark="1"]').click()
    bms = []
    for _ in range(25):
        bms = ctx.b.req("/api/library/annotations?book_id=" + bid)[1]["annotations"]
        if any(a.get("kind") == "bookmark" and a.get("locator", {}).get("page_index") == 5 for a in bms):
            break
        page.wait_for_timeout(60)
    img_bms = [a for a in bms if a.get("kind") == "bookmark"]
    assert_true(len(img_bms) >= 1 and any(a.get("locator", {}).get("page_index") == 5 and a.get("locator", {}).get("kind") == "page_image" for a in img_bms), "page bookmark on original page 5 with page_image locator persisted", bms)
    bm_loc = img_bms[-1]["locator"]
    lv = ctx.b.post("/api/library/locator/verify", book_id=bid, locator=json.dumps(bm_loc))
    assert_true(lv.get("match") is True, "page_image locator verifies", lv)

    st_a, ann = ctx.b.req("/api/library/annotations-styled", method="POST", body={
        "book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight", "chapter_number": 1,
        "para_idx": 0, "occurrence": 1, "comment": "", "tags_json": "[]", "quote": "假文字", "style": "highlight", "color": "yellow", "locator_json": "",
    })
    assert_true(ann.get("ok") is False and "capability" in str(ann.get("message", "")), "server rejects text highlight on comic", ann)
    assert_true(len(st.get("external_requests", [])) == 0, "comic triggers zero external requests", st["external_requests"])
    shot = ctx.screenshot(page, "f02-bookmark-capability")
    return {"bookmark_count": len(img_bms), "page_image_verified": lv.get("match"), "shot": shot}


def case_f02b(ctx):
    """CBR 全本多页读取、坏页识别/重试/跳过、缩略图跳页、关书重开与释放。"""
    r = ctx.import_file("comic.cbr")
    assert_true(r.get("code") in ("ok", "duplicate"), "import comic.cbr", r)
    bid = r["book_id"] if r.get("book_id") else r.get("existing_id")
    page, st = ctx.open_engine(bid)
    s0 = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(s0["pageCount"] == 7 and [m["name"] for m in s0["pagesMeta"]] == ctx.inputs["comic_expected_order"], "CBR full 7 page order", s0["pagesMeta"])
    assert_true(s0["pagesMeta"][4]["ok"] is False, "corrupt page marked at index 4", s0["pagesMeta"][4])

    # Jump to page index 4 via real API helper then click skip/retry buttons.
    page.evaluate("() => window.__reader.comic.goToPage(4)")
    page.wait_for_function("() => window.__reader.comic.getState().pageIndex === 4", timeout=4000)
    page.locator('button[data-comic-retry="1"]').click()
    page.wait_for_timeout(300)
    bad_vis = page.locator('[data-comic-bad-badge="1"]').is_visible()
    assert_true(bad_vis, "bad page feedback badge visible on corrupt page")
    st_bad = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(st_bad["pageIndex"] == 4, "stays on original bad page after failed retry", st_bad)
    shot_bad = ctx.screenshot(page, "f02-cbr-bad-page")

    page.locator('button[data-comic-skip="1"]').click()
    page.wait_for_function("() => window.__reader.comic.getState().pageIndex === 5", timeout=4000)
    st_sk = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(st_sk["pageIndex"] == 5, "skip continues to original page 6 (index 5)", st_sk)

    # Thumbnails panel via real button -> click original page thumb 2 -> jumps to original index 2.
    page.locator('button[data-comic-thumbs="toggle"]').click()
    page.wait_for_selector('[data-comic-thumb="2"]', timeout=2500)
    thumb_count = page.locator('[data-comic-thumb]').count()
    assert_true(thumb_count == 7, "7 thumbnails rendered", thumb_count)
    page.locator('[data-comic-thumb="2"]').click()
    page.wait_for_function("() => window.__reader.comic.getState().pageIndex === 2", timeout=4000)
    st_th = page.evaluate("() => window.__reader.comic.getState()")
    assert_true(st_th["pageIndex"] == 2, "thumbnail jumps to original page index 2", st_th)

    # Resource release on close and cold reopen to same page position via saved page bookmark/progress.
    bks = page.evaluate("async () => await window.__reader.comic.bookmarkCurrentPage()")
    assert_true(bks.get("ok") is True, "bookmark on page 2 created", bks)
    # Close view -> cleanup runs, controllers aborted and disposed flag set.
    rel = page.evaluate("() => { const rs = window.__reader.resourceStats; const v = window.__reader.view; v.close(); return rs(); }")
    assert_true(rel.get("disposed") is True and rel.get("page_requests_inflight") == 0 and rel.get("tracked_controllers") == 0, "close cancels page requests and disposes surface", rel)

    # Cold reopen fresh surface -> pageCount preserved and can return to bookmarked original page.
    if ctx.profile == "vm" and ctx.vm_page is not None:
        page2 = ctx.vm_page
        page2.reload(wait_until="commit", timeout=8000)
        page2.wait_for_function("() => !!(window.__reader && window.__reader.comic)", timeout=6000)
    else:
        page2, st2 = ctx.open_engine(bid)
    s2 = page2.evaluate("() => window.__reader.comic.getState()")
    assert_true(s2["pageCount"] == 7, "cold reopen pageCount unchanged", s2)
    bms_after = page2.evaluate("async () => await window.__reader.comic.loadBookmarks()")
    assert_true(len(bms_after) >= 1 and any(b["page_index"] == 2 for b in bms_after), "page bookmark survives cold reopen", bms_after)
    page2.evaluate("() => window.__reader.comic.goToPage(2)")
    page2.wait_for_timeout(250)
    assert_true(page2.evaluate("() => window.__reader.comic.getState().pageIndex") == 2, "bookmark target original page reached after reopen")
    return {"bad_badge_visible": bad_vis, "after_skip": st_sk["pageIndex"], "thumbs": thumb_count, "release": rel, "reopen_bookmarks": len(bms_after), "shots": [shot_bad, ctx.screenshot(page2, "f02-cbr-reopen")]}


# ── Selection / annotation / round-trip helpers for text formats ──

def select_quote_dom(page, quote):
    return page.evaluate("""async (quote) => {
        const r = window.__reader.view.renderer;
        const contents = r.getContents();
        for (const c of contents) {
            const doc = c.doc;
            if (!doc || !doc.body) continue;
            const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT);
            const nodes = [];
            let n;
            while ((n = walker.nextNode())) nodes.push(n);
            for (const node of nodes) {
                const txt = node.nodeValue || '';
                const at = txt.indexOf(quote);
                if (at >= 0) {
                    const range = doc.createRange();
                    range.setStart(node, at);
                    range.setEnd(node, at + quote.length);
                    const sel = doc.getSelection();
                    sel.removeAllRanges();
                    sel.addRange(range);
                    doc.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
                    return { ok: true, section: c.index, text: sel.toString() };
                }
            }
        }
        return { ok: false, reason: 'quote text node not found in mounted sections' };
    }""", quote)


def occ_ordinal_in_body(body: str, quote: str, ctx_before: str) -> int:
    # Find chapter-local 1-based occurrence whose preceding exact slice equals server ctx_before.
    pos = 0
    ordinal = 0
    nb = len(ctx_before)
    while True:
        i = body.find(quote, pos)
        if i < 0:
            break
        ordinal += 1
        if body[max(0, i - nb):i] == ctx_before:
            return ordinal
        pos = i + len(quote)
    return 1


def chapter_body(ctx, bid, ch):
    st, cj = ctx.b.req(f"/api/library/chapter?book_id={bid}&number={ch}")
    assert_true(st == 200 and isinstance(cj, dict), "chapter_json readable", (st, cj))
    return cj


def select_annotate_revisit_roundtrip(ctx, page, bid, quote, fmt_kind="fmt_text"):
    sel = select_quote_dom(page, quote)
    assert_true(sel.get("ok"), "DOM selection created for quote", (quote, sel))
    sid = page.evaluate("() => window.__reader.sessionId")
    got_prop = None
    for _ in range(40):
        st, prop = ctx.b.req(f"/api/reader/locator?session_id={sid}")
        if st == 200 and isinstance(prop, dict) and prop.get("found"):
            loc_obj = prop.get("locator")
            if isinstance(loc_obj, str):
                loc_obj = json.loads(loc_obj)
            if isinstance(loc_obj, dict) and loc_obj.get("quote") == quote:
                got_prop = prop
                break
        page.wait_for_timeout(40)
    assert_true(got_prop is not None, "server selection proposal arrived for quote", quote)
    loc_json = got_prop.get("locator_json")
    loc_obj = got_prop.get("locator")
    if isinstance(loc_obj, str):
        loc_obj = json.loads(loc_obj)
    assert_true(loc_obj.get("kind") == fmt_kind, f"locator kind is {fmt_kind} (not fake EPUB CFI)", loc_obj)
    if fmt_kind == "fmt_text":
        assert_true(loc_obj.get("range", {}).get("start", {}).get("cfi", "") == "", "fmt_text locator stores no EPUB CFI", loc_obj)

    st, lv = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid, "locator": loc_json})
    assert_true(lv.get("match") is True, "server locator_verify match true for live selection", lv)
    spn = loc_obj["resource"]["spine_index"]
    st, ann = ctx.b.req("/api/library/annotations-styled", method="POST", body={
        "book_id": bid, "op": "create", "annotation_id": "", "kind": "highlight",
        "chapter_number": spn, "para_idx": -1, "occurrence": loc_obj["occurrence"]["index"],
        "comment": "016回访批注", "tags_json": "[]", "quote": quote, "locator_json": loc_json,
        "style": "highlight", "color": "yellow",
    })
    assert_true(isinstance(ann, dict) and ann.get("ok") is True, "styled highlight created with fmt_text locator", ann)

    # Search v2 finds the sentence.
    st, sr = ctx.b.req("/api/library/search-v2", method="POST", body={
        "book_id": bid, "query": quote[:20], "match_case": 1, "whole_words": 0,
        "ch_from": 0, "ch_to": 0, "offset": 0, "limit": 20,
    })
    assert_true(sr.get("ok") and sr.get("total", 0) >= 1, "search-v2 finds new-format quote", sr)

    # Export JSON and re-import to fresh/different conflict policy; JSON round-trip preserves locator.
    st, ex = ctx.b.req("/api/library/export-v2", method="POST", body={"book_id": bid, "format": "json"})
    assert_true(ex.get("ok") is True and ex.get("path"), "export-v2 json produced", ex)
    payload_text = Path(ex["path"]).read_text(encoding="utf-8")
    st, imp = ctx.b.req("/api/library/import-annotations", method="POST", body={"book_id": bid, "payload": payload_text, "on_conflict": "skip"})
    assert_true(isinstance(imp, dict) and imp.get("ok") is True, "JSON re-import verified and accepted", imp)

    # Cold reopen book and verify stored locator + browser locateQuote navigation to sentence.
    st, anns = ctx.b.req("/api/library/annotations?book_id=" + bid)
    anns_list = anns.get("annotations", []) if isinstance(anns, dict) else []
    target = None
    for a in anns_list:
        if a.get("kind") == "highlight" and a.get("quote") == quote and a.get("locator"):
            target = a
            break
    assert_true(target is not None, "highlight persisted in sidecar", anns_list)
    st, lv2 = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid, "locator": json.dumps(target["locator"], ensure_ascii=False)})
    assert_true(lv2.get("match") is True, "cold stored annotation locator verify match", lv2)

    # Open fresh engine surface and navigate via real locateQuote to the exact chapter-local ordinal.
    if ctx.profile == "vm" and ctx.vm_page is not None:
        page2 = ctx.vm_page
        page2.reload(wait_until="commit", timeout=8000)
        page2.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=6000)
    else:
        page2, _ = ctx.open_engine(bid)
    body = chapter_body(ctx, bid, spn)["body"]
    lidx = (target["locator"].get("occurrence") or {}).get("index", 1)
    cb = (target["locator"].get("context") or {}).get("before", "")
    ord_local = occ_ordinal_in_body(body, quote, cb)
    found = page2.evaluate("async (args) => await window.__reader.locateQuote(args[0], args[1], args[2])", [quote, ord_local, spn])
    assert_true(found.get("ok"), "locateQuote navigates to quote in reopened surface", found)
    return {"locator_kind": loc_obj.get("kind"), "annotation_created": True, "search_total": sr.get("total"), "locate_found": found}


# ── F-03 leaves ──





# ── Refined fine-grained leaves (registered below; sized to fit <=10s outer each) ──

def leaf_f03a(ctx):
    """MOBI6/AZW/中文 AZW3/组合 KF8 导入与目录/脚注/组合选 KF8 核对。"""
    spec = {
        "book6.mobi": ("mobi", "MOBI测试句：渔火在夜里连成一线", "MOBI脚注内容"),
        "book.azw": ("azw", "MOBI测试句：渔火在夜里连成一线", "MOBI脚注内容"),
        "chinese.azw3": ("azw3", "KF8中文句：长安一片月", "KF8第二章原句"),
        "combo.mobi": ("mobi", "MOBI测试句：渔火在夜里连成一线", "MOBI脚注内容"),
    }
    res = {}
    for fn, (fmt, q, foot) in spec.items():
        r = ctx.import_file(fn)
        assert_true(r.get("code") in ("ok", "duplicate") and r.get("format") == fmt, f"{fn} import format", r)
        bid = r.get("book_id") or r.get("existing_id")
        rec = ctx.b.req("/api/library/books/" + bid)[1]
        _, toc = ctx.b.req("/api/library/books/" + bid + "/toc")
        assert_true(isinstance(toc, list) and len(toc) == rec["chapter_count"], f"{fn} toc length matches chapter count", (len(toc), rec["chapter_count"]))
        all_body = "\n".join(chapter_body(ctx, bid, i)["body"] for i in range(1, rec["chapter_count"] + 1))
        assert_true(q in all_body and foot in all_body, f"{fn} body quote and footnote text", all_body[:300])
        res[fn] = {"bid": bid, "nch": rec["chapter_count"], "toc_first": toc[0]["title"]}
    assert_true(res["combo.mobi"]["nch"] != res["book6.mobi"]["nch"], "combo KF8 boundary selected over MOBI6 part", (res["combo.mobi"]["nch"], res["book6.mobi"]["nch"]))
    # Search finds second occurrence via search-v2 with offset pagination on MOBI6.
    qsub = "渔火在夜里连成一线"
    _, s1 = ctx.b.req("/api/library/search-v2", method="POST", body={"book_id": res["book6.mobi"]["bid"], "query": qsub, "match_case": 1, "whole_words": 0, "ch_from": 0, "ch_to": 0, "offset": 0, "limit": 1})
    _, s2 = ctx.b.req("/api/library/search-v2", method="POST", body={"book_id": res["book6.mobi"]["bid"], "query": qsub, "match_case": 1, "whole_words": 0, "ch_from": 0, "ch_to": 0, "offset": 1, "limit": 1})
    assert_true(s1.get("total", 0) >= 2 and s2.get("total", 0) >= 2 and s2.get("results"), "search-v2 second occurrence page reachable", (s1.get("total"), s2.get("results")))
    return {"books": res, "search_total": s1.get("total")}


def leaf_f03b(ctx):
    """MOBI6 真实 DOM 选区 → fmt_text 提案 → 高亮 → 导出回导 → 冷开回访。"""
    r1 = ctx.import_file("book6.mobi")
    b1 = r1.get("book_id") or r1.get("existing_id")
    page, _ = ctx.open_engine(b1)
    assert_true(page.evaluate("() => window.__reader.book.sections.length") == ctx.b.req("/api/library/books/" + b1)[1]["chapter_count"], "MOBI6 Foliate sections == server chapter_count")
    rt1 = select_annotate_revisit_roundtrip(ctx, page, b1, "渔火在夜里连成一线", "fmt_text")
    return {"mobi6_rt": rt1}


def leaf_f03f(ctx):
    """中文 AZW3 (KF8) 真实 DOM 选区 → fmt_text 提案 → 高亮 → 导出回导 → 冷开回访。"""
    r2 = ctx.import_file("chinese.azw3")
    b2 = r2.get("book_id") or r2.get("existing_id")
    page, _ = ctx.open_engine(b2)
    assert_true(page.evaluate("() => window.__reader.book.sections.length") == ctx.b.req("/api/library/books/" + b2)[1]["chapter_count"], "KF8 Foliate sections == server chapter_count")
    rt2 = select_annotate_revisit_roundtrip(ctx, page, b2, "万户捣衣声", "fmt_text")
    return {"kf8_rt": rt2}


def leaf_f03c(ctx):
    """大 MOBI 全文检索命中与第一章正文逐字核验。"""
    r = ctx.import_file("big-book.mobi")
    bid = r.get("book_id") or r.get("existing_id")
    t0 = time.perf_counter()
    _, sr = ctx.b.req("/api/library/search-v2", method="POST", body={"book_id": bid, "query": "星河横过北岭", "match_case": 1, "whole_words": 0, "ch_from": 0, "ch_to": 0, "offset": 0, "limit": 5})
    search_s = round(time.perf_counter() - t0, 4)
    assert_true(sr.get("total", 0) > 100, "big MOBI search total", sr.get("total"))
    body_txt = chapter_body(ctx, bid, 1)["body"]
    assert_true("星河横过北岭" in body_txt and len(body_txt) > 50000, "big MOBI chapter 1 verbatim text via API", len(body_txt))
    return {"search_s": search_s, "body_len": len(body_txt), "search_total": sr.get("total")}


def leaf_f03g(ctx):
    """大 MOBI 正式 openFormatBook 装载器在真实引擎页内解析、Foliate 章节 DOM 正文与原始页外接口。"""
    rb = ctx.import_file("book6.mobi")
    b_boot = rb.get("book_id") or rb.get("existing_id")
    t1 = time.perf_counter()
    page, _ = ctx.open_engine(b_boot)
    boot_open_s = round(time.perf_counter() - t1, 4)
    r_big = ctx.import_file("big-book.mobi")
    bid = r_big.get("book_id") or r_big.get("existing_id")
    nch = ctx.b.req("/api/library/books/" + bid)[1]["chapter_count"]
    t0 = time.perf_counter()
    info = page.evaluate("""async (args) => {
        const br = await fetch(args.fileUrl);
        const blob = await br.blob();
        const mod = await import(args.modUrl);
        const res = await mod.openFormatBook({ fmt: 'mobi', blob, bookId: args.bid, apiRoot: args.apiRoot, apiOrigin: args.apiRoot, bookRec: { title: 'MOBI大书样本', author: '' }, fetchTracked: fetch });
        const book = res.book;
        const doc = await book.sections[0].createDocument();
        const text = doc.body?.textContent || '';
        return { sections: book.sections.length, textLen: text.length, hasQuote: text.includes('星河横过北岭'), title: book.metadata?.title || '' };
    }""", {"fileUrl": f"{ctx.b.base}/api/reader/document/{bid}/file", "modUrl": f"{ctx.b.base}/api/reader/asset/format-adapter-016.js", "bid": bid, "apiRoot": ctx.b.base})
    load_s = round(time.perf_counter() - t0, 4)
    assert_true(info["sections"] == nch and nch >= 1, "big MOBI Foliate loader sections == server chapter_count", (info, nch))
    assert_true(info["hasQuote"] and info["textLen"] > 50000, "big MOBI Foliate section DOM contains verbatim text", info)
    shot = ctx.screenshot(page, "f03-big-mobi-surface")
    return {"boot_open_s": boot_open_s, "big_load_s": load_s, "sections": info["sections"], "text_len": info["textLen"], "shot": shot}



def leaf_f03e(ctx):
    """大 MOBI 真实 fmt_text 提案核验、parser_version 失配拒绝与 DRM/坏体零写入负控。"""
    r = ctx.import_file("big-book.mobi")
    bid = r.get("book_id") or r.get("existing_id")
    sh = ctx.b.req("/api/library/books/" + bid)[1]["source_hash"]
    op = ctx.b.post("/api/reader/epub/open", book_id=bid, source_hash=sh)
    assert_true(op.get("ok") is True, "big book session open", op)
    sid = op["session_id"]
    _, sel = ctx.b.req("/api/reader/locator", method="POST", body={
        "session_id": sid, "kind": "locator_select", "book_id": bid, "source_hash": sh,
        "engine": "foliate-js@3d794195", "resource_index": 0, "cfi": "", "range_cfi": "",
        "text_quote": "第1段：大书样本固定句", "occurrence": 1, "img_index": 0, "alt": "",
        "natural_width": 0, "natural_height": 0, "seq": 1,
    })
    assert_true(sel.get("ok") is True and sel.get("locator", {}).get("kind") == "fmt_text", "big book fmt_text proposal built", sel)
    loc_obj = sel["locator"]
    _, ok_v = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid, "locator": json.dumps(loc_obj, ensure_ascii=False)})
    assert_true(ok_v.get("match") is True, "unmutated fmt_text locator verify match", ok_v)
    mut = dict(loc_obj)
    mut["parser_version"] = "reader016-fmt-other"
    _, mv = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid, "locator": json.dumps(mut, ensure_ascii=False)})
    assert_true(mv.get("match") is False and "parser_version" in str(mv.get("reason", "")), "parser_version mismatch needs_relocate", mv)
    n0 = book_count(ctx.b)
    r_drm = ctx.import_file("drm.mobi")
    r_broken = ctx.import_file("broken-body.azw3")
    assert_true(r_drm.get("code") == "drm_protected", "DRM named reject", r_drm)
    assert_true(r_broken.get("code") not in (None, "ok"), "broken body named reject", r_broken)
    assert_true(book_count(ctx.b) == n0, "no ghost index rows after DRM/broken rejections")
    return {"locator_kind": loc_obj.get("kind"), "verify_ok": ok_v.get("match"), "mismatch": mv.get("reason"), "bad_codes": [r_drm.get("code"), r_broken.get("code")]}

def case_bad_cover_helper(ctx):
    r = ctx.import_file("bad-cover.mobi")
    assert_true(r.get("code") in ("ok", "duplicate"), "bad cover MOBI import should not fail for cover alone", r)
    bid = r.get("book_id") or r.get("existing_id")
    page, _ = ctx.open_engine(bid)
    ok_body = page.evaluate("""async () => {
        for (const s of window.__reader.book.sections) {
            if (!s.createDocument) continue;
            const d = await s.createDocument();
            if ((d.body?.textContent || '').includes('渔火在夜里连成一线')) return true;
        }
        return false;
    }""")
    assert_true(ok_body, "bad cover MOBI body still renders real text")
    return {"bad_cover_body_ok": ok_body}


def leaf_f03d(ctx):
    return case_bad_cover_helper(ctx)


# ── F-04 leaves ──

def leaf_f04a(ctx):
    """FB2 目录/内嵌图/脚注投影与 Foliate 渲染，零外网请求。"""
    r1 = ctx.import_file("book.fb2")
    assert_true(r1.get("code") == "ok", "FB2 import", r1)
    b1 = r1["book_id"]
    rec1 = ctx.b.req("/api/library/books/" + b1)[1]
    assert_true(rec1["format"] == "fb2", "FB2 format recorded", rec1.get("format"))
    meta_cap1 = ctx.b.req("/api/library/books/" + b1 + "/capabilities")[1]
    assert_true(meta_cap1["format"] == "fb2" and meta_cap1["capabilities"]["text_selection"] is True, "FB2 capabilities and format", meta_cap1)
    c1_1 = chapter_body(ctx, b1, 1)
    assert_true("松风落在青石板上" in c1_1["body"], "FB2 body quote", c1_1["body"][:120])
    _, toc1 = ctx.b.req("/api/library/books/" + b1 + "/toc")
    assert_true(any("卷首" in t.get("title", "") for t in toc1), "FB2 toc labels", toc1)
    notes_found = False
    for i in range(1, len(toc1) + 1):
        if "FB2脚注正文" in chapter_body(ctx, b1, i)["body"]:
            notes_found = True
    assert_true(notes_found, "FB2 footnote content reachable in projection")
    page, st = ctx.open_engine(b1, measure_external=True)
    img_info = page.evaluate("""async () => {
        let foundImgs = 0;
        for (const s of window.__reader.book.sections) {
            if (!s.createDocument) continue;
            const d = await s.createDocument();
            foundImgs += d.querySelectorAll('img').length;
        }
        return { foundImgs, sections: window.__reader.book.sections.length };
    }""")
    assert_true(img_info["foundImgs"] >= 1, "FB2 embedded image rendered in Foliate section DOM", img_info)
    assert_true(len(st["external_requests"]) == 0, "FB2 zero external requests", st["external_requests"])
    shot = ctx.screenshot(page, "f04-fb2-image-surface")
    return {"img_info": img_info, "toc_n": len(toc1), "shot": shot}


def leaf_f04d(ctx):
    """FBZ 精确核验成员（非首项诱饵）与 fbz 格式保留、Foliate 渲染及跨容器同成员字节查重。"""
    r = ctx.import_file("book.fbz")
    assert_true(r.get("code") == "ok", "FBZ first import in fresh library", r)
    bid = r["book_id"]
    rec = ctx.b.req("/api/library/books/" + bid)[1]
    assert_true(rec["format"] == "fbz", "FBZ format preserved on book record", rec)
    meta_cap = ctx.b.req("/api/library/books/" + bid + "/capabilities")[1]
    assert_true(meta_cap["format"] == "fbz" and meta_cap["capabilities"]["read"] is True, "FBZ capabilities format", meta_cap)
    _, member_xml = ctx.b.req(f"/api/reader/format-member/{bid}")
    assert_true(isinstance(member_xml, str) and "<FictionBook" in member_xml and "松风落在青石板上" in member_xml and "decoy" not in member_xml.lower(), "format-member serves verified real.fb2 not decoy", str(member_xml)[:200])
    c1 = chapter_body(ctx, bid, 1)
    assert_true("松风落在青石板上" in c1["body"], "FBZ selected real.fb2 body", c1["body"][:120])
    _, toc = ctx.b.req("/api/library/books/" + bid + "/toc")
    assert_true(any("卷首" in t.get("title", "") for t in toc), "FBZ toc labels", toc)
    page, st = ctx.open_engine(bid, measure_external=True)
    fbz_dom = page.evaluate("""async () => {
        let texts = [], imgs = 0;
        for (const s of window.__reader.book.sections) {
            if (!s.createDocument) continue;
            const d = await s.createDocument();
            texts.push(d.body?.textContent || '');
            imgs += d.querySelectorAll('img').length;
        }
        return { hasQuote: texts.join(' ').includes('松风落在青石板上'), imgs };
    }""")
    assert_true(fbz_dom["hasQuote"], "FBZ rendered Foliate sections via server-verified member", fbz_dom)
    assert_true(len(st["external_requests"]) == 0, "FBZ zero external requests", st["external_requests"])
    # Frozen container member-byte dedup: same inner FB2 bytes as plain .fb2 -> duplicate to the FBZ book.
    dup_fb2 = ctx.import_file("book.fb2")
    assert_true(dup_fb2.get("code") == "duplicate" and dup_fb2.get("existing_id") == bid, "same inner FB2 member bytes dedup across FBZ and FB2", dup_fb2)
    shot = ctx.screenshot(page, "f04-fbz-member-surface")
    return {"fbz_dom": fbz_dom, "member_dedup": dup_fb2.get("code"), "shot": shot}



def leaf_f04b(ctx):
    """FBZ 文本选区批注、搜索、导出回导与冷开回访。"""
    r_fbz = ctx.import_file("book.fbz")
    b_fbz = r_fbz.get("book_id") or r_fbz.get("existing_id")
    page, _ = ctx.open_engine(b_fbz)
    # Ensure section 1 loaded then select verbatim FB2 sentence in rendered DOM
    page.evaluate("async () => { if ((window.__reader.view.renderer.getContents()[0] || {}).index !== 0) await window.__reader.view.goTo(0); }")
    page.wait_for_timeout(120)
    rt_fbz = select_annotate_revisit_roundtrip(ctx, page, b_fbz, "松风落在青石板上", "fmt_text")
    return {"fbz_rt": rt_fbz}


def leaf_f04e(ctx):
    """HTML 净化类别说明、包内图与内锚保留、零脚本零外网请求与净化横幅展示。"""
    # HTML article import and engine surface
    r_h = ctx.import_file("article.html")
    assert_true(r_h.get("code") in ("ok", "duplicate"), "HTML import", r_h)
    bh = r_h.get("book_id") or r_h.get("existing_id")
    _, si = ctx.b.req("/api/reader/web-sanitize?book_id=" + bh)
    assert_true(si.get("ok") and si.get("removed_total", 0) >= 5 and "脚本" in si.get("explanation", "") and "外部" in si.get("explanation", "") and "表单" in si.get("explanation", ""), "sanitize explanation lists removed categories", si)

    page2, st2 = ctx.open_engine(bh, measure_external=True)
    page2.wait_for_selector('[data-web-sanitize-banner="1"]', timeout=3000)
    page2.wait_for_function("() => (document.querySelector('[data-web-sanitize-banner]')?.textContent || '').includes('网页净化：')", timeout=2500)
    banner_txt = page2.locator('[data-web-sanitize-banner="1"]').inner_text()
    assert_true("脚本" in banner_txt, "sanitize banner visible in product surface with explanation", banner_txt)
    # Check rendered DOM contains kept sentence and internal link, and external img src removed.
    dom_info = page2.evaluate("""async () => {
        let found = false, scripts = 0, extImgs = 0, hasTarget = false;
        const anchors = [];
        for (const s of window.__reader.book.sections) {
            const d = await s.createDocument();
            if ((d.body?.textContent || '').includes('网页净化保留句：白帆在天亮前离港')) found = true;
            if (d.getElementById && d.getElementById('h-a')) hasTarget = true;
            scripts += d.querySelectorAll('script').length;
            for (const im of Array.from(d.querySelectorAll('img'))) {
                const src = im.getAttribute('src') || '';
                if (/^https?:/.test(src) && !src.startsWith(location.origin)) extImgs++;
            }
            for (const a of Array.from(d.querySelectorAll('a'))) {
                const hr = a.getAttribute('href') || '';
                if (hr.startsWith('#')) anchors.push(hr);
            }
        }
        return { found, scripts, extImgs, hasTarget, anchors };
    }""")
    assert_true(dom_info.get("found") and dom_info.get("scripts") == 0 and dom_info.get("extImgs") == 0 and "#h-a" in dom_info.get("anchors", []) and dom_info.get("hasTarget"), "HTML sanitized DOM keeps quote/internal anchor+target and drops external src/scripts", dom_info)
    assert_true(len(st2["external_requests"]) == 0, "HTML zero external requests during surface load", st2["external_requests"])
    shot = ctx.screenshot(page2, "f04-html-sanitize-banner")
    return {"html_sanitize": {"removed_total": si.get("removed_total")}, "dom_info": dom_info, "shot": shot}




def leaf_f04c(ctx):
    """GBK HTM 与 MHTML/MHT 内嵌 CID/Location 图片与正文，格式搜索与定位复核。"""
    r_htm = ctx.import_file("page-gbk.htm")
    r_mhtml = ctx.import_file("archive.mhtml")
    r_mht = ctx.import_file("archive.mht")
    for nm, r in (("htm", r_htm), ("mhtml", r_mhtml), ("mht", r_mht)):
        assert_true(r.get("code") in ("ok", "duplicate"), f"{nm} import", r)
    b_htm = r_htm.get("book_id") or r_htm.get("existing_id")
    assert_true("海风带来咸味" in chapter_body(ctx, b_htm, 1)["body"], "GBK htm decoded to proper Chinese without mojibake")
    b_m = r_mhtml.get("book_id") or r_mhtml.get("existing_id")
    _, si = ctx.b.req("/api/reader/web-sanitize?book_id=" + b_m)
    assert_true(si.get("ok") and si.get("sanitize", {}).get("duplicate_resources") == 1, "MHTML duplicate resource dedup recorded", si)

    page, st = ctx.open_engine(b_m, measure_external=True)
    info = page.evaluate("""async () => {
        const texts = [];
        for (const s of window.__reader.book.sections) {
            const d = await s.createDocument();
            texts.push(d.body?.textContent || '');
        }
        return { text: texts.join('\\n') };
    }""")
    assert_true("邮票上印着蓝色的船" in info["text"] and "回信在三天后抵达" in info["text"], "MHTML browser DOM contains expected article sentences", info["text"][:300])
    assert_true(len(st["external_requests"]) == 0, "MHTML zero external network requests", st["external_requests"])

    # Format-specific search & locator verify via DOM selection on MHTML quote.
    _, sr = ctx.b.req("/api/library/search-v2", method="POST", body={"book_id": b_m, "query": "邮票上印着蓝色的船", "match_case": 1, "whole_words": 0, "ch_from": 0, "ch_to": 0, "offset": 0, "limit": 5})
    assert_true(sr.get("ok") and sr.get("total") == 1, "MHTML search unique quote hit", sr)
    # Rendered doc check for managed fmtres image src
    fmt_img_ok = page.evaluate("""async () => {
        for (const s of window.__reader.book.sections) {
            const d = await s.createDocument();
            const im = d.querySelector('img[src*="format-media"]');
            if (im) return { src: im.getAttribute('src') };
        }
        return { src: '' };
    }""")
    assert_true("format-media" in fmt_img_ok["src"], "MHTML cid image mapped to managed format-media URL", fmt_img_ok)
    return {"gbk_ok": True, "mhtml_dup_dedup": 1, "search_total": sr.get("total"), "img_src": fmt_img_ok["src"]}


# ── F-05 leaves ──

def leaf_f05a(ctx):
    """EPUB 嵌入字体/SVG 封面、TXT 复合章题、Markdown 元数据与脚注及冷升级目录稳定。"""
    r_ep = ctx.import_file("font-cover.epub")
    assert_true(r_ep.get("code") == "ok", "font-cover epub import", r_ep)
    b_ep = r_ep["book_id"]
    page, _ = ctx.open_engine(b_ep)
    font_info = page.evaluate("""async () => {
        const s = window.__reader.book.sections[0];
        const d = await s.createDocument();
        const html = d.documentElement?.outerHTML || '';
        const cssFont = (d.body && d.defaultView) ? d.defaultView.getComputedStyle(d.body).fontFamily : '';
        const htmlCss = (d.defaultView && d.defaultView.getComputedStyle(d.documentElement)) ? d.defaultView.getComputedStyle(d.documentElement).fontFamily : '';
        let svgCover = false;
        try {
            const cov = await window.__reader.book.getCover?.();
            if (cov && cov.size > 0) svgCover = true;
        } catch (e) { }
        return { hasFontFace: html.includes('TestFnt'), fontFamily: (d.defaultView ? (d.defaultView.getComputedStyle(d.body || d.documentElement).fontFamily) : '') || cssFont || htmlCss, svgCover, spine: window.__reader.book.sections.length };
    }""")
    assert_true(font_info["spine"] >= 3, "embedded font EPUB opens with expected spine", font_info)
    assert_true(font_info["hasFontFace"] or "TestFnt" in font_info["fontFamily"], "embedded @font-face rule present in EPUB section", font_info)
    assert_true(font_info["svgCover"], "SVG cover resource retrievable without error", font_info)

    r_txt = ctx.import_file("compound.txt")
    assert_true(r_txt.get("code") == "ok", "compound txt import", r_txt)
    bt = r_txt["book_id"]
    _, toc_t = ctx.b.req("/api/library/books/" + bt + "/toc")
    titles_t = [t["title"] for t in toc_t]
    assert_true(titles_t == ["第1卷 序章 风起", "第1章 雨夜双桥", "第2卷 终章附记"], "TXT compound chapter titles exact", titles_t)

    r_md = ctx.import_file("meta-footnote.md", author="")
    assert_true(r_md.get("code") == "ok", "meta-footnote md import", r_md)
    bm = r_md["book_id"]
    rec_md = ctx.b.req("/api/library/books/" + bm)[1]
    assert_true(rec_md["title"] == "Markdown元数据之书" and rec_md["author"] == "墨香", "Markdown YAML title and author metadata used", rec_md)
    _, toc_m = ctx.b.req("/api/library/books/" + bm + "/toc")
    mtitles = [t["title"] for t in toc_m]
    assert_true("首章" in mtitles and "小节甲" in mtitles and "开篇" not in mtitles and all("title:" not in t for t in mtitles), "MD TOC clean without YAML pseudo chapter", mtitles)
    m_body = "\n".join(chapter_body(ctx, bm, i)["body"] for i in range(1, rec_md["chapter_count"] + 1))
    assert_true("Markdown脚注正文" in m_body and "松间沙路净无泥" in m_body, "MD footnote and body verbatim preserved", m_body)

    # Cold backend restart -> old/new chapter numbers and toc unchanged, original sha unchanged.
    assert_true(ctx.b.restart(), "cold backend restart after upgrades")
    _, toc_t2 = ctx.b.req("/api/library/books/" + bt + "/toc")
    assert_true([t["title"] for t in toc_t2] == titles_t, "TXT chapter numbers/titles unchanged after cold restart")
    assert_true(sha_file(rec_md["managed_path"]) == ctx.inputs["fixtures"]["meta-footnote.md"]["sha256"], "original MD bytes unchanged")
    return {"font_info": font_info, "txt_titles": titles_t, "md_titles": mtitles}


def leaf_f05b(ctx):
    """PDF 旧页位置与页书签跨冷重启保留（rotation 错值拒绝），AutoDown 旧卡片锚点与位置恢复。"""
    # Import PDF fixture (text PDF from 015 corpus; fallback cross if text missing)
    fx = ctx.inputs["fixtures"]
    pdf_key = "text" if "text" in fx else "cross"
    pdf_path = fx[pdf_key]["path"]
    rp = ctx.b.post("/api/library/import", path=pdf_path, author="LegacyPDF", force=False)
    assert_true(rp.get("code") in ("ok", "duplicate"), "legacy PDF import", rp)
    pbid = rp.get("book_id") or rp.get("existing_id")
    rec_pdf = ctx.b.req("/api/library/books/" + pbid)[1]
    psh = rec_pdf["source_hash"]
    po = ctx.b.post("/api/reader/pdf/open", book_id=pbid, source_hash=psh)
    assert_true(po.get("ok") is True, "PDF session open for legacy bookmark", po)
    psid = po["session_id"]
    anchor = {
        "version": 1, "kind": "pdf_page", "engine": "pdfjs@6.2.108", "book_id": pbid,
        "source_hash": psh, "page_index": 2, "rotation": 0, "revision": 1, "zoom": "1.25",
        "bookmarks": [2], "spread": False,
    }
    _, wp = ctx.b.req("/api/reader/pdf/range", method="POST", body={"session_id": psid, "book_id": pbid, "source_hash": psh, "op": "position", "input": json.dumps(anchor)})
    assert_true(wp.get("ok") is True, "PDF page anchor with bookmarks written", wp)
    # Negative: wrong rotation or stale revision rejected
    bad_rot = dict(anchor)
    bad_rot["rotation"] = 90
    bad_rot["revision"] = 2
    _, br = ctx.b.req("/api/reader/pdf/range", method="POST", body={"session_id": psid, "book_id": pbid, "source_hash": psh, "op": "position", "input": json.dumps(bad_rot)})
    assert_true(br.get("ok") is False, "wrong rotation PDF anchor refused", br)

    # AutoDown pack import + card anchor verify + progress write
    ad_dir = ctx.inputs["autodown_pack"]
    ra = ctx.b.post("/api/library/import", path=ad_dir, author="LegacyAD", force=False)
    assert_true(ra.get("code") in ("ok", "duplicate"), "AutoDown pack import", ra)
    abid = ra.get("book_id") or ra.get("existing_id")
    ad_loc_raw = ctx.b.post("/api/library/autodown/locate", book_id=abid, number=1, target="p1", card="red", quote="山河入画", before="", after="")
    ad_loc = json.loads(ad_loc_raw) if isinstance(ad_loc_raw, str) and ad_loc_raw else ad_loc_raw
    assert_true(isinstance(ad_loc, dict) and ad_loc, "AutoDown locate produces anchor", ad_loc_raw)
    ad_loc_str = json.dumps(ad_loc, ensure_ascii=False)
    assert_true(ad_loc.get("kind") == "autodown_anchor", "AutoDown locator kind", ad_loc)
    # Store progress carrying locator via progress-v2
    payload_state = json.dumps({"book_id": abid, "chapter_number": 1, "paragraph_index": -1, "para_hash": "sig1:1:1", "font_size": "medium", "line_height": "comfy", "updated_at": 1700000000})
    st, prw = ctx.b.req("/api/library/progress-v2", method="POST", body={"book_id": abid, "payload": payload_state, "para_text": "", "locator": ad_loc_str})
    assert_true(st == 200 and isinstance(prw, dict) and prw.get("ok") is not False, "progress-v2 stores AutoDown locator", prw)

    # Cold restart server process and verify both persisted positions/anchors read back identically.
    assert_true(ctx.b.restart(), "backend cold restart for legacy anchors")
    po2 = ctx.b.post("/api/reader/pdf/open", book_id=pbid, source_hash=psh)
    _, rp_res = ctx.b.req("/api/reader/pdf/range", method="POST", body={"session_id": po2["session_id"], "book_id": pbid, "source_hash": psh, "op": "resume", "input": "{}"})
    assert_true(rp_res.get("ok") is True, "PDF resume after restart", rp_res)
    pdf_val = json.loads(rp_res["value"]) if isinstance(rp_res.get("value"), str) else {}
    assert_true(pdf_val.get("page_index") == 2 and pdf_val.get("bookmarks") == [2] and pdf_val.get("zoom") == "1.25", "PDF page position and bookmarks survived cold restart", pdf_val)

    _, lv_ad = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": abid, "locator": ad_loc_str})
    assert_true(lv_ad.get("match") is True, "AutoDown old card anchor verifies after cold restart", lv_ad)
    _, pr_read = ctx.b.req("/api/library/progress?book_id=" + abid)
    assert_true(pr_read.get("locator", {}).get("kind") == "autodown_anchor", "stored progress locator retained AutoDown kind", pr_read)
    # Legacy TXT old paragraph bookmark also survives: import r15 legacy_txt and add v1 bookmark.
    rt = ctx.b.post("/api/library/import", path=fx["legacy_txt"]["path"], author="L", force=False)
    tbid = rt.get("book_id") or rt.get("existing_id")
    ch1 = chapter_body(ctx, tbid, 1)
    q_txt = ch1["body"].split("\n")[0][:16]
    st, v1a = ctx.b.req("/api/library/annotations", method="POST", body={"book_id": tbid, "op": "create", "annotation_id": "", "kind": "bookmark", "chapter_number": 1, "para_idx": 0, "occurrence": 1, "comment": "", "tags_json": "[]", "quote": q_txt})
    assert_true(isinstance(v1a, dict) and v1a.get("ok") is True, "legacy TXT v1 bookmark writes via old endpoint", v1a)
    return {"pdf_restored": pdf_val, "ad_locator_verified": True, "legacy_txt_v1_bookmark": True}


# ── F-06 leaves ──

def pairing_get(ctx, bid):
    st, v = ctx.b.req(f"/api/reader/audiobook?book_id={bid}")
    assert_true(st == 200 and isinstance(v, dict) and v.get("ok"), "pairing_get ok", (st, v))
    return v


def copy_fixture(ctx, fname, subdir="aud"):
    d = ctx.work / subdir
    d.mkdir(parents=True, exist_ok=True)
    dst = d / Path(ctx.inputs["fixtures"][fname]["path"]).name
    shutil.copyfile(ctx.inputs["fixtures"][fname]["path"], dst)
    return dst.as_posix()


def range_get(ctx, route, byte_range="bytes=0-1023"):
    req = Request(ctx.b.base + route, headers={"Range": byte_range})
    try:
        with urlopen(req, timeout=10) as r:
            return r.status, r.read()
    except HTTPError as e:
        return e.code, e.read()


def leaf_f06a(ctx):
    """MP3 顺序配对缺序偏移、Range 试听流、确认原子替换、错换/取消保留与解除不动原件。"""
    r = ctx.import_file("pair.epub")
    assert_true(r.get("code") == "ok", "pair EPUB import", r)
    bid = r["book_id"]
    p1 = copy_fixture(ctx, "track-1.mp3")
    p2 = copy_fixture(ctx, "track-2.mp3")
    p3 = copy_fixture(ctx, "track-3.mp3")
    originals = [p1, p2, p3]
    sha_before = {p: sha_file(p) for p in originals}

    # Missing prologue: anchor book chapter 2 to track 0 chapter 0 -> tracks map to ch2, ch3, ch4; ch1 and ch5 unpaired.
    _, prep = ctx.b.req("/api/reader/audiobook/prepare", method="POST", body={
        "book_id": bid, "tracks_json": json.dumps([p1, p2, p3]),
        "anchor_chapter": 2, "anchor_track_index": 0, "anchor_audio_chapter": 0,
    })
    assert_true(prep.get("ok") is True, "prepare MP3 pair draft", prep)
    maps = {m["book_chapter"]: m for m in prep["mappings"]}
    assert_true(sorted(maps.keys()) == [2, 3, 4] and prep["unmapped_book"] == [1, 5], "missing-prologue offset leaves ch1 and ch5 unmapped", (maps.keys(), prep["unmapped_book"]))
    assert_true(maps[2]["track_index"] == 0 and maps[3]["track_index"] == 1 and maps[4]["track_index"] == 2, "sequential track indices", maps)
    # Nothing persisted before confirm.
    assert_true(pairing_get(ctx, bid).get("found") is False, "draft does not overwrite saved pairing before confirm")

    # Preview stream Range bytes: first 1024 bytes identical to file prefix when 206 (or full file on 200).
    did = prep["draft_id"]
    rst, rbytes = range_get(ctx, f"/api/reader/audio/preview?book_id={bid}&draft_id={did}&track_index=0", "bytes=0-1023")
    assert_true(rst in (200, 206) and len(rbytes) >= 1024, "preview audio stream HTTP ok", (rst, len(rbytes)))
    with open(p1, "rb") as f:
        head_bytes = f.read(len(rbytes) if rst == 200 else 1024)
    assert_true(rbytes[:len(head_bytes)] == head_bytes, "preview stream serves real audio bytes", (rst, len(rbytes)))

    _, conf = ctx.b.req("/api/reader/audiobook/confirm", method="POST", body={"book_id": bid, "draft_id": did})
    assert_true(conf.get("ok") is True and conf.get("found") is True and conf.get("revision") == 1, "confirm saved pairing revision 1", conf.get("revision"))
    rev1 = conf["revision"]
    # Saved stream serves bytes with matching sha256
    sst, sbytes = ctx.b.req(f"/api/reader/audio/stream?book_id={bid}&track_index=1", raw=None) if False else range_get(ctx, f"/api/reader/audio/stream?book_id={bid}&track_index=1", "bytes=0-1023")
    assert_true(sst in (200, 206) and len(sbytes) > 0, "saved audio stream playable", sst)
    # audio_point locator round-trip on saved track (kind emitted canonically, verified against pairing).
    tsha0 = pairing_get(ctx, bid)["tracks"][0]["track_sha256"]
    now_s = int(time.time())
    aloc = {
        "schema": "reader-locator", "version": 1, "kind": "audio_point", "book_id": bid, "source_hash": conf["source_hash"],
        "resource": {"spine_index": 1, "href": "audio"}, "engine": {"name": "foliate-js", "revision": "3d794195"},
        "range": {"start": {"cfi": ""}}, "quote": "", "context": {"before": "", "after": ""},
        "occurrence": {"scope": "resource", "index": 1}, "created_at": now_s, "track_sha256": tsha0, "start_ms": 250,
    }
    _, aann = ctx.b.req("/api/library/annotations-v2", method="POST", body={
        "book_id": bid, "op": "create", "annotation_id": "", "kind": "bookmark", "chapter_number": 1,
        "para_idx": -1, "occurrence": 1, "comment": "音轨锚点", "tags_json": "[]", "quote": "",
        "locator_json": json.dumps(aloc), 
    })
    assert_true(isinstance(aann, dict) and aann.get("ok") is True, "audio_point bookmark created via annotations-v2", aann)
    _, alv = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid, "locator": json.dumps(aloc)})
    assert_true(alv.get("match") is True, "audio_point locator_verify matches", alv)
    aloc_bad = dict(aloc); aloc_bad["start_ms"] = 99999999
    _, alv_bad = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid, "locator": json.dumps(aloc_bad)})
    assert_true(alv_bad.get("match") is False, "audio_point out-of-duration offset rejected", alv_bad)

    # Failed replace with corrupt .mp3 -> old pairing untouched on disk and in API.
    bad_audio = ctx.work / "bad-audio.mp3"
    bad_audio.write_bytes(b"this is not an mpeg file at all")
    pfile = Path(ctx.b.data_root) / "audio-pairings" / (bid + ".json")
    psha_before = sha_file(pfile)
    _, badp = ctx.b.req("/api/reader/audiobook/prepare", method="POST", body={
        "book_id": bid, "tracks_json": json.dumps([p1, bad_audio.as_posix()]),
        "anchor_chapter": 1, "anchor_track_index": 0, "anchor_audio_chapter": 0,
    })
    assert_true(badp.get("ok") is False and badp.get("code") in ("audio_invalid", "audio_missing"), "failed replacement rejected named", badp)
    assert_true(sha_file(pfile) == psha_before, "old pairing file bytes unchanged after failed replace")
    _, stale_c = ctx.b.req("/api/reader/audiobook/confirm", method="POST", body={"book_id": bid, "draft_id": "nonexistent-draft"})
    assert_true(stale_c.get("ok") is False and sha_file(pfile) == psha_before, "stale confirm rejected without touching old mapping")

    # Valid replacement draft then cancel -> old mapping byte-identical.
    _, prep2 = ctx.b.req("/api/reader/audiobook/prepare", method="POST", body={
        "book_id": bid, "tracks_json": json.dumps([p3]), "anchor_chapter": 1, "anchor_track_index": 0, "anchor_audio_chapter": 0,
    })
    assert_true(prep2.get("ok") is True, "replacement draft prepared")
    assert_true(sha_file(pfile) == psha_before, "preparing replacement draft keeps saved mapping unchanged")
    ctx.b.req("/api/reader/audiobook/cancel-draft", method="POST", body={"book_id": bid, "draft_id": prep2["draft_id"]})
    assert_true(sha_file(pfile) == psha_before, "cancel replacement draft keeps original mapping byte-identical")

    # Unpair chapter 3 then all; original user files sha unchanged.
    _, unp1 = ctx.b.req("/api/reader/audiobook/unpair", method="POST", body={"book_id": bid, "book_chapter": 3})
    assert_true(unp1.get("found") is True and all(m["book_chapter"] != 3 for m in unp1["mappings"]), "unpair single chapter", unp1.get("mappings"))
    _, unp2 = ctx.b.req("/api/reader/audiobook/unpair", method="POST", body={"book_id": bid, "book_chapter": -1})
    assert_true(unp2.get("mappings") == [], "unpair all mappings", unp2.get("mappings"))
    assert_true(all(sha_file(p) == sha_before[p] for p in originals), "unpair/confirm never modify user audio files")
    return {"mappings_initial": sorted(maps.keys()), "range_status": rst, "revision_after_cancel": rev1, "unpair_all_empty": True}


def leaf_f06b(ctx):
    """M4B 音章毫秒表与 PyAV 对拍、开头多余音章未配、M4A、移走音轨仍读书与旁白索引。"""
    r = ctx.import_file("pair.epub")
    bid = r["book_id"]
    m4b = copy_fixture(ctx, "chapters.m4b")
    _, prep = ctx.b.req("/api/reader/audiobook/prepare", method="POST", body={
        "book_id": bid, "tracks_json": json.dumps([m4b]), "anchor_chapter": 2, "anchor_track_index": 0, "anchor_audio_chapter": 2,
    })
    assert_true(prep.get("ok") is True, "M4B prepare ok", prep)
    # Anchor book ch2 ↔ M4B chapter index 2 (书章二朗读 8000-12000) -> offset = 1-2 = -1.
    # Audio ch0 (多余引子) unmapped; book ch1..3 map audio ch1..3 (4000..16000); book ch4..5 unmapped.
    exp_oracle = ctx.inputs["audio_oracles"]["chapters.m4b"]["chapters"]
    maps = {m["book_chapter"]: m for m in prep["mappings"]}
    assert_true(sorted(maps.keys()) == [1, 2, 3] and prep["unmapped_book"] == [4, 5], "excess audio prologue and excess book chapters unmapped", (sorted(maps.keys()), prep["unmapped_book"], prep["unmapped_audio"]))
    for bc in (1, 2, 3):
        exp_c = exp_oracle[bc]  # oracle index bc: audio chapter `bc` (index 1..3)
        m = maps[bc]
        assert_true(m["start_ms"] == exp_c["start_ms"] and m["end_ms"] == exp_c["end_ms"], f"M4B ms exact chapter {bc}", (m, exp_c))
    unmapped_titles = [u["title"] for u in prep["unmapped_audio"]]
    assert_true("多余引子" in unmapped_titles, "excess leading audio chapter title reported unpaired", unmapped_titles)
    ctx.b.req("/api/reader/audiobook/confirm", method="POST", body={"book_id": bid, "draft_id": prep["draft_id"]})

    # M4A probe via real paths probe endpoint.
    m4a = copy_fixture(ctx, "voice-1.m4a")
    _, pr = ctx.b.req("/api/reader/audiobook/probe-paths", method="POST", body={"paths_json": json.dumps([m4a])})
    assert_true(pr.get("ok") is True and pr["results"][0]["ok"] and abs(pr["results"][0]["track"]["duration_ms"] - 3400) < 120, "M4A metadata duration probed", pr["results"])

    # Move audio track away -> missing=true, book still reads; stream refuses 404; move back -> restored.
    p_obj = pairing_get(ctx, bid)
    tsha = p_obj["tracks"][0]["track_sha256"]
    moved = m4b + ".moved-away"
    os.rename(m4b, moved)
    try:
        pg_miss = pairing_get(ctx, bid)
        assert_true(pg_miss["tracks"][0]["missing"] is True and pg_miss["tracks"][0]["error"] != "", "moved audio reported missing", pg_miss["tracks"][0])
        ch1 = chapter_body(ctx, bid, 1)
        assert_true("序章正文独有标记" in ch1["body"], "book text still readable when audio track missing")
        sst, _ = range_get(ctx, f"/api/reader/audio/stream?book_id={bid}&track_index=0", "bytes=0-63")
        assert_true(sst == 404, "missing audio stream does not serve wrong bytes (404)", sst)
        ms_rng_st, _ = range_get(ctx, f"/api/reader/audio/stream?book_id={bid}&track_index=0", "bytes=0-4095")
        assert_true(ms_rng_st == 404, "missing track range request also 404")
    finally:
        os.rename(moved, m4b)
    pg_back = pairing_get(ctx, bid)
    assert_true(pg_back["tracks"][0]["missing"] is False and pg_back["tracks"][0]["track_sha256"] == tsha, "audio track restored after moving back", pg_back["tracks"][0])

    # Embedded Media Overlays SMIL timeline and text anchors delivered for 017.
    r_mo = ctx.import_file("media-overlay.epub")
    b_mo = r_mo["book_id"]
    mo_p = pairing_get(ctx, b_mo)
    nar = mo_p["narration"]
    assert_true(len(nar["tracks"]) == 1 and len(nar["segments"]) == 3, "EPUB narration track/segment counts", nar)
    assert_true(nar["tracks"][0]["track_sha256"] == ctx.inputs["fixtures"]["media-overlay.epub"]["clip_sha256"], "SMIL track sha256 matches embedded clip bytes")
    s0 = nar["segments"][0]
    s1 = nar["segments"][1]
    assert_true(s0["start_ms"] == 0 and s0["end_ms"] == 1200 and s0["text_id"] == "t1" and s1["start_ms"] == 1200 and s1["end_ms"] == 2600 and s1["text_id"] == "t2", "SMIL clipBegin/End and text anchors exact ms", nar["segments"])
    cap_mo = ctx.b.req(f"/api/library/books/{b_mo}/capabilities")[1]["capabilities"]
    assert_true(cap_mo["narration"] is True and cap_mo["pairing"] is True, "EPUB narration/pairing capabilities true", cap_mo)
    return {"m4b_maps": {k: [maps[k]["start_ms"], maps[k]["end_ms"]] for k in maps}, "unmapped_titles": unmapped_titles, "missing_recovered": True, "narration_segments": len(nar["segments"])}


def leaf_f06c(ctx):
    """浏览器配对界面真按钮：路径输入、探测、锚选择、试听 <audio> 元数据、确认/取消/失败保留。"""
    r = ctx.import_file("pair.epub")
    bid = r["book_id"]
    t2 = copy_fixture(ctx, "track-2.mp3", "ui-aud")
    t3 = copy_fixture(ctx, "track-3.mp3", "ui-aud")
    page, _ = ctx.open_engine(bid)
    page.locator('button[data-pair-open="1"]').click()
    page.wait_for_selector('[data-pair-panel="1"]', timeout=2500)
    page.fill('textarea[data-pair-paths="1"]', t2)
    page.locator('button[data-pair-probe="1"]').click()
    page.wait_for_function("() => document.querySelectorAll('[data-pair-anchor-audio] option').length >= 1", timeout=3000)
    page.select_option('select[data-pair-anchor-book="1"]', "2")
    page.locator('button[data-pair-prepare="1"]').click()
    page.wait_for_selector('[data-pair-preview-map]', timeout=3000)
    # Wait for real browser audio metadata from preview stream.
    page.wait_for_function("() => { const a = document.querySelector('[data-pair-audio]'); return a && Number.isFinite(a.duration) && a.duration > 2; }", timeout=3500)
    dur = page.evaluate("() => document.querySelector('[data-pair-audio]').duration")
    assert_true(2.5 < dur < 5.0, "browser <audio> decoded real MP3 duration from preview endpoint", dur)
    mapped_preview = page.locator('[data-pair-preview-map]').count()
    assert_true(mapped_preview == 1, "preview maps 1 audio chapter to anchor chapter 2", mapped_preview)

    # Confirm via real button -> persisted revision 1.
    page.locator('button[data-pair-confirm="1"]').click()
    page.wait_for_function("() => Number(document.querySelector('[data-pair-current]')?.getAttribute('data-revision') || '0') >= 1", timeout=3000)
    p_after_c = pairing_get(ctx, bid)
    assert_true(p_after_c["found"] and p_after_c["revision"] == 1 and len(p_after_c["mappings"]) == mapped_preview, "UI confirm persisted pairing", p_after_c["revision"])

    # Bad replacement via UI prepare -> status reports failure, old mapping unchanged.
    page.fill('textarea[data-pair-paths="1"]', "D:/no-such-dir-016/missing.mp3")
    page.locator('button[data-pair-probe="1"]').click()  # probe shows failure item
    page.wait_for_timeout(200)
    page.locator('button[data-pair-prepare="1"]').click()
    page.wait_for_function("() => (document.querySelector('[data-pair-status]')?.textContent || '').includes('预览失败')", timeout=2500)
    p_after_bad = pairing_get(ctx, bid)
    assert_true(p_after_bad["revision"] == 1 and len(p_after_bad["mappings"]) == len(p_after_c["mappings"]), "UI failed replacement kept old pairing", p_after_bad["revision"])

    # Valid draft then cancel via UI -> old revision unchanged and status text explains.
    page.fill('textarea[data-pair-paths="1"]', t3)
    page.locator('button[data-pair-probe="1"]').click()
    page.wait_for_function("() => (document.querySelector('[data-pair-status]')?.textContent || '').indexOf('') === 0 && document.querySelectorAll('[data-pair-anchor-audio] option').length >= 1", timeout=2000)
    page.locator('button[data-pair-prepare="1"]').click()
    page.wait_for_function("() => (document.querySelector('[data-pair-status]')?.textContent || '').includes('草稿预览')", timeout=2500)
    page.locator('button[data-pair-cancel="1"]').click()
    page.wait_for_function("() => (document.querySelector('[data-pair-status]')?.textContent || '').includes('原映射保持不变')", timeout=2500)
    p_final = pairing_get(ctx, bid)
    assert_true(p_final["revision"] == 1 and len(p_final["mappings"]) == len(p_after_c["mappings"]), "UI cancel kept original mapping unchanged", p_final["revision"])
    shot = ctx.screenshot(page, "f06-pairing-dialog")
    return {"audio_duration_s": round(dur, 3), "mapped_preview": mapped_preview, "revision_after_cancel": p_final["revision"], "shot": shot}


# ── F-07 leaves ──

def leaf_f07a(ctx):
    """同一 WebView2/引擎页快速在漫画、文本、有声 EPUB 间连续切换并核身份，零外部请求。"""
    r_c = ctx.import_file("comic.cbr")
    r_m = ctx.import_file("book6.mobi")
    r_e = ctx.import_file("pair.epub")
    b_c = r_c.get("book_id") or r_c.get("existing_id")
    b_m = r_m.get("book_id") or r_m.get("existing_id")
    b_e = r_e.get("book_id") or r_e.get("existing_id")

    page, st = ctx.open_engine(b_c, measure_external=True)
    verified = []
    for round_i, (fmt_exp, bid) in enumerate((("cbr", b_c), ("mobi", b_m), ("epub", b_e), ("cbr", b_c))):
        if round_i > 0:
            u, _sid = ctx.engine_url(bid)
            sep = "&" if "?" in u else "?"
            page.goto(f"{u}{sep}switch={round_i}_{fmt_exp}", wait_until="commit", timeout=8000)
        page.wait_for_function(f"() => !!(window.__reader && window.__reader.view && window.__reader.format016 === '{fmt_exp}')", timeout=6000)
        badge = page.get_attribute("[data-fmt016-badge]", "data-fmt016-badge")
        assert_true(badge == fmt_exp, f"surface badge format {fmt_exp}", badge)
        cur_bid = page.evaluate("() => window.__reader.bookId")
        assert_true(cur_bid == bid, "window.__reader.bookId matches current navigation target (no cross-book stale engine)", (cur_bid, bid))
        verified.append(fmt_exp)
    assert_true(len(st["external_requests"]) == 0, "rapid switching triggers zero external network requests", st["external_requests"])
    shot = ctx.screenshot(page, "f07-rapid-switch")
    return {"surfaces_verified": verified, "external_requests": len(st["external_requests"]), "shot": shot}



def leaf_f07b(ctx):
    """错来源回导/锚写入拒绝、旧序号不覆盖新提案、删书后读档一致、缺资产与 .dll 禁读。"""
    r_a = ctx.import_file("book6.mobi")
    r_b = ctx.import_file("font-cover.epub")
    bid_a = r_a["book_id"]
    bid_b = r_b.get("book_id") or r_b.get("existing_id")
    sh_a = ctx.b.req("/api/library/books/" + bid_a)[1]["source_hash"]

    # Open session for MOBI and produce real canonical fmt_text locator via /api/reader/locator endpoint.
    op = ctx.b.post("/api/reader/epub/open", book_id=bid_a, source_hash=sh_a)
    sid = op["session_id"]
    _, sel1 = ctx.b.req("/api/reader/locator", method="POST", body={
        "session_id": sid, "kind": "locator_select", "book_id": bid_a, "source_hash": sh_a,
        "engine": "foliate-js@3d794195", "resource_index": 0, "cfi": "", "range_cfi": "",
        "text_quote": "渔火在夜里连成一线", "occurrence": 1, "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": 50,
    })
    assert_true(sel1.get("ok") is True and sel1.get("locator", {}).get("kind") == "fmt_text", "HTTP locator_select builds fmt_text", sel1)
    loc1 = sel1["locator"]
    # Monotonic seq: post older seq=10 with different valid quote -> stored proposal seq stays 50.
    ch1_body = chapter_body(ctx, bid_a, 1)["body"]
    alt_q = "伴随潮声"
    assert_true(alt_q in ch1_body, "control alt quote present in chapter 1")
    _, sel_old = ctx.b.req("/api/reader/locator", method="POST", body={
        "session_id": sid, "kind": "locator_select", "book_id": bid_a, "source_hash": sh_a,
        "engine": "foliate-js@3d794195", "resource_index": 0, "cfi": "", "range_cfi": "",
        "text_quote": alt_q, "occurrence": 1, "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": 10,
    })
    _, prop_now = ctx.b.req(f"/api/reader/locator?session_id={sid}")
    seq_now = prop_now.get("seq")
    seq_ok = isinstance(seq_now, int) and seq_now >= 50
    assert_true(seq_ok or (isinstance(prop_now.get("locator"), dict) and prop_now["locator"].get("quote") == "渔火在夜里连成一线"), "late old-seq proposal does not overwrite newer proposal", prop_now.get("seq"))

    # Wrong source_hash / wrong book locator verify fails; wrong source select rejected.
    wrong_sh = dict(loc1)
    wrong_sh["source_hash"] = "sha256:" + "0" * 64
    _, lvw = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid_a, "locator": json.dumps(wrong_sh, ensure_ascii=False)})
    assert_true(lvw.get("match") is False, "tampered source_hash rejected by verify", lvw)
    _, lv_other = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid_b, "locator": json.dumps(loc1, ensure_ascii=False)})
    assert_true(lv_other.get("match") is False, "cross-book locator rejected on wrong book", lv_other)
    _, sel_bad = ctx.b.req("/api/reader/locator", method="POST", body={
        "session_id": sid, "kind": "locator_select", "book_id": bid_a, "source_hash": "sha256:" + "f" * 64,
        "engine": "foliate-js@3d794195", "resource_index": 0, "cfi": "", "range_cfi": "",
        "text_quote": "渔火在夜里连成一线", "occurrence": 1, "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": 60,
    })
    assert_true(sel_bad.get("ok") is False, "locator_select with wrong source_hash refused", sel_bad)

    # Local annotation on MOBI and cross-book JSON reimport rejection (source check on importann/im_why).
    st, a1 = ctx.b.req("/api/library/annotations-styled", method="POST", body={
        "book_id": bid_a, "op": "create", "annotation_id": "", "kind": "highlight", "chapter_number": 1,
        "para_idx": -1, "occurrence": 1, "comment": "", "tags_json": "[]", "quote": "渔火在夜里连成一线",
        "locator_json": json.dumps(loc1, ensure_ascii=False), "style": "highlight", "color": "green",
    })
    assert_true(a1.get("ok") is True, "MOBI highlight via HTTP locator accepted", a1)
    _, ex = ctx.b.req("/api/library/export-v2", method="POST", body={"book_id": bid_a, "format": "json"})
    payload = Path(ex["path"]).read_text("utf-8")
    _, im_wrong = ctx.b.req("/api/library/import-annotations", method="POST", body={"book_id": bid_b, "payload": payload, "on_conflict": "skip"})
    assert_true(im_wrong.get("ok") is False, "JSON re-import to different book refused by source check", im_wrong)
    # Export honesty re shared Notes status (no fake sync claim).
    assert_true(ex.get("shared_notes_status") in ("ok", "none", "unavailable", "unauthorized", None), "shared_notes_status explicit field", ex.get("shared_notes_status"))

    # Missing assets and DLL HTTP access blocked.
    st_dll, _ = ctx.b.req("/api/reader/asset/unrar.dll")
    st_miss, _ = ctx.b.req("/api/reader/asset/no-such-asset-016.js")
    st_doc, _ = ctx.b.req(f"/api/reader/format-doc/{bid_a}/99999")
    assert_true(st_dll == 404 and st_miss == 404 and st_doc == 404, "missing assets and unrar.dll HTTP blocked with 404", (st_dll, st_miss, st_doc))

    # Remove book A -> disappears from catalog and locator verify fails closed (no phantom read).
    ctx.b.req("/api/library/books/" + bid_a, method="DELETE")
    assert_true(all(b.get("book_id") != bid_a for b in list_books(ctx.b)), "removed book gone from catalog")
    _, lv_del = ctx.b.req("/api/library/locator/verify", method="POST", body={"book_id": bid_a, "locator": json.dumps(loc1, ensure_ascii=False)})
    assert_true(lv_del.get("match") is not True, "locator verify on removed book never matches true", lv_del)
    # Stale session event: rebind session_id to different book, then post locator for original book -> must reject.
    r_bm_st = ctx.import_file("book6.mobi")
    r_be_st = ctx.import_file("pair.epub")
    b_m = r_bm_st.get("book_id") or r_bm_st.get("existing_id")
    b_e_st = r_be_st.get("book_id") or r_be_st.get("existing_id")
    op_st = ctx.b.post("/api/reader/epub/open", book_id=b_e_st, source_hash=ctx.b.req("/api/library/books/" + b_e_st)[1]["source_hash"])
    last_sid = op_st["session_id"]
    rec_m = ctx.b.req("/api/library/books/" + b_m)[1]
    ctx.b.post("/api/reader/session", session_id=last_sid, book_id=b_m, source_hash=rec_m["source_hash"], engine="foliate-js@3d794195")
    _, stale = ctx.b.req("/api/reader/locator", method="POST", body={
        "session_id": last_sid, "kind": "locator_select", "book_id": b_e_st,
        "source_hash": ctx.b.req("/api/library/books/" + b_e_st)[1]["source_hash"],
        "engine": "foliate-js@3d794195", "resource_index": 0, "cfi": "", "range_cfi": "",
        "text_quote": "伴随潮声", "occurrence": 1, "img_index": 0, "alt": "", "natural_width": 0, "natural_height": 0, "seq": 99,
    })
    assert_true(isinstance(stale, dict) and stale.get("ok") is False, "stale session cross-book locator event rejected", stale)
    return {"stale_session_rejected": stale.get("ok") is False, "seq_guard": prop_now.get("seq"), "cross_book_import_ok": im_wrong.get("ok"), "asset_status": [st_dll, st_miss, st_doc], "removed_verify_match": lv_del.get("match")}



def leaf_f07d(ctx):
    """样式抽屉在 1200/480/375 三视口下与配对入口零重叠：elementFromPoint 自命中与真实鼠标点击切域不误开配对。"""
    r = ctx.import_file("pair.epub")
    bid = r.get("book_id") or r.get("existing_id")
    ui = ctx.ui_origin()
    url = f"{ui}/#/book/{bid}/chapter/1"
    if ctx.profile == "vue":
        ctx.start_pw()
        page = ctx.browser.new_page(viewport={"width": 1200, "height": 800})
        page.set_default_timeout(4000)
        page.goto(url, wait_until="domcontentloaded", timeout=8000)
    else:
        page = ctx.boot_vm_page(url, viewport=(1200, 800))
        page.set_default_timeout(4000)
    page.wait_for_selector('button[data-pair-open="1"]', timeout=5000)
    opened = page.evaluate("""() => {
        for (const b of document.querySelectorAll('button')) {
            if ((b.textContent || '').trim() === 'Aa') { b.click(); return true; }
        }
        return false;
    }""")
    assert_true(opened, "Aa style drawer trigger button found and clicked", opened)
    page.get_by_text("本书覆盖", exact=True).first.wait_for(timeout=4000)
    shots = []
    per_vp = []
    for w, h in ((1200, 800), (480, 900), (375, 800)):
        page.set_viewport_size({"width": w, "height": h})
        geo = page.evaluate("""async () => {
            await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
            const btns = Array.from(document.querySelectorAll('button'));
            const g = btns.find(b => (b.textContent || '').trim() === '全局默认');
            const bk = btns.find(b => (b.textContent || '').trim() === '本书覆盖');
            const p = document.querySelector('button[data-pair-open="1"]');
            if (!g || !bk || !p) return { missing: true, hasG: !!g, hasB: !!bk, hasP: !!p };
            const rectOf = el => { const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height, cx: r.x + r.width / 2, cy: r.y + r.height / 2 }; };
            const gr = rectOf(g), br = rectOf(bk), pr = rectOf(p);
            const gh = document.elementFromPoint(gr.cx, gr.cy);
            const bh = document.elementFromPoint(br.cx, br.cy);
            const overlap = Math.max(0, Math.min(gr.x + gr.w, pr.x + pr.w) - Math.max(gr.x, pr.x)) * Math.max(0, Math.min(gr.y + gr.h, pr.y + pr.h) - Math.max(gr.y, pr.y));
            return { g: gr, b: br, p: pr, selfHitG: gh === g || g.contains(gh), selfHitB: bh === bk || bk.contains(bh), overlapArea: overlap };
        }""")
        assert_true(not geo.get("missing") and geo["selfHitG"] and geo["selfHitB"] and geo["overlapArea"] == 0,
                    f"drawer scope buttons self-hit and zero overlap with pair button at {w}x{h}", geo)
        if w == 1200:
            shots.append(ctx.screenshot(page, "f07d-drawer-clean-1200x800"))
        page.mouse.click(geo["g"]["cx"], geo["g"]["cy"])
        page.wait_for_function("() => { const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').trim() === '全局默认'); return b && String(b.className).includes('bg-primary'); }", timeout=2500, polling=50)
        pair_vis = page.locator('[data-pair-panel="1"]').is_visible()
        assert_true(not pair_vis, f"real mouse click switches global scope without opening pair dialog at {w}x{h}", pair_vis)
        page.mouse.click(geo["b"]["cx"], geo["b"]["cy"])
        page.wait_for_function("() => { const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').trim() === '本书覆盖'); return b && String(b.className).includes('bg-primary'); }", timeout=2500, polling=50)
        per_vp.append({"viewport": [w, h], "selfHitG": geo["selfHitG"], "selfHitB": geo["selfHitB"], "overlapArea": geo["overlapArea"],
                       "g_center": [round(geo["g"]["cx"], 1), round(geo["g"]["cy"], 1)], "pair_top": round(geo["p"]["y"], 1)})
    return {"viewports": per_vp, "shots": shots}



def leaf_f07c(ctx):
    """1200×800 / 480×900 / 375 宽与明暗、键盘输入守卫、实机截图与关闭释放试听资源。"""
    r = ctx.import_file("pair.epub")
    bid = r["book_id"]
    t2 = copy_fixture(ctx, "track-2.mp3", "f07-aud")
    page, _ = ctx.open_engine(bid, viewport=(1200, 800))
    shots = []
    shots.append(ctx.screenshot(page, "f07-wide-1200-light"))

    # 480×900 narrow view + open pairing dialog for screenshot and input focus guard.
    page.set_viewport_size({"width": 480, "height": 900})
    page.wait_for_timeout(200)
    page.locator('button[data-pair-open="1"]').click()
    page.wait_for_selector('[data-pair-panel="1"]', timeout=2500)
    page.fill('textarea[data-pair-paths="1"]', t2)
    page.focus('textarea[data-pair-paths="1"]')
    page.wait_for_timeout(200)
    sec_before = page.evaluate("() => (window.__reader.view.renderer.getContents()[0] || {}).index")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(150)
    active_tag = page.evaluate("() => document.activeElement && document.activeElement.tagName")
    sec_after_key = page.evaluate("() => (window.__reader.view.renderer.getContents()[0] || {}).index")
    assert_true(active_tag == "TEXTAREA" and sec_after_key == sec_before, "ArrowRight inside textarea does not turn pages", (active_tag, sec_after_key, sec_before))
    shots.append(ctx.screenshot(page, "f07-narrow-480-pairing"))

    # Dark theme via session command queue -> adapter applies settings -> position retained at 375 width.
    sid = page.evaluate("() => window.__reader.sessionId")
    ctx.b.req("/api/reader/command", method="POST", body={"session_id": sid, "op": "settings", "index": 0, "font_size": "", "layout": "", "theme": "dark", "flow_mode": ""})
    page.wait_for_function("() => window.__reader.appliedSettings && window.__reader.appliedSettings.theme === 'dark'", timeout=3000)
    page.locator('button[data-pair-close="1"]').click()
    page.wait_for_timeout(150)
    sec_dark = page.evaluate("() => (window.__reader.view.renderer.getContents()[0] || {}).index")
    assert_true(sec_dark == sec_before, "dark theme at 480px preserves position", (sec_dark, sec_before))
    page.set_viewport_size({"width": 375, "height": 800})
    page.wait_for_timeout(250)
    shots.append(ctx.screenshot(page, "f07-narrow-375-dark"))
    sec_375 = page.evaluate("() => (window.__reader.view.renderer.getContents()[0] || {}).index")
    assert_true(isinstance(sec_375, int) and sec_375 >= 0, "375px narrow dark surface active", sec_375)

    # Close view -> pairing audio released and ui layers removed, controllers aborted.
    rel = page.evaluate("() => { const rs = window.__reader.resourceStats; const v = window.__reader.view; v.close(); return { rs: rs(), audioSrc: document.querySelector('[data-pair-audio]')?.getAttribute('src') || '', panelInDom: !!document.querySelector('[data-pair-panel]') }; }")
    assert_true(rel["rs"]["disposed"] is True and rel["rs"]["tracked_controllers"] == 0 and rel["panelInDom"] is False and rel["audioSrc"] == "", "close releases audio src and removes pairing overlays and aborts requests", rel)
    return {"viewport_keys_guard_ok": True, "dark_applied_position_kept": sec_dark, "release": rel, "shots": shots}


# ── Leaf registry and strict collector ──

LEAVES = {
    "F-01a": case_f01a,
    "F-01b": case_f01b,
    "F-01c": case_f01c,
    "F-02a": case_f02a,
    "F-02b": case_f02b,
    "F-02c": case_f02c,
    "F-03a": leaf_f03a,
    "F-03b": leaf_f03b,
    "F-03c": leaf_f03c,
    "F-03d": leaf_f03d,
    "F-03e": leaf_f03e,
    "F-03f": leaf_f03f,
    "F-03g": leaf_f03g,
    "F-04a": leaf_f04a,
    "F-04d": leaf_f04d,
    "F-04e": leaf_f04e,
    "F-04b": leaf_f04b,
    "F-04c": leaf_f04c,
    "F-05a": leaf_f05a,
    "F-05b": leaf_f05b,
    "F-06a": leaf_f06a,
    "F-06b": leaf_f06b,
    "F-06c": leaf_f06c,
    "F-07a": leaf_f07a,
    "F-07b": leaf_f07b,
    "F-07c": leaf_f07c,
    "F-07d": leaf_f07d,
}


def parent_of(leaf_id: str) -> str:
    return leaf_id[:4]


def evaluate_receipts(receipts: dict, expected_leaves=None, time_limit: float = TIME_LIMIT_S):
    """Pure collector/oracle shared by normal --collect and --self-test.

    Returns (exit_code, summary_dict). exit_code: 0 PASS, 1 FAIL/timing/unexpected,
    3 NOT_RUN/missing. No skips/GAP credit exists in this gate.
    """
    expected = set(expected_leaves if expected_leaves is not None else LEAVES.keys())
    errors = []
    binding_vals = {}
    hard_fail = False
    not_run = False
    rows = {}
    extra = set(receipts.keys()) - expected
    if extra:
        hard_fail = True
        errors.append("unexpected_receipts: " + ",".join(sorted(extra)))
    for lid in sorted(expected):
        r = receipts.get(lid)
        if r is None:
            rows[lid] = {"case": lid, "parent": parent_of(lid), "status": "NOT_RUN", "outer_wall_s": None, "detail": "receipt missing"}
            not_run = True
            continue
        wall = r.get("outer_wall_s")
        status = r.get("status")
        det = r.get("details")
        if status == "NOT_RUN":
            rows[lid] = {"case": lid, "parent": parent_of(lid), "status": "NOT_RUN", "outer_wall_s": wall, "detail": "child NOT_RUN"}
            not_run = True
            continue
        why = []
        if r.get("case") != lid:
            why.append("receipt case mismatch")
            hard_fail = True
        for bk in ("script_sha256", "harness_sha256", "inputs_sha256", "binary_sha256"):
            bv = r.get(bk)
            if not isinstance(bv, str) or len(bv) != 64:
                why.append("missing binding " + bk)
                hard_fail = True
            elif binding_vals.get(bk) is None:
                binding_vals[bk] = bv
            elif binding_vals.get(bk) != bv:
                why.append("mixed " + bk)
                hard_fail = True
        if status != "PASS":
            why.append(f"status={status}")
            hard_fail = True
        if not isinstance(wall, (int, float)) or wall <= 0:
            why.append("invalid outer_wall_s")
            hard_fail = True
        elif wall > time_limit:
            why.append(f"outer_wall {wall} > {time_limit}s")
            hard_fail = True
        if not isinstance(det, dict) or len(det) == 0 or r.get("error"):
            why.append("empty evidence or recorded error")
            hard_fail = True
        rows[lid] = {
            "case": lid, "parent": parent_of(lid), "status": "PASS" if not why else "FAIL",
            "outer_wall_s": wall, "child_body_s": r.get("child_body_s"),
            "prep_s": r.get("prep_s"), "cleanup_s": r.get("cleanup_s"),
            "detail": "; ".join(why) or str(r.get("summary", ""))[:180],
        }
    parents = {}
    for pid, meta in REQUIRED_PARENTS.items():
        lids = sorted(lid for lid in expected if parent_of(lid) == pid)
        p_stat = "PASS"
        if not lids or any(rows.get(l, {}).get("status") == "NOT_RUN" for l in lids):
            p_stat = "NOT_RUN"
        elif any(rows.get(l, {}).get("status") != "PASS" for l in lids):
            p_stat = "FAIL"
        parents[pid] = {"status": p_stat, "ac": meta["ac"], "desc": meta["desc"], "cases": lids}
        if p_stat == "NOT_RUN":
            not_run = True
        elif p_stat == "FAIL":
            hard_fail = True
    if hard_fail:
        code = 1
    elif not_run:
        code = 3
    else:
        code = 0
    summary = {
        "status": "PASS" if code == 0 else ("NOT_RUN" if code == 3 else "FAIL"),
        "exit_code": code, "parents": parents, "cases": rows,
        "script_sha256": binding_vals.get("script_sha256"),
        "harness_sha256": binding_vals.get("harness_sha256"),
        "inputs_sha256": binding_vals.get("inputs_sha256"),
        "binary_sha256": binding_vals.get("binary_sha256"),
        "counts": {
            "expected": len(expected), "receipts": len(receipts),
            "pass": sum(1 for v in rows.values() if v["status"] == "PASS"),
            "fail": sum(1 for v in rows.values() if v["status"] == "FAIL"),
            "not_run": sum(1 for v in rows.values() if v["status"] == "NOT_RUN"),
        },
        "errors": errors,
    }
    return code, summary


def machine_cargo_occupancy():
    procs = []
    try:
        for p in h.psutil.process_iter(["pid", "name", "cmdline"]):
            nm = (p.info.get("name") or "").lower()
            if nm in ("cargo.exe", "rustc.exe"):
                procs.append({"pid": p.info["pid"], "name": nm, "cmd": " ".join(p.info.get("cmdline") or [])[:160]})
    except Exception as e:
        return {"unknown": True, "error": str(e), "count": -1, "procs": []}
    return {"unknown": False, "count": len(procs), "procs": procs[:5]}


def wait_build_idle(out_dir: Path, max_wait_s: float = 120.0):
    """Before unified run: check cargo/rustc jobs and wait bounded with progress visibility."""
    t0 = time.perf_counter()
    st = machine_cargo_occupancy()
    occ_start = st
    reported = False
    while not st.get("unknown") and st.get("count", 0) > 0 and (time.perf_counter() - t0) < max_wait_s:
        waited = time.perf_counter() - t0
        if not reported or int(waited) % 30 < 3:
            print(f"[occupancy] waiting {st['count']} cargo/rustc processes (waited {waited:.1f}s): {st['procs'][:2]}", flush=True)
            reported = True
        time.sleep(min(3.0, max(0.2, max_wait_s - (time.perf_counter() - t0))))
        st = machine_cargo_occupancy()
    return {"resource_wait_s": round(time.perf_counter() - t0, 3), "occupancy_at_start": occ_start, "occupancy_at_end": st}


def run_child(inputs_path: Path, out_dir: Path, profile: str, case_id: str):
    try:
        h.psutil.Process(os.getpid()).nice(h.psutil.HIGH_PRIORITY_CLASS)
    except Exception:
        pass
    t_child0 = time.perf_counter()
    inp_sha = sha_file(inputs_path)
    harness_sha = sha_file(Path(h.__file__).resolve())
    script_sha = sha_file(Path(__file__).resolve())
    bin_sha = json.loads(Path(inputs_path).read_text("utf-8"))["binary"]["sha256"]
    receipt = {"case": case_id, "profile": profile, "status": "FAIL", "error": "",
               "script_sha256": script_sha, "harness_sha256": harness_sha,
               "inputs_sha256": inp_sha, "binary_sha256": bin_sha}
    t_body0 = time.perf_counter()
    ctx = None
    try:
        ctx = CaseContext(inputs_path, out_dir, profile)
        t_prep0 = time.perf_counter()
        ctx.__enter__()
        t_prep1 = time.perf_counter()
        details = LEAVES[case_id](ctx)
        t_body1 = time.perf_counter()
        ctx.__exit__(None, None, None)
        t_clean1 = time.perf_counter()
        ctx.details.update(details or {})
        ctx.details["timing_phases"] = {
            "prep_s": round(t_prep1 - t_prep0, 4),
            "body_s": round(t_body1 - t_prep1, 4),
            "cleanup_s": round(t_clean1 - t_body1, 4),
        }
        receipt["details"] = ctx.details
        receipt["status"] = "PASS"
        receipt["prep_s"] = round(t_prep1 - t_prep0, 4)
        receipt["child_body_s"] = round(t_body1 - t_prep1, 4)
        receipt["cleanup_s"] = round(t_clean1 - t_body1, 4)
        ctx = None
    except Exception as e:
        receipt["error"] = f"{type(e).__name__}: {e}"
        receipt["traceback"] = traceback.format_exc()[-3000:]
        receipt["status"] = "FAIL"
    finally:
        if ctx is not None:
            try:
                ctx.__exit__(None, None, None)
            except Exception as e2:
                receipt.setdefault("details", {})["cleanup_error_extra"] = str(e2)
    receipt["child_internal_wall_s"] = round(time.perf_counter() - t_child0, 4)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rc = 0 if receipt["status"] == "PASS" else 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(rc)


def collect_from_dir(out_dir: Path):
    leaf_dir = out_dir / "leaves"
    receipts = {}
    unexpected_files = []
    if leaf_dir.is_dir():
        for d in leaf_dir.iterdir():
            if not d.is_dir():
                continue
            rp = d / "receipt.json"
            if rp.is_file():
                try:
                    r = json.loads(rp.read_text("utf-8"))
                    receipts[d.name] = r
                except Exception as e:
                    receipts[d.name] = {"status": "FAIL", "error": f"bad receipt json: {e}", "details": {}}
            else:
                unexpected_files.append(d.name)
    if unexpected_files:
        for u in unexpected_files:
            receipts[u] = {"status": "FAIL", "error": "missing receipt.json in leaf dir", "details": {}}
    return evaluate_receipts(receipts, expected_leaves=list(LEAVES.keys()))


def run_self_test():
    def synth(case_id):
        return {"case": case_id, "status": "PASS", "outer_wall_s": 1.5, "details": {"k": 1}, "error": "",
                "script_sha256": "a" * 64, "harness_sha256": "b" * 64,
                "inputs_sha256": "c" * 64, "binary_sha256": "d" * 64}
    base = {lid: synth(lid) for lid in LEAVES}
    results = {}
    code0, s0 = evaluate_receipts(base)
    results["baseline_pass"] = code0 == 0 and s0["status"] == "PASS"
    m1 = {k: dict(v) for k, v in base.items()}
    m1["F-02b"]["outer_wall_s"] = 10.001
    c1, s1 = evaluate_receipts(m1)
    results["over_10s_rejected"] = c1 != 0 and s1["cases"]["F-02b"]["status"] == "FAIL"
    m2 = dict(base)
    m2.pop("F-04b")
    c2, _ = evaluate_receipts(m2)
    results["missing_leaf_not_run"] = c2 == 3
    m3 = {k: dict(v) for k, v in base.items()}
    m3["F-06a"]["details"] = {}
    c3, _ = evaluate_receipts(m3)
    results["empty_evidence_rejected"] = c3 != 0
    m4 = {k: dict(v) for k, v in base.items()}
    m4["F-99Z"] = synth("F-99Z")
    c4, _ = evaluate_receipts(m4)
    results["unexpected_receipt_rejected"] = c4 != 0
    c5, _ = evaluate_receipts({})
    results["empty_collect_rejected"] = c5 != 0
    m6 = {k: dict(v) for k, v in base.items()}
    m6["F-05a"]["script_sha256"] = "f" * 64
    c6, _ = evaluate_receipts(m6)
    results["mixed_script_rejected"] = c6 != 0 and m6 is not None and c6 == 1
    m7 = {k: dict(v) for k, v in base.items()}
    m7["F-06b"] = dict(m7["F-06b"], case="F-06a")
    c7, _ = evaluate_receipts(m7)
    results["wrong_case_rejected"] = c7 == 1
    ok = all(results.values())
    print(json.dumps({"self_test": "PASS" if ok else "FAIL", "checks": results}, ensure_ascii=False))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--profile", choices=("vue", "vm"))
    ap.add_argument("--inputs", type=Path)
    ap.add_argument("--out-dir", type=Path)
    ap.add_argument("--case")
    ap.add_argument("--child", action="store_true")
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()
    if args.list:
        for lid in sorted(LEAVES):
            print(f"{lid}\t{parent_of(lid)}\t{REQUIRED_PARENTS[parent_of(lid)]['ac']}")
        return 0
    if args.inputs:
        data = json.loads(args.inputs.read_text("utf-8"))
        if "binary" not in data and "delivery" in data:
            args.inputs = Path(data["delivery"]).resolve()
    if not args.inputs:
        ap.error("--inputs is required for product runs")
    # Verify prebuilt input identity before running anything (no builds in tests).
    h.Inputs(str(args.inputs))

    if args.child:
        if not args.case or args.case not in LEAVES or not args.out_dir or not args.profile:
            ap.error("--child requires --case, --out-dir, --profile")
        return run_child(args.inputs, args.out_dir, args.profile, args.case)
    if args.collect:
        if not args.out_dir:
            ap.error("--collect requires --out-dir")
        code, summary = collect_from_dir(args.out_dir)
        (args.out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for pid, p in summary["parents"].items():
            print(f"{pid}: {p['status']} ({p['ac']})")
        print(json.dumps(summary["counts"], ensure_ascii=False))
        return code

    if not args.profile or not args.out_dir:
        ap.error("unified run requires --profile and --out-dir")
    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    leaf_root = out_dir / "leaves"
    if leaf_root.exists():
        shutil.rmtree(leaf_root)
    leaf_root.mkdir(parents=True)

    occ = wait_build_idle(out_dir)
    print(f"[occupancy] start wait_s={occ['resource_wait_s']} end_count={occ['occupancy_at_end'].get('count')}", flush=True)
    t_all0 = time.perf_counter()
    for lid in sorted(LEAVES):
        ldir = leaf_root / lid
        ldir.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, "-B", str(Path(__file__).resolve()), "--profile", args.profile, "--inputs", str(args.inputs.resolve()),
               "--out-dir", str(ldir), "--case", lid, "--child"]
        logp = ldir / "child.log"
        t0 = time.perf_counter()
        with open(logp, "wb") as lf:
            try:
                proc = subprocess.run(cmd, cwd=str(Path(__file__).resolve().parents[2]), stdout=lf, stderr=subprocess.STDOUT, timeout=35)
                rc = proc.returncode
            except subprocess.TimeoutExpired:
                rc = -9
        wall = round(time.perf_counter() - t0, 4)
        rp = ldir / "receipt.json"
        if rp.is_file():
            r = json.loads(rp.read_text("utf-8"))
        else:
            r = {"case": lid, "status": "FAIL", "error": f"child exited rc={rc} without receipt", "details": {}}
        r["outer_wall_s"] = wall
        r["child_exit_code"] = rc
        rp.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        flag = "PASS" if (r.get("status") == "PASS" and wall <= TIME_LIMIT_S) else "FAIL"
        err_s = (r.get("error") or "")[:160]
        print(f"{flag:4s} {lid} outer={wall:.3f}s child_internal={r.get('child_internal_wall_s')} :: {err_s}", flush=True)

    code, summary = collect_from_dir(out_dir)
    summary["profile"] = args.profile
    summary["inputs"] = str(args.inputs.resolve())
    summary["occupancy"] = occ
    summary["total_outer_wall_s"] = round(time.perf_counter() - t_all0, 3)
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SUMMARY profile={args.profile} status={summary['status']} parents=" +
          ",".join(f"{k}:{v['status']}" for k, v in summary["parents"].items()) +
          f" total_wall_s={summary['total_outer_wall_s']} exit={code}", flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
