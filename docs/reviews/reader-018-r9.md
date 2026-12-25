# READER-018 r9 Independent Final Review

- **Plan**: `READER-018` (`高级书库与知识笔记`) · `plan_revision: 1`
- **Reviewed Commit**: `7b7a3e6dde22b0dbaae88b20daea355cefe2f09b` (`codex/reader-018-dev`, clean working tree)
- **Worktree**: `D:/autostack/.wt/reader-018/auto-reader`
- **Reviewer**: independent read-only subagent `reviewer-018-final` (no edits, no commits, no rebuilds)
- **Scope**: Final adversarial audit of AC-01..AC-06, r1–r8 gap closures, `n01-delivery.json`, AutoJade `PLAN-059` (`main` `16cd065`), all final evidence JSONs & screenshots, backend/frontend implementation, tests, and specs SD-01..SD-05.
- **Verdict**: **`needs_fix`**

The core engineering delivery is substantial and authentic — real AutoJade `PLAN-059` integration with zero Notes body leakage, real scoped Notes service + dynamic revocation, real ISO 18004 QR PNG encoding/decoding, unique provenance rejection, atomic `replace_range_json`, real desktop AV WebView2 boot, exact SHA-256 artifact matches, 32/32 Vue gate leaves all ≤ 7.553s, 110/110 notebook API regressions, and 3-trial perf budget pass. However, **4 `MAJOR` defects** (2 real atomicity/zero-write bugs, 1 clipped UI layout visible in committed screenshots, and 3 ineffective/false verification assertions including a white "dark mode" screenshot) plus minor defects prevent issuing a `PASS`.

---

## 1. Evidence & Consistency Verification

| Artifact / Check | Claimed (`report §65`) | Independently Verified | Match |
|---|---|---|---|
| `n01-delivery.json` SHA-256 | `34eb6d706c9a23c760a99384f90c5678ae616c4a0ac35d069342b741bfdb5aea` | `34EB6D706C9A23C760A99384F90C5678AE616C4A0AC35D069342B741BFDB5AEA` | EXACT |
| Reader backend exe SHA-256 | `f0dda317f7e38d9376396554b855f5fdc963919c7d0d21c9921fe7bbf9ab82de` | `F0DDA317F7E38D9376396554B855F5FDC963919C7D0D21C9921FE7BBF9AB82DE` | EXACT |
| AutoJade backend exe SHA-256 | `d45090a400be8198e2172ffaec48ae440eb354ee152b80db9ed990046710fe70` | `D45090A400BE8198E2172FFAEC48AE440EB354EE152B80DB9ED990046710FE70` | EXACT |
| Notes service exe SHA-256 | (in manifest) | `2FEB2C0BE72CC8B044C8716CD21D7571A07DE2A91888C03E010DDAD9C547BBBD` | EXACT |
| AutoJade `PLAN-059` `main` | commit `16cd065`, r2 `PASS` | `16cd065 merge(plan-059)` containing `dad55be`; `PLAN-059-review.md` `PASS` | EXACT |
| `gate-final-vue/summary.json` | 32/32 PASS, `119.775s`, max `V-05c` `7.553s`, 11 screenshots | 32 cases, `all_ok: true`, sum `119.775s`, max `V-05c` `7.553s`, `inputs_sha256` exact, 11 PNGs | EXACT |
| `gate-final-vm/summary.json` | 1/1 PASS, `6.637s`, `av-evidence.json` `10,104B` | 1/1 PASS, `6.637s`, `inputs_sha256` exact, `10,104B`, real WebView2 EPUB render | EXACT* |
| `perf-acceptance/summary.json` | `budget_pass: true`, cold `0.2487s`, warm `0.0941s`/`0.6607s`/`0.5617s`, RSS `19.02 MB`, index `4.0438s` | Identical values in JSON; all budgets met | EXACT |
| `reg-notebook-api/summary.json` | 110/110 PASS, `failed: 0`, `9.777s` | 110/110 PASS, `failed: 0`, `9.777s`, `backend_sha256` exact (`inputs_sha256` is `""`) | MINOR |
| Legacy `--server vm` scripts | Retired on Windows (`ace.service/vm-retired`), replaced by Vue/AV/API | Honestly explained in report §65.2 & `reg-notebook-api/summary.json:5` | OK |
| Screenshots inspected | `v05f`, `v05c` (3), `v04c`, `v06c`, `v03b`, `v07` (desktop/dark/phone/reading/vm-av) | `v05f`, `v05c` conflict→resolved, `v03b`, `v07-phone` match claims; **`v07-dark` is WHITE**; **`v04c`/`v06c` clip `PNG 卡` button** | **FAIL** |

*\*`gate-final-vm/av-evidence.json:447-450` records a manifest route error on transition 3 (`/book/18f48801-0226-4ca3-9e1b-ac02394749e6`), not disclosed in §65.2.*

---

## 2. Adversarial Security / Privacy / Authenticity Checks

- **Notes body leakage to AutoJade**: **CLEAN.** `src/back/jade_handoff.at:346-360` builds a closed provenance-only `ref_payload` with no `body`/`note_body` field; `auto-jade/src/back/ref_intake.at:362-364` explicitly rejects any non-empty `body` or `note_body` (even non-strings) with `invalid_input`. `V-05d` and `V-05f` hit the REAL `auto-jade` binary and verify the persisted `.auto-jade/ref-intake/v1/receipts.json` contains zero secret body text.
- **Revocation & zero-leak**: **CLEAN.**
  - AutoJade `receipt` (`ref_intake.at:525-535`) returns `status: "revoked"` with `quote`/`locator` redacted; `jade_handoff.at:427-429` returns `ok: false, code: "revoked"` with zero quote.
  - `quote_ref.at:199,233-260` rejects invalid schemes, `/`, `\`, `?`, `#`, `..`, revoked refs, and `AUTO_READER_CITE_AUTH_DENY=1` with zero quote echoed.
  - `reading_page.at:6931-6938` clears `.nb_items`, `.fp_items`, `.fp_note_id`, `.fp_edit_text`, `.fp_server_body` and sets `.nb_revoked = true` on `permission_denied`.
- **Template injection**: **CLEAN.** `quote_card.at:219-280` enforces variable allowlist (`quote|title|author|comment|chapter|ref_url`) and filter allowlist (`trim|upper|lower`), and rejects `<script`, `javascript:`, `file://`, `onerror=`, and unclosed `{{`.
- **QR authenticity**: **REAL.** `reader_assist/engine.rs:3150-3350` implements ISO 18004 ECC-M v1–v6 matrix generation and RGBA PNG output; `library_notebook_extra.py:72-186` genuinely decodes the saved PNG pixels back to the exact `autoreader://cite/<ref_id>` string.
- **Image validation**: **REAL.** `engine.rs:3554-3597` decodes PNG via `png` crate and JPEG via `zune-jpeg` (not magic-byte-only).
- **No external crate added**: Confirmed no new crate needed for QR/PNG/JPEG/advanced search.

---

## 3. AC-01..AC-06 & r1–r8 Gap Closure Matrix

| Item | Status | Basis (`file:line` / evidence) |
|---|---|---|
| **AC-01** (shelves, sort, metadata, cover, undo) | **OPEN (minor/major fixes)** | Core works (`V-01..V-01k`, `V-02`, `V-02b`), but **`catalog.at:1425-1435`** breaks first-batch undo + writes undo before commit, and **`libmeta.at:841-964`** writes provenance before `me_set_parsed` succeeds. |
| **AC-02** (cross-book search, Notes search, advanced search) | **OPEN (test gap)** | `library_search.at` + `engine.rs` regex/diacritic/approx + visible skipped reasons + Notes scoped search/revocation work, but **`V-03c`** (`library_notebook_extra.py:299-300`) never actually triggers `regex_budget_exceeded`. |
| **AC-03** (annotations, range replace, toolbar, projection) | **OPEN (UI defect)** | Backend atomic `replace_range_json` (`annotations.at:1360-1491`), toolbar prefs, global projection all work; **`reading_page.at:1638-1680`** lacks `flex-wrap`, clipping `PNG 卡` off-screen (`v04c`/`v06c` screenshots). |
| **AC-04** (source states, Notes conflict/revoke, Jade handoff) | **CLOSED (with minor notes)** | Real `auto-jade` `PLAN-059` (`V-05d`, `V-05f`), real Notes conflict→rebase→submit (`V-05c` before/after screenshots), real dynamic revocation (`V-05b`, `V-05e`). Minor: `V-05e` multi-tab assertion is weak; `jh_fetch_note_provenance` uses first occurrence. |
| **AC-05** (exchange, unique provenance, PNG/QR, deeplink) | **CLOSED** | `V-06..V-06e`: deterministic IDs, wrong/ambiguous provenance rejection, multi-choice manual import, real 900×520 4-layout PNGs, decoded ISO 18004 QR PNG, template allowlist, `/#/cite/:ref` revoked zero-leak. |
| **AC-06** (frozen review, screenshots, AV, specs, §10) | **OPEN** | **`v07-dark-1200x800.png`** is white (light mode), `v04c`/`v06c` clip `PNG 卡`, `av-evidence.json` transition 3 error undisclosed, plan frontmatter still `status: drafting`. |
| **r1 #1** Jade handoff | **CLOSED** | Real `PLAN-059` (`16cd065`), `jade_handoff.at`, `V-05d`, `V-05f` |
| **r1 #2** Notes auth search / revocation | **CLOSED** | `V-05b`, `V-05c`, `V-05e` (UI banner + zero leak) |
| **r1 #3** Range-edit transaction | **CLOSED** | `annotations.at:1360-1491`, `V-04c`, `V-04d` (minor replay param check note) |
| **r1 #4** Unique book provenance | **CLOSED** | `annotation_exchange.at:280-335`, `V-06d` |
| **r1 #5** PNG / QR / deep-link | **CLOSED** (OS reg **BOUNDED**) | `engine.rs`, `quote_card.at`, `quote_ref.at`, `V-06d`, `V-06e`; OS `autoreader://` handler registration explicitly bounded to READER-021 per Plan §10 |
| **r1 #6** Online metadata / bad cover | **CLOSED** (atomicity fix needed) | `libmeta.at:690-968`, `catalog.at:768`, `V-02b` (see MAJOR #2 & MINOR #1) |
| **r1 #7** Sort matrix / undo / perf | **CLOSED** (fresh-lib undo fix needed) | `V-01c..V-01k`, `perf-acceptance` `budget_pass: true` (see MAJOR #1) |
| **r1 #8** Advanced search | **CLOSED** (budget test fix needed) | `library_search.at:575-716`, `engine.rs:3599+`, `V-03c` (see MAJOR #4c) |
| **r1 #9** Desktop AV (`vm`) & dark/IME | **OPEN (dark mode)** | Real AV WebView2 verified (`gate-final-vm`); IME verified; **`v07-dark` is white** (MAJOR #4a) |
| **r1 #10** Notes cold restart / conflict / multi-tab | **CLOSED** (test hardening needed) | `V-05b` restarts both Backend & Notes; `V-05c` has Conflict+Resolved screenshots; `V-05e` multi-tab assertion weak (MAJOR #4b) |
| **r1 #11** Multi-candidate manual import | **CLOSED** | `V-06c` (two ambiguous + conflict replace toggle) |
| **r3/r4/r5/r6/r7/r8** lifecycle restore & R7-1 | **CLOSED** | Structured pending, pretty JSON, schema preflight, aligned 13-sort/6-format enums, invalid-enum negative in `V-01i` |
| **Plan §10** handwriting/ink & proofreading | **BOUNDED** | Explicitly deferred, not counted as passed ordinary annotations |

---

## 4. Findings

### MAJOR

1. **First-batch `undo_token` snapshot uses invalid schema keys & is written before commit** — `src/back/catalog.at:1425-1435`
   - **Impact**: On a fresh library with no `library-catalog.json` yet (`raw == ""`), `catalog_books_op_json` builds `prev_snap` with `"view":"grid"` and `"filter_tag":""` instead of `"view_mode":"grid"` and `"query":""`. Calling `catalog_undo_json(undo_token)` immediately fails `valid_catalog(snap_txt)` (`undo snapshot invalid`). In addition, `write_with_backup(undo_path, undo_doc)` runs at line 1432 (ignoring `_uw`) *before* `catalog_commit(...)` at line 1435, leaving a stale undo snapshot if the commit fails.
   - **Required fix**: Reuse `assemble("[]", "[]", prefs_default_text())` when `raw == ""`, only write `catalog-undo.json` after `catalog_commit` succeeds (or restore/delete on failure), and add a fresh-library batch→undo test in `V-01k`.

2. **Provenance sidecar mutated before metadata commit (breaks zero-write on failure)** — `src/back/libmeta.at:841-964`
   - **Impact**: `metadata_apply_fields_json` calls `me_save_field_source(book_id, field, src_label)` on disk for each patched field (lines 841, 859, 877, 895, 915, 935, 953) *before* calling `me_set_parsed(book_id, new_parsed, time.now_sec())` at line 964. If `me_set_parsed` fails (e.g., read-only or write error), `library-metadata-sources.json` is left permanently updated while `library-metadata.json` is unchanged.
   - **Required fix**: Collect the pending `(field, src_label)` pairs in memory and call `me_save_field_source(...)` only after `me_set_parsed(...)` returns `""`. Add a write-failure negative assertion if practical.

3. **Annotation drawer action row overflows and clips `PNG 卡` button off-screen** — `src/front/pages/reading_page.at:1638-1680`
   - **Impact**: The `row { style: "gap-2" }` containing 8 buttons (`编辑`, `删除`, `回访`, `卡·经典`, `卡·居中`, `卡·封面`, `卡·册页`, `PNG 卡`) lacks `flex-wrap`. Both committed screenshots `gate-final-vue/v04c-range-replaced.png` and `gate-final-vue/v06c-multi-choice-import.png` show every button compressed vertically to 1 character per line and **`PNG 卡` clipped off the right edge of the 1200×800 viewport**.
   - **Required fix**: Add `flex-wrap` (and optionally `whitespace-nowrap` / compact spacing on buttons) to `reading_page.at:1639`, rebuild UI, and verify visually in re-captured `v04c`/`v06c` screenshots.

4. **Ineffective / false verification assertions in final gate**
   - **(a) Dark-mode screenshot is actually light mode** — `tests/product/verify_library_notebook.py:2065-2068`: Adding `.dark` directly to `document.documentElement` does not toggle the app's `dark_mode` state (`app.at:45`) and has no assertion. Pixel inspection of committed `gate-final-vue/v07-dark-1200x800.png` shows corner `(251, 251, 252)` and center `(243, 244, 245)` — white light mode, nearly identical to `v07-desktop-1200x800.png`.
     - *Fix*: Actually drive the app's dark mode switch/state (or verify CSS/Tailwind `dark:` behavior if broken), assert a genuinely dark computed background color, and re-capture `v07-dark-1200x800.png`.
   - **(b) Weak multi-tab draft check** — `tests/product/library_notebook_extra.py:720-731` (`V-05e`): Guarded by `if count >= 2` and asserts `_val in ('DRAFT-SWITCH-KEEP', 'SECRET-TAB-ONE-BODY', 'TAB-TWO-BODY')`, which passes even if the unsaved draft is discarded on tab switch.
     - *Fix*: Make the two-note check unconditional and assert the exact draft text persists (or is saved to server).
   - **(c) `regex_budget_exceeded` never exercised** — `tests/product/library_notebook_extra.py:299-300` (`V-03c`): Tests `(a+)+b` against short prose without a backtracking trigger and accepts `total == 0`, so the budget-exceeded code path is never verified.
     - *Fix*: Include an input line containing e.g. `"a" * 28 + "c"` in the isolated `v03c` MD fixture and assert `bgt.get('ok') is False and bgt.get('code') == 'regex_budget_exceeded'`, followed by a successful normal search.

### MINOR

1. **`book_detail.at:685-692` (`ApplyCandidateField`) does not refresh displayed `.meta_*` fields** after `apply-fields` succeeds; user sees stale metadata until page reload.
2. **`src/back/jade_handoff.at:257-263`** (`jh_fetch_note_provenance`): Always resolves `para_idx`/`occurrence` to the *first* paragraph substring match with `occ = 1` instead of using `src.locator` for repeated sentences. Also ignores ledger write return codes at `:164` (`_rc`) and `:387` (`_wr`).
3. **`src/back/annotations.at:1368-1378`** (`replace_range_json`): Idempotent replay returns the *current request's* `chapter_number`/`para_idx`/`occurrence`/`quote` alongside the previous `new_annotation_id`, without verifying parameter equality or returning the stored record values.
4. **`src/back/quote_card.at:3-7`**: Stale header comment still reads `未交付：PNG 像素渲染、模板变量白名单、二维码位图。`
5. **`docs/plans/evidence/018/gate-final-vm/av-evidence.json:447-450` & `v07-vm-av-desktop.png`**: Transition 3 to `/book/18f48801-0226-4ca3-9e1b-ac02394749e6` logged `route ... is not in the manifest` (not disclosed in `docs/reports/reader-018.md` §65.2). Screenshot also shows layout overlap (`列12` blue block, `r2c12` touching `章末收束句`, `有声书配对` overlapping `r2c1`) — confirm whether pre-existing from EPUB/AV engine or 018-scoped.
6. **`docs/plans/evidence/018/reg-notebook-api/summary.json:4`**: `inputs_sha256` is `""` (backend SHA matches correctly).
7. **Report/plan metadata polish**: `docs/plans/018-library-and-notebook.md` frontmatter still reads `status: drafting`; `docs/reports/reader-018.md` §65.3 cites `V-04c` alongside `V-04d` for atomic `replace_range_json` (`V-04c` actually drives the UI create→verify→delete path, while `V-04d` exercises the atomic endpoint).

---

## 5. Recommended Next Step

Fix MAJOR #1–#4 (small, surgical changes), rebuild `n01-delivery.json`, re-run `gate-final-vue` (plus visual check of `v07-dark-1200x800.png`, `v04c-range-replaced.png`, `v06c-multi-choice-import.png`), optionally fold in MINOR #1–#7, and request a focused `r10` re-review before archiving and merging READER-018.
