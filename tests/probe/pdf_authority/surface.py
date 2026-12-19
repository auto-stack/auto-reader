"""T-00: run the actual Reader PDF host with two prebuilt services."""
from contextlib import contextmanager
from pathlib import Path
import argparse
import secrets
import tempfile
import time

from playwright.sync_api import sync_playwright
from service import QUOTE, SCAN, TEXT, compact, import_pdf, launch, reader, reopen, sha

NOTES_HASH = "f57d004d4e2653ae0dc5d1778fcb4cd805c6e04e4f34b036af70045bc19687ac"


@contextmanager
def pair(args, work, policy, cred):
    with launch(args.notes, work, "/api/health", NOTES_DATA_DIR=str(work / "notes"),
                NOTES_TEST_MODE="1", NOTES_FP_POLICY=str(policy), AUTO_ALLOW_PARTIAL_DB="1") as (url, fp):
        with reader(args.binary, work, **{"015_NOTES_DAEMON": url, "NOTES_FP_CRED": cred}) as (base, call):
            yield base, call, fp


def open_surface(ctx, call, session):
    page = ctx.new_page()
    page.set_default_timeout(3000)
    page.on("pageerror", lambda err: print("error", err, flush=True))
    page.on("requestfailed", lambda req: print("request", req.url, req.failure, flush=True))
    surface = call("/api/reader/pdf/surface?session_id=" + session["session_id"])
    assert surface["ok"], surface
    page.goto(surface["url"], wait_until="commit")
    try:
        page.locator('body[data-page="1"]').wait_for()
    except Exception:
        print(page.locator("body").inner_text(), flush=True)
        raise
    return page


def check(args, work):
    cred = secrets.token_hex(32)
    with reader(args.binary, work) as (_, call):
        book, session = import_pdf(call, TEXT)
        _, scan = import_pdf(call, SCAN)
    bid = "book:" + book["book_id"]
    policy = work / "policy.json"
    (work / "notes").mkdir()
    policy.write_text(compact(dict(entries=[dict(
        cred=cred, principal="reader-t00", operations=["capture", "read", "update", "receipt", "list_by_book"],
        book_scopes=[bid])])), encoding="utf8")
    auth = dict(cred=cred, interface_version="notes.fpack/1")
    with sync_playwright() as pw, pw.chromium.launch(executable_path=args.chrome, args=[
        "--disable-gpu", "--no-proxy-server", "--disable-background-networking",
        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
    ]) as browser:
        ctx = browser.new_context(viewport={"width": 1000, "height": 730})
        outside = []
        ctx.on("request", lambda req: outside.append(req.url)
               if not req.url.startswith((base + "/", "data:", "blob:" + base + "/")) else None)
        with pair(args, work, policy, cred) as (base, call, fp):
            session = reopen(call, session)
            page = open_surface(ctx, call, session)
            box = page.locator(".textLayer span").filter(has_text=QUOTE).nth(1).bounding_box()
            y = box["y"] + box["height"] / 2
            page.mouse.move(box["x"] + .5, y)
            page.mouse.down()
            page.mouse.move(box["x"] + box["width"] - .5, y, steps=5)
            page.mouse.up()
            assert page.evaluate("getSelection().toString()") == QUOTE
            page.locator("#save").click()
            page.locator("textarea").fill("PDF capture")
            page.locator("#submit").click()
            page.locator("footer").filter(has_text="已保存").wait_for()
            items = fp("/api/fp/v1/list", **auth, book_id=bid, cursor=0, limit=10)["items"]
            assert len(items) == 1 and items[0]["body"] == "PDF capture"
            item = items[0]
            nid = item["note_id"]
            assert item["source"]["quote"] == QUOTE
            assert item["source"]["locator"]["kind"] == "pdf_text"
            result = fp("/api/fp/v1/update", **auth, attempt_id=secrets.token_hex(16),
                        operation_id=secrets.token_hex(16), note_id=nid,
                        expected_revision=item["revision"], text="Reader return")
            assert result["ok"], result
            page.close()
        with pair(args, work, policy, cred) as (base, call, fp):
            cold = fp("/api/fp/v1/get", **auth, note_id=nid)["note"]
            assert cold["source"] == item["source"] and cold["revision"] == item["revision"] + 1
            reopened = reopen(call, session)
            assert session["session_id"] != reopened["session_id"]
            page = open_surface(ctx, call, reopened)
            page.select_option("#zoom", "1.5")
            page.locator('canvas[width="630"]').wait_for()
            page.locator("#notes").click()
            page.locator("nav button").first.click()
            page.locator("footer").filter(has_text="Reader return").wait_for()
            restored = page.evaluate("""() => {
                const [r] = CSS.highlights.get('reader-note')
                const spans = [...document.querySelectorAll('.textLayer span')]
                return [r.toString(), spans.indexOf(r.startContainer.parentElement), r.getBoundingClientRect().width]
            }""")
            assert restored[:2] == [QUOTE, 2] and restored[2] > 300, restored
            print("cold", nid, cold["revision"], restored, flush=True)
            page.close()
            page = open_surface(ctx, call, reopen(call, scan))
            assert page.locator("#save").is_hidden() and not page.locator(".textLayer span").count()
            assert "图像页" in page.locator("footer").inner_text()
            assert page.evaluate("""() => {
                const canvas = document.querySelector('canvas')
                const pixels = canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data
                let blue = 0
                for (let i=0; i<pixels.length; i+=4) if (pixels[i+2] > pixels[i]+40) blue++
                return blue > 1000
            }""")
            page.close()
        ctx.close()
        assert not outside, outside


if __name__ == "__main__":
    start = time.perf_counter()
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("notes", type=Path)
    parser.add_argument("chrome", type=Path)
    args = parser.parse_args()
    try:
        if sha(args.binary) != args.sha256.lower() or sha(args.notes) != NOTES_HASH:
            raise SystemExit("PREP_STALE")
        with tempfile.TemporaryDirectory() as tmp:
            check(args, Path(tmp))
    finally:
        elapsed = time.perf_counter() - start
        print(f"T00-PDF-SURFACE elapsed={elapsed:.6f}s")
    if elapsed > 10:
        raise SystemExit("deadline exceeded")
    print("PASS")
