"""W-04 UI腿（vm profile）：真实原生应用会话内的全库显示、分页与预算。

Plan §6：UI显示数量及分页正确；首次加载≤15s、warm查询/排序/过滤UI事件≤3s。
精确book_id次序已由数据门（verify_library_view_pipeline）关闭；本门的UI oracle是
显示层事实：卡片计数、页标签、总/匹配计数、每页题名multiset、首位题名采样、
真实像素截图。MCP动作含工具往返（有界上界口径）。
"""
import argparse
import base64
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
sys.path.insert(0, str(HERE))
import workspace_fixture  # noqa: E402

MCP_URL = None
REQ_ID = 0


def mcp(name, args=None, timeout=40):
    global REQ_ID
    REQ_ID += 1
    payload = {'jsonrpc': '2.0', 'id': REQ_ID, 'method': 'tools/call',
               'params': {'name': name, 'arguments': args or {}}}
    req = urllib.request.Request(MCP_URL, data=json.dumps(payload).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    # PLAN-081 T-05: mem_guard冻结窗MCP瞬断（plan081 receipts移交面，run10
    # W-09双叶实录）——连接拒绝=请求未达服务端（重发幂等安全），有界重试
    # 30s；仍拒绝则如实抛出。非拒绝类URLError（超时/读断）不重试（按压
    # 可能已送达，重发会双击）。
    _retry_dl = time.monotonic() + 30
    while True:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode('utf-8'))
            break
        except urllib.error.URLError as e:
            if (not isinstance(getattr(e, 'reason', None), ConnectionRefusedError)
                    or time.monotonic() >= _retry_dl):
                raise
            REQ_ID += 1
            payload['id'] = REQ_ID
            req = urllib.request.Request(
                MCP_URL, data=json.dumps(payload).encode('utf-8'),
                headers={'Content-Type': 'application/json'})
            time.sleep(1.0)
    if body.get('error'):
        raise RuntimeError(f'mcp {name}: {body["error"]}')
    out = {}
    for item in body.get('result', {}).get('content', []):
        if item.get('type') == 'text':
            out['text'] = item['text']
    return out


def snapshot_text():
    return mcp('autoui_snapshot', {'include_styles': False}).get('text', '')


def find_control(snap_label):
    """经autoui_find解析真实控件。

    find输出为根→匹配的祖先链。可按压节点选择：从链尾向根取第一个
    button/input（条件标签按钮的find匹配落在其Text子件上——Text不可按压，
    须取其button祖先；直标签按钮则链尾即button本身）。
    """
    res = mcp('autoui_find', {'label': snap_label, 'limit': 5})
    if 'No nodes found' in res.get('text', ''):
        raise RuntimeError('control not found: ' + snap_label)
    hits = re.findall(r'(button|input|row|col|text|scrollable) (vnode_\d+)', res.get('text', ''))
    if not hits:
        raise RuntimeError('control not found: ' + snap_label)
    for kind, vid in reversed(hits):
        if kind in ('button', 'input'):
            return vid
    raise RuntimeError('no pressable control for: ' + snap_label)


def press(label, out_dir=None, tag=''):
    try:
        element = find_control(label)
    except RuntimeError:
        if out_dir:
            (Path(out_dir) / f'fail-snap-{tag or label}.txt').write_text(
                snapshot_text(), encoding='utf-8')
        raise
    return mcp('autoui_action', {'element_id': element, 'action': 'press'})


def press_visible(label, timeout=12):
    """负载下UI可能瞬时空帧：等待标签真实渲染后再按压（测试鲁棒性，oracle不变）。"""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if label in snapshot_text():
                return press(label)
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError(f'control not visible in time: {label}')


def exists(label):
    return mcp('autoui_exists', {'label': label}).get('text', '')


UIA_PS1 = HERE / 'uia_act.ps1'


def uia(pid, mode, name='', outfile=None):
    """uia_act.ps1真实输入通道（UIA Invoke/click/dump；t02 native-ui已证模式）。

    round25发现MCP合成press在卡行/阅读页←存在路由变更不提交（合成派发路由
    域，§10裁定②A框架计划处置）——路由转移按压改走本通道，oracle不变。
    """
    cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
           '-File', str(UIA_PS1), '-TargetPid', str(pid), '-Mode', mode, '-Name', name]
    if outfile:
        cmd += ['-OutFile', str(outfile)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=90)
    return ((r.stdout or '') + (r.stderr or '')).strip()


def shot(out_dir, name):
    res = mcp('autoui_screenshot', {}, timeout=30)
    m = re.search(r'Screenshot saved to: (.+)$', res.get('text', ''), re.M)
    if not m:
        raise RuntimeError('no screenshot path: ' + res.get('text', '')[:200])
    src = Path(m.group(1).replace('\\\\?\\', ''))
    dst = Path(out_dir) / name
    data = None
    for attempt in range(4):
        try:
            data = src.read_bytes()
            break
        except FileNotFoundError:
            if attempt == 3:
                raise RuntimeError(
                    f'screenshot src missing after retries: {src} '
                    f'resp={res.get("text", "")[:300]}')
            time.sleep(0.5 * (attempt + 1))
    dst.write_bytes(data)
    src.unlink(missing_ok=True)
    return hashlib.sha256(dst.read_bytes()).hexdigest()


def page_facts(snap, title_set):
    """从渲染快照提取显示层事实。

    卡片=含`[for: book,`标记且onclick为.CardClick的col块（Demo块为.OpenDemo，
    跳过）；卡题名=块内命中已知题名集合的最长文本。
    """
    total = re.search(r'共 (\d+) 本 · 匹配 (\d+) 本', snap)
    page = re.search(r'第 (\d+) / (\d+) 页 · 每页 (\d+) 本', snap)
    lines = snap.splitlines()
    cards = []
    block = None
    block_indent = 0
    for line in lines:
        if '[for: book,' in line:
            if block is not None:
                cards.append(block)
            block = []
            block_indent = len(line) - len(line.lstrip())
            continue
        if block is not None:
            stripped = line.strip()
            indent = len(line) - len(line.lstrip())
            if 'onclick:' in stripped:
                block.append(stripped)
            elif stripped.startswith('text #') or (stripped.startswith('"') is False and stripped.endswith('"')):
                m = re.search(r'"(.*)"', stripped)
                if m:
                    block.append(m.group(1))
            elif indent <= block_indent and stripped.endswith('}'):
                cards.append(block)
                block = None
    if block is not None:
        cards.append(block)
    titles = []
    for texts in cards:
        joined = ' '.join(texts)
        if '.CardClick' not in joined:
            continue
        candidates = [t for t in title_set if t in joined]
        titles.append(max(candidates, key=len) if candidates else '<<unknown>>')
    return dict(total=int(total.group(1)) if total else -1,
                matched=int(total.group(2)) if total else -1,
                page=int(page.group(1)) if page else -1,
                pages=int(page.group(2)) if page else -1,
                per_page=int(page.group(3)) if page else -1,
                cards=len(cards), titles=titles)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--auto-bin', required=True)
    ap.add_argument('--ui-tool', required=True)
    ap.add_argument('--out-dir', required=True)
    ap.add_argument('--budget-cold', type=float, default=15.0)
    ap.add_argument('--budget-warm', type=float, default=3.0)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=False)
    (out / 'TMP').mkdir()

    workspace_fixture.generate(out / 'fixture')
    oracle_books = json.loads((out / 'fixture' / 'oracle.json').read_text(encoding='utf-8'))['books']
    title_set = {b['title'] for b in oracle_books}
    results = {}

    def record(case, ok, detail):
        assert case not in results, case
        results[case] = dict(outcome='PASS' if ok else 'FAIL', detail=str(detail)[:300])
        print(json.dumps(dict(case=case, outcome=results[case]['outcome'],
                              detail=results[case]['detail']), ensure_ascii=False), flush=True)

    reader = ROOT
    ports = {}
    reserved = []
    try:
        for name in ('backend', 'front', 'mcp'):
            s = socket.socket()
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            s.bind(('127.0.0.1', 0))
            ports[name] = s.getsockname()[1]
            reserved.append(s)
    finally:
        for s in reserved:
            s.close()
    env = dict(os.environ,
               AUTO_READER_DATA=(out / 'fixture' / 'data').as_posix(),
               AUTO_READER_ENGINE_ASSETS=(reader / 'src' / 'assets' / 'engine-assets').as_posix(),
               AUTO_READER_PUBLIC_BASE=f'http://127.0.0.1:{ports["backend"]}',
               AUTO_MAN_ROOT=str(reader.parent / 'auto-man'),
               AUTO_DOWN_ROOT=str(reader.parent / 'auto-down'),
               AUTO_LANG_ROOT=str(reader.parent / 'auto-lang'),
               AUTO_UI_ROOT=str(reader.parent / 'auto-ui'),
               AUTO_WEB_ROOT=str(reader.parent / 'auto-web'),
               AUTO_UI_TOOL_BIN=str(Path(args.ui_tool).resolve()),
               CARGO_TARGET_DIR=str(out / 'target'),
               TEMP=str(out / 'TMP').upper(), TMP=str(out / 'TMP').upper(),
               AUTOUI_MCP_PORT=str(ports['mcp']),
               AUTO_VM_TITLE='Reader 009 W-04 UI gate')
    env.pop('P530_NOMCP', None)
    env.pop('AUTOUI_MCP_DISABLE', None)
    global MCP_URL
    MCP_URL = f'http://127.0.0.1:{ports["mcp"]}/mcp'
    logf = (out / 'app.log').open('w', encoding='utf-8', errors='replace')
    began = time.monotonic()
    proc = subprocess.Popen(
        [args.auto_bin, 'run', '-r', 'vm', '--server', 'vm',
         '-B', str(ports['backend']), '-F', str(ports['front'])],
        cwd=reader, env=env, stdin=subprocess.PIPE, stdout=logf, stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        # ── cold-load-budget：spawn→首次加载完成。exists()会命中AURA源文本（静态
        # 模板），不作渲染证据；以snapshot为准：连续2次含“下一页”且无“正在加载”。
        # 真实行为=两阶段（books/catalog GET→缓存构建→渲染），可能超预算→如实FAIL。
        deadline = time.monotonic() + 180
        first_stable = None
        streak = 0
        while time.monotonic() < deadline:
            try:
                snap = snapshot_text()
                # 目录应用后分组chips才渲染：typed值在catalog覆盖窗口会被持久
                # 偏好重置，稳定信号必须包含chips（两阶段装载完成的真信号）。
                ok = (('下一页' in snap) and ('正在加载' not in snap)
                      and ('全部分组' in snap))
            except Exception:
                ok = False
            streak = streak + 1 if ok else 0
            if streak >= 2 and first_stable is None:
                first_stable = time.monotonic() - (0.8 * (streak - 1))
                break
            time.sleep(0.5)
        cold = (first_stable - began) if first_stable else None
        record('cold-load-budget', cold is not None and cold <= args.budget_cold,
               f'load_complete={cold and round(cold, 2)}s budget={args.budget_cold}s '
               f'(snapshot判定: 连续2次渲染含分页, 两阶段books/catalog+缓存构建)')
        if first_stable is None:
            raise RuntimeError('library grid never stably rendered (下一页 pagination absent)')
        # 窗口先于一切截图强制布局（run69/70教训：新工具窗口摆放不定，最小化
        # /未布局启动时运行时自身截图跳过，ShowWindow不够——MoveWindow显式
        # 尺寸强制WM_SIZE触发布局；TargetPid=0按标题匹配，此处ensure_window
        # 闭包尚未定义）
        try:
            uia(0, 'move', '60,60,1280,860')
        except Exception:
            pass
        time.sleep(1.0)

        def expected_titles(query='', status='all', fmt='all', group='', sort='title', asc=True):
            ids = workspace_fixture.expected(oracle_books, query=query, status=status,
                                             fmt=fmt, group=group, sort=sort, asc=asc)
            by_id = {b['book_id']: b for b in oracle_books}
            return ids, [by_id[i]['title'] for i in ids]

        def wait_library_stable(timeout=30.0):
            """press后等待装载稳定：下一页在场且“正在加载”消失（2次连续0.5s间隔）。"""
            deadline = time.monotonic() + timeout
            ok_streak = 0
            while time.monotonic() < deadline:
                try:
                    snap = snapshot_text()
                    if (('下一页' in snap) and ('正在加载' not in snap)
                            and ('全部分组' in snap)):
                        ok_streak += 1
                        if ok_streak >= 2:
                            return True
                    else:
                        ok_streak = 0
                except Exception:
                    ok_streak = 0
                time.sleep(0.5)
            return False

        def wait_page(target, timeout=15.0):
            """分页无装载闪帧：以页标签到位为转移完成判据（负载下防读旧页）。"""
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                f = page_facts(snapshot_text(), title_set)
                if f['page'] == target:
                    return f
                time.sleep(0.3)
            raise RuntimeError(f'page {target} not reached')


        # ── grid/list全库显示：逐页计数/页标签/题名multiset/首位采样
        for mode, btn in (('grid', '网格'), ('list', '列表')):
            press_visible(btn)
            wait_library_stable()
            cur = page_facts(snapshot_text(), title_set)['page']
            guard = 0
            while cur != 1 and guard < 25:
                press_visible('上一页')
                cur = wait_page(cur - 1)['page']
                guard += 1
            walk_errors = []
            page_no = 1
            ids, exp_titles = expected_titles()
            while True:
                snap = snapshot_text()
                facts = page_facts(snap, title_set)
                lo, hi = (page_no - 1) * 48, min(page_no * 48, 1000)
                want = exp_titles[lo:hi]
                got = facts['titles']
                if sorted(got) != sorted(want):
                    walk_errors.append(f'p{page_no}: multiset got={sorted(got)[:4]}… '
                                       f'want={sorted(want)[:4]}… n_got={len(got)} n_want={len(want)}')
                if facts['page'] != page_no or facts['pages'] != 21 or facts['per_page'] != 48:
                    walk_errors.append(f'p{page_no}: label={facts["page"]}/{facts["pages"]}'
                                       f'x{facts["per_page"]}')
                if facts['total'] != 1000 or facts['matched'] != 1000 or len(facts['titles']) != len(want):
                    walk_errors.append(f'p{page_no}: counts total={facts["total"]} '
                                       f'matched={facts["matched"]} cards={len(facts["titles"])}'
                                       f'/{len(want)}')
                if page_no == 1 and want and want[0] not in got[:6]:
                    walk_errors.append(f'p1: first title {want[0]!r} not in top6 {got[:6]}')
                if page_no >= 21:
                    break
                press_visible('下一页')
                page_no += 1
                wait_page(page_no)
            sha = shot(out, f'walk-{mode}-p21.png')
            record(f'{mode}-full-library', not walk_errors,
                   f'21页walk errors={walk_errors[:3]} shot={sha[:12]}…')

        cur = page_facts(snapshot_text(), title_set)['page']
        guard = 0
        while cur != 1 and guard < 22:
            press_visible('上一页')
            cur = wait_page(cur - 1)['page']
            guard += 1

        shot(out, 'warm-filter.png')

        # ── warm-query-budget：输入“中文”→观测匹配数
        snap = snapshot_text()
        m = re.search(r'input #vnode_(\d+) \{[^}]*placeholder: "搜索书籍', snap)
        if not m:
            raise RuntimeError('search input not found')
        want_n = len(expected_titles(query='中文')[0])
        wait_library_stable()
        t0 = time.monotonic()
        # clear_first必须False：clear+type为两次派发，clear段被prefs写
        # park（7-11s）后type被VM in-flight guard丢弃（T08 trace实证
        # "re-entry ignored (segment in flight)"）。输入框本就为空。
        type_res = mcp('autoui_type', {'element_id': 'vnode_' + m.group(1), 'text': '中文',
                                       'clear_first': False})
        (out / 'warm-query-type.json').write_text(type_res.get('text', ''), encoding='utf-8')
        ok_query = False
        qdetail = ''
        seen = -1
        while time.monotonic() - t0 < 10:
            time.sleep(0.25)
            mm = re.search(r'共 \d+ 本 · 匹配 (\d+) 本', snapshot_text())
            if mm:
                seen = int(mm.group(1))
                if seen == want_n:
                    dt = time.monotonic() - t0
                    ok_query = dt <= args.budget_warm
                    qdetail = f'matched={seen}/{want_n} elapsed={dt:.2f}s budget={args.budget_warm}s'
                    break
        record('warm-query-budget', ok_query, qdetail or f'no observed count (last={seen})')
        shot(out, 'warm-query.png')

        # ── warm-sort-budget：清查询→排序循环→观测首卡题名变化
        mcp('autoui_action', {'element_id': 'vnode_' + m.group(1), 'action': 'clear'})
        first_before = page_facts(snapshot_text(), title_set)['titles'][:1]
        t0 = time.monotonic()
        press('排序')
        ok_sort = False
        sdetail = ''
        while time.monotonic() - t0 < 10:
            time.sleep(0.25)
            now = page_facts(snapshot_text(), title_set)['titles'][:1]
            if now and now != first_before:
                dt = time.monotonic() - t0
                ok_sort = dt <= args.budget_warm
                sdetail = f'first={now} (was {first_before}) elapsed={dt:.2f}s'
                break
        record('warm-sort-budget', ok_sort, sdetail or 'no observed reorder')

        # ── warm-filter-budget：状态循环→观测匹配数变化
        t0 = time.monotonic()
        press_visible('状态')
        ok_filter = False
        fdetail = ''
        while time.monotonic() - t0 < 10:
            time.sleep(0.25)
            f2 = page_facts(snapshot_text(), title_set)
            if f2['matched'] not in (1000, -1) and f2['matched'] >= 0:
                dt = time.monotonic() - t0
                ok_filter = dt <= args.budget_warm
                fdetail = f'matched={f2["matched"]} elapsed={dt:.2f}s'
                break
        record('warm-filter-budget', ok_filter, fdetail or 'no observed filter change')

        # ══ W-05 UI腿（真实输入→产品动作→独立API读回；T-04）══
        ui_pid_cache = []

        UIA_WALK_PS = (
            'Add-Type -AssemblyName UIAutomationClient;'
            'Add-Type -AssemblyName UIAutomationTypes;'
            '$root=[System.Windows.Automation.AutomationElement]::RootElement;'
            '$ws=$root.FindAll([System.Windows.Automation.TreeScope]::Children,'
            '[System.Windows.Automation.Condition]::TrueCondition);'
            'foreach($w in $ws){ "{0}`t{1}" -f $w.Current.ProcessId,$w.Current.Name }')

        def ui_pid():
            """真实UI窗口PID：UIA根子窗枚举×reader标题（图书阅读器/Book Reader）。

            标题由pac.at title_zh决定（auto run覆盖外部AUTO_VM_TITLE——run26
            实证）；Get-Process MainWindowTitle启发式对UI进程不成立（run26/27
            树内无命中实证），故直接问UIA根子窗（uia_act.ps1同定位路径）。
            多命中时优先proc进程树内属主；结果缓存，冷重启后clear。
            """
            if ui_pid_cache:
                return ui_pid_cache[0]
            ids = {proc.pid}
            try:
                r = subprocess.run(
                    ['powershell', '-NoProfile', '-Command',
                     f'(Get-CimInstance Win32_Process -Filter '
                     f'"ParentProcessId={proc.pid}").ProcessId'],
                    capture_output=True, text=True, timeout=30)
                ids |= {int(x) for x in r.stdout.split() if x.strip().isdigit()}
            except Exception:
                pass
            deadline = time.monotonic() + 30
            last = ''
            while time.monotonic() < deadline:
                r = subprocess.run(
                    ['powershell', '-NoProfile', '-Command', UIA_WALK_PS],
                    capture_output=True, text=True, encoding='utf-8',
                    errors='replace', timeout=60)
                rows = [ln.split('\t', 1) for ln in (r.stdout or '').splitlines()
                        if '\t' in ln]
                hits = [(p, n) for p, n in rows
                        if p.strip().isdigit()
                        and n.strip() in ('图书阅读器', 'Book Reader')]
                last = '; '.join(f'{p}:{n[:20]}' for p, n in rows)[:300]
                in_tree = [h for h in hits if int(h[0]) in ids]
                pick = in_tree or hits
                if len(pick) == 1:
                    ui_pid_cache.append(int(pick[0][0]))
                    return ui_pid_cache[0]
                time.sleep(1.0)
            raise RuntimeError(
                f'ui window not resolved (tree={sorted(ids)}): windows=[{last}]')

        def urlopen_retry(req_or_url, timeout=60, attempts=3):
            """读请求重试（run37实证：后端catalog重序列化竞争下scope短窗503，
            读API重试安全）。"""
            last = None
            for i in range(attempts):
                try:
                    return urllib.request.urlopen(req_or_url, timeout=timeout)
                except urllib.error.HTTPError as e:
                    if e.code == 503 and i < attempts - 1:
                        last = e
                        time.sleep(3.0 * (i + 1))
                        continue
                    raise
            raise last

        def catalog_read():
            with urlopen_retry(
                    f'http://127.0.0.1:{ports["backend"]}/api/library/catalog',
                    timeout=60) as r:
                v = json.loads(r.read().decode('utf-8'))
            for _ in range(2):
                if isinstance(v, str):
                    v = json.loads(v)
            return v['catalog']

        def type_placeholder(placeholder, text):
            snap = snapshot_text()
            m = re.search(r'input #vnode_(\d+) \{[^}]*placeholder: "' + placeholder, snap)
            if not m:
                raise RuntimeError(f'input not found: {placeholder}')
            return mcp('autoui_type', {'element_id': 'vnode_' + m.group(1), 'text': text,
                                       'clear_first': False})

        def wait_detail(timeout=60.0):
            deadline = time.monotonic() + timeout
            last_snap = ''
            while time.monotonic() < deadline:
                try:
                    last_snap = snapshot_text()
                    if '继续阅读' in last_snap and ('新建分组' in last_snap or '添加标签' in last_snap):
                        return last_snap
                except Exception:
                    pass
                time.sleep(0.5)
            (out / 'fail-detail-snap.txt').write_text(last_snap, encoding='utf-8')
            try:
                st = mcp('autoui_state', {})
                mm = re.search(r'__current_route[^\n]*', st)
                (out / 'fail-detail-state.txt').write_text(mm.group(0) if mm else st[:400],
                                                           encoding='utf-8')
            except Exception:
                pass
            raise RuntimeError('detail page not loaded')

        def back_to_shelf():
            r = uia(ui_pid(), 'invoke', '← 书库')
            if 'INVOKE OK' not in r and 'TOGGLE OK' not in r:
                r += ' | fallback: ' + uia(ui_pid(), 'sendclick', '← 书库')
                if 'SENDCLICK OK' not in r:
                    r += ' | ' + uia(ui_pid(), 'click', '← 书库')
            (out / 'w05-shelf-invoke.txt').write_text(r, encoding='utf-8')
            wait_library_stable()

        # 通用respawn（原S01块内定义；PLAN-081 T-05上移供W-09/W-08/W-11窗口
        # 自愈复用——run6实录：宿主窗mid-run消失（UIA COUNT=0+截图零尺寸），
        # ensure_window restore 不恢复，一次击杀抹掉60叶）
        _respawn_logfs = []

        def _respawn(data_dir, logname):
            # run68教训：旧proc可能已自退出——q写入需守卫（OSError 22）
            try:
                if proc.poll() is None:
                    proc.stdin.write(b'q\n')
                    proc.stdin.flush()
                    proc.wait(timeout=20)
            except Exception:
                try:
                    subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'],
                                   capture_output=True)
                except Exception:
                    pass
            ui_pid_cache.clear()
            e2 = dict(env)
            if data_dir is not None:
                e2['AUTO_READER_DATA'] = data_dir.as_posix()
            lf = (out / logname).open('w', encoding='utf-8', errors='replace')
            _respawn_logfs.append(lf)  # 句柄保活（run67：过早GC→OSError 22）
            newp = subprocess.Popen(
                [args.auto_bin, 'run', '-r', 'vm', '--server', 'vm',
                 '-B', str(ports['backend']), '-F', str(ports['front'])],
                cwd=reader, env=e2, stdin=subprocess.PIPE, stdout=lf,
                stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW)
            return newp

        def window_healthy():
            """零尺寸窗探针：shot实测而非restore实测（run6：restore OK但
            布局窗仍零尺寸——'minimized or not yet laid out'）。"""
            try:
                ensure_window()
                shot(out, 'win-health-probe.png')
                return True
            except Exception:
                return False

        def recover_window(site, logname='app6.log'):
            """窗口死亡自愈：q退旧proc→同数据冷启（同ports/env重绑）→回家链。
            S01 respawn先例（run67/68）；site留证。"""
            nonlocal proc
            proc = _respawn(None, logname)
            time.sleep(1.0)
            ok = wait_library_stable(timeout=90)
            (out / f'win-recovered-{site}.txt').write_text(
                f'zero-size window at {site}; respawned shelf_stable={ok}',
                encoding='utf-8')

        # warm-filter遗留状态筛选：状态按钮循环回all（清除按钮仅零匹配时渲染）。
        for _ in range(4):
            if page_facts(snapshot_text(), title_set)['matched'] == 1000:
                break
            press_visible('状态')
            wait_library_stable()
        cur = page_facts(snapshot_text(), title_set)['page']
        guard = 0
        while cur != 1 and guard < 25:
            press_visible('上一页')
            cur = wait_page(cur - 1)['page']
            guard += 1

        def first_card():
            """首卡行vnode（row[for:book]+.CardClick）——排序无关
            （warm-sort曾循环持久排序，首卡不一定是title-asc第一位）。"""
            snap = snapshot_text()
            # row|col双匹配（run65定谳：1200×800响应式布局卡容器=col，
            # 大窗默认尺寸=row）
            m = re.search(r'(?:row|col) #vnode_(\d+) \[for: book', snap)
            if not m:
                raise RuntimeError('first card row not found in snapshot')
            return 'vnode_' + m.group(1)

        def open_detail():
            """真实产品路径：卡片→阅读页→←→详情页（reading_page.Back→/book/:id）。

            卡行=MCP press（round26多次实证CardClick路由提交✓；run28-30实证
            UIA题名Text无InvokePattern、物理click被非前台吞没、sendclick直投
            HWND客户区也无CardClick——OS三通道均不触发卡行，按既证通道走）。
            返回键=真实通道优先（UIA invoke Name="←"精确匹配，run21教训：
            包含匹配误按PrevChapter；无pattern时sendclick/click兜底），真实
            通道未达详情时再以MCP press显式对照复测——两通道结果均留证
            （route_id缺陷②A框架计划的通道无关性判据）。返回详情页快照。
            """
            # PLAN-081 T-05: fixture重启两阶段装载窗（分页chrome先渲染、卡
            # 网格未现）——first_card单发落空→W-05/W-12五叶静默跳过（run10
            # w05-blocked实录）。同run63/S06hop处方：有界重试45s
            _fc_dl = time.monotonic() + 45
            card_el = None
            while card_el is None:
                try:
                    card_el = first_card()
                except RuntimeError:
                    if time.monotonic() >= _fc_dl:
                        raise
                    time.sleep(1.0)
            mcp('autoui_action', {'element_id': card_el, 'action': 'press'})
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if '☰ Contents' in snapshot_text():
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError('reading page not reached (mcp card press)')
            r_back = uia(ui_pid(), 'invoke', '←')
            if 'INVOKE OK' not in r_back and 'TOGGLE OK' not in r_back:
                r_back += ' | fallback: ' + uia(ui_pid(), 'sendclick', '←')
                if 'SENDCLICK OK' not in r_back:
                    r_back += ' | ' + uia(ui_pid(), 'click', '←')
            real_back_delivered = ('INVOKE OK' in r_back or 'SENDCLICK OK' in r_back
                                   or 'CLICK OK' in r_back)
            (out / 'w05-back-invoke.txt').write_text(r_back, encoding='utf-8')
            try:
                return wait_detail(timeout=45)
            except RuntimeError:
                if real_back_delivered:
                    # 真实通道已投递仍未达→route_id缺陷通道无关（框架域证据）
                    raise
                bsnap2 = snapshot_text()
                bm2 = re.search(r'button #vnode_(\d+) "←" \{', bsnap2)
                if not bm2:
                    raise
                mcp_ctrl = mcp('autoui_action', {'element_id': 'vnode_' + bm2.group(1),
                                                 'action': 'press'})
                (out / 'w05-back-mcp-control.txt').write_text(
                    mcp_ctrl.get('text', str(mcp_ctrl)), encoding='utf-8')
                return wait_detail(timeout=45)

        # ══ W-06 UI腿（选择/批量：跨页全选/取消保留/移除恢复；T-05）══
        def press_exact(label, timeout=12):
            """精确label校验+按压：先验带引号exact节点label在场（防"选择"⊂
            "退出选择"/"全选当前结果"误配），再走find_control祖先链取可按压
            祖先（工具栏按钮为子文本标签——label在Text子件，button节点无label，
            run34实证button+label正则不成立）。"""
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                if re.search(r'"' + re.escape(label) + r'"', snapshot_text()):
                    return press(label)
                time.sleep(0.5)
            raise RuntimeError(f'exact button not visible: {label}')

        def sel_n_of(snap):
            m = re.search(r'已选 (\d+) 本', snap)
            return int(m.group(1)) if m else -1

        def op_line_of(snap):
            m = re.search(r'(成功 \d+ 本[^\n"]*|已取消，未提交操作|批量请求失败[^\n"]*)', snap)
            return m.group(1) if m else ''

        def wait_op_line(timeout=150):
            deadline = time.monotonic() + timeout
            line = ''
            while time.monotonic() < deadline:
                line = op_line_of(snapshot_text())
                if line and '正在处理' not in line:
                    return line
                time.sleep(0.5)
            return line

        def catalog_ids():
            return sorted(b['book_id'] for b in catalog_read()['books'])

        def book_blobs():
            """受管副本字节hash（DELETE契约：受管副本与原文件不动——api.at:105）。"""
            base = out / 'fixture' / 'data' / 'books'
            return {str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in base.rglob('*') if p.is_file()} if base.is_dir() else {}

        def book_metas():
            return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in (out / 'fixture' / 'data').glob('*.meta.json')}

        def ensure_select_mode_off():
            """select_mode残留兜底（run53教训：503级联后退出选择可能失败，
            工具栏只剩退出选择，后续选择按钮不可见）。"""
            for _ in range(2):
                if '退出选择' not in snapshot_text():
                    return
                try:
                    press_exact('退出选择', timeout=6)
                except Exception:
                    return
                time.sleep(0.5)

        def card_rows_n(n):
            snap = snapshot_text()
            rows = re.findall(r'(?:row|col) #vnode_(\d+) \[for: book', snap)
            if len(rows) < n:
                raise RuntimeError(f'card rows {len(rows)} < {n}')
            return ['vnode_' + r for r in rows[:n]]

        def book_json_of(bid):
            with urlopen_retry(
                    f'http://127.0.0.1:{ports["backend"]}/api/library/books/{bid}',
                    timeout=60) as r:
                return json.loads(r.read().decode('utf-8'))

        def restore_books(ids):
            for bid in ids:
                req = urllib.request.Request(
                    f'http://127.0.0.1:{ports["backend"]}/api/library/books/{bid}/restore',
                    data=b'', method='POST')
                for attempt in range(2):
                    try:
                        with urllib.request.urlopen(req, timeout=60):
                            break
                    except Exception:
                        if attempt == 1:
                            raise
                        time.sleep(2.0)

        def clear_query_input():
            snap = snapshot_text()
            mq = re.search(r'input #vnode_(\d+) \{[^}]*placeholder: "搜索书籍', snap)
            if mq:
                mcp('autoui_action', {'element_id': 'vnode_' + mq.group(1),
                                      'action': 'clear'})
                wait_library_stable()

        # ── select-filtered-all-pages：query=中文→matched稳定值N→全选当前
        # 结果→sel_n==N且跨页持续（filtered_ids=全匹配集契约libview.at:786）。
        # run35-38教训定谳：每个query/状态变更付10-27s catalog重写且串行
        # 排队+同handler in-flight guard丢按压——193/1000硬编码期望与复位
        # 循环整体属脆弱类，废除；oracle改为稳定值N相对断言（N>48仍保证
        # 跨页语义），残留状态过滤成为被观察filtered集的一部分，如实记录。
        by_title = {b['title']: b['book_id'] for b in oracle_books}
        type_placeholder('搜索书籍', '中文')
        # matched稳定判定：连续2次读数一致且>0（间隔3s，上限150s——队列深度
        # 随前序park数量浮动）
        n_stable = -1
        prev = -2
        deadline = time.monotonic() + 150
        while time.monotonic() < deadline:
            cur = page_facts(snapshot_text(), title_set)['matched']
            if cur > 0 and cur == prev:
                n_stable = cur
                break
            prev = cur
            time.sleep(3.0)
        wait_library_stable()
        press_exact('选择')
        press_exact('全选当前结果')
        deadline = time.monotonic() + 15
        n_p1 = -1
        while time.monotonic() < deadline:
            n_p1 = sel_n_of(snapshot_text())
            if n_p1 >= 0:
                break
            time.sleep(0.4)
        press_visible('下一页')
        wait_page(2)
        n_p2 = sel_n_of(snapshot_text())
        press_visible('上一页')
        wait_page(1)
        press_exact('清除选择')
        press_exact('退出选择')
        record('select-filtered-all-pages', n_stable > 48 and n_p1 == n_stable and n_p2 == n_stable,
               f'matched稳定N={n_stable} sel_n@p1={n_p1} sel_n@p2={n_p2} '
               f'(全选当前结果=filtered_ids跨页全集,N>48保证跨页语义)')
        clear_query_input()

        # ── batch-remove-restore：选3本→移除→目录997、删除事实=目录前后差集
        # （恰3）、副本/meta不变→restore×3→1000且sha256/size逐本一致
        # （可恢复语义=API restore，api.at:111。run39教训：fixture含同名书
        # （C-02设计），title→id映射歧义——删除事实以目录差集为准，身份以
        # catalog内sha256/size为准，不经题名映射。DELETE=重序列化22-24s/本
        # （995域）；503级联毒化后续叶子——本叶独立try，失败留证后继续）。
        line_rr = 'skipped'
        try:
            pre_blobs = book_blobs()
            pre_metas = book_metas()
            pre_catalog = {b['book_id']: (b.get('sha256'), b.get('size'))
                           for b in catalog_read()['books']}
            base_ids = sorted(pre_catalog)
            wait_library_stable()
            press_exact('选择')
            for el in card_rows_n(3):
                mcp('autoui_action', {'element_id': el, 'action': 'press'})
                time.sleep(0.3)
            n_sel3 = sel_n_of(snapshot_text())
            press_exact('移除（可恢复）')
            press_exact('确认操作')
            line_rr = wait_op_line()
            mid_ids = catalog_ids()
            removed_actual = sorted(set(base_ids) - set(mid_ids))
            removed_ok = (n_sel3 == 3 and '成功 3 本' in line_rr
                          and len(mid_ids) == len(base_ids) - 3
                          and len(removed_actual) == 3
                          and book_blobs() == pre_blobs and book_metas() == pre_metas)
            restore_books(removed_actual)
            post_catalog = None
            post_catalog = {b['book_id']: (b.get('sha256'), b.get('size'))
                            for b in catalog_read()['books']}
            ident_ok = (len(post_catalog) == len(base_ids)
                        and all(i in post_catalog for i in removed_actual)
                        and all(post_catalog[i] == pre_catalog[i]
                                for i in removed_actual))
            rr_ok = removed_ok and ident_ok
            rr_detail = (f'op_line={line_rr!r} sel={n_sel3} removed={len(removed_actual)} '
                         f'count {len(base_ids)}→{len(mid_ids)}→{len(post_catalog)} '
                         f'identity={ident_ok} copies_intact={book_blobs() == pre_blobs}')
        except Exception as rrexc:
            rr_ok = False
            rr_detail = repr(rrexc)[:200]
            # 503异常路径也还原已删书（run58教训：3本未还原污染后续叶断言）
            try:
                cur = catalog_ids()
                restore_books(sorted(set(base_ids) - set(cur)))
            except Exception:
                pass
            ensure_select_mode_off()
        record('batch-remove-restore', rr_ok, rr_detail)
        ensure_select_mode_off()

        # ── batch-cancel：A确认框取消（未提交，目录/副本不动）＋
        # B移除循环内停止后续移除（X+Y+Z=选择数、取消≥1、目录=1000-成功）。
        # run53教训：段内任何异常须落记录后继续（不毒化execution）。
        line_ca = 'skipped'
        ok_a = False
        ok_b = False
        detail_b = 'skipped'
        try:
            pre_ids = catalog_ids()
            press_exact('选择')
            for el in card_rows_n(3):
                mcp('autoui_action', {'element_id': el, 'action': 'press'})
                time.sleep(0.3)
            press_exact('移除（可恢复）')
            press_exact('取消操作')
            line_ca = wait_op_line()
            ok_a = ('已取消，未提交操作' in line_ca and catalog_ids() == pre_ids
                    and book_blobs() == pre_blobs and book_metas() == pre_metas)
            press_exact('清除选择')
            base_ids = catalog_ids()
            type_placeholder('搜索书籍', '中文')
            wait_library_stable()
            press_exact('全选当前结果')
            n_sel = sel_n_of(snapshot_text())
            press_exact('移除（可恢复）')
            press_exact('确认操作')
            press_exact('停止后续移除', timeout=6)
            line_cb = wait_op_line()
            mx = re.match(r'成功 (\d+) 本，失败 (\d+) 本，取消 (\d+) 本', line_cb)
            post2 = catalog_ids()
            gone = sorted(set(base_ids) - set(post2))
            if mx:
                good, failed, canc = (int(g) for g in mx.groups())
                ok_b = (n_sel > 0 and good + failed + canc == n_sel and canc >= 1
                        and failed == 0 and len(post2) == len(base_ids) - good)
                detail_b = (f'sel={n_sel} op_line={line_cb!r} removed={len(gone)} '
                            f'count={len(post2)}=={len(base_ids)}-{good}')
            else:
                detail_b = f'op_line-unparsed={line_cb!r}'
            restore_books(gone if mx else [])
            press_exact('退出选择')
            clear_query_input()
            # 收尾best-effort全量还原（cancel-B清理超时503的兜底，run35实证）：
            # 缺的id全部restore，保证W-05/后续以满库1000起步
            final_missing = sorted(set(pre_ids) - set(catalog_ids()))
            if final_missing:
                restore_books(final_missing)
            record('batch-cancel', ok_a and ok_b,
                   f'A(确认框取消)={ok_a} op_line={line_ca!r} | B(停止后续移除)={ok_b} {detail_b}')
        except Exception as bcexc:
            ensure_select_mode_off()
            try:
                restore_books(sorted(set(catalog_ids()) ^ set(pre_ids)))
            except Exception:
                pass
            record('batch-cancel', ok_a and ok_b,
                   f'A={ok_a} B={ok_b} exc={repr(bcexc)[:160]}')
        (out / 'w06-op-lines.txt').write_text(
            f'cancel-A={line_ca}\ncancel-B={detail_b}\nremove-restore={line_rr}\n',
            encoding='utf-8')

        # ══ W-02/W-03 picker腿（round48：真实OS picker自动化）══
        # round30先例=PickFiles/PickCover→OS IFileOpenDialog(#32770，
        # cancel BM_CLICK在案)；round48新增dialog-open模式=文件名Edit
        # WM_SETTEXT（引号多路径）+打开按钮BM_CLICK；oracle=独立catalog/
        # API读回+受管字节身份。取消具名态、逐书时延分账、重复/坏拒绝。
        def _picker_fixtures():
            pd = out / 'picker-fix'
            pd.mkdir(exist_ok=True)
            import zipfile as _zf
            f_new1 = pd / 'picker-new-jia.txt'
            f_new1.write_text('W-02 picker混合批新文件甲——真实picker通道内容。\n第二行确保非空。\n',
                              encoding='utf-8')
            f_new2 = pd / 'picker-new-yi.txt'
            f_new2.write_text('W-02 picker重复批新文件乙。\n', encoding='utf-8')
            f_alpha = pd / 'picker-alpha.epub'
            container = ('<?xml version="1.0"?><container version="1.0" '
                         'xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
                         '<rootfiles><rootfile full-path="OEBPS/content.opf" '
                         'media-type="application/oebps-package+xml"/></rootfiles></container>')
            opf = ('<?xml version="1.0" encoding="UTF-8"?><package '
                   'xmlns="http://www.idpf.org/2007/opf" version="3.0" '
                   'unique-identifier="id"><metadata '
                   'xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   '<dc:identifier id="id">urn:uuid:00000000-0048-4008-8008-004800000001'
                   '</dc:identifier><dc:title>Picker混合批甲</dc:title>'
                   '<dc:creator>picker-harness</dc:creator>'
                   '<meta property="dcterms:modified">2026-11-10T00:00:00Z</meta>'
                   '</metadata><manifest><item id="c1" href="c1.xhtml" '
                   'media-type="application/xhtml+xml"/></manifest>'
                   '<spine><itemref idref="c1"/></spine></package>')
            c1 = ('<?xml version="1.0" encoding="UTF-8"?><html '
                  'xmlns="http://www.w3.org/1999/xhtml"><head><title>c1</title></head>'
                  '<body><h1>Picker混合批甲</h1><p>picker通道正文。</p></body></html>')
            with _zf.ZipFile(f_alpha, 'w', _zf.ZIP_DEFLATED) as z:
                z.writestr('mimetype', 'application/epub+zip',
                           compress_type=_zf.ZIP_STORED)
                z.writestr('META-INF/container.xml', container)
                z.writestr('OEBPS/content.opf', opf)
                z.writestr('OEBPS/c1.xhtml', c1)
            f_bad = pd / 'picker-bad.epub'
            f_bad.write_bytes(b'this is not an epub container at all')
            f_png = pd / 'picker-cover.png'
            import struct as _s, zlib as _z
            _w = _h = 4
            def _chunk(t, dd):
                c = _s.pack('>I', len(dd)) + t + dd
                return c + _s.pack('>I', _z.crc32(t + dd) & 0xFFFFFFFF)
            _ihdr = _s.pack('>IIBBBBB', _w, _h, 8, 2, 0, 0, 0)
            _row = b'\x00' + b'\x10\x40\x80' * _w
            f_png.write_bytes(b'\x89PNG\r\n\x1a\n' + _chunk(b'IHDR', _ihdr)
                              + _chunk(b'IDAT', _z.compress(_row * _h))
                              + _chunk(b'IEND', b''))
            f_jpg = pd / 'picker-cover.jpg'
            f_jpg.write_bytes(base64.b64decode(
                '/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRof'
                'Hh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwh'
                'MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARC'
                'AABAAEDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAg'
                'EDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhc'
                'YGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJ'
                'ipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6'
                'erx8vP09fb3+Pn6/9oACAEBAAA/APn+v//Z'))
            f_webp = pd / 'picker-cover.webp'
            f_webp.write_bytes(base64.b64decode(
                'UklGRhoAAABXRUJQVlA4TA0AAAAvAAAAEAcQERGIiP4HAA=='))
            return (f_new1, f_new2, f_alpha, f_bad, f_png, f_jpg, f_webp)

        picker_pk = {}
        try:
            (f_new1, f_new2, f_alpha, f_bad, f_png, f_jpg, f_webp) = _picker_fixtures()
            picker_pk = dict(new1=f_new1, new2=f_new2, alpha=f_alpha, bad=f_bad,
                             png=f_png, jpg=f_jpg, webp=f_webp)

            def _popen(paths):
                # IFileDialog文件名框=DirectUI无HWND Edit（probe-13 DIAG）——
                # 文件输入=dialog-type真实键盘通道（SendInput Unicode+Enter）
                quoted = ' '.join(f'"{p}"' for p in paths)
                return uia(ui_pid(), 'dialog-type', quoted)

            def _book_by(field, val):
                return next((b for b in catalog_read()['books']
                             if (b.get(field) or '') == val), None)

            def _cover_sha(bid):
                try:
                    with urllib.request.urlopen(
                            f'http://127.0.0.1:{ports["backend"]}'
                            f'/api/library/cover/{bid}', timeout=20) as r:
                        import hashlib as _h
                        return _h.sha256(r.read()).hexdigest(), r.status
                except Exception as e:
                    return f'ERR:{e}', None

            # ── W-02.picker-mixed-batch + small-batch-budget ──
            pre_n = len(catalog_read()['books'])
            t0 = time.monotonic()
            # 前台化宿主窗（对话框生成对前台态敏感——run94 50% flake缓解）
            try:
                uia(ui_pid(), 'restore', '')
            except Exception:
                pass
            time.sleep(1.0)
            press_visible('导入书籍')
            r_open = _popen([str(f_new1), str(f_alpha), str(f_bad)])
            opened = ('TYPED+ENTER' in r_open) or ('OPEN CLICKED' in r_open)
            lat = {}
            # 快速失败（baseline-13教训：对话框不生成时300s轮询烧满门超时）
            deadline = time.monotonic() + (300 if opened else 10)
            while time.monotonic() < deadline and len(lat) < 2:
                b1 = _book_by('original_path', 'file:picker-new-jia.txt')
                if b1 and 'new1' not in lat:
                    lat['new1'] = round(time.monotonic() - t0, 1)
                ba = _book_by('title', 'Picker混合批甲')
                if ba and 'alpha' not in lat:
                    lat['alpha'] = round(time.monotonic() - t0, 1)
                time.sleep(0.7)
            dt_batch = round(time.monotonic() - t0, 1)
            cat_now = catalog_read()['books']
            b_new1 = _book_by('original_path', 'file:picker-new-jia.txt')
            b_alpha = _book_by('title', 'Picker混合批甲')
            bad_absent = not any('picker-bad' in (b.get('original_path') or '')
                                 for b in cat_now)
            managed_ok = False
            if b_alpha:
                mp = b_alpha.get('managed_path') or ''
                managed_ok = (mp and os.path.exists(mp)
                              and open(mp, 'rb').read() == f_alpha.read_bytes())
            mixed_ok = bool(opened and b_new1 and b_alpha and bad_absent and managed_ok)
            record('picker-mixed-batch', mixed_ok,
                   f'opened={opened} new1={bool(b_new1)} alpha={bool(b_alpha)} '
                   f'bad_absent={bad_absent} managed_ident={managed_ok} '
                   f'lat={lat} total={dt_batch}s dlg={r_open.strip()[:60]}')
            budget_ok = mixed_ok and dt_batch <= 240 and all(
                v <= 240 for v in lat.values())
            record('small-batch-budget', budget_ok,
                   f'逐书分账={lat} 批总={dt_batch}s 预算=240s(3文件真实picker批)')

            # ── W-02.picker-duplicate-bad ──
            alpha_bid = (b_alpha or {}).get('book_id', '')
            mid_n = len(catalog_read()['books'])
            try:
                uia(ui_pid(), 'restore', '')
            except Exception:
                pass
            time.sleep(1.0)
            press_visible('导入书籍')
            r_open2 = _popen([str(f_alpha), str(f_new2), str(f_bad)])
            opened2 = 'TYPED+ENTER' in r_open2
            deadline = time.monotonic() + (240 if opened2 else 10)
            got2 = False
            while time.monotonic() < deadline and not got2:
                got2 = _book_by('original_path', 'file:picker-new-yi.txt') is not None
                time.sleep(0.7)
            cat_d = catalog_read()['books']
            alpha_after = [b for b in cat_d if b.get('title') == 'Picker混合批甲']
            dup_ok = (opened and got2 and len(alpha_after) == 1
                      and alpha_after[0].get('book_id') == alpha_bid
                      and not any('picker-bad' in (b.get('original_path') or '')
                                  for b in cat_d))
            record('picker-duplicate-bad', dup_ok,
                   f'alpha唯一且id不变={len(alpha_after) == 1 and (alpha_after[0].get("book_id") == alpha_bid if alpha_after else False)} '
                   f'new2={got2} bad_absent={not any("picker-bad" in (b.get("original_path") or "") for b in cat_d)}')

            # ── W-02.picker-cancel ──
            pre_cn = len(catalog_read()['books'])
            press_visible('导入书籍')
            r_cancel = uia(ui_pid(), 'cancel-dialog')
            time.sleep(1.5)
            post_cn = len(catalog_read()['books'])
            snap_c = snapshot_text()
            cancel_ok = ('CANCEL CLICKED' in r_cancel and pre_cn == post_cn
                         and '已取消' in snap_c)
            record('picker-cancel', cancel_ok,
                   f'cancel={r_cancel.strip()[:30]} 本数不变={pre_cn == post_cn} '
                   f'具名取消态={"已取消" in snap_c}')

            # ── W-03.picker-png/jpeg/webp（封面替换三格式）──
            def _cover_pick(fmt, f_img):
                target = _book_by('title', 'Picker混合批甲')
                if not target:
                    return False, 'alpha book missing'
                bid = target['book_id']
                if '替换封面' not in snapshot_text():
                    return False, 'detail page not present'
                press_visible('替换封面')
                r_o = _popen([str(f_img)])
                if not (('TYPED+ENTER' in r_o) or ('OPEN CLICKED' in r_o)):
                    return False, f'dialog: {r_o.strip()[:30]}'
                t0c = time.monotonic()
                while time.monotonic() - t0c < 30:
                    c2 = _book_by('title', 'Picker混合批甲')
                    if c2 and (c2.get('cover') or ''):
                        break
                    time.sleep(0.7)
                sha, st = _cover_sha(bid)
                want = hashlib.sha256(f_img.read_bytes()).hexdigest()
                return (st == 200 and sha == want,
                        f'{fmt} cover_sha等={sha == want} st={st}')

            if '替换封面' not in snapshot_text():
                # 过滤定位alpha本书（封面腿目标=Picker混合批甲；first_card
                # 未必是目标——搜索框过滤到唯一卡再open_detail）
                snap_q = snapshot_text()
                mq = re.search(r'input #vnode_(\d+) \{[^}]*placeholder: "搜索书籍', snap_q)
                if not mq:
                    raise RuntimeError('search input not found (picker W-03)')
                mcp('autoui_type', {'element_id': 'vnode_' + mq.group(1),
                                    'text': 'Picker混合批甲', 'clear_first': False})
                wait_library_stable()
                det_ok = False
                for _try in range(2):
                    try:
                        open_detail()
                        det_ok = '替换封面' in snapshot_text()
                        if det_ok:
                            break
                    except Exception:
                        pass
                    time.sleep(1.0)
                if not det_ok:
                    raise RuntimeError('detail page not reached (picker W-03)')
            for fmt, f_img in (('png', f_png), ('jpeg', f_jpg), ('webp', f_webp)):
                ok_f, why_f = _cover_pick(fmt, f_img)
                record(f'picker-{fmt}', ok_f, why_f)
            # 回书架+清query（W-07前置状态）
            try:
                uia(ui_pid(), 'invoke', '← 书库')
                time.sleep(2.0)
                snap_q2 = snapshot_text()
                mq2 = re.search(r'input #vnode_(\d+) \{[^}]*placeholder: "搜索书籍', snap_q2)
                if mq2 and '共 1 本' in snap_q2:
                    mcp('autoui_type', {'element_id': 'vnode_' + mq2.group(1),
                                        'text': '', 'clear_first': True})
                    wait_library_stable()
            except Exception:
                pass
        except Exception as pkexc:
            for lf in ('picker-mixed-batch', 'small-batch-budget',
                       'picker-duplicate-bad', 'picker-cancel',
                       'picker-png', 'picker-jpeg', 'picker-webp'):
                if lf not in results:
                    record(lf, False, repr(pkexc)[:170])

        w07_blocker = ''
        try:
                # ══ W-07 UI腿（批注编辑/删除/回访与返回保持；TXT点段路径）══
            # 引擎canonical选区批注=EPUB-only（reading_page.at SelAnnotate
            # is_epub分支），fixture无EPUB=既有具名GAP——本节走点段真实UI路径
            # （TapParagraph记位置→＋注释/书签→添加注释→保存注释），oracle=独立
            # API读回（/api/library/annotations）。
            def anns_api(bid):
                with urlopen_retry(
                        f'http://127.0.0.1:{ports["backend"]}'
                        f'/api/library/annotations?book_id={bid}', timeout=60) as r:
                    v = json.loads(r.read().decode('utf-8'))
                for _ in range(2):
                    if isinstance(v, str):
                        v = json.loads(v)
                return v.get('annotations', [])

            def press_onclick(handler, timeout=30):
                """按onclick handler名定位节点按压（段落行等无稳定label节点）。

                run40教训：onclick行位于嵌套子块内，[^{}]*正则够不到——改为
                行扫描：命中handler行后向上回溯最近的节点头行取vnode。"""
                deadline = time.monotonic() + timeout
                while time.monotonic() < deadline:
                    lines = snapshot_text().splitlines()
                    for i, ln in enumerate(lines):
                        if f'onclick: .{handler}' in ln:
                            for j in range(i, -1, -1):
                                hm = re.match(r'\w+ #vnode_(\d+) \{', lines[j].strip())
                                if hm:
                                    return mcp('autoui_action',
                                               {'element_id': 'vnode_' + hm.group(1),
                                                'action': 'press'})
                            break
                    time.sleep(1.0)
                (out / f'fail-onclick-{handler}.txt').write_text('\n'.join(lines[-120:]),
                                                                encoding='utf-8')
                raise RuntimeError(f'handler node not visible: {handler}')

            def type_placeholder_vm(placeholder, text):
                snap = snapshot_text()
                tm = re.search(r'(?:textarea|input) #vnode_(\d+) \{[^{}]*?placeholder: "'
                               + placeholder, snap, re.S)
                if not tm:
                    raise RuntimeError(f'input not found: {placeholder}')
                return mcp('autoui_type', {'element_id': 'vnode_' + tm.group(1),
                                           'text': text, 'clear_first': False})

            def wait_anns(bid, pred, timeout=25):
                deadline = time.monotonic() + timeout
                anns = anns_api(bid)
                while time.monotonic() < deadline:
                    anns = anns_api(bid)
                    if pred(anns):
                        return anns
                    time.sleep(0.5)
                return anns

            card_el = first_card()
            mcp('autoui_action', {'element_id': card_el, 'action': 'press'})
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                if '☰ Contents' in snapshot_text():
                    break
                time.sleep(0.5)
            else:
                raise RuntimeError('reading page not reached (W-07)')
            # route_id从autoui_state直读（ground truth；run39教训：fixture含同名
            # 书，title→id映射歧义）
            st = mcp('autoui_state', {})
            sm = re.search(r'/book/([0-9a-f-]{36})', st.get('text', ''))
            if not sm:
                (out / 'w07-state-dump.txt').write_text(st.get('text', '')[:2000],
                                                        encoding='utf-8')
                raise RuntimeError('route_id not found in autoui_state (W-07)')
            w07_bid = sm.group(1)
            base_anns = anns_api(w07_bid)

            # ①点段记录位置→②＋注释/书签→③保存（real-selection-save，TXT点段路径）
            press_onclick('TapParagraph')
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and '已记录位置' not in snapshot_text():
                time.sleep(0.5)
            pos_ok = '已记录位置' in snapshot_text()
            press_exact('＋ 注释/书签')
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and '添加注释' not in snapshot_text():
                time.sleep(0.5)
            type_placeholder_vm('写点什么', 'w07批注甲')
            press_exact('保存注释')
            anns1 = wait_anns(w07_bid, lambda a: len(a) > len(base_anns))
            ann1 = next((a for a in anns1 if 'w07批注甲' in (a.get('comment') or '')), None)
            save_ok = pos_ok and ann1 is not None and (ann1.get('quote') or '') != ''
            record('real-selection-save', save_ok,
                   f'TXT点段路径(引擎canonical选区=EPUB-only,fixture无EPUB具名GAP) '
                   f'位置={pos_ok} ann={len(anns1)}/{len(base_anns) + 1} '
                   f'comment={"w07批注甲" if ann1 else "MISS"} quote_len={len((ann1 or {}).get("quote") or "")}')

            # ④编辑注释→API反映（edit-revisit）
            # PLAN-081: AnnSubmit 刷新链异步开面板——长等编辑按钮出现
            # （30s；刷新链 park/resume 落地后 show_anns=true 面板开），
            # 未现再翻转一次并短等（翻转过早会关掉正在打开的面板，
            # w07-run1/3 竞态实录）。
            _edit_dl = time.monotonic() + 30
            while time.monotonic() < _edit_dl and '"编辑"' not in snapshot_text():
                time.sleep(1.0)
            if '"编辑"' not in snapshot_text():
                press_exact('✎ 注释')
                _edit_dl2 = time.monotonic() + 10
                while time.monotonic() < _edit_dl2 and '"编辑"' not in snapshot_text():
                    time.sleep(1.0)
            press_exact('编辑')
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and '编辑注释' not in snapshot_text():
                time.sleep(0.5)
            type_placeholder_vm('写点什么', '【编辑】')
            press_exact('保存注释')
            anns2 = wait_anns(w07_bid,
                              lambda a: any('【编辑】' in (x.get('comment') or '') for x in a))
            edit_ok = any('【编辑】' in (x.get('comment') or '') for x in anns2)
            # ⑤回访（v1记录诚实路径：无v2锚，verify-ann不跳转不静默）
            press_exact('回访')
            time.sleep(2.5)
            snap_r = snapshot_text()
            revisit_honest = ('无 v2 锚' in snap_r or '需重定位' in snap_r
                              or '回访' in snap_r)
            record('edit-revisit', edit_ok,
                   f'comment含【编辑】={edit_ok} anns={len(anns2)} '
                   f'回访v1诚实注记在场={revisit_honest}')

            # ⑥保存后再选择（save-reselect：同段可再次进入保存流+第二条落库）
            # PLAN-081: 面板已开（＋注释按钮在场）则跳过翻转（同 ②）。
            if '"＋ 注释/书签"' not in snapshot_text():
                press_exact('✎ 注释')
                time.sleep(1.5)
            press_exact('＋ 注释/书签')
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and '添加注释' not in snapshot_text():
                time.sleep(0.5)
            type_placeholder_vm('写点什么', 'w07批注乙')
            press_exact('保存注释')
            anns3 = wait_anns(w07_bid, lambda a: len(a) >= len(base_anns) + 2)
            reselect_ok = len(anns3) >= len(base_anns) + 2 and any(
                'w07批注乙' in (x.get('comment') or '') for x in anns3)
            record('save-reselect', reselect_ok,
                   f'同段再保存 anns={len(anns3)} 乙命中={any("w07批注乙" in (x.get("comment") or "") for x in anns3)}')

            # ⑦删除注释→API消失（delete-revisit）
            # PLAN-081: 面板已开（删除按钮在场）则跳过翻转。
            if '"删除"' not in snapshot_text():
                press_exact('✎ 注释')
                time.sleep(1.5)
            press_exact('删除')
            anns4 = wait_anns(w07_bid, lambda a: len(a) == len(anns3) - 1)
            delete_ok = len(anns4) == len(anns3) - 1
            record('delete-revisit', delete_ok,
                   f'anns {len(anns3)}→{len(anns4)} 删除生效={delete_ok}')

            # ⑧返回书库状态保持（return-library-preserves-state）：侧栏Library→
            # shelf渲染→重进阅读页→批注持久且数量一致
            press_exact('✎ 注释')
            lm = re.search(r'\w+ #vnode_(\d+) "[^"]*Library[^"]*"', snapshot_text())
            if not lm:
                raise RuntimeError('Library link not found (reading page)')
            mcp('autoui_action', {'element_id': 'vnode_' + lm.group(1), 'action': 'press'})
            shelf_back = wait_library_stable(timeout=45)
            if shelf_back:
                mcp('autoui_action', {'element_id': first_card(), 'action': 'press'})
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and '☰ Contents' not in snapshot_text():
                    time.sleep(0.5)
                reopened = '☰ Contents' in snapshot_text()
            else:
                reopened = False
            anns5 = anns_api(w07_bid)
            return_ok = shelf_back and reopened and len(anns5) == len(anns4)
            record('return-library-preserves-state', return_ok,
                   f'shelf返回={shelf_back} 重进={reopened} anns持久={len(anns5)}=={len(anns4)}')
        except Exception as w07exc:
            w07_blocker = repr(w07exc)[:200]
            (out / 'w07-blocked.txt').write_text(w07_blocker, encoding='utf-8')
            # 无名缺失修复（baseline-04实证：中断时五叶静默缺席=清单空洞）——
            # 如实落FAIL，阻断点留证w07-blocked.txt
            for lf in ('real-selection-save', 'edit-revisit', 'save-reselect',
                       'delete-revisit', 'return-library-preserves-state'):
                if lf not in results:
                    record(lf, False, f'W-07流中断: {w07_blocker}')

        # ══ W-09 UI腿（阅读主题独立与重启持久）——像素直证oracle ══
        # 主题底色为精确hex字面量（reading_page.at theme_body_of：sepia=
        # #f4ecd8、dark=#1f2430、light=bg-background亮token）——PNG无损截图
        # 内按期望色精确计数（±6容差），无快照样式依赖（run44实证条件style
        # 数组不渲染）。host-family-mode-roundtrip/solarized-light两叶维持
        # 具名pending（宿主主题切换面未定位，008合同语义在案）。
        def ensure_window():
            """新工具：窗口最小化时MCP截图跳过（run51实证）——截图前还原。"""
            r = uia(ui_pid(), 'restore')
            if 'RESTORE OK' not in r:
                raise RuntimeError(f'window restore failed: {r[:120]}')
            time.sleep(0.5)

        def shot_resilient(name):
            """零尺寸截图restore+重试自愈（PLAN-081 T-05）。

            外部会话窗口扫掠（最小化竞争窗）致零尺寸单发击杀：run6（W-11
            walk起跳）/run9（W-04区）/run11（S06hop）三实录，静默窗run10
            零击杀。restore后布局需一帧——1.5s退避×4；真实缺陷照常抛出。"""
            last = ''
            for _ in range(4):
                try:
                    ensure_window()
                    return shot(out, name)
                except RuntimeError as e:
                    last = str(e)
                    if ('window size is zero' not in last
                            and 'window restore failed' not in last):
                        raise
                    time.sleep(1.5)
            raise RuntimeError(f'screenshot after 4 restore-retries: {last}')

        def theme_from_shot(name):
            shot_resilient(name)  # 截图落盘（run46-48教训：改路径时误删唯一shot调用）
            pth = Path(out) / name
            from PIL import Image
            im = Image.open(pth).convert('RGB')
            w, h = im.size
            px = im.load()
            counts = {}
            for yy in range(0, h, 2):
                for xx in range(0, w, 2):
                    c = px[xx, yy]
                    counts[c] = counts.get(c, 0) + 1
            def near(c, t):
                return all(abs(c[k] - t[k]) <= 6 for k in range(3))
            n_sepia = sum(n for c, n in counts.items() if near(c, (244, 236, 216)))
            n_dark = sum(n for c, n in counts.items() if near(c, (31, 36, 48)))
            n_bright = sum(n for c, n in counts.items()
                           if c[0] > 235 and c[1] > 235 and c[2] > 235)
            total = sum(counts.values())
            if n_dark > total * 0.005:
                return 'dark', (n_sepia, n_dark, n_bright, total)
            if n_sepia > total * 0.005:
                return 'sepia', (n_sepia, n_dark, n_bright, total)
            if n_bright > total * 0.5:
                return 'light', (n_sepia, n_dark, n_bright, total)
            return 'unknown', (n_sepia, n_dark, n_bright, total)

        def press_hybrid(label, timeout=10):
            """MCP press优先，UIA invoke/sendclick兜底（reading页循环节点
            onclick快照缺失/派发存疑——run40-44矩阵；顶层按钮MCP已证可用）。"""
            try:
                if re.search(r'"' + re.escape(label) + r'"', snapshot_text()):
                    press(label)
                    return 'mcp'
            except Exception:
                pass
            r = uia(ui_pid(), 'invoke', label)
            if 'INVOKE OK' in r or 'TOGGLE OK' in r:
                return 'uia-invoke'
            r2 = uia(ui_pid(), 'sendclick', label)
            if 'SENDCLICK OK' in r2:
                return 'uia-sendclick'
            (out / f'fail-hybrid-{label}.txt').write_text(
                f'mcp+invoke+sendclick均未达\n{r}\n{r2}', encoding='utf-8')
            raise RuntimeError(f'hybrid press failed: {label}')

        def open_style_drawer(timeout=20):
            """Aa→样式抽屉（阅读主题在场）；记录成功通道。"""
            deadline = time.monotonic() + timeout
            channel = ''
            while time.monotonic() < deadline:
                if '阅读主题' in snapshot_text():
                    return channel
                channel = press_hybrid('Aa', timeout=8)
                sub = time.monotonic() + 6
                while time.monotonic() < sub and '阅读主题' not in snapshot_text():
                    time.sleep(0.5)
            (out / 'fail-style-drawer.txt').write_text(
                f'channel={channel}\n' + '\n'.join(snapshot_text().splitlines()[-100:]),
                encoding='utf-8')
            raise RuntimeError('style drawer not opened (阅读主题 absent)')

        # PLAN-081 T-05: 窗口健康探针（run6实录：W-07后宿主窗消失→本节起
        # 全域零尺寸FAIL 60叶）——不健康则respawn自愈后再走本节
        if not window_healthy():
            recover_window('w09')

        try:
            if '☰ Contents' not in snapshot_text():
                mcp('autoui_action', {'element_id': first_card(), 'action': 'press'})
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and '☰ Contents' not in snapshot_text():
                    time.sleep(0.5)
                if '☰ Contents' not in snapshot_text():
                    raise RuntimeError('reading page not reached (W-09)')

            def go_shelf():
                # 真实通道优先（run49实证：Library link的MCP press不导航；
                # ←按钮UIA invoke已证路由提交——run31）
                r = uia(ui_pid(), 'invoke', '←')
                if 'INVOKE OK' not in r and 'TOGGLE OK' not in r:
                    lm = re.search(r'\w+ #vnode_(\d+) "[^"]*Library[^"]*"',
                                   snapshot_text())
                    if not lm:
                        raise RuntimeError('Library link not found (W-09)')
                    mcp('autoui_action', {'element_id': 'vnode_' + lm.group(1),
                                          'action': 'press'})
                if not wait_library_stable(timeout=45):
                    raise RuntimeError('shelf not reached (W-09)')

            def go_reading():
                mcp('autoui_action', {'element_id': first_card(), 'action': 'press'})
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and '☰ Contents' not in snapshot_text():
                    time.sleep(0.5)
                if '☰ Contents' not in snapshot_text():
                    raise RuntimeError('reading page not reached (W-09 reopen)')

            # ①亮基线（真实像素）
            th_light = theme_from_shot('w09-reading-light.png')
            # ②切暗（混合通道开抽屉+暗按钮）→像素验证
            open_style_drawer()
            press_hybrid('暗')
            press_exact('Aa')
            time.sleep(1.0)
            th_dark = theme_from_shot('w09-reading-dark.png')
            # ③切暗后shelf保持亮（reading-shell-theme-independent）
            go_shelf()
            th_shelf = theme_from_shot('w09-shelf-while-dark.png')
            indep_ok = (th_light[0] == 'light' and th_dark[0] == 'dark'
                        and th_shelf[0] == 'light')
            record('reading-shell-theme-independent', indep_ok,
                   f'像素三证 light={th_light[0]} dark={th_dark[0]} '
                   f'shelf={th_shelf[0]} 计数(sepia,dark,bright,total)={th_dark[1]}')
            # ④theme-restart：q→冷重启→重进书→暗持久
            proc.stdin.write(b'q\n')
            proc.stdin.flush()
            proc.wait(timeout=20)
            ui_pid_cache.clear()
            logf3 = (out / 'app3.log').open('w', encoding='utf-8', errors='replace')
            proc = subprocess.Popen(
                [args.auto_bin, 'run', '-r', 'vm', '--server', 'vm',
                 '-B', str(ports['backend']), '-F', str(ports['front'])],
                cwd=reader, env=env, stdin=subprocess.PIPE, stdout=logf3,
                stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW)
            ok_streak3 = 0
            deadline = time.monotonic() + 150
            while time.monotonic() < deadline:
                try:
                    s3 = snapshot_text()
                    ok_streak3 = (ok_streak3 + 1
                                  if (('下一页' in s3) and ('正在加载' not in s3)
                                      and ('全部分组' in s3)) else 0)
                except Exception:
                    ok_streak3 = 0
                if ok_streak3 >= 2:
                    break
                time.sleep(0.5)
            go_reading()
            time.sleep(1.0)
            th_restart = theme_from_shot('w09-reading-after-restart.png')
            record('theme-restart', th_restart[0] == 'dark',
                   f'重启后像素={th_restart[0]} 计数={th_restart[1]}')
        except Exception as w09exc:
            import traceback
            tb = traceback.format_exc()
            (out / 'w09-traceback.txt').write_text(tb, encoding='utf-8')
            w09_detail = repr(w09exc)[:200]
            if 'reading-shell-theme-independent' not in results:
                record('reading-shell-theme-independent', False, w09_detail)
            if 'theme-restart' not in results:
                record('theme-restart', False, w09_detail)

        # ══ W-08 UI腿（几何/系统无障碍/键盘焦点；1200×800与480×900）══
        # 008合同：控制可见/可达/可操作、原生窗口身份/系统树/实际输入各自
        # 证明。本节在阅读页驱动（顶栏控制跨尺寸恒在）。ime-composition维持
        # 具名pending（真实中文IME组合=环境域，008时即环境阻塞）。
        def move_window(w, h):
            r = uia(ui_pid(), 'move', f'0,0,{w},{h}')
            m = re.search(r'MOVE OK rect=\[(-?\d+),(-?\d+),(-?\d+),(-?\d+)\]', r)
            if not m:
                raise RuntimeError(f'move failed: {r[:120]}')
            l, t, rr, b = (int(g) for g in m.groups())
            return (rr - l, b - t)

        def tab_focus_walk(n=2):
            seq = []
            for _ in range(n):
                uia(ui_pid(), 'key', '9')  # VK_TAB
                time.sleep(0.4)
                f = uia(ui_pid(), 'focusinfo')
                seq.append(f)
            return seq

        # PLAN-081 T-05: 同型窗口健康探针（run6：W-08全域零尺寸FAIL）
        if not window_healthy():
            recover_window('w08')

        try:
            if '☰ Contents' not in snapshot_text():
                if '下一页' not in snapshot_text():
                    r = uia(ui_pid(), 'invoke', '←')
                    if 'INVOKE OK' not in r and 'TOGGLE OK' not in r:
                        lm = re.search(r'\w+ #vnode_(\d+) "[^"]*Library[^"]*"',
                                       snapshot_text())
                        if lm:
                            mcp('autoui_action', {'element_id': 'vnode_' + lm.group(1),
                                                  'action': 'press'})
                    if not wait_library_stable(timeout=60):
                        raise RuntimeError('shelf precondition failed (W-08)')
                mcp('autoui_action', {'element_id': first_card(), 'action': 'press'})
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and '☰ Contents' not in snapshot_text():
                    time.sleep(0.5)
                if '☰ Contents' not in snapshot_text():
                    raise RuntimeError('reading page not reached (W-08)')
            ensure_window()
            # ── system-accessibility：窗口身份+系统树+真实输入三证
            # （本会话UIA invoke/click/restore/key已实际驱动窗口；dump=系统树）
            # AX证据优先书架富树（reading页投影仅14元素——run59实证）：
            # ←→detail→←书库→shelf，双跳均UIA invoke已证；失败则就地dump并注记
            uia(ui_pid(), 'invoke', '←')
            time.sleep(2.0)
            if '下一页' not in snapshot_text():
                uia(ui_pid(), 'invoke', '← 书库')
                time.sleep(2.0)
            uia(ui_pid(), 'dump', outfile=out / 'w08-uia-tree.txt')
            tree_head = (out / 'w08-uia-tree.txt').read_text(encoding='utf-8',
                                                            errors='replace')
            wm = re.search(r'WINDOW: (.+) COUNT: (\d+)', tree_head)
            ax_ok = (wm is not None and int(wm.group(2)) >= 10)
            record('system-accessibility', ax_ok,
                   f'窗口身份+系统树: {wm.group(0)[:60] if wm else "no match"} '
                   f'(dump=w08-uia-tree.txt; 真实输入=本会话UIA invoke/click/restore/key实际驱动)')
            # ── 页态对齐（round40定谳：AX书架富树导航后页态=shelf，而
            # wide/narrow-geometry断言的是阅读页顶栏控制四件——先恢复
            # 阅读页再断言；恢复链与前置同款=首卡→'☰ Contents'）
            if '☰ Contents' not in snapshot_text():
                mcp('autoui_action', {'element_id': first_card(), 'action': 'press'})
                ax_deadline = time.monotonic() + 30
                while time.monotonic() < ax_deadline and '☰ Contents' not in snapshot_text():
                    time.sleep(0.5)
                if '☰ Contents' not in snapshot_text():
                    raise RuntimeError('reading page not restored after AX nav (W-08)')
            # ── wide-geometry: 1200×800 + 控制可见
            wsize = move_window(1200, 800)
            time.sleep(1.5)
            snap_w = snapshot_text()
            wide_ok = (abs(wsize[0] - 1200) <= 8 and abs(wsize[1] - 800) <= 8
                       and all(k in snap_w for k in ('←', '🔍 搜索', '✎ 注释', 'Aa')))
            shot(out, 'w08-wide-1200x800.png')
            record('wide-geometry', wide_ok,
                   f'rect={wsize} 控制四件在场={all(k in snap_w for k in ("←", "🔍 搜索", "✎ 注释", "Aa"))}')
            # ── wide-keyboard-focus：TAB真实键盘走焦点
            fseq_w = tab_focus_walk(2)
            kb_w = (len(fseq_w) == 2 and fseq_w[0] != fseq_w[1]
                    and all('FOCUSED ' in f for f in fseq_w))
            (out / 'w08-focus-wide.txt').write_text(chr(10).join(fseq_w),
                                                    encoding='utf-8')
            record('wide-keyboard-focus', kb_w,
                   f'TAB焦点步进: {"; ".join(f.split(" ", 1)[1][:40] for f in fseq_w)}')
            # ── narrow-geometry: 480×900 + 控制可达
            nsize = move_window(480, 900)
            time.sleep(1.5)
            snap_n = snapshot_text()
            narrow_ok = (abs(nsize[0] - 480) <= 8 and abs(nsize[1] - 900) <= 8
                         and all(k in snap_n for k in ('←', '🔍 搜索', '✎ 注释', 'Aa')))
            shot(out, 'w08-narrow-480x900.png')
            record('narrow-geometry', narrow_ok,
                   f'rect={nsize} 控制四件在场={all(k in snap_n for k in ("←", "🔍 搜索", "✎ 注释", "Aa"))}')
            fseq_n = tab_focus_walk(2)
            kb_n = (len(fseq_n) == 2 and fseq_n[0] != fseq_n[1]
                    and all('FOCUSED ' in f for f in fseq_n))
            (out / 'w08-focus-narrow.txt').write_text(chr(10).join(fseq_n),
                                                      encoding='utf-8')
            record('narrow-keyboard-focus', kb_n,
                   f'TAB焦点步进: {"; ".join(f.split(" ", 1)[1][:40] for f in fseq_n)}')
            move_window(1200, 800)  # 复原工作尺寸
        except Exception as w08exc:
            import traceback as _tb
            (out / 'w08-traceback.txt').write_text(_tb.format_exc(), encoding='utf-8')
            for lf in ('system-accessibility', 'wide-geometry', 'wide-keyboard-focus',
                       'narrow-geometry', 'narrow-keyboard-focus'):
                if lf not in results:
                    record(lf, False, repr(w08exc)[:200])

        # ══ W-11 视觉门（S01~S12 × wide/narrow × light/dark）══
        # 008合同口径：实际渲染截图+区域/控制/数据结构oracle（不只看截图像、
        # 无死按钮）。dim=宽1200×800/窄480×900（MoveWindow实测）；明暗=阅读
        # 主题（页框随宿主——S02~S08书架dark待宿主family+mode面=具名pending，
        # 同W-09）。本节可达：S02/S03/S04/S05（书架light两尺寸）+S06/S07
        # （详情light两尺寸）+S09/S10/S12（阅读light+dark两尺寸）。S08
        # （picker导入反馈）/S11（选区弹层=069投影域）具名pending。
        def w11_set_size(width):
            if width == 'wide':
                mv = move_window(1200, 800)
            else:
                mv = move_window(480, 900)
            time.sleep(1.2)
            return mv

        def w11_shot(scen, width, mode):
            return shot_resilient(f'w11-{scen}-{width}-{mode}.png')

        def w11_record(scen, width, mode, ok, detail):
            record(f'S{scen:02d}-{width}-{mode}', ok, detail)

        # PLAN-081 T-05: 同型窗口健康探针（run6：W-11 walk起跳即零尺寸→
        # 级联抹掉S02-S12全部叶）——try外自愈，防探针自身失败进级联
        if not window_healthy():
            recover_window('w11-pre')

        try:
            if '☰ Contents' not in snapshot_text():
                # 回家链（run62教训：前置W-08曾导航——任意页→shelf→开书）
                if '下一页' not in snapshot_text():
                    uia(ui_pid(), 'invoke', '←')
                    time.sleep(2.5)
                if '下一页' not in snapshot_text():
                    uia(ui_pid(), 'invoke', '← 书库')
                if not wait_library_stable(timeout=60):
                    raise RuntimeError('shelf not reached (W-11 pre)')
                time.sleep(1.0)
                mcp('autoui_action', {'element_id': first_card(), 'action': 'press'})
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and '☰ Contents' not in snapshot_text():
                    time.sleep(0.5)
                if '☰ Contents' not in snapshot_text():
                    raise RuntimeError('reading page not reached (W-11)')
            # ── 阅读页三场景 × 4态（dark=阅读主题暗，页框随宿主如实注记）
            for width in ('wide', 'narrow'):
                w11_set_size(width)
                # S09 目录侧栏：☰ Contents→章节树抽屉
                press_exact('☰ Contents')
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline and 'Chapter' not in snapshot_text():
                    time.sleep(0.4)
                s09_ok = ('Chapter' in snapshot_text() or '目录' in snapshot_text())
                w11_shot(9, width, 'light')
                press_exact('☰ Contents')  # 关抽屉
                # S10 书内搜索：🔍→面板+命中计数
                press_exact('🔍 搜索')
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline and '输入关键词' not in snapshot_text():
                    time.sleep(0.4)
                type_placeholder_vm('输入关键词（精确子串）', 'Fixture book')
                press_exact('搜索')
                time.sleep(2.0)
                s10_snap = snapshot_text()
                s10_ok = ('处' in s10_snap and '共 ' in s10_snap)
                if not s10_ok:
                    (out / f'w11-S10-{width}-drawer.txt').write_text(
                        s10_snap[-2500:], encoding='utf-8')
                w11_shot(10, width, 'light')
                press_exact('🔍 搜索')  # 关搜索抽屉
                # S12 外观：Aa→阅读主题面板；dark态像素oracle后切回
                press_exact('Aa')
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline and '阅读主题' not in snapshot_text():
                    time.sleep(0.4)
                s12_ok = '阅读主题' in snapshot_text()
                w11_shot(12, width, 'light')
                press_exact('暗')
                time.sleep(0.8)
                th_dark = theme_from_shot(f'w11-S12-{width}-dark.png')
                press_exact('亮')
                time.sleep(0.8)
                press_exact('Aa')
                w11_record(12, width, 'dark', th_dark[0] == 'dark',
                           f'像素={th_dark[0]} 计数={th_dark[1]}')
                w11_record(12, width, 'light', s12_ok, '阅读主题面板在场')
                w11_record(10, width, 'light', s10_ok,
                           '搜索面板+命中计数在场' if s10_ok else s10_snap[:80])
                w11_record(9, width, 'light', s09_ok, '目录抽屉在场')
            # ── 书架四场景（light两尺寸；dark=宿主域pending）
            w11_set_size('wide')
            # 两跳回家（run61教训：reading页无←书库——←→detail→←书库→shelf）
            uia(ui_pid(), 'invoke', '←')
            time.sleep(2.5)
            if '下一页' not in snapshot_text():
                uia(ui_pid(), 'invoke', '← 书库')
            if not wait_library_stable(timeout=60):
                raise RuntimeError('shelf not reached (W-11)')
            for width in ('wide', 'narrow'):
                w11_set_size(width)
                wait_library_stable(timeout=30)
                # S02 网格（默认视图）
                s02_snap = snapshot_text()
                s02_ok = all(k in s02_snap for k in ('⊞ 网格', '下一页', '全部分组')) and \
                    'row #vnode_' in s02_snap
                w11_shot(2, width, 'light')
                # S03 列表视图
                press_exact('☰ 列表')
                wait_library_stable(timeout=30)
                s03_snap = snapshot_text()
                s03_ok = 'row #vnode_' in s03_snap
                w11_shot(3, width, 'light')
                press_exact('⊞ 网格')
                wait_library_stable(timeout=30)
                # S04 搜索即时过滤
                type_placeholder('搜索书籍', '中文')
                deadline = time.monotonic() + 60
                s04_ok = False
                while time.monotonic() < deadline:
                    if page_facts(snapshot_text(), title_set)['matched'] not in (1000, -1):
                        s04_ok = True
                        break
                    time.sleep(1.0)
                w11_shot(4, width, 'light')
                # S05 批量选择：选择模式→批量操作条+计数
                press_exact('选择')
                press_exact('全选当前结果')
                deadline = time.monotonic() + 10
                n_sel = -1
                while time.monotonic() < deadline:
                    n_sel = sel_n_of(snapshot_text())
                    if n_sel >= 0:
                        break
                    time.sleep(0.4)
                s05_snap = snapshot_text()
                s05_ok = (n_sel > 0 and '清除选择' in s05_snap and '移除（可恢复）' in s05_snap)
                w11_shot(5, width, 'light')
                w11_record(5, width, 'light', s05_ok,
                           f'已选={n_sel} 批量条在场={s05_ok}')
                w11_record(4, width, 'light', s04_ok, '即时过滤命中变化')
                w11_record(3, width, 'light', s03_ok, '列表行渲染')
                w11_record(2, width, 'light', s02_ok, '网格卡行+分页+筛选chips在场')
                press_exact('清除选择')
                press_exact('退出选择')
                clear_query_input()
                # S06/S07 详情light两尺寸都走（1399注释意图；PLAN-081 T-05前只宽
                # ——S06/S07-narrow-light在无异常跑中永无记录=82叶结构洞）
                # 清query后reload间隙first_card单发可空（run63）——重试至45s
                deadline = time.monotonic() + 45
                card_pressed = False
                while time.monotonic() < deadline and not card_pressed:
                    try:
                        mcp('autoui_action', {'element_id': first_card(),
                                              'action': 'press'})
                        card_pressed = True
                    except RuntimeError:
                        time.sleep(1.0)
                if not card_pressed:
                    snap_fail = snapshot_text()
                    (out / 'w11-S06hop-fail-snap.txt').write_text(
                        snap_fail[-3000:], encoding='utf-8')
                    raise RuntimeError(
                        f'first card not pressed (W-11 S06 hop) '
                        f'markers: 下一页={"下一页" in snap_fail} '
                        f'网格={"⊞ 网格" in snap_fail} '
                        f'列表={"☰ 列表" in snap_fail} '
                        f'选择={"选择" in snap_fail} '
                        f'退出选择={"退出选择" in snap_fail} '
                        f'row[for:book={"row #vnode_" in snap_fail} '
                        f'len={len(snap_fail)}')
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline and '☰ Contents' not in snapshot_text():
                    time.sleep(0.5)
                uia(ui_pid(), 'invoke', '←')
                # PLAN-081: 详情页数据链异步渲染（run3 w11-6-wide-light 现场：
                # 顶栏在、正文空=loaded=false 窗口，app.log 6327 false→6506
                # true 翻转实证）——wait_detail 长等正文装载（45s+失败现场
                # dump）替代固定 2.5s 短睡。
                s06_snap = wait_detail(timeout=45)
                # run8定谳：详情页操作钮真实标签='编辑元数据'（S06截图正文满
                # 载、编辑元数据链接在场）——'编辑'精确匹配永不命中（reading页
                # 注释面板才有'编辑'），run3/8 两次级联的第二根因。
                s06_ok = ('继续阅读' in s06_snap and '编辑元数据' in s06_snap)
                w11_shot(6, width, 'light')
                press_exact('编辑元数据')
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline and not (
                        '保存' in snapshot_text() or '取消' in snapshot_text()
                        or '✕' in snapshot_text()):
                    time.sleep(0.4)
                s07_snap = snapshot_text()
                s07_ok = ('保存' in s07_snap or '取消' in s07_snap or '✕' in s07_snap)
                w11_shot(7, width, 'light')
                # 表单关闭双通道（✕优先，取消兜底）——不关form则back_to_shelf断链
                if '✕' in snapshot_text():
                    press_exact('✕')
                elif '取消' in snapshot_text():
                    try:
                        press_exact('取消')
                    except RuntimeError:
                        pass
                time.sleep(1.0)
                w11_record(6, width, 'light', s06_ok,
                           '详情字段+操作组在场' if s06_ok else s06_snap[:80])
                w11_record(7, width, 'light', s07_ok,
                           '编辑表单+取消在场' if s07_ok else s07_snap[:80])
                back_to_shelf()
        except Exception as w11exc:
            import traceback as _tb
            (out / 'w11-traceback.txt').write_text(_tb.format_exc(), encoding='utf-8')
            w11_detail = repr(w11exc)[:200]
            for scen in range(2, 13):  # S01由专属空库mini-session块record
                for width in ('wide', 'narrow'):
                    for mode in ('light', 'dark'):
                        lf = f'S{scen:02d}-{width}-{mode}'
                        if lf not in results:
                            record(lf, False, f'W-11流中断: {w11_detail}')

        # ══ S01 空库 mini-session（独立空数据冷启；dark=宿主域pending）══
        # 008 S01：全新启动→空库hero（导入按钮/搜索占位/hero提示）。
        # 会话切换：q→空数据目录冷启→S01两尺寸→q→fixture目录冷启还原（W-05用）。
        # （_respawn/_respawn_logfs 已上移至公共助手区——W-09/W-08/W-11自愈复用）
        try:
            empty_data = out / 'fixture' / 'empty-data'
            empty_data.mkdir(exist_ok=True)
            proc = _respawn(empty_data, 'app4.log')
            deadline = time.monotonic() + 120
            s01_base = ''
            while time.monotonic() < deadline:
                try:
                    s01_base = snapshot_text()
                    # 轮询hero文案本身（run68教训：'导入书籍'工具栏常在，装载
                    # 中即会提前破轮——hero未渲染时缺'从电脑中选择'）
                    if '从电脑中选择' in s01_base:
                        break
                except Exception:
                    pass
                time.sleep(0.5)
            for width in ('wide', 'narrow'):
                w11_set_size(width)
                time.sleep(1.0)
                ensure_window()
                s01_snap = snapshot_text()
                # 数据truth：/api/library/books空列表（确定性oracle）+
                # hero文案二择一（结构证据），快照转储留证
                with urllib.request.urlopen(
                        f'http://127.0.0.1:{ports["backend"]}/api/library/books',
                        timeout=30) as r:
                    bv = json.loads(r.read().decode('utf-8'))
                for _ in range(2):  # 包装串二次解包（与catalog_read同款，run72）
                    if isinstance(bv, str):
                        bv = json.loads(bv)
                books_n = len(bv.get('books', [])) if isinstance(bv, dict) else len(bv)
                hero = ('从电脑中选择' in s01_snap or '开启你的书库' in s01_snap)
                # 空库三truth（run73定谳：分页条cache_ready即渲染，'下一页'
                # 在0本时也在场（禁用态）——空库判据=分页真相'第 1 / 1 页'+
                # 无真实书卡（.CardClick仅真实书，Demo卡=.OpenDemo带示例标注）
                s01_ok = (books_n == 0 and '导入书籍' in s01_snap
                          and '第 1 / 1 页' in s01_snap
                          and 'CardClick' not in s01_snap)
                (out / f'w11-S01-{width}-snap.txt').write_text(
                    s01_snap[:1500] + '\n…\n' + s01_snap[-1500:], encoding='utf-8')
                w11_shot(1, width, 'light')
                w11_record(1, width, 'light', s01_ok,
                           f'API空库={books_n == 0} 导入按钮在场={"导入书籍" in s01_snap} '
                           f'空库分页1/1={"第 1 / 1 页" in s01_snap} '
                           f'无真实书卡={"CardClick" not in s01_snap} hero={hero} '
                           f'(dark=宿主域pending)')
        except Exception as s01exc:
            s01_detail = repr(s01exc)[:200]
            for width in ('wide', 'narrow'):
                lf = f'S01-{width}-light'
                if lf not in results:
                    record(lf, False, s01_detail)
        # 还原fixture会话（W-05依赖满库）
        try:
            if proc.poll() is None:
                proc.stdin.write(b'q\n')
                proc.stdin.flush()
                proc.wait(timeout=15)
        except Exception:
            pass
        ui_pid_cache.clear()
        proc = _respawn(None, 'app5.log')
        if not wait_library_stable(timeout=150):
            raise RuntimeError('fixture session not restored (post-S01)')

        # 具名pending叶登记（域依赖如实落record，不留无名缺失）
        _pend = {}
        for width in ('wide', 'narrow'):
            for mode in ('light', 'dark'):
                _pend[f'S08-{width}-{mode}'] = 'S08导入反馈=picker域（W-02/03同源）'
                _pend[f'S11-{width}-{mode}'] = 'S11选区弹层=069渲染投影域'
                _pend[f'S01-{width}-dark'] = 'S01 dark=宿主family+mode面（W-09同源）'
            for scen in (2, 3, 4, 5, 7):
                _pend[f'S{scen:02d}-{width}-dark'] = '书架dark=宿主family+mode面（W-09同源）'
            for scen in (6, 7):
                _pend[f'S{scen:02d}-{width}-dark'] = '详情dark=宿主面+069导航域'
            # PLAN-081 T-05: 阅读抽屉dark两叶=同宿主mode面（dark走查只S12像素
            # oracle；S09/S10-dark原依赖级联处理器填场=结构性洞）
            for scen in (9, 10):
                _pend[f'S{scen:02d}-{width}-dark'] = '阅读抽屉dark=宿主family+mode面（S12像素oracle同源）'
        for lf, why in _pend.items():
            if lf not in results:
                record(lf, False, f'具名pending: {why}')

        w05_blocker = ''
        w05_blocker = ''
        try:
            # shelf前置守卫（run51教训：前段会话停在阅读页时first_card必败）
            if '下一页' not in snapshot_text():
                r = uia(ui_pid(), 'invoke', '←')
                if 'INVOKE OK' not in r and 'TOGGLE OK' not in r:
                    lm = re.search(r'\w+ #vnode_(\d+) "[^"]*Library[^"]*"',
                                   snapshot_text())
                    if lm:
                        mcp('autoui_action', {'element_id': 'vnode_' + lm.group(1),
                                              'action': 'press'})
                if not wait_library_stable(timeout=45):
                    raise RuntimeError('shelf precondition failed (W-05)')
            open_detail()

            # ── group-create-rename（创建=真实UI输入；改名=API+UI重进反映）
            type_placeholder('新建分组', '研究组甲')
            press_visible('创建')
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline and '研究组甲' not in snapshot_text():
                time.sleep(0.5)
            cat = catalog_read()
            gid = next((g['group_id'] for g in cat['groups'] if g['name'] == '研究组甲'), '')
            rename_req = urllib.request.Request(
                f'http://127.0.0.1:{ports["backend"]}/api/library/catalog/groups',
                data=json.dumps({'op': 'rename', 'group_id': gid, 'name': '研究组乙'}).encode('utf-8'),
                headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(rename_req, timeout=30) as r:
                rv = json.loads(r.read().decode('utf-8'))
            for _ in range(2):
                if isinstance(rv, str):
                    rv = json.loads(rv)
            back_to_shelf()
            snap_detail = open_detail()
            cat2 = catalog_read()
            renamed_ok = (rv.get('ok') is True and gid != ''
                          and any(g['group_id'] == gid and g['name'] == '研究组乙'
                                  for g in cat2['groups'])
                          and '研究组乙' in snap_detail and '研究组甲' not in snap_detail)
            record('group-create-rename', renamed_ok,
                   f'gid={gid[:8]}… rename_ok={rv.get("ok")} ui_reflects={"研究组乙" in snap_detail}')

            # ── membership（UI切换归属→catalog读回book.group_ids）
            press_visible('切换归属')
            deadline = time.monotonic() + 15
            bid = ''
            while time.monotonic() < deadline and bid == '':
                cat3 = catalog_read()
                hit = next((b for b in cat3['books'] if gid in (b['group_ids'] or [])), None)
                if hit is not None:
                    bid = hit['book_id']
                time.sleep(0.5)
            snap_detail = snapshot_text()
            member_ok = bid != '' and ('所属：研究组乙' in snap_detail or '研究组乙' in snap_detail)
            record('membership', member_ok, f'bid={bid[:8]}… member_line={"所属" in snap_detail}')

            # ── tags-state（UI加标签+状态循环→catalog读回）
            type_placeholder('添加标签', '核心')
            press_visible('＋')
            # 状态循环至reading（run52教训：打开书即标reading→按钮label=当前
            # 态未读/在读/已读，按可见者循环，catalog读回为准）
            for _ in range(3):
                me_now = next((b for b in catalog_read()['books']
                               if b['book_id'] == bid), None)
                if me_now is not None and me_now['status'] == 'reading':
                    break
                prev_status = (me_now or {}).get('status')
                pressed = False
                for lb in ('未读', '在读', '已读'):
                    try:
                        if lb in snapshot_text():
                            press_visible(lb)
                            pressed = True
                            break
                    except RuntimeError:
                        continue
                if not pressed:
                    break
                # 轮询放宽（round40具名flaky：12s vs 负载下prefs写延迟）：
                # 状态跃迁窗12→30s，终读回窗15→30s
                dl2 = time.monotonic() + 30
                while time.monotonic() < dl2:
                    me2 = next((b for b in catalog_read()['books']
                                if b['book_id'] == bid), None)
                    if me2 is not None and me2.get('status') != prev_status:
                        break
                    time.sleep(0.5)
            deadline = time.monotonic() + 30
            tags_ok = False
            status_ok = False
            while time.monotonic() < deadline and not (tags_ok and status_ok):
                cat4 = catalog_read()
                me = next((b for b in cat4['books'] if b['book_id'] == bid), None)
                if me is not None:
                    tags_ok = '核心' in (me['tags'] or [])
                    status_ok = me['status'] == 'reading'
                time.sleep(0.5)
            shot(out, 'w05-tags-state.png')
            record('tags-state', tags_ok and status_ok,
                   f'bid={bid[:8]}… tag_核心={tags_ok} status=reading:{status_ok}')

            # ── restart-identities（q退出→同数据冷重启→身份/状态冷读回+UI反映）
            pre = dict(bid=bid, gid=gid)
            proc.stdin.write(b'q\n')
            proc.stdin.flush()
            code1 = proc.wait(timeout=20)
            (out / 'w05-session1-exit.txt').write_text(f'exit={code1}', encoding='utf-8')
            logf = (out / 'app2.log').open('w', encoding='utf-8', errors='replace')
            proc = subprocess.Popen(
                [args.auto_bin, 'run', '-r', 'vm', '--server', 'vm',
                 '-B', str(ports['backend']), '-F', str(ports['front'])],
                cwd=reader, env=env, stdin=subprocess.PIPE, stdout=logf, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW)
            ok_streak2 = 0
            deadline = time.monotonic() + 150
            while time.monotonic() < deadline:
                try:
                    s2 = snapshot_text()
                    ok_streak2 = (ok_streak2 + 1
                                  if (('下一页' in s2) and ('正在加载' not in s2)
                                      and ('全部分组' in s2)) else 0)
                except Exception:
                    ok_streak2 = 0
                if ok_streak2 >= 2:
                    break
                time.sleep(0.5)
            ui_pid_cache.clear()  # 冷重启=新进程新窗口
            snap_detail = open_detail()
            cat5 = catalog_read()
            gid2 = next((g['group_id'] for g in cat5['groups'] if g['name'] == '研究组乙'), '')
            me5 = next((b for b in cat5['books'] if b['book_id'] == bid), None)
            ident_ok = (gid2 == pre['gid'] and me5 is not None
                        and gid in (me5['group_ids'] or [])
                        and '核心' in (me5['tags'] or [])
                        and me5['status'] == 'reading'
                        and '研究组乙' in snap_detail and '核心' in snap_detail)
            record('restart-identities', ident_ok,
                   f'gid_stable={gid2 == pre["gid"]} member={gid in (me5["group_ids"] or []) if me5 else False} '
                   f'tag={"核心" in (me5["tags"] or []) if me5 else False} ui_reflects={"核心" in snap_detail}')

            # ── group-delete-keeps-books（UI删组→组亡书存）
            pre_del_n = len(catalog_read()['books'])
            press_visible('删组')
            deadline = time.monotonic() + 15
            del_ok = False
            while time.monotonic() < deadline and not del_ok:
                cat6 = catalog_read()
                gone = not any(g['group_id'] == gid for g in cat6['groups'])
                me6 = next((b for b in cat6['books'] if b['book_id'] == bid), None)
                survivor = (len(cat6['books']) == pre_del_n and me6 is not None
                            and gid not in (me6['group_ids'] or []))
                del_ok = gone and survivor
                time.sleep(0.5)
            shot(out, 'w05-after-delete.png')
            cat_end = catalog_read()
            me_end = next((b for b in cat_end['books'] if b['book_id'] == bid), None)
            (out / 'w05-group-delete-evidence.json').write_text(
                json.dumps(dict(bid=bid, gid=gid,
                                bid_present=me_end is not None,
                                bid_group_ids=(me_end or {}).get('group_ids'),
                                groups=[g['group_id'][:8] for g in cat_end['groups']],
                                books_n=len(cat_end['books'])),
                           ensure_ascii=False, indent=1), encoding='utf-8')
            survivor = (len(cat_end['books']) == pre_del_n and me_end is not None
                        and gid not in (me_end['group_ids'] or []))
            del_ok = gone and survivor
            record('group-delete-keeps-books', del_ok,
                   f'gid_gone={not any(g["group_id"] == gid for g in cat_end["groups"])} '
                   f'books={len(cat_end["books"])}=={pre_del_n} kept={del_ok} '
                   f'bid_present={me_end is not None} '
                   f'bid_gids={(me_end or {}).get("group_ids")}')
            back_to_shelf()
        except Exception as w05exc:
            w05_blocker = repr(w05exc)[:200]
            (out / 'w05-blocked.txt').write_text(w05_blocker, encoding='utf-8')
            # 阻断恢复（不抛，保W-06可续）：阻在阅读/详情页时←不可用（MCP派发
            # 臂丢路由，F4家族）→按侧栏Library link（任意节点类型——link非
            # button，run32实证button正则漏配；与CardClick同族push已证可路由）。
            try:
                for _ in range(3):
                    if '下一页' in snapshot_text():
                        break
                    bs = snapshot_text()
                    lm = re.search(r'\w+ #vnode_(\d+) "[^"]*Library[^"]*"', bs)
                    if lm:
                        mcp('autoui_action', {'element_id': 'vnode_' + lm.group(1),
                                              'action': 'press'})
                    time.sleep(1.5)
            except Exception:
                pass

    except Exception as exc:
        record('execution', False, repr(exc)[:280])
    finally:
        try:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.write(b'q\n')
                proc.stdin.flush()
            code = proc.wait(timeout=15)
        except Exception:
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            code = 'killed'
        logf.close()
        results['exit'] = dict(outcome='PASS' if code == 0 else 'FAIL', detail=f'q-exit={code}')

    passed = (all(v['outcome'] == 'PASS' for k, v in results.items()
                  if k != 'execution'))
    report = dict(auto_sha256=hashlib.sha256(Path(args.auto_bin).read_bytes()).hexdigest(),
                  tool_sha256=hashlib.sha256(Path(args.ui_tool).read_bytes()).hexdigest(),
                  results=results, passed=passed,
                  budgets=dict(cold=args.budget_cold, warm=args.budget_warm))
    (out / 'results.json').write_text(json.dumps(report, ensure_ascii=False, indent=2),
                                      encoding='utf-8')
    print(json.dumps(dict(passed=passed,
                          outcomes={k: v['outcome'] for k, v in results.items()})))
    sys.exit(0 if passed else 1)


if __name__ == '__main__':
    main()
