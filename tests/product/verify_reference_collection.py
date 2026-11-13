#!/usr/bin/env python3
"""W-01 reference-collection binding legs (identity / isolation / offline).

008 closed W-01 with 23 reference screens, a double-computed Readest v0.12.16
portable SHA256 and a v4-isolated offline capture session. This producer does
not re-collect: it re-verifies, inside the 009 cohort, that the archived
reference material still binds to its recorded identity (binary hash + size +
screen inventory), that the capture ran against an isolated portable profile
(fs_scope locked under the ref root, no user-profile leakage) and that the
capture was offline (both updater endpoints failed at collection time).

python tests/product/verify_reference_collection.py --auto-bin <auto.exe> --out-dir <dir>
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys

REF_ROOT = Path(r"D:/autostack/plan-artifacts/reader-008/ref")
EXE = REF_ROOT / "readest-portable" / "Readest_0.12.16_x64-portable.exe"
RUNLOG = REF_ROOT / "readest-run.log"
RECORDED_SHA256 = "683a620d4ee883c2d15c500cbe0ca82e42900510276e557df33289e3b7265f74"
RECORDED_SIZE = 92852224
# The 008 receipt prose says "23张" but its own enumeration (S04/S08 双帧、
# S03 双视图、S11 三帧) expands to exactly these 26 files on disk — pin the
# full named inventory so any drift is a visible identity break, and surface
# the prose/inventory count difference in the leaf detail instead of silently.
RECORDED_SCREENS = (
    "ref-S01-empty.png", "ref-S01n-empty-narrow.png",
    "ref-S02-grid.png", "ref-S02n-grid-narrow.png",
    "ref-S03-back-grid.png", "ref-S03-list.png",
    "ref-S04-search.png", "ref-S04b-search-hit.png",
    "ref-S05-batch-screen.png", "ref-S05-batch.png", "ref-S05-context-menu.png",
    "ref-S06-detail.png",
    "ref-S07-edit-form.png", "ref-S07-saved.png",
    "ref-S08-import-feedback.png", "ref-S08-import-menu.png",
    "ref-S09-reading-toc.png", "ref-S09b-jumped.png", "ref-S09n-reading-narrow.png",
    "ref-S10-results.png",
    "ref-S11-highlighted.png", "ref-S11-notes.png", "ref-S11-popup.png",
    "ref-S12-panel.png", "ref-S12-relayout.png", "ref-S12n-appearance-narrow.png",
)
CASES = ("reference-identity", "reference-isolation", "reference-offline")


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--auto-bin", default=os.environ.get("AUTO_BIN", ""))
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=False)

    results = {}
    cohort = {"ref_root": str(REF_ROOT)}

    def record(case, ok, detail):
        results[case] = {"outcome": "PASS" if ok else "FAIL", "detail": str(detail)[:400]}
        print(f'{results[case]["outcome"]} {case}: {results[case]["detail"]}', flush=True)

    try:
        # ── reference-identity: binary hash/size + screen inventory binding ──
        require(EXE.is_file(), f"Readest portable missing: {EXE}")
        blob = EXE.read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        identity_ok = (digest == RECORDED_SHA256 and len(blob) == RECORDED_SIZE)
        screens = sorted((REF_ROOT / "screens").glob("ref-S*.png"))
        names = {p.name for p in screens}
        missing = sorted(set(RECORDED_SCREENS) - names)
        extra = sorted(names - set(RECORDED_SCREENS))
        screen_manifest = {
            p.name: {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in screens
        }
        (out / "screens-sha256.json").write_text(
            json.dumps(screen_manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8")
        record("reference-identity", identity_ok and not missing and not extra,
               {"sha256": digest, "sha256_recorded": RECORDED_SHA256,
                "size": len(blob), "size_recorded": RECORDED_SIZE,
                "inventory": len(screens), "expected": len(RECORDED_SCREENS),
                "receipt_prose_count": 23, "missing": missing, "unexpected": extra,
                "screens_manifest": "screens-sha256.json"})

        # ── reference-isolation: portable fs_scope locked, no user-profile leak ──
        log = RUNLOG.read_text(encoding="utf-8", errors="replace")
        scope_lines = re.findall(r"Allowed directory in (fs_scope|asset_protocol_scope): \"([^\"]+)\"", log)
        norm = lambda s: re.sub(r"/+", "/", s.replace("\\", "/")).lower()
        ref_prefix = norm(str(REF_ROOT / "readest-portable"))
        scope_ok = bool(scope_lines) and all(norm(u).startswith(ref_prefix) for _, u in scope_lines)
        settings = (REF_ROOT / "readest-portable" / "Settings.json").is_file()
        user_leak = sorted({ln.strip()[:160] for ln in log.splitlines()
                            if "c:/users/" in norm(ln) or "c:\\users\\" in ln.lower()})
        record("reference-isolation", scope_ok and settings and not user_leak,
               {"scope_lines": len(scope_lines),
                "unique_scopes_under_portable": scope_ok,
                "portable_settings_present": settings, "user_profile_leak_lines": user_leak[:3]})

        # ── reference-offline: both updater endpoints failed at capture time ──
        updater_fails = [ln.strip()[:200] for ln in log.splitlines()
                         if "failed to check for updates" in ln]
        hosts_failed = {host for host in ("download.readest.com", "github.com")
                        if any(host in ln for ln in updater_fails)}
        record("reference-offline", len(hosts_failed) == 2,
               {"updater_failures": len(updater_fails), "hosts_failed": sorted(hosts_failed),
                "note": "updater 双端点失败=采集窗无活网络（008 收集态复认）"})

        cohort["screens"] = len(screens)
        cohort["readest_sha256"] = digest
    except Exception as error:
        for case in CASES:
            if case not in results:
                record(case, False, f"first failure: {error!r}"[:400])
        raise
    finally:
        (out / "results.json").write_text(
            json.dumps({"results": results, "cohort": cohort}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    return 0 if all(r["outcome"] == "PASS" for r in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
