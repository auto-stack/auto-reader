"""D-02 desktop. A single real AV window per case, with prebuilt per-book routes.

Prepare each route separately with prepare_pdf_desktop.py --fixture text or
--fixture scan, respectively. No routes are built by this test.
"""
import argparse
import json
import os
from pathlib import Path
import tempfile
import time

from playwright.sync_api import sync_playwright
from pdf_revisit import NativeReader
from pdf_workspace import ASSETS, ENGINE, SCAN, TEXT, compact, import_pdf, reader, sha


def fixture(args, work):
    """Reopen the prepared import in a private library with a freshly checked original."""
    seed = json.loads((args.cache / 'reader-fixture.json').read_bytes())
    manifest = args.cache / 'av-routes-v1.json'
    assets = json.loads((ASSETS / 'manifest.json').read_bytes())['files']
    for asset in ('pdf-host.js', 'pdf-host.css', 'pdf-host.html', 'pdfjs/pdf.min.mjs', 'pdfjs/pdf.worker.min.mjs'):
        if sha(ASSETS / asset) != assets[asset]:
            raise SystemExit('PREP_STALE: ' + asset)
    for path, field, digest in ((manifest, 'routes', args.routes_sha),
                                (args.binary, 'reader', args.binary_sha),
                                (args.tool, 'tool', args.tool_sha)):
        if sha(path) != digest.lower() or seed[field] != digest.lower():
            raise SystemExit('PREP_STALE: ' + field)
    book, = seed['catalog']['books']
    pages = json.loads(manifest.read_bytes())['pages']
    route = '/book/' + book['book_id'] + '/chapter/0'
    assert pages['/']['entry'] == 'app::bookshelf' and pages[route]['entry'] == 'app::reading_page'
    with reader(args.binary, work) as (_, call):
        imported, _ = import_pdf(call, args.source)
    for key in ('format', 'source_hash', 'title', 'author', 'chapter_count', 'size'):
        assert imported[key] == book[key], key
    # Only the private managed path changes. The UUID comes from the actual
    # prepared import. Neither position nor bookmarks exist before the run.
    book['managed_path'] = imported['managed_path']
    (work / 'library/library.json').write_text(compact(seed['catalog']), encoding='utf-8')
    return book


def read_position(call, session, book, page, rotation, zoom, spread, marks):
    path = Path(book['managed_path']).with_name('pdf-page-' + book['book_id'] + '.json')
    expected = dict(book_id=book['book_id'], source_hash=book['source_hash'], engine=ENGINE,
                    kind='pdf_page', version=1, page_index=page - 1, rotation=rotation,
                    spread=spread, zoom=zoom, bookmarks=marks)
    deadline = time.monotonic() + 1
    while True:
        result = call('/api/reader/pdf/range', session_id=session, book_id=book['book_id'],
                      source_hash=book['source_hash'], op='resume', input='')
        assert result['ok'] or result.get('error') == 'state_busy', result
        if result.get('found'):
            state = json.loads(result['value'])
            if all(state.get(k) == v for k, v in expected.items()):
                assert state == json.loads(path.read_bytes()) and state['revision'] == result['revision']
                assert 'quote' not in state and 'body' not in state
                return state
        assert time.monotonic() < deadline, (expected, result)
        time.sleep(.02)


def sidebar(page, tab):
    if page.locator('#library').is_hidden():
        page.locator('#contents').click()
    control = page.locator('#' + tab)
    if control.get_attribute('aria-pressed') != 'true':
        control.click()


def text_controls(page, position, out):
    sidebar(page, 'thumbs')
    thumbs = page.locator('#rail .thumb canvas')
    thumbs.nth(1).wait_for()
    sizes = thumbs.evaluate_all('cs => cs.map(c => [c.width, c.height])')
    assert len(sizes) == 2 and sizes[0][1] > sizes[0][0] > 0 and sizes[1][0] > sizes[1][1] > 0
    assert page.locator('#pageLabel').inner_text() == 'Sample-5'
    sidebar(page, 'outline')
    page.get_by_text('Rotated page', exact=True).click()
    page.locator('body[data-page="2"]').wait_for()
    assert page.locator('#pageLabel').inner_text() == 'Sample-6'
    page.locator('#mark').click()
    page.locator('#mark[aria-pressed=true]').wait_for()
    marked = position(2, 90, 'fit', False, [1])
    sidebar(page, 'thumbs')
    page.locator('#rail .thumb').first.click()
    page.locator('body[data-page="1"]').wait_for()
    page.locator('#spread').click()
    page.locator('article[data-number="2"]').wait_for()
    if page.locator('#search').is_hidden():
        page.locator('#find').click()
    page.locator('#query').fill('Repeated PDF')
    page.locator('#query').press('Enter')
    page.locator('#matches').filter(has_text='1/4').wait_for()
    page.locator('#down').click()
    page.locator('#down').click()
    page.locator('#matches').filter(has_text='3/4').wait_for()
    hit = page.evaluate("""() => {
        const [r] = CSS.highlights.get('reader-match')
        const a = r.startContainer.parentElement.closest('article')
        const rect = r.getBoundingClientRect()
        return [r.toString(), a.dataset.number, rect.width, rect.height]
    }""")
    assert hit[:2] == ['Repeated PDF', '2'] and hit[3] > hit[2] > 0, hit
    left, right = [item.bounding_box() for item in page.locator('article').all()]
    main = page.locator('main').bounding_box()
    assert main['x'] <= left['x'] and left['x'] + left['width'] < right['x']
    assert right['x'] + right['width'] <= main['x'] + main['width']
    assert left['height'] > left['width'] and right['width'] > right['height']
    page.screenshot(path=out / 'spread-search.png')
    page.locator('#endSearch').click()
    page.select_option('#zoom', '2')
    page.locator('article[data-number="1"] canvas[width="840"]').wait_for()
    page.locator('article[data-number="2"] canvas[width="1080"]').wait_for()
    enlarged = position(1, 0, '2', True, [1])
    page.locator('#hand').click()
    hand = page.locator('main.pan')
    main = hand.bounding_box()
    x, y = main['x'] + main['width'] * .75, main['y'] + main['height'] * .75
    before = hand.evaluate('el => [el.scrollLeft, el.scrollTop]')
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x - 140, y - 90, steps=5)
    page.mouse.up()
    after = hand.evaluate('el => [el.scrollLeft, el.scrollTop]')
    assert max(b - a for a, b in zip(before, after)) > 50, (before, after)
    page.locator('#hand').click()
    assert page.locator('#hand').get_attribute('aria-pressed') == 'false'
    page.locator('#spread').click()
    page.locator('article[data-number="2"]').wait_for(state='detached')
    page.locator('#page').fill('2')
    page.locator('#page').press('Enter')
    page.locator('body[data-page="2"]').wait_for()
    assert page.locator('#percent').inner_text() == '100%'
    page.locator('#prev').click()
    page.locator('body[data-page="1"]').wait_for()
    assert page.locator('#percent').inner_text() == '50%'
    sidebar(page, 'marks')
    page.locator('#rail button').filter(has_text='Sample-6').click()
    page.locator('body[data-page="2"] #mark[aria-pressed=true]').wait_for()
    assert page.locator('#pageLabel').inner_text() == 'Sample-6'
    revisited = position(2, 90, '2', False, [1])
    assert marked['revision'] < enlarged['revision'] < revisited['revision']
    return dict(thumbs=sizes, boxes=[left, right], match=hit, drag=[before, after],
                states=[marked, enlarged, revisited])


def scan_controls(page, position, out):
    assert page.locator('#save').is_hidden() and page.locator('#find').is_hidden()
    assert page.locator('#search').is_hidden() and page.locator('.textLayer span').count() == 0
    assert '图像页' in page.locator('footer').inner_text()
    blue = page.locator('article canvas').evaluate("""c => {
        const px = c.getContext('2d').getImageData(0, 0, c.width, c.height).data
        let count = 0
        for (let i = 0; i < px.length; i += 4)
            if (px[i+2] > px[i]+40 && px[i+3]) count++
        return count
    }""")
    assert blue > 1000, blue
    page.locator('#mark').click()
    page.locator('#mark[aria-pressed=true]').wait_for()
    page.select_option('#zoom', '1.25')
    page.locator('article canvas[width="525"]').wait_for()
    saved = position(1, 0, '1.25', False, [0])
    sidebar(page, 'marks')
    page.locator('#rail button').filter(has_text='第 1 页').wait_for()
    page.screenshot(path=out / 'scan-bookmark.png')
    return dict(blue_pixels=blue, states=[saved])


def run(args, work):
    book = fixture(args, work)
    native = NativeReader(args)
    native.book_id = book['book_id']
    errors = []
    with reader(args.binary, work) as (base, call):
        duplicate = call('/api/library/import', path=args.source.as_posix(), author='Reader', force=False)
        assert duplicate['code'] == 'duplicate' and duplicate['existing_id'] == native.book_id
        try:
            native.begin(work, base, call)
            with sync_playwright() as pw:
                page = native(pw, work, base, call)
                page.on('pageerror', lambda error: errors.append(error.message))
                page.set_default_timeout(1500)
                session = call('/api/reader/session?session_id=' + native.session)['session']
                assert session['book_id'] == native.book_id and session['source_hash'] == book['source_hash']
                assert session['engine'] == ENGINE

                def position(*fields):
                    return read_position(call, native.session, book, *fields)

                case = text_controls if args.source == TEXT else scan_controls
                evidence = case(page, position, args.out_dir)
                evidence['viewport'] = page.evaluate('[innerWidth,innerHeight]')
                native.finish()
        finally:
            native.stop()
    assert not errors, errors
    with reader(args.binary, work) as (_, cold):
        opened = cold('/api/reader/pdf/open', book_id=book['book_id'], source_hash=book['source_hash'])
        assert opened['ok'] and opened['session_id'] != native.session
        prior = evidence['states'][-1]
        restored = read_position(cold, opened['session_id'], book, prior['page_index'] + 1,
                                 prior['rotation'], prior['zoom'], prior['spread'], prior['bookmarks'])
        assert restored == prior
        assert cold('/api/reader/pdf/close', session_id=opened['session_id'])['ok']
        evidence['cold_revision'] = restored['revision']
    assert sha(Path(book['managed_path'])) == sha(args.source)
    log = (args.out_dir / 'desktop-1.log').read_text(encoding='utf8')
    assert '[ace-cache] MISS' not in log and '[ace-cache] HIT entry=app::reading_page' in log
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=['D-02-text', 'D-02-scan'])
    for name in ('project', 'binary', 'tool', 'cache', 'out-dir'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('binary-sha', 'tool-sha', 'routes-sha'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    start = time.perf_counter()
    args.source = TEXT if args.case == 'D-02-text' else SCAN
    args.routes_sha = args.routes_sha.lower()
    if not all(os.environ.get(name) for name in ('ACE_NODE_DESKTOP_ROOT', 'ACE_NODE_DESKTOP_PREPARED_RUSTC')):
        raise SystemExit('PREP_MISSING: prepared desktop provider')
    args.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        tmp = tempfile.TemporaryDirectory(dir=args.out_dir)
        try:
            evidence = run(args, Path(tmp.name))
        finally:
            # WebView2 may hold a profile handle briefly after AV exits.
            # Cleanup is mandatory and included in the same wall-clock limit.
            deadline = time.monotonic() + 1
            while True:
                try:
                    tmp.cleanup()
                    break
                except OSError as exc:
                    if getattr(exc, 'winerror', None) not in (32, 145) or time.monotonic() >= deadline:
                        raise
                    time.sleep(.05)
        evidence.update(case=args.case, reader=args.binary_sha, tool=args.tool_sha,
                        routes=args.routes_sha, original=sha(args.source), assets=sha(ASSETS / 'manifest.json'))
        (args.out_dir / 'controls.json').write_text(compact(evidence), encoding='utf8')
    finally:
        elapsed = time.perf_counter() - start
        print(f'{args.case} elapsed={elapsed:.6f}s')
    if elapsed > 10:
        raise SystemExit('deadline exceeded')
    print('PASS')


if __name__ == '__main__':
    main()
