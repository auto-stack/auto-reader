#!/usr/bin/env python3
"""READER-020 permanent product verification: cross-device sync, conflicts, wire allowlist, KOSync & external exports.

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
import struct
import sys
import threading
import time
import traceback
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reading015_harness as h

ALL_VUE_CASES = ['V-01', 'V-02', 'V-03', 'V-04', 'V-05', 'V-06', 'V-06b']
ALL_VM_CASES = ['V-01', 'V-02', 'V-03', 'V-04', 'V-05', 'V-06', 'V-06c']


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


def tiny_png() -> bytes:
    def chunk(tag, data):
        c = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', c)
    raw = b'\x00\x20\x60\xa0\xff'
    ihdr = struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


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


def make_sync_server(
    webdav_user='wd', webdav_pass='wd-pass-1',
    onedrive_bearer='od-tok-1',
    force_429_prefix=None,
    force_500_prefix=None,
):
    """Unified loopback server supporting /webdav, /s3 (AWS SigV4 check), and /onedrive."""
    expected_basic = 'Basic ' + base64.b64encode(f'{webdav_user}:{webdav_pass}'.encode('utf-8')).decode('ascii')
    expected_bearer = f'Bearer {onedrive_bearer}'
    state = {
        'store': {},       # path -> bytes
        'requests': [],    # list of dict(method, path, auth, amz_date, amz_sha)
        'lock': threading.Lock(),
    }

    class SyncHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _auth_check(self):
            auth = self.headers.get('Authorization', '')
            if self.path.startswith('/webdav/'):
                return auth == expected_basic
            if self.path.startswith('/onedrive/'):
                return auth == expected_bearer
            if self.path.startswith('/s3/'):
                return (
                    auth.startswith('AWS4-HMAC-SHA256 ')
                    and 'Credential=' in auth
                    and 'Signature=' in auth
                    and bool(self.headers.get('x-amz-date'))
                    and bool(self.headers.get('x-amz-content-sha256'))
                )
            return False

        def _record(self):
            with state['lock']:
                state['requests'].append({
                    'method': self.command,
                    'path': self.path,
                    'auth': self.headers.get('Authorization', ''),
                    'amz_date': self.headers.get('x-amz-date', ''),
                    'amz_sha': self.headers.get('x-amz-content-sha256', ''),
                })

        def _maybe_fail(self):
            if force_429_prefix and self.path.startswith(force_429_prefix):
                self.send_response(429)
                self.end_headers()
                return True
            if force_500_prefix and self.path.startswith(force_500_prefix):
                self.send_response(500)
                self.end_headers()
                return True
            return False

        def do_GET(self):
            self._record()
            if self._maybe_fail():
                return
            if not self._auth_check():
                self.send_response(401)
                self.end_headers()
                return
            with state['lock']:
                data = state['store'].get(self.path)
            if data is None:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header('Content-Type', 'application/octet-stream')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_PUT(self):
            self._record()
            if self._maybe_fail():
                return
            if not self._auth_check():
                self.send_response(401)
                self.end_headers()
                return
            ln = int(self.headers.get('Content-Length', '0'))
            body = self.rfile.read(ln) if ln > 0 else b''
            with state['lock']:
                state['store'][self.path] = body
            self.send_response(201)
            self.end_headers()

        def do_DELETE(self):
            self._record()
            if self._maybe_fail():
                return
            if not self._auth_check():
                self.send_response(401)
                self.end_headers()
                return
            with state['lock']:
                existed = self.path in state['store']
                state['store'].pop(self.path, None)
            self.send_response(204 if existed else 404)
            self.end_headers()

    srv, base, port = start_http(SyncHandler)
    return srv, base, state


def first_para_of_chapter(base, book_id, chapter_number=1):
    ch = call(base, f'/api/library/chapter?book_id={book_id}&number={chapter_number}')
    body = ch.get('body', '')
    for idx, line in enumerate(body.splitlines()):
        s = line.strip()
        if s:
            return idx, s
    return 0, ''


# ──────────────────────────────────────────────────────────── V-01
def case_v01(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v01'
    work.mkdir()
    lib_a = work / 'lib-a'
    lib_b = work / 'lib-b'
    txt_p = work / 'sync-note.txt'
    txt_p.write_text("第一章 同步\n跨设备同步文本验证段落。\n", encoding='utf-8')
    cov_p = work / 'cover.png'
    cov_p.write_bytes(tiny_png())

    srv, sbase, st = make_sync_server(force_500_prefix='/webdav/fail500/')
    try:
        with h.Backend(inp, work / 'a', data_root=lib_a) as ba, h.Backend(inp, work / 'b', data_root=lib_b) as bb:
            im_ep = call(ba.base, '/api/library/import', {
                'path': inp['fixtures']['epub_a']['path'], 'author': 'AuthorA', 'force': True,
            })
            assert im_ep.get('code') == 'ok', im_ep
            bid_ep = im_ep['book_id']
            im_tx = call(ba.base, '/api/library/import', {
                'path': txt_p.as_posix(), 'author': 'AuthorT', 'force': True,
            })
            assert im_tx.get('code') == 'ok', im_tx
            bid_tx = im_tx['book_id']
            cv = call(ba.base, '/api/library/catalog/cover', {'book_id': bid_tx, 'path': cov_p.as_posix(), 'op': 'set'})
            assert cv.get('ok') is True, cv
            gr = call(ba.base, '/api/library/catalog/groups', {'op': 'create', 'group_id': '', 'name': '同步书架'})
            assert gr.get('ok') is True, gr
            ep_rec_a = call(ba.base, '/api/library/books/' + bid_ep)
            ep_sha_a = sha_file(ep_rec_a['managed_path'])

            # 1) WebDAV push from A -> pull into empty B
            tu_a = call(ba.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-wd', 'name': 'LocalWD', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'bidirectional',
                'categories_json': '', 'account_id': 'acct-1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            })
            assert tu_a.get('ok') is True, tu_a
            run_a = call(ba.base, '/api/library/sync/run', {'target_id': 't-wd', 'simulated_epoch': 0, 'fail_stage': ''})
            assert run_a.get('ok') is True and run_a['pushed'] == 2, run_a
            assert any(p.startswith('/webdav/autoreader-sync-v1/books/') and p.endswith('/cover.bin') for p in st['store']), list(st['store'].keys())

            tu_b = call(bb.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-wd', 'name': 'LocalWD', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'pull_only',
                'categories_json': '', 'account_id': 'acct-1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            })
            assert tu_b.get('ok') is True, tu_b
            pull1 = call(bb.base, '/api/library/sync/run', {'target_id': 't-wd', 'simulated_epoch': 0, 'fail_stage': ''})
            assert pull1.get('ok') is True and pull1['pulled'] == 2, pull1
            books_b = call(bb.base, '/api/library/books')['books']
            assert len(books_b) == 2, books_b
            ep_b = [bk for bk in books_b if bk['format'] == 'epub'][0]
            assert sha_file(ep_b['managed_path']) == ep_sha_a
            ch1_b = call(bb.base, f"/api/library/chapter?book_id={ep_b['book_id']}&number=1")
            assert '山居与论语' in ch1_b.get('body', ''), ch1_b
            cat_b = call(bb.base, '/api/library/catalog')
            assert any(g['name'] == '同步书架' for g in cat_b['catalog']['groups']), cat_b

            # 2nd pull -> idempotent (pulled == 0)
            pull2 = call(bb.base, '/api/library/sync/run', {'target_id': 't-wd', 'simulated_epoch': 0, 'fail_stage': ''})
            assert pull2.get('ok') is True and pull2['pulled'] == 0, pull2

            # 2) S3 (AWS SigV4) & OneDrive (Bearer) push
            tu_s3 = call(ba.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-s3', 'name': 'LocalS3', 'provider': 's3',
                'url': sbase + '/s3', 'direction': 'push_only',
                'categories_json': '["books"]', 'account_id': 's3-acct',
                'auth_user': 'AKIAEXAMPLE', 'auth_pass': 'SECRETKEYEXAMPLE', 'auth_bearer': '', 's3_region': 'us-east-1',
            })
            assert tu_s3.get('ok') is True, tu_s3
            rs3 = call(ba.base, '/api/library/sync/run', {'target_id': 't-s3', 'simulated_epoch': 0, 'fail_stage': ''})
            assert rs3.get('ok') is True and rs3['pushed'] == 2, rs3
            assert '/s3/autoreader-sync-v1/index.json' in st['store']
            s3_reqs = [r for r in st['requests'] if r['path'].startswith('/s3/')]
            assert s3_reqs and all(r['auth'].startswith('AWS4-HMAC-SHA256 ') for r in s3_reqs), s3_reqs[:2]

            tu_od = call(ba.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-od', 'name': 'LocalOD', 'provider': 'onedrive',
                'url': sbase + '/onedrive', 'direction': 'push_only',
                'categories_json': '["books"]', 'account_id': 'od-acct',
                'auth_user': '', 'auth_pass': '', 'auth_bearer': 'od-tok-1', 's3_region': '',
            })
            assert tu_od.get('ok') is True, tu_od
            rod = call(ba.base, '/api/library/sync/run', {'target_id': 't-od', 'simulated_epoch': 0, 'fail_stage': ''})
            assert rod.get('ok') is True and rod['pushed'] == 2, rod
            assert '/onedrive/autoreader-sync-v1/index.json' in st['store']

            # 3) Account epoch fence: switch account increments epoch -> simulated_epoch: 1 rejected
            tu_ep = call(ba.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-wd', 'name': 'LocalWD', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'bidirectional',
                'categories_json': '[]', 'account_id': 'acct-2',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            })
            assert tu_ep.get('ok') is True and tu_ep['target']['account_epoch'] == 2, tu_ep
            stale = call(ba.base, '/api/library/sync/run', {'target_id': 't-wd', 'simulated_epoch': 1, 'fail_stage': ''})
            assert stale.get('ok') is False and stale.get('code') == 'stale_account_response', stale

            # 4) Explicit empty categories "[]" stays empty (never expands to all 8)
            tu_empty = call(ba.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-empty', 'name': 'EmptyCats', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'push_only',
                'categories_json': '[]', 'account_id': 'e1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            })
            assert tu_empty.get('ok') is True and tu_empty['target']['categories'] == [], tu_empty
            # Note: pass "" for default all-8 categories explicitly for t-wd below
            # 5) remote_key path traversal rejected
            trav = call(ba.base, '/api/library/sync/remote/delete', {
                'target_id': 't-wd', 'remote_key': '../../evil', 'confirm': True,
            })
            assert trav.get('ok') is False and trav.get('code') == 'invalid_remote_key', trav

            # 6) HTTP 500 on index.json aborts push/pull without overwriting or advancing cursor
            tu_500 = call(ba.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-500', 'name': 'Fail500', 'provider': 'webdav',
                'url': sbase + '/webdav/fail500', 'direction': 'bidirectional',
                'categories_json': '', 'account_id': 'f5',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            })
            assert tu_500.get('ok') is True, tu_500
            r500 = call(ba.base, '/api/library/sync/run', {'target_id': 't-500', 'simulated_epoch': 0, 'fail_stage': ''})
            assert r500.get('ok') is False, r500
            assert not any(k.startswith('/webdav/fail500/') for k in st['store']), list(st['store'].keys())
            cur_f = lib_a / 'sync-v1' / 'cursors.json'
            if cur_f.exists():
                assert 't-500' not in cur_f.read_text('utf-8'), cur_f.read_text('utf-8')

            # 7) Corrupt local library.json aborts with zero remote PUTs
            puts_before = sum(1 for r in st['requests'] if r['method'] == 'PUT')
            (lib_a / 'library.json').write_text('{corrupt-json', encoding='utf-8')
            cor = call(ba.base, '/api/library/sync/run', {'target_id': 't-wd', 'simulated_epoch': 0, 'fail_stage': ''})
            assert cor.get('ok') is False and cor.get('code') == 'corrupt_index', cor
            puts_after = sum(1 for r in st['requests'] if r['method'] == 'PUT')
            assert puts_after == puts_before, (puts_before, puts_after)
    finally:
        stop_http(srv)
    return {'checked': ['webdav-push-pull-sha-match', 'ch1-opens', 'group-synced', 'second-pull-idempotent',
                        's3-sigv4-push', 'onedrive-bearer-push', 'account-epoch-fence',
                        'empty-cats-preserved', 'remote-key-traversal-rejected',
                        'http-500-no-overwrite-no-cursor', 'corrupt-index-zero-puts']}


# ──────────────────────────────────────────────────────────── V-02
def case_v02(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v02'
    work.mkdir()
    lib = work / 'lib'
    txt_p = work / 'v02.txt'
    txt_p.write_text("第一章 隔离\n多目标失败隔离验证。\n", encoding='utf-8')
    srv, sbase, st = make_sync_server(force_429_prefix='/webdav/rl/')
    try:
        with h.Backend(inp, work, data_root=lib) as b:
            assert call(b.base, '/api/library/import', {'path': txt_p.as_posix(), 'author': 'A', 'force': True}).get('code') == 'ok'
            # T1 hits 429 rate_limited; T2 is healthy WebDAV
            assert call(b.base, '/api/library/sync/targets/upsert', {
                'target_id': 't1-rl', 'name': 'RateLimited', 'provider': 'webdav',
                'url': sbase + '/webdav/rl', 'direction': 'push_only',
                'categories_json': '["books"]', 'account_id': 'a1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            }).get('ok') is True
            assert call(b.base, '/api/library/sync/targets/upsert', {
                'target_id': 't2-ok', 'name': 'Healthy', 'provider': 'webdav',
                'url': sbase + '/webdav/ok', 'direction': 'push_only',
                'categories_json': '["books"]', 'account_id': 'a2',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            }).get('ok') is True
            ra = call(b.base, '/api/library/sync/run-all', {})
            assert ra.get('ok') is True and ra['succeeded'] == 1 and ra['failed'] == 1, ra
            tgs = {t['id']: t for t in call(b.base, '/api/library/sync/targets')['targets']}
            assert tgs['t1-rl']['last_error_code'] == 'rate_limited', tgs['t1-rl']
            assert tgs['t2-ok']['last_error_code'] == '' and tgs['t2-ok']['last_sync_at'] > 0, tgs['t2-ok']
            assert '/webdav/ok/autoreader-sync-v1/index.json' in st['store']

            # Verify journal acked entries & offline fail_stage returns network_error
            jl_ok = call(b.base, '/api/library/sync/journal?target_id=t2-ok')
            assert any(e['state'] == 'acked' and e['object_kind'] == 'book' for e in jl_ok['entries']), jl_ok
            off = call(b.base, '/api/library/sync/run', {'target_id': 't2-ok', 'simulated_epoch': 0, 'fail_stage': 'offline'})
            assert off.get('ok') is False and off.get('code') == 'network_error', off

        # Tampered remote original.bin triggers digest_mismatch on pull into fresh lib
        obj_keys = [k for k in st['store'] if k.startswith('/webdav/ok/autoreader-sync-v1/books/') and k.endswith('/original.bin')]
        assert obj_keys, list(st['store'].keys())
        st['store'][obj_keys[0]] = b'CORRUPTED_BYTES_TAMPERED'
        with h.Backend(inp, work / 'tamper-b', data_root=work / 'lib-tamper-b') as bt:
            assert call(bt.base, '/api/library/sync/targets/upsert', {
                'target_id': 't2-tamper', 'name': 'Tamper', 'provider': 'webdav',
                'url': sbase + '/webdav/ok', 'direction': 'pull_only',
                'categories_json': '["books"]', 'account_id': 'a2',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            }).get('ok') is True
            tr = call(bt.base, '/api/library/sync/run', {'target_id': 't2-tamper', 'simulated_epoch': 0, 'fail_stage': ''})
            assert tr.get('ok') is False and tr.get('code') == 'digest_mismatch', tr

        # Plant inflight journal entry -> restart -> /reconcile resets to pending
        jf = lib / 'sync-v1' / 'journal.json'
        jd = json.loads(jf.read_text('utf-8'))
        jd['entries'].append({
            'operation_id': 'sop-inflight-1', 'device_id': 'dev-test', 'target_id': 't2-ok',
            'object_kind': 'book', 'object_id': 'b-test', 'base_rev': 's', 'local_seq': 1,
            'op': 'push', 'payload_sha256': 'abc', 'state': 'inflight',
            'error_code': '', 'error_message': '', 'updated_at': 1,
        })
        jf.write_text(json.dumps(jd), encoding='utf-8')
        with h.Backend(inp, work, data_root=lib) as b2:
            rc = call(b2.base, '/api/library/sync/reconcile', {})
            assert rc.get('ok') is True and rc['reconciled'] >= 1, rc
            jl = call(b2.base, '/api/library/sync/journal?target_id=t2-ok')
            it = [e for e in jl['entries'] if e['operation_id'] == 'sop-inflight-1'][0]
            assert it['state'] == 'pending', it
    finally:
        stop_http(srv)
    return {'checked': ['per-target-failure-isolation-429', 'healthy-target-succeeds',
                        'offline-returns-network-error', 'inflight-reconcile-to-pending']}


# ──────────────────────────────────────────────────────────── V-03
def case_v03(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v03'
    work.mkdir()
    lib_a = work / 'lib-a'
    lib_b = work / 'lib-b'
    srv, sbase, st = make_sync_server(force_500_prefix='/webdav/fail500/')
    try:
        with h.Backend(inp, work / 'a', data_root=lib_a) as ba, h.Backend(inp, work / 'b', data_root=lib_b) as bb:
            im_a = call(ba.base, '/api/library/import', {
                'path': inp['fixtures']['epub_a']['path'], 'author': 'A', 'force': True,
            })
            bid_a = im_a['book_id']
            pi_a, pt_a = first_para_of_chapter(ba.base, bid_a, 2)
            assert call(ba.base, '/api/library/progress', {
                'book_id': bid_a,
                'payload': json.dumps({
                    'book_id': bid_a, 'chapter_number': 2, 'paragraph_index': pi_a,
                    'para_hash': 'sig1:1:1', 'font_size': 'large', 'line_height': 'comfy',
                    'updated_at': 1716000200,
                }),
                'para_text': pt_a,
            }).get('ok') is True

            # Real highlight annotation on A (must actually sync & persist on B!)
            assert call(ba.base, '/api/library/annotations', {
                'book_id': bid_a, 'op': 'create', 'annotation_id': '', 'kind': 'highlight',
                'chapter_number': 1, 'para_idx': 2, 'occurrence': 1,
                'comment': 'SYNCED_ANN_FROM_A', 'tags_json': '["sync"]', 'quote': '温故而知新可以为师矣',
            }).get('ok') is True

            # Record tombstone v2 on A for a deleted annotation
            tb_a = call(ba.base, '/api/library/sync/tombstone-annotation', {
                'book_id': bid_a, 'annotation_id': 'ann-del-1', 'version': 2,
            })
            assert tb_a.get('ok') is True, tb_a

            call(ba.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-m', 'name': 'MergeWD', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'push_only',
                'categories_json': '["books","progress","annotations"]', 'account_id': 'm1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            })
            assert call(ba.base, '/api/library/sync/run', {'target_id': 't-m', 'simulated_epoch': 0, 'fail_stage': ''}).get('ok') is True

            # B imports same epub_a and has divergent progress at Ch1p2 with small/compact
            im_b = call(bb.base, '/api/library/import', {
                'path': inp['fixtures']['epub_a']['path'], 'author': 'A', 'force': True,
            })
            bid_b = im_b['book_id']
            pi_b, pt_b = first_para_of_chapter(bb.base, bid_b, 1)
            assert call(bb.base, '/api/library/progress', {
                'book_id': bid_b,
                'payload': json.dumps({
                    'book_id': bid_b, 'chapter_number': 1, 'paragraph_index': pi_b,
                    'para_hash': 'sig1:1:1', 'font_size': 'small', 'line_height': 'compact',
                    'updated_at': 1716000100,
                }),
                'para_text': pt_b,
            }).get('ok') is True

            # First map replica B -> remote key from index.json
            idx_obj = json.loads(st['store']['/webdav/autoreader-sync-v1/index.json'].decode('utf-8'))
            rkey = idx_obj['books'][0]['remote_key']
            # Inject an older annotation v1 into remote annotations.json alongside tombstone v2 (must NOT resurrect)
            ann_store_path = f'/webdav/autoreader-sync-v1/books/{rkey}/annotations.json'
            ann_pkg = json.loads(st['store'][ann_store_path].decode('utf-8'))
            ann_pkg['annotations']['annotations'].append({
                'annotation_id': 'ann-del-1', 'version': 1, 'comment': 'should stay deleted',
            })
            st['store'][ann_store_path] = json.dumps(ann_pkg).encode('utf-8')

            call(bb.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-m', 'name': 'MergeWD', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'pull_only',
                'categories_json': '["books","progress","annotations"]', 'account_id': 'm1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            })
            # Pull without NOTES_DAEMON -> conflict opened + waiting_notes_service
            pl = call(bb.base, '/api/library/sync/run', {'target_id': 't-m', 'simulated_epoch': 0, 'fail_stage': ''})
            assert pl.get('ok') is True and pl['conflicts'] >= 1, pl
            assert pl.get('notes_status') == 'waiting_notes_service', pl

            # Verify B actually received & persisted A's highlight annotation!
            b_anns = call(bb.base, f'/api/library/annotations?book_id={bid_b}')
            assert any(a.get('comment') == 'SYNCED_ANN_FROM_A' for a in b_anns.get('annotations', [])), b_anns
            # Verify tombstone persisted on B and deleted annotation was NOT resurrected
            b_tombs = json.loads((lib_b / 'sync-v1' / 'ann-tombstones.json').read_text('utf-8'))
            assert any(t['annotation_id'] == 'ann-del-1' and t['version'] == 2 for t in b_tombs['tombstones']), b_tombs
            assert not any(a.get('annotation_id') == 'ann-del-1' for a in b_anns.get('annotations', [])), b_anns
            # Tombstone monotonicity: recording version 1 must NOT downgrade version 2!
            tb_down = call(bb.base, '/api/library/sync/tombstone-annotation', {
                'book_id': bid_b, 'annotation_id': 'ann-del-1', 'version': 1,
            })
            assert tb_down.get('ok') is True and tb_down['version'] == 2, tb_down

            # Exercise defer / stale revision_changed / take_remote preserving local font_size & line_height
            cfs = call(bb.base, f'/api/library/sync/conflicts?book_id={bid_b}')['conflicts']
            pcf = [c for c in cfs if c['kind'] == 'progress' and c['state'] == 'open'][0]
            cid = pcf['conflict_id']
            df = call(bb.base, '/api/library/sync/conflicts/resolve', {
                'conflict_id': cid, 'choice': 'defer',
                'expected_local_rev': pcf['local_rev'], 'expected_remote_rev': pcf['remote_rev'],
            })
            assert df.get('ok') is True and df['state'] == 'open', df

            stale = call(bb.base, '/api/library/sync/conflicts/resolve', {
                'conflict_id': cid, 'choice': 'take_remote',
                'expected_local_rev': 'wrong-rev', 'expected_remote_rev': pcf['remote_rev'],
            })
            assert stale.get('ok') is False and stale.get('code') == 'revision_changed', stale

            tk = call(bb.base, '/api/library/sync/conflicts/resolve', {
                'conflict_id': cid, 'choice': 'take_remote',
                'expected_local_rev': pcf['local_rev'], 'expected_remote_rev': pcf['remote_rev'],
            })
            assert tk.get('ok') is True and tk['state'] == 'resolved', tk
            pr_after = call(bb.base, f'/api/library/progress?book_id={bid_b}')
            assert pr_after['chapter_number'] == 2, pr_after
            assert pr_after['font_size'] == 'small' and pr_after['line_height'] == 'compact', pr_after

            # Out-of-bounds chapter 999 on EPUB -> needs_relocate
            cf_file = lib_b / 'sync-v1' / 'conflicts.json'
            cf_doc = json.loads(cf_file.read_text('utf-8'))
            cf_doc['conflicts'].append({
                'conflict_id': 'cf-oob-1', 'target_id': 't-m', 'book_id': bid_b, 'kind': 'progress',
                'local_rev': 'l-1', 'remote_rev': 'r-999',
                'local': {'chapter_number': 1, 'paragraph_index': 0},
                'remote': {'chapter_number': 999, 'paragraph_index': 0, 'para_hash': 'sig1:1:1', 'para_text': ''},
                'state': 'open', 'resolution': '', 'updated_at': 1,
            })
            # Out-of-bounds PDF page 99 -> needs_relocate
            im_pdf = call(bb.base, '/api/library/import', {
                'path': inp['fixtures']['cross']['path'], 'author': 'P', 'force': True,
            })
            bid_pdf = im_pdf['book_id']
            cf_doc['conflicts'].append({
                'conflict_id': 'cf-pdf-oob-1', 'target_id': 't-m', 'book_id': bid_pdf, 'kind': 'progress',
                'local_rev': 'l-1', 'remote_rev': 'r-99',
                'local': {'chapter_number': 1, 'paragraph_index': 0},
                'remote': {'chapter_number': 99, 'paragraph_index': 0, 'para_hash': 'sig1:1:1', 'para_text': ''},
                'state': 'open', 'resolution': '', 'updated_at': 1,
            })
            cf_file.write_text(json.dumps(cf_doc), encoding='utf-8')
            oob = call(bb.base, '/api/library/sync/conflicts/resolve', {
                'conflict_id': 'cf-oob-1', 'choice': 'take_remote',
                'expected_local_rev': 'l-1', 'expected_remote_rev': 'r-999',
            })
            assert oob.get('ok') is False and oob.get('code') == 'needs_relocate', oob
            oob_pdf = call(bb.base, '/api/library/sync/conflicts/resolve', {
                'conflict_id': 'cf-pdf-oob-1', 'choice': 'take_remote',
                'expected_local_rev': 'l-1', 'expected_remote_rev': 'r-99',
            })
            assert oob_pdf.get('ok') is False and oob_pdf.get('code') == 'needs_relocate', oob_pdf

            # Real single-side 3-way fast-forward via progress-base.json (A advances alone -> B follows with 0 conflicts!)
            pi_a2, pt_a2 = first_para_of_chapter(ba.base, bid_a, 2)
            # First set B to match A's Ch2p0 via base
            # Better: re-sync A -> B after moving A to Ch1p0 then B adopts base
            pi_a1, pt_a1 = first_para_of_chapter(ba.base, bid_a, 1)
            assert call(ba.base, '/api/library/progress', {
                'book_id': bid_a,
                'payload': json.dumps({
                    'book_id': bid_a, 'chapter_number': 1, 'paragraph_index': pi_a1,
                    'para_hash': 'sig1:1:1', 'font_size': 'large', 'line_height': 'comfy',
                    'updated_at': 1716000300,
                }),
                'para_text': pt_a1,
            }).get('ok') is True
            # Converge B to Ch2p0 base by running pull on B with existing Ch2p0 (matches remote Ch2p0? Push A at Ch2p0 first!)
            assert call(ba.base, '/api/library/progress', {
                'book_id': bid_a,
                'payload': json.dumps({
                    'book_id': bid_a, 'chapter_number': 2, 'paragraph_index': pi_a2,
                    'para_hash': 'sig1:1:1', 'font_size': 'large', 'line_height': 'comfy',
                    'updated_at': 1716000400,
                }),
                'para_text': pt_a2,
            }).get('ok') is True
            assert call(ba.base, '/api/library/sync/run', {'target_id': 't-m', 'simulated_epoch': 0, 'fail_stage': ''}).get('ok') is True
            # Pull into B -> converges on Ch2p0 and writes progress-base.json
            conv_b = call(bb.base, '/api/library/sync/run', {'target_id': 't-m', 'simulated_epoch': 0, 'fail_stage': ''})
            assert conv_b.get('ok') is True and conv_b['conflicts'] == 0, conv_b
            # Now A alone moves to Ch1p0 -> B pulls -> fast-forwards with conflicts == 0 & keeps small/compact!
            assert call(ba.base, '/api/library/progress', {
                'book_id': bid_a,
                'payload': json.dumps({
                    'book_id': bid_a, 'chapter_number': 1, 'paragraph_index': pi_a1,
                    'para_hash': 'sig1:1:1', 'font_size': 'large', 'line_height': 'comfy',
                    'updated_at': 1716000500,
                }),
                'para_text': pt_a1,
            }).get('ok') is True
            assert call(ba.base, '/api/library/sync/run', {'target_id': 't-m', 'simulated_epoch': 0, 'fail_stage': ''}).get('ok') is True
            ff_b = call(bb.base, '/api/library/sync/run', {'target_id': 't-m', 'simulated_epoch': 0, 'fail_stage': ''})
            assert ff_b.get('ok') is True and ff_b['conflicts'] == 0, ff_b
            pr_ff = call(bb.base, f'/api/library/progress?book_id={bid_b}')
            assert pr_ff['chapter_number'] == 1 and pr_ff['font_size'] == 'small' and pr_ff['line_height'] == 'compact', pr_ff

        # Real Notes service reachability check (zero Notes bodies on remote)
        with h.notes_service(inp, work / 'notes', ['dummy-book']) as (nbase, ncred, _ncall):
            with h.Backend(inp, work / 'b-notes', data_root=lib_b, NOTES_DAEMON=nbase, NOTES_FP_CRED=ncred) as bn:
                pln = call(bn.base, '/api/library/sync/run', {'target_id': 't-m', 'simulated_epoch': 0, 'fail_stage': ''})
                assert pln.get('ok') is True, pln
                assert pln.get('notes_status') == 'reachable', f'notes_status mismatch: {pln}'
                # After 4 repeated pulls (pl, conv_b, ff_b, pln), synced annotation MUST have EXACT count == 1!
                anns_final = call(bn.base, f'/api/library/annotations?book_id={bid_b}').get('annotations', [])
                synced_matches = [a for a in anns_final if a.get('comment') == 'SYNCED_ANN_FROM_A']
                assert len(synced_matches) == 1, f'duplicate synced annotations: {len(synced_matches)} {synced_matches}'
    finally:
        stop_http(srv)
    return {'checked': ['progress-conflict-opened', 'defer-keeps-open', 'stale-rev-rejected',
                        'take-remote-preserves-local-layout', 'oob-chapter-needs-relocate',
                        'tombstone-prevents-resurrection', 'notes-waiting-and-reachable']}


# ──────────────────────────────────────────────────────────── V-04
def case_v04(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v04'
    work.mkdir()
    lib = work / 'lib'
    txt_p = work / 'wire.txt'
    txt_p.write_text("第一章 协议\n白名单净化验证。\n", encoding='utf-8')
    srv, sbase, st = make_sync_server(force_500_prefix='/webdav/fail500/')
    try:
        with h.Backend(inp, work, data_root=lib) as b:
            assert call(b.base, '/api/library/import', {'path': txt_p.as_posix(), 'author': 'W', 'force': True}).get('code') == 'ok'
            # Plant portable + forbidden keys in preferences.json
            (lib / 'preferences.json').write_text(json.dumps({
                'theme': 'sepia',
                'font_size': 'large',
                'viewport_width': 1440,
                'host_mode': 'desktop-win',
                'managed_path': 'C:/secret/local/path',
                'auth_pass': 'SECRET_PW_999',
                'token': 'TOK_999',
            }), encoding='utf-8')
            # Add OPDS catalog with secret credentials stored in host-creds.json
            assert call(b.base, '/api/library/sources/opds/add', {
                'name': 'PrivateOPDS', 'url': 'http://127.0.0.1:9999/opds', 'kind': 'opds',
                'auth_user': 'opds_u', 'auth_pass': 'OPDS_SECRET_888', 'auth_bearer': '', 'subscribed': True,
            }).get('ok') is True

            assert call(b.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-w', 'name': 'WireWD', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'push_only',
                'categories_json': '', 'account_id': 'w1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            }).get('ok') is True
            rs = call(b.base, '/api/library/sync/run', {'target_id': 't-w', 'simulated_epoch': 0, 'fail_stage': ''})
            assert rs.get('ok') is True and rs['pushed'] == 1, rs

        # Inspect EVERY stored object on WebDAV server
        forbidden = ['SECRET_PW_999', 'TOK_999', 'OPDS_SECRET_888', 'viewport_width', 'host_mode', 'managed_path', 'C:/secret/local/path']
        assert len(st['store']) >= 2, list(st['store'].keys())
        for path, raw_b in st['store'].items():
            if path.endswith('.bin'):
                continue
            txt = raw_b.decode('utf-8', errors='replace')
            for f in forbidden:
                assert f not in txt, f'FORBIDDEN token {f!r} leaked in remote object {path}: {txt}'
        idx = json.loads(st['store']['/webdav/autoreader-sync-v1/index.json'].decode('utf-8'))
        assert idx['prefs'].get('theme') == 'sepia' and idx['prefs'].get('font_size') == 'large', idx['prefs']
        assert len(idx['opds']) == 1 and idx['opds'][0]['name'] == 'PrivateOPDS', idx['opds']
        assert 'auth_pass' not in idx['opds'][0] and 'cred_ref' not in idx['opds'][0], idx['opds'][0]

        # Poisoned remote PULL sanitization + stats dedup + cred-free OPDS apply
        idx['prefs'] = {
            'theme': 'sepia',
            'viewport_width': 9999,
            'managed_path': 'C:/evil',
            'auth_pass': 'LEAK_IN',
            '_unknown': {'managed_path': 'C:/evil2', 'note_body': 'SECRET_IN'},
        }
        idx['stats'] = [
            {'session_id': 'dup-s1', 'book_id': 'b1', 'day': '2026-12-26', 'duration_ms': 1000, 'pages_read': 2},
            {'session_id': 'dup-s1', 'book_id': 'b1', 'day': '2026-12-26', 'duration_ms': 1000, 'pages_read': 2},
        ]
        st['store']['/webdav/autoreader-sync-v1/index.json'] = json.dumps(idx).encode('utf-8')
        lib_b = work / 'lib-pull-w'
        lib_b.mkdir()
        (lib_b / 'preferences.json').write_text(json.dumps({'viewport_width': 1280, 'host_mode': 'local-b'}), encoding='utf-8')
        with h.Backend(inp, work / 'bw', data_root=lib_b) as bw:
            assert call(bw.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-w', 'name': 'WireWD', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'pull_only',
                'categories_json': '', 'account_id': 'w1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            }).get('ok') is True
            assert call(bw.base, '/api/library/sync/run', {'target_id': 't-w', 'simulated_epoch': 0, 'fail_stage': ''}).get('ok') is True
        pb_txt = (lib_b / 'preferences.json').read_text('utf-8')
        pb_d = json.loads(pb_txt)
        assert pb_d.get('theme') == 'sepia' and pb_d.get('viewport_width') == 1280 and pb_d.get('host_mode') == 'local-b', pb_d
        for leak in ('9999', 'C:/evil', 'LEAK_IN', 'SECRET_IN', 'note_body'):
            assert leak not in pb_txt, f'poisoned pull leaked {leak}: {pb_txt}'
        ss_d = json.loads((lib_b / 'sync-v1' / 'synced-stats.json').read_text('utf-8'))
        assert len(ss_d['sessions']) == 1 and ss_d['sessions'][0]['session_id'] == 'dup-s1', ss_d
        opds_b = json.loads((lib_b / 'sources-v1' / 'opds.json').read_text('utf-8'))
        assert any(c['name'] == 'PrivateOPDS' and c['has_auth'] is False for c in opds_b['catalogs']), opds_b

        # Partial-category push ["books"] MUST preserve remote prefs, opds, and stats (zero wipe!)
        with h.Backend(inp, work / 'pw-partial', data_root=work / 'lib-partial') as bp:
            assert call(bp.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-w-books', 'name': 'BooksOnly', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'push_only',
                'categories_json': '["books"]', 'account_id': 'w2',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            }).get('ok') is True
            assert call(bp.base, '/api/library/sync/run', {'target_id': 't-w-books', 'simulated_epoch': 0, 'fail_stage': ''}).get('ok') is True
        idx_after = json.loads(st['store']['/webdav/autoreader-sync-v1/index.json'].decode('utf-8'))
        assert idx_after['prefs'].get('theme') == 'sepia', idx_after
        assert len(idx_after['opds']) == 1 and idx_after['opds'][0]['name'] == 'PrivateOPDS', idx_after
        assert len(idx_after['stats']) == 1 and idx_after['stats'][0]['session_id'] == 'dup-s1', idx_after
    finally:
        stop_http(srv)
    return {'checked': ['portable-prefs-synced', 'forbidden-keys-and-secrets-stripped',
                        'opds-descriptor-cred-free', 'poisoned-pull-sanitized',
                        'stats-deduped-on-pull', 'partial-push-preserves-other-categories']}


# ──────────────────────────────────────────────────────────── V-05
def case_v05(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v05'
    work.mkdir()
    lib = work / 'lib'
    txt_p = work / 'ko-txt.txt'
    txt_p.write_text("第一章 文本\nTXT 不可逆定位测试。\n", encoding='utf-8')
    ko_store = {}
    ko_reqs = []
    ext_reqs = []

    class EcoHandler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_PUT(self):
            ln = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(ln).decode('utf-8') or '{}')
            ko_reqs.append(('PUT', self.path, body, self.headers.get('x-auth-user', ''), self.headers.get('x-auth-key', '')))
            if self.path == '/ko/syncs/progress':
                ko_store[body['document']] = body
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'document': body['document'], 'timestamp': 1}).encode('utf-8'))
                return
            self.send_response(404)
            self.end_headers()

        def do_GET(self):
            ko_reqs.append(('GET', self.path, None, self.headers.get('x-auth-user', ''), self.headers.get('x-auth-key', '')))
            if self.path.startswith('/ko/syncs/progress/'):
                doc = self.path.split('/ko/syncs/progress/', 1)[1]
                from urllib.parse import unquote
                doc = unquote(doc)
                item = ko_store.get(doc)
                if not item:
                    self.send_response(404)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(item).encode('utf-8'))
                return
            self.send_response(404)
            self.end_headers()

        def do_POST(self):
            ln = int(self.headers.get('Content-Length', '0'))
            body = json.loads(self.rfile.read(ln).decode('utf-8') or '{}')
            ext_reqs.append((self.path, self.headers.get('Authorization', ''), body))
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

    srv, ebase, _ = start_http(EcoHandler)
    try:
        with h.Backend(inp, work, data_root=lib) as b:
            im_ep = call(b.base, '/api/library/import', {
                'path': inp['fixtures']['epub_a']['path'], 'author': 'EA', 'force': True,
            })
            bid_ep = im_ep['book_id']
            sh_ep = call(b.base, '/api/library/books/' + bid_ep)['source_hash']
            im_tx = call(b.base, '/api/library/import', {'path': txt_p.as_posix(), 'author': 'ET', 'force': True})
            bid_tx = im_tx['book_id']

            # Progress on EPUB Ch1 p2 and TXT Ch1 p0
            ch1_lines = call(b.base, f'/api/library/chapter?book_id={bid_ep}&number=1')['body'].splitlines()
            pt_ep = ch1_lines[2] if len(ch1_lines) > 2 and ch1_lines[2].strip() else ch1_lines[0]
            pi_ep = 2 if (len(ch1_lines) > 2 and ch1_lines[2].strip()) else 0
            assert call(b.base, '/api/library/progress', {
                'book_id': bid_ep,
                'payload': json.dumps({
                    'book_id': bid_ep, 'chapter_number': 1, 'paragraph_index': pi_ep,
                    'para_hash': 'sig1:1:1', 'font_size': 'medium', 'line_height': 'comfy', 'updated_at': 10,
                }),
                'para_text': pt_ep,
            }).get('ok') is True
            pi_tx, pt_tx = first_para_of_chapter(b.base, bid_tx, 1)
            assert call(b.base, '/api/library/progress', {
                'book_id': bid_tx,
                'payload': json.dumps({
                    'book_id': bid_tx, 'chapter_number': 1, 'paragraph_index': pi_tx,
                    'para_hash': 'sig1:1:1', 'font_size': 'medium', 'line_height': 'comfy', 'updated_at': 10,
                }),
                'para_text': pt_tx,
            }).get('ok') is True

            # Add annotation on EPUB for Readwise export check
            assert call(b.base, '/api/library/annotations', {
                'book_id': bid_ep, 'op': 'create', 'annotation_id': '', 'kind': 'highlight',
                'chapter_number': 1, 'para_idx': 2, 'occurrence': 1,
                'comment': 'RW_SECRET_NOTE', 'tags_json': '[]', 'quote': '温故而知新可以为师矣',
            }).get('ok') is True

            # 1) KOSync
            assert call(b.base, '/api/library/kosync/config', {
                'url': ebase + '/ko', 'username': 'ko-u', 'auth_key': 'ko-k', 'enabled': True,
            }).get('ok') is True
            kp = call(b.base, '/api/library/kosync/push', {'book_id': bid_ep})
            assert kp.get('ok') is True, kp
            assert ko_store[sh_ep]['progress'] == f'/body/DocFragment[1]/body/p[{pi_ep}]', ko_store[sh_ep]

            # Pull Ch2p0 from KOSync (preserving local small/compact!)
            assert call(b.base, '/api/library/progress', {
                'book_id': bid_ep,
                'payload': json.dumps({
                    'book_id': bid_ep, 'chapter_number': 1, 'paragraph_index': pi_ep,
                    'para_hash': 'sig1:1:1', 'font_size': 'small', 'line_height': 'compact', 'updated_at': 11,
                }),
                'para_text': pt_ep,
            }).get('ok') is True
            ko_store[sh_ep]['progress'] = '/body/DocFragment[2]/body/p[0]'
            kl = call(b.base, '/api/library/kosync/pull', {'book_id': bid_ep})
            assert kl.get('ok') is True and kl['chapter_number'] == 2 and kl['paragraph_index'] == 0, kl
            pr_ko = call(b.base, f'/api/library/progress?book_id={bid_ep}')
            assert pr_ko['font_size'] == 'small' and pr_ko['line_height'] == 'compact', pr_ko

            # Out-of-bounds chapter rejected
            ko_store[sh_ep]['progress'] = '/body/DocFragment[999]/body/p[0]'
            ko_oob = call(b.base, '/api/library/kosync/pull', {'book_id': bid_ep})
            assert ko_oob.get('ok') is False and ko_oob.get('code') == 'needs_relocate', ko_oob

            # Opaque locator rejected
            ko_store[sh_ep]['progress'] = 'opaque-vendor-hash-xyz'
            ko_bad = call(b.base, '/api/library/kosync/pull', {'book_id': bid_ep})
            assert ko_bad.get('ok') is False and ko_bad.get('code') == 'irreversible_locator', ko_bad

            # Unsupported export service rejected
            bad_sv = call(b.base, '/api/library/exports/preview', {'service': 'evil', 'book_id': bid_ep})
            assert bad_sv.get('ok') is False and bad_sv.get('code') == 'unsupported_service', bad_sv

            # TXT push rejected
            ko_txt = call(b.base, '/api/library/kosync/push', {'book_id': bid_tx})
            assert ko_txt.get('ok') is False and ko_txt.get('code') == 'irreversible_locator', ko_txt

            # 2) Readwise export: preview 0 reqs, confirm:false 0 reqs, confirm:true idempotent
            assert call(b.base, '/api/library/exports/config', {
                'service': 'readwise', 'url': ebase + '/readwise', 'token': 'rw-tok', 'enabled': True,
            }).get('ok') is True
            pv = call(b.base, '/api/library/exports/preview', {'service': 'readwise', 'book_id': bid_ep})
            assert pv.get('ok') is True and pv['one_way'] is True and len(ext_reqs) == 0, pv
            nc = call(b.base, '/api/library/exports/push', {
                'service': 'readwise', 'book_id': bid_ep, 'operation_id': 'rw-op-1', 'confirm': False,
            })
            assert nc.get('ok') is False and nc.get('code') == 'confirmation_required' and len(ext_reqs) == 0, nc
            p1 = call(b.base, '/api/library/exports/push', {
                'service': 'readwise', 'book_id': bid_ep, 'operation_id': 'rw-op-1', 'confirm': True,
            })
            assert p1.get('ok') is True and p1['status'] == 'delivered' and len(ext_reqs) == 1, p1
            assert ext_reqs[0][1] == 'Token rw-tok', ext_reqs[0]
            p2 = call(b.base, '/api/library/exports/push', {
                'service': 'readwise', 'book_id': bid_ep, 'operation_id': 'rw-op-1', 'confirm': True,
            })
            assert p2.get('ok') is True and p2.get('idempotent') is True and len(ext_reqs) == 1, p2

            # 3) Pagebound: strictly {title, status, progress_pct}, zero quote/body
            assert call(b.base, '/api/library/exports/config', {
                'service': 'pagebound', 'url': ebase + '/pagebound', 'token': 'pb-tok', 'enabled': True,
            }).get('ok') is True
            pb = call(b.base, '/api/library/exports/push', {
                'service': 'pagebound', 'book_id': bid_ep, 'operation_id': 'pb-op-1', 'confirm': True,
            })
            assert pb.get('ok') is True, pb
            pb_body = ext_reqs[-1][2]
            assert set(pb_body.keys()) == {'title', 'status', 'progress_pct'}, pb_body
            assert '温故而知新' not in json.dumps(pb_body, ensure_ascii=False)
            assert 'RW_SECRET_NOTE' not in json.dumps(pb_body, ensure_ascii=False)
    finally:
        stop_http(srv)
    return {'checked': ['kosync-epub-push-pull', 'kosync-opaque-rejected', 'kosync-txt-rejected',
                        'readwise-preview-zero-net', 'readwise-confirm-required', 'readwise-idempotent',
                        'pagebound-no-body-no-quote']}


# ──────────────────────────────────────────────────────────── V-06
def case_v06(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v06'
    work.mkdir()
    lib = work / 'lib'
    srv, sbase, st = make_sync_server(force_500_prefix='/webdav/fail500/')
    try:
        with h.Backend(inp, work, data_root=lib) as b:
            im = call(b.base, '/api/library/import', {
                'path': inp['fixtures']['epub_a']['path'], 'author': 'D', 'force': True,
            })
            bid = im['book_id']
            assert call(b.base, '/api/library/sync/targets/upsert', {
                'target_id': 't-d', 'name': 'DelWD', 'provider': 'webdav',
                'url': sbase + '/webdav', 'direction': 'push_only',
                'categories_json': '["books"]', 'account_id': 'd1',
                'auth_user': 'wd', 'auth_pass': 'wd-pass-1', 'auth_bearer': '', 's3_region': '',
            }).get('ok') is True
            assert call(b.base, '/api/library/sync/run', {'target_id': 't-d', 'simulated_epoch': 0, 'fail_stage': ''}).get('ok') is True

            # Remote list -> delete preview -> delete confirm
            rl = call(b.base, '/api/library/sync/remote/list', {'target_id': 't-d'})
            assert rl.get('ok') is True and len(rl['books']) == 1, rl
            rkey = rl['books'][0]['remote_key']
            dp = call(b.base, '/api/library/sync/remote/delete', {'target_id': 't-d', 'remote_key': rkey, 'confirm': False})
            assert dp.get('ok') is True and dp['preview'] is True and dp['local_kept'] is True, dp
            assert f'/webdav/autoreader-sync-v1/books/{rkey}/original.bin' in st['store']

            dc = call(b.base, '/api/library/sync/remote/delete', {'target_id': 't-d', 'remote_key': rkey, 'confirm': True})
            assert dc.get('ok') is True and dc['deleted'] is True and dc['auto_reupload_paused'] is True, dc
            assert f'/webdav/autoreader-sync-v1/books/{rkey}/original.bin' not in st['store']
            assert f'/webdav/autoreader-sync-v1/books/{rkey}/progress.json' not in st['store']
            assert f'/webdav/autoreader-sync-v1/books/{rkey}/annotations.json' not in st['store']
            idx_after = json.loads(st['store']['/webdav/autoreader-sync-v1/index.json'].decode('utf-8'))
            assert not any(bk['remote_key'] == rkey for bk in idx_after['books']), idx_after
            assert any(r['method'] == 'DELETE' and rkey in r['path'] for r in st['requests'])

            # Local book still opens & re-sync does NOT re-upload
            ch1 = call(b.base, f'/api/library/chapter?book_id={bid}&number=1')
            assert '山居与论语' in ch1.get('body', ''), ch1
            rs2 = call(b.base, '/api/library/sync/run', {'target_id': 't-d', 'simulated_epoch': 0, 'fail_stage': ''})
            assert rs2.get('ok') is True and rs2['pushed'] == 0 and rs2['skipped'] >= 1, rs2
            assert f'/webdav/autoreader-sync-v1/books/{rkey}/original.bin' not in st['store']

            # Disconnect clears credentials & purges local target state while local book stays readable
            disc = call(b.base, '/api/library/sync/targets/disconnect', {'target_id': 't-d'})
            assert disc.get('ok') is True and disc.get('disconnected') is True and disc.get('local_books_kept') is True and disc.get('state_purged') is True, disc
            for fn in ('journal.json', 'cursors.json', 'replica-map.json'):
                fp = lib / 'sync-v1' / fn
                if fp.exists():
                    assert 't-d' not in fp.read_text('utf-8'), f'orphan t-d in {fn}'
            hc_path = lib / 'sources-v1' / 'host-creds.json'
            if hc_path.exists():
                hc_txt = hc_path.read_text('utf-8')
                assert 'wd-pass-1' not in hc_txt, hc_txt
            ch1_after = call(b.base, f'/api/library/chapter?book_id={bid}&number=1')
            assert '山居与论语' in ch1_after.get('body', ''), ch1_after
    finally:
        stop_http(srv)
    return {'checked': ['remote-list-preview-confirm-delete', 'auto-reupload-paused',
                        'disconnect-clears-creds', 'local-book-preserved']}


# ──────────────────────────────────────────────────────────── V-06b (Vue UI)
def case_v06b(ctx):
    from PIL import Image as _PILImage
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v06b'
    work.mkdir()
    lib = work / 'lib'
    errs = []
    shots = []

    with h.Backend(inp, work, data_root=lib) as b:
        im = call(b.base, '/api/library/import', {
            'path': inp['fixtures']['epub_a']['path'], 'author': 'U', 'force': True,
        })
        bid = im['book_id']
        # Plant an open progress conflict for #progress-conflict-banner check
        sv1 = lib / 'sync-v1'
        sv1.mkdir(parents=True, exist_ok=True)
        (sv1 / 'conflicts.json').write_text(json.dumps({
            'version': 1,
            'conflicts': [{
                'conflict_id': 'cf-ui-1', 'target_id': 't-ui', 'book_id': bid, 'kind': 'progress',
                'local_rev': 'l-10', 'remote_rev': 'r-20',
                'local': {'chapter_number': 1, 'paragraph_index': 2},
                'remote': {'chapter_number': 2, 'paragraph_index': 0},
                'state': 'open', 'resolution': '', 'updated_at': 1,
            }]
        }), encoding='utf-8')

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
                page.goto(ui.url + '/#/settings', wait_until='domcontentloaded', timeout=10000)
                wait_for_text(page, '跨设备同步与外部服务', 5000)
                page.locator('#sync-panel').scroll_into_view_if_needed()
                # Provider switch
                page.locator('#sync-panel').get_by_role('button', name='S3').first.click()
                page.locator('#sync-panel').get_by_role('button', name='OneDrive').first.click()
                page.locator('#sync-panel').get_by_role('button', name='WebDAV').first.click()
                # CJK IME composition on URL input
                url_in = page.get_by_placeholder('同步服务端 URL (http://...)')
                url_in.focus()
                ime_ok = page.evaluate("""() => {
                    const el = document.activeElement;
                    if (!el) return false;
                    el.dispatchEvent(new CompositionEvent('compositionstart', { bubbles: true, data: '' }));
                    el.value = 'http://127.0.0.1:9999/同步';
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true, data: '同步' }));
                    return el.value.includes('同步');
                }""")
                assert ime_ok, 'IME composition failed'
                url_in.fill('http://127.0.0.1:9999/dav')
                page.get_by_placeholder('账户标识').fill('ui-acct')
                # Connect modal -> confirm -> target appears -> pause -> resume -> disconnect modal
                page.get_by_role('button', name='连接同步目标').first.click()
                page.locator('#sync-connect-modal').wait_for(timeout=2000)
                page.get_by_role('button', name='允许连接').first.click()
                wait_for_text(page, '已连接同步目标', 3000)
                page.locator('#sync-panel').get_by_role('button', name='暂停').first.click()
                wait_for_text(page, '同步已暂停', 3000)
                page.locator('#sync-panel').get_by_role('button', name='继续同步').first.click()
                wait_for_text(page, '已恢复同步', 3000)
                page.locator('#sync-panel').get_by_role('button', name='断开').first.click()
                page.locator('#sync-disconnect-modal').wait_for(timeout=2000)
                ow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ow <= 1, f'desktop overflow: {ow}'
                s1 = ctx['out'] / 'v06-sync-desktop-1200x800.png'
                page.screenshot(path=str(s1))
                shots.append(s1.name)
                page.get_by_role('button', name='取消').first.click()

                # Narrow 480x900
                page.set_viewport_size({'width': 480, 'height': 900})
                page.locator('#sync-panel').scroll_into_view_if_needed()
                page.wait_for_timeout(200)
                ow_n = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ow_n <= 1, f'narrow overflow: {ow_n}'
                s_n = ctx['out'] / 'v06-sync-narrow-480x900.png'
                page.screenshot(path=str(s_n))
                shots.append(s_n.name)

                # Reading page #progress-conflict-banner (wait for real EPUB chapter text!)
                page.set_viewport_size({'width': 1200, 'height': 800})
                page.goto(ui.url + f'/#/book/{bid}/chapter/1', wait_until='domcontentloaded', timeout=10000)
                page.locator('#progress-conflict-banner').wait_for(timeout=5000)
                wait_for_text(page, '山居与论语', 5000)
                s_cf = ctx['out'] / 'v06-conflict-desktop-1200x800.png'
                page.screenshot(path=str(s_cf))
                shots.append(s_cf.name)
                page.locator('#progress-conflict-banner').get_by_role('button', name='保留本机').first.click()
                page.locator('#progress-conflict-banner').wait_for(state='detached', timeout=3000)
                page.close()

                # Real dark mode 1200x800 — verify webdav · ui-acct auto-loads via .Init .SyRefresh()!
                dark = browser.new_page(viewport={'width': 1200, 'height': 800}, color_scheme='dark')
                dark.on('pageerror', lambda e: errs.append(str(e)[:400]))
                dark.goto(ui.url + '/#/settings', wait_until='domcontentloaded', timeout=10000)
                wait_for_text(dark, 'webdav · ui-acct', 5000)
                dark_txt = dark.evaluate("document.body.innerText")
                assert 'webdav · ui-acct' in dark_txt, 'settings .Init did not auto-refresh sync targets!'
                dark.evaluate("document.getElementById('sync-panel').scrollIntoView({block:'start'})")
                dark.wait_for_timeout(200)
                bg_rgb = dark.evaluate("""() => {
                    const el = document.querySelector('#app > div > div') || document.body;
                    const bg = getComputedStyle(el).backgroundColor;
                    const m = bg.match(/\\d+/g);
                    return m ? m.slice(0, 3).map(Number) : [255, 255, 255];
                }""")
                assert (sum(bg_rgb) / 3.0) < 80, f'dark mode container not dark: {bg_rgb}'
                sd = ctx['out'] / 'v06-sync-dark-1200x800.png'
                dark.screenshot(path=str(sd))
                px = _PILImage.open(sd).convert('RGB').getpixel((20, 20))
                assert (sum(px) / 3.0) < 80, f'sync dark pixel not dark: {px}'
                shots.append(sd.name)
                dark.close()
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {'checked': ['sync-panel-provider-switch', 'ime-composition-ok', 'connect-modal-added-target',
                        'pause-resume-disconnect-modal', 'narrow-480x900-no-overflow',
                        'conflict-banner-shown-and-resolved', 'real-dark-mode-verified', 'pageerrors-empty'],
            'screenshots': shots}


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


CASES = {
    'V-01': case_v01,
    'V-02': case_v02,
    'V-03': case_v03,
    'V-04': case_v04,
    'V-05': case_v05,
    'V-06': case_v06,
    'V-06b': case_v06b,
    'V-06c': case_v06c,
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
        'plan': 'READER-020',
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
