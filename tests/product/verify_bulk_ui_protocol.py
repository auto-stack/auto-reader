"""Run the exact production UI request/result helpers in the native VM.

These malformed/missing/duplicate result controls do not replace real UI input.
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

ROOT = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--auto-bin', required=True)
    ap.add_argument('--out-dir', required=True)
    args = ap.parse_args()
    out = Path(args.out_dir).resolve()
    (out/'src/back').mkdir(parents=True, exist_ok=False)
    source = (ROOT/'src/front/pages/bookshelf.at').read_text(encoding='utf-8')
    helpers = source[source.index('/// Selected UUIDs'):source.index('widget bookshelf {')]
    public = helpers.replace('fn selected_ids_json(', 'pub fn selected_ids_json(').replace('fn bulk_summary(', 'pub fn bulk_summary(')
    (out/'src/back/bulk_ui.at').write_text('use libview: esc_json\n'+public, encoding='utf-8')
    libview = (ROOT/'src/front/libview.at').read_bytes()
    (out/'src/back/libview.at').write_bytes(libview)
    (out/'pac.at').write_text('name: "reader-bulk-ui-protocol"\nversion: "0.1.0"\nscene: "service"\n')
    ids = ['16c34b7a-13f8-57d3-a176-1ebb4a8b5fd4', '1fc28cce-180a-5b74-8aae-e26664a7e036']
    good = [dict(book_id=bid, ok=True, error='') for bid in ids]
    encode = lambda value: json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    cases = [
        ('success-two', encode(dict(ok=True, results=good)), '成功 2 本，失败 0 本'),
        ('root-failure', encode(dict(ok=False, error='catalog damaged')), '批量操作失败：catalog damaged'),
        ('book-failure', encode(dict(ok=True, results=[good[0], dict(good[1], ok=False, error='book missing')])), '成功 1 本，失败 1 本：book missing'),
        ('missing', encode(dict(ok=True, results=good[:1])), '逐书结果不完整'),
        ('duplicate', encode(dict(ok=True, results=[good[0], good[0]])), '逐书结果不匹配'),
        ('foreign', encode(dict(ok=True, results=[good[0], dict(good[1], book_id='foreign-id')])), '逐书结果不匹配'),
        ('malformed', '{broken', '无法确认逐书结果'),
        ('primitive', 'false', '无法确认逐书结果'),
        ('array', '[]', '无法确认逐书结果'),
    ]
    (out/'cases.json').write_text(encode([dict(payload=p, requested=','.join(ids), count=2) for _, p, _ in cases]), encoding='utf-8')
    (out/'selected.txt').write_text(','.join(ids), encoding='utf-8')
    (out/'src/back/api.at').write_text('''use bulk_ui: bulk_summary, selected_ids_json
#[api(method = "GET", path = "/probe/summary")]
pub fn summary(case_id int) str {
 let dd str = Env.get("READER_VIEW_DATA")
 let items = json.parse(fs.read_text(dd + "/cases.json"))
 var idx int = 0
 for item in items {
  if idx == case_id {
   let payload str = "" + item.payload
   let requested str = "" + item.requested
   let total int = item.count
   return bulk_summary(payload, requested, total)
  }
  idx = idx + 1
 }
 return "invalid_case"
}
#[api(method = "GET", path = "/probe/ids")]
pub fn selected() str {
 let dd str = Env.get("READER_VIEW_DATA")
 let values str = fs.read_text(dd + "/selected.txt")
 return selected_ids_json(values)
}
''', encoding='utf-8')
    (out/'TMP').mkdir()
    env = dict(os.environ, AUTO_LANG_ROOT=str(ROOT.parent/'auto-lang'), READER_VIEW_DATA=out.as_posix(),
               TEMP=str(out/'TMP').upper(), TMP=str(out/'TMP').upper())
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    proc = None
    results = []

    def get(path):
        with urllib.request.urlopen(f'http://127.0.0.1:{port}'+path, timeout=10) as response:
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
            proc = subprocess.Popen([args.auto_bin, 'service', '--server', 'vm', '-B', str(port)], cwd=out,
                                    env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic()+45
            while True:
                assert proc.poll() is None, 'Probe exited; see service.log'
                try:
                    assert get('/probe/ids') == ids
                    break
                except urllib.error.URLError as error:
                    if isinstance(error, urllib.error.HTTPError) or time.monotonic() >= deadline:
                        raise
                    time.sleep(.2)
            results.append(dict(case='selected-ids', outcome='PASS'))
            for i, (name, _, wanted) in enumerate(cases):
                actual = get('/probe/summary?'+urllib.parse.urlencode(dict(case_id=i)))
                assert isinstance(actual, str) and actual.startswith(wanted), (name, actual)
                results.append(dict(case=name, outcome='PASS', actual=actual))
                print(json.dumps(results[-1], ensure_ascii=False), flush=True)
    except Exception as error:
        results.append(dict(case='execution', outcome='FAIL', error=repr(error)))
        raise
    finally:
        if proc is not None and proc.poll() is None:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait(timeout=15)
        current = (ROOT/'src/front/pages/bookshelf.at').read_text(encoding='utf-8')
        current = current[current.index('/// Selected UUIDs'):current.index('widget bookshelf {')]
        unchanged = current == helpers and libview == (ROOT/'src/front/libview.at').read_bytes()
        report = dict(source_unchanged=unchanged, helpers_sha256=hashlib.sha256(helpers.encode()).hexdigest(),
                      libview_sha256=hashlib.sha256(libview).hexdigest(), results=results)
        (out/'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    assert unchanged and len(results) == len(cases)+1


if __name__ == '__main__':
    main()
