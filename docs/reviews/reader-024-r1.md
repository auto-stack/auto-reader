**READER-024 Independent Read-Only Review Report**

- **Verdict**: `PASS`
- **Commit Reviewed**: `55a286beaabcfed53e6c37baece663f7e1bc428f` (`codex/reader-024-pacs-release`, base `main@7757336`, clean working tree)
- **Files Changed (8)**: `docs/plans/.next-id`, `docs/plans/024-pacs-v0.1.0-release.md`, `launcher/Cargo.lock`, `launcher/Cargo.toml`, `launcher/src/main.rs`, `pac.at`, `scripts/build-release.ps1`, `scripts/package-portable.mjs`

### Checklist Summary
1. **`pac.at` vs `auto-pacs/catalog/products.at`**: PASS
   - Retains `name: "book-reader"`, sets `version: "0.1.0"`.
   - `atom-metadata.mjs inspect-pac` matches `auto-pacs/catalog/products.at` and `approved-repositories.json`: `id: "auto-reader"`, `delivery: "user-zip"`, `repository_url: "https://github.com/auto-stack/auto-reader"`, matching `title`, `title_zh`, `summary`/`description`, `category`, `icon`, and `keywords`.
   - `release_notes`: 322 bytes UTF-8 (≤ 2000 bytes).
2. **`launcher/Cargo.toml` & `launcher/src/main.rs`**: PASS
   - Zero external dependencies (`Cargo.lock` lists only `auto-reader 0.1.0`).
   - `sanitize_rel_path` strips query string and allows only `Component::Normal` / `Component::CurDir` (rejects `..`, root, and drive prefixes).
   - 64 MiB proxy body cap (`MAX_PROXY_BODY_BYTES = 64 * 1024 * 1024`, responds `413 Payload Too Large`).
   - `ChildGuard` kills/waits backend child and removes temp dir on `Drop` (effective on both `Ok` and `Err` returns in `run_self_check`).
   - `AUTO_READER_ENGINE_ASSETS` wired to `<bundle_dir>/engine-assets` after verifying `manifest.json` exists (matches `src/back/library.at:1792`).
   - `--self-check` probes `/`, `/api/library/books`, `/api/classics/study/plans`, and `/api/reader/asset/manifest.json` through the front proxy.
3. **`scripts/package-portable.mjs`**: PASS (`node --check` OK)
   - `copyTreeNoSymlinks` rejects symlinks via `lstatSync`.
   - Runs `packagePayload` + `verifyPayload` (throws if `!verified.verified`).
   - Emits unique `<zip>.artifact.json` copied from `artifact.json`.
   - Sets `A2X_RT_BUDGET=536870912` when unset.
4. **`scripts/build-release.ps1`**: PASS (`PS_SYNTAX_OK`)
   - No `param()` block; parses `--flag value` (and `-flag value`) from `$args`, matching all flags passed by `release-dual-platform.ps1` (`--tag`, `--commit`, `--output-dir`, `--packager`, `--pacs-root`, `--os`, `--arch`).
   - Rewrites sibling relative paths (`auto-down`, `auto-notes`, `autodown-core`) only in the isolated `$tempWs/pac.at` copy.
   - Uses pinned `tool-94fe5f566.exe`, pinned `auto-lang`/`auto-web`, pinned `Cargo.lock` (all 5 pinned paths verified present), and minified Vite production build (`mode: 'production'`, `minify: 'esbuild'`, `sourcemap: false`, `base: './'`).
   - Cleans up `$tempWs` in `finally`.
5. **Pre-tag artifacts (`D:/autostack/plan-artifacts/reader-024/pretag-check/`)**: PASS
   - All 4 required upload assets + `artifact.json` present:
     - `auto-reader-0.1.0-windows-x86_64-7757336b66b6.zip` (`33,317,644` B, sha256 `f183c2e11085421d41d4007be9659a9f1ef57b38024129ce3246c8f9d5d011c3`)
     - `.zip.sha256` (matches computed SHA-256)
     - `.zip.filemap.json` (`auto-pacs-filemap/1`, 353 entries, 0 bad paths, SHA-256 matches `artifact.json`)
     - `.zip.artifact.json` (byte-identical to `artifact.json`)
   - `dual-platform-lib.mjs verify-staged` succeeded.
   - Top-level payload entries verified: `auto-reader.exe`, `auto-reader-back.exe`, `web/` (`index.html`), `engine-assets/` (279 files incl. `manifest.json`), `pac.at`, `resources/release-manifest.json`.

### Findings
- **BLOCKER**: None.
- **MAJOR**: None.
- **MINOR**:
  1. `launcher/src/main.rs:571,580`: In `main()`, calling `std::process::exit(1)` when `wait_backend_ready` or `TcpListener::bind` fails skips `ChildGuard::drop`, which would orphan `auto-reader-back.exe` on startup timeout/bind error. Returning early from a helper (as `run_self_check` already does) ensures `Drop` runs.
  2. `scripts/build-release.ps1:136,141`: Cargo commands copy the pinned `Cargo.lock` and pass `--offline`, but do not pass `--locked`; adding `--locked` would guarantee the copied lockfile cannot be silently modified if manifests drift.
  3. `launcher/src/main.rs:314`: `val.parse::<usize>().unwrap_or(0)` silently treats malformed/overflowing `Content-Length` as `0`, and `Transfer-Encoding: chunked` headers would be forwarded with an empty body (loopback-only impact).
  4. `scripts/package-portable.mjs:108,125-127`: `pacRaw.replace(/version:\s*"[^"]+"/u, ...)` relies on `pac.at` version staying the first match, and `rmSync(resolvedOut, { recursive: true, force: true })` wipes any pre-existing `--output-dir` (needed because `release-dual-platform.ps1` pre-creates `$platDir`, worth keeping in mind if invoked manually).
  5. `scripts/build-release.ps1:67-70,92-95`: Uses host-specific absolute paths (`$sharedNodeModules`, pinned tool/lock) and a fixed temp workspace name `rel-auto-reader` (safe for single-runner release execution, would collide on concurrent runs).
