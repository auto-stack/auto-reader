# READER-023 Independent Read-Only Final Review Report (`r2`)

- **Verdict**: **`PASS`**
- **Commit Reviewed**: `b9032f5e32664fe72125be36ae8c2c58d3e8ff6f` (branch `codex/reader-023-dev`, base `main@33b71417cf0b249b27035990d97ea655cf1e3172`, prior `r1`: `7f323f43d5886aac8987339816400a797596387e`)
- **Worktree**: `D:/autostack/.wt/reader-023/auto-reader` (clean, strictly read-only inspected)
- **`Cargo.lock` diff**: `0` lines / `0` bytes / `0` new crates (`git diff main...HEAD -- Cargo.lock`)
- **Finding Summary**: `0 BLOCKER` · `0 MAJOR` · `0 new blocking MINOR` (2 informational/non-blocking observations noted below)

---

## `r1` Finding Closure Table

| `r1` ID | Status | Evidence Verified in `b9032f5e` |
|---|---|---|
| `MAJOR-1` | **CLOSED** | `src/front/pages/classics_hub.at:476-521` — `Refresh()` validates `ok == true` and catches exceptions on all 7 endpoints (`plans`, `reviews`, `notes`, `errata`, `xrefs`, `characters`, `timeline`), accumulating named failure codes into `.err` (zero empty `catch {}` blocks left). |
| `MAJOR-2` | **CLOSED** | `src/front/pages/classics_hub.at:409-427, 505-511, 671-681` — Tab 4 renders `#classics-tl-char-filter` (with `全部人物` + per-character buttons) when `tl_view == "by_character"`, passes `.tl_char_filter` as `character_name` to `/api/classics/timeline`, and clears the filter when leaving `by_character`. |
| `MAJOR-3` | **CLOSED** | `src/back/classics_notes.at:329-348` — Unconditionally rejects transitions out of terminal states (`cur_st != "open" && cur_st != "pending"`, including `dec == "pending"`) with `already_decided`, and resets `rrev = ""` on every non-`accept` decision. `docs/specs/reader/classics-study-and-graph.md:72` matches exactly. |
| `MAJOR-4` | **CLOSED** | `tests/product/verify_classics_study.py` — `wait_for_text()` raises `AssertionError` on timeout across all 19 call sites; `待考` check is scoped to `细柳营确切今址考辨（待考）` event card; adds `plan_not_found`, `corrupt_study_plans`, `persist_failed`, `corrupt_typed_notes`, `invalid_xref_params`, `errata accept/reject/pending/terminal-lock`, leading-zero spoiler clamp (`5,057`), exact CSV token matching (`周` returns 0), `corrupt_xrefs`, and Tab 1–4 UI interactions (log-unit, reschedule, SM-2 reveal/rate, note filter, `by_character` filter bar, `by_book` switch, spoiler toggle on/off). |
| *(Bonus real bug caught)* | **CLOSED** | All 19 JSON loaders (`classics_study.at`: 7/7, `classics_notes.at`: 6/6, `classics_graph.at`: 6/6) enforce `sv != 1` and `json.encode(d.<field>).substr(0, 1) != "["`, preventing `a2r_std::json::parse` returning `Value::Null` from silently returning empty arrays. Verified by live `corrupt_*` negative tests in `V-01`, `V-03`, `V-04`. |
| `MINOR-1` | **CLOSED (no defect)** | Directly verified `docs/README.md:23-26` already links to `plans/archived/018..021-*.md` (updated in `7f323f4`), and all 4 files exist in `docs/plans/archived/` (`r1` misread the links). |
| `MINOR-2` | **CLOSED** | `src/back/classics_graph.at:118-129` — Xref dedup includes `from_chapter` (`cfc`) and `to_chapter` (`ctc`). |
| `MINOR-3` | **CLOSED** | `src/back/classics_graph.at:155-197` — `cg_parse_pos_ch` strips leading zeros cleanly and is used in both `cg_filter_chapters_csv` and `cg_char_has_future_ch`. |
| `MINOR-4` | **CLOSED** | `src/back/classics_graph.at:199-209, 426, 435-437` — `cg_csv_has_token` performs trimmed exact CSV token matching; timeline sort key expanded to `yr * 10000 + chnum` / `1000000000 + chnum`. |
| `MINOR-5` | **CLOSED** | `src/back/classics_graph.at:443-458` — Replaced nested swap loop with a genuinely stable insertion sort (`keys[j] > cur_k`). |
| `MINOR-6` | **CLOSED** | `src/front/pages/classics_hub.at:163` — Heading updated to `"SM-2 回忆复习卡（含全部已建卡）"`. |
| `MINOR-7` | **Accepted / Disclosed** | Hardcoded sample add/submit inputs and omitted note-delete / errata reject+pending UI buttons are honestly disclosed as non-blocking future extensibility in `docs/reports/reader-023.md` §7 (backend endpoints exist and are tested). |
| `MINOR-8` | **CLOSED** | Covered by the 19/19 `version == 1` + array-prefix checks above. |
| `MINOR-9` | **CLOSED** | `docs/plans/023-interactive-classics-and-study-plan.md:30` aligned with `T-04` and report §7 (unmodified `bookshelf.at`/`reading_page.at`). |
| `MINOR-10` | **Informational** | `reg-import-final/results.json` records `source_before.commit` / `source_after.commit` as `7f323f43...` (executed on the uncommitted `r2` working tree prior to committing `b9032f5e`), while `source_unchanged: true`, `binary_sha256` (`da57aa31...`), and `source_before.files` hashes for `classics_study.at`, `classics_notes.at`, `classics_graph.at` match `b9032f5e` byte-for-byte. |

---

## Any New Findings

- **`BLOCKER`**: None.
- **`MAJOR`**: None.
- **`MINOR` (non-blocking, informational)**:
  1. `src/front/pages/classics_hub.at:510` — `cparam` (e.g., `周亚夫`) is concatenated directly into the query string without explicit URL-encoding; works in browser/Playwright and current backend, but consider encoding if arbitrary special characters (`&`/`#`/`%`) are ever supported in character names.
  2. `tests/product/verify_classics_study.py:689-690` — Clicking `周亚夫` in `#classics-tl-char-filter` asserts `视图：by_character`, not event-count narrowing (all 3 demo events reference `周亚夫`; exact CSV token exclusion is already covered in `case_v04`).

---

## Evidence & Hash Verification

All 6 suites pass and bind to `s01-delivery.json` (`d1e2b6ca...`) and `s01-ac86e22d-back.exe` (`da57aa31...`):

| Suite | Result | Elapsed | Leaf Timings |
|---|---|---|---|
| `gate-vue-final` | `all_ok: true` (5/5) | `8.613s` | `V-01` `0.62s`, `V-02` `0.399s`, `V-03` `0.684s`, `V-04` `0.511s`, `V-05` `6.399s` (all `<= 10.000s`) |
| `gate-vm-final` | `all_ok: true` (1/1) | `9.239s` | `V-06` `9.239s` (`av-evidence.json` recorded) |
| `reg-021-final` | `all_ok: true` (7/7) | `22.942s` | — |
| `reg-020-final` | `all_ok: true` (7/7) | `12.128s` | — |
| `reg-019-final` | `all_ok: true` (9/9) | `11.064s` | — |
| `reg-import-final` | `passed: true` (`30/30` `PASS`) | — | `source_unchanged: true` |

**SHA-256 Spot-Checks (8/8 EXACT MATCH)**:
- `s01-delivery.json`: `d1e2b6ca67e7f54381040749323088221acf56d3477a980ff526bb6fd89e7bbf` ✓
- `s01-ac86e22d-back.exe` (`C:/Users/zhaop/.codex/reader-artifacts/plan-012/target/debug/s01-ac86e22d-back.exe`): `da57aa312f8667537acc6fd70cbf6e63912f3b2a7a89fd302944fadec89be001` ✓
- `gate-vue-final/summary.json`: `921868e7e57ae580d1ea23c1f427a9fa6017ac13c4b5624be6c71120a1092f91` ✓
- `gate-vm-final/summary.json`: `aadce8af77747f26974bd5a4e41536f602058d92763ebca817bdf74a13ae6108` ✓
- `reg-021-final/summary.json`: `cfeb4fca6e77be85bf17ce2b2c27ab1dafa70fd1f6a3f1e0f497472e89a972b8` ✓
- `reg-020-final/summary.json`: `76d073e52a2d1d91a23eaf280ac171872a69baeedbd3c4208b34f434eb19bdfd` ✓
- `reg-019-final/summary.json`: `b67267edc38b6f35a904d69d0666de94350aff59b8c358db01b36398cd949fbe` ✓
- `reg-import-final/results.json`: `b2d6dc0095a91b83a594ff3c3d8782dc1c98708eb6bc51cfb5202a6c34d385d1` ✓

**`r2` Source Binding (`wt` vs `D:/autostack/plan-artifacts/reader-023/build/ws/s01`)**: 6/6 EXACT MATCH (`classics_study.at`, `classics_notes.at`, `classics_graph.at`, `api.at`, `classics_hub.at`, `app.at`).

**Screenshots Visually Inspected (6/6)**:
- `v05-classics-study-1200x800.png`: Crisp light layout, `《史记》本纪与列传` (`1/82`, `顺延 2 天`), `《庄子·内篇》晨读`, `SM-2 回忆复习卡（含全部已建卡）` showing `interval 1d · EF 250` and revealed answer.
- `v05-classics-notes-1200x800.png`: Filter bar, `variant · editor` / `gloss · ai` badges, and `《静夜思》` errata card (`open`) rendered cleanly.
- `v05-classics-graph-1200x800.png`: `防剧透：前 10 章` clamps `周亚夫` bio, and the **3rd timeline event card (`年份待考` / `细柳营确切今址考辨（待考）` / `待考` badge) is fully visible**.
- `v05-classics-dark-1200x800.png`: Genuine semantic dark mode (`luma_dark: 19.9` vs `luma_light: 248.1`), clear contrast.
- `v05-classics-portrait-375x812.png`: Clean wrapping with zero horizontal overflow or clipping.
- `v06-vm-av-desktop.png`: Real Desktop AV WebView2 rendering `epub_a` (pre-existing floating `"有声书配对"` overlap disclosed in report §6).

---

## Recommendation

**Approve (`PASS`) for archival and merge** of `codex/reader-023-dev@b9032f5e32664fe72125be36ae8c2c58d3e8ff6f` into `main`. All `r1` `MAJOR` findings are cleanly closed, the real `a2r_std::json::parse` fail-closed gap is fixed across all 19 loaders, all 6 verification/regression suites pass with exact SHA-256 and `s01` snapshot bindings, `Cargo.lock` is untouched, and screenshots verify both visual quality and the previously cut-off `待考` event card.
