#!/usr/bin/env python3
"""Explicit pre-test build & fixture stage for READER-017 (never called by test bodies).

Produces <out_root>/<name>-delivery.json compatible with reading015_harness.Inputs:
dev Rust backend binary (offline Cargo.lock bound), dev Vite bundle, pinned tool,
Notes service binary, Chromium, OS grant script, engine asset manifest, READER-015
legacy + READER-016 format + READER-017 self-made CC0 fixtures, seed library
(assist EPUB/TXT/PDF/scan PDF, pair EPUB pre-paired with real MP3 tracks, 015 seeds)
and AV precompiled routes (/, /settings and book reading routes).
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import prepare_reading_build as r15

DEFAULT_TOOL = r15.DEFAULT_TOOL
DEFAULT_LANG = r15.DEFAULT_LANG
DEFAULT_WEB = r15.DEFAULT_WEB
DEFAULT_LOCK = r15.DEFAULT_LOCK
DEFAULT_TARGET = r15.DEFAULT_TARGET
PERF_PROVIDER = r15.PERF_PROVIDER


def sha_file(p):
    return r15.sha_file(p)


def ident(p):
    return r15.ident(p)


def run_timed(cmd, cwd, env, log_path, label):
    return r15.run_timed(cmd, cwd, env, log_path, label)


def sync_manifest_hashes(assets_root: Path):
    mp = assets_root / "manifest.json"
    m = json.loads(mp.read_text("utf-8"))
    names = set(m["files"].keys()) | {"engine-adapter.js", "pdf-host.js", "pdf-host.html", "assist-engine-017.js", "format-adapter-016.js"}
    for fn in sorted(names):
        p = assets_root / fn
        if p.is_file():
            m["files"][fn] = sha_file(p)
    mp.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worktree", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--out-root", type=Path, required=True)
    ap.add_argument("--name", default="a01")
    ap.add_argument("--ws-dir", type=Path)
    ap.add_argument("--target-dir", type=Path, default=DEFAULT_TARGET)
    ap.add_argument("--cargo-lock", type=Path, default=DEFAULT_LOCK)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--sync", action="store_true", help="copy source into existing snapshot without wiping caches")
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

    # Keep worktree asset manifest self-consistent before snapshot copy.
    sync_manifest_hashes(worktree / "src/assets/engine-assets")

    timings = {}
    t_copy0 = time.perf_counter()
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
    timings["copy_s"] = round(time.perf_counter() - t_copy0, 3)
    sync_manifest_hashes(snap / "src/assets/engine-assets")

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
        # Resolve newly added sidecar crates into Cargo.lock offline in explicit build stage.
        t_m0 = time.perf_counter()
        subprocess.run(["cargo", "metadata", "--offline", "--format-version", "1", "--manifest-path", backs[0].as_posix()],
                       cwd=str(backs[0].parent.parent), env=env, check=True, stdout=subprocess.DEVNULL)
        timings["cargo_metadata_offline"] = round(time.perf_counter() - t_m0, 3)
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

    # 015 fixtures
    gen15_sha = sha_file(worktree / "tests/product/gen_reading_fixtures.py")
    fix15 = out_root / "fixtures15-cache" / gen15_sha
    if not (fix15 / "fixtures.json").is_file():
        fix15.parent.mkdir(parents=True, exist_ok=True)
        tmp15 = out_root / "fixtures15-cache" / (gen15_sha + ".tmp-" + args.name)
        if tmp15.exists():
            shutil.rmtree(tmp15)
        subprocess.run([sys.executable, "-B", str(worktree / "tests/product/gen_reading_fixtures.py"), "--out-dir", str(tmp15)], check=True)
        if fix15.exists():
            shutil.rmtree(tmp15)
        else:
            tmp15.rename(fix15)
    f15 = json.loads((fix15 / "fixtures.json").read_text("utf-8"))
    for k, entry in f15["files"].items():
        entry["path"] = (fix15 / Path(entry["path"]).name).resolve().as_posix()
        assert Path(entry["path"]).is_file() and sha_file(entry["path"]) == entry["sha256"], "r15 fixture stale: " + k

    # 016 fixtures (deterministic via PyAV/ffmpeg in prebuild stage)
    fix16 = out_root / f"fixtures16-{args.name}"
    if not (fix16 / "fixtures.json").is_file():
        fix16.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-B", str(worktree / "tests/product/gen_document_fixtures.py"), "--out-dir", str(fix16)], check=True)
    f16 = json.loads((fix16 / "fixtures.json").read_text("utf-8"))
    for k, v in f16["files"].items():
        assert Path(v["path"]).is_file() and sha_file(v["path"]) == v["sha256"], "r16 fixture stale: " + k

    # 017 self-made CC0 fixtures
    fix17 = out_root / f"fixtures17-{args.name}"
    if fix17.exists():
        shutil.rmtree(fix17)
    fix17.mkdir(parents=True, exist_ok=True)
    t17 = time.perf_counter()
    subprocess.run([sys.executable, "-B", str(worktree / "tests/product/gen_assisted_fixtures.py"), "--out-dir", str(fix17)], check=True)
    timings["fixtures17_gen"] = round(time.perf_counter() - t17, 3)
    f17 = json.loads((fix17 / "assisted-fixtures.json").read_text("utf-8"))
    for k, v in f17["files"].items():
        assert Path(v["path"]).is_file() and sha_file(v["path"]) == v["sha256"]

    fixtures_all = {}
    fixtures_all.update(f15["files"])
    fixtures_all.update(f16["files"])
    for k, v in f17["files"].items():
        fixtures_all[k] = v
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
        seed_keys15 = ["epub_a", "legacy_txt", "legacy_md"]
        seed_keys16 = ["pair.epub"]
        seed_keys17 = ["assist.epub", "assist-txt.txt", "assist-text.pdf", "scan-only-017.pdf"]
        with launch(binary, seed_root, "/api/library/books", AUTO_READER_DATA=str(lib_dir), AUTO_READER_ENGINE_ASSETS=str(assets_root)) as (_, call):
            for key in seed_keys15:
                p = Path(f15["files"][key]["path"])
                r = call("/api/library/import", path=p.as_posix(), author="Reader017", force=False)
                assert r["code"] in ("ok", "duplicate"), (key, r)
                bid = r.get("book_id") or r.get("existing_id")
                bk = call("/api/library/books/" + bid)
                entry = {"book_id": bk["book_id"], "source_hash": bk["source_hash"], "format": bk["format"],
                         "title": bk["title"], "chapter_count": bk["chapter_count"]}
                books[key] = entry
                seed[key] = entry
            for key in seed_keys16:
                p = Path(f16["files"][key]["path"])
                r = call("/api/library/import", path=p.as_posix(), author="Reader017", force=False)
                assert r["code"] in ("ok", "duplicate"), (key, r)
                bid = r.get("book_id") or r.get("existing_id")
                bk = call("/api/library/books/" + bid)
                entry = {"book_id": bk["book_id"], "source_hash": bk["source_hash"], "format": bk["format"],
                         "title": bk["title"], "chapter_count": bk["chapter_count"]}
                books[key] = entry
                seed[key] = entry
            for key in seed_keys17:
                p = Path(f17["files"][key]["path"])
                r = call("/api/library/import", path=p.as_posix(), author="Reader017", force=False)
                assert r["code"] in ("ok", "duplicate"), (key, r)
                bid = r.get("book_id") or r.get("existing_id")
                bk = call("/api/library/books/" + bid)
                entry = {"book_id": bk["book_id"], "source_hash": bk["source_hash"], "format": bk["format"],
                         "title": bk["title"], "chapter_count": bk["chapter_count"]}
                books[key] = entry
                seed[key] = entry

            # Pre-pair pair.epub with real MP3 tracks for 017 016-handoff checks.
            pbid = books["pair.epub"]["book_id"]
            tpaths = [f16["files"][f"track-{i}.mp3"]["path"] for i in (1, 2, 3)]
            prep = call("/api/reader/audiobook/prepare", book_id=pbid, tracks_json=json.dumps(tpaths),
                        anchor_chapter=1, anchor_track_index=0, anchor_audio_chapter=0)
            assert prep.get("ok"), prep
            conf = call("/api/reader/audiobook/confirm", book_id=pbid, draft_id=prep["draft_id"])
            assert conf.get("ok") or conf.get("found"), conf

        routes = ["/"]
        for key in ("epub_a",):
            routes.append("/book/" + books[key]["book_id"] + "/chapter/1")
        for key in ("assist.epub", "pair.epub", "assist-txt.txt"):
            if key in books and books[key]:
                routes.append("/book/" + books[key]["book_id"] + "/chapter/1")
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
        prev_file = out_root / f"{args.name}-delivery.json"
        if prev_file.is_file():
            prev = json.loads(prev_file.read_text("utf-8"))
            seed_info = {"seed_root": prev["seed"], "seed_library": prev["seed_library"]}
            av = prev["av"]
            books = prev["books"]
            seed = prev["seed_books"]

    delivery = {
        "binary": ident(binary),
        "ui": ident(Path(str(ui_dir) + ".json")),
        "ui_dir": ui_dir.as_posix(),
        "notes": ident(Path(r15.DEFAULT_NOTES)),
        "tool": ident(tool),
        "chrome": ident(Path(r15.DEFAULT_CHROME)),
        "grant": ident(Path(r15.DEFAULT_GRANT)),
        "notes_ui": str(r15.NOTES_UI_SRC),
        "notes_ui_hashes": r15.NOTES_UI_HASHES,
        "snapshot": snap.as_posix(),
        "engine_assets": assets_root.as_posix(),
        "engine_manifest": ident(assets_root / "manifest.json"),
        "source_fingerprint": src_fp,
        "profile": "dev",
        "fixtures_dir": fix17.as_posix(),
        "fixtures_manifest": ident(unified_fman_path),
        "fixtures": fixtures_all,
        "assist_dict_groups": f17["dict_groups"],
        "assist_constants": f17["constants"],
        "audio_oracles": f16.get("audio", {}),
        "comic_expected_order": f16.get("comic_expected_order", []),
        "bad_page_name": f16.get("bad_page_name", ""),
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
        "assist_engine_sha": sha_file(snap / "src/assets/engine-assets/assist-engine-017.js"),
        "timings_seconds": timings,
        "provider_root": PERF_PROVIDER.as_posix(),
        "provider_rustc": (PERF_PROVIDER / "out/f0-build-stamp.txt").read_text().splitlines()[-1],
    }
    out_file = out_root / f"{args.name}-delivery.json"
    out_file.write_text(json.dumps(delivery, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("DELIVERY", out_file.as_posix(), flush=True)


if __name__ == "__main__":
    main()
