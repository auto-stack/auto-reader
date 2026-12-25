# READER-018 r3 focused re-review（r2 后修复复核）

- Plan `READER-018` revision 1 (executing); worktree `D:/autostack/.wt/reader-018/auto-reader`, branch `codex/reader-018-dev`.
- Reviewer: independent read-only subagent `reviewer-018-r3`; no repo edits/commits; worktree clean at start/end.
- Reviewed commit: **`c96c6f0e0a632e8b9c5b5c49eacfa48399d29311`**. Previous controlling reviews: r1 full needs_fix (`docs/reviews/reader-018-r1.md`), r2 focused (`docs/reviews/reader-018-r2.md`).
- Fresh committed-gate replay from matching manifest (inputs_sha256 `4ab60c…`): **23/23 PASS, 86.580s, max 6.074s** → `docs/plans/evidence/018/review-r3/summary.json`.
- Limits: read-only repo inspection, one fresh Vue replay, scratch-only fault probes. No rebuild, vm/AV, Jade, OS deep-link, multi-tab Notes execution.

## Focused verdict

Repairs since r2 are materially validated, but **final remains `needs_fix`**. This is not acceptance; plan remains executing.

## Per-repair validation

1. **Range edit: normal flow VALIDATED; r1 #3 still partial.** `reading_page` has chapter/paragraph inputs; create + GET verify use chv/piv. V-04c covers invalid quote (old kept), same-para text replacement, then para0→1 / quote `original`. Chapter stays 1, so `chapter-paragraph-move` label only proves paragraph move. No mouse drag; create→verify→delete non-transactional; lost delete response + retry can duplicate new record.
2. **Notes UI search: VALIDATED.** NbSearch/NbMore read `next_cursor` only when `nb_total > nb_items.len()` (Notes omits it without more). V-05c uses live scoped Notes, capture, panel search, result click, asserts body equality. Gate asserts only `命中 1 条` although message deterministically includes `已显示 1 条`; revocation UI/locator jump/NbMore UI remain untested; historical next_cursor failure evidence not retained. Replay passed.
3. **Manual exchange: VALIDATED core.** Preview resets mode; DoExchangeManual passes ex_manual_mode; selected-index candidates removed. V-06c covers two-ambiguity accumulation, `选第 0 条` gone, atomic second choice, replace content same ids. Caveats: gate directly tests `replace` not default `skip` conflicts; candidates removed before response so transport failure can strand a choice without fresh preview. r1 #11 core repaired.
4. **Sort oracles: VALIDATED.** Independent Python oracles don't call app sort code; full 20/10-book DOM order; non-default author vs none differs. All 13 primary asc keys covered; desc only title/recent/imported; secondary only author/none. Residual: reading fixture chapter1/1, so time_remaining only 0%/100%, never partial nonzero-progress calculation.
5. **Lifecycle: normal reversible path VALIDATED; NEW ISSUE in failure recovery.** Removal preserves covers; snapshot/restore preserve catalog entries; V-01i passes before/after/cold. Scratch probe: second DELETE returns `book not found` without duplicate trash; second restore returns `no removed records` without duplicates. **Failure probe:** with catalog made invalid between DELETE and restore, first restore returned `{"ok":false,"error":"catalog expected property name"}` but had already restored the library book and removed its `removed.jsonl` record. After restoring valid catalog bytes, retry returned `no removed records`; library target=1, catalog target=0, trash target=1. Catalog refill occurs after restore log is cleared, so retry cannot recover via API. Gate omits fault/retry. Cover orphan purge absent; V-01i target status unread, so status-preservation equality not discriminating.
6. **V-01j cross-page select-all: VALIDATED.** 49 books/two pages, selection persists, confirm, API all 49 reading; last book originally unread so count discriminating. StaticUI avoids observed Chromium restricted list. run52 summary retains V-03b failure/all_ok false but error is truncated before naming ERR_UNSAFE_PORT/5060; that detail not independently recoverable from artifact.
7. **Gate-run53 VERIFIED.** Committed summary 23/23, 82.756s; manifest SHA matches `4ab60c…`; replay confirms current code.

## Still open / recommended

- Jade #1 is a hard external prerequisite: decide public API or plan revision first.
- Fix lifecycle failure ordering (do not clear removed record until catalog refill commits; make retry recover) and add fault/retry tests.
- r1 #4 unique provenance; #5 PNG/QR/OS deep link; #6 online metadata lookup/field provenance; #8 advanced search; #9 real vm/AV; #10 Notes conflict/multi-tab/in-flight/revocation and delegated Jade authorization; #7 true undo, full secondary/desc matrix, cold/warm/index/peak timing.
- r1/r2 remain controlling; report correctly avoids final acceptance.
