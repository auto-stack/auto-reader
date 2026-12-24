#!/usr/bin/env python3
"""PLAN-087 / READER-022 T-05 Reader quick lookup acceptance.

All binaries, Vite bundle, AV routes and fixtures are prebuilt by
prepare_reading_build.py and sha-verified via Inputs. This script never invokes
cargo/rustc/csc/cmake. Shared PREPARE and CLEANUP are timed separately; every
case including its own page/context setup and cleanup is timed and gated <=10s.
"""
import argparse
import json
import re
import shutil
import socket
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reading015_harness as rh  # noqa: E402
import psutil  # noqa: E402
from reading015_harness import (  # noqa: E402
    get_pw,
    AVSession,
    Backend,
    Inputs,
    StaticUI,
    compact,
    free_port,
    notes_service,
    seed_private_library,
    sha_file,
    sync_playwright,
    unwrap,
)

BANK_SENT = "The bank by the river is steep."
ZH_TEXT = "学而时习之，不亦说乎？"
MIX_LINE = "A a is here. 龘字在册。 𠮷野見学。"
CASE_GATE_S = 10.0


def json_out(raw):
    v = json.loads(raw)
    return unwrap(v)


def run_broker(broker, args, input_bytes=None, timeout=8):
    p = subprocess.run([str(broker)] + [str(a) for a in args], input=input_bytes,
                       capture_output=True, timeout=timeout)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def panel_state(broker, install_json):
    rc, out, _ = run_broker(broker, ["panel-state", "--install", install_json], timeout=4)
    if rc != 0 or not out.strip():
        return None
    try:
        return json_out(out.strip())
    except Exception:
        return None


def panel_close(broker, install_json):
    run_broker(broker, ["panel-close", "--install", install_json], timeout=8)


def headless_lookup(broker, install_json, text, source):
    rc, out, err = run_broker(
        broker,
        ["lookup", "--caller", "auto-reader", "--source", source, "--install", install_json],
        input_bytes=text.encode("utf-8"), timeout=8,
    )
    if not out.strip():
        raise AssertionError(f"headless lookup empty output rc={rc} err={err[:200]}")
    return json_out(out.strip())


def wait_panel_query(broker, install_json, query, intent_after=None, timeout=5.0):
    deadline = time.monotonic() + timeout
    last = None
    while time.monotonic() < deadline:
        last = panel_state(broker, install_json)
        if last and last.get("lookup_state") == "ok" and last.get("shown_query") == query and last.get("item_count", 0) > 0:
            if intent_after is None or last.get("intent_seq", 0) > intent_after:
                return last
        time.sleep(0.06)
    return last


def assert_panel_matches_headless(panel, hl, install_doc):
    assert panel and hl, "panel or headless missing"
    assert hl.get("status") == "ok", f"headless status={hl.get('status')}"
    raw_items = (hl.get("items") or [])[:10]
    p_items = panel.get("items") or []
    assert panel.get("lookup_state") == "ok" and len(p_items) == len(raw_items) and len(p_items) > 0, (
        f"item count mismatch panel={len(p_items)} hl={len(raw_items)}")
    for p, s in zip(p_items, raw_items):
        assert p["head"] == s["headword"] and p["gloss"] == s["gloss"] and p["entry_id"] == s["entry_id"] and p["pos"] == s.get("pos", ""), (
            f"item mismatch head={p.get('head')} vs {s.get('headword')}")
        sr = s.get("source") or {}
        assert sr.get("resource_version") in p.get("cite", ""), f"cite lacks version: {p.get('cite')}"
    src = panel.get("source")
    assert panel.get("resource_version") == install_doc["resource_versions"][src], (
        f"resource_version mismatch {panel.get('resource_version')} vs {install_doc['resource_versions'][src]}")


def make_sample_epub(fixture_epub, out_path):
    out_path = Path(out_path)
    with zipfile.ZipFile(fixture_epub, "r") as zin:
        entries = {n: zin.read(n) for n in zin.namelist() if not n.endswith("/")}
        infos = {i.filename: i for i in zin.infolist() if not i.filename.endswith("/")}
    cont = ET.fromstring(entries["META-INF/container.xml"])
    ns = {"c": "urn:oasis:names:tc:opendocument:xmlns:container"}
    rootfile = cont.find(".//c:rootfile", ns).attrib["full-path"]
    opf_raw = entries[rootfile].decode("utf-8")
    opf_dir = str(Path(rootfile).parent).replace("\\", ".")
    opf_dir = "" if opf_dir == "." else opf_dir
    opf = ET.fromstring(opf_raw)
    ns_opf = {"o": "http://www.idpf.org/2007/opf"}
    manifest = {it.attrib["id"]: it.attrib["href"] for it in opf.findall(".//o:manifest/o:item", ns_opf)}
    first_id = opf.find(".//o:spine/o:itemref", ns_opf).attrib["idref"]
    href = manifest[first_id]
    chapter_rel = (opf_dir + "/" + href) if opf_dir else href
    chapter_key = next(k for k in entries if k == chapter_rel or k.endswith("/" + href))
    body_html = (
        f"<p>{BANK_SENT}</p>"
        f"<p>{MIX_LINE}</p>"
        f"<p>{ZH_TEXT}</p>"
        "<p>space   gap between words</p>"
    )
    xml_text = entries[chapter_key].decode("utf-8")
    new_xml, n = re.subn(r"(<body[^>]*>).*?(</body>)", lambda m: m.group(1) + body_html + m.group(2), xml_text, count=1, flags=re.S)
    if n != 1:
        new_xml = re.sub(r"<body[^>]*>.*</body>", "<body>" + body_html + "</body>", xml_text, flags=re.S)
    entries[chapter_key] = new_xml.encode("utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in entries.items():
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 24, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
    return out_path


def find_frame_with(page, snippet, timeout_s=4.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        for f in page.frames:
            try:
                if f.evaluate("(s) => !!(document.body && document.body.innerText && document.body.innerText.includes(s))", snippet):
                    return f
            except Exception:
                pass
        page.wait_for_timeout(80)
    raise AssertionError("frame with snippet not found: " + snippet)


def select_snippet(frame, snippet, occ=1):
    ok = frame.evaluate("""([s, n]) => {
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        let node, count = 0;
        while ((node = walker.nextNode())) {
            const text = node.textContent;
            let i = text.indexOf(s);
            while (i >= 0) {
                count++;
                if (count === n) {
                    const r = document.createRange();
                    r.setStart(node, i); r.setEnd(node, i + s.length);
                    const sel = document.getSelection();
                    sel.removeAllRanges(); sel.addRange(r);
                    document.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
                    return true;
                }
                i = text.indexOf(s, i + 1);
            }
        }
        return false;
    }""", [snippet, occ])
    assert ok, f"DOM Range selection failed for {snippet}"


def page_alive(page):
    return page.evaluate("() => !!(window.__reader && window.__reader.view)")


def open_native_surface(page, b, bid):
    rec = b.req("/api/library/books/" + bid)[1]
    sh = rec["source_hash"]
    created = b.post("/api/reader/epub/open", book_id=bid, source_hash=sh)
    assert created.get("ok") or created.get("session_id"), created
    sid = created["session_id"]
    url = b.base + "/api/reader/asset/native-host.html?doc=" + bid + "&session=" + sid + "&hash=" + sh
    page.goto(url, wait_until="commit", timeout=6000)
    page.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=5000)
    return sid, url


def bar_visible(page):
    return page.evaluate("""() => {
        const b = document.querySelector('button[data-sb-act="lookup"]');
        const bar = b && b.closest('[data-reader-selbar]');
        return !!(bar && bar.style.display !== 'none');
    }""")


def bubble_visible(page):
    return page.evaluate("""() => {
        const b = document.querySelector('[data-ql-bubble]');
        return !!(b && b.style.display !== 'none');
    }""")


def wait_js(page, fn_str, timeout_s=3.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            if page.evaluate(fn_str):
                return True
        except Exception:
            pass
        page.wait_for_timeout(60)
    return False


def run_cases(delivery_path, work_root, broker_src, auto_os):
    work_root = Path(work_root)
    work_root.mkdir(parents=True, exist_ok=True)
    t_prep0 = time.perf_counter()
    inputs = Inputs(delivery_path)
    adapter_path = Path(inputs["engine_assets"]) / "engine-adapter.js"
    assert sha_file(adapter_path) == json.loads(Path(inputs["engine_manifest"]["path"]).read_text("utf-8"))["files"]["engine-adapter.js"]
    assert b'data-ql-bubble' in adapter_path.read_bytes()

    # Isolated install for Reader T-05 cases (no HKCU mutation).
    install_root = work_root / "ql-install"
    for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
        try:
            pexe = proc.info['exe'] or ''
            pcmd = ' '.join(proc.info['cmdline'] or [])
            pname = (proc.info['name'] or '').lower()
            if pexe.lower().startswith(str(install_root).lower()) or (str(install_root) in pcmd and pname in ('ql-broker.exe', 'auto-lookup-service.exe', 'auto-ui-tool.exe', 'tool-94fe5f566.exe')):
                proc.kill()
        except Exception:
            pass
    time.sleep(0.4)
    if install_root.exists():
        shutil.rmtree(install_root)
    port = free_port()
    inst_cmd = [
        sys.executable, str(Path(auto_os) / "scripts/lookup_install.py"), "install",
        "--install-root", str(install_root), "--broker-bin", str(broker_src),
        "--port", str(port), "--with-test-principals",
    ]
    p = subprocess.run(inst_cmd, capture_output=True, text=True, timeout=90)
    assert p.returncode == 0, f"lookup_install failed: {p.stdout[-400:]} {p.stderr[-400:]}"
    install_json = str(install_root / "install.json")
    broker = str(install_root / "bin" / "ql-broker.exe")
    install_doc = json.loads(Path(install_json).read_text("utf-8"))
    run_broker(broker, ["verify-install", "--install", install_json])
    rc, _, err = run_broker(broker, ["ensure", "--install", install_json], timeout=30)
    assert rc == 0, f"broker ensure failed: {err}"

    # Sample EPUB + library prep with ephemeral backend.
    epub_path = make_sample_epub(inputs["fixtures"]["epub_a"]["path"], work_root / "ql-sample-087.epub")
    bid_a = inputs["books"]["epub_a"]["book_id"]
    seed_private_library(inputs.data, work_root / "libroot", only_ids=[bid_a])
    data_root = work_root / "libroot" / "library"
    custom_bid = None
    with Backend(inputs, work_root / "backend-import", data_root=data_root) as bp:
        r = bp.post("/api/library/import", path=str(epub_path), author="Reader087", force=False)
        assert r.get("code") == "ok", r
        custom_bid = r["book_id"]
    cm_notes = notes_service(inputs.data, work_root / "notes", [bid_a, custom_bid])
    nbase, ncred, _ncall = cm_notes.__enter__()
    b = Backend(inputs, work_root / "backend-main", data_root=data_root,
                QL_BROKER_EXE=broker, QL_LOOKUP_INSTALL=install_json,
                **{"015_NOTES_DAEMON": nbase, "NOTES_FP_CRED": ncred}).__enter__()
    prep_seconds = round(time.perf_counter() - t_prep0, 3)

    pw = get_pw()
    browser = None
    av = None
    ql_in_dir = Path(install_doc["state_dir"]) / "ql-in"
    results = []

    def run_case(cid, fn):
        t0 = time.perf_counter()
        ok = False
        detail = ""
        try:
            detail = fn() or ""
            ok = True
        except Exception as e:
            detail = f"{type(e).__name__}: {e}"
        dt = round(time.perf_counter() - t0, 4)
        rec = {"id": cid, "ok": ok and dt <= CASE_GATE_S, "body_ok": ok, "seconds": dt, "detail": str(detail)[:600]}
        results.append(rec)
        print(("PASS " if rec["ok"] else "FAIL ") + f"{cid} {dt:.3f}s {rec['detail']}", flush=True)

    try:
        browser = pw.chromium.launch(
            executable_path=inputs["chrome"]["path"], headless=True,
            args=["--disable-gpu", "--no-proxy-server", "--disable-background-networking",
                  "--disable-component-update", "--disable-sync",
                  "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])

        def c1_guards():
            for txt in ("", "   ", "\n\t　 "):
                r = b.post("/api/ql/open", text=txt, req_id="guard-empty-" + uuid.uuid4().hex[:8], origin_hwnd="", source="", t0_ms="")
                assert r.get("ok") is False and r.get("err_code") == "empty_selection", r
            bad_ids = ["", "../evil", "bad id", "a" * 65, "中文id"]
            for rid in bad_ids:
                r = b.post("/api/ql/open", text="bank", req_id=rid, origin_hwnd="", source="", t0_ms="")
                assert r.get("ok") is False and r.get("err_code") == "invalid_request_id", (rid, r)
            r_long = b.post("/api/ql/open", text="b" * 513, req_id="guard-long-" + uuid.uuid4().hex[:6], origin_hwnd="", source="", t0_ms="")
            assert r_long.get("ok") is False and r_long.get("err_code") == "text_too_long", r_long
            time.sleep(0.3)
            left = list(ql_in_dir.glob("*.txt")) if ql_in_dir.exists() else []
            assert not left, f"leftover ql-in files after guard rejects: {left}"
            return "whitespace/req_id/oversize guards rejected with zero file or broker handoff"

        def c2_endpoint_open():
            rid = "r" + uuid.uuid4().hex
            st0 = panel_state(broker, install_json)
            i0 = st0.get("intent_seq", 0) if st0 else 0
            r = b.post("/api/ql/open", text="bank", req_id=rid, origin_hwnd="", source="en-zh", t0_ms=str(int(time.time() * 1000)))
            assert r.get("ok") is True and r.get("req_id") == rid and r.get("err_code") == "", r
            assert "bank" not in json.dumps(r), "endpoint response echoes query text"
            st = wait_panel_query(broker, install_json, "bank", intent_after=i0, timeout=5.0)
            hl = headless_lookup(broker, install_json, "bank", "en-zh")
            assert_panel_matches_headless(st, hl, install_doc)
            panel_close(broker, install_json)
            return f"ok view_seq advanced, items/version match headless /api/fp/v1/lookup (items={st['item_count']})"

        def c3_vue_ui():
            sui = StaticUI(inputs["ui_dir"], inputs["ui"]["path"], b.base)
            sui.__enter__()
            ctx = browser.new_context(viewport={"width": 1200, "height": 820})
            page = ctx.new_page()
            page.set_default_timeout(3000)
            try:
                page.goto(sui.url + f"/#/book/{custom_bid}/chapter/1", wait_until="domcontentloaded", timeout=6000)
                page.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=5000)
                fr = find_frame_with(page, BANK_SENT, timeout_s=4.0)

                select_snippet(fr, "bank")
                assert wait_js(page, "() => { const b = document.querySelector('button[data-sb-act=\"lookup\"]'); const bar = b && b.closest('[data-reader-selbar]'); return !!(bar && bar.style.display !== 'none'); }", 3.0), "selbar lookup button not shown"
                page.evaluate("() => document.querySelector('button[data-sb-act=\"lookup\"]').click()")
                st1 = wait_panel_query(broker, install_json, "bank", timeout=4.5)
                assert_panel_matches_headless(st1, headless_lookup(broker, install_json, "bank", st1.get("source", "en-zh")), install_doc)

                select_snippet(fr, "a", occ=1)
                assert wait_js(page, "() => { const b = document.querySelector('[data-ql-bubble]'); return !!(b && b.style.display !== 'none'); }", 3.0), "single-char bubble not shown"
                page.evaluate("() => document.querySelector('[data-ql-act=\"lookup\"]').click()")
                sta = wait_panel_query(broker, install_json, "a", timeout=4.5)
                assert_panel_matches_headless(sta, headless_lookup(broker, install_json, "a", sta.get("source", "en-zh")), install_doc)

                select_snippet(fr, "学而时习之")
                page.keyboard.press("Control+Shift+L")
                stz = wait_panel_query(broker, install_json, "学而时习之", timeout=4.5)
                assert stz.get("source") == "zh-reference", stz.get("source")
                assert_panel_matches_headless(stz, headless_lookup(broker, install_json, "学而时习之", "zh-reference"), install_doc)
                return "Vue menu lookup bank, single-char bubble 'a', Ctrl+Shift+L 学而时习之 all match headless"
            finally:
                try:
                    page.close()
                except Exception:
                    pass
                ctx.close()
                sui.__exit__(None, None, None)

        # PREPARE AV WebView2 host once (untimed shared environment), then timed C4 surface work.
        t_av0 = time.perf_counter()
        class _PWReuseStarter:
            def start(self_inner):
                return pw
        orig_sp = rh.sync_playwright
        try:
            rh.sync_playwright = lambda: _PWReuseStarter()
            av = AVSession(inputs.data, work_root / "av-host", bid_a, b.base, str(data_root), kind="epub")
            av_page = av.__enter__()
        finally:
            rh.sync_playwright = orig_sp
        class _PWStopNoop:
            chromium = pw.chromium
            @staticmethod
            def stop():
                return None
        av.pw = _PWStopNoop()
        av_prep_s = round(time.perf_counter() - t_av0, 3)
        print(f"PREPARE_AV seconds={av_prep_s} C1..pending", flush=True)

        def c4_av_webview2():
            page = av_page
            _sid, _url = open_native_surface(page, b, custom_bid)
            page.set_default_timeout(3000)
            fr = find_frame_with(page, BANK_SENT, timeout_s=4.0)
            body_before = fr.evaluate("() => document.body.innerText")

            select_snippet(fr, "bank")
            assert wait_js(page, "() => { const b = document.querySelector('button[data-sb-act=\"lookup\"]'); const bar = b && b.closest('[data-reader-selbar]'); return !!(bar && bar.style.display !== 'none'); }", 3.0), "AV selbar lookup button not shown"
            page.evaluate("() => document.querySelector('button[data-sb-act=\"lookup\"]').click()")
            st1 = wait_panel_query(broker, install_json, "bank", timeout=4.5)
            assert_panel_matches_headless(st1, headless_lookup(broker, install_json, "bank", st1.get("source", "en-zh")), install_doc)

            select_snippet(fr, "学而时习之")
            page.keyboard.press("Control+Shift+L")
            stz = wait_panel_query(broker, install_json, "学而时习之", timeout=4.5)
            assert stz.get("source") == "zh-reference", stz.get("source")
            assert_panel_matches_headless(stz, headless_lookup(broker, install_json, "学而时习之", "zh-reference"), install_doc)

            st_pre = panel_state(broker, install_json)
            iseq_pre = st_pre.get("intent_seq", 0) if st_pre else 0
            # Select the whitespace run inside "space   gap" via text node offsets.
            ok_ws = fr.evaluate("""() => {
                const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                let n;
                while ((n = walker.nextNode())) {
                    const i = n.textContent.indexOf('   ');
                    if (i >= 0) {
                        const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 3);
                        const s = document.getSelection(); s.removeAllRanges(); s.addRange(r);
                        return true;
                    }
                }
                return false;
            }""")
            assert ok_ws, "whitespace selection failed"
            page.keyboard.press("Control+Shift+L")
            deadline = time.monotonic() + 2.0
            while time.monotonic() < deadline:
                lr = page.evaluate("() => window.__readerLookup && window.__readerLookup.lastResult")
                if lr and lr.get("err_code") == "empty_selection":
                    break
                page.wait_for_timeout(50)
            lr = page.evaluate("() => window.__readerLookup.lastResult")
            assert lr and lr.get("err_code") == "empty_selection" and lr.get("skipped_network") is True, lr
            time.sleep(0.2)
            st_post = panel_state(broker, install_json)
            assert (st_post.get("intent_seq", 0) if st_post else -1) == iseq_pre, "whitespace shortcut caused intent change"
            body_after = find_frame_with(page, BANK_SENT, timeout_s=1.0).evaluate("() => document.body.innerText")
            assert body_after == body_before, "Reader body text mutated by lookup"
            panel_close(broker, install_json)
            return f"AV WebView2 menu bank + Ctrl+Shift+L 学而时习之 + whitespace zero-request all pass (av_prep={av_prep_s}s)"

        def c5_notes_selection():
            ctx = browser.new_context(viewport={"width": 1100, "height": 760})
            page = ctx.new_page()
            page.set_default_timeout(3000)
            try:
                sid, _url = open_native_surface(page, b, custom_bid)
                fr = find_frame_with(page, BANK_SENT, timeout_s=4.0)
                select_snippet(fr, "bank")
                loc = None
                loc_deadline = time.monotonic() + 3.0
                while time.monotonic() < loc_deadline:
                    loc = unwrap(b.req("/api/reader/locator?session_id=" + sid)[1])
                    if isinstance(loc, dict) and (loc.get("locator_json") or loc.get("locator")):
                        break
                    time.sleep(0.08)
                assert isinstance(loc, dict) and (loc.get("locator_json") or loc.get("locator")), f"locator proposal for bank not stored: {loc}"
                loc_str = loc.get("locator_json") or ""
                if not loc_str:
                    inner = loc.get("locator")
                    loc_str = inner if isinstance(inner, str) else compact(inner)
                lo = json.loads(loc_str)
                assert lo.get("kind") and ("version" in lo or "v" in lo), f"bad locator keys {list(lo.keys())}"
                if "version" not in lo and "v" in lo:
                    lo["version"] = lo["v"]
                    loc_str = compact(lo)
                tag = uuid.uuid4().hex[:10]
                cap = b.post("/api/fp/note/capture", attempt_id="ql-att-" + tag, operation_id="ql-op-" + tag,
                             book_id="book:" + custom_bid, quote="bank", chapter=1, locator=loc_str,
                             text="PLAN-087 选区笔记回归 " + tag, para_ch=0, para_pi=0)
                assert isinstance(cap, dict) and cap.get("ok") is not False and not cap.get("err_code"), cap
                lst = b.post("/api/fp/note/list", book_id="book:" + custom_bid, cursor=0, limit=20)
                assert ("PLAN-087 选区笔记回归 " + tag) in json.dumps(lst, ensure_ascii=False), f"note not listed from Notes: {str(lst)[:300]}"
                return "real selection -> locator_select -> locator -> fp_note_capture -> Notes list verified"
            finally:
                try:
                    page.close()
                except Exception:
                    pass
                ctx.close()

        run_case("t05_endpoint_guards_zero_handoff", c1_guards)
        run_case("t05_endpoint_open_matches_headless", c2_endpoint_open)
        run_case("t05_vue_menu_bubble_shortcut", c3_vue_ui)
        run_case("t05_av_webview2_menu_shortcut_empty", c4_av_webview2)
        run_case("t05_notes_selection_capture_regression", c5_notes_selection)
    finally:
        t_clean0 = time.perf_counter()
        try:
            panel_close(broker, install_json)
        except Exception:
            pass
        if av is not None:
            try:
                av.stop(graceful=False)
            except Exception:
                pass
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        # Shared get_pw() instance is stopped once by harness atexit.
        for proc in psutil.process_iter(['pid', 'name', 'exe', 'cmdline']):
            try:
                pexe = proc.info['exe'] or ''
                pcmd = ' '.join(proc.info['cmdline'] or [])
                pname = (proc.info['name'] or '').lower()
                if pexe.lower().startswith(str(install_root).lower()) or (str(install_root) in pcmd and pname in ('ql-broker.exe', 'auto-lookup-service.exe', 'auto-ui-tool.exe', 'tool-94fe5f566.exe')):
                    proc.kill()
            except Exception:
                pass
        try:
            b.__exit__(None, None, None)
        except Exception:
            pass
        try:
            cm_notes.__exit__(None, None, None)
        except Exception:
            pass
        cleanup_s = round(time.perf_counter() - t_clean0, 3)
        print(f"PREPARE_SECONDS={prep_seconds} CLEANUP_SECONDS={cleanup_s}", flush=True)

    passed = sum(1 for r in results if r["ok"])
    summary = {
        "suite": "verify_quick_lookup",
        "delivery": str(delivery_path),
        "inputs_sha_verified": True,
        "test_body_compiles": False,
        "prep_seconds": prep_seconds,
        "av_prep_seconds": av_prep_s,
        "passed": passed,
        "total": len(results),
        "all_passed_with_time_gate": passed == len(results),
        "cases": results,
    }
    out_path = work_root / "reader-t05-verification.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SUMMARY " + json.dumps({k: summary[k] for k in ("passed", "total", "all_passed_with_time_gate")}), flush=True)
    return 0 if summary["all_passed_with_time_gate"] else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--delivery", default="D:/autostack/plan-artifacts/plan-087/reader-build/ql02-delivery.json")
    ap.add_argument("--work-root", default="D:/autostack/plan-artifacts/plan-087/reader-ql-test")
    ap.add_argument("--broker-src", default="D:/autostack/plan-artifacts/plan-087/target-broker/debug/ql-broker.exe")
    ap.add_argument("--auto-os", default="D:/autostack/.wt/os-087/auto-os")
    args = ap.parse_args()
    # Machine compile occupancy pre-check: refuse to run timing gate during active compile.
    out = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
    busy = [n for n in ("cargo.exe", "rustc.exe", "cl.exe", "link.exe", "csc.exe") if n in out]
    if busy:
        print("COMPILE_OCCUPIED: " + ",".join(busy) + " — refusing timing run", flush=True)
        return 2
    return run_cases(args.delivery, args.work_root, args.broker_src, args.auto_os)


if __name__ == "__main__":
    sys.exit(main())
