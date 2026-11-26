"""Actual VM replay of production annotation projection/editor helpers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]


def function(source, name):
    start = source.index('fn '+name+'(')
    end = source.index('\n}', start)+2
    return source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--auto-bin', required=True)
    parser.add_argument('--out-dir', required=True)
    args = parser.parse_args()
    out = Path(args.out_dir).resolve()
    back = out/'src/back'
    back.mkdir(parents=True, exist_ok=False)
    (out/'TMP').mkdir()
    source = (ROOT/'src/front/pages/reading_page.at').read_bytes()
    helpers = '\n\n'.join(function(source.decode('utf-8'), name) for name in ['count_sub', 'enrich_ann', 'tags_json_of', 'editor_tags_json'])
    helpers = helpers.replace('fn enrich_ann(', 'pub fn enrich_ann(').replace('fn editor_tags_json(', 'pub fn editor_tags_json(')
    (back/'editor.at').write_text('use libview: json_str_text\n'+helpers, encoding='utf-8')
    lib = (ROOT/'src/front/libview.at').read_bytes()
    (back/'libview.at').write_bytes(lib)
    (out/'pac.at').write_text('name: "reader-annotation-editor"\nversion: "0.1.0"\nscene: "service"\n')
    tags = ['标签,一', '引号"与\\反斜杠', '中文']
    record = dict(annotation_id='identity', kind='comment', chapter_number=1, para_idx=1,
                  quote='正文', occurrence=1, comment='批注', tags=tags)
    CFI = 'epubcfi(/6/4!/4/2,/1:0,/1:10)'
    variants = [dict(record), dict(record, quote='不存在'), dict(record, para_idx=-1),
                dict(record, para_idx=-1, locator=dict(schema='reader-locator')),
                dict(record, para_idx=-1, locator=dict(schema='unknown')),
                dict(record, chapter_number=2, quote='尚未检查'),
                # READER-011 T-02：v2 锚 range 起点 CFI + 样式（预设色名 → 显示色值）
                dict(record, para_idx=-1, locator=dict(schema='reader-locator', range=dict(start=dict(cfi=CFI))),
                     style=dict(kind='underline', color='blue')),
                # 自定义色值原样透传；无 range 的记录不带 CFI
                dict(record, style=dict(kind='squiggly', color='#abcdef'))]
    encode = lambda value: json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    cases = [dict(ann_src=encode(dict(annotations=[value])), body='标题\n正文', ch=1) for value in variants]
    wanted_bad = [0, 1, 1, 0, 1, 0, 0, 0]
    # 期望 (cfi, style_kind, style_color, style_hex)
    wanted_style = [('', 'highlight', '', ''), ('', 'highlight', '', ''), ('', 'highlight', '', ''),
                    ('', 'highlight', '', ''), ('', 'highlight', '', ''), ('', 'highlight', '', ''),
                    (CFI, 'underline', 'blue', '#60a5fa'), ('', 'squiggly', '#abcdef', '#abcdef')]
    initial = ','.join(tags)
    original = encode(tags)
    edits = [dict(current=initial, initial=initial, original=original, editing=True),
             dict(current='新标签,"引号",\\路径', initial=initial, original=original, editing=True),
             dict(current='', initial=initial, original=original, editing=True),
             dict(current=' 一 , , 二 ', initial='', original='[]', editing=False),
             dict(current='', initial='', original='[]', editing=False)]
    wanted_tags = [tags, ['新标签', '"引号"', '\\路径'], [], ['一', '二'], []]
    (out/'cases.json').write_text(encode(cases), encoding='utf-8')
    (out/'edits.json').write_text(encode(edits), encoding='utf-8')
    (back/'api.at').write_text('''use editor: enrich_ann, editor_tags_json
#[api(method = "GET", path = "/probe/view")]
pub fn view(idx int) str {
 let dd str = Env.get("READER_EDITOR_DATA")
 let cases = json.parse(fs.read_text(dd + "/cases.json"))
 let item = cases[idx]
 let text str = "" + item.ann_src
 let body str = "" + item.body
 let ch int = item.ch
 return json.from_value(enrich_ann(text, body, ch))
}
#[api(method = "GET", path = "/probe/tags")]
pub fn tags(idx int) str {
 let dd str = Env.get("READER_EDITOR_DATA")
 let cases = json.parse(fs.read_text(dd + "/edits.json"))
 let item = cases[idx]
 let current str = "" + item.current
 let initial str = "" + item.initial
 let original str = "" + item.original
 let editing bool = item.editing
 return editor_tags_json(current, initial, original, editing)
}
''', encoding='utf-8')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    # lang 根：组内兄弟树优先，缺失时沿环境覆盖 → 组外主检出（AGENTS §2 解析序）。
    lang_root = ROOT.parent/'auto-lang'
    if not lang_root.is_dir():
        lang_root = Path(os.environ.get('AUTO_LANG_ROOT', str(ROOT.parents[1]/'auto-lang')))
    env = dict(os.environ, AUTO_LANG_ROOT=str(lang_root), READER_EDITOR_DATA=out.as_posix(),
               TEMP=str(out/'TMP').upper(), TMP=str(out/'TMP').upper())
    results, proc = [], None

    def get(path):
        with urllib.request.urlopen('http://127.0.0.1:'+str(port)+path, timeout=10) as response:
            value = json.load(response)
        return json.loads(value) if isinstance(value, str) else value

    try:
        with (out/'service.log').open('w', encoding='utf-8') as log:
            proc = subprocess.Popen([args.auto_bin, 'service', '--server', 'vm', '-B', str(port)], cwd=out,
                                    env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
            deadline = time.monotonic()+45
            while True:
                assert proc.poll() is None, 'VM service exited'
                try:
                    get('/probe/view?idx=0')
                    break
                except urllib.error.URLError as error:
                    if isinstance(error, urllib.error.HTTPError) or time.monotonic() >= deadline:
                        raise
                    time.sleep(.2)
            for idx, bad in enumerate(wanted_bad):
                actual = get('/probe/view?idx='+str(idx))
                assert len(actual) == 1, actual
                item = actual[0]
                assert item['annotation_id'] == 'identity' and item['bad'] == bad, item
                assert item['engine_range'] == (1 if idx in (3, 6) else 0), item
                actual_style = tuple(item[key] for key in ('cfi', 'style_kind', 'style_color', 'style_hex'))
                assert actual_style == wanted_style[idx], (idx, actual_style)
                assert item['tags_text'] == initial and json.loads(item['tags_json']) == tags, item
                results.append(dict(case='projection-'+str(idx), outcome='PASS', actual=item))
            for idx, wanted in enumerate(wanted_tags):
                actual = get('/probe/tags?idx='+str(idx))
                assert actual == wanted, (idx, actual, wanted)
                results.append(dict(case='editor-tags-'+str(idx), outcome='PASS', actual=actual))
    finally:
        if proc is not None and proc.poll() is None:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait(timeout=15)
        unchanged = source == (ROOT/'src/front/pages/reading_page.at').read_bytes() and lib == (ROOT/'src/front/libview.at').read_bytes()
        (out/'results.json').write_text(json.dumps(dict(source_unchanged=unchanged,
            reading_source_sha256=hashlib.sha256(source).hexdigest(), results=results), ensure_ascii=False, indent=2), encoding='utf-8')
    assert unchanged and len(results) == 13
    print('PASS: 13 production annotation projection/editor cases; source unchanged')


if __name__ == '__main__':
    main()
