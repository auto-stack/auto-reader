#!/usr/bin/env python3
"""READER-009 C01/C04 API leg. Real HTTP, private files, production .at code.

This does not claim picker, UI, IME, accessibility or visual acceptance.
"""
import argparse
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import time
import traceback
import urllib.error
import urllib.request
import zlib

from verify_readest_workspace import cover_epub, tiny_png

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = {
    'txt', 'markdown', 'epub', 'duplicate', 'bad_utf8', 'bad_epub',
    'begin_rejections', 'book_wire_limit', 'cover_wire_limit', 'size_mismatch',
    'cancel_pending', 'cancel_received', 'cancel_inflight', 'disconnect',
    'ticket_reuse', 'unknown_handle', 'corrupt_ticket', 'corrupt_bytes', 'expiry',
    'cover_png', 'cover_jpeg', 'cover_webp', 'cover_bad_magic', 'cover_catalog_write_failure',
    'cover_clear_write_failure', 'cover_clear', 'book_size_boundary', 'cover_size_boundary',
    'cancel_late_receive', 'orphan_expiry',
}


def source_identity():
    paths = sorted((ROOT / 'src/back').glob('*.at'))
    paths += [ROOT / 'pac.at', Path(__file__).resolve(),
              ROOT / 'tests/product/verify_readest_workspace.py']
    files = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    def _dep_rev(name):
        d = ROOT.parent / name
        if (d / '.git').exists():
            return subprocess.check_output(['git', '-C', str(d), 'rev-parse', 'HEAD'], text=True).strip()
        for envk in ('AUTO_' + name.upper().replace('-', '_') + '_ROOT',):
            ep = os.environ.get(envk)
            if ep and (Path(ep) / '.git').exists():
                return subprocess.check_output(['git', '-C', ep, 'rev-parse', 'HEAD'], text=True).strip()
        return 'non-git-or-unavailable:' + str(d)
    dependencies = {name: _dep_rev(name)
                    for name in ['auto-lang', 'auto-ui', 'auto-man', 'auto-web', 'auto-down']}
    return dict(commit=subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],
                                               text=True).strip(), files=files, dependencies=dependencies)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--auto-bin')
    ap.add_argument('--server-bin', help='Prebuilt Reader backend binary: run with zero build / no auto service')
    ap.add_argument('--engine-assets', help='Managed engine-assets directory for --server-bin')
    ap.add_argument('--server', choices=['vm', 'rust'], required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--toolchain-root')
    args = ap.parse_args()
    if args.server_bin is None and (not args.auto_bin or not args.toolchain_root):
        ap.error('auto service mode requires --auto-bin and --toolchain-root')
    out = Path(args.out_dir).resolve()
    assert not out.exists(), 'A fresh owned output directory is required'
    out.mkdir(parents=True)
    source_before = source_identity()
    data = out / 'reader-data'
    data.mkdir()
    results = {}
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    group = ROOT.parent
    (out / 'TMP').mkdir()
    if args.server_bin is not None:
        engine_assets = Path(args.engine_assets).resolve().as_posix() if args.engine_assets else str(ROOT / 'src/assets/engine-assets')
        env = dict(os.environ, AUTO_READER_DATA=data.as_posix(),
                   AUTO_HTTP_PORT=str(port), AUTO_HTTP_BASE=base, AUTO_READER_PUBLIC_BASE=base,
                   AUTO_READER_ENGINE_ASSETS=engine_assets,
                   AUTO_HTTP_STEP_BUDGET='1000000000', AUTO_HTTP_REQUEST_TIMEOUT_MS='300000',
                   PYTHONUTF8='1', RUSTC_WRAPPER='',
                   TEMP=str(out / 'TMP').upper(), TMP=str(out / 'TMP').upper())
        server_cmd = [str(Path(args.server_bin).resolve())]
        ready_timeout = 30
    else:
        toolchain = Path(args.toolchain_root).resolve()
        env = dict(os.environ, AUTO_READER_DATA=data.as_posix(),
                   AUTO_LANG_ROOT=str(group / 'auto-lang'), AUTO_UI_ROOT=str(group / 'auto-ui'),
                   AUTO_WEB_ROOT=str(group / 'auto-web'),
                   AUTO_UI_TOOL_BIN=str(toolchain / 'debug/auto-ui-tool.exe'),
                   CARGO_TARGET_DIR=str(toolchain), TEMP=str(out / 'TMP').upper(),
                   TMP=str(out / 'TMP').upper())
        server_cmd = [args.auto_bin, 'service', '--server', args.server, '-B', str(port)]
        ready_timeout = 600 if args.server == 'rust' else 60

    def record(case, **detail):
        assert case in REQUIRED and case not in results
        results[case] = dict(outcome='PASS', **detail)
        print(json.dumps(dict(case=case, **results[case]), ensure_ascii=False), flush=True)

    def request(path, body=None, method=None, content_type='application/json', chunked=False):
        payload = json.dumps(body, ensure_ascii=False).encode() if isinstance(body, dict) else body
        method = method or ('POST' if payload is not None else 'GET')
        if chunked:
            conn = http.client.HTTPConnection('127.0.0.1', port, timeout=120)
            chunks = (payload[i:i + 65536] for i in range(0, len(payload), 65536))
            conn.request(method, path, chunks, {'Content-Type': content_type}, encode_chunked=True)
            r = conn.getresponse()
            status, raw = r.status, r.read()
            conn.close()
        else:
            req = urllib.request.Request(base + path, data=payload, method=method,
                                         headers={'Content-Type': content_type})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    status, raw = r.status, r.read()
            except urllib.error.HTTPError as error:
                status, raw = error.code, error.read()
        value = json.loads(raw)
        for _ in range(2):
            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except json.JSONDecodeError:
                    break
        return status, value

    def post(endpoint, **body):
        status, result = request(endpoint, body)
        assert status == 200, (endpoint, status, result)
        return result

    def fingerprint():
        return {str(p.relative_to(data)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in data.rglob('*') if p.is_file() and 'uploads-v1' not in p.parts}

    def begin(name, blob, kind='book', size=None):
        result = post('/api/library/uploads/begin', name=name, kind=kind,
                      size=len(blob) if size is None else size)
        assert result.get('ok') is True, result
        return result['handle']

    def upload(name, blob, kind='book'):
        handle = begin(name, blob, kind)
        status, reply = request('/api/library/uploads/' + handle, blob,
                                content_type='application/octet-stream')
        assert status == 201 and reply['ok'], (status, reply)
        original = data / 'uploads-v1/objects' / reply['path']
        assert original.read_bytes() == blob
        return handle

    def finish(handle):
        return post('/api/library/import-upload', handle=handle, author='', force=False)

    def checked_book(name, blob, case):
        started = time.monotonic()
        handle = upload(name, blob)
        result = finish(handle)
        assert result['code'] == 'ok', result
        book_id = result['book_id']
        library = json.loads((data / 'library.json').read_text(encoding='utf-8'))
        row = next(b for b in library['books'] if b['book_id'] == book_id)
        managed = Path(row['managed_path'])
        assert managed.read_bytes() == blob
        assert row['original_path'] == 'file:' + name
        if case != 'epub':
            assert row['title'] == Path(name).stem
        assert not (data / 'uploads-v1/tickets' / (handle + '.json')).exists()
        record(case, book_id=book_id, seconds=time.monotonic()-started,
               sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob))
        return book_id, handle

    def cover_path(book_id):
        catalog = json.loads((data / 'library-catalog.json').read_text(encoding='utf-8'))
        row = next(b for b in catalog['books'] if b['book_id'] == book_id)
        return data / row['cover'] if row['cover'] else None

    def set_cover(book_id, blob, name):
        handle = upload(name, blob, 'cover')
        result = post('/api/library/catalog/cover-upload', handle=handle, book_id=book_id)
        assert result.get('ok') is True, result
        path = cover_path(book_id)
        assert path.read_bytes() == blob
        return path

    def ticket_file(handle):
        return data / 'uploads-v1/tickets' / (handle + '.json')

    def no_fake_commit(handle):
        stages = list((data / 'uploads-v1/staging').glob('*-' + handle))
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline and any(list(p.iterdir()) for p in stages if p.exists()):
            time.sleep(.1)
        assert not any(list(p.iterdir()) for p in stages if p.exists())
        assert not list((data / 'uploads-v1/objects').glob('*-' + handle + '.*'))

    with (out / 'service.log').open('w', encoding='utf-8') as log:
        proc = subprocess.Popen(server_cmd,
                                cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline = time.monotonic() + ready_timeout
            while time.monotonic() < deadline:
                assert proc.poll() is None, 'Backend exited; see service.log'
                try:
                    status, library = request('/api/library/books')
                    if status == 200 and isinstance(library, dict) and 'books' in library:
                        break
                except (OSError, ValueError):
                    pass
                time.sleep(.3)
            else:
                raise AssertionError('Backend readiness deadline exceeded')
            bid, used_handle = checked_book('中文 书2.txt', '第一章 起点\n正文零一二。\n'.encode(), 'txt')
            checked_book('笔记10.md', '# 目录\n\nMarkdown 正文。\n'.encode(), 'markdown')
            epub_path = Path(cover_epub(str(out)))
            epub_blob = epub_path.read_bytes()
            epub_bid, _ = checked_book('带封面.epub', epub_blob, 'epub')
            checked_book('thirty-MiB.txt', b'A' * 31457280, 'book_size_boundary')
            before = fingerprint()
            result = finish(upload('duplicate.epub', epub_blob))
            assert result['code'] == 'duplicate' and result['existing_id'] == epub_bid
            assert fingerprint() == before
            record('duplicate', existing_id=epub_bid)
            for case, name, blob in [('bad_utf8', '坏编码.txt', b'\xff\x80\x00'),
                                     ('bad_epub', '坏容器.epub', b'PK\x03\x04invalid')]:
                before = fingerprint()
                result = finish(upload(name, blob))
                assert result['code'] not in ('ok', 'duplicate'), result
                assert fingerprint() == before
                record(case, code=result['code'], persistent_files_unchanged=True)
            for name, kind, size in [('bad.exe', 'book', 1), ('../book.txt', 'book', 1),
                                     ('a.txt', 'book', 0), ('a.txt', 'book', 31457281),
                                     ('a.png', 'cover', 8388609), ('a.txt', 'unknown', 1)]:
                before = fingerprint()
                result = post('/api/library/uploads/begin', name=name, kind=kind, size=size)
                assert result.get('ok') is False and fingerprint() == before, result
            record('begin_rejections', rejected=6)
            for case, kind, name, maximum in [('book_wire_limit', 'book', 'limit.txt', 31457280),
                                               ('cover_wire_limit', 'cover', 'limit.png', 8388608)]:
                before = fingerprint()
                handle = begin(name, b'a', kind)
                status, result = request('/api/library/uploads/' + handle,
                                         b'x' * (maximum+1), content_type='application/octet-stream',
                                         chunked=True)
                assert status == 413 and result.get('ok') is False, (status, result)
                no_fake_commit(handle)
                assert fingerprint() == before
                record(case, status=status, persistent_files_unchanged=True)
            handle = begin('mismatch.txt', b'abcd')
            status, result = request('/api/library/uploads/' + handle, b'abc',
                                     content_type='application/octet-stream')
            assert status == 422, (status, result)
            no_fake_commit(handle)
            record('size_mismatch', status=status)
            before = fingerprint()
            handle = begin('cancel.txt', b'abc')
            assert post('/api/library/uploads/cancel', handle=handle).get('ok') is True
            status, result = request('/api/library/uploads/' + handle, b'abc',
                                     content_type='application/octet-stream')
            assert status == 409 and fingerprint() == before, (status, result)
            record('cancel_pending', status=status)
            handle = upload('cancel-received.txt', b'abc')
            assert post('/api/library/uploads/cancel', handle=handle).get('ok') is True
            assert finish(handle).get('ok') is False and fingerprint() == before
            no_fake_commit(handle)
            record('cancel_received', persistent_files_unchanged=True)
            for case, cancel in [('cancel_inflight', True), ('cancel_late_receive', True), ('disconnect', False)]:
                handle = begin(case + '.txt', b'x' * 1048576)
                conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                conn.putrequest('POST', '/api/library/uploads/' + handle)
                conn.putheader('Content-Type', 'application/octet-stream')
                conn.putheader('Content-Length', '1048576')
                conn.endheaders()
                conn.send(b'prefix' * 1000)
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    if json.loads(ticket_file(handle).read_text())['state'] == 'receiving':
                        break
                    time.sleep(.02)
                else:
                    raise AssertionError('Did not observe actual in-flight receiving state')
                if cancel:
                    assert post('/api/library/uploads/cancel', handle=handle).get('ok') is True
                if case == 'cancel_late_receive':
                    # The producer completes despite cancellation. A server-side
                    # tombstone must prevent publication, independently of abort.
                    conn.send(b'x' * (1048576-len(b'prefix' * 1000)))
                    response = conn.getresponse()
                    reply = json.loads(response.read())
                    assert response.status == 409 and reply.get('ok') is False, (response.status, reply)
                conn.close()
                no_fake_commit(handle)
                assert fingerprint() == before
                record(case, persistent_files_unchanged=True, staging_empty=True)
            result = finish(used_handle)
            assert result.get('ok') is False
            record('ticket_reuse', result=result['code'])
            result = finish('00000000-0000-0000-0000-000000000000')
            assert result.get('ok') is False
            record('unknown_handle', result=result['code'])
            handle = begin('corrupt.txt', b'abc')
            tf = ticket_file(handle)
            original = tf.read_bytes()
            bad = original.replace(b'"version":1', b'"version":2')
            assert bad != original
            tf.write_bytes(bad)
            result = finish(handle)
            assert result.get('ok') is False and tf.read_bytes() == bad
            assert fingerprint() == before
            tf.write_bytes(original)
            record('corrupt_ticket', unknown_version_preserved=True)
            handle = upload('changed.txt', b'original')
            target = next((data / 'uploads-v1/objects').glob('*-' + handle + '.*'))
            target.write_bytes(b'changed!')
            result = finish(handle)
            assert result.get('ok') is False and target.read_bytes() == b'changed!'
            assert fingerprint() == before
            record('corrupt_bytes', same_length_corruption_rejected=True)
            handle = begin('expired.txt', b'abc')
            tf = ticket_file(handle)
            value = json.loads(tf.read_text())
            stage = data / 'uploads-v1/staging' / (str(value['created_at']) + '-' + handle)
            value['created_at'] = int(time.time())-901
            aged_stage = stage.with_name(str(value['created_at']) + '-' + handle)
            stage.rename(aged_stage)
            tf.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
            begin('fresh.txt', b'abc')
            assert not tf.exists() and not aged_stage.exists()
            record('expiry', owned_expired_state_removed=True)
            handle = begin('orphan.txt', b'abc')
            tf = ticket_file(handle)
            value = json.loads(tf.read_text())
            stage = data / 'uploads-v1/staging' / (str(value['created_at']) + '-' + handle)
            aged = int(time.time())-901
            aged_stage = stage.with_name(str(aged) + '-' + handle)
            assert stage.resolve().parent == (data / 'uploads-v1/staging').resolve()
            stage.rename(aged_stage)
            tf.unlink()  # Simulated crash after creating private bytes, before ticket durability.
            (aged_stage / '.upload730-999999.part').write_bytes(b'orphan staging')
            unknown = aged_stage / 'unknown-user-file'
            unknown.write_bytes(b'preserve unknown contents')
            orphan_object = data / 'uploads-v1/objects' / (str(aged) + '-' + handle + '.md')
            orphan_object.write_bytes(b'orphan bytes')
            marker = data / 'uploads-v1/tickets' / (handle + '.cancelled')
            marker.write_text(str(aged), encoding='utf-8')
            result = post('/api/library/uploads/begin', name='blocked.txt', kind='book', size=3)
            assert result.get('ok') is False and unknown.read_bytes() == b'preserve unknown contents'
            unknown.unlink()  # Restore the controlled fault, then require the real operation to recover.
            begin('after-orphan.txt', b'abc')
            assert not aged_stage.exists() and not orphan_object.exists() and not marker.exists()
            assert fingerprint() == before
            record('orphan_expiry', unknown_preserved_then_restored=True, owned_crash_files_reclaimed=True)
            for case, fmt, extension in [('cover_png', 'PNG', 'png'), ('cover_jpeg', 'JPEG', 'jpg'),
                                          ('cover_webp', 'WEBP', 'webp')]:
                if fmt == 'PNG':
                    blob = tiny_png()
                else:
                    from PIL import Image
                    stream = io.BytesIO()
                    Image.new('RGB', (4, 4), (12, 80, 160)).save(stream, format=fmt)
                    blob = stream.getvalue()
                set_cover(bid, blob, '中文封面.' + extension)
                record(case, sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob))
            old_cover = cover_path(bid)
            old_bytes = old_cover.read_bytes()
            # A legal ancillary PNG chunk makes an exact 8 MiB image without
            # a large decoded bitmap or a misleading malformed padding file.
            png = tiny_png()
            padding = b'\x00' * (8388608-len(png)-12)
            chunk = b'rpAd' + padding
            large_png = png[:-12] + struct.pack('>I', len(padding)) + chunk
            large_png += struct.pack('>I', zlib.crc32(chunk) & 0xffffffff) + png[-12:]
            assert len(large_png) == 8388608
            started = time.monotonic()
            old_cover = set_cover(bid, large_png, 'eight-MiB.png')
            seconds = time.monotonic()-started
            assert seconds <= 5, ('cover boundary budget', seconds)
            old_bytes = old_cover.read_bytes()
            record('cover_size_boundary', bytes=len(large_png), seconds=seconds,
                   sha256=hashlib.sha256(large_png).hexdigest())
            for name, bad in [('bad.jpg', b'\xff\xffgarbage'), ('bad.png', b'\x89Pgarbage')]:
                handle = upload(name, bad, 'cover')
                result = post('/api/library/catalog/cover-upload', handle=handle, book_id=bid)
                assert result.get('ok') is False and old_cover.read_bytes() == old_bytes
            record('cover_bad_magic', old_cover_unchanged=True)
            backup = data / 'library-catalog.json.bak'
            saved_backup = backup.read_bytes()
            backup.unlink()
            backup.mkdir()
            try:
                for case, clear in [('cover_catalog_write_failure', False), ('cover_clear_write_failure', True)]:
                    catalog_before = (data / 'library-catalog.json').read_bytes()
                    if clear:
                        result = post('/api/library/catalog/cover', book_id=bid, path='', op='clear')
                    else:
                        handle = upload('write-failure.png', tiny_png(), 'cover')
                        result = post('/api/library/catalog/cover-upload', handle=handle, book_id=bid)
                    assert result.get('ok') is False, result
                    assert old_cover.read_bytes() == old_bytes
                    assert (data / 'library-catalog.json').read_bytes() == catalog_before
                    record(case, catalog_and_old_cover_unchanged=True)
            finally:
                backup.rmdir()
                backup.write_bytes(saved_backup)
            result = post('/api/library/catalog/cover', book_id=bid, path='', op='clear')
            assert result.get('ok') is True and cover_path(bid) is None
            assert not old_cover.exists()
            record('cover_clear', old_cover_removed_after_success=True)
        except Exception:
            traceback.print_exc()
        finally:
            if proc.poll() is None:
                subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True, timeout=10)
            proc.wait(timeout=10)
    for case in REQUIRED - results.keys():
        results[case] = dict(outcome='not_run', reason='preceding required check failed')
    source_after = source_identity()
    unchanged = source_before == source_after
    passed = unchanged and bool(results) and set(results) == REQUIRED and all(v['outcome'] == 'PASS' for v in results.values())
    summary = dict(server=args.server, root=str(ROOT), required=sorted(REQUIRED), records=results,
                   mode='prebuilt-binary' if args.server_bin is not None else 'auto-service',
                   binary_sha256=hashlib.sha256(Path(args.server_bin or args.auto_bin).read_bytes()).hexdigest(),
                   auto_sha256=hashlib.sha256(Path(args.auto_bin).read_bytes()).hexdigest() if args.auto_bin else None,
                   passed=passed,
                   source_before=source_before, source_after=source_after, source_unchanged=unchanged)
    (out / 'results.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'PASS={sum(v["outcome"] == "PASS" for v in results.values())}/{len(REQUIRED)}')
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
