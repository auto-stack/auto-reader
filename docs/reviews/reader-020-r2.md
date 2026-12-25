# READER-020 Independent Re-Review Report (r2)

- **review_id**: `reader-020-r2`
- **plan_id**: `READER-020` (`跨设备同步与开放生态`)
- **worktree**: `D:/autostack/.wt/reader-020/auto-reader` (`codex/reader-020-dev`)
- **frozen_commit**: `956c577d881998925be35e2b153d6c439b22527b` (diff vs r1 `5f422e546f37dbbfd49060b14c16976e16eb1376`)
- **verdict**: `needs_fix`
- **reviewer**: `reviewer-020-r2` (independent read-only audit)
- **date**: `2026-12-26`

---

## 1. Executive Summary

Build integrity, all SHA-256 hashes, manifest bindings, zero new Cargo crates (`550 → 550`), `gate-vue` (7/7 PASS, `11.478s`, max leaf `5.024s`), `gate-vm` (`V-06c` PASS, `6.097s`), `reg-019` (9/9 PASS, `9.763s`), `reg-import` (30/30 PASS), and all 5 refreshed screenshots **check out cleanly**.

Of the 12 findings from `reader-020-r1`:
- **CLOSED (10)**: `M-1`, `M-3`, `M-4`, `M-5`, `M-6`, `m-1`, `m-2`, `m-3`, `m-4`, `m-6` (with small residual notes detailed below).
- **OPEN (2)**: `M-2` (fixed the discard bug, tombstone monotonicity, and conflict revs, **but introduced a non-idempotent duplication bug `N-1`**), `m-5` (fixed across `sync_*.at`, residual empty `catch { }` overwrites remain in `reader_exports.at:66,119`).

However, adversarial code inspection of the r2 fixes uncovered **2 new MAJOR defects**:
1. **`N-1` (MAJOR)**: `sync_pull_target` (`src/back/sync_objects.at:882`) calls `put_annotations_json(local_bid, "create", "", ...)`, which ignores remote `ma.annotation_id` and assigns a brand-new `str.uuid()` (`src/back/annotations.at:699`). Every repeated pull therefore **duplicates every synced remote annotation** on device B (in `V-03`, B pulls 4 times — `pl`, `conv_b`, `ff_b`, `pln` — silently creating duplicates, hidden because `V-03` asserts `any(...)` instead of `count == 1`). It also misreads `ma.style` object (`{"kind","color"}`) as flat strings and drops `ma.locator`.
2. **`N-2` (MAJOR)**: On push (`src/back/sync_objects.at:456-508`), when `stats`, `opds`, or `notes_map` is disabled in `categories_json`, `idx_stats`, `idx_opds`, and `idx_notes_map` remain `"[]"` instead of preserving `old_idx.*` — so pushing from a target configured with e.g. `["books"]` silently **wipes remote `stats`, `opds`, and `notes_map`** in `index.json`. In addition, `progress` and `annotations` are nested inside `if has_cat(cats_json, "books")` on both push (`:364,392`) and pull (`:749,833`), so targets with only `["progress"]` or `["annotations"]` sync nothing.

Because `N-1` directly breaks idempotent cross-device annotation sync (contradicting SD-05) and `N-2` can wipe remote `index.json` sections on partial-category push, the verdict is **`needs_fix`**.

---

## 2. Hash, Manifest & Dependency Audit

| Artifact | Report / Manifest SHA-256 | Disk SHA-256 | Status |
|---|---|---|---|
| `s01-delivery.json` | `d85dc7ee3ee8d34b186703fd18ed58c2a7ae76a62487e0c925fcea8cbbe7b3b4` | `d85dc7ee3ee8d34b186703fd18ed58c2a7ae76a62487e0c925fcea8cbbe7b3b4` | **PASS** |
| `s01-0972ab47-back.exe` | `79fa54861fc3ee860f47cf15fda4acbed3a2b2a89c5d26f43d25922a3c34f647` | `79fa54861fc3ee860f47cf15fda4acbed3a2b2a89c5d26f43d25922a3c34f647` | **PASS** |
| `engine.rs` (WT == WS) | `5b27686dd5ae11941f85bdb4ddc6cb9db6d664e0265f94485111ff5cd8dc0cbd` | `5b27686dd5ae11941f85bdb4ddc6cb9db6d664e0265f94485111ff5cd8dc0cbd` | **PASS** |
| `engine_manifest` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` | **PASS** |
| `ui-s01.json` | `81b6ce66095ad50f5d48c37a0afb5596d2874e781dcd39b6882d46595b06c9b5` | `81b6ce66095ad50f5d48c37a0afb5596d2874e781dcd39b6882d46595b06c9b5` | **PASS** |
| `av-routes-v1.json` | `fc4dbf3ec971cc0c38a9ce38f8cfdf360190b607657ce3b13a4d5c3f4112133e` | `fc4dbf3ec971cc0c38a9ce38f8cfdf360190b607657ce3b13a4d5c3f4112133e` | **PASS** |
| `Cargo.lock` | `60954a66c15968fc206f3248ff260e4cd9267f514fa31acab3ca345839eeae1c` | `60954a66c15968fc206f3248ff260e4cd9267f514fa31acab3ca345839eeae1c` | **PASS** |
| `source_fingerprint` | `6a96a742b4b09c3ea598910405ad8192ae369128aa97816caf5ca70251599cbb` | Matches `s01-delivery.json` | **PASS** |
| `assist_engine_sha` (manifest template field) | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` | Matches `s01-delivery.json` (honestly distinguished in report §1) | **PASS** |

- **Summary header bindings**: `gate-vue/summary.json`, `gate-vm/summary.json`, and `reg-019/summary.json` all bind `inputs_sha256: d85dc7ee...` and `backend_sha256: 79fa5486...`.
- **Zero new Cargo crates**: Comparing `Cargo.lock` vs `reader-019`: `550 → 550` packages; only the generated workspace crate name changed (`s01-4e66575f-back` → `s01-0972ab47-back`).
- **`reg-import` provenance**: 30/30 PASS; `source_before.commit` and `source_after.commit` record `5f422e5...` (pre-commit HEAD when executed), and `source_before.files` vs HEAD `956c577` has **0 mismatches** (verified `src/back/sync_objects.at` SHA `b396266e...` matches on disk).

---

## 3. Closure Table for r1 Findings (`M-1`..`M-6`, `m-1`..`m-6`)

| r1 ID | Status | Evidence (Exact File / Lines) |
|---|---|---|
| **M-1** | **CLOSED** | `engine.rs:5976-6049` adds `r20_is_local_only_key` + recursive `r20_sanitize_value` (including `_unknown` and nested objects/arrays), `progress`/`annotation` allowlists, and `file_sha256` on `book_meta`. `sync_objects.at` calls `sanitize_payload_or_raw` on push (`:177,207,231,367,448,476,498`) and pull (`:564,602,610,633,672,754,908`). Tested in `V-04` (poisoned pull retains `viewport_width: 1280` & `host_mode: local-b`). *(Minor residual `N-6`: `catalog.groups` at `:435` is not run through `sync_wire_sanitize("catalog", ...)`.)* |
| **M-2** | **OPEN** | `sync_objects.at:49-50` enforces monotonic tombstones (`if ev > v { final_v = ev }`), `:892-894` records real `l-<ver>`/`r-<ver>` conflict tags, and `:882` genuinely calls `put_annotations_json` (all 13 args). **However**, calling `put_annotations_json(..., "create", "", ...)` generates a new random UUID (`annotations.at:699`), causing **duplicate annotations on every subsequent pull** (see **`N-1`**). |
| **M-3** | **CLOSED** | `sync_wire.at:21-48` adds strict `sync_valid_remote_key` (`[A-Za-z0-9._-]+`, rejecting `.`, `..`, `/`, `\`, `%`, `?`, `#`, spaces) and `sync_valid_rel_path`. Called in `sync_files.at:232,301`. `sync_objects.at:177-196` `fetch_remote_index_envelope` only treats `not_found` as empty; HTTP 500/401/429/network/corrupt errors propagate. Verified in `V-01` (`invalid_remote_key`, HTTP 500 zero-write/no-cursor). |
| **M-4** | **CLOSED** | All primary PUTs checked (`up_r`, `mp_r`, `prp`, `anp`, `dm_r`, `ix_r`); `sync_journal_set_inflight` (`sync_journal.at:103`) called for `book`/`progress`/`annotations` (`sync_objects.at:292,363,403`); `file_sha256` passed on download (`digest_mismatch` verified in `V-02`); `sync_remote_remove_book_json` (`sync_files.at:300-376`) deletes all 5 objects, checks `d1..d5`, and removes book from remote `index.json`; `progress-base.json` 3-way fast-forward (`V-03`), `book_groups` sync, and pull-apply for `prefs` (pure-Rust merge preserving local keys), `opds`, `stats`, and `notes_map` all implemented and exercised. *(New partial-category push defect logged separately as **`N-2`**; ignored `index.json` rewrite status logged as `N-3`.)* |
| **M-5** | **CLOSED** | `settings.at:1235` calls `.SyRefresh()` in `.Init` (visually confirmed in `v06-sync-dark-1200x800.png`: `webdav · ui-acct` and conflict row rendered on fresh load). Direction toggle & optional local-only credential inputs added (`settings.at:978-1010`). `sync_files.at:126` only defaults `""` to all 8, preserving explicit `"[]"` (verified in `V-01`). `reading_page.at:1153-1155,8684-8686` renders `sy_cf_note` and navigates to `target_ch` on `take_remote`. Deferred `#sync-integrations-box` interactive forms honestly disclosed in report §6 & `readest-interface-parity.md`. *(Minor polish logged as `N-4`.)* |
| **M-6** | **CLOSED** | `verify_sync_integrations.py` genuinely asserts `"[]"` preservation, traversal rejection, HTTP 500 blocking, `acked` journal entries, `digest_mismatch`, A→B annotation persistence, tombstone monotonicity, PDF OOB `needs_relocate`, single-side fast-forward (`conflicts == 0`), poisoned pull sanitization, stats dedup, `kosync_pull` layout/bounds, `unsupported_service`, 5-object delete + `index.json` removal, disconnect purge, dark-mode `.Init` auto-load, and chapter load before conflict screenshot. `gate-vue` 7/7 PASS (`11.478s`, max leaf `5.024s` ≤ `10.000s`), `gate-vm` `V-06c` PASS (`6.097s`), `reg-019` 9/9 PASS (`9.763s`), `reg-import` 30/30 PASS. Deferred `kept_pending_newer_seq` and unrerun legacy scripts disclosed honestly in report §6. *(Note: `V-03` should assert `count == 1`, not `any(...)`, alongside `N-1`.)* |
| **m-1** | **CLOSED** | `src/back/reader_kosync.at:93-112` validates `ch < 1 || (max_ch > 0 && ch > max_ch)` → `needs_relocate` and preserves existing local `font_size`/`line_height`. Verified in `V-05`. |
| **m-2** | **CLOSED** | `src/back/reader_assist/engine.rs:5686-5740` adds `r20_sigv4_encode`, lowercases `host`, URI-encodes path (preserving `/`), and sorts/URI-encodes query params. |
| **m-3** | **CLOSED** | `src/back/sync_files.at:222-225` purges `journal`, `cursors`, `replica-map`, and `conflicts` for disconnected `target_id` and returns `state_purged: true`. Verified in `V-06`. *(See `N-5` on unchecked purge return codes.)* |
| **m-4** | **CLOSED** | `src/back/reader_exports.at:15-28,150-163,189-195` validates service enum (`unsupported_service`) and wraps `export-configs.json` / `export-receipts.json` reads with `corrupt_*` errors. Verified in `V-05`. |
| **m-5** | **OPEN** | Fixed in `sync_wire.at:162`, `sync_journal.at:93,247`, `sync_merge.at:78`, `sync_files.at:102,217`, and `sync_objects.at:60,139,535,559,605`. **Residual**: `src/back/reader_exports.at:66,119` still silently swallow corrupt JSON and overwrite `export-configs.json` / `export-receipts.json` (logged in `N-5`). |
| **m-6** | **CLOSED** | `sync_objects.at:20-29` parses `categories` as JSON array; `:213-233` deduplicates stats by `session_id` + sanitizes; `:361` counts directory-manifest books in `skipped_dirs`. Verified in `V-04` (`synced-stats.json` has 1 session). |

---

## 4. New Findings Introduced / Exposed in r2

| ID | Severity | Area / File & Lines | Description & Impact | Required Fix |
|---|---|---|---|---|
| **N-1** | **MAJOR** | **Non-idempotent annotation pull (duplicates on every pull) + `style`/`locator` loss**<br>`src/back/sync_objects.at:861-885`<br>`src/back/annotations.at:108-112,699`<br>`tests/product/verify_sync_integrations.py` (`V-03`) | `sync_pull_target` checks `local_ids.contains("|" + maid + "|")` using the **remote** `ma.annotation_id`, then calls `put_annotations_json(local_bid, "create", "", ...)`. Because `put_annotations_json` ignores remote IDs and mints a new `str.uuid()` (`annotations.at:699`), **every subsequent pull fails the `local_ids` check and inserts a duplicate copy**. In `V-03`, B executes 4 pulls (`pl`, `conv_b`, `ff_b`, `pln`), masked because `V-03` only checks `any(...)` rather than exact count `== 1`. Additionally, `:880-881` reads `ma.style` / `ma.color` as flat strings even though `annotations.at` stores `style` as an object `{"kind","color"}`, and `:882` passes `""` for `locator_json`. | Track remote→local annotation ID mapping (or accept preserved ID on sync import) so repeated pulls are strictly idempotent (`count == 1`). Read `ma.style.kind` / `ma.style.color` properly and pass `locator_json` when present. In `V-03`, assert exact annotation count `== 1` after multiple pulls. |
| **N-2** | **MAJOR** | **Partial-category push wipes remote `stats`/`opds`/`notes_map`; `progress`/`annotations` coupled to `books`**<br>`src/back/sync_objects.at:267,364,392,456-508,669,749,833` | When `!has_cat(cats_json, "stats"\|"opds"\|"notes_map")`, `sync_push_target` leaves `idx_stats`, `idx_opds`, and `idx_notes_map` as `"[]"` instead of copying `old_idx.*` (unlike `books`, `book_groups`, `groups`, and `prefs`). Pushing from a device configured with e.g. `["books"]` silently **wipes remote `stats`, `opds`, and `notes_map`** in `index.json`. Also `progress` and `annotations` are nested inside `if has_cat(cats_json, "books")` on both push and pull, so a target with only `["progress"]` or `["annotations"]` syncs zero progress/annotations. | Preserve `old_idx.stats`, `old_idx.opds`, and `old_idx.notes_map` when those categories are disabled on push (matching `books`/`groups`/`prefs`). Either decouple `progress`/`annotations` from `books` (using `replica_map`) or explicitly document the `books` dependency in SD-05 and UI toggles. |
| **N-3** | **MINOR** | **Ignored `index.json` rewrite status on remote delete**<br>`src/back/sync_files.at:364-365` | `sync_remote_remove_book_json` wraps the remote `index.json` update in `try/catch` and discards `_pw`. A failed `PUT index.json` still returns `{"ok":true,"deleted":true}`. | Check `_pw.ok == true` and propagate errors (or report partial failure) if `index.json` update fails. |
| **N-4** | **MINOR** | **Resolved conflicts shown under "待处理同步冲突"; plaintext password field**<br>`src/front/pages/settings.at:1004-1009,1136-1166` | `#sync-conflicts-box` is titled `"待处理同步冲突"` yet renders already-`resolved` conflicts with active `保留本机`/`采用远端`/`暂缓` buttons (confirmed visually in `v06-sync-dark-1200x800.png`). Also the `sy_pass` input is unmasked plain text. | Filter to `state == "open"` (or hide action buttons for resolved rows) and set password masking for `sy_pass` if supported by AutoUI input. |
| **N-5** | **MINOR** | **Residual silent `catch { }` and unchecked return codes**<br>`src/back/reader_exports.at:66,119`<br>`src/back/sync_objects.at:909,918,925,932`<br>`src/back/sync_files.at:222-225` | `export_config_set_json` and `exp_save_receipt` still use empty `catch { }` before overwriting corrupt files. `sync_pull_target` discards `-1` from `apply_portable_prefs_merge`/`apply_pulled_opds`/`apply_pulled_stats`, and `sync_target_disconnect_json` discards purge return codes (`_pj.._pf`) while returning `state_purged: true`. | Return `corrupt_*` errors instead of overwriting unreadable export files; propagate `-1` errors from pull-apply and disconnect purge helpers. |
| **N-6** | **MINOR** | **`catalog.groups` push unsanitized & `reg-import` pre-commit SHA note**<br>`src/back/sync_objects.at:435`<br>`docs/plans/evidence/020/reg-import/results.json` | `catalog.groups` on push encodes `cat_parsed.catalog.groups` without calling `sync_wire_sanitize("catalog", ...)`, slightly overstating "覆盖全部 8 类对象" in report/spec. `reg-import/results.json` records `source_before.commit: 5f422e5...` (pre-commit HEAD when executed), though all file SHA-256 values match `956c577` with 0 mismatches. | Sanitize `catalog` payload on push or narrow spec wording; retain `reg-import` commit note in merge summary. |

---

## 5. Visual Screenshot Verification

All 5 refreshed PNGs were inspected:
- `v06-sync-desktop-1200x800.png` (1200×800 light): Direction toggles, optional local-only credential inputs, category switches, disconnect modal, and `webdav · ui-acct` all render cleanly.
- `v06-sync-dark-1200x800.png` (1200×800 dark): Genuine dark theme; **confirms `.Init` auto-loads `webdav · ui-acct` and conflict row on fresh load** without manual refresh. *(Shows already-`resolved` row with active action buttons — `N-4`.)*
- `v06-sync-narrow-480x900.png` (480×900 narrow): Zero horizontal overflow, clean wrapping; minor placeholder truncation on first credential input.
- `v06-conflict-desktop-1200x800.png` (1200×800 light): `#progress-conflict-banner` (`本机：第 1 章 · 段 2 | 远端：第 2 章 · 段 0`) rendered cleanly above **full `第一章 山居与论语` chapter text**.
- `v06-vm-av-desktop.png` (real desktop AV WebView2): `epub_a` rendered cleanly (pre-existing wide-table overlap honestly disclosed in report §3.2).

---

## 6. Final Verdict Rationale

`READER-020` r2 closes nearly all r1 findings cleanly with verified hashes, zero new Cargo crates, passing `gate-vue`/`gate-vm`/`reg-019`/`reg-import` gates, and honest visual verification. It cannot be marked `PASS` yet because of **`N-1`** (every repeated sync pull silently duplicates synced remote annotations, contradicting SD-05's idempotent pull contract and masking a real bug in `V-03`) and **`N-2`** (partial-category pushes silently wipe remote `stats`/`opds`/`notes_map` in `index.json`).

**Next step (r3 — small, surgical fix)**:
1. Fix **`N-1`** (remote→local annotation ID dedup/preservation + `ma.style` object parsing + `locator_json`), and assert exact count `== 1` after multiple pulls in `V-03`.
2. Fix **`N-2`** (preserve `old_idx.stats`/`opds`/`notes_map` when disabled on push; decouple or document `progress`/`annotations` dependency on `books`).
3. Opportunistically clean up `N-3`..`N-6`, rebuild, re-run gates, and submit for a quick focused `reader-020-r3` verification.
