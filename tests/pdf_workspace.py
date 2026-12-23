"""READER-012 isolated service and document-surface checks.

Run one named case against a prebuilt, SHA-bound Reader. D-02 and D-05 drive
the actual PDF host, not the enclosing Vue or AV route. Neither an independent
Notes UI edit nor full product acceptance is implied by these checks.
"""
import argparse
from contextlib import ExitStack, contextmanager
import json
from pathlib import Path
import os
import subprocess
import secrets
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).parent / 'probe/pdf_authority'))
from service import ASSETS, ENGINE, QUOTE, SCAN, TEXT, compact, denied, import_pdf, launch, reader, reopen, sha
from surface import open_surface
from playwright.sync_api import expect, sync_playwright

RANGE = '/api/reader/pdf/range'
# Isolated development build from auto-notes 70cc02828ca74af1d766de7926e2365cb973ef29.
NOTES_HASH = '2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd'
NOTES_UI = {
    'index.html': 'df8576d3f0e60af3cbc922f348268aefc4864ecd5aeeac38d0a279b81597055f',
    'assets/index.js': '6fa090d4d9f67664d9df0fcc78b259c7a24da2d5b5db61392a67621e613cb9d9',
    'assets/index.css': '6c6311eb4ccd0f9fe5abf7b850d33e662ae8bf65d78455d33a120405a4854225',
}


@contextmanager
def offline_browser(pw, chrome):
    # Match the offline Chromium setup used for the accepted AutoUI port.
    start = time.perf_counter()
    browser = pw.chromium.launch(executable_path=chrome, headless=True, args=[
        '--disable-gpu', '--disable-gpu-shader-disk-cache', '--no-proxy-server',
        '--disable-background-networking', '--disable-component-update',
        '--disable-updater-scheduler', '--disable-sync', '--no-first-run',
        '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
    ready = time.perf_counter()
    try:
        yield browser
    finally:
        closing = time.perf_counter()
        browser.close()
        print('Browser wall (s) launch %.6f active %.6f shutdown %.6f' %
              (ready-start, closing-ready, time.perf_counter()-closing), flush=True)


def book_grant(work, book_id):
    """Use the OS-104 provider. Never log or persist the temporary credential in results."""
    program = Path(os.environ.get("READER_NOTES_GRANT", ""))
    if not program.is_file() or sha(program) != os.environ.get("READER_NOTES_GRANT_SHA256"):
        raise SystemExit("PREP_STALE: require the source-bound OS Reader grant command")
    folder = work / "notes-scope"
    subprocess.run([sys.executable, "-B", str(program), "--out", str(folder),
                    "grant", "--book-id", book_id], check=True, stdout=subprocess.DEVNULL)
    policy = folder / "fp-policy.json"
    entry, = json.loads(policy.read_bytes())["entries"]
    assert entry["principal"] == "fp-reader"
    assert entry["book_scopes"] == ["book:" + book_id]
    expected = {"capture", "read", "list_by_book", "update", "receipt", "import", "delete"}
    assert len(entry["operations"]) == len(expected) and set(entry["operations"]) == expected
    assert len(entry["cred"]) == 64
    return policy, entry["cred"]


def notes_service(args, work, policy):
    return launch(args.notes, work, "/api/health", NOTES_DATA_DIR=str(policy.parent / "data"),
                  NOTES_TEST_MODE="0", NOTES_FP_POLICY=str(policy), AUTO_ALLOW_PARTIAL_DB="1")


@contextmanager
def pair(args, work, policy, cred):
    with notes_service(args, work, policy) as (url, fp):
        with reader(args.binary, work, **{"015_NOTES_DAEMON": url, "NOTES_FP_CRED": cred}) as (base, call):
            yield base, call, fp


def check_assets(args, work):
    import fitz

    manifest = json.loads((ASSETS / 'manifest.json').read_bytes())
    for name, expected in manifest['files'].items():
        if name.startswith(('pdfjs/', 'pdf-host.')):
            assert sha(ASSETS / name) == expected, name
    with reader(args.binary, work, AUTO_READER_PDF_PROBE="0") as (_, disabled):
        old = disabled('/api/library/import', path=TEXT.as_posix(), author='', force=False)
        assert old['code'] == 'unsupported' and not disabled('/api/library/books')['books']
    # Damage only the isolated copy, then restore it and require a real import.
    assets = work / 'engine'
    shutil.copytree(ASSETS, assets)
    with launch(args.binary, work, '/api/library/books', AUTO_READER_DATA=str(work / 'library'),
                AUTO_READER_ENGINE_ASSETS=str(assets)) as (_, call):
        def reject(path, error):
            digest = sha(path)
            result = call('/api/library/import', path=path.as_posix(), author='', force=False)
            assert result['code'] == error and not call('/api/library/books')['books'], result
            assert sha(path) == digest

        for name in ('pdfjs/pdf.worker.min.mjs', 'pdfjs/openjpeg.wasm'):
            (assets / name).unlink()
            reject(TEXT, 'missing_pdf_asset')
            shutil.copyfile(ASSETS / name, assets / name)
        bad = work / 'bad.pdf'
        with fitz.open(TEXT) as doc:
            bad.write_bytes(doc.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, owner_pw='sample', user_pw='sample'))
            reject(bad, 'encrypted')
            doc.xref_set_key(doc.pdf_catalog(), 'AA', '<< /WC << /S /JavaScript /JS (void 0) >> >>')
            bad.write_bytes(doc.tobytes())
            reject(bad, 'active_content')
        with fitz.open(TEXT) as doc:
            doc.xref_set_key(doc.pdf_catalog(), 'OpenAction', '<< /S /JavaScript /JS (void 0) >>')
            bad.write_bytes(doc.tobytes())
            reject(bad, 'active_content')
        with fitz.open(SCAN) as doc:
            image_id = doc[0].get_images()[0][0]
            doc.xref_set_key(image_id, 'Width', '16384')
            doc.xref_set_key(image_id, 'Height', '4096')
            bad.write_bytes(doc.tobytes())
            reject(bad, 'image_limit')
        with fitz.open() as doc:
            doc.new_page(width=4097, height=500)
            bad.write_bytes(doc.tobytes())
            reject(bad, 'page_size')
        with fitz.open(TEXT) as doc:
            doc.xref_set_key(doc[0].xref, 'Contents', '9999 0 R')
            bad.write_bytes(doc.tobytes())
            reject(bad, 'invalid_page')
        with fitz.open(TEXT) as doc:
            valid = doc[0].get_contents()[0]
            doc.xref_set_key(doc[0].xref, 'Contents', f'[{valid} 0 R 9999 0 R]')
            bad.write_bytes(doc.tobytes())
            reject(bad, 'invalid_page')
        # READER-015: MAX_PAGE_STREAM raised 4 MiB -> 8 MiB. 4 MiB+1 is now legal; 8 MiB+1 rejects.
        with fitz.open(TEXT) as doc:
            doc.update_stream(doc[0].get_contents()[0], b' ' * (8 * 1024 * 1024 + 1), compress=True)
            bad.write_bytes(doc.tobytes())
            reject(bad, 'stream_limit')
        # READER-015: page limit raised 512 -> 2048. 512 and 513 both legal; 2048 ok / 2049 page_limit.
        with fitz.open() as doc:
            doc.new_page().insert_text((20, 60), 'First page')
            for _ in range(2047):
                doc.new_page()
            long_book = doc.tobytes()
            doc.new_page()
            bad.write_bytes(doc.tobytes())
            reject(bad, 'page_limit')
        bad.write_bytes(long_book)
        book, _ = import_pdf(call, bad)
        assert book['chapter_count'] == 2048
        # Explicit legacy 513-page legal control (was page_limit in 012).
        with fitz.open() as doc513:
            for _ in range(513):
                doc513.new_page()
            b513 = work / 'pages513.pdf'
            b513.write_bytes(doc513.tobytes())
        bk513, _ = import_pdf(call, b513)
        assert bk513['chapter_count'] == 513
        print('D-01: offline worker, decoder, encryption, actions, bad page, page size, 2048/2049 pages and 513 legal')


def check_file_budget(args, work):
    """PDF byte limit migrated 16 MiB -> 64 MiB with fast prechecks and real boundary imports."""
    import fitz
    original = TEXT.read_bytes()
    head, marker, rest = original.rpartition(b'startxref')
    assert marker
    limit = 64 * 1024 * 1024
    old_limit = 16 * 1024 * 1024
    path = work / 'boundary.pdf'
    with reader(args.binary, work) as (_, call):
        # Exact 64 MiB accepted via real path import; 64 MiB+1 rejected with zero dirty book.
        path.write_bytes(head + b' ' * (limit - len(original)) + marker + rest)
        assert path.stat().st_size == limit
        before = sha(path)
        bk64, _ = import_pdf(call, path)
        assert bk64['size'] == limit and bk64['chapter_count'] == 2
        assert sha(path) == before
        path.write_bytes(head + b' ' * (limit + 1 - len(original)) + marker + rest)
        over = call('/api/library/import', path=path.as_posix(), author='', force=False)
        assert over['code'] == 'file_limit', over

        # Legacy 16 MiB exact still legal via real import; 16 MiB+1 accepted past byte gate (checked via ticket below).
        path.write_bytes(head + b' ' * (old_limit - len(original)) + marker + rest)
        bk16, _ = import_pdf(call, path)
        assert bk16['size'] == old_limit

        # Upload ticket byte-boundary prechecks: 64MiB-1, 16MiB+1 legal; 64MiB+1 file_limit; non-PDF >30MiB too_large.
        b_m1 = call('/api/library/uploads/begin', name='m1.pdf', kind='book', size=limit - 1)
        assert b_m1.get('ok') is True, b_m1
        call('/api/library/uploads/cancel', handle=b_m1['handle'])
        b_p1 = call('/api/library/uploads/begin', name='p1.pdf', kind='book', size=limit + 1)
        assert b_p1.get('ok') is False and b_p1.get('code') == 'file_limit', b_p1
        b_16p = call('/api/library/uploads/begin', name='p16.pdf', kind='book', size=old_limit + 1)
        assert b_16p.get('ok') is True, b_16p
        call('/api/library/uploads/cancel', handle=b_16p['handle'])
        b_nonpdf = call('/api/library/uploads/begin', name='big.epub', kind='book', size=30 * 1024 * 1024 + 1)
        assert b_nonpdf.get('ok') is False and b_nonpdf.get('code') == 'too_large', b_nonpdf
        assert len(call('/api/library/books')['books']) == 2
    print('D-01-bytes: 64MiB accepted, 64MiB+1 rejected file_limit, 16MiB legal, ticket 64MiB-1/16MiB+1 legal and non-PDF 30MiB+1 too_large')


def state(session, **changes):
    return dict(dict(kind='pdf_page', version=1, engine=ENGINE, page_index=1, rotation=90,
                     zoom='1.5', spread=False, bookmarks=[0, 1], revision=1,
                     book_id=session['book_id'], source_hash=session['source_hash']), **changes)


def check_anchors(args, work):
    with reader(args.binary, work) as (_, call):
        book, session = import_pdf(call, TEXT)
        path = Path(book['managed_path']).parent / ('pdf-page-' + book['book_id'] + '.json')

        def store(**changes):
            return call(RANGE, **session, op='position', input=compact(state(session, **changes)))

        assert not call(RANGE, **session, op='resume', input='')['found']
        # Cross-check all four occurrences against the independent MuPDF
        # baseline origins, including the clockwise-rotated second page.
        for n in (0, 1):
            text = f'AutoReader PDF page {n+1}' + QUOTE * 2 + f'Page {n+1} has a unique ending.'
            for ordinal, y in ((1, 118), (2, 153)):
                start = text.index(QUOTE) + (ordinal - 1) * len(QUOTE)
                end = start + len(QUOTE)
                selected = dict(version='hayro-0.7.0/t00.1', book_id=book['book_id'], source_hash=book['source_hash'],
                                page_index=n, rotation=90*n, start=start, end=end, occurrence=ordinal,
                                prefix=text[start-12:start], suffix=text[end:end+12], quote=QUOTE)
                result = call(RANGE, **session, op='resolve', input=compact(selected))
                assert result['ok'] and result['chapter'] == n + 1 and result['quote'] == QUOTE, result
                anchor = json.loads(result['value'])
                def point(x):
                    u, v = round(1e6*x/420), round(1e6*y/540)
                    return [1000000-v, u] if n else [u, v]
                assert anchor['range'] == dict(selection=selected, geometry=dict(first=point(42), last=point(283.893)))
                assert call(RANGE, **session, op='verify', input=result['value']) == result
                for key, change in [('version', 2), ('kind', 'pdf_page')]:
                    assert not call(RANGE, **session, op='verify', input=compact(dict(anchor, **{key: change})))['ok']
                # The public capture path must reject forged chapters before
                # touching Notes, even when the text matches on both pages.
                rejected = call('/api/fp/note/capture', attempt_id='test', operation_id=secrets.token_hex(16),
                                book_id=book['book_id'], quote=QUOTE, chapter=2-n, locator=result['value'],
                                text='Wrong physical page', para_ch=0, para_pi=0)
                assert rejected['err_code'] == 'invalid_locator', rejected
        for field, value in [('page_index', 2), ('bookmarks', [1, 0]), ('bookmarks', [2]),
                             ('bookmarks', [0, 0]), ('version', 2), ('revision', 7),
                             ('rotation', 0), ('source_hash', 'other'), ('book_id', 'other'),
                             ('zoom', '999'), ('kind', 'pdf_text'), ('extra', 0)]:
            assert not store(**{field: value})['ok'] and not path.exists(), field
        assert store()['ok']
        assert store()['error'] == 'stale_position'
        assert json.loads(path.read_bytes()) == state(session)
        assert store(revision=2, bookmarks=[1])['ok']
        assert json.loads(Path(str(path) + '.bak').read_bytes()) == state(session)
        assert TEXT.read_bytes() == Path(book['managed_path']).read_bytes()
    with reader(args.binary, work) as (_, call):
        opened = reopen(call, session)
        result = call(RANGE, **opened, op='resume', input='')
        assert json.loads(result['value']) == state(session, revision=2, bookmarks=[1])
        path.write_text('{', encoding='utf-8')
        assert not call(RANGE, **opened, op='position', input=compact(state(session)))['ok']
        assert path.read_bytes() == b'{'
        print('D-03: typed anchor, rotation, version, forged metadata, stale writes, backup, restart, corrupt state')


def check_workspace(args, work, mount_reader=None):
    import fitz
    with fitz.open(TEXT) as doc:
        doc.set_toc([[1, 'Start', 1], [1, 'Rotated', 2]])
        custom = work / 'outline.pdf'
        custom.write_bytes(doc.tobytes())
    with reader(args.binary, work) as (base, call), sync_playwright() as pw, \
            offline_browser(pw, args.chrome) as browser:
        book, session = import_pdf(call, custom)
        ctx = browser.new_context(viewport={'width': 1360, 'height': 850})
        p = mount_reader(ctx, base, args, book['title']) if mount_reader else open_surface(ctx, call, session)
        window = p.page if mount_reader else p
        errors = []
        window.on('pageerror', lambda error: errors.append(str(error)))
        p.locator('#rail .thumb canvas').nth(1).wait_for()
        assert 'Sample-5' in p.locator('#pageLabel').inner_text()
        p.locator('#outline').click()
        p.locator('#rail button').filter(has_text='Rotated').click()
        p.locator('body[data-page="2"]').wait_for()
        assert 'Sample-6' in p.locator('#pageLabel').inner_text()
        p.locator('#mark').click()
        p.locator('#mark[aria-pressed=true]').wait_for()
        p.locator('#marks').click()
        p.locator('#rail button').filter(has_text='Sample-6').wait_for()
        p.locator('#prev').click()
        p.locator('body[data-page="1"]').wait_for()
        p.locator('#spread').click()
        p.locator('article[data-number="2"]').wait_for()
        first, last = [a.bounding_box() for a in p.locator('article').all()]
        assert first['x'] + first['width'] < last['x'] and last['x'] + last['width'] <= 1360
        if mount_reader:
            window.screenshot(path=args.out_dir/'pdf-spread.png')
        if p.locator('#query').is_hidden():
            p.locator('#find').click()
        p.locator('#query').fill('Repeated PDF')
        p.locator('#query').press('Enter')
        p.locator('#matches').filter(has_text='1/4').wait_for()
        p.locator('#down').click()
        p.locator('#down').click()
        assert p.evaluate("""() => {
          const [r] = CSS.highlights.get('reader-match')
          return [r.toString(), r.startContainer.parentElement.closest('article').dataset.number]
        }""") == ['Repeated PDF', '2']
        p.locator('#hand').click()
        assert p.locator('main.pan').count() == 1
        p.locator('#hide').click()
        window.set_viewport_size({'width': 360, 'height': 560})
        window.emulate_media(color_scheme='dark')
        p.select_option('#zoom', '2')
        p.locator('canvas[width="840"]').wait_for()
        origin = p.locator('main').bounding_box()
        y = origin['y'] + min(130, origin['height'] / 2)
        window.mouse.move(300, y)
        window.mouse.down()
        window.mouse.move(100, y - 40, steps=5)
        window.mouse.up()
        assert p.locator('main').evaluate('n => n.scrollLeft') > 0
        expect(p.locator('footer')).to_have_text('拖动页面浏览')
        assert p.evaluate('document.body.scrollWidth <= innerWidth')
        if mount_reader:
            assert window.evaluate('document.body.scrollWidth <= innerWidth')
            window.screenshot(path=args.out_dir/'pdf-narrow.png')
        p.locator('#hand').click()
        expect(p.locator('footer')).to_have_text('选择正文可复制或批注')
        p.locator('#spread').click()
        p.locator('article[data-number="2"]').wait_for(state='detached')
        p.locator('#page').fill('2')
        p.locator('#page').press('Enter')
        p.locator('body[data-page="2"]').wait_for()
        p.locator('#mark[aria-pressed=true]').wait_for()
        p.locator('#mark').click()
        p.locator('#mark[aria-pressed=false]').wait_for()
        saved = json.loads(call(RANGE, **session, op='resume', input='')['value'])
        assert saved['bookmarks'] == [] and saved['page_index'] == 1 and saved['rotation'] == 90
        ctx.close()
        assert not errors, errors
        print('D-02: outline, thumbnails, bookmark, spread geometry, rotated search, narrow/dark pan and jump')


def check_scan(args, work, mount_reader=None):
    with sync_playwright() as pw, offline_browser(pw, args.chrome) as browser:
        with reader(args.binary, work) as (base, call):
            book, session = import_pdf(call, SCAN)
            ctx = browser.new_context(viewport=dict(width=480, height=840))
            page = mount_reader(ctx, base, args, book['title']) if mount_reader else open_surface(ctx, call, session)
            assert page.locator('#find').is_hidden() and page.locator('#save').is_hidden()
            assert page.locator('.textLayer span').count() == 0
            page.locator('#mark').click()
            page.locator('#mark[aria-pressed=true]').wait_for()
            page.select_option('#zoom', '1.25')
            page.locator('footer').filter(has_text='图像页').wait_for()
            path = Path(book['managed_path']).parent / ('pdf-page-' + book['book_id'] + '.json')
            deadline = time.monotonic() + 1
            while True:
                if path.exists() and path.stat().st_size > 0:
                    saved = json.loads(path.read_bytes())
                    if saved['zoom'] == '1.25':
                        break
                assert time.monotonic() < deadline, 'page state not persisted'
                time.sleep(.02)
            assert saved['kind'] == 'pdf_page' and saved['bookmarks'] == [0]
            assert 'quote' not in saved and 'body' not in saved
            ctx.close()
        with reader(args.binary, work) as (base, call):
            cold = browser.new_context(viewport=dict(width=1200, height=800), color_scheme='dark')
            fresh = reopen(call, session)
            page = mount_reader(cold, base, args, book['title']) if mount_reader else open_surface(cold, call, fresh)
            assert page.locator('#zoom').input_value() == '1.25'
            assert page.locator('#mark').get_attribute('aria-pressed') == 'true'
            if page.locator('#library').is_hidden():
                page.locator('#contents').click()
            page.locator('#marks').click()
            if mount_reader:
                page.page.screenshot(path=args.out_dir/'pdf-scan.png')
            page.locator('#rail button').filter(has_text='第 1 页').click()
            page.locator('#mark').click()
            page.locator('#mark[aria-pressed=false]').wait_for()
            assert json.loads(path.read_bytes())['bookmarks'] == []
            assert sha(Path(book['managed_path'])) == sha(SCAN)
            cold.close()
            print('D-02-scan: no OCR, page bookmark and 125% survive cold restart, dark-theme removal')


def check_leases(args, work):
    with reader(args.binary, work) as (base, call):
        book, first = import_pdf(call, TEXT)
        identity = dict(book_id=book["book_id"], source_hash=book["source_hash"])
        sessions = [first["session_id"]]
        for _ in range(31):
            response = call("/api/reader/pdf/open", **identity)
            assert response["ok"], response
            sessions.append(response["session_id"])
        assert len(set(sessions)) == 32
        # The last admission must not consume the lock needed to read or
        # save progress in every open window.
        latest = dict(identity, session_id=sessions[-1])
        before = call(RANGE, **first, op="resume", input="")
        assert before["ok"] and not before["found"], before
        saved = call(RANGE, **latest, op="position", input=compact(state(latest)))
        assert saved["ok"], saved
        resumed = call(RANGE, **first, op="resume", input="")
        assert resumed["ok"] and json.loads(resumed["value"]) == state(latest), resumed
        refused = call("/api/reader/pdf/open", **identity)
        assert not refused["ok"] and refused["error"] == "session_limit"
        removed = sessions.pop(0)
        assert call("/api/reader/pdf/close", session_id=removed)["ok"]
        denied(base + f"/api/reader/pdf/{removed}/{book['book_id']}/file")
        fresh = call("/api/reader/pdf/open", **identity)
        assert fresh["ok"] and fresh["session_id"] not in [removed, *sessions]
        for sid in [*sessions, fresh["session_id"]]:
            assert call("/api/reader/pdf/surface?session_id=" + sid)["ok"]
            assert call("/api/reader/pdf/close", session_id=sid)["ok"]
            assert not call("/api/reader/session?session_id=" + sid)["found"]
        print("D-01-leases: 32 distinct sessions, 33rd rejected, grant revoked and slot reused")


def check_cache(args, work):
    import fitz
    sample = work / "turns.pdf"
    with fitz.open() as doc:
        for i in range(24):
            page = doc.new_page(width=420, height=540)
            page.insert_text((30, 60), f"Page {i + 1} | Reading sample", fontname="helv")
        sample.write_bytes(doc.tobytes())
    with reader(args.binary, work) as (base, call), sync_playwright() as pw, offline_browser(pw, args.chrome) as browser:
        book, session = import_pdf(call, sample)
        ctx = browser.new_context(viewport=dict(width=1300, height=790))
        p = open_surface(ctx, call, session)
        cdp = ctx.new_cdp_session(p)
        snapshots = []
        for n in (1, 9, 17, 24, 1):
            if snapshots:
                p.locator("#page").fill(str(n))
                p.locator("#page").press("Enter")
                p.locator(f'body[data-page="{n}"]').wait_for()
            p.locator("#rail .thumb canvas").nth(7).wait_for()
            p.locator("article .textLayer").filter(has_text=f"Page {n} |").wait_for()
            counts = p.evaluate("""() => {
                const sizes = selector => [...document.querySelectorAll(selector)]
                    .map(c => [c.width, c.height])
                return {main:sizes('main article canvas'), thumbs:sizes('#rail .thumb canvas')}
            }""")
            assert len(p.workers) == 1 and "pdf.worker" in p.workers[0].url
            assert len(counts["main"]) == 1 and len(counts["thumbs"]) == 8, counts
            assert all(0 < w <= 108 and 0 < h <= 132 for w,h in counts["thumbs"]), counts
            counts.update(page=n, workers=len(p.workers), heap=cdp.send("Runtime.getHeapUsage"))
            snapshots.append(counts)
        with p.workers[0].expect_event("close", timeout=2000):
            p.goto("about:blank")
        deadline = time.monotonic() + 1
        while call("/api/reader/session?session_id=" + session["session_id"])["found"]:
            assert time.monotonic() < deadline
            time.sleep(.02)
        denied(base + "/api/reader/pdf/" + session["session_id"] + "/" + book["book_id"] + "/file")
        ctx.close()
        (args.out_dir / "turns.json").write_text(compact(snapshots), encoding="utf8")
        print("D-02-cache: 24 pages, 3 groups, one worker, eight thumbnails, cold file grant revoked")


def check_compatibility(args, work):
    sys.path.insert(0, str(Path(__file__).parent / 'product'))
    from gen_product_corpus import build_beta, write_epub
    epub, txt, md = (work / name for name in ('book.epub', 'book.txt', 'book.md'))
    write_epub(epub, build_beta(), [], 'reader-012', 'Book', 'Reader')
    txt.write_text('Real text in Reader. A second sentence.\n', encoding='utf-8')
    md.write_text('# Chapter\n\nA Markdown paragraph.\n', encoding='utf-8')
    with reader(args.binary, work) as (base, call):
        book, session = import_pdf(call, TEXT)
        for path in [txt, md, epub]:
            result = call('/api/library/import', path=path.as_posix(), author='Reader', force=False)
            assert result['code'] == 'ok', result
            bid = result['book_id']
            record = call('/api/library/books/' + bid)
            assert record['format'] == path.suffix[1:] and Path(record['managed_path']).read_bytes() == path.read_bytes()
            chapters = call('/api/library/books/' + bid + '/toc')
            assert chapters, record
            first = call('/api/library/chapter?book_id=' + bid + '&number=1')
            assert first['body'], first
            assert not call('/api/reader/pdf/open', book_id=bid, source_hash=record['source_hash'])['ok']
            denied(base + f"/api/reader/pdf/{session['session_id']}/{bid}/file")
            if path == epub:
                old = dict(session_id='epub-legacy', book_id=bid, source_hash=record['source_hash'],
                           engine='foliate-js@3d794195')
                assert call('/api/reader/session', **old)['ok']
                assert not call('/api/reader/pdf/close', session_id=old['session_id'])['ok']
                assert not call('/api/reader/pdf/surface?session_id=' + old['session_id'])['ok']
                denied(base + f"/api/reader/pdf/{old['session_id']}/{book['book_id']}/file")
        assert len(call('/api/library/books')['books']) == 4
        assert call('/api/reader/pdf/close', session_id=session['session_id'])['ok']
        assert call('/api/reader/session?session_id=epub-legacy')['found']
        assert call('/api/library/import', path=TEXT.as_posix(), author='', force=False)['code'] == 'duplicate'
        print('D-04-formats: four formats, actual chapter reads, legacy lease isolation and deduplication')


def check_lifetime(args, work):
    with reader(args.binary, work) as (base, call), sync_playwright() as pw, \
            offline_browser(pw, args.chrome) as browser:
        book, session = import_pdf(call, TEXT)
        second = call('/api/reader/pdf/open', book_id=book['book_id'], source_hash=book['source_hash'])
        ctx = browser.new_context(viewport={'width': 900, 'height': 680})
        p = open_surface(ctx, call, session)
        q = open_surface(ctx, call, second)
        assert len(p.workers) == 1 and len(q.workers) == 1
        assert not (work / 'library/sessions.json').exists()
        old = session['session_id']
        with p.workers[0].expect_event('close', timeout=2000):
            p.goto('about:blank')
        deadline = time.monotonic() + 1
        while call('/api/reader/session?session_id=' + old)['found']:
            assert time.monotonic() < deadline, 'orphaned PDF session'
            time.sleep(.02)
        denied(base + f"/api/reader/pdf/{old}/{book['book_id']}/file")
        assert not call(RANGE, **session, op='position', input=compact(state(session)))['ok']
        assert call('/api/reader/session?session_id=' + second['session_id'])['found']
        q.locator('#next').click()
        q.locator('body[data-page="2"]').wait_for()
        assert len(q.workers) == 1 and not p.workers
        print('D-04: two windows, pagehide, worker destruction, lease isolation, late write refusal')


def check_notes(args, work):
    with reader(args.binary, work) as (_, call):
        book, session = import_pdf(call, TEXT)
    bid = 'book:' + book['book_id']
    policy, cred = book_grant(work, book['book_id'])
    auth = dict(cred=cred, interface_version='notes.fpack/1')
    with pair(args, work, policy, cred) as (_, call, fp), sync_playwright() as pw, \
            offline_browser(pw, args.chrome) as browser:
        ctx = browser.new_context(viewport={'width': 1040, 'height': 720})
        p = open_surface(ctx, call, reopen(call, session))
        errors = []
        p.on('pageerror', lambda err: errors.append(str(err)))
        box = p.locator('.textLayer span').filter(has_text=QUOTE).nth(1).bounding_box()
        x, y = box['x'], box['y'] + box['height'] / 2
        p.mouse.move(x + .5, y)
        p.mouse.down()
        p.mouse.move(x + box['width'] - .5, y, steps=5)
        p.mouse.up()
        assert p.evaluate('getSelection().toString()') == QUOTE
        p.locator('#save').click()
        p.locator('textarea').fill('First PDF note')

        def lose_reply(route):
            # Send the real request and deliberately drop just the response.
            route.fetch()
            route.abort()

        p.route('**/fp/note/capture', lose_reply, times=1)
        p.locator('#submit').click()
        p.locator('#submit').filter(has_text='核对并重试').wait_for()
        p.locator('#close').click()
        p.locator('#notes').click()
        p.locator('nav button').filter(has_text='恢复未确认').click()
        p.locator('#submit').filter(has_text='核对并重试').click()
        p.locator('footer').filter(has_text='已保存').wait_for()
        # Fit-to-page must repaint without erasing the completed action.
        old_canvas = p.locator('article canvas').first.element_handle()
        p.set_viewport_size({'width': 980, 'height': 670})
        p.wait_for_function('old => !old.isConnected', arg=old_canvas)
        assert p.locator('footer').inner_text() == '已保存'
        items = fp('/api/fp/v1/list', **auth, book_id=bid, cursor=0, limit=10)['items']
        assert len(items) == 1 and items[0]['revision'] == 1, items
        nid, source = items[0]['note_id'], items[0]['source']
        assert json.loads(source['locator']['value'])['range']['selection']['occurrence'] == 2
        # A second book can share identical PDF bytes. Its book_id is outside
        # this Notes grant, even for a correctly recomputed range.
        other = call('/api/library/import', path=TEXT.as_posix(), author='Reader', force=True)
        assert other['code'] == 'ok' and other['book_id'] != book['book_id']
        sibling = dict(book_id=other['book_id'], source_hash=book['source_hash'])
        sibling['session_id'] = call('/api/reader/pdf/open', **sibling)['session_id']
        selection = dict(json.loads(source['locator']['value'])['range']['selection'], book_id=other['book_id'])
        allowed_range = call(RANGE, **sibling, op='resolve', input=compact(selection))
        assert allowed_range['ok'], allowed_range
        refusal = call('/api/fp/note/capture', operation_id=secrets.token_hex(16), attempt_id=secrets.token_hex(16),
                       book_id=other['book_id'], text='outside grant', quote=QUOTE, chapter=1,
                       locator=allowed_range['value'], para_ch=0, para_pi=0)
        if isinstance(refusal, str):
            refusal = json.loads(refusal)
        assert refusal['err_code'] == 'permission_denied', refusal
        assert call('/api/reader/pdf/close', session_id=sibling['session_id'])['ok']
        other_view = call('/api/reader/pdf/open', book_id=book['book_id'], source_hash=book['source_hash'])
        q = open_surface(ctx, call, other_view)
        q.locator('#notes').click()
        q.locator('nav .row button').filter(has_text='编辑').click()
        q.locator('textarea').fill('Second window draft')
        p.locator('#notes').click()
        p.locator('nav .row button').filter(has_text='编辑').click()
        p.locator('textarea').fill('Edited PDF note')
        p.locator('#submit').click()
        p.locator('footer').filter(has_text='已保存').wait_for()
        note = fp('/api/fp/v1/get', **auth, note_id=nid)['note']
        assert note['revision'] == 2 and note['body'] == 'Edited PDF note' and note['source'] == source, note
        q.locator('#submit').click()
        q.locator('#feedback').filter(has_text='另一窗口更新').wait_for()
        q.locator('#close').click()
        q.locator('aside').wait_for(state='hidden')
        q.locator('#notes').click()
        q.locator('nav button').filter(has_text='恢复未确认').click()
        expect(q.locator('textarea')).to_have_value('Second window draft', timeout=1000)
        assert fp('/api/fp/v1/get', **auth, note_id=nid)['note'] == note
        q.locator('#discard').click()
        q.locator('aside').wait_for(state='hidden')
        q.close()
        assert not list((work / 'library/fp_drafts').glob('*.json'))
        saved = call('/api/library/export-v2', book_id=book['book_id'], format='json')
        assert saved.get('shared_notes_status') == 'ok', saved
        first_export = Path(saved['path'])
        original_payload = first_export.read_bytes()
        again = call('/api/library/export-v2', book_id=book['book_id'], format='json')
        assert again['ok'] and Path(again['path']) != first_export
        assert first_export.read_bytes() == original_payload
        payload = json.loads(original_payload)
        assert json.loads(Path(again['path']).read_bytes())['shared_notes'] == payload['shared_notes']
        row, = payload['shared_notes']
        assert row['note_id'] == nid and json.loads(row['source']) == source
        params = dict(book_id=book['book_id'], on_conflict='skip')
        def restore():
            return call('/api/library/import-shared', **params, payload=compact(payload),
                        operation_id=secrets.token_hex(16), attempt_id=secrets.token_hex(16))
        result = restore()
        assert result['ok'] and result['items'][0]['status'] in ('duplicate', 'committed'), result
        # A valid range at the other occurrence is still the wrong source
        # for this note. A replace operation may edit the body, not move it.
        params['on_conflict'] = 'replace'
        text = 'AutoReader PDF page 1' + QUOTE * 2 + 'Page 1 has a unique ending.'
        start = text.index(QUOTE)
        end = start + len(QUOTE)
        other_range = dict(json.loads(source['locator']['value'])['range']['selection'],
                           occurrence=1, start=start, end=end, prefix=text[start-12:start],
                           suffix=text[end:end+12])
        resolved = call(RANGE, **reopen(call, session), op='resolve', input=compact(other_range))
        assert resolved['ok'] and resolved['value'] != source['locator']['value']
        for forged in (dict(source, locator=dict(source['locator'], value=resolved['value'])),
                       dict(source, title='Different title'), dict(source, author='Another author'),
                       dict(source, locator=dict(source['locator'], v=99))):
            row['source'] = compact(forged)
            rejected = restore()
            assert not rejected['ok'], rejected
            assert fp('/api/fp/v1/get', **auth, note_id=nid)['note'] == note
        unchanged = fp('/api/fp/v1/get', **auth, note_id=nid)['note']
        assert unchanged == note
        p.locator('#notes').click()
        p.locator('nav .row button').filter(has_text='编辑').click()
        p.once('dialog', lambda dlg: dlg.accept())
        p.locator('#delete').click()
        p.locator('footer').filter(has_text='已移至回收站').wait_for()
        assert not fp('/api/fp/v1/list', **auth, book_id=bid, cursor=0, limit=10)['items']
        assert not errors, errors
        print('D-05: lost reply, receipt, single identity, denied grant, competing draft, edit, export/reimport, version rejection, delete')


def notes_main(args, work, mount_reader=None):
    """Use the actual Notes app and wait for its ordinary PUT /notes/.../result."""
    if not args.notes_ui or any(sha(args.notes_ui / name) != digest for name, digest in NOTES_UI.items()):
        raise SystemExit('PREP_STALE: Notes Vue build')
    if hasattr(args, 'native_reader'):
        book, initial = args.native_reader.open_fixture(work)
    else:
        with reader(args.binary, work) as (_, call):
            book, initial = import_pdf(call, TEXT)
    bid = 'book:' + book['book_id']
    policy, cred = book_grant(work, book['book_id'])
    auth = dict(cred=cred, interface_version='notes.fpack/1')
    start_text = 'PDF note from Reader'
    edited = '笔记主界面改文 · PDF second occurrence'
    evidence = args.out_dir / 'notes-main'
    evidence.mkdir(exist_ok=True)
    # Start the real application as soon as the services are live. The
    # independent Notes browser can initialize alongside it. Close both
    # services before opening the new library process for the cold visit.
    with ExitStack() as resources:
        first = resources.enter_context(ExitStack())
        origin, fp = first.enter_context(notes_service(args, work, policy))
        reader_base, call = first.enter_context(reader(
            args.binary, work, **{'015_NOTES_DAEMON': origin, 'NOTES_FP_CRED': cred}))
        if hasattr(args, 'native_reader'):
            args.native_reader.begin(work, reader_base, call)
        pw = resources.enter_context(sync_playwright())
        browser = resources.enter_context(offline_browser(pw, args.chrome))
        ctx = browser.new_context(viewport=dict(width=1320, height=810))
        with first.pop_all():
            session = reopen(call, initial)
            if mount_reader:
                page = mount_reader(ctx, reader_base, args, book['title'])
            elif hasattr(args, 'native_reader'):
                page = args.native_reader(pw, work, reader_base, call)
            else:
                page = open_surface(ctx, call, session)
            window = getattr(page, "page", page)
            box = page.locator('.textLayer span').filter(has_text=QUOTE).nth(1).bounding_box()
            x, y = box['x'], box['y'] + box['height'] / 2
            window.mouse.move(x + .5, y)
            window.mouse.down()
            window.mouse.move(x + box['width'] - .5, y, steps=5)
            window.mouse.up()
            assert page.evaluate('getSelection().toString()') == QUOTE
            page.locator('#save').click()
            page.locator('textarea').fill(start_text)
            window.screenshot(path=evidence / 'reader-selection.png')
            page.locator('#submit').click()
            try:
                page.locator('footer').filter(has_text='已保存').wait_for()
            except Exception:
                print('PDF feedback:', page.locator('#feedback').text_content(),
                      page.locator('footer').inner_text(), flush=True)
                window.screenshot(path=evidence / 'reader-save-failure.png')
                raise
            original, = fp('/api/fp/v1/list', **auth, book_id=bid, cursor=0, limit=10)['items']
            nid = original['note_id']
            source = original['source']
            assert original['body'] == start_text and original['revision'] == 1
            assert json.loads(source['locator']['value'])['range']['selection']['occurrence'] == 2
            # Mount just the three unchanged precompiled files under the
            # isolated Notes origin. API requests go directly to Notes.
            app = ctx.new_page()
            app.set_default_timeout(2000)
            for name in NOTES_UI:
                url = origin + '/' + ('' if name == 'index.html' else name)
                app.route(url, lambda route, request, path=args.notes_ui / name: route.fulfill(path=path))
            app.goto(origin + '/', wait_until='domcontentloaded')
            editor = app.get_by_placeholder('Start writing...', exact=True)
            try:
                expect(editor).to_have_value(start_text, timeout=1800)
                editor.fill(edited)
                with app.expect_response(lambda r: r.request.method == 'PUT'
                        and r.url.startswith(origin + '/api/notes/') and r.url.endswith('/result')) as save:
                    app.get_by_role('button', name='Save', exact=True).first.click()
                receipt = save.value.json()
                assert save.value.ok and receipt['ok'], receipt
                confirmed = fp('/api/fp/v1/get', **auth, note_id=nid)['note']
                assert confirmed['body'] == edited and confirmed['revision'] == 2 and confirmed['source'] == source
                app.screenshot(path=evidence / 'notes-save.png')
            except Exception:
                try:
                    print('Notes UI:', app.locator('body').inner_text()[:500])
                    app.screenshot(path=evidence / 'notes-failure.png')
                except Exception as capture_error:
                    print('Could not capture Notes error screen:', capture_error)
                raise
            if hasattr(args, 'native_reader'):
                args.native_reader.finish()
            ctx.close()
        cold = browser.new_context(viewport=dict(width=1320, height=810))
        with pair(args, work, policy, cred) as (reader_base, call, fp):
            fresh = reopen(call, session)
            if mount_reader:
                page = mount_reader(cold, reader_base, args, book['title'])
            elif hasattr(args, 'native_reader'):
                page = args.native_reader(pw, work, reader_base, call)
            else:
                page = open_surface(cold, call, fresh)
            window = getattr(page, "page", page)
            page.select_option('#zoom', '1.5')
            page.locator('article canvas[width="630"]').wait_for()
            page.locator('#notes').click()
            page.locator('nav .row button').filter(has_text=edited).click()
            page.locator('footer').filter(has_text=edited).wait_for()
            r = page.evaluate("""() => {
                const [range] = CSS.highlights.get('reader-note')
                return [range.toString(), [...document.querySelectorAll('article .textLayer span')]
                  .indexOf(range.startContainer.parentElement), range.getBoundingClientRect().width]
            }""")
            final, = fp('/api/fp/v1/list', **auth, book_id=bid, cursor=0, limit=10)['items']
            assert final['note_id'] == nid and final['revision'] == 2 and final['source'] == source
            assert final['body'] == edited and r[:2] == [QUOTE, 2] and r[2] > 300, r
            window.screenshot(path=evidence / 'reader-return.png')
            print('D-05-main: Notes editor', nid, 1, '->', final['revision'], r, save.value.url)
            (evidence / 'receipt.json').write_text(compact(dict(
                source=source, start_body=start_text, final_body=edited, note_id=nid, revision=2,
                range=r, ui=NOTES_UI, reader=sha(args.binary), notes=sha(args.notes),
                chrome=sha(args.chrome))), encoding='utf-8')
            if hasattr(args, 'native_reader'):
                args.native_reader.finish()
            cold.close()


CHECKS = {'D-01': check_assets, 'D-01-leases': check_leases, 'D-02-cache': check_cache, 'D-01-bytes': check_file_budget, 'D-02': check_workspace, 'D-02-scan': check_scan,
          'D-03': check_anchors, 'D-04': check_lifetime, 'D-04-formats': check_compatibility,
          'D-05': check_notes, 'D-05-main': notes_main}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('case', choices=CHECKS)
    cli.add_argument('binary', type=Path)
    cli.add_argument('sha256')
    cli.add_argument('--chrome', type=Path)
    cli.add_argument('--notes', type=Path)
    cli.add_argument('--notes-ui', type=Path)
    cli.add_argument('--out-dir', type=Path, required=True)
    args = cli.parse_args()
    started = time.perf_counter()
    try:
        if sha(args.binary) != args.sha256.lower():
            raise SystemExit('PREP_STALE: Reader service')
        if args.case in ('D-02', 'D-02-scan', 'D-02-cache', 'D-04', 'D-05', 'D-05-main') and not args.chrome:
            raise SystemExit('PREP_MISSING: explicit Chromium executable')
        if args.case.startswith('D-05') and (not args.notes or sha(args.notes) != NOTES_HASH):
            raise SystemExit('PREP_STALE: Notes service')
        args.binary = args.binary.resolve()
        args.out_dir.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=args.out_dir) as tmp:
            CHECKS[args.case](args, Path(tmp))
    finally:
        elapsed = time.perf_counter() - started
        print(f'{args.case} elapsed={elapsed:.6f}s')
    if elapsed > 10:
        raise SystemExit('deadline exceeded')
    print('PASS')


if __name__ == '__main__':
    main()
