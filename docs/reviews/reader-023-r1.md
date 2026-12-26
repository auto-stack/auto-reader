# READER-023 Independent Read-Only Review Report

- **Verdict**: **`needs_fix`**
- **Commit Reviewed**: `7f323f43d5886aac8987339816400a797596387e` (branch `codex/reader-023-dev`, base `main@33b71417cf0b249b27035990d97ea655cf1e3172`)
- **Worktree**: `D:/autostack/.wt/reader-023/auto-reader` (clean, read-only inspected)
- **Finding Summary**: `0 BLOCKER` · `4 MAJOR` · `10 MINOR`

---

## Checklist Verification

| Item | Result | Notes |
|---|---|---|
| `Cargo.lock` diff | **PASS** | `git diff main...HEAD -- Cargo.lock` is 0 bytes / 0 new crates. |
| `AC-01` (Study plans & SM-2) | **PASS (with test gap)** | `read_through`/`deep_mastery` budget math verified (`30%` floor reserve for `deep_mastery`, `ceil(target*days_per_week/7)` avail days), unit dedup works, SM-2 fixed-point math matches spec and floors `ef_x100 >= 130`. `mkdirs` and `write_with_backup` return codes checked. Missing `plan_not_found` and `corrupt_*` negative tests in `V-01`. |
| `AC-02` (Typed notes & errata) | **PARTIAL (`MAJOR-3`)** | 4 note kinds, 3 author roles, AI draft idempotent reuse per `(book_id, revision, target_id, kind)`, `expected_base_revision` conflict guard (zero overwrite on mismatch) all verified. However, terminal errata proposals can be reopened via `decision="pending"` and retain stale `resolved_revision` after subsequent `reject`/`record_variant`. |
| `AC-03` (Xrefs, spoiler-safe chars, 3-view timeline) | **PARTIAL (`MAJOR-2`)** | Bidirectional `outgoing`/`incoming` xref lookup & self-reference rejection verified. Spoiler clamping hides `first_chapter > max_chapter` and switches to `bio_early` when future chapters exist. Timeline `by_book`/`by_time` sorting and undated preservation (`year_known=false`, `undated_count`) work, **but** UI `"按人物"` (`by_character`) always sends empty `character_name=` with no selector and behaves identically to `by_time`. |
| `AC-04` (`/classics` Vue UI & `T-04` scope) | **PARTIAL (`MAJOR-1`, `MAJOR-2`)** | Clean layout, light (`247.7`) vs dark (`19.8`) semantic theme contrast, `375x812` narrow wrapping with zero overflow, safe text rendering (no `v-html`/`innerHTML`), CJK plan creation works, all visible buttons named. `T-04` and report §6 honestly disclose that `bookshelf.at`/`reading_page.at` were not touched (plan §1 wording should match). However, `Refresh()` silently swallows errors for 6 of 7 endpoints. |
| `AC-05` (Verification & regressions) | **PARTIAL (`MAJOR-4`)** | All 6 evidence suites report PASS (`gate-vue-final` 5/5 in `6.465s`, each leaf ≤ 10s: `0.332/0.393/0.395/0.390/4.955s`; `gate-vm-final` 1/1 in `6.529s`; `reg-021` 7/7; `reg-020` 7/7; `reg-019` 9/9; `reg-import` 30/30). **But** `verify_classics_study.py` ignores every `wait_for_text()` return value and lacks `corrupt_*`/`persist_failed` and promised negative/UI tests. |
| Evidence SHA-256 & `s01-delivery.json` binding | **PASS** | All 8 hashes in `docs/reports/reader-023.md` §4 match actual files byte-for-byte. All 6 modified `.at` files match `D:/autostack/plan-artifacts/reader-023/build/ws/s01` SHA-256 identically. Actual binary `s01-ac86e22d-back.exe` matches `48c07229eaafeabfe4065ca5f06ec73f80f6f0d043a9e72f5cf2c513db550af4`. Every `summary.json` binds to `s01-delivery.json` (`d71421a0...`). `reg-import-final/results.json` has `source_unchanged: true` and HEAD-matching file hashes. |
| Screenshots (7 inspected via `read_file`) | **PASS (notes below)** | `26-classics-study.png`: crisp 2×2 warm-paper prototype. `v05-classics-study`/`dark`/`notes`/`graph`/`portrait`: clean typography, real dark mode, zero clipping, host purple `bg-primary` per README rule. Note: `v05-classics-graph-1200x800.png` cuts off above the 3rd (`待考`) timeline event card. `v06-vm-av-desktop.png`: renders `epub_a` in Desktop AV; pre-existing floating `"有声书配对"` overlap is honestly disclosed. |
| Specs & `README.md` disclosure | **PASS (with `MINOR-1`)** | `docs/design/reader-ui/README.md` honestly discloses `26-classics-study.png` was rendered via Playwright HTML/CSS after `gemini-nano-banana-3` returned HTTP 503 (not AI-generated, not a substitute for real screenshots). `classics-study-and-graph.md` and `autodown-reading.md` are accurate. `docs/README.md` has 4 broken links (`MINOR-1`). |

---

## Findings

### BLOCKER
None.

### MAJOR

1. **`src/front/pages/classics_hub.at:462-492` — Silent error swallowing in `Refresh()` hides `corrupt_*` fail-closed failures**
   - Only `study/plans` surfaces `pr.code` / parse errors to `.err`. The other 6 endpoints (`reviews`, `notes`, `errata`, `xrefs`, `characters`, `timeline`) have empty `catch { }` blocks and no `else { .err = ... }` branch. If any of those 6 JSON files is corrupt or fails to load, `/classics` silently displays an empty list instead of the named `corrupt_*` error code.
   - **Fix**: Check `ok != true` and populate `.err` (accumulate or report first failing endpoint code) in all 6 blocks.

2. **`src/front/pages/classics_hub.at:488` & `src/back/classics_graph.at:383-388` — Timeline `"按人物"` (`by_character`) view is functionally identical to `"按时间"` (`by_time`)**
   - `Refresh()` always requests `/api/classics/timeline?view_mode=...&character_name=` with an empty `character_name`, and there is no character filter/picker control in Tab 4. On the backend, `if vm != "by_book"` applies the exact same chronological sort key (`yr * 1000 + chnum` / `100000000 + chnum`) for both `by_character` and `by_time`. Clicking `"按人物"` only changes the header string `视图：by_character`.
   - **Fix**: Provide a character selector in Tab 4 wired to `character_name` (or group events by character in `by_character` mode when no filter is selected).

3. **`src/back/classics_notes.at:305-321` — Errata state machine allows reopening terminal proposals and retains stale `resolved_revision`**
   - Line 305 checks `cur_st != "open" && cur_st != "pending" && dec != "pending"`. While `classics-study-and-graph.md` documents the `dec != "pending"` wording, in practice a terminal proposal (`accepted`, `variant_recorded`, or `rejected`) can be transitioned back to `pending` and then re-decided to a different terminal status (e.g., `accepted` → `pending` → `rejected`). Worse, line 310 initializes `var rrev str = "" + it.resolved_revision` and never clears it on `reject`/`record_variant`/`pending`, leaving a rejected proposal with a stale `resolved_revision` (e.g., `rev-1-r2`).
   - **Fix**: Reject transitions out of terminal states (`accepted`/`variant_recorded`/`rejected`) unconditionally (or if reopening is explicitly intended, clear `resolved_revision` when leaving `accepted` and update the spec).

4. **`tests/product/verify_classics_study.py:66-78, 529-584` — Non-asserting `wait_for_text()`, header false-match on `待考`, and missing promised negative/UI tests**
   - `wait_for_text()` returns `txt` without asserting `needle in txt`, and **all 9 call sites** (`lines 529, 537, 547, 555, 560, 561, 562, 571, 584`) discard the return value. Timeouts never fail the test.
   - Line 562 `wait_for_text(page, '待考', 3000)` matches the section header `"未定年待考：1"` rather than the undated timeline event card (which is scrolled below the 800px fold in `v05-classics-graph-1200x800.png`).
   - Zero tests exercise `corrupt_*` fail-closed JSON handling or `persist_failed` write failures despite being core guarantees in Plan §2 and the spec.
   - Missing negative/branch controls promised in Plan §4:
     - `V-01`: no bad `plan_id` (`plan_not_found`) test.
     - `V-03`: no `accept` (verifying `resolved_revision`), `reject`, or `pending` decision tests.
     - `V-04`: no missing-quote/field xref rejection (`invalid_xref_params`) test.
     - `V-05`: does not interact with log-unit, reschedule, SM-2 reveal/rate, note filter/add, errata submit/decide, xref add, timeline 3-view buttons, or spoiler toggle.
   - **Fix**: Assert `needle in txt` inside `wait_for_text()` (or at every caller), scope the `待考` check to an event card, and add the missing `corrupt_*`, `persist_failed`, `plan_not_found`, `invalid_xref_params`, `errata accept/reject`, and Tab 1–4 interaction assertions while keeping each Vue leaf `<= 10.000s`.

### MINOR

1. **`docs/README.md:20-23`** — Broken relative links: `018`–`021` link to `plans/018-*.md`..`plans/021-*.md`, which do not exist (`plans/archived/018-*.md`..`plans/archived/021-*.md` do; `docs/design/10-readest-delivery.md` in this same commit updated them properly).
2. **`src/back/classics_graph.at:117`** — Cross-ref dedup checks `(from_book, from_target, to_book, to_target, rel_type)` without `from_chapter`/`to_chapter`, risking false dedup if two chapters share a `target_id`.
3. **`src/back/classics_graph.at:156, 170`** — `cg_filter_chapters_csv` and `cg_char_has_future_ch` check `s == ch.to_string()`, which drops leading-zero chapter tokens (e.g., `"057"`) and could bypass `spoiler_clamped`.
4. **`src/back/classics_graph.at:376, 386`** — `skey = yr * 1000 + chnum` assumes `chapter_num < 1000` and `yr < 100000`. `ccsv.contains(fch)` does raw substring matching rather than CSV token matching (short names can false-match longer names).
5. **`src/back/classics_graph.at:393-407`** — Comment claims `"Simple stable selection/insertion sort"`, but the nested swap loop (`if keys[j] < keys[i] { swap(i, j) }`) is not stable for equal keys.
6. **`src/front/pages/classics_hub.at:163, 463`** — Heading says `"到期 SM-2 回忆复习卡"`, yet `Refresh()` fetches `due_only=false&now_day=0`, so already-rated future-due cards remain under the `"到期"` heading.
7. **`src/front/pages/classics_hub.at:581, 612, 629`** — `NoteAdd`, `ErrataSubmit`, and `XrefAddSample` hardcode sample book/chapter/target values; UI also omits note `delete` and errata `reject`/`pending` buttons (backend supports them).
8. **`src/back/classics_study.at` / `classics_notes.at` / `classics_graph.at`** — JSON loaders catch syntax errors (`corrupt_*`) but do not explicitly validate `version` or that collection fields (`plans`/`cards`/etc.) are JSON arrays.
9. **`docs/plans/023-interactive-classics-and-study-plan.md:27`** — Plan §1 still says `"并与 bookshelf.at / reading_page.at 互通"`, while `T-04` (line 69) and `docs/reports/reader-023.md` §6 honestly disclose they were intentionally left untouched. Align §1 wording for internal consistency.
10. **`docs/plans/evidence/023/reg-import-final/results.json`** — Records `source_before.commit` as base commit `33b71417...` (run prior to committing `7f323f43...`), though all file-level SHA-256 hashes match HEAD identically.

---

## Summary & Recommendation

The core backend modules (`classics_study.at`, `classics_notes.at`, `classics_graph.at`), zero-crate discipline, SHA-256 artifact/evidence bindings, light/dark/narrow UI layout, and README provenance disclosures are solid. However, the 4 `MAJOR` items—silent error swallowing in `Refresh()`, non-distinct `by_character` timeline view in the UI, errata terminal-state reopening / stale `resolved_revision`, and non-asserting `wait_for_text()` + missing `corrupt_*`/`persist_failed`/negative tests—should be fixed before merging. Recommend returning to `work` to address `MAJOR-1..4` (and `MINOR-1` broken links in `docs/README.md`), rebuilding/re-running verification gates, and submitting for a focused re-review.
