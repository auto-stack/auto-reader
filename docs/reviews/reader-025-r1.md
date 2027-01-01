# READER-025 Independent Read-Only Review (r1)

- **Worktree**: `D:/autostack/.wt/reader-025/auto-reader`
- **Branch**: `codex/reader-025-cross-platform-probe`
- **Base (`main`)**: `5a455d7587d0b172779a1c7555be709de3073d0e`
- **Candidate**: `a52048fa240bed1fd670cb6adff57ec8d6733a9f`
- **Verdict**: **`needs_fix`**

---

## Summary

Windows WinRT TTS isolation (`#[cfg(windows)]`), `assist_hub.at` honesty checks, `Cargo.lock` / tag hygiene, and the A2R probe report are all solid and verified. However, there is **1 `MAJOR` defect** in the untested `#[cfg(not(windows))]` `espeak-ng`/`espeak` voice parsing and validation round-trip that breaks voice selection and gender reporting on Linux hosts where `espeak-ng` is installed, plus several `MINOR` hardening/accuracy items.

---

## Findings

### BLOCKER
- None.

### MAJOR
1. **`espeak-ng --voices` ID/gender parsing mismatch breaks `tts_voices` → `tts_synth` round-trip** (`src/back/reader_assist/engine.rs:620-641`, `873-884`)
   - **Self-rejecting voice IDs**: `tts_voices_json()` emits `cols[3]` (the display `VoiceName`, e.g., `English_(America)`, `Chinese_(Mandarin)`) as `"id"`, whereas `tts_synth()` restricts `voice_sel` to `[A-Za-z0-9_+.-]`. Any voice containing `(` or `)` returned by `tts_voices_json()` is immediately rejected with `voice_unavailable` (`invalid Linux TTS voice identifier`), and `espeak-ng -v` expects the language code (`cols[1]`, e.g., `en-us`) or voice file (`cols[4]`, e.g., `gmw/en-US`), not `VoiceName`. Use `cols[1]` (or `cols[4]` if `/` is handled carefully) as `"id"` and keep `cols[3]` as `"name"`.
   - **Gender misparse**: `espeak-ng --voices` column `cols[2]` (`Age/Gender`) uses formats like `--/F`, `--/M`, `30/F`. `gender_col.starts_with('F') || gender_col.starts_with('f')` evaluates to `false` for `--/F` / `30/F`, misclassifying female voices as `"male"`. Check the segment after `/` (or `eq_ignore_ascii_case("F")` / `starts_with('F')` on `gender_col.rsplit('/').next()`).

### MINOR
1. **Temp WAV filename collision under concurrency** (`src/back/reader_assist/engine.rs:886-890`): `auto-reader-tts-{pid}-{now_ms()}.wav` can collide if two requests run within the same millisecond in the same process. Add a process-global `AtomicU64` sequence counter.
2. **Empty `PATH` entries and missing Unix execute-bit check** (`src/back/reader_assist/engine.rs:568-579`): `std::env::split_paths` yields `""` for empty `PATH` components (probing `./<tool>` in cwd), and `cand.is_file()` does not check Unix execute permission (`PermissionsExt::mode() & 0o111 != 0`).
3. **Leading `-` permitted in `voice_sel`** (`src/back/reader_assist/engine.rs:873-884`): `voice_sel` permits `b'-'`, allowing values starting with `-` (e.g., `"-x"`). Reject `voice_sel.starts_with('-')` (note: `Command::arg` prevents shell injection, and `espeak-ng` already passes `--` before `text`).
4. **32 MiB limit checked after full `fs::read`** (`src/back/reader_assist/engine.rs:920-932`): check `fs::metadata(&tmp_wav).len() > 33_554_432` before reading the entire WAV into memory.
5. **Report `main.rs` size labels char count as bytes** (`docs/reports/reader-025-cross-platform-and-a2r-probe.md:57`): report writes `1,995,038 B / 28,759 行`. Actual UTF-8 size on disk is **`2,021,737` B** (`1,995,037` is the decoded character count; `28,759` matches `split('\n')`).
6. **Spec cache-key string note** (`docs/specs/reader/assisted-reading.md:68` vs `engine.rs:947`): Linux emits `"engine_version":"linux-cli-1"`, while §7 still documents the cache key format with `|winrt-ss-1|` literal. Harmless per-OS, worth noting for completeness.

---

## Exact Evidence Checked

1. **Plan (`docs/plans/025-cross-platform-tts-and-a2r-probe.md`)**: T-01..T-03 `[x]`, T-04/T-05 `[ ]`, `status: executing`, matches scope.
2. **Git & repo hygiene**:
   - `git status --short --branch`: clean on `codex/reader-025-cross-platform-probe`.
   - `git tag --list`: only `v0.1.0` (`v0.1.1` NOT created).
   - `git diff --name-only 5a455d7..a52048f`: exactly 6 files (`docs/plans/.next-id`, `docs/plans/025-cross-platform-tts-and-a2r-probe.md`, `docs/reports/reader-025-cross-platform-and-a2r-probe.md`, `docs/specs/reader/assisted-reading.md`, `src/back/assist_hub.at`, `src/back/reader_assist/engine.rs`); zero `Cargo.lock` / `Cargo.toml` / unrelated changes.
3. **Code diff (`5a455d7..a52048f`)**:
   - `src/back/reader_assist/engine.rs`: `#[cfg(windows)]` preserves WinRT `render_device()`, `audio_check_json()`, `tts_voices_json()`, and `tts_synth()` unchanged. `#[cfg(not(windows))]` adds zero new deps, uses `Command::arg` (no shell injection), cleans up `tmp_wav` on every error path (`cmd.output()` err, non-zero exit, `fs::read()` ok/err), escapes all JSON fields via `jstr(...)`, reuses `analyze_wav` + silence guard + `wav_to_file_atomic`, and returns honest `tts_engine_unavailable` when none of `espeak-ng`/`espeak`/`flite` is found. Note: `rate` is clamped to `0.5..=2.0` (`wpm` clamped `80..=450`), `out_path` handling matches Windows.
   - `src/back/assist_hub.at`: `tts_capabilities()` derives `capabilities.local_winrt.available` from `vo.ok == true` inside `try/catch`; `tts_synth_entry()` returns `ac_err("tts_engine_unavailable", ...)` when `ac.tts_engine_available == false`, leaving Windows (where field is omitted) unchanged.
   - `docs/specs/reader/assisted-reading.md`: §7 and §10 accurately reflect the conditional compilation, Linux CLI fallback, and `sidecar.rs` limitation.
4. **A2R probe cross-check**:
   - `D:/autostack/plan-artifacts/reader-025/a2r-probe/src-copy/generated/src/main.rs`:
     - `compile_error!`: **22** total (**10** `.wait`, **8** `<col src>`, **2** `<col url>`, **1** `<input disabled>`, **1** `<col scroll-anchor>`) — **MATCH**
     - `\bHttp\.`: **189**, `\bjson\.`: **227** (raw substring `json.`: 249), `FpNoteEditor*` substring: **33** (`\bFpNoteEditor\b`: 13) — **MATCH**
     - `use crate::library::`: 8, `pdf_surface_url`: 3 — **MATCH**
     - `__ROUTES` (L382): **6** routes (`/`, `/book/:id`, `/book/:id/chapter/:ch`, `/settings`, `/classics`, `/cite/:ref`) — **MATCH**
     - `main.rs` size: **2,021,737 B** on disk / 1,995,037 chars / 28,759 lines (`split('\n')`) — **MINOR unit typo noted above**
   - `src/front/book_store.at`: **5** × `list_books().wait` — **MATCH**
   - `D:/autostack/plan-artifacts/reader-025/a2r-probe/auto-gen-rust.log`: **2** `bps` skips (`fp_editor` line 31:183, `themes` line 11:1), 7 generated files (`Cargo.toml` + `main.rs` + 5 sidecar `.rs`) — **MATCH**
   - `D:/autostack/plan-artifacts/reader-025/a2r-probe/cargo-check.log`: `error inheriting 'a2r-std' from workspace root manifest's 'workspace.dependencies.a2r-std'` / `failed to find a workspace root` — **MATCH**

No files were edited.
