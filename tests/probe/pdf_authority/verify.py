"""READER-012 T-00. Exercise a prebuilt probe, never compile during the run."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent
BOOK = "reader-pdf-test"
QUOTE = "Repeated PDF source sentence."
VERSION = "hayro-0.7.0/t00.1"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(binary, mode, path, value, error=None):
    payload = json.dumps(value, separators=(",", ":")).encode()
    p = subprocess.run([binary, mode, path, BOOK, "sha256:" + digest(path)],
                       input=payload, capture_output=True, timeout=2)
    if error:
        if p.returncode != 1 or p.stderr.strip() != error.encode() or p.stdout:
            raise AssertionError((mode, error, p.returncode, p.stdout, p.stderr))
    elif p.returncode != 0 or p.stderr:
        raise AssertionError((mode, p.returncode, p.stdout, p.stderr))
    elif mode == "resolve":
        return json.loads(p.stdout)
    elif p.stdout.strip() != b"verified":
        raise AssertionError(p.stdout)


def check(binary):
    path = ROOT / "fixtures/text.pdf"
    scan = ROOT / "fixtures/scan.pdf"
    for page in (0, 1):
        text = f"AutoReader PDF page {page+1}" + QUOTE * 2 + f"Page {page+1} has a unique ending."
        for occurrence in (1, 2):
            start = text.index(QUOTE) + (occurrence - 1) * len(QUOTE)
            end = start + len(QUOTE)
            request = dict(version=VERSION, book_id=BOOK, source_hash="sha256:" + digest(path),
                           page_index=page, rotation=page * 90, start=start, end=end, quote=QUOTE,
                           prefix=text[start-12:start], suffix=text[end:end+12], occurrence=occurrence)
            # Independent MuPDF rawdict glyph origins. The second page rotates
            # clockwise about the crop box. The physical index is not its label.
            y = 118 if occurrence == 1 else 153
            def expected(x):
                u, v = round(x / 420 * 1e6), round(y / 540 * 1e6)
                return [1000000-v, u] if page else [u, v]

            locator = run(binary, "resolve", path, request)
            geometry = dict(first=expected(42), last=expected(283.893))
            if locator != dict(selection=request, geometry=geometry):
                raise AssertionError(locator)
            run(binary, "verify", path, locator)
            if page == 0 and occurrence == 2:
                saved = locator

    for key, value, error in [
        ("version", "other", "locator_version"), ("page_index", 1, "rotation"),
        ("page_index", 2, "wrong_page"), ("book_id", "other", "wrong_book"),
        ("source_hash", "old", "wrong_source"), ("quote", "fake", "quote_range"),
        ("start", 0, "quote_range"), ("end", 100000, "quote_range"),
        ("occurrence", 1, "occurrence"), ("suffix", "", "context"),
        ("prefix", "", "context"), ("extra", 1, "invalid_locator"),
    ]:
        selection = dict(saved["selection"], **{key: value})
        run(binary, "verify", path, dict(saved, selection=selection), error)
    for key in ("first", "last"):
        geometry = dict(saved["geometry"], **{key: [0, 0]})
        run(binary, "verify", path, dict(saved, geometry=geometry), "geometry")
    selection = dict(saved["selection"], source_hash="sha256:" + digest(scan))
    run(binary, "resolve", scan, selection, "no_text")
    run(binary, "resolve", path, saved, "invalid_selection")
    run(binary, "resolve", path, dict(saved["selection"], quote="x" * 1025), "locator_limit")
    run(binary, "verify", path, saved)


if __name__ == "__main__":
    started = time.perf_counter()
    cli = argparse.ArgumentParser()
    cli.add_argument("binary", type=Path)
    cli.add_argument("sha256")
    args = cli.parse_args()
    if digest(args.binary) != args.sha256.lower():
        raise SystemExit("PREP_STALE: PDF probe hash mismatch")
    try:
        check(args.binary.resolve())
    finally:
        print(f"T00-PDF-ORIGINAL elapsed={time.perf_counter() - started:.6f}s")
    print("PASS: 4 ranges, 17 rejection controls, original reverified")
