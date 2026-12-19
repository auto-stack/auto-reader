"""Browser checks for a prepared local debug build. READER_TEST_WEB points at
the static directory emitted by Vite. READER_TEST_API and READER_BOOKS are
the same as for test_autodown_reader.py. The tests never compile or download."""
import os
import re
import urllib.error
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

    class StaticServer(ThreadingHTTPServer):
        request_queue_size = 64

    class StaticHandler(SimpleHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def copyfile(self, source, outputfile):
            # Windows socket.sendfile falls back to 8 KiB writes. Stream the
            # same unminified modules in larger blocks on every platform.
            while chunk := source.read(512 * 1024):
                outputfile.write(chunk)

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
            content_type = self.headers.get("Content-Type", "application/json")
            req = urllib.request.Request(api + self.path, self.rfile.read(length) if length else None,
                                         headers={"Content-Type": content_type}, method=self.command)
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            try:
                response = opener.open(req, timeout=3)
            except urllib.error.HTTPError as error:
                # Forward failed upload receipts too. A dropped connection
                # would entice the browser to retry an already consumed ticket.
                response = error
            with response:
                body = response.read()
                self.send_response(response.status)
                self.send_header("Content-Type", response.headers["Content-Type"])
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

    with StaticServer(("127.0.0.1", 0), partial(StaticHandler, directory=root)) as httpd:
        worker = Thread(target=httpd.serve_forever, args=(0.03,))
        worker.start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(args=["--disable-gpu", "--no-proxy-server", "--disable-background-networking",
                                                    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])
                try:
                    page = browser.new_page(viewport={"width": 1350, "height": 880})
                    page.set_default_timeout(3000)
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
            expect(book).to_be_visible(timeout=3200)
            page.get_by_text(re.compile(r"^(☰ Contents|目录)$")).first.click()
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
            with page.expect_response("**/api/library/progress-v2") as returned:
                page.get_by_text("回到原文", exact=True).click()
            assert returned.value.ok
            restored = request(api, f"progress?book_id={bid}")["locator"]["range"]["start"]
            if work == "lunyu":
                assert restored == {"target_id": "xy-u004", "card_id": ""}
            else:
                saved = request(api, f"chapter?book_id={bid}&number={number}")["cards"]
                assert restored == {"target_id": saved[0 if work == "shiji" else 4]["first"],
                                    "card_id": ""}
            expect(book).to_contain_text(first, timeout=1200)
            assert last in book.inner_text()


def test_selected_sentence_annotation(tmp_path):
    from test_autodown_reader import locate, progress

    with service(tmp_path / "data") as api:
        bid = add(api, Path(os.environ["READER_BOOKS"]) / "books" / "lunyu")["book_id"]
        assert progress(api, bid, locate(api, bid, 2, "xy-u003", "lunyu-001-s003"))["ok"]
        with reader(api) as (page, site):
            page.goto(site, wait_until="domcontentloaded")
            page.get_by_text("论语", exact=True).first.click()
            book = page.locator(".autodown-book")
            expect(book.locator("h2")).to_have_text("巧言令色", timeout=2200)
            book.locator("p").first.dblclick(position={"x": 54, "y": 12})
            button = page.get_by_text("批注所选", exact=True)
            button.click()
            page.get_by_text("保存注释", exact=True).click()
            page.get_by_text("保存注释", exact=True).wait_for(state="hidden")
            notes = request(api, f"annotations?book_id={bid}")["annotations"]
            assert len(notes) == 1 and notes[0]["quote"]
            point = notes[0]["locator"]["range"]["start"]
            assert point == {"target_id": "xy-u003", "card_id": "lunyu-001-s003"}


def test_return_to_first_anchor_after_later_selection(tmp_path):
    """F-01. Exercise a real selection in the second paragraph of a one-card poem."""
    with service(tmp_path / "data") as api:
        bid = add(api, Path(os.environ["READER_BOOKS"]) / "books" / "tangshi")["book_id"]

        def position():
            state = request(api, f"progress?book_id={bid}")
            assert state["locator"]["resource"]["href"] == "tangshi-001"
            return state["locator"]["range"]["start"]

        with reader(api) as (page, site):
            def save(action, target, card):
                with page.expect_response("**/api/library/progress-v2") as write:
                    action()
                assert write.value.ok
                assert position() == {"target_id": target, "card_id": card}

            page.goto(site, wait_until="domcontentloaded")
            page.get_by_text("唐诗三百首", exact=True).first.click()
            book = page.locator(".autodown-book")
            expect(book).to_contain_text("元稹", timeout=3200)
            save(page.get_by_text("卡片", exact=True).click, "p0002", "tangshi-001-s001")
            expect(book).not_to_contain_text("元稹")
            expect(book.locator("p")).to_have_count(2)
            save(lambda: book.locator("p").last.dblclick(position={"x": 48, "y": 12}),
                 "p0003", "tangshi-001-s001")
            annotate = page.get_by_role("button", name="批注所选", exact=True)
            expect(annotate).to_be_enabled()
            save(page.get_by_text("回到原文", exact=True).click, "p0002", "")
            expect(book).to_contain_text("元稹")
            expect(annotate).to_be_disabled()
            page.reload(wait_until="domcontentloaded")
            expect(book).to_contain_text("元稹", timeout=3000)
            assert position() == {"target_id": "p0002", "card_id": ""}
            save(page.get_by_text("卡片", exact=True).click, "p0002", "tangshi-001-s001")
            save(page.get_by_text("通读", exact=True).click, "p0002", "")
            expect(book).to_contain_text("元稹")


def test_choose_and_read_single_ad(tmp_path):
    """F-03. Select a real chapter in the browser, including its byte upload."""
    source = Path(os.environ["READER_BOOKS"]) / "books/tangshi/chapters/001.ad"
    data = tmp_path / "data"
    with service(data) as api, reader(api) as (page, site):
        page.goto(site, wait_until="domcontentloaded")
        with page.expect_file_chooser() as picker:
            page.get_by_text("导入书籍", exact=True).first.click()
        formats = set(picker.value.element.get_attribute("accept").split(","))
        assert {".ad", ".txt", ".md", ".markdown", ".epub"} <= formats
        assert ".json" not in formats
        with page.expect_response("**/api/library/import-upload") as receipt:
            with page.expect_response(re.compile(r"/api/library/uploads/[a-f0-9-]+$")) as upload:
                picker.value.set_files(source)
        assert upload.value.ok and receipt.value.ok
        assert upload.value.request.headers["content-type"] == "application/octet-stream"
        expect(page.get_by_text("001.ad：已导入", exact=True)).to_be_visible(timeout=1500)

        row, = request(api, "books")["books"]
        assert row["title"] == "001" and row["original_path"] == "file:001.ad"
        assert row["format"] == "ad" and row["chapter_count"] == 1
        managed = Path(row["managed_path"]).resolve(strict=True)
        assert managed.is_relative_to(data.resolve()) and managed.name == "book.json"
        assert (managed.parent / "1.ad").read_bytes() == source.read_bytes()
        page.get_by_text(row["title"], exact=True).first.click()
        book = page.locator(".autodown-book")
        expect(book).to_contain_text("元稹", timeout=3200)
        assert "寥落古行宮" in book.inner_text() and "::card" not in book.inner_text()
        with page.expect_response("**/api/library/progress-v2") as saved:
            page.get_by_text("卡片", exact=True).click()
        assert saved.value.ok
        expect(book.locator("h2")).to_have_text("行宮", timeout=1300)
        expect(book.locator("p")).to_have_count(2)
        assert "元稹" not in book.inner_text() and "閒坐說玄宗" in book.inner_text()
        position = request(api, f"progress?book_id={row['book_id']}")["locator"]["range"]["start"]
        assert position == {"target_id": "p0002", "card_id": "tangshi-001-s001"}
