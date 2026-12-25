# READER-018 r5 focused re-review（r4 后修复复核）

- Plan READER-018 rev1 executing; worktree `D:/autostack/.wt/reader-018/auto-reader` branch `codex/reader-018-dev`, clean.
- Reviewer: independent read-only subagent `reviewer-018-r5`; no edits/commits; one fresh gate replay after rustc/cargo occupancy zero (scratch only).
- Reviewed commit: **`67386ec595c12d709a4a8292fb390d7a53591fd7`**. Manifest SHA `5c53284d…`; actual binary SHA matches declared `da2e13a66565…`; source snapshot matches clean HEAD.
- Fresh replay: **23/23 PASS, 71.063s** (V-01i 1.463s, V-05c 6.834s) → `docs/plans/evidence/018/review-r5/summary.json`. Limits: read-only, no rebuild/vm/Jade/Notes manual UI.

## Focused verdict

**final READER-018 remains `needs_fix`.** Validation only; not final acceptance.

## A — PARTIAL; new residual bypass

The guard parses compact trash, sets `has_target`, and rejects `snapshot missing` before `restore_book_json` for tested canonical cases (compact empty snapshot, missing trash file, earlier catalog/trash corruption; repair→retry covered). **Fresh scratch bypass:** after DELETE, rewrite the still-valid removed-log record with ordinary whitespace (`{"book_id": "…", "removed_at": 0, …}`), replace trash with `{"version":1,"books":[]}`, restore → `ok:true`; book returns, catalog missing target, removed log emptied. `valid_removed_entry` accepts whitespace/reordered keys, but the new guard used a raw compact substring, so `pending` missed. Escaped/reordered valid forms share the risk. Pretty-printed valid trash still rejected by raw-shape check (pre-existing). Fix needed: derive pending membership from parsed/validated removed entries, add whitespace/key-order regression. Probe scratch `review-r5/probe.json`.

## B — VALIDATED (genuine conflict exercise); timing/evidence caveat

External note/update uses current revision and succeeds. After the 1600ms wait, filling editor triggers autosave at stale host revision, producing real `revision_conflict`; UI shows Conflict + external server body through conflict branch. Asserts draft remains `CONFLICT DRAFT keep me`; clicks Rebase→Submit and verifies via note/get that body becomes draft. Committed screenshot shows resolved Saved, not antecedent Conflict screenshot. Not a false pass. Timing tight: committed V-05c 7.415s, replay 6.834s vs hard 10s cap; explicit waits alone 2.1s and polling loops could consume 14s worst-case. Scratch try6 summary records earlier no-wait failure `ok:false`, 12.395s, failed Conflict assertion; not committed evidence; report's "8s后失败" describes poll loop not elapsed wall time. Split/trim case to reduce flake.

## C — VALIDATED

`perf-v01-r1/summary.json` unchanged since r4 (zero diff); prior r4 judgment stands: descriptive, single-run/shared machine, no SLA or gate threshold.

## D — VALIDATED for identity/evidence correspondence

Manifest SHA equals run58 inputs sha; actual binary sha equals declared; manifest snapshot db.at/front match clean HEAD; committed run58 summary/screenshot identical to gate-run58 artifact. Header "第77轮" consistent; counts/77.542s accurate; report still says not final acceptance. Minor overstatement: "r4 gap already closed" must be qualified to canonical removed-log serialization given A.

## Remaining focus

Jade public prerequisite; unique provenance; PNG/QR/OS-integration; online metadata/field provenance; advanced search; real vm/AV; Notes multi-tab/revoke/in-flight/late receipts and Jade authorization; full range-edit transaction; sort/undo and cold/warm acceptance.
