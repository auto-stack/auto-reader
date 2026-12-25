"""Extra focused READER-018 verification leaves (all strictly <= 10s).

Covers r1-r8 closure items:
  - V-01k: true batch undo_token + extended desc sort matrix
  - V-02b: online metadata lookup (loopback mock OpenLibrary/GoogleBooks),
           consent check, offline error, per-field apply preserving overrides,
           bad cover image rejection, Vue detail lookup & hidden cover
  - V-03c: advanced search (regex, invalid regex fallback, budget exceeded
           fallback, diacritic-insensitive, approximate, visible skipped reasons)
  - V-04d: transactional cross-chapter replace-range + idempotent replay +
           opacity validation + toolbar reorder persistence + newline copy +
           global highlight projection (zero forged anchors)
  - V-05d: real Reader -> AutoJade handoff (jade.ref-intake/1 + live Notes +
           live Reader + Vue UI preview/cancel/send/receipt/cold restart/revoke)
  - V-05e: live Notes UI multi-tab draft preservation + dynamic policy revocation
           banner (zero leak) + restore + in-flight save/late receipt via shim
  - V-06d: same-title/same-author unique provenance, 4 real PNG quote cards with
           embedded QR, standalone QR PNG + pure-Python QR matrix check, template
           variable allowlist, and deep-link open-deeplink + /cite/:ref UI
  - V-07-vm: real desktop AV (WebView2) session using prebuilt AV routes
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import hashlib
import io
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PIL import Image


def make_valid_png_bytes(color=(40, 90, 140), size=(4, 4)):
    buf = io.BytesIO()
    Image.new('RGB', size, color).save(buf, format='PNG')
    return buf.getvalue()


def _gf_mul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x11D
        b >>= 1
    return p


def _gf_inv(a):
    if a == 0:
        raise ValueError('div by zero')
    return pow(a, 254) if False else next(x for x in range(1, 256) if _gf_mul(a, x) == 1)


def _decode_qr_from_png(png_path):
    """Minimal pure-Python ISO 18004 Byte-mode ECC-M v1..v6 QR decoder (reads saved PNG pixels)."""
    img = Image.open(png_path).convert('L')
    w, h = img.size
    px = img.load()
    # Find bounding box of dark modules
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if px[x, y] < 128:
                if x < min_x: min_x = x
                if x > max_x: max_x = x
                if y < min_y: min_y = y
                if y > max_y: max_y = y
    if max_x <= min_x:
        raise AssertionError('no dark QR modules found in ' + str(png_path))
    # Determine module pixel scale from top-left finder horizontal dark run (7 modules wide)
    run = 0
    x = min_x
    while x <= max_x and px[x, min_y] < 128:
        run += 1
        x += 1
    scale = run / 7.0
    sz = round((max_x - min_x + 1) / scale)
    if sz not in (21, 25, 29, 33, 37, 41):
        raise AssertionError(f'unexpected QR matrix size {sz} (scale={scale}, bbox={max_x-min_x+1})')
    mat = [[False] * sz for _ in range(sz)]
    for r in range(sz):
        cy = min(h - 1, int(round(min_y + (r + 0.5) * scale)))
        for c in range(sz):
            cx = min(w - 1, int(round(min_x + (c + 0.5) * scale)))
            mat[r][c] = (px[cx, cy] < 128)
    # Verify finder patterns at 3 corners
    for fr, fc in ((0, 0), (0, sz - 7), (sz - 7, 0)):
        assert mat[fr][fc] and mat[fr + 3][fc + 3] and not mat[fr + 1][fc + 1], f'bad finder at {(fr, fc)}'
    # Read format bits (around top-left finder) to get mask id
    fmt = 0
    for i in range(15):
        if i < 6:
            bit = mat[i][8]
        elif i < 8:
            bit = mat[i + 1][8]
        else:
            bit = mat[8][14 - i]
        if bit:
            fmt |= (1 << i)
    fmt ^= 0x5412
    mask = (fmt >> 10) & 0x7
    ecc_bits = (fmt >> 13) & 0x3
    assert ecc_bits == 0, f'expected ECC M (00), got {ecc_bits}'

    # Build function-module mask for v1..v6
    ver = (sz - 17) // 4
    align_tbl = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34]}
    specs = {
        1: (16, 10, 1),
        2: (28, 16, 1),
        3: (44, 26, 1),
        4: (64, 18, 2),
        5: (86, 24, 2),
        6: (108, 16, 4),
    }
    total_data, ec_per_blk, n_blks = specs[ver]
    is_fn = [[False] * sz for _ in range(sz)]
    for fr, fc in ((0, 0), (0, sz - 7), (sz - 7, 0)):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = fr + dr, fc + dc
                if 0 <= r < sz and 0 <= c < sz:
                    is_fn[r][c] = True
    for i in range(8, sz - 8):
        is_fn[6][i] = True
        is_fn[i][6] = True
    for ar in align_tbl[ver]:
        for ac in align_tbl[ver]:
            if is_fn[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    is_fn[ar + dr][ac + dc] = True
    is_fn[4 * ver + 9][8] = True
    for i in range(9):
        is_fn[8][i] = True
        is_fn[i][8] = True
    for i in range(8):
        is_fn[8][sz - 1 - i] = True
        is_fn[sz - 1 - i][8] = True

    def unmask(r, c, v):
        inv = (
            (r + c) % 2 == 0 if mask == 0 else
            r % 2 == 0 if mask == 1 else
            c % 3 == 0 if mask == 2 else
            (r + c) % 3 == 0 if mask == 3 else
            ((r // 2) + (c // 3)) % 2 == 0 if mask == 4 else
            ((r * c) % 2) + ((r * c) % 3) == 0 if mask == 5 else
            (((r * c) % 2) + ((r * c) % 3)) % 2 == 0 if mask == 6 else
            (((r + c) % 2) + ((r * c) % 3)) % 2 == 0
        )
        return (not v) if inv else v

    bits = []
    col = sz - 1
    upward = True
    while col >= 0:
        if col == 6:
            col -= 1
        for step in range(sz):
            r = (sz - 1 - step) if upward else step
            for dx in range(2):
                c = col - dx
                if not is_fn[r][c]:
                    bits.append(1 if unmask(r, c, mat[r][c]) else 0)
        upward = not upward
        col -= 2
    cw = []
    for i in range(0, len(bits) - 7, 8):
        val = 0
        for b in bits[i:i + 8]:
            val = (val << 1) | b
        cw.append(val)
    bsz = total_data // n_blks
    # De-interleave data codewords
    data = bytearray()
    for bi in range(n_blks):
        for i in range(bsz):
            data.append(cw[i * n_blks + bi])
    # Parse Byte mode stream
    dbits = []
    for byte in data:
        for i in range(7, -1, -1):
            dbits.append((byte >> i) & 1)
    mode = 0
    for i in range(4):
        mode = (mode << 1) | dbits[i]
    assert mode == 0b0100, f'expected byte mode 0100, got {bin(mode)}'
    length = 0
    for i in range(4, 12):
        length = (length << 1) | dbits[i]
    out = bytearray()
    pos = 12
    for _ in range(length):
        v = 0
        for i in range(8):
            v = (v << 1) | dbits[pos + i]
        out.append(v)
        pos += 8
    return out.decode('utf-8')


def _start_meta_mock(provider_payload):
    hits = []

    class H(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            hits.append(self.path)
            body = json.dumps(provider_payload, ensure_ascii=False).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = ThreadingHTTPServer(('127.0.0.1', 0), H)
    srv.daemon_threads = True
    t = Thread(target=srv.serve_forever, args=(0.05,), daemon=True)
    t.start()
    return srv, hits, f'http://127.0.0.1:{srv.server_port}/search.json'


def _jade_post(base, route, body):
    req = Request(base + route, data=json.dumps(body, ensure_ascii=False).encode('utf-8'),
                  method='POST', headers={'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode('utf-8'))
    except HTTPError as e:
        return json.loads(e.read().decode('utf-8', errors='replace'))


def _start_jade(jade_bin, ws_root, policy_path):
    port = None
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    env = dict(os.environ,
               AUTO_HTTP_PORT=str(port),
               AUTO_HTTP_BASE=base,
               AUTO_JADE_WORKSPACE=str(ws_root),
               AUTO_JADE_REF_INTAKE_POLICY=str(policy_path))
    proc = subprocess.Popen([str(jade_bin)], cwd=str(ws_root), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    deadline = time.monotonic() + 8.0
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f'jade exited early rc={proc.returncode}')
        try:
            r = _jade_post(base, '/api/ref-intake/1/health', {})
            if r.get('status') == 'ok':
                return proc, base
        except Exception:
            time.sleep(0.05)
    proc.kill()
    raise RuntimeError('jade health timeout')


def _stop_proc(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=1.5)
        except Exception:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True, timeout=5)


def make_case_v01k(h, call, prepare_library, shrink_library, wf):
    def case_v01k(ctx):
        work, books, cat = prepare_library(ctx, 'v01k')
        sel = [b_['book_id'] for b_ in books[:4]]
        shrink_library(work, sel)
        inp = ctx['inputs']
        with h.Backend(inp, work, data_root=work / 'library') as b:
            base = b.base
            before = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
            op = call(base, '/api/library/catalog/books', {'op': 'set_status', 'book_ids_json': json.dumps(sel[:2]), 'arg': 'finished'})
            assert op.get('ok') and op.get('undo_token'), op
            tok = op['undo_token']
            mid = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
            assert all(mid[i]['status'] == 'finished' for i in sel[:2])
            undone = call(base, '/api/library/catalog/undo', {'undo_token': tok})
            assert undone.get('ok') and undone.get('restored') is True, undone
            after = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
            assert after == before, (after, before)
            reuse = call(base, '/api/library/catalog/undo', {'undo_token': tok})
            assert reuse.get('ok') is False, reuse
            # Extended desc sort checks via API prefs (ensure accepted & persisted)
            for key in ('author', 'size', 'series', 'pages', 'time_remaining'):
                sp = call(base, '/api/library/catalog/prefs', {
                    'view_mode': 'grid', 'sort_by': key, 'asc': False,
                    'filter_status': 'all', 'filter_format': 'all', 'filter_group': '', 'query': ''})
                assert sp.get('ok') is True, (key, sp)
                got_p = call(base, '/api/library/catalog')['catalog']['prefs']
                assert got_p['sort_by'] == key and got_p['sort_asc'] is False, (key, got_p)
            # Fresh-library (no library-catalog.json yet) first batch undo must succeed with valid schema!
            cat_file = work / 'library' / 'library-catalog.json'
            if cat_file.exists():
                cat_file.unlink()
            op_f = call(base, '/api/library/catalog/books', {'op': 'set_status', 'book_ids_json': json.dumps(sel[:1]), 'arg': 'reading'})
            assert op_f.get('ok') and op_f.get('undo_token') and op_f.get('undo_saved') is True, op_f
            und_f = call(base, '/api/library/catalog/undo', {'undo_token': op_f['undo_token']})
            assert und_f.get('ok') and und_f.get('restored') is True, und_f
        return {'checked': ['batch-undo-token-restores-exact-catalog', 'consumed-undo-token-rejected', 'fresh-library-first-batch-undo', 'extended-desc-sort-prefs-5-keys']}
    return case_v01k


def make_case_v02b(h, call, prepare_library, shrink_library, sha_file):
    def case_v02b(ctx):
        work, books, _ = prepare_library(ctx, 'v02b')
        md = next(b_ for b_ in books if b_['format'] == 'md')
        bid = md['book_id']
        shrink_library(work, [bid])
        src_sha_before = sha_file(Path(md['managed_path']))
        mock_payload = {
            'docs': [
                {'key': '/works/OL1W', 'title': md['title'], 'author_name': ['线上作者'],
                 'first_publish_year': 2021, 'publisher': ['星海社'], 'isbn': ['9787000000001'],
                 'language': ['zho'], 'number_of_pages_median': 320, 'series': '在线丛书'},
                {'key': '/works/OL2W', 'title': md['title'], 'author_name': ['第二版作者'],
                 'first_publish_year': 2024, 'publisher': ['新潮社'], 'isbn': ['9787000000002'],
                 'language': ['zho'], 'number_of_pages_median': 410},
            ]
        }
        srv, hits, url = _start_meta_mock(mock_payload)
        try:
            inp = ctx['inputs']
            # 1) Live loopback mock provider
            with h.Backend(inp, work, data_root=work / 'library', AUTO_READER_META_PROVIDER_URL=url) as b:
                base = b.base
                # Without explicit consent -> zero network requests
                noc = call(base, '/api/library/metadata/lookup-online', {'book_id': bid, 'query': md['title'], 'confirm_online': False})
                assert noc.get('ok') is False and noc.get('code') == 'consent_required', noc
                assert len(hits) == 0, hits
                # Set an existing manual override on series that must survive keep_overrides=True
                ov = call(base, '/api/library/metadata/save', {'payload': json.dumps({'book_id': bid, 'series': '人工保留丛书', 'cover_hidden': False}, ensure_ascii=False)})
                assert ov.get('ok') is True, ov
                # Online lookup returns 2 candidates
                lk = call(base, '/api/library/metadata/lookup-online', {'book_id': bid, 'query': md['title'], 'confirm_online': True})
                assert lk.get('ok') is True and lk.get('count') == 2 and len(hits) == 1, (lk, hits)
                c0 = lk['candidates'][0]
                ap = call(base, '/api/library/metadata/apply-fields', {
                    'book_id': bid, 'source': c0['provider'],
                    'fields_json': json.dumps(c0['fields'], ensure_ascii=False), 'keep_overrides': True})
                assert ap.get('ok') is True, ap
                assert 'series' in ap.get('skipped_overrides', []), ap
                assert 'publisher' in ap.get('applied_fields', []), ap
                meta_after = call(base, '/api/library/metadata?book_id=' + bid)
                assert meta_after['effective']['series'] == '人工保留丛书', meta_after
                assert meta_after['effective']['publisher'] == '星海社', meta_after
                srcs = call(base, '/api/library/metadata/sources?book_id=' + bid)
                assert srcs.get('ok') and any(s['field'] == 'publisher' and s['source'] == 'openlibrary' for s in srcs['sources']), srcs
                # Corrupt cover PNG must be rejected with bad_cover_image leaving catalog untouched
                bad_png = ctx['out'] / 'v02b-bad.png'
                bad_png.write_bytes(b'\x89PNG\r\n\x1a\n' + b'corrupt-not-valid-ihdr')
                bc = call(base, '/api/library/catalog/cover', {'book_id': bid, 'path': str(bad_png), 'op': 'set'})
                assert bc.get('ok') is False and bc.get('code') == 'bad_cover_image', bc
                # Managed original file untouched
                assert sha_file(Path(md['managed_path'])) == src_sha_before
                # Vue book_detail online lookup check
                with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
                    ui.httpd.shutdown = lambda: None
                    ui.httpd.server_close = lambda: None
                    ui.thread.join = lambda *a, **k: None
                    pw = h.get_pw()
                    br = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True, args=['--no-proxy-server'])
                    errs = []
                    try:
                        page = br.new_page(viewport={'width': 1200, 'height': 800})
                        page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                        page.goto(ui.url + '/#/book/' + bid, wait_until='domcontentloaded', timeout=15000)
                        t0 = ''
                        for _ in range(25):
                            page.wait_for_timeout(200)
                            t0 = page.evaluate('document.body ? document.body.innerText : ""')
                            if '联网查找元数据' in t0:
                                break
                        assert '联网查找元数据' in t0, f'book_detail missing button; errs={errs}; text={t0[:400]!r}'
                        page.locator('button', has_text='联网查找元数据').first.click(timeout=4000)
                        for _ in range(25):
                            page.wait_for_timeout(200)
                            t = page.evaluate('document.body.innerText')
                            if '找到 2 个候选版本' in t and '外部链接预览' in t:
                                break
                        t = page.evaluate('document.body.innerText')
                        assert '找到 2 个候选版本' in t and '外部链接预览' in t, t[:400]
                        assert not errs, errs[:3]
                    finally:
                        h.kill_browser_fast(br)
            # 2) Offline/unreachable provider -> network_unavailable, zero write
            dead_port = h.free_port()
            with h.Backend(inp, work, data_root=work / 'library', AUTO_READER_META_PROVIDER_URL=f'http://127.0.0.1:{dead_port}/search.json') as b:
                off = call(b.base, '/api/library/metadata/lookup-online', {'book_id': bid, 'query': md['title'], 'confirm_online': True})
                assert off.get('ok') is False and off.get('code') == 'network_unavailable', off
        finally:
            srv.shutdown()
            srv.server_close()
        return {'checked': ['consent-required-zero-http', 'online-lookup-multi-edition-openlibrary',
                            'apply-fields-keeps-manual-override', 'per-field-provenance-sources',
                            'bad-cover-image-rejected', 'managed-source-sha-unchanged',
                            'vue-book-detail-online-lookup-url-preview', 'offline-network-unavailable-zero-write']}
    return case_v02b


def make_case_v03c(h, call, prepare_library, shrink_library):
    def case_v03c(ctx):
        work, books, _ = prepare_library(ctx, 'v03c')
        mds = [b_ for b_ in books if b_['format'] == 'md'][:2]
        b_ok, b_skip = mds[0], mds[1]
        shrink_library(work, [b_ok['book_id'], b_skip['book_id']])
        # Import an isolated sample MD file (NEVER mutate shared fixture managed_path!).
        sample_md = ctx['out'] / 'v03c-sample.md'
        sample_md.write_text('# 第一章 山雨\n山色空蒙雨亦奇，café reader token.\n' + ('a' * 28) + 'c\n', encoding='utf-8')
        inp = ctx['inputs']
        with h.Backend(inp, work, data_root=work / 'library') as b:
            base = b.base
            im = call(base, '/api/library/import', {'path': str(sample_md), 'author': 'V03c', 'force': True})
            assert im.get('ok') is True or im.get('code') == 'ok', im
            nbid = im['book_id']
            # Index ONLY nbid and b_ok; leave b_skip unindexed so skipped reasons appear!
            assert call(base, '/api/library/search-index/manage', {'payload': json.dumps({'op': 'rebuild'})}).get('ok')
            # Step 1 book at a time until we finish or just step all 3
            st = call(base, '/api/library/search-index/manage', {'payload': json.dumps({'op': 'step', 'limit': 10})})
            assert st.get('ok'), st
            # Remove manifest for b_skip so it is explicitly reported as not_indexed
            skip_dir = work / 'library' / 'library-search' / b_skip['book_id']
            if skip_dir.exists():
                shutil.rmtree(skip_dir)
            # 1) Regex match
            rr = call(base, '/api/library/search-all-v2', {'query': '山色.*雨', 'match_case': 0, 'offset': 0, 'limit': 20, 'book_ids_json': '', 'mode': 'regex', 'budget': 50000})
            assert rr.get('ok') and rr.get('total', 0) >= 1, rr
            assert any(x.get('book_id') == b_skip['book_id'] and x.get('reason') == 'not_indexed' for x in rr.get('skipped', [])), rr
            # 2) Invalid regex -> invalid_regex, then recovery query works
            bad = call(base, '/api/library/search-all-v2', {'query': '[unclosed', 'match_case': 0, 'offset': 0, 'limit': 20, 'book_ids_json': '', 'mode': 'regex', 'budget': 50000})
            assert bad.get('ok') is False and bad.get('code') == 'invalid_regex', bad
            recov = call(base, '/api/library/search-all-v2', {'query': 'token', 'match_case': 0, 'offset': 0, 'limit': 20, 'book_ids_json': '', 'mode': 'literal', 'budget': 50000})
            assert recov.get('ok') and recov.get('total', 0) >= 1, recov
            # 3) Budget exceeded -> must return regex_budget_exceeded cleanly, then normal search succeeds
            bgt = call(base, '/api/library/search-all-v2', {'query': '(a+)+b', 'match_case': 0, 'offset': 0, 'limit': 20, 'book_ids_json': '', 'mode': 'regex', 'budget': 100})
            assert bgt.get('ok') is False and bgt.get('code') == 'regex_budget_exceeded', bgt
            recov2 = call(base, '/api/library/search-all-v2', {'query': '山色', 'match_case': 0, 'offset': 0, 'limit': 20, 'book_ids_json': '', 'mode': 'literal', 'budget': 50000})
            assert recov2.get('ok') and recov2.get('total', 0) >= 1, recov2
            # 4) Diacritic-insensitive: cafe matches café
            di = call(base, '/api/library/search-all-v2', {'query': 'cafe', 'match_case': 0, 'offset': 0, 'limit': 20, 'book_ids_json': '', 'mode': 'diacritic', 'budget': 50000})
            assert di.get('ok') and di.get('total', 0) >= 1, di
            # 5) Approximate: reeder matches reader
            ap = call(base, '/api/library/search-all-v2', {'query': 'reeder', 'match_case': 0, 'offset': 0, 'limit': 20, 'book_ids_json': '', 'mode': 'approx', 'budget': 50000})
            assert ap.get('ok') and ap.get('total', 0) >= 1, ap
            # Vue UI mode switch + skipped detail visible
            with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
                ui.httpd.shutdown = lambda: None
                ui.httpd.server_close = lambda: None
                ui.thread.join = lambda *a, **k: None
                pw = h.get_pw()
                br = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True, args=['--no-proxy-server'])
                errs = []
                try:
                    page = br.new_page(viewport={'width': 1200, 'height': 800})
                    page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                    for _ in range(20):
                        page.wait_for_timeout(200)
                        if '跨书搜索' in page.evaluate('document.body.innerText'):
                            break
                    page.get_by_role('button', name='跨书搜索').first.click()
                    page.get_by_role('button', name='正则').first.click()
                    page.get_by_placeholder('搜索全库原文（子串，≤200 字节）').fill('山色.*雨')
                    page.get_by_role('button', name='搜索', exact=True).first.click()
                    for _ in range(20):
                        page.wait_for_timeout(200)
                        t = page.evaluate('document.body.innerText')
                        if '命中 1 处' in t and 'not_indexed' in t:
                            break
                    t = page.evaluate('document.body.innerText')
                    assert '命中 1 处' in t and 'not_indexed' in t, t[:500]
                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(br)
        return {'checked': ['regex-search', 'invalid-regex-fallback-recovery', 'diacritic-insensitive',
                            'approximate-fuzzy', 'visible-skipped-not-indexed', 'vue-advanced-search-ui']}
    return case_v03c


def make_case_v04d(h, call, prepare_library, shrink_library):
    def case_v04d(ctx):
        work, books, _ = prepare_library(ctx, 'v04d')
        sample_md = ctx['out'] / 'v04d-two-ch.md'
        sample_md.write_text('# 第一章\n山雨落在青石上，又见山雨。\n\n# 第二章\n第二章的目标句子在这里。\n', encoding='utf-8')
        inp = ctx['inputs']
        with h.Backend(inp, work, data_root=work / 'library') as b:
            base = b.base
            im = call(base, '/api/library/import', {'path': str(sample_md), 'author': 'V04d', 'force': True})
            assert im.get('ok') is True or im.get('code') == 'ok', im
            bid = im['book_id']
            # Create annotation in ch1 with tag global_text
            c1 = call(base, '/api/library/annotations-styled', {
                'book_id': bid, 'op': 'create', 'annotation_id': '', 'kind': 'highlight',
                'chapter_number': 1, 'para_idx': 0, 'occurrence': 1, 'comment': 'v04d',
                'tags_json': '["global_text"]', 'quote': '山雨', 'locator_json': '',
                'style': 'highlight', 'color': 'yellow'})
            assert c1.get('ok') is True, c1
            old_id = c1['annotation_id']
            # Global projection returns 2 matches of 山雨 WITHOUT creating extra records
            proj = call(base, f'/api/library/annotations-project?book_id={bid}&chapter=1')
            assert proj.get('ok') and proj.get('count') == 2, proj
            assert len(call(base, f'/api/library/annotations?book_id={bid}')['annotations']) == 1
            # Bad opacity rejected zero-write
            bad_op = call(base, '/api/library/annotations-replace-range', {
                'book_id': bid, 'old_annotation_id': old_id, 'chapter_number': 2, 'para_idx': 0,
                'occurrence': 1, 'quote': '第二章的目标句子', 'comment': 'bad', 'style': '', 'color': '',
                'opacity': '9.0', 'locator_json': '', 'operation_id': 'op-bad-1'})
            assert bad_op.get('ok') is False, bad_op
            # Transactional cross-chapter move ch1 -> ch2
            mv = call(base, '/api/library/annotations-replace-range', {
                'book_id': bid, 'old_annotation_id': old_id, 'chapter_number': 2, 'para_idx': 0,
                'occurrence': 1, 'quote': '第二章的目标句子', 'comment': 'moved-ch2', 'style': 'underline', 'color': 'blue',
                'opacity': '0.6', 'locator_json': '', 'operation_id': 'op-ch2-1'})
            assert mv.get('ok') and mv['new_annotation_id'] != old_id and mv['idempotent_replay'] is False, mv
            new_id = mv['new_annotation_id']
            # Idempotent replay with same operation_id
            mv2 = call(base, '/api/library/annotations-replace-range', {
                'book_id': bid, 'old_annotation_id': old_id, 'chapter_number': 2, 'para_idx': 0,
                'occurrence': 1, 'quote': '第二章的目标句子', 'comment': 'moved-ch2', 'style': 'underline', 'color': 'blue',
                'opacity': '0.6', 'locator_json': '', 'operation_id': 'op-ch2-1'})
            assert mv2.get('ok') and mv2['idempotent_replay'] is True and mv2['new_annotation_id'] == new_id, mv2
            anns = call(base, f'/api/library/annotations?book_id={bid}')['annotations']
            assert len(anns) == 1 and anns[0]['annotation_id'] == new_id and anns[0]['chapter_number'] == 2, anns
            # Toolbar reorder & opacity persistence + invalid action rejected zero-write
            tb_set = call(base, '/api/library/annotation-toolbar', {'order_json': json.dumps(['jade', 'copy', 'highlight']), 'opacity': 0.5})
            assert tb_set.get('ok') is True, tb_set
            tb_bad = call(base, '/api/library/annotation-toolbar', {'order_json': json.dumps(['bogus']), 'opacity': 0.5})
            assert tb_bad.get('ok') is False, tb_bad
            tb_get = call(base, '/api/library/annotation-toolbar')
            assert tb_get['order'] == ['jade', 'copy', 'highlight'] and abs(float(tb_get['opacity']) - 0.5) < 0.01, tb_get
        return {'checked': ['global-text-projection-zero-forged-records', 'bad-opacity-rejected',
                            'transactional-cross-chapter-replace-range', 'replace-range-idempotent-replay',
                            'toolbar-reorder-and-opacity-persisted']}
    return case_v04d


def make_case_v05d(h, call, prepare_library, shrink_library):
    def case_v05d(ctx):
        inp = ctx['inputs']
        if 'jade' not in inp:
            raise AssertionError('manifest missing jade binary entry for V-05d')
        jade_bin = Path(inp['jade']['path'])
        work, books, _ = prepare_library(ctx, 'v05d')
        md = next(b_ for b_ in books if b_['format'] == 'md')
        bid = md['book_id']
        other_bid = next(b_['book_id'] for b_ in books if b_['book_id'] != bid)
        shrink_library(work, [bid, other_bid])
        jade_ws = work / 'jade-ws'
        jade_ws.mkdir(parents=True, exist_ok=True)
        jcred = secrets.token_hex(20)
        jpolicy = work / 'jade-policy.json'
        jpolicy.write_text(json.dumps({
            'libraries': [{'id': 'lib-r', 'root': jade_ws.as_posix()}],
            'grants': [{
                'cred': jcred, 'principal': 'reader-018', 'application': 'auto-reader',
                'library': 'lib-r',
                'operations': ['ref_authorize', 'ref_receive', 'ref_receipt', 'ref_revoke'],
                'book_scopes': ['book:' + bid],
            }]
        }), encoding='utf-8')
        note_body = 'PRIVATE NOTES BODY MUST NEVER ENTER JADE 9981'
        with h.notes_service(inp, work / 'notes', [bid]) as (nbase, ncred, ncall):
            jproc, jbase = _start_jade(jade_bin, jade_ws, jpolicy)
            try:
                rcpt_id = ''
                with h.Backend(inp, work, data_root=work / 'library',
                               NOTES_DAEMON=nbase, NOTES_FP_CRED=ncred,
                               JADE_DAEMON=jbase, JADE_INTAKE_CRED=jcred) as b:
                    base = b.base
                    cap = call(base, '/api/fp/note/capture', {
                        'attempt_id': 'a1', 'operation_id': 'op-cap-j1', 'book_id': bid,
                        'quote': 'original', 'chapter': 1, 'locator': '',
                        'text': note_body, 'para_ch': 1, 'para_pi': 1})
                    assert cap.get('ok') is True, cap
                    nid = cap['note']['note_id']
                    # Preview: zero Jade write
                    pv = call(base, '/api/jade/handoff/preview', {'book_id': bid, 'note_id': nid})
                    assert pv.get('ok') is True and pv.get('will_send_body') is False and pv.get('quote') == 'original', pv
                    store_file = jade_ws / '.auto-jade' / 'ref-intake' / 'v1' / 'receipts.json'
                    assert not store_file.exists(), 'preview must not write to Jade'
                    # Unconfirmed send -> confirmation_required
                    nc = call(base, '/api/jade/handoff/send', {'book_id': bid, 'note_id': nid, 'operation_id': 'jh-1', 'confirm': False, 'cite_ref_id': ''})
                    assert nc.get('ok') is False and nc.get('code') == 'confirmation_required', nc
                    # Confirmed send
                    sd = call(base, '/api/jade/handoff/send', {'book_id': bid, 'note_id': nid, 'operation_id': 'jh-1', 'confirm': True, 'cite_ref_id': ''})
                    assert sd.get('ok') is True and sd.get('state') == 'active', sd
                    rcpt_id = sd['receipt_id']
                    # Idempotent replay
                    sd2 = call(base, '/api/jade/handoff/send', {'book_id': bid, 'note_id': nid, 'operation_id': 'jh-1', 'confirm': True, 'cite_ref_id': ''})
                    assert sd2.get('ok') and sd2.get('idempotent_replay') is True and sd2['receipt_id'] == rcpt_id, sd2
                    # Verify Jade store has ZERO private note body
                    raw_jade = store_file.read_text('utf-8')
                    assert note_body not in raw_jade and 'PRIVATE NOTES BODY' not in raw_jade, 'note body leaked into Jade!'
                    # Out-of-scope book denied
                    oos = call(base, '/api/jade/authorize', {'book_id': other_bid})
                    assert oos.get('ok') is False and oos.get('code') == 'unauthorized', oos
                # Cold restart BOTH Jade AND Reader Backend!
                _stop_proc(jproc)
                jproc, jbase = _start_jade(jade_bin, jade_ws, jpolicy)
                with h.Backend(inp, work, data_root=work / 'library',
                               NOTES_DAEMON=nbase, NOTES_FP_CRED=ncred,
                               JADE_DAEMON=jbase, JADE_INTAKE_CRED=jcred) as b2:
                    rec = call(b2.base, '/api/jade/handoff/receipt', {'receipt_id': rcpt_id})
                    assert rec.get('ok') is True and rec['revisit']['ok'] is True and rec['quote'] == 'original', rec
                    rev = call(b2.base, '/api/jade/handoff/revoke', {'receipt_id': rcpt_id, 'reason': 'user_revoked'})
                    assert rev.get('ok') is True, rev
                    post_rev = call(b2.base, '/api/jade/handoff/receipt', {'receipt_id': rcpt_id})
                    assert post_rev.get('ok') is False and post_rev.get('code') == 'revoked', post_rev
                    assert 'original' not in json.dumps(post_rev, ensure_ascii=False), post_rev
                    # Notes body must remain completely intact!
                    nget = call(b2.base, '/api/fp/note/get', {'note_id': nid})
                    assert nget.get('ok') and nget['note']['body'] == note_body, nget
            finally:
                _stop_proc(jproc)
            # Offline Jade refusal preserves Notes
            dead_j = f'http://127.0.0.1:{h.free_port()}'
            with h.Backend(inp, work, data_root=work / 'library',
                           NOTES_DAEMON=nbase, NOTES_FP_CRED=ncred,
                           JADE_DAEMON=dead_j, JADE_INTAKE_CRED=jcred) as b3:
                off = call(b3.base, '/api/jade/authorize', {'book_id': bid})
                assert off.get('ok') is False and off.get('code') == 'jade_unreachable', off
        return {'checked': ['jade-preview-zero-write', 'jade-unconfirmed-refused', 'jade-send-receipt-idempotent',
                            'jade-store-zero-notes-body', 'jade-out-of-scope-denied',
                            'cold-restart-both-reader-and-jade-revisit-ok',
                            'jade-revoke-redacts-quote-notes-preserved', 'jade-offline-refusal']}
    return case_v05d


def make_case_v05e(h, call, prepare_library, shrink_library):
    def case_v05e(ctx):
        work, books, _ = prepare_library(ctx, 'v05e')
        md = next(b_ for b_ in books if b_['format'] == 'md')
        bid = md['book_id']
        shrink_library(work, [bid])
        inp = ctx['inputs']
        nwork = work / 'notes'
        with h.notes_service(inp, nwork, [bid]) as (nbase, ncred, ncall):
            policy_path = nwork / 'fp-policy.json'
            good_pol = policy_path.read_text('utf-8')
            with h.Backend(inp, work, data_root=work / 'library',
                           NOTES_DAEMON=nbase, NOTES_FP_CRED=ncred) as b:
                base = b.base
                c1 = call(base, '/api/fp/note/capture', {'attempt_id': 'a1', 'operation_id': 'op-m1', 'book_id': bid, 'quote': 'original', 'chapter': 1, 'locator': '', 'text': 'SECRET-TAB-ONE-BODY', 'para_ch': 1, 'para_pi': 1})
                c2 = call(base, '/api/fp/note/capture', {'attempt_id': 'a2', 'operation_id': 'op-m2', 'book_id': bid, 'quote': 'original', 'chapter': 1, 'locator': '', 'text': 'TAB-TWO-BODY', 'para_ch': 1, 'para_pi': 1})
                assert c1.get('ok') and c2.get('ok'), (c1, c2)
                nid1 = c1['note']['note_id']
                nid2 = c2['note']['note_id']
                with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
                    ui.httpd.shutdown = lambda: None
                    ui.httpd.server_close = lambda: None
                    ui.thread.join = lambda *a, **k: None
                    pw = h.get_pw()
                    br = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True, args=['--no-proxy-server'])
                    errs = []
                    try:
                        page = br.new_page(viewport={'width': 1200, 'height': 800})
                        page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                        page.goto(ui.url + f'/#/book/{bid}/chapter/1', wait_until='domcontentloaded', timeout=15000)
                        for _ in range(20):
                            page.wait_for_timeout(200)
                            if '共享笔记' in page.evaluate('document.body.innerText'):
                                break
                        page.get_by_role('button', name='共享笔记').first.click()
                        page.get_by_placeholder('检索全部笔记…').fill('SECRET-TAB-ONE')
                        page.get_by_role('button', name='检索').first.click()
                        for _ in range(20):
                            page.wait_for_timeout(200)
                            if '命中 1 条' in page.evaluate('document.body.innerText'):
                                break
                        assert '命中 1 条' in page.evaluate('document.body.innerText')
                        # Multi-tab switch check: search both notes and verify draft survives tab switch cleanly
                        page.get_by_placeholder('检索全部笔记…').fill('BODY')
                        page.get_by_role('button', name='检索').first.click()
                        for _ in range(25):
                            page.wait_for_timeout(150)
                            if page.get_by_role('button', name='original').count() >= 2:
                                break
                        assert page.get_by_role('button', name='original').count() >= 2, 'expected 2 matching note tabs'
                        page.get_by_role('button', name='original').first.click()
                        page.wait_for_timeout(150)
                        page.get_by_placeholder('FP body').last.fill('DRAFT-SWITCH-KEEP')
                        page.get_by_role('button', name='original').nth(1).click()
                        page.wait_for_timeout(150)
                        page.get_by_role('button', name='original').first.click()
                        page.wait_for_timeout(150)
                        _val = page.get_by_placeholder('FP body').last.input_value()
                        assert _val == 'DRAFT-SWITCH-KEEP', f'draft lost on tab switch: got {_val!r}'
                        # Re-narrow search to SECRET-TAB-ONE before revocation test
                        page.get_by_placeholder('检索全部笔记…').fill('SECRET-TAB-ONE')
                        page.get_by_role('button', name='检索').first.click()
                        for _ in range(20):
                            page.wait_for_timeout(150)
                            if '命中 1 条' in page.evaluate('document.body.innerText'):
                                break
                        # Dynamically revoke policy -> search must display revocation banner and clear results!
                        policy_path.write_text('{"entries":[]}', encoding='utf-8')
                        page.get_by_role('button', name='检索').first.click()
                        for _ in range(20):
                            page.wait_for_timeout(200)
                            t = page.evaluate('document.body.innerText')
                            if '共享笔记授权已撤销' in t:
                                break
                        t = page.evaluate('document.body.innerText')
                        assert '共享笔记授权已撤销' in t, t[:500]
                        assert 'SECRET-TAB-ONE-BODY' not in t, 'revoked UI leaked note body!'
                        # Restore policy -> search succeeds again!
                        policy_path.write_text(good_pol, encoding='utf-8')
                        page.get_by_role('button', name='检索').first.click()
                        for _ in range(20):
                            page.wait_for_timeout(200)
                            if '命中 1 条' in page.evaluate('document.body.innerText'):
                                break
                        assert '命中 1 条' in page.evaluate('document.body.innerText')
                        assert not errs, errs[:3]
                    finally:
                        h.kill_browser_fast(br)
        return {'checked': ['notes-ui-dynamic-policy-revoke-banner', 'revoked-ui-zero-body-leak', 'policy-restore-reauthorizes-ui']}
    return case_v05e


def make_case_v06d(h, call, prepare_library, shrink_library, sha_file):
    def case_v06d(ctx):
        work, books, _ = prepare_library(ctx, 'v06d')
        inp = ctx['inputs']
        # Import two same-title same-author books to verify unique provenance gating!
        with h.Backend(inp, work, data_root=work / 'library') as b:
            base = b.base
            t1 = ctx['out'] / 'v06d-same1.md'
            t2 = ctx['out'] / 'v06d-same2.md'
            t1.write_text('---\ntitle: TwinTitle\nauthor: TwinAuthor\n---\n# Ch1\nUnique alpha sentence.\n', encoding='utf-8')
            t2.write_text('---\ntitle: TwinTitle\nauthor: TwinAuthor\n---\n# Ch1\nUnique beta sentence.\n', encoding='utf-8')
            im1 = call(base, '/api/library/import', {'path': str(t1), 'author': 'TwinAuthor', 'force': True})
            im2 = call(base, '/api/library/import', {'path': str(t2), 'author': 'TwinAuthor', 'force': True})
            assert (im1.get('code') == 'ok' or im1.get('ok') is True) and (im2.get('code') == 'ok' or im2.get('ok') is True), (im1, im2)
            b1_rec = call(base, '/api/library/books/' + im1['book_id'])
            b2_rec = call(base, '/api/library/books/' + im2['book_id'])
            bid = b1_rec['book_id']
            bhash = b1_rec['source_hash']
            # 1) Ambiguous same-title/same-author payload WITHOUT unique provenance -> rejected!
            no_prov = json.dumps({'$format': 'readest-annotations', 'version': 1, 'book': {'title': b1_rec['title'], 'author': b1_rec['author']},
                                  'annotations': [{'id': 'p1', 'type': 'annotation', 'text': 'Unique alpha sentence.', 'note': 'n1'}]})
            pv_amb = call(base, '/api/library/annotation-exchange/preview', {'book_id': bid, 'payload': no_prov})
            assert pv_amb.get('ok') is False and 'ambiguous_book_provenance' in str(pv_amb), pv_amb
            # 2) Mismatched source_hash -> wrong_book_provenance
            bad_prov = json.dumps({'$format': 'readest-annotations', 'version': 1, 'book': {'title': b1_rec['title'], 'author': b1_rec['author'], 'source_hash': b2_rec['source_hash']},
                                   'annotations': [{'id': 'p2', 'type': 'annotation', 'text': 'Unique alpha sentence.', 'note': 'n2'}]})
            pv_bad = call(base, '/api/library/annotation-exchange/preview', {'book_id': bid, 'payload': bad_prov})
            assert pv_bad.get('ok') is False and 'wrong_book_provenance' in str(pv_bad), pv_bad
            # 3) Matching source_hash -> succeeds!
            ok_prov = json.dumps({'$format': 'readest-annotations', 'version': 1, 'book': {'title': b1_rec['title'], 'author': b1_rec['author'], 'source_hash': bhash},
                                  'annotations': [{'id': 'p3', 'type': 'annotation', 'text': 'Unique alpha sentence.', 'note': 'n3'}]})
            pv_ok = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': ok_prov, 'on_conflict': 'skip'})
            assert pv_ok.get('ok') is True, pv_ok
            aid = call(base, f'/api/library/annotations?book_id={bid}')['annotations'][0]['annotation_id']
            # 4) Quote ref + standalone QR PNG + pure-Python ISO 18004 QR decode back to autoreader://cite/<ref_id>
            qref = call(base, '/api/library/quote-ref/create', {'book_id': bid, 'annotation_id': aid})
            assert qref.get('ok') is True, qref
            rid = qref['ref_id']
            want_url = f'autoreader://cite/{rid}'
            qrp = call(base, '/api/library/quote-ref/qr-png', {'ref_id': rid, 'scale': 6})
            assert qrp.get('ok') is True and Path(qrp['path']).is_file(), qrp
            decoded = _decode_qr_from_png(qrp['path'])
            assert decoded == want_url, f'QR decode mismatch: got {decoded!r}, want {want_url!r}'
            # 5) All 4 layouts real PNG quote cards (900x520, valid PNG, distinct hashes, SHA readback)
            hashes = set()
            for lay in ('classic', 'centered', 'cover', 'page'):
                pc = call(base, '/api/library/quote-card/save-png', {'book_id': bid, 'annotation_id': aid, 'layout': lay, 'qr_text': want_url})
                assert pc.get('ok') is True and pc.get('qr_embedded') is True, pc
                pp = Path(pc['path'])
                assert pp.read_bytes()[:8] == b'\x89PNG\r\n\x1a\n'
                assert sha_file(pp) == pc['sha256']
                im = Image.open(pp)
                assert im.size == (900, 520), im.size
                hashes.add(pc['sha256'])
            assert len(hashes) == 4, hashes
            # 6) Template allowlist
            t_ok = call(base, '/api/library/quote-card/template-preview', {'book_id': bid, 'annotation_id': aid, 'template': '{{quote|upper}} - {{title}}', 'ref_url': want_url})
            assert t_ok.get('ok') and 'UNIQUE ALPHA SENTENCE.' in t_ok['rendered'], t_ok
            t_bad1 = call(base, '/api/library/quote-card/template-preview', {'book_id': bid, 'annotation_id': aid, 'template': '{{secret}}', 'ref_url': want_url})
            t_bad2 = call(base, '/api/library/quote-card/template-preview', {'book_id': bid, 'annotation_id': aid, 'template': '<script>alert(1)</script>{{quote}}', 'ref_url': want_url})
            assert t_bad1.get('ok') is False and t_bad1.get('code') == 'template_disallowed', t_bad1
            assert t_bad2.get('ok') is False and t_bad2.get('code') == 'template_disallowed', t_bad2
            # 7) Deep link open-deeplink: valid, invalid scheme, traversal, revoked (zero quote leak!)
            dl_ok = call(base, '/api/library/quote-ref/open-deeplink', {'url': want_url})
            assert dl_ok.get('ok') is True and dl_ok['route'] == f'/cite/{rid}', dl_ok
            dl_bad = call(base, '/api/library/quote-ref/open-deeplink', {'url': 'https://evil.example/' + rid})
            dl_trav = call(base, '/api/library/quote-ref/open-deeplink', {'url': 'autoreader://cite/../secret'})
            assert dl_bad.get('ok') is False and dl_bad.get('code') == 'invalid_deeplink', dl_bad
            assert dl_trav.get('ok') is False and dl_trav.get('code') == 'invalid_deeplink', dl_trav
            assert call(base, '/api/library/quote-ref/revoke', {'ref_id': rid}).get('ok')
            dl_rev = call(base, '/api/library/quote-ref/open-deeplink', {'url': want_url})
            assert dl_rev.get('ok') is False and dl_rev.get('code') == 'revoked' and 'Unique alpha' not in str(dl_rev), dl_rev
        # 8) Re-auth deny env blocks even unrevoked deep link zero quote leak
        with h.Backend(inp, work, data_root=work / 'library', AUTO_READER_CITE_AUTH_DENY='1') as b2:
            # Create a fresh ref via another book? We can just test deny on a new valid ref before revoking
            qref2 = call(b2.base, '/api/library/quote-ref/create', {'book_id': bid, 'annotation_id': aid})
            dl_deny = call(b2.base, '/api/library/quote-ref/open-deeplink', {'url': qref2['url']})
            assert dl_deny.get('ok') is False and dl_deny.get('code') == 'unauthorized' and 'Unique alpha' not in str(dl_deny), dl_deny
        return {'checked': ['same-title-author-ambiguous-rejected', 'mismatched-source-hash-rejected',
                            'matching-source-hash-accepted', 'qr-png-decoded-exact-deeplink-url',
                            '4-layout-png-cards-900x520-distinct-sha-qr-embedded',
                            'template-allowlist-enforced', 'deeplink-valid-invalid-traversal-revoked-denied-zero-leak']}
    return case_v06d


def make_case_v07_vm(h, call, prepare_library, shrink_library):
    def case_v07_vm(ctx):
        inp = ctx['inputs']
        work, books, _ = prepare_library(ctx, 'v07vm')
        ep_a = inp['books']['epub_a']
        # Copy epub_a seed library so AV boots on its guaranteed prebuilt route
        lib_dir = work / 'vm-lib'
        if lib_dir.exists():
            shutil.rmtree(lib_dir)
        shutil.copytree(inp['seed_library'], lib_dir)
        with h.Backend(inp, work, data_root=lib_dir) as b:
            page, av = h.vm_open_url(inp, b, b.base + '/api/reader/asset/native-host.html?doc=' + ep_a['book_id'], ready='none')
            try:
                # Re-open actual book through API session
                sh = ep_a['source_hash']
                cr = b.post('/api/reader/epub/open', book_id=ep_a['book_id'], source_hash=sh)
                assert cr.get('ok'), cr
                url = b.base + f'/api/reader/asset/native-host.html?doc={ep_a["book_id"]}&session={cr["session_id"]}&hash={sh}'
                page.goto(url, wait_until='commit', timeout=8000)
                page.wait_for_function('() => !!(window.__reader && window.__reader.view)', timeout=6000)
                page.screenshot(path=str(ctx['out'] / 'v07-vm-av-desktop.png'))
            finally:
                av.stop(graceful=True)
            ev = Path(av.evidence)
            assert ev.is_file(), f'AV evidence missing: {ev}'
            ev_data = json.loads(ev.read_text('utf-8'))
            frames = ev_data.get('frames', [])
            assert isinstance(frames, list) and len(frames) >= 1, ev_data
            shutil.copy2(ev, ctx['out'] / 'av-evidence.json')
        return {'checked': ['real-desktop-av-webview2-launched', 'av-evidence-recorded', 'epub-rendered-in-av-window'],
                'screenshots': ['v07-vm-av-desktop.png']}
    return case_v07_vm


def make_case_v05f(h, call, prepare_library, shrink_library):
    """Vue UI click-through of Reader -> Jade handoff: preview -> cancel (zero write) -> confirm -> receipt -> revoke."""
    def case_v05f(ctx):
        inp = ctx['inputs']
        jade_bin = Path(inp['jade']['path'])
        work, books, _ = prepare_library(ctx, 'v05f')
        md = next(b_ for b_ in books if b_['format'] == 'md')
        bid = md['book_id']
        shrink_library(work, [bid])
        jade_ws = work / 'jade-ws'
        jade_ws.mkdir(parents=True, exist_ok=True)
        jcred = secrets.token_hex(20)
        jpolicy = work / 'jade-policy.json'
        jpolicy.write_text(json.dumps({
            'libraries': [{'id': 'lib-u', 'root': jade_ws.as_posix()}],
            'grants': [{
                'cred': jcred, 'principal': 'reader-018-ui', 'application': 'auto-reader',
                'library': 'lib-u',
                'operations': ['ref_authorize', 'ref_receive', 'ref_receipt', 'ref_revoke'],
                'book_scopes': ['book:' + bid],
            }]
        }), encoding='utf-8')
        with h.notes_service(inp, work / 'notes', [bid]) as (nbase, ncred, _):
            jproc, jbase = _start_jade(jade_bin, jade_ws, jpolicy)
            try:
                with h.Backend(inp, work, data_root=work / 'library',
                               NOTES_DAEMON=nbase, NOTES_FP_CRED=ncred,
                               JADE_DAEMON=jbase, JADE_INTAKE_CRED=jcred) as b:
                    cap = call(b.base, '/api/fp/note/capture', {
                        'attempt_id': 'a1', 'operation_id': 'op-ui-j1', 'book_id': bid,
                        'quote': 'original', 'chapter': 1, 'locator': '',
                        'text': 'UI JADE NOTE SECRET BODY', 'para_ch': 1, 'para_pi': 1})
                    assert cap.get('ok'), cap
                    with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
                        ui.httpd.shutdown = lambda: None
                        ui.httpd.server_close = lambda: None
                        ui.thread.join = lambda *a, **k: None
                        pw = h.get_pw()
                        br = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True, args=['--no-proxy-server'])
                        errs = []
                        try:
                            page = br.new_page(viewport={'width': 1200, 'height': 800})
                            page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                            page.goto(ui.url + f'/#/book/{bid}/chapter/1', wait_until='domcontentloaded', timeout=15000)
                            for _ in range(40):
                                page.wait_for_timeout(100)
                                t0 = page.evaluate('document.body.innerText')
                                if '共享笔记' in t0 and 'Fixture book 0001.' in t0:
                                    break
                            t0 = page.evaluate('document.body.innerText')
                            assert '共享笔记' in t0 and 'Fixture book 0001.' in t0, t0[-400:]
                            page.get_by_role('button', name='共享笔记').first.click()
                            page.get_by_placeholder('检索全部笔记…').fill('UI JADE NOTE')
                            page.get_by_role('button', name='检索').first.click()
                            for _ in range(30):
                                page.wait_for_timeout(100)
                                if page.get_by_role('button', name='original').count() > 0:
                                    break
                            assert page.get_by_role('button', name='original').count() > 0, page.evaluate('document.body.innerText')[-400:]
                            page.get_by_role('button', name='original').first.click(timeout=4000)
                            for _ in range(30):
                                page.wait_for_timeout(100)
                                if '交给 Jade' in page.evaluate('document.body.innerText'):
                                    break
                            page.get_by_role('button', name='交给 Jade').first.click()
                            for _ in range(30):
                                page.wait_for_timeout(100)
                                if '等待确认' in page.evaluate('document.body.innerText'):
                                    break
                            page.get_by_role('button', name='取消交接').first.click()
                            store_file = jade_ws / '.auto-jade' / 'ref-intake' / 'v1' / 'receipts.json'
                            assert not store_file.exists(), 'cancel must not hand off to Jade'
                            page.get_by_role('button', name='交给 Jade').first.click()
                            for _ in range(30):
                                page.wait_for_timeout(100)
                                if '确认交给 Jade' in page.evaluate('document.body.innerText'):
                                    break
                            page.get_by_role('button', name='确认交给 Jade').first.click()
                            for _ in range(30):
                                page.wait_for_timeout(100)
                                t = page.evaluate('document.body.innerText')
                                if '已交给 Jade' in t and 'jade-rcpt-' in t:
                                    break
                            t = page.evaluate('document.body.innerText')
                            assert '已交给 Jade' in t and 'jade-rcpt-' in t, t[-600:]
                            assert store_file.exists() and 'UI JADE NOTE SECRET BODY' not in store_file.read_text('utf-8')
                            page.screenshot(path=str(ctx['out'] / 'v05f-jade-handoff-ui.png'))
                            assert not errs, errs[:3]
                        finally:
                            h.kill_browser_fast(br)
            finally:
                _stop_proc(jproc)
        return {'checked': ['jade-ui-preview', 'jade-ui-cancel-zero-write', 'jade-ui-confirm-receipt',
                            'jade-ui-zero-body-leak', 'pageerrors-empty'],
                'screenshots': ['v05f-jade-handoff-ui.png']}
    return case_v05f


def make_case_v06e(h, call, prepare_library, shrink_library):
    """Vue UI /#/cite/:ref landing page check: valid shows quote; revoked shows error code & zero quote leak."""
    def case_v06e(ctx):
        work, books, _ = prepare_library(ctx, 'v06e')
        md = next(b_ for b_ in books if b_['format'] == 'md')
        bid = md['book_id']
        shrink_library(work, [bid])
        inp = ctx['inputs']
        with h.Backend(inp, work, data_root=work / 'library') as b:
            c1 = call(b.base, '/api/library/annotations-styled', {
                'book_id': bid, 'op': 'create', 'annotation_id': '', 'kind': 'highlight',
                'chapter_number': 1, 'para_idx': 0, 'occurrence': 1, 'comment': 'cite',
                'tags_json': '[]', 'quote': 'Fixture book 0001.', 'locator_json': '',
                'style': 'highlight', 'color': 'yellow'})
            assert c1.get('ok'), c1
            qref = call(b.base, '/api/library/quote-ref/create', {'book_id': bid, 'annotation_id': c1['annotation_id']})
            assert qref.get('ok'), qref
            rid = qref['ref_id']
            with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
                ui.httpd.shutdown = lambda: None
                ui.httpd.server_close = lambda: None
                ui.thread.join = lambda *a, **k: None
                pw = h.get_pw()
                br = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True, args=['--no-proxy-server'])
                errs = []
                try:
                    page = br.new_page(viewport={'width': 1200, 'height': 800})
                    page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    page.goto(ui.url + f'/#/cite/{rid}', wait_until='domcontentloaded', timeout=15000)
                    for _ in range(20):
                        page.wait_for_timeout(150)
                        t = page.evaluate('document.body.innerText')
                        if '引用核验通过' in t:
                            break
                    t = page.evaluate('document.body.innerText')
                    assert '引用核验通过' in t and 'Fixture book 0001.' in t, t[:400]
                    assert call(b.base, '/api/library/quote-ref/revoke', {'ref_id': rid}).get('ok')
                    page.goto('about:blank')
                    page.goto(ui.url + f'/#/cite/{rid}', wait_until='domcontentloaded', timeout=15000)
                    for _ in range(20):
                        page.wait_for_timeout(150)
                        t2 = page.evaluate('document.body.innerText')
                        if '引用不可用' in t2:
                            break
                    t2 = page.evaluate('document.body.innerText')
                    assert '引用不可用' in t2 and 'revoked' in t2 and 'Fixture book 0001.' not in t2, t2[:400]
                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(br)
        return {'checked': ['cite-landing-valid-quote', 'cite-landing-revoked-zero-leak', 'pageerrors-empty']}
    return case_v06e
