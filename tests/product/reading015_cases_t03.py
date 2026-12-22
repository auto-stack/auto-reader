"""READER-015 T-03 case bodies (V-04a, V-04b). Prebuilt inputs only."""
from pathlib import Path
import time

from playwright.sync_api import sync_playwright

from reading015_harness import Backend, Inputs, StaticUI, seed_private_library, compact
from reading015_cases_t02 import make_env_backend


_PW_SINGLE = None


def get_pw():
    global _PW_SINGLE
    if _PW_SINGLE is None:
        _PW_SINGLE = sync_playwright().start()
    return _PW_SINGLE


def open_surface_direct(env, b, bid, sh, pane=True, kind="epub", page_num=1):
    inputs = env.inputs.data
    sid = None
    epoch = None
    if pane:
        pr = b.post("/api/reader/pane/open", pane_id="p1", book_id=bid, source_hash=sh, engine="")
        assert pr.get("ok"), pr
        sid = pr["session_id"]
        epoch = pr.get("epoch")
    elif kind == "pdf":
        pr = b.post("/api/reader/pdf/open", book_id=bid, source_hash=sh)
        assert pr.get("ok"), pr
        sid = pr["session_id"]
    else:
        pr = b.post("/api/reader/epub/open", book_id=bid, source_hash=sh)
        assert pr.get("ok"), pr
        sid = pr["session_id"]

    if kind == "pdf":
        url = f"{b.base}/api/reader/asset/pdf-host.html?session={sid}"
    else:
        url = f"{b.base}/api/reader/asset/native-host.html?doc={bid}&session={sid}&hash={sh}"

    if env.profile == "vm":
        from reading015_harness import AVSession
        ep_a = inputs["books"]["epub_a"]
        lib_dir = Path(b.data_root)
        av = AVSession(inputs, Path(b.data_root).parent / "av-015-t03", ep_a["book_id"],
                       b.base, str(lib_dir), kind="pdf" if kind == "pdf" else "epub",
                       extra_script="6:await-page:0:Back")
        av.prefetch = "/"
        page = av.__enter__()
        page.goto(url, wait_until="commit", timeout=8000)
        if kind == "pdf":
            page.locator("body[data-page]").wait_for(timeout=5000)
        else:
            page.wait_for_function("() => !!(window.__reader && window.__reader.view && window.__reader.focus)", timeout=6000)
        page.set_default_timeout(2500)
        return page, lambda: av.stop(graceful=False), sid, epoch, av

    pw = get_pw()
    browser = pw.chromium.launch(
        executable_path=inputs["chrome"]["path"], headless=True,
        args=["--disable-gpu", "--no-proxy-server", "--disable-background-networking"])
    page = browser.new_page(viewport={"width": 1200, "height": 800})
    page.set_default_timeout(2500)
    page.goto(url, wait_until="commit", timeout=8000)
    if kind == "pdf":
        page.locator("body[data-page]").wait_for(timeout=5000)
    else:
        page.wait_for_function("() => !!(window.__reader && window.__reader.view && window.__reader.focus)", timeout=6000)
    def close():
        try:
            browser.close()
        except Exception:
            pass
    return page, close, sid, epoch, None


def open_shell_page(env, b):
    inputs = env.inputs.data
    sui = StaticUI(inputs["ui_dir"], inputs["ui"]["path"], b.base)
    sui.__enter__()
    pw = get_pw()
    browser = pw.chromium.launch(executable_path=inputs["chrome"]["path"], headless=True,
                                args=["--disable-gpu", "--no-proxy-server", "--disable-background-networking"])
    def close():
        try:
            browser.close()
        finally:
            sui.__exit__(None, None, None)
    return sui.url, browser, close


def case_V_04a(env):
    b = make_env_backend(env, ["epub_a"])
    bk = env.inputs.data["books"]["epub_a"]
    page, close_fn, sid, epoch, av = open_surface_direct(env, b, bk["book_id"], bk["source_hash"], pane=True)
    cleanup_fns = [close_fn]
    env.on_cleanup(lambda: [fn() for fn in reversed(cleanup_fns)])

    # 1. Server keybinding contract: set, conflict rejection (zero write), swap replace, single/all reset.
    kb0 = b.req("/api/reader/keybindings")[1]
    assert kb0.get("ok") and len(kb0["bindings"]) == 8 and kb0["source"] == "default", kb0
    s1 = b.post("/api/reader/keybindings/set", action="toggle_ruler", key="n", ctrl=False, alt=False, shift=False, replace=False)
    assert s1.get("ok") and s1["source"] == "custom", s1
    conflict = b.post("/api/reader/keybindings/set", action="toggle_focus", key="n", ctrl=False, alt=False, shift=False, replace=False)
    assert conflict.get("ok") is False and conflict.get("error") == "binding_conflict" and conflict.get("conflict_action") == "toggle_ruler", conflict
    after_conf = {x["action"]: x["key"] for x in b.req("/api/reader/keybindings")[1]["bindings"]}
    assert after_conf["toggle_ruler"] == "n" and after_conf["toggle_focus"] == "f", after_conf

    # Case-insensitive single-char conflict check.
    ci_conf = b.post("/api/reader/keybindings/set", action="toggle_auto_scroll", key="N", ctrl=False, alt=False, shift=False, replace=False)
    assert ci_conf.get("error") == "binding_conflict", ci_conf

    swap = b.post("/api/reader/keybindings/set", action="toggle_focus", key="n", ctrl=False, alt=False, shift=False, replace=True)
    assert swap.get("ok") is True and len(swap["bindings"]) == 8, swap
    after_swap = {x["action"]: x["key"] for x in swap["bindings"]}
    assert after_swap["toggle_focus"] == "n" and after_swap["toggle_ruler"] == "f", after_swap
    combos = {(x["key"].lower(), x["ctrl"], x["alt"], x["shift"]) for x in swap["bindings"]}
    assert len(combos) == 8, swap

    # Corrupted file fallback: write invalid JSON directly and read back defaults with corrupted flag.
    kb_path = Path(b.data_root) / "keybindings.json"
    kb_path.write_text("{bad json", encoding="utf-8")
    fb = b.req("/api/reader/keybindings")[1]
    assert fb.get("corrupted") is True and fb.get("source") == "fallback", fb

    # Reset defaults then bind ruler to n for surface key test.
    rs = b.post("/api/reader/keybindings/reset", action="")
    assert rs.get("ok") and rs["bindings"] == kb0["bindings"], rs
    b.post("/api/reader/keybindings/set", action="toggle_ruler", key="n", ctrl=False, alt=False, shift=False, replace=False)
    env.clock.mark_setup_done()

    # 2. Surface reloads bindings; real key event drives ruler on/off; IME + input + selection guards.
    guard_res = page.evaluate("""async () => {
        const r = window.__reader
        await r.focus.reloadBindings()
        const sleep = ms => new Promise(res => setTimeout(res, ms))
        const seq0 = r.focus.snapshot().navSeq
        // Composing events must not trigger navigation.
        for (const init of [{key:'ArrowLeft', isComposing:true, keyCode:229}, {key:'ArrowRight', isComposing:true}, {key:'n', isComposing:true}]) {
            document.dispatchEvent(new KeyboardEvent('keydown', Object.assign({bubbles:true, cancelable:true}, init)))
        }
        const afterIme = {navSeq: r.focus.snapshot().navSeq, mode: r.focus.snapshot().mode, composingProtected: r.focus.snapshot().navSeq === seq0}

        // Input target guard inside section doc.
        const contents = r.view.renderer.getContents()
        const doc = contents[0].doc
        const inp = doc.createElement('input')
        doc.body.appendChild(inp)
        inp.focus()
        inp.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight', bubbles:true, cancelable:true}))
        inp.dispatchEvent(new KeyboardEvent('keydown', {key:'n', bubbles:true, cancelable:true}))
        const inputProtected = r.focus.snapshot().navSeq === seq0
        inp.remove()

        // Non-collapsed selection blocks plain arrow page turn.
        const p = doc.querySelector('p')
        let selProtected = true
        if (p && p.firstChild) {
            const sel = doc.getSelection()
            const rg = doc.createRange()
            rg.setStart(p.firstChild, 0)
            rg.setEnd(p.firstChild, Math.min(2, (p.textContent || '').length))
            sel.removeAllRanges(); sel.addRange(rg)
            const navBefore = r.focus.snapshot().navSeq
            doc.dispatchEvent(new KeyboardEvent('keydown', {key:'ArrowRight', bubbles:true, cancelable:true}))
            selProtected = r.focus.snapshot().navSeq === navBefore
            sel.removeAllRanges()
        }

        // Real custom key 'n' via document event bubbles to window onKey.
        doc.dispatchEvent(new KeyboardEvent('keydown', {key:'n', bubbles:true, cancelable:true}))
        await sleep(120)
        const snapRuler = r.focus.snapshot()
        const rulerEl = doc.querySelector('[data-ar-ruler]')
        const rulerVisible = !!(rulerEl && rulerEl.style.display !== 'none' && snapRuler.lineBoxesCount > 0)
        doc.dispatchEvent(new KeyboardEvent('keydown', {key:'n', bubbles:true, cancelable:true}))
        await sleep(80)
        const snapOff = r.focus.snapshot()

        // Action table parity with PDF host import binding.
        const mod = await import('/api/reader/asset/reader-focus.js')
        const sharedImportUsedByPdf = await fetch('/api/reader/asset/pdf-host.js').then(x => x.text()).then(t => t.includes("import { resolveKeyAction as resolveKeyFn, FALLBACK_BINDINGS } from './reader-focus.js'"))
        const parity = ['ArrowRight','ArrowLeft','PageDown','PageUp','a','f','r','p'].map(k => mod.resolveKeyAction({key:k, target:{tagName:'BODY'}}, mod.FALLBACK_BINDINGS))
        return {afterIme, inputProtected, selProtected, snapRuler, rulerVisible, snapOff, sharedImportUsedByPdf, parity}
    }""")
    env.clock.measure("guard_and_key", {"nav_after_ruler": guard_res["snapRuler"]["navSeq"], "lineBoxes": guard_res["snapRuler"]["lineBoxesCount"]})
    assert guard_res["afterIme"]["composingProtected"], guard_res["afterIme"]
    assert guard_res["inputProtected"] and guard_res["selProtected"], guard_res
    assert guard_res["snapRuler"]["mode"] == "ruler" and guard_res["rulerVisible"] and guard_res["snapRuler"]["activeTimers"] <= 1, guard_res["snapRuler"]
    assert guard_res["snapOff"]["mode"] == "none" and not guard_res["snapOff"]["rulerOn"], guard_res["snapOff"]
    assert guard_res["sharedImportUsedByPdf"], "pdf-host does not import shared action table"
    assert guard_res["parity"] == ["next_page", "prev_page", "page_down", "page_up", "toggle_auto_scroll", "toggle_focus", "toggle_ruler", "pause_auto"]

    # 3. Settings UI (vue profile): two-step rebind, conflict banner, cancel then swap, reset.
    if env.profile == "vue":
        shell_url, browser, close_shell = open_shell_page(env, b)
        cleanup_fns.append(close_shell)
        sp = browser.new_page(viewport={"width": 1200, "height": 800})
        sp.set_default_timeout(3000)
        sp.goto(shell_url + "/#/settings", wait_until="domcontentloaded", timeout=6000)
        sp.get_by_role("button", name="全部还原默认").wait_for(timeout=3000)

        sp.get_by_role("button", name="a", exact=True).click()
        sp.get_by_text("已选动作，请点选下方候选按键").wait_for(timeout=2000)
        sp.get_by_role("button", name="f", exact=True).last.click()
        sp.get_by_text("快捷键冲突：与“toggle_focus”绑定重复").wait_for(timeout=2000)
        sp.get_by_role("button", name="取消", exact=True).click()
        kb_mid = {x["action"]: x["key"] for x in b.req("/api/reader/keybindings")[1]["bindings"]}
        assert kb_mid["toggle_auto_scroll"] == "a" and kb_mid["toggle_focus"] == "f", kb_mid

        sp.get_by_role("button", name="a", exact=True).click()
        sp.get_by_text("已选动作，请点选下方候选按键").wait_for(timeout=2000)
        sp.get_by_role("button", name="f", exact=True).last.click()
        sp.get_by_role("button", name="交换并替换").wait_for(timeout=2000)
        sp.get_by_role("button", name="交换并替换").click()
        sp.get_by_text("已交换并保存绑定").wait_for(timeout=2000)
        kb_sw = {x["action"]: x["key"] for x in b.req("/api/reader/keybindings")[1]["bindings"]}
        assert kb_sw["toggle_auto_scroll"] == "f" and kb_sw["toggle_focus"] == "a", kb_sw

        sp.get_by_role("button", name="全部还原默认").click()
        sp.get_by_text("已全部还原默认快捷键").wait_for(timeout=2000)
        kb_fin = {x["action"]: x["key"] for x in b.req("/api/reader/keybindings")[1]["bindings"]}
        assert kb_fin["toggle_auto_scroll"] == "a" and kb_fin["toggle_focus"] == "f", kb_fin
        env.clock.measure("settings_ui", "PASS")
    else:
        env.clock.measure("settings_ui", "service_and_surface_verified_on_vm; settings route not in AV precompiled table")
    env.clock.mark_body_done()


def case_V_04b(env):
    b = make_env_backend(env, ["epub_a", "epub_b"])
    bk = env.inputs.data["books"]["epub_a"]
    page, close_fn, sid, epoch, av = open_surface_direct(env, b, bk["book_id"], bk["source_hash"], pane=True)
    cleanup_fns = [close_fn]
    env.on_cleanup(lambda: [fn() for fn in reversed(cleanup_fns)])

    # Focus prefs contract + auto_speed validation.
    fp0 = b.req("/api/reader/focus/prefs")[1]
    assert fp0.get("ok") and fp0["prefs"]["resume_last_book"] is False, fp0
    bad_sp = b.post("/api/reader/focus/prefs", resume_last_book=True, last_book_id=bk["book_id"], auto_speed=500, immersive=False)
    assert bad_sp.get("ok") is False and bad_sp.get("error") == "bad_speed", bad_sp
    # Open via epub/open records last_book_id through real open path.
    ep_open = b.post("/api/reader/epub/open", book_id=bk["book_id"], source_hash=bk["source_hash"])
    assert ep_open.get("ok"), ep_open
    fp_after_open = b.req("/api/reader/focus/prefs")[1]["prefs"]
    assert fp_after_open["last_book_id"] == bk["book_id"], fp_after_open
    env.clock.mark_setup_done()

    st_marks = [("t0", time.perf_counter())]
    # 1. Exclusive focus sources, single active timer invariant, ruler line boxes.
    modes = page.evaluate("""async () => {
        const f = window.__reader.focus
        const sleep = ms => new Promise(r => setTimeout(r, ms))
        const out = []
        for (const m of ['ruler', 'paragraph', 'rsvp', 'autoscroll']) {
            f.setMode(m)
            const s0 = f.snapshot()
            await sleep(160)
            const s1 = f.snapshot()
            out.push({want: m, snap: s1, tickDelta: s1.tickCount - s0.tickCount, stepsDelta: s1.autoScrollSteps - s0.autoScrollSteps, paraDelta: s1.paraIndex - s0.paraIndex})
        }
        f.setMode('none')
        const doc = window.__reader.view.renderer.getContents()[0].doc
        const leftoverDim = doc.querySelectorAll('.ar-dim,.ar-cur').length
        const rulerHidden = !doc.querySelector('[data-ar-ruler]') || doc.querySelector('[data-ar-ruler]').style.display === 'none'
        return {out, noneSnap: f.snapshot(), leftoverDim, rulerHidden}
    }""")
    for item in modes["out"]:
        sn = item["snap"]
        assert sn["mode"] == item["want"], modes
        assert sn["activeTimers"] <= 1, sn
        if item["want"] == "ruler":
            assert sn["activeTimers"] == 0 and sn["rulerOn"] and sn["lineBoxesCount"] > 0, sn
        else:
            assert sn["activeTimers"] == 1, sn
            assert item["tickDelta"] > 0, item
        assert sn["rulerOn"] == (item["want"] == "ruler"), sn
    assert modes["noneSnap"]["activeTimers"] == 0 and modes["leftoverDim"] == 0 and modes["rulerHidden"], modes

    st_marks.append(("modes", time.perf_counter()))
    # 2. TTS takeover pauses and stops timer; hidden pauses; resume restarts single timer.
    tts_hidden = page.evaluate("""async () => {
        const f = window.__reader.focus
        const sleep = ms => new Promise(r => setTimeout(r, ms))
        f.setSpeed(12)
        f.setMode('rsvp')
        await sleep(70)
        const beforeTts = f.snapshot()
        window.dispatchEvent(new Event('ar:tts-start'))
        const afterTts = f.snapshot()
        f.resume()
        await sleep(50)
        const afterResume = f.snapshot()
        // Simulate page hidden via visibilityState getter override then restore.
        const proto = Object.getPrototypeOf(document)
        const origDesc = Object.getOwnPropertyDescriptor(proto, 'visibilityState') || Object.getOwnPropertyDescriptor(document, 'visibilityState')
        Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => 'hidden'})
        document.dispatchEvent(new Event('visibilitychange'))
        delete document.visibilityState
        const afterHidden = f.snapshot()
        window.dispatchEvent(new Event('pagehide'))
        return {beforeTts, afterTts, afterResume, afterHidden, afterPagehide: f.snapshot()}
    }""")
    assert tts_hidden["beforeTts"]["activeTimers"] == 1, tts_hidden
    assert tts_hidden["afterTts"]["paused"] and tts_hidden["afterTts"]["activeTimers"] == 0 and tts_hidden["afterTts"]["lastTtsPreempted"], tts_hidden["afterTts"]
    assert tts_hidden["afterResume"]["activeTimers"] == 1 and not tts_hidden["afterResume"]["paused"], tts_hidden["afterResume"]
    assert tts_hidden["afterHidden"]["activeTimers"] == 0 and tts_hidden["afterHidden"]["lastReason"] == "hidden", tts_hidden["afterHidden"]

    st_marks.append(("tts_hidden", time.perf_counter()))
    # 3. Immersive enter/exit via real button click; unavailable system fields stay empty.
    page.evaluate("() => { window.__reader.focus.setImmersive(false); window.__reader.focus.setImmersive(true) }")
    page.locator("[data-ar-immersive-bar='1']").wait_for(state="visible", timeout=2000)
    imm_fields = page.evaluate("""() => ({
        hostAttr: document.querySelector('[data-ar-host]') ? document.querySelector('[data-ar-host]').getAttribute('data-ar-immersive') : document.body.getAttribute('data-ar-immersive'),
        title: document.querySelector('[data-ar-ch-title]').textContent,
        clock: document.querySelector('[data-ar-clock]').textContent,
        bat: document.querySelector('[data-ar-battery]').textContent,
    })""")
    assert imm_fields["clock"] == "" and imm_fields["bat"] == "" and imm_fields["title"], imm_fields
    page.locator("[data-ar-immersive-exit='1']").click()
    page.wait_for_function("() => !window.__reader.focus.state.immersive", timeout=2000)

    st_marks.append(("immersive", time.perf_counter()))
    # 5. Session revoke on server -> adapter poll sees active:false and auto-disposes timers/listeners.
    page.evaluate("() => { window.__reader.focus.setMode('autoscroll'); }")
    pre_revoke = page.evaluate("() => window.__reader.focus.snapshot()")
    assert pre_revoke["activeTimers"] == 1, pre_revoke
    cl = b.post("/api/reader/pane/close", session_id=sid)
    assert cl.get("ok"), cl
    page.wait_for_function("() => window.__reader.disposed === true && window.__reader.focus.activeTimers === 0", timeout=2500)
    post_revoke = page.evaluate("() => ({disp: window.__reader.disposed, focusDisp: window.__reader.focus.state.disposed, timers: window.__reader.focus.activeTimers, cmdTimer: window.__reader.cmdTimer})")
    env.clock.measure("revoke_cleanup", post_revoke)
    assert post_revoke["disp"] and post_revoke["focusDisp"] and post_revoke["timers"] == 0 and post_revoke["cmdTimer"] is None, post_revoke
    st_marks.append(("revoke", time.perf_counter()))
    # 4. Resume UI on vue bookshelf: auto-open last book once; deleted book stays on shelf without loop.
    close_fn()
    cleanup_fns.remove(close_fn)
    if env.profile == "vue":
        rmarks = [("r0", time.perf_counter())]
        b.post("/api/reader/focus/prefs", resume_last_book=True, last_book_id=bk["book_id"], auto_speed=12, immersive=False)
        rmarks.append(("prefs1", time.perf_counter()))
        shell_url, browser, close_shell = open_shell_page(env, b)
        cleanup_fns.append(close_shell)
        rmarks.append(("shell_open", time.perf_counter()))
        ctx = browser.new_context(viewport={"width": 1200, "height": 800})
        rp = ctx.new_page()
        rp.set_default_timeout(2500)
        rp.goto(shell_url + "/#/", wait_until="domcontentloaded", timeout=5000)
        rmarks.append(("goto1", time.perf_counter()))
        rp.wait_for_function("bid => location.hash.includes('/book/' + bid)", arg=bk["book_id"], timeout=6500)
        rmarks.append(("hash_auto", time.perf_counter()))
        env.clock.measure("resume_auto_opened_url", rp.url)
        ctx.close()
        rmarks.append(("ctx_close", time.perf_counter()))

        b.post("/api/reader/focus/prefs", resume_last_book=True, last_book_id=bk["book_id"], auto_speed=12, immersive=False)
        b.req("/api/library/books/" + bk["book_id"], method="DELETE")
        rmarks.append(("delete_book", time.perf_counter()))
        ctx_d = browser.new_context(viewport={"width": 1200, "height": 800})
        dp = ctx_d.new_page()
        dp.set_default_timeout(2500)
        dp.goto(shell_url + "/#/", wait_until="domcontentloaded", timeout=5000)
        rmarks.append(("goto2", time.perf_counter()))
        dp.get_by_text("我的书架").wait_for(timeout=2500)
        rmarks.append(("shelf_text", time.perf_counter()))
        for _ in range(30):
            if b.req("/api/reader/focus/prefs")[1]["prefs"]["last_book_id"] == "":
                break
            dp.wait_for_timeout(50)
        rmarks.append(("cleared_poll", time.perf_counter()))
        assert b.req("/api/reader/focus/prefs")[1]["prefs"]["last_book_id"] == ""
        dp.wait_for_timeout(200)
        assert "/book/" not in dp.url, dp.url
        ctx_d.close()
        rmarks.append(("ctxd_close", time.perf_counter()))
        env.clock.measure("deleted_resume_stays_shelf", True)
        env.clock.measure("resume_sub_steps", [(rmarks[i][0], round(rmarks[i+1][1]-rmarks[i][1], 3)) for i in range(len(rmarks)-1)])
        st_marks.append(("resume_ui", time.perf_counter()))
        env.clock.measure("v04b_sections", [(st_marks[i][0], round(st_marks[i+1][1]-st_marks[i][1], 3)) for i in range(len(st_marks)-1)])

    env.clock.mark_body_done()


T03_CASES = {
    "V-04a": case_V_04a,
    "V-04b": case_V_04b,
}
