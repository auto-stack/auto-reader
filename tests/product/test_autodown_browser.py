"""Browser checks for a prepared local debug build. READER_TEST_WEB points at
the static directory emitted by Vite. READER_TEST_API and READER_BOOKS are
the same as for test_autodown_reader.py. The tests never compile or download."""
import os
import urllib.request
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest
from playwright.sync_api import sync_playwright, expect
from test_autodown_reader import add, request, service


@contextmanager
def reader(api):
    root = Path(os.environ["READER_TEST_WEB"]).resolve(strict=True)
    assert (root / "index.html").is_file(), "prepare the Vue debug site"

    class StaticHandler(SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path.startswith("/api/"):
                self.proxy()
            else:
                super().do_GET()

        def do_POST(self):
            self.proxy()

        def proxy(self):
            length = int(self.headers.get("Content-Length", "0"))
            req = urllib.request.Request(api + self.path, self.rfile.read(length) if length else None,
                                         headers={"Content-Type": "application/json"},
                                         method=self.command)
            with urllib.request.urlopen(req, timeout=3) as response:
                body = response.read()
                self.send_response(response.status)
                self.send_header("Content-Type", response.headers["Content-Type"])
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(StaticHandler, directory=root)) as httpd:
        httpd.request_queue_size = 64
        worker = Thread(target=httpd.serve_forever, args=(0.03,))
        worker.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(args=["--no-proxy-server", "--disable-background-networking",
                                                    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])
                try:
                    page = browser.new_page(viewport={"width": 1350, "height": 880})
                    page.set_default_timeout(2400)
                    errors = []
                    page.on("pageerror", lambda err: errors.append(str(err)))
                    try:
                        yield page, f"http://127.0.0.1:{httpd.server_port}/"
                        assert not errors, errors
                    except Exception:
                        print("Page errors:", errors[:4])
                        try:
                            print("Reader:", page.locator("body").inner_text(timeout=250)[:500])
                        except Exception:
                            pass
                        raise
                finally:
                    browser.close()
        finally:
            httpd.shutdown()
            worker.join()


@pytest.mark.parametrize("work, title, number, first, last", [
    ("lunyu", "论语", 2, "学而时习之", "道千乘之国"),
    ("tangshi", "唐诗三百首", 250, "漢皇重色", "天長地久"),
    ("shiji", "史记", 63, "管仲夷吾者", "鲍叔"),
])
def test_read_cards(tmp_path, work, title, number, first, last):
    source = Path(os.environ["READER_BOOKS"]) / "books" / work
    with service(tmp_path / "data") as api:
        bid = add(api, source)["book_id"]
        with reader(api) as (page, site):
            page.goto(site, wait_until="domcontentloaded")
            page.get_by_text(title, exact=True).first.click()
            book = page.locator(".autodown-book")
            expect(book).to_be_visible(timeout=2400)
            page.get_by_text("☰ Contents", exact=True).click()
            row = request(api, f"books/{bid}/toc")[number - 1]
            page.get_by_text(row["title"], exact=True).first.click()
            expect(book).to_contain_text(first, timeout=2000)
            assert "::card" not in book.inner_text()
            if work == "lunyu":
                assert "道千乘之国" in book.locator("p").first.inner_text()
            page.get_by_text("卡片", exact=True).click()
            if work == "lunyu":
                page.get_by_text("学而时习之", exact=True).first.click()
            page.get_by_text("回到原文", exact=True).wait_for()
            assert first in book.inner_text()
            if work != "shiji":
                cards = request(api, f"chapter?book_id={bid}&number={number}")["cards"]
                for card in cards[1:5]:
                    page.get_by_text("下一张 →", exact=True).click()
                    expect(book.locator("h2")).to_have_text(card["title"], timeout=1300)
            expect(book).to_contain_text(last, timeout=1600)
            if work == "lunyu":
                page.get_by_text("← 上一张", exact=True).click()
                expect(book).to_contain_text("吾日三省", timeout=1500)
                page.reload(wait_until="domcontentloaded")
                expect(book).to_contain_text("吾日三省", timeout=2200)
                assert first not in book.inner_text()
            page.get_by_text("回到原文", exact=True).click()
            expect(book).to_contain_text(first, timeout=1200)
            assert last in book.inner_text()

