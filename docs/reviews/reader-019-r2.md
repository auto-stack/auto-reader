# READER-019 r2 Independent Review

- **plan_id**: `READER-019` (`书源、传输与数据管理`) · `plan_revision: 1`
- **review_round**: `r2`
- **commit**: `3d66e6b072fa1a7566ea7748662799352789f0dd` (`codex/reader-019-dev`, clean working tree)
- **worktree**: `D:/autostack/.wt/reader-019/auto-reader`
- **reviewer**: `reviewer-019-r2` (independent read-only subagent; zero file edits, zero commits)
- **verdict**: **`PASS`** (zero `MAJOR` findings; all r1 `MAJOR #1–#3` and `MINOR #1–#5` verified `CLOSED`; 1 non-blocking L0 single-character transcription typo in `docs/reports/reader-019-sources.md:13` logged below as `MINOR-r2 #1` for cleanup before/during merge — zero code, binary, or evidence re-run required)

All three r1 `MAJOR` defects and all five r1 `MINOR` items have been thoroughly resolved and independently verified against commit `3d66e6b072fa1a7566ea7748662799352789f0dd`, the `ws/s01` build snapshot, `s01-delivery.json`, and all three final gate outputs (`gate-vue` 9/9 PASS in `10.088s`, `gate-vm` `V-06c` PASS in `6.266s`, `gate-import` 30/30 PASS). Zero new Cargo crates were added (`pac.at` unchanged across the entire branch), all 11 modified/new `src/` files match the `ws/s01` snapshot byte-for-byte, and all 6 screenshots plus all 4 evidence JSONs match the `gate-*-r2b-final` artifacts identically.

---

## 1. r1 Findings Closure Table (`MAJOR #1–#3`, `MINOR #1–#5`)

| r1 ID | Severity | Status | Independent r2 Verification Evidence |
|---|---|---|---|
| **MAJOR #1** | MAJOR | **CLOSED** | All 5 `#sources-panel` handlers in `src/front/pages/bookshelf.at` (`SrcFolderImport`:2279, `SrcOpdsDownload`:2355, `SrcOpdsSubSync`:2366, `SrcWebImport`:2411, `SrcLsAccept`:2449) now call `store.Reload()`; only initial mount (`:1503`) calls `store.Init()`. `V-06d` (`tests/product/verify_sources_backup.py:1224-1291`) grants + imports `ui-src-folder/ui-folder-book.txt` via real UI clicks and asserts `ui-folder-book` renders on the bookshelf **without** reloading the page (`gate-vue/summary.json`: `V-06d` PASS, `1.754s`). |
| **MAJOR #2** | MAJOR | **CLOSED** | `r19_rewrite_removed_paths_to_rel` (`engine.rs:5057-5085`) and `r19_rewrite_removed_paths_to_abs` (`engine.rs:5087-5112`) are wired into `r19_backup_create_op` (`:5148-5150`), `r19_backup_restore_op` (`:5447-5449`), and `r19_data_root_migrate_op` (`:5525-5529`, with post-rewrite `exp_sha` readback verification). `V-05` (`verify_sources_backup.py:805-809, 856-861`) independently unpacks `removed.jsonl` from `backup.zip` asserting relative `books/...` paths with zero source root leak, then calls `POST /api/library/books/{ids['rm']}/restore` on `restore_dir`, verifies `managed_path` resides under `restore_dir`, and opens chapter 1 (`'待移除记录'`). |
| **MAJOR #3** | MAJOR | **CLOSED** | Zero `pdf-page` references remain in `verify_sources_backup.py`. `_build_mixed_library` & `case_v05` (`:731-866`) create a real PDF bookmark via `POST /api/library/annotations` (`kind: 'bookmark'`, `chapter_number: 2`, `para_idx: -1`, `comment: 'PDF_BM_2'`) and read it back via `GET /api/library/annotations?book_id={ids['pdf']}` on `b2`; import two distinct AutoDown revisions (`r1` & `r2`, `assert b_ad1 != b_ad2`); assert `managed_path` inside `restore_dir` for all 6 active books; verify pre/post original SHA-256 byte-for-byte for TXT/MD/EPUB/PDF; open chapter 1 for TXT/MD/EPUB/AD1/AD2 plus real `/api/reader/pdf/open`; and verify `/api/library/catalog` `cover` resolves to an existing file in `restore_dir`. `r19_backup_included_rel` (`engine.rs:4945-4972`) includes durable sidecars (`*.meta.json`, `*.epubmeta.json`, `library-catalog-trash.json`, `format-books/`, `format-proj/`, `managed-audio/`, `prefs/`, `tr-book-prefs/`, `ann-replace-ops.json`) while continuing to exclude all credentials (`host-creds`, `token`, `secret`, `translation-settings.json`), staging/cache/runtime paths (`uploads-v1/`, `sources-v1/`, `session-cmds/`, `library-search/`, `import-staging-016/`, `assist-cache/`, `assist-scope-grants/`, `assist-query-audit/`, `locator-proposals/`, `exports/`, `sessions.json`, `jade-handoffs.json`, `restore-verified.json`, `*.tmp`/`*.bak`/`*.part`), and Notes bodies. |
| **MINOR #1** | MINOR | **CLOSED** | `src/back/source_opds.at` adds `pse_obj_to_json` + `pse_upsert` (`:307-351`) preserving concurrent streams; `opds_pse_page_json` (`:389-400`) loads `opds_get_json` → `host_cred_get_json(c.cred_ref)` and forwards `auth_user`/`auth_pass`/`auth_bearer` into `http_download`; `opds_pse_cancel_json` (`:419-428`) updates via `pse_upsert` and deletes staged `stream_id + "-p" + i + ".img"` files. `V-02` (`verify_sources_backup.py:284-290, 428-429`) enforces `Authorization` before `/pse/` and asserts staged `.img` cleanup after cancel. |
| **MINOR #2** | MINOR | **CLOSED** | `src/front/pages/bookshelf.at` renders conditional `下一页` button when `.src_opds_next != ""` (`:625-633`) and renders `.src_web_chapters` with `.SrcWebToggleChapter(ch.url)` toggle buttons (`:661-675`, `.src_web_skip_urls` state at `:367`) wired into `SrcWebImport` (`:2394-2409`). `V-06d` (`verify_sources_backup.py:1273-1286`) exercises `#transfer-cancel-modal` (`取消` → `确认取消` → `已取消传输`) and asserts `Tab` moves focus onto a real non-`body` active element. |
| **MINOR #3** | MINOR | **CLOSED** | `engine.rs` uses bounded `zf.take(remaining.saturating_add(1)).read_to_end(&mut buf)` in both `r19_backup_preflight_inner` (`:5233`) and `r19_backup_restore_op` (`:5431`). `r19_canon` (`:4190-4207`) walks to the nearest existing ancestor before `fs::canonicalize`, re-appends missing segments, and normalizes slashes / strips `//?/`. Both `r19_backup_restore_op` (`:5391`) and `r19_data_root_migrate_op` (`:5505`) reject `tgt_c == cur_c || tgt_c.starts_with(&cur_c)`. `V-05b` (`verify_sources_backup.py:885-890`) verifies `library/nested-restore` is rejected with `target_must_be_isolated`. |
| **MINOR #4** | MINOR | **CLOSED** *(see `MINOR-r2 #1`)* | `docs/reports/reader-019-sources.md` now separates `assist_engine_sha` (manifest metadata field) from actual on-disk `engine.rs` SHA-256 (`ad1c7946...`), explicitly discloses `av-evidence.json` transition 3 `/book/...` shutdown route error and `epub_a` table overlap in §3.2, and `docs/plans/019-sources-and-backup.md` frontmatter is updated (`status: review`, `updated_at: 2026-12-26`, `current_step: 8`). Note: a new 1-char transcription typo on the binary SHA row (`docs/reports/reader-019-sources.md:13`) was introduced during r2 report editing and is logged below as `MINOR-r2 #1`. |
| **MINOR #5** | MINOR | **CLOSED** | `V-01` (`verify_sources_backup.py:207-211`) asserts `len(ad_books) == 1 and ad_books[0].get('chapter_count') == 2` and verifies managed original SHA-256 matches on-disk `subA/same.txt` and `subB/same.txt`. `V-02` (`:393-396, 418-421`) opens chapter 1 of the downloaded OPDS EPUB (`'山居与论语'`) and tests PSE HTTP 500 broken page (`page_index: 2`) and out-of-range (`page_index: 99`, `code == 'page_out_of_range'`). |

---

## 2. Full SHA & Evidence Consistency Table

| Artifact / Check | Claimed (`docs/reports/reader-019-sources.md` / manifest) | Independently Verified | Match |
|---|---|---|---|
| `git HEAD` / branch / tree | `3d66e6b072fa1a7566ea7748662799352789f0dd` / `codex/reader-019-dev` / clean | `3d66e6b072fa1a7566ea7748662799352789f0dd`, empty `git status --short` | **EXACT** |
| `pac.at` (zero new crates) | No new Cargo dependencies | `git diff 02f5a48^ 3d66e6b072fa1a7566ea7748662799352789f0dd -- pac.at` is empty | **EXACT** |
| `s01-delivery.json` SHA-256 | `0c3ad6e1a4ac0decf7e10d60be339d444518a8f11c4283895bda5d6e04af8dae` | `0c3ad6e1a4ac0decf7e10d60be339d444518a8f11c4283895bda5d6e04af8dae` (64 hex) | **EXACT** |
| `s01-4e66575f-back.exe` SHA-256 | Report line 13: `12fc68161cea8e8102edbc39e7525eb384c719c09bb4a3e2ebd3189f4b2419b` (63 hex) · Manifest & all 3 gate JSONs: `12fc68161cea8e8102edbc39e7525eb384c719c09bb4a3e2ebd3189f44b2419b` (64 hex) | Disk binary = `12fc68161cea8e8102edbc39e7525eb384c719c09bb4a3e2ebd3189f44b2419b` (64 hex) — matches manifest & all 3 gate JSONs identically; report line 13 dropped one `4` in `...89f44b2419b` | **TYPO IN REPORT (`MINOR-r2 #1`)** |
| `source_fingerprint` | `67a7ded5ce9ffca996a47765528fe946ec044a2c88af8cef725c9632f275bbe7` | `67a7ded5ce9ffca996a47765528fe946ec044a2c88af8cef725c9632f275bbe7` (64 hex) | **EXACT** |
| `assist_engine_sha` (manifest metadata field) | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` | `7626a389e00c766822bf0e32a8339e8aa0a0e076ea63b3dfecf9295aff63c639` (64 hex) | **EXACT** |
| `src/back/reader_assist/engine.rs` (disk & `ws/s01`) | `ad1c794697714180820cadd5feaf43e1d95e639b88049c89839f2e63226e9cef` | Worktree, `ws/s01/src/back/reader_assist/engine.rs`, and `ws/s01/rust-workspace/s01-4e66575f-back/src/reader_assist.rs` all equal `ad1c794697714180820cadd5feaf43e1d95e639b88049c89839f2e63226e9cef` (64 hex) | **EXACT** |
| `engine_manifest` (`ws/s01/.../manifest.json`) | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` | `b4cdbc4ac07babc1fe8e9ee4c0ceb127d7823a0c1f8485abf9e628497edbd04b` (64 hex) | **EXACT** |
| `ui-s01.json` | `3cb0c74fd44be76bd1f2177a6f896b58ca2ec985981e216a62072f4d5fb23d5a` | `3cb0c74fd44be76bd1f2177a6f896b58ca2ec985981e216a62072f4d5fb23d5a` (64 hex) | **EXACT** |
| `av-routes-v1.json` | `ee3edbe0be75af40967b5df7aed3b380272a0c8b750504785aa1be8af44ffc17` | `ee3edbe0be75af40967b5df7aed3b380272a0c8b750504785aa1be8af44ffc17` (64 hex) | **EXACT** |
| `ws/s01` snapshot vs frozen commit (`src/`) | Same source tree | All 11 modified/new `src/` files (`api.at`, `library.at`, `library_backup.at`, `reader_assist/engine.rs`, `source_abs.at`, `source_folders.at`, `source_opds.at`, `source_transfers.at`, `source_web.at`, `bookshelf.at`, `settings.at`) match byte-for-byte | **EXACT** |
| `gate-vue/summary.json` | 9/9 PASS, `10.088s`, max `V-06b` `3.274s`, `all_ok: true` | 9/9 `ok: true`, sum `10.088s`, max `V-06b` `3.274s <= 10.000s`, exact `inputs_sha256` & 64-char `backend_sha256`; matches `gate-vue-r2b-final/summary.json` byte-for-byte | **EXACT** |
| `gate-vm/summary.json` & `av-evidence.json` | `V-06c` PASS, `6.266s`, `all_ok: true`, known shutdown transition 3 disclosed | `ok: true`, `6.266s`, `frames_rendered: 44`, exact `inputs_sha256` & 64-char `backend_sha256`; matches `gate-vm-r2b-final/*` byte-for-byte | **EXACT** |
| `gate-import/results.json` | 30/30 PASS (`--server rust`) | 30/30 `PASS`, `passed: true`, exact 64-char `binary_sha256`, 0/53 file SHA mismatches vs `3d66e6b` (`commit` field records parent `02f5a483` pre-commit); matches `gate-import-r2b-final/results.json` byte-for-byte | **EXACT** |
| All 6 screenshots (`gate-vue/*.png`, `gate-vm/*.png`) | Updated from `r2b-final` | All 6 PNGs match `gate-*-r2b-final` byte-for-byte; spot-checked `v06-sources-desktop-1200x800.png`, `v06-backup-desktop-1200x800.png` (shows `gate-vue-r2b-final` path & clean red `#backup-preflight-error`), and `v06-vm-av-desktop.png` (real WebView2 `epub_a` render) at high resolution | **EXACT** |

---

## 3. Newly Discovered Findings (r2)

### MAJOR Findings
- None.

### MINOR Findings (Non-Blocking)

#### MINOR-r2 #1 — 1-character hex typo in `docs/reports/reader-019-sources.md` line 13 (`s01-4e66575f-back.exe` SHA-256)
- **Location**: `docs/reports/reader-019-sources.md:13`
- **Problem**: The `Reader Backend Binary` row transcribes the SHA-256 as `12fc68161cea8e8102edbc39e7525eb384c719c09bb4a3e2ebd3189f4b2419b` (63 hex characters, dropping one `4` near the end). The actual binary on disk, `s01-delivery.json`, `gate-vue/summary.json`, `gate-vm/summary.json`, and `gate-import/results.json` all consistently record the exact 64-character SHA-256 `12fc68161cea8e8102edbc39e7525eb384c719c09bb4a3e2ebd3189f44b2419b`.
- **Recommended Action**: Fix `89f4b2419b` → `89f44b2419b` in `docs/reports/reader-019-sources.md:13` during the archive/merge hygiene commit (L0 doc-only fix; no rebuild or test re-run required).

*(Note — minor non-blocking defense-in-depth observations: `r19_backup_preflight_inner` wraps every archive data entry read with `.take(remaining.saturating_add(1))`, while `manifest.json` at `engine.rs:5212` relies on the ZIP header `ent.size() <= max_expanded` check; and `opds_pse_cancel_json` iterates `0..pc`, which assumes `page_count > 0` for staged `.img` cleanup. Neither affects correctness under normal or tested inputs.)*

---

## 4. Verdict & Next Action

- **Verdict**: **`PASS`** (`AC-01` through `AC-05` satisfied on frozen commit `3d66e6b072fa1a7566ea7748662799352789f0dd`).
- **Next Action**: Proceed to merge/archive `READER-019`, fixing the 1-character binary SHA typo (`MINOR-r2 #1`) in `docs/reports/reader-019-sources.md:13` alongside the archive/review commit.
