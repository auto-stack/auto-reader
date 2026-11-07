"""Execute the exact Reader .at view pipeline in the real VM against an oracle.

The isolated service copies and hashes the production pure-function module.
It tests its computation, not the product UI, picker, IME or UI time budgets.
Unicode inputs come from UTF-8 fixture files, independent of URL decoding.
"""
import argparse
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

from workspace_fixture import expected, generate, verify

ROOT = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--auto-bin', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--server', choices=('vm', 'rust'), default='vm',
                    help='backend for the probe service (rust enables dual-profile runs)')
    args = ap.parse_args()
    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=False)
    rows = verify(generate(out/'fixture'))
    data = out/'fixture/data'
    (out/'books.json').write_bytes((data/'library.json').read_bytes())
    (out/'catalog.json').write_text(json.dumps(dict(ok=True,
        catalog=json.loads((data/'library-catalog.json').read_bytes())), ensure_ascii=False), encoding='utf-8')
    scenarios = [dict(sort=sort, asc=asc) for sort in ['title', 'imported', 'recent']
                 for asc in [True, False]]
    scenarios += [dict(query=q) for q in ['中文', '同名书2', 'tag2', '张三', 'BOOK 1', '不存在', '日本']]
    scenarios += [dict(query='研究', status='reading', fmt='md', group='group-b')]
    cases = [dict(query=s.get('query', ''), sort_by=s.get('sort', 'title'),
                  asc_s='true' if s.get('asc', True) else 'false',
                  status=s.get('status', 'all'), format=s.get('fmt', 'all'),
                  group_id=s.get('group', '')) for s in scenarios]
    (out/'cases.json').write_text(json.dumps(cases, ensure_ascii=False), encoding='utf-8')
    source = (ROOT/'src/front/libview.at').read_bytes()
    back = out/'src/back'
    back.mkdir(parents=True)
    (back/'libview.at').write_bytes(source)
    (out/'pac.at').write_text('name: "reader-009-view-probe"\nversion: "0.1.0"\nscene: "service"\n')
    (back/'api.at').write_text('''use libview: lower_ascii, rebuild_pipeline
#[api(method = "GET", path = "/probe/lower")]
pub fn lower() str { return lower_ascii("中文ABC10") }
#[api(method = "GET", path = "/probe/visible")]
pub fn visible(case_id int) str {
    let dd str = Env.get("READER_VIEW_DATA")
    let books str = fs.read_text(dd + "/books.json")
    let catalog str = fs.read_text(dd + "/catalog.json")
    let config = json.parse(fs.read_text(dd + "/cases.json"))
    var idx int = 0
    for item in config {
        if idx == case_id {
            let q str = "" + item.query
            let sb str = "" + item.sort_by
            let asc_s str = "" + item.asc_s
            let st str = "" + item.status
            let fmt str = "" + item.format
            let fg str = "" + item.group_id
            return rebuild_pipeline(books, catalog, q, sb, asc_s, st, fmt, fg, "")
        }
        idx = idx + 1
    }
    return "invalid_case"
}
''', encoding='utf-8')
    (out/'TMP').mkdir()
    env = dict(os.environ, AUTO_LANG_ROOT=str(ROOT.parent/'auto-lang'),
               READER_VIEW_DATA=out.as_posix(), TEMP=str(out/'TMP').upper(), TMP=str(out/'TMP').upper())
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    results = []
    proc = None

    def get(path):
        with urllib.request.urlopen(f'http://127.0.0.1:{port}'+path, timeout=35) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except ValueError:
                    break
        return value

    try:
        with (out/'service.log').open('w', encoding='utf-8') as log:
            proc = subprocess.Popen([args.auto_bin, 'service', '--server', args.server, '-B', str(port)],
                                    cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic()+60
            while True:
                assert proc.poll() is None, 'Probe service exited; see log'
                try:
                    folded = get('/probe/lower')
                    assert folded == '中文abc10', folded
                    break
                except urllib.error.URLError as error:
                    if isinstance(error, urllib.error.HTTPError) or time.monotonic() >= deadline:
                        raise
                    time.sleep(.2)
            results.append(dict(case='unicode-fold', outcome='PASS'))
            by_id = {b['book_id']: b for b in rows}
            for i, scenario in enumerate(scenarios):
                began = time.monotonic()
                actual = get('/probe/visible?'+urllib.parse.urlencode(dict(case_id=i)))
                ids = [b['book_id'] for b in actual['books']]
                wanted = expected(rows, **scenario)
                assert ids == wanted, dict(case=i, expected=wanted[:8], actual=ids[:8],
                                          expected_count=len(wanted), actual_count=len(ids))
                assert actual['n'] == len(wanted) and actual['total'] == 1000
                assert not actual['catalog_err'], actual['catalog_err']
                for book in actual['books']:
                    for key in ['title', 'author', 'format', 'status', 'chapter_count']:
                        assert book[key] == by_id[book['book_id']][key], (key, book)
                results.append(dict(case=f'scenario-{i}', input=scenario, outcome='PASS',
                                    count=len(ids), ordered_ids=ids, seconds=time.monotonic()-began))
    except Exception as error:
        results.append(dict(case='execution', outcome='FAIL', error=repr(error)))
        raise
    finally:
        if proc is not None and proc.poll() is None:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait(timeout=15)
        unchanged = source == (ROOT/'src/front/libview.at').read_bytes()
        report = dict(source_sha256=hashlib.sha256(source).hexdigest(), source_unchanged=unchanged,
                      auto_sha256=hashlib.sha256(Path(args.auto_bin).read_bytes()).hexdigest(),
                      results=results, expected_case_count=1+len(scenarios))
        (out/'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(dict(results=len(results), outcomes=[r['outcome'] for r in results],
                              source_unchanged=unchanged)))
    assert unchanged and len(results) == 1+len(scenarios)


if __name__ == '__main__':
    main()
