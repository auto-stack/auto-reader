# READER-018 r7 focused re-review（r6 的 B 修复复核）

- Plan READER-018 rev1 executing; worktree `D:/autostack/.wt/reader-018/auto-reader`, branch `codex/reader-018-dev`, clean.
- Reviewer: independent read-only subagent `reviewer-018-r7`; no edits/commits; no rebuild/vm/Jade/Notes UI; isolated temp-fixture probe only, no full fresh replay; rustc/cargo occupancy zero before/after.
- Reviewed commit: **`c6c2cf72e92ba6a4fb725870f67f4aefe1284ed9`**. Manifest SHA `6bbd4ec7…`; actual binary SHA `d50ba160…` equals manifest.

## Verdict

**Focused verdict `needs_fix`** (never final pass). **r6 B minimal-entry residual is closed, but r7 introduces a NEW ISSUE in the same guard.**

## A — NEW ISSUE (R7-1, false rejection)

`db.at` builds candidate groups/prefs from current catalog and validates with `valid_catalog`. That validator still restricts `prefs.sort_by` to title|recent|imported and `filter_format` to all|epub|txt|md|ad, while catalog API/canonical accepts 13 extended sort keys and pdf. Probe on d50ba160: POST prefs sort_by=author → ok:true; GET catalog ok canonical; DELETE target ok → valid trash; restore → ok:false `removed catalog snapshot invalid before restore`; book hidden, catalog target absent, removed.jsonl/valid trash intact; reset prefs title → retry ok exact entry. Same false reject with filter_format=pdf. Default prefs restore works. V-01i only default prefs, so gate missed. Fix: validate snapshot entry independently (entry-only / neutral baseline) or align `valid_catalog` prefs enums with `prefs_enum_ok`; add advanced-prefs delete→restore gate.

Original r6 B minimal-entry counterexample now rejects before side effects with state unchanged; retry good succeeds. Missing fields, invalid cover/tags types, unknown keys rejected. Caveat: duplicate raw keys are collapsed by serde_json parse+encode before validation; book_id wrong→target/bogus→valid status snapshots accepted and canonicalized to valid entry (minor normalization, not corruption).

## B — VALIDATED for evidence consistency; coverage PARTIAL

Committed gate-prelim-r52 summary =23/23, 105.817s, V-01e9.197s/V-05c8.306s/V-01i1.972s; report header/§58-59 timings match. Snapshot db.at/jsonx.at equal HEAD; generated db.rs carries guard. No new numeric overclaim. But "r6 B fixed and gate regression" overbroad: fixed only for reported minimal entry under default prefs; R7-1 uncovered. Near-cap timing risk stated appropriately.

## C — VALIDATED unchanged

`git diff --name-only 2fd5508..c6c2cf7` touches source only db.at/gate/docs; structured pending detection, Notes policy revocation evidence, descriptive perf untouched. E stays descriptive (no SLA).

## Closure / next focus

r6 B closed narrowly; not safe wholesale due R7-1. Remaining: R7-1 primary; all previously open final items (Jade public API/scope, unique provenance, PNG/QR/OS deep links, online metadata/per-field provenance, advanced search, vm/AV, Notes UI revoked/multi-tab/in-flight/late receipts, full range-edit transaction, sort/undo, cold/warm acceptance). Next: fix R7-1 and add advanced-prefs delete→restore regression before gate rerun.
