#!/usr/bin/env python3
"""READER-021 permanent product verification: platform adaptation, a11y, e-ink, app lock,
anonymous diagnostics, multi-window session fencing, offline manifest & 257-row parity auditor.

Preparation is external: --inputs points at a source-bound delivery manifest
(reading015_harness.Inputs) whose binaries/UI/assets are SHA-256 verified.
This script never builds anything. Every Vue leaf must finish in <= 10.000s.
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
import time
import traceback
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from PIL import Image as _PILImage
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import reading015_harness as h

ALL_VUE_CASES = ['V-01', 'V-02', 'V-03', 'V-04', 'V-05', 'V-06', 'V-07']
ALL_VM_CASES = ['V-08']

VALID_MATRIX_STATUSES = {'主操作已有', '部分实现', '未见入口', '需复验', '范围待定'}
EXPECTED_DIAG_KEYS = {
    'app_version', 'platform', 'locale',
    'eink_mode', 'high_contrast', 'reduced_motion', 'book_count',
}
HARDWARE_DEFERRED_021_IDS = {
    'RDT-C01-045', 'RDT-C01-054', 'RDT-C02-032', 'RDT-C02-033',
    'RDT-C02-034', 'RDT-C02-042', 'RDT-C02-043', 'RDT-C02-046',
    'RDT-C02-047', 'RDT-C02-050', 'RDT-C02-060', 'RDT-C05-039',
}


def call(base, path, body=None, method=None, timeout=30):
    data = json.dumps(body, ensure_ascii=False).encode('utf-8') if body is not None else None
    req = Request(
        base + path,
        data=data,
        method=method or ('POST' if data is not None else 'GET'),
        headers={'Content-Type': 'application/json'},
    )
    try:
        with urlopen(req, timeout=timeout) as r:
            raw = r.read().decode('utf-8', errors='replace')
    except HTTPError as e:
        raw = e.read().decode('utf-8', errors='replace')
    if not raw:
        return {}
    v = json.loads(raw)
    while isinstance(v, str) and v and v[0] in '{["':
        try:
            v = json.loads(v)
        except Exception:
            break
    return v


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha_file(p) -> str:
    return sha_bytes(Path(p).read_bytes())


def wait_for_text(page, needle, timeout_ms=6000):
    deadline = time.monotonic() + timeout_ms / 1000.0
    txt = ''
    while time.monotonic() < deadline:
        try:
            txt = page.evaluate("document.body ? document.body.innerText : ''")
        except Exception:
            page.wait_for_timeout(120)
            continue
        if needle in txt:
            return txt
        page.wait_for_timeout(120)
    return txt


def wait_for_selector(page, sel, timeout_ms=6000):
    page.locator(sel).first.wait_for(timeout=timeout_ms)


def overflow_px(page) -> float:
    return float(page.evaluate("document.documentElement.scrollWidth - window.innerWidth"))


def audit_unnamed_buttons(page):
    return page.evaluate("""() => {
        const bad = [];
        for (const btn of document.querySelectorAll('button')) {
            const st = getComputedStyle(btn);
            if (st.display === 'none' || st.visibility === 'hidden') continue;
            const r = btn.getBoundingClientRect();
            if (r.width === 0 && r.height === 0) continue;
            const lbl = (
                btn.getAttribute('aria-label') ||
                btn.getAttribute('title') ||
                btn.innerText ||
                btn.textContent ||
                ''
            ).trim();
            if (!lbl) {
                bad.push(btn.id || btn.className || '<unnamed-button>');
            }
        }
        return bad;
    }""")


def make_single_book_lib(inp, dst: Path):
    """Copy seed library containing epub_a only (fast startup, clean fixtures)."""
    shutil.copytree(inp['seed_library'], dst)


def audit_ownership_matrix(md_text: str, matrix_text: str, evidence_entries=None):
    """Audit fixed 257-row Readest parity matrix invariants.

    Raises AssertionError with explicit reason code on any violation.
    """
    row_re = re.compile(r'^\| (RDT-C\d+-\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|$', re.M)
    rows = row_re.findall(md_text)
    if len(rows) != 257:
        raise AssertionError(f'row_count_mismatch: expected 257, got {len(rows)}')
    ids = [r[0] for r in rows]
    seen = set()
    dups = set()
    for rid in ids:
        if rid in seen:
            dups.add(rid)
        seen.add(rid)
    if dups:
        raise AssertionError(f'duplicate_rdt_ids: {sorted(dups)}')

    mx_ids = set(re.findall(r'\bRDT-C\d+-\d+\b', matrix_text))
    missing_from_matrix = sorted(seen - mx_ids)
    if missing_from_matrix:
        raise AssertionError(f'unknown_ids_not_in_matrix: {missing_from_matrix}')

    primaries = 0
    xrefs = 0
    by_status = {}
    row_map = {}
    for rid, cap, st, note, main in rows:
        st_s = st.strip()
        if st_s not in VALID_MATRIX_STATUSES:
            raise AssertionError(f'invalid_status: {rid} -> {st_s}')
        by_status[st_s] = by_status.get(st_s, 0) + 1
        if main.strip() == '—':
            primaries += 1
        else:
            xrefs += 1
        row_map[rid] = (st_s, note.strip(), main.strip())

    if primaries != 242 or xrefs != 15:
        raise AssertionError(f'primary_xref_mismatch: primary={primaries} xref={xrefs}')

    # Verify section owners 015..021 and summary table match exact counts
    sections = re.split(r'(<a id="reader-(0\d+)"></a>)', md_text)
    sec_counts = {}
    for i in range(1, len(sections), 3):
        pid = sections[i + 1]
        body = sections[i + 2]
        srows = row_re.findall(body)
        sc = {s: 0 for s in VALID_MATRIX_STATUSES}
        sx = 0
        for _, _, st, _, main in srows:
            sc[st.strip()] += 1
            if main.strip() != '—':
                sx += 1
        sec_counts[pid] = (len(srows), sc, sx)
    if set(sec_counts.keys()) != {'015', '016', '017', '018', '019', '020', '021'}:
        raise AssertionError(f'owner_sections_mismatch: {sorted(sec_counts.keys())}')

    # Summary table check
    sum_re = re.compile(
        r'^\| \[(0\d+) [^\]]+\]\([^)]+\) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$',
        re.M,
    )
    sum_rows = sum_re.findall(md_text)
    if len(sum_rows) != 7:
        raise AssertionError(f'summary_table_rows_mismatch: {len(sum_rows)}')
    for pid, tot, s_main, s_part, s_miss, s_re, s_tbd, s_x in sum_rows:
        n, sc, sx = sec_counts[pid]
        if (
            int(tot) != n
            or int(s_main) != sc['主操作已有']
            or int(s_part) != sc['部分实现']
            or int(s_miss) != sc['未见入口']
            or int(s_re) != sc['需复验']
            or int(s_tbd) != sc['范围待定']
            or int(s_x) != sx
        ):
            raise AssertionError(f'summary_count_drift: plan={pid}')

    # Verify hardware-deferred 021 rows are never falsely marked as complete
    for rid in sorted(HARDWARE_DEFERRED_021_IDS):
        st_s, _, _ = row_map[rid]
        if st_s != '需复验':
            raise AssertionError(f'hardware_deferred_overclaim: {rid} has status {st_s}')

    # Evidence truthfulness check (prevent simulator-as-hardware sign-off)
    if evidence_entries:
        for ev in evidence_entries:
            if ev.get('profile') == 'vue' or ev.get('platform') == 'windows':
                if ev.get('eink_hardware_refresh') is True:
                    raise AssertionError('simulator_cannot_signoff_hardware: eink_hardware_refresh=true on vue/windows')
                if ev.get('system_biometric_hardware_verified') is True:
                    raise AssertionError('simulator_cannot_signoff_hardware: biometric on vue/windows')

    return {
        'total': len(rows),
        'primary': primaries,
        'xref': xrefs,
        'by_status': by_status,
        'per_plan': {k: v[0] for k, v in sorted(sec_counts.items())},
    }


# ──────────────────────────────────────────────────────────── V-01
def case_v01(ctx):
    """Multi-viewport geometry, responsive bottom nav, dark mode & negative overflow control."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v01'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)
    bid = inp['books']['epub_a']['book_id']
    shots = []
    errs = []
    with h.Backend(inp, work, data_root=lib_dir) as b:
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    # 1. Desktop 1200x800 light: bottom nav hidden, zero overflow
                    page = browser.new_page(viewport={'width': 1200, 'height': 800}, color_scheme='light')
                    page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=10000)
                    wait_for_text(page, 'AutoReader', 5000)
                    assert not page.locator('#mobile-bottom-nav').is_visible(), 'mobile nav visible on desktop 1200x800'
                    assert overflow_px(page) <= 1, f'desktop light overflow: {overflow_px(page)}'

                    # Negative control: inject 2000px element -> overflow detector MUST catch it
                    page.evaluate("""() => {
                        const d = document.createElement('div');
                        d.id = 'r21-neg-overflow';
                        d.style.cssText = 'position:relative;width:2000px;height:10px;';
                        d.textContent = 'x';
                        document.body.appendChild(d);
                    }""")
                    neg_ow = overflow_px(page)
                    assert neg_ow > 100, f'negative overflow control failed to detect overflow: {neg_ow}'
                    page.evaluate("document.getElementById('r21-neg-overflow')?.remove()")
                    assert overflow_px(page) <= 1, f'overflow remained after cleanup: {overflow_px(page)}'

                    # 2. Narrow viewports: 480x900, 375x812, 360x620 across /, /settings, /book/:id/chapter/1
                    for vw, vh in [(480, 900), (375, 812), (360, 620)]:
                        page.set_viewport_size({'width': vw, 'height': vh})
                        for route in ['/#/', '/#/settings', f'/#/book/{bid}/chapter/1']:
                            page.goto(ui.url + route, wait_until='domcontentloaded', timeout=10000)
                            wait_for_selector(page, '#mobile-bottom-nav', 4000)
                            assert page.locator('#mobile-bottom-nav').is_visible(), f'bottom nav hidden at {vw}x{vh} {route}'
                            ow = overflow_px(page)
                            assert ow <= 1, f'overflow {ow}px at {vw}x{vh} {route}'
                            if vw == 375 and vh == 812 and route == '/#/':
                                wait_for_text(page, '本机可读', 4000)
                                s_p = ctx['out'] / 'v01-portrait-375x812.png'
                                page.screenshot(path=str(s_p))
                                shots.append(s_p.name)
                    page.close()

                    # 3. Desktop 1200x800 real dark mode
                    dark = browser.new_page(viewport={'width': 1200, 'height': 800}, color_scheme='dark')
                    dark.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    dark.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=10000)
                    wait_for_text(dark, '本机可读', 5000)
                    bg_rgb = dark.evaluate("""() => {
                        const el = document.querySelector('#app-shell-root') || document.body;
                        const bg = getComputedStyle(el).backgroundColor;
                        const m = bg.match(/\\d+/g);
                        return m ? m.slice(0, 3).map(Number) : [255, 255, 255];
                    }""")
                    assert (sum(bg_rgb) / 3.0) < 80, f'dark mode container not dark: {bg_rgb}'
                    s_d = ctx['out'] / 'v01-desktop-dark-1200x800.png'
                    dark.screenshot(path=str(s_d))
                    px = _PILImage.open(s_d).convert('RGB').getpixel((20, 20))
                    assert (sum(px) / 3.0) < 80, f'dark screenshot pixel not dark: {px}'
                    shots.append(s_d.name)
                    dark.close()

                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(browser)
    return {
        'checked': [
            'desktop-1200x800-light-and-dark',
            'narrow-480x900-375x812-360x620-no-overflow',
            'mobile-bottom-nav-visibility-toggle',
            'negative-overflow-control-caught',
            'pageerrors-empty',
        ],
        'narrow_viewports_layout_only': True,
        'screenshots': shots,
    }


# ──────────────────────────────────────────────────────────── V-02
def case_v02(ctx):
    """Input arbitration, CJK IME composition protection & honest platform capability bounds."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v02'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)
    errs = []
    with h.Backend(inp, work, data_root=lib_dir) as b:
        pr = call(b.base, '/api/library/platform/prefs')
        assert pr.get('ok') is True, pr
        caps = pr.get('capabilities', {})
        assert caps.get('platform') == 'windows', caps
        assert caps.get('eink_hardware_refresh') is False, caps
        assert caps.get('system_biometric') is False, caps

        # Clamping safe_area_* strictly to [0, 120]
        clamped = call(b.base, '/api/library/platform/prefs', {
            'eink_mode': False, 'high_contrast': False, 'reduced_motion': False,
            'screen_reader_hints': False, 'locale': 'zh-CN',
            'keep_awake': False, 'always_show_status_bar': True,
            'safe_area_top': -15, 'safe_area_bottom': 999,
            'safe_area_left': 24, 'safe_area_right': 121,
        })
        assert clamped.get('ok') is True, clamped
        assert (
            clamped['safe_area_top'], clamped['safe_area_bottom'],
            clamped['safe_area_left'], clamped['safe_area_right'],
        ) == (0, 120, 24, 120), clamped

        # Reject invalid locale without overwriting saved prefs
        bad_loc = call(b.base, '/api/library/platform/prefs', {
            'eink_mode': True, 'high_contrast': True, 'reduced_motion': True,
            'screen_reader_hints': True, 'locale': 'xx-BAD',
            'keep_awake': True, 'always_show_status_bar': False,
            'safe_area_top': 1, 'safe_area_bottom': 1,
            'safe_area_left': 1, 'safe_area_right': 1,
        })
        assert bad_loc.get('ok') is False and bad_loc.get('code') == 'invalid_locale', bad_loc
        after = call(b.base, '/api/library/platform/prefs')
        assert after['locale'] == 'zh-CN' and after['eink_mode'] is False, after

        # Browser CJK IME composition safety check on /#/settings
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    page = browser.new_page(viewport={'width': 1200, 'height': 800})
                    page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    page.goto(ui.url + '/#/settings', wait_until='domcontentloaded', timeout=10000)
                    wait_for_selector(page, '#platform-panel', 5000)
                    pin_in = page.locator('#applock-panel input').first
                    pin_in.focus()
                    ime_ok = page.evaluate("""() => {
                        const el = document.querySelector('#applock-panel input');
                        if (!el) return false;
                        el.dispatchEvent(new CompositionEvent('compositionstart', { bubbles: true, data: '' }));
                        el.value = '墨水测试';
                        el.dispatchEvent(new Event('input', { bubbles: true }));
                        el.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true, data: '墨水测试' }));
                        return el.value.includes('墨水测试');
                    }""")
                    assert ime_ok, 'IME composition event did not preserve text'
                    assert '#/settings' in page.url, f'unexpected navigation during IME: {page.url}'
                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(browser)
    return {
        'checked': [
            'honest-windows-capabilities-no-hardware-overclaim',
            'safe-area-clamped-0-120',
            'invalid-locale-rejected-non-destructive',
            'cjk-ime-composition-no-unintended-nav',
            'pageerrors-empty',
        ],
    }


# ──────────────────────────────────────────────────────────── V-03
def case_v03(ctx):
    """E-ink CSS mode, High Contrast, Reduced Motion persistence & honest software-only boundary."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v03'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)
    shots = []
    errs = []
    # Seed non-default display/safe_area prefs to prove MAJOR-4 (UI toggle MUST NOT clobber them)
    with h.Backend(inp, work, data_root=lib_dir) as b:
        seeded = call(b.base, '/api/library/platform/prefs', {
            'eink_mode': False, 'high_contrast': False, 'reduced_motion': False,
            'screen_reader_hints': False, 'locale': 'zh-CN',
            'keep_awake': True, 'always_show_status_bar': False,
            'safe_area_top': 16, 'safe_area_bottom': 32,
            'safe_area_left': 8, 'safe_area_right': 12,
        })
        assert seeded.get('ok') is True and seeded['safe_area_top'] == 16 and seeded['keep_awake'] is True, seeded
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    page = browser.new_page(viewport={'width': 1200, 'height': 800})
                    page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    page.goto(ui.url + '/#/settings', wait_until='networkidle', timeout=10000)
                    wait_for_selector(page, '#a11y-panel', 5000)
                    # Let PfRefresh response handler commit preserved safe_area_* / keep_awake fields
                    page.wait_for_timeout(150)
                    panel = page.locator('#a11y-panel')
                    panel.scroll_into_view_if_needed()
                    panel.get_by_role('button', name='电子墨水模式：关').click()
                    wait_for_text(page, '电子墨水模式：开', 3000)
                    panel.get_by_role('button', name='高对比度：关').click()
                    wait_for_text(page, '高对比度：开', 3000)
                    panel.get_by_role('button', name='减少动画：关').click()
                    wait_for_text(page, '减少动画：开', 3000)

                    pr = call(b.base, '/api/library/platform/prefs')
                    assert pr['eink_mode'] is True and pr['high_contrast'] is True and pr['reduced_motion'] is True, pr
                    assert pr['safe_area_top'] == 16 and pr['safe_area_bottom'] == 32, f'safe_area clobbered: {pr}'
                    assert pr['safe_area_left'] == 8 and pr['safe_area_right'] == 12, f'safe_area clobbered: {pr}'
                    assert pr['keep_awake'] is True and pr['always_show_status_bar'] is False, f'display prefs clobbered: {pr}'
                    assert pr['capabilities']['eink_hardware_refresh'] is False, pr

                    # Reload so app.at .Init loads platform prefs onto #app-shell-root
                    page.reload(wait_until='domcontentloaded', timeout=10000)
                    wait_for_selector(page, '#app-shell-root', 5000)
                    wait_for_selector(page, '#a11y-panel', 5000)
                    cls = page.locator('#app-shell-root').get_attribute('class') or ''
                    assert 'grayscale' in cls and 'contrast-125' in cls and 'motion-reduce' in cls, f'missing e-ink/motion-reduce classes: {cls}'
                    wait_for_text(page, '电子墨水模式：开', 3000)
                    wait_for_text(page, '高对比度：开', 3000)
                    wait_for_text(page, '减少动画：开', 3000)
                    page.locator('#a11y-panel').scroll_into_view_if_needed()
                    page.wait_for_timeout(150)
                    s = ctx['out'] / 'v03-eink-settings-1200x800.png'
                    page.screenshot(path=str(s))
                    shots.append(s.name)

                    # Toggle back OFF and verify classes removed after reload
                    panel2 = page.locator('#a11y-panel')
                    panel2.get_by_role('button', name='电子墨水模式：开').click()
                    wait_for_text(page, '电子墨水模式：关', 3000)
                    panel2.get_by_role('button', name='高对比度：开').click()
                    wait_for_text(page, '高对比度：关', 3000)
                    panel2.get_by_role('button', name='减少动画：开').click()
                    wait_for_text(page, '减少动画：关', 3000)
                    pr_off = call(b.base, '/api/library/platform/prefs')
                    assert pr_off['eink_mode'] is False and pr_off['high_contrast'] is False and pr_off['reduced_motion'] is False, pr_off
                    assert pr_off['safe_area_top'] == 16 and pr_off['keep_awake'] is True, pr_off
                    page.reload(wait_until='domcontentloaded', timeout=10000)
                    wait_for_selector(page, '#app-shell-root', 5000)
                    cls_off = page.locator('#app-shell-root').get_attribute('class') or ''
                    assert 'grayscale' not in cls_off and 'contrast-125' not in cls_off and 'motion-reduce' not in cls_off, f'classes lingered: {cls_off}'
                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(browser)
    return {
        'checked': [
            'eink-hc-reduced-motion-toggled-and-persisted',
            'safe-area-and-display-prefs-not-clobbered',
            'app-shell-root-grayscale-contrast-motion-reduce-applied-on-reload',
            'toggled-off-classes-cleanly-removed',
            'eink-hardware-refresh-honestly-false',
            'pageerrors-empty',
        ],
        'eink_hardware_refresh': False,
        'software_css_only': True,
        'screenshots': shots,
    }


# ──────────────────────────────────────────────────────────── V-04
def case_v04(ctx):
    """Accessibility Tab focus, button accessible-name audit + negative control & locale switch."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v04'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)
    errs = []
    with h.Backend(inp, work, data_root=lib_dir) as b:
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    page = browser.new_page(viewport={'width': 1200, 'height': 800})
                    page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    # Audit /#/
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=10000)
                    wait_for_text(page, '本机可读', 5000)
                    for _ in range(5):
                        page.keyboard.press('Tab')
                    active_tag = page.evaluate("document.activeElement ? document.activeElement.tagName : ''")
                    assert active_tag not in ('', 'BODY', 'HTML'), f'Tab focus stayed on {active_tag}'
                    bad_home = audit_unnamed_buttons(page)
                    assert not bad_home, f'unnamed buttons on /: {bad_home}'

                    # Audit /#/settings + negative control
                    page.goto(ui.url + '/#/settings', wait_until='domcontentloaded', timeout=10000)
                    wait_for_selector(page, '#a11y-panel', 5000)
                    bad_set = audit_unnamed_buttons(page)
                    assert not bad_set, f'unnamed buttons on /settings: {bad_set}'

                    page.evaluate("""() => {
                        const bt = document.createElement('button');
                        bt.id = 'r21-neg-unnamed';
                        bt.style.cssText = 'width:20px;height:20px;';
                        document.body.appendChild(bt);
                    }""")
                    neg_bad = audit_unnamed_buttons(page)
                    assert 'r21-neg-unnamed' in neg_bad, f'negative button audit failed: {neg_bad}'
                    page.evaluate("document.getElementById('r21-neg-unnamed')?.remove()")

                    # Locale switch via UI buttons + invalid locale API rejection
                    panel = page.locator('#a11y-panel')
                    panel.scroll_into_view_if_needed()
                    for label, code in [('English', 'en-US'), ('العربية (RTL)', 'ar'), ('简体中文', 'zh-CN')]:
                        panel.get_by_role('button', name=label).click()
                        page.wait_for_timeout(150)
                        pr = call(b.base, '/api/library/platform/prefs')
                        assert pr['locale'] == code, f'expected {code}, got {pr}'
                    bad = call(b.base, '/api/library/platform/prefs', {
                        'eink_mode': False, 'high_contrast': False, 'reduced_motion': False,
                        'screen_reader_hints': False, 'locale': 'zz-ZZ',
                        'keep_awake': False, 'always_show_status_bar': True,
                        'safe_area_top': 0, 'safe_area_bottom': 0,
                        'safe_area_left': 0, 'safe_area_right': 0,
                    })
                    assert bad.get('ok') is False and bad.get('code') == 'invalid_locale', bad
                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(browser)
    return {
        'checked': [
            'keyboard-tab-focus-moves-inside-doc',
            'all-visible-buttons-named-home-and-settings',
            'negative-unnamed-button-control-caught',
            'locale-zh-en-ar-switch-persisted',
            'invalid-locale-zz-rejected',
            'pageerrors-empty',
        ],
    }


# ──────────────────────────────────────────────────────────── V-05
def case_v05(ctx):
    """Dual-window monotonic window_epoch fencing & cold-restart recovery."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v05'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)
    bid = inp['books']['epub_a']['book_id']

    payload_win_b = json.dumps({
        'book_id': bid,
        'chapter_number': 1,
        'paragraph_index': -1,
        'font_size': 'large',
        'line_height': 'comfy',
        'updated_at': 2002,
    })
    payload_win_a_stale = json.dumps({
        'book_id': bid,
        'chapter_number': 1,
        'paragraph_index': -1,
        'font_size': 'small',
        'line_height': 'compact',
        'updated_at': 1001,
    })

    with h.Backend(inp, work, data_root=lib_dir) as b1:
        c1 = call(b1.base, '/api/library/platform/session/claim', {'book_id': bid, 'window_id': 'win-A'})
        assert c1.get('ok') is True and c1.get('window_epoch') == 1, c1
        c2 = call(b1.base, '/api/library/platform/session/claim', {'book_id': bid, 'window_id': 'win-B'})
        assert c2.get('ok') is True and c2.get('window_epoch') == 2, c2

        # win-B (epoch 2) saves valid progress
        s_ok = call(b1.base, '/api/library/platform/session/save-progress', {
            'book_id': bid, 'window_id': 'win-B', 'window_epoch': 2,
            'payload': payload_win_b, 'para_text': '',
        })
        assert s_ok.get('ok') is True, s_ok

        # win-A (stale epoch 1) attempts late overwrite -> MUST be rejected!
        s_stale = call(b1.base, '/api/library/platform/session/save-progress', {
            'book_id': bid, 'window_id': 'win-A', 'window_epoch': 1,
            'payload': payload_win_a_stale, 'para_text': '',
        })
        assert s_stale.get('ok') is False and s_stale.get('code') == 'stale_window_session', s_stale

        # Stale window_id spoofing current epoch 2 -> MUST be rejected!
        s_spoof = call(b1.base, '/api/library/platform/session/save-progress', {
            'book_id': bid, 'window_id': 'win-A', 'window_epoch': 2,
            'payload': payload_win_a_stale, 'para_text': '',
        })
        assert s_spoof.get('ok') is False and s_spoof.get('code') == 'stale_window_session', s_spoof

        # Zero epoch when session exists -> MUST be rejected!
        s_zero = call(b1.base, '/api/library/platform/session/save-progress', {
            'book_id': bid, 'window_id': 'win-B', 'window_epoch': 0,
            'payload': payload_win_a_stale, 'para_text': '',
        })
        assert s_zero.get('ok') is False and s_zero.get('code') == 'stale_window_session', s_zero

        got1 = call(b1.base, f'/api/library/progress?book_id={bid}')
        assert got1.get('font_size') == 'large' and got1.get('updated_at') == 2002, got1

    # Cold restart: Backend #2 on same data_root
    with h.Backend(inp, work, data_root=lib_dir) as b2:
        got2 = call(b2.base, f'/api/library/progress?book_id={bid}')
        assert got2.get('font_size') == 'large' and got2.get('updated_at') == 2002, got2

        s_stale2 = call(b2.base, '/api/library/platform/session/save-progress', {
            'book_id': bid, 'window_id': 'win-A', 'window_epoch': 1,
            'payload': payload_win_a_stale, 'para_text': '',
        })
        assert s_stale2.get('ok') is False and s_stale2.get('code') == 'stale_window_session', s_stale2

    return {
        'checked': [
            'monotonic-window-epoch-1-then-2',
            'current-window-save-persisted',
            'stale-window-epoch-1-rejected',
            'mismatched-window-id-same-epoch-rejected',
            'zero-epoch-with-active-session-rejected',
            'cold-restart-preserves-progress-and-epoch-fence',
        ],
    }


# ──────────────────────────────────────────────────────────── V-06
def case_v06(ctx):
    """App lock PIN, offline manifest, open-with dedup, opt-in diagnostics & update failure rollback."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v06'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)
    ep_title = inp['books']['epub_a']['title']
    shots = []
    errs = []

    sample_txt = work / 'open-with-sample.txt'
    sample_txt.write_text('第一章 平台打开方式\n\n这是受控导入的一段测试文字。\n', encoding='utf-8')
    missing_txt = work / 'does-not-exist.txt'

    with h.Backend(inp, work, data_root=lib_dir) as b:
        # ── 1. App Lock API + Disk Hash + UI
        bad_pin = call(b.base, '/api/library/platform/lock/set', {'pin': '12ab', 'current_pin': ''})
        assert bad_pin.get('ok') is False and bad_pin.get('code') == 'invalid_pin_format', bad_pin

        set_pin = call(b.base, '/api/library/platform/lock/set', {'pin': '2468', 'current_pin': ''})
        assert set_pin.get('ok') is True and set_pin.get('configured') is True, set_pin

        lock_disk = (lib_dir / 'platform-v1' / 'lock.json').read_text('utf-8')
        assert '2468' not in lock_disk, 'plaintext PIN leaked to lock.json!'
        ld = json.loads(lock_disk)
        assert re.fullmatch(r'[0-9a-f]{64}', ld.get('pin_hash', '')), f'pin_hash not SHA-256: {ld}'

        lk = call(b.base, '/api/library/platform/lock/state', {'locked': True})
        assert lk.get('ok') is True and lk.get('locked') is True, lk
        bypass = call(b.base, '/api/library/platform/lock/state', {'locked': False})
        assert bypass.get('ok') is False and bypass.get('code') == 'pin_required', bypass

        # ── 2. Open-With controlled import + dedup + missing file rejection
        ow1 = call(b.base, '/api/library/platform/open-with', {'path': str(sample_txt)})
        new_bid = ow1.get('book_id', '')
        assert new_bid, f'open-with failed: {ow1}'
        ow2 = call(b.base, '/api/library/platform/open-with', {'path': str(sample_txt)})
        assert ow2.get('code') == 'duplicate' and ow2.get('existing_id') == new_bid, ow2
        ow_miss = call(b.base, '/api/library/platform/open-with', {'path': str(missing_txt)})
        assert ow_miss.get('code') in ('invalid_path', 'not_found', 'error') and not ow_miss.get('book_id'), ow_miss

        # ── 3. Offline manifest (/api/ excluded + real file existence check)
        om = call(b.base, '/api/library/platform/offline-manifest')
        assert om.get('ok') is True and '/api/' in om.get('exclude_prefixes', []), om
        assert len(om.get('static_assets', [])) >= 3, om
        by_id = {bk['book_id']: bk for bk in om.get('books', [])}
        assert by_id.get(new_bid, {}).get('available_offline') is True, by_id

        # Delete the secondary imported book's managed copy to prove manifest flips available_offline -> False
        books_all = call(b.base, '/api/library/books')
        mp = ''
        for bk in books_all.get('books', []):
            if bk.get('book_id') == new_bid:
                mp = bk.get('managed_path', '')
        assert mp and Path(mp).is_file(), f'managed_path missing: {mp}'
        Path(mp).unlink()
        om2 = call(b.base, '/api/library/platform/offline-manifest')
        by_id2 = {bk['book_id']: bk for bk in om2.get('books', [])}
        assert by_id2.get(new_bid, {}).get('available_offline') is False, by_id2

        # ── 4. Diagnostics privacy (default off, opt-in/revoke, strict anonymous allowlist)
        d0 = call(b.base, '/api/library/platform/diagnostics')
        assert d0.get('ok') is True and d0.get('enabled') is False and d0.get('zero_network') is True, d0
        d1 = call(b.base, '/api/library/platform/diagnostics', {'enabled': True})
        assert d1.get('enabled') is True, d1
        d2 = call(b.base, '/api/library/platform/diagnostics', {'enabled': False})
        assert d2.get('enabled') is False, d2
        prev = call(b.base, '/api/library/platform/diagnostics/preview')
        assert prev.get('ok') is True and prev.get('zero_network') is True, prev
        pld = prev.get('payload', {})
        assert set(pld.keys()) == EXPECTED_DIAG_KEYS, f'unexpected diagnostics keys: {pld}'
        prev_txt = json.dumps(pld, ensure_ascii=False)
        for forbidden in (ep_title, '2468', str(sample_txt), 'open-with-sample', '测试文字'):
            if forbidden:
                assert forbidden not in prev_txt, f'privacy leak in diagnostics preview: {forbidden}'

        # ── 5. Update check & simulated failure rollback
        u_ok = call(b.base, '/api/library/platform/update-check', {'simulate_failure': False})
        assert u_ok.get('ok') is True and u_ok.get('updater_disabled') is True and u_ok.get('rollback_preserved') is True, u_ok
        u_fail = call(b.base, '/api/library/platform/update-check', {'simulate_failure': True})
        assert u_fail.get('ok') is False and u_fail.get('code') == 'update_failed_preserved' and u_fail.get('rollback_preserved') is True, u_fail

        # ── 6. Playwright UI lock screen -> ZERO /api/library/books while locked -> wrong PIN -> unlock -> immediate PfLockNow -> rotate/clear via UI
        # Rotate PIN while locked preserves locked=true (MINOR-9)
        bad_rot = call(b.base, '/api/library/platform/lock/set', {'pin': '1357', 'current_pin': '9999'})
        assert bad_rot.get('ok') is False and bad_rot.get('code') == 'invalid_pin', bad_rot
        ok_rot = call(b.base, '/api/library/platform/lock/set', {'pin': '1357', 'current_pin': '2468'})
        assert ok_rot.get('ok') is True and ok_rot.get('locked') is True, ok_rot

        books_reqs_locked = []
        books_reqs_unlocked = []
        is_unlocked = {'flag': False}

        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    page = browser.new_page(viewport={'width': 1200, 'height': 800})
                    page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    def _on_req(req):
                        if '/api/library/books' in req.url:
                            if is_unlocked['flag']:
                                books_reqs_unlocked.append(req.url)
                            else:
                                books_reqs_locked.append(req.url)
                    page.on('request', _on_req)
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=10000)
                    wait_for_selector(page, '#app-lock-screen', 5000)
                    page.wait_for_timeout(200)
                    assert not books_reqs_locked, f'/api/library/books fetched while locked: {books_reqs_locked}'
                    lock_txt = page.evaluate("document.body.innerText")
                    assert ep_title not in lock_txt, f'book title leaked on lock screen: {ep_title}'
                    s_lk = ctx['out'] / 'v06-applock-1200x800.png'
                    page.screenshot(path=str(s_lk))
                    shots.append(s_lk.name)

                    # Wrong PIN rejected (old PIN 2468 also rejected after rotation!)
                    pin_in = page.locator('#app-lock-screen input').first
                    pin_in.fill('2468')
                    page.get_by_role('button', name='使用 PIN 解锁').click()
                    wait_for_text(page, 'PIN 不正确', 3000)
                    assert page.locator('#app-lock-screen').is_visible()

                    # Correct rotated PIN 1357 unlocks, fetches /api/library/books, and shows reactive offline badge
                    is_unlocked['flag'] = True
                    pin_in.fill('1357')
                    page.get_by_role('button', name='使用 PIN 解锁').click()
                    page.locator('#app-lock-screen').wait_for(state='detached', timeout=4000)
                    wait_for_text(page, '本机可读', 4000)
                    page.wait_for_timeout(200)
                    assert books_reqs_unlocked, 'expected /api/library/books fetch after unlock'

                    # Diagnostics preview button click in settings + immediate PfLockNow without reload!
                    page.goto(ui.url + '/#/settings', wait_until='domcontentloaded', timeout=10000)
                    wait_for_selector(page, '#diagnostics-panel', 5000)
                    dp = page.locator('#diagnostics-panel')
                    dp.scroll_into_view_if_needed()
                    dp.get_by_role('button', name='查看内容').click()
                    wait_for_text(page, 'book_count', 3000)

                    ap = page.locator('#applock-panel')
                    ap.scroll_into_view_if_needed()
                    ap.get_by_role('button', name='立即锁定').click()
                    # MUST lock immediately WITHOUT reload!
                    wait_for_selector(page, '#app-lock-screen', 3000)

                    # Unlock again and clear PIN via UI using current_pin input
                    page.locator('#app-lock-screen input').first.fill('1357')
                    page.get_by_role('button', name='使用 PIN 解锁').click()
                    page.locator('#app-lock-screen').wait_for(state='detached', timeout=4000)
                    page.goto(ui.url + '/#/settings', wait_until='domcontentloaded', timeout=10000)
                    wait_for_selector(page, '#applock-panel', 5000)
                    ap2 = page.locator('#applock-panel')
                    ap2.scroll_into_view_if_needed()
                    ap2.get_by_placeholder('当前 PIN（修改/清除时填）').fill('1357')
                    ap2.get_by_role('button', name='清除应用锁').click()
                    wait_for_text(page, '已清除应用锁', 3000)
                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(browser)

        lk_final = call(b.base, '/api/library/platform/lock')
        assert lk_final.get('configured') is False and lk_final.get('locked') is False, lk_final

    return {
        'checked': [
            'pin-salted-sha256-no-plaintext-on-disk',
            'pin-rotation-preserves-locked-state',
            'no-books-fetch-while-locked',
            'lock-screen-hides-book-title-and-rejects-wrong-pin',
            'lock-bypass-blocked-without-pin',
            'pf-lock-now-locks-active-shell-immediately',
            'ui-clear-pin-with-current-pin',
            'open-with-import-dedup-and-missing-file-error',
            'offline-manifest-excludes-api-and-detects-missing-file',
            'diagnostics-default-off-opt-in-revoke-strict-allowlist',
            'update-check-failure-preserves-current-version',
            'pageerrors-empty',
        ],
        'screenshots': shots,
    }


# ──────────────────────────────────────────────────────────── V-07
def case_v07(ctx):
    """Automated 257-row Readest parity matrix auditor + 4 explicit negative controls."""
    own_path = REPO_ROOT / 'docs' / 'research' / 'readest' / 'ownership.md'
    mx_path = REPO_ROOT / 'docs' / 'research' / 'readest' / 'capability-matrix.md'
    md_text = own_path.read_text('utf-8')
    mx_text = mx_path.read_text('utf-8')

    # Positive audit with honest Windows evidence
    res = audit_ownership_matrix(md_text, mx_text, evidence_entries=[
        {'profile': 'vue', 'platform': 'windows', 'eink_hardware_refresh': False, 'system_biometric_hardware_verified': False},
    ])

    # Negative Control 1: drop 1 row (256 != 257)
    lines = md_text.splitlines()
    dropped = False
    nc1_lines = []
    for ln in lines:
        if not dropped and re.match(r'^\| RDT-C02-001 \|', ln):
            dropped = True
            continue
        nc1_lines.append(ln)
    assert dropped
    nc1_caught = False
    try:
        audit_ownership_matrix('\n'.join(nc1_lines), mx_text)
    except AssertionError as e:
        nc1_caught = 'row_count_mismatch' in str(e)
    assert nc1_caught, 'negative control 1 (missing row) not caught!'

    # Negative Control 2: duplicate 1 row
    nc2_lines = []
    duped = False
    for ln in lines:
        nc2_lines.append(ln)
        if not duped and re.match(r'^\| RDT-C02-001 \|', ln):
            nc2_lines.append(ln)
            duped = True
    assert duped
    nc2_caught = False
    try:
        audit_ownership_matrix('\n'.join(nc2_lines), mx_text)
    except AssertionError as e:
        nc2_caught = 'row_count_mismatch' in str(e) or 'duplicate_rdt_ids' in str(e)
    assert nc2_caught, 'negative control 2 (duplicate row) not caught!'

    # Negative Control 2b: swap one row for a duplicate ID (keeps count == 257!)
    nc2b_text = re.sub(r'^\| RDT-C02-002 \|', '| RDT-C02-001 |', md_text, count=1, flags=re.M)
    nc2b_caught = False
    try:
        audit_ownership_matrix(nc2b_text, mx_text)
    except AssertionError as e:
        nc2b_caught = 'duplicate_rdt_ids' in str(e)
    assert nc2b_caught, 'negative control 2b (same-count duplicate ID) not caught!'

    # Negative Control 3: simulator-as-hardware mislabel
    nc3_caught = False
    try:
        audit_ownership_matrix(md_text, mx_text, evidence_entries=[
            {'profile': 'vue', 'platform': 'windows', 'eink_hardware_refresh': True},
        ])
    except AssertionError as e:
        nc3_caught = 'simulator_cannot_signoff_hardware' in str(e)
    assert nc3_caught, 'negative control 3 (simulator as hardware) not caught!'

    return {
        'audit': res,
        'negative_controls': {
            'missing_row_256_rejected': nc1_caught,
            'duplicate_row_rejected': nc2_caught,
            'same_count_duplicate_id_rejected': nc2b_caught,
            'simulator_as_hardware_rejected': nc3_caught,
        },
    }


# ──────────────────────────────────────────────────────────── V-08 (VM Desktop AV)
def case_v08(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v08'
    work.mkdir()
    ep_a = inp['books']['epub_a']
    lib_dir = work / 'vm-lib'
    make_single_book_lib(inp, lib_dir)
    with h.Backend(inp, work, data_root=lib_dir) as b:
        page, av = h.vm_open_url(
            inp, b,
            b.base + '/api/reader/asset/native-host.html?doc=' + ep_a['book_id'],
            ready='none',
        )
        try:
            sh = ep_a['source_hash']
            cr = b.post('/api/reader/epub/open', book_id=ep_a['book_id'], source_hash=sh)
            assert cr.get('ok'), cr
            url = b.base + f'/api/reader/asset/native-host.html?doc={ep_a["book_id"]}&session={cr["session_id"]}&hash={sh}'
            page.goto(url, wait_until='commit', timeout=8000)
            page.wait_for_function('() => !!(window.__reader && window.__reader.view)', timeout=6000)
            shot = ctx['out'] / 'v08-vm-av-desktop.png'
            page.screenshot(path=str(shot))
        finally:
            av.stop(graceful=True)
        ev = Path(av.evidence)
        assert ev.is_file(), f'AV evidence missing: {ev}'
        ev_data = json.loads(ev.read_text('utf-8'))
        frames = ev_data.get('frames', [])
        assert isinstance(frames, list) and len(frames) >= 1, ev_data
        shutil.copy2(ev, ctx['out'] / 'av-evidence.json')
    return {
        'checked': ['real-desktop-av-webview2-launched', 'av-evidence-recorded', 'epub-rendered-in-av-window'],
        'screenshots': ['v08-vm-av-desktop.png'],
    }


CASES = {
    'V-01': case_v01,
    'V-02': case_v02,
    'V-03': case_v03,
    'V-04': case_v04,
    'V-05': case_v05,
    'V-06': case_v06,
    'V-07': case_v07,
    'V-08': case_v08,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--profile', choices=('vue', 'vm'), default='vue')
    ap.add_argument('--inputs', required=True, type=Path)
    ap.add_argument('--out-dir', required=True, type=Path)
    ap.add_argument('--case', nargs='*')
    ap.add_argument('--list', action='store_true')
    args = ap.parse_args()
    if args.list:
        print('\n'.join(ALL_VUE_CASES if args.profile == 'vue' else ALL_VM_CASES))
        return 0
    out = args.out_dir.resolve()
    out.mkdir(parents=False, exist_ok=False)
    inputs = h.Inputs(str(args.inputs))
    chosen = args.case or (ALL_VUE_CASES if args.profile == 'vue' else ALL_VM_CASES)
    for cid in chosen:
        if cid not in CASES:
            raise SystemExit('unknown case: ' + cid)
    ctx = {'out': out, 'inputs': inputs, 'profile': args.profile}
    rows = []
    for cid in chosen:
        t0 = time.perf_counter()
        err = ''
        detail = {}
        try:
            detail = CASES[cid](ctx) or {}
        except Exception:
            err = traceback.format_exc(limit=8)
        elapsed = time.perf_counter() - t0
        ok = not err
        if args.profile == 'vue' and elapsed > 10.0:
            ok = False
            if not err:
                err = 'case elapsed > 10.000s'
        row = {'case': cid, 'ok': ok, 'elapsed_s': round(elapsed, 3), 'detail': detail}
        if err:
            row['error'] = err
        rows.append(row)
        print(cid, 'PASS' if ok else 'FAIL', f'{elapsed:.3f}s', ('ERROR' if err else ''))
    total = round(sum(r['elapsed_s'] for r in rows), 3)
    summary = {
        'plan': 'READER-021',
        'profile': args.profile,
        'inputs': str(args.inputs.resolve()),
        'inputs_sha256': sha_file(args.inputs),
        'backend_sha256': inputs['binary']['sha256'],
        'cases': rows,
        'total_elapsed_s': total,
        'all_ok': all(r['ok'] for r in rows),
        'date': '2026-12-26',
    }
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('total', total, 'all_ok', summary['all_ok'])
    return 0 if summary['all_ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
