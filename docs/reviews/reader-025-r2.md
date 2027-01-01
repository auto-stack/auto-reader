# READER-025 Focused Re-Review (r2)

- **Worktree**: `D:/autostack/.wt/reader-025/auto-reader`
- **Branch**: `codex/reader-025-cross-platform-probe`
- **Range**: `a52048f..b7ea0501b78d207bbcb923f8f2419c8917a3af8c`
- **Verdict**: **`PASS`**

---

## `r1` Findings Verification

| ID | Status | Evidence |
|---|---|---|
| `MAJOR-1` | **Resolved** | `engine.rs`: `tts_voices_json()` now emits `cols[1]` (`lang`) as `"id"`, retains `cols[3]` as `"name"`, filters with `is_safe_linux_voice_id(lang)`, and uses `parse_espeak_gender(gender_col)` (`rsplit('/').next()`, handling `--/F`, `30/F`, etc.). `tts_synth()` reuses the same `is_safe_linux_voice_id()` helper. |
| `MINOR-1` | **Resolved** | `linux_tmp_wav_seq()` (`AtomicU64`) appended to `auto-reader-tts-{pid}-{now_ms()}-{seq}.wav`. |
| `MINOR-2` | **Resolved** | `linux_tts_cli()` skips empty `PATH` components and checks Unix execute bit (`mode() & 0o111 != 0`) under `#[cfg(unix)]`. |
| `MINOR-3` | **Resolved** | `is_safe_linux_voice_id()` rejects leading `-` (`!voice_sel.starts_with('-')`). |
| `MINOR-4` | **Resolved** | `fs::metadata(&tmp_wav)` checks `meta.len() > 33_554_432` and deletes `tmp_wav` before `fs::read(&tmp_wav)`. |
| `MINOR-5` | **Resolved** | `docs/reports/reader-025-cross-platform-and-a2r-probe.md` corrected to `2,021,737 B / 1,995,037 字符 / 28,759 行` and updated with Spark `r2` rebuild (`28.47s`, `38,654,192 B`, SHA-256 `14075b03d2c6edc0f44b58537455bf8bd45e304b3e7023dc314a3ba36276a9c3`). |
| `MINOR-6` | **Resolved** | `docs/specs/reader/assisted-reading.md` §7 clarifies `engine_version` is `winrt-ss-1` on Windows and `linux-cli-1` on Linux CLI. |

---

## Hygiene & Remaining Notes

- `git status --short --branch`: clean on `codex/reader-025-cross-platform-probe` at `b7ea0501b78d207bbcb923f8f2419c8917a3af8c`.
- `git tag --list`: only `v0.1.0` (`v0.1.1` NOT created).
- `git diff --stat a52048f..b7ea0501`: 4 files only (`docs/reports/reader-025-cross-platform-and-a2r-probe.md`, `docs/reviews/reader-025-r1.md`, `docs/specs/reader/assisted-reading.md`, `src/back/reader_assist/engine.rs`); zero `Cargo.toml` / `Cargo.lock` / dep changes.
- Tiny non-blocking nit: report line 44 still says `SPARK_VERIFY_OK` (not `R2_SPARK_VERIFY_OK`); no action required. (Note: Spark `r2` rebuild/smoke outputs were checked as recorded in the report commit diff; no external Spark log file was provided.)
- No files were edited.
