# READER-018 r1 formal review

- Plan: `READER-018` · revision `1` · status at review `executing`.
- Scope: **final** (AC-01～AC-05 / §6 V-01～V-07).
- Reviewer: independent read-only subagent context `reviewer-018-r1` (no edits, no commits). This is a distinct-context review, not a self-approval.
- Worktree/branch: `D:/autostack/.wt/reader-018/auto-reader`, `codex/reader-018-dev`.
- Reviewed commit: **`bfbba2ef8ba316fcc7c13f6fc22d1b17e6840ba8`**; baseline main `ed89488a1f2a887393f3082934b241ab38eaacd7` (plan `base_commit`). Worktree clean at freeze.
- Contract: `docs/plans/018-library-and-notebook.md` revision 1 (including current §9), report `docs/reports/reader-018.md`, committed evidence `docs/plans/evidence/018/`, gate `tests/product/verify_library_notebook.py`.
- Review limits: inspected committed code/evidence and replayed only the committed gate with `--profile vue` into a fresh scratch dir (`D:/autostack/plan-artifacts/reader-018/t00/review-r1/summary.json`): **12/12 PASS in 44.011s, all cases <10s**. Did not run vm profile/real AV, old regression suites, Jade, or full Windows Notes UI. Dependency identities: prebuilt n01 delivery manifest (inputs_sha256 `cf47e3e68b40cd77a37c99eb7cf0632d6009ea0d2d02d5563002166ff98fd532`).

## Verdict

**`needs_fix`** — not ready for final acceptance. AC-01～AC-05 are not fully supported; AC-04 has an unresolved Jade dependency. If Jade does not provide the required public API, the owner must revise scope through a new plan revision; local exports cannot close it.

## Acceptance mapping

| AC | Verdict | Basis |
|---|---|---|
| AC-01 | FAIL (partial) | V-01/V-01b/V-02 prove rule eval, priority ownership, metadata override, original-export SHA. Full key ordering, reversibility, batch lifecycle, cold recovery, online lookup, cover correctness, rule editing absent. |
| AC-02 | FAIL | V-03/V-03b prove literal source-text search + one UI click-through. Authorized Notes search absent; advanced queries + visible skipped ranges absent. |
| AC-03 | FAIL (partial) | V-04/V-04b prove confirmed clear, retained IDs, anchor immutability, actual prev/next clicks. Range edit/replacement UI, action ordering, opacity, newline-preserving copy absent. |
| AC-04 | FAIL | V-05b is genuine scoped Notes service success/denial evidence. Jade has no implementation/evidence; Notes conflict/tabs are scratch-only; V-05b restarts Backend only, not Notes. |
| AC-05 | FAIL (partial) | V-06/V-06b prove parsers, deterministic replay, conflict replace, malformed zip zero-write, reference revocation, HTML save. Wrong-book protection is title-only, PNG/QR and OS deep-link absent, multi-candidate UI incomplete. |

## Blocking findings (with next checks)

1. **AC-04 — Jade handoff missing.** No Jade receive-reference/authorization/receipt/revoke API or client/test. Expected authorized receive/refusal/revocation/cold revisit. Next: obtain API fixtures + real Reader→Jade round trip, or revise scope (new revision).
2. **AC-02 — Authorized Notes search absent.** `search_all_json` only scans source-text manifests; V-03/V-03b never query Notes. Next: separate authorized Notes result/locator path + denied/revoked/cold-revisit cases.
3. **AC-03 — "Replacement" not a workflow.** V-04 keeps old anchor then independently creates another highlight; no mouse range editor / confirmation / withdraw path tested. Next: edit selection → new ID → confirm → old display withdrawn; reopen and verify survivor.
4. **AC-05 — Wrong-book protection title-only.** Preview/import compare only non-empty titles case-insensitively; equal-title or omitted-title payloads bypass. Next: two same-title books + empty title payloads per format; wrong provenance rejected.
5. **AC-05 — PNG/QR/OS deep-link not delivered.** V-06b only accepts HTML strings/save; `qr_text` is a URL string. Next: render/read back PNG, decode QR, exercise valid/revoked/tampered links.
6. **AC-01 — Online metadata lookup absent.** No lookup route/UI or per-field provenance preview; V-02 just refreshes fixture metadata. Cover replacement/hidden pixels/bad-image/write-failure unproven. Next: real lookup per-field accept/reject, override preservation, cover/negative assertions.
7. **AC-01 — Library verification below §6.** V-01 only checks one nested-rule set equality and sort prefs, not independently ordered sequences for all keys; batch status/undo/delete-restore/cold reload and measured cold/warm service unverified.
8. **AC-02 — Advanced search absent.** Literal query + case flag only; regex/approximate/diacritic and invalid-regex fallback required by V-03 absent.
9. **AC-04/vm — Desktop profile never run.** `--profile` recorded only; UI leaves launch Chromium directly. V-07 shrinks 1000→3 books despite docstring and omits IME, dark mode, focus, selection tests.
10. **AC-04 — Notes cold/conflict evidence incomplete.** V-05b restarts Backend only, Notes process stays alive. Multi-tab/conflict/main-window-edit evidence is scratch. Next: stop/restart both, reopen same scoped note; in-flight save/late receipt/offline recovery in gate.
11. **AC-05 — Multi-candidate manual import unfinished.** UI smoke covers one ambiguous entry; on failure UI clears `ex_manual` and loses accumulated choices. Next: multiple ambiguous entries, all choices retained, one atomic import with explicit conflict policy.

## Overclaims to correct (already addressed or to address)

- V-06b had a reassigned/duplicate return whose first "checked" list claimed exchange checks that never ran in that leaf; gate r20 copies those false labels. (Fix follow-up: remove dead return and correct labels.)
- "Anchor/replacement", "wrong-book rejected", "cold Notes" overstate actual scope: immutable-anchor + independent create, title equality, Backend-only restart respectively.
- Report §1/§3 7/7 headline is superseded by later 12/12 addenda; consolidate before any final report.
