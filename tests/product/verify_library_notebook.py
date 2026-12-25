#!/usr/bin/env python3
"""READER-018 permanent product verification: library, search, annotations, notebook state, exchange.

Preparation is external: --inputs points at a source-bound delivery manifest
(reading015_harness.Inputs) whose binaries/UI/assets are SHA-256 verified.
This script never builds anything. Each case starts its own isolated Backend
over a fresh copy of the deterministic 1000-book fixture and must finish in
<=10.000 seconds (setup + child work + assertions + cleanup).
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reading015_harness as h
import workspace_fixture as wf
import library_notebook_extra as lnx

CASE_IDS = ['V-01', 'V-01b', 'V-01c', 'V-01d', 'V-01e', 'V-01f', 'V-01g', 'V-01h', 'V-01i', 'V-01j', 'V-01k', 'V-02', 'V-02b', 'V-03', 'V-03b', 'V-03c', 'V-04', 'V-04b', 'V-04c', 'V-04d', 'V-05', 'V-05b', 'V-05c', 'V-05d', 'V-05e', 'V-05f', 'V-06', 'V-06b', 'V-06c', 'V-06d', 'V-06e', 'V-07']


def call(base, path, body=None, method=None, timeout=300):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    req = Request(base + path, data=data, method=method or ('POST' if data is not None else 'GET'),
                  headers={'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=timeout) as r:
            raw = r.read().decode()
    except HTTPError as e:
        raw = e.read().decode()
    v = json.loads(raw)
    while isinstance(v, str) and v and v[0] in '{["':
        try:
            v = json.loads(v)
        except Exception:
            break
    return v


def sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def make_fixture(out):
    """1000-book base + v2 metadata (series 0/2/10, decimals, empty) + reading progress."""
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    wf.generate(out)
    data = out / 'data'
    books = json.loads((data / 'library.json').read_text('utf-8'))['books']
    empty_parsed = {"series": "", "series_index": "", "published": "", "publisher": "",
                    "pages": 0, "words": 0, "language": "", "isbn": "", "description": ""}
    meta = {"version": 2, "books": []}
    series_list = ["", "山雨集", "春", "夏", "秋", "冬"]
    idx_list = ["0", "2", "10", "2.5", ""]
    for i, b in enumerate(books):
        bid = b["book_id"]
        if i % 37 == 0:
            s, ix = "", ""
        else:
            s = series_list[i % 6]
            ix = idx_list[i % 5]
        pub = "" if i % 13 == 0 else f"{1950 + (i % 70):04d}-{1 + i % 12:02d}-{1 + i % 28:02d}"
        pages = 0 if i % 17 == 0 else 100 + i % 900
        words = 0 if i % 19 == 0 else 50000 + (i * 7) % 100000
        override = {"series": s, "series_index": ix, "published": pub, "publisher": "",
                    "pages": pages, "words": words, "language": "", "isbn": "", "description": "",
                    "cover_hidden": (i % 23 == 0)}
        meta["books"].append({"book_id": bid, "parsed": dict(empty_parsed), "override": override,
                              "updated_at": 1710000000 + (i * 37) % 100000})
        b["_series"] = s
        b["_series_index"] = ix
        b["_published"] = pub
        b["_pages"] = pages
        b["_words"] = words
        b["_meta_upd"] = 1710000000 + (i * 37) % 100000
    (data / "library-metadata.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), 'utf-8')
    (out / "fixture-books.json").write_text(json.dumps(books, ensure_ascii=False), 'utf-8')
    rdir = data / "reading"
    rdir.mkdir()
    for i, b in enumerate(books):
        if i % 5 == 0:
            st = {"book_id": b["book_id"], "chapter_number": 1, "paragraph_index": 0,
                  "para_hash": "sig1:1:1", "para_text": "Fixture book.", "font_size": "medium",
                  "line_height": "comfy", "updated_at": 1715000000 + i}
            (rdir / (b["book_id"] + ".json")).write_text(json.dumps(st, ensure_ascii=False, separators=(",", ":")), 'utf-8')
    return out


def prepare_library(ctx, name):
    work = ctx['out'] / ('work-' + name)
    work.mkdir()
    shutil.copytree(ctx['fixture'] / 'data', work / 'library')
    books = json.loads((ctx['fixture'] / 'fixture-books.json').read_text('utf-8'))
    cat = json.loads((ctx['fixture'] / 'data' / 'library-catalog.json').read_text('utf-8'))
    return work, books, cat


def books_infer_meta(books):
    return {b['book_id']: b for b in books}


def md_text(title, series, idx, pages, words):
    return ("---\n"
            f"title: {title}\nauthor: 张三\nseries: {series}\nseries_index: {idx}\n"
            "published: 2020-01-01\npublisher: 测试社\n"
            f"pages: {pages}\nwords: {words}\nlanguage: zh\nisbn: 9780000000000\n"
            "description: T02 样本描述\n---\n# 第一章 星河\n这是 T02 的正文。\n")


def shrink_library(work, keep_ids):
    """Filter a 1000-book fixture copy to keep_ids for fast viewport UI cases."""
    keep = set(keep_ids)
    base = work / 'library'
    for fn, key in (('library.json', 'books'), ('library-catalog.json', 'books'),
                    ('library-metadata.json', 'books')):
        p = base / fn
        d = json.loads(p.read_text('utf-8'))
        if key in d and isinstance(d[key], list):
            d[key] = [x for x in d[key] if x.get('book_id') in keep]
            p.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


# ──────────────────────────────────────────────────────────── V-01
def case_v01(ctx):
    work, books, cat = prepare_library(ctx, 'v01')
    inp = ctx['inputs']
    tags = {e['book_id']: e['tags'] for e in cat['books']}
    status = {e['book_id']: e['status'] for e in cat['books']}
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base

        def sop(obj):
            return call(base, '/api/library/shelves/op', {'payload': json.dumps(obj, ensure_ascii=False)})

        d = call(base, '/api/library/shelves')
        assert d['ok'] and d['version'] == 1 and d['rules'] == [], d
        assert d['prefs']['primary'] == 'title', d['prefs']
        rule = {"op": "and", "children": [
            {"field": "status", "cmp": "eq", "value": "reading"},
            {"op": "or", "children": [
                {"field": "format", "cmp": "eq", "value": "txt"},
                {"field": "tag", "cmp": "contains", "value": "研究"}]}]}
        want = sorted(b_['book_id'] for b_ in books
                      if status[b_['book_id']] == 'reading'
                      and (b_['format'] == 'txt' or any('研究' in t for t in tags[b_['book_id']])))
        r = sop({"op": "preview", "rule": rule, "kind": "rule"})
        assert r.get('ok'), r
        got = r['ids'].split('\n') if r['ids'] else []
        assert sorted(got) == want, (len(got), len(want))
        r = sop({"op": "save_rule", "shelf_id": "", "name": "在读·文本", "kind": "rule",
                 "priority": 3, "rule": rule})
        assert r.get('ok'), r
        d = call(base, '/api/library/shelves')
        assert len(d['rules']) == 1 and d['evaluations'][0]['count'] == len(want), d
        r = sop({"op": "save_rule", "shelf_id": "", "name": "独享", "kind": "exclusive",
                 "priority": 9, "rule": rule})
        assert r.get('ok'), r
        before = sha_file(work / 'library' / 'library-shelves.json')
        for bad in [{"op": "save_rule", "shelf_id": "", "name": "x", "kind": "rule",
                     "priority": 0, "rule": {"op": "and", "children": []}},
                    {"op": "save_rule", "shelf_id": "", "name": "x", "kind": "rule",
                     "priority": 0, "rule": {"field": "bogus", "cmp": "eq", "value": "y"}}]:
            rr = sop(bad)
            assert rr.get('ok') is False, rr
        assert sha_file(work / 'library' / 'library-shelves.json') == before
        gids = [g['group_id'] for g in cat['groups']]
        ga, gb = gids[0], gids[1]
        assert sop({"op": "set_parent", "group_id": ga, "parent_id": gb}).get('ok')
        before = sha_file(work / 'library' / 'library-shelves.json')
        rc = sop({"op": "set_parent", "group_id": gb, "parent_id": ga})
        assert rc.get('ok') is False and 'cycle' in rc.get('error', ''), rc
        assert sha_file(work / 'library' / 'library-shelves.json') == before
        rs = sop({"op": "set_sort", "primary": "series", "secondary": "author",
                  "asc": True, "asc2": True})
        assert rs.get('ok') and rs['prefs']['primary'] == 'series' and rs['prefs']['secondary'] == 'author', rs
        x = call(base, '/api/library/view-extras')
        assert x['ok'] and len(x['meta']) == 1000, len(x.get('meta', {}))
    return {"checked": ["defaults", "nested-rule-preview", "save/eval", "exclusive",
                        "invalid-rule-rejected-no-write", "parent-cycle-rejected-no-write",
                        "set-sort", "view-extras-1000"]}


# ──────────────────────────────────────────────────────────── V-01b
def case_v01b(ctx):
    work, books, cat = prepare_library(ctx, 'v01b')
    inp = ctx['inputs']
    status = {e['book_id']: e['status'] for e in cat['books']}
    keep = ([b_['book_id'] for b_ in books if status[b_['book_id']] == 'reading'][:40] +
            [b_['book_id'] for b_ in books if status[b_['book_id']] != 'reading'][:40])
    shrink_library(work, keep)
    total = sum(1 for bid_ in keep if status[bid_] == 'reading')
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base

        def sop(obj):
            return call(base, '/api/library/shelves/op', {'payload': json.dumps(obj, ensure_ascii=False)})

        rule = {'op': 'or', 'children': [{'field': 'status', 'cmp': 'eq', 'value': 'reading'}]}
        assert total > 0
        a = sop({'op': 'save_rule', 'shelf_id': '', 'name': '独占一', 'kind': 'exclusive', 'priority': 9, 'rule': rule})
        assert a.get('ok'), a
        e2 = sop({'op': 'save_rule', 'shelf_id': '', 'name': '独占二', 'kind': 'exclusive', 'priority': 20, 'rule': rule})
        assert e2.get('ok'), e2
        rc = sop({'op': 'save_rule', 'shelf_id': '', 'name': '常规重叠', 'kind': 'rule', 'priority': 5, 'rule': rule})
        assert rc.get('ok'), rc
        d = call(base, '/api/library/shelves')
        ev = {x['shelf_id']: x for x in d['evaluations']}
        counts = [(x['name'], x['kind'], x['priority'], ev[x['shelf_id']]['count']) for x in d['rules']]
        assert ev[e2['shelf_id']]['count'] == total, counts
        assert ev[a['shelf_id']]['count'] == 0, counts
        assert ev[rc['shelf_id']]['count'] == total, counts
        sets = []
        for x in d['rules']:
            if x['kind'] == 'exclusive':
                sets.append(set((ev[x['shelf_id']]['ids'] or '').split('\n')) - {''})
        assert sum(len(x) for x in sets) == total, counts
        assert len(set().union(*sets)) == total, counts
    return {"checked": ["exclusive-priority-allocation", "lower-exclusive-empty", "regular-rule-overlap",
                        "exclusive-union-no-overlap", "total-match", "total=%d" % total]}


# ──────────────────────────────────────────────────────────── V-01c
def case_v01c(ctx):
    """Vue bookshelf title order equals workspace_fixture.expected oracle on 20 books."""
    work, books, cat = prepare_library(ctx, 'v01c')
    inp = ctx['inputs']
    keep = [b_['book_id'] for b_ in books[:20]]
    shrink_library(work, keep)
    cat_by = {e['book_id']: e for e in cat['books']}
    sel = []
    for b_ in books:
        if b_['book_id'] in set(keep):
            c = cat_by[b_['book_id']]
            d = dict(b_)
            for kk in ('status', 'tags', 'group_ids', 'last_opened_at', 'added_order'):
                if kk in c:
                    d[kk] = c[kk]
            sel.append(d)
    oracle = wf.expected(sel, sort='title', asc=True)
    assert len(oracle) == 20
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        rs = call(base, '/api/library/shelves/op', {'payload': json.dumps(
            {'op': 'set_sort', 'primary': 'title', 'secondary': 'none', 'asc': True, 'asc2': True})})
        assert rs.get('ok'), rs
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                txt = ''
                for _ in range(30):
                    page.wait_for_timeout(250)
                    try:
                        txt = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if '跨书搜索' in txt and '共 20 本' in txt:
                        break
                assert '共 20 本' in txt, txt[:200]
                ids = page.evaluate("Array.from(document.querySelectorAll('[id]')).map(e => e.id)")
                seen = []
                for x in ids:
                    if x in oracle and x not in seen:
                        seen.append(x)
                assert seen == oracle, (seen[:8], oracle[:8], len(seen), len(oracle))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["20-book-title-order-equals-workspace-fixture-oracle", "dom-card-order"]}


# ──────────────────────────────────────────────────────────── V-01d
def case_v01d(ctx):
    """Vue bookshelf order for imported/recent/desc-title equals workspace_fixture.expected."""
    work, books, cat = prepare_library(ctx, 'v01d')
    inp = ctx['inputs']
    keep = [b_['book_id'] for b_ in books[:20]]
    shrink_library(work, keep)
    cat_by = {e['book_id']: e for e in cat['books']}
    sel = []
    for b_ in books:
        if b_['book_id'] in set(keep):
            c = cat_by[b_['book_id']]
            d = dict(b_)
            for kk in ('status', 'tags', 'group_ids', 'last_opened_at', 'added_order'):
                if kk in c:
                    d[kk] = c[kk]
            sel.append(d)
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                for sort, asc in (('imported', True), ('recent', True), ('title', False), ('imported', False), ('recent', False)):
                    rs = call(base, '/api/library/shelves/op', {'payload': json.dumps(
                        {'op': 'set_sort', 'primary': sort, 'secondary': 'none', 'asc': asc, 'asc2': True})})
                    assert rs.get('ok'), rs
                    oracle = wf.expected(sel, sort=sort, asc=asc)
                    page.goto('about:blank')
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                    txt = ''
                    for _ in range(30):
                        page.wait_for_timeout(250)
                        try:
                            txt = page.evaluate("document.body ? document.body.innerText : ''")
                        except Exception:
                            continue
                        if '跨书搜索' in txt and '共 20 本' in txt:
                            break
                    assert '共 20 本' in txt, txt[:200]
                    ids = page.evaluate("Array.from(document.querySelectorAll('[id]')).map(e => e.id)")
                    seen = []
                    for x in ids:
                        if x in oracle and x not in seen:
                            seen.append(x)
                    assert seen == oracle, (sort, asc, seen[:8], oracle[:8], len(seen), len(oracle))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["imported-asc-oracle", "recent-asc-oracle", "title-desc-oracle",
                        "imported-desc-oracle", "recent-desc-oracle"]}


# ──────────────────────────────────────────────────────────── V-01e
def case_v01e(ctx):
    """Vue bookshelf order for author/size/created/format against an independent Python oracle."""
    work, books, cat = prepare_library(ctx, 'v01e')
    inp = ctx['inputs']
    keep = [b_['book_id'] for b_ in books[:20]]
    shrink_library(work, keep)
    keep_set = set(keep)
    sel = [b_ for b_ in books if b_['book_id'] in keep_set]

    def oracle_for(key):
        if key == 'author':
            return [b_['book_id'] for b_ in sorted(sel, key=lambda x: (wf.natural_key(x['author']), x['book_id']))]
        if key == 'size':
            return [b_['book_id'] for b_ in sorted(sel, key=lambda x: (x['size'], x['book_id']))]
        if key == 'created':
            return [b_['book_id'] for b_ in sorted(sel, key=lambda x: (x['created_at'], x['book_id']))]
        if key == 'format':
            return [b_['book_id'] for b_ in sorted(sel, key=lambda x: (x['format'].lower(), x['book_id']))]
        return []

    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                for key in ('author', 'size', 'created', 'format'):
                    rs = call(base, '/api/library/shelves/op', {'payload': json.dumps(
                        {'op': 'set_sort', 'primary': key, 'secondary': 'none', 'asc': True, 'asc2': True})})
                    assert rs.get('ok'), rs
                    oracle = oracle_for(key)
                    page.goto('about:blank')
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                    txt = ''
                    for _ in range(30):
                        page.wait_for_timeout(250)
                        try:
                            txt = page.evaluate("document.body ? document.body.innerText : ''")
                        except Exception:
                            continue
                        if '跨书搜索' in txt and '共 20 本' in txt:
                            break
                    assert '共 20 本' in txt, (key, txt[:200])
                    ids = page.evaluate("Array.from(document.querySelectorAll('[id]')).map(e => e.id)")
                    seen = []
                    for x in ids:
                        if x in oracle and x not in seen:
                            seen.append(x)
                    assert seen == oracle, (key, seen[:8], oracle[:8], len(seen), len(oracle))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["author-asc-oracle", "size-asc-oracle", "created-asc-oracle", "format-asc-oracle"]}


# ──────────────────────────────────────────────────────────── V-01f
def case_v01f(ctx):
    """Vue bookshelf order for series/published/pages with missing-at-end against independent Python oracle."""
    work, books, cat = prepare_library(ctx, 'v01f')
    inp = ctx['inputs']
    keep = [b_['book_id'] for b_ in books[:20]]
    shrink_library(work, keep)
    keep_set = set(keep)
    sel = [b_ for b_ in books if b_['book_id'] in keep_set]

    def sidx_key(text):
        t = (text or '').strip()
        if t == '':
            return 999999999999.999999
        try:
            return float(t)
        except Exception:
            return 999999999999.999999

    def oracle_for(key):
        if key == 'series':
            have = [b_ for b_ in sel if b_.get('_series', '') != '']
            missing = [b_ for b_ in sel if b_.get('_series', '') == '']
            have.sort(key=lambda x: (wf.natural_key(x['_series']), sidx_key(x.get('_series_index', '')), x['book_id']))
            missing.sort(key=lambda x: x['book_id'])
            return [b_['book_id'] for b_ in have] + [b_['book_id'] for b_ in missing]
        if key == 'published':
            have = [b_ for b_ in sel if b_.get('_published', '') != '']
            missing = [b_ for b_ in sel if b_.get('_published', '') == '']
            have.sort(key=lambda x: (x['_published'].lower(), x['book_id']))
            missing.sort(key=lambda x: x['book_id'])
            return [b_['book_id'] for b_ in have] + [b_['book_id'] for b_ in missing]
        if key == 'pages':
            have = [b_ for b_ in sel if b_.get('_pages', 0) > 0]
            missing = [b_ for b_ in sel if b_.get('_pages', 0) <= 0]
            have.sort(key=lambda x: (x['_pages'], x['book_id']))
            missing.sort(key=lambda x: x['book_id'])
            return [b_['book_id'] for b_ in have] + [b_['book_id'] for b_ in missing]
        return []

    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                for key in ('series', 'published', 'pages'):
                    rs = call(base, '/api/library/shelves/op', {'payload': json.dumps(
                        {'op': 'set_sort', 'primary': key, 'secondary': 'none', 'asc': True, 'asc2': True})})
                    assert rs.get('ok'), rs
                    oracle = oracle_for(key)
                    page.goto('about:blank')
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                    txt = ''
                    for _ in range(30):
                        page.wait_for_timeout(250)
                        try:
                            txt = page.evaluate("document.body ? document.body.innerText : ''")
                        except Exception:
                            continue
                        if '跨书搜索' in txt and '共 20 本' in txt:
                            break
                    assert '共 20 本' in txt, (key, txt[:200])
                    ids = page.evaluate("Array.from(document.querySelectorAll('[id]')).map(e => e.id)")
                    seen = []
                    for x in ids:
                        if x in oracle and x not in seen:
                            seen.append(x)
                    assert seen == oracle, (key, seen[:8], oracle[:8], len(seen), len(oracle))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["series-asc-oracle-missing-last", "published-asc-oracle-missing-last", "pages-asc-oracle-missing-last"]}


# ──────────────────────────────────────────────────────────── V-01g
def case_v01g(ctx):
    """Vue bookshelf order for updated/progress/time_remaining against independent Python oracle."""
    work, books, cat = prepare_library(ctx, 'v01g')
    inp = ctx['inputs']
    keep = [b_['book_id'] for b_ in books[:20]]
    shrink_library(work, keep)
    keep_set = set(keep)
    sel = [b_ for b_ in books if b_['book_id'] in keep_set]
    cat_by = {e['book_id']: e for e in cat['books']}
    rd = work / 'library' / 'reading'
    reading = {}
    for b_ in sel:
        f = rd / (b_['book_id'] + '.json')
        if f.is_file():
            r = json.loads(f.read_text('utf-8'))
            reading[b_['book_id']] = r

    def vals_for(key):
        vals = {}
        missing = []
        for b_ in sel:
            bid = b_['book_id']
            if key == 'updated':
                upd = max(b_.get('_meta_upd', 0), b_.get('created_at', 0),
                          cat_by[bid].get('last_opened_at', 0))
                if bid in reading:
                    upd = max(upd, reading[bid].get('updated_at', 0))
                vals[bid] = upd
            elif key == 'progress':
                if bid in reading and b_.get('chapter_count', 0) > 0:
                    prog = int(reading[bid].get('chapter_number', 0)) * 100 // int(b_['chapter_count'])
                    prog = max(0, min(100, prog))
                else:
                    prog = 0
                vals[bid] = prog
            elif key == 'time_remaining':
                words = int(b_.get('_words', 0))
                if words <= 0:
                    missing.append(bid)
                    continue
                prog = 0
                if bid in reading and b_.get('chapter_count', 0) > 0:
                    prog = int(reading[bid].get('chapter_number', 0)) * 100 // int(b_['chapter_count'])
                vals[bid] = words if prog <= 0 else words * (100 - prog) // 100
        have = sorted(vals, key=lambda x: (vals[x], x))
        missing.sort()
        return have + missing

    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                for key in ('updated', 'progress', 'time_remaining'):
                    rs = call(base, '/api/library/shelves/op', {'payload': json.dumps(
                        {'op': 'set_sort', 'primary': key, 'secondary': 'none', 'asc': True, 'asc2': True})})
                    assert rs.get('ok'), rs
                    oracle = vals_for(key)
                    page.goto('about:blank')
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                    txt = ''
                    for _ in range(30):
                        page.wait_for_timeout(250)
                        try:
                            txt = page.evaluate("document.body ? document.body.innerText : ''")
                        except Exception:
                            continue
                        if '跨书搜索' in txt and '共 20 本' in txt:
                            break
                    assert '共 20 本' in txt, (key, txt[:200])
                    ids = page.evaluate("Array.from(document.querySelectorAll('[id]')).map(e => e.id)")
                    seen = []
                    for x in ids:
                        if x in oracle and x not in seen:
                            seen.append(x)
                    assert seen == oracle, (key, seen[:8], oracle[:8], len(seen), len(oracle))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["updated-asc-oracle", "progress-asc-oracle", "time-remaining-asc-missing-last"]}


# ──────────────────────────────────────────────────────────── V-01h
def case_v01h(ctx):
    """Vue secondary sort: 10 same-title books ordered by author for asc and desc; secondary=none differs."""
    work, books, cat = prepare_library(ctx, 'v01h')
    inp = ctx['inputs']
    keep = [books[i]['book_id'] for i in range(0, 280, 31)]
    assert len(keep) == 10
    shrink_library(work, keep)
    keep_set = set(keep)
    sel = [b_ for b_ in books if b_['book_id'] in keep_set]
    assert all(b_['title'] == '同名书2' for b_ in sel)

    def ordered(two_keys, desc):
        if two_keys:
            a = sorted(sel, key=lambda x: (wf.natural_key(x['author']), x['book_id']))
        else:
            a = sorted(sel, key=lambda x: x['book_id'])
        ids = [x['book_id'] for x in a]
        return list(reversed(ids)) if desc else ids

    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                scenarios = [('author', True), ('none', True), ('author', False)]
                distinct = {}
                for secondary, asc in scenarios:
                    rs = call(base, '/api/library/shelves/op', {'payload': json.dumps(
                        {'op': 'set_sort', 'primary': 'title', 'secondary': secondary, 'asc': asc, 'asc2': asc})})
                    assert rs.get('ok'), rs
                    oracle = ordered(secondary == 'author', not asc)
                    page.goto('about:blank')
                    page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                    txt = ''
                    for _ in range(30):
                        page.wait_for_timeout(250)
                        try:
                            txt = page.evaluate("document.body ? document.body.innerText : ''")
                        except Exception:
                            continue
                        if '跨书搜索' in txt and '共 10 本' in txt:
                            break
                    assert '共 10 本' in txt, (secondary, asc, txt[:200])
                    ids = page.evaluate("Array.from(document.querySelectorAll('[id]')).map(e => e.id)")
                    seen = []
                    for x in ids:
                        if x in keep_set and x not in seen:
                            seen.append(x)
                    assert seen == oracle, (secondary, asc, seen, oracle)
                    distinct[(secondary, asc)] = tuple(seen)
                assert distinct[('author', True)] != distinct[('none', True)]
                assert distinct[('author', True)] != distinct[('author', False)]
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["same-title-author-asc-oracle", "secondary-none-differs",
                        "same-title-author-desc-oracle"]}


# ──────────────────────────────────────────────────────────── V-01i
def case_v01i(ctx):
    """Batch status reversible; delete -> restore preserves full catalog entry incl tags/groups/overrides; cold restart."""
    work, books, cat = prepare_library(ctx, 'v01i')
    inp = ctx['inputs']
    keep = [b_['book_id'] for b_ in books[:4]]
    shrink_library(work, keep)
    status0 = {e['book_id']: e['status'] for e in cat['books']}
    batch_ids = [b_['book_id'] for b_ in books[:4] if status0[b_['book_id']] == 'unread'][:2]
    assert len(batch_ids) == 2
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        cat0 = call(base, '/api/library/catalog')['catalog']['books']
        by0 = {x['book_id']: x for x in cat0}
        before = {bid: by0[bid] for bid in batch_ids}
        rb = call(base, '/api/library/catalog/books', {'op': 'set_status', 'book_ids_json': json.dumps(batch_ids), 'arg': 'finished'})
        assert rb.get('ok') and all(x.get('ok') for x in rb.get('results', [])), rb
        after = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert all(after[bid]['status'] == 'finished' for bid in batch_ids)
        rv = call(base, '/api/library/catalog/books', {'op': 'set_status', 'book_ids_json': json.dumps(batch_ids), 'arg': 'unread'})
        assert rv.get('ok') and all(x.get('ok') for x in rv.get('results', [])), rv
        reverted = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert all(reverted[bid] == before[bid] for bid in batch_ids), (reverted, before)
        target = batch_ids[0]
        cover_bytes = lnx.make_valid_png_bytes((40, 90, 140), (4, 4))
        cover_src = ctx['out'] / 'v01i-cover.png'
        cover_src.write_bytes(cover_bytes)
        scv = call(base, '/api/library/catalog/cover', {'book_id': target, 'path': str(cover_src), 'op': 'set'})
        assert scv.get('ok') is True, scv
        reverted = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        target_entry = reverted[target]
        assert target_entry.get('cover', '') != '' and target_entry.get('cover_source') == 'user'
        cover_file = work / 'library' / target_entry['cover']
        assert cover_file.is_file() and cover_file.read_bytes() == cover_bytes
        dr = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr.get('ok') is True, dr
        assert target not in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        assert target not in [x['book_id'] for x in call(base, '/api/library/catalog').get('catalog', {}).get('books', [])]
        trash = work / 'library' / 'library-catalog-trash.json'
        assert trash.is_file() and any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
        rr = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr.get('ok') is True, rr
        assert target in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        cat_restored = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert target in cat_restored, cat_restored.keys()
        assert cat_restored[target] == target_entry, (cat_restored.get(target), target_entry)
        assert cover_file.is_file() and cover_file.read_bytes() == cover_bytes
        trash_after = json.loads(trash.read_text('utf-8'))
        assert not any(x['book_id'] == target for x in trash_after.get('books', []))
        # Fault injection: after another DELETE, corrupt catalog; restore must fail BEFORE
        # clearing removed.jsonl / restoring the book, so retry after catalog repair succeeds.
        dr2 = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr2.get('ok') is True, dr2
        catpath = work / 'library' / 'library-catalog.json'
        goodcat = catpath.read_bytes()
        catpath.write_text('{broken', encoding='utf-8')
        rf = call(base, '/api/library/books/' + target + '/restore', {})
        assert rf.get('ok') is False, rf
        assert target not in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        assert any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
        catpath.write_bytes(goodcat)
        rr2 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr2.get('ok') is True, rr2
        assert target in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        cat_retry = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat_retry.get(target) == target_entry, cat_retry.get(target)
        assert cover_file.is_file() and cover_file.read_bytes() == cover_bytes
        assert not any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        assert target in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        cat_cold = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat_cold.get(target) == target_entry
        assert cover_file.is_file() and cover_file.read_bytes() == cover_bytes
        # Fault injection 2: corrupt the trash snapshot; restore must fail before restoring/clearing.
        dr3 = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr3.get('ok') is True, dr3
        goodtrash = trash.read_bytes()
        trash.write_text('{broken', encoding='utf-8')
        rf3 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rf3.get('ok') is False, rf3
        assert target not in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        assert target not in [x['book_id'] for x in call(base, '/api/library/catalog')['catalog']['books']]
        trash.write_bytes(goodtrash)
        rr3 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr3.get('ok') is True, rr3
        cat3 = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat3.get(target) == target_entry
        assert cover_file.is_file() and cover_file.read_bytes() == cover_bytes
        assert not any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
        # Fault injection 3: trash replaced by structurally valid EMPTY snapshot -> pending removed book must NOT restore.
        dr4 = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr4.get('ok') is True, dr4
        goodtrash4 = trash.read_bytes()
        trash.write_text(json.dumps({'version': 1, 'books': []}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        rf4 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rf4.get('ok') is False and 'snapshot missing' in str(rf4).lower(), rf4
        assert target not in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        assert target not in [x['book_id'] for x in call(base, '/api/library/catalog')['catalog']['books']]
        trash.write_bytes(goodtrash4)
        rr4 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr4.get('ok') is True, rr4
        cat4 = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat4.get(target) == target_entry and cover_file.read_bytes() == cover_bytes
        assert not any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
        # Fault injection 4: trash file absent entirely -> pending removed book must NOT restore without snapshot.
        dr5 = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr5.get('ok') is True, dr5
        goodtrash5 = trash.read_bytes()
        trash.unlink()
        rf5 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rf5.get('ok') is False and 'snapshot missing' in str(rf5).lower(), rf5
        assert target not in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        assert target not in [x['book_id'] for x in call(base, '/api/library/catalog')['catalog']['books']]
        trash.write_bytes(goodtrash5)
        rr5 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr5.get('ok') is True, rr5
        cat5 = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat5.get(target) == target_entry and cover_file.read_bytes() == cover_bytes
        assert not any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
        # Fault injection 5: valid removed-log JSON with whitespace/reordered keys is still pending.
        dr6 = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr6.get('ok') is True, dr6
        goodtrash6 = trash.read_bytes()
        trash.write_text('{"version":1,"books":[]}', encoding='utf-8')
        removed_p = work / 'library' / 'removed.jsonl'
        rlines6 = [ln for ln in removed_p.read_text('utf-8').splitlines() if ln.strip()]
        assert len(rlines6) == 1
        rec6 = json.loads(rlines6[0])
        reordered6 = {k: rec6[k] for k in reversed(list(rec6.keys()))}
        spaced6 = json.dumps(reordered6, ensure_ascii=False, separators=(', ', ': '))
        removed_p.write_text(spaced6 + '\n', encoding='utf-8')
        rf6 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rf6.get('ok') is False and 'snapshot missing' in str(rf6).lower(), rf6
        assert target not in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        assert target not in [x['book_id'] for x in call(base, '/api/library/catalog')['catalog']['books']]
        trash.write_bytes(goodtrash6)
        rr7 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr7.get('ok') is True, rr7
        cat6 = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat6.get(target) == target_entry and cover_file.read_bytes() == cover_bytes
        assert not any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
        # Pretty-printed valid trash snapshot must be accepted (shape check strips whitespace).
        dr7 = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr7.get('ok') is True, dr7
        prettytrash = json.dumps(json.loads(trash.read_text('utf-8')), ensure_ascii=False, indent=2)
        trash.write_text(prettytrash + '\n', encoding='utf-8')
        rr8 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr8.get('ok') is True, rr8
        cat7 = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat7.get(target) == target_entry and cover_file.read_bytes() == cover_bytes
        assert not any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
        # Fault injection 6: syntactically valid but schema-incomplete entry (missing cover/fields).
        dr8 = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr8.get('ok') is True, dr8
        goodtrash8 = trash.read_bytes()
        badentry = json.dumps({'version': 1, 'books': [{'book_id': target}]}, ensure_ascii=False, separators=(',', ':'))
        trash.write_text(badentry, encoding='utf-8')
        rf7 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rf7.get('ok') is False and 'snapshot invalid' in str(rf7).lower(), rf7
        assert target not in [x['book_id'] for x in call(base, '/api/library/books').get('books', [])]
        assert target not in [x['book_id'] for x in call(base, '/api/library/catalog')['catalog']['books']]
        assert target in (work / 'library' / 'removed.jsonl').read_text('utf-8')
        trash.write_bytes(goodtrash8)
        rr9 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr9.get('ok') is True, rr9
        cat8 = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat8.get(target) == target_entry and cover_file.read_bytes() == cover_bytes
        assert not any(x['book_id'] == target for x in json.loads(trash.read_text('utf-8'))['books'])
        # R7-1 regression: API accepts advanced prefs; valid snapshot must restore under them too.
        pr = call(base, '/api/library/catalog/prefs', {
            'view_mode': 'grid', 'sort_by': 'author', 'asc': True, 'filter_status': 'all',
            'filter_format': 'pdf', 'filter_group': '', 'query': ''})
        assert pr.get('ok') is True, pr
        catpref = call(base, '/api/library/catalog')['catalog']
        assert catpref['prefs']['sort_by'] == 'author' and catpref['prefs']['filter_format'] == 'pdf', catpref['prefs']
        dr9 = call(base, '/api/library/books/' + target, method='DELETE')
        assert dr9.get('ok') is True, dr9
        rr10 = call(base, '/api/library/books/' + target + '/restore', {})
        assert rr10.get('ok') is True, rr10
        cat9 = {x['book_id']: x for x in call(base, '/api/library/catalog')['catalog']['books']}
        assert cat9.get(target) == target_entry and cover_file.read_bytes() == cover_bytes
        post_prefs = call(base, '/api/library/catalog')['catalog']['prefs']
        assert post_prefs['sort_by'] == 'author' and post_prefs['filter_format'] == 'pdf', post_prefs
        badpref = call(base, '/api/library/catalog/prefs', {
            'view_mode': 'grid', 'sort_by': 'unknown_sort', 'asc': True, 'filter_status': 'all',
            'filter_format': 'pdf', 'filter_group': '', 'query': ''})
        assert badpref.get('ok') is False, badpref
        afterbad = call(base, '/api/library/catalog')['catalog']['prefs']
        assert afterbad['sort_by'] == 'author' and afterbad['filter_format'] == 'pdf', afterbad
    return {"checked": ["bulk-set-status-two-books", "compensating-revert-restores-original-status",
                        "remove-hides-book-and-catalog", "catalog-trash-snapshot-present",
                        "restore-returns-book", "restore-exact-catalog-entry-tags-groups-status-order",
                        "restore-cover-bytes-preserved", "trash-entry-cleared",
                        "fault-invalid-catalog-restore-fails-before-side-effects",
                        "retry-after-catalog-repair-restores-entry-cover",
                        "fault-invalid-trash-restore-fails-before-side-effects",
                        "retry-after-trash-repair-restores-entry-cover",
                        "fault-empty-snapshot-missing-target-refused",
                        "retry-after-empty-snapshot-repair-restores",
                        "fault-missing-trash-file-refused",
                        "retry-after-missing-trash-repair-restores",
                        "whitespace-reordered-removed-log-pending-detected",
                        "retry-with-reordered-removed-log-restores",
                        "pretty-trash-snapshot-restore-success",
                        "fault-schema-incomplete-snapshot-entry-refused",
                        "retry-after-schema-incomplete-snapshot-repair-restores",
                        "advanced-prefs-restore-success",
                        "invalid-prefs-api-rejected-prefs-unchanged",
                        "cold-restart-entry-and-cover-persisted"]}


# ──────────────────────────────────────────────────────────── V-01j
def case_v01j(ctx):
    """Vue selection stays across pages: select-all 49, go page 2, batch mark reading -> catalog 49 reading."""
    work, books, cat = prepare_library(ctx, 'v01j')
    inp = ctx['inputs']
    keep = [b_['book_id'] for b_ in books[:49]]
    shrink_library(work, keep)
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 900})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                txt = ''
                for _ in range(30):
                    page.wait_for_timeout(250)
                    try:
                        txt = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if '跨书搜索' in txt and '共 49 本' in txt:
                        break
                assert '共 49 本' in txt, txt[:400]
                assert '第 1 / 2 页' in txt, [l for l in txt.split('\n') if '页' in l][:4]
                page.get_by_role('button', name='选择', exact=True).first.click()
                for _ in range(15):
                    page.wait_for_timeout(200)
                    if '已选 0 本' in page.evaluate("document.body.innerText"):
                        break
                page.get_by_role('button', name='全选当前结果', exact=True).first.click()
                txt = ''
                for _ in range(20):
                    page.wait_for_timeout(200)
                    txt = page.evaluate("document.body.innerText")
                    if '已选 49 本' in txt:
                        break
                assert '已选 49 本' in txt, txt[:500]
                page.get_by_role('button', name='下一页', exact=True).first.click()
                for _ in range(20):
                    page.wait_for_timeout(250)
                    txt = page.evaluate("document.body.innerText")
                    if '第 2 / 2 页' in txt:
                        break
                assert '第 2 / 2 页' in txt and '已选 49 本' in txt, txt[:600]
                page.get_by_role('button', name='标为在读', exact=True).first.click()
                for _ in range(20):
                    page.wait_for_timeout(200)
                    txt = page.evaluate("document.body.innerText")
                    if '确认对 49 本书执行：标为在读' in txt:
                        break
                assert '确认对 49 本书执行：标为在读' in txt, txt[:600]
                page.get_by_role('button', name='确认操作', exact=True).first.click()
                cur = []
                for _ in range(30):
                    page.wait_for_timeout(250)
                    cur = call(base, '/api/library/catalog')['catalog']['books']
                    if len([x for x in cur if x.get('status') == 'reading']) == 49:
                        break
                assert len([x for x in cur if x.get('status') == 'reading']) == 49, [x.get('status') for x in cur][:10]
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["49-books-two-pages", "select-all-49", "selection-persists-page2",
                        "batch-confirm-49", "catalog-49-reading"]}


# ──────────────────────────────────────────────────────────── V-02
def case_v02(ctx):
    work, books, _ = prepare_library(ctx, 'v02')
    inp = ctx['inputs']
    s1 = ctx['out'] / 'v02-sample1.md'
    s2 = ctx['out'] / 'v02-sample2.md'
    s1.write_text(md_text('T02 元数据样本', '星河', '2.5', 321, 64000), encoding='utf-8')
    s2.write_text(md_text('T02 元数据样本二', '云海', '0', 12, 1000), encoding='utf-8')
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        r = call(base, '/api/library/import', {'path': str(s1), 'author': '', 'force': False})
        assert r.get('code') == 'ok', r
        b1 = r['book_id']
        r2 = call(base, '/api/library/import', {'path': str(s2), 'author': '', 'force': False})
        assert r2.get('code') == 'ok', r2
        b2 = r2['book_id']
        g = call(base, '/api/library/metadata?book_id=' + b1)
        assert g.get('ok') and g['parsed']['series'] == '' and g['effective']['series'] == ''
        rf = call(base, '/api/library/metadata/refresh', {'book_id': b1})
        assert rf.get('ok') and rf['parsed']['series'] == '星河' and rf['parsed']['series_index'] == '2.5'
        assert rf['parsed']['pages'] == 321 and rf['parsed']['words'] == 64000
        assert any(c['field'] == 'series' and c['old'] == '' and c['new'] == '星河' for c in rf['changes'])
        g = call(base, '/api/library/metadata?book_id=' + b1)
        assert g['effective']['series'] == '星河' and g['effective']['series_index'] == '2.5'
        sv = call(base, '/api/library/metadata/save', {'payload': json.dumps({
            "book_id": b1, "series": "人工丛书", "series_index": "0", "published": "",
            "publisher": "", "pages": 0, "words": 0, "language": "", "isbn": "",
            "description": "", "cover_hidden": True})})
        assert sv.get('ok') and sv['effective']['series'] == '人工丛书'
        assert sv['effective']['series_index'] == '0' and sv['effective']['cover_hidden'] is True
        assert sv['parsed']['series'] == '星河'
        vex = call(base, '/api/library/view-extras')
        m = vex['meta'][b1]
        assert m[0] == '人工丛书' and m[6] is True, m
        br = call(base, '/api/library/metadata/batch-refresh', {'payload': json.dumps(
            {"book_ids_json": json.dumps([b1, b2]), "apply": True})})
        assert br.get('ok') and br['count'] == 2, br
        g2 = call(base, '/api/library/metadata?book_id=' + b2)
        assert g2['parsed']['series'] == '云海' and g2['parsed']['series_index'] == '0'
        exp = call(base, '/api/library/books/' + b1 + '/export-original', {})
        assert exp.get('ok'), exp
        outp = Path(exp['path'])
        assert outp.is_file() and exp['bytes'] == outp.stat().st_size
        assert hashlib.sha256(outp.read_bytes()).hexdigest() == exp['sha256']
        g1b = call(base, '/api/library/metadata?book_id=' + b1)
        assert g1b['effective']['series'] == '人工丛书' and g1b['effective']['cover_hidden'] is True, g1b['effective']
        assert g1b['parsed']['series'] == '星河'
        libdoc = json.loads((work / 'library' / 'library.json').read_text('utf-8'))
        rec1 = next(x for x in libdoc['books'] if x.get('book_id') == b1)
        srcp = Path(rec1.get('managed_path', ''))
        assert srcp.is_file(), rec1
        assert hashlib.sha256(srcp.read_bytes()).hexdigest() == exp['sha256']
        mp = work / 'library' / 'library-metadata.json'
        before_meta = mp.read_bytes()
        miss = call(base, '/api/library/metadata/refresh', {'book_id': 'no-such-book'})
        assert miss.get('ok') is False, miss
        assert mp.read_bytes() == before_meta
        mp.write_bytes(b'{not-json')
        badread = call(base, '/api/library/metadata?book_id=' + b1)
        assert badread.get('ok') is False, badread
        badsave = call(base, '/api/library/metadata/save', {'payload': json.dumps({
            "book_id": b1, "series": "x", "series_index": "", "published": "", "publisher": "",
            "pages": 0, "words": 0, "language": "", "isbn": "", "description": "",
            "cover_hidden": False})})
        assert badsave.get('ok') is False, badsave
        assert mp.read_bytes() == b'{not-json'
        mp.write_bytes(before_meta)
        g3 = call(base, '/api/library/metadata?book_id=' + b1)
        assert g3.get('ok') and g3['effective']['series'] == '人工丛书'
    return {"checked": ["md-frontmatter-refresh", "parsed-vs-override", "cover-hidden-view-extras",
                        "batch-refresh", "override-survives-batch-apply", "export-original-sha256",
                        "managed-source-sha-unchanged", "missing-book-refresh-refused-no-write",
                        "corrupt-metadata-read-write-refused-bytes-kept", "restore-after-corrupt"]}


# ──────────────────────────────────────────────────────────── V-03
def case_v03(ctx):
    work, books, _ = prepare_library(ctx, 'v03')
    inp = ctx['inputs']
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base

        def manage(op, **kw):
            p = {"op": op}
            p.update(kw)
            return call(base, '/api/library/search-index/manage', {'payload': json.dumps(p, ensure_ascii=False)})

        def search(q, offset=0, limit=50, match_case=0, book_ids_json=''):
            return call(base, '/api/library/search-all', {'query': q, 'match_case': match_case,
                                                          'offset': offset, 'limit': limit,
                                                          'book_ids_json': book_ids_json})

        r = manage('rebuild')
        assert r.get('ok'), r
        r = manage('step', limit=200)
        assert r.get('ok'), r
        r = manage('cancel')
        assert r.get('ok') and r['state']['building'] is False
        cur = r['state']['cursor']
        r = manage('start')
        assert r['state']['cursor'] == cur and r['state']['building'] is True, r
        guard = 0
        while True:
            r = manage('step', limit=64)
            assert r.get('ok'), r
            guard += 1
            if r['state']['building'] is False or guard > 20:
                break
        st = call(base, '/api/library/search-index/status')
        assert st['counts']['ready'] == 1000 and st['counts']['missing'] == 0, st['counts']
        h1 = search('Fixture book 0001')
        assert h1.get('ok') and h1['total'] >= 1
        h2 = search('original', limit=200)
        assert h2['total'] == 1000 and h2['emitted'] == 200 and h2['next_offset'] == 200
        assert all(x['para_idx'] == 1 for x in h2['results'])
        assert all(x['start'] == 30 and x['end'] == 38 for x in h2['results'])
        h3 = search('original', offset=200, limit=200)
        assert h3['emitted'] == 200 and h3['offset'] == 200
        assert set(x['book_id'] for x in h3['results']).isdisjoint(set(x['book_id'] for x in h2['results']))
        bid = h2['results'][0]['book_id']
        bid2 = h2['results'][1]['book_id']
        flt = json.dumps([bid, bid2])
        h4 = search('original', book_ids_json=flt)
        assert h4['total'] == 2 and sorted(x['book_id'] for x in h4['results']) == sorted([bid, bid2])
        lib_path = work / 'library' / 'library.json'
        original_lib = lib_path.read_text(encoding='utf-8')
        doc = json.loads(original_lib)
        for rec in doc['books']:
            if rec['book_id'] == bid:
                rec['source_hash'] = 'ph1:changed:' + rec['source_hash'][-8:]
                break
        lib_path.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        h5 = search('original', book_ids_json=flt)
        assert h5['total'] == 1 and any(s['book_id'] == bid and s['reason'] == 'stale' for s in h5['skipped'])
        doc2 = json.loads(original_lib)
        doc2['books'] = [r_ for r_ in doc2['books'] if r_['book_id'] != bid]
        lib_path.write_text(json.dumps(doc2, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        h6 = search('original', book_ids_json=flt)
        assert h6['total'] == 1 and all(x['book_id'] != bid for x in h6['results'])
        lib_path.write_text(original_lib, encoding='utf-8')
    return {"checked": ["interrupt-cancel-resume", "1000-ready", "pagination-200-offset",
                        "utf8-byte-positions-30-38", "book-filter-2", "stale-skip",
                        "removed-book-no-leak", "restore"]}


# ──────────────────────────────────────────────────────────── V-03b
def case_v03b(ctx):
    """Vue cross-book search panel: real click result -> reader jump to paragraph, highlighted."""
    work, books, _ = prepare_library(ctx, 'v03b')
    inp = ctx['inputs']
    bid = next(b_['book_id'] for b_ in books if b_['format'] == 'md')
    keep = [bid] + [b_['book_id'] for b_ in books if b_['format'] == 'md' and b_['book_id'] != bid][:2]
    shrink_library(work, keep)
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base

        def manage(op, **kw):
            p = {'op': op}
            p.update(kw)
            return call(base, '/api/library/search-index/manage', {'payload': json.dumps(p, ensure_ascii=False)})

        assert manage('rebuild').get('ok')
        for _ in range(10):
            st = manage('step', limit=64)
            assert st.get('ok'), st
            if st['state']['building'] is False:
                break
        hs = call(base, '/api/library/search-all', {'query': 'original', 'match_case': 0,
                                                     'offset': 0, 'limit': 50, 'book_ids_json': ''})
        assert hs.get('total') == 3 and hs['searched_books'] == 3, hs
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 900})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                txt = ''
                for _ in range(25):
                    page.wait_for_timeout(300)
                    try:
                        txt = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if '共 3 本' in txt and '跨书搜索' in txt:
                        break
                assert '共 3 本' in txt and '跨书搜索' in txt, txt[:200]
                page.get_by_role('button', name='跨书搜索').first.click()
                page.wait_for_timeout(300)
                page.get_by_placeholder('搜索全库原文（子串，≤200 字节）').fill('original')
                page.get_by_role('button', name='搜索', exact=True).first.click()
                txt = ''
                for _ in range(20):
                    page.wait_for_timeout(300)
                    txt = page.evaluate("document.body.innerText")
                    if '命中 3 处' in txt:
                        break
                assert '命中 3 处' in txt, txt[:300]
                target_title = hs['results'][0]['title']
                lines = [l for l in txt.split('\n') if '《' in l]
                assert lines, txt[:300]
                page.get_by_text('《' + target_title + '》', exact=False).first.click()
                txt2 = ''
                for _ in range(50):
                    page.wait_for_timeout(300)
                    try:
                        txt2 = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if '已跳转' in txt2 and '¶' in txt2:
                        break
                assert '/chapter/' in page.url, page.url
                assert '已跳转：第 1 章' in txt2, (target_title, txt2[:300], [l for l in txt2.split('\n') if '已跳转' in l][:3])
                marks = page.evaluate("document.querySelectorAll('.para-marked').length")
                assert marks >= 1, marks
                assert page.evaluate("sessionStorage.getItem('ar-018-search-jump')") in (None, ''), 'jump slot not cleared'
                page.screenshot(path=str(ctx['out'] / 'v03b-search-click-ready.png'))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["search-index-for-3-books", "cross-book-panel-summary-hit-3",
                        "click-result-opens-book-chapter", "landed-para-highlight", "jump-slot-cleared"]}


# ──────────────────────────────────────────────────────────── V-04
def case_v04(ctx):
    work, books, _ = prepare_library(ctx, 'v04')
    inp = ctx['inputs']
    bid = next(b_['book_id'] for b_ in books if b_['format'] == 'md')
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        chap = call(base, '/api/library/chapter?book_id=' + bid + '&number=1')
        q0 = chap['body'].split('\n')[0].strip()[:40]

        def insert(kind, style='', color='', para=0, quote=None):
            rr = call(base, '/api/library/annotations-styled', {
                'book_id': bid, 'op': 'create', 'annotation_id': '', 'kind': kind,
                'chapter_number': 1, 'para_idx': para, 'occurrence': 1,
                'comment': kind + ' 测试', 'tags_json': '[]', 'quote': q0 if quote is None else quote,
                'locator_json': '', 'style': style, 'color': color})
            assert rr.get('ok'), rr
            return rr

        a_b = insert('bookmark', para=-1, quote='')
        a_e = insert('excerpt', 'underline', 'blue')
        a_h = insert('highlight', 'highlight', 'red')
        a_c = insert('comment', quote='original', para=1)
        all1 = call(base, '/api/library/annotations?book_id=' + bid)
        assert len(all1['annotations']) == 4
        ask = call(base, '/api/library/annotations-clear', {'book_id': bid, 'confirm': 0})
        assert ask.get('ok') and ask['would_clear'] == 2 and ask['cleared'] == 0, ask
        all_same = call(base, '/api/library/annotations?book_id=' + bid)
        assert [a['annotation_id'] for a in all_same['annotations']] == [a['annotation_id'] for a in all1['annotations']]
        act = call(base, '/api/library/annotations-clear', {'book_id': bid, 'confirm': 1})
        assert act.get('ok') and act['cleared'] == 2, act
        all2 = call(base, '/api/library/annotations?book_id=' + bid)
        left = all2['annotations']
        assert sorted(a['kind'] for a in left) == ['bookmark', 'excerpt'], left
        ids = [a['annotation_id'] for a in left]
        assert a_b['annotation_id'] in ids and a_e['annotation_id'] in ids
        assert a_h['annotation_id'] not in ids and a_c['annotation_id'] not in ids
        ask2 = call(base, '/api/library/annotations-clear', {'book_id': bid, 'confirm': 0})
        assert ask2['would_clear'] == 0
        # original ID's anchor cannot be moved: an update with another range must keep old anchor
        mus = call(base, '/api/library/annotations-styled', {
            'book_id': bid, 'op': 'update', 'annotation_id': a_e['annotation_id'], 'kind': 'excerpt',
            'chapter_number': 1, 'para_idx': 1, 'occurrence': 1, 'comment': '改范围尝试',
            'tags_json': '[]', 'quote': 'original', 'locator_json': '', 'style': '', 'color': ''})
        ann_mv = call(base, '/api/library/annotations?book_id=' + bid)
        e_rec = next(a for a in ann_mv['annotations'] if a['annotation_id'] == a_e['annotation_id'])
        assert e_rec['quote'] == q0 and e_rec['para_idx'] == 0, e_rec
        # a changed range is a new alternative record with a new id, never re-anchoring the old id
        rep = insert('highlight', 'highlight', 'green', para=1, quote='original')
        assert rep['annotation_id'] != a_e['annotation_id']
        ann_rep = call(base, '/api/library/annotations?book_id=' + bid)
        assert len(ann_rep['annotations']) == 3
        e_rec2 = next(a for a in ann_rep['annotations'] if a['annotation_id'] == a_e['annotation_id'])
        r_rec = next(a for a in ann_rep['annotations'] if a['annotation_id'] == rep['annotation_id'])
        assert e_rec2['quote'] == q0 and e_rec2['para_idx'] == 0
        assert r_rec['quote'] == 'original' and r_rec['para_idx'] == 1
        # a bad range create is rejected and leaves all records untouched (zero write)
        bad = call(base, '/api/library/annotations-styled', {
            'book_id': bid, 'op': 'create', 'annotation_id': '', 'kind': 'highlight',
            'chapter_number': 1, 'para_idx': 0, 'occurrence': 1, 'comment': 'bad',
            'tags_json': '[]', 'quote': 'no-such-quote-xyz', 'locator_json': '', 'style': '', 'color': ''})
        assert bad.get('ok') is False, bad
        ann_after_bad = call(base, '/api/library/annotations?book_id=' + bid)
        assert [a['annotation_id'] for a in ann_after_bad['annotations']] == [a['annotation_id'] for a in ann_rep['annotations']]
    return {"checked": ["excerpt-kind", "clear-count-no-write", "clear-confirm",
                        "bookmark-excerpt-kept", "ids-stable", "no-op-second-clear",
                        "update-does-not-move-original-anchor", "replacement-new-id-distinct",
                        "old-record-anchor-valid-after-replacement", "bad-range-rejected-zero-write"]}


# ──────────────────────────────────────────────────────────── V-04b
def case_v04b(ctx):
    """Vue annotation drawer next/previous live jumps across paragraphs (two annotations)."""
    work, books, _ = prepare_library(ctx, 'v04b')
    inp = ctx['inputs']
    md_books = [b_ for b_ in books if b_['format'] == 'md']
    bid = md_books[0]['book_id']
    keep = [bid] + [b_['book_id'] for b_ in md_books if b_['book_id'] != bid][:2]
    shrink_library(work, keep)
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        for kind, para, quote, comment in (('excerpt', 0, 'Fixture book 0001.', 'first para'),
                                           ('highlight', 1, 'original', 'second para')):
            r = call(base, '/api/library/annotations-styled', {
                'book_id': bid, 'op': 'create', 'annotation_id': '', 'kind': kind,
                'chapter_number': 1, 'para_idx': para, 'occurrence': 1, 'comment': comment,
                'tags_json': '[]', 'quote': quote, 'locator_json': '', 'style': 'highlight',
                'color': 'yellow'})
            assert r.get('ok'), r
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 900})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/book/' + bid + '/chapter/1', wait_until='domcontentloaded', timeout=15000)
                txt = ''
                for _ in range(30):
                    page.wait_for_timeout(250)
                    try:
                        txt = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if 'Fixture book 0001.' in txt and 'A complete' in txt:
                        break
                assert 'A complete' in txt
                def record():
                    for _ in range(25):
                        page.wait_for_timeout(150)
                        t = page.evaluate("document.body.innerText")
                        lines = [l for l in t.split('\n') if '已跳转：' in l or '目标段在本章不存在' in l]
                        if lines:
                            return lines[0]
                    return ''
                page.get_by_role('button', name='注释', exact=True).first.click()
                page.wait_for_timeout(300)
                page.get_by_role('button', name='下一条', exact=True).first.click()
                rec1 = record()
                assert '已跳转：第 1 章 ¶0' in rec1, rec1
                page.get_by_role('button', name='注释', exact=True).first.click()
                page.wait_for_timeout(300)
                page.get_by_role('button', name='下一条', exact=True).first.click()
                rec2 = record()
                assert '已跳转：第 1 章 ¶1' in rec2, rec2
                page.get_by_role('button', name='注释', exact=True).first.click()
                page.wait_for_timeout(300)
                page.get_by_role('button', name='上一条', exact=True).first.click()
                rec3 = record()
                assert '已跳转：第 1 章 ¶0' in rec3, rec3
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["next-jump-para0", "next-jump-para1", "prev-jump-para0", "pageerrors-empty"]}


# ──────────────────────────────────────────────────────────── V-04c
def case_v04c(ctx):
    """Vue range-edit replacement: invalid branch keeps old id; valid new quote creates new id, verifies, withdraws old."""
    work, books, _ = prepare_library(ctx, 'v04c')
    inp = ctx['inputs']
    md_books = [b_ for b_ in books if b_['format'] == 'md']
    bid = md_books[0]['book_id']
    keep = [bid] + [b_['book_id'] for b_ in md_books if b_['book_id'] != bid][:2]
    shrink_library(work, keep)
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        old = call(base, '/api/library/annotations-styled', {
            'book_id': bid, 'op': 'create', 'annotation_id': '', 'kind': 'highlight',
            'chapter_number': 1, 'para_idx': 0, 'occurrence': 1, 'comment': 'range test',
            'tags_json': '[]', 'quote': 'Fixture book 0001.', 'locator_json': '',
            'style': 'highlight', 'color': 'yellow'})
        assert old.get('ok'), old
        old_id = old['annotation_id']
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 900})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/book/' + bid + '/chapter/1', wait_until='domcontentloaded', timeout=15000)
                txt = ''
                for _ in range(40):
                    page.wait_for_timeout(200)
                    try:
                        txt = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if 'Fixture book 0001.' in txt and 'A complete' in txt:
                        break
                assert 'A complete' in txt, txt[:300]
                page.get_by_role('button', name='注释', exact=True).first.click()
                page.wait_for_timeout(300)
                page.get_by_role('button', name='编辑', exact=True).first.click()
                page.wait_for_timeout(250)
                qfield = page.get_by_placeholder('摘录原文')
                assert qfield.count() > 0 and qfield.first.input_value() == 'Fixture book 0001.'
                qfield.first.fill('no-such-quote-xyz')
                page.get_by_role('button', name='另存新范围（替代旧锚）', exact=True).first.click()
                txt = ''
                for _ in range(25):
                    page.wait_for_timeout(200)
                    txt = page.evaluate("document.body.innerText")
                    if '旧锚保留' in txt:
                        break
                assert '旧锚保留' in txt, txt[:400]
                ann = call(base, '/api/library/annotations?book_id=' + bid)
                assert len(ann['annotations']) == 1 and ann['annotations'][0]['annotation_id'] == old_id
                assert ann['annotations'][0]['quote'] == 'Fixture book 0001.'
                qfield.first.fill('Fixture book 0001')
                page.get_by_role('button', name='另存新范围（替代旧锚）', exact=True).first.click()
                txt = ''
                for _ in range(30):
                    page.wait_for_timeout(200)
                    txt = page.evaluate("document.body.innerText")
                    if '已另存新范围' in txt:
                        break
                assert '已另存新范围' in txt, txt[:400]
                ann2 = call(base, '/api/library/annotations?book_id=' + bid)
                assert len(ann2['annotations']) == 1
                new = ann2['annotations'][0]
                assert new['annotation_id'] != old_id and new['quote'] == 'Fixture book 0001'
                assert new.get('comment') == 'range test' and new.get('occurrence') == 1
                assert old_id not in [a['annotation_id'] for a in ann2['annotations']]
                new_id = new['annotation_id']
                # Second replacement moves the range to paragraph 1, quote 'original', via new ch/pi fields.
                page.get_by_role('button', name='编辑', exact=True).first.click()
                page.wait_for_timeout(250)
                chf = page.get_by_placeholder('章')
                pif = page.get_by_placeholder('段')
                assert chf.first.input_value() == '1' and pif.first.input_value() == '0'
                page.get_by_placeholder('摘录原文').first.fill('original')
                pif.first.fill('1')
                page.get_by_role('button', name='另存新范围（替代旧锚）', exact=True).first.click()
                ann3 = {}
                for _ in range(30):
                    page.wait_for_timeout(200)
                    ann3 = call(base, '/api/library/annotations?book_id=' + bid)
                    if len(ann3['annotations']) == 1 and ann3['annotations'][0].get('para_idx') == 1 and ann3['annotations'][0].get('quote') == 'original':
                        break
                assert len(ann3['annotations']) == 1, ann3
                new2 = ann3['annotations'][0]
                assert new2['annotation_id'] not in (old_id, new_id)
                assert new2['quote'] == 'original' and new2.get('para_idx') == 1 and new2.get('chapter_number') == 1
                assert new2.get('comment') == 'range test' and new2.get('occurrence') == 1
                assert page.get_by_placeholder('章').count() == 0
                page.screenshot(path=str(ctx['out'] / 'v04c-range-replaced.png'))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["invalid-new-quote-leaves-old-anchor", "valid-new-quote-creates-new-id",
                        "verify-before-delete", "old-id-withdrawn-new-anchor-survives",
                        "paragraph-move-new-id-survives", "pageerrors-empty"]}


# ──────────────────────────────────────────────────────────── V-05
def case_v05(ctx):
    work, books, _ = prepare_library(ctx, 'v05')
    inp = ctx['inputs']
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        nid = 'note-old-unknown'
        assert call(base, '/api/library/notebook-source/state?note_id=' + nid)['state'] == 'unknown'
        assert call(base, '/api/library/notebook-source/observe', {'note_id': nid, 'has_match': 0})['state'] == 'unknown'
        assert call(base, '/api/library/notebook-source/observe', {'note_id': nid, 'has_match': 1})['state'] == 'linked'
        assert call(base, '/api/library/notebook-source/observe', {'note_id': nid, 'has_match': 0})['state'] == 'deleted'
        assert call(base, '/api/library/notebook-source/observe', {'note_id': nid, 'has_match': 1})['state'] == 'linked'
        did = 'note-direct'
        assert call(base, '/api/library/notebook-source/mark', {'note_id': did, 'state': 'direct'})['state'] == 'direct'
        assert call(base, '/api/library/notebook-source/observe', {'note_id': did, 'has_match': 0})['state'] == 'direct'
        assert (work / 'library' / 'notebook-sources.json').is_file()
    with h.Backend(inp, work, data_root=work / 'library') as b:
        assert call(b.base, '/api/library/notebook-source/state?note_id=' + nid)['state'] == 'linked'
        assert call(b.base, '/api/library/notebook-source/state?note_id=' + did)['state'] == 'direct'
    return {"checked": ["unknown-no-infer", "linked-observed", "deleted-after-prior-link",
                        "relink", "direct-stays", "persist-across-restart"]}


# ──────────────────────────────────────────────────────────── V-05b
def case_v05b(ctx):
    """Live prebuilt Notes service: scoped capture success/denial, list/get, update, cold restart."""
    work, books, _ = prepare_library(ctx, 'v05b')
    inp = ctx['inputs']
    md_books = [b_ for b_ in books if b_['format'] == 'md']
    bid = md_books[0]['book_id']
    bid2 = md_books[1]['book_id']
    cred = hashlib.sha256(b'reader-018-gate-v05b').hexdigest()
    ops = ['capture', 'read', 'list_by_book', 'update', 'receipt', 'tags', 'search', 'import', 'delete', 'restore']

    nd = work / 'notes-data'
    nd.mkdir()
    policy = ctx['out'] / 'v05b-notes-policy.json'
    policy.write_text(json.dumps({'entries': [{'cred': cred, 'principal': 'reader-018-v05b',
                                               'operations': ops, 'book_scopes': ['book:' + bid]}]}), encoding='utf-8')
    nport = h.free_port()
    nbase = 'http://127.0.0.1:%d' % nport
    nenv = dict(os.environ, NOTES_DATA_DIR=str(nd), NOTES_TEST_MODE='1', AUTO_ALLOW_PARTIAL_DB='1',
                NOTES_FP_POLICY=str(policy), AUTO_HTTP_PORT=str(nport), AUTO_HTTP_BASE=nbase)
    logf = open(ctx['out'] / 'v05b-notes.log', 'wb')
    proc = subprocess.Popen([inp['notes']['path']], env=nenv, stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        ready = False
        for _ in range(60):
            try:
                hr = json.loads(urlopen(nbase + '/api/health', timeout=2).read().decode())
                while isinstance(hr, str):
                    hr = json.loads(hr)
                if isinstance(hr, dict) and hr.get('interface') == 'notes.fpack/1':
                    ready = True
                    break
            except Exception:
                pass
            if proc.poll() is not None:
                break
            time.sleep(0.25)
        assert ready, (ctx['out'] / 'v05b-notes.log').read_text('utf-8', 'replace')[-500:]
        env_notes = {'NOTES_DAEMON': nbase, 'NOTES_FP_CRED': cred}
        with h.Backend(inp, work, data_root=work / 'library', **env_notes) as b:
            base = b.base
            cap = call(base, '/api/fp/note/capture', {
                'attempt_id': 'v05b.a1', 'operation_id': 'v05b.cap.1', 'book_id': 'book:' + bid,
                'quote': 'original', 'chapter': 1, 'locator': '', 'text': 'gate live note one',
                'para_ch': 1, 'para_pi': 1})
            assert cap.get('ok') is True, cap
            nid = cap['note']['note_id']
            denied = call(base, '/api/fp/note/capture', {
                'attempt_id': 'v05b.a2', 'operation_id': 'v05b.cap.2', 'book_id': 'book:' + bid2,
                'quote': 'original', 'chapter': 1, 'locator': '', 'text': 'should be denied',
                'para_ch': 1, 'para_pi': 1})
            assert denied.get('ok') is False and denied.get('err_code') == 'permission_denied', denied
            items = call(base, '/api/fp/note/list', {'book_id': 'book:' + bid, 'cursor': 0, 'limit': 100})
            assert items.get('ok') is True and any(x['note_id'] == nid and x['body'] == 'gate live note one' for x in items['items']), items
            upd = call(base, '/api/fp/note/update', {'attempt_id': 'v05b.a3', 'note_id': nid,
                                                     'expected_revision': cap['note']['revision'],
                                                     'text': 'gate live note revised', 'operation_id': 'v05b.upd.1'})
            assert upd.get('ok') is True, upd
            got = call(base, '/api/fp/note/get', {'note_id': nid})
            assert got.get('ok') is True and got['note']['body'] == 'gate live note revised'
            stale = call(base, '/api/fp/note/update', {'attempt_id': 'v05b.a4', 'note_id': nid,
                                                       'expected_revision': 1, 'text': 'stale write must fail',
                                                       'operation_id': 'v05b.upd.2'})
            assert stale.get('ok') is False and stale.get('err_code') == 'revision_conflict', stale
            got_stale = call(base, '/api/fp/note/get', {'note_id': nid})
            assert got_stale.get('ok') is True and got_stale['note']['body'] == 'gate live note revised'
            srch = call(base, '/api/fp/note/search', {'query': 'gate live', 'book_ids_json': '', 'cursor': 0, 'limit': 50})
            assert srch.get('ok') is True and srch.get('total', 0) >= 1, srch
            assert any(it.get('note_id') == nid for it in srch.get('items', [])), srch
            srch_none = call(base, '/api/fp/note/search', {'query': 'no-such-note-text-zz', 'book_ids_json': '', 'cursor': 0, 'limit': 50})
            assert srch_none.get('ok') is True and srch_none.get('total', 0) == 0, srch_none
            srch_denied = call(base, '/api/fp/note/search', {'query': 'gate live', 'book_ids_json': json.dumps([bid2]), 'cursor': 0, 'limit': 50})
            assert srch_denied.get('ok') is False or srch_denied.get('total', 0) == 0, srch_denied
            # leave fenced book-scope: other book read/list remain denied
            l2 = call(base, '/api/fp/note/list', {'book_id': 'book:' + bid2, 'cursor': 0, 'limit': 100})
            assert l2.get('ok') is False or not l2.get('items'), l2
            # Revocation: Notes re-reads policy per request; empty policy must deny search and read.
            orig_policy = policy.read_text('utf-8')
            policy.write_text(json.dumps({'entries': []}), encoding='utf-8')
            revoked = call(base, '/api/fp/note/search', {'query': 'gate live', 'book_ids_json': '', 'cursor': 0, 'limit': 50})
            assert revoked.get('ok') is False and revoked.get('err_code') == 'permission_denied', revoked
            assert 'gate live note revised' not in str(revoked) and nid not in str(revoked), revoked
            revoked_get = call(base, '/api/fp/note/get', {'note_id': nid})
            assert revoked_get.get('ok') is False and revoked_get.get('err_code') == 'permission_denied', revoked_get
            assert 'gate live note revised' not in str(revoked_get) and nid not in str(revoked_get), revoked_get
            revoked_list = call(base, '/api/fp/note/list', {'book_id': 'book:' + bid, 'cursor': 0, 'limit': 100})
            assert revoked_list.get('ok') is False and revoked_list.get('err_code') == 'permission_denied', revoked_list
            assert 'gate live note revised' not in str(revoked_list) and nid not in str(revoked_list), revoked_list
            policy.write_text(orig_policy, encoding='utf-8')
            srch_again = call(base, '/api/fp/note/search', {'query': 'gate live', 'book_ids_json': '', 'cursor': 0, 'limit': 50})
            assert srch_again.get('ok') is True and any(it.get('note_id') == nid for it in srch_again.get('items', [])), srch_again
        # Restart the real Notes service too (not just the Backend) on the same data dir.
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        logf.close()
        nport = h.free_port()
        nbase = 'http://127.0.0.1:%d' % nport
        nenv = dict(os.environ, NOTES_DATA_DIR=str(nd), NOTES_TEST_MODE='1', AUTO_ALLOW_PARTIAL_DB='1',
                    NOTES_FP_POLICY=str(policy), AUTO_HTTP_PORT=str(nport), AUTO_HTTP_BASE=nbase)
        logf = open(ctx['out'] / 'v05b-notes.log', 'ab')
        proc = subprocess.Popen([inp['notes']['path']], env=nenv, stdout=logf, stderr=subprocess.STDOUT,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        ready2 = False
        for _ in range(60):
            try:
                hr = json.loads(urlopen(nbase + '/api/health', timeout=2).read().decode())
                while isinstance(hr, str):
                    hr = json.loads(hr)
                if isinstance(hr, dict) and hr.get('interface') == 'notes.fpack/1':
                    ready2 = True
                    break
            except Exception:
                pass
            if proc.poll() is not None:
                break
            time.sleep(0.25)
        assert ready2, (ctx['out'] / 'v05b-notes.log').read_text('utf-8', 'replace')[-500:]
        env_notes = {'NOTES_DAEMON': nbase, 'NOTES_FP_CRED': cred}
        with h.Backend(inp, work, data_root=work / 'library', **env_notes) as b:
            cold = call(b.base, '/api/fp/note/get', {'note_id': nid})
            assert cold.get('ok') is True and cold['note']['body'] == 'gate live note revised', cold
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        logf.close()
    return {"checked": ["live-notes-health-notes.fpack/1", "scoped-capture-ok", "other-book-capture-permission-denied",
                        "list-by-book-has-live-note", "update-then-get", "other-book-list-empty-or-denied",
                        "backend-cold-restart-note-body-persisted", "notes-service-restart-same-note-body-persisted",
                        "notes-search-authorised-hit", "notes-search-no-hit", "notes-search-other-book-denied",
                        "policy-revocation-denies-search-and-read",
                        "policy-revocation-denies-own-book-list-no-data-leak",
                        "policy-restore-reauthorises-search",
                        "stale-revision-conflict-rejected-body-kept"]}


# ──────────────────────────────────────────────────────────── V-05c
def case_v05c(ctx):
    """Live Notes service + Vue UI: authorized shared-note search shows hit then opens result body."""
    work, books, _ = prepare_library(ctx, 'v05c')
    inp = ctx['inputs']
    bid = next(b_['book_id'] for b_ in books if b_['format'] == 'md')
    shrink_library(work, [bid])
    cred = hashlib.sha256(b'reader-018-gate-v05c').hexdigest()
    ops = ['capture', 'read', 'list_by_book', 'update', 'receipt', 'tags', 'search', 'import', 'delete', 'restore']
    nd = work / 'notes-data'
    nd.mkdir()
    policy = ctx['out'] / 'v05c-notes-policy.json'
    policy.write_text(json.dumps({'entries': [{'cred': cred, 'principal': 'reader-018-v05c',
                                               'operations': ops, 'book_scopes': ['book:' + bid]}]}), encoding='utf-8')
    nport = h.free_port()
    nbase = 'http://127.0.0.1:%d' % nport
    nenv = dict(os.environ, NOTES_DATA_DIR=str(nd), NOTES_TEST_MODE='1', AUTO_ALLOW_PARTIAL_DB='1',
                NOTES_FP_POLICY=str(policy), AUTO_HTTP_PORT=str(nport), AUTO_HTTP_BASE=nbase)
    logf = open(ctx['out'] / 'v05c-notes.log', 'wb')
    proc = subprocess.Popen([inp['notes']['path']], env=nenv, stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        ready = False
        for _ in range(60):
            try:
                hr = json.loads(urlopen(nbase + '/api/health', timeout=2).read().decode())
                while isinstance(hr, str):
                    hr = json.loads(hr)
                if isinstance(hr, dict) and hr.get('interface') == 'notes.fpack/1':
                    ready = True
                    break
            except Exception:
                pass
            if proc.poll() is not None:
                break
            time.sleep(0.25)
        assert ready, (ctx['out'] / 'v05c-notes.log').read_text('utf-8', 'replace')[-500:]
        env_notes = {'NOTES_DAEMON': nbase, 'NOTES_FP_CRED': cred}
        with h.Backend(inp, work, data_root=work / 'library', **env_notes) as b:
            base = b.base
            cap = call(base, '/api/fp/note/capture', {
                'attempt_id': 'v05c.a1', 'operation_id': 'v05c.cap.1', 'book_id': 'book:' + bid,
                'quote': 'original', 'chapter': 1, 'locator': '', 'text': 'gate ui search note',
                'para_ch': 1, 'para_pi': 1})
            assert cap.get('ok') is True, cap
            nid = cap['note']['note_id']
            with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
                ui.httpd.shutdown = lambda: None
                ui.httpd.server_close = lambda: None
                ui.thread.join = lambda *a, **k: None
                pw = h.get_pw()
                browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                             args=['--no-proxy-server', '--disable-background-networking'])
                errs = []
                try:
                    page = browser.new_page(viewport={'width': 1200, 'height': 900})
                    page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                    page.goto(ui.url + '/#/book/' + bid + '/chapter/1', wait_until='domcontentloaded', timeout=15000)
                    txt = ''
                    for _ in range(40):
                        page.wait_for_timeout(250)
                        try:
                            txt = page.evaluate("document.body ? document.body.innerText : ''")
                        except Exception:
                            continue
                        if 'Fixture book 0001.' in txt and '共享笔记' in txt:
                            break
                    assert '共享笔记' in txt, txt[:300]
                    page.get_by_role('button', name='共享笔记', exact=True).first.click()
                    page.wait_for_timeout(400)
                    qfield = page.get_by_placeholder('检索全部笔记…')
                    assert qfield.count() > 0
                    qfield.first.fill('gate ui search')
                    page.get_by_role('button', name='检索', exact=True).first.click()
                    txt = ''
                    for _ in range(25):
                        page.wait_for_timeout(200)
                        txt = page.evaluate("document.body.innerText")
                        if '命中 1 条' in txt:
                            break
                    assert '命中 1 条' in txt, txt[-500:]
                    # Result item is titled by the captured quote ('original'); click to open its edit surface.
                    item = page.get_by_role('button', name='original', exact=True)
                    assert item.count() > 0, txt[:500]
                    item.first.click()
                    page.wait_for_timeout(500)
                    vb = ''
                    for _ in range(20):
                        try:
                            vb = page.get_by_placeholder('FP body').last.input_value()
                        except Exception:
                            vb = ''
                        if vb == 'gate ui search note':
                            break
                        page.wait_for_timeout(200)
                    assert vb == 'gate ui search note', vb
                    page.screenshot(path=str(ctx['out'] / 'v05c-notes-ui-search.png'))
                    # External edit while the editor holds revision 1; local draft autosave must show Conflict.
                    cur = call(base, '/api/fp/note/get', {'note_id': nid})
                    curdoc = cur.get('note', cur)
                    cur_rev = curdoc.get('revision', 1)
                    upd = call(base, '/api/fp/note/update', {
                        'attempt_id': 'v05c.ext1', 'note_id': nid, 'expected_revision': cur_rev,
                        'text': 'external edit: server truth', 'operation_id': 'v05c.ext.1'})
                    assert upd.get('ok') is True, upd
                    page.wait_for_timeout(1600)
                    bodyta = page.get_by_placeholder('FP body').last
                    bodyta.fill('CONFLICT DRAFT keep me')
                    txt = ''
                    for _ in range(40):
                        page.wait_for_timeout(200)
                        txt = page.evaluate("document.body.innerText")
                        if 'Conflict' in txt and 'external edit: server truth' in txt:
                            break
                    assert 'Conflict' in txt and 'external edit: server truth' in txt, txt[-800:]
                    assert bodyta.input_value() == 'CONFLICT DRAFT keep me'
                    page.screenshot(path=str(ctx['out'] / 'v05c-notes-conflict.png'))
                    page.get_by_role('button', name='Rebase', exact=True).first.click()
                    page.wait_for_timeout(500)
                    page.get_by_role('button', name='Submit', exact=True).last.click()
                    resolved = False
                    cur2 = {}
                    for _ in range(30):
                        page.wait_for_timeout(200)
                        cur2 = call(base, '/api/fp/note/get', {'note_id': nid})
                        dd = cur2.get('note', cur2)
                        if dd.get('body') == 'CONFLICT DRAFT keep me':
                            resolved = True
                            break
                    assert resolved, cur2
                    page.screenshot(path=str(ctx['out'] / 'v05c-notes-conflict-resolved.png'))
                    assert not errs, errs[:3]
                finally:
                    h.kill_browser_fast(browser)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        logf.close()
    return {"checked": ["live-notes-v05c-health", "vue-shared-notes-panel", "notes-search-authorised-hit-1",
                        "notes-search-result-click-opens-body", "conflict-visible-server-truth",
                        "rebase-submit-resolves-conflict-note-body", "pageerrors-empty"]}


# ──────────────────────────────────────────────────────────── V-06
def case_v06(ctx):
    work, books, _ = prepare_library(ctx, 'v06')
    inp = ctx['inputs']
    bid = next(b_['book_id'] for b_ in books if b_['format'] == 'md')
    shrink_library(work, [bid])

    def payload(entries):
        return json.dumps({"$format": "readest-annotations", "version": 1, "exportedAt": 1,
                           "book": {"title": "Book 0", "author": "Ada"},
                           "annotations": entries}, ensure_ascii=False)

    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        p = payload([
            {"id": "r1", "type": "annotation", "cfi": "epubcfi(/6/2!/4/2/2)", "text": "original",
             "note": "cross note", "style": "highlight", "color": "red", "createdAt": 1, "updatedAt": 2},
            {"id": "r2", "type": "excerpt", "cfi": "epubcfi(/6/2!/4/2/4)", "text": "Fixture book 0001.",
             "note": "excerpt note", "style": "underline", "color": "blue", "createdAt": 1, "updatedAt": 2}])
        pv = call(base, '/api/library/annotation-exchange/preview', {'book_id': bid, 'payload': p})
        assert pv.get('ok') and pv['count'] == 2 and pv['matched'] == 2
        assert pv['entries'][0]['kind'] == 'highlight' and pv['entries'][1]['kind'] == 'excerpt'
        c0 = pv['entries'][0]['candidates'][0]
        assert (c0['chapter_number'], c0['para_idx'], c0['occurrence']) == (1, 1, 1)
        imp = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': p, 'on_conflict': 'skip'})
        assert imp.get('ok') is True and imp.get('added') == 2, imp
        ann = call(base, '/api/library/annotations?book_id=' + bid)
        assert sorted(a['kind'] for a in ann['annotations']) == ['excerpt', 'highlight']
        ids_first = [a['annotation_id'] for a in ann['annotations']]
        imp_skip = call(base, '/api/library/annotation-exchange/import',
                        {'book_id': bid, 'payload': p, 'on_conflict': 'skip'})
        assert imp_skip.get('ok') is True, imp_skip
        ann_skip = call(base, '/api/library/annotations?book_id=' + bid)
        assert len(ann_skip['annotations']) == 2, len(ann_skip['annotations'])
        assert [a['annotation_id'] for a in ann_skip['annotations']] == ids_first
        imp_rep = call(base, '/api/library/annotation-exchange/import',
                       {'book_id': bid, 'payload': p, 'on_conflict': 'replace'})
        assert imp_rep.get('ok') is True, imp_rep
        ann_rep = call(base, '/api/library/annotations?book_id=' + bid)
        assert len(ann_rep['annotations']) == 2, len(ann_rep['annotations'])
        assert [a['annotation_id'] for a in ann_rep['annotations']] == ids_first
        pc = json.loads(p)
        pc['annotations'][0]['note'] = 'replaced cross note'
        pcs = json.dumps(pc, ensure_ascii=False)
        cs = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': pcs, 'on_conflict': 'skip'})
        assert cs.get('ok') is True and len(cs.get('conflicts', [])) == 1, cs
        ac_skip = call(base, '/api/library/annotations?book_id=' + bid)
        assert any(a['comment'] == 'cross note' for a in ac_skip['annotations'])
        crp = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': pcs, 'on_conflict': 'replace'})
        assert crp.get('ok') is True and crp.get('replaced') == 1, crp
        ac_rep = call(base, '/api/library/annotations?book_id=' + bid)
        assert len(ac_rep['annotations']) == 2 and any(a['comment'] == 'replaced cross note' for a in ac_rep['annotations'])
        wd = json.loads(p)
        wd['book']['title'] = 'Other Book'
        wp = json.dumps(wd, ensure_ascii=False)
        wprev = call(base, '/api/library/annotation-exchange/preview', {'book_id': bid, 'payload': wp})
        assert wprev.get('ok') is False and 'wrong book' in str(wprev).lower(), wprev
        wimp = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': wp, 'on_conflict': 'skip'})
        assert wimp.get('ok') is False and 'wrong book' in str(wimp).lower(), wimp
        assert len(call(base, '/api/library/annotations?book_id=' + bid)['annotations']) == 2
        wd2 = json.loads(p); wd2['book']['title'] = ''
        wprev2 = call(base, '/api/library/annotation-exchange/preview', {'book_id': bid, 'payload': json.dumps(wd2, ensure_ascii=False)})
        assert wprev2.get('ok') is False and 'title missing' in str(wprev2).lower(), wprev2
        wimp2 = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': json.dumps(wd2, ensure_ascii=False), 'on_conflict': 'skip'})
        assert wimp2.get('ok') is False and 'title missing' in str(wimp2).lower(), wimp2
        wd3 = json.loads(p); wd3['book']['author'] = 'Wrong Author'
        wprev3 = call(base, '/api/library/annotation-exchange/preview', {'book_id': bid, 'payload': json.dumps(wd3, ensure_ascii=False)})
        assert wprev3.get('ok') is False and 'author' in str(wprev3).lower(), wprev3
        wimp3 = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': json.dumps(wd3, ensure_ascii=False), 'on_conflict': 'skip'})
        assert wimp3.get('ok') is False and 'author' in str(wimp3).lower(), wimp3
        assert len(call(base, '/api/library/annotations?book_id=' + bid)['annotations']) == 2
        amb = payload([{"id": "x", "type": "annotation", "cfi": "x", "text": "a", "note": "amb"}])
        pa = call(base, '/api/library/annotation-exchange/preview', {'book_id': bid, 'payload': amb})
        assert pa.get('ambiguous', 0) >= 1
        ia = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': amb, 'on_conflict': 'skip'})
        assert ia.get('ok') is False and ia.get('code') == 'manual_required', ia
        assert len(call(base, '/api/library/annotations?book_id=' + bid)['annotations']) == 2
        cand = pa['entries'][0]['candidates'][0]
        choices = json.dumps([{"index": 0, "chapter_number": cand['chapter_number'],
                               "para_idx": cand['para_idx'], "occurrence": cand['occurrence']}])
        mim = call(base, '/api/library/annotation-exchange/import-manual',
                   {'book_id': bid, 'payload': amb, 'on_conflict': 'skip', 'choices_json': choices})
        assert mim.get('ok') is True and mim.get('added') == 1, mim
        ann_m = call(base, '/api/library/annotations?book_id=' + bid)
        assert len(ann_m['annotations']) == 3 and any(a['quote'] == 'a' for a in ann_m['annotations'])
        # Moon+
        def mre(eid, word, note, marker):
            lines = ['', 'Book 0', '/x/book.md', '/x/book.md', '0', '0', '0', str(len(word)),
                     '-28160', '1700000000000', '', note, word, marker, '0', '0']
            return '\n'.join(lines)
        moon = '100\nindent:true\ntrim:true\n' + '\n#\n'.join([mre('m1', 'managed original', '', '1'),
                                                                 mre('m2', 'Fixture book 0001.', 'moon note', '0')])
        pm = call(base, '/api/library/annotation-exchange/preview', {'book_id': bid, 'payload': moon})
        assert pm.get('ok') and pm.get('format') == 'mrexpt' and pm['matched'] == 2, pm
        assert [e['kind'] for e in pm['entries']] == ['excerpt', 'comment']
        im = call(base, '/api/library/annotation-exchange/import', {'book_id': bid, 'payload': moon, 'on_conflict': 'skip'})
        assert im.get('ok') is True, im
        # ReadEra
        lib = {"docs": [{"data": {"doc_format": "MD", "user_title": "Book 0", "doc_authors": "Ada"},
                         "citations": [
                             {"note_uri": "c://u1", "note_body": "original", "note_extra": "readera note", "note_mark": 0},
                             {"note_uri": "c://u2", "note_body": "Fixture book 0001.", "note_extra": "", "note_mark": 3}],
                         "bookmarks": [
                             {"note_uri": "c://u3", "note_body": "managed original", "note_extra": "bm note"}]}]}
        bak = ctx['out'] / 'v06-readera.bak'
        import zipfile
        with zipfile.ZipFile(bak, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('some/book/library.json', json.dumps(lib, ensure_ascii=False))
        pr = call(base, '/api/library/annotation-exchange/preview-file', {'book_id': bid, 'path': str(bak)})
        assert pr.get('ok') and pr.get('format') == 'readera' and pr['matched'] == 3, pr
        assert [e['kind'] for e in pr['entries']] == ['comment', 'excerpt', 'bookmark']
        ir = call(base, '/api/library/annotation-exchange/import-file', {'book_id': bid, 'path': str(bak), 'on_conflict': 'skip'})
        assert ir.get('ok') is True, ir
        before_ids = [a['annotation_id'] for a in call(base, '/api/library/annotations?book_id=' + bid)['annotations']]
        trunc = ctx['out'] / 'v06-truncated.bak'
        trunc.write_bytes(bak.read_bytes()[:20])
        tsha = hashlib.sha256(trunc.read_bytes()).hexdigest()
        tprev = call(base, '/api/library/annotation-exchange/preview-file', {'book_id': bid, 'path': str(trunc)})
        assert tprev.get('ok') is False, tprev
        timp = call(base, '/api/library/annotation-exchange/import-file', {'book_id': bid, 'path': str(trunc), 'on_conflict': 'skip'})
        assert timp.get('ok') is False, timp
        after_ids = [a['annotation_id'] for a in call(base, '/api/library/annotations?book_id=' + bid)['annotations']]
        assert after_ids == before_ids
        assert hashlib.sha256(trunc.read_bytes()).hexdigest() == tsha
    return {"checked": ["readest-preview-import", "reimport-skip-and-replace-idempotent",
                        "wrong-book-preview-import-refused", "conflict-replace",
                        "ambiguity-manual-zero-write", "manual-choice-import", "moonplus-mrexpt",
                        "readera-bak-zip", "truncated-container-zero-write"]}


# ──────────────────────────────────────────────────────────── V-06b
def case_v06b(ctx):
    work, books, _ = prepare_library(ctx, 'v06b')
    inp = ctx['inputs']
    bid = next(b_['book_id'] for b_ in books if b_['format'] == 'md')
    shrink_library(work, [bid])
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        rr = call(base, '/api/library/annotations-styled', {
            'book_id': bid, 'op': 'create', 'annotation_id': '', 'kind': 'excerpt',
            'chapter_number': 1, 'para_idx': 1, 'occurrence': 1, 'comment': 'card node',
            'tags_json': '[]', 'quote': 'original', 'locator_json': '', 'style': '',
            'color': ''})
        assert rr.get('ok'), rr
        aid = rr['annotation_id']
        # quote ref from an imported annotation
        ann = call(base, '/api/library/annotations?book_id=' + bid)
        target = next(a for a in ann['annotations'] if a['quote'] == 'original' and a['kind'] in ('highlight', 'excerpt', 'comment'))
        aid = target['annotation_id']
        cr = call(base, '/api/library/quote-ref/create', {'book_id': bid, 'annotation_id': aid})
        assert cr.get('ok') and cr['url'] == 'autoreader://cite/' + cr['ref_id'] and cr['qr_text'] == cr['url']
        res = call(base, '/api/library/quote-ref/resolve?ref_id=' + cr['ref_id'])
        assert res.get('ok') and res['quote'] == 'original' and res['chapter_number'] == 1
        rv = call(base, '/api/library/quote-ref/revoke', {'ref_id': cr['ref_id']})
        assert rv.get('ok')
        rr = call(base, '/api/library/quote-ref/resolve?ref_id=' + cr['ref_id'])
        assert rr.get('ok') is False and rr.get('code') == 'revoked' and 'quote' not in rr
        cr2 = call(base, '/api/library/quote-ref/create', {'book_id': bid, 'annotation_id': aid})
        rf = work / 'library' / 'quote-refs.json'
        doc = json.loads(rf.read_text('utf-8'))
        for it in doc['refs']:
            if it['ref_id'] == cr2['ref_id']:
                it['quote'] = 'no-such-quote-zz'
        rf.write_text(json.dumps(doc, ensure_ascii=False), encoding='utf-8')
        bad = call(base, '/api/library/quote-ref/resolve?ref_id=' + cr2['ref_id'])
        assert bad.get('ok') is False and bad.get('code') == 'anchor_mismatch'
        # quote card HTML preview (4 layouts) and file save/readback
        card = call(base, '/api/library/quote-card/preview', {'book_id': bid, 'annotation_id': aid})
        assert card.get('ok') and card['quote'] == 'original'
        assert [x['id'] for x in card['layouts']] == ['classic', 'centered', 'cover', 'page']
        for lay in card['layouts']:
            assert 'original' in lay['html'] and ('data-layout="' + lay['id'] + '"') in lay['html']
        csave = call(base, '/api/library/quote-card/save', {'book_id': bid, 'annotation_id': aid, 'layout': 'centered'})
        assert csave.get('ok') and csave['format'] == 'html', csave
        cpath = Path(csave['path'])
        assert cpath.is_file() and hashlib.sha256(cpath.read_bytes()).hexdigest() == csave['sha256']
    return {"checked": ["quote-ref-create-resolve-revoke", "tamper-anchor-mismatch",
                        "quote-card-preview-4-layouts", "quote-card-save-readback-sha"]}




# ──────────────────────────────────────────────────────────── V-06c
def case_v06c(ctx):
    """Vue manual exchange: two ambiguous entries accumulate choices across clicks; second click imports atomically."""
    work, books, _ = prepare_library(ctx, 'v06c')
    inp = ctx['inputs']
    bid = next(b_['book_id'] for b_ in books if b_['format'] == 'md')
    shrink_library(work, [bid])
    title = next(b_['title'] for b_ in books if b_['book_id'] == bid)
    payload = json.dumps({"$format": "readest-annotations", "version": 1, "exportedAt": 1,
                          "book": {"title": title, "author": "Ada"},
                          "annotations": [
                              {"id": "amb-1", "type": "annotation", "cfi": "x", "text": "a", "note": "amb one", "createdAt": 1, "updatedAt": 2},
                              {"id": "amb-2", "type": "annotation", "cfi": "y", "text": "a", "note": "amb two", "createdAt": 1, "updatedAt": 2}]},
                         ensure_ascii=False)
    ep = ctx['out'] / 'v06c-two-ambiguous.json'
    ep.write_text(payload, encoding='utf-8')
    with h.Backend(inp, work, data_root=work / 'library') as b:
        base = b.base
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], base) as ui:
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 900})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/book/' + bid + '/chapter/1', wait_until='domcontentloaded', timeout=15000)
                txt = ''
                for _ in range(40):
                    page.wait_for_timeout(250)
                    try:
                        txt = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if 'Fixture book 0001.' in txt:
                        break
                assert 'Fixture book 0001.' in txt, txt[:300]
                page.get_by_role('button', name='注释', exact=True).first.click()
                page.wait_for_timeout(400)
                page.get_by_placeholder('导出文件路径').fill(str(ep))
                page.get_by_role('button', name='外部格式预览').first.click()
                txt = ''
                for _ in range(25):
                    page.wait_for_timeout(200)
                    txt = page.evaluate("document.body.innerText")
                    if '歧义 2' in txt and page.locator('button', has_text='选第 1 条').count() > 0:
                        break
                assert '歧义 2' in txt, txt[:500]
                assert page.locator('button', has_text='选第 0 条').count() > 0
                page.locator('button', has_text='选第 0 条').first.click()
                txt = ''
                for _ in range(25):
                    page.wait_for_timeout(200)
                    txt = page.evaluate("document.body.innerText")
                    if '仍需人工匹配' in txt:
                        break
                assert '仍需人工匹配' in txt, txt[:500]
                assert page.locator('button', has_text='选第 1 条').count() > 0
                assert page.locator('button', has_text='选第 0 条').count() == 0
                page.locator('button', has_text='选第 1 条').first.click()
                txt = ''
                for _ in range(30):
                    page.wait_for_timeout(200)
                    txt = page.evaluate("document.body.innerText")
                    if '人工匹配导入完成' in txt:
                        break
                assert '人工匹配导入完成' in txt, txt[:500]
                ann = call(base, '/api/library/annotations?book_id=' + bid)
                quotes = sorted(a.get('comment', '') for a in ann.get('annotations', []) if a.get('quote') == 'a')
                assert quotes == ['amb one', 'amb two'], quotes
                # Same external ids with changed note text => conflict. Manual mode toggle 'replace' must be honored.
                payload2 = json.dumps({"$format": "readest-annotations", "version": 1, "exportedAt": 2,
                                       "book": {"title": title, "author": "Ada"},
                                       "annotations": [
                                           {"id": "amb-1", "type": "annotation", "cfi": "x", "text": "a", "note": "amb one UPDATED", "createdAt": 2, "updatedAt": 3},
                                           {"id": "amb-2", "type": "annotation", "cfi": "y", "text": "a", "note": "amb two UPDATED", "createdAt": 2, "updatedAt": 3}]},
                                      ensure_ascii=False)
                ep2 = ctx['out'] / 'v06c-two-ambiguous-changed.json'
                ep2.write_text(payload2, encoding='utf-8')
                page.get_by_placeholder('导出文件路径').fill(str(ep2))
                page.get_by_role('button', name='外部格式预览').first.click()
                for _ in range(25):
                    page.wait_for_timeout(200)
                    if page.locator('button', has_text='人工冲突：覆盖').count() > 0:
                        break
                assert page.locator('button', has_text='人工冲突：覆盖').count() > 0, 'manual conflict toggle missing'
                page.locator('button', has_text='人工冲突：覆盖').first.click()
                page.locator('button', has_text='选第 0 条').first.click()
                for _ in range(25):
                    page.wait_for_timeout(200)
                    if '仍需人工匹配' in page.evaluate("document.body.innerText"):
                        break
                page.locator('button', has_text='选第 1 条').first.click()
                ann3 = {}
                comments3 = []
                for _ in range(30):
                    page.wait_for_timeout(200)
                    ann3 = call(base, '/api/library/annotations?book_id=' + bid)
                    comments3 = sorted(a.get('comment', '') for a in ann3.get('annotations', []) if a.get('quote') == 'a')
                    if comments3 == ['amb one UPDATED', 'amb two UPDATED']:
                        break
                assert comments3 == ['amb one UPDATED', 'amb two UPDATED'], comments3
                page.screenshot(path=str(ctx['out'] / 'v06c-multi-choice-import.png'))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["two-ambiguous-preview", "first-choice-retains-buttons-manual-required",
                        "second-choice-imports-two-atomically", "manual-conflict-replace-honors-toggle",
                        "pageerrors-empty"]}


# ──────────────────────────────────────────────────────────── V-07
def case_v07(ctx):
    """Vue desktop + phone viewport smoke with screenshots; verifies no page errors
    and no document-level horizontal overflow on the 1000-book shelves page."""
    work, books, _ = prepare_library(ctx, 'v07')
    bid = next(b_['book_id'] for b_ in books if b_['format'] == 'md')
    keep = [bid] + [b_['book_id'] for b_ in books if b_['book_id'] != bid][:2]
    shrink_library(work, keep)
    inp = ctx['inputs']
    with h.Backend(inp, work, data_root=work / 'library') as b:
        with h.StaticUI(inp['ui_dir'], inp['ui']['path'], b.base) as ui:
            # StaticUI.shutdown can block ~50s on Windows with a live Chromium
            # keep-alive connection. The server thread is daemon and the process
            # exits after this leaf, so close the listener quickly instead of
            # waiting for serve_forever; do not let cleanup blow the 10s gate.
            ui.httpd.shutdown = lambda: None
            ui.httpd.server_close = lambda: None
            ui.thread.join = lambda *a, **k: None
            pw = h.get_pw()
            browser = pw.chromium.launch(executable_path=inp['chrome']['path'], headless=True,
                                         args=['--no-proxy-server', '--disable-background-networking'])
            errs = []
            try:
                page = browser.new_page(viewport={'width': 1200, 'height': 800})
                page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                txt = ''
                for _ in range(18):
                    page.wait_for_timeout(400)
                    try:
                        txt = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if '共 3 本' in txt and '跨书搜索' in txt:
                        break
                assert '共 3 本' in txt and '跨书搜索' in txt, txt[:200]
                ow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ow <= 1, ow
                page.screenshot(path=str(ctx['out'] / 'v07-desktop-1200x800.png'))
                # Real dark mode check + screenshot (via prefers-color-scheme: dark before load so design theme binds dark vars)
                dark_page = browser.new_page(viewport={'width': 1200, 'height': 800}, color_scheme='dark')
                dark_page.on('pageerror', lambda e: errs.append(str(e)[:400]))
                dark_page.goto(ui.url + '/#/', wait_until='domcontentloaded', timeout=15000)
                for _ in range(18):
                    dark_page.wait_for_timeout(300)
                    try:
                        if '共 3 本' in dark_page.evaluate("document.body ? document.body.innerText : ''"):
                            break
                    except Exception:
                        continue
                dark_page.wait_for_timeout(350)
                bg_rgb = dark_page.evaluate("""() => {
                    const el = document.querySelector('#app > div > div') || document.body;
                    const bg = getComputedStyle(el).backgroundColor;
                    const m = bg.match(/\\d+/g);
                    return m ? m.slice(0, 3).map(Number) : [255, 255, 255];
                }""")
                assert (sum(bg_rgb) / 3.0) < 80, f'dark mode app container is not dark: rgb={bg_rgb}'
                dark_shot = ctx['out'] / 'v07-dark-1200x800.png'
                dark_page.screenshot(path=str(dark_shot))
                from PIL import Image as _PILImage
                _dim = _PILImage.open(dark_shot).convert('RGB')
                for _pt in ((20, 20), (600, 400)):
                    _px = _dim.getpixel(_pt)
                    assert (sum(_px) / 3.0) < 80, f'dark screenshot pixel at {_pt} is not dark: rgb={_px}'
                dark_page.close()
                # CJK IME composition events on global search input
                page.get_by_role('button', name='跨书搜索').first.click()
                gs_in = page.get_by_placeholder('搜索全库原文（子串，≤200 字节）')
                gs_in.focus()
                ime_ok = page.evaluate("""() => {
                    const el = document.activeElement;
                    if (!el) return false;
                    el.dispatchEvent(new CompositionEvent('compositionstart', { bubbles: true, data: '' }));
                    el.dispatchEvent(new CompositionEvent('compositionupdate', { bubbles: true, data: '山雨' }));
                    el.value = '山雨';
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true, data: '山雨' }));
                    return el.value === '山雨';
                }""")
                assert ime_ok, 'IME composition failed'
                page.get_by_role('button', name='收起').first.click()
                page.set_viewport_size({'width': 375, 'height': 812})
                page.wait_for_timeout(600)
                txt = page.evaluate("document.body ? document.body.innerText : ''")
                assert '共 3 本' in txt, txt[:200]
                ow2 = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                assert ow2 <= 1, ow2
                page.screenshot(path=str(ctx['out'] / 'v07-phone-375x812.png'))
                # reading page desktop: book loads and body has chapter text
                page.set_viewport_size({'width': 1200, 'height': 800})
                page.goto(ui.url + '/#/book/' + bid + '/chapter/1', wait_until='domcontentloaded', timeout=15000)
                txt2 = ''
                for _ in range(18):
                    page.wait_for_timeout(400)
                    try:
                        txt2 = page.evaluate("document.body ? document.body.innerText : ''")
                    except Exception:
                        continue
                    if 'Fixture book 0001.' in txt2:
                        break
                assert 'Fixture book 0001.' in txt2, txt2[:200]
                page.screenshot(path=str(ctx['out'] / 'v07-reading-1200x800.png'))
                assert not errs, errs[:3]
            finally:
                h.kill_browser_fast(browser)
    return {"checked": ["vue-shelves-shrunk-3", "desktop-screenshot", "dark-mode-screenshot", "ime-composition-ok",
                        "phone-screenshot", "no-horizontal-overflow-desktop", "no-horizontal-overflow-phone",
                        "vue-reading-page-loads", "pageerrors-empty"],
            "bounded_notes": "handwriting/ink-anchoring and proofreading regex-replacement remain deferred per Plan §10 (not counted as passed ordinary annotations); OS-level autoreader:// protocol handler registration slated for READER-021.",
            "screenshots": ["v07-desktop-1200x800.png", "v07-dark-1200x800.png", "v07-phone-375x812.png", "v07-reading-1200x800.png"]}


CASES = {
    'V-01': case_v01,
    'V-01b': case_v01b,
    'V-01c': case_v01c,
    'V-01d': case_v01d,
    'V-01e': case_v01e,
    'V-01f': case_v01f,
    'V-01g': case_v01g,
    'V-01h': case_v01h,
    'V-01i': case_v01i,
    'V-01j': case_v01j,
    'V-01k': lnx.make_case_v01k(h, call, prepare_library, shrink_library, wf),
    'V-02': case_v02,
    'V-02b': lnx.make_case_v02b(h, call, prepare_library, shrink_library, sha_file),
    'V-03': case_v03,
    'V-03b': case_v03b,
    'V-03c': lnx.make_case_v03c(h, call, prepare_library, shrink_library),
    'V-04': case_v04,
    'V-04b': case_v04b,
    'V-04c': case_v04c,
    'V-04d': lnx.make_case_v04d(h, call, prepare_library, shrink_library),
    'V-05': case_v05,
    'V-05b': case_v05b,
    'V-05c': case_v05c,
    'V-05d': lnx.make_case_v05d(h, call, prepare_library, shrink_library),
    'V-05e': lnx.make_case_v05e(h, call, prepare_library, shrink_library),
    'V-05f': lnx.make_case_v05f(h, call, prepare_library, shrink_library),
    'V-06': case_v06,
    'V-06b': case_v06b,
    'V-06c': case_v06c,
    'V-06d': lnx.make_case_v06d(h, call, prepare_library, shrink_library, sha_file),
    'V-06e': lnx.make_case_v06e(h, call, prepare_library, shrink_library),
    'V-07': case_v07,
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--profile', choices=('vue', 'vm'), default='vue')
    ap.add_argument('--inputs', required=True, type=Path, help='prepared delivery manifest (reading015_harness.Inputs)')
    ap.add_argument('--out-dir', required=True, type=Path)
    ap.add_argument('--case', nargs='*', help='subset of leaf ids (default: all)')
    ap.add_argument('--list', action='store_true')
    args = ap.parse_args()
    if args.list:
        print('\n'.join(CASE_IDS))
        return 0
    out = args.out_dir.resolve()
    out.mkdir(parents=False, exist_ok=False)
    inputs = h.Inputs(str(args.inputs))
    chosen = args.case or CASE_IDS
    if args.profile == 'vm':
        CASES['V-07'] = lnx.make_case_v07_vm(h, call, prepare_library, shrink_library)
    for cid in chosen:
        if cid not in CASES:
            raise SystemExit('unknown case: ' + cid)
    fixture = make_fixture(out / 'fixture')
    ctx = {'out': out, 'fixture': fixture, 'inputs': inputs, 'profile': args.profile}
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
        if elapsed > 10.0:
            ok = False
            if not err:
                err = 'case elapsed > 10.000s'
        row = {'case': cid, 'ok': ok, 'elapsed_s': round(elapsed, 3), 'detail': detail}
        if err:
            row['error'] = err
        rows.append(row)
        print(cid, 'PASS' if ok else 'FAIL', f'{elapsed:.3f}s', ('ERROR' if err else ''))
    total = round(sum(r['elapsed_s'] for r in rows), 3)
    summary = {'plan': 'READER-018', 'profile': args.profile, 'inputs': str(args.inputs.resolve()),
               'inputs_sha256': sha_file(args.inputs), 'cases': rows, 'total_elapsed_s': total,
               'all_ok': all(r['ok'] for r in rows), 'date': '2026-12-25'}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('total', total, 'all_ok', summary['all_ok'])
    return 0 if summary['all_ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
