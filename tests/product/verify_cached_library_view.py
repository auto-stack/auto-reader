"""Exact .at cache/page computation in the VM, with independent 1000-row oracle.

All UI timing and real input legs remain separate. These bounds are necessary
computation checks only, never evidence that a product UI event met its budget.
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

from workspace_fixture import expected, generate, verify

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = [dict(sort=sort, asc=asc) for sort in ['title', 'imported', 'recent']
             for asc in [True, False]]
SCENARIOS += [dict(query=q) for q in ['中文', '同名书2', 'tag2', '张三', 'BOOK 1', '不存在', '日本']]
SCENARIOS += [dict(query='研究', status='reading', fmt='md', group='group-b')]
REQUIRED = ({'cover-initial-unicode', 'build-1000', 'selection-boundaries', 'selection-filtered-all-pages',
             'page-low-clamped', 'page-high-clamped', 'cache-missing-restored',
             'cache-corrupt-restored', 'cache-truncated-restored', 'refresh-long-metadata', 'empty-library',
             'bad-library-restored', 'bad-catalog-restored'} |
            {f'scenario-{i}' for i in range(len(SCENARIOS))} |
            {f'page-{i}' for i in range(2, 22)})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--auto-bin', required=True)
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=False)
    rows = verify(generate(out/'fixture'))
    source = (ROOT/'src/front/libview.at').read_bytes()
    back = out/'src/back'
    back.mkdir(parents=True)
    (back/'libview.at').write_bytes(source)
    (out/'pac.at').write_text('name: "reader-009-cached-view-probe"\nversion: "0.1.0"\nscene: "service"\n')
    (back/'api.at').write_text('''use libview: build_view_cache, page_view, cover_initial, json_str_text
#[api(method = "GET", path = "/probe/initial")]
pub fn initial() str {
 let dd str = Env.get("READER_VIEW_DATA")
 let inputs = json.parse(fs.read_text(dd + "/initials.json"))
 var out str = "["
 var count int = 0
 for item in inputs {
  let text_value str = "" + item
  let first_value str = cover_initial(text_value)
  if count > 0 { out = out + "," }
  out = out + json_str_text(first_value)
  count = count + 1
 }
 return out + "]"
}
#[api(method = "GET", path = "/probe/build")]
pub fn build() str {
 let dd str = Env.get("READER_VIEW_DATA")
 let books_text str = fs.read_text(dd + "/books.json")
 let catalog_text str = fs.read_text(dd + "/catalog.json")
 return build_view_cache(books_text, catalog_text)
}
#[api(method = "GET", path = "/probe/page")]
pub fn page(case_id int, page_number int) str {
 let dd str = Env.get("READER_VIEW_DATA")
 let cache = json.parse(fs.read_text(dd + "/cache.json"))
 let config = json.parse(fs.read_text(dd + "/cases.json"))
 var idx int = 0
 for item in config {
  if idx == case_id {
   let cached str = "" + cache.rows
   let q str = "" + item.query
   let sb str = "" + item.sort_by
   let asc_s str = "" + item.asc_s
   let st str = "" + item.status
   let fmt str = "" + item.format
   let fg str = "" + item.group_id
   let sel str = "" + item.selected
   let total int = cache.total
   return page_view(cached, q, sb, asc_s, st, fmt, fg, sel, page_number, 48, total)
  }
  idx = idx + 1
 }
 return "invalid_case"
}
''', encoding='utf-8')
    encode = lambda v: json.dumps(v, ensure_ascii=False, separators=(',', ':'))
    (out/'initials.json').write_text(encode(['', 'Book', '中文书', 'éclair', '📚书', '𝄞音乐', '𠮷野家']), encoding='utf-8')
    books_file, catalog_file, cache_file = [out/n for n in ['books.json', 'catalog.json', 'cache.json']]
    full_books = (out/'fixture/data/library.json').read_text(encoding='utf-8')
    full_catalog = json.loads((out/'fixture/data/library-catalog.json').read_bytes())
    books_file.write_text(full_books, encoding='utf-8')
    catalog_file.write_text(encode(dict(ok=True, catalog=full_catalog)), encoding='utf-8')
    cases = [dict(query=s.get('query', ''), sort_by=s.get('sort', 'title'),
                  asc_s='true' if s.get('asc', True) else 'false',
                  status=s.get('status', 'all'), format=s.get('fmt', 'all'),
                  group_id=s.get('group', ''), selected='') for s in SCENARIOS]
    (out/'cases.json').write_text(encode(cases), encoding='utf-8')
    (out/'TMP').mkdir()
    env = dict(os.environ, AUTO_LANG_ROOT=str(ROOT.parent/'auto-lang'),
               READER_VIEW_DATA=out.as_posix(), TEMP=str(out/'TMP').upper(), TMP=str(out/'TMP').upper())
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    results = {}
    proc = None

    def record(case, **detail):
        assert case in REQUIRED and case not in results, case
        results[case] = dict(outcome='PASS', **detail)
        print(json.dumps(dict(case=case, **results[case]), ensure_ascii=False), flush=True)

    def get(path):
        with urllib.request.urlopen(f'http://127.0.0.1:{port}'+path, timeout=35) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value, str):
                value = json.loads(value)
        return value

    def page(case=0, number=1, book_rows=None):
        book_rows = rows if book_rows is None else book_rows
        began = time.monotonic()
        result = get('/probe/page?'+urllib.parse.urlencode(dict(case_id=case, page_number=number)))
        seconds = time.monotonic()-began
        wanted = expected(book_rows, **SCENARIOS[case])
        ids = result['ids'].split(',') if result['ids'] else []
        assert result['error'] == '' and ids == wanted, (case, result.get('error'), len(ids), len(wanted))
        pages = max(1, (len(wanted)+47)//48)
        actual_page = min(pages, max(1, number))
        assert result['n'] == len(wanted) and result['total'] == len(book_rows)
        assert result['page'] == actual_page and result['pages'] == pages
        page_ids = wanted[(actual_page-1)*48:actual_page*48]
        assert [b['book_id'] for b in result['books']] == page_ids
        by_id = {b['book_id']: b for b in book_rows}
        selected = set(cases[case]['selected'].split(','))
        for book in result['books']:
            for field in ['title', 'author', 'format', 'status', 'chapter_count']:
                assert book[field] == by_id[book['book_id']][field], (field, book)
            assert book['selected'] == (book['book_id'] in selected), book
        assert seconds <= 3, ('computation exceeds UI budget before rendering', seconds)
        return result, seconds

    def store_cache(value):
        cache_file.write_text(encode(value), encoding='utf-8')

    try:
        with (out/'service.log').open('w', encoding='utf-8') as log:
            proc = subprocess.Popen([args.auto_bin, 'service', '--server', 'vm', '-B', str(port)],
                                    cwd=out, env=env, stdout=log, stderr=subprocess.STDOUT,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic()+60
            while True:
                assert proc.poll() is None, 'Probe exited; see service.log'
                try:
                    began = time.monotonic()
                    cache = get('/probe/build')
                    cold_seconds = time.monotonic()-began
                    break
                except urllib.error.URLError as error:
                    if isinstance(error, urllib.error.HTTPError) or time.monotonic() >= deadline:
                        raise
                    time.sleep(.2)
            assert cache['error'] == '' and cache['total'] == 1000, cache.get('error')
            assert cache['groups'] == full_catalog['groups']
            assert cold_seconds <= 15, cold_seconds
            store_cache(cache)
            record('build-1000', seconds=cold_seconds)
            assert get('/probe/initial') == ['书', 'B', '中', 'é', '📚', '𝄞', '𠮷']
            record('cover-initial-unicode')
            for i in range(len(SCENARIOS)):
                result, seconds = page(case=i)
                record(f'scenario-{i}', seconds=seconds, count=result['n'],
                       page_ids=[b['book_id'] for b in result['books']])
            combined = expected(rows)[:48]
            for number in range(2, 22):
                result, seconds = page(number=number)
                combined.extend(b['book_id'] for b in result['books'])
                record(f'page-{number}', seconds=seconds, shown=len(result['books']))
            assert combined == expected(rows) and len(set(combined)) == 1000
            page(number=0)
            record('page-low-clamped')
            page(number=9999)
            record('page-high-clamped')
            wanted = expected(rows)
            cases[0]['selected'] = ','.join(wanted[i] for i in [0, 47, 48, 999])
            (out/'cases.json').write_text(encode(cases), encoding='utf-8')
            for number in [1, 2, 21]:
                page(number=number)
            record('selection-boundaries')
            cases[6]['selected'] = ','.join(expected(rows, **SCENARIOS[6]))
            (out/'cases.json').write_text(encode(cases), encoding='utf-8')
            for number in [1, 2, 5]:
                result, _ = page(case=6, number=number)
                assert all(b['selected'] for b in result['books'])
            record('selection-filtered-all-pages', count=len(cases[6]['selected'].split(',')))
            for case_name, bad_rows in [('cache-missing-restored', ''), ('cache-corrupt-restored', 'broken'),
                                        ('cache-truncated-restored', cache['rows'].split('\n', 1)[1])]:
                damaged = dict(cache, rows=bad_rows)
                store_cache(damaged)
                bad = get('/probe/page?case_id=0&page_number=1')
                assert bad['error'] and bad['books'] == [] and bad['total'] == 1000, bad
                store_cache(cache)
                page()
                record(case_name)
            changed_catalog = copy.deepcopy(full_catalog)
            long_title = '长题名中文 ' * 110 + '\t"\\\n' + '\x00\x01尾'
            changed_catalog['books'][0].update(title_override=long_title, status='finished')
            catalog_file.write_text(encode(dict(ok=True, catalog=changed_catalog)), encoding='utf-8')
            page()  # Existing cache is immutable until a real reload.
            changed_cache = get('/probe/build')
            assert not changed_cache['error']
            store_cache(changed_cache)
            changed_rows = copy.deepcopy(rows)
            changed_rows[0].update(title=long_title, status='finished')
            # The independent oracle uses the complete effective metadata.
            result, _ = page(book_rows=changed_rows)
            assert result['ids'].split(',') == expected(changed_rows)
            position = expected(changed_rows).index(rows[0]['book_id'])//48+1
            result, _ = page(number=position, book_rows=changed_rows)
            assert any(b['title'] == long_title for b in result['books'])
            record('refresh-long-metadata', title_bytes=len(long_title.encode()))
            catalog_file.write_text(encode(dict(ok=True, catalog=full_catalog)), encoding='utf-8')
            books_file.write_text('{"version":1,"books":[]}', encoding='utf-8')
            empty = get('/probe/build')
            assert empty['total'] == 0 and empty['error'] == '' and empty['rows'] == ''
            store_cache(empty)
            result, _ = page(book_rows=[])
            assert result['n'] == 0
            record('empty-library')
            books_file.write_text('', encoding='utf-8')
            assert get('/probe/build')['error']
            books_file.write_text(full_books, encoding='utf-8')
            restored = get('/probe/build')
            assert not restored['error']
            store_cache(restored)
            page()
            record('bad-library-restored')
            catalog_file.write_text('{"ok":false,"error":"fixture catalog damaged"}', encoding='utf-8')
            bad = get('/probe/build')
            assert bad['error'] == 'fixture catalog damaged' and bad['rows'] == '' and bad['total'] == 1000
            catalog_file.write_text(encode(dict(ok=True, catalog=full_catalog)), encoding='utf-8')
            restored = get('/probe/build')
            assert not restored['error']
            store_cache(restored)
            page()
            verify(out/'fixture')
            record('bad-catalog-restored')
    except Exception as error:
        results['execution'] = dict(outcome='FAIL', error=repr(error))
        raise
    finally:
        if proc is not None and proc.poll() is None:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait(timeout=15)
        unchanged = source == (ROOT/'src/front/libview.at').read_bytes()
        report = dict(source_sha256=hashlib.sha256(source).hexdigest(), source_unchanged=unchanged,
                      auto_sha256=hashlib.sha256(Path(args.auto_bin).read_bytes()).hexdigest(),
                      required=sorted(REQUIRED), results=results)
        (out/'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    assert unchanged and set(results) == REQUIRED and all(r['outcome'] == 'PASS' for r in results.values())


if __name__ == '__main__':
    main()
