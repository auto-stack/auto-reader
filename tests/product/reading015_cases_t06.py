"""READER-015 T-06 case bodies (V-08a/b/c). Prebuilt inputs only."""
from pathlib import Path
import json
import time
from urllib.request import urlopen
from urllib.error import HTTPError

from reading015_cases_t02 import make_env_backend, set_prefs, push_prefs_and_wait, open_epub_ui
from reading015_cases_t03 import open_surface_direct


def http_status(url):
    try:
        with urlopen(url, timeout=5) as r:
            return r.status
    except HTTPError as e:
        return e.code


def case_V_08a(env):
    b = make_env_backend(env, ["epub_a"])
    bk = env.inputs.data["books"]["epub_a"]
    page, close_fn, sid, epoch, av = open_surface_direct(env, b, bk["book_id"], bk["source_hash"], pane=True)
    env.on_cleanup(close_fn)
    shots = Path(env.work) / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    # Ensure section text + rich buttons attached.
    page.wait_for_function("() => window.__reader.rich && window.__reader.rich.state && window.__reader.view.renderer.getContents().length > 0", timeout=4000)
    env.clock.mark_setup_done()

    results = {}
    for vw, vh, label in ((1200, 800, "wide1200"), (480, 900, "narrow480"), (375, 812, "min375")):
        page.set_viewport_size({"width": vw, "height": vh})
        page.wait_for_timeout(120)
        # Dark paper/ink variant on wide & narrow; light on min375.
        merged = {"font_size": 24 if vw >= 480 else 20}
        if label != "min375":
            merged.update({"paper_color": "#1E2422", "ink_color": "#E8E4D8"})
        else:
            merged.update({"paper_color": "", "ink_color": ""})
        push_prefs_and_wait(page, merged, None)
        page.evaluate("() => window.__reader.rich.openTableAt(0, 0)")
        page.locator("[data-ar-table-modal='1']").wait_for(state="visible", timeout=2000)
        # Scroll table to last column via real button and verify status text.
        page.locator("[data-ar-table-right='1']").click()
        box = page.evaluate("""() => {
            const m = document.querySelector('[data-ar-table-modal="1"]')
            const r = m.getBoundingClientRect()
            const sc = document.querySelector('[data-ar-table-scroll="1"]')
            const rows = m.querySelectorAll('tr')
            const lastRow = rows[rows.length - 1]
            const cells = lastRow ? lastRow.querySelectorAll('th,td') : []
            const lastCell = cells[cells.length - 1]
            return {left: r.left, right: r.right, top: r.top, bottom: r.bottom,
                    vw: window.innerWidth, vh: window.innerHeight,
                    status: document.querySelector('[data-ar-table-status]').textContent,
                    scrollLeft: sc.scrollLeft, scrollW: sc.scrollWidth, clientW: sc.clientWidth,
                    lastCellText: lastCell ? lastCell.textContent : ''}
        }""")
        assert box["left"] >= -1 and box["right"] <= box["vw"] + 1 and box["top"] >= -1 and box["bottom"] <= box["vh"] + 1, (label, box)
        assert box["status"] == "已定位到末列" and box["lastCellText"], (label, box)
        page.screenshot(path=str(shots / f"{label}-table-dark.png"))

        # Close via real close button -> focus returns & modal hidden.
        page.locator("[data-ar-table-close='1']").click()
        closed = page.evaluate("() => { const m = document.querySelector('[data-ar-table-modal=\"1\"]'); return !m || m.style.display === 'none' }")
        assert closed, label

        # TOC drawer overlay geometry & aria-current + max depth.
        page.evaluate("() => window.__reader.rich.openToc()")
        page.locator("[data-ar-toc-drawer='1']").wait_for(state="visible", timeout=2000)
        toc = page.evaluate("""() => {
            const d = document.querySelector('[data-ar-toc-drawer="1"]')
            const r = d.getBoundingClientRect()
            return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, vw: innerWidth, vh: innerHeight,
                    maxDepth: d.getAttribute('data-toc-max-depth'),
                    ariaLabel: d.getAttribute('aria-label'), role: d.getAttribute('role'),
                    curCount: d.querySelectorAll('[aria-current]').length}
        }""")
        assert toc["left"] >= -1 and toc["right"] <= toc["vw"] + 1 and toc["role"] == "dialog" and toc["ariaLabel"], (label, toc)
        assert int(toc["maxDepth"]) >= 3 and toc["curCount"] >= 1, toc
        page.screenshot(path=str(shots / f"{label}-toc.png"))
        page.evaluate("() => window.__reader.rich.closeToc(true)")
        results[label] = {"table_box": [round(box["left"], 1), round(box["top"], 1), round(box["right"], 1), round(box["bottom"], 1)], "toc_max_depth": toc["maxDepth"]}

    env.clock.measure("viewports_and_overlays", results)
    env.clock.mark_body_done()


def case_V_08b(env):
    b = make_env_backend(env, ["epub_a"])
    bk = env.inputs.data["books"]["epub_a"]
    page, close_fn, sid, epoch, av = open_surface_direct(env, b, bk["book_id"], bk["source_hash"], pane=True)
    env.on_cleanup(close_fn)
    env.clock.mark_setup_done()

    # Fresh current measurements for all six W-08 leaves (never inferred from old screenshots).
    w08 = page.evaluate("""async () => {
        const f = window.__reader.focus
        const out = {}
        const press = key => {
            const seq0 = f.snapshot().navSeq
            document.dispatchEvent(new KeyboardEvent('keydown', {key, bubbles: true, cancelable: true}))
            return {lastAction: f.snapshot().lastAction, delta: f.snapshot().navSeq - seq0}
        }
        // Wide keyboard focus (1200x800 via viewport resize by caller later; here default).
        out.wideKey = press('ArrowRight')
        out.wideKeyBack = press('ArrowLeft')
        // IME composition must not navigate or toggle immersive/ruler.
        const seqBefore = f.snapshot().navSeq
        const modeBefore = f.snapshot().mode
        const immBefore = f.snapshot().immersive
        document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', isComposing: true, keyCode: 229, bubbles: true, cancelable: true}))
        document.dispatchEvent(new KeyboardEvent('keydown', {key: 'a', isComposing: true, bubbles: true, cancelable: true}))
        out.imeProtected = f.snapshot().navSeq === seqBefore && f.snapshot().mode === modeBefore && f.snapshot().immersive === immBefore
        return out
    }""")
    assert w08["wideKey"]["delta"] == 1 and w08["wideKey"]["lastAction"] == "next_page", w08
    assert w08["wideKeyBack"]["delta"] == 1 and w08["wideKeyBack"]["lastAction"] == "prev_page", w08
    assert w08["imeProtected"] is True, w08

    # Wide geometry & focus target at 1200x800; narrow geometry & keyboard at 480x900.
    page.set_viewport_size({"width": 1200, "height": 800})
    page.wait_for_timeout(100)
    wide_geo = page.evaluate("""() => {
        const host = document.getElementById('seam') || document.body
        const r = host.getBoundingClientRect()
        return {w: r.width, h: r.height, vw: innerWidth, vh: innerHeight, ok: r.width > 0 && r.height > 0 && r.width <= innerWidth + 2}
    }""")
    assert wide_geo["ok"] and wide_geo["vw"] == 1200, wide_geo

    page.set_viewport_size({"width": 480, "height": 900})
    page.wait_for_timeout(150)
    narrow = page.evaluate("""() => {
        const f = window.__reader.focus
        const seq0 = f.snapshot().navSeq
        document.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', bubbles: true, cancelable: true}))
        return {navDelta: f.snapshot().navSeq - seq0, lastAction: f.snapshot().lastAction, vw: innerWidth}
    }""")
    assert narrow["vw"] == 480 and narrow["navDelta"] == 1 and narrow["lastAction"] == "next_page", narrow

    # System accessibility: dialogs have role/aria-label, buttons have accessible text and focusable close returns.
    acc = page.evaluate("""async () => {
        const r = window.__reader.rich
        r.openTableAt(0, 0)
        await new Promise(res => setTimeout(res, 80))
        const m = document.querySelector('[data-ar-table-modal="1"]')
        const closeB = m.querySelector('[data-ar-table-close]')
        closeB.focus()
        const focusInDialog = document.activeElement === closeB
        const namedButtons = [...m.querySelectorAll('button')].every(x => (x.textContent || '').trim().length > 0)
        const r0 = m.getBoundingClientRect()
        r.closeTable(false)
        return {role: m.getAttribute('role'), aria: m.getAttribute('aria-label'), focusInDialog, namedButtons,
                fits480: r0.left >= -1 && r0.right <= innerWidth + 1, vw: innerWidth}
    }""")
    assert acc["role"] == "dialog" and acc["aria"] and acc["focusInDialog"] and acc["namedButtons"] and acc["fits480"], acc
    env.clock.measure("w08_current", {"wideGeo": wide_geo, "narrow": narrow, "acc": acc, "ime": w08["imeProtected"]})

    # Cross-check and write 009 triage current disposition (44 distinct leaves; 6 W-08 with new evidence).
    triage_path = Path(__file__).resolve().parents[2] / "docs/plans/evidence/015/009-reparent-triage.json"
    if not triage_path.is_file():
        triage_path = Path(r"D:/autostack/auto-reader/docs/plans/evidence/015/009-reparent-triage.json")
    tj = json.loads(triage_path.read_text("utf-8"))
    assert sum(f["count"] for f in tj["families"]) == 43
    w08_ids = set(tj["families"][4]["leaves"]) | {"W-08.ime-composition"}
    assert len(w08_ids) == 6
    all_leaves = []
    leaf_rows = {}
    for fam in tj["families"]:
        for lid in fam["leaves"]:
            all_leaves.append(lid)
            prev = leaf_rows.get(lid, {})
            leaf_rows[lid] = {
                "families": sorted(prev.get("families", []) + [fam["key"]]),
                "owner": fam["owner"],
                "current_status": ("pass_current_measured_015" if lid in w08_ids else "owner_retained_no_new_pass_claim"),
            }
    for lid in tj["extra_sibling_leaves"]:
        all_leaves.append(lid)
        prev = leaf_rows.get(lid, {})
        leaf_rows[lid] = {
            "families": sorted(prev.get("families", []) + ["sibling_check"]),
            "owner": prev.get("owner", "015 V-08 兄弟项复核") if lid not in w08_ids else "015 Reader 当前路径",
            "current_status": ("pass_current_measured_015" if lid in w08_ids else "owner_retained_no_new_pass_claim"),
        }
    assert len(set(all_leaves)) == 44 == tj["coverage_unique_with_siblings"], len(set(all_leaves))
    assert len(leaf_rows) == 44
    pass_count = sum(1 for v in leaf_rows.values() if v["current_status"] == "pass_current_measured_015")
    assert pass_count == 6
    out_doc = {
        "plan": "READER-015", "profile": env.profile, "generated_by": "V-08b current run",
        "counts": {"family_rows_sum": 43, "nominal_unique_009": 41, "extra_sibling_leaves": 3, "distinct_leaves_judged": 44,
                   "w08_current_pass_measured": pass_count, "overlap_note": tj["counting_note"]},
        "leaves": leaf_rows,
    }
    (Path(env.work) / "009-current-triage.json").write_text(json.dumps(out_doc, ensure_ascii=False, indent=2), encoding="utf-8")
    env.clock.measure("w08_pass_count_and_total", {"w08_pass": pass_count, "distinct": len(leaf_rows)})
    env.clock.mark_body_done()


def case_V_08c(env):
    b = make_env_backend(env, ["epub_a", "cross"])
    bks = env.inputs.data["books"]
    ep_bk, pdf_bk = bks["epub_a"], bks["cross"]
    env.clock.mark_setup_done()

    # 1. Corrupted keybindings file detected as corrupted:true + fallback defaults (not half-applied).
    kb_p = Path(b.data_root) / "keybindings.json"
    kb_p.write_text('{"version":1,"bindings":[{"action":"bogus"}]}', encoding="utf-8")
    kb = b.req("/api/reader/keybindings")[1]
    assert kb.get("corrupted") is True and kb.get("source") == "fallback" and len(kb["bindings"]) == 8, kb

    # 2. Wrong session / cross-book session file access refused.
    bad_sess = b.post("/api/reader/pdf/range", session_id="pdf-does-not-exist-015", book_id=pdf_bk["book_id"], source_hash=pdf_bk["source_hash"], op="resume", input="")
    assert bad_sess.get("error") == "wrong_session_or_source", bad_sess
    bad_pane_cmd = b.post("/api/reader/pane/command", session_id="rs-never-existed-015", op="goto", payload='{"index":0}')
    assert bad_pane_cmd.get("error") == "rejected_no_session", bad_pane_cmd

    # 3. Missing image/asset routes return 404 (never 200 empty or cross-book leak).
    s_asset = http_status(b.base + "/api/reader/asset/no-such-engine-asset-015.js")
    assert s_asset == 404, s_asset
    s_img = http_status(b.base + f"/api/reader/media/{ep_bk['book_id']}/missing-image-015.png")
    assert s_img == 404, s_img

    # 4. Missing font mutation on EPUB surface: valid custom font has no warning; after file removal badge appears + fallback chain intact.
    fx = env.inputs.data["fixtures"]
    fimp = b.post("/api/library/fonts/import-path", path=fx["ttf_alpha"]["path"])
    assert fimp.get("ok"), fimp
    fid = fimp["font_id"]
    page, close_ep, esid, _, _ = open_surface_direct(env, b, ep_bk["book_id"], ep_bk["source_hash"], pane=True)
    cleanup = [close_ep]
    env.on_cleanup(lambda: [f() for f in reversed(cleanup)])
    set_prefs(b, ep_bk["book_id"], "book", {"font_family": "custom:" + fid, "override_font": True})
    push_prefs_and_wait(page, {"font_family": "custom:" + fid, "override_font": True},
                        f"() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.font_family === 'custom:{fid}'")
    page.wait_for_timeout(300)
    font_ok_before = page.evaluate("() => window.__reader.fontWarning")
    s_before = http_status(f"{b.base}/api/reader/fonts/{fid}/file")
    assert s_before == 200 and font_ok_before == "", (s_before, font_ok_before)

    rem = b.post("/api/library/fonts/remove", font_id=fid)
    assert rem.get("ok"), rem
    s_after = http_status(f"{b.base}/api/reader/fonts/{fid}/file")
    assert s_after == 404, s_after
    push_prefs_and_wait(page, {"font_family": "custom:" + fid, "override_font": True}, None)
    page.evaluate("() => window.__reader.pollCommands()")
    # Trigger adapter precheck (applyPrefs invokes checkFontWarning internally or via prefs queue):
    page.wait_for_function("() => (window.__reader.fontWarning || '').length > 0", timeout=2500)
    warn_badge = page.evaluate("""() => {
        const b = document.querySelector('[data-ar-font-warning]')
        return {warn: window.__reader.fontWarning, visible: !!(b && b.style.display !== 'none'), text: b ? b.textContent : ''}
    }""")
    assert warn_badge["visible"] and "回退" in warn_badge["text"], warn_badge
    env.clock.measure("missing_font_detected", warn_badge)
    cleanup.clear()
    close_ep()

    # 5. Corrupted PDF page-state sidecar: write real position via service, corrupt it, open host once.
    pdf_open = b.post("/api/reader/pdf/open", book_id=pdf_bk["book_id"], source_hash=pdf_bk["source_hash"])
    assert pdf_open.get("ok"), pdf_open
    ppage_info = {"kind": "pdf_page", "version": 1, "engine": "pdfjs@6.2.108", "book_id": pdf_bk["book_id"],
                  "source_hash": pdf_bk["source_hash"], "page_index": 0, "rotation": 0, "spread": False,
                  "zoom": "fit", "bookmarks": [0], "revision": 1}
    pos = b.post("/api/reader/pdf/range", session_id=pdf_open["session_id"], book_id=pdf_bk["book_id"], source_hash=pdf_bk["source_hash"], op="position", input=json.dumps(ppage_info, separators=(",", ":")))
    assert pos.get("ok"), pos
    matches = [p for p in Path(b.data_root).rglob(f"pdf-page-{pdf_bk['book_id']}.json") if p.suffix == ".json"]
    assert matches, "pdf page sidecar missing after position write"
    sc_path = matches[0]
    corrupt_bytes = b"{not-valid-json-state}"
    sc_path.write_bytes(corrupt_bytes)
    # Navigate the SAME surface page to PDF host URL (avoids a second full AV/WebView2 launch).
    cleanup.clear()
    # Reopen a fresh PDF session bound to same session id lease; reuse existing pdf_open session still active.
    psid_target = pdf_open["session_id"]
    pdf_url = f"{b.base}/api/reader/asset/pdf-host.html?session={psid_target}"
    page.goto(pdf_url, wait_until="commit", timeout=7000)
    page.locator("body[data-page]").wait_for(timeout=4500)
    page.wait_for_timeout(150)
    st = page.evaluate("""() => ({
        markDisabled: document.querySelector('#mark').disabled,
        footer: document.querySelector('footer').textContent,
    })""")
    page.locator("#next").click()
    page.wait_for_timeout(150)
    still_corrupt = sc_path.read_bytes() == corrupt_bytes
    env.clock.measure("corrupt_sidecar_detected", {"state": st, "bytes_preserved": still_corrupt})
    assert st["markDisabled"] and still_corrupt, (st, still_corrupt)
    assert sha_file_ok(pdf_bk, env) is True
    close_ep()
    env.clock.mark_body_done()


def sha_file_ok(pdf_bk, env):
    from reading015_harness import sha_file
    for k in ("cross",):
        if k in env.inputs.data["fixtures"]:
            return sha_file(env.inputs.data["fixtures"][k]["path"]) == env.inputs.data["fixtures"][k]["sha256"]
    return True


T06_CASES = {
    "V-08a": case_V_08a,
    "V-08b": case_V_08b,
    "V-08c": case_V_08c,
}
