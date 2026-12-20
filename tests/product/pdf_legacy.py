"""Reader 012 regression: real browser import, read, return and reopen for legacy books."""
import argparse
import json
from pathlib import Path
import tempfile
import time
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright
from gen_product_corpus import build_beta, write_epub
from verify_pdf_product import offline_browser, product, reader, sha


def sample(path):
    if path.suffix == ".epub":
        write_epub(path, build_beta(), [], "reader-012", "The tide", "Reader")
        return "这是变体书的第一章"
    key = "First record for " + path.suffix[1:] + "."
    title = "# Heading\n\n" if path.suffix == ".md" else ""
    path.write_text(title + key + "\n" + "\n".join(f"Plain line {i}." for i in range(36)), encoding="utf8")
    return key


def check(args, work):
    path = work / ("target." + args.case)
    key = sample(path)
    with reader(args.binary, work) as (base, call), sync_playwright() as pw, offline_browser(pw, args.chrome) as browser:
        ctx = browser.new_context(viewport={"width": 1366, "height": 850})
        try:
            page = product(ctx, base, args)
            page.on("console", lambda msg: args.errors.append(msg.text) if msg.type == "error" else None)
            page.get_by_text("开启你的书库").wait_for()
            page.locator('img[src*="reader-landscape.png"]').evaluate('(el) => el.decode()')
            with page.expect_file_chooser() as choice:
                page.get_by_text("导入书籍", exact=True).first.click()
            assert path.suffix in choice.value.element.get_attribute("accept")
            choice.value.set_files(str(path))
            page.get_by_text("详情", exact=True).wait_for()
            book, = call("/api/library/books")["books"]
            bid = book["book_id"]
            assert book["format"] == args.case and sha(Path(book["managed_path"])) == sha(path)
            sessions = set()
            for visit in range(2):
                page.locator("img").evaluate_all("imgs => Promise.all(imgs.map(img => img.decode()))")
                page.reader_http_settled()
                page.get_by_text("详情", exact=True).click()
                read = page.get_by_text("继续阅读", exact=True)
                read.wait_for()
                assert page.url.endswith("/book/" + bid)
                if args.case == "epub":
                    with page.expect_response(lambda r: urlsplit(r.url).path == "/api/reader/epub/open") as opened:
                        read.click()
                    session = opened.value.json()
                    if isinstance(session, str):
                        session = json.loads(session)
                    sid = session["session_id"]
                    assert sid and sid not in sessions
                    sessions.add(sid)
                    query = parse_qs(urlsplit(session["url"]).query)
                    assert query["doc"] == [bid] and query["session"] == [sid]
                    page.locator("#epub-engine-host foliate-view").wait_for(state="attached")
                    until = time.monotonic() + 2
                    while time.monotonic() < until:
                        if any(f is not page.main_frame and key in f.locator("body").inner_text(timeout=400)
                               for f in page.frames):
                            break
                        page.wait_for_timeout(40)
                    else:
                        raise AssertionError("missing EPUB text in the active host")
                    assert page.locator("foliate-view").count() == 1
                    # A drawer changes the sibling list around the reader.
                    # A replacement host with the same id but no live view
                    # would also stop command polling after this transition.
                    view = page.locator("#epub-engine-host foliate-view").element_handle()
                    toggle = page.get_by_role("button", name="注释", exact=True).first
                    import_path = page.get_by_placeholder("导出文件路径")
                    for state in ("visible", "hidden"):
                        toggle.click()
                        import_path.wait_for(state=state)
                        assert view.evaluate("""node => node.isConnected &&
                          node === document.querySelector('#epub-engine-host foliate-view')""")
                    stored = call("/api/reader/session?session_id=" + sid)
                    assert stored["found"] and stored["session"]["book_id"] == bid
                else:
                    read.click()
                    page.get_by_text(key, exact=True).wait_for()
                    anchors = page.locator('[data-scroll-ctl="reading-pane"] [data-scroll-anchor]')
                    assert anchors.count() >= 36
                    if visit == 0:
                        page.get_by_text("Plain line 24.", exact=True).click()
                        page.locator(".para-marked").filter(has_text="Plain line 24.").wait_for()
                    else:
                        page.locator(".para-marked").filter(has_text="Plain line 24.").wait_for()
                    assert not page.get_by_text("100.0%", exact=True).count()
                assert "/book/" + bid + "/chapter/1" in page.url
                page.screenshot(path=args.out_dir / f"{args.case}-{visit}.png")
                page.get_by_text("我的书架", exact=True).first.click()
                page.get_by_text("详情", exact=True).wait_for()
                assert page.locator("foliate-view, [data-auto-doc-lifecycle]").count() == 0
            page.locator("img").evaluate_all("imgs => Promise.all(imgs.map(img => img.decode()))")
            page.reader_http_settled()
        finally:
            ctx.close()
    assert not args.errors, args.errors
    print("Original bytes, 2 visits, position or EPUB sessions and 2 returns", args.case)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=("txt", "md", "epub"))
    cli.add_argument("--inputs", type=Path, required=True)
    cli.add_argument("--out-dir", type=Path, required=True)
    args = cli.parse_args()
    started = time.perf_counter()
    try:
        inputs = json.loads(args.inputs.read_bytes())
        for name in ("binary", "chrome", "ui"):
            path = Path(inputs[name]["path"])
            if sha(path) != inputs[name]["sha256"]:
                raise SystemExit("PREP_STALE: " + name)
            setattr(args, name, path)
        args.assets = json.loads(args.ui.read_bytes())
        args.ui = args.ui.with_suffix("")
        if not args.assets or any(sha(args.ui / k) != v for k, v in args.assets.items()):
            raise SystemExit("PREP_STALE: development assets")
        args.errors = []
        args.out_dir.mkdir(parents=True, exist_ok=False)
        with tempfile.TemporaryDirectory(dir=args.out_dir) as d:
            check(args, Path(d))
    finally:
        elapsed = time.perf_counter() - started
        print(f"{args.case} elapsed={elapsed:.6f}s")
    if elapsed > 10:
        raise SystemExit("deadline exceeded")
    print("PASS")


if __name__ == "__main__":
    main()
