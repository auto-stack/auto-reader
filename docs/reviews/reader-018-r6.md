# READER-018 r6 focused re-review（r5 后复核）

- Plan READER-018 rev1 executing; worktree `D:/autostack/.wt/reader-018/auto-reader` branch `codex/reader-018-dev`, clean.
- Reviewer: independent read-only subagent `reviewer-018-r6`; no edits/commits.
- Reviewed commit: **`2fd5508b9ac96992e1bb74069d401dc533c44f8c`**. Manifest SHA `3dce7374…`; actual binary SHA `f3ba3844…`.
- Limits: read-only; no rebuild/vm/Jade/manual Notes UI. Fresh replay: 21/23, 142.226s — V-01d 19.402s, V-05c 10.868s timed out only (`elapsed>10`), all functional labels completed; occupancy zero at start, two cargo processes present at end. Not a fresh pass; reinforces timing fragility.

## Verdict

**Focused verdict `needs_fix`.** Repairs A/C/E validated; D evidence holds; **B has a new blocking residual**.

## Per-item

- **A — VALIDATED.** Pending detection parses each trimmed removed.jsonl line. Scratch probe: reordered keys + spaces + CRLF and compact-empty trash → ok:false / snapshot missing; book hidden, catalog target absent, removed log unchanged; restoring trash → retry ok true, exact catalog entry, target removed from trash/log. Existing compact/absent/repair-retry cases remain. Minor false-positive: valid JSON non-entry `{"book_id":victim,"removed_at":0}` triggers pending and reports snapshot missing (instead of invalid log) but leaves state untouched. Malformed JSON/overflow still fail closed downstream. Probe `review-r6/probe_ab.json`.
- **B — NEW ISSUE (pre-existing shape-guard gap, not introduced by whitespace stripping).** Pretty-valid snapshots restore correctly; malformed pretty trailing-comma/missing-comma/comment/stray-token variants rejected before side effects. However syntactically valid but schema-incomplete `{"version":1,"books":[{"book_id":T}]}` passes has_target; DELETE then restore returns ok:false ("catalog entry missing cover") **after** restore_book_json succeeded: book present, catalog target absent, removed.jsonl emptied (0 bytes), trash unchanged. Snapshot must be schema/catalog-entry validated before book/log mutation. Add regression alongside pretty acceptance. Probe `review-r6/probe_ab.json`.
- **C — VALIDATED.** Live Notes: policy entries[] made two search and two get calls return HTTP200 ok:false err_code permission_denied; list also denied; revoked responses contain no note marker. Restoring policy reauthorized search (same nid) and get. Backend proxies each request, no caching. Committed assertions only check ok:false; hardening should assert permission_denied and absence of returned note data. Remaining: UI revoked view, multi-tab, in-flight/late receipts/offline recovery. Probe `review-r6/probe_c.json`.
- **D — VALIDATED for evidence/status; fresh replay timing caveat.** Manifest SHA equals r50/r51 inputs sha; actual binary sha equals manifest; snapshot db.at matches HEAD. gate-run62 summary identical committed gate-prelim-r51 (23/23, 86.716s). Failed run60 summary retained. Report round81; no "r4/r5 closed" claim; V-05c 7.648s near-limit risk stated. Independent replay 21/23 142.226s failed timing only (V-01d 19.402s received, V-05c 10.868s), occupancy zero at start and two cargo processes at end. Not fresh pass; timing fragility reinforced.
- **E — VALIDATED.** Performance evidence unchanged descriptive single-run, no SLA/budget, shared-machine caveat, no gate timing assertion.

## Remaining / next focus

Fix B transactionally and add regression first. Final still needs_fix: Jade public API/scope, unique provenance, PNG/QR/OS deep links, online metadata/per-field provenance, advanced search, vm/AV, Notes UI revoked/multi-tab/in-flight/late receipts, full range-edit transaction, sort/undo and cold/warm acceptance.
