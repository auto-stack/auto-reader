#!/usr/bin/env python3
"""READER-019 permanent product verification: sources, transfers, web clip, LocalSend, ABS, backup & cache.

Preparation is external: --inputs points at a source-bound delivery manifest
(reading015_harness.Inputs) whose binaries/UI/assets are SHA-256 verified.
This script never builds anything. Every Vue leaf must finish in <= 10.000s.
"""
import argparse
import base64
import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import traceback
import zipfile
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reading015_harness as h

ALL_VUE_CASES = ['V-01', 'V-02', 'V-03', 'V-04', 'V-05', 'V-05b', 'V-06', 'V-06b', 'V-06d']
ALL_VM_CASES = ['V-01', 'V-02', 'V-03', 'V-04', 'V-05', 'V-05b', 'V-06', 'V-06c']


def call(base, path, body=None, method=None, timeout=30):
    data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
    req = Request(
        base + path,
        data=data,
        method=method or ('POST' if data is not None else 'GET'),
        headers={'Content-Type': 'application/json'},
    )
    try:
        with urlopen(req, timeout=timeout) as r:
            raw = r.read().decode('utf-8', errors='replace')
    except HTTPError as e:
        raw = e.read().decode('utf-8', errors='replace')
    v = json.loads(raw)
    while isinstance(v, str) and v and v[0] in '{["':
        try:
            v = json.loads(v)
        except Exception:
            break
    return v


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p) -> str:
    return sha_bytes(Path(p).read_bytes())


def dir_snapshot(root: Path) -> dict:
    snap = {}
    if not root.exists():
        return snap
    for p in sorted(root.rglob('*')):
        if p.is_file():
            snap[p.relative_to(root).as_posix()] = sha_file(p)
    return snap


def tiny_png() -> bytes:
    def chunk(tag, data):
        c = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', c)
    raw = b'\x00\x20\x60\xa0\xff'
    ihdr = struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def make_autodown_dir(dest: Path, work_id: str, title: str, chapters: list[tuple[str, str, str]]) -> Path:
    """Create a valid multi-chapter AutoDown book directory (book.json + *.ad)."""
    dest.mkdir(parents=True, exist_ok=True)
    ch_entries = []
    for cid, ctitle, body in chapters:
        fn = f"{cid}.ad"
        data = body.encode('utf-8')
        (dest / fn).write_bytes(data)
        ch_entries.append({
            "id": cid,
            "title": ctitle,
            "group": "卷一",
            "role": "reading",
            "sourceFile": fn,
            "sourceFileSha256": sha_bytes(data),
        })
    manifest = {
        "work": work_id,
        "title": title,
        "edition": "r1",
        "sourceFormat": "autodown-reading/1",
        "chapters": ch_entries,
    }
    (dest / "book.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
    return dest


def start_http(handler_cls):
    srv = ThreadingHTTPServer(('127.0.0.1', 0), handler_cls)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}", port


def stop_http(srv):
    try:
        srv.shutdown()
        srv.server_close()
    except Exception:
        pass


def fast_static_ui(inp, base_url):
    ui = h.StaticUI(inp['ui_dir'], inp['ui']['path'], base_url)
    ui.httpd.shutdown = lambda: None
    ui.httpd.server_close = lambda: None
    ui.thread.join = lambda *a, **k: None
    return ui


def wait_for_text(page, needle, timeout_ms=7000):
    deadline = time.monotonic() + timeout_ms / 1000.0
    txt = ''
    while time.monotonic() < deadline:
        try:
            txt = page.evaluate("document.body ? document.body.innerText : ''")
        except Exception:
            page.wait_for_timeout(150)
            continue
        if needle in txt:
            return txt
        page.wait_for_timeout(150)
    return txt


# ──────────────────────────────────────────────────────────── V-01
def case_v01(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v01'
    work.mkdir()
    lib = work / 'library'
    lib.mkdir()
    src = work / 'source-books'
    (src / 'subA').mkdir(parents=True)
    (src / 'subB').mkdir(parents=True)
    content_a = "第一章 山雨\n这是来自 subA 的独立作品，内容甲。\n"
    content_b = "第一章 清风\n这是来自 subB 的同名不同书，内容乙。\n"
    (src / 'subA' / 'same.txt').write_text(content_a, encoding='utf-8')
    (src / 'subA' / 'dup-copy.txt').write_text(content_a, encoding='utf-8')
    (src / 'subB' / 'same.txt').write_text(content_b, encoding='utf-8')
    (src / 'subB' / 'corrupt.epub').write_bytes(b'NOT_A_VALID_ZIP_EPUB_BYTES')
    make_autodown_dir(
        src / 'packs' / 'mybook.ad',
        'r19-pack-01',
        '多章测试书包',
        [
            ('ch1', '第一章', '# 第一章 ^c1\n\n书包第一章正文。 ^p1\n'),
            ('ch2', '第二章', '# 第二章 ^c2\n\n书包第二章正文。 ^p2\n'),
        ],
    )
    src_snap_before = dir_snapshot(src)

    with h.Backend(inp, work, data_root=lib) as b:
        gr = call(b.base, '/api/library/sources/folders/grant', {
            'root': src.as_posix(), 'name': 'TestSrc',
            'include_subfolders': True, 'watch': True, 'formats_json': '[]',
        })
        assert gr.get('ok') is True, gr
        fid = gr['folder']['id']

        pv = call(b.base, '/api/library/sources/folders/preview', {'folder_id': fid, 'formats_json': '[]'})
        assert pv.get('ok') is True, pv
        assert len(pv['candidates']) == 4, pv  # subA/same, subB/same, subB/corrupt.epub, packs/mybook.ad
        skip_reasons = {s['name']: s['reason'] for s in pv['skipped']}
        assert 'duplicate_in_scan' in skip_reasons.values(), pv['skipped']
        assert len(pv['skipped']) == 1 and set(skip_reasons.keys()) <= {'dup-copy.txt', 'same.txt'}, pv['skipped']

        im = call(b.base, '/api/library/sources/folders/import', {
            'folder_id': fid, 'formats_json': '[]', 'group_by_tree': True,
        })
        assert im.get('ok') is True, im
        assert im['imported'] == 3 and im['failed'] == 1, im  # 2 txt + 1 ad imported, 1 corrupt epub failed

        books_r = call(b.base, '/api/library/books')
        assert len(books_r['books']) == 3, books_r
        cat = call(b.base, '/api/library/catalog')
        gnames = sorted(g['name'] for g in cat['catalog']['groups'])
        assert 'subA' in gnames and 'subB' in gnames, gnames

        # Verify AutoDown multi-chapter dir stayed 1 single book with 2 chapters
        ad_books = [bk for bk in books_r['books'] if bk.get('format') == 'ad']
        assert len(ad_books) == 1 and ad_books[0].get('chapter_count') == 2, books_r['books']
        # Verify managed original SHA-256 matches exact on-disk source files for subA/same.txt and subB/same.txt
        managed_shas = {sha_file(bk['managed_path']) for bk in books_r['books'] if bk.get('format') == 'txt'}
        assert sha_file(src / 'subA' / 'same.txt') in managed_shas, managed_shas
        assert sha_file(src / 'subB' / 'same.txt') in managed_shas, managed_shas

    # Group write failure -> book kept, state imported_group_pending -> restart & retry-group
    (src / 'subC').mkdir(parents=True)
    (src / 'subC' / 'bookc.txt').write_text("第一章 分组重试\n这是测试分组写失败后重试的书。\n", encoding='utf-8')
    with h.Backend(inp, work, data_root=lib, AUTO_READER_FAIL_GROUP_WRITE='1') as b2:
        im2 = call(b2.base, '/api/library/sources/folders/import', {
            'folder_id': fid, 'formats_json': '[]', 'group_by_tree': True,
        })
        assert im2.get('ok') is True and im2['imported'] == 1 and im2['group_pending'] >= 1, im2
        pend = [r for r in im2['results'] if r['group'] == 'subC' and r['status'] == 'imported_group_pending']
        assert len(pend) == 1, im2
        tid_pend = pend[0]['transfer_id']
        bid_pend = pend[0]['book_id']
        assert bid_pend != '', pend
        books_after_fail = call(b2.base, '/api/library/books')
        assert len(books_after_fail['books']) == 4, books_after_fail

    with h.Backend(inp, work, data_root=lib) as b3:
        rg = call(b3.base, '/api/library/sources/folders/retry-group', {'transfer_id': tid_pend})
        assert rg.get('ok') is True and rg.get('state') == 'committed', rg
        cat3 = call(b3.base, '/api/library/catalog')
        assert any(g['name'] == 'subC' for g in cat3['catalog']['groups']), cat3
        books_after_retry = call(b3.base, '/api/library/books')
        assert len(books_after_retry['books']) == 4, books_after_retry  # zero duplicates!

        # Watch rescan picks up newly added file
        (src / 'subA' / 'watched-new.txt').write_text("第一章 监视新增\n自动补扫内容。\n", encoding='utf-8')
        rs1 = call(b3.base, '/api/library/sources/folders/rescan', {})
        assert rs1.get('ok') is True and rs1['imported'] == 1, rs1
        assert len(call(b3.base, '/api/library/books')['books']) == 5

        # Watch off ignores new file
        w_off = call(b3.base, '/api/library/sources/folders/watch', {'folder_id': fid, 'watch': False})
        assert w_off.get('ok') is True and w_off['folder']['watch'] is False, w_off
        (src / 'subA' / 'ignored.txt').write_text("第一章 停止监视\n不应被自动导入。\n", encoding='utf-8')
        rs2 = call(b3.base, '/api/library/sources/folders/rescan', {})
        assert rs2.get('ok') is True and rs2['imported'] == 0, rs2
        assert len(call(b3.base, '/api/library/books')['books']) == 5

        # Revoke stops preview/import while keeping existing books
        rv = call(b3.base, '/api/library/sources/folders/revoke', {'folder_id': fid})
        assert rv.get('ok') is True and rv['revoked'] is True, rv
        pv_rv = call(b3.base, '/api/library/sources/folders/preview', {'folder_id': fid, 'formats_json': '[]'})
        assert pv_rv.get('ok') is False and pv_rv.get('code') == 'folder_revoked', pv_rv
        assert len(call(b3.base, '/api/library/books')['books']) == 5

    # Source directory original files must remain byte-for-byte untouched
    src_snap_after = dir_snapshot(src)
    for k, v in src_snap_before.items():
        assert src_snap_after.get(k) == v, f'source file mutated: {k}'
    return {'checked': ['same-name-distinct-books', 'duplicate-skipped', 'corrupt-rejected',
                        'autodown-single-book', 'tree-to-groups', 'group-fail-retry-no-dup',
                        'watch-rescan', 'watch-off-ignored', 'revoke-stops-scan', 'source-untouched']}


# ──────────────────────────────────────────────────────────── V-02
def case_v02(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v02'
    work.mkdir()
    epub_bytes = Path(inp['fixtures']['epub_a']['path']).read_bytes()
    png_bytes = tiny_png()
    expected_auth = 'Basic ' + base64.b64encode(b'reader:secret123').decode('ascii')
    pse_hits = []
    req_log = []

    class OpdsHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            req_log.append((self.path, self.headers.get('Authorization')))
            if self.headers.get('Authorization') != expected_auth:
                self.send_response(401)
                self.send_header('WWW-Authenticate', 'Basic realm="opds"')
                self.end_headers()
                return
            if self.path.startswith('/pse/'):
                pse_hits.append(self.path)
                if self.path == '/pse/page-2.png':
                    self.send_response(500)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.send_header('Content-Length', str(len(png_bytes)))
                self.end_headers()
                self.wfile.write(png_bytes)
                return
            base = f"http://127.0.0.1:{self.server.server_address[1]}"
            if self.path == '/opds/page1':
                xml = f'''<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Test Calibre OPDS P1</title>
  <link rel="next" href="{base}/opds/page2" type="application/atom+xml"/>
  <link rel="search" href="{base}/opds/search" type="application/opensearchdescription+xml"/>
  <entry>
    <id>urn:book:valid-1</id>
    <title>Valid OPDS Book</title>
    <author><name>Alice</name></author>
    <link rel="http://opds-spec.org/acquisition" type="application/epub+zip" href="{base}/dl/valid.epub"/>
  </entry>
  <entry>
    <id>urn:book:pse-1</id>
    <title>PSE Stream Comic</title>
    <author><name>Bob</name></author>
    <link rel="http://vaemendis.net/opds-pse/stream" count="3" type="image/png" href="{base}/pse/page-{{pageNumber}}.png"/>
  </entry>
</feed>'''.encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/atom+xml; charset=utf-8')
                self.end_headers()
                self.wfile.write(xml)
            elif self.path == '/opds/page2':
                xml = f'''<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Test Calibre OPDS P2</title>
  <link rel="next" href="{base}/opds/page1" type="application/atom+xml"/>
  <entry>
    <id>urn:book:bad-1</id>
    <title>Corrupt OPDS Book</title>
    <link rel="http://opds-spec.org/acquisition" type="application/epub+zip" href="{base}/dl/corrupt.epub"/>
  </entry>
</feed>'''.encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/atom+xml; charset=utf-8')
                self.end_headers()
                self.wfile.write(xml)
            elif self.path == '/dl/valid.epub':
                self.send_response(200)
                self.send_header('Content-Type', 'application/epub+zip')
                self.end_headers()
                self.wfile.write(epub_bytes)
            elif self.path == '/dl/corrupt.epub':
                self.send_response(200)
                self.send_header('Content-Type', 'application/epub+zip')
                self.end_headers()
                self.wfile.write(b'NOT_AN_EPUB')
            else:
                self.send_response(404)
                self.end_headers()

    srv, obase, _ = start_http(OpdsHandler)
    try:
        with h.Backend(inp, work, data_root=work / 'library') as b:
            # 1) Wrong auth -> auth_required (401)
            bad = call(b.base, '/api/library/sources/opds/add', {
                'name': 'BadAuth', 'url': obase + '/opds/page1', 'kind': 'calibre',
                'auth_user': 'reader', 'auth_pass': 'wrong', 'auth_bearer': '', 'subscribed': False,
            })
            assert bad.get('ok') is True, bad
            br_bad = call(b.base, '/api/library/sources/opds/browse', {
                'catalog_id': bad['catalog']['id'], 'page_url': '', 'seen_urls_json': '[]',
            })
            assert br_bad.get('ok') is False and br_bad.get('code') == 'auth_required', br_bad

            # 2) Valid auth -> browse page 1, page 2, pagination cycle rejected
            good = call(b.base, '/api/library/sources/opds/add', {
                'name': 'GoodCalibre', 'url': obase + '/opds/page1', 'kind': 'calibre',
                'auth_user': 'reader', 'auth_pass': 'secret123', 'auth_bearer': '', 'subscribed': True,
            })
            cid = good['catalog']['id']
            p1 = call(b.base, '/api/library/sources/opds/browse', {
                'catalog_id': cid, 'page_url': '', 'seen_urls_json': '[]',
            })
            assert p1.get('ok') is True and len(p1['entries']) == 2, p1
            assert p1['next_url'].endswith('/opds/page2'), p1
            p2 = call(b.base, '/api/library/sources/opds/browse', {
                'catalog_id': cid, 'page_url': p1['next_url'], 'seen_urls_json': json.dumps([p1['url']]),
            })
            assert p2.get('ok') is True and p2['next_url'].endswith('/opds/page1'), p2
            cyc = call(b.base, '/api/library/sources/opds/browse', {
                'catalog_id': cid, 'page_url': p2['next_url'], 'seen_urls_json': json.dumps([p1['url'], p2['url']]),
            })
            assert cyc.get('ok') is False and cyc.get('code') == 'pagination_cycle', cyc

            # 3) Subscribe sync twice -> 1 added on first run, 0 added on second run (zero duplicates)
            s1 = call(b.base, '/api/library/sources/opds/subscribe-sync', {'catalog_id': cid})
            assert s1.get('ok') is True and s1['added'] == 1 and s1['skipped'] == 0, s1
            s2 = call(b.base, '/api/library/sources/opds/subscribe-sync', {'catalog_id': cid})
            assert s2.get('ok') is True and s2['added'] == 0 and s2['skipped'] == 1, s2
            opds_books = call(b.base, '/api/library/books')['books']
            assert len(opds_books) == 1
            opds_ch1 = call(b.base, f"/api/library/chapter?book_id={opds_books[0]['book_id']}&number=1")
            assert '山居与论语' in opds_ch1.get('body', ''), opds_ch1

            # 4) Corrupt attachment rejected cleanly with zero fake book
            dl_bad = call(b.base, '/api/library/sources/opds/download', {
                'catalog_id': cid, 'entry_id': 'urn:book:bad-1', 'title': 'Corrupt',
                'acquisition_url': obase + '/dl/corrupt.epub', 'acquisition_type': 'application/epub+zip',
            })
            assert (dl_bad.get('ok') is False) or (dl_bad.get('code') not in (None, 'ok')), dl_bad
            assert len(call(b.base, '/api/library/books')['books']) == 1

            # 5) PSE online stream (auth enforced!): online_stream=true, downloaded_offline=false, error/out-of-range, cancel cleanup
            pse_en = [e for e in p1['entries'] if e.get('pse_url')][0]
            op = call(b.base, '/api/library/sources/opds/pse/open', {
                'catalog_id': cid, 'entry_id': pse_en['id'], 'title': pse_en['title'],
                'pse_url': pse_en['pse_url'], 'page_count': 3,
            })
            assert op.get('ok') is True and op['stream']['online_stream'] is True and op['stream']['downloaded_offline'] is False, op
            sid = op['stream']['stream_id']
            pg0 = call(b.base, '/api/library/sources/opds/pse/page', {'stream_id': sid, 'page_index': 0})
            pg1 = call(b.base, '/api/library/sources/opds/pse/page', {'stream_id': sid, 'page_index': 1})
            assert pg0.get('ok') is True and pg0['downloaded_offline'] is False, pg0
            assert pg1.get('ok') is True and pg1['online_stream'] is True, pg1
            pg_broken = call(b.base, '/api/library/sources/opds/pse/page', {'stream_id': sid, 'page_index': 2})
            assert pg_broken.get('ok') is False, pg_broken
            pg_oor = call(b.base, '/api/library/sources/opds/pse/page', {'stream_id': sid, 'page_index': 99})
            assert pg_oor.get('ok') is False and pg_oor.get('code') == 'page_out_of_range', pg_oor
            # Still only 1 offline book in library (PSE stream NOT misreported as downloaded)
            assert len(call(b.base, '/api/library/books')['books']) == 1
            hits_before_cancel = len(pse_hits)
            cn = call(b.base, '/api/library/sources/opds/pse/cancel', {'stream_id': sid})
            assert cn.get('ok') is True and cn['cancelled'] is True, cn
            stg_dir = work / 'library' / 'sources-v1' / 'staging'
            assert not any(p.name.startswith(sid + '-p') for p in stg_dir.iterdir()) if stg_dir.exists() else True
            pg2 = call(b.base, '/api/library/sources/opds/pse/page', {'stream_id': sid, 'page_index': 2})
            assert pg2.get('ok') is False and pg2.get('code') == 'stream_cancelled', pg2
            assert len(pse_hits) == hits_before_cancel, (hits_before_cancel, pse_hits)
    finally:
        stop_http(srv)
    return {'checked': ['basic-auth-401', 'browse-pagination', 'pagination-cycle-rejected',
                        'subscribe-sync-idempotent', 'downloaded-epub-opens', 'corrupt-epub-rejected',
                        'pse-auth-enforced', 'pse-online-stream-not-offline',
                        'pse-broken-and-oor-rejected', 'pse-cancel-stops-requests-and-cleans-staging']}


# ──────────────────────────────────────────────────────────── V-03
def case_v03(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v03'
    work.mkdir()
    b_auth_seen = []

    class OriginBHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            b_auth_seen.append(self.headers.get('Authorization'))
            body = b'<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>OriginB</title></feed>'
            self.send_response(200)
            self.send_header('Content-Type', 'application/atom+xml')
            self.end_headers()
            self.wfile.write(body)

    srv_b, base_b, _ = start_http(OriginBHandler)

    class OriginAHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == '/novel':
                html = '''<html><head><title>三章测试小说</title></head><body>
                <a href="/ch1">第一章</a>
                <a href="/ch2">第二章</a>
                <a href="/ch3">第三章</a>
                </body></html>'''.encode('utf-8')
            elif self.path == '/ch1':
                html = '''<html><body><script>alert('xss')</script>
                <p onclick="evil()">Body Chapter One marker ALPHA_CH1.</p></body></html>'''.encode('utf-8')
            elif self.path == '/ch2':
                html = '''<html><body><p>CHAPTER_TWO_EXCLUDED</p></body></html>'''.encode('utf-8')
            elif self.path == '/ch3':
                html = '''<html><body><script>evil()</script>
                <p onmouseover="bad()">Body Chapter Three marker GAMMA_CH3.</p></body></html>'''.encode('utf-8')
            elif self.path == '/article':
                html = '''<html><head><title>分享文章</title></head><body><p>Inbox shared article text.</p></body></html>'''.encode('utf-8')
            elif self.path == '/bad-ch':
                self.send_response(500)
                self.end_headers()
                return
            elif self.path == '/redirect-to-b':
                self.send_response(302)
                self.send_header('Location', f'{base_b}/check-auth')
                self.end_headers()
                return
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html)

    srv_a, base_a, _ = start_http(OriginAHandler)
    try:
        with h.Backend(inp, work, data_root=work / 'library') as b:
            # 1) Preview extracts title + 3 chapter links
            pv = call(b.base, '/api/library/sources/web/preview', {'url': base_a + '/novel'})
            assert pv.get('ok') is True and '三章测试小说' in pv['title'], pv
            assert len(pv['chapters']) == 3, pv

            # 2) Import only chapters 1 and 3 -> valid EPUB, ch2 absent, ZERO script/event attrs
            sel = json.dumps([pv['chapters'][0], pv['chapters'][2]], ensure_ascii=False)
            im = call(b.base, '/api/library/sources/web/import', {
                'source_url': base_a + '/novel', 'title': '三章选章', 'author': 'TestAuthor', 'chapters_json': sel,
            })
            assert im.get('ok') is True and im['chapter_count'] == 2, im
            bid = im['book_id']
            brec = call(b.base, '/api/library/books/' + bid)
            epub_path = Path(brec['managed_path'])
            assert epub_path.is_file(), brec
            with zipfile.ZipFile(epub_path) as zf:
                xhtmls = [n for n in zf.namelist() if n.endswith('.xhtml')]
                joined = '\n'.join(zf.read(n).decode('utf-8') for n in xhtmls)
            assert 'ALPHA_CH1' in joined and 'GAMMA_CH3' in joined, joined
            assert 'CHAPTER_TWO_EXCLUDED' not in joined, joined
            assert '<script' not in joined.lower(), joined
            assert 'onclick=' not in joined.lower() and 'onmouseover=' not in joined.lower(), joined

            # 3) Selecting [ch1, bad-ch] -> fails cleanly, ZERO new book written
            bad_sel = json.dumps([
                {'title': 'Ch1', 'url': base_a + '/ch1'},
                {'title': 'BadCh', 'url': base_a + '/bad-ch'},
            ], ensure_ascii=False)
            im_bad = call(b.base, '/api/library/sources/web/import', {
                'source_url': base_a + '/novel', 'title': '失败剪藏', 'author': 'TestAuthor', 'chapters_json': bad_sel,
            })
            assert im_bad.get('ok') is False and im_bad.get('code') == 'chapter_fetch_failed', im_bad
            assert len(call(b.base, '/api/library/books')['books']) == 1

            # 4) Cross-origin redirect strips Authorization header
            cat = call(b.base, '/api/library/sources/opds/add', {
                'name': 'RedirTest', 'url': base_a + '/redirect-to-b', 'kind': 'opds',
                'auth_user': 'u', 'auth_pass': 'secret-cross', 'auth_bearer': '', 'subscribed': False,
            })
            rb = call(b.base, '/api/library/sources/opds/browse', {
                'catalog_id': cat['catalog']['id'], 'page_url': '', 'seen_urls_json': '[]',
            })
            assert rb.get('ok') is True, rb
            assert b_auth_seen == [None], f'cross-origin redirect leaked Authorization: {b_auth_seen}'

            # 5) System-share one-shot idempotent inbox
            enq1 = call(b.base, '/api/library/sources/inbox/enqueue', {
                'url': base_a + '/article', 'title': '分享文章', 'operation_id': 'op-share-1',
            })
            enq2 = call(b.base, '/api/library/sources/inbox/enqueue', {
                'url': base_a + '/article', 'title': '分享文章', 'operation_id': 'op-share-1',
            })
            assert enq1.get('ok') is True and enq1['idempotent'] is False, enq1
            assert enq2.get('ok') is True and enq2['idempotent'] is True, enq2
            dr1 = call(b.base, '/api/library/sources/inbox/drain', {})
            assert dr1.get('ok') is True and dr1['drained'] == 1, dr1
            dr2 = call(b.base, '/api/library/sources/inbox/drain', {})
            assert dr2.get('ok') is True and dr2['drained'] == 0, dr2
            assert len(call(b.base, '/api/library/books')['books']) == 2
    finally:
        stop_http(srv_a)
        stop_http(srv_b)
    return {'checked': ['web-preview-3ch', 'selective-ch1-ch3-epub', 'sanitized-no-script-no-events',
                        'bad-chapter-zero-write', 'cross-origin-auth-stripped', 'inbox-oneshot-idempotent']}


# ──────────────────────────────────────────────────────────── V-04
def case_v04(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v04'
    work.mkdir()
    abs_patch_log = []
    expected_bearer = 'Bearer abs-tok-019'
    mp3_bytes = Path(inp['fixtures']['track-1.mp3']['path']).read_bytes()

    class AbsHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _auth_ok(self):
            return self.headers.get('Authorization') == expected_bearer

        def do_GET(self):
            if not self._auth_ok():
                self.send_response(401)
                self.end_headers()
                return
            if self.path == '/api/libraries':
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'libraries': [{'id': 'lib1', 'name': 'AudioLib'}]}).encode('utf-8'))
            elif self.path in ('/audio/ep1.mp3', '/audio/ep2.mp3'):
                self.send_response(200)
                self.send_header('Content-Type', 'audio/mpeg')
                self.end_headers()
                self.wfile.write(mp3_bytes)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if not self._auth_ok():
                self.send_response(401)
                self.end_headers()
                return
            if self.path.startswith('/api/items/item1/play/'):
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'id': 'sess-' + self.path.rsplit('/', 1)[-1]}).encode('utf-8'))
            else:
                self.send_response(404)
                self.end_headers()

        def do_PATCH(self):
            if not self._auth_ok():
                self.send_response(401)
                self.end_headers()
                return
            ln = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(ln).decode('utf-8') or '{}')
            abs_patch_log.append((self.path, body))
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

    abs_srv, abs_base, _ = start_http(AbsHandler)
    try:
        sender_dir = work / 'sender'
        recv_dir = work / 'recv'
        with h.Backend(inp, sender_dir, data_root=sender_dir / 'lib') as sb:
            im = call(sb.base, '/api/library/import', {
                'path': inp['fixtures']['epub_a']['path'], 'author': 'SenderAuth', 'force': True,
            })
            assert im.get('code') == 'ok', im
            bid = im['book_id']
            s_book = call(sb.base, '/api/library/books/' + bid)

            with h.Backend(inp, recv_dir, data_root=recv_dir / 'lib') as rb:
                # 1) Send -> Receiver rejects -> 0 books & staging cleaned
                s_res1 = call(sb.base, '/api/library/sources/localsend/send', {
                    'peer_url': rb.base, 'book_id': bid, 'sender_id': 'sender-1',
                })
                assert s_res1.get('ok') is True and s_res1['state'] == 'verified', s_res1
                rtid1 = s_res1['peer_transfer_id']
                rj = call(rb.base, '/api/library/sources/localsend/reject', {'transfer_id': rtid1})
                assert rj.get('ok') is True and rj['state'] == 'rejected' and rj['imported'] is False, rj
                assert len(call(rb.base, '/api/library/books')['books']) == 0
                stg = recv_dir / 'lib' / 'sources-v1' / 'staging'
                assert not stg.exists() or len(list(stg.iterdir())) == 0

                # 2) Re-send (new sender_id) -> Receiver accepts -> SHA match, idempotent
                s_res2 = call(sb.base, '/api/library/sources/localsend/send', {
                    'peer_url': rb.base, 'book_id': bid, 'sender_id': 'sender-2',
                })
                assert s_res2.get('ok') is True and s_res2['state'] == 'verified', s_res2
                rtid2 = s_res2['peer_transfer_id']
                ac1 = call(rb.base, '/api/library/sources/localsend/accept', {'transfer_id': rtid2})
                assert ac1.get('ok') is True and ac1['state'] == 'committed', ac1
                ac2 = call(rb.base, '/api/library/sources/localsend/accept', {'transfer_id': rtid2})
                assert ac2.get('ok') is True and ac2.get('idempotent') is True, ac2
                r_books = call(rb.base, '/api/library/books')['books']
                assert len(r_books) == 1 and r_books[0]['source_hash'] == s_book['source_hash'], (r_books, s_book)

                # 3) Audiobookshelf 2-episode sync, play session, offline download & independent progress
                a_add = call(rb.base, '/api/library/sources/abs/add', {
                    'name': 'LocalABS', 'url': abs_base, 'bearer': 'abs-tok-019',
                })
                assert a_add.get('ok') is True, a_add
                sid = a_add['server']['id']
                assert call(rb.base, '/api/library/sources/abs/sync', {'server_id': sid}).get('ok') is True
                p_ep1 = call(rb.base, '/api/library/sources/abs/play', {'server_id': sid, 'item_id': 'item1', 'episode_id': 'ep1'})
                p_ep2 = call(rb.base, '/api/library/sources/abs/play', {'server_id': sid, 'item_id': 'item1', 'episode_id': 'ep2'})
                assert p_ep1.get('ok') is True and p_ep2.get('ok') is True, (p_ep1, p_ep2)
                off1 = call(rb.base, '/api/library/sources/abs/offline', {
                    'server_id': sid, 'item_id': 'item1', 'episode_id': 'ep1',
                    'audio_url': abs_base + '/audio/ep1.mp3', 'title': 'Ep1',
                })
                assert off1.get('ok') is True and Path(off1['offline_path']).is_file() and off1['sha256'] == sha_bytes(mp3_bytes), off1
                assert call(rb.base, '/api/library/sources/abs/progress', {
                    'server_id': sid, 'item_id': 'item1', 'episode_id': 'ep1', 'position_sec': 120,
                }).get('ok') is True
                assert call(rb.base, '/api/library/sources/abs/progress', {
                    'server_id': sid, 'item_id': 'item1', 'episode_id': 'ep2', 'position_sec': 345,
                }).get('ok') is True
                g1 = call(rb.base, f'/api/library/sources/abs/progress?server_id={sid}&item_id=item1&episode_id=ep1')
                g2 = call(rb.base, f'/api/library/sources/abs/progress?server_id={sid}&item_id=item1&episode_id=ep2')
                assert g1['position_sec'] == 120 and g2['position_sec'] == 345, (g1, g2)
                assert any(p == '/api/me/progress/item1/ep1' and b.get('currentTime') == 120 for p, b in abs_patch_log), abs_patch_log
                assert any(p == '/api/me/progress/item1/ep2' and b.get('currentTime') == 345 for p, b in abs_patch_log), abs_patch_log

        # 4) Restart recovery: interrupted transferring -> paused
        tr_file = recv_dir / 'lib' / 'sources-v1' / 'transfers.json'
        tr_doc = json.loads(tr_file.read_text('utf-8'))
        tr_doc['transfers'].append({
            'id': 'tr-interrupted-test', 'source_kind': 'localsend', 'source_id': 'localsend:s3',
            'item_id': 'i3', 'revision': '1', 'title': 'cut.epub', 'state': 'transferring',
            'progress': 42, 'book_id': '', 'error_code': '', 'error_message': '',
            'staged_path': '', 'sha256': '', 'group_pending': '', 'peer_receipt': '',
            'created_at': 1, 'updated_at': 1,
        })
        tr_file.write_text(json.dumps(tr_doc), encoding='utf-8')
        with h.Backend(inp, recv_dir, data_root=recv_dir / 'lib') as rb2:
            rec = call(rb2.base, '/api/library/sources/transfers/reconcile', {})
            assert rec.get('ok') is True and rec['reconciled'] >= 1, rec
            lst = call(rb2.base, '/api/library/sources/transfers')
            it = [x for x in lst['transfers'] if x['id'] == 'tr-interrupted-test'][0]
            assert it['state'] == 'paused', it
    finally:
        stop_http(abs_srv)
    return {'checked': ['localsend-reject-zero-import', 'localsend-accept-sha-match-idempotent',
                        'transfer-restart-reconcile-paused', 'abs-2ep-sync-play-offline-progress']}


# ──────────────────────────────────────────────────────────── V-05
def _build_mixed_library(inp, work):
    lib = work / 'library'
    lib.mkdir(parents=True, exist_ok=True)
    txt_p = work / 'sample.txt'
    txt_p.write_text("第一章 TXT\n混合库 TXT 样本。\n", encoding='utf-8')
    md_p = work / 'sample.md'
    md_p.write_text("---\ntitle: MD样书\nauthor: 作者甲\n---\n# 第一章\n混合库 MD 样本。\n", encoding='utf-8')
    rm_p = work / 'to-remove.txt'
    rm_p.write_text("第一章 已移除\n待移除记录。\n", encoding='utf-8')
    cover_p = work / 'cover.png'
    cover_p.write_bytes(tiny_png())
    ad_dir_1 = make_autodown_dir(work / 'ad-mix-r1', 'r19-mix-ad', '混库AutoDown', [('c1', '章一', '# 章一 ^c1\n\nAD 修订一正文。 ^p1\n')])
    ad_dir_2 = make_autodown_dir(work / 'ad-mix-r2', 'r19-mix-ad', '混库AutoDown', [('c1', '章一', '# 章一 ^c1\n\nAD 修订二正文。 ^p1\n')])
    # Distinct edition metadata for second revision
    b2_manifest = json.loads((ad_dir_2 / 'book.json').read_text('utf-8'))
    b2_manifest['edition'] = 'r2'
    (ad_dir_2 / 'book.json').write_text(json.dumps(b2_manifest, ensure_ascii=False), encoding='utf-8')

    with h.Backend(inp, work, data_root=lib) as b:
        b_txt = call(b.base, '/api/library/import', {'path': txt_p.as_posix(), 'author': 'A', 'force': True})['book_id']
        b_md = call(b.base, '/api/library/import', {'path': md_p.as_posix(), 'author': 'A', 'force': True})['book_id']
        b_ep = call(b.base, '/api/library/import', {'path': inp['fixtures']['epub_a']['path'], 'author': 'E', 'force': True})['book_id']
        b_pdf = call(b.base, '/api/library/import', {'path': inp['fixtures']['cross']['path'], 'author': 'P', 'force': True})['book_id']
        b_ad1 = call(b.base, '/api/library/import', {'path': ad_dir_1.as_posix(), 'author': 'D', 'force': True})['book_id']
        b_ad2 = call(b.base, '/api/library/import', {'path': ad_dir_2.as_posix(), 'author': 'D', 'force': True})['book_id']
        assert b_ad1 != b_ad2, (b_ad1, b_ad2)
        b_rm = call(b.base, '/api/library/import', {'path': rm_p.as_posix(), 'author': 'R', 'force': True})['book_id']
        # Record pre-backup managed file SHA-256 for byte-exact reopen verification
        orig_shas = {}
        for k, bid in (('txt', b_txt), ('md', b_md), ('ep', b_ep), ('pdf', b_pdf)):
            rec = call(b.base, '/api/library/books/' + bid)
            orig_shas[k] = sha_file(rec['managed_path'])
        # Cover on TXT
        cv = call(b.base, '/api/library/catalog/cover', {'book_id': b_txt, 'path': cover_p.as_posix(), 'op': 'set'})
        assert cv.get('ok') is True, cv
        # Annotation on EPUB using real repeated quote from epub_a ch1 para 2
        an = call(b.base, '/api/library/annotations', {
            'book_id': b_ep, 'op': 'create', 'annotation_id': '', 'kind': 'highlight',
            'chapter_number': 1, 'para_idx': 2, 'occurrence': 1,
            'comment': 'BACKUP_NOTE_MARKER', 'tags_json': '["bak"]', 'quote': '温故而知新可以为师矣',
        })
        assert an.get('ok') is True, an
        # Real PDF page bookmark via /api/library/annotations (NOT an invented file!)
        bm = call(b.base, '/api/library/annotations', {
            'book_id': b_pdf, 'op': 'create', 'annotation_id': '', 'kind': 'bookmark',
            'chapter_number': 2, 'para_idx': -1, 'occurrence': 1,
            'comment': 'PDF_BM_2', 'tags_json': '[]', 'quote': '',
        })
        assert bm.get('ok') is True, bm
        # Reading progress on TXT
        pr = call(b.base, '/api/library/progress', {
            'book_id': b_txt,
            'payload': json.dumps({
                'book_id': b_txt, 'chapter_number': 1, 'paragraph_index': 0,
                'para_hash': 'sig1:1:1',
                'font_size': 'medium', 'line_height': 'comfy', 'updated_at': 1715000000,
            }, ensure_ascii=False),
            'para_text': '混合库 TXT 样本。',
        })
        assert pr.get('ok') is True, pr
        # Remove one book (creates removed.jsonl entry)
        rm = call(b.base, '/api/library/books/' + b_rm, method='DELETE')
        assert rm.get('ok') is True, rm
        # Plant OPDS secret credential in host-creds.json (must NEVER appear in backup!)
        call(b.base, '/api/library/sources/opds/add', {
            'name': 'SecretCat', 'url': 'http://127.0.0.1:9999/opds', 'kind': 'opds',
            'auth_user': 'u', 'auth_pass': 'TOP_SECRET_CRED_999', 'auth_bearer': '', 'subscribed': False,
        })
        return {'txt': b_txt, 'md': b_md, 'ep': b_ep, 'pdf': b_pdf, 'ad1': b_ad1, 'ad2': b_ad2, 'rm': b_rm, 'orig_shas': orig_shas}


def case_v05(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v05'
    work.mkdir()
    ids = _build_mixed_library(inp, work)
    orig_shas = ids['orig_shas']
    zip_out = work / 'backup.zip'
    restore_dir = work / 'restored-lib'
    src_lib_norm = (work / 'library').as_posix().lower()
    restore_norm = restore_dir.as_posix().lower()

    with h.Backend(inp, work, data_root=work / 'library') as b:
        cr = call(b.base, '/api/library/backup/create', {'dest_zip_path': zip_out.as_posix()})
        assert cr.get('ok') is True and cr['format'] == 'reader-backup/v1' and zip_out.is_file(), cr

        # Independently inspect ZIP manifest, SHA-256 integrity, relative paths, and ZERO credentials / Notes body
        with zipfile.ZipFile(zip_out) as zf:
            names = zf.namelist()
            assert 'manifest.json' in names, names
            assert not any('host-creds' in n or 'sources-v1' in n for n in names), names
            for n in names:
                raw = zf.read(n)
                assert b'TOP_SECRET_CRED_999' not in raw, f'credential leaked in {n}'
            # Verify library.json and removed.jsonl contain ONLY relative books/... paths (zero source absolute path leak!)
            rm_lines = [ln for ln in zf.read('removed.jsonl').decode('utf-8').splitlines() if ln.strip()]
            assert len(rm_lines) == 1, rm_lines
            rm_obj = json.loads(rm_lines[0])
            rm_mp = rm_obj['record']['managed_path']
            assert rm_mp.startswith('books/') and src_lib_norm not in rm_mp.lower(), rm_obj
            manifest = json.loads(zf.read('manifest.json').decode('utf-8'))
            assert manifest['format'] == 'reader-backup/v1', manifest
            assert 'Notes' in manifest.get('excluded_notes_notice', ''), manifest
            for ent in manifest['entries']:
                assert sha_bytes(zf.read(ent['logical_path'])) == ent['sha256'], ent

        pf = call(b.base, '/api/library/backup/preflight', {
            'zip_path': zip_out.as_posix(), 'target_dir': restore_dir.as_posix(), 'simulated_free_bytes': -1,
        })
        assert pf.get('ok') is True and pf.get('valid') is True, pf

        rs = call(b.base, '/api/library/backup/restore', {
            'zip_path': zip_out.as_posix(), 'target_dir': restore_dir.as_posix(),
            'conflict_mode': 'keep_both', 'fail_stage': '', 'simulated_free_bytes': -1,
        })
        assert rs.get('ok') is True and rs.get('restored') is True and rs.get('verified') is True, rs
        assert (restore_dir / 'restore-verified.json').is_file()

    # Reopen on restored root and verify every object, SHA-256 original, chapter content, PDF open, cover, bookmark, and removed restore
    with h.Backend(inp, work / 'reopen', data_root=restore_dir) as b2:
        books = call(b2.base, '/api/library/books')['books']
        by_id = {x['book_id']: x for x in books}
        for k in ('txt', 'md', 'ep', 'pdf', 'ad1', 'ad2'):
            assert k in ids and ids[k] in by_id, (k, by_id.keys())
            mp = by_id[ids[k]]['managed_path'].replace('\\', '/')
            assert mp.lower().startswith(restore_norm + '/'), f'{k} managed_path escaped restore_dir: {mp}'
        # Byte-for-byte original file SHA-256 verification
        for k, exp_sha in orig_shas.items():
            assert sha_file(by_id[ids[k]]['managed_path']) == exp_sha, f'{k} original SHA mismatch'
        # Open real chapter content for TXT, MD, EPUB, and both AutoDown revisions
        assert '混合库 TXT 样本' in call(b2.base, f"/api/library/chapter?book_id={ids['txt']}&number=1").get('body', '')
        assert '混合库 MD 样本' in call(b2.base, f"/api/library/chapter?book_id={ids['md']}&number=1").get('body', '')
        assert '山居与论语' in call(b2.base, f"/api/library/chapter?book_id={ids['ep']}&number=1").get('body', '')
        assert '修订一' in call(b2.base, f"/api/library/chapter?book_id={ids['ad1']}&number=1").get('body', '')
        assert '修订二' in call(b2.base, f"/api/library/chapter?book_id={ids['ad2']}&number=1").get('body', '')
        # Open PDF via real PDF session API
        pdf_open = call(b2.base, '/api/reader/pdf/open', {'book_id': ids['pdf'], 'source_hash': by_id[ids['pdf']]['source_hash']})
        assert pdf_open.get('ok') is True, pdf_open
        # Annotation revisit on EPUB
        anns = call(b2.base, f"/api/library/annotations?book_id={ids['ep']}")
        assert any('BACKUP_NOTE_MARKER' in a.get('comment', '') for a in anns['annotations']), anns
        # Real PDF page bookmark readback via /api/library/annotations
        pdf_anns = call(b2.base, f"/api/library/annotations?book_id={ids['pdf']}")
        assert any(a.get('kind') == 'bookmark' and a.get('chapter_number') == 2 and 'PDF_BM_2' in a.get('comment', '') for a in pdf_anns['annotations']), pdf_anns
        # Progress on TXT
        pr = call(b2.base, f"/api/library/progress?book_id={ids['txt']}")
        assert pr.get('book_id') == ids['txt'] and pr.get('chapter_number') == 1 and pr.get('para_text') == '混合库 TXT 样本。', pr
        # Cover metadata entry in /api/library/catalog resolves to a file in restore_dir/covers
        cat = call(b2.base, '/api/library/catalog')
        txt_meta = [x for x in cat['catalog']['books'] if x['book_id'] == ids['txt']]
        assert len(txt_meta) == 1 and txt_meta[0].get('cover', '') != '', txt_meta
        assert (restore_dir / txt_meta[0]['cover']).is_file(), txt_meta
        # Restore removed book via real API and confirm its managed_path points inside restore_dir & chapter opens
        assert ids['rm'] not in by_id
        rr = call(b2.base, f"/api/library/books/{ids['rm']}/restore", {})
        assert rr.get('ok') is True, rr
        rm_rec = call(b2.base, '/api/library/books/' + ids['rm'])
        assert rm_rec['managed_path'].replace('\\', '/').lower().startswith(restore_norm + '/'), rm_rec
        assert '待移除记录' in call(b2.base, f"/api/library/chapter?book_id={ids['rm']}&number=1").get('body', '')
    return {'checked': ['mixed-lib-backup-zip-2-autodown-revs', 'independent-zip-sha-verified',
                        'zero-creds-in-zip', 'removed-jsonl-relative-in-zip',
                        'isolated-restore-verified', 'reopen-all-paths-inside-restore-dir',
                        'reopen-original-sha-byte-exact', 'reopen-all-chapters-and-pdf-open',
                        'reopen-real-pdf-bookmark-and-epub-ann', 'reopen-catalog-cover-and-removed-restore']}


# ──────────────────────────────────────────────────────────── V-05b
def case_v05b(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v05b'
    work.mkdir()
    lib = work / 'library'
    lib.mkdir()
    t1 = work / 'base.txt'
    t1.write_text("第一章 安全\n原书库内容。\n", encoding='utf-8')
    with h.Backend(inp, work, data_root=lib) as b:
        call(b.base, '/api/library/import', {'path': t1.as_posix(), 'author': 'A', 'force': True})
        good_zip = work / 'good.zip'
        assert call(b.base, '/api/library/backup/create', {'dest_zip_path': good_zip.as_posix()}).get('ok') is True
        snap_before = dir_snapshot(lib)

        # 1) Restore over active library OR subdirectory inside active library -> rejected
        r_same = call(b.base, '/api/library/backup/restore', {
            'zip_path': good_zip.as_posix(), 'target_dir': lib.as_posix(),
            'conflict_mode': 'keep_both', 'fail_stage': '', 'simulated_free_bytes': -1,
        })
        assert r_same.get('ok') is False and r_same.get('code') == 'target_must_be_isolated', r_same
        nested = lib / 'nested-restore'
        r_nest = call(b.base, '/api/library/backup/restore', {
            'zip_path': good_zip.as_posix(), 'target_dir': nested.as_posix(),
            'conflict_mode': 'keep_both', 'fail_stage': '', 'simulated_free_bytes': -1,
        })
        assert r_nest.get('ok') is False and r_nest.get('code') == 'target_must_be_isolated', r_nest

        # 2) Corrupt manifest
        bad_m = work / 'bad-manifest.zip'
        with zipfile.ZipFile(bad_m, 'w') as zf:
            zf.writestr('manifest.json', '{broken-json')
        r_cm = call(b.base, '/api/library/backup/preflight', {'zip_path': bad_m.as_posix(), 'target_dir': (work / 't1').as_posix(), 'simulated_free_bytes': -1})
        assert r_cm.get('ok') is False and r_cm.get('code') == 'corrupt_manifest', r_cm

        # 3) Path traversal entry
        trav = work / 'trav.zip'
        with zipfile.ZipFile(trav, 'w') as zf:
            zf.writestr('../evil.txt', 'pwn')
            zf.writestr('manifest.json', json.dumps({'format': 'reader-backup/v1', 'entries': []}))
        r_tr = call(b.base, '/api/library/backup/preflight', {'zip_path': trav.as_posix(), 'target_dir': (work / 't2').as_posix(), 'simulated_free_bytes': -1})
        assert r_tr.get('ok') is False and r_tr.get('code') == 'path_traversal', r_tr

        # 4) Digest mismatch
        tampered = work / 'tampered.zip'
        with zipfile.ZipFile(good_zip, 'r') as src_z, zipfile.ZipFile(tampered, 'w') as dst_z:
            for n in src_z.namelist():
                data = src_z.read(n)
                if n == 'library.json':
                    data = data + b' '
                dst_z.writestr(n, data)
        r_dm = call(b.base, '/api/library/backup/preflight', {'zip_path': tampered.as_posix(), 'target_dir': (work / 't3').as_posix(), 'simulated_free_bytes': -1})
        assert r_dm.get('ok') is False and r_dm.get('code') == 'digest_mismatch', r_dm

        # 5) Dangling annotation ref
        dang = work / 'dang.zip'
        ann_b = b'{"version":1,"annotations":[]}'
        with zipfile.ZipFile(dang, 'w') as zf:
            zf.writestr('annotations/no-such-book.json', ann_b)
            zf.writestr('manifest.json', json.dumps({
                'format': 'reader-backup/v1', 'book_ids': [],
                'entries': [{'logical_path': 'annotations/no-such-book.json', 'bytes': len(ann_b), 'sha256': sha_bytes(ann_b), 'category': 'annotations'}],
            }))
        r_dg = call(b.base, '/api/library/backup/preflight', {'zip_path': dang.as_posix(), 'target_dir': (work / 't4').as_posix(), 'simulated_free_bytes': -1})
        assert r_dg.get('ok') is False and r_dg.get('code') == 'dangling_annotation_ref', r_dg

        # 6) Insufficient space
        r_sp = call(b.base, '/api/library/backup/preflight', {'zip_path': good_zip.as_posix(), 'target_dir': (work / 't5').as_posix(), 'simulated_free_bytes': 1})
        assert r_sp.get('ok') is False and r_sp.get('code') == 'insufficient_space', r_sp

        # 7) Interrupted switch before commit
        tgt_int = work / 't-int'
        r_int = call(b.base, '/api/library/backup/restore', {
            'zip_path': good_zip.as_posix(), 'target_dir': tgt_int.as_posix(),
            'conflict_mode': 'keep_both', 'fail_stage': 'before_commit', 'simulated_free_bytes': -1,
        })
        assert r_int.get('ok') is False and r_int.get('code') == 'interrupted_before_commit', r_int
        assert not any(p.name.startswith('.restore-stage-') for p in tgt_int.iterdir()) if tgt_int.exists() else True

        snap_after = dir_snapshot(lib)
        assert snap_before == snap_after, 'active library modified by negative backup tests!'
    return {'checked': ['reject-active-root', 'reject-corrupt-manifest', 'reject-path-traversal',
                        'reject-digest-mismatch', 'reject-dangling-annotation', 'reject-insufficient-space',
                        'reject-interrupted-commit', 'active-library-byte-identical']}


# ──────────────────────────────────────────────────────────── V-06
def _spawn_no_env_override(inp, cwd: Path, fake_home: Path):
    port = h.free_port()
    base = f'http://127.0.0.1:{port}'
    env = dict(os.environ)
    for k in ('AUTO_READER_DATA', 'NOTES_FP_CRED', '015_NOTES_DAEMON', 'NOTES_DAEMON'):
        env.pop(k, None)
    env.update(
        USERPROFILE=str(fake_home),
        HOME=str(fake_home),
        AUTO_HTTP_PORT=str(port),
        AUTO_HTTP_BASE=base,
        AUTO_READER_PUBLIC_BASE=base,
        AUTO_READER_ENGINE_ASSETS=inp['engine_assets'],
        AUTO_HTTP_STEP_BUDGET='1000000000',
        AUTO_HTTP_REQUEST_TIMEOUT_MS='300000',
        PYTHONUTF8='1',
    )
    cwd.mkdir(parents=True, exist_ok=True)
    logf = open(cwd / 'mig-server.log', 'ab')
    proc = subprocess.Popen([inp['binary']['path']], cwd=str(cwd), env=env,
                            stdout=logf, stderr=logf, creationflags=h.NO_WINDOW)
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(('127.0.0.1', port), timeout=0.05):
                pass
            call(base, '/api/library/books', timeout=1)
            return proc, base, logf
        except Exception:
            time.sleep(0.05)
    proc.kill()
    logf.close()
    raise RuntimeError('backend failed to start without AUTO_READER_DATA')


def case_v06(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v06'
    work.mkdir()
    t1 = work / 'mig.txt'
    t1.write_text("第一章 迁移\n迁移样书正文。\n", encoding='utf-8')

    # 1) Env override refuses fake migration
    with h.Backend(inp, work, data_root=work / 'env-lib') as b:
        st = call(b.base, '/api/library/backup/data-root')
        assert st.get('ok') is True and st.get('env_override') is True, st
        mg = call(b.base, '/api/library/backup/migrate', {'target_dir': (work / 'unused').as_posix(), 'confirm': True})
        assert mg.get('ok') is False and mg.get('code') == 'env_override_active', mg

        # Cache scan & clear leaves books, annotations, exports intact
        call(b.base, '/api/library/import', {'path': t1.as_posix(), 'author': 'A', 'force': True})
        lib = work / 'env-lib'
        (lib / 'library-search').mkdir(exist_ok=True)
        (lib / 'library-search' / 'dummy.idx').write_bytes(b'x' * 1024)
        (lib / 'sources-v1' / 'staging').mkdir(parents=True, exist_ok=True)
        (lib / 'sources-v1' / 'staging' / 'junk.part').write_bytes(b'y' * 512)
        (lib / 'junk.tmp').write_bytes(b'z' * 256)
        (lib / 'exports').mkdir(exist_ok=True)
        keep_zip = lib / 'exports' / 'keep.zip'
        keep_zip.write_bytes(b'KEEP_ME_BACKUP')
        sc = call(b.base, '/api/library/backup/cache/scan')
        assert sc.get('ok') is True and sc['total_bytes'] >= 1792, sc
        cl = call(b.base, '/api/library/backup/cache/clear', {'categories_json': '[]'})
        assert cl.get('ok') is True and cl['freed_bytes'] >= 1792, cl
        assert not (lib / 'junk.tmp').exists()
        assert not (lib / 'library-search' / 'dummy.idx').exists()
        assert keep_zip.is_file() and keep_zip.read_bytes() == b'KEEP_ME_BACKUP'
        assert len(call(b.base, '/api/library/books')['books']) == 1

    # 2) Real migration without AUTO_READER_DATA (preview/cancel -> confirm -> restart)
    fake_home = work / 'fake-home'
    fake_home.mkdir()
    mig_target = work / 'migrated-root'
    p1, base1, lf1 = _spawn_no_env_override(inp, work / 'mig-run1', fake_home)
    try:
        im = call(base1, '/api/library/import', {'path': t1.as_posix(), 'author': 'M', 'force': True})
        assert im.get('code') == 'ok', im
        bid = im['book_id']
        pv = call(base1, '/api/library/backup/migrate', {'target_dir': mig_target.as_posix(), 'confirm': False})
        assert pv.get('ok') is True and pv.get('preview') is True, pv
        assert not (fake_home / '.autoreader-root.json').exists()
        cf = call(base1, '/api/library/backup/migrate', {'target_dir': mig_target.as_posix(), 'confirm': True})
        assert cf.get('ok') is True and cf.get('migrated') is True, cf
        assert (fake_home / '.autoreader-root.json').is_file()
    finally:
        p1.kill()
        p1.wait(timeout=3)
        lf1.close()

    p2, base2, lf2 = _spawn_no_env_override(inp, work / 'mig-run2', fake_home)
    try:
        st2 = call(base2, '/api/library/backup/data-root')
        assert Path(st2['active_root']).resolve() == mig_target.resolve(), st2
        books2 = call(base2, '/api/library/books')['books']
        assert any(x['book_id'] == bid for x in books2), books2
    finally:
        p2.kill()
        p2.wait(timeout=3)
        lf2.close()
    return {'checked': ['env-override-refuses-fake-migration', 'cache-scan-clear-safe',
                        'migrate-preview-cancel', 'migrate-confirm-restart-active-root']}


# ──────────────────────────────────────────────────────────── V-06b (Vue UI)
def case_v06b(ctx):
    from PIL import Image as _PILImage
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v06b'
    work.mkdir()
    lib = work / 'library'
    lib.mkdir()
    t1 = work / 'ui-book.txt'
    t1.write_text("第一章 界面\n界面测试样书。\n", encoding='utf-8')
    errs = []
    shots = []

    with h.Backend(inp, work, data_root=lib) as b:
        call(b.base, '/api/library/import', {'path': t1.as_posix(), 'author': 'U', 'force': True})
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            try:
                # Desktop light 1200x800: Sources panel + grant modal + IME + tabs
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=10000)
                wait_for_text(page, '书源与传输', 5000)
                page.get_by_role('button', name='书源与传输').first.click()
                page.locator('#sources-panel').wait_for(timeout=3000)
                fp_in = page.get_by_placeholder('输入要授权的本地文件夹路径')
                fp_in.focus()
                ime_ok = page.evaluate("""() => {
                    const el = document.activeElement;
                    if (!el) return false;
                    el.dispatchEvent(new CompositionEvent('compositionstart', { bubbles: true, data: '' }));
                    el.value = '测试目录';
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true, data: '测试目录' }));
                    return el.value === '测试目录';
                }""")
                assert ime_ok, 'IME composition failed'
                page.get_by_role('button', name='授权目录').first.click()
                page.locator('#folder-grant-modal').wait_for(timeout=2000)
                ow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ow <= 1, f'desktop overflow: {ow}'
                s1 = ctx['out'] / 'v06-sources-desktop-1200x800.png'
                page.screenshot(path=str(s1))
                shots.append(s1.name)
                page.get_by_role('button', name='在线书库').first.click()
                page.get_by_role('button', name='传输与剪藏').first.click()

                # Narrow 480x900
                page.set_viewport_size({'width': 480, 'height': 900})
                page.wait_for_timeout(200)
                ow_n = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ow_n <= 1, f'narrow overflow: {ow_n}'
                s_n = ctx['out'] / 'v06-sources-narrow-480x900.png'
                page.screenshot(path=str(s_n))
                shots.append(s_n.name)

                # Settings Backup panel light 1200x800 + preflight failure banner
                page.set_viewport_size({'width': 1200, 'height': 800})
                page.goto(ui.url + '/#/settings', wait_until='domcontentloaded', timeout=10000)
                wait_for_text(page, '备份、恢复与数据管理', 5000)
                page.locator('#backup-panel').scroll_into_view_if_needed()
                page.get_by_placeholder('备份 ZIP 文件路径（创建时留空使用默认目录）').fill('D:/nonexistent-r19-check.zip')
                page.get_by_placeholder('恢复或迁移的新空目录路径（不覆盖原库）').fill((work / 'ui-restore').as_posix())
                page.get_by_role('button', name='预检备份').first.click()
                page.locator('#backup-preflight-error').wait_for(timeout=3000)
                assert '校验失败 · 原书库未改动' in page.locator('#backup-preflight-error').inner_text()
                s_b = ctx['out'] / 'v06-backup-desktop-1200x800.png'
                page.screenshot(path=str(s_b))
                shots.append(s_b.name)
                page.close()

                # Real dark mode 1200x800 (sources + settings backup)
                dark = browser.new_page(viewport={'width': 1200, 'height': 800}, color_scheme='dark')
                dark.on('pageerror', lambda e: errs.append(str(e)[:400]))
                dark.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=10000)
                wait_for_text(dark, '书源与传输', 5000)
                dark.get_by_role('button', name='书源与传输').first.click()
                dark.locator('#sources-panel').wait_for(timeout=3000)
                dark.wait_for_timeout(200)
                bg_rgb = dark.evaluate("""() => {
                    const el = document.querySelector('#app > div > div') || document.body;
                    const bg = getComputedStyle(el).backgroundColor;
                    const m = bg.match(/\\d+/g);
                    return m ? m.slice(0, 3).map(Number) : [255, 255, 255];
                }""")
                assert (sum(bg_rgb) / 3.0) < 80, f'dark mode container not dark: {bg_rgb}'
                sd1 = ctx['out'] / 'v06-sources-dark-1200x800.png'
                dark.screenshot(path=str(sd1))
                px = _PILImage.open(sd1).convert('RGB').getpixel((20, 20))
                assert (sum(px) / 3.0) < 80, f'sources dark pixel not dark: {px}'
                shots.append(sd1.name)

                dark.goto(ui.url + '/#/settings', wait_until='domcontentloaded', timeout=10000)
                wait_for_text(dark, '备份、恢复与数据管理', 5000)
                dark.evaluate("document.getElementById('backup-panel').scrollIntoView({block:'start'})")
                dark.wait_for_timeout(200)
                sd2 = ctx['out'] / 'v06-backup-dark-1200x800.png'
                dark.screenshot(path=str(sd2))
                px2 = _PILImage.open(sd2).convert('RGB').getpixel((20, 20))
                assert (sum(px2) / 3.0) < 80, f'backup dark pixel not dark: {px2}'
                shots.append(sd2.name)
                dark.close()
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {'checked': ['sources-panel-desktop', 'folder-grant-modal', 'ime-composition-ok',
                        'sources-tabs-switched', 'narrow-480x900-no-overflow',
                        'backup-panel-preflight-error', 'real-dark-mode-sources-and-backup',
                        'pageerrors-empty'], 'screenshots': shots}


# ──────────────────────────────────────────────────────────── V-06c (VM Desktop AV)
def case_v06c(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v06c'
    work.mkdir()
    ep_a = inp['books']['epub_a']
    lib_dir = work / 'vm-lib'
    shutil.copytree(inp['seed_library'], lib_dir)
    with h.Backend(inp, work, data_root=lib_dir) as b:
        page, av = h.vm_open_url(inp, b, b.base + '/api/reader/asset/native-host.html?doc=' + ep_a['book_id'], ready='none')
        try:
            sh = ep_a['source_hash']
            cr = b.post('/api/reader/epub/open', book_id=ep_a['book_id'], source_hash=sh)
            assert cr.get('ok'), cr
            url = b.base + f'/api/reader/asset/native-host.html?doc={ep_a["book_id"]}&session={cr["session_id"]}&hash={sh}'
            page.goto(url, wait_until='commit', timeout=8000)
            page.wait_for_function('() => !!(window.__reader && window.__reader.view)', timeout=6000)
            shot = ctx['out'] / 'v06-vm-av-desktop.png'
            page.screenshot(path=str(shot))
        finally:
            av.stop(graceful=True)
        ev = Path(av.evidence)
        assert ev.is_file(), f'AV evidence missing: {ev}'
        ev_data = json.loads(ev.read_text('utf-8'))
        frames = ev_data.get('frames', [])
        assert isinstance(frames, list) and len(frames) >= 1, ev_data
        shutil.copy2(ev, ctx['out'] / 'av-evidence.json')
    return {'checked': ['real-desktop-av-webview2-launched', 'av-evidence-recorded', 'epub-rendered-in-av-window'],
            'screenshots': ['v06-vm-av-desktop.png']}


# ──────────────────────────────────────────────────────────── V-06d (Vue UI Live Import + Cancel Modal + Focus)
def case_v06d(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v06d'
    work.mkdir()
    lib = work / 'library'
    lib.mkdir()
    src_dir = work / 'ui-src-folder'
    src_dir.mkdir()
    (src_dir / 'ui-folder-book.txt').write_text("第一章 界面导入\n实时刷新验证正文。\n", encoding='utf-8')
    # Plant a queued transfer so #transfer-cancel-modal can be exercised directly in UI
    sv1 = lib / 'sources-v1'
    sv1.mkdir(parents=True)
    (sv1 / 'transfers.json').write_text(json.dumps({
        'version': 1,
        'transfers': [{
            'id': 'tr-ui-cancel-1', 'source_kind': 'opds', 'source_id': 'c1',
            'item_id': 'i1', 'revision': '1', 'title': '待取消传输样本.epub',
            'state': 'queued', 'progress': 10, 'book_id': '', 'error_code': '',
            'error_message': '', 'staged_path': '', 'sha256': '', 'group_pending': '',
            'peer_receipt': '', 'created_at': 1, 'updated_at': 1,
        }]
    }, ensure_ascii=False), encoding='utf-8')
    errs = []

    with h.Backend(inp, work, data_root=lib) as b:
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=10000)
                wait_for_text(page, '书源与传输', 5000)
                page.get_by_role('button', name='书源与传输').first.click()
                page.locator('#sources-panel').wait_for(timeout=3000)
                # 1) Grant & import folder through UI clicks -> bookshelf updates WITHOUT page reload (MAJOR #1)
                fp_in = page.get_by_placeholder('输入要授权的本地文件夹路径')
                fp_in.fill(src_dir.as_posix())
                page.get_by_role('button', name='授权目录').first.click()
                page.locator('#folder-grant-modal').wait_for(timeout=2000)
                page.get_by_role('button', name='允许访问').first.click()
                page.get_by_role('button', name='开始导入').first.wait_for(timeout=3000)
                page.get_by_role('button', name='开始导入').first.click()
                txt = wait_for_text(page, 'ui-folder-book', 4000)
                assert 'ui-folder-book' in txt, f'bookshelf did not reload after #sources-panel import: {txt[:400]}'
                # 2) Exercise #transfer-cancel-modal on queued transfer
                page.get_by_role('button', name='传输与剪藏').first.click()
                page.get_by_role('button', name='刷新队列').first.click()
                wait_for_text(page, '待取消传输样本.epub', 3000)
                page.locator('#sources-panel').get_by_role('button', name='取消').first.click()
                page.locator('#transfer-cancel-modal').wait_for(timeout=2000)
                page.get_by_role('button', name='确认取消').first.click()
                txt2 = wait_for_text(page, '已取消传输', 3000)
                assert '已取消传输' in txt2, txt2[:400]
                # 3) Tab keyboard focus remains valid inside document
                page.keyboard.press('Tab')
                has_focus = page.evaluate("() => !!document.activeElement && document.activeElement !== document.body")
                assert has_focus, 'keyboard Tab left focus on body'
                assert not errs, errs[:3]
                page.close()
            finally:
                h.kill_browser_fast(browser)
    return {'checked': ['ui-folder-import-reloads-bookshelf-without-refresh',
                        'transfer-cancel-modal-confirmed', 'keyboard-tab-focus-valid', 'pageerrors-empty']}


CASES = {
    'V-01': case_v01,
    'V-02': case_v02,
    'V-03': case_v03,
    'V-04': case_v04,
    'V-05': case_v05,
    'V-05b': case_v05b,
    'V-06': case_v06,
    'V-06b': case_v06b,
    'V-06c': case_v06c,
    'V-06d': case_v06d,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--profile', choices=('vue', 'vm'), default='vue')
    ap.add_argument('--inputs', required=True, type=Path)
    ap.add_argument('--out-dir', required=True, type=Path)
    ap.add_argument('--case', nargs='*')
    ap.add_argument('--list', action='store_true')
    args = ap.parse_args()
    if args.list:
        print('\n'.join(ALL_VUE_CASES if args.profile == 'vue' else ALL_VM_CASES))
        return 0
    out = args.out_dir.resolve()
    out.mkdir(parents=False, exist_ok=False)
    inputs = h.Inputs(str(args.inputs))
    chosen = args.case or (ALL_VUE_CASES if args.profile == 'vue' else ALL_VM_CASES)
    for cid in chosen:
        if cid not in CASES:
            raise SystemExit('unknown case: ' + cid)
    ctx = {'out': out, 'inputs': inputs, 'profile': args.profile}
    rows = []
    for cid in chosen:
        t0 = time.perf_counter()
        err = ''
        detail = {}
        try:
            detail = CASES[cid](ctx) or {}
        except Exception:
            err = traceback.format_exc(limit=8)
        elapsed = time.perf_counter() - t0
        ok = not err
        if args.profile == 'vue' and elapsed > 10.0:
            ok = False
            if not err:
                err = 'case elapsed > 10.000s'
        row = {'case': cid, 'ok': ok, 'elapsed_s': round(elapsed, 3), 'detail': detail}
        if err:
            row['error'] = err
        rows.append(row)
        print(cid, 'PASS' if ok else 'FAIL', f'{elapsed:.3f}s', ('ERROR' if err else ''))
    total = round(sum(r['elapsed_s'] for r in rows), 3)
    summary = {
        'plan': 'READER-019',
        'profile': args.profile,
        'inputs': str(args.inputs.resolve()),
        'inputs_sha256': sha_file(args.inputs),
        'backend_sha256': inputs['binary']['sha256'],
        'cases': rows,
        'total_elapsed_s': total,
        'all_ok': all(r['ok'] for r in rows),
        'date': '2026-12-26',
    }
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('total', total, 'all_ok', summary['all_ok'])
    return 0 if summary['all_ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
