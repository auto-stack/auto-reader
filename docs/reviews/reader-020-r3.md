# READER-020 Independent Final Re-Review Report (r3)

- **review_id**: `reader-020-r3`
- **plan_id**: `READER-020` (`跨设备同步与开放生态`)
- **worktree**: `D:/autostack/.wt/reader-020/auto-reader` (`codex/reader-020-dev`)
- **frozen_commit**: `0fbbb2134881b4e5623fd38958681755946afc8b` (diff vs r2 `956c577d881998925be35e2b153d6c439b22527b`)
- **verdict**: `PASS`
- **reviewer**: `reviewer-020-r3` (independent read-only final audit)
- **date**: `2026-12-26`

---

## 1. Executive Summary

All 8 remaining items from `docs/reviews/reader-020-r2.md` (**`N-1`..`N-6`**, reopening **`M-2`** and **`m-5`**) are **genuinely closed** in `0fbbb2134881b4e5623fd38958681755946afc8b` with **zero regressions, zero fake passes, zero new Cargo crates (`550` packages, unchanged `Cargo.lock`), and 100% verified SHA-256 bindings** across report, manifest, disk artifacts, and all suite headers.

- `gate-vue`: **7/7 PASS** (`total_elapsed_s: 11.489s`, max leaf `V-06b: 4.855s` ≤ `10.000s`, `all_ok: true`)
- `gate-vm`: **`V-06c` PASS** (`6.015s`, `all_ok: true`)
- `reg-019`: **9/9 PASS** (`10.015s`, `all_ok: true`)
- `reg-import`: **30/30 PASS** (`outcome: "PASS"` × 30, `passed: true`, `source_unchanged: true`, `0` mismatches across 61 files vs HEAD `0fbbb21`)
- Visual verification: `v06-sync-dark-1200x800.png` confirms resolved conflicts are no longer rendered under `待处理同步冲突`; `v06-vm-av-desktop.png` confirms clean desktop AV WebView2 rendering with the honestly disclosed pre-existing wide-table overlap.

No new `CRITICAL`, `MAJOR`, or blocking `MINOR` defects were introduced in `956c577..0fbbb21`. Verdict: **`PASS`**.

---

## 2. Hash, Manifest & Dependency Audit

| Artifact | Report / Manifest SHA-256 | Disk SHA-256 | Status |
|---|---|---|---|
| `s01-delivery.json` | `f60ddd2c4eb57f59b4d9e2ffae6e4e8659cbb4f6f4946a302189046a4bc960aa` | `f60ddd2c4eb57f59b4d9e2ffae6e4e8659cbb4f6f4946a302189046a4bc960aa` | **PASS** |
| `s01-0972ab47-back.exe` | `841118c1de24b3387263f4a8587ab34dc588fe737ffcc44e1fd592c115dc4871` | `841118c1de24b3387263f4a8587ab34dc588fe737ffcc44e1fd592c115dc4871` | **PASS** |
| `engine.rs` (WT == WS) | `fac6e46d783aa07b08fa41eb2ea9abb3b3d1bc46a3d1805356c6b3ae9f74e125` | `fac6e46d783aa07b08fa41eb2ea9abb3b3d1bc46a3d1805356c6b3ae9f74e125` | **PASS** |
| `engine_manifest` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` | **PASS** |
| `ui-s01.json` | `3532277d01fff343099fcf9503ffd76f63a724f0f2fb6ae98672a5dab780c7de` | `3532277d01fff343099fcf9503ffd76f63a724f0f2fb6ae98672a5dab780c7de` | **PASS** |
| `av-routes-v1.json` | `acc74d85122b655d35b5d88f47da6cdf10f0bf0f8bd78c5721eb6008e880bd1d` | `acc74d85122b655d35b5d88f47da6cdf10f0bf0f8bd78c5721eb6008e880bd1d` | **PASS** |
| `Cargo.lock` | `60954a66c15968fc206f3248ff260e4cd9267f514fa31acab3ca345839eeae1c` | `60954a66c15968fc206f3248ff260e4cd9267f514fa31acab3ca345839eeae1c` | **PASS** |
| `source_fingerprint` | `36948f996916bd9e09a2f60aec127ad71ac859ff681fc5b9c6785b19a12ebe4b` | Matches `s01-delivery.json` | **PASS** |
| `assist_engine_sha` (manifest template field) | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` | Matches `s01-delivery.json` (honestly distinguished in report §1) | **PASS** |

- **Summary header bindings**: `gate-vue/summary.json`, `gate-vm/summary.json`, and `reg-019/summary.json` all bind `inputs_sha256: f60ddd2c4eb57f59b4d9e2ffae6e4e8659cbb4f6f4946a302189046a4bc960aa` and `backend_sha256: 841118c1de24b3387263f4a8587ab34dc588fe737ffcc44e1fd592c115dc4871`.
- **`reg-import` provenance**: `binary_sha256` matches `841118c1...`; `source_before.commit` and `source_after.commit` record `956c577d881998925be35e2b153d6c439b22527b` (pre-commit HEAD when executed), `source_unchanged: true`, and all **61/61** `source_before.files` SHA-256 values match HEAD `0fbbb21` with **0 mismatches**.
- **Zero new Cargo crates**: `Cargo.lock` SHA-256 is byte-identical to r1/r2 (`550` packages).
- **Working tree**: clean at `0fbbb2134881b4e5623fd38958681755946afc8b`.

---

## 3. Closure Table (`N-1`..`N-6`, `M-2`, `m-5`)

| ID | Status | Evidence (Exact File / Lines) |
|---|---|---|
| **N-1 / M-2** | **CLOSED** | `src/back/sync_wire.at:189-250` adds `ann-map.json` helpers (`sync_ann_map_get`, `sync_ann_map_set`, `sync_ann_map_purge_target`). `src/back/reader_assist/engine.rs:6019` adds `"locator"` to the `"annotation"` allowlist. `src/back/sync_objects.at:909-971` deduplicates pulled annotations against both `local_ids` and `sync_ann_map_get(tid, local_bid, maid)`, reads `ma.style.kind`/`ma.style.color` with flat-string fallback, forwards `mloc` (`locator_json`) to `put_annotations_json`, captures `wr.annotation_id` (emitted by `echo_aid` at `src/back/annotations.at:58-75,733`), and records the remote→local mapping via `sync_ann_map_set`. `tests/product/verify_sync_integrations.py:649-652` (`V-03`) asserts **exact count `len(synced_matches) == 1`** for `SYNCED_ANN_FROM_A` after 4 repeated pulls (`pl`, `conv_b`, `ff_b`, `pln`). |
| **N-2** | **CLOSED** | `src/back/sync_objects.at:420-552` preserves sanitized `old_idx.books`, `old_idx.book_groups`, `old_idx.groups`, `old_idx.prefs`, `old_idx.stats`, `old_idx.opds`, and `old_idx.notes_map` whenever those categories are disabled on push. Both push (`:267-270,292`) and pull (`:713-716,736`) decouple `progress`/`annotations` from `books` via `want_books \|\| want_prog \|\| want_anns` / `pull_books \|\| pull_prog \|\| pull_anns` and `replica_map` lookup. `tests/product/verify_sync_integrations.py:745-757` (`V-04`) pushes with `["books"]`-only and asserts remote `index.json` preserves `prefs.theme == "sepia"`, `opds` (`PrivateOPDS`), and `stats` (`dup-s1`). |
| **N-3** | **CLOSED** | `src/back/sync_files.at:367-373` checks `pw.ok != true` on the remote `index.json` rewrite inside `sync_remote_remove_book_json`, returning `sync_err("" + pw.code, ...)` on failure and `sync_err("corrupt_remote_index", ...)` on catch instead of returning `{"ok":true,"deleted":true}`. |
| **N-4** | **CLOSED** | `src/front/pages/settings.at:1140` wraps each conflict row inside `if cf.state == "open"`, hiding resolved rows and action buttons under `待处理同步冲突`. Visually confirmed in `docs/plans/evidence/020/gate-vue/v06-sync-dark-1200x800.png` (empty conflict section, `webdav · ui-acct` auto-loaded in dark mode). Plain-text `sy_pass` AutoUI limitation is honestly disclosed in report §5. |
| **N-5 / m-5** | **CLOSED** | `src/back/reader_exports.at:66,119,182-183` removes both residual empty `catch { }` overwrites and propagates `corrupt_export_configs` / `corrupt_export_receipts`. `src/back/sync_files.at:222-231` purges `ann-map` alongside the other 4 stores and checks all 5 return codes (`pj < 0 \|\| pc < 0 \|\| pr < 0 \|\| pf < 0 \|\| pa < 0`) to compute `state_purged`. `src/back/sync_objects.at:993-1020` checks `< 0` return codes from `apply_portable_prefs_merge`, `apply_pulled_opds`, `apply_pulled_stats`, and `apply_pulled_notes_map`, returning `corrupt_local_state` on failure. |
| **N-6** | **CLOSED** | `src/back/sync_objects.at:443-455` sanitizes both pushed and preserved `old_idx.groups` through `sanitize_payload_or_raw("catalog", ...)`. `docs/reports/reader-020-sync.md` §3.4 honestly notes the `reg-import` pre-commit SHA provenance. |

---

## 4. New Findings (`956c577..0fbbb21`)

**None blocking (0 CRITICAL, 0 MAJOR, 0 blocking MINOR).**

Non-blocking informational notes for future hygiene only:
1. **`o-1` (INFO)**: `src/back/sync_objects.at:947-950` checks `ml_j != "null" && ml_j != ""` before passing `locator_json` to `put_annotations_json`. Safe for AutoReader payloads because `rec_json` (`annotations.at:108`) omits `"locator"` when empty (yielding `"null"`), though adding `&& ml_j != "\"\""` would further harden against hand-crafted third-party empty-string locators.
2. **`o-2` (INFO)**: `src/back/sync_objects.at:954` uses `"synced"` as a fallback if `wr.annotation_id` were missing (unreachable with `echo_aid` at `annotations.at:58-75,733`), and `:966` ignores the return code `_am` from `sync_ann_map_set`.
3. **`o-3` (INFO)**: `src/back/sync_files.at:227-231` accurately reports `"state_purged": false` while still returning `"ok": true` if any purge helper returns `< 0` (honest partial-failure telemetry).
4. **`o-4` (INFO)**: `src/back/sync_objects.at:292-367` has minor indentation drift inside `if want_books` (braces balance cleanly), and `progress`-only / `annotations`-only decoupled sync paths are verified by code inspection (with `V-04` explicitly covering `["books"]`-only preservation).

---

## 5. Suite & Visual Verification Summary

| Suite | Result | Duration | Max Leaf | Header Binding |
|---|---|---|---|---|
| `gate-vue` (`verify_sync_integrations.py --profile vue`) | **7/7 PASS** | `11.489s` | `V-06b: 4.855s` (≤ `10.000s`) | `inputs_sha256: f60ddd2c...`, `backend_sha256: 841118c1...` |
| `gate-vm` (`verify_sync_integrations.py --profile vm --case V-06c`) | **1/1 PASS** | `6.015s` | `V-06c: 6.015s` | `inputs_sha256: f60ddd2c...`, `backend_sha256: 841118c1...` |
| `reg-019` (`verify_sources_backup.py --profile vue`) | **9/9 PASS** | `10.015s` | `V-06b: 3.436s` | `inputs_sha256: f60ddd2c...`, `backend_sha256: 841118c1...` |
| `reg-import` (`verify_import_transport.py --server rust`) | **30/30 PASS** | — | — | `binary_sha256: 841118c1...`, `source_unchanged: true` |

Visual screenshots verified:
- `docs/plans/evidence/020/gate-vue/v06-sync-dark-1200x800.png`: Dark mode clean; `webdav · ui-acct` auto-loaded on fresh load; `待处理同步冲突` section is clean with **no resolved conflict row or action buttons**.
- `docs/plans/evidence/020/gate-vm/v06-vm-av-desktop.png`: Desktop AV WebView2 renders `epub_a` cleanly (pre-existing wide-table overlap honestly disclosed in report §3.2).

---

## 6. Final Verdict Rationale

Every finding from `reader-020-r1` and `reader-020-r2` (`N-1`..`N-6`, `M-2`, `m-5`) is genuinely closed at the code, test, and visual levels. All SHA-256 hashes, manifest bindings, `Cargo.lock` dependency invariants (0 new crates), suite outcomes, and screenshots verify cleanly with zero regressions and honest boundary disclosures.

**Final Verdict: `PASS` — approved for merge and plan closure.**
