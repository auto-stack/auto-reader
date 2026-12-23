"""READER-015 T-02 case bodies (V-01, V-02, V-03).

Executed as child processes by verify_professional_reading.py. All artifacts
prebuilt; no compiler/build commands are invoked here. Real mouse drags create
selections; annotations and preferences are read back from service/disk.
"""
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError
import hashlib
import io
import json
import time

from playwright.sync_api import sync_playwright

from reading015_harness import (
    AVSession, Backend, Inputs, StaticUI, compact, seed_private_library, unwrap, sha_file, get_pw, kill_browser_fast,
)


class UIHandle:
    def __init__(self):
        self.page = None
        self.base = ""
        self.ext_reqs = []
        self.close_fns = []

    def close_all(self):
        for fn in reversed(self.close_fns):
            try:
                fn()
            except Exception:
                pass


def open_epub_ui(env, b, book_key="epub_a", work=None, only_self=True):
    inputs = env.inputs.data
    books = inputs["books"]
    bk = books[book_key]
    bid = bk["book_id"]
    work = Path(work or env.work)
    if work != Path(b.data_root).parent:
        # Ensure backend data_root is work/'library'; caller should pass matching backend.
        pass
    ui = UIHandle()
    ui.base = b.base
    ui.book = bk

    if env.profile == "vue":
        sui = StaticUI(inputs["ui_dir"], inputs["ui"]["path"], b.base)
        sui.__enter__()
        ui.close_fns.append(lambda: sui.__exit__(None, None, None))
        pw = get_pw()
        browser = pw.chromium.launch(
            executable_path=inputs["chrome"]["path"], headless=True,
            args=["--disable-gpu", "--no-proxy-server", "--enable-precise-memory-info",
                  "--disable-background-networking", "--disable-component-update",
                  "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])
        ui.close_fns.append(lambda: kill_browser_fast(browser))
        ctx = browser.new_context(viewport={"width": 1200, "height": 800})
        ctx.on("request", lambda r: ui.ext_reqs.append(r.url) if not r.url.startswith(("http://127.0.0.1", "data:", "blob:")) else None)
        page = ctx.new_page()
        page.set_default_timeout(3000)
        ui.page = page
        page.goto(sui.url + f"/#/book/{bid}/chapter/1", wait_until="domcontentloaded", timeout=6000)
        page.wait_for_function("() => !!(window.__reader && window.__reader.view)", timeout=5000)
        # Wait adapter initial ready marker
        for _ in range(30):
            if page.evaluate("() => document.querySelectorAll('foliate-view').length > 0"):
                break
            page.wait_for_timeout(60)
        return ui

    from reading015_harness import vm_engine_page
    cm = vm_engine_page(env.inputs, b, bid, kind="epub")
    page, av = cm.__enter__()
    ui.close_fns.append(lambda: cm.__exit__(None, None, None))
    page.set_default_timeout(2500)
    ui.page = page
    ui.av = av
    return ui


def make_env_backend(env, only_keys=("epub_a",), notes_env=None, work=None):
    work = Path(work or env.work)
    work.mkdir(parents=True, exist_ok=True)
    keys = list(only_keys)
    if env.profile == "vm" and "epub_a" not in keys and "epub_a" in env.inputs.data["books"]:
        keys.insert(0, "epub_a")
    # Put epub_a first in seed catalog naturally; ids filter preserves catalog order.
    ids = [env.inputs.data["books"][k]["book_id"] for k in keys if env.inputs.data["books"].get(k)]
    seed_private_library(env.inputs, work, only_ids=ids)
    b = Backend(env.inputs, work / "backend", data_root=work / "library", **(notes_env or {}))
    b.__enter__()
    env.on_cleanup(lambda: b.__exit__(None, None, None))
    return b


def section_frame(page, selector="p", timeout_s=2.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        for f in page.frames:
            if f == page.main_frame:
                continue
            try:
                if f.evaluate("sel => !!document.querySelector(sel)", selector):
                    return f
            except Exception:
                pass
        page.wait_for_timeout(60)
    raise AssertionError("section iframe with selector not found: " + selector)


def abs_frame_offset(page, frame):
    ox, oy = 0.0, 0.0
    cur = frame
    while cur is not None and cur != page.main_frame:
        fe = cur.frame_element()
        bb = fe.bounding_box()
        if not bb:
            break
        ox += bb["x"]
        oy += bb["y"]
        cur = cur.parent_frame
    return ox, oy


def drag_paragraph_substring(page, frame, para_contains, needle, occurrence_in_para=1):
    info = frame.evaluate("""([paraContains, needle, occ]) => {
        const ps = [...document.querySelectorAll('p, div, blockquote, pre')].filter(el => (el.textContent || '').includes(paraContains))
        if (!ps.length) return {error: 'para not found: ' + paraContains}
        const el = ps[0]
        const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
        const nodes = []
        let n
        while ((n = walker.nextNode())) nodes.push(n)
        const full = nodes.map(x => x.data).join('')
        let start = -1, pos = 0
        for (let i = 0; i < occ; i++) { start = full.indexOf(needle, pos); if (start < 0) return {error: 'needle not found', full}; pos = start + needle.length }
        const end = start + needle.length
        let acc = 0, sNode = null, sOff = 0, eNode = null, eOff = 0
        for (const tn of nodes) {
            const len = tn.data.length
            if (sNode === null && start >= acc && start <= acc + len) { sNode = tn; sOff = start - acc }
            if (eNode === null && end >= acc && end <= acc + len) { eNode = tn; eOff = end - acc; break }
            acc += len
        }
        if (!sNode || !eNode) return {error: 'offset map failed', start, end, total: full.length}
        const r1 = document.createRange(); r1.setStart(sNode, sOff); r1.setEnd(sNode, Math.min(sOff + 1, sNode.data.length))
        const r2 = document.createRange(); r2.setStart(eNode, Math.max(0, eOff - 1)); r2.setEnd(eNode, eOff)
        const a = r1.getBoundingClientRect(), b = r2.getBoundingClientRect()
        const elR = el.getBoundingClientRect()
        return {x1: a.left + a.width * 0.45, y1: a.top + a.height * 0.5, x2: b.right - b.width * 0.25, y2: b.top + b.height * 0.5, full, elTop: elR.top}
    }""", [para_contains, needle, occurrence_in_para])
    assert "error" not in info, info
    ox, oy = abs_frame_offset(page, frame)
    x1, y1 = ox + info["x1"], oy + info["y1"]
    x2, y2 = ox + info["x2"], oy + info["y2"]
    page.mouse.move(x1, y1)
    page.mouse.down()
    page.mouse.move((x1 + x2) / 2, (y1 + y2) / 2, steps=3)
    page.mouse.move(x2, y2, steps=5)
    page.mouse.up()
    page.wait_for_timeout(120)
    return info


def set_prefs(b, bid, scope, values):
    r = b.post("/api/library/prefs/reading/set", scope=scope, book_id=bid, values_json=compact(values))
    assert isinstance(r, dict) and r.get("ok") is True, r
    return r


def get_prefs(b, bid):
    st, r = b.req("/api/library/prefs/reading?book_id=" + bid)
    assert st == 200 and r.get("ok"), (st, r)
    return r


def push_prefs_and_wait(page, payload, wait_expr=None):
    page.evaluate("""async (p) => {
        const r = window.__reader
        // Push via server command queue so real command path is exercised; also apply immediately through engine prefs queue.
        const r0 = await fetch('/api/reader/command/prefs', {method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({session_id: r.sessionId, values_json: JSON.stringify(p)})})
        const t = await r0.text()
        if (t.indexOf('true') < 0) throw new Error('prefs command rejected: ' + t)
    }""", payload)
    page.evaluate("() => window.__reader.pollCommands()")
    if wait_expr:
        page.wait_for_function(wait_expr, timeout=2500)


def paragraph_style(page, sel="p"):
    return page.evaluate("""(sel) => {
        for (const c of window.__reader.view.renderer.getContents()) {
            const el = c.doc.querySelector(sel)
            if (el) {
                const cs = c.doc.defaultView.getComputedStyle(el)
                const bodyCs = c.doc.defaultView.getComputedStyle(c.doc.body)
                return {fontSize: cs.fontSize, lineHeight: cs.lineHeight, lineHeightRaw: cs.lineHeight,
                    fontFamily: cs.fontFamily, color: cs.color, textAlign: cs.textAlign,
                    bg: bodyCs.backgroundColor, bodyWm: bodyCs.writingMode, bodyDir: bodyCs.direction,
                    text: (el.textContent || '').slice(0, 40)}
            }
        }
        return null
    }""", sel)


def case_V_01a(env):
    b = make_env_backend(env, ["epub_a", "epub_b"])
    ui = open_epub_ui(env, b, "epub_a")
    env.on_cleanup(ui.close_all)
    page = ui.page
    bid = ui.book["book_id"]
    sid = page.evaluate("() => window.__reader.sessionId")
    assert sid, "sessionId missing on __reader"
    st0 = paragraph_style(page)
    env.clock.mark_setup_done()

    # Global prefs apply: override_layout true with line_height 2.0 (stored 20).
    set_prefs(b, bid, "global", {"font_size": 18, "override_layout": True, "line_height": 20})
    push_prefs_and_wait(page, {"font_size": 18, "override_layout": True, "line_height": 20},
                        "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.line_height === 20")
    st_on = paragraph_style(page)
    env.clock.measure("line_height_on", st_on["lineHeight"])

    # Book override font_size -> global untouched, other book effective stays global 18.
    set_prefs(b, bid, "book", {"font_size": 22})
    layers_a = get_prefs(b, bid)
    bid_b = env.inputs.data["books"]["epub_b"]["book_id"]
    layers_b = get_prefs(b, bid_b)
    assert layers_a["global"]["font_size"] == 18 and layers_a["book"]["font_size"] == 22 and layers_a["effective"]["font_size"] == 22, layers_a
    assert layers_b["effective"]["font_size"] == 18, layers_b

    # Turn override_layout OFF: paragraph rules must be removed, not merely non-important.
    set_prefs(b, bid, "global", {"override_layout": False})
    push_prefs_and_wait(page, {"override_layout": False, "font_size": 22, "line_height": 20},
                        "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.override_layout === false")
    page.wait_for_timeout(200)
    st_off = paragraph_style(page)
    lh_off_ratio = float(st_off["lineHeight"].replace("px", "")) / float(st_off["fontSize"].replace("px", ""))
    lh_on_ratio = float(st_on["lineHeight"].replace("px", "")) / float(st_on["fontSize"].replace("px", ""))
    env.clock.measure("line_height_ratios", [round(lh_on_ratio, 3), round(lh_off_ratio, 3)])
    assert abs(lh_on_ratio - 2.0) < 0.05 and abs(lh_off_ratio - 2.0) > 0.05, (lh_on_ratio, lh_off_ratio)

    # Custom paper/ink preview via engine (not storage), then cancel restores exact colors and zero storage write.
    before_storage = get_prefs(b, bid)
    bg0 = paragraph_style(page)["bg"]
    push_prefs_and_wait(page, {"paper_color": "#F2E6D0", "ink_color": "#223344"},
                        "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.paper_color === '#F2E6D0'")
    st_prev = paragraph_style(page)
    env.clock.measure("preview_bg", st_prev["bg"])
    assert st_prev["bg"] == "rgb(242, 230, 208)", st_prev["bg"]
    assert st_prev["color"] == "rgb(34, 51, 68)", st_prev["color"]
    # Cancel preview: restore prior appliedPrefs snapshot without persisting.
    push_prefs_and_wait(page, {"paper_color": "", "ink_color": ""},
                        "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.paper_color === ''")
    st_after = paragraph_style(page)
    assert st_after["bg"] == bg0, (bg0, st_after["bg"])
    assert get_prefs(b, bid) == before_storage, "preview/cancel wrote to prefs storage"

    # Invalid enum/hex rejected zero-write; panel reset removes book font override.
    bad = b.post("/api/library/prefs/reading/set", scope="book", book_id=bid, values_json=compact({"paper_color": "url(http://x)"}))
    assert bad.get("ok") is False, bad
    bad2 = b.post("/api/library/prefs/reading/set", scope="book", book_id=bid, values_json=compact({"text_variant": "xx"}))
    assert bad2.get("ok") is False, bad2
    assert get_prefs(b, bid) == before_storage
    rr = b.post("/api/library/prefs/reading/reset", scope="book", book_id=bid, panel="font")
    assert rr.get("ok") is True, rr
    after_reset = get_prefs(b, bid)
    assert "font_size" not in after_reset["book"] and after_reset["effective"]["font_size"] == after_reset["global"].get("font_size", 18), after_reset
    env.clock.mark_body_done()
    env.clock.measure("prefs_final_effective_fs", after_reset["effective"]["font_size"])


def case_V_01b(env):
    from fontTools.ttLib import TTFont
    b = make_env_backend(env, ["epub_a"])
    fx = env.inputs.data["fixtures"]
    facts = env.inputs.data["facts"]

    ins_ttc = b.post("/api/library/fonts/inspect-face", path=fx["ttc"]["path"])
    assert ins_ttc.get("ok") and ins_ttc.get("count") == 2 and len(ins_ttc.get("faces", [])) == 2, ins_ttc
    f0 = b.post("/api/library/fonts/import-face", path=fx["ttc"]["path"], face_index=0)
    f1 = b.post("/api/library/fonts/import-face", path=fx["ttc"]["path"], face_index=1)
    assert f0.get("ok") and f1.get("ok") and f0["font_id"] != f1["font_id"], (f0, f1)
    # Verify extracted standalone TTF internal family names via fontTools and HTTP bytes.
    fams = []
    for res, want_word in ((f0, "Alpha"), (f1, "Beta")):
        u = f"http://127.0.0.1:{urlopen_port(b)}/api/reader/fonts/{res['font_id']}/file"
        with urlopen(u, timeout=5) as resp:
            raw = resp.read()
        assert hashlib.sha256(raw).hexdigest() == sha_file(Path(b.data_root) / "fonts" / (res["font_id"] + ".ttf")), "served font differs from managed TTF"
        ft = TTFont(io.BytesIO(raw))
        names = {n.nameID: n.toUnicode() for n in ft["name"].names if n.nameID in (1, 4)}
        ft.close()
        fams.append(names)
        assert any(want_word in str(v) for v in names.values()), (want_word, names)

    wf = b.post("/api/library/fonts/import-path", path=fx["woff2"]["path"])
    assert wf.get("ok") and wf.get("ext") == ".woff2", wf
    with urlopen(f"http://127.0.0.1:{urlopen_port(b)}/api/reader/fonts/{wf['font_id']}/file", timeout=5) as r:
        ctype = r.headers.get("Content-Type", "")
        wbytes = r.read()
    assert "woff2" in ctype and hashlib.sha256(wbytes).hexdigest() == fx["woff2"]["sha256"], (ctype, len(wbytes))

    # WOFF2 via raw upload ticket + font import finish route.
    up = b.upload_file(fx["woff2"]["path"], "sample2.woff2", kind="font", finish_path="/api/library/fonts/import")
    assert up["wire_status"] == 201 and isinstance(up["finish"], dict) and up["finish"].get("ok") is True, up

    # Bad font bytes rejected and registry count unchanged by failures.
    before_list = b.req("/api/library/fonts")[1]
    n_before = len(before_list.get("fonts", [])) if isinstance(before_list, dict) else -1
    bad1 = b.post("/api/library/fonts/import-path", path=fx["bad_woff2"]["path"])
    bad2 = b.post("/api/library/fonts/import-path", path=fx["bad_ttf"]["path"])
    assert bad1.get("ok") is False and bad2.get("ok") is False, (bad1, bad2)
    after_list = b.req("/api/library/fonts")[1]
    assert len(after_list.get("fonts", [])) == n_before, (before_list, after_list)

    ui = open_epub_ui(env, b, "epub_a")
    env.on_cleanup(ui.close_all)
    page = ui.page
    bid = ui.book["book_id"]
    env.clock.mark_setup_done()

    # Apply face 1 font via override_font=true and verify computed family and font face load.
    set_prefs(b, bid, "global", {"override_font": True, "font_family": "custom:" + f1["font_id"]})
    push_prefs_and_wait(page, {"override_font": True, "font_family": "custom:" + f1["font_id"]},
                        f"() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.font_family === 'custom:{f1['font_id']}'")
    page.wait_for_timeout(350)
    ff = page.evaluate("""async (fid) => {
        for (const c of window.__reader.view.renderer.getContents()) {
            try { await c.doc.fonts.load('16px "ar-' + fid + '"') } catch (e) {}
            const p = c.doc.querySelector('p')
            if (p) return {fam: c.doc.defaultView.getComputedStyle(p).fontFamily, loaded: c.doc.fonts.check('16px "ar-' + fid + '"')}
        }
        return null
    }""", f1["font_id"])
    env.clock.measure("custom_font_ff", ff)
    assert ff and f1["font_id"] in ff["fam"] and ff["loaded"], ff

    # Remove that font -> 404 and adapter shows named missing-font warning and keeps text readable; reset clears.
    rem = b.post("/api/library/fonts/remove", font_id=f1["font_id"])
    assert rem.get("ok") is True, rem
    push_prefs_and_wait(page, {"override_font": True, "font_family": "custom:" + f1["font_id"]},
                        "() => window.__reader.fontWarning && window.__reader.fontWarning.indexOf('缺失') >= 0")
    txt_ok = page.evaluate("() => { for (const c of window.__reader.view.renderer.getContents()) { if (c.doc.body && c.doc.body.innerText.trim().length > 50) return true } return false }")
    assert txt_ok, "text unreadable after missing font fallback"
    set_prefs(b, bid, "global", {"font_family": "serif", "override_font": False})
    push_prefs_and_wait(page, {"font_family": "serif", "override_font": False},
                        "() => !window.__reader.fontWarning")
    env.clock.mark_body_done()
    env.clock.measure("ttc_families", fams)


def urlopen_port(b):
    return b.port


def case_V_01c(env):
    work = Path(env.work) / "remote-book"
    work.mkdir(parents=True, exist_ok=True)
    ids = ([env.inputs.data["books"]["epub_a"]["book_id"]] if env.profile == "vm" else []) + [env.inputs.data["books"]["epub_remote_css"]["book_id"]]
    seed_private_library(env.inputs, work, only_ids=ids)
    b = Backend(env.inputs, work / "backend", data_root=work / "library")
    b.__enter__()
    env.on_cleanup(lambda: b.__exit__(None, None, None))

    ui = open_epub_ui(env, b, "epub_remote_css", work=work)
    env.on_cleanup(ui.close_all)
    page = ui.page
    env.clock.mark_setup_done()
    # Ensure external stylesheet and @import stripped from rendered section DOM and zero external network requests attempted.
    sec = section_frame(page, "p", timeout_s=2.0)
    info = sec.evaluate("""() => ({
        links: [...document.querySelectorAll('link[href]')].map(l => l.getAttribute('href')),
        styles: [...document.querySelectorAll('style')].map(s => s.textContent || ''),
        text: document.body ? document.body.innerText : ''
    })""")
    env.clock.measure("remote_css_dom", {"links_count": len(info["links"]), "text_has_marker": "原文样式拒绝测试句" in info["text"]})
    assert not any((str(h).startswith("//") or (str(h).startswith(("http://", "https://")) and not str(h).startswith("http://127.0.0.1:"))) for h in info["links"]), info
    assert not any("@import" in s and "remote-style" in s for s in info["styles"]), info["styles"]
    assert "原文样式拒绝测试句" in info["text"], info["text"]
    assert ui.ext_reqs == [], ui.ext_reqs
    # Vendor runtime assets load offline from /api/reader/asset (proves manifest & route serving).
    assets_ok = page.evaluate("""async () => {
        const m = await import('/api/reader/asset/reader-transform.js')
        const o = await import('/api/reader/asset/opencc-full.esm.js')
        const k = await import('/api/reader/asset/katex-reader.esm.js')
        return {map: typeof m.createDisplayTransform, conv: typeof (o.default || o).Converter, render: typeof ((k.default || k).render)}
    }""")
    assert assets_ok["map"] == "function" and assets_ok["conv"] == "function" and assets_ok["render"] == "function", assets_ok
    env.clock.mark_body_done()
    env.clock.measure("vendored_assets_loaded", True)


def case_V_02a(env):
    b = make_env_backend(env, ["epub_a"])
    if env.profile == "vm":
        from reading015_cases_t03 import open_surface_direct
        bk0 = env.inputs.data["books"]["epub_a"]
        page0, close_fn0, _, _, _ = open_surface_direct(env, b, bk0["book_id"], bk0["source_hash"], pane=False, kind="epub")
        ui = UIHandle()
        ui.page = page0
        ui.book = bk0
        ui.close_fns.append(close_fn0)
    else:
        ui = open_epub_ui(env, b, "epub_a")
    env.on_cleanup(ui.close_all)
    page = ui.page
    bid = ui.book["book_id"]
    facts = env.inputs.data["facts"]
    q_orig = facts["quote_repeat"]
    selbar_hl = "button[data-sb-style='highlight']"
    env.clock.mark_setup_done()

    # 1. Select the SECOND original occurrence before variant switch and save styled highlight.
    frame = section_frame(page, "p", timeout_s=2.0)
    n_ev0 = page.evaluate("() => window.__reader.events.filter(e => e.msg && e.msg.kind === 'locator_select').length")
    drag_paragraph_substring(page, frame, "第二次出现", q_orig, 1)
    page.wait_for_function(f"() => window.__reader.events.filter(e => e.msg && e.msg.kind === 'locator_select').length > {n_ev0}", timeout=2000)
    msg1 = page.evaluate("() => { const es = window.__reader.events.filter(e => e.msg && e.msg.kind === 'locator_select'); return es[es.length-1].msg }")
    assert msg1["text_quote"] == q_orig and msg1["occurrence"] == 2, msg1
    env.clock.measure("baseline_msg", {k: msg1.get(k) for k in ("text_quote", "occurrence")})
    c_before1 = page.evaluate("() => window.__reader.selbarCreated || 0")
    page.locator(selbar_hl).wait_for(state="visible", timeout=1500)
    page.locator(selbar_hl).click(timeout=2000)
    page.wait_for_function(f"() => (window.__reader.selbarCreated || 0) >= {c_before1 + 1}", timeout=2000)
    anns0 = b.req("/api/library/annotations?book_id=" + bid)[1]
    items0 = anns0.get("annotations", []) if isinstance(anns0, dict) else []
    assert any(a.get("quote") == q_orig for a in items0), (q_orig, items0)

    # 2. Switch to s2t via prefs (phrase-level OpenCC).
    set_prefs(b, bid, "global", {"text_variant": "s2t"})
    push_prefs_and_wait(page, {"text_variant": "s2t"}, "() => window.__reader.displayTransform && window.__reader.displayTransform.variant === 's2t'")
    page.wait_for_timeout(80)
    q_disp = page.evaluate("""(qOrig) => import('/api/reader/asset/opencc-full.esm.js').then(m => (m.default || m).Converter({from: 'cn', to: 't'})(qOrig))""", q_orig)
    disp_info = page.evaluate("""() => {
        for (const c of window.__reader.view.renderer.getContents()) {
            const ps = [...c.doc.querySelectorAll('p')]
            const p2 = ps.find(p => (p.textContent || '').includes('第二次') || (p.textContent || '').includes('第二次出現'))
            if (p2) return p2.textContent
        }
        return ''
    }""")
    env.clock.measure("s2t_para_text", disp_info)
    assert q_disp in disp_info, (q_disp, disp_info)

    # 3. Select second DISPLAY occurrence of traditional phrase; expect ORIGINAL simplified quote + CFI.
    frame2 = section_frame(page, "p", timeout_s=1.5)
    n_ev1 = page.evaluate("() => window.__reader.events.filter(e => e.msg && e.msg.kind === 'locator_select').length")
    drag_paragraph_substring(page, frame2, "第二次", q_disp, 1)
    page.wait_for_function(f"() => window.__reader.events.filter(e => e.msg && e.msg.kind === 'locator_select').length > {n_ev1}", timeout=2000)
    last_ev = page.evaluate("() => { const es = window.__reader.events.filter(e => e.msg && e.msg.kind === 'locator_select'); return es[es.length-1].msg }")
    env.clock.measure("last_msg_quote_occ_cfi", {k: last_ev.get(k) for k in ("text_quote", "occurrence", "cfi")})
    assert last_ev["text_quote"] == q_orig, (last_ev["text_quote"], q_orig)
    assert last_ev["occurrence"] == 2, last_ev["occurrence"]
    assert str(last_ev["cfi"]).startswith("epubcfi("), last_ev["cfi"]

    c_before2 = page.evaluate("() => window.__reader.selbarCreated || 0")
    page.locator(selbar_hl).wait_for(state="visible", timeout=1500)
    page.locator(selbar_hl).click(timeout=2000)
    page.wait_for_function(f"() => (window.__reader.selbarCreated || 0) >= {c_before2 + 1}", timeout=2000)
    anns1 = b.req("/api/library/annotations?book_id=" + bid)[1]
    items1 = anns1.get("annotations", []) if isinstance(anns1, dict) else []
    matching = [a for a in items1 if a.get("quote") == q_orig]
    assert len(matching) >= 2 and all("溫故" not in (a.get("quote") or "") for a in items1), [(a.get("quote")) for a in items1]

    # 4. Cold service restart on same data dir: annotations and their original quotes survive.
    b.restart()
    cold_anns = b.req("/api/library/annotations?book_id=" + bid)[1]
    cold_items = cold_anns.get("annotations", []) if isinstance(cold_anns, dict) else []
    assert sum(1 for a in cold_items if a.get("quote") == q_orig) >= 2, cold_items
    st_ch, chj = b.req(f"/api/library/chapter?book_id={bid}&number=1")
    assert q_orig in compact(chj), "server chapter text mutated by display variant"
    env.clock.mark_body_done()
    env.clock.measure("matching_annotations", len(matching))


def case_V_02b(env):
    b = make_env_backend(env, ["epub_a"])
    ui = open_epub_ui(env, b, "epub_a")
    env.on_cleanup(ui.close_all)
    page = ui.page
    bid = ui.book["book_id"]
    facts = env.inputs.data["facts"]
    env.clock.mark_setup_done()

    # Ruby visibility toggle via CSS only; rt text node stays in DOM.
    rt_before = page.evaluate("() => { for (const c of window.__reader.view.renderer.getContents()) { const rt = c.doc.querySelector('rt'); if (rt) return {disp: c.doc.defaultView.getComputedStyle(rt).display, txt: rt.textContent} } return null }")
    assert rt_before and rt_before["txt"] == facts["ruby_reading"], rt_before
    push_prefs_and_wait(page, {"ruby_mode": "hide"}, "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.ruby_mode === 'hide'")
    page.wait_for_timeout(120)
    rt_after = page.evaluate("() => { for (const c of window.__reader.view.renderer.getContents()) { const rt = c.doc.querySelector('rt'); if (rt) return {disp: c.doc.defaultView.getComputedStyle(rt).display, txt: rt.textContent} } return null }")
    assert rt_after["disp"] == "none" and rt_after["txt"] == facts["ruby_reading"], rt_after

    # Warichu paren pseudo-elements do not alter element textContent; inline restores.
    push_prefs_and_wait(page, {"warichu_mode": "paren"}, "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.warichu_mode === 'paren'")
    w = page.evaluate("""() => {
        for (const c of window.__reader.view.renderer.getContents()) {
            const el = c.doc.querySelector('.warichu')
            if (el) return {txt: el.textContent, before: c.doc.defaultView.getComputedStyle(el, '::before').content}
        }
        return null
    }""")
    assert w and w["txt"] == facts["warichu_text"] and w["before"] != "none", w
    push_prefs_and_wait(page, {"warichu_mode": "inline"}, "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.warichu_mode === 'inline'")

    # Vertical writing mode via Foliate native computed direction.
    set_prefs(b, bid, "book", {"writing_mode": "vertical"})
    push_prefs_and_wait(page, {"writing_mode": "vertical"}, "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.writing_mode === 'vertical'")
    page.wait_for_timeout(200)
    st_v = paragraph_style(page)
    assert st_v["bodyWm"] == "vertical-rl", st_v
    push_prefs_and_wait(page, {"writing_mode": "horizontal"}, "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.writing_mode === 'horizontal'")

    # Ambiguity refusal: controller with length-changing mapping rejects interior boundary and never runs callback.
    amb = page.evaluate("""async () => {
        const m = await import('/api/reader/asset/reader-transform.js')
        const d = document.implementation.createHTMLDocument('t')
        const p = d.createElement('p'); p.textContent = 'ab'
        d.body.appendChild(p)
        const txtNode = p.firstChild
        const ctrl = m.createDisplayTransform({ getContents: () => [{ index: 0, doc: d }], mapText: (t) => t === 'ab' ? 'axyzb' : t })
        await ctrl.apply('s2t')
        const r = d.createRange()
        r.setStart(txtNode, 2) // 'y' interior of inserted span x-y-z -> ambiguous boundary
        r.setEnd(txtNode, 3)
        let ran = false
        const res = ctrl.withOriginalRange(r, () => { ran = true; return {} })
        const dispAfter = txtNode.data
        const r2 = d.createRange(); r2.setStart(txtNode, 4); r2.setEnd(txtNode, 5)
        const okRes = ctrl.withOriginalRange(r2, (origR) => ({ origText: origR.toString() }))
        ctrl.dispose()
        return {reason: res.reason, ok: res.ok, ran, dispAfter, okRes}
    }""")
    env.clock.measure("ambiguity_case", amb)
    assert amb["ok"] is False and amb["reason"] == "ambiguous_mapping" and amb["ran"] is False and amb["dispAfter"] == "axyzb", amb
    assert amb["okRes"]["ok"] is True and amb["okRes"]["origText"] == "b", amb["okRes"]
    env.clock.mark_body_done()


def case_V_02c(env):
    b = make_env_backend(env, ["epub_rtl"])
    ui = open_epub_ui(env, b, "epub_rtl")
    env.on_cleanup(ui.close_all)
    page = ui.page
    env.clock.mark_setup_done()

    # Force direction rtl pref and verify computed direction on section body.
    push_prefs_and_wait(page, {"direction": "rtl"}, "() => window.__reader.appliedPrefs && window.__reader.appliedPrefs.direction === 'rtl'")
    page.wait_for_timeout(150)
    st = paragraph_style(page, "p")
    assert st["bodyDir"] == "rtl", st

    # Keyboard direction mapping in RTL: ArrowLeft executes logical next, ArrowRight logical prev;
    # LTR keeps ArrowLeft prev / ArrowRight next; custom non-arrow binding unaffected.
    key_dir = page.evaluate("""async () => {
        const r = window.__reader
        const f = r.focus
        const press = key => {
            const e = new KeyboardEvent('keydown', {key, bubbles: true, cancelable: true})
            f.handleKey(e)
            return f.snapshot().lastAction
        }
        const seq0 = f.snapshot().navSeq
        const rtlLeft = press('ArrowLeft')
        const rtlRight = press('ArrowRight')
        const rtlAPage = f.setMode('none')
        const noneBefore = f.snapshot().mode
        // LTR restore via real applyPrefs command path
        const rr = await fetch('/api/reader/command/prefs', {method: 'POST', headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({session_id: r.sessionId, values_json: JSON.stringify({direction: 'ltr'})})})
        await window.__reader.pollCommands()
        await new Promise(res => setTimeout(res, 180))
        const ltrBodyDir = (() => { for (const c of r.view.renderer.getContents()) if (c.doc) return getComputedStyle(c.doc.body).direction; return '' })()
        const ltrLeft = press('ArrowLeft')
        const ltrRight = press('ArrowRight')
        return {rtlLeft, rtlRight, ltrBodyDir, ltrLeft, ltrRight, seqAdvanced: f.snapshot().navSeq > seq0}
    }""")
    env.clock.measure("key_actions_probe", key_dir)
    assert key_dir["rtlLeft"] == "next_page" and key_dir["rtlRight"] == "prev_page", key_dir
    assert key_dir["ltrLeft"] == "prev_page" and key_dir["ltrRight"] == "next_page" and key_dir["ltrBodyDir"] == "ltr", key_dir

    # Wrong-anchor negative control: forged CFI/quote proposal is rejected by server and never resolves to first occurrence.
    sid = page.evaluate("() => window.__reader.sessionId")
    forged = b.post("/api/reader/locator", session_id=sid, kind="locator_select", book_id=ui.book["book_id"],
                    source_hash=ui.book["source_hash"], engine="foliate-js@3d794195", resource_href="wrong",
                    resource_index=0, cfi="epubcfi(/6/2!/4/2,/1:0,/1:3)", range_cfi="", text_quote="不存在的伪造原句",
                    occurrence=1, context_before="", context_after="", img_index=0, alt="", natural_width=0, natural_height=0)
    env.clock.measure("forged_prop_resp", str(forged)[:160])
    # Either HTTP error or ok:false body — must not be accepted as a valid proposal for wrong quote.
    ok_forged = forged.get("ok") is True if isinstance(forged, dict) else False
    assert not ok_forged, forged
    env.clock.mark_body_done()


def case_V_03a(env):
    b = make_env_backend(env, ["epub_a"])
    ui = open_epub_ui(env, b, "epub_a")
    env.on_cleanup(ui.close_all)
    page = ui.page
    facts = env.inputs.data["facts"]
    frame = section_frame(page, "#wide-table", timeout_s=2.0)
    env.clock.mark_setup_done()

    # Real click on table opens isolated table viewer modal.
    tbl_loc = frame.locator("#wide-table").first
    box = tbl_loc.bounding_box()
    assert box, "table bounding box missing"
    page.mouse.click(box["x"] + 40, box["y"] + min(40, box["height"] / 2))
    page.locator("[data-ar-table-modal='1']").wait_for(state="visible", timeout=2000)
    cols_n = page.evaluate("() => window.__reader.rich.state.tableCols")
    assert cols_n == facts["wide_table_columns"], (cols_n, facts["wide_table_columns"])

    # Scroll to last column and verify last-column cell becomes visible inside scroll viewport.
    page.locator("[data-ar-table-right]").click()
    last_vis = page.evaluate("""() => {
        const sc = document.querySelector('[data-ar-table-scroll]')
        const cells = [...sc.querySelectorAll('tr')[1].querySelectorAll('td')]
        const last = cells[cells.length - 1]
        const r = last.getBoundingClientRect(), sr = sc.getBoundingClientRect()
        return {txt: last.textContent, inside: r.left >= sr.left - 1 && r.right <= sr.right + 2, scrollLeft: sc.scrollLeft}
    }""")
    env.clock.measure("last_col_visible", last_vis)
    assert last_vis["txt"] == "r1c12" and last_vis["inside"], last_vis

    # Copy table content and close with Escape -> focus returns to original table element.
    page.locator("[data-ar-table-copy]").click()
    page.wait_for_function("() => (window.__reader.rich.state.lastCopyText || '').includes('r4c12')", timeout=1500)
    page.keyboard.press("Escape")
    page.locator("[data-ar-table-modal='1']").wait_for(state="hidden", timeout=1500)
    frame_focus = section_frame(page, "#wide-table", timeout_s=1.0).evaluate("() => document.activeElement && document.activeElement.id")
    assert frame_focus == "wide-table", ("focus after table close", frame_focus)

    # Image viewer open + invert + close restores.
    page.evaluate("() => window.__reader.viewerOpenAt(0, 0)")
    page.locator("[data-reader-image-viewer='1']").wait_for(state="visible", timeout=1500)
    page.locator("[data-vw-invert]").click()
    inv = page.evaluate("() => { const im = document.querySelector('[data-vw-img]'); return {style: im.style.filter, pressed: document.querySelector('[data-vw-invert]').getAttribute('aria-pressed')} }")
    assert inv["pressed"] == "true" and "invert" in inv["style"], inv
    page.locator("[data-vw-close]").click()
    page.locator("[data-reader-image-viewer='1']").wait_for(state="hidden", timeout=1500)
    env.clock.measure("image_invert", inv)
    env.clock.mark_body_done()


def case_V_03b(env):
    b = make_env_backend(env, ["epub_a"])
    ui = open_epub_ui(env, b, "epub_a")
    env.on_cleanup(ui.close_all)
    page = ui.page
    facts = env.inputs.data["facts"]
    section_frame(page, "pre code", timeout_s=2.5)
    # Wait rich async jobs (Prism + KaTeX) complete via ready promise.
    page.evaluate("() => window.__reader.rich.ready.then(() => { window.__richDone = true })")
    page.wait_for_function("() => window.__richDone === true", timeout=3500)
    env.clock.mark_setup_done()

    stats = page.evaluate("""() => {
        for (const c of window.__reader.view.renderer.getContents()) {
            const code = c.doc.querySelector('pre code')
            const mathNative = c.doc.querySelector('#native-math')
            const texOk = c.doc.querySelector('[data-ar-math-rendered]')
            const texBad = c.doc.querySelector('[data-ar-math-error]')
            if (code) return {
                prism: code.dataset.arPrism, tokens: code.querySelectorAll('span.token').length,
                codeText: code.textContent,
                nativeMathTag: mathNative ? mathNative.tagName.toLowerCase() : null,
                nativeMathW: mathNative ? mathNative.getBoundingClientRect().width : 0,
                texRenderedCount: c.doc.querySelectorAll('[data-ar-math-rendered]').length,
                texOkKatex: texOk ? texOk.querySelectorAll('.katex').length : 0,
                badText: texBad ? texBad.textContent : null,
                badHasKatex: texBad ? texBad.querySelectorAll('.katex').length : 0,
            }
        }
        return null
    }""")
    env.clock.measure("rich_stats", stats)
    assert stats and stats["prism"] == "1" and stats["tokens"] > 3, stats
    assert "return x + 1" in stats["codeText"] and "result = add_one(41)" in stats["codeText"], stats["codeText"]
    assert stats["nativeMathTag"] == "math" and stats["nativeMathW"] > 0, stats
    assert stats["texRenderedCount"] == 1 and stats["texOkKatex"] == 1, stats
    assert stats["badText"] == facts["tex_invalid"] and stats["badHasKatex"] == 0, stats

    # Code selectable via real mouse drag inside pre code.
    sec = section_frame(page, "pre code", timeout_s=1.5)
    drag_paragraph_substring(page, sec, "def add_one", "return x + 1", 1)
    sel_text = sec.evaluate("() => getSelection().toString()")
    env.clock.measure("code_selected_text", sel_text)
    assert "return x + 1" in sel_text, sel_text

    # Footnote popup from real click on reference, focus returns on Escape.
    page.evaluate("() => { const c = window.__reader.view.renderer.getContents()[0]; if (c) { const a = c.doc.getElementById('fnref1'); if (a) a.scrollIntoView({block: 'center'}) } }")
    page.wait_for_timeout(120)
    sec2 = section_frame(page, "#fnref1", timeout_s=1.5)
    fnbox = sec2.locator("#fnref1").bounding_box()
    page.mouse.click(fnbox["x"] + 2, fnbox["y"] + 2)
    page.locator("[data-ar-footnote-popup='1']").wait_for(state="visible", timeout=1500)
    fnt = page.locator("[data-ar-fn-body]").inner_text()
    assert facts["footnote_text"] in fnt, fnt
    page.keyboard.press("Escape")
    page.locator("[data-ar-footnote-popup='1']").wait_for(state="hidden", timeout=1500)
    fn_focus = section_frame(page, "#fnref1", timeout_s=1.0).evaluate("() => document.activeElement && document.activeElement.id")
    assert fn_focus == "fnref1", ("focus after footnote close", fn_focus)

    # TOC 3 levels and current chapter marked via real toolbar button click.
    page.locator("[data-ar-toc-btn]").click()
    page.locator("[data-ar-toc-drawer='1']").wait_for(state="visible", timeout=1500)
    toc = page.evaluate("""() => ({
        maxDepth: Number(document.querySelector('[data-ar-toc-drawer]').getAttribute('data-toc-max-depth')),
        levels: [...document.querySelectorAll('[data-ar-toc-drawer] [data-toc-level]')].map(x => x.getAttribute('data-toc-level')).filter((v,i,a)=>a.indexOf(v)===i),
        currents: document.querySelectorAll('[data-ar-toc-drawer] [aria-current="location"]').length
    })""")
    env.clock.measure("toc_info", toc)
    assert toc["maxDepth"] >= 3 and toc["currents"] >= 1, toc
    page.locator("[data-ar-toc-close]").click()
    page.locator("[data-ar-toc-drawer='1']").wait_for(state="hidden", timeout=1500)
    env.clock.mark_body_done()


T02_CASES = {
    "V-01a": case_V_01a,
    "V-01b": case_V_01b,
    "V-01c": case_V_01c,
    "V-02a": case_V_02a,
    "V-02b": case_V_02b,
    "V-02c": case_V_02c,
    "V-03a": case_V_03a,
    "V-03b": case_V_03b,
}
