"""Reader 012 product checks. Static files come from a prebuilt development
snapshot. All API calls including PDF and Notes reach isolated real services.
One process per case, inclusive of setup and cleanup.
"""
from pathlib import Path
import argparse
import json
import re
import sys
import tempfile
import time
from urllib.parse import urlsplit, parse_qs

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pdf_workspace import NOTES_HASH, TEXT, reader, sha, notes_main


def product(ctx, base, args):
    page = ctx.new_page()
    page.set_default_timeout(3500)
    page.on('pageerror', lambda err: args.errors.append(err.message))
    def asset(route):
        name = urlsplit(route.request.url).path.lstrip('/') or 'index.html'
        if name.startswith('api/'):
            return route.continue_()
        if name not in args.assets:
            return route.abort()
        return route.fulfill(path=args.ui / name)
    page.route(base + '/**', asset)
    page.goto(base + '/', wait_until='domcontentloaded')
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


def routes(args, work):
    with reader(args.binary, work) as (base, call), sync_playwright() as pw, pw.chromium.launch(
            executable_path=args.chrome, args=['--disable-gpu','--no-proxy-server']) as browser:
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
            page.screenshot(path=args.out_dir/'library.png')
            page.get_by_text('详情',exact=True).click()
            page.get_by_text('继续阅读',exact=True).wait_for()
            assert page.url.endswith('/book/'+bid)
            page.screenshot(path=args.out_dir/'detail.png')
            page.get_by_text('继续阅读',exact=True).click()
            frame = frame_of(page)
            session = parse_qs(urlsplit(frame.url).query)['session'][0]
            assert call('/api/reader/pdf/surface?session_id='+session)['ok']
            assert frame.locator('article .textLayer span').count() >= 3
            page.screenshot(path=args.out_dir/'pdf.png')
            page.get_by_text('← 书架',exact=True).click()
            page.get_by_text('我的书架',exact=True).last.wait_for()
            assert not call('/api/reader/pdf/surface?session_id='+session)['ok']
            page.get_by_text('偏好设置',exact=True).first.click()
            page.get_by_text('大号',exact=True).click()
            page.get_by_text('紧凑',exact=True).click()
            page.reload(wait_until='domcontentloaded')
            expect(page.get_by_text('大号',exact=True)).to_have_class(re.compile('bg-primary'))
            expect(page.get_by_text('紧凑',exact=True)).to_have_class(re.compile('bg-primary'))
            page.screenshot(path=args.out_dir/'preferences.png')
            print('Four Reader routes, upload, PDF and close, preferences restored', bid)
        except Exception:
            print('Route',page.url,page.locator('body').inner_text()[:540],args.errors)
            page.screenshot(path=args.out_dir/'route-error.png')
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=['web-routes','web-notes'])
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
