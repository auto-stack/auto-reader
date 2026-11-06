"""Production bulk metadata API: full-library identity and refusal controls.

The 193-item regression reproduces the former 30s timeout without raising the
host budget. This data gate is independent of real selection/confirmation UI.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.error
import urllib.request

from workspace_fixture import generate, verify, expected

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = {'status-193', 'mixed-existing-missing', 'duplicate-sparse',
            'orphan-not-updated', 'tags-add-remove', 'groups-add-remove-set',
            'touch-opened', 'bad-catalog-restored', 'unknown-catalog-restored',
            'bad-index-restored', 'backup-failure-restored'}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--auto-bin', required=True)
    ap.add_argument('--server', choices=['vm', 'rust'], required=True)
    ap.add_argument('--toolchain-root', required=True)
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    out = generate(args.out_dir)
    rows = verify(out)
    data = out/'data'
    catalog = data/'library-catalog.json'
    index = data/'library.json'
    full_bytes = catalog.read_bytes()
    full = json.loads(full_bytes)
    index_bytes = index.read_bytes()
    ids = expected(rows, query='中文')
    encode = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':')).encode()
    tool = Path(args.toolchain_root).resolve()
    (out/'TMP').mkdir()
    env = dict(os.environ, AUTO_READER_DATA=data.as_posix(),
               AUTO_LANG_ROOT=str(ROOT.parent/'auto-lang'), AUTO_UI_ROOT=str(ROOT.parent/'auto-ui'),
               AUTO_WEB_ROOT=str(ROOT.parent/'auto-web'), AUTO_UI_TOOL_BIN=str(tool/'debug/auto-ui-tool.exe'),
               CARGO_TARGET_DIR=str(tool), TEMP=str(out/'TMP').upper(), TMP=str(out/'TMP').upper())
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    identity = lambda: {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted((ROOT/'src/back').glob('*.at'))}
    source = identity()
    results = {}
    proc = None

    def record(case, **detail):
        assert case in REQUIRED and case not in results
        results[case] = dict(outcome='PASS', **detail)
        print(json.dumps(dict(case=case, **results[case]), ensure_ascii=False), flush=True)

    def request(op='set_status', selected=None, arg='reading', path='/api/library/catalog/books'):
        body = dict(op=op, book_ids_json=json.dumps(ids if selected is None else selected), arg=arg)
        req = urllib.request.Request(base+path, data=encode(body), headers={'Content-Type': 'application/json'})
        started = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=35) as response:
                status, raw = response.status, response.read()
        except urllib.error.HTTPError as error:
            status, raw = error.code, error.read()
        value = json.loads(raw)
        for _ in range(2):
            if isinstance(value, str):
                value = json.loads(value)
        return status, value, time.monotonic()-started

    def accepted(op, selected, arg):
        status, response, seconds = request(op, selected, arg)
        assert status == 200 and response.get('ok') is True, response
        assert [r['book_id'] for r in response['results']] == selected
        return response['results'], seconds

    def disk():
        return json.loads(catalog.read_bytes())

    def metadata_equals(before, selected, transform):
        wanted = copy.deepcopy(before)
        chosen = set(selected)
        for entry in wanted['books']:
            if entry['book_id'] in chosen:
                transform(entry)
        assert disk() == wanted
        assert index.read_bytes() == index_bytes
        return wanted

    def refuse_restore(case, target, damaged):
        original = target.read_bytes()
        target.write_bytes(damaged)
        status, response, _ = request(selected=[ids[0]])
        assert (status >= 400 or response.get('ok') is False) and (response.get('error') or response.get('message')), response
        named_error = response.get("error") or response.get("message")
        assert target.read_bytes() == damaged
        if target != catalog:
            assert catalog.read_bytes() == full_bytes
        if target != index:
            assert index.read_bytes() == index_bytes
        target.write_bytes(original)
        response, _ = accepted('set_status', [ids[0]], 'reading')
        assert response[0]['ok']
        metadata_equals(full, [ids[0]], lambda e: e.update(status='reading'))
        catalog.write_bytes(full_bytes)
        record(case, named_error=named_error, restored=True)

    try:
        with (out/'service.log').open('w', encoding='utf-8') as log:
            proc = subprocess.Popen([args.auto_bin, 'service', '--server', args.server, '-B', str(port)],
                                    cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic()+(600 if args.server == 'rust' else 60)
            while True:
                assert proc.poll() is None, 'Service exited; inspect service.log'
                try:
                    urllib.request.urlopen(base+'/api/books', timeout=2).read()
                    break
                except urllib.error.URLError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(.2)
            response, seconds = accepted('set_status', ids, 'reading')
            assert len(response) == 193 and all(r['ok'] for r in response)
            metadata_equals(full, ids, lambda e: e.update(status='reading'))
            record('status-193', count=193, total=1000, seconds=seconds)
            catalog.write_bytes(full_bytes)
            missing = ids[0][:-1]
            response, _ = accepted('set_status', [ids[0], missing], 'finished')
            assert response[0]['ok'] is True and response[1]['ok'] is False and response[1]['error']
            metadata_equals(full, [ids[0]], lambda e: e.update(status='finished'))
            record('mixed-existing-missing', exact_prefix_refused=True)
            catalog.write_bytes(full_bytes)
            target = ids[0]
            sparse = copy.deepcopy(full)
            sparse['books'] = [e for e in sparse['books'] if e['book_id'] != target]
            catalog.write_bytes(encode(sparse))
            response, _ = accepted('set_status', [target, target], 'reading')
            assert all(r['ok'] for r in response)
            current = disk()
            assert current['groups'] == full['groups'] and current['prefs'] == full['prefs']
            assert current['books'][:-1] == sparse['books']
            appended = current['books'][-1]
            assert appended == dict(book_id=target, cover='', cover_source='', title_override='',
                author_override='', tags=[], group_ids=[], status='reading', last_opened_at=0,
                added_order=max(e['added_order'] for e in sparse['books'])+1)
            assert len(current['books']) == len({e['book_id'] for e in current['books']}) == 1000
            record('duplicate-sparse', results=2, stored_once=True)
            catalog.write_bytes(full_bytes)
            orphan = copy.deepcopy(full)
            orphan['books'].append(dict(full['books'][0], book_id='orphan-book-id', status='unread'))
            catalog.write_bytes(encode(orphan))
            response, _ = accepted('set_status', [ids[0], 'orphan-book-id'], 'finished')
            assert response[0]['ok'] and not response[1]['ok']
            metadata_equals(orphan, [ids[0]], lambda e: e.update(status='finished'))
            record('orphan-not-updated')
            catalog.write_bytes(full_bytes)
            sample = [rows[0]['book_id'], rows[7]['book_id'], rows[11]['book_id']]
            tag_value = '中文,quote"\\标记'
            response, _ = accepted('add_tags', sample, json.dumps([tag_value], ensure_ascii=False))
            assert all(r['ok'] for r in response)
            tagged = metadata_equals(full, sample, lambda e: e['tags'].append(tag_value))
            response, _ = accepted('remove_tags', sample, json.dumps([tag_value], ensure_ascii=False))
            assert all(r['ok'] for r in response) and disk() == full
            record('tags-add-remove', multiple_values_preserved=True, comma_quote_unicode=True)
            response, _ = accepted('add_groups', sample, '["group-b"]')
            assert all(r['ok'] for r in response)
            grouped = metadata_equals(full, sample, lambda e: e.update(group_ids=e['group_ids']+([] if 'group-b' in e['group_ids'] else ['group-b'])))
            response, _ = accepted('remove_groups', sample, '["group-b"]')
            assert all(r['ok'] for r in response)
            metadata_equals(grouped, sample, lambda e: e.update(group_ids=[g for g in e['group_ids'] if g != 'group-b']))
            response, _ = accepted('set_groups', sample, '["group-a"]')
            assert all(r['ok'] for r in response)
            before_set = copy.deepcopy(grouped)
            for e in before_set['books']:
                if e['book_id'] in sample:
                    e['group_ids'] = [g for g in e['group_ids'] if g != 'group-b']
            metadata_equals(before_set, sample, lambda e: e.update(group_ids=['group-a']))
            record('groups-add-remove-set', unrelated_memberships_preserved=True)
            catalog.write_bytes(full_bytes)
            unread = next(e['book_id'] for e in full['books'] if e['status'] == 'unread')
            began = int(time.time())
            response, _ = accepted('touch_opened', [unread], '')
            current = disk()
            updated = next(e for e in current['books'] if e['book_id'] == unread)
            assert updated['status'] == 'reading' and began <= updated['last_opened_at'] <= int(time.time())
            metadata_equals(full, [unread], lambda e: e.update(status='reading', last_opened_at=updated['last_opened_at']))
            record('touch-opened')
            catalog.write_bytes(full_bytes)
            refuse_restore('bad-catalog-restored', catalog, b'{broken')
            refuse_restore('unknown-catalog-restored', catalog, encode(dict(full, version=9)))
            bad_index = json.loads(index_bytes)
            bad_index['version'] = 9
            refuse_restore('bad-index-restored', index, encode(bad_index))
            backup = Path(str(catalog)+'.bak')
            previous_backup = backup.read_bytes() if backup.exists() else None
            if backup.exists():
                backup.unlink()
            backup.mkdir()
            sentinel = backup/'owned-sentinel.txt'
            sentinel.write_text('preserve-owned-sentinel', encoding='utf-8')
            status, response, _ = request(selected=[ids[0]])
            assert status == 200 and response.get('ok') is False and response.get('error')
            assert catalog.read_bytes() == full_bytes and index.read_bytes() == index_bytes
            assert sentinel.read_text() == 'preserve-owned-sentinel'
            sentinel.unlink()
            backup.rmdir()
            if previous_backup is not None:
                backup.write_bytes(previous_backup)
            response, _ = accepted('set_status', [ids[0]], 'reading')
            assert response[0]['ok']
            metadata_equals(full, [ids[0]], lambda e: e.update(status='reading'))
            record('backup-failure-restored')
            verify(out)
    except Exception as error:
        results['execution'] = dict(outcome='FAIL', error=repr(error))
        raise
    finally:
        if proc is not None and proc.poll() is None:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait(timeout=15)
        after = identity()
        report = dict(server=args.server, source_before=source, source_after=after,
                      source_unchanged=source == after, required=sorted(REQUIRED), results=results,
                      auto_sha256=hashlib.sha256(Path(args.auto_bin).read_bytes()).hexdigest())
        (out/'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    assert source == after and set(results) == REQUIRED


if __name__ == '__main__':
    main()
