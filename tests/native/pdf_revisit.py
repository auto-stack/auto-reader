"""Desktop integration replay. Exercises the real AV host and WebView2 twice.
Both launches require prepared routes. No application state is injected into
the view. All inputs are owned temporary book and Notes data.
"""
from contextlib import contextmanager
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pdf_workspace import ENGINE, NOTES_HASH, TEXT, compact, import_pdf, notes_main, reader, sha


@contextmanager
def desktop_workspace(parent, started):
    """Wait for WebView2 to release only our own profile, within the case budget."""
    tmp = tempfile.TemporaryDirectory(dir=parent)
    try:
        yield Path(tmp.name)
    finally:
        while True:
            try:
                tmp.cleanup()
                break
            except OSError as exc:
                left = started + 10 - time.perf_counter()
                if getattr(exc, 'winerror', None) not in (32, 145) or left <= 0:
                    raise
                time.sleep(min(.05, left))


class NativeReader:
    def __init__(self, args):
        self.args = args
        self.proc = None
        self.number = 0
        self.start = time.perf_counter()

    def open_fixture(self, work):
        # A route is compiled for a specific book UUID. The dev build stores
        # the original library record from Reader's real PDF importer. Check
        # another full import here, then reopen a private copy of that fixture.
        probe = work / 'import'
        probe.mkdir()
        with reader(self.args.binary, probe) as (_, call):
            imported, _ = import_pdf(call, TEXT)
        seed = json.loads((self.args.cache / 'reader-fixture.json').read_bytes())
        if (seed['routes'] != self.args.routes_sha or seed['reader'] != self.args.binary_sha.lower()
                or seed['tool'] != self.args.tool_sha.lower()):
            raise SystemExit('PREP_STALE: desktop fixture')
        catalog = seed['catalog']
        book, = catalog['books']
        self.book_id = book['book_id']
        for field in ('source_hash', 'chapter_count', 'title', 'author', 'size', 'format'):
            assert book[field] == imported[field], field
        library = work / 'library'
        original = library / 'books' / ('sha256-' + sha(TEXT)) / 'original.pdf'
        original.parent.mkdir(parents=True)
        original.write_bytes(TEXT.read_bytes())
        book['managed_path'] = original.as_posix()
        (library / 'library.json').write_text(compact(catalog), encoding='utf8')
        with reader(self.args.binary, work) as (_, call):
            result = call('/api/library/import', path=TEXT.as_posix(), author='Reader', force=False)
            assert result['code'] == 'duplicate' and result['existing_id'] == book['book_id']
            session = dict(book_id=book['book_id'], source_hash=book['source_hash'])
            active = call('/api/reader/pdf/open', **session)
            assert active['ok']
            session['session_id'] = active['session_id']
            assert call('/api/reader/session', **session, engine=ENGINE)['error'] == 'session_already_bound'
        return book, session

    def begin(self, work, base, call):
        self.number += 1
        print('Opening Reader',self.number, time.perf_counter() - self.start, flush=True)
        self.started = time.perf_counter()
        self.call = call
        self.session = None
        self.evidence = self.args.out_dir / f'desktop-{self.number}.json'
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port = sock.getsockname()[1]
        # Use a different WebView2 profile on each cold start.
        env = dict(os.environ, AUTO_HTTP_BASE=base, AUTO_HTTP_PORT=str(urlsplit(base).port),
                   AUTO_UI_BACK_TOPOLOGY='service', AUTO_UI_ENGINE='ace',
                   AUTO_AV_LAZY='0', AUTO_UI_AV_ROUTES_SHA256=self.args.routes_sha,
                   AUTO_AV_CACHE_DIR=str(self.args.cache), AUTO_AV_CACHE_DIAG='1',
                   AUTO_UI_EVIDENCE_PATH=str(self.evidence), AUTO_UI_MIN_FRAMES='8',
                   AUTO_UI_AV_PREFETCH='/book/' + self.book_id + '/chapter/0',
                   AUTO_UI_TICK_INTERVAL_MS='20', AUTO_UI_HOLD_MS='105000',
                   AUTO_READER_DATA=str(work/'library'),
                   AUTO_UI_INSTANCES='1', AUTO_UI_SCRIPT='5:clickpagemsg:0:CardClick,6:await-page:0:Back',
                   WEBVIEW2_USER_DATA_FOLDER=str(work/f'webview-{self.number}'),
                   WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=f'--remote-debugging-port={port} --remote-debugging-address=127.0.0.1 --no-proxy-server --disable-background-networking --disable-component-update --disable-sync')
        env.pop("AUTO_READER_PDF_PROBE", None)
        with (self.args.out_dir/f'desktop-{self.number}.log').open('wb') as log:
            self.proc = subprocess.Popen([self.args.tool,'--internal-vm-exec-ace','src/front/app.at'],
                                         cwd=self.args.project, env=env, stdin=subprocess.PIPE, stdout=log, stderr=log)
        self.endpoint = f'http://127.0.0.1:{port}'

    def __call__(self, pw, work, base, call):
        if self.proc is None:
            self.begin(work, base, call)
        assert self.call is call
        endpoint = self.endpoint
        while self.proc.poll() is None and time.perf_counter()-self.started < 145:
            try:
                with urlopen(endpoint+'/json/list',timeout=.5) as response:
                    targets = json.load(response)
            except OSError:
                time.sleep(.1)
                continue
            urls = [target['url'] for target in targets if target.get('url','').startswith(base+'/api/reader/asset/pdf-host.html?')]
            if not urls:
                time.sleep(.1)
                continue
            self.browser = pw.chromium.connect_over_cdp(endpoint, timeout=4000)
            # Target discovery can see the new URL before Playwright has
            # reported the matching navigation on this particular WebView.
            deadline = time.monotonic() + 1.5
            while True:
                candidates = [p for ctx in self.browser.contexts for p in ctx.pages]
                matches = [p for p in candidates
                           if p.url.startswith(base + '/api/reader/asset/pdf-host.html?')]
                if matches:
                    page, = matches
                    break
                if not candidates or time.monotonic() >= deadline:
                    raise AssertionError(('unattached native document',
                                          [urlsplit(p.url).path for p in candidates]))
                candidates[0].wait_for_timeout(25)
            self.session = parse_qs(urlsplit(page.url).query)['session'][0]
            print('AV attached',self.number,time.perf_counter()-self.started,flush=True)
            page.set_default_timeout(5000)
            page.on('pageerror',lambda e: print('view error', e.message[:140], flush=True))
            page.on('requestfailed',lambda r: print('view request',urlsplit(r.url).path,r.failure,flush=True))
            # WebView2 may be created before its initial frame is laid out.
            print('surface',urlsplit(page.url).path,page.evaluate('document.readyState'),flush=True)
            for _ in range(45):
                state=page.evaluate('''() => [document.body?.dataset.page, document.readyState,
                    document.querySelector('footer')?.innerText, document.querySelector('article canvas')?.width]''')
                if _ % 10 == 0: print('view',state,time.perf_counter()-self.started,flush=True)
                if state[0] == '1' and state[3]: break
                page.wait_for_timeout(100)
            page.locator('body[data-page="1"]').wait_for(timeout=1500)
            assert page.locator('article canvas').first.bounding_box()['width'] > 120
            print('AV ready',self.number,time.perf_counter()-self.started,flush=True)
            return page
        raise AssertionError('native Reader did not expose its PDF surface')

    def finish(self):
        # A scripted Back at a fixed frame can race the external Notes editor.
        # Signal it only after observing the expected selection or revisit.
        print('Leaving Reader',self.number,time.perf_counter() - self.start,flush=True)
        self.proc.stdin.write(b'Back\n')
        self.proc.stdin.close()
        self.proc.wait(timeout=110)
        assert self.proc.returncode == 0
        evidence = json.loads(self.evidence.read_bytes())
        history = [step['path'] for step in evidence['routes']['transitions']]
        assert not evidence['errors'] and not evidence['routes']['page']['errors']
        assert history[0] == '/' and '/chapter/' in history[1] and history[-1] == '/', history
        assert not self.call('/api/reader/pdf/surface?session_id='+self.session)['ok']
        print('AV returned to shelf and released the document', self.number, time.perf_counter()-self.started, flush=True)
        self.proc = None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=5)


def main():
    cli = argparse.ArgumentParser()
    for name in ('binary','tool','project','chrome','notes','notes-ui','out-dir','cache'):
        cli.add_argument('--'+name,type=Path,required=True)
    cli.add_argument('--binary-sha',required=True)
    cli.add_argument('--tool-sha',required=True)
    cli.add_argument('--routes-sha',required=True)
    args = cli.parse_args()
    started=time.perf_counter()
    if sha(args.notes)!=NOTES_HASH or sha(args.binary)!=args.binary_sha.lower() or sha(args.tool)!=args.tool_sha.lower():
        raise SystemExit('PREP_STALE: input identity')
    args.routes_sha = args.routes_sha.lower()
    routes = args.cache / 'av-routes-v1.json'
    if not routes.is_file() or sha(routes) != args.routes_sha or not (args.cache/'reader-fixture.json').is_file():
        raise SystemExit('PREP_STALE: prebuilt Reader routes')
    args.out_dir.mkdir(parents=True,exist_ok=True)
    if not os.environ.get('ACE_NODE_DESKTOP_PREPARED_RUSTC') or not os.environ.get('ACE_NODE_DESKTOP_ROOT'):
        raise SystemExit('PREP_MISSING: supply the verified desktop provider and compiler identity')
    args.native_reader=NativeReader(args)
    print('Identities checked', time.perf_counter() - started,flush=True)
    try:
        with desktop_workspace(args.out_dir, started) as tmp:
            try:
                notes_main(args, Path(tmp))
            finally:
                args.native_reader.stop()
                print('Service and browser cleanup', time.perf_counter() - started,flush=True)
    finally:
        elapsed=time.perf_counter()-started
        print('desktop cold revisit total (s)', elapsed,flush=True)
    if elapsed>10:
        raise SystemExit('deadline exceeded')
    print('PASS')


if __name__ == '__main__':
    main()
