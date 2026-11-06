"""Exercise production UI write expressions through the VM and real HTTP.

The listener independently decodes request bytes; this is not a picker/UI test.
"""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import threading

ROOT = Path(__file__).resolve().parents[2]
FILES = ['book_store.at', 'pages/bookshelf.at', 'pages/book_detail.at', 'pages/reading_page.at']


def calls(source):
    for match in re.finditer(r'Http\.(post|put|patch)\(', source):
        depth, quote, escaped, i = 1, None, False, match.end()
        while depth:
            char = source[i]
            if quote:
                if escaped:
                    escaped = False
                elif char == '\\':
                    escaped = True
                elif char == quote:
                    quote = None
            elif char in '\"\'':
                quote = char
            elif char in '([{':
                depth += 1
            elif char in ')]}':
                depth -= 1
            i += 1
        yield source[match.start():i]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--auto-bin', required=True)
    parser.add_argument('--out-dir', required=True)
    args = parser.parse_args()
    out = Path(args.out_dir).resolve()
    out.mkdir(parents=True, exist_ok=False)
    (out/'TMP').mkdir()
    sources = {name: (ROOT/'src/front'/name).read_bytes() for name in FILES}
    expressions = [call for source in sources.values() for call in calls(source.decode('utf-8'))]
    assert expressions and all(', json.from_value({' in call for call in expressions)
    selected = [
        next(call for call in expressions if call.startswith('Http.post("/api/library/import",') and 'author: ""' in call),
        next(call for call in expressions if call.startswith('Http.post("/api/library/catalog/cover",') and 'op: "set"' in call),
        next(call for call in expressions if call.startswith('Http.post("/api/library/catalog/books",') and 'op: request_op' in call),
        next(call for call in expressions if call.startswith('Http.post("/api/library/catalog/prefs",')),
        next(call for call in expressions if call.startswith('Http.put(')),
    ]
    path = 'D:\\验收 "书"\\甲.txt'
    wanted = [
        dict(path=path, author='', force=False),
        dict(book_id='book-甲', path=path, op='set'),
        dict(op='add_tags', book_ids_json='["book-甲"]', arg='["标签,一"]'),
        dict(view_mode='list', sort_by='title', asc=False, filter_status='reading', filter_format='md', filter_group='组一', query='中文'),
        dict(progress=42),
    ]
    received = []

    class Listener(BaseHTTPRequestHandler):
        def do_POST(self):
            raw = self.rfile.read(int(self.headers['Content-Length']))
            try:
                decoded = json.loads(raw)
            except ValueError:
                decoded = None
            received.append(dict(method=self.command, path=self.path, content_type=self.headers.get('Content-Type'),
                                 raw=raw.decode('utf-8'), decoded=decoded))
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

        do_PUT = do_POST

        def log_message(self, *unused):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Listener)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = 'http://127.0.0.1:'+str(server.server_port)
    literals = dict(path=path, route_id='book-甲', request_op='add_tags', body_ids='["book-甲"]', request_arg='["标签,一"]',
                    view_mode='list', sort_by='title', fstatus='reading', fformat='md', fgroup='组一', query='中文')
    declarations = '\n'.join('let '+key+' str = '+json.dumps(value, ensure_ascii=False) for key, value in literals.items())
    declarations += '\nlet progress int = 42\nlet id int = 7\nlet sort_asc bool = false\n'
    prepared = []
    for expression in selected:
        expression = re.sub(r'\.(route_id|view_mode|sort_by|sort_asc|fstatus|fformat|fgroup|query)\b', r'\1', expression)
        expression = expression.replace('Http.post("/', 'Http.post("'+base+'/').replace('Http.put("/', 'Http.put("'+base+'/')
        prepared.append(expression)
    # A bare-map request must remain distinguishable from the accepted wire form.
    negative = prepared[0].replace('json.from_value(', '', 1)[:-1]
    program = 'fn main() {\n'+declarations+'\n'+negative+'\n'+'\n'.join(prepared)+'\n}\n'
    script = out/'request.as'
    script.write_text(program, encoding='utf-8')
    env = dict(os.environ, AUTO_LANG_ROOT=str(ROOT.parent/'auto-lang'),
               TEMP=str(out/'TMP').upper(), TMP=str(out/'TMP').upper())
    result = None
    try:
        result = subprocess.run([args.auto_bin, str(script)], cwd=out, env=env, capture_output=True, timeout=60)
        (out/'run.log').write_bytes(result.stdout+result.stderr)
        assert result.returncode == 0, 'VM failed; see run.log'
        assert len(received) == 6, received
        assert not isinstance(received[0]['decoded'], dict), received[0]
        for actual, expected in zip(received[1:], wanted):
            assert actual['content_type'] == 'application/json', actual
            assert actual['decoded'] == expected, (actual, expected)
    finally:
        server.shutdown()
        server.server_close()
        unchanged = all((ROOT/'src/front'/name).read_bytes() == content for name, content in sources.items())
        report = dict(source_unchanged=unchanged, checked_write_calls=len(expressions),
                      source_hashes={name: hashlib.sha256(content).hexdigest() for name, content in sources.items()},
                      selected_production_calls=selected, received=received, exit_code=result.returncode if result else None)
        (out/'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    assert unchanged
    print('PASS: bare-map negative and five production JSON write expressions; all source bytes unchanged')


if __name__ == '__main__':
    main()
