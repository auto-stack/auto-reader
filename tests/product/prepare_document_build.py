#!/usr/bin/env python3
"""Explicit pre-test build and fixture stage for READER-016 (never called in test bodies).

Produces <out_root>/<name>-delivery.json compatible with reading015_harness.Inputs:
dev Rust backend binary, dev Vite bundle (+ .gz and hash manifest), pinned tool,
Notes binary, Chromium, OS grant script, Notes UI assets, engine asset manifest,
deterministic fixtures (READER-016 corpus + READER-015 legacy corpus), seed library
and AV precompiled routes for `/`, EPUB/CBR/MOBI/Pairing reading_page routes.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepare_reading_build as r15

DEFAULT_TOOL = r15.DEFAULT_TOOL
DEFAULT_LANG = r15.DEFAULT_LANG
DEFAULT_WEB = r15.DEFAULT_WEB
DEFAULT_LOCK = r15.DEFAULT_LOCK
DEFAULT_TARGET = r15.DEFAULT_TARGET
DEFAULT_NOTES = r15.DEFAULT_NOTES
DEFAULT_CHROME = r15.DEFAULT_CHROME
DEFAULT_GRANT = r15.DEFAULT_GRANT
PERF_PROVIDER = r15.PERF_PROVIDER


def sha_file(p):
    return r15.sha_file(p)


def ident(p):
    return r15.ident(p)


def run_timed(cmd, cwd, env, log_path, label):
    return r15.run_timed(cmd, cwd, env, log_path, label)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worktree", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--out-root", type=Path, required=True)
    ap.add_argument("--name", default="d01")
    ap.add_argument("--ws-dir", type=Path)
    ap.add_argument("--target-dir", type=Path, default=DEFAULT_TARGET)
    ap.add_argument("--cargo-lock", type=Path, default=DEFAULT_LOCK)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--sync", action="store_true", help="copy source into existing snapshot without wiping caches (clean snapshots recommended)")
    ap.add_argument("--skip-cargo", action="store_true")
    ap.add_argument("--skip-gen", action="store_true")
    ap.add_argument("--skip-vite", action="store_true")
    ap.add_argument("--skip-seed", action="store_true")
    args = ap.parse_args()

    worktree = args.worktree.resolve()
    out_root = args.out_root.resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    ws = (args.ws_dir or (out_root / "ws")).resolve()
    r15.ensure_ws(ws)
    snap = ws / args.name
    tool = Path(DEFAULT_TOOL).resolve()
    assert sha_file(tool) == r15.DEFAULT_TOOL_SHA, "tool sha mismatch"

    timings = {}
    if args.sync and snap.exists():
        for item in ("pac.at", "src", "tests"):
            src = worktree / item
            dst = snap / item
            if dst.is_dir():
                for dp, dn, fn in os.walk(dst):
                    for f in fn:
                        try:
                            os.chmod(os.path.join(dp, f), 0o666)
                        except OSError:
                            pass
            if src.is_dir():
                shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
            else:
                shutil.copyfile(src, dst)
    elif not args.resume:
        if snap.exists():
            shutil.rmtree(snap)
        snap.mkdir()
        for item in ("pac.at", "src", "vendor"):
            src = worktree / item
            if src.is_dir():
                r15.copy_tree(src, snap / item)
            else:
                shutil.copyfile(src, snap / item)
        r15.copy_tree(worktree / "tests", snap / "tests")

    src_fp = r15.tree_fingerprint(snap)
    tmp_dir = out_root / "tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ,
               AUTO_LANG_ROOT=Path(DEFAULT_LANG).resolve().as_posix(),
               AUTO_WEB_ROOT=Path(DEFAULT_WEB).resolve().as_posix(),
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

    # Legacy 015 fixtures cached by generator sha256 (identical to r15).
    gen15_sha = sha_file(worktree / "tests/product/gen_reading_fixtures.py")
    fix15 = out_root / "fixtures15-cache" / gen15_sha
    if not (fix15 / "fixtures.json").is_file():
        fix15.parent.mkdir(parents=True, exist_ok=True)
        tmp15 = out_root / "fixtures15-cache" / (gen15_sha + ".tmp-" + args.name)
        if tmp15.exists():
            shutil.rmtree(tmp15)
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-B", str(worktree / "tests/product/gen_reading_fixtures.py"), "--out-dir", str(tmp15)], check=True)
        timings["fixtures15_gen"] = round(time.perf_counter() - t0, 3)
        if fix15.exists():
            shutil.rmtree(tmp15)
        else:
            tmp15.rename(fix15)
    f15 = json.loads((fix15 / "fixtures.json").read_text("utf-8"))
    for k, entry in f15["files"].items():
        entry["path"] = (fix15 / Path(entry["path"]).name).resolve().as_posix()
        assert Path(entry["path"]).is_file(), "r15 fixture missing: " + entry["path"]
        assert sha_file(entry["path"]) == entry["sha256"], "r15 fixture stale: " + k

    # READER-016 format fixtures
    fix16 = out_root / f"fixtures16-{args.name}"
    if fix16.exists() and (fix16 / "fixtures.json").is_file():
        timings["fixtures16_gen"] = 0.0
    else:
        fix16.mkdir(parents=True, exist_ok=True)
        t0 = time.perf_counter()
        subprocess.run([sys.executable, "-B", str(worktree / "tests/product/gen_document_fixtures.py"), "--out-dir", str(fix16)], check=True)
        timings["fixtures16_gen"] = round(time.perf_counter() - t0, 3)
    f16 = json.loads((fix16 / "fixtures.json").read_text("utf-8"))
    for k, entry in f16["files"].items():
        assert Path(entry["path"]).is_file() and sha_file(entry["path"]) == entry["sha256"], "r16 fixture stale: " + k

    fixtures_all = {}
    fixtures_all.update(f15["files"])
    for k, v in f16["files"].items():
        assert k not in fixtures_all or fixtures_all[k]["sha256"] == v["sha256"]
        fixtures_all[k] = v

    # Write a unified fixtures manifest for reference (per-key entries carry absolute paths).
    unified_fman_path = out_root / f"unified-fixtures-{args.name}.json"
    unified_fman_path.write_text(json.dumps({"files": fixtures_all}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    assets_root = (snap / "src/assets/engine-assets").resolve()
    asset_manifest = json.loads((assets_root / "manifest.json").read_text("utf-8"))
    for rel, digest in asset_manifest["files"].items():
        p = assets_root / rel
        assert p.is_file() and sha_file(p) == digest, "asset mismatch: " + rel

    seed_info = {}
    av = {}
    books = {}
    seed = {}
    if not args.skip_seed:
        sys.path.insert(0, str(snap / "tests/probe/pdf_authority"))
        from service import launch
        seed_root = out_root / f"seed-{args.name}"
        if seed_root.exists():
            shutil.rmtree(seed_root)
        seed_root.mkdir(parents=True)
        lib_dir = seed_root / "library"
        seed_keys15 = ["epub_a", "epub_b", "epub_rtl", "epub_remote_css", "legacy_txt", "legacy_md", "cross"]
        seed_keys16 = ["pair.epub", "font-cover.epub", "book6.mobi", "chinese.azw3", "comic.cbz", "comic.cbr", "book.fb2"]
        with launch(binary, seed_root, "/api/library/books", AUTO_READER_DATA=str(lib_dir), AUTO_READER_ENGINE_ASSETS=str(assets_root)) as (_, call):
            for key in seed_keys15:
                p = Path(f15["files"][key]["path"])
                r = call("/api/library/import", path=p.as_posix(), author="Reader015", force=False)
                assert r["code"] == "ok", (key, r)
                bk = call("/api/library/books/" + r["book_id"])
                entry = {"book_id": bk["book_id"], "source_hash": bk["source_hash"], "format": bk["format"],
                         "title": bk["title"], "chapter_count": bk["chapter_count"]}
                books[key] = entry
                seed[key] = entry
            for key in seed_keys16:
                p = Path(f16["files"][key]["path"])
                r = call("/api/library/import", path=p.as_posix(), author="Reader016", force=False)
                if r["code"] != "ok":
                    raise RuntimeError(f"seed import failed {key}: {r}")
                bk = call("/api/library/books/" + r["book_id"])
                entry = {"book_id": bk["book_id"], "source_hash": bk["source_hash"], "format": bk["format"],
                         "title": bk["title"], "chapter_count": bk["chapter_count"]}
                books[key] = entry
                seed[key] = entry

        routes = ["/"]
        for key in ("epub_a",):
            if key in books and books[key]:
                routes.append("/book/" + books[key]["book_id"] + "/chapter/1")
        for key in ("epub_a", "cross"):
            if key in books and books[key] and books[key]["format"] == "pdf":
                routes.append("/book/" + books[key]["book_id"] + "/chapter/0")
        av_env = dict(env,
                      ACE_NODE_DESKTOP_ROOT=PERF_PROVIDER.as_posix(),
                      ACE_NODE_DESKTOP_PREPARED_RUSTC=(PERF_PROVIDER / "out/f0-build-stamp.txt").read_text().splitlines()[-1],
                      AUTO_AV_CACHE_DIR=str(out_root / f"{args.name}-av-all"),
                      AUTO_AV_LAZY="0", AUTO_UI_ENGINE="ace", AUTO_UI_BACK_TOPOLOGY="service", AUTO_AV_CACHE_DIAG="1",
                      AUTO_READER_DATA=str(lib_dir))
        av_env.pop("AUTO_UI_AV_ROUTES_SHA256", None)
        av_cache = out_root / f"{args.name}-av-all"
        if av_cache.exists():
            shutil.rmtree(av_cache)
        run_timed([str(tool), "--prepare-av-routes", "src/front/app.at", *routes], snap, av_env,
                  out_root / f"{args.name}-av-all.log", "av-all-routes")
        routes_file = av_cache / "av-routes-v1.json"
        assert routes_file.is_file(), "AV route manifest missing"
        av = {"cache": av_cache.as_posix(), "routes": ident(routes_file), "prepared": True}
        seed_info = {"seed_root": seed_root.as_posix(), "seed_library": lib_dir.as_posix()}
    else:
        seed_info = {"seed_root": "", "seed_library": ""}

    delivery = {
        "binary": ident(binary),
        "ui": ident(Path(str(ui_dir) + ".json")),
        "ui_dir": ui_dir.as_posix(),
        "notes": ident(Path(DEFAULT_NOTES)),
        "tool": ident(tool),
        "chrome": ident(Path(DEFAULT_CHROME)),
        "grant": ident(Path(DEFAULT_GRANT)),
        "notes_ui": str(r15.NOTES_UI_SRC),
        "notes_ui_hashes": r15.NOTES_UI_HASHES,
        "snapshot": snap.as_posix(),
        "engine_assets": assets_root.as_posix(),
        "engine_manifest": ident(assets_root / "manifest.json"),
        "source_fingerprint": src_fp,
        "profile": "dev",
        "fixtures_dir": fix16.as_posix(),
        "fixtures_manifest": ident(unified_fman_path),
        "fixtures": fixtures_all,
        "audio_oracles": f16["audio"],
        "comic_expected_order": f16["comic_expected_order"],
        "bad_page_name": f16["bad_page_name"],
        "autodown_pack": f16.get("autodown_pack", ""),
        "seed": seed_info["seed_root"],
        "seed_library": seed_info["seed_library"],
        "books": books,
        "seed_books": seed,
        "av": av,
        "notes_source_revision": "380ee25 (70cc02828 descendant)",
        "lang_root": Path(DEFAULT_LANG).resolve().as_posix(),
        "web_root": Path(DEFAULT_WEB).resolve().as_posix(),
        "cargo_lock": ident(backs[0].parent.parent / "Cargo.lock"),
        "timings_seconds": timings,
        "provider_root": PERF_PROVIDER.as_posix(),
        "provider_rustc": (PERF_PROVIDER / "out/f0-build-stamp.txt").read_text().splitlines()[-1],
    }
    out_file = out_root / f"{args.name}-delivery.json"
    out_file.write_text(json.dumps(delivery, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("DELIVERY", out_file.as_posix(), flush=True)


if __name__ == "__main__":
    main()
