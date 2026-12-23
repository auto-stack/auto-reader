import { FootnoteHandler } from './foliate-footnotes.js'
// assist-engine-017.js — READER-017 选区动作、查词/翻译/问答卡片、授权弹窗、
// 双语显示层、朗读会话与跟随（EPUB engine-adapter 与 PDF pdf-host 共用）。
// 原文结构保护：双语用 data-assist-trans 属性 + ::after CSS 内容显示（零 DOM 元素
// 插入、不进 textContent/CFI）；朗读临时强调用宿主层覆盖框（不写批注不改 DOM 文本）。

export async function apiJson(url, body, method = 'POST') {
    try {
        const opt = { method, headers: { 'Content-Type': 'application/json' } }
        if (body !== undefined && method !== 'GET') opt.body = JSON.stringify(body)
        const r = await fetch(url, opt)
        let v = await r.json().catch(() => null)
        for (let i = 0; i < 3 && typeof v === 'string'; i++) {
            try { v = JSON.parse(v) } catch (e) { break }
        }
        if (v && typeof v === 'object') return v
        return { ok: false, code: 'http_error', status: r.status }
    } catch (e) {
        return { ok: false, code: 'network_error', message: String(e) }
    }
}

export function postAssist(apiRoot, path, inputObj) {
    return apiJson(apiRoot + path, { input_json: JSON.stringify(inputObj || {}) }, 'POST')
}

function uid() {
    try { if (crypto && crypto.randomUUID) return crypto.randomUUID() } catch (e) {}
    return 'r-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 10)
}

const SAFE_TAGS = new Set(['B', 'STRONG', 'I', 'EM', 'U', 'P', 'BR', 'DIV', 'SPAN', 'UL', 'OL', 'LI', 'HR', 'PRE', 'H3', 'H4', 'SMALL'])
const DROP_TAGS = new Set(['SCRIPT', 'STYLE', 'IFRAME', 'OBJECT', 'EMBED', 'LINK', 'META', 'SVG'])

export function sanitizeRichHtml(html) {
    const frag = document.createDocumentFragment()
    const doc = new DOMParser().parseFromString(String(html || ''), 'text/html')
    const clean = (src, dst) => {
        for (const ch of src.childNodes) {
            if (ch.nodeType === Node.TEXT_NODE) {
                dst.appendChild(document.createTextNode(ch.data || ''))
            } else if (ch.nodeType === Node.ELEMENT_NODE) {
                if (DROP_TAGS.has(ch.tagName)) continue
                if (SAFE_TAGS.has(ch.tagName)) {
                    const el = document.createElement(ch.tagName.toLowerCase())
                    clean(ch, el)
                    dst.appendChild(el)
                } else {
                    clean(ch, dst)
                }
            }
        }
    }
    clean(doc.body || doc, frag)
    return frag
}

function isDarkTheme(host) {
    try {
        const cls = String(document.documentElement.className || '') + ' ' + String(document.body.className || '')
        if (/\bdark\b/.test(cls)) return true
        const bg = getComputedStyle(host || document.body).backgroundColor || ''
        const m = bg.match(/\d+/g)
        if (m && m.length >= 3) {
            const lum = (Number(m[0]) + Number(m[1]) + Number(m[2])) / 3
            return lum < 100
        }
    } catch (e) {}
    return false
}

export function createAssistDomApi(env) {
    // env: { getHost, apiRoot, apiOrigin, bookId, sourceHash, sessionId, getSelectionPayload, onJumpCitation, onTranslateText, getCurrentChapter }
    const localState = {
        panel: null,
        selSeq: 0,
        activeReqId: '',
        lastLookup: null,
        lastCardId: '',
        lastExampleId: '',
        lastPreview: null,
        noteIntentId: '',
        footnoteMode: false,
    }

    const nextSelSeq = () => {
        const w = window
        w.__readerAssistSeq = (w.__readerAssistSeq || 0) + 1
        localState.selSeq = w.__readerAssistSeq
        return localState.selSeq
    }

    function ensurePanel() {
        const host = env.getHost()
        if (localState.panel && localState.panel.isConnected) return localState.panel
        const p = document.createElement('div')
        p.setAttribute('data-assist-panel', '1')
        p.style.cssText = 'position:absolute;right:12px;top:12px;width:min(400px,calc(100% - 24px));max-height:82%;overflow:auto;z-index:65;border-radius:12px;padding:10px 12px;box-shadow:0 8px 28px rgba(0,0,0,.22);font:13px/1.5 system-ui,-apple-system,sans-serif;'
        p.style.display = 'none'
        host.appendChild(p)
        localState.panel = p
        const applyTheme = () => {
            const narrow = (host.clientWidth || window.innerWidth || 1200) < 520
            const dark = isDarkTheme(host)
            p.setAttribute('data-assist-theme', dark ? 'dark' : 'light')
            p.style.background = dark ? '#1b2624' : '#fbf9f2'
            p.style.color = dark ? '#efe8d8' : '#192d2c'
            p.style.border = dark ? '1px solid #35514b' : '1px solid rgba(19,104,93,.28)'
            if (narrow) {
                p.style.left = '8px'
                p.style.right = '8px'
                p.style.bottom = '8px'
                p.style.top = 'auto'
                p.style.width = 'auto'
                p.style.maxHeight = '68%'
            } else {
                p.style.left = 'auto'
                p.style.right = '12px'
                p.style.bottom = 'auto'
                p.style.top = '12px'
                p.style.width = 'min(400px,calc(100% - 24px))'
                p.style.maxHeight = '82%'
            }
        }
        applyTheme()
        window.addEventListener('resize', applyTheme)
        return p
    }

    function mkBtn(label, attrObj, onClick) {
        const b = document.createElement('button')
        b.type = 'button'
        b.textContent = label
        b.style.cssText = 'margin:3px 4px 3px 0;padding:4px 9px;border-radius:7px;border:1px solid rgba(19,104,93,.35);background:transparent;color:inherit;cursor:pointer;font-size:12px;'
        for (const k of Object.keys(attrObj || {})) b.setAttribute(k, attrObj[k])
        if (onClick) b.addEventListener('click', ev => { ev.preventDefault(); ev.stopPropagation(); onClick(ev) })
        return b
    }

    function closePanel() {
        localState.activeReqId = ''
        const p = localState.panel
        if (p) p.style.display = 'none'
        const host = env.getHost()
        for (const el of host.querySelectorAll('[data-assist-note-preview-box]')) el.remove()
        window.__readerAssistPanelOpen = false
        window.__readerAssistFocusReturned = true
        try {
            const payload = env.getSelectionPayload ? env.getSelectionPayload() : null
            if (payload && payload.range) {
                const doc = payload.range.startContainer.ownerDocument
                const win = doc.defaultView
                if (win) win.focus()
                const sel = doc.getSelection()
                if (sel) { sel.removeAllRanges(); sel.addRange(payload.range) }
            }
        } catch (e) {}
    }

    function openPanelShell(title, quoteText) {
        const p = ensurePanel()
        p.replaceChildren()
        p.style.display = 'block'
        window.__readerAssistPanelOpen = true
        const top = document.createElement('div')
        top.style.cssText = 'display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px;'
        const h = document.createElement('strong')
        h.textContent = title
        const x = mkBtn('×', { 'data-assist-panel-close': '1', title: '关闭并归还焦点' }, closePanel)
        x.style.fontSize = '16px'
        top.appendChild(h)
        top.appendChild(x)
        p.appendChild(top)
        if (quoteText) {
            const q = document.createElement('div')
            q.setAttribute('data-assist-quote', '1')
            q.style.cssText = 'font-family:serif;font-size:15px;margin-bottom:6px;padding:4px 6px;border-left:3px solid #13685d;background:rgba(19,104,93,.06);'
            q.textContent = quoteText
            p.appendChild(q)
        }
        return p
    }

    function openConsentModal(opts) {
        const host = env.getHost()
        for (const old of host.querySelectorAll('[data-consent-modal]')) old.remove()
        const selPrev = opts.selectionPreview || opts.preview
        const ctxPrev = opts.contextPreview || selPrev
        const wrap = document.createElement('div')
        wrap.setAttribute('data-consent-modal', '1')
        wrap.style.cssText = 'position:fixed;inset:0;z-index:95;display:flex;align-items:center;justify-content:center;background:rgba(0,0,0,.35);font:13px/1.5 system-ui,sans-serif;'
        const box = document.createElement('div')
        box.style.cssText = 'width:min(460px,92%);max-height:88%;overflow:auto;background:#fbf9f2;color:#192d2c;border-radius:14px;padding:16px;box-shadow:0 16px 40px rgba(0,0,0,.3);'
        const h = document.createElement('h3')
        h.style.cssText = 'margin:0 0 8px;font-size:16px;'
        h.textContent = opts.title || '在线查询授权'
        const meta = document.createElement('div')
        meta.setAttribute('data-consent-meta', '1')
        meta.style.cssText = 'font-size:12px;margin-bottom:8px;'
        const payloadBox = document.createElement('pre')
        payloadBox.setAttribute('data-consent-text', '1')
        payloadBox.style.cssText = 'white-space:pre-wrap;background:rgba(19,104,93,.08);padding:8px;border-radius:8px;font:12px/1.5 system-ui;max-height:140px;overflow:auto;'
        const label = document.createElement('label')
        label.style.cssText = 'display:flex;align-items:center;gap:6px;margin:8px 0;cursor:pointer;'
        const cb = document.createElement('input')
        cb.type = 'checkbox'
        cb.checked = true
        cb.setAttribute('data-consent-only-sel', '1')
        label.appendChild(cb)
        label.appendChild(document.createTextNode('仅发送选区'))
        const fill = () => {
            const useCtx = !cb.checked
            const pv = useCtx ? ctxPrev : selPrev
            meta.textContent = `接收方：${pv.host || pv.provider} · 用途：${pv.purpose || '在线查询'} · 提供方：${pv.provider}`
            payloadBox.textContent = pv.text_to_send || pv.url || ''
        }
        cb.addEventListener('change', fill)
        fill()
        const row = document.createElement('div')
        row.style.cssText = 'display:flex;justify-content:flex-end;gap:8px;margin-top:10px;'
        const cancel = mkBtn('取消', { 'data-consent-cancel': '1' }, () => { wrap.remove(); if (opts.onCancel) opts.onCancel() })
        const allow = mkBtn('允许一次', { 'data-consent-allow': '1' }, async () => {
            allow.disabled = true
            const pv = cb.checked ? selPrev : ctxPrev
            const mint2 = await postAssist(env.apiRoot, '/api/reader/assist/consent/once', {
                provider: pv.provider, url: pv.url, body: pv.body || '', text_kind: pv.text_kind || 'selection', purpose: pv.purpose || '在线查询', enable_network: 1,
            })
            allow.disabled = false
            if (mint2 && mint2.ok && mint2.grant_id) {
                wrap.remove()
                if (opts.onAllow) opts.onAllow(mint2.grant_id, pv.provider)
            } else {
                meta.textContent = '授权生成失败：' + ((mint2 && (mint2.code || mint2.message)) || '未知错误')
            }
        })
        row.appendChild(cancel)
        row.appendChild(allow)
        box.appendChild(h)
        box.appendChild(meta)
        box.appendChild(payloadBox)
        box.appendChild(label)
        box.appendChild(row)
        wrap.appendChild(box)
        host.appendChild(wrap)
        return wrap
    }

    function firstGlossSummary(res) {
        for (const pr of (res.local_results || [])) {
            for (const m of (pr.matches || [])) {
                const t = (m.plain_text || m.definition || '').trim()
                if (t) return t.split('\n')[0].slice(0, 120)
            }
        }
        for (const pr of (res.online_results || [])) {
            if (pr.glosses && pr.glosses.length) return String(pr.glosses[0]).slice(0, 120)
            if (pr.definition) return String(pr.definition).slice(0, 120)
        }
        return ''
    }

    async function addVocabFromResult(res, payload) {
        const word = (payload.word || payload.quote || '').trim()
        const srcVerified = res && res.save_source_enabled ? 1 : 0
        if (!srcVerified) return { ok: false, code: 'source_unverified' }
        const meaning = firstGlossSummary(res)
        const ch = Number(payload.chapter || payload.spine_index || (env.getCurrentChapter ? env.getCurrentChapter() : 1) || 1)
        const r = await postAssist(env.apiRoot, '/api/reader/assist/vocab/add', {
            word,
            lemma: payload.lemma || word.toLowerCase(),
            lang: payload.lang || 'en',
            meaning,
            translation: payload.translation || '',
            book_id: env.bookId,
            source_hash: env.sourceHash,
            chapter: ch,
            locator_json: payload.locatorJson || '',
            para_pi: payload.para_pi != null ? payload.para_pi : -1,
            quote: payload.quote || word,
            sentence: payload.sentence || payload.quote || word,
            context_before: payload.context_before || '',
            context_after: payload.context_after || '',
            source_verified: srcVerified,
        })
        if (r && r.ok) {
            localState.lastCardId = r.card_id
            localState.lastExampleId = (r.card && r.card.examples && r.card.examples.length) ? r.card.examples[r.card.examples.length - 1].ex_id : ''
        }
        return r
    }

    function showNotePreviewModal(cardId, exampleId, previewRes) {
        const host = env.getHost()
        for (const old of host.querySelectorAll('[data-note-preview-box]')) old.remove()
        const box = document.createElement('div')
        box.setAttribute('data-note-preview-box', '1')
        box.style.cssText = 'margin-top:8px;padding:8px;border:1px solid rgba(19,104,93,.4);border-radius:10px;background:rgba(19,104,93,.06);'
        const pre = document.createElement('pre')
        pre.setAttribute('data-note-preview-text', '1')
        pre.style.cssText = 'white-space:pre-wrap;font:12px/1.5 system-ui;max-height:150px;overflow:auto;margin:0 0 6px;'
        pre.textContent = (previewRes && previewRes.preview_text) || (previewRes && (previewRes.code || previewRes.message)) || '预览失败'
        box.appendChild(pre)
        if (previewRes && previewRes.ok) {
            localState.noteIntentId = previewRes.intent_id
            const status = document.createElement('div')
            status.setAttribute('data-note-save-status', '1')
            status.setAttribute('data-note-status', 'previewed')
            status.style.cssText = 'margin:4px 0;font-size:12px;'
            status.textContent = '预览已生成（尚未写入 Notes）'
            const sendOnce = async () => {
                status.textContent = '正在写入 Notes…'
                status.setAttribute('data-note-status', 'sending')
                const r = await apiJson(env.apiRoot + '/api/reader/assist/vocab/note-save', { intent_id: localState.noteIntentId })
                const intent = (r && r.intent) || {}
                const st = intent.status || (r && r.code) || 'error'
                status.setAttribute('data-note-status', st)
                status.setAttribute('data-note-id', intent.note_id || '')
                if (st === 'confirmed') {
                    status.textContent = '已写入 Notes（ID：' + (intent.note_id || '') + '）'
                } else {
                    status.textContent = 'Notes 未连通/未完成：' + (intent.last_error || st || '') + '（意图已保留，可重试）'
                }
            }
            const row = document.createElement('div')
            row.appendChild(mkBtn('确认写入 Notes', { 'data-note-confirm': '1' }, sendOnce))
            row.appendChild(mkBtn('重试写入', { 'data-note-retry': '1' }, sendOnce))
            row.appendChild(mkBtn('取消', { 'data-note-cancel': '1' }, () => box.remove()))
            box.appendChild(status)
            box.appendChild(row)
        }
        const target = localState.panel || host
        target.appendChild(box)
    }

    async function doNotePreview(cardId, exampleId) {
        const r = await postAssist(env.apiRoot, '/api/reader/assist/vocab/note-preview', { card_id: cardId || localState.lastCardId, example_id: exampleId || '' })
        showNotePreviewModal(cardId || localState.lastCardId, exampleId || '', r)
        return r
    }

    async function doLookup(payloadIn, opts = {}) {
        const payload = payloadIn || {}
        const q = String(payload.quote || '').trim()
        const seq = nextSelSeq()
        const reqId = uid()
        localState.activeReqId = reqId
        const locJson = opts.locatorJson !== undefined ? opts.locatorJson : (payload.locatorJson || '')
        const res = await postAssist(env.apiRoot, '/api/reader/assist/lookup', {
            query: q,
            lang: opts.lang || payload.lang || 'en',
            session_id: env.sessionId || '',
            book_id: env.bookId || '',
            source_hash: env.sourceHash || '',
            sel_seq: seq,
            request_id: reqId,
            locator_json: locJson,
            only_provider: opts.onlyProvider || '',
            grant_id: opts.grantId || '',
            grant_provider: opts.grantProvider || (opts.grantId ? 'free_dict_api' : ''),
        })
        if (reqId !== localState.activeReqId || seq !== localState.selSeq || (res && res.code === 'stale_request')) {
            window.__readerAssistStaleIgnored = (window.__readerAssistStaleIgnored || 0) + 1
            return { ignored: true, res }
        }
        localState.lastLookup = res
        window.__readerAssistLastLookup = res
        renderLookupCard(res, payload)
        return res
    }

    function renderLookupCard(res, payload) {
        const title = res.found ? '查词结果' : '查词（未找到完全匹配）'
        const p = openPanelShell(title, payload.quote || res.query || '')
        const meta = document.createElement('div')
        meta.setAttribute('data-source-verified', res.source_verified ? 'true' : 'false')
        meta.setAttribute('data-save-source-enabled', res.save_source_enabled ? 'true' : 'false')
        meta.style.cssText = 'font-size:12px;margin-bottom:6px;'
        meta.textContent = res.save_source_enabled ? '出处已按原件复核 · 可存来源/写笔记' : '临时查词 · 禁用存来源' + (res.source_verify_reason ? '（' + res.source_verify_reason.slice(0, 50) + '）' : '')
        p.appendChild(meta)

        for (const pr of (res.local_results || [])) {
            const blk = document.createElement('div')
            blk.setAttribute('data-local-provider', pr.provider)
            blk.style.cssText = 'margin-bottom:8px;padding:6px;border-radius:8px;background:rgba(19,104,93,.05);'
            const h = document.createElement('div')
            h.style.cssText = 'font-weight:600;margin-bottom:3px;'
            h.textContent = pr.name || pr.provider
            blk.appendChild(h)
            if (pr.matches && pr.matches.length) {
                for (const m of pr.matches.slice(0, 4)) {
                    const item = document.createElement('div')
                    item.style.cssText = 'margin:3px 0;'
                    const hw = document.createElement('strong')
                    hw.textContent = m.headword + '  '
                    item.appendChild(hw)
                    item.appendChild(sanitizeRichHtml(m.definition_html || m.plain_text || m.definition || ''))
                    blk.appendChild(item)
                }
            } else {
                const none = document.createElement('div')
                none.textContent = '本库未收录'
                blk.appendChild(none)
            }
            p.appendChild(blk)
        }

        for (const pr of (res.online_results || [])) {
            const blk = document.createElement('div')
            blk.setAttribute('data-online-provider', pr.provider)
            blk.style.cssText = 'margin-bottom:8px;padding:6px;border-radius:8px;background:rgba(212,175,55,.08);'
            const h = document.createElement('div')
            h.style.cssText = 'font-weight:600;margin-bottom:2px;'
            h.textContent = (pr.source_label || pr.provider) + (pr.external_sent ? '（已联网）' : '（未外发）')
            blk.appendChild(h)
            if (pr.ok && pr.found) {
                if (pr.phonetic) {
                    const ph = document.createElement('span')
                    ph.textContent = pr.phonetic + ' '
                    blk.appendChild(ph)
                }
                if (pr.subtitle) {
                    const st = document.createElement('div')
                    st.textContent = pr.subtitle
                    blk.appendChild(st)
                }
                const def = document.createElement('div')
                def.style.cssText = 'white-space:pre-wrap;'
                def.textContent = (pr.glosses && pr.glosses.length ? pr.glosses.join('\n') : pr.definition) || ''
                blk.appendChild(def)
                if (pr.audio_proxy) {
                    const ab = mkBtn('发音', { 'data-dict-pron-play': pr.provider }, () => {
                        let aud = blk.querySelector('audio')
                        if (!aud) {
                            aud = document.createElement('audio')
                            aud.setAttribute('data-dict-audio', '1')
                            aud.style.display = 'none'
                            blk.appendChild(aud)
                            aud.addEventListener('playing', () => aud.setAttribute('data-audio-playing', '1'))
                        }
                        aud.src = env.apiOrigin + pr.audio_proxy
                        aud.play().catch(() => {})
                    })
                    blk.appendChild(ab)
                }
            } else if (pr.mode === 'open_url') {
                blk.appendChild(mkBtn('打开网页查询（点击才打开）', { 'data-web-template-open': '1', 'data-open-url': pr.url || '' }, () => {
                    if (pr.url) window.open(pr.url, '_blank', 'noopener,noreferrer')
                }))
            } else {
                const err = document.createElement('div')
                err.setAttribute('data-provider-error', pr.code || 'error')
                err.style.cssText = 'color:#b45309;font-size:12px;'
                err.textContent = pr.code === 'not_found' || (pr.found === false && pr.ok) ? '该在线源未收录（保留原文）' : ('查询未成功：' + (pr.code || '') + ' ' + (pr.message || ''))
                blk.appendChild(err)
                if (pr.code !== 'not_found') {
                    blk.appendChild(mkBtn('重试此源', { 'data-retry-provider': pr.provider }, () => doLookup(payload, { onlyProvider: pr.provider })))
                }
            }
            p.appendChild(blk)
        }

        if (!res.found && res.suggestions && res.suggestions.length) {
            const sug = document.createElement('div')
            sug.setAttribute('data-suggestions', '1')
            sug.appendChild(document.createTextNode('候选词：'))
            for (const w of res.suggestions) {
                sug.appendChild(mkBtn(w, { 'data-suggest-word': w }, () => doLookup({ ...payload, quote: w })))
            }
            p.appendChild(sug)
        }

        const ctxBox = document.createElement('div')
        ctxBox.setAttribute('data-context-box', '1')
        p.appendChild(ctxBox)

        const row = document.createElement('div')
        row.style.cssText = 'margin-top:6px;border-top:1px solid rgba(19,104,93,.18);padding-top:6px;'
        row.appendChild(mkBtn('语境解释', { 'data-act-context': '1' }, async () => {
            ctxBox.textContent = '语境分析中…'
            const cr = await postAssist(env.apiRoot, '/api/reader/assist/context', {
                word: (payload.word || payload.quote || '').trim(),
                before: payload.context_before || '',
                after: payload.context_after || '',
                mode: 'auto',
                session_id: env.sessionId || '',
                sel_seq: nextSelSeq(),
                request_id: uid(),
            })
            ctxBox.replaceChildren()
            ctxBox.setAttribute('data-context-result', cr.context_mode || 'error')
            const t = document.createElement('div')
            t.textContent = cr.ok ? cr.meaning : ('语境查询失败：' + (cr.code || ''))
            ctxBox.appendChild(t)
            if (!cr.ok || cr.context_mode === 'local_offline') {
                ctxBox.appendChild(mkBtn('申请授权联网语境解释', { 'data-context-consent-btn': '1' }, async () => {
                    const pv = await apiJson(env.apiRoot + '/api/reader/assist/consent/preview-context', { word: payload.quote, before: payload.context_before || '', after: payload.context_after || '' })
                    if (pv.ok) openConsentModal({
                        title: '语境词典外发确认',
                        selectionPreview: { ...pv, text_to_send: payload.quote, text_kind: 'selection', body: '' },
                        contextPreview: pv,
                        onAllow: async gid => {
                            const r2 = await postAssist(env.apiRoot, '/api/reader/assist/context', {
                                word: payload.quote, before: payload.context_before || '', after: payload.context_after || '',
                                mode: 'online', grant_id: gid, session_id: env.sessionId || '', sel_seq: nextSelSeq(), request_id: uid(),
                            })
                            ctxBox.textContent = r2.ok ? r2.meaning : ('语境查询失败：' + (r2.code || ''))
                        },
                    })
                }))
            }
        }))
        const addVBtn = mkBtn('加入生词本', { 'data-act-add-vocab': '1' }, async () => {
            const r = await addVocabFromResult(res, payload)
            const stEl = p.querySelector('[data-vocab-add-status]') || document.createElement('div')
            stEl.setAttribute('data-vocab-add-status', '1')
            if (r.ok) {
                stEl.textContent = r.duplicate ? '同词同源已去重（卡片未增加）' : (r.added_example ? '已追加新出处例句' : '已加入生词本')
                stEl.setAttribute('data-card-id', r.card_id || '')
                const wBtn = row.querySelector('[data-act-note-write]')
                if (wBtn) wBtn.disabled = false
            } else {
                stEl.textContent = '未加入：' + (r.code || '')
            }
            if (!stEl.parentNode) p.appendChild(stEl)
        })
        const noteBtn = mkBtn('写笔记', { 'data-act-note-write': '1' }, async () => {
            if (!res.save_source_enabled) return
            let cid = localState.lastCardId
            if (!cid) {
                const ar = await addVocabFromResult(res, payload)
                if (!ar || !ar.ok) return
                cid = ar.card_id
            }
            await doNotePreview(cid, localState.lastExampleId)
        })
        if (!res.save_source_enabled) {
            addVBtn.disabled = true
            noteBtn.disabled = true
            addVBtn.title = '来源未核验，禁用存来源'
            noteBtn.title = '来源未核验，禁用存来源'
        }
        row.appendChild(addVBtn)
        row.appendChild(noteBtn)
        const hasAuthErr = (res.online_results || []).some(x => ['network_disabled', 'provider_not_authorized', 'context_not_granted'].includes(x.code))
        if (hasAuthErr) {
            row.appendChild(mkBtn('外发授权确认', { 'data-act-consent': '1' }, async () => {
                const failed = (res.online_results || []).find(x => ['network_disabled', 'provider_not_authorized'].includes(x.code)) || (res.online_results || [])[0]
                if (!failed) return
                const pv = await apiJson(env.apiRoot + '/api/reader/assist/consent/preview-dict', {
                    provider: failed.provider, input_json: JSON.stringify({ query: payload.quote, lang: payload.lang || 'en' }), text_kind: 'selection', purpose: '在线词典查询',
                })
                if (pv.ok) openConsentModal({
                    title: '在线查询确认',
                    selectionPreview: pv,
                    onAllow: async (gid, prov) => doLookup(payload, { grantId: gid, grantProvider: prov }),
                })
            }))
        }
        p.appendChild(row)
    }

    window.addEventListener('keydown', ev => {
        if (ev.key !== 'Escape') return
        const host = env.getHost()
        const modal = host.querySelector('[data-consent-modal]')
        if (modal) { modal.remove(); return }
        const pv = host.querySelector('[data-note-preview-box]')
        if (pv) { pv.remove(); return }
        const qa = host.querySelector('[data-qa-panel]')
        if (qa) { qa.remove(); return }
        if (localState.panel && localState.panel.style.display !== 'none') closePanel()
    })

    return {
        state: localState,
        nextSelSeq,
        openConsentModal,
        renderLookupCard,
        doLookup,
        addVocabFromResult,
        doNotePreview,
        doContext: (payload, mode = 'auto', grantId = '') => postAssist(env.apiRoot, '/api/reader/assist/context', {
            word: payload.quote, before: payload.context_before || '', after: payload.context_after || '',
            mode, grant_id: grantId, session_id: env.sessionId || '', sel_seq: nextSelSeq(), request_id: uid(),
        }),
        closePanel,
    }
}

// ══════════════════════════════════════════════════════════════════════════
// 双语翻译（EPUB data-assist-trans 零 DOM 节点显示层）与选区翻译
// ══════════════════════════════════════════════════════════════════════════

const TR_SKIP_TAGS = new Set(['PRE', 'CODE', 'MATH', 'SCRIPT', 'STYLE', 'KATEX'])
function isSkippedNode(el) {
    let cur = el
    while (cur && cur.tagName) {
        const tag = String(cur.tagName).toUpperCase()
        if (TR_SKIP_TAGS.has(tag)) return true
        const cls = String(cur.className || '')
        if (/\bkatex\b/.test(cls)) return true
        if (cur.hasAttribute && cur.hasAttribute('data-assist-trans')) return false
        cur = cur.parentElement
    }
    return false
}

function collectBlocksInDoc(doc, includeAside = false) {
    if (!doc || !doc.body) return []
    const out = []
    const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_ELEMENT)
    let n
    while ((n = walker.nextNode())) {
        const tag = String(n.tagName || '').toUpperCase()
        if (!/^(P|LI|H1|H2|H3|H4|H5|H6|BLOCKQUOTE)$/.test(tag)) continue
        if (!includeAside && n.closest && n.closest('aside, pre, code, math')) continue
        if (isSkippedNode(n)) continue
        // skip container that has block descendants of same selector (avoid double translating li containing ul)
        let hasInnerBlock = false
        const kids = n.querySelectorAll('p, h1, h2, h3, h4, h5, h6, blockquote')
        for (const k of kids) { if (k !== n) { hasInnerBlock = true; break } }
        if (hasInnerBlock) continue
        const t = (n.textContent || '').trim()
        if (t) out.push(n)
    }
    return out
}

function ensureTransSheet(doc) {
    if (doc.__assistTrCssApplied) return
    const css = '[data-assist-trans]::after{content:attr(data-assist-trans);display:block;margin:.35em 0 .65em;padding-left:.6em;border-left:2px solid rgba(19,104,93,.35);color:inherit;opacity:.85;font-size:.93em;line-height:1.55;}'
        + '[data-assist-trans-error]::after{content:attr(data-assist-trans-error);display:block;margin:.2em 0 .5em;color:#b45309;font-size:.86em;font-style:normal;}'
    try {
        const sheet = new CSSStyleSheet()
        sheet.replaceSync(css)
        const cur = doc.adoptedStyleSheets || []
        doc.adoptedStyleSheets = [...cur, sheet]
        doc.__assistTrCssApplied = true
        return
    } catch (e) {}
    try {
        const st = doc.createElement('style')
        st.textContent = css
        if (doc.head) doc.head.appendChild(st)
        doc.__assistTrCssApplied = true
    } catch (e) {}
}

function rangeOfElement(el) {
    const r = el.ownerDocument.createRange()
    r.selectNodeContents(el)
    return r
}

export function createBilingualController(getView, getApiRoot) {
    const itemEls = new Map()
    const failedIds = new Set()
    const info = {
        on: false, appliedCount: 0, failedCount: 0, skippedCount: 0,
        cfiUnchanged: true, textUnchanged: true, provider: '', batch_stopped_reason: '',
        lastBatchId: '', lastResults: [],
    }
    let statusBar = null

    function renderStatusBar(failed) {
        const bar = statusBar
        if (!bar) return
        bar.style.display = info.on ? 'flex' : 'none'
        bar.innerHTML = ''
        const txt = document.createElement('span')
        txt.setAttribute('data-bi-summary', '1')
        txt.textContent = `双语 ${info.appliedCount} 段 · 未译 ${failed} 段`
        bar.appendChild(txt)
        const retry = document.createElement('button')
        retry.type = 'button'
        retry.setAttribute('data-bi-retry-failed', '1')
        retry.textContent = '仅重试失败段'
        retry.disabled = failed === 0
        retry.addEventListener('click', e => { e.preventDefault(); retryFailed() })
        bar.appendChild(retry)
        const cancel = document.createElement('button')
        cancel.type = 'button'
        cancel.setAttribute('data-bi-cancel', '1')
        cancel.textContent = '取消'
        cancel.addEventListener('click', async e => {
            e.preventDefault()
            if (info.lastBatchId) await apiJson(getApiRoot() + '/api/reader/assist/translation/cancel', { batch_id: info.lastBatchId })
        })
        bar.appendChild(cancel)
        const off = document.createElement('button')
        off.type = 'button'
        off.setAttribute('data-bi-off', '1')
        off.textContent = '关闭双语'
        off.addEventListener('click', e => { e.preventDefault(); clearBilingual() })
        bar.appendChild(off)
    }

    async function apply(opts = {}) {
        const view = getView()
        if (!view) return { ok: false, code: 'view_not_ready' }
        const apiRoot = getApiRoot()
        const cfgR = await apiJson(apiRoot + '/api/reader/assist/translation/config', undefined, 'GET')
        const pref = window.__readerAssistBiPrefs || {}
        const provider = opts.provider || pref.provider || (cfgR && cfgR.active_provider) || 'mymemory'
        const srcLang = opts.srcLang || pref.srcLang || (cfgR && cfgR.default_src) || 'en'
        const tgtLang = opts.tgtLang || pref.tgtLang || (cfgR && cfgR.default_tgt) || 'zh-CN'
        if (info.statusBarHost && info.statusBarHost.isConnected) statusBar = info.statusBarHost.querySelector('[data-bi-status-bar]')
        if (!statusBar) {
            const host = opts.host || info.host
            if (host) {
                statusBar = host.querySelector('[data-bi-status-bar]')
                if (!statusBar) {
                    statusBar = document.createElement('div')
                    statusBar.setAttribute('data-bi-status-bar', '1')
                    statusBar.style.cssText = 'position:absolute;top:8px;left:8px;z-index:55;display:none;gap:6px;align-items:center;padding:4px 8px;border-radius:8px;background:rgba(251,249,242,.94);color:#192d2c;box-shadow:0 2px 10px rgba(0,0,0,.16);font:11px/1.3 system-ui;'
                    host.appendChild(statusBar)
                }
            }
        }

        const contents = view.renderer.getContents() || []
        const retrySet = opts.retryOnlyIds ? new Set(opts.retryOnlyIds) : null
        const batchItems = []
        const targetEls = []

        for (const c of contents) {
            const idx = Number(c.index)
            if (opts.index != null && idx !== Number(opts.index)) continue
            const doc = c.doc
            if (!doc) continue
            ensureTransSheet(doc)
            if (!retrySet) {
                for (const el of doc.querySelectorAll('[data-assist-trans]')) el.removeAttribute('data-assist-trans')
                for (const el of doc.querySelectorAll('[data-assist-trans-error]')) el.removeAttribute('data-assist-trans-error')
            }
            const blocks = collectBlocksInDoc(doc)
            for (let bi = 0; bi < blocks.length; bi++) {
                const el = blocks[bi]
                const id = `s${idx}-b${bi}`
                if (retrySet && !retrySet.has(id)) continue
                const text = (el.textContent || '').trim()
                const tag = String(el.tagName || 'p').toLowerCase()
                itemEls.set(id, el)
                batchItems.push({ id, text, tag, kind: tag === 'li' && el.closest && el.closest('nav') ? 'toc' : 'body' })
            }
        }

        const cfiBeforeMap = new Map()
        for (const it of batchItems) {
            const el = itemEls.get(it.id)
            cfiBeforeMap.set(it.id, getCfiForEl(view, el))
        }
        let textBeforeJoined = ''
        // Capture exact per-element CFI via simple range helper
        for (const c of contents) {
            if (opts.index != null && Number(c.index) !== Number(opts.index)) continue
            if (c.doc && c.doc.body) textBeforeJoined += '|' + c.doc.body.textContent
        }

        if (!batchItems.length && !retrySet) {
            info.on = true
            info.appliedCount = 0
            info.failedCount = 0
            renderStatusBar(0)
            return { ok: true, appliedCount: 0, failedCount: 0 }
        }

        const batchBody = {
            book_id: opts.bookId || info.bookId || '',
            source_hash: opts.sourceHash || info.sourceHash || '',
            session_id: opts.sessionId || info.sessionId || '',
            items_json: JSON.stringify(batchItems),
            provider,
            src_lang: srcLang,
            tgt_lang: tgtLang,
            only_ids_json: '',
            grant_id: opts.grantId || '',
            batch_id: opts.batchId || ('b-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 6)),
        }
        info.lastBatchId = batchBody.batch_id
        info.provider = provider
        const res = await apiJson(apiRoot + '/api/reader/assist/translation/batch', { input_json: JSON.stringify(batchBody) })

        // Apply only current results to matching elements (cached ones already present stay if retry).
        if (retrySet) failedIds.clear()
        let appliedNow = 0
        let failedNow = 0
        let skippedNow = 0
        for (const r of (res.results || [])) {
            const el = itemEls.get(r.id)
            if (!el) continue
            if (r.skipped) {
                skippedNow++
                continue
            }
            if (r.ok && r.translated) {
                el.removeAttribute('data-assist-trans-error')
                el.setAttribute('data-assist-trans', String(r.translated))
                failedIds.delete(r.id)
                appliedNow++
            } else {
                el.removeAttribute('data-assist-trans')
                el.setAttribute('data-assist-trans-error', '翻译未完成：' + (r.code || '错误') + ' · 原文已保留')
                failedIds.add(r.id)
                failedNow++
            }
        }
        if (!retrySet) {
            info.appliedCount = appliedNow
            info.failedCount = failedNow
        } else {
            // Recompute totals across visible attrs
            let a = 0, f = 0
            for (const [id, el] of itemEls) {
                if (el.hasAttribute('data-assist-trans')) a++
                if (el.hasAttribute('data-assist-trans-error')) f++
            }
            info.appliedCount = a
            info.failedCount = f
        }
        info.skippedCount = skippedNow
        info.on = true
        info.batch_stopped_reason = res.batch_stopped_reason || ''
        info.lastResults = (res.results || []).map(r => ({ id: r.id, ok: r.ok, code: r.code || '', cache_hit: !!r.cache_hit }))
        info.quotaState = { usage_chars: res.usage_chars, monthly_char_limit: res.monthly_char_limit }

        // Verify original DOM textContent and CFI invariance after attribute changes.
        let textAfterJoined = ''
        let cfiUnchanged = true
        for (const c of contents) {
            if (opts.index != null && Number(c.index) !== Number(opts.index)) continue
            if (c.doc && c.doc.body) textAfterJoined += '|' + c.doc.body.textContent
        }
        for (const [id, cfi0] of cfiBeforeMap) {
            const el = itemEls.get(id)
            if (el && cfi0) {
                const cfi1 = getCfiForEl(view, el)
                if (cfi0 !== cfi1) cfiUnchanged = false
            }
        }
        info.textUnchanged = textBeforeJoined === textAfterJoined
        info.cfiUnchanged = cfiUnchanged
        renderStatusBar(info.failedCount)
        const pub = { ...info }
        window.__readerAssistBi = pub
        return { ok: true, ...pub }
    }

    function retryFailed() {
        return apply({ retryOnlyIds: Array.from(failedIds) })
    }

    function clearBilingual() {
        const view = getView()
        if (view) {
            for (const c of (view.renderer.getContents() || [])) {
                if (!c.doc) continue
                for (const el of c.doc.querySelectorAll('[data-assist-trans]')) el.removeAttribute('data-assist-trans')
                for (const el of c.doc.querySelectorAll('[data-assist-trans-error]')) el.removeAttribute('data-assist-trans-error')
            }
        }
        info.on = false
        info.appliedCount = 0
        info.failedCount = 0
        failedIds.clear()
        if (statusBar) statusBar.style.display = 'none'
        window.__readerAssistBi = { ...info }
        return { ok: true }
    }

    return { apply, clearBilingual, retryFailed, info, get failedIds() { return failedIds } }
}

function getCfiSafe(view, el) {
    try {
        const doc = el.ownerDocument
        const r = doc.createRange()
        r.selectNodeContents(el)
        // foliate view.getCFI(index, range) requires section index; find matching content index
        for (const c of view.renderer.getContents()) {
            if (c.doc === doc && c.doc === el.ownerDocument) return view.getCFI(c.index, r)
        }
    } catch (e) {}
    return ''
}
function getCfiForEl(view, el) {
    return getCfiSafe(view, el)
}

// ══════════════════════════════════════════════════════════════════════════
// 问答面板与引用跳转高亮、朗读会话（本地合成/自定义语音/016 录音交接）
// ══════════════════════════════════════════════════════════════════════════

function drawHostRects(host, rects, attrName, bg) {
    const hr = host.getBoundingClientRect()
    const out = []
    for (const r of rects) {
        if (!r || (r.width === 0 && r.height === 0)) continue
        let left = r.left - hr.left + host.scrollLeft
        let top = r.top - hr.top + host.scrollTop
        // range rect inside same document coordinate space: client rects are viewport-based
        left = r.left - hr.left + host.scrollLeft
        top = r.top - hr.top + host.scrollTop
        const d = document.createElement('div')
        d.setAttribute(attrName, '1')
        d.style.cssText = `position:absolute;z-index:54;pointer-events:none;background:${bg};border-radius:3px;left:${left}px;top:${top}px;width:${Math.max(r.width, 2)}px;height:${Math.max(r.height, 4)}px;`
        host.appendChild(d)
        out.push(d)
    }
    return out
}

export function drawRangeOverlayBoxes(host, range, attrName = 'data-assist-hl', bg = 'rgba(19,104,93,.22)') {
    if (!range || !host) return []
    const doc = range.startContainer.ownerDocument
    let frameEl = null
    try { frameEl = doc.defaultView && doc.defaultView.frameElement } catch (e) { frameEl = null }
    const hr = host.getBoundingClientRect()
    const rects = Array.from(range.getClientRects())
    const out = []
    for (const r of rects) {
        if (!r || (r.width === 0 && r.height === 0)) continue
        let vx = r.left
        let vy = r.top
        if (frameEl) {
            const fr = frameEl.getBoundingClientRect()
            vx = fr.left + r.left
            vy = fr.top + r.top
        }
        const d = document.createElement('div')
        d.setAttribute(attrName, '1')
        d.style.cssText = `position:absolute;z-index:54;pointer-events:none;background:${bg};border-radius:3px;left:${vx - hr.left + host.scrollLeft}px;top:${vy - hr.top + host.scrollTop}px;width:${Math.max(r.width, 2)}px;height:${Math.max(r.height, 4)}px;`
        host.appendChild(d)
        out.push(d)
    }
    return out
}

function findRangeInBlockText(blockEl, quote, occInBlock) {
    const doc = blockEl.ownerDocument
    const walker = doc.createTreeWalker(blockEl, NodeFilter.SHOW_TEXT)
    const segs = []
    let full = ''
    let n
    while ((n = walker.nextNode())) {
        const data = n.data || ''
        if (!data) continue
        segs.push({ node: n, start: full.length, end: full.length + data.length })
        full += data
    }
    let from = 0
    let pos = -1
    for (let k = 0; k < (occInBlock || 1); k++) {
        pos = full.indexOf(quote, from)
        if (pos < 0) return null
        from = pos + quote.length
    }
    const sEnd = pos + quote.length
    const r = doc.createRange()
    let sSet = false
    for (const sg of segs) {
        if (!sSet && pos >= sg.start && pos <= sg.end) {
            r.setStart(sg.node, Math.max(0, pos - sg.start))
            sSet = true
        }
        if (sSet && sEnd <= sg.end && sEnd >= sg.start) {
            r.setEnd(sg.node, Math.min(sg.node.data.length, sEnd - sg.start))
            return r
        }
    }
    return null
}

export async function runQueryAndRender(opts, env, domApi) {
    const host = env.getHost()
    const res = await postAssist(env.apiRoot, '/api/reader/assist/query', {
        book_id: env.bookId,
        source_hash: env.sourceHash,
        query: opts.query || '',
        current_chapter: opts.current_chapter || (env.getCurrentChapter ? env.getCurrentChapter() : 1) || 1,
        scope_token: opts.scope_token || '',
        use_llm: opts.use_llm ? 1 : 0,
        grant_id: opts.grant_id || '',
    })
    window.__readerAssistQa = res
    let panel = host.querySelector('[data-qa-panel]')
    if (panel) panel.remove()
    panel = document.createElement('div')
    panel.setAttribute('data-qa-panel', '1')
    panel.setAttribute('data-has-evidence', res.has_evidence ? 'true' : 'false')
    panel.setAttribute('data-max-chapter', String(res.max_chapter || ''))
    panel.style.cssText = 'position:absolute;left:12px;top:44px;width:min(380px,calc(100% - 24px));max-height:70%;overflow:auto;z-index:64;padding:10px 12px;border-radius:12px;background:#fbf9f2;color:#192d2c;border:1px solid rgba(19,104,93,.3);box-shadow:0 8px 24px rgba(0,0,0,.2);font:13px/1.5 system-ui;'
    const top = document.createElement('div')
    top.style.cssText = 'display:flex;justify-content:space-between;align-items:center;'
    const title = document.createElement('strong')
    title.textContent = res.has_evidence ? '本书问答（有原文依据）' : '本书问答（已读范围无依据）'
    const closeB = document.createElement('button')
    closeB.type = 'button'
    closeB.textContent = '×'
    closeB.setAttribute('data-qa-close', '1')
    closeB.addEventListener('click', () => panel.remove())
    top.appendChild(title)
    top.appendChild(closeB)
    panel.appendChild(top)

    const scope = document.createElement('div')
    scope.setAttribute('data-qa-scope', '1')
    scope.style.cssText = 'font-size:12px;margin:4px 0;'
    scope.textContent = `取证范围：第 1 至第 ${res.max_chapter || '?'} 章（请求进度第 ${res.current_chapter || '?'} 章）`
    panel.appendChild(scope)

    const ans = document.createElement('div')
    ans.setAttribute('data-qa-answer', '1')
    ans.style.cssText = 'white-space:pre-wrap;margin:6px 0;padding:6px;background:rgba(19,104,93,.06);border-radius:8px;'
    ans.textContent = res.answer || res.code || ''
    panel.appendChild(ans)

    const cl = document.createElement('div')
    cl.setAttribute('data-qa-citations', '1')
    ;(res.citations || []).forEach((c, idx) => {
        const b = document.createElement('button')
        b.type = 'button'
        b.setAttribute('data-cite-btn', String(idx))
        b.setAttribute('data-cite-chapter', String(c.chapter))
        b.setAttribute('data-cite-quote', c.quote)
        b.style.cssText = 'display:block;width:100%;text-align:left;margin:3px 0;padding:5px 7px;border:1px solid rgba(19,104,93,.25);border-radius:6px;background:transparent;color:inherit;cursor:pointer;font-size:12px;'
        b.textContent = `第 ${c.chapter} 章 · ${c.quote.slice(0, 48)}${c.quote.length > 48 ? '…' : ''}`
        b.addEventListener('click', () => { if (opts.onJump) opts.onJump(c, idx) })
        cl.appendChild(b)
    })
    panel.appendChild(cl)

    if (res.can_expand_scope && !res.has_evidence) {
        const exRow = document.createElement('div')
        exRow.style.cssText = 'margin-top:8px;'
        exRow.appendChild(Object.assign(document.createElement('button'), {
            type: 'button',
            textContent: '显式纳入未读章节（需二次确认）',
            onclick: (e) => {
                e.preventDefault()
                if (!exRow.querySelector('[data-qa-confirm-expand]')) {
                    const cb = document.createElement('button')
                    cb.type = 'button'
                    cb.setAttribute('data-qa-confirm-expand', '1')
                    cb.textContent = '确认包含后章内容并重新提问'
                    cb.style.cssText = 'margin-left:6px;color:#b45309;'
                    cb.addEventListener('click', async ev => {
                        ev.preventDefault()
                        const targetCh = opts.expandToChapter || res.chapter_count || 1
                        const sg = await postAssist(env.apiRoot, '/api/reader/assist/query/expand', {
                            book_id: env.bookId, current_chapter: res.current_chapter || 1, requested_chapter: targetCh, confirm: 1,
                        })
                        if (sg && sg.ok && sg.scope_token) {
                            await runQueryAndRender({ ...opts, scope_token: sg.scope_token, current_chapter: targetCh }, env, domApi)
                        }
                    })
                    exRow.appendChild(cb)
                }
            },
        }))
        panel.appendChild(exRow)
    }
    host.appendChild(panel)
    return res
}

// ══════════════════════════════════════════════════════════════════════════
// 朗读引擎：真实 <audio> 播放 + 句锚/标记/跟随覆盖框/睡眠/恢复/016 录音交接
// ══════════════════════════════════════════════════════════════════════════

export function createTtsEngine(env) {
    // env: { getHost, apiRoot, apiOrigin, bookId, sourceHash, sessionId, collectSentences, findRangeForSentence }
    const T = {
        state: 'idle', error_code: '', stop_reason: '',
        source_kind: 'local', voice_id: '', rate_x100: 120,
        idx: 0, sentence_count: 0, current_sentence: null,
        marks: [], last_spoken: null, audio_current_time: 0,
        sleep_end_ms: 0, sleep_after_sentence: false, repeat_current: false,
        loop_range: null, gen: 0, assist_gen: 0, currentToken: 0,
        bilingual_mode: 'source', highlights_count: 0, highlights_visible: false,
        is_loading: false, playing: false, provider: '', bilingual_audio_fallback: false,
        last_error_detail: '', dock_mounted: false,
    }
    window.__readerAssist = window.__readerAssist || {}
    window.__readerAssist.tts = T
    window.__readerAssistTts = T

    let audio = null
    let sentences = []
    let pairSegments = []
    let sleepTimer = null
    let endedToken = -1
    let dockEl = null
    let lastReportAt = 0

    function ensureAudio() {
        const host = env.getHost()
        if (audio && audio.isConnected) return audio
        audio = document.createElement('audio')
        audio.setAttribute('data-assist-audio', '1')
        audio.style.display = 'none'
        host.appendChild(audio)
        return audio
    }

    function clearHighlights() {
        const host = env.getHost()
        for (const el of host.querySelectorAll('[data-assist-hl]')) el.remove()
        T.highlights_count = 0
        T.highlights_visible = false
    }

    function drawCurrentHighlight() {
        const host = env.getHost()
        clearHighlights()
        if (T.state !== 'playing' && T.state !== 'paused') return
        const cur = T.current_sentence
        if (!cur) return
        let range = null
        try { range = env.findRangeForSentence ? env.findRangeForSentence(cur, sentences) : null } catch (e) { range = null }
        if (!range) return
        const boxes = drawRangeOverlayBoxes(host, range, 'data-assist-hl', 'rgba(250,204,21,.30)')
        T.highlights_count = boxes.length
        T.highlights_visible = boxes.length > 0
    }

    function ensureSleepTimer() {
        if (sleepTimer) return
        sleepTimer = setInterval(() => {
            if (T.sleep_end_ms && performance.now() >= T.sleep_end_ms && (T.state === 'playing' || T.state === 'paused' || T.state === 'loading')) {
                stopTts('sleep_timer')
            }
        }, 200)
    }

    function clearSleepTimer() {
        if (sleepTimer) { clearInterval(sleepTimer); sleepTimer = null }
        T.sleep_end_ms = 0
        T.sleep_after_sentence = false
    }

    function updateDock() {
        if (!dockEl || !dockEl.isConnected) return
        const pos = dockEl.querySelector('[data-tts-pos]')
        if (pos) pos.textContent = `${T.idx + 1}/${Math.max(T.sentence_count, 1)} · ${T.state}${T.error_code ? ':' + T.error_code : ''}`
        const rateB = dockEl.querySelector('[data-tts-rate]')
        if (rateB) rateB.textContent = (T.rate_x100 / 100).toFixed(1).replace(/\.0$/, '') + '×'
        const vEl = dockEl.querySelector('[data-tts-voice]')
        if (vEl) vEl.textContent = T.voice_id || '默认声音'
        const toggle = dockEl.querySelector('[data-tts-toggle]')
        if (toggle) toggle.textContent = T.state === 'playing' || T.state === 'loading' ? '暂停' : '继续'
        const slp = dockEl.querySelector('[data-tts-sleep-label]')
        if (slp) {
            if (T.sleep_after_sentence) slp.textContent = '本句后停'
            else if (T.sleep_end_ms) slp.textContent = '定时 ' + Math.max(0, Math.ceil((T.sleep_end_ms - performance.now()) / 1000)) + 's'
            else slp.textContent = '无定时'
        }
    }

    function ensureDock() {
        const host = env.getHost()
        if (dockEl && dockEl.isConnected) return dockEl
        dockEl = document.createElement('div')
        dockEl.setAttribute('data-tts-dock', '1')
        dockEl.style.cssText = 'position:absolute;right:12px;bottom:12px;z-index:58;display:flex;flex-wrap:wrap;gap:5px;align-items:center;max-width:calc(100% - 24px);padding:6px 8px;border-radius:10px;background:rgba(25,45,44,.94);color:#f5efe2;box-shadow:0 4px 16px rgba(0,0,0,.3);font:12px/1.3 system-ui;'
        const mk = (txt, attr, fn) => {
            const b = document.createElement('button')
            b.type = 'button'
            b.textContent = txt
            b.setAttribute(attr, '1')
            b.style.cssText = 'padding:3px 7px;border-radius:6px;border:1px solid rgba(245,239,226,.35);background:transparent;color:inherit;cursor:pointer;font-size:12px;'
            b.addEventListener('click', ev => { ev.preventDefault(); ev.stopPropagation(); fn() })
            return b
        }
        const title = document.createElement('span')
        title.textContent = '朗读'
        dockEl.appendChild(title)
        const pos = document.createElement('span')
        pos.setAttribute('data-tts-pos', '1')
        dockEl.appendChild(pos)
        dockEl.appendChild(mk('上句', 'data-tts-prev', () => ctrl('prev')))
        dockEl.appendChild(mk('暂停', 'data-tts-toggle', () => ctrl(T.state === 'playing' || T.state === 'loading' ? 'pause' : 'resume')))
        dockEl.appendChild(mk('下句', 'data-tts-next', () => ctrl('next')))
        const rb = document.createElement('button')
        rb.type = 'button'
        rb.setAttribute('data-tts-rate', '1')
        rb.style.cssText = 'padding:3px 7px;border-radius:6px;border:1px solid rgba(245,239,226,.35);background:transparent;color:inherit;cursor:pointer;font-size:12px;'
        rb.addEventListener('click', e => {
            e.preventDefault()
            const steps = [100, 120, 150, 80]
            const i = steps.indexOf(T.rate_x100)
            ctrl('rate', { rate_x100: steps[(i + 1) % steps.length] })
        })
        dockEl.appendChild(rb)
        const slp = document.createElement('span')
        slp.setAttribute('data-tts-sleep-label', '1')
        dockEl.appendChild(slp)
        dockEl.appendChild(mk('停止', 'data-tts-stop', () => stopTts('user')))
        dockEl.appendChild(mk('收起', 'data-tts-collapse', () => {
            dockEl.setAttribute('data-collapsed', dockEl.getAttribute('data-collapsed') === '1' ? '0' : '1')
            dockEl.classList.toggle('assist-collapsed')
        }))
        const vo = document.createElement('span')
        vo.setAttribute('data-tts-voice', '1')
        vo.style.cssText = 'max-width:120px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:11px;opacity:.85;'
        dockEl.appendChild(vo)
        host.appendChild(dockEl)
        T.dock_mounted = true
        updateDock()
        return dockEl
    }

    async function reportState(force = false) {
        const now = performance.now()
        if (!force && now - lastReportAt < 300) return
        lastReportAt = now
        await postAssist(env.apiRoot, '/api/reader/assist/read-aloud/state', {
            book_id: env.bookId,
            source_hash: env.sourceHash || '',
            assist_gen: T.assist_gen,
            state: T.state,
            sentence_index: T.idx,
            voice_id: T.voice_id || '',
            rate_x100: T.rate_x100,
            mode: T.source_kind,
            marks_count: T.marks.length,
            last_spoken: T.last_spoken || {},
        }).catch(() => {})
    }

    function onSentencePlaying(sent, token, extra) {
        if (token !== T.currentToken) return
        T.state = 'playing'
        T.is_loading = false
        T.playing = true
        T.error_code = ''
        if (audio) T.audio_current_time = audio.currentTime || 0
        T.marks.push({
            seq: T.marks.length + 1, type: 'start', sentence_index: T.idx,
            monotonic_ms: Math.round(performance.now() * 1000) / 1000,
            audio_time_s: Math.round((audio ? audio.currentTime : 0) * 1000) / 1000,
            quote: sent.quote || '', ...(extra || {}),
        })
        T.last_spoken = {
            book_id: env.bookId, spine_index: sent.spine_index || 1,
            sentence_index: T.idx, quote: sent.quote || '', cfi: sent.cfi || '',
        }
        try { window.dispatchEvent(new CustomEvent('ar:tts-start', { detail: { source: 'reader-017', sentence_index: T.idx } })) } catch (e) {}
        drawCurrentHighlight()
        updateDock()
        reportState(true)
    }

    function onSentenceEnded(token, fromPair) {
        if (token !== T.currentToken || endedToken === token) return
        endedToken = token
        T.marks.push({
            seq: T.marks.length + 1, type: 'end', sentence_index: T.idx,
            monotonic_ms: Math.round(performance.now() * 1000) / 1000,
            audio_time_s: audio ? Math.round(audio.currentTime * 1000) / 1000 : 0,
        })
        if (T.sleep_after_sentence) { stopTts('sleep_after_sentence'); return }
        if (T.repeat_current) { playSentenceAt(T.idx, ++T.currentToken); return }
        const total = T.source_kind === 'paired_audio' || T.source_kind === 'narration' ? pairSegments.length : sentences.length
        let nextIdx = T.idx + 1
        if (T.loop_range && T.loop_range.length === 2) {
            if (T.idx >= T.loop_range[1]) nextIdx = T.loop_range[0]
        }
        if (nextIdx < 0 || nextIdx >= total) { stopTts('natural_end'); return }
        T.idx = nextIdx
        playSentenceAt(T.idx, ++T.currentToken)
    }

    function setTtsError(code, detail, token) {
        if (token !== undefined && token !== T.currentToken) return
        T.state = 'error'
        T.is_loading = false
        T.playing = false
        T.error_code = code || 'tts_error'
        T.last_error_detail = String(detail || '')
        clearHighlights()
        updateDock()
        reportState(true)
    }

    function attachHandlers(token, sentLike, pairInfo) {
        const a = ensureAudio()
        a.onloadedmetadata = () => {
            if (token !== T.currentToken) return
            if (pairInfo && pairInfo.start_ms > 0) {
                try { a.currentTime = pairInfo.start_ms / 1000 } catch (e) {}
            }
        }
        a.onplaying = () => onSentencePlaying(sentLike, token, pairInfo ? { track_sha256: pairInfo.track_sha256, segment_start_ms: pairInfo.start_ms, segment_end_ms: pairInfo.end_ms } : null)
        a.ontimeupdate = () => {
            if (token !== T.currentToken) return
            T.audio_current_time = a.currentTime || 0
            if (pairInfo && pairInfo.end_ms > pairInfo.start_ms && (a.currentTime * 1000) >= pairInfo.end_ms - 5) {
                onSentenceEnded(token, true)
            }
        }
        a.onended = () => {
            if (pairInfo) return
            onSentenceEnded(token, false)
        }
        a.onerror = () => {
            if (token !== T.currentToken) return
            setTtsError('audio_missing', '音频元素加载或播放错误', token)
        }
    }

    async function handlePlayPromise(p, token) {
        try {
            await p
        } catch (e) {
            if (token !== T.currentToken) return
            const name = e && e.name ? e.name : ''
            if (name === 'NotAllowedError') setTtsError('audio_permission_denied', e.message, token)
            else if (name === 'NotSupportedError' || name === 'AbortError') {
                if (name === 'AbortError') return
                setTtsError('audio_missing', e && e.message, token)
            } else setTtsError('audio_play_failed', (e && e.message) || String(e), token)
        }
    }

    async function playSentenceAt(idx, token) {
        if (token !== T.currentToken) return
        const isPair = T.source_kind === 'paired_audio' || T.source_kind === 'narration'
        const a = ensureAudio()
        a.pause()
        T.endedToken = -1
        endedToken = -1

        if (isPair) {
            const seg = pairSegments[idx]
            if (!seg) { stopTts('natural_end'); return }
            T.idx = idx
            T.is_loading = true
            T.state = 'loading'
            const sl = { quote: `音轨段 ${idx + 1}（书章 ${seg.book_chapter || seg.chapter_index || '?'}）`, spine_index: seg.book_chapter || seg.chapter_index || 1, cfi: '', sentence_index: idx }
            T.current_sentence = sl
            updateDock()
            if (seg.missing) { setTtsError('audio_missing', '016 配对音轨缺失，位置已保留', token); return }
            attachHandlers(token, sl, seg)
            a.src = env.apiOrigin + seg.url
            a.playbackRate = T.rate_x100 / 100
            try { a.currentTime = seg.start_ms / 1000 } catch (e) {}
            handlePlayPromise(a.play(), token)
            return
        }

        const sent = sentences[idx]
        if (!sent) { stopTts('natural_end'); return }
        T.idx = idx
        T.is_loading = true
        T.state = 'loading'
        T.current_sentence = { quote: sent.quote, cfi: sent.cfi || '', spine_index: sent.spine_index || 1, sentence_index: idx, page_index: sent.page_index }
        updateDock()

        let synthBody
        if (T.bilingual_mode === 'target' || T.bilingual_mode === 'both') {
            const biPrefs = window.__readerAssistBiPrefs || {}
            const tr = await apiJson(env.apiRoot + '/api/reader/assist/translation/batch', {
                input_json: JSON.stringify({
                    book_id: env.bookId, source_hash: env.sourceHash || '', session_id: env.sessionId || '',
                    items_json: JSON.stringify([{ id: 'tts-bi', text: sent.quote, tag: 'p' }]),
                    provider: T.provider || '', src_lang: T.srcLang || 'en', tgt_lang: T.tgtLang || 'zh-CN',
                }),
            })
            if (token !== T.currentToken) return
            let translated = ''
            const r0 = tr && tr.results && tr.results[0]
            if (r0 && r0.ok && r0.translated) translated = r0.translated
            if (!translated) {
                T.bilingual_audio_fallback = true
                synthBody = { raw_text: sent.quote, source: 'local' }
            } else if (T.bilingual_mode === 'target') {
                synthBody = { text: translated, source: T.source_kind === 'custom_speech' ? 'custom_speech' : 'local' }
            } else {
                synthBody = { text: sent.quote + '。 ' + translated, source: T.source_kind === 'custom_speech' ? 'custom_speech' : 'local' }
            }
        } else {
            synthBody = { raw_text: sent.quote, source: T.source_kind === 'custom_speech' ? 'custom_speech' : 'local' }
        }
        synthBody.voice_id = T.voice_id || ''
        synthBody.rate_x100 = T.rate_x100
        synthBody.book_id = env.bookId
        synthBody.source_hash = env.sourceHash || ''
        if (T.grantId) synthBody.grant_id = T.grantId
        const sres = await postAssist(env.apiRoot, '/api/reader/assist/tts/synthesize', synthBody)
        if (token !== T.currentToken) return
        if (!sres || sres.ok !== true) {
            setTtsError((sres && sres.code) || 'tts_failed', (sres && (sres.message || sres.code)) || '', token)
            return
        }
        if (sres.voice_id && !T.voice_id) T.voice_id = sres.voice_id
        attachHandlers(token, sentLike(sent, idx), null)
        a.src = env.apiOrigin + sres.url
        a.playbackRate = T.rate_x100 / 100
        updateDock()
        handlePlayPromise(a.play(), token)
    }

    function sentLike(sent, idx) {
        return { quote: sent.quote, cfi: sent.cfi || '', spine_index: sent.spine_index || 1, sentence_index: idx }
    }

    async function start(opts = {}) {
        // Silent cleanup of any prior audio/session before building new session state.
        const prev = ensureAudio()
        prev.pause()
        prev.removeAttribute('src')
        prev.load()
        clearHighlights()
        clearSleepTimer()
        ++T.currentToken
        endedToken = -1

        const apiRoot = env.apiRoot
        const prevState = await apiJson(apiRoot + '/api/reader/assist/read-aloud/state?book_id=' + encodeURIComponent(env.bookId), undefined, 'GET')
        const prevGen = (prevState && prevState.state && prevState.state.assist_gen) || 0
        T.assist_gen = Math.max(T.assist_gen, prevGen) + 1
        T.gen = T.assist_gen

        const settings = (await apiJson(apiRoot + '/api/reader/assist/settings', undefined, 'GET')) || {}
        T.source_kind = opts.source_kind || opts.mode || 'local'
        T.voice_id = opts.voice_id !== undefined ? opts.voice_id : (T.voice_id || settings.tts_voice_id || '')
        T.rate_x100 = opts.rate_x100 != null ? opts.rate_x100 : (settings.tts_rate_x100 || 120)
        T.bilingual_mode = opts.bilingual_mode || settings.tts_bilingual_mode || 'source'
        T.repeat_current = !!opts.repeat_current
        T.loop_range = opts.loop_range || null
        T.grantId = opts.grant_id || ''
        T.provider = opts.provider || ''
        T.srcLang = opts.src_lang || 'en'
        T.tgtLang = opts.tgt_lang || 'zh-CN'
        T.bilingual_audio_fallback = false
        T.error_code = ''
        T.stop_reason = ''
        T.marks = []
        T.last_spoken = null
        T.is_loading = true
        T.state = 'loading'
        T.idx = 0

        if (T.source_kind === 'paired_audio' || T.source_kind === 'narration') {
            const plan = await apiJson(apiRoot + '/api/reader/assist/read-aloud/pairing-plan?book_id=' + encodeURIComponent(env.bookId), undefined, 'GET')
            const segs = (T.source_kind === 'narration' ? (plan && plan.narration_segments) : (plan && plan.paired_segments)) || []
            pairSegments = opts.chapter ? segs.filter(s => (s.book_chapter || s.chapter_index) === opts.chapter) : segs
            sentences = pairSegments.map((s, i) => ({ quote: `音轨段 ${i + 1}`, spine_index: s.book_chapter || s.chapter_index || 1, cfi: '', seg: s }))
        } else {
            pairSegments = []
            sentences = await env.collectSentences(opts || {})
        }
        T.sentence_count = sentences.length
        if (opts.sentence_index != null) T.idx = Math.max(0, Math.min(Number(opts.sentence_index), Math.max(sentences.length - 1, 0)))
        else if (opts.quote) {
            const qi = sentences.findIndex(s => s.quote === opts.quote || s.quote.includes(opts.quote))
            T.idx = qi >= 0 ? qi : 0
        }
        ensureDock()
        if (opts.sleep_seconds) {
            T.sleep_end_ms = performance.now() + Number(opts.sleep_seconds) * 1000
            ensureSleepTimer()
        } else if (opts.sleep_after_sentence) {
            T.sleep_after_sentence = true
            ensureSleepTimer()
        }
        updateDock()
        if (!sentences.length && !(T.source_kind === 'paired_audio' || T.source_kind === 'narration')) {
            setTtsError('no_text', '当前页面无可朗读句段')
            return { ok: false, code: 'no_text' }
        }
        playSentenceAt(T.idx, ++T.currentToken)
        return { ok: true, state: T.state, idx: T.idx, sentence_count: T.sentence_count }
    }

    function stopInternalAudio() {
        const a = ensureAudio()
        a.pause()
        a.removeAttribute('src')
        try { a.load() } catch (e) {}
        a.onplaying = null
        a.onended = null
        a.ontimeupdate = null
        a.onerror = null
        a.onloadedmetadata = null
        clearHighlights()
        clearSleepTimer()
        ++T.currentToken
    }

    async function stopTts(reason = 'user') {
        stopInternalAudio()
        T.state = 'stopped'
        T.stop_reason = reason
        T.is_loading = false
        T.playing = false
        T.audio_current_time = 0
        T.highlights_visible = false
        updateDock()
        await reportState(true)
        return { ok: true, state: T.state }
    }

    async function ctrl(cmd, payload = {}) {
        const arg = typeof payload === 'number' ? { rate_x100: payload } : (payload || {})
        if (cmd === 'pause') {
            if (audio) audio.pause()
            T.state = 'paused'
            T.playing = false
            drawCurrentHighlight()
            updateDock()
            await reportState(true)
            return { ok: true, state: T.state }
        }
        if (cmd === 'resume') {
            if (!audio || !audio.getAttribute('src')) {
                return playSentenceAt(T.idx, ++T.currentToken)
            }
            T.state = 'loading'
            ensureSleepTimer()
            handlePlayPromise(audio.play(), T.currentToken)
            updateDock()
            return { ok: true }
        }
        if (cmd === 'next' || cmd === 'prev') {
            const total = sentences.length || pairSegments.length
            if (!total) return { ok: false, code: 'no_sentences' }
            let ni = T.idx + (cmd === 'next' ? 1 : -1)
            if (T.loop_range && T.loop_range.length === 2) {
                if (ni > T.loop_range[1]) ni = T.loop_range[0]
                if (ni < T.loop_range[0]) ni = T.loop_range[1]
            } else {
                ni = Math.max(0, Math.min(ni, total - 1))
            }
            T.idx = ni
            clearHighlights()
            ensureSleepTimer()
            playSentenceAt(T.idx, ++T.currentToken)
            return { ok: true, idx: T.idx }
        }
        if (cmd === 'rate') {
            const rx = Number(arg.rate_x100 || 120)
            T.rate_x100 = Math.max(50, Math.min(300, rx))
            if (audio) audio.playbackRate = T.rate_x100 / 100
            updateDock()
            await reportState(true)
            return { ok: true, rate_x100: T.rate_x100, playbackRate: audio ? audio.playbackRate : 0 }
        }
        if (cmd === 'voice') {
            T.voice_id = String(arg.voice_id || '')
            if (T.state === 'playing' || T.state === 'paused' || T.state === 'loading') {
                clearHighlights()
                playSentenceAt(T.idx, ++T.currentToken)
            }
            updateDock()
            return { ok: true, voice_id: T.voice_id }
        }
        if (cmd === 'sleep') {
            if (arg.cancel) clearSleepTimer()
            else if (arg.after_sentence) { T.sleep_after_sentence = true; T.sleep_end_ms = 0; ensureSleepTimer() }
            else if (arg.sleep_seconds != null) { T.sleep_end_ms = performance.now() + Number(arg.sleep_seconds) * 1000; T.sleep_after_sentence = false; ensureSleepTimer() }
            updateDock()
            return { ok: true, sleep_end_ms: T.sleep_end_ms, after_sentence: T.sleep_after_sentence }
        }
        if (cmd === 'repeat') {
            T.repeat_current = arg.repeat_current !== undefined ? !!arg.repeat_current : !T.repeat_current
            return { ok: true, repeat_current: T.repeat_current }
        }
        if (cmd === 'stop') return stopTts('user')
        if (cmd === 'restore') {
            const st = await apiJson(env.apiRoot + '/api/reader/assist/read-aloud/state?book_id=' + encodeURIComponent(env.bookId), undefined, 'GET')
            const ls = st && st.state && st.state.last_spoken
            if (!ls || !ls.quote) return { ok: false, code: 'no_saved_anchor' }
            const s = st.state
            return start({
                source_kind: s.mode || 'local', voice_id: s.voice_id, rate_x100: s.rate_x100,
                bilingual_mode: T.bilingual_mode, sentence_index: ls.sentence_index || 0, quote: ls.quote,
            }).then(r => ({ ...r, restored_anchor: ls }))
        }
        return { ok: false, code: 'unknown_tts_cmd' }
    }

    // Redraw highlights on re-layout / page turn while playing or paused.
    window.addEventListener('resize', () => { if (T.state === 'playing' || T.state === 'paused') drawCurrentHighlight() })
    setInterval(() => { if ((T.state === 'playing' || T.state === 'paused') && T.highlights_visible) drawCurrentHighlightThrottled() }, 1200)
    let lastHlRedraw = 0
    function drawCurrentHighlightThrottled() {
        const now = performance.now()
        if (now - lastHlRedraw < 1500) return
        lastHlRedraw = now
        drawCurrentHighlight()
    }

    return { T, start, ctrl, stop: stopTts, dispose: () => stopInternalAudio() }
}

// ══════════════════════════════════════════════════════════════════════════
// EPUB 安装器与 PDF 安装器（含选区动作、脚注临时查词、PDF 旁栏双语与命令队列）
// ══════════════════════════════════════════════════════════════════════════

function rangeFromCharOffsets(segs, sStart, sEnd) {
    if (!segs.length) return null
    const doc = segs[0].node.ownerDocument
    const r = doc.createRange()
    let sOk = false
    for (const sg of segs) {
        if (!sOk && sStart >= sg.start && sStart <= sg.end) {
            r.setStart(sg.node, Math.max(0, sStart - sg.start))
            sOk = true
        }
        if (sOk && sEnd <= sg.end && sEnd >= sg.start) {
            r.setEnd(sg.node, Math.max(0, sEnd - sg.start))
            return r
        }
    }
    return null
}

function splitSentencesWithOffsets(full) {
    const out = []
    const re = /[^。！？!?\.]+[。！？!?\.]+["'”’）)\]]*\s*|[^。！？!?\.]+$/g
    let m
    while ((m = re.exec(full)) !== null) {
        const raw = m[0]
        const lead = raw.length - raw.trimStart().length
        const trimmed = raw.trim()
        if (!trimmed || trimmed.length < 2) continue
        out.push({ text: trimmed, start: m.index + lead, end: m.index + lead + trimmed.length })
    }
    return out
}

function blockTextSegments(blockEl) {
    const doc = blockEl.ownerDocument
    const walker = doc.createTreeWalker(blockEl, NodeFilter.SHOW_TEXT)
    const segs = []
    let full = ''
    let n
    while ((n = walker.nextNode())) {
        if (n.parentElement && n.parentElement.closest('rt, rp')) continue
        const d = n.data || ''
        if (!d) continue
        segs.push({ node: n, start: full.length, end: full.length + d.length })
        full += d
    }
    return { full, segs }
}

export function installEpubAssist017(ctx) {
    // ctx: { host, view, book, bookId, sourceHash, sessionId, apiRoot, apiOrigin, getSelbar, hideSelBar, canonicalSectionText, footnoteHandlerState }
    const apiRoot = ctx.apiRoot
    const apiOrigin = ctx.apiOrigin || location.origin
    const host = ctx.host
    const getHost = () => host

    const domApi = createAssistDomApi({
        getHost,
        apiRoot,
        apiOrigin,
        bookId: ctx.bookId,
        sourceHash: ctx.sourceHash,
        sessionId: ctx.sessionId,
        getSelectionPayload: () => {
            const cur = ctx.getSelbar && ctx.getSelbar().cur
            return cur || {}
        },
        getCurrentChapter: () => {
            const cs = (ctx.view.renderer.getContents && ctx.view.renderer.getContents()) || []
            return cs.length ? Number(cs[0].index || 0) + 1 : 1
        },
    })

    const bi = createBilingualController(() => ctx.view, () => apiRoot)
    bi.info.host = host

    function curSectionIndex() {
        const cs = (ctx.view.renderer.getContents && ctx.view.renderer.getContents()) || []
        if (cs.length && cs[0].index != null) return Number(cs[0].index)
        return 0
    }

    async function collectSentences(opts = {}) {
        const cs = (ctx.view.renderer.getContents && ctx.view.renderer.getContents()) || []
        if (!cs.length) return []
        let targetIdx = opts.index != null ? Number(opts.index) : (opts.spine_index != null ? Number(opts.spine_index) - 1 : curSectionIndex())
        let docEntry = cs.find(c => Number(c.index) === targetIdx) || cs[0]
        if (!docEntry || !docEntry.doc) return []
        targetIdx = Number(docEntry.index)
        const blocks = collectBlocksInDoc(docEntry.doc, false)
        const out = []
        for (let biIdx = 0; biIdx < blocks.length; biIdx++) {
            const el = blocks[biIdx]
            const { full, segs } = blockTextSegments(el)
            const sents = splitSentencesWithOffsets(full)
            for (const s of sents) {
                let occInBlock = 1
                let p0 = 0
                for (;;) {
                    const at = full.indexOf(s.text, p0)
                    if (at < 0 || at >= s.start) break
                    occInBlock++
                    p0 = at + s.text.length
                }
                let r = rangeFromCharOffsets(segs, s.start, s.end)
                if (!r) continue
                // Trim leading/trailing whitespace mismatch guard: verify range text trimmed equals sentence text
                let cfi = ''
                try { cfi = ctx.view.getCFI(targetIdx, r) } catch (e) { cfi = '' }
                out.push({
                    quote: s.text, cfi, spine_index: targetIdx + 1, block_index: biIdx,
                    occ_in_block: occInBlock, range: r,
                })
            }
        }
        return out
    }

    function findRangeForSentence(cur, sentsArr) {
        const cs = (ctx.view.renderer.getContents && ctx.view.renderer.getContents()) || []
        const targetIdx = Number(cur.spine_index || 1) - 1
        const entry = cs.find(c => Number(c.index) === targetIdx)
        if (!entry || !entry.doc) return null
        const blocks = collectBlocksInDoc(entry.doc, false)
        let el = blocks[cur.block_index]
        // Match by block_index when sentence meta came from collectSentences, else search by quote
        if (sentsArr && sentsArr[T_idxSafe()] && sentsArr[T_idxSafe()].quote === cur.quote) {
            const meta = sentsArr[T_idxSafe()]
            el = blocks[meta.block_index] || el
        }
        if (!el) {
            for (const b of blocks) { if ((b.textContent || '').includes(cur.quote)) { el = b; break } }
        }
        if (!el) return null
        const occ = (sentsArr && sentsArr[T_idxSafe()] && sentsArr[T_idxSafe()].occ_in_block) || cur.occ_in_block || 1
        return findRangeInBlockText(el, cur.quote, occ)
    }
    function T_idxSafe() { return tts.T.idx }

    const tts = createTtsEngine({
        getHost,
        apiRoot,
        apiOrigin,
        bookId: ctx.bookId,
        sourceHash: ctx.sourceHash,
        sessionId: ctx.sessionId,
        collectSentences,
        findRangeForSentence,
    })

    async function jumpToCitation(c) {
        const view = ctx.view
        const spineIdx = Number(c.spine_index || c.chapter || 1) - 1
        clearJumpHighlight()
        try { await view.goTo(spineIdx) } catch (e) { try { await view.goTo(spineIdx) } catch (e2) {} }
        let entry = null
        for (let i = 0; i < 30; i++) {
            entry = (view.renderer.getContents() || []).find(x => Number(x.index) === spineIdx)
            if (entry && entry.doc) break
            await new Promise(r => setTimeout(r, 50))
        }
        if (!entry || !entry.doc) return { ok: false, code: 'section_not_rendered' }
        const buildR = () => {
            const blocks = collectBlocksInDoc(entry.doc, false)
            let block = null
            if (c.line_text) {
                let mCnt = 0
                for (const b of blocks) {
                    if ((b.textContent || '').trim() === c.line_text) {
                        mCnt++
                        if (mCnt === (c.block_match_index || 1)) { block = b; break }
                    }
                }
            }
            if (!block) {
                for (const b of blocks) { if ((b.textContent || '').includes(c.quote)) { block = b; break } }
            }
            return block ? findRangeInBlockText(block, c.quote, c.occ_in_block || 1) : null
        }
        let range = buildR()
        let cfi = ''
        if (range) {
            try { cfi = view.getCFI(spineIdx, range) } catch (e) { cfi = '' }
            if (cfi) {
                try { await view.goTo(cfi) } catch (e) {}
            }
        }
        // Recompute visible range after goTo
        entry = (view.renderer.getContents() || []).find(x => Number(x.index) === spineIdx) || entry
        const visRange = entry && entry.doc ? (findRangeInBlockTextAny(entry.doc, c.quote, c) || range) : range
        if (visRange) {
            jumpHlBoxes = drawRangeOverlayBoxes(host, visRange, 'data-assist-jump-hl', 'rgba(250,204,21,.40)')
            const textGot = visRange.toString()
            window.__readerAssist.lastCitationJump = {
                quote: c.quote, range_text: textGot, exact: textGot === c.quote, cfi,
                spine_index: c.spine_index || c.chapter, occ_in_block: c.occ_in_block, ts: Date.now(),
            }
            clearTimeout(jumpHlTimer)
            jumpHlTimer = setTimeout(() => { clearJumpHighlight() }, 1800)
        }
        return window.__readerAssist.lastCitationJump || { ok: false }
    }

    function findRangeInBlockTextAny(doc, quote, c) {
        const blocks = collectBlocksInDoc(doc, false)
        for (const b of blocks) {
            const r = findRangeInBlockText(b, quote, c.occ_in_block || 1)
            if (r) return r
        }
        return null
    }

    let jumpHlBoxes = []
    let jumpHlTimer = null
    function clearJumpHighlight() {
        for (const el of host.querySelectorAll('[data-assist-jump-hl]')) el.remove()
        jumpHlBoxes = []
    }

    async function translateSelection(payload, opts = {}) {
        const quote = (payload && payload.quote) || ''
        const tag = payload.tag || 'p'
        const batchId = 'sel-tr-' + Date.now().toString(36)
        const items = [{ id: 'sel-1', text: quote, tag, kind: 'body' }]
        const res = await apiJson(apiRoot + '/api/reader/assist/translation/batch', {
            input_json: JSON.stringify({
                book_id: ctx.bookId, source_hash: ctx.sourceHash, session_id: ctx.sessionId,
                items_json: JSON.stringify(items), provider: opts.provider || '',
                src_lang: opts.srcLang || 'en', tgt_lang: opts.tgtLang || 'zh-CN',
                batch_id: batchId, grant_id: opts.grantId || '',
            }),
        })
        const hostP = openPanelShellForTrans(quote, res)
        return { res, hostP }
    }

    function openPanelShellForTrans(quote, res) {
        const domP = host.querySelector('[data-assist-panel]')
        const r0 = (res.results || [])[0] || {}
        // Build via domApi lookup-like container: simple dedicated card
        let card = host.querySelector('[data-assist-trans-card]')
        if (card) card.remove()
        card = document.createElement('div')
        card.setAttribute('data-assist-trans-card', '1')
        card.style.cssText = 'position:absolute;right:12px;bottom:64px;width:min(380px,calc(100% - 24px));z-index:62;padding:10px 12px;border-radius:12px;background:#fbf9f2;color:#192d2c;border:1px solid rgba(19,104,93,.3);box-shadow:0 8px 24px rgba(0,0,0,.2);font:13px/1.5 system-ui;'
        const orig = document.createElement('div')
        orig.setAttribute('data-trans-orig', '1')
        orig.textContent = '原文：' + quote
        orig.style.cssText = 'margin-bottom:6px;opacity:.9;'
        const tr = document.createElement('div')
        tr.setAttribute('data-trans-out', '1')
        if (r0.skipped) {
            tr.textContent = '代码/预格式段默认跳过翻译，保留原文'
        } else if (r0.ok && r0.translated) {
            tr.textContent = '译文：' + r0.translated
        } else {
            tr.textContent = '翻译未成功（原文已保留）：' + (r0.code || res.batch_stopped_reason || res.code || '')
        }
        card.appendChild(orig)
        card.appendChild(tr)
        const row = document.createElement('div')
        row.style.cssText = 'margin-top:6px;'
        const retry = document.createElement('button')
        retry.type = 'button'
        retry.textContent = '仅重试该段'
        retry.setAttribute('data-trans-retry-one', '1')
        retry.disabled = !!(r0.ok && r0.translated) && false
        retry.addEventListener('click', () => translateSelection({ quote, tag }, optsForRetry(res)))
        const mkClose = document.createElement('button')
        mkClose.type = 'button'
        mkClose.textContent = '关闭'
        mkClose.setAttribute('data-trans-close', '1')
        mkClose.addEventListener('click', () => card.remove())
        row.appendChild(retry)
        row.appendChild(mkClose)
        if (!r0.ok && !r0.skipped && ['network_disabled', 'provider_not_authorized'].includes(r0.code || res.code)) {
            const cb = document.createElement('button')
            cb.type = 'button'
            cb.textContent = '外发确认'
            cb.setAttribute('data-trans-consent', '1')
            cb.addEventListener('click', async () => {
                const pv = await apiJson(apiRoot + '/api/reader/assist/consent/preview-translate', {
                    provider: res.provider || 'mymemory', text: quote, src: 'en', tgt: 'zh-CN',
                })
                if (pv.ok) domApi.openConsentModal({
                    title: '翻译外发确认', selectionPreview: pv,
                    onAllow: gid => translateSelection({ quote, tag }, { ...opts, grantId: gid }),
                })
            })
            row.appendChild(cb)
        }
        card.appendChild(row)
        host.appendChild(card)
        return card
    }
    function optsForRetry(res) { return { provider: res.provider || '' } }

    async function selectionAction(act, payload) {
        const sel = payload || (ctx.getSelbar && ctx.getSelbar().cur) || {}
        if (!sel.quote) return { ok: false, code: 'no_text' }
        if (act === 'lookup') return domApi.doLookup(sel)
        if (act === 'translate') return translateSelection(sel)
        if (act === 'read') return tts.start({ sentence_index: undefined, quote: sel.quote })
        return { ok: false }
    }

    async function handleCommand(op, payload) {
        payload = payload || {}
        if (op === 'assist_lookup') {
            return domApi.doLookup({ quote: payload.quote || payload.text || '', locatorJson: payload.locator_json || '', context_before: payload.context_before || '', context_after: payload.context_after || '', chapter: payload.chapter }, { onlyProvider: payload.only_provider || '' })
        }
        if (op === 'assist_translate') {
            return translateSelection({ quote: payload.quote || '', tag: payload.tag || 'p' }, { provider: payload.provider || '', grantId: payload.grant_id || '' })
        }
        if (op === 'assist_bilingual') {
            if (payload.on === false) return bi.clearBilingual()
            return bi.apply({ index: payload.index, provider: payload.provider || '', retryOnlyIds: payload.retry_only_ids || null, bookId: ctx.bookId, sourceHash: ctx.sourceHash, sessionId: ctx.sessionId })
        }
        if (op === 'assist_tts') {
            if (payload && payload.restore) return tts.ctrl('restore', payload)
            if (payload && payload.download_chapter) {
                const sents = await collectSentences(payload)
                const items = sents.map((s, i) => ({ sentence_id: 'dl-' + i, raw_text: s.quote }))
                const dl = await postAssist(apiRoot, '/api/reader/assist/tts/download-chapter', {
                    book_id: ctx.bookId, source_hash: ctx.sourceHash, voice_id: payload.voice_id || '',
                    rate_x100: payload.rate_x100 || 120, source: payload.source || 'local', items_json: JSON.stringify(items),
                })
                window.__readerAssist.lastDownload = dl
                return dl
            }
            return tts.start(payload)
        }
        if (op === 'assist_tts_ctrl') return tts.ctrl(payload.cmd || payload.action, payload)
        if (op === 'assist_query') return runQa(payload || {})
        if (op === 'assist_query_jump') return jumpToCitation(payload.citation || payload)
        if (op === 'assist_clear') {
            domApi.closePanel()
            bi.clearBilingual()
            await tts.stop('command_clear')
            return { ok: true }
        }
        if (op === 'assist_gloss') return toggleGlossHints(payload.on !== false, payload)
        return { ok: false, code: 'unknown_assist_op' }
    }

    let glossOn = false
    async function toggleGlossHints(on, opts = {}) {
        glossOn = on
        window.__readerAssistGlossOn = on
        let gPanel = host.querySelector('[data-gloss-panel]')
        if (!on) {
            if (gPanel) gPanel.remove()
            return { ok: true, on: false }
        }
        const texts = collectBlocksInDoc((ctx.view.renderer.getContents()[0] || {}).doc, false).slice(0, 12).map(b => (b.textContent || '').trim())
        const r = await postAssist(apiRoot, '/api/reader/assist/wordlens', { text: texts.join('\n'), lang: opts.lang || 'en', max_hints: opts.max_hints || 8 })
        if (gPanel) gPanel.remove()
        gPanel = document.createElement('div')
        gPanel.setAttribute('data-gloss-panel', '1')
        gPanel.style.cssText = 'position:absolute;left:12px;top:44px;max-width:min(360px,calc(100% - 24px));z-index:56;padding:8px 10px;border-radius:10px;background:rgba(251,249,242,.95);color:#192d2c;box-shadow:0 4px 14px rgba(0,0,0,.15);font:12px/1.45 system-ui;'
        const h = document.createElement('div')
        h.textContent = '词义提示（按原形词形映射与提示密度筛选）'
        h.style.fontWeight = '600'
        gPanel.appendChild(h)
        for (const it of (r && r.hints) || []) {
            const d = document.createElement('div')
            d.setAttribute('data-gloss-item', it.lemma || it.token)
            d.textContent = `${it.token} → ${it.gloss}`
            gPanel.appendChild(d)
        }
        host.appendChild(gPanel)
        return { ok: true, on: true, hints: (r && r.hints) || [] }
    }

    // Query panel jump binding wrapper
    async function runQa(opts) {
        // Patch onJump by supplying opts.onJump directly to runQueryAndRender (it uses opts.onJump)
        return runQueryAndRender({ ...opts, onJump: c => jumpToCitation(c) }, { getHost, apiRoot, bookId: ctx.bookId, sourceHash: ctx.sourceHash, getCurrentChapter: () => curSectionIndex() + 1 }, domApi)
    }

    // Assist command queue polling
    let cmdSeq = 0
    let disposed = false
    async function pollOnce() {
        if (disposed) return { ok: false, disposed: true }
        try {
            const r = await fetch(apiRoot + '/api/reader/assist/command?session_id=' + encodeURIComponent(ctx.sessionId) + '&after_seq=' + cmdSeq)
            let body = await r.json()
            for (let i = 0; i < 3 && typeof body === 'string'; i++) body = JSON.parse(body)
            if (body && body.cmds && body.cmds.length) {
                for (const c of body.cmds) {
                    if (Number(c.seq) > cmdSeq) cmdSeq = Number(c.seq)
                    let p = c.payload
                    if (typeof p === 'string') { try { p = JSON.parse(p) } catch (e) { p = {} } }
                    await handleCommand(c.op, p)
                }
            } else if (body && body.seq != null && Number(body.seq) > cmdSeq && !body.cmds?.length) {
                // Keep cursor monotonic only on non-empty commands handled above to avoid skipping concurrent append
            }
        } catch (e) {}
        return { ok: true, cmdSeq }
    }
    const cmdTimer = setInterval(pollOnce, 500)

    const api = {
        domApi, bi, tts, runQa, jumpToCitation, translateSelection, toggleGlossHints,
        handleCommand, selectionAction, pollOnce, collectSentences,
        clearAll: () => { domApi.closePanel(); bi.clearBilingual(); tts.stop('clear') },
        dispose: () => {
            if (disposed) return
            disposed = true
            clearInterval(cmdTimer)
            clearTimeout(jumpHlTimer)
            clearJumpHighlight()
            tts.dispose()
            bi.clearBilingual()
        },
    }
    window.__assist017 = api
    window.__readerAssist = window.__readerAssist || {}
    window.__readerAssist.assist = api
    return api
}

export function installPdfAssist017(opts) {
    // opts: { host, sid, bookId, sourceHash, getSelected, getVisiblePages, findPdfRange, goToPage, signal, pdfRangeFetch }
    const apiRoot = ''
    const apiOrigin = location.origin
    const host = opts.host
    // Panel host fixed on right side so absolute panel children position cleanly.
    let wrap = document.getElementById('assist-pdf-panel-wrap')
    if (!wrap) {
        wrap = document.createElement('div')
        wrap.id = 'assist-pdf-panel-wrap'
        wrap.style.cssText = 'position:fixed;top:56px;right:0;bottom:0;width:min(430px,100vw);pointer-events:none;z-index:60;'
        document.body.appendChild(wrap)
    }
    const getHost = () => wrap
    // Panels inside wrap should be clickable and positioned relative to wrap (width auto).
    const domApi = createAssistDomApi({
        getHost,
        apiRoot: '',
        apiOrigin,
        bookId: opts.bookId,
        sourceHash: opts.sourceHash,
        sessionId: opts.sid,
        getSelectionPayload: () => {
            const p = opts.getSelected && opts.getSelected()
            if (!p) return {}
            return { quote: p.quote, chapter: (p.page_index || 0) + 1, page_index: p.page_index || 0, context_before: p.prefix || '', context_after: p.suffix || '', locatorJson: '' }
        },
        getCurrentChapter: () => 1,
    })
    // Override panel positioning inside fixed wrapper so panel top-left anchored to wrapper.
    const origEnsurePanel = domApi.openPanelShell
    // Patch panel geometry right after open via wrapper CSS override
    const st = document.createElement('style')
    st.textContent = '#assist-pdf-panel-wrap [data-assist-panel]{position:absolute!important;left:12px!important;right:12px!important;top:8px!important;width:auto!important;max-height:80vh!important;pointer-events:auto!important;}'
    document.head.appendChild(st)

    async function pdfVerifiedLocator() {
        const p = opts.getSelected && opts.getSelected()
        if (!p || !p.quote) return { ok: false, code: 'no_text' }
        const r = await opts.pdfRangeFetch('resolve', JSON.stringify(p))
        if (!r || !r.ok || !r.value) {
            return { ok: false, code: (r && (r.error || r.code)) || 'pdf_resolve_failed', raw: r }
        }
        const ver = await postAssist('', '/api/reader/assist/pdf/verify', {
            session_id: opts.sid, book_id: opts.bookId, source_hash: opts.sourceHash, locator: r.value,
        })
        if (!ver || !ver.ok) return { ok: false, code: (ver && ver.code) || 'pdf_verify_failed', raw: ver }
        return { ok: true, quote: ver.quote || p.quote, chapter: ver.chapter || (p.page_index || 0) + 1, locatorJson: ver.locator_json || r.value }
    }

    async function doPdfLookup() {
        const p = (opts.getSelected && opts.getSelected()) || {}
        const v = await pdfVerifiedLocator()
        const payload = {
            quote: (v.ok && v.quote) || p.quote || '',
            chapter: v.chapter || (p.page_index || 0) + 1,
            locatorJson: v.ok ? v.locatorJson : '',
            context_before: p.prefix || '', context_after: p.suffix || '',
        }
        const res = await domApi.doLookup(payload)
        if (!v.ok && res && res.ok) {
            // Ensure source stays disabled when PDF locator verify failed
            const meta = wrap.querySelector('[data-source-verified]')
            if (meta) { meta.setAttribute('data-source-verified', 'false'); meta.setAttribute('data-save-source-enabled', 'false'); meta.textContent = '临时查词 · 禁用存来源（PDF 复核未通过）' }
        }
        return res
    }

    async function doPdfTranslate() {
        const p = (opts.getSelected && opts.getSelected()) || {}
        const quote = (p && p.quote) || ''
        if (!quote) return { ok: false, code: 'no_text' }
        const tr = await apiJson('/api/reader/assist/translation/batch', {
            input_json: JSON.stringify({
                book_id: opts.bookId, source_hash: opts.sourceHash, session_id: opts.sid,
                items_json: JSON.stringify([{ id: 'pdf-sel', text: quote, tag: 'p' }]),
                provider: '', src_lang: 'en', tgt_lang: 'zh-CN', batch_id: 'pdf-sel-' + Date.now().toString(36),
            }),
        })
        const r0 = (tr.results || [])[0] || {}
        const el = document.createElement('div')
        el.setAttribute('data-pdf-sel-trans-card', '1')
        el.style.cssText = 'position:fixed;left:12px;bottom:48px;z-index:62;max-width:min(420px,calc(100vw - 24px));padding:10px 12px;border-radius:10px;background:#fbf9f2;color:#192d2c;border:1px solid rgba(19,104,93,.35);box-shadow:0 6px 18px rgba(0,0,0,.2);font:13px/1.5 system-ui;'
        const old = document.querySelector('[data-pdf-sel-trans-card]')
        if (old) old.remove()
        const q = document.createElement('div'); q.textContent = '原文：' + quote
        const t = document.createElement('div'); t.setAttribute('data-trans-out', '1'); t.textContent = r0.ok ? '译文：' + r0.translated : ('翻译失败（原文保留）：' + (r0.code || ''))
        const x = document.createElement('button'); x.type = 'button'; x.textContent = '关闭'; x.addEventListener('click', () => el.remove())
        el.appendChild(q); el.appendChild(t); el.appendChild(x)
        document.body.appendChild(el)
        return tr
    }

    // PDF bilingual sidebar (never modifies PDF page DOM)
    let pdfBiOn = false
    const pdfBiItems = []
    async function togglePdfBilingual(on) {
        pdfBiOn = on !== undefined ? on : !pdfBiOn
        const side = document.getElementById('assist-pdf-side')
        const btn = document.getElementById('assist-bi')
        if (btn) btn.setAttribute('aria-pressed', pdfBiOn ? 'true' : 'false')
        if (!side) return { ok: false }
        if (!pdfBiOn) { side.hidden = true; side.innerHTML = ''; return { ok: true, on: false } }
        side.hidden = false
        const pages = (opts.getVisiblePages && opts.getVisiblePages()) || []
        pdfBiItems.length = 0
        for (const vp of pages) {
            if (!vp || !vp.text || !vp.text.trim()) continue
            pdfBiItems.push({ id: 'pg' + vp.number, text: vp.text.trim().slice(0, 3000), page: vp.number })
        }
        await renderPdfBiBatch(pdfBiItems, '')
        return { ok: true, on: true, count: pdfBiItems.length }
    }

    async function renderPdfBiBatch(items, onlyIds) {
        const side = document.getElementById('assist-pdf-side')
        if (!side) return
        if (!onlyIds) side.innerHTML = '<div style="font-weight:600;margin-bottom:6px;">PDF 双语译文旁栏</div>'
        const r = await apiJson('/api/reader/assist/translation/batch', {
            input_json: JSON.stringify({
                book_id: opts.bookId, source_hash: opts.sourceHash, session_id: opts.sid,
                items_json: JSON.stringify(items.map(it => ({ id: it.id, text: it.text, tag: 'p' }))),
                only_ids_json: onlyIds || '', provider: '', src_lang: 'en', tgt_lang: 'zh-CN',
                batch_id: 'pdf-bi-' + Date.now().toString(36),
            }),
        })
        for (const res of (r.results || [])) {
            if (res.skipped || res.filtered_by_retry) continue
            let row = side.querySelector(`[data-pdf-trans-id="${res.id}"]`)
            if (!row) {
                row = document.createElement('div')
                row.setAttribute('data-pdf-trans-id', res.id)
                row.style.cssText = 'margin:6px 0;padding:6px;border-top:1px dashed rgba(19,104,93,.3);font:13px/1.5 system-ui;'
                side.appendChild(row)
            }
            row.innerHTML = ''
            const t = document.createElement('div')
            t.textContent = res.ok && res.translated ? res.translated : ('翻译失败：' + (res.code || '') + '（原文保留）')
            if (!(res.ok && res.translated)) t.setAttribute('data-pdf-trans-error', res.code || 'error')
            row.appendChild(t)
            if (!res.ok || !res.translated) {
                const b = document.createElement('button')
                b.type = 'button'
                b.textContent = '重试此段'
                b.setAttribute('data-pdf-trans-retry', res.id)
                b.addEventListener('click', () => {
                    const it = pdfBiItems.find(x => x.id === res.id)
                    if (it) renderPdfBiBatch([it], '')
                })
                row.appendChild(b)
            }
        }
    }

    // PDF TTS sentences from visible pages text layers
    function collectPdfSentences() {
        const out = []
        const pages = (opts.getVisiblePages && opts.getVisiblePages()) || []
        for (const vp of pages) {
            if (!vp || !vp.text) continue
            const sents = splitSentencesWithOffsets(vp.text)
            for (const s of sents) {
                let occ = 1, p0 = 0
                for (;;) { const at = vp.text.indexOf(s.text, p0); if (at < 0 || at >= s.start) break; occ++; p0 = at + s.text.length }
                out.push({ quote: s.text, page_index: vp.number - 1, spine_index: vp.number, cfi: '', occ_in_block: occ })
            }
        }
        return out
    }
    function findPdfRangeForSentence(cur) {
        if (!opts.findPdfRange) return null
        return opts.findPdfRange(cur.page_index || 0, cur.quote, cur.occ_in_block || 1)
    }

    const tts = createTtsEngine({
        getHost, apiRoot: '', apiOrigin, bookId: opts.bookId, sourceHash: opts.sourceHash, sessionId: opts.sid,
        collectSentences: async () => collectPdfSentences(), findRangeForSentence: findPdfRangeForSentence,
    })

    const api = {
        domApi, tts, doPdfLookup, doPdfTranslate, togglePdfBilingual, pdfVerifiedLocator,
        dispose: () => { tts.dispose() },
    }
    // Wire header buttons if present
    const on = (id, fn) => { const b = document.getElementById(id); if (b) b.addEventListener('click', e => { e.preventDefault(); fn() }) }
    on('assist-dict', () => doPdfLookup())
    on('assist-tr', () => doPdfTranslate())
    on('assist-tts', () => tts.start({}))
    on('assist-bi', () => togglePdfBilingual())

    // PDF assist command queue polling
    let cmdSeq = 0
    async function pollOnce() {
        if (opts.signal && opts.signal.aborted) return
        try {
            const r = await fetch('/api/reader/assist/command?session_id=' + encodeURIComponent(opts.sid) + '&after_seq=' + cmdSeq, { signal: opts.signal })
            let body = await r.json()
            for (let i = 0; i < 3 && typeof body === 'string'; i++) body = JSON.parse(body)
            for (const c of (body.cmds || [])) {
                if (Number(c.seq) > cmdSeq) cmdSeq = Number(c.seq)
                let p = c.payload
                if (typeof p === 'string') { try { p = JSON.parse(p) } catch (e) { p = {} } }
                if (c.op === 'assist_tts') await tts.start(p)
                else if (c.op === 'assist_tts_ctrl') await tts.ctrl(p.cmd || p.action, p)
                else if (c.op === 'assist_lookup') await doPdfLookup()
                else if (c.op === 'assist_translate') await doPdfTranslate()
                else if (c.op === 'assist_bilingual') await togglePdfBilingual(p.on)
                else if (c.op === 'assist_clear') { tts.stop('clear'); togglePdfBilingual(false); domApi.closePanel() }
            }
        } catch (e) {}
    }
    const timer = setInterval(pollOnce, 500)
    if (opts.signal) opts.signal.addEventListener('abort', () => { clearInterval(timer); api.dispose() }, { once: true })
    api.pollOnce = pollOnce

    window.__assistPdf017 = api
    return api
}

// ══════════════════════════════════════════════════════════════════════════
// 脚注弹层与脚注内选区（可反查 -> 原书 locator 复核；不可反查 -> 临时查词禁存来源）
// ══════════════════════════════════════════════════════════════════════════

export function setupFootnoteAssist017(opts) {
    // opts: { view, book, host, apiRoot, locatorUrl, sessionId, bookId, sourceHash, domApi, canonicalSectionText }
    const { view, book, host } = opts
    const fnHandler = new FootnoteHandler()
    let sectionIndexOfLink = 0
    let popupEl = null
    let lastSelKey = ''
    const boundDocs = new WeakSet()

    const unwrapJson = async (r) => {
        let v = await r.json()
        for (let i = 0; i < 3 && typeof v === 'string'; i++) { try { v = JSON.parse(v) } catch (e) { break } }
        return v
    }

    const onLink = e => {
        const cs = view.renderer.getContents() || []
        sectionIndexOfLink = cs.length ? Number(cs[0].index || 0) : 0
        try { fnHandler.handle(book, e) } catch (err) {}
    }
    view.addEventListener('link', onLink)

    fnHandler.addEventListener('render', e => {
        const detail = e.detail || {}
        const pv = detail.view
        if (!pv) return
        if (popupEl) popupEl.remove()
        popupEl = document.createElement('div')
        popupEl.setAttribute('data-footnote-popup', '1')
        popupEl.style.cssText = 'position:absolute;left:8%;right:8%;bottom:16px;height:250px;z-index:90;border-radius:12px;background:#fbf9f2;color:#192d2c;border:1px solid rgba(19,104,93,.45);box-shadow:0 10px 30px rgba(0,0,0,.28);overflow:hidden;font:13px/1.4 system-ui;'
        const bar = document.createElement('div')
        bar.style.cssText = 'display:flex;justify-content:space-between;align-items:center;padding:5px 10px;background:rgba(19,104,93,.1);font-size:12px;'
        const t = document.createElement('span')
        t.textContent = '脚注（弹层内选词可查词）'
        const cb = document.createElement('button')
        cb.type = 'button'
        cb.textContent = '关闭脚注'
        cb.setAttribute('data-footnote-close', '1')
        cb.addEventListener('click', () => closePopup())
        bar.appendChild(t)
        bar.appendChild(cb)
        pv.style.cssText = 'display:block;width:100%;height:216px;'
        popupEl.appendChild(bar)
        popupEl.appendChild(pv)
        host.appendChild(popupEl)

        const bindContents = () => {
            for (const c of (pv.renderer && pv.renderer.getContents ? pv.renderer.getContents() : [])) {
                if (c.doc) bindPopupDoc(c.doc)
            }
        }
        pv.addEventListener('load', () => setTimeout(bindContents, 30))
        let tries = 0
        const iv = setInterval(() => {
            tries++
            bindContents()
            if (tries > 30 || !popupEl || !popupEl.isConnected) clearInterval(iv)
        }, 100)
    })

    function closePopup() {
        if (popupEl) popupEl.remove()
        popupEl = null
        lastSelKey = ''
    }

    function bindPopupDoc(doc) {
        if (!doc || boundDocs.has(doc)) return
        boundDocs.add(doc)
        let timer = null
        const check = () => {
            if (timer) clearTimeout(timer)
            timer = setTimeout(() => {
                if (!popupEl || !popupEl.isConnected) return
                const sel = doc.getSelection()
                if (!sel || sel.isCollapsed || !sel.rangeCount) return
                const r = sel.getRangeAt(0)
                const q = (r.toString() || '').trim()
                if (!q) return
                const key = q + '|' + r.startOffset + '|' + r.endOffset
                if (key === lastSelKey) return
                lastSelKey = key
                handleFootnoteSelect(r, q, doc).catch(() => {})
            }, 150)
        }
        doc.addEventListener('mouseup', check)
        doc.addEventListener('selectionchange', check)
    }

    async function handleFootnoteSelect(popRange, q, popDoc) {
        // Attempt map back to main book original footnote element.
        let locatorJson = ''
        let mappedCfi = ''
        try {
            const detail = fnHandlerLastDetail(view, book, popDoc)
            const targetSpine = detail && detail.index != null ? Number(detail.index) : sectionIndexOfLink
            const targetHref = detail && detail.href ? String(detail.href) : ''
            // Find footnote element in the MAIN rendered document containing sectionIndexOfLink (or targetSpine).
            const contents = view.renderer.getContents() || []
            const mainEntry = contents.find(c => Number(c.index) === targetSpine) || contents.find(c => Number(c.index) === sectionIndexOfLink)
            if (mainEntry && mainEntry.doc) {
                const mainDoc = mainEntry.doc
                // Find element in mainDoc whose text contains q and is an aside/li/note block.
                let elMain = null
                if (targetHref.includes('#')) {
                    const id = targetHref.split('#')[1]
                    if (id) elMain = mainDoc.getElementById(id)
                }
                if (!elMain) {
                    const cands = mainDoc.querySelectorAll('aside, li, .note, section')
                    for (const c of cands) {
                        if ((c.textContent || '').includes(q) && (c.getAttribute('epub:type') === 'footnote' || c.classList.contains('note') || c.tagName.toLowerCase() === 'li')) {
                            elMain = c
                            break
                        }
                    }
                }
                if (elMain) {
                    const { full, segs } = blockTextSegments(elMain)
                    const at = full.indexOf(q)
                    if (at >= 0) {
                        const r = rangeFromCharOffsets(segs, at, at + q.length)
                        if (r) {
                            mappedCfi = view.getCFI(Number(mainEntry.index), r)
                            const texts = []
                            for (let i = 0; i <= Number(mainEntry.index); i++) texts.push(await opts.canonicalSectionText(book, i))
                            let beforeCnt = 0
                            for (let i = 0; i < Number(mainEntry.index); i++) beforeCnt += countOccSimple(texts[i] || '', q)
                            const prefix = (texts[Number(mainEntry.index)] || '').split(q).slice(0, 1).join('')
                            // Count non-overlapping occurrences before character pos in canonical text
                            const canonTxt = texts[Number(mainEntry.index)] || ''
                            let occ = beforeCnt + 1
                            try {
                                const posInCanon = canonTxt.indexOf(q)
                                if (posInCanon >= 0) occ = beforeCnt + countOccSimple(canonTxt.slice(0, posInCanon), q) + 1
                            } catch (e) {}
                            const msg = {
                                schema_version: 1, kind: 'locator_select',
                                session_id: opts.sessionId, book_id: opts.bookId, source_hash: opts.sourceHash,
                                engine: 'foliate-js@3d794195',
                                resource_href: (book.sections[Number(mainEntry.index)] && book.sections[Number(mainEntry.index)].id) || 'section',
                                resource_index: Number(mainEntry.index), cfi: mappedCfi, range_cfi: '', text_quote: q,
                                occurrence: occ, context_before: '', context_after: '',
                                img_index: 0, alt: '', natural_width: 0, natural_height: 0,
                                seq: (window.__reader.seq = (window.__reader.seq || 0) + 1),
                                ts: Math.floor(Date.now() / 1000),
                            }
                            const postR = await fetch(opts.locatorUrl, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(msg) })
                            await postR.text()
                            const pr = await unwrapJson(await fetch(opts.locatorUrl + '?session_id=' + encodeURIComponent(opts.sessionId)))
                            locatorJson = pr && pr.locator_json ? String(pr.locator_json) : ''
                        }
                    }
                }
            }
        } catch (e) {
            locatorJson = ''
        }
        window.__readerAssistFootnote = { lastQuote: q, mapped: !!locatorJson, cfi: mappedCfi, ts: Date.now() }
        // domApi.doLookup runs server-side locator_verify_core; if mapping false backend returns source_verified=false.
        await opts.domApi.doLookup({ quote: q, locatorJson, word: q.split(/\s+/)[0] })
    }

    function countOccSimple(text, needle) {
        if (!needle) return 0
        let n = 0, p = 0
        while (true) { const at = text.indexOf(needle, p); if (at < 0) break; n++; p = at + needle.length }
        return n
    }

    function fnHandlerLastDetail(v, b, popDoc) {
        // Last rendered fragment info stored on handler closure via detail captured below
        return lastDetail
    }
    let lastDetail = null
    fnHandler.addEventListener('render', e => { lastDetail = e.detail || null })

    return {
        close: closePopup,
        dispose: () => {
            view.removeEventListener('link', onLink)
            closePopup()
        },
        handler: fnHandler,
    }
}
