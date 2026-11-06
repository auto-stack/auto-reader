"""Real service checks for canonical index reads and strict legacy rejection.

This is the data leg only: 1000 originals/metadata, exact ID set and chapter
readbacks, malformed-index refusal, original preservation, then restored green.
It does not measure or claim the frontend's 15s/3s UI budgets.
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
import urllib.parse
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
    index = out / 'data/library.json'
    full = index.read_bytes()
    one = dict(version=1, books=[{k: v for k, v in rows[0].items()
                                if k in json.loads(full)['books'][0]}])
    encode = lambda value: json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode()
    good = encode(one)
    group = ROOT.parent
    tool = Path(args.toolchain_root).resolve()
    (out / 'TMP').mkdir()
    env = dict(os.environ, AUTO_READER_DATA=(out/'data').as_posix(),
               AUTO_LANG_ROOT=str(group/'auto-lang'), AUTO_UI_ROOT=str(group/'auto-ui'),
               AUTO_WEB_ROOT=str(group/'auto-web'), AUTO_UI_TOOL_BIN=str(tool/'debug/auto-ui-tool.exe'),
               CARGO_TARGET_DIR=str(tool), TEMP=str(out/'TMP').upper(), TMP=str(out/'TMP').upper())
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    results = []
    source = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted((ROOT/'src/back').glob('*.at'))}

    def request(path, body=None):
        req = urllib.request.Request(base+path, data=None if body is None else encode(body),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=35) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value, str) and value:
                value = json.loads(value)
        return value

    def valid_one():
        result = request('/api/library/books')
        assert len(result['books']) == 1 and result['books'][0]['book_id'] == rows[0]['book_id'], result

    def rejected_then_restore(case, bad):
        index.write_bytes(bad)
        assert request('/api/library/books') == '', case
        refused = request('/api/library/import',
                          dict(path=str(out/'new-probe.txt'), author='', force=False))
        assert refused.get('code') not in ('ok', 'duplicate'), (case, refused)
        assert index.read_bytes() == bad, case
        original = Path(rows[0]['managed_path']).read_bytes()
        assert hashlib.sha256(original).hexdigest() == rows[0]['sha256'], case
        index.write_bytes(good)
        valid_one()
        results.append(dict(case=case, outcome='PASS', restored=True))

    proc = None
    started = time.monotonic()
    index.write_bytes(good)
    (out/'new-probe.txt').write_text('A new import must refuse a corrupt index.\n', encoding='utf-8')
    try:
        with (out/'service.log').open('w', encoding='utf-8') as log:
            proc = subprocess.Popen([args.auto_bin, 'service', '--server', args.server, '-B', str(port)],
                                    cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic() + (600 if args.server == 'rust' else 60)
            while True:
                assert proc.poll() is None, 'Service exited; see service.log'
                try:
                    valid_one()
                    break
                except (ConnectionRefusedError, urllib.error.URLError) as error:
                    # Retry only a genuine not-listening startup condition.
                    if isinstance(error, urllib.error.HTTPError) or time.monotonic() >= deadline:
                        raise
                    time.sleep(.2)
            results.append(dict(case='canonical-one', outcome='PASS'))
            for label, change in [
                ('version-string', lambda v: v.update(version='1')),
                ('version-float', lambda v: v.update(version=1.0)),
                ('version-unknown', lambda v: v.update(version=9)),
                ('version-missing', lambda v: v.pop('version')),
                ('books-object', lambda v: v.update(books={})),
                ('books-null', lambda v: v.update(books=None)),
                ('title-missing', lambda v: v['books'][0].pop('title')),
                ('title-number', lambda v: v['books'][0].update(title=5)),
                ('size-string', lambda v: v['books'][0].update(size='55')),
                ('size-float', lambda v: v['books'][0].update(size=55.0)),
                ('size-i32-overflow', lambda v: v['books'][0].update(size=2147483648)),
                ('size-i32-underflow', lambda v: v['books'][0].update(size=-2147483649)),
            ]:
                value = copy.deepcopy(one)
                change(value)
                rejected_then_restore(label, encode(value))
            duplicate_id = good.replace(b'"book_id":', b'"book_id":"other","book_id":', 1)
            escaped_duplicate = good.replace(b'"book_id":', b'"book\\u005fid":"other","book_id":', 1)
            for label, bad in [('duplicate-version', good.replace(b'"version":1', b'"version":1,"version":1')),
                               ('duplicate-id', duplicate_id), ('escaped-duplicate-id', escaped_duplicate),
                               ('trailing-content', good+b'{}'), ('empty', b''), ('malformed', b'{broken')]:
                rejected_then_restore(label, bad)
            for label, value in [('legacy-whitespace', json.dumps(one, ensure_ascii=False, indent=2).encode()),
                                 ('legacy-escaped-key', good.replace(b'"book_id":', b'"book\\u005fid":', 1)),
                                 ('legacy-unknown-field', good[:-1]+b',"future":{"x":[1,"ok"]}}')]:
                index.write_bytes(value)
                valid_one()
                assert index.read_bytes() == value
                results.append(dict(case=label, outcome='PASS'))
            index.write_bytes(full)
            began = time.monotonic()
            library = request('/api/library/books')
            elapsed = time.monotonic()-began
            assert len(library['books']) == 1000
            assert {b['book_id'] for b in library['books']} == {b['book_id'] for b in rows}
            results.append(dict(case='actual-1000-index', outcome='PASS', seconds=elapsed, count=1000))
            for position in [0, 499, 999]:
                row = rows[position]
                chapter = request('/api/library/chapter?' + urllib.parse.urlencode(
                    dict(book_id=row['book_id'], number=1)))
                assert chapter['body'].strip() == row['body'], chapter
                results.append(dict(case=f'actual-chapter-{position}', outcome='PASS', book_id=row['book_id']))
            verify(out)
    except Exception as error:
        results.append(dict(case='execution', outcome='FAIL', error=repr(error)))
        raise
    finally:
        index.write_bytes(full)
        if proc is not None and proc.poll() is None:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait(timeout=15)
        source_after = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted((ROOT/'src/back').glob('*.at'))}
        result = dict(server=args.server, source_before=source, source_after=source_after,
                      source_unchanged=source == source_after, results=results,
                      seconds=time.monotonic()-started, auto_sha256=hashlib.sha256(Path(args.auto_bin).read_bytes()).hexdigest())
        (out/'results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(dict(count=len(results), source_unchanged=source == source_after,
                              outcomes=[r['outcome'] for r in results])))
    assert source == source_after


if __name__ == '__main__':
    main()
