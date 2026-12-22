// reader-focus.js — READER-015 快捷键动作表解析、专注推进、标尺与沉浸（T-03）。
// 推进源互斥：timers 为真实 setInterval 句柄集合，任何切换先 clear 全部旧句柄，
// 集合大小恒 ≤1。隐藏、朗读接管、会话撤销或关闭立即清空句柄并停止推进。

export const ACTION_IDS = ['next_page', 'prev_page', 'page_down', 'page_up', 'toggle_auto_scroll', 'toggle_focus', 'toggle_ruler', 'pause_auto']

export const FALLBACK_BINDINGS = [
    { action: 'next_page', key: 'ArrowRight', ctrl: false, alt: false, shift: false },
    { action: 'prev_page', key: 'ArrowLeft', ctrl: false, alt: false, shift: false },
    { action: 'page_down', key: 'PageDown', ctrl: false, alt: false, shift: false },
    { action: 'page_up', key: 'PageUp', ctrl: false, alt: false, shift: false },
    { action: 'toggle_auto_scroll', key: 'a', ctrl: false, alt: false, shift: false },
    { action: 'toggle_focus', key: 'f', ctrl: false, alt: false, shift: false },
    { action: 'toggle_ruler', key: 'r', ctrl: false, alt: false, shift: false },
    { action: 'pause_auto', key: 'p', ctrl: false, alt: false, shift: false },
]

export function isInputTarget(t) {
    if (!t) return false
    const tag = String(t.tagName || '').toLowerCase()
    return tag === 'input' || tag === 'textarea' || tag === 'select' || !!t.isContentEditable
}

export function resolveKeyAction(e, bindings, opts = {}) {
    if (!e || e.isComposing || e.keyCode === 229) return null
    if (isInputTarget(e.target) && !opts.allowInput) return null
    const list = Array.isArray(bindings) ? bindings : FALLBACK_BINDINGS
    for (const b of list) {
        const bk = String(b.key || '')
        const ek = String(e.key || '')
        const keyEq = bk.length === 1 ? bk.toLowerCase() === ek.toLowerCase() : bk === ek
        if (!keyEq) continue
        if (!!b.ctrl !== !!e.ctrlKey || !!b.alt !== !!e.altKey) continue
        if (bk.length === 1 && !!b.shift !== !!e.shiftKey) continue
        return b.action
    }
    return null
}

export function computeLineBoxes(doc, maxBoxes = 80) {
    const boxes = []
    if (!doc || !doc.body || !doc.defaultView) return boxes
    const win = doc.defaultView
    const blocks = Array.from(doc.querySelectorAll('p, li, blockquote, h1, h2, h3')).slice(0, 60)
    for (const el of blocks) {
        const r = doc.createRange()
        try { r.selectNodeContents(el) } catch (e) { continue }
        const rects = Array.from(r.getClientRects() || [])
        const byTop = new Map()
        for (const q of rects) {
            if (q.width < 4 || q.height < 4) continue
            const key = Math.round(q.top * 2) / 2
            const prev = byTop.get(key)
            if (!prev) byTop.set(key, { top: q.top, left: q.left, right: q.right, bottom: q.bottom })
            else {
                prev.left = Math.min(prev.left, q.left)
                prev.top = Math.min(prev.top, q.top)
                prev.right = Math.max(prev.right, q.right)
                prev.bottom = Math.max(prev.bottom, q.bottom)
            }
        }
        for (const b of byTop.values()) {
            boxes.push({ top: b.top + win.scrollY, left: b.left + win.scrollX, width: b.right - b.left, height: b.bottom - b.top, viewTop: b.top, viewLeft: b.left })
            if (boxes.length >= maxBoxes) return boxes
        }
    }
    boxes.sort((a, b) => a.top - b.top)
    return boxes
}

export function setupFocusModes(ctx) {
    const { host, view, book, getContents, apiRoot, onStatus, onAction, onImmersiveChange } = ctx
    const say = m => { try { if (onStatus) onStatus(m) } catch (e) { /* noop */ } }
    const timers = new Set()
    const state = {
        mode: 'none', running: false, paused: false, speed: 12,
        rulerOn: false, immersive: false, autoScrollSteps: 0, paraIndex: 0, rsvpIndex: 0,
        tokens: [], sourceText: '', lineBoxesCount: 0, rulerLine: 0,
        lastReason: '', lastTtsPreempted: false, disposed: false, tickCount: 0,
        lastAction: '', navSeq: 0,
    }
    let bindings = FALLBACK_BINDINGS.map(b => ({ ...b }))
    let rulerEl = null
    let rsvpOv = null
    let immOv = null
    let currentSection = 0
    const listeners = []

    const on = (target, type, fn, opts) => { target.addEventListener(type, fn, opts); listeners.push(() => target.removeEventListener(type, fn, opts)) }

    function activeTimerCount() { return timers.size }
    function stopTimers() {
        for (const id of timers) clearInterval(id)
        timers.clear()
    }
    function intervalMs() { return Math.max(60, Math.round(1200 / Math.max(1, state.speed))) }

    function activeDoc() {
        const cs = getContents() || []
        for (const c of cs) if (c.index === currentSection) return c.doc
        return cs.length ? cs[0].doc : null
    }

    function ensureDocStyle(doc) {
        if (!doc || !doc.head || doc.querySelector('style[data-ar-focus-style]')) return
        const st = doc.createElement('style')
        st.setAttribute('data-ar-focus-style', '1')
        st.textContent = '.ar-dim{opacity:.32 !important}.ar-cur{opacity:1 !important;background:rgba(19,104,93,.10) !important}'
        doc.head.appendChild(st)
    }

    function showRuler() {
        const doc = activeDoc()
        if (!doc || !doc.body) return false
        const boxes = computeLineBoxes(doc)
        state.lineBoxesCount = boxes.length
        if (!boxes.length) return false
        if (!rulerEl || rulerEl.ownerDocument !== doc || !rulerEl.isConnected) {
            rulerEl = doc.createElement('div')
            rulerEl.setAttribute('data-ar-ruler', '1')
            rulerEl.style.cssText = 'position:absolute;pointer-events:none;background:rgba(19,104,93,.14);border-top:1px solid rgba(19,104,93,.35);border-bottom:1px solid rgba(19,104,93,.35);z-index:6;transition:none;'
            doc.body.appendChild(rulerEl)
        }
        rulerEl.style.display = 'block'
        snapRuler(state.rulerLine)
        return true
    }

    function snapRuler(idx) {
        const doc = activeDoc()
        if (!doc) return null
        const boxes = computeLineBoxes(doc)
        state.lineBoxesCount = boxes.length
        if (!boxes.length || !rulerEl) return null
        const n = ((idx % boxes.length) + boxes.length) % boxes.length
        state.rulerLine = n
        const b = boxes[n]
        const win = doc.defaultView
        rulerEl.style.left = b.left + 'px'
        rulerEl.style.top = b.top + 'px'
        rulerEl.style.width = b.width + 'px'
        rulerEl.style.height = b.height + 'px'
        state.rulerRect = { top: b.top, left: b.left, width: b.width, height: b.height }
        return state.rulerRect
    }

    function hideRuler() {
        if (rulerEl) { try { rulerEl.style.display = 'none' } catch (e) { /* noop */ } }
    }

    function clearParaHighlights() {
        const doc = activeDoc()
        if (!doc) return
        doc.querySelectorAll('.ar-dim,.ar-cur').forEach(el => { el.classList.remove('ar-dim'); el.classList.remove('ar-cur') })
    }

    function paragraphs() {
        const doc = activeDoc()
        if (!doc) return []
        return Array.from(doc.querySelectorAll('p, li, blockquote')).filter(el => (el.textContent || '').trim().length > 0)
    }

    function highlightParagraph() {
        const ps = paragraphs()
        if (!ps.length) return false
        ensureDocStyle(activeDoc())
        clearParaHighlights()
        const n = Math.max(0, Math.min(ps.length - 1, state.paraIndex))
        state.paraIndex = n
        ps.forEach((p, i) => p.classList.add(i === n ? 'ar-cur' : 'ar-dim'))
        state.currentParaText = (ps[n].textContent || '').trim()
        try { ps[n].scrollIntoView({ block: 'center', behavior: 'auto' }) } catch (e) { /* noop */ }
        return true
    }

    function ensureRsvpOverlay() {
        if (rsvpOv && rsvpOv.isConnected) return rsvpOv
        rsvpOv = document.createElement('div')
        rsvpOv.setAttribute('data-ar-rsvp-overlay', '1')
        rsvpOv.style.cssText = 'position:absolute;left:50%;top:16px;transform:translateX(-50%);z-index:65;background:rgba(25,45,44,.94);color:#FBF9F2;border-radius:10px;padding:12px 26px;font:700 28px/1.3 SimSun,serif;box-shadow:0 8px 24px rgba(0,0,0,.2);text-align:center;min-width:140px'
        const w = document.createElement('div')
        w.setAttribute('data-ar-rsvp-word', '1')
        const ctrl = document.createElement('div')
        ctrl.style.cssText = 'font:11px system-ui;margin-top:4px;color:#BFE3D2'
        ctrl.setAttribute('data-ar-rsvp-status', '1')
        rsvpOv.append(w, ctrl)
        host.appendChild(rsvpOv)
        return rsvpOv
    }

    function showRsvpToken() {
        const ov = ensureRsvpOverlay()
        ov.style.display = 'block'
        ov.querySelector('[data-ar-rsvp-word]').textContent = state.tokens[state.rsvpIndex] || ''
        ov.querySelector('[data-ar-rsvp-status]').textContent = (state.rsvpIndex + 1) + ' / ' + state.tokens.length + (state.paused ? ' · 已暂停' : '')
    }

    function tokenize(text) {
        return (String(text || '').match(/[A-Za-z0-9]+|[\u4e00-\u9fff]{1,2}|[^\s]/g) || []).slice(0, 5000)
    }

    function runTick() {
        if (state.disposed) { stopTimers(); return }
        state.tickCount++
        if (state.mode === 'autoscroll') {
            state.autoScrollSteps++
            const doc = activeDoc()
            try { if (doc && doc.defaultView) doc.defaultView.scrollBy(0, Math.max(2, Math.round(state.speed / 3))) } catch (e) { /* noop */ }
            try { if (view.renderer) view.renderer.scrollTop = (view.renderer.scrollTop || 0) + Math.max(2, Math.round(state.speed / 3)) } catch (e) { /* noop */ }
        } else if (state.mode === 'paragraph') {
            const ps = paragraphs()
            if (state.paraIndex < ps.length - 1) { state.paraIndex++; highlightParagraph() }
            else { state.paused = true; state.lastReason = 'end_reached'; stopTimers(); highlightParagraph() }
        } else if (state.mode === 'rsvp') {
            if (state.rsvpIndex < state.tokens.length - 1) { state.rsvpIndex++; showRsvpToken() }
            else { state.paused = true; state.lastReason = 'end_reached'; stopTimers(); showRsvpToken() }
        }
    }

    function startTimer() {
        stopTimers()
        const id = setInterval(runTick, intervalMs())
        timers.add(id)
    }

    function setMode(next) {
        if (state.disposed) return { ok: false, error: 'disposed' }
        if (!['none', 'ruler', 'autoscroll', 'paragraph', 'rsvp'].includes(next)) return { ok: false, error: 'bad_mode' }
        stopTimers()
        clearParaHighlights()
        if (next !== 'rsvp' && rsvpOv) rsvpOv.style.display = 'none'
        state.mode = next
        state.paused = false
        state.lastReason = 'enter:' + next
        state.rulerOn = next === 'ruler'
        hideRuler()
        if (next === 'none') {
            state.running = false
            return snapshot()
        }
        if (next === 'ruler') {
            state.running = true
            showRuler()
            return snapshot()
        }
        state.running = true
        if (next === 'autoscroll') {
            // Nothing else advances; start single timer.
            startTimer()
        } else if (next === 'paragraph') {
            state.paraIndex = 0
            highlightParagraph()
            startTimer()
        } else if (next === 'rsvp') {
            const doc = activeDoc()
            const text = doc && doc.body ? (doc.body.innerText || doc.body.textContent || '') : ''
            state.sourceText = text
            state.tokens = tokenize(text)
            state.rsvpIndex = 0
            showRsvpToken()
            startTimer()
        }
        return snapshot()
    }

    function pause(reason) {
        stopTimers()
        if (state.mode !== 'none' && state.mode !== 'ruler') state.paused = true
        state.lastReason = reason || 'pause'
        if (state.mode === 'rsvp') showRsvpToken()
        return snapshot()
    }

    function resume() {
        if (state.disposed) return snapshot()
        if (state.mode === 'autoscroll' || state.mode === 'paragraph' || state.mode === 'rsvp') {
            state.paused = false
            state.running = true
            state.lastReason = 'resume'
            startTimer()
        }
        return snapshot()
    }

    function setSpeed(n) {
        const s = Math.max(1, Math.min(120, Math.round(Number(n) || 12)))
        state.speed = s
        if (!state.paused && (state.mode === 'autoscroll' || state.mode === 'paragraph' || state.mode === 'rsvp')) startTimer()
        return snapshot()
    }

    function toggleRuler() {
        return setMode(state.mode === 'ruler' ? 'none' : 'ruler')
    }

    function toggleAutoScroll() {
        if (state.mode === 'autoscroll' && !state.paused) return pause('toggle_auto_scroll')
        return setMode('autoscroll')
    }

    function snapshot() {
        return {
            mode: state.mode, running: state.running, paused: state.paused, speed: state.speed,
            activeTimers: activeTimerCount(), rulerOn: state.rulerOn, immersive: state.immersive,
            autoScrollSteps: state.autoScrollSteps, paraIndex: state.paraIndex, rsvpIndex: state.rsvpIndex,
            tokensCount: state.tokens.length, tickCount: state.tickCount, lastReason: state.lastReason,
            lastTtsPreempted: state.lastTtsPreempted, disposed: state.disposed,
            lineBoxesCount: state.lineBoxesCount, rulerLine: state.rulerLine,
            lastAction: state.lastAction, navSeq: state.navSeq,
        }
    }

    function setImmersive(onFlag) {
        state.immersive = !!onFlag
        host.setAttribute('data-ar-immersive', state.immersive ? 'true' : 'false')
        if (!immOv) {
            immOv = document.createElement('div')
            immOv.setAttribute('data-ar-immersive-bar', '1')
            immOv.style.cssText = 'position:absolute;left:0;right:0;bottom:0;z-index:55;background:rgba(251,249,242,.94);color:#192D2C;border-top:1px solid #D8D3C6;padding:6px 14px;font:12px system-ui;display:none'
            host.appendChild(immOv)
        }
        if (!state.immersive) { immOv.style.display = 'none'; try { onImmersiveChange && onImmersiveChange(false) } catch (e) {} return snapshot() }
        immOv.style.display = 'block'
        immOv.replaceChildren()
        const title = document.createElement('span')
        title.setAttribute('data-ar-ch-title', '1')
        title.textContent = '第 ' + (currentSection + 1) + ' 节'
        const ticks = document.createElement('span')
        ticks.setAttribute('data-ar-ch-ticks', '1')
        const nTicks = Math.max(1, (book.sections || []).length)
        ticks.textContent = Array.from({ length: nTicks }, (_, i) => i + 1 === currentSection + 1 ? '●' : '·').join('')
        ticks.style.cssText = 'margin:0 12px;color:#13685D;letter-spacing:3px'
        const prog = document.createElement('span')
        prog.setAttribute('data-ar-progress-text', '1')
        const ratio = Math.max(0, Math.min(1, (state.rsvpIndex || state.paraIndex || 0) / Math.max(1, state.tokens.length || state.lineBoxesCount || 100)))
        const pct = Math.round(ratio * 100)
        prog.textContent = pct + '%'
        const rem = document.createElement('span')
        rem.setAttribute('data-ar-remain-text', '1')
        rem.textContent = '剩余 ' + Math.max(0, 100 - pct) + '%'
        rem.style.cssText = 'margin-left:10px;color:#5A726C'
        // Unavailable system fields intentionally remain empty.
        const clock = document.createElement('span')
        clock.setAttribute('data-ar-clock', '1')
        clock.textContent = ''
        const bat = document.createElement('span')
        bat.setAttribute('data-ar-battery', '1')
        bat.textContent = ''
        bat.style.cssText = 'margin-left:8px'
        const exitB = document.createElement('button')
        exitB.setAttribute('data-ar-immersive-exit', '1')
        exitB.textContent = '退出 (F)'
        exitB.style.cssText = 'float:right;padding:2px 10px;border:1px solid #C9D6CE;border-radius:5px;background:#FBF9F2;cursor:pointer'
        exitB.addEventListener('click', () => setImmersive(false))
        immOv.append(title, ticks, prog, rem, clock, bat, exitB)
        try { onImmersiveChange && onImmersiveChange(true) } catch (e) {}
        return snapshot()
    }

    async function reloadBindings() {
        try {
            const r = await fetch(apiRoot + '/api/reader/keybindings')
            let body = await r.json()
            if (typeof body === 'string') body = JSON.parse(body)
            if (body && Array.isArray(body.bindings) && body.bindings.length) {
                // API returns partial custom list merged with defaults on backend or full list.
                const base = FALLBACK_BINDINGS.map(b => ({ ...b }))
                for (const nb of body.bindings) {
                    const i = base.findIndex(x => x.action === nb.action)
                    if (i >= 0) base[i] = { action: nb.action, key: nb.key, ctrl: !!nb.ctrl, alt: !!nb.alt, shift: !!nb.shift }
                    else base.push({ ...nb })
                }
                bindings = base
            }
        } catch (e) { say('keybindings fetch failed: ' + e) }
        window.__reader.bindings = bindings
        return bindings
    }

    function isRtlDirection() {
        try {
            if (typeof ctx.isRtl === 'function') return !!ctx.isRtl()
        } catch (e) { /* fall through */ }
        const doc = activeDoc() || document
        try {
            const bodyDir = doc.body && doc.defaultView ? doc.defaultView.getComputedStyle(doc.body).direction : ''
            const htmlDir = doc.documentElement ? doc.documentElement.dir : ''
            const cs = doc.defaultView && doc.body ? doc.defaultView.getComputedStyle(doc.body) : null
            return bodyDir === 'rtl' || htmlDir === 'rtl' || (cs && cs.direction === 'rtl') || false
        } catch (e) { return false }
    }

    function handleAction(action) {
        state.lastAction = action
        state.navSeq = (state.navSeq || 0) + 1
        try { host.setAttribute('data-ar-last-action', action); host.setAttribute('data-ar-key-seq', String(state.navSeq)) } catch (e) {}
        try { onAction && onAction(action) } catch (e) {}
        if (action === 'next_page' || action === 'page_down') { view.renderer.next(); return true }
        if (action === 'prev_page' || action === 'page_up') { view.renderer.prev(); return true }
        if (action === 'toggle_auto_scroll') { toggleAutoScroll(); return true }
        if (action === 'toggle_focus') { setImmersive(!state.immersive); return true }
        if (action === 'toggle_ruler') { toggleRuler(); return true }
        if (action === 'pause_auto') { state.paused ? resume() : pause('key'); return true }
        return false
    }

    function handleKey(e, fromSectionDoc) {
        if (e.defaultPrevented) return false
        // Selection has priority over turning pages for plain arrow keys.
        if (e.key === 'ArrowLeft' || e.key === 'ArrowRight' || e.key === 'ArrowUp' || e.key === 'ArrowDown') {
            const t = e.target
            if (!isInputTarget(t)) {
                try {
                    const doc = (t && t.nodeType === 9) ? t : ((t && t.ownerDocument) || document)
                    const sel = doc.getSelection && doc.getSelection()
                    if (sel && !sel.isCollapsed && !e.shiftKey) return false
                } catch (err) { /* noop */ }
            }
        }
        let act = resolveKeyAction(e, bindings)
        if (!act) return false
        if (isRtlDirection() && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
            if (act === 'next_page') act = 'prev_page'
            else if (act === 'prev_page') act = 'next_page'
        }
        e.preventDefault()
        handleAction(act)
        return true
    }

    on(document, 'visibilitychange', () => {
        if (document.visibilityState !== 'visible') pause('hidden')
    })
    on(window, 'pagehide', () => pause('pagehide'))
    on(window, 'ar:tts-start', () => {
        state.lastTtsPreempted = true
        pause('tts_takeover')
    })
    on(window, 'ar:resize', () => { if (state.rulerOn) refreshRuler() })

    function refreshRuler() {
        if (!state.rulerOn) return null
        const doc = activeDoc()
        if (!doc) return null
        const boxes = computeLineBoxes(doc)
        state.lineBoxesCount = boxes.length
        if (!boxes.length || !rulerEl) return null
        // Re-anchor to nearest line box to previous top so reflow keeps line alignment.
        const prevTop = state.rulerRect ? state.rulerRect.top : 0
        let best = 0
        for (let i = 0; i < boxes.length; i++) if (Math.abs(boxes[i].top - prevTop) < Math.abs(boxes[best].top - prevTop)) best = i
        return snapRuler(best)
    }

    reloadBindings()
    const api = {
        snapshot, setMode, pause, resume, setSpeed, toggleRuler, toggleAutoScroll, setImmersive,
        refreshRuler, snapRuler, handleKey, handleAction, reloadBindings, isRtlDirection,
        lineBoxes: () => computeLineBoxes(activeDoc()),
        get bindings() { return bindings },
        state,
        get activeTimers() { return activeTimerCount() },
        dispose() {
            if (state.disposed) return
            state.disposed = true
            state.running = false
            stopTimers()
            clearParaHighlights()
            hideRuler()
            if (rsvpOv) rsvpOv.style.display = 'none'
            if (immOv) immOv.style.display = 'none'
            for (const off of listeners) { try { off() } catch (e) { /* noop */ } }
        },
    }
    return api
}
