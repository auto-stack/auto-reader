"""Run a complete group of prebuilt 012 development checks, with one receipt per case.

The groups cover existing scripts only. They do not imply upstream delivery,
legacy regression coverage, visual approval or the plan's independent review.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
GROUPS = {
    "service": ("D-01", "D-01-bytes", "D-02", "D-02-scan", "D-03", "D-04",
                "D-04-formats", "D-05", "D-05-main"),
    "vue": ("web-routes", "web-controls", "web-scan", "web-lifetime", "web-notes",
            "exchange", "highlights"),
    "vm": ("D-02-text", "D-02-scan", "revisit"),
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def command(args, case):
    out = ["--out-dir", args.out_dir / case]
    notes = ["--chrome", args.chrome, "--notes", args.notes, "--notes-ui", args.notes_ui]
    if args.profile == "vm":
        kind = "scan" if case == "D-02-scan" else "text"
        route = args.inputs[kind]
        native = ["--binary", args.binary, "--binary-sha", args.inputs["binary"]["sha256"],
                  "--tool", args.tool, "--tool-sha", args.inputs["tool"]["sha256"],
                  "--project", ROOT, "--cache", Path(route["path"]).parent,
                  "--routes-sha", route["sha256"]]
        if case == "revisit":
            return ["tests/native/pdf_revisit.py", *native, *notes, *out]
        return ["tests/native/pdf_controls.py", case, *native, *out]
    common = [case, args.binary, args.inputs["binary"]["sha256"], *out]
    if args.profile == "service":
        return ["tests/pdf_workspace.py", *common, *notes]
    ui = ["--ui", Path(args.inputs["ui"]["path"]).with_suffix("")]
    if case in ("exchange", "highlights"):
        return ["tests/product/pdf_interactions.py", *common, *ui, *notes[:4]]
    return ["tests/product/verify_pdf_product.py", *common, *ui, *notes]


def complete(profile, rows):
    expected = GROUPS[profile]
    return bool(expected) and len(set(expected)) == len(expected) and (
        [row["case"] for row in rows] == list(expected)
        and all(row["status"] == "PASS" and row["exit"] == 0
                and 0 < row["seconds"] <= 10 for row in rows))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile", choices=GROUPS, required=True)
    for option in ("inputs", "notes-ui", "out-dir"):
        cli.add_argument("--" + option, type=Path, required=True)
    args = cli.parse_args()
    groups = {"service": (), "vue": ("ui",), "vm": ("tool", "text", "scan")}
    inputs = json.loads(args.inputs.read_bytes())
    selected = ("binary", "chrome", "notes", *groups[args.profile])
    args.inputs = {}
    for key in selected:
        entry = inputs[key]
        path = Path(entry["path"]).resolve(strict=True)
        if digest(path) != entry["sha256"]:
            raise SystemExit("PREP_STALE: " + key)
        args.inputs[key] = dict(path=str(path), sha256=entry["sha256"])
        setattr(args, key, path)
    args.notes_ui = args.notes_ui.resolve(strict=True)
    args.out_dir = args.out_dir.resolve()
    args.out_dir.mkdir(parents=True, exist_ok=False)
    result = dict(profile=args.profile, inputs=args.inputs, adapter=digest(Path(__file__)),
                  assets=digest(ROOT / "src/assets/engine-assets/manifest.json"),
                  expected=GROUPS[args.profile], cases=[], status="INCOMPLETE")
    report = args.out_dir / "report.json"

    def save():
        report.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf8")

    save()
    for case in GROUPS[args.profile]:
        cmd = [str(item) for item in command(args, case)]
        log = args.out_dir / (case + ".log")
        script = digest(ROOT / cmd[0])
        start = perf_counter()
        with log.open("xb") as stream:
            proc = subprocess.run([sys.executable, "-X", "utf8", "-B", "-u", *cmd],
                                  cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        seconds = perf_counter() - start
        ok = (proc.returncode == 0 and seconds <= 10
              and log.read_bytes().splitlines()[-1:] == [b"PASS"]
              and b"Traceback (most recent call last)" not in log.read_bytes())
        row = dict(case=case, status="PASS" if ok else "FAIL", seconds=seconds,
                   exit=proc.returncode, command=cmd, script=script, log=digest(log))
        result["cases"].append(row)
        save()
        print(case, row["status"], f"{seconds:.6f}s", flush=True)
        if seconds > 10:
            break  # preserve the failed/partial report, never skip forward to green
    success = complete(args.profile, result["cases"])
    result["status"] = "PASS" if success else "FAIL"
    save()
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
