# READER-018 r8 focused re-review（r7 R7-1 修复复核）

- Plan READER-018 rev1 executing; worktree `D:/autostack/.wt/reader-018/auto-reader`, branch `codex/reader-018-dev`, clean.
- Reviewer: independent read-only subagent `reviewer-018-r8`; no edits/commits; isolated temp probe only; no full replay/rebuild/vm/Jade/Notes UI; rustc/cargo occupancy 0 before/after.
- Reviewed commit: **`9a6ae07c71b37bc21f6249b72cc61ce1d92ec859`**. Manifest binary SHA `90b61537…`.

## Verdict

**FOCUSED VERDICT: R7-1 repair is VALIDATED and closed; overall final remains `needs_fix` for pre-existing open items.**

## A — VALIDATED

Set comparison `catalog.at prefs_enum_ok` vs `jsonx.at valid_catalog_prefs`: sort 13/13, formats 6/6, missing 0, extra 0. Source grep finds only those validators; snapshot/generated `.rs` carry new lists. Probe on manifest binary SHA `90b61537…`: **20 DELETE→restore cycles covering all 13 sort keys and all 6 formats including pdf and author/pdf**, asserting exact entry/cover bytes/prefs retained incl `filter_format`. Invalid API values unknown_sort/docx/TITLE/empty rejected prefs unchanged; numeric sort rejected invalid JSON; tampering current catalog with unknown_sort/docx makes restore ok:false enum error before side effects; repair retry succeeds. No disallowed value accepted.

## B — VALIDATED, narrow/disclosed coverage

V-01i asserts API POST ok, GET author/pdf, DELETE, restore ok, exact entry/cover, post-restore sort_by=author; it does not separately assert post-restore filter_format (probe does). Unit fixtures unchanged: default title/all and recent/epub valid, bad view/type/extra rejected; no new unit case for invalid enum. Single-leaf 2.623s; scratch and committed gate-prelim-r53 hash-identical: 23/23 90.679s, V-01i 2.493s, V-05c 7.700s, manifest SHA `7b3b3a…`, matching round83; caveat wording accurate, no broader claim.

## C — prior validations remain VALIDATED; documentation-only issue corrected

Diff c6c2cf7..HEAD only jsonx.at, V-01i, gate summary, docs; db.at structured-pending, V-05b policy revocation, perf evidence untouched. r7 doc tracked at 8d36bba; probe-only review no summary needed. **Documentation-only issue:** report §61 and main plan §9 said after "R7-1已修复" that "所有 r1–r7 findings仍未修"—should say remaining earlier findings (excluding R7-1), not R7-1. Behavior unaffected; wording to be corrected this round. Reviewer phrase "r7 introduces a NEW ISSUE" ambiguity suggested "newly identifies".

## D — VALIDATED

gate64/report/scratch agree 23/23 90.679s, V-05c 7.700s; near-10s risk appropriately qualified. No fresh replay; evidence reused only.

## Remaining

Prior open final findings (Jade public API/scope, unique provenance, PNG/QR/OS deep links, online metadata/per-field provenance, advanced search, vm/AV, Notes revoked/multi-tab/in-flight/late receipts, range-edit transaction, sort/undo, cold/warm acceptance). No new code blocker from R7-1. Next: correct wording, close prior findings before final.
