# READER-018 r2 focused re-review（r1 修复复核）

- Plan: `READER-018` revision `1` (executing); worktree `D:/autostack/.wt/reader-018/auto-reader`, branch `codex/reader-018-dev`.
- Reviewer: independent read-only subagent `reviewer-018-r2`; no edits/commits. Worktree clean at review start.
- Reviewed commit: **`30f4be6c1a7f40d62995521d0a7ac6dbc76bb087`**.
- Scope: **focused** re-review of r1 repair claims A–F; NOT final acceptance. r1 full review remains at `docs/reviews/reader-018-r1.md`.
- Evidence: committed r28 summary + independent gate replay after observing rustc/cargo occupancy zero into `D:/autostack/plan-artifacts/reader-018/t00/review-r2/summary.json` → copy `docs/plans/evidence/018/review-r2/summary.json`: **14/14 PASS, 47.827s, max case 6.035s**; matches gate-run36 r28 labels. Delivery manifest hash matches evidence.
- Limits: did not rerun vm/AV, full Windows Notes UI, Jade. Historical external occupancy cannot be proven from summaries alone; run33/35 failure character matches timing-only failures.

## Focused verdict

**r1 repairs A–F are mostly validated, but final r2 remains `needs_fix`** because earlier r1 findings remain. This is not an acceptance pass.

## Finding-by-finding

- **A — CLOSED.** V-06b has one return, with exactly the four executed checks (quote-ref create/resolve/revoke, anchor mismatch, four HTML layouts, save/readback SHA). V-06 checked labels correspond to actual steps; current r28/replay show corrected labels. Historical `gate-prelim-r20` remains mislabeled but is not current evidence.
- **B — stated checks VALIDATED; r1 #2 PARTIAL.** V-05b terminates/restarts real Notes on same NOTES_DATA_DIR/new port, waits `notes.fpack/1`, closes/reopens Backend, cold-reads same nid/revised body. Search hit/no-hit/other-book denial uses real `/api/fp/note/search` proxy. Stale expected_revision rejected and body kept. Caveat: earlier single-leaf `v05b-stale-conflict-try5` summary lacks stale label despite report §25 citation; rely on r28/replay. API-only: no Notes UI search/locator click or revoked case, so AC-02 partial.
- **C — PARTIAL.** Readest/ReadEra source_author parsed; preview+import reject empty title and compare non-empty author to rec.author. Tests cover only Readest preview for empty title/wrong author (wrong title covers preview+import). Equal-title + same/omitted/empty author still bypasses; two such books indistinguishable; Moon+ author always empty. Import has no new direct negative test. r1 #4 remains.
- **D — flow VALIDATED; r1 #11 PARTIAL if read literally.** ex_choices appends per-index candidates; on manual_required buttons retained; clears only success; server accepts exact preview candidates and writes only all-resolved. Committed smoke chooses idx0 then idx1, sees 仍需人工匹配, then both annotations; screenshot agrees. Still scratch not permanent gate. `.DoExchangeManual` hardcodes `on_conflict:"skip"` (no policy choice); repeated same-index clicks append duplicates without reselect indication, server uses last matching.
- **E — five scenarios VALIDATED; r1 #7 PARTIAL.** V-01d uses Python `workspace_fixture.expected` independent of app code, all 20 DOM ids, five primary asc/desc scenarios. `about:blank` then revisit is a full Vue reload, not SPA soft-refresh/service restart; non-default cases prevent stale-store false pass. V-01c title-asc equals fixture default, V-01d discriminates persisted non-default prefs. Only primary with secondary none; secondary, remaining ten sort keys, batch lifecycle/undo/delete-restore, cold/warm timings unverified.
- **F — VERIFIED.** Committed r28 is 14/14, 52.087s all <10s, labels match clean HEAD; fresh replay 14/14, 47.827s. Run33 only V-01d 12.532s; run35 only V-01c 10.666s/V-01d 23.846s elapsed errors; failed summaries retained. Timing character matches external occupancy, not assertion regression.

## New/remaining overclaims to correct

- Report top block said "第47轮" while summarizing gate-run36/round48 and pointed to §19–§25; stale. (§25 single-leaf citation omitted the new stale assertion.)
- r1 unresolved: #1 Jade handoff blocked/external API or scope revision; #3 range-edit/confirm/withdraw workflow; #5 PNG/QR/OS deep-link; #6 online metadata lookup; #8 advanced search; #9 vm profile/real AV; #10 Notes UI multi-tab conflict/main-window edit; #2 partial authorized Notes UI/revoked; #4 residual unique provenance; #7 remaining sort keys/batch lifecycle etc.

## Recommended next focus

Resolve Jade prerequisite/scope decision first (hard blocker: external API or new plan revision). For implementation work, prioritize actionable end-to-end range-edit workflow (#3), then unique-book provenance, PNG/QR/OS links, metadata, advanced search, vm AV, full sort/batch coverage.
