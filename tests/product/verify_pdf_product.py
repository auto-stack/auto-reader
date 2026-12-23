"""Reader 012 product checks. Static files come from a prebuilt development
snapshot. All API calls including PDF and Notes reach isolated real services.
One process per case, inclusive of setup and cleanup.
"""
from functools import partial
from http.client import HTTPConnection
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Condition, Thread
import argparse
import json
import os
import re
import sys
import tempfile
import time
from urllib.parse import urlsplit, parse_qs

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pdf_workspace import (offline_browser, NOTES_HASH, TEXT, reader, sha, notes_main, check_workspace,
                           check_scan, import_pdf, compact, denied, state, RANGE)


def product(ctx, base, args):
    page = ctx.new_page()
    page.set_default_timeout(3500)
    page.on('pageerror', lambda err: args.errors.append(err.message))
    # Serve the real unminified package directly, keeping large modules off
    # the Playwright control channel. One loopback service per isolated app.
    drained = Condition()
    pending = set()

    class Handler(SimpleHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *_):
            pass

        def copyfile(self, source, outputfile):
            # Windows uses small writes in the sendfile fallback.
            while chunk := source.read(512 * 1024):
                outputfile.write(chunk)

        def do_GET(self):
            path = urlsplit(self.path).path
            key = path.lstrip("/") or "index.html"
            if path.startswith("/api/"):
                self.proxy()
            elif key in args.assets and key + ".gz" in args.assets and (
                    "gzip" in self.headers.get("Accept-Encoding", "")):
                # Serve the same verified development modules. No minification,
                # in-test compilation or changes to the loaded JS.
                with (args.ui / (key + ".gz")).open("rb") as source:
                    self.send_response(200)
                    self.send_header("Content-Type", self.guess_type(key))
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                    self.send_header("Content-Length", str(os.fstat(source.fileno()).st_size))
                    self.end_headers()
                    self.copyfile(source, self.wfile)
            elif key in args.assets:
                super().do_GET()
            elif path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            else:
                self.send_error(404)

        def proxy(self):
            if not self.path.startswith('/api/'):
                self.send_error(404)
                return
            with drained:
                pending.add(self)
            started = time.perf_counter()
            name = urlsplit(self.path).path
            try:
                self.forward()
            except Exception as exc:
                print("Request failed", self.command, name, type(exc).__name__, flush=True)
                raise
            finally:
                if os.getenv('READER_TRACE_HTTP'):
                    print('Reader HTTP', self.command, name, round(time.perf_counter()-started, 3), flush=True)
                with drained:
                    pending.remove(self)
                    drained.notify_all()

        def forward(self):
            size = int(self.headers.get('Content-Length', 0))
            data = self.rfile.read(size) if size else None
            headers = {k:v for k,v in self.headers.items() if k.lower() in ('content-type','range','accept')}
            con = HTTPConnection('127.0.0.1', urlsplit(base).port, timeout=5)
            try:
                con.request(self.command, self.path, data, headers)
                res = con.getresponse()
                # Stream files to the real browser while the back end is
                # producing them. Buffer only when no length is available.
                length = res.getheader("Content-Length")
                body = res.read() if length is None else None
                self.send_response(res.status)
                for k,v in res.getheaders():
                    if k.lower() in ('content-type','content-range','accept-ranges','cache-control','content-security-policy'):
                        self.send_header(k,v)
                self.send_header("Content-Length", length if body is None else str(len(body)))
                self.end_headers()
                if body is None:
                    self.copyfile(res, self.wfile)
                    if res.length:
                        raise IOError("incomplete response: " + urlsplit(self.path).path)
                else:
                    self.wfile.write(body)
            finally:
                con.close()

        do_POST = do_PUT = do_DELETE = proxy

    class Server(ThreadingHTTPServer):
        request_queue_size = 64

        def handle_error(self, request, client_address):
            # A handler failure used to be logged on a background thread,
            # allowing the foreground route to report a misleading pass.
            exc = sys.exc_info()[1]
            if isinstance(exc, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
                return
            args.errors.append(f'loopback HTTP: {exc}')
            super().handle_error(request, client_address)

    host = Server(('127.0.0.1',0),partial(Handler,directory=str(args.ui)))
    worker = Thread(target=host.serve_forever,args=(.015,),daemon=True)
    worker.start()
    def release(_):
        host.shutdown()
        host.server_close()
        worker.join()
        # HTTP/1.1 sockets may stay idle. Only wait for active requests.
        with drained:
            if not drained.wait_for(lambda: not pending, timeout=1):
                args.errors.append('pending after close: ' + ', '.join(urlsplit(req.path).path for req in pending))
    def settled():
        with drained:
            if not drained.wait_for(lambda: not pending, timeout=1):
                raise AssertionError("unfinished requests: " + ", ".join(
                    urlsplit(req.path).path for req in pending))
    page.reader_http_settled = settled
    page.once('close', release)
    page.goto(f'http://127.0.0.1:{host.server_port}/', wait_until='domcontentloaded')
    page.get_by_text('导入书籍', exact=True).first.wait_for()
    return page


def frame_of(page):
    handle = page.locator('iframe[title="PDF 阅读器"]').element_handle()
    frame = handle.content_frame()
    frame.locator('body[data-page="1"]').wait_for()
    assert '/api/reader/asset/pdf-host.html' in frame.url
    return frame


def open_pdf(ctx, base, args, title):
    page = product(ctx, base, args)
    page.get_by_text(title, exact=True).last.click()
    frame = frame_of(page)
    return frame


def two_tabs(args, work):
    """Two copies of one book must have independent workers and file grants."""
    with reader(args.binary, work) as (base, call), sync_playwright() as pw, offline_browser(pw, args.chrome) as browser:
        book, seed = import_pdf(call, TEXT)
        assert call('/api/reader/pdf/close', session_id=seed['session_id'])['ok']
        ctx = browser.new_context(viewport=dict(width=1152, height=780))
        ctx.set_default_timeout(3500)
        first = product(ctx, base, args)
        other = ctx.new_page()
        other.on('pageerror', lambda e: args.errors.append(e.message))
        other.goto(first.url, wait_until='domcontentloaded')
        for tab in (first, other):
            tab.get_by_text(book['title'], exact=True).last.click()
        a, b = frame_of(first), frame_of(other)
        old, live = [parse_qs(urlsplit(frame.url).query)['session'][0] for frame in (a, b)]
        assert old != live and len(first.workers) == len(other.workers) == 1
        with first.workers[0].expect_event('close', timeout=2000):
            first.get_by_text('← 书架', exact=True).click()
        first.get_by_text('导入书籍', exact=True).first.wait_for()
        assert not call('/api/reader/pdf/surface?session_id='+old)['ok']
        denied(base + f"/api/reader/pdf/{old}/{book['book_id']}/file")
        stale = dict(seed, session_id=old)
        assert not call(RANGE, **stale, op='position', input=compact(state(stale)))['ok']
        assert call('/api/reader/pdf/surface?session_id='+live)['ok']
        b.locator('#next').click()
        b.locator('body[data-page="2"]').wait_for()
        assert not first.workers and len(other.workers) == 1
        other.close(run_before_unload=True)
        deadline = time.monotonic() + 1
        while call('/api/reader/pdf/surface?session_id='+live)['ok']:
            assert time.monotonic() < deadline, 'second tab did not release its file'
            first.wait_for_timeout(20)
        ctx.close()
        print('D-04 Vue: two tabs, return to library, stale events rejected and final tab closed')


def routes(args, work):
    with reader(args.binary, work) as (base, call), sync_playwright() as pw, offline_browser(pw, args.chrome) as browser:
        ctx = browser.new_context(viewport={'width':1366,'height':850})
        page = product(ctx, base, args)
        try:
            page.get_by_text('开启你的书库').wait_for()
            page.locator('img[src*="reader-landscape.png"]').evaluate('(el) => el.decode()')
            page.screenshot(path=args.out_dir / 'empty.png')
            with page.expect_file_chooser() as chooser:
                page.get_by_text('导入书籍', exact=True).first.click()
            assert '.pdf' in chooser.value.element.get_attribute('accept')
            chooser.value.set_files(str(TEXT))
            page.get_by_text('text.pdf：已导入',exact=True).wait_for()
            book, = call('/api/library/books')['books']
            assert book['format'] == 'pdf' and book['source_hash'] == 'sha256:' + sha(TEXT)
            bid = book['book_id']
            page.locator('img[src*="reader-pine.png"]').evaluate('(el) => el.decode()')
            page.locator("img").evaluate_all("imgs => Promise.all(imgs.map(img => img.decode()))")
            page.reader_http_settled()
            page.screenshot(path=args.out_dir/'library.png')
            page.get_by_text('详情',exact=True).click()
            page.get_by_text('继续阅读',exact=True).wait_for()
            assert page.url.endswith('/book/'+bid)
            page.locator("img").evaluate_all("imgs => Promise.all(imgs.map(img => img.decode()))")
            page.reader_http_settled()
            page.screenshot(path=args.out_dir/'detail.png')
            page.get_by_text('继续阅读',exact=True).click()
            frame = frame_of(page)
            session = parse_qs(urlsplit(frame.url).query)['session'][0]
            assert call('/api/reader/pdf/surface?session_id='+session)['ok']
            summary = call('/api/reader/session?session_id=' + session)
            assert summary['notes_configured'] is False
            expect(frame.locator('#notes')).to_have_attribute('title', re.compile('未连接 Notes'))
            assert frame.locator('article .textLayer span').count() >= 3
            page.screenshot(path=args.out_dir/'pdf.png')
            page.reader_http_settled()
            page.get_by_text('← 书架',exact=True).click()
            page.get_by_text('导入书籍',exact=True).first.wait_for()
            assert not call('/api/reader/pdf/surface?session_id='+session)['ok']
            page.get_by_text('偏好设置',exact=True).first.click()
            page.get_by_text('大号',exact=True).click()
            page.get_by_text('紧凑',exact=True).click()
            page.reader_http_settled()
            page.reload(wait_until='domcontentloaded')
            expect(page.get_by_text('大号',exact=True)).to_have_class(re.compile('bg-primary'))
            expect(page.get_by_text('紧凑',exact=True)).to_have_class(re.compile('bg-primary'))
            page.locator("img").evaluate_all("imgs => Promise.all(imgs.map(img => img.decode()))")
            page.reader_http_settled()
            page.screenshot(path=args.out_dir/'preferences.png')
            print('Four Reader routes, upload, PDF and close, preferences restored', bid)
        except Exception:
            print('Route',page.url,page.locator('body').inner_text()[:540],args.errors)
            page.screenshot(path=args.out_dir/'route-error.png')
            raise
        finally:
            # Release page-owned loopback servers before the API is stopped.
            ctx.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=['web-routes','web-notes','web-controls','web-scan','web-lifetime'])
    parser.add_argument('binary',type=Path)
    parser.add_argument('sha256')
    for option in ('ui','chrome','notes','notes-ui','out-dir'):
        parser.add_argument('--'+option, type=Path, required=True)
    args = parser.parse_args()
    started = time.perf_counter()
    try:
        if sha(args.binary) != args.sha256.lower() or sha(args.notes) != NOTES_HASH:
            raise SystemExit('PREP_STALE: service')
        args.assets = json.loads(args.ui.with_suffix('.json').read_bytes())
        if not args.assets or any(sha(args.ui / k) != v for k,v in args.assets.items()):
            raise SystemExit('PREP_STALE: Reader UI')
        args.errors = []
        args.out_dir.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out_dir) as temp:
            if args.case == 'web-routes':
                routes(args,Path(temp))
            elif args.case == 'web-controls':
                check_workspace(args,Path(temp),open_pdf)
            elif args.case == 'web-scan':
                check_scan(args,Path(temp),open_pdf)
            elif args.case == 'web-lifetime':
                two_tabs(args, Path(temp))
            else:
                notes_main(args,Path(temp),open_pdf)
        assert not args.errors,args.errors
    finally:
        elapsed = time.perf_counter()-started
        print(f'{args.case} elapsed={elapsed:.6f}s')
    if elapsed>10: raise SystemExit('deadline exceeded')
    print('PASS')


if __name__ == '__main__':
    main()
