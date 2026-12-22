"""T-00. Isolated, prebuilt Reader + optional Notes. No build in the case."""
from contextlib import contextmanager
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT.parents[2] / "src/assets/engine-assets"
TEXT = ROOT / "fixtures/text.pdf"
SCAN = ROOT / "fixtures/scan.pdf"
ENGINE = "pdfjs@6.2.108"
QUOTE = "Repeated PDF source sentence."


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def launch(binary, work, health, **options):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    env = dict(os.environ, AUTO_HTTP_PORT=str(port), AUTO_HTTP_BASE=base,
               AUTO_READER_PUBLIC_BASE=base, **options)

    # A normal Reader must accept PDF without the old probe opt-in.
    # Do not leak the invoking shell's Notes authority into an isolated app.
    for key in ("AUTO_READER_PDF_PROBE", "NOTES_FP_CRED", "015_NOTES_DAEMON", "NOTES_DAEMON"):
        if key not in options:
            env.pop(key, None)

    def call(route, **body):
        req = Request(base + route, data=compact(body).encode() if body else None,
                      headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=2) as response:
            value = json.load(response)
        return json.loads(value) if isinstance(value, str) and value else value

    with (work / (binary.stem + ".log")).open("ab") as log:
        proc = subprocess.Popen([binary], cwd=work, env=env, stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 3
            while True:
                try:
                    # Windows can retry an early loopback SYN for half a
                    # second while the server is already ready. Probe the
                    # listener briefly, then require the real health reply.
                    with socket.create_connection(("127.0.0.1", port), timeout=.015):
                        pass
                    call(health)
                    break
                except OSError:
                    if proc.poll() is not None or time.monotonic() > deadline:
                        raise
                    time.sleep(.025)
            yield base, call
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=2)


def reader(binary, work, **options):
    return launch(binary, work, "/api/library/books", AUTO_READER_DATA=str(work / "library"),
                  AUTO_READER_ENGINE_ASSETS=str(ASSETS), **options)


def import_pdf(call, path):
    result = call("/api/library/import", path=path.as_posix(), author="Reader", force=False)
    assert result["code"] == "ok", result
    bid = result["book_id"]
    book = call("/api/library/books/" + bid)
    assert book["source_hash"] == "sha256:" + sha(path) and book["format"] == "pdf", book
    assert Path(book["managed_path"]).read_bytes() == path.read_bytes()
    session = dict(book_id=bid, source_hash=book["source_hash"], session_id=secrets.token_hex(16))
    assert not call("/api/reader/session", **session, engine="epub")["ok"]
    created = call("/api/reader/pdf/open", book_id=bid, source_hash=book["source_hash"])
    assert created["ok"] and created["session_id"].startswith("pdf-"), (created, book)
    session["session_id"] = created["session_id"]
    assert call("/api/reader/session", **session, engine=ENGINE)["error"] == "session_already_bound"
    return book, session


def reopen(call, previous):
    old_sid = previous["session_id"]
    assert not call("/api/reader/session?session_id=" + old_sid)["found"]
    assert not call("/api/reader/pdf/surface?session_id=" + old_sid)["ok"]
    assert call("/api/reader/session", **previous, engine=ENGINE)["error"] == "pdf_open_required"
    response = call("/api/reader/pdf/open", book_id=previous["book_id"], source_hash=previous["source_hash"])
    assert response["ok"] and response["session_id"] != old_sid
    return dict(previous, session_id=response["session_id"])


def denied(url):
    try:
        urlopen(url, timeout=2).close()
    except HTTPError as error:
        assert error.code == 404, error
    else:
        raise AssertionError("unexpected file response")


def check(binary, work):
    with reader(binary, work) as (base, call):
        bad = work / "bad.pdf"
        for content, code in [(b"not a PDF", "invalid_pdf"), (TEXT.read_bytes()[:-128], "invalid_pdf"),
                              (b"x" * (64 * 1024 * 1024 + 1), "file_limit"),
                              (b"x" * (16 * 1024 * 1024 + 1), "invalid_pdf")]:
            bad.write_bytes(content)
            result = call("/api/library/import", path=bad.as_posix(), author="", force=False)
            assert result["code"] == code and not call("/api/library/books")["books"], result
        book, session = import_pdf(call, TEXT)
        scan, scan_session = import_pdf(call, SCAN)
        assert (book["chapter_count"], scan["chapter_count"]) == (2, 1)
        bid, sid = book["book_id"], session["session_id"]
        path = f"/api/reader/pdf/{sid}/{bid}/file"
        denied(base + f"/api/reader/document/{bid}/file")
        denied(base + path.replace(sid, scan_session["session_id"]))
        with urlopen(base + path, timeout=2) as res:
            assert res.headers.get_content_type() == "application/pdf"
            assert res.read() == TEXT.read_bytes()
        text = "AutoReader PDF page 1" + QUOTE * 2 + "Page 1 has a unique ending."
        selection = dict(version="hayro-0.7.0/t00.1", book_id=bid, source_hash=book["source_hash"],
                         page_index=0, rotation=0, start=50, end=79, quote=QUOTE,
                         prefix=text[38:50], suffix=text[79:91], occurrence=2)
        route = "/api/reader/pdf/range"
        result = call(route, **session, op="resolve", input=compact(selection))
        assert result["ok"], result
        value = json.loads(result["value"])
        assert value["range"]["selection"] == selection and value["kind"] == "pdf_text"
        assert value["range"]["geometry"] == {"first": [100000, 283333], "last": [675936, 283333]}, value
        scan_selection = dict(selection, book_id=scan["book_id"], source_hash=scan["source_hash"])
        assert call(route, **scan_session, op="resolve", input=compact(scan_selection))["error"] == "no_text"
        for field, replacement in (("page_index", 1), ("version", "old"), ("source_hash", "other"),
                                   ("book_id", scan["book_id"]), ("quote", "fake"), ("occurrence", 1)):
            fake = dict(selection, **{field: replacement})
            assert not call(route, **session, op="resolve", input=compact(fake))["ok"], field
        value["range"]["geometry"]["first"] = [0, 0]
        assert call(route, **session, op="verify", input=compact(value))["error"] == "geometry"
        assert call("/api/fp/note/capture", attempt_id="test", operation_id="bad", book_id=bid,
                    locator=compact(value), quote=QUOTE, chapter=1, text="bad", para_ch=0,
                    para_pi=0)["err_code"] == "invalid_locator"
    with reader(binary, work) as (base, call):
        denied(base + path)
        assert not call(route, **session, op="verify", input=result["value"])["ok"]
        session = reopen(call, session)
        sid = session["session_id"]
        path = f"/api/reader/pdf/{sid}/{bid}/file"
        def verify():
            return call(route, **session, op="verify", input=result["value"])
        assert verify() == result
        managed = Path(book["managed_path"])
        managed.write_bytes(SCAN.read_bytes())
        assert not verify()["ok"]
        denied(base + path)
        managed.write_bytes(TEXT.read_bytes())
        assert verify() == result
        second = call("/api/reader/pdf/open", book_id=bid, source_hash=book["source_hash"])
        assert second["session_id"] != sid
        assert call("/api/reader/pdf/close", session_id=sid)["ok"]
        denied(base + path)
        assert not verify()["ok"]
        assert call(route, **dict(session, session_id=second["session_id"]),
                    op="verify", input=result["value"]) == result
        print("recomputed", bid, result["value"])


if __name__ == "__main__":
    start = time.perf_counter()
    cli = argparse.ArgumentParser()
    cli.add_argument("binary", type=Path)
    cli.add_argument("sha256")
    args = cli.parse_args()
    try:
        if sha(args.binary) != args.sha256.lower():
            raise SystemExit("PREP_STALE")
        with tempfile.TemporaryDirectory() as tmp:
            check(args.binary.resolve(), Path(tmp))
    finally:
        elapsed = time.perf_counter() - start
        print(f"T00-PDF-SERVICE elapsed={elapsed:.6f}s")
    if elapsed > 10:
        raise SystemExit("deadline exceeded")
    print("PASS")
