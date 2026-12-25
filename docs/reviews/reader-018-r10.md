# READER-018 r10 Independent Final Re-Review

- **Plan**: `READER-018` (`高级书库与知识笔记`) · `plan_revision: 1`
- **Reviewed Commit**: `7f652bd3763d8b20449dc9d2267c8c3c2129a180` (`codex/reader-018-dev`, clean working tree)
- **Worktree**: `D:/autostack/.wt/reader-018/auto-reader`
- **Reviewer**: `reviewer-018-r10` (independent read-only subagent; no edits, no commits, no rebuilds)
- **Scope**: Focused verification audit of all r9 findings (`docs/reviews/reader-018-r9.md`, 4 `MAJOR` + 7 `MINOR`), artifact/SHA consistency, all 4 final evidence suites, visual screenshot audit (`v07-dark`, `v04c`, `v06c`, `v07-desktop`), and regression spot-check across `7b7a3e6..7f652bd`.
- **Verdict**: **`PASS`**

All r9 `MAJOR` defects (`#1–#4c`) and targeted `MINOR` fixes (`#1–#7`) are verified closed against the actual code, tests, evidence JSONs, and rendered screenshots at commit `7f652bd3763d8b20449dc9d2267c8c3c2129a180`. Zero new regressions were introduced. Two non-blocking residual nits in `src/back/jade_handoff.at` (outside the r9 fix delta) are recorded for optional follow-up.

---

## 1. Evidence & SHA Consistency Table

| Artifact / Suite | Claimed (`report §65` / manifest) | Independently Verified | Match |
|---|---|---|---|
| `git HEAD` / branch / tree | `7f652bd3763d8b20449dc9d2267c8c3c2129a180` / `codex/reader-018-dev` / clean | `7f652bd3763d8b20449dc9d2267c8c3c2129a180` / `codex/reader-018-dev` / empty `git status --short` | EXACT |
| `n01-delivery.json` SHA-256 | `f0cc88d707d0b171bfc78bf883f6093125adac749c73c17304718642d26cd00e` | `F0CC88D707D0B171BFC78BF883F6093125ADAC749C73C17304718642D26CD00E` | EXACT |
| Reader backend exe SHA-256 | `2d8767bb75709d22b099c67dca3bb0d96c206a6307b480ea8d52e428a26f01ea` | `2D8767BB75709D22B099C67DCA3BB0D96C206A6307B480EA8D52E428A26F01EA` | EXACT |
| AutoJade backend exe SHA-256 | `d45090a400be8198e2172ffaec48ae440eb354ee152b80db9ed990046710fe70` | `D45090A400BE8198E2172FFAEC48AE440EB354EE152B80DB9ED990046710FE70` | EXACT |
| Notes service exe SHA-256 | `2feb2c0be72cc8b044c8716cd21d7571a07de2a91888c03e010ddad9c547bbbd` | `2FEB2C0BE72CC8B044C8716CD21D7571A07DE2A91888C03E010DDAD9C547BBBD` | EXACT |
| `gate-final-vue/summary.json` | 32/32 PASS, `120.448s`, max `V-05c` `7.535s`, exact `inputs_sha256`, 11 PNGs | 32 cases (`ok: true` × 32, `all_ok: true`), sum `120.448s`, max `(7.535, 'V-05c')`, all `<= 10.000s`, `inputs_sha256` exact, 11 PNGs | EXACT |
| `gate-final-vm/summary.json` | 1/1 PASS, `7.876s`, exact `inputs_sha256`, `av-evidence.json` `10,104B` | 1 case (`all_ok: true`), `7.876s`, `inputs_sha256` exact, `av-evidence.json` `10,104B` present | EXACT |
| `reg-notebook-api/summary.json` | 110/110 PASS, `failed: 0`, `9.867s`, exact `inputs_sha256` & `backend_sha256` | `total: 110`, `passed: 110`, `failed: 0`, `all_ok: true`, `records: 110`, `9.867s`, both SHAs exact | EXACT |
| `perf-acceptance/summary.json` | `budget_pass: true`; medians match `report §65.2` | `budget_pass: true`; `startup_s` `0.1933`, `cold_books_s` `0.1086`, `cold_load_total_s` `0.2968`, `warm_books_median_s` `0.0897`, `warm_extras_median_s` `0.6457`, `index_build_1000_s` `4.1242`, `warm_search_median_s` `0.5643`, `peak_rss_mb` `19.0` — all match §65.2 | EXACT |

---

## 2. r9 Finding Closure Verification Table

| r9 Item | Verification Location (`file:line`) | Audit Result | Status |
|---|---|---|---|
| **MAJOR #1** Fresh-lib undo schema & post-commit write | `src/back/catalog.at:1389,1395-1406`; `tests/product/library_notebook_extra.py:314-321` | Empty-library `prev_snap` uses `assemble("[]", "[]", prefs_default_text())`; `catalog_commit` runs first and returns early on error; `write_with_backup(undo_path, undo_doc)` runs after commit with `uw != 0` clearing `out_tok`/`undo_saved_s = "false"`. `V-01k` unlinks `library-catalog.json`, executes batch op, asserts `undo_saved is True` and `undo` restores cleanly (`PASS`). | **CLOSED** |
| **MAJOR #2** Deferred metadata provenance writes | `src/back/libmeta.at:814,827-956,970-980` | All 8 field branches accumulate names into `src_fields`; `me_save_field_source` loop executes strictly after `me_set_parsed` returns `""`. Zero sidecar mutation on metadata write failure. | **CLOSED** |
| **MAJOR #3** Annotation action row wrap / no clipping | `src/front/pages/reading_page.at:1639-1678` | Action `row` uses `gap-1.5 flex-wrap items-center` and all 8 buttons carry `whitespace-nowrap`. Visual check confirms clean 2-line wrap and full `PNG 卡` visibility. | **CLOSED** |
| **MAJOR #4a** Real dark mode & pixel assertions | `src/front/kb_capture.ts:31-38`; `src/front/ports/kb_capture.web.at:4`; `src/front/ports/kb_capture.vm.at:13-15`; `src/front/app.at:5,104-109`; `tests/product/verify_library_notebook.py:2066-2092` | `systemThemeMode()` checks `__AUTO_UI_THEME__` and `matchMedia('(prefers-color-scheme: dark)')`; `App.Init` sets `.dark_mode = true` so `design.mode` binds dark tokens. `V-07` opens a `color_scheme='dark'` page, asserts `#app > div > div` computed RGB mean `< 80`, and asserts `PIL` pixels `(20,20)` and `(600,400)` mean `< 80`. Independently measured `(15, 15, 19)` and `(10, 11, 14)`. | **CLOSED** |
| **MAJOR #4b** Unconditional multi-tab draft check | `tests/product/library_notebook_extra.py:693-716` (`V-05e`) | Searches `'BODY'`, unconditionally asserts `count() >= 2`, edits `'DRAFT-SWITCH-KEEP'`, switches tabs and back, asserts `_val == 'DRAFT-SWITCH-KEEP'` exactly, then re-narrows to `'SECRET-TAB-ONE'` before dynamic revocation check (`PASS`). | **CLOSED** |
| **MAJOR #4c** Trigger `regex_budget_exceeded` & recover | `tests/product/library_notebook_extra.py:431,456-460` (`V-03c`) | Fixture appends `'a' * 28 + 'c'`; query `(a+)+b` with `budget: 100` strictly asserts `bgt.get('ok') is False and bgt.get('code') == 'regex_budget_exceeded'`, followed by literal recovery query `'山色'` asserting `ok` and `total >= 1` (`PASS`). | **CLOSED** |
| **MINOR #1** Immediate metadata refresh after apply | `src/front/pages/book_detail.at:688-700` | `ApplyCandidateField` updates `.meta_series`, `.meta_index`, `.meta_published`, `.meta_publisher`, `.meta_pages`, `.meta_words`, `.meta_language`, `.meta_isbn`, `.meta_desc`, and `.cover_hidden` from `r.metadata.effective` on `r.ok == true`. | **CLOSED** |
| **MINOR #2** Check `jh_upsert_ledger` return code | `src/back/jade_handoff.at:417-420` | `let wr int = jh_upsert_ledger(item, rcpt_id)` checked; returns `jh_err("ledger_write_failed", ...)` when `wr != 0`. *(Non-blocking residual note below for `:180` and `:253-262`.)* | **CLOSED** |
| **MINOR #3** `replace_range_json` replay params & conflict check | `src/back/annotations.at:1371-1388,1483-1498` | Persists `chapter_number`, `para_idx`, `occurrence`, and `quote` into `ann-replace-ops.json` (both carried-over and new entries); replay checks equality against request params (including `prev_old != old_annotation_id`), returns `operation_id conflict` on mismatch, and returns the stored parameter values on match. | **CLOSED** |
| **MINOR #4** Stale `quote_card.at` header comment | `src/back/quote_card.at:1-7` | Header accurately documents HTML + 900×520 PNG/ISO 18004 QR + template allowlist and OS handler scope (`READER-021`). | **CLOSED** |
| **MINOR #5** Disclose `av-evidence.json` transition 3 & `epub_a` overlap | `docs/reports/reader-018.md:457` (§65.2) | Honestly discloses `av-evidence.json` transition 3 `/book/...` manifest-route error on `av.stop(graceful=True)` (`Back\n` shutdown) and pre-existing `epub_a` table fixture overlap in `v07-vm-av-desktop.png`. Verified against `av-evidence.json:436-450`. | **CLOSED** |
| **MINOR #6** Populate `reg-notebook-api` `inputs_sha256` | `docs/plans/evidence/018/reg-notebook-api/summary.json:4-5` | `inputs_sha256` is exact (`f0cc88d7...d26cd00e`), matching `n01-delivery.json`, alongside exact `backend_sha256`. | **CLOSED** |
| **MINOR #7** Plan frontmatter & `V-04c`/`V-04d` distinction | `docs/plans/018-library-and-notebook.md:3,7`; `docs/reports/reader-018.md:473` | Plan frontmatter updated to `status: review` (`updated_at: 2026-12-25`); report §65.3 cleanly distinguishes `V-04c` (UI range-edit) from `V-04d` (atomic cross-chapter API + idempotent replay). | **CLOSED** |

---

## 3. Visual Screenshot Audit

- **`gate-final-vue/v07-dark-1200x800.png`** (1200×800): **Genuine dark theme confirmed.** Sidebar pixel `(20, 20)` = `(15, 15, 19)`, canvas pixel `(600, 400)` = `(10, 11, 14)`. White/light typography, dark card surfaces, purple active chip (`全部分组`) and primary action (`导入书籍`), sharp contrast, zero clipping or white washout. Cross-checked `v07-desktop-1200x800.png` — remains crisp light mode (no dark-mode regression).
- **`gate-final-vue/v04c-range-replaced.png`** (1200×800): **Zero clipping confirmed.** Annotation action row cleanly wraps into 2 neat rows (`编辑 删除 回访 卡·经典 卡·居中` / `卡·封面 卡·册页 PNG 卡`). Every button is single-line, properly padded, and completely visible inside the drawer.
- **`gate-final-vue/v06c-multi-choice-import.png`** (1200×800): **Zero clipping confirmed.** Both imported annotation cards render with cleanly wrapped 2-row action bars, `PNG 卡` completely visible, and confirmation status `人工匹配导入完成：已导入 2 条 · 重复 0 条 · 替换 2 条` intact.

---

## 4. Regression Spot-Check & Non-Blocking Residual Notes

Spot-checked the entire `7b7a3e6..7f652bd` diff across `src/` (8 files) and `tests/` (2 files). All changes are surgical, minimal, and free of regressions:
- `src/back/catalog.at`: `undo_saved` / `out_tok` degrade safely on ledger write failure without failing an already-committed catalog write.
- `src/back/libmeta.at`: all 8 field names appended to `src_fields` are fixed ASCII tokens with no newlines.
- `src/front/app.at` + `kb_capture.{ts,web.at,vm.at}`: VM stub safely returns `""` so desktop VM mode retains default light semantics cleanly; web checks `window.__AUTO_UI_THEME__` and `matchMedia` inside `try/catch`.
- `src/back/annotations.at`: `opit.quote != null` preserves compatibility with any legacy ledger entries lacking parameter fields while strictly enforcing `operation_id conflict` on all new entries.

**Non-blocking residual notes (optional future hardening, outside r9→r10 gate):**
1. `src/back/jade_handoff.at:180`: `jh_mark_revoked_ledger` still ignores the `write_with_backup` return code (`_rc`).
2. `src/back/jade_handoff.at:253-262`: `jh_fetch_note_provenance` still matches the first paragraph substring with `occ = 1` instead of using `src.locator` for repeated sentences.

---

## 5. Verdict Justification

**Verdict: `PASS`.** All 4 `MAJOR` defects and all 7 `MINOR` items from `reader-018-r9.md` are verified closed at frozen commit `7f652bd3763d8b20449dc9d2267c8c3c2129a180`, every artifact SHA-256 and evidence suite (`gate-final-vue` 32/32, `gate-final-vm` 1/1, `reg-notebook-api` 110/110, `perf-acceptance` `budget_pass: true`) reconciles exactly, and all re-captured screenshots confirm genuine dark-mode rendering and unclipped annotation action bars. READER-018 is ready for archiving and merge.
