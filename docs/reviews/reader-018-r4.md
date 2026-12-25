# READER-018 r4 focused re-review（r3 后修复复核）

- Plan READER-018 rev1 executing; worktree `D:/autostack/.wt/reader-018/auto-reader`, branch `codex/reader-018-dev`, clean.
- Reviewer: independent read-only subagent `reviewer-018-r4` (no edits/commits; read-only probes + fresh gate replay after rustc/cargo occupancy zero).
- Reviewed commit: **`d54470ad980b88e741dd2a4a2b6d795e2fd9a837`**. Manifest SHA `2137b5b6…`; binary SHA `2af83f71…` matches actual exe.
- Fresh replay: **23/23 PASS, 83.898s, max V-03 5.488s** (`docs/plans/evidence/018/review-r4-gate/summary.json`). Limits: no rebuild; no vm/AV, Jade, or real Windows Notes UI.

## Focused verdict

Focused repair validation only; **final remains `needs_fix`** because earlier r1/r2/r3 findings remain.

## Per-repair validation

- **A — VALIDATED for two injected faults; residual semantic gap (pre-existing).** `db.at` library_restore prechecks existing `catalog_get_json()` (returns on ok:false) then raw trash checks (`"books":[`, trimmed ends `]}`, json.parse/tr.books) before restore_book_json; final source has no new helper. V-01i covers DELETE→corrupt→restore fails→still hidden/trash retained→repair→retry→exact catalog entry/cover for both catalog and trash faults. Scratch probe: unknown id/no removed records return ok:false with data digests unchanged. **Residual:** after real DELETE, if trash file is deleted or replaced with valid empty `{"version":1,"books":[]}`, precheck allows shape; restore returns ok:true, target in `/api/library/books` but absent from `/api/library/catalog`, removed.jsonl consumed. Pretty-printed valid JSON trash is rejected by strict raw-format check (internal writer compact). Not introduced by precheck; recovery coverage partial.
- **B — VALIDATED.** V-06 same empty-title/Wrong-Author payloads sent through import; asserts ok:false + error substrings and annotations still 2 after both negatives. V-06 passed run56/replay. V-04c label now `paragraph-move-new-id-survives`; chapter still 1, so no chapter-move overclaim. V-06 checked labels weren't extended for new import assertions (under-labeling only).
- **C — VALIDATED.** Perf evidence labeled descriptive, single-run shared machine/no SLA/no gate threshold; matches scratch summary; warm books median 0.0853 correct; report §48/top repeat boundary; no overclaim.
- **D — VALIDATED.** Manifest/binary SHA match, run56 summary 23/23 82.720s and labels match source; fresh replay confirms. Failed summaries retained (run52 unsafeport, v01i trash first try). Single-leaf V-06 1.124s backed by scratch gate-v06-try2 summary.

## Still open / next focus

Jade prerequisite (no public receive/authorize/receipt/revoke API)—decide public API or new plan revision; unique provenance (#4); PNG/QR/OS deep links (#5); online metadata lookup/field provenance (#6); advanced search (#8); real vm profile/AV (#9); Notes conflict/multi-tab/revocation and Jade authorization (#2/#10); full range-edit workflow/transaction (#3); remaining sort/undo and stable cold/warm acceptance evidence (#7). If restore promises catalog preservation, define/test valid-empty or absent-snapshot case above.
