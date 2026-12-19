"""Native D-04 and D-05. Drive independent AV processes and their own WebView2 pages."""
import argparse
from contextlib import ExitStack
from pathlib import Path
import sys
import time

from playwright.sync_api import sync_playwright
from pdf_controls import fixture
from pdf_revisit import NativeReader, desktop_workspace
from pdf_workspace import (NOTES_HASH, RANGE, TEXT, book_grant, compact, denied, pair,
                           reader, sha, state)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "product"))
from pdf_interactions import check_exchange


def exercise(args, work):
    book = fixture(args, work)
    bid = book["book_id"]
    using_notes = args.case == "desktop-exchange"
    count = 1 if using_notes else 2
    errors = []
    with ExitStack() as stack:
        if using_notes:
            if sha(args.notes) != NOTES_HASH:
                raise SystemExit("PREP_STALE: Notes")
            policy, cred = book_grant(work, bid)
            base, call, fp = stack.enter_context(pair(args, work, policy, cred))
        else:
            base, call = stack.enter_context(reader(args.binary, work))
        windows = []
        for i in range(count):
            handle = NativeReader(args)
            handle.book_id = bid
            handle.number = i
            stack.callback(handle.stop)
            handle.begin(work, base, call)
            windows.append(handle)
        pw = stack.enter_context(sync_playwright())
        pages = []
        workers = []
        for handle in windows:
            page = handle(pw, work, base, call)
            page.on("pageerror", lambda e: errors.append(e.message))
            page.set_default_timeout(1700)
            active = call("/api/reader/session?session_id=" + handle.session)
            assert active["found"] and active["session"]["book_id"] == bid
            pages.append(page)
            # WebView2 uses its own CDP target. A worker already running at
            # attachment time is not always included in Playwright's events.
            probe = page.context.new_cdp_session(page)
            targets = probe.send("Target.getTargets")["targetInfos"]
            urls = [t["url"] for t in targets if t["type"] == "worker"]
            print("worker targets", [t["type"] for t in targets], urls, flush=True)
            workers.append(urls)
        record = dict(windows=count, workers=workers, book_id=bid)
        if using_notes:
            def notes():
                return fp("/api/fp/v1/list", interface_version="notes.fpack/1", cred=cred,
                          book_id="book:" + bid, cursor=0, limit=10)["items"]
            record.update(check_exchange(pages[0], notes, work))
            pages[0].screenshot(path=args.out_dir / "exchange.png")
            windows[0].finish()
        else:
            first, second = windows
            old, live = first.session, second.session
            assert old != live and first.proc.pid != second.proc.pid
            assert all(len(row) == 1 and "pdf.worker" in row[0] for row in workers), workers
            with pages[0].expect_event("close", timeout=2000):
                first.finish()
            denied(base + f"/api/reader/pdf/{old}/{bid}/file")
            stale = dict(book_id=bid, session_id=old, source_hash=book["source_hash"])
            assert not call(RANGE, **stale, op="position", input=compact(state(stale)))["ok"]
            assert call("/api/reader/pdf/surface?session_id=" + live)["ok"]
            pages[1].locator("#next").click()
            pages[1].locator('body[data-page="2"]').wait_for()
            assert pages[1].locator("#pageLabel").inner_text() == "Sample-6"
            assert [t["url"] for t in probe.send("Target.getTargets")["targetInfos"]
                    if t["type"] == "worker"] == workers[1]
            pages[1].screenshot(path=args.out_dir / "remaining.png")
            second.finish()
            denied(base + f"/api/reader/pdf/{live}/{bid}/file")
            record.update(distinct_sessions=True, stale_write_rejected=True, remaining_page=2)
    assert not errors, errors
    assert sha(Path(book["managed_path"])) == sha(TEXT)
    return record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=["desktop-exchange", "desktop-lifetime"])
    for key in ("project", "binary", "tool", "cache", "notes", "out-dir"):
        cli.add_argument("--" + key, type=Path, required=True)
    for key in ("binary-sha", "tool-sha", "routes-sha"):
        cli.add_argument("--" + key, required=True)
    args = cli.parse_args()
    args.source = TEXT
    start = time.perf_counter()
    try:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        with desktop_workspace(args.out_dir, start) as work:
            result = exercise(args, work)
        result.update(reader=args.binary_sha, tool=args.tool_sha, routes=args.routes_sha,
                      notes=NOTES_HASH if args.case == "desktop-exchange" else None)
        (args.out_dir / "result.json").write_text(compact(result), encoding="utf8")
    finally:
        elapsed = time.perf_counter() - start
        print(f"{args.case} elapsed={elapsed:.6f}s")
    if elapsed > 10:
        raise SystemExit("deadline exceeded")
    print("PASS")


if __name__ == "__main__":
    main()
