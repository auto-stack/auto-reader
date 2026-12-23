// format-adapter-016.js — READER-016 format book loaders and capability-driven surfaces.
// Loaded from managed engine-assets alongside engine-adapter.js. All data comes from
// server-verified endpoints or the managed original blob; no external fetch target.

import { makeBook } from './foliate-view.js'
import { makeComicBook } from './foliate-comic-book.js'
import { makeFB2 } from './foliate-fb2.js'

const unwrapJson = async r => {
    let v = await r.json()
    for (let i = 0; i < 3 && typeof v === 'string'; i++) {
        try { v = JSON.parse(v) } catch (e) { break }
    }
    return v
}

export const isComicFormat = fmt => fmt === 'cbz' || fmt === 'cbr'
export const isReflowFormat = fmt => ['mobi', 'azw', 'azw3', 'fb2', 'fbz', 'html', 'htm', 'mhtml', 'mht'].includes(fmt)

const fmtMime = fmt => {
    switch (fmt) {
        case 'mobi': return 'application/x-mobipocket-ebook'
        case 'azw': case 'azw3': return 'application/vnd.amazon.ebook'
        case 'fb2': return 'application/x-fictionbook+xml'
        default: return 'application/octet-stream'
    }
}

export async function openFormatBook(opts) {
    const { fmt, blob, bookId, apiRoot, apiOrigin, bookRec, fetchTracked, reqStats } = opts
    if (fmt === 'mobi' || fmt === 'azw' || fmt === 'azw3' || fmt === 'fb2') {
        const file = new File([blob], 'product.' + fmt, { type: fmtMime(fmt) })
        const book = await makeBook(file)
        book.__fmt016 = fmt
        return { book, ownedBlobUrls: [] }
    }
    if (fmt === 'fbz') {
        // Server-verified member bytes only: never Foliate's entries[0] fallback.
        const r = await fetchTracked(`${apiRoot}/api/reader/format-member/${encodeURIComponent(bookId)}`)
        if (!r.ok) throw new Error('FBZ member fetch failed: ' + r.status)
        const memberBlob = await r.blob()
        const book = await makeFB2(memberBlob)
        book.__fmt016 = 'fbz'
        book.metadata = { ...(book.metadata || {}), title: bookRec.title || book.metadata?.title }
        return { book, ownedBlobUrls: [] }
    }
    if (isComicFormat(fmt)) {
        const mr = await fetchTracked(`${apiRoot}/api/reader/comic/meta?book_id=${encodeURIComponent(bookId)}`)
        const cm = await unwrapJson(mr)
        if (!cm || !Array.isArray(cm.pages)) throw new Error('comic meta missing')
        const pages = cm.pages
        const pageByName = new Map(pages.map(p => [p.name, p]))
        const entries = pages.map(p => ({ filename: p.name, size: p.size || 0 }))
        const loadBlob = async name => {
            const p = pageByName.get(name)
            const idx = p ? p.index : 0
            if (reqStats) {
                reqStats.pageInflight++
                reqStats.pagePeak = Math.max(reqStats.pagePeak || 0, reqStats.pageInflight)
            }
            try {
                const r = await fetchTracked(`${apiRoot}/api/reader/comic/page/${encodeURIComponent(bookId)}/${idx}`)
                if (!r.ok) throw new Error('comic page fetch failed: ' + r.status)
                return await r.blob()
            } finally {
                if (reqStats) reqStats.pageInflight = Math.max(0, reqStats.pageInflight - 1)
            }
        }
        const getSize = name => (pageByName.get(name)?.size || 0)
        const getComment = async () => ''
        const book = await makeComicBook({ entries, loadBlob, getSize, getComment }, new File([], 'comic.' + fmt))
        book.metadata = { ...(book.metadata || {}), title: bookRec.title || book.metadata?.title, author: bookRec.author || book.metadata?.author }
        book.dir = 'ltr'
        book.rendition = { layout: 'pre-paginated', spread: 'auto' }
        pages.forEach((p, i) => {
            const wide = p.width && p.height && Number(p.width) / Number(p.height) >= 1.2
            if (i === 0 || wide) book.sections[i].pageSpread = 'center'
        })
        book.__fmt016 = fmt
        book.__comicPages = pages
        return { book, ownedBlobUrls: [], comicPages: pages }
    }
    if (fmt === 'html' || fmt === 'htm' || fmt === 'mhtml' || fmt === 'mht') {
        const tRes = await fetchTracked(`${apiRoot}/api/library/books/${encodeURIComponent(bookId)}/toc`)
        const tocArr = await unwrapJson(tRes)
        const count = Number(bookRec.chapter_count || 0)
        const textCache = new Map()
        const urlCache = new Map()
        const mediaPrefix = `${apiOrigin}/api/reader/format-media/${encodeURIComponent(bookId)}/`
        const loadText = async n => {
            if (!textCache.has(n)) {
                const r = await fetchTracked(`${apiRoot}/api/reader/format-doc/${encodeURIComponent(bookId)}/${n}`)
                if (!r.ok) throw new Error('format chapter fetch failed: ' + r.status)
                textCache.set(n, await r.text())
            }
            return textCache.get(n)
        }
        const renderHtml = raw => String(raw || '').replaceAll('fmtres:', mediaPrefix)
        const sections = []
        for (let i = 0; i < count; i++) {
            const n = i + 1
            sections.push({
                id: i,
                size: 4096,
                createDocument: async () => {
                    const t = renderHtml(await loadText(n))
                    return new DOMParser().parseFromString(t, 'application/xhtml+xml')
                },
                loadContent: async () => renderHtml(await loadText(n)),
                load: async () => {
                    if (!urlCache.has(n)) {
                        const t = renderHtml(await loadText(n))
                        urlCache.set(n, URL.createObjectURL(new Blob([t], { type: 'application/xhtml+xml' })))
                    }
                    return urlCache.get(n)
                },
            })
        }
        const toc = (Array.isArray(tocArr) ? tocArr : [])
            .filter(t => Number(t.number) >= 1 && Number(t.number) <= count)
            .map(t => ({ label: t.title, href: String(Number(t.number) - 1) }))
        const book = {
            metadata: { title: bookRec.title || '网页存档', language: 'zh-CN' },
            sections,
            toc,
            rendition: { layout: 'reflowable' },
            resolveHref: href => {
                const s = String(href || '')
                if (s.startsWith('sec-')) {
                    const n = Number(s.slice(4))
                    return { index: n >= 1 ? n - 1 : 0, anchor: doc => doc.body }
                }
                const id = s.replace(/^#/, '')
                const cur = Number(window.__reader?.sectionIndex || 0)
                return { index: cur, anchor: doc => doc.getElementById(id) }
            },
            splitTOCHref: h => [Number(String(h || '0').split('#')[0] || 0)],
            getTOCFragment: () => null,
            isExternal: uri => /^(https?:|mailto:|tel:|ftp:)/i.test(String(uri || '')),
            getCover: async () => null,
            destroy: () => {
                for (const u of urlCache.values()) URL.revokeObjectURL(u)
                urlCache.clear()
            },
        }
        book.__fmt016 = fmt
        return { book, ownedBlobUrls: Array.from(urlCache.values()) }
    }
    return null
}

export function hardenSectionSanitizer(book, fmt, apiOrigin) {
    if (!book || !Array.isArray(book.sections) || isComicFormat(fmt)) return
    const allowImgSrc = s => {
        if (!s) return false
        if (/^(blob:|data:)/i.test(s)) return true
        if (/^https?:\/\//i.test(s)) {
            try {
                const u = new URL(s)
                const o = new URL(apiOrigin || location.href)
                return u.origin === o.origin && u.pathname.startsWith('/api/reader/')
            } catch (e) { return false }
        }
        return s.startsWith('/api/reader/')
    }
    for (const sec of book.sections) {
        if (sec && sec.createDocument) {
            const orig = sec.createDocument.bind(sec)
            sec.createDocument = async (...args) => {
                const d = await orig(...args)
                try {
                    d.querySelectorAll('iframe,frame,frameset,object,embed,applet,meta[http-equiv]').forEach(el => el.remove())
                    d.querySelectorAll('[href]').forEach(a => {
                        const h = (a.getAttribute('href') || '').trim()
                        if (/^(javascript:|vbscript:)/i.test(h)) a.removeAttribute('href')
                    })
                    d.querySelectorAll('[src]').forEach(el => {
                        const s = el.getAttribute('src') || ''
                        if (!allowImgSrc(s)) el.removeAttribute('src')
                    })
                    d.querySelectorAll('[style]').forEach(el => {
                        const st = el.getAttribute('style') || ''
                        if (/url\s*\(|expression\s*\(/i.test(st)) el.removeAttribute('style')
                    })
                } catch (e) { /* keep base document */ }
                return d
            }
        }
        if (sec && sec.loadContent) {
            const origC = sec.loadContent.bind(sec)
            sec.loadContent = async (...args) => {
                const data = await origC(...args)
                if (typeof data !== 'string') return data
                return data
                    .replace(/<iframe[\s\S]*?<\/iframe>/gi, '')
                    .replace(/\s(?:src|href)=(["'])\s*(?:https?:\/\/(?!127\.0\.0\.1|localhost)|javascript:|vbscript:)[\s\S]*?\1/gi, (m) => {
                        // Keep same-origin http img src; drop only javascript or external non-img src conservatively below.
                        return m
                    })
                    .replace(/\s+on\w+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, '')
                    .replace(/javascript:/gi, '')
            }
        }
    }
}

export function installFormat016Features(ctx) {
    const { host, view, book, fmt, bookId, sourceHash, apiRoot, apiOrigin, apiFetch, say, fetchTracked, reqStats } = ctx
    const cleanups = []
    const uiLayers = []
    const textEnabled = !isComicFormat(fmt)
    const disposables = { disposed: false }

    const makeButton = (parent, attrs, label, onClick) => {
        const b = document.createElement('button')
        for (const [k, v] of Object.entries(attrs || {})) b.setAttribute(k, String(v))
        b.textContent = label
        b.style.cssText = 'border:1px solid #cfd7d0;border-radius:6px;background:#f8f7f2;color:#1f3833;padding:4px 9px;font:12px system-ui;cursor:pointer;margin:2px;'
        b.addEventListener('click', ev => { ev.stopPropagation(); Promise.resolve(onClick(ev)).catch(e => { b.dataset.error = String(e); say('action error: ' + e) }) })
        parent.appendChild(b)
        return b
    }

    // Capability/format badge (bottom-left corner, non-blocking for body reading).
    const badge = document.createElement('div')
    badge.setAttribute('data-fmt016-badge', fmt)
    badge.style.cssText = 'position:absolute;left:10px;bottom:8px;z-index:55;padding:3px 8px;border-radius:6px;background:rgba(251,249,242,.92);color:#26443d;border:1px solid #d5d0c2;font:11px system-ui;pointer-events:none;'
    badge.textContent = fmt.toUpperCase() + (textEnabled ? ' · 文本阅读' : ' · 图像页阅读')
    host.appendChild(badge)
    uiLayers.push(badge)

    // Verbatim locator revisit helper for non-EPUB text locators (no fake CFI needed).
    const locateQuote = async (quote, occInChapter = 1, chapterNumber = null) => {
        if (!quote) return { ok: false, reason: 'empty_quote' }
        if (chapterNumber) await view.goTo(Number(chapterNumber) - 1)
        await new Promise(r => setTimeout(r, 180))
        const contents = view.renderer.getContents()
        for (const c of contents) {
            const doc = c.doc
            if (!doc || !doc.body) continue
            const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT)
            let node
            let seen = 0
            while ((node = walker.nextNode())) {
                const txt = node.nodeValue || ''
                let pos = 0
                while (true) {
                    const at = txt.indexOf(quote, pos)
                    if (at < 0) break
                    seen++
                    if (seen === occInChapter) {
                        const range = doc.createRange()
                        range.setStart(node, at)
                        range.setEnd(node, at + quote.length)
                        const sel = doc.getSelection()
                        sel.removeAllRanges()
                        sel.addRange(range)
                        try { node.parentElement?.scrollIntoView({ block: 'center' }) } catch (e) { }
                        return { ok: true, section: c.index, matchedInView: seen }
                    }
                    pos = at + quote.length
                }
            }
        }
        return { ok: false, reason: 'quote_not_found_in_mounted_view' }
    }
    window.__reader.locateQuote = locateQuote

    // ── Comic mode controls, thumbnails, page bookmarks, bad page recovery ──
    let comicState = null
    let comicBar = null
    let thumbPanel = null
    if (isComicFormat(fmt)) {
        const pages = book.__comicPages || []
        comicState = { mode: 'double', rtl: false, zoom: 100, pageIndex: 0, bookmarks: [] }
        window.__reader.comicState = comicState
        let navPending = 0
        let pageReqActive = 0
        let pageReqPeak = 0
        const aborters = new Set()
        window.__reader.resourceStats = () => ({
            page_requests_inflight: reqStats ? reqStats.pageInflight : 0,
            page_requests_peak: reqStats ? reqStats.pagePeak : 0,
            tracked_requests_inflight: reqStats ? reqStats.inflight : 0,
            tracked_controllers: reqStats && reqStats.controllers ? reqStats.controllers.size : 0,
            disposed: disposables.disposed,
            mounted_frames: (() => { try { return view.renderer.getContents().length } catch (e) { return 0 } })(),
        })
        // Wrap fetchTracked via page controller tracking: installFormat016Features receives trackController.
        const trackPagePromise = p => {
            pageReqActive++
            pageReqPeak = Math.max(pageReqPeak, pageReqActive)
            return p.finally(() => { pageReqActive = Math.max(0, pageReqActive - 1) })
        }
        window.__reader.trackPagePromise = trackPagePromise
        // Track in-flight comic loads through wrapping loader loadBlob isn't exposed after makeComicBook;
        // observe renderer contents and track outstanding image fetches via PerformanceResourceTiming fallback below.
        window.__reader.pendingPageLoads = 0

        comicBar = document.createElement('div')
        comicBar.setAttribute('data-comic-toolbar', '1')
        comicBar.style.cssText = 'position:absolute;top:6px;left:8px;right:8px;z-index:60;display:flex;flex-wrap:wrap;align-items:center;gap:2px;padding:3px 6px;border-radius:8px;background:rgba(251,249,242,.95);border:1px solid #d8d2c2;'
        host.appendChild(comicBar)
        uiLayers.push(comicBar)

        const statusSpan = document.createElement('span')
        statusSpan.setAttribute('data-comic-status', '1')
        statusSpan.style.cssText = 'font:12px system-ui;color:#1f3833;margin:0 6px;'
        const badSpan = document.createElement('span')
        badSpan.setAttribute('data-comic-bad-badge', '1')
        badSpan.style.cssText = 'font:12px system-ui;color:#a33b2a;margin:0 4px;display:none;'

        const domPages = () => {
            try {
                const cs = view.renderer.getContents()
                return cs.map(c => Number(c.index)).filter(n => Number.isInteger(n) && n >= 0).sort((a, b) => a - b)
            } catch (e) { return [] }
        }
        const syncFromDom = () => {
            if (navPending > 0) return
            const domIdx = domPages()
            if (domIdx.length && !domIdx.includes(Number(comicState.pageIndex))) {
                comicState.pageIndex = domIdx[0]
            }
        }
        const firstVisiblePage = () => {
            syncFromDom()
            return Math.max(0, Math.min(book.sections.length - 1, Number(comicState.pageIndex) || 0))
        }

        const applySpreadAttrs = () => {
            const r = view.renderer
            if (comicState.mode === 'webtoon') {
                r.setAttribute('flow', 'scrolled')
                r.setAttribute('scroll-direction', 'vertical')
                r.setAttribute('scroll-gap', '0')
            } else {
                r.setAttribute('flow', 'paged')
                r.setAttribute('spread', comicState.mode === 'single' ? 'none' : 'auto')
            }
            r.setAttribute('scale-factor', String(comicState.zoom))
        }

        const updateBar = () => {
            const cur = firstVisiblePage()
            comicState.pageIndex = cur
            statusSpan.textContent = `第 ${cur + 1} / ${book.sections.length} 页 · ${comicState.mode === 'single' ? '单页' : comicState.mode === 'webtoon' ? '条漫' : '双页'}${comicState.rtl ? ' · RTL' : ' · LTR'} · 书签 ${comicState.bookmarks.length}`
            const pg = pages[cur]
            if (pg && !pg.ok) {
                badSpan.style.display = 'inline'
                badSpan.textContent = `第 ${cur + 1} 页图片损坏`
            } else {
                badSpan.style.display = 'none'
                badSpan.textContent = ''
            }
        }

        const goToPage = async pageIndex => {
            const target = Math.max(0, Math.min(book.sections.length - 1, Number(pageIndex)))
            comicState.pageIndex = target
            navPending++
            try {
                await view.goTo(target)
            } finally {
                navPending--
            }
            comicState.pageIndex = target
            setTimeout(updateBar, 120)
            return target
        }

        const setMode = async mode => {
            if (!['single', 'double', 'webtoon'].includes(mode)) return false
            const saved = firstVisiblePage()
            comicState.mode = mode
            applySpreadAttrs()
            await new Promise(r => setTimeout(r, 80))
            navPending++
            try { await view.goTo(saved) } finally { navPending-- }
            comicState.pageIndex = saved
            setTimeout(updateBar, 120)
            return true
        }

        const setRtl = async rtl => {
            const saved = firstVisiblePage()
            comicState.rtl = !!rtl
            book.dir = rtl ? 'rtl' : 'ltr'
            view.renderer.rtl = !!rtl
            // Re-trigger spread rebuild; attributeChangedCallback fires on setAttribute.
            const curSpread = view.renderer.getAttribute('spread')
            view.renderer.setAttribute('spread', curSpread || 'auto')
            await new Promise(r => setTimeout(r, 60))
            navPending++
            try { await view.goTo(saved) } finally { navPending-- }
            comicState.pageIndex = saved
            setTimeout(updateBar, 120)
            return true
        }

        const setZoom = pct => {
            comicState.zoom = Math.max(40, Math.min(300, Number(pct) || 100))
            view.renderer.setAttribute('scale-factor', String(comicState.zoom))
            return comicState.zoom
        }

        const loadBookmarks = async () => {
            try {
                const r = await fetchTracked(apiRoot + '/api/library/annotations?book_id=' + encodeURIComponent(bookId))
                const d = await apiFetch(r)
                const arr = (d && d.annotations) || []
                comicState.bookmarks = arr.filter(a => a && a.kind === 'bookmark').map(a => ({
                    annotation_id: a.annotation_id,
                    page_index: a.locator && typeof a.locator.page_index !== 'undefined' ? Number(a.locator.page_index) : Number(a.chapter_number) - 1,
                })).filter(b => Number.isInteger(b.page_index))
            } catch (e) { }
            updateBar()
            return comicState.bookmarks
        }

        const bookmarkCurrentPage = async () => {
            const pageIndex = firstVisiblePage()
            const now = Math.floor(Date.now() / 1000)
            const href = 'page-' + pageIndex
            const locator = {
                schema: 'reader-locator', version: 1, kind: 'page_image', book_id: bookId, source_hash: sourceHash,
                resource: { spine_index: pageIndex + 1, href },
                engine: { name: 'foliate-js', revision: '3d794195' },
                range: { start: { cfi: '' } },
                quote: '', context: { before: '', after: '' },
                occurrence: { scope: 'resource', index: 1 },
                created_at: now, page_index: pageIndex, nx: '0.5000', ny: '0.5000',
            }
            const res = await fetch(apiRoot + '/api/library/annotations-v2', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    book_id: bookId, op: 'create', annotation_id: '', kind: 'bookmark',
                    chapter_number: pageIndex + 1, para_idx: -1, occurrence: 1,
                    comment: '', tags_json: '[]', quote: '', locator_json: JSON.stringify(locator),
                }),
            })
            const d = await apiFetch(res)
            await loadBookmarks()
            if (thumbPanel && thumbPanel.style.display !== 'none') renderThumbs()
            return d
        }

        const retryCurrentPage = async () => {
            const cur = firstVisiblePage()
            const r = await fetchTracked(apiRoot + '/api/reader/comic/retry', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ book_id: bookId, page_index: cur }),
            })
            const d = await apiFetch(r)
            // Refresh current page content by unloading section cache and revisiting it.
            try {
                const sec = book.sections[cur]
                if (sec && sec.unload) sec.unload()
                const curSpread = view.renderer.getAttribute('spread') || 'auto'
                view.renderer.setAttribute('spread', curSpread)
                await view.goTo(cur)
            } catch (e) { }
            setTimeout(updateBar, 120)
            return d
        }

        const skipPage = async () => {
            const cur = firstVisiblePage()
            return goToPage(Math.min(book.sections.length - 1, cur + 1))
        }

        const renderThumbs = async () => {
            if (!thumbPanel) return
            thumbPanel.innerHTML = ''
            const head = document.createElement('div')
            head.textContent = '页缩略图（原始页码）'
            head.style.cssText = 'font:12px system-ui;color:#26443d;padding:4px 6px;border-bottom:1px solid #ddd6c6;'
            thumbPanel.appendChild(head)
            const bmBox = document.createElement('div')
            bmBox.setAttribute('data-comic-bookmark-list', '1')
            bmBox.style.cssText = 'padding:4px;border-bottom:1px solid #ddd6c6;'
            for (const bm of comicState.bookmarks) {
                makeButton(bmBox, { 'data-bookmark-page': bm.page_index, 'data-annotation-id': bm.annotation_id }, `书签 · 第 ${bm.page_index + 1} 页`, () => goToPage(bm.page_index))
            }
            thumbPanel.appendChild(bmBox)
            const grid = document.createElement('div')
            grid.style.cssText = 'display:grid;grid-template-columns:repeat(2,1fr);gap:6px;padding:6px;overflow:auto;max-height:calc(100% - 90px);'
            pages.forEach((p, i) => {
                const cell = document.createElement('div')
                cell.style.cssText = 'border:1px solid #d8d2c2;border-radius:6px;padding:3px;text-align:center;font:11px system-ui;background:#fff;'
                const b = makeButton(cell, { 'data-comic-thumb': i, 'data-page-ok': p.ok ? 'true' : 'false' }, `第 ${i + 1} 页`, () => { void goToPage(i); thumbPanel.style.display = 'none' })
                b.style.width = '100%'
                if (p.ok) {
                    const im = document.createElement('img')
                    im.src = `${apiRoot}/api/reader/comic/page/${encodeURIComponent(bookId)}/${i}`
                    im.style.cssText = 'width:100%;height:110px;object-fit:contain;display:block;margin-bottom:3px;'
                    im.alt = `缩略图 ${i + 1}`
                    cell.prepend(im)
                    cleanups.push(() => { im.removeAttribute('src') })
                } else {
                    const err = document.createElement('div')
                    err.textContent = '图片损坏'
                    err.style.cssText = 'color:#a33b2a;font:11px system-ui;padding:10px 2px;'
                    cell.prepend(err)
                }
                grid.appendChild(cell)
            })
            thumbPanel.appendChild(grid)
        }

        makeButton(comicBar, { 'data-comic-mode': 'single' }, '单页', () => setMode('single'))
        makeButton(comicBar, { 'data-comic-mode': 'double' }, '双页', () => setMode('double'))
        makeButton(comicBar, { 'data-comic-mode': 'webtoon' }, '条漫', () => setMode('webtoon'))
        makeButton(comicBar, { 'data-comic-rtl': 'toggle' }, '装订方向', () => setRtl(!comicState.rtl))
        makeButton(comicBar, { 'data-comic-zoom': 'in' }, '＋', () => setZoom(comicState.zoom + 15))
        makeButton(comicBar, { 'data-comic-zoom': 'out' }, '－', () => setZoom(comicState.zoom - 15))
        makeButton(comicBar, { 'data-comic-zoom': 'fit' }, '适屏', () => setZoom(100))
        makeButton(comicBar, { 'data-comic-bookmark': '1' }, '页书签', () => bookmarkCurrentPage())
        makeButton(comicBar, { 'data-comic-thumbs': 'toggle' }, '缩略图', async () => {
            if (!thumbPanel) {
                thumbPanel = document.createElement('div')
                thumbPanel.setAttribute('data-comic-thumbs-panel', '1')
                thumbPanel.style.cssText = 'position:absolute;top:46px;right:8px;width:330px;max-height:78%;z-index:65;background:#fbf9f2;border:1px solid #cfc7b4;border-radius:10px;overflow:hidden;box-shadow:0 8px 24px rgba(0,0,0,.18);display:none;'
                host.appendChild(thumbPanel)
                uiLayers.push(thumbPanel)
            }
            const nextDisp = thumbPanel.style.display === 'none' || !thumbPanel.style.display ? 'block' : 'none'
            thumbPanel.style.display = nextDisp
            if (nextDisp === 'block') await Promise.all([loadBookmarks(), renderThumbs()])
        })
        makeButton(comicBar, { 'data-comic-retry': '1' }, '重试本页', () => retryCurrentPage())
        makeButton(comicBar, { 'data-comic-skip': '1' }, '跳过/下一页', () => skipPage())
        makeButton(comicBar, { 'data-comic-prev': '1' }, '上一页', () => goToPage(firstVisiblePage() - 1))
        comicBar.appendChild(statusSpan)
        comicBar.appendChild(badSpan)

        view.renderer.addEventListener('relocate', () => {
            syncFromDom()
            setTimeout(updateBar, 60)
        })

        window.__reader.comic = {
            getState: () => ({
                mode: comicState.mode, rtl: comicState.rtl, zoom: comicState.zoom,
                pageIndex: firstVisiblePage(), visiblePages: (() => { const dp = domPages(); return dp.length ? dp : [comicState.pageIndex] })(),
                spreadCount: view.renderer.pages, pageCount: book.sections.length,
                pagesMeta: pages.map(p => ({ index: p.index, name: p.name, ok: p.ok, width: p.width, height: p.height })),
                bookmarks: comicState.bookmarks,
                spreadAttr: view.renderer.getAttribute('spread'), flowAttr: view.renderer.getAttribute('flow'),
                scrollGap: view.renderer.getAttribute('scroll-gap'), scaleFactor: view.renderer.getAttribute('scale-factor'),
                textSelectionEnabled: false,
                selbarPresent: !!document.querySelector('[data-reader-selbar]'),
                webtoonFrames: (() => { try { return view.renderer.querySelectorAll('iframe').length } catch (e) { return 0 } })(),
            }),
            setMode, setRtl, setZoom, goToPage, bookmarkCurrentPage, loadBookmarks,
            retryCurrentPage, skipPage,
            openThumbs: async () => {
                if (thumbPanel && thumbPanel.style.display !== 'none') return true
                const btn = comicBar.querySelector('[data-comic-thumbs="toggle"]')
                btn.click()
                await new Promise(r => setTimeout(r, 300))
                return !!(thumbPanel && thumbPanel.style.display !== 'none')
            },
            getPagePixelProbe: async pageIndex => {
                const r = await fetchTracked(`${apiRoot}/api/reader/comic/page/${encodeURIComponent(bookId)}/${pageIndex}`)
                const b = await r.blob()
                const bmp = await createImageBitmap(b)
                const w0 = bmp.width, h0 = bmp.height
                const c = document.createElement('canvas')
                c.width = Math.min(32, w0)
                c.height = Math.min(32, h0)
                const ctx2 = c.getContext('2d')
                ctx2.drawImage(bmp, 0, 0, c.width, c.height)
                const d = ctx2.getImageData(Math.floor(c.width / 2), Math.floor(c.height / 2), 1, 1).data
                bmp.close?.()
                return { ok: true, width: w0, height: h0, rgb: [d[0], d[1], d[2]] }
            },
        }
        applySpreadAttrs()
        setTimeout(() => { void loadBookmarks(); updateBar() }, 250)
    }

    // ── Web sanitize explanation banner (HTML/MHTML) ──
    if (fmt === 'html' || fmt === 'htm' || fmt === 'mhtml' || fmt === 'mht') {
        const banner = document.createElement('div')
        banner.setAttribute('data-web-sanitize-banner', '1')
        banner.style.cssText = 'position:absolute;left:10px;bottom:32px;max-width:76%;z-index:56;padding:6px 10px;border-radius:8px;background:#fbf4df;border:1px solid #dfc888;color:#4e4020;font:12px/1.5 system-ui;'
        banner.textContent = '正在读取网页净化说明…'
        host.appendChild(banner)
        uiLayers.push(banner)
        fetchTracked(`${apiRoot}/api/reader/web-sanitize?book_id=${encodeURIComponent(bookId)}`)
            .then(r => apiFetch(r))
            .then(d => {
                if (d && d.ok) {
                    banner.textContent = `网页净化：${d.explanation}`
                    banner.dataset.removedTotal = String(d.removed_total || 0)
                    banner.dataset.extraction = String(d.extraction || '')
                } else {
                    banner.textContent = '网页净化说明不可用'
                }
            })
            .catch(() => { banner.textContent = '网页净化说明读取失败' })
    }

    // ── Audiobook pairing dialog + embedded narration consumer info (EPUB) ──
    let pairPanel = null
    let pairAudio = null
    let pairDraftId = ''
    let pairApi = null
    const pairBar = document.createElement('div')
    pairBar.style.cssText = 'position:absolute;left:12px;bottom:64px;z-index:20;'

    if (fmt === 'epub') {
        host.appendChild(pairBar)
        uiLayers.push(pairBar)
        makeButton(pairBar, { 'data-pair-open': '1' }, '有声书配对', () => openPairPanel())

        const openPairPanel = async () => {
            if (!pairPanel) {
                pairPanel = document.createElement('div')
                pairPanel.setAttribute('data-pair-panel', '1')
                pairPanel.style.cssText = 'position:absolute;top:46px;right:8px;width:430px;max-height:calc(100% - 56px);overflow:auto;z-index:75;background:#fbf9f2;border:1px solid #cfc7b4;border-radius:10px;padding:12px;box-shadow:0 10px 28px rgba(0,0,0,.2);font:12px/1.5 system-ui;color:#1f3833;display:none;'
                host.appendChild(pairPanel)
                uiLayers.push(pairPanel)
            }
            pairPanel.style.display = 'block'
            pairPanel.innerHTML = ''
            pairAudio = null
            const h = document.createElement('div')
            h.style.cssText = 'display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;'
            const ht = document.createElement('b')
            ht.textContent = '有声书配对（外置 MP3/M4A/M4B）'
            h.appendChild(ht)
            makeButton(h, { 'data-pair-close': '1' }, '关闭', () => {
                stopAudio()
                if (pairDraftId) void fetch(`${apiRoot}/api/reader/audiobook/cancel-draft`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ book_id: bookId, draft_id: pairDraftId }) })
                pairDraftId = ''
                pairPanel.style.display = 'none'
            })
            pairPanel.appendChild(h)

            const curBox = document.createElement('div')
            curBox.setAttribute('data-pair-current', '1')
            curBox.style.cssText = 'padding:6px;border:1px solid #ded8c8;border-radius:6px;background:#fff;margin-bottom:8px;'
            pairPanel.appendChild(curBox)

            const ta = document.createElement('textarea')
            ta.setAttribute('data-pair-paths', '1')
            ta.placeholder = '每行一个本地音轨路径（.mp3 / .m4a / .m4b）'
            ta.rows = 3
            ta.style.cssText = 'width:100%;box-sizing:border-box;font:12px monospace;padding:5px;margin-bottom:4px;'
            pairPanel.appendChild(ta)

            const fileIn = document.createElement('input')
            fileIn.type = 'file'
            fileIn.multiple = true
            fileIn.accept = '.mp3,.m4a,.m4b'
            fileIn.setAttribute('data-pair-file', '1')
            fileIn.style.cssText = 'display:block;margin:4px 0;font-size:12px;'
            fileIn.addEventListener('change', async () => {
                const files = Array.from(fileIn.files || [])
                for (const f of files) {
                    const ticket = await (await fetch(`${apiRoot}/api/library/uploads/begin`, {
                        method: 'POST', headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ name: f.name, kind: 'audio', size: f.size }),
                    })).json()
                    const tk = typeof ticket === 'string' ? JSON.parse(ticket) : ticket
                    if (!tk.ok) continue
                    const upR = await fetch(`${apiRoot}/api/library/uploads/${encodeURIComponent(tk.handle)}`, {
                        method: 'POST', headers: { 'Content-Type': 'application/octet-stream' }, body: f,
                    })
                    if (!upR.ok) continue
                    const imp = await (await fetch(`${apiRoot}/api/reader/audio/import-upload`, {
                        method: 'POST', headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ handle: tk.handle }),
                    })).json()
                    const ij = typeof imp === 'string' ? JSON.parse(imp) : imp
                    if (ij.ok && ij.path) {
                        ta.value = ta.value.trim() ? ta.value.trim() + '\n' + ij.path : ij.path
                    }
                }
            })
            pairPanel.appendChild(fileIn)

            const rowSel = document.createElement('div')
            rowSel.style.cssText = 'display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:6px 0;'
            const bookSel = document.createElement('select')
            bookSel.setAttribute('data-pair-anchor-book', '1')
            const audioSel = document.createElement('select')
            audioSel.setAttribute('data-pair-anchor-audio', '1')
            rowSel.appendChild(bookSel)
            rowSel.appendChild(audioSel)
            pairPanel.appendChild(rowSel)

            const btnRow = document.createElement('div')
            btnRow.style.cssText = 'display:flex;flex-wrap:wrap;margin:4px 0;'
            pairPanel.appendChild(btnRow)

            const probeList = document.createElement('div')
            probeList.setAttribute('data-pair-probe-list', '1')
            probeList.style.cssText = 'font-size:12px;color:#4a5a53;margin:4px 0;'
            pairPanel.appendChild(probeList)

            const prevBox = document.createElement('div')
            prevBox.setAttribute('data-pair-preview', '1')
            prevBox.style.cssText = 'max-height:150px;overflow:auto;border:1px solid #e1dccd;border-radius:6px;padding:4px;margin-top:6px;display:none;'
            pairPanel.appendChild(prevBox)

            const playRow = document.createElement('div')
            playRow.style.cssText = 'margin-top:6px;display:none;'
            playRow.setAttribute('data-pair-play-row', '1')
            const trackSel = document.createElement('select')
            trackSel.setAttribute('data-pair-preview-track', '1')
            const aud = document.createElement('audio')
            aud.controls = true
            aud.preload = 'metadata'
            aud.setAttribute('data-pair-audio', '1')
            aud.style.cssText = 'width:100%;margin-top:4px;'
            trackSel.addEventListener('change', () => {
                if (!pairDraftId) return
                aud.src = `${apiOrigin}/api/reader/audio/preview?book_id=${encodeURIComponent(bookId)}&draft_id=${encodeURIComponent(pairDraftId)}&track_index=${encodeURIComponent(trackSel.value)}`
            })
            playRow.appendChild(trackSel)
            playRow.appendChild(aud)
            pairPanel.appendChild(playRow)
            pairAudio = aud

            const status = document.createElement('div')
            status.setAttribute('data-pair-status', '1')
            status.style.cssText = 'margin-top:6px;font-weight:600;color:#13685D;'
            pairPanel.appendChild(status)

            const getPaths = () => ta.value.split('\n').map(s => s.trim()).filter(Boolean)
            const postJson = async (path, body) => {
                const r = await fetch(apiRoot + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
                return apiFetch(r)
            }

            const renderCurrent = d => {
                curBox.innerHTML = ''
                if (!d || !d.found) {
                    curBox.textContent = '尚未保存音轨配对。'
                    if (d && d.narration && Array.isArray(d.narration.segments) && d.narration.segments.length) {
                        curBox.textContent += ` 检测到内嵌旁白片段 ${d.narration.segments.length} 段。`
                    }
                    return
                }
                curBox.setAttribute('data-revision', String(d.revision || 0))
                const maps = Array.isArray(d.mappings) ? d.mappings : []
                const tracks = Array.isArray(d.tracks) ? d.tracks : []
                curBox.setAttribute('data-mapping-count', String(maps.length))
                curBox.textContent = `已保存映射 ${maps.length} 条（revision ${d.revision}），音轨 ${tracks.length} 个。`
                tracks.forEach(tr => {
                    const div = document.createElement('div')
                    div.setAttribute('data-pair-track-status', tr.track_index)
                    if (tr.missing) {
                        div.setAttribute('data-pair-missing', tr.track_index)
                        div.style.color = '#a33b2a'
                        div.textContent = `${tr.name}：音轨缺失或摘要不符（${tr.error || 'missing'}），正文仍可阅读`
                    } else {
                        div.style.color = '#13685D'
                        div.textContent = `${tr.name}：可用 · ${tr.duration_ms} ms`
                    }
                    curBox.appendChild(div)
                    if (!tr.missing) {
                        makeButton(curBox, { 'data-pair-track-bm': tr.track_index, title: '记录音轨位置锚点' }, '记音轨锚 · ' + tr.name, async () => {
                            const now = Math.floor(Date.now() / 1000)
                            const loc = {
                                schema: 'reader-locator', version: 1, kind: 'audio_point', book_id: bookId, source_hash: sourceHash,
                                resource: { spine_index: 1, href: 'audio' },
                                engine: { name: 'foliate-js', revision: '3d794195' },
                                range: { start: { cfi: '' } }, quote: '', context: { before: '', after: '' },
                                occurrence: { scope: 'resource', index: 1 }, created_at: now,
                                track_sha256: tr.track_sha256, start_ms: 0,
                            }
                            const rr = await fetch(apiRoot + '/api/library/annotations-v2', {
                                method: 'POST', headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ book_id: bookId, op: 'create', annotation_id: '', kind: 'bookmark', chapter_number: 1, para_idx: -1, occurrence: 1, comment: '音轨位置书签', tags_json: '[]', quote: '', locator_json: JSON.stringify(loc) }),
                            })
                            const jd = await apiFetch(rr)
                            status.textContent = jd && jd.ok === true ? `已保存音轨位置书签（${tr.name}）` : `音轨书签保存失败：${(jd && jd.message) || ''}`
                            return jd
                        })
                    }
                })
                maps.slice(0, 12).forEach(m => {
                    const line = document.createElement('div')
                    line.setAttribute('data-pair-current-map', m.book_chapter)
                    line.dataset.trackIndex = String(m.track_index)
                    line.dataset.startMs = String(m.start_ms)
                    line.dataset.endMs = String(m.end_ms)
                    line.textContent = `书章 ${m.book_chapter} ↔ 音轨 #${m.track_index} [${m.start_ms}–${m.end_ms} ms]`
                    curBox.appendChild(line)
                })
            }

            const refreshCurrent = async () => {
                const r = await fetch(`${apiRoot}/api/reader/audiobook?book_id=${encodeURIComponent(bookId)}`)
                const d = await apiFetch(r)
                renderCurrent(d)
                return d
            }
            await refreshCurrent()

            const tocR = await fetch(`${apiRoot}/api/library/books/${encodeURIComponent(bookId)}/toc`)
            const tocData = await apiFetch(tocR)
            bookSel.innerHTML = ''
            for (const item of Array.isArray(tocData) ? tocData : []) {
                const o = document.createElement('option')
                o.value = String(item.number)
                o.textContent = `书章 ${item.number} · ${item.title}`
                bookSel.appendChild(o)
            }
            if (tocData && tocData.length >= 2) bookSel.value = '2'

            makeButton(btnRow, { 'data-pair-probe': '1' }, '探测音轨', async () => {
                const paths = getPaths()
                const r = await postJson('/api/reader/audiobook/probe-paths', { paths_json: JSON.stringify(paths) })
                probeList.innerHTML = ''
                audioSel.innerHTML = ''
                trackSel.innerHTML = ''
                let flat = 0
                for (const item of (r.results || [])) {
                    const div = document.createElement('div')
                    if (!item.ok) {
                        div.textContent = `探测失败：${item.name} (${item.code})`
                        probeList.appendChild(div)
                        continue
                    }
                    const tr = item.track
                    div.textContent = `${tr.name} · ${tr.duration_ms} ms · ${tr.chapters.length} 音章`
                    probeList.appendChild(div)
                    tr.chapters.forEach(c => {
                        const o = document.createElement('option')
                        o.value = `${tr.track_index}:${c.index}`
                        o.textContent = `音轨${tr.track_index}·${c.title} [${c.start_ms}–${c.end_ms}ms]`
                        audioSel.appendChild(o)
                        flat++
                    })
                    const to = document.createElement('option')
                    to.value = String(tr.track_index)
                    to.textContent = `试听：${tr.name}`
                    trackSel.appendChild(to)
                }
                probeList.dataset.chapterOptions = String(flat)
                return flat
            })

            makeButton(btnRow, { 'data-pair-prepare': '1' }, '生成映射预览', async () => {
                const paths = getPaths()
                const sel = String(audioSel.value || '0:0').split(':')
                const body = {
                    book_id: bookId, tracks_json: JSON.stringify(paths),
                    anchor_chapter: Number(bookSel.value || 1),
                    anchor_track_index: Number(sel[0] || 0),
                    anchor_audio_chapter: Number(sel[1] || 0),
                }
                const d = await postJson('/api/reader/audiobook/prepare', body)
                if (!d.ok) {
                    status.textContent = `预览失败：${d.message || d.code}（旧映射未变）`
                    return d
                }
                pairDraftId = d.draft_id
                status.textContent = `草稿预览：已配 ${d.mapped_count} 条，旧映射未变，待确认`
                prevBox.style.display = 'block'
                prevBox.innerHTML = ''
                prevBox.dataset.mappedCount = String(d.mapped_count || 0)
                prevBox.dataset.unmappedBook = JSON.stringify(d.unmapped_book || [])
                prevBox.dataset.unmappedAudioCount = String((d.unmapped_audio || []).length)
                for (const m of d.mappings || []) {
                    const line = document.createElement('div')
                    line.setAttribute('data-pair-preview-map', m.book_chapter)
                    line.dataset.trackIndex = String(m.track_index)
                    line.dataset.startMs = String(m.start_ms)
                    line.dataset.endMs = String(m.end_ms)
                    line.textContent = `书章 ${m.book_chapter} ↔ 轨 ${m.track_index} 音章 ${m.audio_chapter_index} [${m.start_ms}–${m.end_ms} ms]`
                    prevBox.appendChild(line)
                }
                const ub = document.createElement('div')
                ub.setAttribute('data-pair-unmapped-book', '1')
                ub.textContent = `未配对书章：${JSON.stringify(d.unmapped_book || [])}；多余未配音章数：${(d.unmapped_audio || []).length}`
                prevBox.appendChild(ub)
                // Preview track selector
                trackSel.innerHTML = ''
                for (const tr of d.tracks || []) {
                    const to = document.createElement('option')
                    to.value = String(tr.track_index)
                    to.textContent = `试听：${tr.name}`
                    trackSel.appendChild(to)
                }
                playRow.style.display = 'block'
                aud.src = `${apiOrigin}/api/reader/audio/preview?book_id=${encodeURIComponent(bookId)}&draft_id=${encodeURIComponent(pairDraftId)}&track_index=0`
                return d
            })

            makeButton(btnRow, { 'data-pair-confirm': '1' }, '确认配对', async () => {
                if (!pairDraftId) { status.textContent = '无草稿可确认'; return { ok: false } }
                const r = await postJson('/api/reader/audiobook/confirm', { book_id: bookId, draft_id: pairDraftId })
                pairDraftId = ''
                playRow.style.display = 'none'
                if (pairAudio) { pairAudio.pause(); pairAudio.removeAttribute('src') }
                await refreshCurrent()
                status.textContent = r && r.ok !== false ? '配对已保存并生效' : '配对确认失败（旧映射保留）'
                return r
            })

            makeButton(btnRow, { 'data-pair-cancel': '1' }, '取消（保留原映射）', async () => {
                stopAudio()
                if (pairDraftId) await postJson('/api/reader/audiobook/cancel-draft', { book_id: bookId, draft_id: pairDraftId })
                pairDraftId = ''
                prevBox.style.display = 'none'
                playRow.style.display = 'none'
                await refreshCurrent()
                status.textContent = '已取消预览，原映射保持不变'
                return { ok: true }
            })

            makeButton(btnRow, { 'data-pair-unpair-chapter': '1' }, '解除本章', async () => {
                const ch = Number(bookSel.value || 1)
                const r = await postJson('/api/reader/audiobook/unpair', { book_id: bookId, book_chapter: ch })
                await refreshCurrent()
                status.textContent = `已解除第 ${ch} 章映射（用户原件未动）`
                return r
            })

            makeButton(btnRow, { 'data-pair-unpair-all': '1' }, '解除全部配对', async () => {
                const r = await postJson('/api/reader/audiobook/unpair', { book_id: bookId, book_chapter: -1 })
                await refreshCurrent()
                status.textContent = '已解除全部映射（用户原件未动）'
                return r
            })
            return true
        }

        const stopAudio = () => {
            if (pairAudio) {
                try { pairAudio.pause() } catch (e) { }
                try { pairAudio.removeAttribute('src'); pairAudio.load() } catch (e) { }
            }
        }

        pairApi = {
            open: openPairPanel,
            close: () => { stopAudio(); if (pairPanel) pairPanel.style.display = 'none' },
            getState: () => ({
                panelOpen: !!(pairPanel && pairPanel.style.display !== 'none'),
                draftId: pairDraftId,
                status: pairPanel ? pairPanel.querySelector('[data-pair-status]')?.textContent || '' : '',
                currentText: pairPanel ? pairPanel.querySelector('[data-pair-current]')?.textContent || '' : '',
                audioPaused: pairAudio ? pairAudio.paused : true,
            }),
        }
        window.__reader.pairing = pairApi
    }

    const cleanup = () => {
        if (disposables.disposed) return
        disposables.disposed = true
        for (const fn of cleanups.splice(0)) {
            try { fn() } catch (e) { }
        }
        try {
            if (pairAudio) { pairAudio.pause(); pairAudio.removeAttribute('src'); pairAudio.load() }
        } catch (e) { }
        if (pairDraftId) {
            fetch(`${apiRoot}/api/reader/audiobook/cancel-draft`, {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ book_id: bookId, draft_id: pairDraftId }), keepalive: true,
            }).catch(() => {})
            pairDraftId = ''
        }
        for (const el of uiLayers) { try { el.remove() } catch (e) { } }
        try { book.destroy?.() } catch (e) { }
    }
    window.__reader.formatCleanup016 = cleanup
    return { cleanup }
}
