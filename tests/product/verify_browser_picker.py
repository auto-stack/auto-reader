#!/usr/bin/env python3
"""Scoped Vue compatibility: authorized File inputs, byte uploads and real images.

Run after real CLI Vue generation/build. This does not produce native picker
leaves and never writes imports through an API or synthetic accepted callback.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import urllib.request

from picker_session import ROOT, free_port, require, sha


def run(args):
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    data = out/'data'
    data.mkdir()
    import picker_case
    picker_case.ART = out
    fixtures = picker_case.fixtures()
    fixtures['md'] = fixtures['new1'].with_suffix('.md')
    fixtures['md'].write_text('# Browser Markdown\n\nAuthorized File bytes.\n', encoding='utf-8')
    backend, front = free_port(), free_port()
    env = dict(os.environ, AUTO_READER_DATA=str(data), AUTO_BACK_PORT=str(backend),
               AUTO_FRONT_PORT=str(front), AUTO_HTTP_PORT=str(backend), TAURI_ENV='1',
               AUTO_READER_PUBLIC_BASE=f'http://127.0.0.1:{backend}',
               AUTO_READER_ENGINE_ASSETS=str(ROOT/'src/assets/engine-assets'))
    logs = [open(out/'backend.log','wb'), open(out/'vite.log','wb')]
    processes = []
    results = {}
    def get(path):
        with urllib.request.urlopen(f'http://127.0.0.1:{backend}{path}', timeout=20) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value, str): value = json.loads(value)
        return value
    def wait(predicate, seconds=60):
        end = time.monotonic()+seconds
        while time.monotonic()<end:
            try:
                if predicate(): return
            except (OSError, ValueError): pass
            time.sleep(.2)
        raise AssertionError('Readback timeout')
    try:
        flags = subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
        processes.append(subprocess.Popen([str(args.auto_bin),'service','--server','vm','-B',str(backend)],
                         cwd=ROOT, env=env, stdout=logs[0], stderr=subprocess.STDOUT, creationflags=flags))
        node = shutil.which('node')
        require(node, 'node executable unavailable')
        generated = ROOT/'gen/front/vue'
        processes.append(subprocess.Popen([node,str(generated/'node_modules/vite/bin/vite.js')],
                         cwd=generated, env=env, stdout=logs[1], stderr=subprocess.STDOUT, creationflags=flags))
        wait(lambda:get('/api/library/books').get('books')==[])
        wait(lambda:urllib.request.urlopen(f'http://127.0.0.1:{front}',timeout=2).status==200)
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(viewport={'width':1400,'height':900})
            errors = []
            page.on('pageerror', lambda error:errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{front}', wait_until='networkidle')
            trigger = page.get_by_role('button',name='导入书籍',exact=True)
            trigger.wait_for()
            with page.expect_file_chooser() as chosen:
                trigger.click()
            chosen.value.set_files([fixtures[key] for key in ['new1','md','alpha','bad']])
            wait(lambda:len(get('/api/library/books').get('books',[]))==3)
            page.get_by_text('导入失败',exact=False).first.wait_for()
            books = get('/api/library/books')['books']
            for key in ['new1','md','alpha']:
                matches = [book for book in books if book['original_path']=='file:'+fixtures[key].name]
                require(len(matches)==1, f'Authorized browser identity missing: {key}')
                detail = get('/api/library/books/'+matches[0]['book_id'])
                require(Path(detail['managed_path']).read_bytes()==fixtures[key].read_bytes(), key)
            require(page.get_by_placeholder('目录路径').count()==0,'Native dialog mounted in browser')
            results['file-byte-import'] = 'PASS'
            before = {str(path.relative_to(data)):sha(path) for path in data.rglob('*') if path.is_file()}
            with page.expect_file_chooser() as chosen:
                trigger.click()
            chosen.value.set_files([])
            page.get_by_text('已取消文件选择',exact=True).wait_for()
            require(before=={str(path.relative_to(data)):sha(path) for path in data.rglob('*') if path.is_file()},'Cancel changed library')
            results['cancel'] = 'PASS'
            # The library card's ordinary click enters the selected book.
            page.get_by_text('Picker混合批甲',exact=True).click()
            if page.get_by_role('button',name='替换封面',exact=True).count()==0:
                page.get_by_role('button',name='←',exact=True).click()
            cover = page.get_by_role('button',name='替换封面',exact=True)
            cover.wait_for()
            with page.expect_file_chooser() as chosen:
                cover.click()
            chosen.value.set_files(fixtures['png'])
            page.get_by_text('封面已更新',exact=True).wait_for()
            image = page.locator('img[src*="/api/library/cover/"]').first
            image.wait_for()
            page.wait_for_function("() => [...document.images].some(i => i.src.includes('/api/library/cover/') && i.complete && i.naturalWidth === 4)")
            image.screenshot(path=str(out/'browser-cover.png'))
            alpha = next(book for book in books if book['original_path']=='file:'+fixtures['alpha'].name)
            with urllib.request.urlopen(f'http://127.0.0.1:{backend}/api/library/cover/{alpha["book_id"]}',timeout=20) as response:
                require(response.read()==fixtures['png'].read_bytes(),'Browser cover bytes differ')

            require(not errors, str(errors))
            results['cover-decoded'] = 'PASS'
            browser.close()
    finally:
        process_status = [{'command':proc.args, 'pid':proc.pid, 'before_cleanup':proc.poll()} for proc in processes]
        for proc in reversed(processes):
            if proc.poll() is None:
                if os.name=='nt': subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
                else: proc.terminate()
                proc.wait(timeout=15)
        for log in logs: log.close()
        (out/'results.json').write_text(json.dumps({'results':results,'auto_sha256':sha(args.auto_bin),
             'data':str(data), 'processes':process_status,
             'dependency_roots':{key:env.get(key) for key in ['AUTO_UI_ROOT','AUTO_LANG_ROOT','AUTO_WEB_ROOT','AUTO_DOWN_ROOT','AUTO_MAN_ROOT']}},ensure_ascii=False,indent=2),encoding='utf-8')
    require(set(results)=={'file-byte-import','cancel','cover-decoded'},str(results))
    print(json.dumps(results))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--auto-bin',type=Path,required=True)
    parser.add_argument('--out-dir',type=Path,required=True)
    run(parser.parse_args())
