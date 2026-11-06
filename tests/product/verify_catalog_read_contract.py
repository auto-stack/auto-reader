"""Real catalog mutation -> named refusal/preservation -> restored green.

Includes a full 1000-entry read and preferences write/readback. This is a data
contract check and does not substitute for frontend timing or real input.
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

from workspace_fixture import generate, verify

ROOT = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--auto-bin', required=True)
    ap.add_argument('--server', choices=['vm', 'rust'], required=True)
    ap.add_argument('--toolchain-root', required=True)
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    out = generate(args.out_dir)
    rows = verify(out)
    catalog = out/'data/library-catalog.json'
    full = catalog.read_bytes()
    one = json.loads(full)
    one['books'] = one['books'][:1]
    encode = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':')).encode()
    good = encode(one)
    prefs = dict(view_mode='list', sort_by='recent', asc=False, filter_status='reading',
                 filter_format='md', filter_group='group-b', query='研究')
    tool = Path(args.toolchain_root).resolve()
    (out/'TMP').mkdir()
    env = dict(os.environ, AUTO_READER_DATA=(out/'data').as_posix(),
               AUTO_LANG_ROOT=str(ROOT.parent/'auto-lang'), AUTO_UI_ROOT=str(ROOT.parent/'auto-ui'),
               AUTO_WEB_ROOT=str(ROOT.parent/'auto-web'), AUTO_UI_TOOL_BIN=str(tool/'debug/auto-ui-tool.exe'),
               CARGO_TARGET_DIR=str(tool), TEMP=str(out/'TMP').upper(), TMP=str(out/'TMP').upper())
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    results = []
    identity = lambda: {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted((ROOT/'src/back').glob('*.at'))}
    source = identity()
    lib_before = (out/'data/library.json').read_bytes()

    def request(body=None):
        req = urllib.request.Request(base+('/api/library/catalog' if body is None else '/api/library/catalog/prefs'),
                                     data=None if body is None else encode(body),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=35) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value, str):
                value = json.loads(value)
        return value

    def accepted(expected):
        result = request()
        assert result.get('ok') is True and result['catalog'] == expected, result

    def reject_restore(label, bad):
        catalog.write_bytes(bad)
        refused = request()
        assert refused.get('ok') is False and refused.get('error'), (label, refused)
        write = request(prefs)
        assert write.get('ok') is False and write.get('error'), (label, write)
        assert catalog.read_bytes() == bad, label
        assert (out/'data/library.json').read_bytes() == lib_before, label
        assert hashlib.sha256(Path(rows[0]['managed_path']).read_bytes()).hexdigest() == rows[0]['sha256']
        catalog.write_bytes(good)
        accepted(one)
        results.append(dict(case=label, outcome='PASS', named_error=refused['error'], restored=True))

    catalog.write_bytes(good)
    proc = None
    try:
        with (out/'service.log').open('w', encoding='utf-8') as log:
            proc = subprocess.Popen([args.auto_bin, 'service', '--server', args.server, '-B', str(port)],
                                    cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic()+(600 if args.server == 'rust' else 60)
            while True:
                assert proc.poll() is None, 'Service exited; see service.log'
                try:
                    accepted(one)
                    break
                except urllib.error.URLError as error:
                    if isinstance(error, urllib.error.HTTPError) or time.monotonic() >= deadline:
                        raise
                    time.sleep(.2)
            results.append(dict(case='canonical-one', outcome='PASS'))
            changes = [
                ('version-string', lambda v: v.update(version='1')),
                ('version-float', lambda v: v.update(version=1.0)),
                ('version-unknown', lambda v: v.update(version=9)),
                ('version-missing', lambda v: v.pop('version')),
                ('books-object', lambda v: v.update(books={})),
                ('groups-object', lambda v: v.update(groups={})),
                ('prefs-array', lambda v: v.update(prefs=[])),
                ('entry-missing', lambda v: v['books'][0].pop('book_id')),
                ('entry-wrong-type', lambda v: v['books'][0].update(title_override=5)),
                ('entry-bad-status', lambda v: v['books'][0].update(status='unknown')),
                ('tags-object', lambda v: v['books'][0].update(tags={})),
                ('tags-mixed', lambda v: v['books'][0].update(tags=['valid', 5])),
                ('tags-over-cap', lambda v: v['books'][0].update(tags=['tag']*65)),
                ('gids-mixed', lambda v: v['books'][0].update(group_ids=[1])),
                ('gids-over-cap', lambda v: v['books'][0].update(group_ids=['g']*65)),
                ('unknown-top-key', lambda v: v.update(future=[])),
                ('unknown-entry-key', lambda v: v['books'][0].update(future='bad')),
                ('unknown-group-key', lambda v: v['groups'][0].update(future='bad')),
                ('unknown-prefs-key', lambda v: v['prefs'].update(future='bad')),
                ('prefs-bad-view', lambda v: v['prefs'].update(view_mode='unknown')),
                ('prefs-bad-sort', lambda v: v['prefs'].update(sort_by='unknown')),
                ('prefs-bad-state', lambda v: v['prefs'].update(filter_status='unknown')),
                ('prefs-bad-format', lambda v: v['prefs'].update(filter_format='unknown')),
                ('prefs-bad-bool', lambda v: v['prefs'].update(sort_asc='false')),
            ]
            for label, change in changes:
                value = copy.deepcopy(one)
                change(value)
                reject_restore(label, encode(value))
            for label, bad in [
                ('duplicate-version', good.replace(b'"version":1', b'"version":1,"version":1')),
                ('duplicate-entry-key', good.replace(b'"book_id":', b'"book_id":"other","book_id":', 1)),
                ('escaped-duplicate-key', good.replace(b'"book_id":', b'"book\\u005fid":"other","book_id":', 1)),
                ('trailing', good+b'{}'), ('empty', b''), ('malformed', b'{broken')]:
                reject_restore(label, bad)
            for label, value in [('legacy-whitespace', json.dumps(one, ensure_ascii=False, indent=2).encode()),
                                 ('legacy-escaped-key', good.replace(b'"book_id":', b'"book\\u005fid":', 1))]:
                catalog.write_bytes(value)
                accepted(one)
                assert catalog.read_bytes() == value
                results.append(dict(case=label, outcome='PASS'))
            for count in [64]:
                boundary = copy.deepcopy(one)
                boundary['books'][0].update(tags=['tag']*count, group_ids=['g']*count)
                catalog.write_bytes(encode(boundary))
                accepted(boundary)
                results.append(dict(case='array-cap-64', outcome='PASS'))
            catalog.write_bytes(full)
            began = time.monotonic()
            accepted(json.loads(full))
            results.append(dict(case='actual-1000-catalog', outcome='PASS', count=1000,
                                seconds=time.monotonic()-began))
            began = time.monotonic()
            assert request(prefs).get('ok') is True
            current = request()['catalog']
            assert current['books'] == json.loads(full)['books']
            assert current['groups'] == json.loads(full)['groups']
            assert current['prefs'] == dict(view_mode='list', sort_by='recent', sort_asc=False,
                filter_status='reading', filter_format='md', filter_group='group-b', query='研究')
            assert (out/'data/library.json').read_bytes() == lib_before
            verify(out)
            results.append(dict(case='1000-prefs-roundtrip', outcome='PASS', seconds=time.monotonic()-began))
    except Exception as error:
        results.append(dict(case='execution', outcome='FAIL', error=repr(error)))
        raise
    finally:
        catalog.write_bytes(full)
        if proc is not None and proc.poll() is None:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait(timeout=15)
        after = identity()
        result = dict(server=args.server, source_before=source, source_after=after,
                      source_unchanged=source == after, results=results,
                      auto_sha256=hashlib.sha256(Path(args.auto_bin).read_bytes()).hexdigest())
        (out/'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(dict(count=len(results), source_unchanged=source == after,
                              outcomes=[r['outcome'] for r in results])))
    assert source == after


if __name__ == '__main__':
    main()
