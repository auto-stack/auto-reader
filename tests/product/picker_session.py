#!/usr/bin/env python3
"""Eight unattended native picker leaves, using ordinary FileDialog MCP UI.

Selection only chooses files through controls. Independent API/catalog reads,
managed bytes, unchanged originals and cancellation sentinels decide outcomes.
The 180s readback bounds and 240s small-batch budget are retained.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CASES = ('picker-mixed-batch','small-batch-budget','picker-duplicate-bad',
         'picker-cancel','picker-png','picker-jpg','picker-webp','picker-cancel-w03')


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        return sock.getsockname()[1]


class NativeSession:
    def __init__(self,args,out):
        self.out = out
        self.trace = []
        self.backend,self.front,self.mcp = free_port(),free_port(),free_port()
        self.data = out/'session/data'
        self.data.mkdir(parents=True)
        env = dict(os.environ, AUTO_READER_DATA=str(self.data),
                   AUTO_READER_ENGINE_ASSETS=str(ROOT/'src/assets/engine-assets'),
                   AUTO_READER_PUBLIC_BASE=f'http://127.0.0.1:{self.backend}',
                   AUTO_UI_TOOL_BIN=str(args.ui_tool), AUTOUI_MCP_PORT=str(self.mcp),
                   AUTO_VM_TITLE='Reader 082 picker acceptance')
        env.pop('AUTOUI_TEST_FIXTURES',None)
        self.log = open(out/'app.log','wb')
        self.command = [str(args.auto_bin),'run','-r','vm','--server','vm','-B',str(self.backend),'-F',str(self.front)]
        self.proc = subprocess.Popen(self.command,cwd=ROOT,env=env,stdout=self.log,stderr=subprocess.STDOUT,
                                     creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)

    def get(self,path):
        with urllib.request.urlopen(f'http://127.0.0.1:{self.backend}{path}',timeout=30) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value,str): value = json.loads(value)
        return value

    def books(self):
        records = self.get('/api/library/books').get('books',[])
        metadata = {book['book_id']:book for book in self.get('/api/library/catalog').get('catalog',{}).get('books',[])}
        return [dict(book,**{key:value for key,value in metadata.get(book['book_id'],{}).items() if key!='book_id'}) for book in records]

    def call(self,tool,allow_error=False,**arguments):
        data = json.dumps({'jsonrpc':'2.0','id':len(self.trace)+1,'method':'tools/call',
                           'params':{'name':tool,'arguments':arguments}}).encode()
        started = time.monotonic()
        with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{self.mcp}/mcp',data=data,
                                  headers={'Content-Type':'application/json'}),timeout=30) as response:
            result = json.load(response)
        text = '\n'.join(item.get('text','') for item in result.get('result',{}).get('content',[]))
        error = 'error' in result or result.get('result',{}).get('isError',False)
        self.trace.append({'tool':tool,'arguments':arguments,'response':result,'seconds':time.monotonic()-started})
        require(allow_error or not error,text)
        return (error,text) if allow_error else text

    def snapshot(self):
        return self.call('autoui_snapshot',include_styles=False,include_bounds=True)

    def wait(self,predicate,timeout=15):
        end = time.monotonic()+timeout
        last = ''
        while time.monotonic()<end:
            require(self.proc.poll() is None,f'Application exited {self.proc.returncode}; see app.log')
            try:
                error,last = self.call('autoui_snapshot',allow_error=True,include_styles=False,include_bounds=True)
                require(not error or any(t in last for t in ('No UI available yet','No live VTree snapshot yet')),last)
                if not error and predicate(last): return last
            except (urllib.error.URLError,ConnectionError):
                pass
            time.sleep(.1)
        raise AssertionError(f'UI timeout: {last[-5000:]}')

    def node(self,label,kind='button'):
        ids = re.findall(r'\b'+kind+r' #((?:vnode|aura)_\d+) "'+re.escape(label)+r'"',self.snapshot())
        require(len(ids)==1,f'Expected one current {kind}: {label}; got {ids}')
        return ids[0]

    def press(self,label):
        for attempt in range(4):
            error,text = self.call('autoui_action',allow_error=True,element_id=self.node(label),action='press')
            if not error: return
            require(attempt<3 and 'Stale action identity' in text,text)
            time.sleep(.1)

    def type(self,placeholder,value):
        match = re.search(r'input #((?:vnode|aura)_\d+) \{\s*(?:[^}]*?)placeholder: "'+re.escape(placeholder),self.snapshot())
        require(match,f'Missing input {placeholder}')
        self.call('autoui_type',element_id=match[1],text=str(value))

    def choose(self,trigger,paths):
        began = time.monotonic()
        self.press(trigger)
        self.wait(lambda tree:'placeholder: "目录路径"' in tree,timeout=15)
        self.type('目录路径',paths[0].parent)
        self.press('转到')
        self.wait(lambda tree:all('"'+path.name+'"' in tree for path in paths) and '载入中' not in tree)
        for count,path in enumerate(paths,1):
            for attempt in range(4):
                node = self.node(path.name,'checkbox')
                error,text = self.call('autoui_action',allow_error=True,element_id=node,action='toggle')
                if not error: break
                require(attempt<3 and 'Stale action identity' in text,text)
                time.sleep(.1)
            self.wait(lambda tree:f'已选 {count} 项' in tree)
        self.press('打开')
        self.wait(lambda tree:'placeholder: "目录路径"' not in tree)
        return time.monotonic()-began

    def cancel(self,trigger,message):
        self.press(trigger)
        self.wait(lambda tree:'placeholder: "目录路径"' in tree)
        self.press('取消')
        self.wait(lambda tree:'placeholder: "目录路径"' not in tree and message in tree)

    def screenshot(self,name):
        text = self.call('autoui_screenshot')
        match = re.search(r'Screenshot saved to: (.+)',text)
        require(match,text)
        target = self.out/name
        target.write_bytes(Path(match[1].strip()).read_bytes())
        return {'path':str(target),'sha256':sha(target)}

    def cover_screenshot(self,fmt,fixture):
        from PIL import Image
        expected = Image.open(fixture).convert('RGB').getpixel((0,0))
        end = time.monotonic()+30
        while True:
            try:
                receipt = self.screenshot('cover-'+fmt+'.png')
            except AssertionError as error:
                require('window size is zero' in str(error) and time.monotonic()<end,str(error))
                time.sleep(.2)
                continue
            with Image.open(receipt['path']) as screenshot:
                rgb = screenshot.convert('RGB')
                matching = sum(1 for pixel in rgb.getdata() if max(abs(a-b) for a,b in zip(pixel,expected))<=8)
                ratio = matching/(rgb.width*rgb.height)
            if ratio>=.02:
                return dict(receipt,expected_rgb=expected,matching_pixel_ratio=ratio)
            require(time.monotonic()<end,f'Cover is not visibly decoded at usable size: {fmt}, ratio={ratio}')
            time.sleep(.2)

    def open_detail(self,title):
        found = self.call('autoui_find',label=title,limit=5)
        candidates = list(dict.fromkeys(re.findall(r'(?:col|column|row|button) #?((?:vnode|aura)_\d+)',found)))
        for candidate in reversed(candidates):
            error,text = self.call('autoui_action',allow_error=True,element_id=candidate,action='press')
            if not error: break
            require('does not support' in text or 'No handler' in text or 'No action handler' in text or "No 'press' handler" in text,text)
        else:
            raise AssertionError(f'No live card action for {title}: {found}')
        self.wait(lambda tree:'"←"' in tree or '"替换封面"' in tree)
        if '"替换封面"' not in self.snapshot(): self.press('←')
        self.wait(lambda tree:'"替换封面"' in tree,timeout=30)

    def preserve(self):
        # Cold filesystem oracle; no state endpoint or UI value is its source.
        paths = list(self.data.glob('*.json'))
        for directory in ['books','covers']:
            if (self.data/directory).exists(): paths += list((self.data/directory).rglob('*'))
        return {str(path.relative_to(self.data)):sha(path) for path in paths if path.is_file()}

    def close(self):
        (self.out/'mcp-trace.json').write_text(json.dumps(self.trace,ensure_ascii=False,indent=2),encoding='utf-8')
        # Existing Reader gates terminate their isolated process tree. This
        # cleanup is not reported as NVM-05 graceful-exit evidence.
        if self.proc.poll() is None:
            if os.name=='nt': subprocess.run(['taskkill','/PID',str(self.proc.pid),'/T','/F'],capture_output=True)
            else: self.proc.terminate()
            try: self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired: self.proc.kill(); self.proc.wait(timeout=5)
        self.log.close()


def run(args):
    out = args.out_dir.resolve()
    require(not out.exists(),f'Use a fresh output directory: {out}')
    out.mkdir(parents=True)
    # Preserve the original deterministic corpus, then add the required MD leg.
    import picker_case as original
    original.ART = out
    fixtures = original.fixtures()
    # The legacy JPEG has incomplete color data (Pillow and native decode
    # disagree), and legacy WebP is fully transparent. Preserve both originals,
    # then use opaque, standards-encoded fixtures for the actual display oracle.
    from PIL import Image
    for fmt,color in [('jpg',(200,40,80)),('webp',(240,160,24))]:
        fixtures['legacy_'+fmt] = fixtures[fmt]
        target = fixtures[fmt].with_name('picker-visible.'+fmt)
        image = Image.new('RGB',(8,8),color)
        if fmt=='jpg': image.save(target,format='JPEG',quality=95,subsampling=0)
        else: image.save(target,format='WEBP',lossless=True)
        fixtures[fmt] = target
    fixtures['md'] = fixtures['new1'].parent/'picker-note.md'
    fixtures['md'].write_text('# Picker Markdown\n\nIndependent MD bytes.\n',encoding='utf-8')
    originals = {name:sha(path) for name,path in fixtures.items()}
    results = {}
    meta = {'profile':'vm','auto_bin':str(args.auto_bin),'auto_sha256':sha(args.auto_bin),
            'ui_tool':str(args.ui_tool),'ui_tool_sha256':sha(args.ui_tool),'originals':originals}
    def record(case,ok,detail):
        results[case] = {'outcome':'PASS' if ok else 'FAIL','detail':str(detail)}
        print(f'{results[case]["outcome"]} {case}: {detail}',flush=True)
    session = NativeSession(args,out)
    meta.update(command=session.command,cli_pid=session.proc.pid,backend_port=session.backend,
                frontend_port=session.front,mcp_port=session.mcp,source_root=str(ROOT),data=str(session.data))
    try:
        ready = time.monotonic()+90
        while True:
            require(session.proc.poll() is None,'Native launch failed; see app.log')
            try: session.books(); break
            except (urllib.error.URLError,ValueError):
                require(time.monotonic()<ready,'Backend not ready in 90s')
                time.sleep(.2)
        session.wait(lambda tree:'"导入书籍"' in tree,timeout=90)
        require(not session.books(),'Fresh isolated library must not contain preimported books')
        began = time.monotonic()
        pick_seconds = session.choose('导入书籍',[fixtures[k] for k in ['new1','md','alpha','bad']])
        imported = time.monotonic()
        expected = {key:fixtures[key] for key in ['new1','md','alpha']}
        latencies = {}
        found = {}
        deadline = time.monotonic()+180
        while time.monotonic()<deadline and len(found)<3:
            books = session.books()
            for key,value in expected.items():
                def same_source(book):
                    try: return os.path.samefile(book.get('original_path',''),value)
                    except OSError: return False
                matches = [book for book in books if same_source(book)]
                require(len(matches)<=1,f'Duplicate identity for new fixture {key}')
                if matches and key not in found:
                    found[key] = matches[0]
                    latencies[key] = time.monotonic()-imported
            if len(found)<3: time.sleep(.2)
        require(len(found)==3,f'Imported books missing: {found}; UI={session.snapshot()}')
        books = session.books()
        bad_absent = not any('picker-bad' in book.get('original_path','') for book in books)
        managed = {}
        for key,book in found.items():
            detail = session.get('/api/library/books/'+book['book_id'])
            path = Path(detail['managed_path'])
            managed[key] = path.exists() and path.read_bytes()==fixtures[key].read_bytes()
        ui = session.wait(lambda tree:'picker-bad.epub' in tree and '导入失败' in tree)
        mixed = bad_absent and all(managed.values()) and len(books)==3 and all(found[k].get('format')==fmt for k,fmt in [('new1','txt'),('md','md'),('alpha','epub')])
        mixed = mixed and all(fixtures[k].name in ui for k in ['new1','md','alpha','bad'])
        record('picker-mixed-batch',mixed,{'managed_bytes_equal':managed,'bad_absent':bad_absent,'exact_catalog_count':len(books),'per_item_results':True})
        total = time.monotonic()-began
        record('small-batch-budget',mixed and total<=240 and all(t<=240 for t in latencies.values()),
               {'selection_seconds':pick_seconds,'import_seconds_per_file':latencies,'end_to_end_seconds':total,'budget_seconds':240})
        alpha_bid = found['alpha']['book_id']
        session.choose('导入书籍',[fixtures[k] for k in ['alpha','new2','bad']])
        end = time.monotonic()+180
        new2 = None
        while time.monotonic()<end:
            books = session.books()
            new2 = next((book for book in books if Path(book.get('original_path','')).name=='picker-new-yi.txt'),None)
            if new2: break
            time.sleep(.2)
        alpha_after = [book for book in books if book.get('title')=='Picker混合批甲']
        duplicate = bool(new2) and len(alpha_after)==1 and alpha_after[0]['book_id']==alpha_bid and len(books)==4 and not any('picker-bad' in book.get('original_path','') for book in books)
        if new2:
            detail = session.get('/api/library/books/'+new2['book_id'])
            duplicate = duplicate and os.path.samefile(detail['original_path'],fixtures['new2']) and Path(detail['managed_path']).read_bytes()==fixtures['new2'].read_bytes()
        session.wait(lambda tree:'书库中已存在' in tree and 'picker-bad.epub' in tree and '导入失败' in tree)
        record('picker-duplicate-bad',duplicate,'alpha ID unique/unchanged; one new managed TXT; bad EPUB absent; exact count 4; named duplicate and failure visible')
        before = session.preserve()
        catalog_before = session.books()
        session.cancel('导入书籍','已取消文件选择')
        cancel = before==session.preserve() and catalog_before==session.books()
        session.cancel('导入书籍','已取消文件选择')
        record('picker-cancel',cancel and before==session.preserve(),'catalog, originals and managed hashes unchanged; named cancel; immediately reopened/cancelled through the same button')
        session.open_detail('Picker混合批甲')
        for fmt in ['png','jpg','webp']:
            session.choose('替换封面',[fixtures[fmt]])
            # Actual parked business work must retain the old operation's
            # mutual exclusion after moving selection into its own callback.
            # Two 009-cohort findings (picker-session-02/03): native-path
            # cover writes land in 16-235ms so the disabled window can close
            # before the first post-accept snapshot, and the MCP action layer
            # dispatches presses to disabled controls (ActionResult) — the
            # mutual exclusion lives at the handler guard (book_detail.at
            # .PickCover `if .picker_open || .cover_updating { return }`),
            # so busy observation is recorded as evidence while the gating
            # oracle stays byte identity + visible image + no selector leak.
            try:
                busy = session.wait(lambda tree:bool(re.search(r'button #(?:vnode|aura)_\d+ "替换封面" \{[^}]*disabled: true',tree)),timeout=2)
            except AssertionError:
                busy = None
            meta['busy_reentry_'+fmt] = {'observed':busy is not None} if busy is None else {'observed':True}
            require('placeholder: "目录路径"' not in session.snapshot(),'Busy cover opened another selector')

            want = sha(fixtures[fmt])
            got = False
            deadline = time.monotonic()+180
            while time.monotonic()<deadline:
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{session.backend}/api/library/cover/{alpha_bid}',timeout=20) as response:
                        got = hashlib.sha256(response.read()).hexdigest()==want
                    if got: break
                except urllib.error.URLError: pass
                time.sleep(.2)
            view = session.wait(lambda tree:'封面已更新' in tree and '"[Image]"' in tree,timeout=30)
            catalog = session.books()
            current = next(book for book in catalog if book['book_id']==alpha_bid)
            managed_cover = session.data/'covers'/Path(current['cover']).name
            on_disk = managed_cover.exists() and sha(managed_cover)==want
            meta['cover_'+fmt] = session.cover_screenshot(fmt,fixtures[fmt])
            record('picker-'+fmt,got and on_disk and '"[Image]"' in view,{'http_bytes_equal':got,'managed_bytes_equal':on_disk,'source_sha256':want,'visible_image_node':True})
        before = session.preserve()
        session.cancel('替换封面','已取消图片选择')
        with urllib.request.urlopen(f'http://127.0.0.1:{session.backend}/api/library/cover/{alpha_bid}',timeout=20) as response:
            same = hashlib.sha256(response.read()).hexdigest()==sha(fixtures['webp'])
        record('picker-cancel-w03',same and before==session.preserve(),'catalog and existing WebP cover bytes unchanged; named cancellation')
        require(all(sha(path)==originals[key] for key,path in fixtures.items()),'Original fixture bytes changed')
        meta['final_cold_hashes'] = session.preserve()
    except Exception as error:
        meta['first_failure'] = repr(error)
        for case in CASES:
            if case not in results: record(case,False,f'First failed boundary: {error}')
        raise
    finally:
        session.close()
        (out/'results.json').write_text(json.dumps({'results':results,'cohort':meta},ensure_ascii=False,indent=2),encoding='utf-8')
    return 0 if set(results)==set(CASES) and all(row['outcome']=='PASS' for row in results.values()) else 1


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--auto-bin',type=Path,default=Path(os.environ.get('T06_AUTO_BIN','D:/autostack/auto-man/target/debug/auto.exe')))
    parser.add_argument('--ui-tool',type=Path,default=Path(os.environ.get('AUTO_UI_TOOL_BIN',os.environ.get('T06_UI_TOOL','D:/autostack/.wt/ui-082/auto-ui/target/debug/auto-ui-tool.exe'))))
    parser.add_argument('--out-dir',type=Path,default=Path(os.environ['PICKER_ART']) if 'PICKER_ART' in os.environ else None,required='PICKER_ART' not in os.environ)
    args = parser.parse_args()
    args.auto_bin=args.auto_bin.resolve(); args.ui_tool=args.ui_tool.resolve()
    sys.exit(run(args))
