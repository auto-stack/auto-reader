#!/usr/bin/env python3
"""W-03 metadata UI legs: edit-cancel discards, save persists across cold restart.

Detail-page modal driven entirely through ordinary MCP controls (autoui_type /
autoui_action press): no OS dialog, no human waits, no synthetic events.
Oracles are independent reads — catalog reads, detail snapshots, managed
source bytes — never the UI alone. Cancel must leave title/author untouched;
save must survive a cold process restart with the same data directory and the
source file bytes must never change.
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
CASES = ("metadata-edit-cancel", "metadata-save-restart")

MARK_TITLE = "元数据UI腿题名甲"
MARK_AUTHOR = "元数据作者乙"


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


class Session:
    """Thin VM boot around the shared picker_session NativeSession env recipe,
    plus stdin-PIPE so the cold-restart leg can quit through the driver's own
    q channel instead of a hard kill."""

    def __init__(self, args, out, data, log_name='app.log'):
        self.out = out
        self.data = data
        self.trace = []
        self.backend, self.front, self.mcp = free_port(), free_port(), free_port()
        env = dict(os.environ, AUTO_READER_DATA=str(data),
                   AUTO_READER_ENGINE_ASSETS=str(ROOT / 'src/assets/engine-assets'),
                   AUTO_READER_PUBLIC_BASE=f'http://127.0.0.1:{self.backend}',
                   AUTO_UI_TOOL_BIN=str(args.ui_tool), AUTOUI_MCP_PORT=str(self.mcp),
                   AUTO_VM_TITLE='Reader 009 metadata acceptance')
        env.pop('AUTOUI_TEST_FIXTURES', None)
        self.log = open(out / log_name, 'wb')
        self.command = [str(args.auto_bin), 'run', '-r', 'vm', '--server', 'vm',
                        '-B', str(self.backend), '-F', str(self.front)]
        self.proc = subprocess.Popen(self.command, cwd=ROOT, env=env, stdin=subprocess.PIPE,
                                     stdout=self.log, stderr=subprocess.STDOUT,
                                     creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)

    def quit(self, timeout=30):
        try:
            if self.proc.poll() is None and self.proc.stdin:
                self.proc.stdin.write(b'q\n')
                self.proc.stdin.flush()
            self.proc.wait(timeout=timeout)
        except Exception:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(self.proc.pid), '/T', '/F'], capture_output=True)
            self.proc.wait(timeout=15)
        finally:
            self.log.close()

    def call(self, tool, allow_error=False, **arguments):
        data = json.dumps({'jsonrpc': '2.0', 'id': len(self.trace) + 1, 'method': 'tools/call',
                           'params': {'name': tool, 'arguments': arguments}}).encode()
        with urllib.request.urlopen(urllib.request.Request(
                f'http://127.0.0.1:{self.mcp}/mcp', data=data,
                headers={'Content-Type': 'application/json'}), timeout=30) as response:
            result = json.load(response)
        text = '\n'.join(item.get('text', '') for item in result.get('result', {}).get('content', []))
        error = 'error' in result or result.get('result', {}).get('isError', False)
        self.trace.append({'tool': tool, 'arguments': arguments})
        require(allow_error or not error, text)
        return (error, text) if allow_error else text

    def snapshot(self):
        return self.call('autoui_snapshot', include_styles=False, include_bounds=True)

    def wait(self, predicate, timeout=15):
        end = time.monotonic() + timeout
        last = ''
        while time.monotonic() < end:
            require(self.proc.poll() is None, f'Application exited {self.proc.returncode}; see app.log')
            try:
                error, last = self.call('autoui_snapshot', allow_error=True,
                                        include_styles=False, include_bounds=True)
                require(not error or 'No UI available yet' in last, last)
                if not error and predicate(last):
                    return last
            except (urllib.error.URLError, ConnectionError):
                pass
            time.sleep(0.2)
        raise AssertionError(f'UI timeout: {last[-3000:]}')

    def books(self):
        with urllib.request.urlopen(f'http://127.0.0.1:{self.backend}/api/library/catalog',
                                    timeout=30) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value, str):
                value = json.loads(value)
        return value.get('catalog', {}).get('books', [])

    def import_bytes(self, name, text, author):
        req = urllib.request.Request(
            f'http://127.0.0.1:{self.backend}/api/library/import-bytes',
            data=json.dumps({'name': name, 'content_text': text,
                             'author': author, 'force': False}).encode(),
            headers={'Content-Type': 'application/json'}, method='POST')
        with urllib.request.urlopen(req, timeout=120) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value, str):
                value = json.loads(value)
        return value

    def book_detail(self, bid):
        with urllib.request.urlopen(f'http://127.0.0.1:{self.backend}/api/library/books/{bid}',
                                    timeout=30) as response:
            value = json.load(response)
        for _ in range(2):
            if isinstance(value, str):
                value = json.loads(value)
        return value

    def press(self, label, kind='button'):
        ids = re.findall(r'\b' + kind + r' #((?:vnode|aura)_\d+) "' + re.escape(label) + r'"',
                         self.snapshot())
        require(len(ids) == 1, f'Expected one {kind}: {label}; got {ids}')
        for attempt in range(4):
            error, text = self.call('autoui_action', allow_error=True,
                                    element_id=ids[0], action='press')
            if not error:
                return
            require(attempt < 3 and 'Stale action identity' in text, text)
            time.sleep(0.2)
            ids = re.findall(r'\b' + kind + r' #((?:vnode|aura)_\d+) "' + re.escape(label) + r'"',
                             self.snapshot())
            require(len(ids) == 1, f'Expected one {kind}: {label}; got {ids}')

    def type_placeholder(self, placeholder, value):
        snap = self.snapshot()
        match = re.search(r'input #((?:vnode|aura)_\d+) \{\s*(?:[^}]*?)placeholder: "'
                          + re.escape(placeholder), snap)
        require(match, f'Missing input {placeholder}; snap tail: {snap[-1200:]}')
        self.call('autoui_type', element_id=match[1], text=str(value))

    def open_detail(self, title):
        # picker_session 的既证迂回：卡片链按压可能落在直达阅读的动作上——
        # 等←或详情钮，未见详情钮则按←回到详情，再等详情钮在树。
        end = time.monotonic() + 90
        while True:
            try:
                error, found = self.call('autoui_find', allow_error=True, label=title, limit=5)
            except (urllib.error.URLError, ConnectionError):
                error, found = True, 'mcp not listening yet'
            if not error and 'No nodes found' not in found and 'not listening' not in found:
                break
            require(time.monotonic() < end and self.proc.poll() is None,
                    f'card not found live: {found[:200]}')
            time.sleep(1.0)
        candidates = list(dict.fromkeys(re.findall(r'(?:col|column|row|button) #?((?:vnode|aura)_\d+)', found)))
        for candidate in reversed(candidates):
            error, text = self.call('autoui_action', allow_error=True,
                                    element_id=candidate, action='press')
            if not error:
                break
            require('does not support' in text or 'No handler' in text or 'No action handler' in text
                    or "No 'press' handler" in text, text)
        else:
            raise AssertionError(f'No live card action for {title}')
        self.wait(lambda tree: '"←"' in tree or '"编辑元数据"' in tree, timeout=60)
        if '"编辑元数据"' not in self.snapshot():
            self.press('←')
        self.wait(lambda tree: '"编辑元数据"' in tree, timeout=60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--auto-bin', type=Path,
                        default=Path(os.environ.get('T06_AUTO_BIN', 'D:/autostack/auto-man/target/debug/auto.exe')))
    parser.add_argument('--ui-tool', type=Path,
                        default=Path(os.environ.get('AUTO_UI_TOOL_BIN', os.environ.get('T06_UI_TOOL', ''))))
    parser.add_argument('--out-dir', type=Path, required=True)
    args = parser.parse_args()
    require(bool(os.environ.get('AUTO_UI_TOOL_BIN') or os.environ.get('T06_UI_TOOL')),
            '--ui-tool missing (frozen cohort tool: set AUTO_UI_TOOL_BIN)')
    require(args.ui_tool.exists(), f'--ui-tool missing on disk: {args.ui_tool}')
    args.auto_bin = args.auto_bin.resolve()
    args.ui_tool = args.ui_tool.resolve()
    out = args.out_dir.resolve()
    require(not out.exists(), f'Use a fresh output directory: {out}')
    out.mkdir(parents=True)

    data = out / 'data'
    data.mkdir()
    SOURCE_TEXT = 'W-03 metadata UI leg source bytes——编辑取消/保存冷重启oracle源。\n'
    source_sha = hashlib.sha256(SOURCE_TEXT.encode('utf-8')).hexdigest()

    results = {}
    cohort = {'auto_bin': str(args.auto_bin), 'ui_tool': str(args.ui_tool), 'source_sha256': source_sha}

    def record(case, ok, detail):
        results[case] = {'outcome': 'PASS' if ok else 'FAIL', 'detail': str(detail)[:400]}
        print(f'{results[case]["outcome"]} {case}: {results[case]["detail"]}', flush=True)

    session = Session(args, out, data)

    def catalog_book():
        matches = [b for b in session.books() if b.get('book_id') == BID]
        require(len(matches) == 1, f'Expected exactly one fixture book {BID}, got {len(matches)}')
        return matches[0]

    def managed_intact():
        detail = session.book_detail(BID)
        managed = str(detail.get('managed_path', ''))
        return bool(managed) and os.path.exists(managed) and sha(managed) == source_sha

    try:
        end = time.monotonic() + 90
        while True:
            require(session.proc.poll() is None, 'Native launch failed; see app.log')
            try:
                session.books()
                break
            except (urllib.error.URLError, ValueError):
                require(time.monotonic() < end, 'Backend not ready in 90s')
                time.sleep(0.2)
        imported = session.import_bytes('metadata-src.txt', SOURCE_TEXT, '原始作者')
        require(imported.get('code') == 'ok' and imported.get('book_id'),
                f'import-bytes failed: {imported}')
        BID = str(imported['book_id'])
        end = time.monotonic() + 30
        while time.monotonic() < end and not catalog_book():
            time.sleep(0.3)
        original = catalog_book()
        # catalog 条目仅含覆盖字段（round53 定谳）——未覆盖时 title/author 须
        # 从 detail 端点解析有效值（override 或来源题名）。
        detail0 = session.book_detail(BID)
        original_title = str(original.get('title') or detail0.get('title'))
        original_author = str(original.get('author') or detail0.get('author'))
        require(original_title and original_title not in ('None', '') and original_title != MARK_TITLE,
                f'fixture imported without title: {detail0}')
        require(managed_intact(), 'managed bytes differ at baseline')

        # ── metadata-edit-cancel: typed marker then Cancel discards everything ──
        session.open_detail(original_title)
        session.press('编辑元数据')
        session.wait(lambda tree: '题名（留空=恢复原题名）' in tree)
        session.type_placeholder('书名', MARK_TITLE)
        typed = session.wait(lambda tree: f'value: "{MARK_TITLE}"' in tree, timeout=10)
        require(f'value: "{MARK_TITLE}"' in typed, 'marker title did not replace the pre-filled value')
        session.press('取消')
        session.wait(lambda tree: '题名（留空=恢复原题名）' not in tree)
        after_cancel = session.book_detail(BID)
        cancel_ok = (str(after_cancel.get('title')) == original_title
                     and str(after_cancel.get('author')) == original_author
                     and managed_intact())
        record('metadata-edit-cancel', cancel_ok,
               {'title_after': str(after_cancel.get('title')), 'original_title': original_title,
                'author_after': str(after_cancel.get('author')), 'source_bytes_equal': managed_intact()})

        # ── metadata-save-restart: save persists across cold process restart ──
        session.press('编辑元数据')
        session.wait(lambda tree: '题名（留空=恢复原题名）' in tree)
        session.type_placeholder('书名', MARK_TITLE)
        session.type_placeholder('作者', MARK_AUTHOR)
        session.wait(lambda tree: f'value: "{MARK_TITLE}"' in tree, timeout=10)
        session.press('保存')
        session.wait(lambda tree: '题名（留空=恢复原题名）' not in tree and f'"{MARK_TITLE}"' in tree, timeout=30)
        saved = catalog_book()
        require(str(saved.get('title_override')) == MARK_TITLE
                and str(saved.get('author_override')) == MARK_AUTHOR,
                f'save did not persist catalog overrides: {saved}')
        session.quit()
        require(session.proc.returncode == 0, f'cold exit nonzero: {session.proc.returncode}')

        session = Session(args, out, data, log_name='app2.log')
        end = time.monotonic() + 90
        while True:
            require(session.proc.poll() is None, 'Relaunch failed; see app2.log')
            try:
                session.books()
                break
            except (urllib.error.URLError, ValueError):
                require(time.monotonic() < end, 'Backend not ready in 90s after restart')
                time.sleep(0.2)
        # 冷重启有效题名的断言层=书架卡搜索（override 已由 shelf 解析）+ 详情页
        # 渲染快照；/api/library/books/{bid} 端点返回源记录不解析 override
        # （override 由页面 .eff_title 客户端合并——round53 同源定谳），不作断言层。
        session.open_detail(MARK_TITLE)
        detail_snap = session.snapshot()
        require(f'"{MARK_TITLE}"' in detail_snap,
                'detail page does not show the persisted override title after cold restart')
        restarted = catalog_book()
        restart_ok = (str(restarted.get('title_override')) == MARK_TITLE
                      and str(restarted.get('author_override')) == MARK_AUTHOR
                      and managed_intact())
        record('metadata-save-restart', restart_ok,
               {'detail_page_shows_override': True,
                'catalog_title_override': str(restarted.get('title_override')),
                'catalog_author_override': str(restarted.get('author_override')),
                'source_bytes_equal': managed_intact(),
                'cold_exit_code': 0})
        cohort['final_catalog'] = {k: restarted.get(k) for k in ('title_override', 'author_override', 'book_id')}
    except Exception as error:
        for case in CASES:
            if case not in results:
                record(case, False, f'first failure: {error!r}'[:400])
        raise
    finally:
        session.quit() if session.proc.poll() is None else session.log.close()
        (out / 'results.json').write_text(
            json.dumps({'results': results, 'cohort': cohort}, ensure_ascii=False, indent=2) + '\n',
            encoding='utf-8')
        (out / 'mcp-trace.json').write_text(
            json.dumps(session.trace, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return 0 if all(r['outcome'] == 'PASS' for r in results.values()) else 1


if __name__ == '__main__':
    sys.exit(main())
