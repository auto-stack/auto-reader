# Independent Adversarial Review — READER-021 (`全平台适配与产品终验`)

- **Verdict:** **`needs_fix`**
- **Reviewed commit SHA:** `366aa4150ff0973fcd315be59f825929dd36993f`
- **Base commit (`main`):** `fff356c252033e2fd1191df5a553137b3f210b93`
- **Worktree / Branch:** `D:/autostack/.wt/reader-021/auto-reader` (`codex/reader-021-dev`, read-only inspection; zero files modified)

---

## Executive Summary

The **evidence integrity, SHA-256 bindings, Cargo.lock discipline (zero new crates, 550 packages), 257-row parity matrix audit, negative controls, and Plan §10 honesty disclosures** are all solid and independently verified. Core backend security properties hold on the happy path (salted SHA-256 PIN hashing with no plaintext on disk, `/lock/state` bypass blocked with `pin_required`, strictly allowlisted anonymous diagnostics preview with `enabled: false` / `zero_network: true`, honest Windows capability flags).

However, strict code inspection uncovered **4 MAJOR defects** (silent write error swallowing across all `platform_host.at` persistence calls, dead write-only `pf_win_epoch` wiring in `reading_page.at` + incomplete `window_id`/epoch validation in `save-progress`, unconditional `store.Init()` while locked in `app.at`, and `settings.at` handlers clobbering `safe_area_*`/ignoring HTTP failures/breaking PIN change) that require fixes and re-verification before sign-off.

---

## Checklist Summary (5 Review Dimensions)

| # | Dimension | Status | Notes |
|---|---|---|---|
| 1 | Implementation & security/privacy (`platform_host.at`, `api.at`, `app.at`, `settings.at`, `bookshelf.at`, `reading_page.at`) | **FAIL (`needs_fix`)** | Happy-path PIN/lock/diag/prefs logic is sound, but 4 MAJOR defects found (see below). |
| 2 | Verification harness (`tests/product/verify_reader_platforms.py`) | **PASS (with MINOR gaps)** | Genuine assertions and negative controls (2000px overflow, unnamed button, 4 matrix auditor negative controls, wrong PIN, lock bypass, stale epoch across cold restart, invalid locale, missing managed file). All Vue leaves `<= 10.000s` (max `V-03` `4.763s`). Minor gaps noted below. |
| 3 | Evidence & SHA-256 integrity (`docs/reports/reader-021.md`, `s01-delivery.json`, `docs/plans/evidence/021/`) | **PASS** | 12/12 artifact/evidence SHA-256s + `source_fingerprint` match disk byte-for-byte. `assist_engine_sha` template metadata (`7626a389...`) vs on-disk `engine.rs` (`fac6e46d...`) accurately distinguished. `git diff main -- Cargo.lock` is 0 bytes; workspace `Cargo.lock` has 550 packages (only `s01-0972ab47-back` -> `s01-9bbb441f-back`). All 5 suites verified: `gate-vue` 7/7, `gate-vm` 1/1, `reg-020` 7/7, `reg-019` 9/9, `reg-import` 30/30 (`platform_host.at`/`api.at` SHAs match `reg-import` `source_before`/`source_after`). |
| 4 | 257-row parity matrix & Plan §10 honesty | **PASS** | Independently verified exact 257 rows / 257 unique IDs (`242` primary + `15` cross-ref), excluded `{RDT-C04-010, RDT-C05-035, RDT-C08-001}`, summary table matches section counts (`48 / 136 / 52 / 16 / 5`), all 12 hardware-deferred 021 rows strictly `需复验`. Narrow viewports, CSS-only e-ink, and transition-3 shutdown notice honestly disclosed. |
| 5 | Visual inspection (all 5 screenshots) | **PASS (1 MINOR report inaccuracy)** | All 5 PNGs inspected via `read_file`. `v01-desktop-dark-1200x800.png`, `v01-portrait-375x812.png`, `v03-eink-settings-1200x800.png`, and `v06-applock-1200x800.png` match claims. One wording inaccuracy in report regarding `v08-vm-av-desktop.png` (see MINOR-6). |

---

## Findings by Severity

### CRITICAL
None.

### MAJOR

1. **MAJOR-1 — Silent error swallowing on every `mkdirs` / `write_with_backup` call in `src/back/platform_host.at`**
   - **Locations:** `src/back/platform_host.at:106, 122, 166, 168, 174, 198, 218, 239-240, 287, 313` (vs `src/back/library.at:322`, where `write_with_backup` returns `0` on success and negative codes `-2..-5` on failure).
   - **Evidence:** Every call discards the return code (`let _md int = ...`, `let _w int = ...`) and unconditionally returns `ok: true` (or reads back stale data in `platform_prefs_set_json`). If disk persistence fails:
     - `platform_lock_state_json` falsely returns `{"ok":true,"configured":true,"locked":true}` while leaving the app unlocked on disk.
     - `platform_lock_set_json` / `platform_lock_unlock_json` falsely confirm PIN changes/clears/unlocks.
     - `platform_diag_set_json` falsely confirms diagnostics opt-out.
     - `platform_session_claim_json` returns an unpersisted `window_epoch`, silently breaking the monotonic fencing invariant.
   - **Required fix:** Check return values of `mkdirs` and `write_with_backup` (`!= 0`) in every write path and return `pf_err("persist_failed", ...)` without claiming success.

2. **MAJOR-2 — Dead write-only `pf_win_epoch` wiring in `src/front/pages/reading_page.at` and incomplete fencing in `platform_session_save_progress_json`**
   - **Locations:**
     - `src/front/pages/reading_page.at:978-979, 3602-3607`
     - `src/back/platform_host.at:317-339`
   - **Evidence:**
     - `reading_page.at` hardcodes `var pf_win_id str = "win-main"` for every window/tab and calls `/api/library/platform/session/claim` in `.Init` to store `.pf_win_epoch`, **but never reads `.pf_win_epoch` anywhere in `src/` and never calls `/api/library/platform/session/save-progress`**. Actual reading-page progress saves bypass the window epoch fence completely.
     - `platform_session_save_progress_json` accepts `window_id` but never checks it against `it.window_id` (stale window passing the current epoch isn't rejected), skips checking when `window_epoch <= 0` / no session file exists, and uses `try { cur_ep = it.window_epoch } catch { }` defaulting `cur_ep` to `0` on malformed entries (silently disabling the fence).
   - **Required fix:** Wire `reading_page.at` progress saves through `/api/library/platform/session/save-progress` with a per-window/instance ID and `.pf_win_epoch` (or remove the claim claim/document backend-only scope accurately), and in `platform_session_save_progress_json` enforce `window_id` equality on current epoch, reject `window_epoch <= 0` when a session exists, and fail closed (`corrupt_window_sessions`) on malformed `window_epoch`.

3. **MAJOR-3 — `app.at` calls `store.Init()` unconditionally while locked, and `PfLockNow` does not lock the active session**
   - **Locations:** `src/front/app.at:147-153`, `src/front/pages/settings.at:2276-2285`
   - **Evidence:**
     - `app.at` renders `#app-lock-screen` properly when `.pf_locked == true` (zero book titles/body in DOM), **but still executes `store.Init()` on line 152**, which fetches `/api/library/books` and populates `st_cached_rows` with book titles/metadata in client state/memory while locked.
     - `settings.at` `.PfLockNow` sets `locked: true` on disk and only prints `"已锁定（重新载入即进入锁屏）"` without immediately locking the running shell, leaving open titles/sidebar visible until manual reload.
   - **Required fix:** Guard `if !.pf_locked { store.Init() }` in `app.at` `.Init` and call `store.Init()` only after successful `.PfUnlock`. Trigger an immediate shell lock transition or reload on `.PfLockNow`.

4. **MAJOR-4 — `settings.at` platform handlers clobber saved `safe_area_*`/display prefs, swallow HTTP errors, and break PIN rotation in UI**
   - **Locations:** `src/front/pages/settings.at:2244-2260, 2266, 2299-2302`
   - **Evidence:**
     - `.PfToggle` and `.PfLocale` mutate model state optimistically, discard the HTTP response (`let _r = Http.post_json(...)`), and POST hardcoded `keep_awake: false, always_show_status_bar: true, safe_area_top: 0, safe_area_bottom: 0, safe_area_left: 0, safe_area_right: 0`, silently overwriting any previously persisted values.
     - `.PfDiagToggle` (line 2301) similarly discards the HTTP response with optimistic mutation.
     - `.PfSetPin` (line 2266) hardcodes `current_pin: ""`, so once a PIN is set, changing it via the UI always fails with `invalid_pin` (no `current_pin` input exists).
   - **Required fix:** Preserve loaded `keep_awake` / `always_show_status_bar` / `safe_area_*` fields when posting prefs; parse and check `r.ok == true` on `.PfToggle`, `.PfLocale`, and `.PfDiagToggle` with rollback + error text on failure; add a `current_pin` input (or reuse/prompt clearly) for modifying an existing PIN.

### MINOR

1. **MINOR-1 — `platform_offline_manifest_json` & `platform_diag_preview_json` swallow `books_json()` refuse-to-load**
   - `src/back/platform_host.at:258-265, 350-367`. If `library.json` is corrupt (`books_json()` returns `""`), `offline-manifest` returns `ok: true, books: []` and `diagnostics/preview` silently reports `book_count: 0`. Surface an explicit error when `braw == ""` instead of masking corruption.
2. **MINOR-2 — `platform_lock_set_json` does not guard empty `pf_sha256` output**
   - `src/back/platform_host.at:47-52, 172-174`. If `ac_engine("sha256", ...)` fails/returns empty, `nhash` would be `""`, persisting `"pin_hash":""` while returning `ok: true, configured: true`. Check `if nhash == "" { return pf_err("hash_failed", ...) }`.
3. **MINOR-3 — `pf_rm` (`reduced_motion`), `pf_sr` (`screen_reader_hints`), and `pf_locale` (`locale`) are loaded in `app.at` but never applied to the UI**
   - `src/front/app.at:27-28, 64, 142-143`. No `dir="rtl"` for `ar`, no `lang`, no reduced-motion class. `V-03`/`V-04` only assert backend persistence and button label state for those fields.
4. **MINOR-4 — Static unconditional `"本机可读"` badge in `src/front/pages/bookshelf.at:390`**
   - Always displays `"本机可读"` regardless of `offline-manifest`'s per-book `available_offline` status (API check in `V-06` is genuine, but UI badge is not wired to it).
5. **MINOR-5 — Unmasked PIN inputs and no unlock rate-limiting**
   - `src/front/app.at:45-50`, `src/front/pages/settings.at:1267-1272`. Matches repo's `sy_pass` convention (no `type: "password"` usage exists in `src/front/`), so note as an AutoUI capability gap. Also no lockout/backoff on `/api/library/platform/lock/unlock` for 4-digit PIN (low risk on loopback).
6. **MINOR-6 — Minor visual description mismatch for `v08-vm-av-desktop.png`**
   - `docs/reports/reader-021.md:77` states `epub_a` wide table overlaps "右下浮动按钮" (bottom-right). In the actual screenshot (`docs/plans/evidence/021/gate-vm/v08-vm-av-desktop.png`), the `"有声书配对"` floating button is at the **bottom-left** overlapping `r2c1`, and a separate blue rectangle overlaps `列12`/`r1c12` on the right side.
7. **MINOR-7 — `#mobile-bottom-nav` sits below the fold on tall pages**
   - `src/front/app.at:111-127` is inside a scrollable `flex-col` rather than sticky/fixed, so it is not visible in `v01-portrait-375x812.png` without scrolling (already disclosed honestly in report).
8. **MINOR-8 — Minor harness coverage/doc discrepancies in `tests/product/verify_reader_platforms.py`**
   - `V-04` audits unnamed buttons only on `/` and `/settings` (not `/book/:id` or `/book/:id/chapter/1`).
   - `V-06` does not test changing an existing PIN (non-empty `pin` + `current_pin`), nor does it click `PfSetPin`/`PfLockNow`/`PfClearPin` UI buttons.
   - `V-07` docstring (line 772) says `3 explicit negative controls`, while the code runs `4` (`missing_row_256`, `duplicate_row`, `same_count_duplicate_id`, `simulator_as_hardware`).
   - `V-08` only asserts `len(frames) >= 1` and copies `av-evidence.json` (the transition-3 shutdown route error for `/book/18f49ede-...` is honestly disclosed in the report).
9. **MINOR-9 — `platform_lock_set_json` implicitly clears `locked: true` to `false` on PIN change**
   - `src/back/platform_host.at:174`. Requires matching `current_pin`, so not a bypass, just worth making explicit.
10. **MINOR-10 — Non-constant-time hash comparison**
    - `src/back/platform_host.at:163, 214` uses `!=`. Negligible risk on loopback desktop API, noted for completeness.

---

## Verified Integrity Details (Exact Disk Matches)

- `s01-delivery.json`: `94d4baa6703d9a7c97ea89db58f8ba3bbf697c8cc9503c5829b21ee15b7ee8da`
- `s01-9bbb441f-back.exe`: `352c4b0d798b48eaceb59a1d77f402d48fe9b11dda9d19765722fc7b2ea0b1cb`
- `source_fingerprint`: `993a4bd0eb9424c0cc1f672c3aed57fb39ff666128b96d460e4eb21359f0e4e2`
- `ui-s01.json`: `0cc1fcf4e055749380e0e72564d5e1b6d3c8fbd2346a5e062c0f1ca77689def9`
- `engine_manifest`: `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b`
- `av-routes-v1.json`: `a52a1d27225ef9c6a02374681f96d1e19216bdc96d3438a870f4ad741b6d9574`
- `ws/s01/rust-workspace/Cargo.lock` (550 pkgs): `a236aed4231b82401a9ca544edbc614f292ac59f3af80c2486d6d2e58adee338` (vs `reader-020` 550 pkgs, only `s01-0972ab47-back` -> `s01-9bbb441f-back`; repo `git diff main -- Cargo.lock` = 0 bytes)
- `assist_engine_sha` (template field in `s01-delivery.json`): `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639`
- On-disk `src/back/reader_assist/engine.rs`: `fac6e46d783aa07b08fa41eb2ea9abb3b3d1bc46a3d1805356c6b3ae9f74e125`
- Evidence files:
  - `gate-vue/summary.json`: `867908c0fd2e922a9908a23caca9350261b190c9d7b744fe3d8f5dc6ceb3bd21` (7/7 PASS, max `4.763s`)
  - `gate-vm/summary.json`: `68d028e8f4b39c23c1f28b53a5e3e9fe38112e157281062355db6db446b711e0` (1/1 PASS, `6.620s`)
  - `reg-020/summary.json`: `a9fa2efd9f995e8aca438f87e600cbe2693bb0ab17a231c07646fe1534aa6227` (7/7 PASS, max `4.565s`)
  - `reg-019/summary.json`: `78d9b844b7354db7323774c7cb576e1311cf15a6fe00af06a082606be19d829b` (9/9 PASS, max `3.393s`)
  - `reg-import/results.json`: `f20dac542f72c51ea17c5cc3260b0fb52fc9f92999f669cf8b8d1d2d8b27b44a` (30/30 PASS; `platform_host.at` `d5dd7916...` & `api.at` `8d0876fd...` match disk byte-for-byte)
- Matrix counts verified independently: `015:55 (18/29/6/2/0, x4)`, `016:13 (0/13/0/0/0, x0)`, `017:26 (3/18/2/2/1, x0)`, `018:59 (17/31/11/0/0, x0)`, `019:37 (8/17/12/0/0, x7)`, `020:43 (2/16/21/0/4, x3)`, `021:24 (0/12/0/12/0, x1)` -> **Total `257` (`48/136/52/16/5`, `15` cross-ref, `242` primary)**.
