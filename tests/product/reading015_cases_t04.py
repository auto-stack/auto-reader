"""READER-015 T-04 case bodies (V-05b/c, V-06a/b). Prebuilt inputs only."""
from pathlib import Path
import time

from playwright.sync_api import sync_playwright

from reading015_harness import AVSession, StaticUI, compact, sha_file, kill_browser_fast
from reading015_cases_t02 import make_env_backend
from reading015_cases_t03 import open_shell_page, get_pw


def dual_surface_url(base, p1, p2):
    u = f"{base}/api/reader/asset/dual-host.html?session={p1['session_id']}"
    u += f"&p1_sid={p1['session_id']}&p1_kind={p1['kind']}&p1_doc={p1['book_id']}&p1_hash={p1['hash']}"
    u += f"&p2_sid={p2['session_id']}&p2_kind={p2['kind']}&p2_doc={p2['book_id']}&p2_hash={p2['hash']}"
    return u


def open_dual_page(env, b, p1, p2, url=None):
    inputs = env.inputs.data
    url = url or dual_surface_url(b.base, p1, p2)
    if env.profile == "vm":
        from reading015_harness import vm_open_url
        page, av = vm_open_url(inputs, b, url, ready="dual")
        page.set_default_timeout(3000)
        return page, lambda: av.stop(graceful=False), av
    pw = get_pw()
    browser = pw.chromium.launch(executable_path=inputs["chrome"]["path"], headless=True,
                                args=["--disable-gpu", "--no-proxy-server", "--disable-background-networking"])
    page = browser.new_page(viewport={"width": 1200, "height": 800})
    page.set_default_timeout(3000)
    page.goto(url, wait_until="commit", timeout=8000)
    def close():
        kill_browser_fast(browser)
    return page, close, None


def child_epub_frame(page, bid):
    frag = f"native-host.html?doc={bid}"
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        for f in page.frames:
            if frag in f.url:
                try:
                    if f.evaluate("() => !!(window.__reader && window.__reader.view)"):
                        return f
                except Exception:
                    pass
        page.wait_for_timeout(60)
    raise AssertionError("child EPUB frame ready not found: " + bid)


def child_pdf_frame(page, bid):
    frag = f"pdf-host.html?session="
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        for f in page.frames:
            if frag in f.url:
                try:
                    if f.evaluate("(bid) => document.body.dataset.page && location.href.includes(bid) || (document.body.dataset.page && document.querySelector('body[data-page]') != null)", bid):
                        return f
                except Exception:
                    pass
        page.wait_for_timeout(60)
    raise AssertionError("child PDF frame ready not found: " + bid)


def write_epub_progress(b, bid, chapter):
    payload = compact({"book_id": bid, "chapter_number": chapter, "paragraph_index": -1,
                       "para_hash": f"sig1:{chapter}:0", "font_size": "medium", "line_height": "comfy", "updated_at": 0})
    r = b.post("/api/library/progress", book_id=bid, payload=payload, para_text="")
    return r


def case_V_05b(env):
    b = make_env_backend(env, ["epub_a", "epub_b"])
    bks = env.inputs.data["books"]
    a, c = bks["epub_a"], bks["epub_b"]
    p1r = b.post("/api/reader/pane/open", pane_id="p1", book_id=a["book_id"], source_hash=a["source_hash"], engine="")
    p2r = b.post("/api/reader/pane/open", pane_id="p2", book_id=c["book_id"], source_hash=c["source_hash"], engine="")
    assert p1r.get("ok") and p2r.get("ok"), (p1r, p2r)
    p1 = {"session_id": p1r["session_id"], "kind": "epub", "book_id": a["book_id"], "hash": a["source_hash"], "epoch": p1r["epoch"]}
    p2 = {"session_id": p2r["session_id"], "kind": "epub", "book_id": c["book_id"], "hash": c["source_hash"], "epoch": p2r["epoch"]}

    # Independent per-pane position receipts and per-book drafts on service.
    ev1 = b.post("/api/reader/pane/event", session_id=p1["session_id"], epoch=p1["epoch"], event_seq=1, kind="position", payload='{"section":0}')
    ev2 = b.post("/api/reader/pane/event", session_id=p2["session_id"], epoch=p2["epoch"], event_seq=1, kind="position", payload='{"section":0}')
    assert ev1.get("ok") and ev2.get("ok"), (ev1, ev2)
    dk1 = f"fpdraft|local|reader|epub:{a['book_id']}|case-v05b"
    dk2 = f"fpdraft|local|reader|epub:{c['book_id']}|case-v05b"
    assert b.post("/api/fp/draft/put", draft_key=dk1, text="甲书独立草稿-山居", state="dirty", op="op-a-1", base_rev=0, input_ver=1).get("ok")
    assert b.post("/api/fp/draft/put", draft_key=dk2, text="乙书独立草稿-论语", state="dirty", op="op-b-1", base_rev=0, input_ver=1).get("ok")
    d1 = b.post("/api/fp/draft/get", draft_key=dk1)
    d2 = b.post("/api/fp/draft/get", draft_key=dk2)
    assert d1.get("text") == "甲书独立草稿-山居" and d2.get("text") == "乙书独立草稿-论语", (d1, d2)
    env.clock.mark_setup_done()

    page, close_fn, av = open_dual_page(env, b, p1, p2)
    env.on_cleanup(lambda: close_fn())

    # Wait for both child EPUB readers to mount.
    page.wait_for_function("""() => {
        if (!window.__dual) return false
        const r1 = window.__dual.childReader('p1'), r2 = window.__dual.childReader('p2')
        return !!(r1 && r1.view && r2 && r2.view)
    }""", timeout=7000)
    page.wait_for_function("() => window.__dual.state.panes.p1.section >= 0 && window.__dual.state.panes.p2.section >= 0", timeout=4000)

    init = page.evaluate("""() => ({
        s1: window.__dual.state.panes.p1.sessionId,
        s2: window.__dual.state.panes.p2.sessionId,
        bid1: window.__dual.state.panes.p1.bookId,
        bid2: window.__dual.state.panes.p2.bookId,
        link: window.__dual.state.link,
    })""")
    assert init["s1"] == p1["session_id"] and init["s2"] == p2["session_id"], init
    assert init["bid1"] == a["book_id"] and init["bid2"] == c["book_id"] and init["link"] is False, init

    f1 = child_epub_frame(page, a["book_id"])
    f2 = child_epub_frame(page, c["book_id"])
    # Distinct real text from two books rendered in two child surfaces.
    txt1 = f1.evaluate("() => { const cs = window.__reader.view.renderer.getContents(); return cs.length && cs[0].doc.body ? cs[0].doc.body.textContent.slice(0, 120) : '' }")
    txt2 = f2.evaluate("() => { const cs = window.__reader.view.renderer.getContents(); return cs.length && cs[0].doc.body ? cs[0].doc.body.textContent.slice(0, 120) : '' }")
    assert txt1 and txt2 and txt1 != txt2, (txt1[:60], txt2[:60])

    # Focus / active pane switching via real click on pane 2 tab and pane bar.
    page.locator('[data-dual-tab="p2"]').click()
    assert page.evaluate("() => window.__dual.state.activePane") == "p2"
    page.locator('[data-dual-tab="p1"]').click()
    assert page.evaluate("() => window.__dual.state.activePane") == "p1"

    # Explicit link: enable link, move active p1 to section 2 (index 1) -> one round only, no echo.
    tgt_info = page.evaluate("""async () => {
        const d = window.__dual
        d.setLink(true)
        d.setActive('p1')
        const cur = d.state.panes.p1.section
        const nsec = d.childReader('p1').book.sections.length
        let target = cur === 1 ? 0 : 1
        if (target >= nsec) target = 0
        if (target === cur && nsec > 1) target = (cur + 1) % nsec
        await d.childReader('p1').view.goTo(target)
        return {cur, target, nsec}
    }""")
    page.wait_for_function(f"() => window.__dual.state.panes.p1.section === {tgt_info['target']} && window.__dual.state.linkRounds >= 1", timeout=6000)
    page.wait_for_timeout(450)
    mid_later = page.evaluate("() => ({rounds: window.__dual.state.linkRounds, p1sec: window.__dual.state.panes.p1.section, p2sec: window.__dual.state.panes.p2.section, active: window.__dual.state.activePane})")
    page.evaluate(f"""async () => {{
        window.__dual.setLink(false)
        await window.__dual.childReader('p1').view.goTo({tgt_info['cur']})
    }}""")
    page.wait_for_function(f"() => window.__dual.state.panes.p1.section === {tgt_info['cur']}", timeout=3000)
    link_res = {"later": mid_later, "offSec": page.evaluate("() => window.__dual.state.panes.p1.section"), "cur": tgt_info["cur"]}
    assert link_res["later"]["rounds"] == 1, link_res
    assert link_res["later"]["p1sec"] == tgt_info["target"] and link_res["offSec"] == tgt_info["cur"], link_res
    env.clock.measure("link_single_round", link_res)

    # Narrow viewport: only active pane visible, tab switches visible pane; wide restores both.
    page.set_viewport_size({"width": 480, "height": 900})
    page.evaluate("() => window.__dual.layout()")
    narrow1 = page.evaluate("""() => ({
        narrow: document.body.dataset.narrow,
        p1: document.getElementById('pane-p1').style.display,
        p2: document.getElementById('pane-p2').style.display,
    })""")
    assert narrow1["narrow"] == "1", narrow1
    page.locator('[data-dual-tab="p2"]').click()
    narrow2 = page.evaluate("""() => ({
        active: window.__dual.state.activePane,
        p1: document.getElementById('pane-p1').style.display,
        p2: document.getElementById('pane-p2').style.display,
    })""")
    assert narrow2["active"] == "p2" and narrow2["p1"] == "none" and narrow2["p2"] == "flex", narrow2
    page.set_viewport_size({"width": 1200, "height": 800})
    page.evaluate("() => window.__dual.layout()")
    wide = page.evaluate("""() => [document.getElementById('pane-p1').style.display, document.getElementById('pane-p2').style.display]""")
    assert wide == ["flex", "flex"], wide

    # Manual locate positive + invalid out-of-range negative (EPUB pane, real button click).
    page.evaluate("() => { window.__dual.setActive('p1'); document.getElementById('locateBar').style.display = 'flex' }")
    page.locator("#locateCh").fill("2")
    page.locator("#locateGo").click()
    page.wait_for_function("() => window.__dual.state.panes.p1.section === 1 && window.__dual.state.lastManual && window.__dual.state.lastManual.ok === true", timeout=3000)
    bar_hidden_ok = page.evaluate("() => document.getElementById('locateBar').style.display === 'none'")
    assert bar_hidden_ok
    page.evaluate("() => { document.getElementById('locateBar').style.display = 'flex' }")
    page.locator("#locateCh").fill("999")
    page.locator("#locateGo").click()
    page.wait_for_function("() => window.__dual.state.lastManual && window.__dual.state.lastManual.ok === false", timeout=2000)
    bar_kept_bad = page.evaluate("() => document.getElementById('locateBar').style.display !== 'none'")
    assert bar_kept_bad and page.evaluate("() => window.__dual.state.panes.p1.section === 1")
    env.clock.measure("epub_manual_locate", {"positive_hidden": bar_hidden_ok, "negative_kept_visible": bar_kept_bad})

    # Independent service positions + drafts re-read after UI activity.
    ps1 = b.req("/api/library/progress?book_id=" + a["book_id"])[1]
    prA = write_epub_progress(b, a["book_id"], 2)
    prB = write_epub_progress(b, c["book_id"], 1)
    env.clock.measure("progress_write_resp", {"a": prA, "b": prB})
    ga = b.req("/api/library/progress?book_id=" + a["book_id"])[1]
    gc = b.req("/api/library/progress?book_id=" + c["book_id"])[1]
    assert prA.get("ok") is True and prB.get("ok") is True, (prA, prB)
    assert isinstance(ga, dict) and ga.get("chapter_number") == 2 and gc.get("chapter_number") == 1, (ga, gc)
    # Pane state remains two independent active sessions with distinct books.
    st = b.req("/api/reader/pane/state")[1]
    active = st["state"]["active"]
    assert len(active) == 2 and {x["book_id"] for x in active} == {a["book_id"], c["book_id"]}, st
    d1_end = b.post("/api/fp/draft/get", draft_key=dk1)
    d2_end = b.post("/api/fp/draft/get", draft_key=dk2)
    assert d1_end.get("text") == "甲书独立草稿-山居" and d2_end.get("text") == "乙书独立草稿-论语"
    env.clock.mark_body_done()


def case_V_05c(env):
    b = make_env_backend(env, ["epub_a", "cross"])
    bks = env.inputs.data["books"]
    a, pdf = bks["epub_a"], bks["cross"]
    p1r = b.post("/api/reader/pane/open", pane_id="p1", book_id=a["book_id"], source_hash=a["source_hash"], engine="")
    p2r = b.post("/api/reader/pane/open", pane_id="p2", book_id=pdf["book_id"], source_hash=pdf["source_hash"], engine="")
    assert p1r.get("ok") and p2r.get("ok"), (p1r, p2r)
    p1 = {"session_id": p1r["session_id"], "kind": "epub", "book_id": a["book_id"], "hash": a["source_hash"], "epoch": p1r["epoch"]}
    p2 = {"session_id": p2r["session_id"], "kind": "pdf", "book_id": pdf["book_id"], "hash": pdf["source_hash"], "epoch": p2r["epoch"]}
    env.clock.mark_setup_done()

    page, close_fn, av = open_dual_page(env, b, p1, p2)
    env.on_cleanup(lambda: close_fn())
    page.wait_for_function("() => !!(window.__dual && window.__dual.childReader('p1') && window.__dual.childReader('p1').view)", timeout=7000)
    f_pdf = None
    deadline = time.monotonic() + 6
    while time.monotonic() < deadline:
        for f in page.frames:
            if "pdf-host.html" in f.url:
                try:
                    if f.evaluate("() => !!(document.body.dataset.page)"):
                        f_pdf = f
                        break
                except Exception:
                    pass
        if f_pdf:
            break
        page.wait_for_timeout(60)
    assert f_pdf is not None, "PDF child frame did not reach data-page ready"

    # PDF page navigation in right pane only affects PDF document; EPUB child unaffected.
    s_epub_before = page.evaluate("() => window.__dual.childReader('p1').sessionId")
    f_pdf.locator("#next").click()
    page.wait_for_function("() => window.__dual.state.panes.p2.page === 2", timeout=3000)
    pg = page.evaluate("() => ({p1page: window.__dual.state.panes.p1.page, p2page: window.__dual.state.panes.p2.page, activeEpubSid: window.__dual.childReader('p1').sessionId})")
    assert pg["p2page"] == 2 and pg["activeEpubSid"] == s_epub_before, pg

    # Inject valid receipt then old event_seq / old epoch / forged session receipts.
    ok_ev = b.post("/api/reader/pane/event", session_id=p1["session_id"], epoch=p1["epoch"], event_seq=20, kind="position", payload='{"index":0}')
    old_seq = b.post("/api/reader/pane/event", session_id=p1["session_id"], epoch=p1["epoch"], event_seq=19, kind="position", payload='{"index":1}')
    bad_ep = b.post("/api/reader/pane/event", session_id=p1["session_id"], epoch=p1["epoch"] - 1, event_seq=21, kind="position", payload='{"index":1}')
    assert ok_ev.get("ok") and old_seq.get("error") == "stale_session_or_seq" and bad_ep.get("error") == "stale_session_or_seq", (ok_ev, old_seq, bad_ep)

    # Reopen p1 (new session, higher epoch): old session events/commands rejected, old child surface auto-disposes.
    r1b = b.post("/api/reader/pane/open", pane_id="p1", book_id=a["book_id"], source_hash=a["source_hash"], engine="")
    assert r1b.get("ok") and r1b["epoch"] > p1["epoch"] and r1b["session_id"] != p1["session_id"], r1b
    stale_ev = b.post("/api/reader/pane/event", session_id=p1["session_id"], epoch=p1["epoch"], event_seq=99, kind="position", payload='{}')
    assert stale_ev.get("error") == "stale_session_or_seq", stale_ev
    # Old child EPUB surface's poll receives active:false -> disposed true and timers zero.
    page.wait_for_function("""() => {
        try {
            const w = window.__dual.childFrame('p1').contentWindow
            return !!(w.__reader && w.__reader.disposed && w.__reader.focus.activeTimers === 0)
        } catch (e) { return false }
    }""", timeout=4000)

    # Reload p1 iframe onto r1b session so the disposed old EPUB surface stops periodic showManualLocate in readChildPos.
    page.evaluate("""(info) => {
        window.__dual.state.panes.p1.sessionId = info.sid
        document.getElementById('frame-p1').src = '/api/reader/asset/native-host.html?doc=' + encodeURIComponent(info.doc) + '&session=' + encodeURIComponent(info.sid) + '&hash=' + encodeURIComponent(info.hash)
    }""", {"doc": a["book_id"], "sid": r1b["session_id"], "hash": a["source_hash"]})
    page.wait_for_function("() => { const r = window.__dual.childReader('p1'); return !!(r && r.view && !r.disposed) }", timeout=5000)

    # F-01 permanent regression: PDF manual locate via real button moves PDF to page 3 and hides bar on success;
    # out-of-range page keeps bar visible with failure status and leaves page unchanged.
    page.evaluate("() => { window.__dual.setActive('p2'); document.getElementById('locateBar').style.display = 'flex' }")
    page.locator("#locateCh").fill("3")
    page.locator("#locateGo").click()
    page.wait_for_function("() => window.__dual.state.panes.p2.page === 3 && window.__dual.state.lastManual && window.__dual.state.lastManual.ok === true", timeout=3000)
    pdf_bar_hidden = page.evaluate("() => document.getElementById('locateBar').style.display === 'none'")
    assert pdf_bar_hidden
    page.evaluate("() => { document.getElementById('locateBar').style.display = 'flex' }")
    page.locator("#locateCh").fill("999")
    page.locator("#locateGo").click()
    page.wait_for_function("() => window.__dual.state.lastManual && window.__dual.state.lastManual.ok === false", timeout=2000)
    pdf_bad_kept = page.evaluate("() => document.getElementById('locateBar').style.display !== 'none'")
    assert pdf_bad_kept and page.evaluate("() => window.__dual.state.panes.p2.page === 3")
    env.clock.measure("pdf_manual_locate", {"target_page": 3, "positive_hidden": pdf_bar_hidden, "negative_kept_visible": pdf_bad_kept})

    b.post("/api/reader/pane/close", session_id=p2["session_id"])
    # PDF cold restart position recovery: open fresh PDF session and resume saved page 3 (moved from 2 by manual locate above).
    pdf_cold = b.post("/api/reader/pdf/open", book_id=pdf["book_id"], source_hash=pdf["source_hash"])
    assert pdf_cold.get("ok"), pdf_cold
    cold_url = f"{b.base}/api/reader/asset/pdf-host.html?session={pdf_cold['session_id']}"
    # Reload only the PDF child iframe (keeps outer dual-host and EPUB child untouched).
    page.locator("#frame-p2").evaluate("(el, u) => { el.src = u }", cold_url)
    deadline_cold = time.monotonic() + 5.0
    resumed_ok = False
    while time.monotonic() < deadline_cold:
        for fr in page.frames:
            if pdf_cold["session_id"] in fr.url:
                try:
                    if fr.evaluate("() => document.body.dataset.page === '3'"):
                        resumed_ok = True
                        break
                except Exception:
                    pass
        if resumed_ok:
            break
        page.wait_for_timeout(60)
    assert resumed_ok, "cold PDF child did not resume page 3"
    env.clock.measure("pdf_cold_resumed_page", page.evaluate("() => document.body.dataset.page"))
    env.clock.mark_body_done()


def case_V_06a(env):
    b = make_env_backend(env, ["epub_a", "epub_b"])
    bks = env.inputs.data["books"]
    bid_a, bid_b = bks["epub_a"]["book_id"], bks["epub_b"]["book_id"]
    s1 = "rs-stat-s1"
    s2 = "rs-stat-s2"

    def ev(sid, seq, kind, bid, day, mod, mono):
        r = b.post("/api/reader/stats/event", session_id=sid, event_seq=seq, kind=kind, book_id=bid, day=day, mod_ms=mod, mono_ms=mono)
        assert isinstance(r, dict) and r.get("ok"), (seq, kind, r)
        return r

    def snap():
        return b.req("/api/reader/stats/query?book_id=")[1]

    # Sequence of clocked events with exact expected per-day/per-book ms totals.
    # S1 baseline at 23:59:55.000 on 2026-12-22 (mod=86395000).
    ev(s1, 1, "active", bid_a, "2026-12-22", 86395000, 100000)
    r = ev(s1, 2, "tick", bid_a, "2026-12-22", 86398000, 103000)  # +3000 on day22
    assert r["added_ms"] == 3000, r
    dup = b.post("/api/reader/stats/event", session_id=s1, event_seq=2, kind="tick", book_id=bid_a, day="2026-12-22", mod_ms=86398500, mono_ms=103500)
    assert dup.get("duplicate") is True and dup.get("added_ms") == 0, dup
    env.clock.mark_setup_done()

    # Cross midnight: 23:59:58 -> 00:00:05 (7s total): 2s on day22, 5s on day23.
    r = ev(s1, 3, "tick", bid_a, "2026-12-23", 5000, 110000)
    assert r["added_ms"] == 7000, r
    v = snap()
    by_day = {d["date"]: d for d in v["days"]}
    assert by_day["2026-12-22"]["ms"] == 5000 and by_day["2026-12-23"]["ms"] == 5000, v

    # Idle at 00:00:08 settles 3s active time on day23 then deactivates; subsequent tick while idle adds 0.
    r = ev(s1, 4, "idle", bid_a, "2026-12-23", 8000, 113000)
    assert r["added_ms"] == 3000, r
    r = ev(s1, 5, "tick", bid_a, "2026-12-23", 20000, 125000)
    # Note: our backend sets new_active for kind=='tick'; check recorded idle semantics:
    # If s_active was false before seq5, added_ms must be 0 regardless of new_active flag.
    assert r["added_ms"] == 0, r

    # Switch active pane to S2 on book B: S1 deactivated, S2 baseline, single active session invariant.
    r = ev(s2, 1, "active", bid_b, "2026-12-23", 30000, 140000)
    assert r["added_ms"] == 0, r
    v = snap()
    assert v["active_sessions"] == 1, v

    # S1 tick while S2 active: S1 was inactive so first tick adds 0 and steals active (S2 deactivated).
    r = ev(s1, 6, "tick", bid_a, "2026-12-23", 40000, 150000)
    assert r["added_ms"] == 0, r
    v = snap()
    assert v["active_sessions"] == 1, v

    # S1 now continuously active: +4s on book A, then wall-clock jump (wall 1s vs mono 6s -> min 1s), then 90s capped 30s.
    r = ev(s1, 7, "tick", bid_a, "2026-12-23", 44000, 154000)
    assert r["added_ms"] == 4000, r
    r = ev(s1, 8, "tick", bid_a, "2026-12-23", 45000, 160000)
    assert r["added_ms"] == 1000, r
    r = ev(s1, 9, "tick", bid_a, "2026-12-23", 135000, 250000)
    assert r["added_ms"] == 30000, r

    # Non-monotonic clock rejected while S1 active and leaves totals unchanged (does not consume seq).
    before = b.req("/api/reader/stats/query?book_id=")[1]
    st, bad = b.req("/api/reader/stats/event", body={"session_id": s1, "event_seq": 10, "kind": "tick", "book_id": bid_a, "day": "2026-12-23", "mod_ms": 140000, "mono_ms": 240000})
    assert bad.get("ok") is False and bad.get("error") == "non_monotonic_clock", bad
    assert b.req("/api/reader/stats/query?book_id=")[1]["total_ms"] == before["total_ms"]

    # Stop S1 settles final 1s active interval and sets active_sessions to 0.
    r = ev(s1, 10, "stop", bid_a, "2026-12-23", 136000, 251000)
    assert r["added_ms"] == 1000, r
    v = snap()
    assert v["active_sessions"] == 0, v
    after = b.req("/api/reader/stats/query?book_id=")[1]

    # Exact day-by-day and per-book reconciliation against precomputed oracle.
    days = {d["date"]: d for d in after["days"]}
    # Day22 A = 3000 (seq2) + 2000 (seq3 cross-midnight old part) = 5000.
    # Day23 A = 5000 (seq3 new) + 3000 (seq4 idle settle) + 4000 (seq7) + 1000 (seq8) + 30000 (seq9) + 1000 (seq10 stop settle) = 44000.
    # Day23 B = 0 (S2 never had an active window with an advancing tick).
    d22_a = sum(x["ms"] for x in days["2026-12-22"]["books"] if x["book_id"] == bid_a)
    d23_a = sum(x["ms"] for x in days["2026-12-23"]["books"] if x["book_id"] == bid_a)
    d23_b = sum(x["ms"] for x in days["2026-12-23"]["books"] if x["book_id"] == bid_b)
    env.clock.measure("day_book_ms", {"d22_a": d22_a, "d23_a": d23_a, "d23_b": d23_b})
    assert days["2026-12-22"]["ms"] == 5000 and d22_a == 5000, days
    assert days["2026-12-23"]["ms"] == 44000 and d23_a == 44000 and d23_b == 0, days

    # Filter by book_id.
    va = b.req("/api/reader/stats/query?book_id=" + bid_a)[1]
    assert va["total_ms"] == 49000, va
    vb = b.req("/api/reader/stats/query?book_id=" + bid_b)[1]
    assert vb["total_ms"] == 0, vb

    # Corrupted stats file reported explicitly (never silently zeroed or fake).
    sp = Path(b.data_root) / "reading-stats.json"
    orig = sp.read_text(encoding="utf-8")
    sp.write_text("{corrupt", encoding="utf-8")
    st_c, rc = b.req("/api/reader/stats/query?book_id=")
    assert isinstance(rc, dict) and rc.get("ok") is False and rc.get("error") == "stats_corrupt", rc
    sp.write_text(orig, encoding="utf-8")
    env.clock.mark_body_done()


def case_V_06b(env):
    b = make_env_backend(env, ["epub_a", "epub_b"])
    bks = env.inputs.data["books"]
    bid_a, bid_b = bks["epub_a"]["book_id"], bks["epub_b"]["book_id"]

    # Baseline book/progress/annotations hashes & original file bytes before any stats action.
    orig_hashes = {bid: sha_file(env.inputs.data["fixtures"][k]["path"]) for k, bid in (("epub_a", bid_a), ("epub_b", bid_b))}
    before_prog_a = compact(b.req("/api/library/progress?book_id=" + bid_a)[1])
    before_prog_b = compact(b.req("/api/library/progress?book_id=" + bid_b)[1])
    before_ann_a = compact(b.req("/api/library/annotations?book_id=" + bid_a)[1])
    lib_json_path = Path(b.data_root) / "library.json"
    lib_sha_before = sha_file(lib_json_path)

    # Seed stats: day1 A=15s, day1 B=8s, day2 A=5s -> total 28s.
    seq = 0
    for day, bid, secs in (("2026-12-22", bid_a, 15), ("2026-12-22", bid_b, 8), ("2026-12-23", bid_a, 5)):
        mono0 = 1000000 + seq * 100000
        b.post("/api/reader/stats/event", session_id="rs-ui-s" + str(seq), event_seq=1, kind="active", book_id=bid, day=day, mod_ms=36000000, mono_ms=mono0)
        r = b.post("/api/reader/stats/event", session_id="rs-ui-s" + str(seq), event_seq=2, kind="tick", book_id=bid, day=day, mod_ms=36000000 + secs * 1000, mono_ms=mono0 + secs * 1000)
        assert r.get("ok") and r.get("added_ms") == secs * 1000, r
        b.post("/api/reader/stats/event", session_id="rs-ui-s" + str(seq), event_seq=3, kind="stop", book_id=bid, day=day, mod_ms=36000000 + secs * 1000, mono_ms=mono0 + secs * 1000)
        seq += 1
    v0 = b.req("/api/reader/stats/query?book_id=")[1]
    assert v0["total_ms"] == 28000, v0
    env.clock.mark_setup_done()

    if env.profile == "vue":
        shell_url, browser, close_shell = open_shell_page(env, b)
        env.on_cleanup(close_shell)
        sp = browser.new_page(viewport={"width": 1200, "height": 800})
        sp.set_default_timeout(3000)
        sp.goto(shell_url + "/#/", wait_until="domcontentloaded", timeout=6000)
        sp.get_by_role("button", name="阅读统计").wait_for(timeout=3000)
        sp.get_by_role("button", name="阅读统计").click()
        sp.get_by_text("累计 28 秒").wait_for(timeout=3000)
        assert "2026-12-22：23 秒" in sp.inner_text("body") and "2026-12-23：5 秒" in sp.inner_text("body")
        body_txt = sp.inner_text("body")
        assert bid_a in body_txt and bid_b in body_txt, "per-book breakdown missing book ids"

        # Filter to nonexistent book -> empty day message.
        sp.locator("input").last.fill("no-such-book")
        sp.get_by_role("button", name="按书查看").click()
        sp.get_by_text("暂无有效阅读时长（空日 0 秒）").wait_for(timeout=2000)
        sp.locator("input").last.fill("")
        sp.get_by_role("button", name="按书查看").click()
        sp.get_by_text("累计 28 秒").wait_for(timeout=2000)

        # Cancel clear first -> data intact; then confirm clear -> zeroed.
        sp.get_by_role("button", name="清除统计记录").click()
        sp.get_by_text("确认清除阅读统计？").wait_for(timeout=2000)
        sp.get_by_role("button", name="取消清除").click()
        assert b.req("/api/reader/stats/query?book_id=")[1]["total_ms"] == 28000
        sp.get_by_role("button", name="清除统计记录").click()
        sp.get_by_role("button", name="确认清除").click()
        sp.get_by_text("累计 0 秒").wait_for(timeout=3000)
        env.clock.measure("stats_ui_cancel_then_confirm", "PASS")
    else:
        # Service-level cancel/confirm-equivalent contract: confirm=false rejected without change; confirm=true clears.
        no_c = b.post("/api/reader/stats/clear", scope="all", book_id="", confirm=False)
        assert no_c.get("ok") is False and no_c.get("error") == "confirm_required", no_c
        assert b.req("/api/reader/stats/query?book_id=")[1]["total_ms"] == 28000
        yes_c = b.post("/api/reader/stats/clear", scope="all", book_id="", confirm=True)
        assert yes_c.get("ok") and b.req("/api/reader/stats/query?book_id=")[1]["total_ms"] == 0, yes_c
        env.clock.measure("stats_clear_contract_vm", "PASS")

    # Invariants after clear: books, source hashes, progress, annotations, library catalog unchanged.
    assert sha_file(lib_json_path) == lib_sha_before, "library.json changed by stats clear"
    for k, bid in (("epub_a", bid_a), ("epub_b", bid_b)):
        rec = b.req("/api/library/books/" + bid)[1]
        assert rec.get("source_hash") == bks[k]["source_hash"], rec.get("source_hash")
        assert sha_file(env.inputs.data["fixtures"][k]["path"]) == orig_hashes[bid], "original fixture hash changed"
    assert compact(b.req("/api/library/progress?book_id=" + bid_a)[1]) == before_prog_a
    assert compact(b.req("/api/library/progress?book_id=" + bid_b)[1]) == before_prog_b
    assert compact(b.req("/api/library/annotations?book_id=" + bid_a)[1]) == before_ann_a

    # Live production heartbeat on real visible surface accumulates time and stop ends active session.
    pane_r = b.post("/api/reader/pane/open", pane_id="p1", book_id=bid_a, source_hash=bks["epub_a"]["source_hash"], engine="")
    assert pane_r.get("ok"), pane_r
    url = f"{b.base}/api/reader/asset/native-host.html?doc={bid_a}&session={pane_r['session_id']}&hash={bks['epub_a']['source_hash']}"
    if env.profile == "vue":
        pw = get_pw()
        br = pw.chromium.launch(executable_path=env.inputs["chrome"]["path"], headless=True, args=["--disable-gpu", "--no-proxy-server"])
        hp = br.new_page()
        hp.goto(url, wait_until="commit", timeout=6000)
        hp.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=5000)
        hp.wait_for_function("() => (window.__reader.statsSeq || 0) >= 2", timeout=3000)
        hp.wait_for_timeout(150)
        live = b.req("/api/reader/stats/query?book_id=" + bid_a)[1]
        env.clock.measure("live_heartbeat", {"total_ms": live["total_ms"], "active": live["active_sessions"]})
        b.post("/api/reader/pane/close", session_id=pane_r["session_id"])
        hp.wait_for_function("() => window.__reader.disposed === true", timeout=3000)
        kill_browser_fast(br)
    else:
        from reading015_harness import vm_open_url
        hp_page, av = vm_open_url(env.inputs, b, url, ready="epub")
        hp_page.wait_for_function("() => (window.__reader.statsSeq || 0) >= 2", timeout=3000)
        hp_page.wait_for_timeout(150)
        live = b.req("/api/reader/stats/query?book_id=" + bid_a)[1]
        env.clock.measure("live_heartbeat", {"total_ms": live["total_ms"], "active": live["active_sessions"]})
        b.post("/api/reader/pane/close", session_id=pane_r["session_id"])
        hp_page.wait_for_function("() => window.__reader.disposed === true", timeout=3000)
        av.stop(graceful=False)
    assert live["total_ms"] > 0 and live["active_sessions"] >= 1, live
    after_stop = b.req("/api/reader/stats/query?book_id=" + bid_a)[1]
    assert after_stop["active_sessions"] == 0, after_stop
    env.clock.mark_body_done()


T04_CASES = {
    "V-05b": case_V_05b,
    "V-05c": case_V_05c,
    "V-06a": case_V_06a,
    "V-06b": case_V_06b,
}
