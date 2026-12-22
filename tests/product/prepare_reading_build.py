#!/usr/bin/env python3
"""Explicit pre-test build and fixture stage for READER-015.

Never invoked from inside a test case. Produces <out_root>/<name>-delivery.json
binding: dev Rust backend binary, dev Vite bundle (+ .gz and hash manifest),
pinned tool, Notes binary, Chromium, OS grant script, Notes UI assets, engine
asset manifest, deterministic fixture set, seed library and multi-book AV
routes (plus optional legacy PDF text/scan routes for run_pdf_group.py).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

DEFAULT_TOOL = Path(r"C:/Users/zhaop/.codex/worktrees/reader-216/plan-216-artifacts/landing/tool-94fe5f566.exe")
DEFAULT_TOOL_SHA = "1559f541fe05c16d6d8813e55b73cdcb28a0e1b7651adc4f061fc236ebec201a"
DEFAULT_LANG = Path(r"C:/Users/zhaop/.codex/ui216-land/auto-lang")
DEFAULT_WEB = Path(r"C:/Users/zhaop/.codex/ui216-land/auto-web")
DEFAULT_LOCK = Path(r"D:/autostack/plan-artifacts/plan-012/reader-check-fp021/joint14/rust-workspace/Cargo.lock")
DEFAULT_TARGET = Path(r"C:/Users/zhaop/.codex/reader-artifacts/plan-012/target")
REF_FP021 = Path(r"D:/autostack/plan-artifacts/plan-012/reader-check-fp021")
BASE_MODULES = Path(r"D:/autostack/plan-artifacts/plan-012/reader-check/node_modules")
J14_MODULES = REF_FP021 / "joint14/node_modules"
DEFAULT_NOTES = Path(r"C:/Users/zhaop/.codex/reader-artifacts/plan-012/notes-owner/package/notes-service.exe")
DEFAULT_CHROME = Path(r"C:/Users/zhaop/AppData/Local/ms-playwright/chromium-1248/chrome-win64/chrome.exe")
DEFAULT_GRANT = Path(r"D:/autostack/auto-os/scripts/reader_notes_dev.py")
PERF_PROVIDER = Path(r"D:/autostack/plan-artifacts/plan-216/perf-provider")
NOTES_UI_SRC = Path(r"D:/autostack/plan-artifacts/plan-012/pdf-host-dec20/notes-ui")
NOTES_UI_HASHES = {
    "index.html": "df8576d3f0e60af3cbc922f348268aefc4864ecd5aeeac38d0a279b81597055f",
    "assets/index.js": "6fa090d4d9f67664d9df0fcc78b259c7a24da2d5b5db61392a67621e613cb9d9",
    "assets/index.css": "6c6311eb4ccd0f9fe5abf7b850d33e662ae8bf65d78455d33a120405a4854225",
}


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def ident(p):
    p = Path(p).resolve()
    return {"path": p.as_posix(), "sha256": sha_file(p)}


def ignore_copy(root, names):
    skipped = {"__pycache__", ".pytest_cache", "playwright-report", "test-results"}
    out = []
    for n in names:
        p = Path(root) / n
        if n in skipped or p.is_symlink() or p.is_junction():
            out.append(n)
    return out


def copy_tree(src, dst):
    shutil.copytree(src, dst, symlinks=False, ignore=ignore_copy)


def tree_fingerprint(snap):
    h = hashlib.sha256()
    root = Path(snap)
    for p in sorted(root.rglob("*")):
        if p.is_dir():
            continue
        rel = p.relative_to(root)
        if any(part in ("node_modules", "__pycache__", "gen", "rust-workspace", "dist") for part in rel.parts):
            continue
        h.update(rel.as_posix().encode() + b"\0" + bytes.fromhex(sha_file(p)))
    return h.hexdigest()


def run_timed(cmd, cwd, env, log_path, label):
    t0 = time.perf_counter()
    with open(log_path, "wb") as log:
        rc = subprocess.run(cmd, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    dt = time.perf_counter() - t0
    print(f"{label}: rc={rc} seconds={dt:.3f}", flush=True)
    if rc != 0:
        print(Path(log_path).read_text("utf8", errors="replace")[-5000:], flush=True)
        raise SystemExit(f"{label} failed rc={rc}; log={log_path}")
    return round(dt, 6)


def merge_modules(src_dirs, dst):
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    for s in src_dirs:
        for child in sorted(Path(s).iterdir()):
            if child.name in (".bin", ".pnpm", ".modules.yaml", ".pnpm-workspace-state-v1.json", "lock.yaml") or child.name.startswith("."):
                continue
            if child.name.startswith("@") and child.is_dir():
                sd = dst / child.name
                sd.mkdir(exist_ok=True)
                for pkg in sorted(child.iterdir()):
                    pd = sd / pkg.name
                    if not pd.exists():
                        shutil.copytree(pkg, pd, symlinks=False)
            else:
                pd = dst / child.name
                if not pd.exists():
                    shutil.copytree(child, pd, symlinks=False)


def ensure_ws(ws):
    ws.mkdir(parents=True, exist_ok=True)
    for name in ("auto-down", "auto-notes"):
        dst = ws / name
        if not dst.exists():
            copy_tree(REF_FP021 / name, dst)
    nm = ws / "node_modules"
    need = ("vite/package.json", "vue/package.json", "lowlight/package.json",
            "highlight.js/package.json", "hast-util-to-html/package.json")
    if not all((nm / k).is_file() for k in need):
        merge_modules([BASE_MODULES, J14_MODULES], nm)


def build_seed_library(worktree_snap, binary, fixtures_dir, out_root, name, env):
    sys.path.insert(0, str(worktree_snap / "tests/probe/pdf_authority"))
    from service import launch

    assets = worktree_snap / "src/assets/engine-assets"
    seed_root = out_root / f"seed-{name}"
    if seed_root.exists():
        shutil.rmtree(seed_root)
    seed_root.mkdir(parents=True)
    lib_dir = seed_root / "library"
    seed_keys = ["epub_a", "epub_b", "epub_rtl", "epub_remote_css", "legacy_txt", "legacy_md", "cross", "big1200"]
    fman = json.loads((fixtures_dir / "fixtures.json").read_text("utf-8"))
    books = {}
    with launch(binary, seed_root, "/api/library/books", AUTO_READER_DATA=str(lib_dir), AUTO_READER_ENGINE_ASSETS=str(assets)) as (_, call):
        for key in seed_keys:
            p = Path(fman["files"][key]["path"])
            r = call("/api/library/import", path=p.as_posix(), author="Reader015", force=False)
            if key == "big1200" and r["code"] == "page_limit":
                # Pre-T-05 backend still enforces 512 pages; T-05 raises to 2048.
                books[key] = None
                continue
            assert r["code"] == "ok", (key, r)
            bk = call("/api/library/books/" + r["book_id"])
            books[key] = {
                "book_id": bk["book_id"],
                "source_hash": bk["source_hash"],
                "format": bk["format"],
                "title": bk["title"],
                "chapter_count": bk["chapter_count"],
            }
    # Route table for the seed library's concrete URLs (both PDF chapter forms).
    # Minimal concrete AV routes: shelf, primary EPUB reading_page, cross PDF
    # reading_page. Tests for other books open a real server session and load
    # the returned native-host/pdf-host surface URL in the same WebView2 target.
    routes = ["/"]
    for key in ("epub_a", "cross"):
        if not books.get(key):
            continue
        bid = books[key]["book_id"]
        routes.append("/book/" + bid + "/chapter/1")
        if books[key]["format"] == "pdf":
            routes.append("/book/" + bid + "/chapter/0")
    av_env = dict(env,
                  ACE_NODE_DESKTOP_ROOT=PERF_PROVIDER.as_posix(),
                  ACE_NODE_DESKTOP_PREPARED_RUSTC=(PERF_PROVIDER / "out/f0-build-stamp.txt").read_text().splitlines()[-1],
                  AUTO_AV_CACHE_DIR=str(out_root / f"{name}-av-all"),
                  AUTO_AV_LAZY="0", AUTO_UI_ENGINE="ace", AUTO_UI_BACK_TOPOLOGY="service", AUTO_AV_CACHE_DIAG="1",
                  AUTO_READER_DATA=str(lib_dir))
    av_env.pop("AUTO_UI_AV_ROUTES_SHA256", None)
    av_cache = out_root / f"{name}-av-all"
    if av_cache.exists():
        shutil.rmtree(av_cache)
    # Run tool --prepare-av-routes with cwd=snapshot so AV project identity is the snapshot.
    snap_root = worktree_snap
    tool_path = env["READER_015_TOOL_PATH"]
    run_timed([tool_path, "--prepare-av-routes", "src/front/app.at", *routes], snap_root, av_env,
              out_root / f"{name}-av-all.log", "av-all-routes")
    routes_file = av_cache / "av-routes-v1.json"
    assert routes_file.is_file(), "AV route manifest missing"
    return {
        "seed_root": seed_root.as_posix(),
        "seed_library": lib_dir.as_posix(),
        "books": books,
        "av": {"cache": av_cache.as_posix(), "routes": ident(routes_file)},
    }


def build_legacy_pdf_av(snap_root, binary, tool_path, out_root, name, base_env):
    out = {}
    for fixture in ("text", "scan"):
        cache = out_root / f"{name}-av-{fixture}"
        if cache.exists():
            shutil.rmtree(cache)
        run_timed([sys.executable, "-B", "-u", str(snap_root / "tests/native/prepare_pdf_desktop.py"),
                   "--fixture", fixture, "--project", snap_root.as_posix(), "--tool", tool_path,
                   "--binary", binary.as_posix(), "--cache", cache.as_posix()],
                  snap_root, base_env, out_root / f"{name}-av-{fixture}.log", f"av-{fixture}")
        out[fixture] = ident(cache / "av-routes-v1.json")
        out[fixture + "_cache"] = cache.as_posix()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worktree", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--out-root", type=Path, required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--ws-dir", type=Path)
    ap.add_argument("--tool", type=Path, default=DEFAULT_TOOL)
    ap.add_argument("--notes", type=Path, default=DEFAULT_NOTES)
    ap.add_argument("--chrome", type=Path, default=DEFAULT_CHROME)
    ap.add_argument("--grant", type=Path, default=DEFAULT_GRANT)
    ap.add_argument("--target-dir", type=Path, default=DEFAULT_TARGET)
    ap.add_argument("--cargo-lock", type=Path, default=DEFAULT_LOCK)
    ap.add_argument("--lang-root", type=Path, default=DEFAULT_LANG)
    ap.add_argument("--web-root", type=Path, default=DEFAULT_WEB)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--skip-cargo", action="store_true")
    ap.add_argument("--skip-gen", action="store_true")
    ap.add_argument("--skip-vite", action="store_true")
    ap.add_argument("--pdf-compat-av", action="store_true")
    args = ap.parse_args()

    worktree = args.worktree.resolve()
    out_root = args.out_root.resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    ws = (args.ws_dir or (out_root / "ws")).resolve()
    ensure_ws(ws)
    snap = ws / args.name
    tool = args.tool.resolve()
    if args.tool == DEFAULT_TOOL:
        assert sha_file(tool) == DEFAULT_TOOL_SHA, "tool sha mismatch"

    timings = {}
    if not args.resume:
        if snap.exists():
            raise SystemExit(f"SNAPSHOT_EXISTS: {snap}")
        snap.mkdir()
        for item in ("pac.at", "src", "vendor"):
            src = worktree / item
            if src.is_dir():
                copy_tree(src, snap / item)
            else:
                shutil.copyfile(src, snap / item)
        copy_tree(worktree / "tests", snap / "tests")
        # Snapshot scripts must not read/write worktree asset directory at test
        # runtime: engine-adapter.js imports './foliate-*.js' relative to the
        # URL served by the backend (engine_assets_root), which we bind below.
    src_fp = tree_fingerprint(snap)
    tmp_dir = out_root / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ,
               AUTO_LANG_ROOT=args.lang_root.resolve().as_posix(),
               AUTO_WEB_ROOT=args.web_root.resolve().as_posix(),
               AUTO_UI_ACE_VUE="1",
               NODE_ENV="development",
               RUSTC_WRAPPER="",
               PYTHONUTF8="1",
               TMP=str(tmp_dir), TEMP=str(tmp_dir),
               AUTO_HTTP_STEP_BUDGET="1000000000",
               AUTO_HTTP_REQUEST_TIMEOUT_MS="300000",
               READER_015_TOOL_PATH=tool.as_posix())
    for k in ("NOTES_FP_CRED", "015_NOTES_DAEMON", "NOTES_DAEMON"):
        env.pop(k, None)

    if args.skip_gen:
        timings["gen_vue"] = 0.0
    else:
        timings["gen_vue"] = run_timed([str(tool), "gen-vue", snap.as_posix()], snap, env, out_root / f"{args.name}-gen.log", "gen-vue")
    backs = sorted((snap / "rust-workspace").glob("*-back/Cargo.toml"))
    assert len(backs) == 1, backs
    target_dir = args.target_dir.resolve()
    if args.skip_cargo:
        timings["cargo_dev"] = 0.0
    else:
        shutil.copyfile(args.cargo_lock.resolve(), backs[0].parent.parent / "Cargo.lock")
        timings["cargo_dev"] = run_timed(["cargo", "build", "--manifest-path", backs[0].as_posix(), "--offline", "-j", str(args.jobs),
                                         "--target-dir", str(target_dir)],
                                        snap, env, out_root / f"{args.name}-cargo.log", "cargo-dev")
    binary = target_dir / "debug" / (backs[0].parent.name + ".exe")
    assert binary.is_file(), binary

    ui_dir = out_root / f"ui-{args.name}"
    if args.skip_vite and Path(str(ui_dir) + ".json").is_file():
        timings["vite_dev"] = 0.0
    else:
        if ui_dir.exists():
            shutil.rmtree(ui_dir)
        if Path(str(ui_dir) + "-cache").exists():
            shutil.rmtree(Path(str(ui_dir) + "-cache"))
        timings["vite_dev"] = run_timed(["node", (snap / "tests/product/prepare_reader_ui.mjs").as_posix(),
                                        (snap / "gen/front/vue").as_posix(), ui_dir.as_posix(), (ws / "node_modules").as_posix()],
                                       snap, env, out_root / f"{args.name}-vite.log", "vite-dev")

    # Fixtures: cache by generator sha256 so unchanged generator reuses verified bytes.
    gen_sha = sha_file(worktree / "tests/product/gen_reading_fixtures.py")
    fix_cache = out_root / "fixtures-cache" / gen_sha
    if not (fix_cache / "fixtures.json").is_file():
        fix_cache.parent.mkdir(parents=True, exist_ok=True)
        tmp_fix = out_root / "fixtures-cache" / (gen_sha + ".tmp-" + args.name)
        if tmp_fix.exists():
            shutil.rmtree(tmp_fix)
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-B", str(worktree / "tests/product/gen_reading_fixtures.py"), "--out-dir", str(tmp_fix)], check=True)
        timings["fixtures_gen"] = round(time.perf_counter() - t0, 3)
        if fix_cache.exists():
            shutil.rmtree(tmp_fix)
        else:
            tmp_fix.rename(fix_cache)
    fman = json.loads((fix_cache / "fixtures.json").read_text("utf-8"))
    for k, entry in fman["files"].items():
        # All generated fixture files are flat inside fix_cache.
        entry["path"] = (fix_cache / Path(entry["path"]).name).resolve().as_posix()
        assert Path(entry["path"]).is_file(), "fixture file missing: " + entry["path"]
        assert sha_file(entry["path"]) == entry["sha256"], "fixture stale: " + k
    (fix_cache / "fixtures.json").write_text(json.dumps(fman, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    # Engine assets manifest binding (snapshot copy is the authority).
    assets_root = (snap / "src/assets/engine-assets").resolve()
    asset_manifest = json.loads((assets_root / "manifest.json").read_text("utf-8"))
    for rel, digest in asset_manifest["files"].items():
        p = assets_root / rel
        assert p.is_file() and sha_file(p) == digest, "asset mismatch: " + rel

    # Notes UI fixed three files copied into this build's out_root.
    nui_dst = out_root / f"notes-ui-{args.name}"
    if nui_dst.exists():
        shutil.rmtree(nui_dst)
    for rel, digest in NOTES_UI_HASHES.items():
        src_f = NOTES_UI_SRC / rel
        assert sha_file(src_f) == digest
        target_f = nui_dst / rel
        target_f.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src_f, target_f)

    t0 = time.perf_counter()
    seed_info = build_seed_library(snap, binary, fix_cache, out_root, args.name, env)
    timings["seed_and_av_all"] = round(time.perf_counter() - t0, 3)

    delivery = {
        "binary": ident(binary),
        "ui": ident(Path(str(ui_dir) + ".json")),
        "ui_dir": ui_dir.as_posix(),
        "notes": ident(args.notes.resolve()),
        "tool": ident(tool),
        "chrome": ident(args.chrome.resolve()),
        "grant": ident(args.grant.resolve()),
        "notes_ui": nui_dst.as_posix(),
        "notes_ui_hashes": NOTES_UI_HASHES,
        "snapshot": snap.as_posix(),
        "engine_assets": assets_root.as_posix(),
        "engine_manifest": ident(assets_root / "manifest.json"),
        "source_fingerprint": src_fp,
        "profile": "dev",
        "fixtures_dir": fix_cache.as_posix(),
        "fixtures_manifest": ident(fix_cache / "fixtures.json"),
        "fixtures": fman["files"],
        "facts": fman["facts"],
        "seed": seed_info["seed_root"],
        "seed_library": seed_info["seed_library"],
        "books": seed_info["books"],
        "av": seed_info["av"],
        "notes_source_revision": "380ee25 (70cc02828 descendant)",
        "lang_root": args.lang_root.resolve().as_posix(),
        "web_root": args.web_root.resolve().as_posix(),
        "cargo_lock": ident(args.cargo_lock.resolve()),
        "timings_seconds": timings,
        "provider_root": PERF_PROVIDER.as_posix(),
        "provider_rustc": (PERF_PROVIDER / "out/f0-build-stamp.txt").read_text().splitlines()[-1],
    }
    if args.pdf_compat_av:
        base_env = dict(env, ACE_NODE_DESKTOP_ROOT=PERF_PROVIDER.as_posix(),
                        ACE_NODE_DESKTOP_PREPARED_RUSTC=delivery["provider_rustc"])
        compat = build_legacy_pdf_av(snap, binary, tool.as_posix(), out_root, args.name, base_env)
        delivery.update({k: v for k, v in compat.items() if not k.endswith("_cache")})
        delivery["legacy_pdf_caches"] = {k[:-6]: v for k, v in compat.items() if k.endswith("_cache")}
    out_file = out_root / f"{args.name}-delivery.json"
    out_file.write_text(json.dumps(delivery, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("DELIVERY", out_file.as_posix(), flush=True)


if __name__ == "__main__":
    main()
