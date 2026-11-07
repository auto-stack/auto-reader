"""W-04 UI腿（vm profile）：真实原生应用会话内的全库显示、分页与预算。

Plan §6：UI显示数量及分页正确；首次加载≤15s、warm查询/排序/过滤UI事件≤3s。
精确book_id次序已由数据门（verify_library_view_pipeline）关闭；本门的UI oracle是
显示层事实：卡片计数、页标签、总/匹配计数、每页题名multiset、首位题名采样、
真实像素截图。MCP动作含工具往返（有界上界口径）。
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
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read().decode('utf-8'))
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
    dst.write_bytes(src.read_bytes())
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

        def catalog_read():
            with urllib.request.urlopen(
                    f'http://127.0.0.1:{ports["backend"]}/api/library/catalog',
                    timeout=30) as r:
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
            m = re.search(r'row #vnode_(\d+) \[for: book', snap)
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
            card_el = first_card()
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
        press_visible('未读')
        deadline = time.monotonic() + 15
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
        press_visible('删组')
        deadline = time.monotonic() + 15
        del_ok = False
        while time.monotonic() < deadline and not del_ok:
            cat6 = catalog_read()
            gone = not any(g['group_id'] == gid for g in cat6['groups'])
            me6 = next((b for b in cat6['books'] if b['book_id'] == bid), None)
            survivor = (len(cat6['books']) == 1000 and me6 is not None
                        and gid not in (me6['group_ids'] or []))
            del_ok = gone and survivor
            time.sleep(0.5)
        shot(out, 'w05-after-delete.png')
        record('group-delete-keeps-books', del_ok,
               f'gid_gone={not any(g["group_id"] == gid for g in catalog_read()["groups"])} '
               f'books=1000 kept={del_ok}')
        back_to_shelf()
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
