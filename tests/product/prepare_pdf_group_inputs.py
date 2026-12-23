"""Explicit pre-test preparation for legacy 012 run_pdf_group.py cases.

Runs prepare_pdf_desktop.py for text/scan AV route caches and writes a combined
inputs.json compatible with tests/product/run_pdf_group.py. Never run inside a
test case body.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def sha_file(p):
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--delivery", type=Path, required=True)
    ap.add_argument("--project", type=Path, required=True, help="Worktree root matching run_pdf_group ROOT")
    ap.add_argument("--out-dir", type=Path, required=True, help="Fresh output directory for prep artifacts")
    args = ap.parse_args()

    d = json.loads(args.delivery.read_text("utf-8"))
    out = args.out_dir.resolve()
    if out.exists() and any(out.iterdir()):
        raise SystemExit("PREP_CONFLICT: out-dir must be fresh or empty: " + str(out))
    out.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ,
               RUSTC_WRAPPER="",
               ACE_NODE_DESKTOP_ROOT=d["provider_root"],
               ACE_NODE_DESKTOP_PREPARED_RUSTC=d["provider_rustc"])
    # Keep language/web roots from delivery environment when known (012 fixed source trees).
    lang_root = os.environ.get("AUTO_LANG_ROOT", r"C:/Users/zhaop/.codex/ui216-land/auto-lang")
    web_root = os.environ.get("AUTO_WEB_ROOT", r"C:/Users/zhaop/.codex/ui216-land/auto-web")
    env["AUTO_LANG_ROOT"] = str(Path(lang_root).resolve())
    env["AUTO_WEB_ROOT"] = str(Path(web_root).resolve())

    routes = {}
    for kind in ("text", "scan"):
        cache = out / f"av-{kind}"
        cmd = [sys.executable, "-B", "-u", str(args.project / "tests/native/prepare_pdf_desktop.py"),
               "--fixture", kind, "--project", str(args.project.resolve()),
               "--tool", d["tool"]["path"], "--binary", d["binary"]["path"],
               "--cache", str(cache)]
        t0 = time.perf_counter()
        log_path = out / f"prepare-{kind}.log"
        with log_path.open("wb") as lf:
            r = subprocess.run(cmd, cwd=str(args.project.resolve()), env=env, stdout=lf, stderr=subprocess.STDOUT, creationflags=0x00000080)
        dt = round(time.perf_counter() - t0, 3)
        print(f"prepare {kind}: rc={r.returncode} seconds={dt}", flush=True)
        if r.returncode != 0:
            raise SystemExit(f"prepare-{kind} failed rc={r.returncode}; log={log_path}")
        rp = cache / "av-routes-v1.json"
        routes[kind] = {"path": rp.resolve().as_posix(), "sha256": sha_file(rp)}

    combined = {k: d[k] for k in ("binary", "chrome", "notes", "grant", "ui", "tool")}
    combined.update(routes)
    out_json = out / "inputs.json"
    out_json.write_text(json.dumps(combined, ensure_ascii=False, indent=2), encoding="utf-8")
    print("inputs written:", out_json.as_posix(), flush=True)


if __name__ == "__main__":
    main()
