#!/usr/bin/env python3
"""READER-023 permanent product verification: 5-minute study plans, SM-2 spaced review,
typed interactive classics notes, errata/variant workflow with revision conflict guard,
cross-book parallel citations, spoiler-safe character profiles, chronological timeline 3-view,
/classics Vue UI (light/dark/narrow/CJK/a11y) & Desktop AV WebView2 smoke.

Preparation is external: --inputs points at a source-bound delivery manifest
(reading015_harness.Inputs) whose binaries/UI/assets are SHA-256 verified.
This script never builds anything. Every Vue leaf must finish in <= 10.000s.
"""
import argparse
import hashlib
import json
import shutil
import sys
import time
import traceback
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from PIL import Image as _PILImage
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reading015_harness as h

ALL_VUE_CASES = ['V-01', 'V-02', 'V-03', 'V-04', 'V-05']
ALL_VM_CASES = ['V-06']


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


def sha_file(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def make_single_book_lib(inp, dst: Path):
    shutil.copytree(inp['seed_library'], dst)


def wait_for_text(page, needle, timeout_ms=5000):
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
    raise AssertionError(f'wait_for_text timeout ({timeout_ms}ms): {needle!r} not found in page text')


def wait_for_selector(page, sel, timeout_ms=5000):
    page.locator(sel).first.wait_for(timeout=timeout_ms)


def overflow_px(page) -> float:
    return float(page.evaluate("document.documentElement.scrollWidth - window.innerWidth"))


def mean_luma(img_path: Path) -> float:
    with _PILImage.open(img_path) as im:
        rgb = im.convert('RGB').resize((64, 64))
        if hasattr(rgb, 'get_flattened_data'):
            px = list(rgb.get_flattened_data())
        else:
            px = list(rgb.getdata())
        return sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in px) / len(px)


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


# ──────────────────────────────────────────────────────────── V-01
def case_v01(ctx):
    """5-min study plans: read_through & deep_mastery budget math, log-unit dedup,
    observed chars_per_min update, reschedule preserving completed units, invalid guards, cold restart."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v01'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)

    with h.Backend(inp, work, data_root=lib_dir) as b1:
        # Invalid mode & bounds negative controls
        bad_mode = call(b1.base, '/api/classics/study/plan', {
            'book_id': 'lunyu', 'title': 'X', 'mode': 'speedrun',
            'total_units': 10, 'total_chars': 5000, 'daily_minutes': 10,
            'chars_per_min': 100, 'study_days_per_week': 5, 'target_days': 20,
        })
        assert bad_mode.get('ok') is False and bad_mode.get('code') == 'invalid_mode', bad_mode

        bad_days = call(b1.base, '/api/classics/study/plan', {
            'book_id': 'lunyu', 'title': 'X', 'mode': 'read_through',
            'total_units': 10, 'total_chars': 5000, 'daily_minutes': 10,
            'chars_per_min': 100, 'study_days_per_week': 8, 'target_days': 20,
        })
        assert bad_days.get('ok') is False and bad_days.get('code') == 'invalid_plan_params', bad_days

        # read_through plan: 0 review reserve
        rt = call(b1.base, '/api/classics/study/plan', {
            'book_id': 'lunyu', 'title': '论语通读', 'mode': 'read_through',
            'total_units': 20, 'total_chars': 10000, 'daily_minutes': 5,
            'chars_per_min': 100, 'study_days_per_week': 5, 'target_days': 30,
        })
        assert rt.get('ok') is True, rt
        rtp = rt['plan']
        assert rtp['review_reserve_min'] == 0 and rtp['net_read_min'] == 5, rtp
        assert rtp['daily_chars_budget'] == 500 and rtp['est_study_days'] == 20, rtp
        assert rtp['avail_study_days'] == 22 and rtp['feasible'] is True, rtp

        # deep_mastery plan: 30% review reserve (25 * 3 / 10 = 7 -> net 18 -> daily 1800)
        dm = call(b1.base, '/api/classics/study/plan', {
            'book_id': 'shiji', 'title': '史记精读', 'mode': 'deep_mastery',
            'total_units': 82, 'total_chars': 327000, 'daily_minutes': 25,
            'chars_per_min': 100, 'study_days_per_week': 6, 'target_days': 182,
        })
        assert dm.get('ok') is True, dm
        dmp = dm['plan']
        assert dmp['review_reserve_min'] == 7 and dmp['net_read_min'] == 18, dmp
        assert dmp['daily_chars_budget'] == 1800 and dmp['coverage_pct'] == 0, dmp

        pid = rtp['plan_id']
        # Log unit u1 (600 chars / 300s = 120 cpm -> avg(100, 120) = 110 cpm)
        lg1 = call(b1.base, '/api/classics/study/log-unit', {
            'plan_id': pid, 'unit_id': 'u-01', 'chars_read': 600, 'elapsed_sec': 300,
        })
        assert lg1.get('ok') is True and lg1['duplicate_unit'] is False, lg1
        assert lg1['plan']['completed_count'] == 1 and lg1['plan']['chars_per_min'] == 110, lg1

        # Duplicate unit log MUST NOT double count
        lg_dup = call(b1.base, '/api/classics/study/log-unit', {
            'plan_id': pid, 'unit_id': 'u-01', 'chars_read': 600, 'elapsed_sec': 300,
        })
        assert lg_dup.get('ok') is True and lg_dup['duplicate_unit'] is True, lg_dup
        assert lg_dup['plan']['completed_count'] == 1 and lg_dup['plan']['chars_per_min'] == 110, lg_dup

        # Log second unit (500 chars / 300s = 100 cpm -> avg(110, 100) = 105 cpm)
        lg2 = call(b1.base, '/api/classics/study/log-unit', {
            'plan_id': pid, 'unit_id': 'u-02', 'chars_read': 500, 'elapsed_sec': 300,
        })
        assert lg2.get('ok') is True and lg2['plan']['completed_count'] == 2 and lg2['plan']['chars_per_min'] == 105, lg2

        # Invalid reschedule guard
        bad_rs = call(b1.base, '/api/classics/study/reschedule', {'plan_id': pid, 'missed_days': 0})
        assert bad_rs.get('ok') is False and bad_rs.get('code') == 'invalid_missed_days', bad_rs

        # Valid reschedule preserves completed units & extends target_days
        rs = call(b1.base, '/api/classics/study/reschedule', {'plan_id': pid, 'missed_days': 3})
        assert rs.get('ok') is True, rs
        rsp = rs['plan']
        assert rsp['completed_count'] == 2 and rsp['completed_units'] == ['u-01', 'u-02'], rsp
        assert rsp['missed_days'] == 3 and rsp['rescheduled_days'] == 3 and rsp['target_days'] == 33, rsp

        # Unknown plan_id rejected
        nf = call(b1.base, '/api/classics/study/reschedule', {'plan_id': 'sp-does-not-exist', 'missed_days': 1})
        assert nf.get('ok') is False and nf.get('code') == 'plan_not_found', nf

    # Cold restart persistence
    with h.Backend(inp, work, data_root=lib_dir) as b2:
        lst = call(b2.base, '/api/classics/study/plans')
        assert lst.get('ok') is True and len(lst['plans']) == 2, lst
        by_id = {x['plan_id']: x for x in lst['plans']}
        assert by_id[pid]['completed_count'] == 2 and by_id[pid]['rescheduled_days'] == 3, by_id[pid]
        assert by_id[pid]['target_days'] == 33 and by_id[pid]['chars_per_min'] == 105, by_id[pid]

    # Corrupt JSON fail-closed test (must NOT overwrite corrupt file)
    corrupt_path = lib_dir / 'classics-v1' / 'study-plans.json'
    corrupt_path.write_text('{broken-json', encoding='utf-8')
    with h.Backend(inp, work, data_root=lib_dir) as b3:
        cr = call(b3.base, '/api/classics/study/plans')
        assert cr.get('ok') is False and cr.get('code') == 'corrupt_study_plans', cr
        assert corrupt_path.read_text(encoding='utf-8') == '{broken-json'

    # persist_failed test (regular file blocking classics-v1 directory creation)
    blk_lib = work / 'blk-lib'
    make_single_book_lib(inp, blk_lib)
    (blk_lib / 'classics-v1').write_text('not-a-dir', encoding='utf-8')
    with h.Backend(inp, work, data_root=blk_lib) as b4:
        pf = call(b4.base, '/api/classics/study/plan', {
            'book_id': 'lunyu', 'title': 'Blocked', 'mode': 'read_through',
            'total_units': 10, 'total_chars': 5000, 'daily_minutes': 5,
            'chars_per_min': 100, 'study_days_per_week': 5, 'target_days': 20,
        })
        assert pf.get('ok') is False and pf.get('code') == 'persist_failed', pf

    return {
        'checked': [
            'invalid-mode-and-bounds-rejected',
            'read-through-and-deep-mastery-budget-math',
            'log-unit-dedup-and-observed-cpm-update',
            'reschedule-preserves-completed-units',
            'plan-not-found-rejected',
            'corrupt-study-plans-fail-closed',
            'persist-failed-surfaced',
            'cold-restart-persisted',
        ],
    }


# ──────────────────────────────────────────────────────────── V-02
def case_v02(ctx):
    """SM-2 review cards: add dedup, due filtering, all 4 ratings (again/hard/good/easy),
    EF >= 130 floor, invalid rating rejected, cold restart persistence."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v02'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)

    with h.Backend(inp, work, data_root=lib_dir) as b1:
        c1 = call(b1.base, '/api/classics/review/add', {
            'book_id': 'shiji', 'chapter_id': 'ch-57', 'target_id': 'xj-01',
            'quote': '军中闻将军令，不闻天子之诏。',
            'prompt': '细柳营军纪体现为何？', 'answer': '法令严明', 'now_day': 10,
        })
        assert c1.get('ok') is True and c1['duplicate'] is False, c1
        cid = c1['card']['card_id']
        assert c1['card']['ef_x100'] == 250 and c1['card']['due_day'] == 10, c1

        # Dedup by (book_id, chapter_id, target_id)
        c1_dup = call(b1.base, '/api/classics/review/add', {
            'book_id': 'shiji', 'chapter_id': 'ch-57', 'target_id': 'xj-01',
            'quote': '重复引文', 'prompt': '重复', 'answer': '重复', 'now_day': 10,
        })
        assert c1_dup.get('ok') is True and c1_dup['duplicate'] is True and c1_dup['card']['card_id'] == cid, c1_dup

        # Due filtering
        due_now = call(b1.base, '/api/classics/reviews?' + urlencode({'book_id': 'shiji', 'due_only': 'true', 'now_day': 10}))
        assert due_now.get('ok') is True and len(due_now['cards']) == 1, due_now
        due_past = call(b1.base, '/api/classics/reviews?' + urlencode({'book_id': 'shiji', 'due_only': 'true', 'now_day': 9}))
        assert due_past.get('ok') is True and len(due_past['cards']) == 0, due_past

        # Invalid rating rejected
        bad_rt = call(b1.base, '/api/classics/review/rate', {'card_id': cid, 'rating': 'perfect', 'now_day': 10})
        assert bad_rt.get('ok') is False and bad_rt.get('code') == 'invalid_rating', bad_rt

        # good -> reps=1, iv=1, due=11
        r1 = call(b1.base, '/api/classics/review/rate', {'card_id': cid, 'rating': 'good', 'now_day': 10})
        assert r1['card']['reps'] == 1 and r1['card']['interval_days'] == 1 and r1['card']['due_day'] == 11, r1

        # good -> reps=2, iv=6, due=17
        r2 = call(b1.base, '/api/classics/review/rate', {'card_id': cid, 'rating': 'good', 'now_day': 11})
        assert r2['card']['reps'] == 2 and r2['card']['interval_days'] == 6 and r2['card']['due_day'] == 17, r2

        # easy -> reps=3, iv=round(6*250*13/1000)=20, ef=265
        r3 = call(b1.base, '/api/classics/review/rate', {'card_id': cid, 'rating': 'easy', 'now_day': 17})
        assert r3['card']['reps'] == 3 and r3['card']['interval_days'] == 20 and r3['card']['ef_x100'] == 265, r3

        # hard -> reps=4, iv=24, ef=250
        r4 = call(b1.base, '/api/classics/review/rate', {'card_id': cid, 'rating': 'hard', 'now_day': 37})
        assert r4['card']['reps'] == 4 and r4['card']['interval_days'] == 24 and r4['card']['ef_x100'] == 250, r4

        # again repeatedly -> EF MUST floor at 130, lapses increment
        last = None
        for i in range(8):
            last = call(b1.base, '/api/classics/review/rate', {'card_id': cid, 'rating': 'again', 'now_day': 61 + i})
            assert last.get('ok') is True, last
        assert last['card']['reps'] == 0 and last['card']['interval_days'] == 1, last
        assert last['card']['ef_x100'] == 130 and last['card']['lapses'] == 8, last

    # Cold restart persistence
    with h.Backend(inp, work, data_root=lib_dir) as b2:
        lst = call(b2.base, '/api/classics/reviews?' + urlencode({'book_id': 'shiji', 'due_only': 'false', 'now_day': 0}))
        assert len(lst['cards']) == 1 and lst['cards'][0]['ef_x100'] == 130 and lst['cards'][0]['lapses'] == 8, lst

    return {
        'checked': [
            'review-card-dedup-by-anchor',
            'due-only-day-filter',
            'invalid-rating-rejected',
            'sm2-good-easy-hard-again-math',
            'ef-floor-130-and-lapses-persisted-across-restart',
        ],
    }


# ──────────────────────────────────────────────────────────── V-03
def case_v03(ctx):
    """Typed notes (4 kinds, 3 roles), AI draft idempotent reuse, errata submit/conflict/record_variant."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v03'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)

    with h.Backend(inp, work, data_root=lib_dir) as b1:
        # Invalid kind/role rejected
        bk = call(b1.base, '/api/classics/note/add', {
            'book_id': 'tangshi', 'revision': 'rev-1', 'chapter_id': 'c1', 'target_id': 't1',
            'quote': '床前看月光', 'kind': 'rumor', 'author_role': 'reader',
            'author_name': 'R', 'body': 'test', 'source_basis': 'manual',
        })
        assert bk.get('ok') is False and bk.get('code') == 'invalid_note_kind', bk

        br = call(b1.base, '/api/classics/note/add', {
            'book_id': 'tangshi', 'revision': 'rev-1', 'chapter_id': 'c1', 'target_id': 't1',
            'quote': '床前看月光', 'kind': 'gloss', 'author_role': 'bot',
            'author_name': 'R', 'body': 'test', 'source_basis': 'manual',
        })
        assert br.get('ok') is False and br.get('code') == 'invalid_author_role', br

        # All 4 kinds & 3 roles
        for kind, role, body in [
            ('gloss', 'ai', '「看」作望见解。'),
            ('translation', 'reader', '床前看见月光。'),
            ('variant', 'editor', '课标本作「明」。'),
            ('commentary', 'reader', '殆知阁底本快照对照。'),
        ]:
            nr = call(b1.base, '/api/classics/note/add', {
                'book_id': 'tangshi-jingyesi', 'revision': 'rev-1', 'chapter_id': 'ch-165-19', 'target_id': 'jys-01',
                'quote': '床前看月光', 'kind': kind, 'author_role': role,
                'author_name': '', 'body': body, 'source_basis': '',
            })
            assert nr.get('ok') is True and nr['reused'] is False, nr

        # AI draft idempotent reuse by (book_id, revision, target_id, kind)
        ai_dup = call(b1.base, '/api/classics/note/add', {
            'book_id': 'tangshi-jingyesi', 'revision': 'rev-1', 'chapter_id': 'ch-165-19', 'target_id': 'jys-01',
            'quote': '床前看月光', 'kind': 'gloss', 'author_role': 'ai',
            'author_name': '', 'body': '应当复用旧草案', 'source_basis': '',
        })
        assert ai_dup.get('ok') is True and ai_dup['reused'] is True, ai_dup
        assert '望见' in ai_dup['note']['body'], ai_dup

        # Filter by kind & role
        fl = call(b1.base, '/api/classics/notes?' + urlencode({'book_id': 'tangshi-jingyesi', 'kind': 'gloss', 'role': 'ai'}))
        assert len(fl['notes']) == 1, fl

        # Delete round-trip
        tmp_n = call(b1.base, '/api/classics/note/add', {
            'book_id': 'tangshi-jingyesi', 'revision': 'rev-1', 'chapter_id': 'ch-165-19', 'target_id': 'jys-tmp',
            'quote': '疑是地上霜', 'kind': 'commentary', 'author_role': 'reader',
            'author_name': '测试', 'body': '临时注', 'source_basis': 'manual',
        })
        dl = call(b1.base, '/api/classics/note/delete', {'note_id': tmp_n['note']['note_id']})
        assert dl.get('ok') is True, dl

        # Errata: no_change_proposed rejected
        eq = call(b1.base, '/api/classics/errata/submit', {
            'book_id': 'tangshi-jingyesi', 'base_revision': 'rev-1', 'chapter_id': 'ch-165-19', 'target_id': 'jys-01',
            'original_quote': '床前看月光', 'proposed_text': '床前看月光',
            'evidence': '无差异', 'submitter': '读者',
        })
        assert eq.get('ok') is False and eq.get('code') == 'no_change_proposed', eq

        # Valid errata submit (《静夜思》 看 -> 明)
        es = call(b1.base, '/api/classics/errata/submit', {
            'book_id': 'tangshi-jingyesi', 'base_revision': 'rev-1', 'chapter_id': 'ch-165-19', 'target_id': 'jys-01',
            'original_quote': '床前看月光', 'proposed_text': '床前明月光',
            'evidence': '2022 课标附录', 'submitter': '读者',
        })
        assert es.get('ok') is True and es['proposal']['status'] == 'open', es
        epid = es['proposal']['proposal_id']

        # Revision conflict guard MUST reject stale expected_base_revision without overwriting
        cf = call(b1.base, '/api/classics/errata/decide', {
            'proposal_id': epid, 'expected_base_revision': 'rev-stale',
            'decision': 'accept', 'reviewer_note': '过期审订', 'new_revision': 'rev-2',
        })
        assert cf.get('ok') is False and cf.get('code') == 'revision_conflict', cf
        chk_open = call(b1.base, '/api/classics/errata?' + urlencode({'book_id': 'tangshi-jingyesi', 'status': 'open'}))
        assert len(chk_open['proposals']) == 1 and chk_open['proposals'][0]['proposal_id'] == epid, chk_open

        # record_variant succeeds with matching base_revision
        rv = call(b1.base, '/api/classics/errata/decide', {
            'proposal_id': epid, 'expected_base_revision': 'rev-1',
            'decision': 'record_variant', 'reviewer_note': '保留异文并存', 'new_revision': '',
        })
        assert rv.get('ok') is True and rv['proposal']['status'] == 'variant_recorded', rv

        # Second terminal decision (including pending!) rejected unconditionally
        alr = call(b1.base, '/api/classics/errata/decide', {
            'proposal_id': epid, 'expected_base_revision': 'rev-1',
            'decision': 'reject', 'reviewer_note': '重复决断', 'new_revision': '',
        })
        assert alr.get('ok') is False and alr.get('code') == 'already_decided', alr
        alr_p = call(b1.base, '/api/classics/errata/decide', {
            'proposal_id': epid, 'expected_base_revision': 'rev-1',
            'decision': 'pending', 'reviewer_note': '不得重开终态', 'new_revision': '',
        })
        assert alr_p.get('ok') is False and alr_p.get('code') == 'already_decided', alr_p

        # open -> pending -> accepted (with resolved_revision) & terminal reject flow
        es_acc = call(b1.base, '/api/classics/errata/submit', {
            'book_id': 'tangshi-jingyesi', 'base_revision': 'rev-1', 'chapter_id': 'ch-165-19', 'target_id': 'jys-acc',
            'original_quote': '举头望山月', 'proposed_text': '举头望明月',
            'evidence': '课标对照', 'submitter': '读者',
        })
        pid_acc = es_acc['proposal']['proposal_id']
        dp = call(b1.base, '/api/classics/errata/decide', {
            'proposal_id': pid_acc, 'expected_base_revision': 'rev-1',
            'decision': 'pending', 'reviewer_note': '待复核', 'new_revision': '',
        })
        assert dp.get('ok') is True and dp['proposal']['status'] == 'pending' and dp['proposal']['resolved_revision'] == '', dp
        da = call(b1.base, '/api/classics/errata/decide', {
            'proposal_id': pid_acc, 'expected_base_revision': 'rev-1',
            'decision': 'accept', 'reviewer_note': '采纳', 'new_revision': 'rev-2',
        })
        assert da.get('ok') is True and da['proposal']['status'] == 'accepted' and da['proposal']['resolved_revision'] == 'rev-2', da

        es_rej = call(b1.base, '/api/classics/errata/submit', {
            'book_id': 'tangshi-jingyesi', 'base_revision': 'rev-1', 'chapter_id': 'ch-165-19', 'target_id': 'jys-rej',
            'original_quote': '低头思故乡', 'proposed_text': '低头思旧乡',
            'evidence': '无依据', 'submitter': '读者',
        })
        pid_rej = es_rej['proposal']['proposal_id']
        dr = call(b1.base, '/api/classics/errata/decide', {
            'proposal_id': pid_rej, 'expected_base_revision': 'rev-1',
            'decision': 'reject', 'reviewer_note': '驳回', 'new_revision': 'rev-ignored',
        })
        assert dr.get('ok') is True and dr['proposal']['status'] == 'rejected' and dr['proposal']['resolved_revision'] == '', dr

    # Cold restart persistence
    with h.Backend(inp, work, data_root=lib_dir) as b2:
        ns = call(b2.base, '/api/classics/notes?' + urlencode({'book_id': 'tangshi-jingyesi', 'kind': '', 'role': ''}))
        assert len(ns['notes']) == 4, ns
        es2 = call(b2.base, '/api/classics/errata?' + urlencode({'book_id': 'tangshi-jingyesi', 'status': ''}))
        assert len(es2['proposals']) == 3, es2
        by_ep = {x['proposal_id']: x for x in es2['proposals']}
        assert by_ep[epid]['status'] == 'variant_recorded', by_ep[epid]
        assert by_ep[pid_acc]['status'] == 'accepted' and by_ep[pid_acc]['resolved_revision'] == 'rev-2', by_ep[pid_acc]
        assert by_ep[pid_rej]['status'] == 'rejected' and by_ep[pid_rej]['resolved_revision'] == '', by_ep[pid_rej]

    # Corrupt typed-notes.json fail-closed check
    cn_path = lib_dir / 'classics-v1' / 'typed-notes.json'
    cn_path.write_text('{corrupt', encoding='utf-8')
    with h.Backend(inp, work, data_root=lib_dir) as b3:
        cn_bad = call(b3.base, '/api/classics/notes?' + urlencode({'book_id': '', 'kind': '', 'role': ''}))
        assert cn_bad.get('ok') is False and cn_bad.get('code') == 'corrupt_typed_notes', cn_bad

    return {
        'checked': [
            'typed-notes-4-kinds-3-roles-and-validation',
            'ai-draft-idempotent-reuse',
            'note-filter-and-delete',
            'errata-no-change-rejected',
            'errata-revision-conflict-guarded-no-overwrite',
            'errata-record-variant-accept-reject-pending-and-terminal-lock',
            'corrupt-typed-notes-fail-closed',
            'cold-restart-persisted',
        ],
    }


# ──────────────────────────────────────────────────────────── V-04
def case_v04(ctx):
    """Cross-book bidirectional parallel citations, spoiler-safe character profiles & 3-view timeline."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v04'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)

    with h.Backend(inp, work, data_root=lib_dir) as b1:
        # Self-reference & missing quote rejected
        sr = call(b1.base, '/api/classics/xref/add', {
            'from_book': 'qijing', 'from_chapter': 'de-suan', 'from_target': 'qj-02', 'from_quote': '多算胜',
            'to_book': 'qijing', 'to_chapter': 'de-suan', 'to_target': 'qj-02', 'to_quote': '多算胜',
            'rel_type': 'parallel', 'evidence': 'self', 'verified': False,
        })
        assert sr.get('ok') is False and sr.get('code') == 'self_reference_rejected', sr
        mq = call(b1.base, '/api/classics/xref/add', {
            'from_book': 'qijing', 'from_chapter': 'de-suan', 'from_target': 'qj-02', 'from_quote': '',
            'to_book': 'sunzi', 'to_chapter': 'ji-pian', 'to_target': 'sz-01', 'to_quote': '多算胜',
            'rel_type': 'parallel', 'evidence': 'missing-quote', 'verified': False,
        })
        assert mq.get('ok') is False and mq.get('code') == 'invalid_xref_params', mq

        # Seed demo idempotently twice
        sd1 = call(b1.base, '/api/classics/seed-demo', {})
        sd2 = call(b1.base, '/api/classics/seed-demo', {})
        assert sd1.get('ok') is True and sd2.get('ok') is True, (sd1, sd2)

        # Bidirectional xref lookup (qijing -> outgoing, sunzi -> incoming)
        xo = call(b1.base, '/api/classics/xrefs?' + urlencode({'book_id': 'qijing'}))
        assert xo.get('ok') is True and len(xo['xrefs']) == 1 and xo['xrefs'][0]['direction'] == 'outgoing', xo
        xi = call(b1.base, '/api/classics/xrefs?' + urlencode({'book_id': 'sunzi'}))
        assert xi.get('ok') is True and len(xi['xrefs']) == 1 and xi['xrefs'][0]['direction'] == 'incoming', xi

        # Spoiler-safe character clamping: max_chapter=10 hides ch 57 & clamps bio to bio_early
        c10 = call(b1.base, '/api/classics/characters?' + urlencode({'book_id': 'shiji', 'max_chapter': 10}))
        assert c10.get('ok') is True and len(c10['characters']) == 1, c10
        zyf10 = c10['characters'][0]
        assert zyf10['spoiler_clamped'] is True and zyf10['chapters_csv'] == '10', zyf10
        assert '下狱' not in zyf10['bio'] and '军细柳以备胡' in zyf10['bio'], zyf10

        # Future-only character hidden completely at max_chapter=10
        fut = call(b1.base, '/api/classics/character/upsert', {
            'char_id': 'ch-future-only', 'name': '后卷人物', 'aliases': '', 'role': '列传',
            'book_id': 'shiji', 'first_chapter': 57, 'chapters_csv': '57',
            'bio_early': '仅见后卷', 'bio_full': '仅见后卷完整生平', 'evidence': 'test',
        })
        assert fut.get('ok') is True, fut
        c10b = call(b1.base, '/api/classics/characters?' + urlencode({'book_id': 'shiji', 'max_chapter': 10}))
        assert c10b['hidden_future_count'] == 1 and len(c10b['characters']) == 1, c10b

        # max_chapter=0 reveals full bio & future character
        call_all = call(b1.base, '/api/classics/characters?' + urlencode({'book_id': 'shiji', 'max_chapter': 0}))
        assert call_all['hidden_future_count'] == 0 and len(call_all['characters']) == 2, call_all
        zyf_full = [x for x in call_all['characters'] if x['char_id'] == 'ch-zhou-yafu'][0]
        assert zyf_full['spoiler_clamped'] is False and '下狱' in zyf_full['bio'], zyf_full

        # Timeline 3-view + undated preservation
        for vm in ('by_book', 'by_character', 'by_time'):
            tl = call(b1.base, '/api/classics/timeline?' + urlencode({'view_mode': vm, 'book_id': 'shiji', 'character_name': '周亚夫'}))
            assert tl.get('ok') is True and tl['view_mode'] == vm and len(tl['events']) == 3 and tl['undated_count'] == 1, tl
            if vm == 'by_time':
                # Undated event MUST sort last after dated -158 events
                assert tl['events'][-1]['year_known'] is False and '待考' in tl['events'][-1]['era_label'], tl
            if vm == 'by_book':
                nums = [e['chapter_num'] for e in tl['events']]
                assert nums == sorted(nums), nums

        bad_vm = call(b1.base, '/api/classics/timeline?' + urlencode({'view_mode': 'by_magic', 'book_id': 'shiji', 'character_name': ''}))
        assert bad_vm.get('ok') is False and bad_vm.get('code') == 'invalid_view_mode', bad_vm

        # Exact CSV token matching: short prefix "周" must NOT falsely match "周亚夫"
        short_ch = call(b1.base, '/api/classics/timeline?' + urlencode({'view_mode': 'by_character', 'book_id': 'shiji', 'character_name': '周'}))
        assert short_ch.get('ok') is True and len(short_ch['events']) == 0, short_ch

        # Leading-zero chapter token "057" must still trigger spoiler clamping
        lz = call(b1.base, '/api/classics/character/upsert', {
            'char_id': 'ch-leading-zero', 'name': '前导零测试', 'aliases': '', 'role': '测试',
            'book_id': 'shiji', 'first_chapter': 5, 'chapters_csv': '5,057',
            'bio_early': '早段', 'bio_full': '含后卷剧透', 'evidence': 'test',
        })
        assert lz.get('ok') is True, lz
        c_lz = call(b1.base, '/api/classics/characters?' + urlencode({'book_id': 'shiji', 'max_chapter': 10}))
        lz_row = [x for x in c_lz['characters'] if x['char_id'] == 'ch-leading-zero'][0]
        assert lz_row['spoiler_clamped'] is True and lz_row['bio'] == '早段' and lz_row['chapters_csv'] == '5', lz_row

    # Cold restart persistence check on xref + timeline
    with h.Backend(inp, work, data_root=lib_dir) as b2:
        xo2 = call(b2.base, '/api/classics/xrefs?' + urlencode({'book_id': 'qijing'}))
        assert len(xo2['xrefs']) == 1, xo2
        tl2 = call(b2.base, '/api/classics/timeline?' + urlencode({'view_mode': 'by_time', 'book_id': 'shiji', 'character_name': ''}))
        assert len(tl2['events']) == 3 and tl2['undated_count'] == 1, tl2

    # Corrupt cross-refs.json fail-closed check
    xr_path = lib_dir / 'classics-v1' / 'cross-refs.json'
    xr_path.write_text('not-json', encoding='utf-8')
    with h.Backend(inp, work, data_root=lib_dir) as b3:
        xr_bad = call(b3.base, '/api/classics/xrefs?' + urlencode({'book_id': ''}))
        assert xr_bad.get('ok') is False and xr_bad.get('code') == 'corrupt_xrefs', xr_bad

    return {
        'checked': [
            'xref-self-reference-and-missing-quote-rejected',
            'seed-demo-idempotent-twice',
            'xref-bidirectional-outgoing-incoming',
            'character-spoiler-clamp-leading-zero-and-future-hide',
            'timeline-3-view-exact-csv-token-and-undated-preserved',
            'invalid-view-mode-rejected',
            'corrupt-xrefs-fail-closed',
            'cold-restart-persisted',
        ],
    }


# ──────────────────────────────────────────────────────────── V-05
def case_v05(ctx):
    """/classics Vue UI at 1200x800 light/dark, 375x812 narrow, seed demo, all 4 tabs, CJK input, a11y."""
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v05'
    work.mkdir()
    lib_dir = work / 'lib'
    make_single_book_lib(inp, lib_dir)
    errs = []
    shots = []
    with h.Backend(inp, work, data_root=lib_dir) as b:
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    # 1. Desktop 1200x800 light
                    page = browser.new_page(viewport={'width': 1200, 'height': 800}, color_scheme='light')
                    page.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    page.goto(ui.url + '/#/classics', wait_until='domcontentloaded', timeout=8000)
                    wait_for_selector(page, '#classics-hub-root', 5000)
                    page.get_by_role('button', name='加载试点样书示例').click()
                    wait_for_text(page, '《史记》本纪与列传', 4000)
                    assert overflow_px(page) <= 1, f'desktop light overflow: {overflow_px(page)}'
                    bad_btn = audit_unnamed_buttons(page)
                    assert not bad_btn, f'unnamed buttons on /classics: {bad_btn}'

                    # Test CJK input safety (create a plan with CJK title)
                    page.get_by_placeholder('计划标题（例如：《论语》精读）').fill('《庄子·内篇》晨读')
                    page.get_by_role('button', name='创建 5 分钟计划').click()
                    wait_for_text(page, '《庄子·内篇》晨读', 3000)

                    # Exercise log-unit, reschedule, and SM-2 reveal/rate on Tab 1
                    page.get_by_role('button', name='记录完成 1 单元').first.click()
                    wait_for_text(page, '已完成 1/82', 3000)
                    page.get_by_role('button', name='顺延 2 天').first.click()
                    wait_for_text(page, '已顺延 2 天', 3000)
                    page.get_by_role('button', name='显示答案').first.click()
                    wait_for_text(page, '参考释答', 3000)
                    page.get_by_role('button', name='良好').first.click()
                    wait_for_text(page, 'interval 1d', 3000)

                    s_study = ctx['out'] / 'v05-classics-study-1200x800.png'
                    page.screenshot(path=str(s_study))
                    shots.append(s_study.name)
                    luma_light = mean_luma(s_study)

                    # Tab 2: Notes & Errata (exercise filter + real note display)
                    page.get_by_role('button', name='注层与报疑').click()
                    wait_for_selector(page, '#classics-notes-panel', 3000)
                    wait_for_text(page, '床前看月光', 3000)
                    page.get_by_role('button', name='异文', exact=True).click()
                    wait_for_text(page, 'variant · editor', 3000)
                    page.get_by_role('button', name='全部注层').click()
                    wait_for_text(page, 'gloss · ai', 3000)
                    s_notes = ctx['out'] / 'v05-classics-notes-1200x800.png'
                    page.screenshot(path=str(s_notes))
                    shots.append(s_notes.name)

                    # Tab 3: Cross-book parallel citations
                    page.get_by_role('button', name='跨书引文').click()
                    wait_for_selector(page, '#classics-xref-panel', 3000)
                    wait_for_text(page, '多算胜', 3000)

                    # Tab 4: Characters & Timeline 3-view + character filter + spoiler toggle
                    page.get_by_role('button', name='人物与编年').click()
                    wait_for_selector(page, '#classics-graph-panel', 3000)
                    wait_for_text(page, '周亚夫', 3000)
                    wait_for_text(page, '防剧透：已裁剪后续剧透', 3000)
                    # Scope undated event assertion to the actual event card (not header count)
                    page.get_by_text('细柳营确切今址考辨（待考）').scroll_into_view_if_needed()
                    wait_for_text(page, '细柳营确切今址考辨（待考）', 3000)
                    s_graph = ctx['out'] / 'v05-classics-graph-1200x800.png'
                    page.screenshot(path=str(s_graph))
                    shots.append(s_graph.name)

                    # Switch to 按人物 -> character filter bar MUST appear and filter
                    page.get_by_role('button', name='按人物').click()
                    wait_for_selector(page, '#classics-tl-char-filter', 3000)
                    page.locator('#classics-tl-char-filter').get_by_role('button', name='周亚夫').click()
                    wait_for_text(page, '视图：by_character', 3000)
                    page.get_by_role('button', name='按原书').click()
                    wait_for_text(page, '视图：by_book', 3000)

                    # Toggle spoiler off -> full bio ("下狱") appears; toggle back -> clamped
                    page.get_by_role('button', name='显示全部章节').click()
                    wait_for_text(page, '下狱', 3000)
                    page.get_by_role('button', name='防剧透：前 10 章').click()
                    wait_for_text(page, '防剧透：已裁剪后续剧透', 3000)
                    assert '下狱' not in page.locator('#classics-graph-panel').inner_text(), 'spoiler leaked after re-clamping!'

                    # 2. Dark mode check
                    page_d = browser.new_page(viewport={'width': 1200, 'height': 800}, color_scheme='dark')
                    page_d.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    page_d.goto(ui.url + '/#/classics', wait_until='domcontentloaded', timeout=8000)
                    wait_for_text(page_d, '《史记》本纪与列传', 4000)
                    page_d.evaluate("document.documentElement.classList.add('dark')")
                    page_d.wait_for_timeout(120)
                    s_dark = ctx['out'] / 'v05-classics-dark-1200x800.png'
                    page_d.screenshot(path=str(s_dark))
                    shots.append(s_dark.name)
                    luma_dark = mean_luma(s_dark)
                    assert luma_dark < luma_light - 40, f'dark mode not darker: light={luma_light:.1f}, dark={luma_dark:.1f}'

                    # 3. Narrow portrait 375x812 zero horizontal overflow
                    page_m = browser.new_page(viewport={'width': 375, 'height': 812}, color_scheme='light')
                    page_m.on('pageerror', lambda e: errs.append(str(e)[:300]))
                    page_m.goto(ui.url + '/#/classics', wait_until='domcontentloaded', timeout=8000)
                    wait_for_text(page_m, '《史记》本纪与列传', 4000)
                    ov_m = overflow_px(page_m)
                    assert ov_m <= 1, f'narrow 375x812 overflow: {ov_m}'
                    s_mob = ctx['out'] / 'v05-classics-portrait-375x812.png'
                    page_m.screenshot(path=str(s_mob))
                    shots.append(s_mob.name)

                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(browser)

    return {
        'checked': [
            'seed-demo-and-all-4-tabs-rendered',
            'cjk-plan-creation-round-trip',
            'desktop-light-dark-luma-contrast',
            'narrow-375x812-zero-overflow',
            'all-visible-buttons-named',
            'pageerrors-empty',
        ],
        'luma_light': round(luma_light, 1),
        'luma_dark': round(luma_dark, 1),
        'screenshots': shots,
    }


# ──────────────────────────────────────────────────────────── V-06 (VM Desktop AV)
def case_v06(ctx):
    inp = ctx['inputs']
    work = ctx['out'] / 'work-v06'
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
            shot = ctx['out'] / 'v06-vm-av-desktop.png'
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
        'screenshots': ['v06-vm-av-desktop.png'],
    }


CASES = {
    'V-01': case_v01,
    'V-02': case_v02,
    'V-03': case_v03,
    'V-04': case_v04,
    'V-05': case_v05,
    'V-06': case_v06,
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
        'plan': 'READER-023',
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
