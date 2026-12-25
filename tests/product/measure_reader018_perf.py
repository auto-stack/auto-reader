#!/usr/bin/env python3
"""3-trial clean cold/warm/index/peak RSS acceptance measurement for READER-018 (1000-book fixture).

Checks 009 handoff budgets:
  - Cold load (startup + cold /api/library/books) <= 15.0s
  - Warm query / sort <= 3.0s
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path
import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reading015_harness as h
import verify_library_notebook as vln


def run_trial(inputs, fixture, out_dir, trial_idx):
    work = out_dir / f'trial-{trial_idx}'
    work.mkdir(parents=True, exist_ok=True)
    import shutil
    shutil.copytree(fixture / 'data', work / 'library')

    t_s0 = time.perf_counter()
    with h.Backend(inputs, work, data_root=work / 'library') as b:
        startup_s = time.perf_counter() - t_s0
        base = b.base
        proc = psutil.Process(b.proc.pid)

        def timed_get(path):
            t0 = time.perf_counter()
            r = vln.call(base, path)
            return time.perf_counter() - t0, r

        def timed_post(path, body):
            t0 = time.perf_counter()
            r = vln.call(base, path, body)
            return time.perf_counter() - t0, r

        cold_books_s, rb = timed_get('/api/library/books')
        assert len(rb.get('books', [])) == 1000
        warm_books = [timed_get('/api/library/books')[0] for _ in range(3)]
        cold_cat_s, _ = timed_get('/api/library/catalog')
        warm_cat = [timed_get('/api/library/catalog')[0] for _ in range(3)]
        cold_shelves_s, _ = timed_get('/api/library/shelves')
        warm_shelves = [timed_get('/api/library/shelves')[0] for _ in range(3)]
        cold_extras_s, _ = timed_get('/api/library/view-extras')
        warm_extras = [timed_get('/api/library/view-extras')[0] for _ in range(3)]

        t_i0 = time.perf_counter()
        assert vln.call(base, '/api/library/search-index/manage', {'payload': json.dumps({'op': 'rebuild'})}).get('ok')
        while True:
            st = vln.call(base, '/api/library/search-index/manage', {'payload': json.dumps({'op': 'step', 'limit': 64})})
            assert st.get('ok'), st
            if not st['state']['building']:
                break
        index_build_s = time.perf_counter() - t_i0

        cold_search_s, rs = timed_post('/api/library/search-all', {'query': 'Fixture', 'match_case': 0, 'offset': 0, 'limit': 50, 'book_ids_json': ''})
        assert rs.get('ok') and rs.get('searched_books') == 1000, rs
        warm_search = [timed_post('/api/library/search-all', {'query': 'Fixture', 'match_case': 0, 'offset': 0, 'limit': 50, 'book_ids_json': ''})[0] for _ in range(3)]
        rss_mb = proc.memory_info().rss / (1024 * 1024)

    return {
        'trial': trial_idx,
        'startup_s': round(startup_s, 4),
        'cold_books_s': round(cold_books_s, 4),
        'cold_load_total_s': round(startup_s + cold_books_s, 4),
        'warm_books_median_s': round(statistics.median(warm_books), 4),
        'cold_catalog_s': round(cold_cat_s, 4),
        'warm_catalog_median_s': round(statistics.median(warm_cat), 4),
        'cold_shelves_s': round(cold_shelves_s, 4),
        'warm_shelves_median_s': round(statistics.median(warm_shelves), 4),
        'cold_extras_s': round(cold_extras_s, 4),
        'warm_extras_median_s': round(statistics.median(warm_extras), 4),
        'index_build_1000_s': round(index_build_s, 4),
        'cold_search_s': round(cold_search_s, 4),
        'warm_search_median_s': round(statistics.median(warm_search), 4),
        'peak_rss_mb': round(rss_mb, 2),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--inputs', required=True, type=Path)
    ap.add_argument('--out-dir', required=True, type=Path)
    ap.add_argument('--trials', type=int, default=3)
    args = ap.parse_args()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)
    inputs = h.Inputs(str(args.inputs))
    fixture = vln.make_fixture(out / 'fixture')
    trials = [run_trial(inputs, fixture, out, i + 1) for i in range(args.trials)]
    med = {k: round(statistics.median(t[k] for t in trials), 4) for k in trials[0] if k != 'trial'}
    budgets = {'cold_load_total_s_max': 15.0, 'warm_books_median_s_max': 3.0, 'warm_search_median_s_max': 3.0, 'warm_extras_median_s_max': 3.0}
    passed = (
        med['cold_load_total_s'] <= budgets['cold_load_total_s_max']
        and med['warm_books_median_s'] <= budgets['warm_books_median_s_max']
        and med['warm_search_median_s'] <= budgets['warm_search_median_s_max']
        and med['warm_extras_median_s'] <= budgets['warm_extras_median_s_max']
    )
    summary = {'plan': 'READER-018', 'fixture_books': 1000, 'trials': trials, 'median': med, 'budgets': budgets, 'budget_pass': passed, 'date': '2026-12-25'}
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
