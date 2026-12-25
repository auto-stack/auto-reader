# READER-019 r1 Independent Review

- **plan_id**: `READER-019` (`书源、传输与数据管理`) · `plan_revision: 1`
- **review_round**: `r1`
- **commit**: `02f5a483c2cee1902323820c6b3fbf4270a789cc` (`codex/reader-019-dev`, clean working tree)
- **worktree**: `D:/autostack/.wt/reader-019/auto-reader`
- **reviewer**: `reviewer-019-r1` (independent read-only subagent; zero file edits, zero commits)
- **verdict**: **`needs_fix`**

The core architecture of READER-019 is strong: zero new Cargo crates were added (`pac.at` unchanged), Rust sidecar operations in `src/back/reader_assist/engine.rs` cleanly enforce symlink/path isolation, HTML sanitization, cross-origin `Authorization` stripping, and preflight integrity checks, and the visual screenshots confirm genuine light/dark rendering with zero clipping or narrow-viewport overflow. However, three concrete **`MAJOR`** defects prevent sign-off in r1: (1) all five `#sources-panel` import handlers in `bookshelf.at` call `store.Init()` (which is a no-op once `.initialized == true`) instead of `store.Reload()`, so newly imported books never appear on the bookshelf in the UI; (2) backup/restore/migration do not rewrite `record.managed_path` inside `removed.jsonl`, leaking absolute paths into `reader-backup/v1` ZIPs and leaving restored/migrated removed books pointing at the old root; and (3) `V-05` tests PDF page bookmarks with an invented, unused `pdf-page-<bid>.json` file instead of the real Reader bookmark API, omits the second AutoDown revision, and does not verify reopened book content, original file SHA-256 readback, or removed-book restoration on the restored root. Five targeted `MINOR` items are also logged below.

---

## 1. Evidence & Artifact SHA Cross-Check

| Artifact / Suite | Claimed (`docs/reports/reader-019-sources.md` / manifest) | Independently Verified | Match |
|---|---|---|---|
| `git HEAD` / branch / tree | `02f5a483c2cee1902323820c6b3fbf4270a789cc` / `codex/reader-019-dev` / clean | `02f5a483c2cee1902323820c6b3fbf4270a789cc`, empty `git status --short` | EXACT |
| `pac.at` (zero new crates) | No new Cargo dependencies | `git diff 02f5a48^ 02f5a48 -- pac.at` is empty | EXACT |
| `s01-delivery.json` SHA-256 | `07e69f0ceca14e221312c97c49cba2a015f9c97880cb24f15ceb7910222d80ed` | `07E69F0CECA14E221312C97C49CBA2A015F9C97880CB24F15CEB7910222D80ED` | EXACT |
| `s01-4e66575f-back.exe` SHA-256 | `6f7b9616a0c3174c59b367aebdebae2c58d05eb447d2bd9bd90551b97d707c6b` | `6F7B9616A0C3174C59B367AEBDEBAE2C58D05EB447D2BD9BD90551B97D707C6B` | EXACT |
| `ui-s01.json` / `av-routes-v1.json` / `engine-assets/manifest.json` | `172f0c03...` / `272f48b9...` / `b4cdbc4a...` | All three match `s01-delivery.json` and disk byte-for-byte | EXACT |
| Build snapshot `ws/s01` vs frozen commit | Same source tree | All 11 modified/new `src/` files match byte-for-byte (including `rust-workspace/.../reader_assist.rs` = `38497eb8859d...`) | EXACT |
| Report `assist_engine_sha` row | Lists `7626a389...` labeled as `src/back/reader_assist/engine.rs` | `s01-delivery.json` holds `7626a389...`, but actual `engine.rs` SHA-256 on disk & in `ws/s01` is `38497eb8859db960e14266ec4af9055ce967257a713879a8af54632c6e72242a` | **MISMATCH (MINOR #4)** |
| `gate-vue/summary.json` | 8/8 PASS, `8.664s`, max `V-06b` `3.626s`, `all_ok: true` | 8/8 `ok: true`, sum `8.664s`, max `3.626s <= 10.000s`, exact `inputs_sha256` & `backend_sha256` | EXACT |
| `gate-vm/summary.json` & `av-evidence.json` | `V-06c` PASS, `6.528s`, `all_ok: true` | `ok: true`, `6.528s`, exact SHAs, `frames_rendered: 45` (pre-existing shutdown transition 3 route error undisclosed — MINOR #4) | PARTIAL (MINOR #4) |
| `gate-import/results.json` | 30/30 PASS (`--server rust`) | 30/30 `PASS`, `passed: true`, exact `binary_sha256` and exact per-file SHAs matching `02f5a48` (`commit` field records parent `04b5667c` pre-commit) | EXACT |

---

## 2. Verification & Acceptance Checklist

| Area / ID | Requirement Summary | Status | Notes |
|---|---|---|---|
| **AC-01** | Folder/drag-drop/watch enter unified managed transaction; group failure recoverable; originals & IDs intact | **PASS** (minor test gap) | `source_folders.at` + `folder_scan` solid; `V-01` exercises real group-write failure, retry without dup, watch/off, revoke, source immutability. See MINOR #5 for `chapter_count`/digest check. |
| **AC-02** | OPDS/Calibre, selective web clip, LocalSend, ABS complete with cancel/idempotency/restart receipts | **PARTIAL** | Backend flows (`V-02`–`V-04`) work well, except `opds_pse_page_json` omits catalog auth headers & clobbers multi-stream state (MINOR #1), and UI omits OPDS next-page / web chapter-selection controls (MINOR #2). |
| **AC-03** | Restored isolated root reads back all supported objects; failure & cache clear never harm original library | **FAIL** | **MAJOR #2**: `removed.jsonl` retains source absolute `managed_path` across backup/restore/migrate. **MAJOR #3**: `V-05` fakes PDF bookmark (`pdf-page-*.json`), lacks 2nd AutoDown revision, and skips reopening restored content/originals. |
| **AC-04** | Dual-backend UI, import regression, screenshots, and host boundaries verified | **FAIL** | **MAJOR #1**: `#sources-panel` import handlers call `store.Init()` (no-op) instead of `store.Reload()`, so UI bookshelf never updates after import. Visual screenshots and 30/30 import regression pass. |
| **AC-05** | Independent frozen-commit audit of code, tests, evidence, and SD-01..SD-04 | **COMPLETE (`needs_fix`)** | Conducted on `02f5a483c2cee1902323820c6b3fbf4270a789cc`; 3 `MAJOR` + 5 `MINOR` findings below. |
| **V-01** | Same-name distinct, dup skip, corrupt reject, AutoDown single-book, tree groups, group-fail retry, watch/revoke, source immutable | **PASS** (MINOR #5) | Real backend & disk assertions; add `chapter_count == 2` and managed-vs-source SHA verification. |
| **V-02** | Loopback OPDS/Calibre Basic Auth (401+200), pagination + cycle reject, subscribe idempotent, corrupt reject, PSE online-only + cancel | **PARTIAL** (MINOR #1, #5) | Mock server bypassed auth on `/pse/`, masking missing auth in `opds_pse_page_json`; add EPUB open & PSE broken/out-of-range page assertions. |
| **V-03** | 3-ch novel selective import (ch1 & ch3 only, sanitized), bad ch zero write, cross-origin auth strip, one-shot inbox | **PASS** | All assertions real and strong (independent ZIP inspection of XHTML, real two-origin HTTP redirect test, idempotent inbox drain). |
| **V-04** | Live 2-backend LocalSend reject/accept/SHA/idempotent, restart reconcile `paused`, ABS 2-ep sync/play/offline/progress | **PASS** | Real dual `s01-4e66575f-back.exe` instances and loopback ABS PATCH log verification. |
| **V-05** | Mixed library backup ZIP independent check, isolated restore & reopen readback of all objects | **FAIL** (**MAJOR #2, #3**) | Fake `pdf-page-<bid>.json` file, single AutoDown revision, no chapter/file-digest readback on restored root, `removed.jsonl` absolute path leak. |
| **V-05b** | Active-root refusal, corrupt manifest, traversal, digest mismatch, dangling ann ref, low space, interrupted commit, byte-identical original | **PASS** | All 7 negative cases + full directory SHA snapshot equality verified. (See MINOR #3 for bounded read & subdir isolation hardening.) |
| **V-06** | `AUTO_READER_DATA` refusal, real migration preview/confirm/restart, cache scan/clear safety | **PASS** (affected by **MAJOR #2**) | Real isolated `USERPROFILE`/`HOME` restart test passes; migration also copies `removed.jsonl` without rewriting `managed_path`. |
| **V-06b** | Vue UI 1200×800 light/dark, 480×900 narrow, IME, modals, preflight-error, zero `pageerror` | **PARTIAL** (**MAJOR #1**, MINOR #2) | Layout/theme/IME/preflight-error pass; never executed an actual UI import through `#sources-panel` (missed `store.Init()` no-op) or `#transfer-cancel-modal` / focus restore. |
| **V-06c** | Real desktop AV WebView2 launch, `av-evidence.json`, rendered screenshot | **PASS** (MINOR #4) | Real WebView2 window rendered `epub_a` (`45` frames); disclose shutdown transition 3 route error and `epub_a` table overlap in report. |
| **Gate-Import** | Existing `verify_import_transport.py --server rust` regression | **PASS** | 30/30 PASS against frozen binary & source tree. |
| **SD-01..SD-04** | `real-library.md`, `library-workspace.md`, `readest-interface-parity.md`, `sources-and-backup.md` + Plan §10 boundaries | **PASS** | Accurate, thorough, and honest about all Plan §10 non-goals (no in-place delete propagation, no logged-in web clip/browser ext/mail/Calibre direct push/cloud cred sync, OS share receiver deferred to `READER-021`). |
| **Visual / UI** | All 6 PNGs inspected via `read_file` (`high` resolution) | **PASS** | Crisp light & genuine dark mode (`bg < 80`, high contrast), clean 480×900 wrapping, zero text/button clipping, clear red `#backup-preflight-error` banner. |
| **Security / Atomicity** | Zero creds/Notes in backup, XSS strip, cross-origin auth strip, staging cleanup, atomic rename, isolation | **PARTIAL** (**MAJOR #2**, MINOR #1, #3) | Credentials/Notes excluded and HTML sanitization is strict allowlist; fix `removed.jsonl` path rewrite, PSE auth, bounded ZIP read, and subdir restore guard. |

---

## 3. Visual Screenshot Audit

All 6 committed screenshots in `docs/plans/evidence/019/` were inspected directly:
- `gate-vue/v06-sources-desktop-1200x800.png`: Clean light layout; `#sources-panel` displays all 3 tabs, IME-composed `测试目录`, `包含子目录：开`, `授权目录`, and `#folder-grant-modal` (`目录授权（只读副本，绝不删除原目录文件）`) with full legibility and zero clipping.
- `gate-vue/v06-sources-dark-1200x800.png`: Genuine dark mode confirmed (dark charcoal surfaces, crisp white/light-gray text, purple primary accents, dark book card); zero white washout.
- `gate-vue/v06-sources-narrow-480x900.png`: Clean narrow responsive wrapping (2-row header actions, wrapped `#sources-panel` `传输与剪藏` controls), zero horizontal overflow.
- `gate-vue/v06-backup-desktop-1200x800.png`: Clear `备份、恢复与数据管理` section with explicit Notes/credential exclusion copy, inputs/buttons cleanly aligned, and red-bordered `#backup-preflight-error` (`校验失败 · 原书库未改动` / `backup_not_found: backup zip not found`) clearly readable.
- `gate-vue/v06-backup-dark-1200x800.png`: Genuine dark mode confirmed across settings and `#backup-panel` (note: bottom migration/cache buttons sit below the 800px fold due to page length, non-blocking).
- `gate-vm/v06-vm-av-desktop.png`: Real desktop WebView2 rendering of `epub_a` (`第一章 山居与论语`, ruby, code, math, footnotes, table), with the same pre-existing `epub_a` table/button overlap noted in READER-018.

---

## 4. Findings

### MAJOR Findings (Must Fix Before Merge)

#### MAJOR #1 — `#sources-panel` import handlers call `store.Init()` (no-op) instead of `store.Reload()`
- **Location**:
  - `src/front/pages/bookshelf.at:2254` (`SrcFolderImport`)
  - `src/front/pages/bookshelf.at:2330` (`SrcOpdsDownload`)
  - `src/front/pages/bookshelf.at:2341` (`SrcOpdsSubSync`)
  - `src/front/pages/bookshelf.at:2365` (`SrcWebImport`)
  - `src/front/pages/bookshelf.at:2403` (`SrcLsAccept`)
  - `src/front/book_store.at:62-63` (`.Init -> { if .initialized { return } }`)
- **Problem**: Once the bookshelf widget mounts, `store.initialized` is `true`, so `store.Init()` returns immediately without fetching `/api/library/books` or `/api/library/catalog`. All five source-import actions in `#sources-panel` therefore leave the bookshelf stale until a full browser reload — breaking Plan §1.1 ("成功后能从正式书架打开原书") and §5 图 12 ("必须可观察的变化"). Contrast with `UndoLastBatch` (`bookshelf.at:1697`) and `RetryLibrary` (`bookshelf.at:1714`), which correctly call `store.Reload()`.
- **Fix Criteria**:
  1. Replace all five `store.Init()` calls in `bookshelf.at` (`:2254, :2330, :2341, :2365, :2403`) with `store.Reload()`.
  2. In `tests/product/verify_sources_backup.py` `case_v06b`, execute a real import from `#sources-panel` (e.g., grant + import a real folder containing a sample book) and assert the newly imported book's title appears on the bookshelf **without** reloading the page.

#### MAJOR #2 — `removed.jsonl` `record.managed_path` is not rewritten during backup, restore, or data-root migration
- **Location**:
  - `src/back/reader_assist/engine.rs:5065` (`r19_backup_create_op`)
  - `src/back/reader_assist/engine.rs:5342` (`r19_backup_restore_op`)
  - `src/back/reader_assist/engine.rs:5417` (`r19_data_root_migrate_op`)
  - Reference schema: `src/back/library.at:1576-1591` (`remove_book` writes `{"book_id":...,"removed_at":0,"record":{"managed_path":"<abs_path>",...}}` per line)
- **Problem**: Only `library.json` has its `managed_path` rewritten to relative `books/...` in backup ZIPs and back to `<target_dir>/books/...` on restore/migration. `removed.jsonl` is copied verbatim, which:
  1. Leaks source-machine absolute paths into `reader-backup/v1` ZIPs, violating Plan §5.4 ("排除...绝对路径依赖").
  2. Leaves restored and migrated `removed.jsonl` entries pointing to the old data root; calling `restore_book` on a removed book in the new root produces a book record pointing outside `<target_dir>` that fails to open if the old root is absent.
- **Fix Criteria**:
  1. Add JSONL path-rewriting helpers in `engine.rs` for `removed.jsonl` (rewriting `record.managed_path` to relative `books/...` in `r19_backup_create_op`, and to `<target_dir>/books/...` in `r19_backup_restore_op` and `r19_data_root_migrate_op`).
  2. In `V-05`, independently assert that `removed.jsonl` inside the backup ZIP contains relative `books/...` paths (no source absolute path), and after reopening on `restore_dir`, restore `ids['rm']` via the real API and assert its `managed_path` resides under `restore_dir` and its chapter opens cleanly.

#### MAJOR #3 — `V-05` uses an invented unused PDF bookmark file, omits the 2nd AutoDown revision, and lacks reopened content/original-file verification
- **Location**:
  - `tests/product/verify_sources_backup.py:713` (single AutoDown revision)
  - `tests/product/verify_sources_backup.py:752-754, 813-815` (invented `pdf-page-<bid>.json`)
  - `tests/product/verify_sources_backup.py:797-817` (shallow reopen assertions)
- **Problem**:
  1. **Fake PDF bookmark**: `_build_mixed_library` writes `books/<hash>/pdf-page-<bid>.json` directly to disk and checks that the file was copied. No file in `src/back/` ever reads or writes `pdf-page-*.json`; Reader stores PDF page bookmarks via `POST /api/library/annotations` (`kind: "bookmark"`, `chapter_number: 2`, `para_idx: -1`) in `annotations/<book_id>.json`.
  2. **Missing 2nd AutoDown revision**: Plan §6 `V-05` explicitly requires "AutoDown 两修订", whereas `_build_mixed_library` imports only one (`edition: "r1"`).
  3. **Incomplete reopen readback**: On `b2` (`restore_dir`), `case_v05` checks only book IDs, EPUB annotation list, TXT progress, `covers/` directory non-emptiness, and the fake `pdf-page-*` file. It never verifies that restored `managed_path`s point inside `restore_dir`, that restored originals match pre-backup SHA-256 byte-for-byte ("原件逐字"), that restored books actually open and return chapter text (TXT/MD/EPUB/AD) and PDF session open, or that restored cover metadata resolves cleanly via `/api/library/catalog`.
- **Fix Criteria**:
  1. Create a real PDF page bookmark through `POST /api/library/annotations` (`kind: "bookmark"`, `chapter_number: 2`, `para_idx: -1`, `comment: "PDF_BM_2"`) and read it back via `GET /api/library/annotations?book_id=<pdf_id>` on `b2`. Remove the invented `pdf-page-<bid>.json` file.
  2. Import two distinct AutoDown revisions (`edition: "r1"` and `edition: "r2"`) into the mixed library and verify both survive backup/restore with distinct `book_id`s and readable chapter content.
  3. On `b2` (`restore_dir`), verify for every restored book that `managed_path` starts with `restore_dir`, original file SHA-256 matches the pre-backup managed file, chapter 1 (and PDF open) succeeds via the real API, cover entry in `/api/library/catalog` matches the restored cover file, and restoring `ids['rm']` succeeds (per MAJOR #2).

---

### MINOR Findings (Recommended Fixes in r2)

#### MINOR #1 — `opds_pse_page_json` omits catalog auth headers, and PSE store clobbers concurrent streams / staging files
- **Location**: `src/back/source_opds.at:308-359` (`opds_pse_open_json:312`, `opds_pse_page_json:342`, `opds_pse_cancel_json:357`), `tests/product/verify_sources_backup.py:280`
- **Problem**: `opds_pse_page_json` calls `ac_engine("http_download", target, ...)` without loading `host_cred_get_json` for `s.catalog_id`; `V-02`'s `OpdsHandler` masked this by handling `/pse/` before its `Authorization` check. Also `opds_pse_open_json` and `opds_pse_cancel_json` overwrite `pse-streams.json` with a single-item `[rec]` array (dropping other active streams), and `opds_pse_cancel_json` does not clean up `sources-v1/staging/<stream_id>-p*.img`.
- **Fix Criteria**: Load `c.cred_ref` credentials in `opds_pse_page_json`, preserve other entries when upserting `pse-streams.json`, delete staged `.img` files on cancel (or record them for cleanup), and move the `Authorization` check in `V-02`'s `OpdsHandler` above `/pse/`.

#### MINOR #2 — Unused UI state in `#sources-panel` (OPDS pagination & web chapter selection) and untested cancel modal / focus recovery
- **Location**: `src/front/pages/bookshelf.at:363, 366, 574-649, 2318, 2353, 2362`; `tests/product/verify_sources_backup.py:983-1070`
- **Problem**: `.src_opds_next` is stored by `SrcOpdsBrowse` (`:2318`) but no "下一页" button is rendered in the OPDS tab; `.src_web_chapters` is stored by `SrcWebPreview` (`:2353`) but never rendered in the Transfers & Web Clip tab, and `SrcWebImport` (`:2362`) hardcodes `chapters_json: "[]"`. Additionally, `V-06b` does not exercise `#transfer-cancel-modal` or assert keyboard/focus restoration.
- **Fix Criteria**: Render a conditional "下一页" button when `.src_opds_next != ""` and render previewed `.src_web_chapters` with selection toggles wired into `SrcWebImport` (or explicitly scope multi-chapter UI selection if deferred, though wiring it is straightforward). Add a `#transfer-cancel-modal` and keyboard/focus check to `V-06b`.

#### MINOR #3 — Defense-in-depth hardening for backup ZIP preflight & restore target isolation
- **Location**: `src/back/reader_assist/engine.rs:5230` (`r19_backup_preflight_inner`), `src/back/reader_assist/engine.rs:5298-5304` (`r19_backup_restore_op`)
- **Problem**:
  1. `zf.read_to_end(&mut buf)` (`:5230`, and `:5338` in restore) reads the full decompressed entry into memory before checking `verified_bytes > max_expanded`; a crafted ZIP with a spoofed header size could exhaust memory before failing.
  2. `r19_backup_restore_op` rejects `cur_c == tgt_c` (`:5301`) but does not reject a `target_dir` nested inside `cur_c` (`tgt_c.starts_with(&cur_c)`).
- **Fix Criteria**: Wrap `zf` with `.take(remaining.saturating_add(1))` in preflight/restore, and reject `tgt_c == cur_c || tgt_c.starts_with(&cur_c)` in `r19_backup_restore_op` (and `r19_data_root_migrate_op`).

#### MINOR #4 — Report & Plan metadata hygiene (`assist_engine_sha` label, `av-evidence.json` disclosure, plan frontmatter)
- **Location**: `docs/reports/reader-019-sources.md:16, 50-52`; `docs/plans/019-sources-and-backup.md:3, 7`
- **Problem**:
  1. Report line 16 labels `assist_engine_sha` (`7626a389...` from `s01-delivery.json`) as `src/back/reader_assist/engine.rs`, whereas `engine.rs` itself has SHA-256 `38497eb8859db960e14266ec4af9055ce967257a713879a8af54632c6e72242a`.
  2. Report §3.2 (`gate-vm-final`) does not disclose the pre-existing `av-evidence.json` transition 3 `/book/...` manifest-route error on `av.stop(graceful=True)` (`Back\n` shutdown) or the pre-existing `epub_a` table overlap in `v06-vm-av-desktop.png` (as established in READER-018 r10).
  3. `docs/plans/019-sources-and-backup.md` frontmatter still has `status: drafting` and `current_step: 0`.
- **Fix Criteria**: Record both the manifest `assist_engine_sha` and actual `engine.rs` SHA-256 (or clarify the manifest field), add the `av-evidence.json` / `epub_a` disclosure note in §3.2, and update `019-sources-and-backup.md` frontmatter to `status: review` with the current date.

#### MINOR #5 — Strengthen `V-01` & `V-02` verification assertions
- **Location**: `tests/product/verify_sources_backup.py:169-250` (`case_v01`), `tests/product/verify_sources_backup.py:350-397` (`case_v02`)
- **Problem**:
  1. `V-01` checks `len(ad_books) == 1` but does not assert `ad_books[0]['chapter_count'] == 2` or compare managed original file digests against source files.
  2. `V-02` does not verify that the downloaded OPDS EPUB actually opens (`/api/library/books/<id>/chapters/1`) or test PSE out-of-range / broken-page error (`page_out_of_range` / HTTP 500 on a PSE page).
- **Fix Criteria**: Add those assertions to `case_v01` and `case_v02` and re-run the full `gate-vue`, `gate-vm`, and `gate-import` suites after fixing MAJOR #1–#3.

---

## 5. Next Action

Return to `work` on `codex/reader-019-dev` to fix **MAJOR #1–#3** (and **MINOR #1–#5**), rebuild `s01-delivery.json` + binaries/UI, re-run all three final gates (`gate-vue`, `gate-vm`, `gate-import`), update evidence and report, freeze the new commit, and re-submit for `reviewer-019-r2`.
