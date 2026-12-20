"""Run one named 012 check, or strictly collect a complete group of bound receipts.

The groups cover existing scripts only. They do not imply upstream delivery,
legacy regression coverage, visual approval or the plan's independent review.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
GROUPS = {
    "service": ("D-01", "D-01-bytes", "D-01-leases", "D-02", "D-02-scan", "D-02-cache", "D-03", "D-04",
                "D-04-formats", "D-05", "D-05-main"),
    "vue": ("web-routes", "web-controls", "web-scan", "web-lifetime", "web-notes",
            "exchange", "highlights"),
    "vm": ("D-02-text", "D-02-scan", "desktop-lifetime", "desktop-exchange", "revisit"),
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
        if case.startswith("desktop-"):
            return ["tests/native/pdf_product.py", case, *native, "--notes", args.notes, *out]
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


def passed(log):
    lines = log.read_bytes().splitlines()
    return lines[-1:] == [b"PASS"] and lines.count(b"PASS") == 1 and not any(
        b"Traceback (most recent call last)" in line for line in lines)


def main():
    started = perf_counter()
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile", choices=GROUPS, required=True)
    for option in ("inputs", "notes-ui", "out-dir"):
        cli.add_argument("--" + option, type=Path, required=True)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--case", help="one case from the selected profile")
    mode.add_argument("--collect", action="store_true", help="validate all receipts without running tests")
    args = cli.parse_args()
    if args.case is not None and args.case not in GROUPS[args.profile]:
        cli.error("expected one of " + ", ".join(GROUPS[args.profile]))
    groups = {"service": (), "vue": ("ui",), "vm": ("tool", "text", "scan")}
    inputs = json.loads(args.inputs.read_bytes())
    selected = ("binary", "chrome", "notes", "grant", *groups[args.profile])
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
    args.out_dir.mkdir(parents=True, exist_ok=True)
    profiles = GROUPS[args.profile]
    common = dict(profile=args.profile, inputs=args.inputs, adapter=digest(Path(__file__)),
                  assets=digest(ROOT / "src/assets/engine-assets/manifest.json"),
                  helpers={name: digest(ROOT / "tests" / name) for name in (
                      "pdf_workspace.py", "probe/pdf_authority/service.py",
                      "probe/pdf_authority/surface.py", "product/verify_pdf_product.py",
                      "product/pdf_interactions.py", "native/pdf_controls.py",
                      "native/pdf_revisit.py", "native/pdf_product.py")})
    receipts = args.out_dir / "receipts"
    receipts.mkdir(exist_ok=True)
    if args.case:
        case = args.case
        cmd = [str(item) for item in command(args, case)]
        log = args.out_dir / (case + ".log")
        receipt = receipts / (case + ".json")
        if receipt.exists() or log.exists() or (args.out_dir / case).exists():
            raise SystemExit("Duplicate case. Preserve the prior attempt and use a new output directory.")
        env = dict(os.environ, READER_NOTES_GRANT=str(args.grant),
                   READER_NOTES_GRANT_SHA256=args.inputs["grant"]["sha256"])
        with log.open("xb") as stream:
            proc = subprocess.run([sys.executable, "-X", "utf8", "-B", "-u", *cmd],
                                  cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
        row = dict(case=case, exit=proc.returncode, command=cmd,
                   script=digest(ROOT / cmd[0]), log=digest(log))
        ok = proc.returncode == 0 and passed(log)
        elapsed = perf_counter() - started
        row.update(seconds=elapsed, status="PASS" if ok and elapsed <= 10 else "FAIL")
        with receipt.open("x", encoding="utf8") as stream:
            json.dump(dict(common=common, result=row), stream, indent=2)
        print(case, row["status"], f"{elapsed:.6f}s", flush=True)
        return 0 if row["status"] == "PASS" and perf_counter() - started <= 10 else 1

    rows, problems = [], []
    extras = {p.name for p in receipts.iterdir()} - {case + ".json" for case in profiles}
    if extras:
        problems.append("unexpected receipt: " + ", ".join(sorted(extras)))
    for case in profiles:
        path = receipts / (case + ".json")
        log = args.out_dir / (case + ".log")
        if not path.is_file() or not log.is_file():
            problems.append("not run: " + case)
            continue
        record = json.loads(path.read_bytes())
        row = record["result"]
        cmd = [str(item) for item in command(args, case)]
        if (record["common"] != common or row["case"] != case or row["command"] != cmd
                or digest(ROOT / cmd[0]) != row["script"] or digest(log) != row["log"]
                or not passed(log)):
            problems.append("failed or stale: " + case)
        rows.append(row)
    success = not problems and complete(args.profile, rows)
    report = dict(**common, expected=profiles, cases=rows, problems=problems,
                  status="PASS" if success else "FAIL")
    (args.out_dir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(args.profile, report["status"], len(rows), "of", len(profiles), problems, flush=True)
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
