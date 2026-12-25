# Independent Adversarial Final Re-Review (`r2`) — READER-021 (`全平台适配与产品终验`)

- **Verdict:** **`PASS`** (with MINOR items noted below; **zero CRITICAL**, **zero MAJOR**)
- **Reviewed commit SHA:** `90812e3f4897c7190fef9d997d345c177358601c`
- **Previous reviewed commit (`r1`, `needs_fix`):** `366aa4150ff0973fcd315be59f825929dd36993f`
- **Base commit (`main`):** `fff356c252033e2fd1191df5a553137b3f210b93`
- **Worktree / Branch:** `D:/autostack/.wt/reader-021/auto-reader` (`codex/reader-021-dev`, read-only; zero files modified)

---

## Executive Summary

All **4 `r1` MAJOR defects** are genuinely closed in source code and exercised by strengthened automated tests, all **5 evidence suites** pass on the frozen `r2` build (`gate-vue` 7/7 with max leaf `5.819s <= 10.000s`, `gate-vm` 1/1, `reg-020` 7/7, `reg-019` 9/9, `reg-import` 30/30), **12/12 artifact/evidence SHA-256 hashes + `source_fingerprint` + `reg-import` source SHAs** match disk byte-for-byte, `Cargo.lock` discipline holds (`git diff main -- Cargo.lock` = 0 bytes, workspace 550 packages, zero new external crates), the **257-row Readest parity matrix** is intact (`242` primary + `15` cross-ref, all 12 hardware-deferred 021 rows strictly `需复验`), and all **5 screenshots** visually match report claims.

Three small **MINOR** technical gaps remain (most notably: bare `motion-reduce` class in `app.at:64` has **0 matching CSS rules** in compiled `index.css`, and `platform_session_save_progress_json` rejects `< cur_ep` rather than `!= cur_ep`), none of which block sign-off.

---

## `r1` Finding Closure Table

| `r1` ID | Severity | Status | Verified Evidence |
|---|---|---|---|
| **MAJOR-1** | MAJOR | **CLOSED** | Checked every persistence call in `src/back/platform_host.at` — **4/4 `mkdirs`** (lines `119, 189, 281, 333`) and **7/7 `write_with_backup`** (lines `137, 193, 207, 228, 256, 284, 367`) check `!= 0` and return `pf_err("persist_failed", ...)`. Zero silent swallowing remains. |
| **MAJOR-2** | MAJOR | **CLOSED** | `src/front/pages/reading_page.at` generates per-mount `.pf_win_id = "win-" + ("" + Time.now_ms())` (line `3610`), defines `r21_save_progress` (lines `341–346`), and routes all **7** former `/api/library/progress` POST sites (lines `5310, 5363, 5415, 5451, 5684, 5779, 5834`) through `/api/library/platform/session/save-progress`. Zero raw `/api/library/progress` POST calls remain outside `r21_save_progress` fallback (only 2 GET reads and 2 pre-existing `/api/library/progress-v2` AutoDown anchor writes). `src/back/platform_host.at` `platform_session_claim_json` (`345–348`) and `platform_session_save_progress_json` (`379–395`) reject `window_epoch < 0` (`invalid_session_epoch`), reject `window_epoch <= 0` when session exists, reject `window_epoch == cur_ep && wid != cur_wid`, and fail closed (`corrupt_window_sessions`) on malformed `window_epoch` via `pf_parse_pos_int`. Verified in `V-05` (`0.363s`). *(See new MINOR-2 below on `window_epoch > cur_ep`.)* |
| **MAJOR-3** | MAJOR | **CLOSED** | `src/front/app.at` checks `/api/library/platform/lock` before loading books, calls `store.SetAppLocked(.pf_locked)`, guards `if !.pf_locked { store.Init(); store.RefreshOfflineManifest() }` (lines `152–155`), and calls `store.Init()` + `store.RefreshOfflineManifest()` only after `.PfUnlock` succeeds (lines `166–168`). `src/front/pages/settings.at` `.PfLockNow` (lines `2347–2354`) immediately calls `store.SetAppLocked(true)`, which flips `app.at`'s `.pf_locked || .store.app_locked` guard without reload. Verified by Playwright request interception in `V-06` (`4.850s`). |
| **MAJOR-4** | MAJOR | **CLOSED** | `src/front/pages/settings.at` loads and preserves `pf_keep_awake`, `pf_status_bar`, `pf_sa_top/bottom/left/right` (lines `249–254, 2246–2251`), passes them in `.PfToggle`/`.PfLocale` POSTs, parses and checks `r.ok == true` on `.PfToggle`/`.PfLocale`/`.PfDiagToggle` (lines `2284–2302, 2313–2327, 2378–2386`) with error display and no optimistic clobber, and adds `.pf_cur_pin` input (lines `1286–1291`) wired to `.PfSetPin` (line `2333`) and `.PfClearPin` (line `2361`). Verified in `V-03` (`5.819s`) and `V-06`. |
| **MINOR-1** | MINOR | **CLOSED** | `platform_diag_preview_json` (lines `309–318`) and `platform_offline_manifest_json` (lines `415–432`) return `pf_err("corrupt_library", ...)` when `books_json() == ""` or parsing fails. |
| **MINOR-2** | MINOR | **CLOSED** | `platform_lock_set_json` (lines `182–184, 202–204`) and `platform_lock_unlock_json` (lines `249–251`) return `pf_err("hash_failed", ...)` on empty `pf_sha256` output. |
| **MINOR-3** | MINOR | **PARTIAL** | `app.at:64` appends literal class `"motion-reduce"` when `.pf_rm == true`, and `V-03` asserts it on `#app-shell-root`. **However, compiled `index.css` has `0` occurrences of `motion-reduce` / `prefers-reduced-motion` / `transition-none` / `animate-none`** (see new MINOR-1). `locale`/`screen_reader_hints` scope honestly disclosed in report. |
| **MINOR-4** | MINOR | **CLOSED** | `src/front/book_store.at` adds `offline_ready_n`/`offline_total_n` + `RefreshOfflineManifest`; `src/front/pages/bookshelf.at:390–396` renders reactive `本机可读 (ready/total)` or missing-count badge. Confirmed visually (`本机可读 (8/8)`) in both `v01` PNGs. |
| **MINOR-5** | MINOR | **DISCLOSED (non-blocking)** | Unmasked PIN inputs honestly disclosed in `docs/reports/reader-021.md` §5 (AutoUI lacks `type: "password"`). Loopback unlock rate-limit remains absent (low risk). |
| **MINOR-6** | MINOR | **CLOSED** | `docs/reports/reader-021.md` §4 accurately describes `有声书配对` floating button at **bottom-left** (`r2c1`) and blue rectangle at right (`列12`/`r1c12`). Confirmed visually in `v08-vm-av-desktop.png`. |
| **MINOR-7** | MINOR | **DISCLOSED (non-blocking)** | `#mobile-bottom-nav` below fold on tall scrollable pages honestly disclosed in report §4. |
| **MINOR-8** | MINOR | **CLOSED** | `verify_reader_platforms.py:849` docstring updated to `4 explicit negative controls`; `V-03`, `V-05`, and `V-06` all strengthened as claimed. (`V-04` button-name audit still covers `/` and `/settings` only — acceptable.) |
| **MINOR-9** | MINOR | **CLOSED** | `platform_lock_set_json` (line `206`) sets `let keep_locked bool = has_existing && was_locked`. Verified in `V-06` (rotating `2468 → 1357` while locked returns `locked: true` and rejects old PIN `2468`). |
| **MINOR-10** | MINOR | **DISCLOSED (non-blocking)** | Loopback `!=` hash comparison noted in `r1`, negligible local risk. |

---

## New Findings (Grouped by Severity)

### CRITICAL
None.

### MAJOR
None.

### MINOR

1. **MINOR-1 (new, partial `MINOR-3` closure) — Bare `motion-reduce` class in `src/front/app.at:64` has no compiled CSS rule**
   - In `D:/autostack/plan-artifacts/reader-021/build/ui-s01/assets/index.css`: `grayscale` appears `12` times, `contrast-125` appears `1` time, while `motion-reduce`, `prefers-reduced-motion`, `transition-none`, and `animate-none` all appear **`0` times** (same in all other CSS files under `plan-artifacts/reader-021/build/`).
   - In Tailwind CSS, `motion-reduce:` is a media-query variant prefix rather than a standalone utility class. So `V-03`'s `'motion-reduce' in cls` passes on the DOM string without any actual CSS transition/animation suppression. Consider adding an explicit `.motion-reduce` CSS rule (or `motion-reduce:*` utilities) in a future polish pass, or clarifying the report wording.

2. **MINOR-2 (new) — `platform_session_save_progress_json` does not reject future/fabricated `window_epoch > cur_ep`**
   - `src/back/platform_host.at:393`: `if window_epoch <= 0 || window_epoch < cur_ep || (window_epoch == cur_ep && wid != cur_wid)` blocks stale epochs, zero epoch, and same-epoch `window_id` spoofing, **but allows `window_epoch > cur_ep`** (e.g., `window_epoch: 999` with an arbitrary `window_id`). Changing the condition to `window_epoch != cur_ep || wid != cur_wid` makes the fence strict.

3. **MINOR-3 (new, minor edge cases)**
   - `src/front/pages/reading_page.at:345`: `r21_save_progress` falls back to `/api/library/progress` when `pf_win_epoch == 0` (if claim failed or raced before `.Init` resolved). `Time.now_ms()` (line `3610`) also has 1ms resolution (collision possible if two tabs mount in the same ms).
   - `src/front/pages/reading_page.at:5079, 5096`: two pre-existing AutoDown anchor-save handlers post directly to `/api/library/progress-v2` (outside the epoch-fenced route).
   - `src/front/app.at:147–155`: if `/api/library/platform/lock` fails or returns `corrupt_lock`, `.pf_locked` stays `false` and `store.Init()` executes (fail-open on corrupt lock state; valid locked state is properly guarded).
   - `src/front/pages/settings.at:2336`: `.PfSetPin` sets static label `"已设置 4 位 PIN（未锁定）"` instead of branching on `r.locked` (cosmetic only; unreachable while locked behind `#app-lock-screen`).

---

## Independent Verification Summary

### 1. Evidence Suites (All 5 Green & Bound to `r2` Artifacts)
All 4 `Inputs`-based suites bind `inputs_sha256: 17da178dac598d5e9920917238681936bd812e74eb82fe7a92336dc8f8452a84` and `backend_sha256: 181229d8fb5cfc46bcb0f437c2d372ae3eecd5cd6a74094f7a65e1d43b6e7d7d`:
- **`gate-vue`**: **7/7 PASS** (`all_ok: true`, total `22.179s`; all leaves `<= 10.000s`: `V-01` `3.951s`, `V-02` `3.076s`, `V-03` `5.819s`, `V-04` `4.110s`, `V-05` `0.363s`, `V-06` `4.850s`, `V-07` `0.010s`).
- **`gate-vm`**: **1/1 PASS** (`V-08` `6.186s`).
- **`reg-020`**: **7/7 PASS** (`all_ok: true`, total `11.713s`, max `V-06b` `5.212s`).
- **`reg-019`**: **9/9 PASS** (`all_ok: true`, total `10.390s`, max `V-06b` `3.398s`).
- **`reg-import`**: **30/30 PASS** (`passed: true`, `source_unchanged: true`, `binary_sha256: 181229d8fb5cfc46bcb0f437c2d372ae3eecd5cd6a74094f7a65e1d43b6e7d7d`; `src/back/platform_host.at` `c094ecec2e98f71b1fbcb3ad8f0390de1680e3cf8a8844e9bfb2568d331f34ca` and `src/back/api.at` `8d0876fdad0f1dcabb0296998b6018bee9ada2168ad2da248f72b3445dea24d8` match disk byte-for-byte in both `source_before` and `source_after`).

### 2. SHA-256 & `Cargo.lock` Integrity (100% Match)
- `s01-delivery.json`: `17da178dac598d5e9920917238681936bd812e74eb82fe7a92336dc8f8452a84` (MATCH)
- `s01-9bbb441f-back.exe`: `181229d8fb5cfc46bcb0f437c2d372ae3eecd5cd6a74094f7a65e1d43b6e7d7d` (MATCH)
- `source_fingerprint`: `2b31bc5a37cd3e610a8102a146dfc4f127e4ecc44ebb07eb8da5749f0e0b1e9c` (MATCH)
- `ui-s01.json`: `26614ba2f77c7e8d8645fa6452ff02da18b5b281ed636b335e16402b7fbe5959` (MATCH)
- `engine_manifest`: `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` (MATCH)
- `av-routes-v1.json`: `d0b4a85341de24ce237eb6e266d611b5fe5c7d4aa0568b058e259e3d01b46a58` (MATCH)
- `ws/s01/rust-workspace/Cargo.lock`: `a236aed4231b82401a9ca544edbc614f292ac59f3af80c2486d6d2e58adee338` (MATCH, exact **550 packages**; vs `reader-020` only `s01-0972ab47-back` → `s01-9bbb441f-back`)
- Repo `git diff main -- Cargo.lock`: **0 bytes**
- `assist_engine_sha` (template metadata in `s01-delivery.json`): `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639`
- On-disk `src/back/reader_assist/engine.rs`: `fac6e46d783aa07b08fa41eb2ea9abb3b3d1bc46a3d1805356c6b3ae9f74e125` (MATCH)
- Evidence files: `gate-vue/summary.json` `f514cf42...`, `gate-vm/summary.json` `2036a2b2...`, `reg-020/summary.json` `af0b6e5d...`, `reg-019/summary.json` `54efadad...`, `reg-import/results.json` `f99dfde2...` (ALL MATCH)

### 3. Visual Inspection (All 5 Screenshots via `read_file`)
- `v01-desktop-dark-1200x800.png`: Clean dark theme, sidebar, 4-column grid, dynamic `本机可读 (8/8)` badge.
- `v01-portrait-375x812.png`: Responsive 2-column grid, top bar, `本机可读 (8/8)` badge, zero horizontal overflow.
- `v03-eink-settings-1200x800.png`: All 3 toggles on (`高对比度：开`, `减少动画：开`, `电子墨水模式：开`), page rendered in `grayscale contrast-125`, new `当前 PIN（修改/清除时填）` input cleanly aligned.
- `v06-applock-1200x800.png`: Clean centered lock screen with zero sidebar, zero book titles, zero body text leaked.
- `v08-vm-av-desktop.png`: Real Windows Desktop AV WebView2 rendering `epub_a` ch1; pre-existing overlaps accurately described (`有声书配对` bottom-left at `r2c1`, blue rectangle right at `列12`/`r1c12`).

### 4. 257-Row Parity Matrix & Plan §10 Honesty
- Independently verified `docs/research/readest/ownership.md`: exact **257 rows / 257 unique IDs** (`242` primary + `15` cross-ref), excluded `{RDT-C04-010, RDT-C05-035, RDT-C08-001}` absent, summary counts exact (`48 / 136 / 52 / 16 / 5`), and all **12** hardware-deferred `READER-021` rows (`RDT-C01-045/054`, `RDT-C02-032/033/034/042/043/046/047/050/060`, `RDT-C05-039`) strictly `需复验`. Plan §10 platform/hardware boundaries remain honestly disclosed.
