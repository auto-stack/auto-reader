"""012. Drive one PDF task in the prebuilt Vue product with isolated live services."""
import argparse
import json
from pathlib import Path
import secrets
import tempfile
import time

from playwright.sync_api import expect, sync_playwright
from verify_pdf_product import open_pdf
from pdf_workspace import ASSETS, NOTES_HASH, QUOTE, TEXT, compact, import_pdf, pair, reader, sha


def select_quote(frame, index):
    box = frame.locator('.textLayer span').filter(has_text=QUOTE).nth(index).bounding_box()
    mouse = frame.page.mouse
    x, y = box['x'], box['y'] + box['height'] / 2
    mouse.move(x + .5, y)
    mouse.down()
    mouse.move(x + box['width'] - .5, y, steps=5)
    mouse.up()
    assert frame.evaluate('getSelection().toString()') == QUOTE
    frame.locator('#save').click()
    frame.locator('textarea').wait_for()
    assert frame.evaluate("CSS.highlights.get('reader-preview')?.size") == 1


def save(frame, index):
    select_quote(frame, index)
    frame.locator('textarea').fill('PDF note ' + str(index + 1))
    frame.locator('#submit').click()
    frame.locator('aside').wait_for(state='hidden')
    frame.locator('footer').filter(has_text='已保存').wait_for()
    assert not frame.evaluate("CSS.highlights.has('reader-preview')")


def check_ranges(frame):
    # The host disallows eval. Poll the two real highlighted ranges directly.
    deadline = time.monotonic() + 2
    while frame.evaluate("() => CSS.highlights.get('reader-note')?.size") != 2:
        if time.monotonic() >= deadline:
            raise AssertionError('Expected both saved ranges in the PDF text layer')
        frame.wait_for_timeout(20)
    ranges = frame.evaluate("""() => {
        const spans = [...document.querySelectorAll('article .textLayer span')]
        return [...CSS.highlights.get('reader-note')].map(r =>
            [spans.indexOf(r.startContainer.parentElement), r.toString(), r.getBoundingClientRect().top])
    }""")
    assert sorted(r[:2] for r in ranges) == [[1, QUOTE], [2, QUOTE]], ranges
    assert abs(ranges[0][2] - ranges[1][2]) > 15, ranges
    return ranges


def check_exchange(frame, notes, work):
    save(frame, 1)
    original, = notes()
    nid = original['note_id']
    frame.locator('#notes').click()
    frame.get_by_text('导出与回导', exact=True).click()
    frame.get_by_role('button', name='导出 JSON').click()
    summary = frame.locator('#transferStatus')
    expect(summary).to_contain_text('已导出 1 条', timeout=2000)
    path = Path(frame.locator('#importPath').input_value())
    assert path.resolve().is_relative_to(work.resolve())
    payload = json.loads(path.read_bytes())
    row, = payload['shared_notes']
    assert row['note_id'] == nid and json.loads(row['source']) == original['source']
    button = frame.get_by_role('button', name='回导 JSON')
    button.click()
    receipt = frame.locator('#receipts li')
    expect(receipt).to_have_text(nid + ' · 内容相同', timeout=2000)
    assert notes() == [original]
    # Mutate only a copy of the export. The UI must surface the rejected row.
    source = json.loads(row['source'])
    source['locator']['v'] = 99
    row['source'] = compact(source)
    invalid = work / 'wrong-version.json'
    invalid.write_text(compact(payload), encoding='utf-8')
    frame.locator('#importPath').fill(str(invalid))
    button.click()
    expect(receipt).to_contain_text(nid + ' · 来源或内容无效', timeout=2000)
    assert notes() == [original]
    return dict(note_id=nid, source=original['source'], rejected=receipt.inner_text())


def run(args, work):
    with reader(args.binary, work) as (_, call):
        book, _ = import_pdf(call, TEXT)
    bid = 'book:' + book['book_id']
    cred = secrets.token_hex(32)
    policy = work / 'policy.json'
    (work / 'notes').mkdir()
    policy.write_text(compact(dict(entries=[dict(
        cred=cred, principal='reader-012', book_scopes=[bid],
        operations=['capture', 'read', 'list_by_book', 'receipt', 'import'])])), encoding='utf8')
    with sync_playwright() as pw, pw.chromium.launch(executable_path=args.chrome, args=[
            '--disable-gpu', '--no-proxy-server', '--disable-background-networking',
            '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']) as browser:
        def mount():
            ctx = browser.new_context(viewport=dict(width=1040, height=780))
            return ctx, open_pdf(ctx, base, args, book['title'])

        def notes():
            return fp('/api/fp/v1/list', interface_version='notes.fpack/1', cred=cred,
                      book_id=bid, cursor=0, limit=10)['items']

        with pair(args, work, policy, cred) as (base, _, fp):
            ctx, frame = mount()
            if args.case == 'exchange':
                evidence = check_exchange(frame, notes, work)
                frame.page.screenshot(path=args.out_dir / 'pdf-exchange.png')
                ctx.close()
                return evidence
            select_quote(frame, 1)
            frame.locator('#close').click()
            frame.locator('aside').wait_for(state='hidden')
            assert not frame.evaluate("CSS.highlights.has('reader-preview') || CSS.highlights.has('reader-note')")
            assert not notes()
            save(frame, 0)
            save(frame, 1)
            check_ranges(frame)
            frame.select_option('#zoom', '1.5')
            frame.locator('article canvas[width="630"]').wait_for()
            check_ranges(frame)
            original = notes()
            assert len(original) == 2
            assert sorted(json.loads(row['source']['locator']['value'])['range']['selection']['occurrence']
                          for row in original) == [1, 2]
            ctx.close()
        with pair(args, work, policy, cred) as (base, _, fp):
            ctx, frame = mount()
            ranges = check_ranges(frame)
            assert notes() == original
            frame.page.screenshot(path=args.out_dir / 'pdf-highlights.png')
            ctx.close()
            return dict(ranges=ranges, ids=[row['note_id'] for row in original])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('case', choices=('highlights', 'exchange'))
    cli.add_argument('binary', type=Path)
    cli.add_argument('sha256')
    for option in ('chrome', 'ui', 'notes', 'out-dir'):
        cli.add_argument('--' + option, type=Path, required=True)
    args = cli.parse_args()
    start = time.perf_counter()
    try:
        if sha(args.binary) != args.sha256.lower() or sha(args.notes) != NOTES_HASH:
            raise SystemExit('PREP_STALE: service')
        args.assets = json.loads(args.ui.with_suffix('.json').read_bytes())
        if not args.assets or any(sha(args.ui / k) != digest for k, digest in args.assets.items()):
            raise SystemExit('PREP_STALE: Reader UI')
        host = json.loads((ASSETS / 'manifest.json').read_bytes())['files']
        hashes = {k: sha(ASSETS / k) for k in ('pdf-host.js', 'pdf-host.css', 'pdf-host.html')}
        assert all(host[k] == digest for k, digest in hashes.items())
        args.errors = []
        args.out_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out_dir) as tmp:
            evidence = run(args, Path(tmp))
        assert not args.errors, args.errors
        evidence.update(host=hashes, reader=args.sha256, notes=NOTES_HASH,
                        chrome=sha(args.chrome), ui=sha(args.ui.with_suffix('.json')))
        (args.out_dir / ('pdf-' + args.case + '.json')).write_text(compact(evidence), encoding='utf-8')
    finally:
        elapsed = time.perf_counter() - start
        print(f'{args.case} elapsed={elapsed:.6f}s')
    if elapsed > 10:
        raise SystemExit('deadline exceeded')
    print('PASS')


if __name__ == '__main__':
    main()
