// engine-adapter.js — READER-007 产品引擎 adapter（T-03 固化，消费 /api/reader/*）。
// 挂载点：正式 reading_page 的 doc-surface 引擎表面（VM 原生 WebView2 / vue 轨
// 宿主容器）。引擎：foliate-js fork@3d794195（应用自有受管资产同源装载）。
// 回传：选区 → 真实 DOM range → view.getCFI → 产品消息 v1 → 页面 fetch 通道
// → .at 消费 handler（身份由消费端对受管原文核验，不信任引擎自述）。
// 与 029 探针 adapter 同构；所有服务 URL 经 opts 注入（asset/document/locator
// 均走正式 /api/reader/*），无硬编码 probe 路径。

import { makeBook } from './foliate-view.js'
import { Overlayer } from './foliate-overlayer.js'
import { createDisplayTransform } from './reader-transform.js'
import { setupRichContent } from './reader-rich.js'
import { setupFocusModes } from './reader-focus.js'
import { openFormatBook, hardenSectionSanitizer, installFormat016Features, isComicFormat } from './format-adapter-016.js'
import { installEpubAssist017, setupFootnoteAssist017 } from './assist-engine-017.js'

const ENGINE_REVISION = 'foliate-js@3d794195'

// ── T-06 canonical 文本面（与服务器 xhtml_to_lines 块行模型对齐）──
// 服务器章缓存正文 = 块级开标签（p/h1..h6/li/div/br/tr 前缀语义）边界处
// flush 的逐块 trim 文本，行间 "\n"（跨段 quote 拼接契约，T-05 冻结）。
// 选区 quote 与 occurrence 计数都必须在该 canonical 形态上成立——
// 录入环以服务器章缓存逐字核对，DOM 原始 textContent 形态不一致即诚实拒绝。
const BLOCK_NAMES = new Set([
    'P', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6',
    'LI', 'DIV', 'BR', 'TR', 'PRE', 'BLOCKQUOTE',
])

// foliate createDocument 返回 XML 文档——tagName 保持源大小写（XHTML 小写）；
// 块判定一律大写归一（HTML 解析路径 tagName 本就大写）。
function blockTag(el) {
    return el && el.tagName ? String(el.tagName).toUpperCase() : ''
}

function nearestBlock(node) {
    let el = node && node.nodeType === 3 ? node.parentElement : node
    while (el && el.ownerDocument) {
        if (BLOCK_NAMES.has(blockTag(el))) return el
        el = el.parentElement
    }
    return null
}

function isBlockLeaf(el) {
    // 与转换器行模型等价的「行单元」：块元素且无块后代（div>p 取 p 行）
    if (!BLOCK_NAMES.has(blockTag(el))) return false
    for (const d of el.querySelectorAll('*')) {
        if (BLOCK_NAMES.has(blockTag(d))) return false
    }
    return true
}

function canonicalTextOfDoc(doc) {
    // 章缓存正文同构（文档顺序、逐块 trim、"\n" 连接）；img 不产行
    //（服务器侧 img: 行仅为媒体 URI 面——quote/occurrence 语义为文本）
    const parts = []
    const walk = (el) => {
        for (const child of el.children) {
            if (isBlockLeaf(child)) {
                const t = (child.textContent || '').trim()
                if (t) parts.push(t)
            } else {
                walk(child)
            }
        }
    }
    if (doc.body) walk(doc.body)
    return parts.join('\n')
}

function canonicalQuoteOfRange(doc, range) {
    // 选区 quote：按选区跨越的块行单元取被选文本，逐块 trim 后 "\n" 连接。
    // 块内片段是章缓存该行的子串——拼接后必为正文逐字子串（录入环核对通过）。
    const root = range.commonAncestorContainer
    const rootEl = root.nodeType === 3 ? root.parentElement : (root || doc.body)
    const byBlock = new Map()
    const fallback = []
    const walker = doc.createTreeWalker(rootEl && rootEl.ownerDocument ? rootEl : doc.body, NodeFilter.SHOW_TEXT)
    let n
    while ((n = walker.nextNode())) {
        if (!range.intersectsNode(n)) continue
        const start = n === range.startContainer ? range.startOffset : 0
        const end = n === range.endContainer ? range.endOffset : n.data.length
        const piece = n.data.slice(start, end)
        if (!piece) continue
        const blk = nearestBlock(n) || rootEl || doc.body
        if (BLOCK_NAMES.has(blockTag(blk))) {
            byBlock.set(blk, (byBlock.get(blk) || '') + piece)
        } else {
            fallback.push(piece)
        }
    }
    if (byBlock.size === 0 && fallback.length === 0) return ''
    let quote
    if (byBlock.size > 0) {
        quote = Array.from(byBlock.values()).map(t => t.trim()).filter(t => t).join('\n')
    } else {
        quote = fallback.join('').trim()
    }
    return quote
}

function countNonOverlapping(text, needle) {
    if (!needle) return 0
    let count = 0
    let pos = 0
    while (true) {
        const at = text.indexOf(needle, pos)
        if (at < 0) break
        count++
        pos = at + needle.length
    }
    return count
}

const sectionTextCache = new WeakMap()
function sectionCacheFor(book) {
    let m = sectionTextCache.get(book)
    if (!m) { m = new Map(); sectionTextCache.set(book, m) }
    return m
}

async function canonicalSectionText(book, index) {
    const cache = sectionCacheFor(book)
    if (cache.has(index)) return cache.get(index)
    const s = book.sections[index]
    let text = ''
    try {
        const doc = await s.createDocument()
        text = canonicalTextOfDoc(doc)
    } catch (e) { text = '' }
    cache.set(index, text)
    return text
}

// 选区在章内的非重叠位次：quote 首字符在章 canonical 文本中的位置——
// 起始块之前的文本不含完整 quote（occurrence 计数 = 前缀计数 + 1）。
function occurrenceWithinSection(sectionText, blockTexts, startBlockIdx, quote) {
    let prefix = ''
    for (let i = 0; i < startBlockIdx; i++) prefix += blockTexts[i] + '\n'
    return countNonOverlapping(prefix, quote) + 1
}

export async function mountProbe(opts) {
    const {
        host,
        documentUrl,
        locatorUrl,
        commandUrl,
        sessionId,
        bookId,
        sourceHash,
        onStatus,
    } = opts
    const say = m => { try { onStatus(m) } catch (e) { /* noop */ } }

    const apiRoot = new URL(locatorUrl, location.href).pathname.replace(/\/api\/reader\/locator$/, '')
    const apiOrigin = new URL(locatorUrl, location.href).origin
    const reqStats = { inflight: 0, pageInflight: 0, pagePeak: 0, controllers: new Set() }
    const fetchTracked = (url, fopts = {}) => {
        const ctl = new AbortController()
        reqStats.controllers.add(ctl)
        reqStats.inflight++
        return fetch(url, { ...(fopts || {}), signal: ctl.signal }).finally(() => {
            reqStats.controllers.delete(ctl)
            reqStats.inflight = Math.max(0, reqStats.inflight - 1)
        })
    }
    say('reading book format…')
    let bookRec = null
    try {
        const br = await fetch(`${apiRoot}/api/library/books/${encodeURIComponent(bookId)}`)
        let bv = await br.json()
        for (let i = 0; i < 2 && typeof bv === 'string'; i++) bv = JSON.parse(bv)
        bookRec = bv
    } catch (e) { bookRec = null }
    const fmt016 = String((bookRec && bookRec.format) || new URLSearchParams(location.search).get('fmt') || 'epub')
    const isComic016 = isComicFormat(fmt016)
    const textSelectionEnabled016 = !isComic016

    say('fetching document bytes…')
    const resp = await fetch(documentUrl)
    if (!resp.ok) throw new Error('document fetch failed: ' + resp.status)
    const blob = await resp.blob()
    const file = new File([blob], 'product.' + fmt016, { type: fmt016 === 'epub' ? 'application/epub+zip' : 'application/octet-stream' })

    say('makeBook (foliate-js)…')
    let book = null
    if (['cbz', 'cbr', 'fbz', 'mobi', 'azw', 'azw3', 'fb2', 'html', 'htm', 'mhtml', 'mht'].includes(fmt016)) {
        const opened016 = await openFormatBook({ fmt: fmt016, blob, bookId, apiRoot, apiOrigin, bookRec: bookRec || {}, fetchTracked, reqStats })
        if (opened016 && opened016.book) book = opened016.book
    }
    if (!book) book = await makeBook(file)
    hardenSectionSanitizer(book, fmt016, apiOrigin)
    // ── T-08 受管渲染边界（设计 02 §2：书内活动脚本拒绝）──
    // 包装各 section 的 createDocument：脚本元素与 on* 内联处理器在文档
    // 进入渲染 DOM 前剥除（受管 adapter 是唯一转换接缝——不可信出版物
    // 内容与可信引擎脚本隔离）。剥除后 createDocument 的文本行/CFI 语义
    // 不变（script 不产文本行）。
    if (book && Array.isArray(book.sections)) {
        for (const sec of book.sections) {
            if (!sec || !sec.createDocument) continue
            const origCreate = sec.createDocument.bind(sec)
            sec.createDocument = async (...args) => {
                const d = await origCreate(...args)
                try {
                    // 离屏路径（TOC/搜索文本抽取）的脚本剥除
                    d.querySelectorAll('script').forEach(x => x.remove())
                    d.querySelectorAll('link[href]').forEach(l => {
                        const h = l.getAttribute('href') || ''
                        if (/^(https?:)?\/\//i.test(h)) l.remove()
                    })
                    d.querySelectorAll('style').forEach(st => { st.textContent = (st.textContent || '').replace(/@import\s+[^;]+;?/gi, '') })
                    d.querySelectorAll('*').forEach(el => {
                        for (const at of [...el.attributes]) {
                            if (/^on/i.test(at.name)) el.removeAttribute(at.name)
                        }
                    })
                } catch (e) { /* 剥除失败不阻断渲染 */ }
                return d
            }
        }
    }
    // ── 渲染路径脚本拒绝（loader 的官方消费钩子）──
    // foliate loader 在 loadItem 时 dispatch load 事件（detail={isScript,
    // allow:true}）并 await detail.allow——消费方同步置 false 即拒绝该资源
    // 落盘/加载（书内活动脚本不进渲染管线，设计 02 §2）。transformTarget
    // 为 foliate-epub 显式暴露的拦截点。
    if (book && book.transformTarget) {
        book.transformTarget.addEventListener('load', e => {
            if (e.detail && e.detail.isScript) e.detail.allow = false
        })
    }
    // ── 渲染路径内联脚本剥除 ──
    // 分页器经 section.load() 的 URL 把整篇 XHTML 写入 iframe（srcdoc 形态
    // ——内联 <script>/on* 属于文档本体，非独立 .js 资源，loader 的
    // isScript 面覆盖不到）。包装 load()：取回渲染 HTML 后剥内联脚本与
    // on* 处理器再交渲染（受管 adapter 唯一转换接缝）。
    if (book && Array.isArray(book.sections)) {
        for (const sec of book.sections) {
            // 渲染数据面：分页器 srcdoc = section.loadContent() 的 XHTML
            // 数据串（内联 <script>/on* 属于文档本体——loader 的 isScript
            // 面只覆盖独立 .js 资源）。包装 loadContent 剥脚本后再交渲染。
            if (sec && sec.loadContent) {
                const origContent = sec.loadContent.bind(sec)
                sec.loadContent = async (...args) => {
                    const data = await origContent(...args)
                    if (typeof data !== 'string') return data
                    const clean = data
                        .replace(/<script[\s\S]*?<\/script>/gi, '')
                        .replace(/<link\b[^>]*href=["']?(?:https?:)?\/\/[^>]*>/gi, '')
                        .replace(/@import\s+[^;]+;?/gi, '')
                        .replace(/ on\w+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, '')
                    return clean
                }
            }
            // URL 面对冲：部分路径经 src = load() 的 blob URL 装载
            if (sec && sec.load) {
                const origLoad = sec.load.bind(sec)
                sec.load = async (...args) => {
                    const url = await origLoad(...args)
                    try {
                        const blob = await fetch(url).then(r => r.blob())
                        const html = await blob.text()
                        const clean = html
                            .replace(/<script[\s\S]*?<\/script>/gi, '')
                            .replace(/ on\w+\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)/gi, '')
                        if (clean !== html) {
                            return URL.createObjectURL(new Blob([clean],
                                { type: blob.type || 'application/xhtml+xml' }))
                        }
                    } catch (e) { /* 剥除失败不阻断渲染 */ }
                    return url
                }
            }
        }
    }

    say('mounting foliate-view into engine surface…')
    const view = document.createElement('foliate-view')
    view.style.width = '100%'
    view.style.height = '100%'
    host.appendChild(view)

    const t0 = performance.now()
    await view.open(book)
    await view.init({ showTextStart: false })
    const loadMs = Math.round(performance.now() - t0)

    // READER-013 T-07：共享笔记持久高亮面。foliate-view addAnnotation 的
    // 绘制经 draw-annotation 事件交宿主（官方 reader.js 同式）——adapter
    // 以 Overlayer.highlight 落墨（note_id 作稳定标识，由宿主 annotate/
    // unannotate 命令驱动；fpHighlights 注册表在 load 重放时重绘——重排/
    // 重开不丢、addAnnotation 内置 remove-first 不重影）。
    const fpHighlights = new Map()
    view.addEventListener('draw-annotation', ({ detail }) => {
        try {
            // READER-011 T-02：三式落墨（highlight|underline|squiggly）按
            // annotation.style 分派；缺省/未知回 highlight（013 共享笔记面不变）。
            const sk = String((detail.annotation && detail.annotation.style) || 'highlight')
            const drawer = Overlayer[sk] || Overlayer.highlight
            detail.draw(drawer, { color: (detail.annotation && detail.annotation.color) || '' })
        } catch (e) { say('draw-annotation error: ' + e) }
    })
    const redrawHighlights = async () => {
        for (const [nid, ent] of fpHighlights) {
            try { await view.addAnnotation({ value: ent.value, note_id: nid, color: ent.color || '', style: ent.style || '' }, false) } catch (e) { say('redraw ' + nid + ' error: ' + e) }
        }
    }

    // 引擎身份锚：引擎对象与 revisions 暴露给驱动/检查面。
    window.__reader = { view, book, engine: ENGINE_REVISION, sessionId, bookId, sourceHash, events: [], loadMs, fpHighlights, redrawHighlights, sectionIndex: 0 }
    // READER-015：显示层文字变体映射与复杂内容控制面。
    const displayTransform = createDisplayTransform({
        getContents: () => view.renderer.getContents(),
        onStatus: say,
    })
    window.__reader.displayTransform = displayTransform
    window.__reader.applyVariant = v => displayTransform.apply(v)
    window.__reader.variantReady = Promise.resolve({ ok: true, variant: 'none' })
    window.__reader.selectionError = null
    const rich = setupRichContent({
        host, view, book,
        getContents: () => view.renderer.getContents(),
        onStatus: say,
    })
    window.__reader.rich = rich
    const focus = setupFocusModes({
        host, view, book,
        getContents: () => view.renderer.getContents(),
        apiRoot, onStatus: say,
        onImmersiveChange: onFlag => { host.setAttribute('data-immersive-state', onFlag ? 'on' : 'off') },
    })
    window.__reader.focus = focus

    say('engine loaded in ' + loadMs + 'ms, spine=' + book.sections.length)

    // 键盘可达接缝（029 T-05 继承）：foliate-js 无键处理（翻页是宿主
    // 应用职责）——adapter 接 ArrowLeft/Right、PageUp/Down → 翻页；host 页
    // 与章节 iframe 两级都挂（系统焦点落在哪一级都能翻页）。
    // READER-010 T-04 输入焦点守卫：目标为输入控件/contenteditable 或
    // IME 组合中（isComposing）不触发阅读导航——不抢输入框/IME。
    const keyTargetIsInput = e => {
        const t = e.target
        if (!t) return false
        const tag = String(t.tagName || '').toLowerCase()
        if (tag === 'input' || tag === 'textarea' || tag === 'select') return true
        if (t.isContentEditable) return true
        return false
    }
    const onKey = e => {
        if (keyTargetIsInput(e)) return
        if (focus.handleKey(e)) say('action key handled: ' + e.key)
    }
    window.addEventListener('keydown', onKey)

    // READER-011 T-02：选区浮条（Readest HighlightOptions 同构子集）——选区回传
    // 成功后浮现于选区上方：复制 / 高亮底色·下划线·波浪线 / 五预设色。点样式即
    // 以当前提案（canonical locator）创建库内标注并立即落墨；创建经正式写端点，
    // 服务端照常恢复环核验。位置按 section iframe 与宿主矩形换算（绝对定位于宿主）。
    const PRESET_HEX = { red: '#f87171', yellow: '#facc15', green: '#4ade80', blue: '#60a5fa', violet: '#a78bfa' }
    const selbar = { el: null, cur: null, color: 'yellow', busy: false, dismissed: '' }
    const unwrap = async (r) => {
        let v = await r.json()
        for (let i = 0; i < 3 && typeof v === 'string'; i++) { try { v = JSON.parse(v) } catch (e) { break } }
        return v
    }
    // PLAN-087：选区快查（只读实时 DOM 选区 → Reader 后端 ql-broker open → 系统级共享面板）。
    // 快捷键/菜单均只传正文到 Reader 后端，凭据与调用方 principal 由后端/broker 固定；
    // 外层空白选区直接拒绝且零网络请求。单字选区不进 canonical locator（q.length<2 skip），
    // 由独立小气泡与 Ctrl+Shift+L 覆盖。
    const lookupState = { lastResult: null, inflight: 0, seq: 0 }
    window.__readerLookup = lookupState
    let lastSelDoc = null
    let lastRawSel = ''
    const liveRawSelection = () => {
        try {
            if (lastSelDoc) {
                const s = lastSelDoc.getSelection()
                if (s && !s.isCollapsed) return String(s.toString() || '')
            }
        } catch (e) { /* ignore */ }
        return lastRawSel
    }
    const qlReqId = () => {
        try {
            if (window.crypto && typeof window.crypto.randomUUID === 'function') {
                return 'r' + window.crypto.randomUUID().replace(/-/g, '')
            }
        } catch (e) { /* fallback */ }
        lookupState.seq += 1
        return 'r' + Date.now().toString(36) + lookupState.seq.toString(36)
    }
    const openLookupText = async rawText => {
        const raw = String(rawText == null ? '' : rawText)
        if (raw.trim() === '') {
            lookupState.lastResult = { ok: false, err_code: 'empty_selection', skipped_network: true }
            say('lookup skipped empty_selection')
            return lookupState.lastResult
        }
        const reqId = qlReqId()
        const t0 = String(Date.now())
        lookupState.inflight++
        try {
            const res = await unwrap(await fetch(apiRoot + '/api/ql/open', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: raw, req_id: reqId, origin_hwnd: '', source: '', t0_ms: t0 }),
            }))
            lookupState.lastResult = (res && typeof res === 'object') ? res : { ok: false, err_code: 'bad_response' }
            lookupState.lastResult.req_id = lookupState.lastResult.req_id || reqId
            say('lookup open result ok=' + lookupState.lastResult.ok + ' err=' + (lookupState.lastResult.err_code || ''))
            return lookupState.lastResult
        } catch (e) {
            lookupState.lastResult = { ok: false, err_code: 'network_error' }
            say('lookup open error')
            return lookupState.lastResult
        } finally {
            lookupState.inflight = Math.max(0, lookupState.inflight - 1)
        }
    }
    const onLookupKey = e => {
        if (!e || !e.ctrlKey || !e.shiftKey || e.altKey || e.metaKey || e.repeat || e.isComposing) return
        if (e.key !== 'L' && e.key !== 'l') return
        if (keyTargetIsInput(e)) return
        e.preventDefault()
        if (e.stopImmediatePropagation) e.stopImmediatePropagation()
        openLookupText(liveRawSelection())
    }
    const qlBubble = { el: null, range: null }
    const hideLookupBubble = () => { if (qlBubble.el) qlBubble.el.style.display = 'none' }
    const qlBubbleEnsure = () => {
        if (qlBubble.el && qlBubble.el.isConnected) return qlBubble.el
        const b = document.createElement('div')
        b.setAttribute('data-ql-bubble', '1')
        b.style.cssText = 'position:absolute;z-index:71;display:none;padding:3px;border-radius:8px;'
            + 'background:rgba(28,30,38,.96);box-shadow:0 4px 16px rgba(0,0,0,.28);font:12px/1 system-ui,sans-serif;user-select:none;'
        b.innerHTML = '<button data-ql-act="lookup" title="快查" style="background:transparent;color:#e8eaf0;border:1px solid transparent;border-radius:6px;padding:5px 8px;cursor:pointer;">快查</button>'
        b.addEventListener('mousedown', e => e.preventDefault())
        document.addEventListener('mousedown', e => {
            if (qlBubble.el && qlBubble.el.style.display !== 'none' && !qlBubble.el.contains(e.target)) hideLookupBubble()
        }, true)
        b.addEventListener('click', e => {
            const btn = e.target.closest('button')
            if (!btn || btn.getAttribute('data-ql-act') !== 'lookup') return
            const doc = qlBubble.range ? qlBubble.range.startContainer.ownerDocument : lastSelDoc
            let raw = ''
            try { const s = doc && doc.getSelection(); if (s) raw = s.toString() || '' } catch (err) { raw = '' }
            if (!raw) raw = lastRawSel
            openLookupText(raw)
        })
        host.appendChild(b)
        qlBubble.el = b
        return b
    }
    const showLookupBubble = (range, rawText) => {
        try {
            const b = qlBubbleEnsure()
            qlBubble.range = range
            lastRawSel = String(rawText || '')
            const fr = range && range.getBoundingClientRect ? range.getBoundingClientRect() : null
            let frameRect = null
            try { frameRect = range.startContainer.ownerDocument.defaultView.frameElement.getBoundingClientRect() } catch (e) { frameRect = null }
            const hr = host.getBoundingClientRect()
            if (!fr || !frameRect) { hideLookupBubble(); return }
            b.style.display = 'block'
            const bw = b.offsetWidth, bh = b.offsetHeight
            let left = frameRect.left + fr.left - hr.left + host.scrollLeft
            let top = frameRect.top + fr.top - hr.top + host.scrollTop - bh - 6
            if (top < 0) top = frameRect.top + fr.bottom - hr.top + host.scrollTop + 6
            if (left + bw > host.clientWidth) left = Math.max(0, host.clientWidth - bw)
            if (left < 0) left = 0
            b.style.left = left + 'px'
            b.style.top = top + 'px'
        } catch (e) { hideLookupBubble() }
    }
    window.addEventListener('keydown', onLookupKey)
    const sbEnsure = () => {
        if (selbar.el && selbar.el.isConnected) return selbar.el
        const bar = document.createElement('div')
        bar.setAttribute('data-reader-selbar', '1')
        bar.style.cssText = 'position:absolute;z-index:70;display:none;gap:4px;align-items:center;'
            + 'padding:4px;border-radius:8px;background:rgba(28,30,38,.96);box-shadow:0 4px 16px rgba(0,0,0,.28);'
            + 'font:12px/1 system-ui,sans-serif;user-select:none;'
        bar.innerHTML = [
            '<button data-sb-act="copy" title="复制">复制</button>',
            '<button data-sb-act="assist_lookup" data-sb-assist="lookup" title="查词">查词</button>',
            '<button data-sb-act="assist_translate" data-sb-assist="translate" title="翻译">翻译</button>',
            '<button data-sb-act="assist_read" data-sb-assist="read" title="朗读">朗读</button>',
            '<button data-sb-act="lookup" title="快查">快查</button>',
            '<span data-sb-sep style="width:1px;height:16px;background:#454b58;"></span>',
            '<button data-sb-style="highlight" title="高亮底色">高亮底色</button>',
            '<button data-sb-style="underline" title="下划线">下划线</button>',
            '<button data-sb-style="squiggly" title="波浪线">波浪线</button>',
            '<span data-sb-sep style="width:1px;height:16px;background:#454b58;"></span>',
            '<button data-sb-color="red" style="background:#f87171 !important;" title="红"></button>',
            '<button data-sb-color="yellow" style="background:#facc15 !important;" title="黄"></button>',
            '<button data-sb-color="green" style="background:#4ade80 !important;" title="绿"></button>',
            '<button data-sb-color="blue" style="background:#60a5fa !important;" title="蓝"></button>',
            '<button data-sb-color="violet" style="background:#a78bfa !important;" title="紫"></button>',
            '<span data-sb-note style="color:#e8eaf0;padding:0 4px;max-width:180px;white-space:nowrap;overflow:hidden;"></span>',
            '<button data-sb-act="close" title="关闭">×</button>',
        ].join('')
        for (const b of bar.querySelectorAll('button')) {
            if (b.hasAttribute('data-sb-color')) {
                b.style.cssText += 'width:18px;height:18px;min-width:18px;padding:0;border-radius:50%;border:2px solid transparent;cursor:pointer;'
            } else {
                b.style.cssText += 'background:transparent;color:#e8eaf0;border:1px solid transparent;border-radius:6px;padding:5px 8px;cursor:pointer;'
            }
        }
        const markColor = () => {
            for (const b of bar.querySelectorAll('[data-sb-color]')) b.style.borderColor = (b.getAttribute('data-sb-color') === selbar.color) ? '#ffffff' : 'transparent'
        }
        markColor()
        bar.addEventListener('mousedown', e => e.preventDefault())
        // 点击浮条以外任意处即收起（避免与页面「批注所选」对话框的样式控件并存）。
        document.addEventListener('mousedown', e => {
            if (selbar.el && selbar.el.style.display !== 'none' && !selbar.el.contains(e.target)) {
                // 记住「用户已收起」：同一选区的重复回传（点击引发 selectionchange 防抖
                // 重触发）不再自动重现；换了选区才重新浮现。
                selbar.dismissed = selbar.cur ? (selbar.cur.cfi + '|' + selbar.cur.quote) : ''
                hideSelBar()
            }
        }, true)
        bar.addEventListener('click', async e => {
            const t = e.target.closest('button')
            if (!t) return
            const note = m => { const n = bar.querySelector('[data-sb-note]'); if (n) n.textContent = m }
            note('')
            if (t.hasAttribute('data-sb-color')) { selbar.color = t.getAttribute('data-sb-color'); markColor(); return }
            const act = t.getAttribute('data-sb-act')
            if (act === 'close') { hideSelBar(); return }
            if (act === 'lookup') { openLookupText(liveRawSelection()); return }
            if (act === 'copy') {
                const q = selbar.cur ? selbar.cur.quote : ''
                try {
                    if (navigator.clipboard && navigator.clipboard.writeText) await navigator.clipboard.writeText(q)
                    else {
                        const ta = document.createElement('textarea'); ta.value = q; document.body.appendChild(ta)
                        ta.select(); document.execCommand('copy'); ta.remove()
                    }
                    note('已复制')
                } catch (err) { note('复制失败') }
                say('selbar copy len=' + q.length)
                return
            }
            const sbAssist = t.getAttribute('data-sb-assist')
            if (sbAssist) {
                if (window.__assist017) window.__assist017.selectionAction(sbAssist, selbar.cur)
                else note('助读组件尚未就绪')
                return
            }
            const style = t.getAttribute('data-sb-style')
            if (style) await sbCreate(style)
        })
        host.appendChild(bar)
        selbar.el = bar
        return bar
    }
    const hideSelBar = () => { if (selbar.el) selbar.el.style.display = 'none' }
    const sbCreate = async (style) => {
        const cur = selbar.cur
        if (!cur || selbar.busy) return
        selbar.busy = true
        const bar = sbEnsure()
        const note = m => { const n = bar.querySelector('[data-sb-note]'); if (n) n.textContent = m }
        try {
            // 当前提案 = 刚回传的选区（canonical locator 由服务端装配）。
            let loc = await unwrap(await fetch(locatorUrl + '?session_id=' + sessionId))
            for (let i = 0; i < 2 && loc && typeof loc === 'object' && loc.locator && typeof loc.locator === 'string'; i++) {
                try { loc = JSON.parse(loc.locator) } catch (e) { break }
            }
            const inner = (loc && typeof loc === 'object' && loc.locator) || null
            if (!inner) { note('选区提案不可用'); return }
            const lj = loc.locator_json || ''
            const spine = Number((inner.resource && inner.resource.spine_index) || 0)
            const occ = Number((inner.occurrence && inner.occurrence.index) || 1)
            const res = await unwrap(await fetch(apiRoot + '/api/library/annotations-styled', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ book_id: bookId, op: 'create', annotation_id: '', kind: 'highlight', chapter_number: spine,
                    para_idx: -1, occurrence: occ, comment: '', tags_json: '[]', quote: cur.quote, locator_json: lj, style: style, color: selbar.color }),
            }))
            if (!res || res.ok !== true) { note('保存失败：' + ((res && res.message) || '无响应')); say('selbar create rejected'); return }
            const hex = PRESET_HEX[selbar.color] || selbar.color
            const key = 'ann:' + (res.annotation_id || ('tmp-' + Date.now()))
            fpHighlights.set(key, { value: cur.cfi, color: hex, style: style })
            await view.addAnnotation({ value: cur.cfi, note_id: key, color: hex, style: style }, false)
            window.__reader.selbarCreated = (window.__reader.selbarCreated || 0) + 1
            say('selbar created ' + key + ' style=' + style)
            hideSelBar()
        } catch (e) {
            note('保存失败')
            say('selbar create error: ' + e)
        } finally {
            selbar.busy = false
        }
    }
    const showSelBar = (range, quote, cfi, extra = {}) => {
        try {
            const bar = sbEnsure()
            const fr = range && range.getBoundingClientRect ? range.getBoundingClientRect() : null
            let frameRect = null
            try { frameRect = range.startContainer.ownerDocument.defaultView.frameElement.getBoundingClientRect() } catch (e) { frameRect = null }
            const hr = host.getBoundingClientRect()
            if (!fr || !frameRect || fr.width + fr.height === 0) { hideSelBar(); return }
            const key = cfi + '|' + quote
            if (selbar.dismissed === key) return
            selbar.dismissed = ''
            selbar.cur = { quote: quote, cfi: cfi, ...(extra || {}) }
            const n = bar.querySelector('[data-sb-note]'); if (n) n.textContent = ''
            bar.style.display = 'flex'
            const bw = bar.offsetWidth, bh = bar.offsetHeight
            let left = frameRect.left + fr.left - hr.left + host.scrollLeft
            let top = frameRect.top + fr.top - hr.top + host.scrollTop - bh - 6
            if (top < 0) top = frameRect.top + fr.bottom - hr.top + host.scrollTop + 6
            if (left + bw > host.clientWidth) left = Math.max(0, host.clientWidth - bw)
            if (left < 0) left = 0
            bar.style.left = left + 'px'
            bar.style.top = top + 'px'
        } catch (e) {
            say('selbar show error: ' + e)
        }
    }
    // 检查面：浮条状态与手动显示入口（测试/诊断用）。
    window.__readerSelbar = { state: selbar, show: showSelBar, hide: hideSelBar }
    const assist017 = installEpubAssist017({
        host, view, book, bookId, sourceHash, sessionId, apiRoot, apiOrigin, locatorUrl,
        getSelbar: () => selbar, hideSelBar, canonicalSectionText,
    })
    const footnote017 = setupFootnoteAssist017({
        view, book, host, apiRoot, locatorUrl, sessionId, bookId, sourceHash,
        canonicalSectionText, domApi: assist017.domApi,
    })
    assist017.footnote = footnote017


    const onSectionMouseUp = async (index, doc) => {
        if (!textSelectionEnabled016) return
        lastSelDoc = doc
        const sel = doc.getSelection()
        if (!sel || sel.isCollapsed || sel.rangeCount === 0) { hideLookupBubble(); return }
        lastRawSel = String(sel.toString() || '')
        if (!lastRawSel.trim()) { hideLookupBubble(); return }
        const range = sel.getRangeAt(0)
        // 预取服务端同构 canonical 文本（缓存按 book 隔离）；withOriginalRange 内同步算引文与 CFI。
        const texts = []
        for (let i = 0; i <= index; i++) texts.push(await canonicalSectionText(book, i))
        const mapped = displayTransform.withOriginalRange(range, (origRange, d) => {
            let q = ''
            try { q = canonicalQuoteOfRange(d, origRange) } catch (e) {
                try { q = (origRange.toString() || '').trim() } catch (e2) { q = '' }
            }
            if (!q || q.length < 2) return { skip: true }
            let cf = ''
            try { cf = view.getCFI(index, origRange) } catch (e) { cf = '' }
            let occ = 1
            try {
                const sc = origRange.startContainer
                const scEl = sc.nodeType === 3 ? sc.parentElement : sc
                const startBlkEl = nearestBlock(origRange.startContainer) || scEl
                const walkIdx = (el, acc) => {
                    for (const child of el.children) {
                        if (isBlockLeaf(child)) { acc.push(child); continue }
                        walkIdx(child, acc)
                    }
                }
                const leafEls = []
                if (d.body) walkIdx(d.body, leafEls)
                const startBlk = leafEls.indexOf(startBlkEl)
                let before = 0
                for (let i = 0; i < index; i++) before += countNonOverlapping(texts[i] || '', q)
                const curText = texts[index] || ''
                if (startBlk >= 0 && curText) {
                    let prefix = ''
                    const leafTexts = curText.split('\n')
                    for (let i = 0; i < startBlk && i < leafTexts.length; i++) prefix += leafTexts[i] + '\n'
                    occ = before + countNonOverlapping(prefix, q) + 1
                } else {
                    occ = before + countNonOverlapping(curText, q)
                }
            } catch (e) { occ = 1 }
            return { quote: q, cfi: cf, occ }
        })
        if (!mapped.ok) {
            window.__reader.selectionError = mapped
            hideSelBar()
            showLookupBubble(range, lastRawSel)
            say(mapped.message || '选区映射失败，请重新选择')
            window.__reader.events.push({
                msg: { kind: 'locator_ambiguous', session_id: sessionId, book_id: bookId, reason: mapped.reason },
                resp: JSON.stringify(mapped),
            })
            return
        }
        window.__reader.selectionError = null
        if (mapped.skip) { showLookupBubble(range, lastRawSel); return }
        hideLookupBubble()
        const quote = mapped.quote, cfi = mapped.cfi, occ = mapped.occ
        const msg = {
            schema_version: 1,
            kind: 'locator_select',
            session_id: sessionId,
            book_id: bookId,
            source_hash: sourceHash,
            engine: ENGINE_REVISION,
            resource_href: (book.sections[index] && book.sections[index].id) || ('section-' + index),
            resource_index: index,
            cfi: cfi,
            range_cfi: '',
            text_quote: quote,
            occurrence: occ,
            context_before: '',
            context_after: '',
            // READER-011 T-02：/api/reader/locator 路由自 READER-010 起要求图片
            // 事件四参必填——文本选区取零值（此前缺参即 400，选区提案不落库）。
            img_index: 0, alt: '', natural_width: 0, natural_height: 0,
            seq: (window.__reader.seq = (window.__reader.seq || 0) + 1),
            ts: Math.floor(Date.now() / 1000),
        }
        say('posting locator seq=' + msg.seq + ' occ=' + occ)
        // POST 失败（超限体/网络）也必须进事件面——回传活性可观测（P-03）
        let body = ''
        try {
            const r = await fetch(locatorUrl, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(msg),
            })
            body = await r.text()
        } catch (e) {
            body = 'post error: ' + e
        }
        window.__reader.events.push({ msg, resp: body })
        say('locator result: ' + body)
        // READER-011 T-02：回传成功（提案即当前选区）后浮现选区浮条。录入环响应
        // 只含 locator 对象（locator_json 由查询接口给出）——按 ok:true 判定，
        // 兼容双层编码（\"ok\":true）与单层（"ok":true）两种文本形态。
        const bt = String(body || '')
        const posted = bt.indexOf('\\"ok\\":true') >= 0 || bt.indexOf('"ok":true') >= 0
        if (posted) {
            let lj = ''
            try {
                const pr0 = await unwrap(await fetch(locatorUrl + '?session_id=' + sessionId))
                if (pr0 && pr0.locator_json) lj = String(pr0.locator_json)
            } catch (e) { lj = '' }
            const curTextIdx = texts[index] || ''
            const qpos = curTextIdx.indexOf(quote)
            const cb = qpos >= 0 ? curTextIdx.slice(Math.max(0, qpos - 64), qpos) : ''
            const ca = qpos >= 0 ? curTextIdx.slice(qpos + quote.length, qpos + quote.length + 64) : ''
            const blkTag = range.startContainer && range.startContainer.parentElement ? String(range.startContainer.parentElement.tagName || 'p').toLowerCase() : 'p'
            showSelBar(range, quote, cfi, { index, locatorJson: lj, context_before: cb, context_after: ca, tag: blkTag })
        }
        else hideSelBar()
    }

    // 订阅去重：同一 section doc 只接一套 listener（load 重放/重排重建
    // 文档时重复接线会造成双 POST）。
    const subscribed = new WeakSet()

    const subscribeSection = (index, doc) => {
        if (!doc || subscribed.has(doc)) return
        subscribed.add(doc)
        // 键盘选择路径（Ctrl+A 真实输入时 selectionchange 触发回传）。
        doc.addEventListener('selectionchange', () => {
            if (!textSelectionEnabled016) return
            const s = doc.getSelection()
            if (!s || s.isCollapsed || s.rangeCount === 0) { hideSelBar(); return }
            clearTimeout(doc.__selT)
            doc.__selT = setTimeout(() => { onSectionMouseUp(index, doc) }, 400)
        })
        doc.addEventListener('mouseup', () => { onSectionMouseUp(index, doc) })
        doc.addEventListener('keydown', onKey)
        doc.addEventListener('keydown', onLookupKey)
        // READER-010 T-04：引擎面图片点击 → image_open 事件（章节内 img 序）。
        // 页面据 (resource_index, img_index) 映射本章受管图库打开查看浮层；
        // 映射失配由页面诚实提示（不假开）。
        doc.addEventListener('click', (ev) => {
            if (isComic016) return
            const el = ev.target
            if (!el || el.tagName !== 'IMG') return
            const imgs = Array.from(doc.querySelectorAll('img'))
            const imgIdx = imgs.indexOf(el)
            postImageOpen(index, imgIdx, el.getAttribute('alt') || '',
                el.naturalWidth || 0, el.naturalHeight || 0)
            try { viewerOpenAt(index, imgIdx) } catch (e) { say('viewer error: ' + e) }
        })
        // 输入可达性探针：真实指针按下经 fetch 回报（iframe 无 window.ipc，
        // 2026-11-02 实测 wry 仅主 frame 注入——HTTP 面让驱动可在消费日志验证）。
        doc.addEventListener('pointerdown', () => {
            fetch(locatorUrl, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    schema_version: 1, kind: 'input_probe', session_id: sessionId,
                    book_id: bookId, source_hash: sourceHash, engine: ENGINE_REVISION,
                    resource_href: 'ping', resource_index: index, cfi: '', range_cfi: '',
                    img_index: 0, alt: '', natural_width: 0, natural_height: 0,
                    text_quote: '', occurrence: 1, context_before: '', context_after: '',
                    seq: (window.__reader.ping = (window.__reader.ping || 0) + 1) + 100000,
                    ts: Math.floor(Date.now() / 1000),
                }),
            }).catch(() => {})
        })
         rich.attachSection(index, doc)
        displayTransform.refreshContents()
    }

    view.renderer.addEventListener('relocate', e => {
        const idx = Number(e && e.detail && e.detail.index)
        if (Number.isInteger(idx) && idx >= 0) window.__reader.sectionIndex = idx
    })
    view.addEventListener('load', ({ detail }) => {
        const { doc, index } = detail
        window.__reader.sectionIndex = index
        rich.setCurrentSection(index)
        say('section loaded index=' + index)
        // 重排/翻页重建 section 文档时 load 重放——订阅经 WeakSet 去重后
        // 对新旧 doc 都成立。
        subscribeSection(index, doc)
        // T-07：章节（重）装载后重绘注册高亮（重排/重开不丢——note_id 稳定
        // 标识 + addAnnotation remove-first 不重影）。
        redrawHighlights()
    })

    // 已装载章节直接挂（init 期间 load 事件早于本订阅——订阅时序缺口）。
    for (const c of view.renderer.getContents()) {
        subscribeSection(c.index, c.doc)
    }

    // 状态面：引擎表面宿主的状态文本（无则静默——正式页由 .at 承载状态）。
    const status = document.querySelector('[data-reader-status]')
    if (status) {
        new MutationObserver(() => {}).observe(host, { childList: true })
        window.__reader.say = say
        say('adapter ready — engine ' + ENGINE_REVISION + ' loadMs=' + loadMs)
    }

    // ── READER-010 T-04：image_open 事件回传（POST /api/reader/locator，
    // kind=image_open；服务器存会话最新图片事件，零注释/阅读态写入）──
    const postImageOpen = (sectionIndex, imgIndex, alt, nw, nh) => {
        const msg = {
            schema_version: 1,
            kind: 'image_open',
            session_id: sessionId,
            book_id: bookId,
            source_hash: sourceHash,
            engine: ENGINE_REVISION,
            resource_href: (book.sections[sectionIndex] && book.sections[sectionIndex].id) || ('section-' + sectionIndex),
            resource_index: sectionIndex,
            img_index: imgIndex,
            alt: alt || '',
            natural_width: nw || 0,
            natural_height: nh || 0,
            seq: (window.__reader.seq = (window.__reader.seq || 0) + 1),
            ts: Math.floor(Date.now() / 1000),
        }
        const fire = async () => {
            let body = ''
            try {
                const r = await fetch(locatorUrl, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(msg),
                })
                body = await r.text()
            } catch (e) {
                body = 'post error: ' + e
            }
            window.__reader.events.push({ msg, resp: body })
            say('image_open posted: section=' + sectionIndex + ' img=' + imgIndex)
        }
        fire()
    }
    window.__reader.postImageOpen = postImageOpen

    // ── READER-010 T-04：引擎面图片查看浮层（adapter 拥有的产品表面——
    // vm WebView2 与 vue 宿主容器同一实现，无跨文档轮询）。图库 = 当前章
    // 文档 img 序；保存经章缓存 images[] 映射 res（本书受管资源，不跨书
    // 不取任意路径）；损坏/越界/失配具名提示，原图只读（保存=复制）。
    const viewer = { open: false, imgs: [], pos: 0, pct: 0, el: null, invert: false, lastFocus: null }
    const vwEnsure = () => {
        if (viewer.el && viewer.el.isConnected) return viewer.el
        const ov = document.createElement('div')
        ov.setAttribute('data-reader-image-viewer', '1')
        ov.style.cssText = 'position:absolute;inset:0;z-index:60;display:none;'
            + 'background:rgba(15,17,22,.88);align-items:center;justify-content:center;flex-direction:column;'
            + 'font:13px/1.6 system-ui,sans-serif;color:#e8eaf0;user-select:none;'
        ov.innerHTML = [
            '<div data-vw-bar style="position:absolute;top:8px;left:0;right:0;display:flex;gap:8px;justify-content:center;align-items:center;">',
            '<button data-vw-prev style="min-width:44px;padding:6px 10px;">&lsaquo; 上一张</button>',
            '<span data-vw-count></span>',
            '<button data-vw-next style="min-width:44px;padding:6px 10px;">下一张 &rsaquo;</button>',
            '<button data-vw-close style="min-width:36px;padding:6px 10px;">×</button>',
            '</div>',
            '<div data-vw-stage style="flex:1;width:100%;display:flex;align-items:center;justify-content:center;overflow:auto;min-height:0;">',
            '<img data-vw-img style="max-width:96%;max-height:96%;" alt="">',
            '</div>',
            '<div data-vw-bar2 style="position:absolute;bottom:8px;left:0;right:0;display:flex;gap:8px;justify-content:center;align-items:center;flex-wrap:wrap;">',
            '<button data-vw-zin style="min-width:36px;padding:6px 10px;">＋</button>',
            '<span data-vw-pct></span>',
            '<button data-vw-zout style="min-width:36px;padding:6px 10px;">－</button>',
            '<button data-vw-fit style="min-width:44px;padding:6px 10px;">适屏</button>',
            '<button data-vw-actual style="min-width:60px;padding:6px 10px;">实际尺寸</button>',
            '<button data-vw-invert style="min-width:52px;padding:6px 10px;" aria-pressed="false">反色</button>',
            '<button data-vw-save style="min-width:60px;padding:6px 10px;">保存图片</button>',
            '</div>',
            '<div data-vw-note style="position:absolute;bottom:44px;left:0;right:0;text-align:center;font-size:12px;opacity:.85;"></div>',
        ].join('')
        for (const b of ov.querySelectorAll('button')) {
            b.style.cssText = 'background:#2a3140;color:#e8eaf0;border:1px solid #3a4150;border-radius:6px;cursor:pointer;'
        }
        host.appendChild(ov)
        viewer.el = ov
        const imgEl = () => ov.querySelector('[data-vw-img]')
        const note = t => { ov.querySelector('[data-vw-note]').textContent = t }
        const applyScale = () => {
            const im = imgEl()
            if (!im || !im.naturalWidth) return
            if (viewer.pct === 0) {
                im.style.width = ''
                im.style.maxWidth = '96%'
                im.style.maxHeight = '96%'
            } else {
                im.style.maxWidth = ''
                im.style.maxHeight = ''
                im.style.width = Math.round(im.naturalWidth * viewer.pct / 100) + 'px'
            }
            ov.querySelector('[data-vw-pct]').textContent = viewer.pct === 0 ? '适屏' : (viewer.pct + '%')
        }
        const show = () => {
            const im = imgEl()
            const src = viewer.imgs[viewer.pos]
            if (!src) { note('（本章无图片）'); return }
            im.src = src.currentSrc || src.src
            im.alt = src.getAttribute('alt') || ''
            ov.querySelector('[data-vw-count]').textContent =
                '图 ' + (viewer.pos + 1) + ' / ' + viewer.imgs.length +
                (im.alt ? ' · ' + im.alt : '')
            viewer.pct = 0
            im.onload = applyScale
            if (im.complete) applyScale()
            applyInvert()
        }
        const applyInvert = () => {
            const im = imgEl()
            if (!im) return
            im.style.filter = viewer.invert ? 'invert(1)' : ''
            const ib = ov.querySelector('[data-vw-invert]')
            if (ib) ib.setAttribute('aria-pressed', viewer.invert ? 'true' : 'false')
        }
        ov.querySelector('[data-vw-prev]').onclick = () => {
            if (viewer.imgs.length === 0) return
            viewer.pos = (viewer.pos - 1 + viewer.imgs.length) % viewer.imgs.length
            show()
        }
        ov.querySelector('[data-vw-next]').onclick = () => {
            if (viewer.imgs.length === 0) return
            viewer.pos = (viewer.pos + 1) % viewer.imgs.length
            show()
        }
        ov.querySelector('[data-vw-close]').onclick = () => {
            ov.style.display = 'none'
            viewer.open = false
            try { if (viewer.lastFocus) viewer.lastFocus.focus({ preventScroll: true }) } catch (e) { /* noop */ }
        }
        ov.querySelector('[data-vw-invert]').onclick = () => {
            viewer.invert = !viewer.invert
            applyInvert()
            note(viewer.invert ? '已开启图像反色' : '已关闭图像反色')
        }
        ov.querySelector('[data-vw-zin]').onclick = () => {
            viewer.pct = Math.min(400, (viewer.pct === 0 ? 100 : viewer.pct) + 25)
            applyScale()
        }
        ov.querySelector('[data-vw-zout]').onclick = () => {
            viewer.pct = Math.max(50, (viewer.pct === 0 ? 100 : viewer.pct) - 25)
            applyScale()
        }
        ov.querySelector('[data-vw-fit]').onclick = () => { viewer.pct = 0; applyScale() }
        ov.querySelector('[data-vw-actual]').onclick = () => { viewer.pct = 100; applyScale() }
        // 受控保存：章图库位次 → /api/library/chapter images[k] → images/save
        // （字节复制到 exports/images，原图不动）；失配/失败具名提示。
        ov.querySelector('[data-vw-save]').onclick = async () => {
            const src = viewer.imgs[viewer.pos]
            if (!src) return
            note('保存中…')
            try {
                const ch = viewer.pos < src.__sectionIndex ? null : null
                const cres = await fetch(apiRoot + '/api/library/chapter?book_id=' + encodeURIComponent(bookId)
                    + '&number=' + (src.__sectionIndex + 1))
                const cj = await cres.json()
                const doc = (typeof cj === 'string') ? JSON.parse(cj) : cj
                const imgsArr = (doc && doc.images) || []
                const entry = imgsArr[src.__imgIndex]
                if (!entry || !entry.uri) { note('保存失败：图片未能映射到本章受管资源'); return }
                const mark = '/res_'
                const at = String(entry.uri).indexOf(mark)
                if (at < 0) { note('保存失败：图片资源名不可解析'); return }
                const res = String(entry.uri).slice(at + 1)
                const sres = await fetch(apiRoot + '/api/library/images/save', {
                    method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ book_id: bookId, res }),
                })
                let sv = await sres.json()
                if (typeof sv === 'string') sv = JSON.parse(sv)
                if (sv.ok) note('已保存：' + (sv.path || 'exports/images') + '（原图未改动）')
                else note('保存失败：' + (sv.message || '未知错误'))
            } catch (e) {
                note('保存失败：' + e)
            }
        }
        ov.__show = show
        return ov
    }
    const viewerOpenAt = (sectionIndex, imgIndex) => {
        const ov = vwEnsure()
        const contents = view.renderer.getContents()
        let doc = null
        for (const c of contents) {
            if (c.index === sectionIndex) { doc = c.doc; break }
        }
        if (!doc) { say('viewer: section doc not found index=' + sectionIndex); return }
        const imgs = Array.from(doc.querySelectorAll('img'))
        if (imgs.length === 0) { say('viewer: no images in section'); return }
        for (const im of imgs) {
            im.__sectionIndex = sectionIndex
        }
        viewer.lastFocus = imgs[imgIndex] || null
        try { if (viewer.lastFocus && !viewer.lastFocus.hasAttribute('tabindex')) viewer.lastFocus.setAttribute('tabindex', '-1') } catch (e) { /* noop */ }
        viewer.imgs = imgs
        viewer.pos = Math.min(Math.max(0, imgIndex), imgs.length - 1)
        viewer.open = true
        ov.style.display = 'flex'
        if (ov.__show) ov.__show()
        say('viewer open: section=' + sectionIndex + ' img=' + viewer.pos + '/' + imgs.length)
    }
    window.__reader.viewerOpenAt = viewerOpenAt

    // ── T-04 宿主→引擎命令轮询（目录/设置/分页滚动；会话命令队列）──
    // .at 经 /api/reader/command 写命令（goto/settings/flow），本面按 seq
    // 游标轮询拉取并执行；加载中不抢执行（视图就绪才 goTo/setStyles）。
    let cmdSeq = 0
    let appliedSettings = null
    window.__reader.cmdSeq = cmdSeq
    window.__reader.appliedSettings = appliedSettings

    const applySettings = s => {
        // 字号（small/medium/large → body font-size %）、主题（文档背景/
        // 文字色）、列宽（max-inline-size，页式分页器重排）经 paginator
        // setStyles 注入；scrolled 流式模式列宽由容器承载。
        let css = ''
        if (s.font_size === 'small') css += 'body { font-size: 85% !important; } '
        else if (s.font_size === 'large') css += 'body { font-size: 120% !important; } '
        if (s.theme === 'sepia') css += 'html { background: #f4ecd8 !important; } body { color: #5b4636 !important; } '
        else if (s.theme === 'dark') css += 'html { background: #1f2430 !important; } body { color: #d6dae2 !important; } '
        if (css) {
            try { view.renderer.setStyles(css) } catch (e) { say('settings css error: ' + e) }
        }
        if (s.layout === 'narrow') view.renderer.setAttribute('max-inline-size', '480px')
        else if (s.layout === 'wide') view.renderer.setAttribute('max-inline-size', '800px')
        else if (s.layout === 'medium') view.renderer.setAttribute('max-inline-size', '640px')
        appliedSettings = { ...(appliedSettings || {}), ...s }
        window.__reader.appliedSettings = appliedSettings
        say('settings applied: ' + JSON.stringify(s))
    }

    // ── READER-010 T-02/T-03：版本化排版偏好应用（op="prefs"；合同
    // docs/specs/reader/reading-preferences.md）。数值/字体/版面 → 引擎
    // 重排面：setStyles CSS（字体/段落）+ 分页器属性（边距/栏数/栏距/
    // 行宽/流）。保位靠分页器内部锚重排；oracle=同 quote 回访（P-02）。
    // 字体族链：槽位（serif/sans/mono）+ CJK 槽并入；custom:<fid> →
    // @font-face "ar-<fid>"（受管 /api/reader/fonts/<fid>/file，同源），
    // 文件缺失 404 时由族链尾通用族自然回退。
    const CUSTOM_FONT_URL = fid => apiRoot + '/api/reader/fonts/' + encodeURIComponent(fid) + '/file'
    const prefsFamilyChain = p => {
        let base
        const ff = String(p.font_family || 'serif')
        if (ff === 'serif') base = 'Georgia, "Times New Roman", serif'
        else if (ff === 'sans') base = '"Segoe UI", Arial, "Helvetica Neue", sans-serif'
        else if (ff === 'mono') base = 'Consolas, "Courier New", monospace'
        else if (ff.startsWith('custom:')) base = '"ar-' + ff.slice(7).replace(/[^A-Za-z0-9-]/g, '') + '"'
        else base = 'serif'
        const cjk = String(p.cjk_font || 'cjk')
        let cjkChain = '"Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif'
        if (cjk.startsWith('custom:')) {
            cjkChain = '"ar-' + cjk.slice(7).replace(/[^A-Za-z0-9-]/g, '') + '", ' + cjkChain
        }
        return base + ', ' + cjkChain
    }
    const prefsCss = p => {
        let css = ''
        const faces = []
        const maybeFace = v => {
            if (typeof v === 'string' && v.startsWith('custom:')) {
                const fid = v.slice(7).replace(/[^A-Za-z0-9-]/g, '')
                if (fid && !faces.includes(fid)) faces.push(fid)
            }
        }
        maybeFace(p.font_family)
        maybeFace(p.cjk_font)
        for (const fid of faces) {
            css += '@font-face { font-family: "ar-' + fid + '"; src: url("' + CUSTOM_FONT_URL(fid) + '"); } '
        }
        const fs = Number(p.font_size != null ? p.font_size : 16)
        const fw = Number(p.font_weight != null ? p.font_weight : 400)
        const fam = prefsFamilyChain(p)
        css += 'html { --ar-font-size: ' + fs + 'px; --ar-font-weight: ' + fw + '; --ar-font-family: ' + fam + '; } '
        css += 'html, body { font-size: ' + fs + 'px !important; -webkit-text-size-adjust: none; text-size-adjust: none; font-weight: ' + fw + '; } '
        // 取消字体覆盖时不产出任何 font-family 规则；开启时作用于正文而非 revert 子节点。
        if (p.override_font) {
            css += 'html body, body *:not(pre):not(code):not(kbd):not(math):not(pre *):not(code *):not(kbd *):not(math *) { font-family: ' + fam + ' !important; } '
            const minfs = Number(p.min_font_size != null ? p.min_font_size : 0)
            if (minfs > 0) css += 'p, li, div, dd { font-size: max(1rem, ' + minfs + 'px) !important; } '
        }
        // 关闭版面覆盖时不产出任何段落行距/段距/缩进/对齐规则（真移除而非仅去 !important）。
        if (p.override_layout) {
            const lh = Number(p.line_height != null ? p.line_height : 16) / 10
            const pm = Number(p.para_margin != null ? p.para_margin : 10) / 10
            const ti = Number(p.text_indent != null ? p.text_indent : 0) / 10
            const ls = Number(p.letter_spacing != null ? p.letter_spacing : 0)
            const ws = Number(p.word_spacing != null ? p.word_spacing : 0)
            const align = (p.justify === false) ? 'start' : 'justify'
            const hy = p.hyphenation ? 'auto' : 'manual'
            css += 'html { --default-text-align: ' + align + '; } html, body { text-align: ' + align + ' !important; } '
            css += 'p, blockquote, dd, li { line-height: ' + lh + ' !important; word-spacing: ' + ws + 'px !important'
            css += '; letter-spacing: ' + ls + 'px !important; text-indent: ' + ti + 'em !important'
            css += '; -webkit-hyphens: ' + hy + ' !important; hyphens: ' + hy + ' !important; } '
            css += 'p { margin-top: ' + pm + 'em !important; margin-bottom: ' + pm + 'em !important; } '
        }
        // 书写方向、纸色与纹理（显示层 CSS，绝不改原件文本或结构）。
        const wm = p.writing_mode === 'vertical' ? 'vertical-rl' : 'horizontal-tb'
        css += 'html, body { writing-mode: ' + wm + ' !important; } '
        const dir = p.direction === 'rtl' ? 'rtl' : 'ltr'
        css += 'html, body { direction: ' + dir + ' !important; } '
        if (typeof p.paper_color === 'string' && /^#[0-9a-fA-F]{6}$/.test(p.paper_color)) {
            css += 'html, body { background-color: ' + p.paper_color + ' !important; } '
        }
        if (typeof p.ink_color === 'string' && /^#[0-9a-fA-F]{6}$/.test(p.ink_color)) {
            css += 'html, body, body p, body li, body div, body span, body h1, body h2, body h3, body blockquote, body td, body th { color: ' + p.ink_color + ' !important; } '
        }
        if (p.bg_texture === 'grain') {
            css += 'body { background-image: radial-gradient(rgba(25,45,44,.055) 1px, transparent 1px) !important; background-size: 6px 6px !important; } '
        }
        if (p.ruby_mode === 'hide') css += 'rt { display: none !important; } '
        if (p.warichu_mode === 'paren') css += '.warichu::before { content: "（"; } .warichu::after { content: "）"; } '
        return css
    }
    const prefsAttrs = p => {
        const attrs = {}
        const px = v => String(Math.round(Number(v))) + 'px'
        if (p.margin_top != null) attrs['margin-top'] = px(p.margin_top)
        if (p.margin_bottom != null) attrs['margin-bottom'] = px(p.margin_bottom)
        if (p.margin_left != null) attrs['margin-left'] = px(p.margin_left)
        if (p.margin_right != null) attrs['margin-right'] = px(p.margin_right)
        if (p.columns != null) attrs['max-column-count'] = String(Math.round(Number(p.columns)))
        if (p.column_gap != null && Number(p.column_gap) > 0) attrs['column-gap'] = px(p.column_gap)
        if (p.inline_size != null) attrs['max-inline-size'] = px(p.inline_size)
        return attrs
    }
    let appliedPrefs = null
    window.__reader.fontWarning = ''
    const fontWarning = t => {
        window.__reader.fontWarning = t
        let badge = host.querySelector('[data-ar-font-warning]')
        if (!t) { if (badge) { badge.style.display = 'none'; badge.textContent = '' } return }
        if (!badge) {
            badge = document.createElement('div')
            badge.setAttribute('data-ar-font-warning', '1')
            badge.style.cssText = 'position:absolute;left:10px;bottom:10px;z-index:64;background:#FBF1D6;color:#5E4A17;border:1px solid #E6CE88;border-radius:6px;padding:5px 10px;font:12px system-ui;'
            host.appendChild(badge)
        }
        badge.style.display = 'block'
        badge.textContent = t
    }
    const checkFontWarning = async merged => {
        const fids = []
        for (const v of [merged.font_family, merged.cjk_font]) {
            if (typeof v === 'string' && v.startsWith('custom:')) {
                const fid = v.slice(7).replace(/[^A-Za-z0-9-]/g, '')
                if (fid && !fids.includes(fid)) fids.push(fid)
            }
        }
        for (const fid of fids) {
            try {
                const r = await fetch(CUSTOM_FONT_URL(fid))
                try { if (r.body) await r.body.cancel() } catch (e) { /* noop */ }
                if (!r.ok) { fontWarning('字体文件缺失，已回退默认字体'); return }
            } catch (e) {
                fontWarning('字体文件缺失，已回退默认字体')
                return
            }
        }
        fontWarning('')
    }

    const applyPrefs = p => {
        const merged = { ...(appliedPrefs || {}), ...p }
        try { view.renderer.setStyles(prefsCss(merged)) } catch (e) { say('prefs css error: ' + e) }
        const attrs = prefsAttrs(merged)
        for (const k of Object.keys(attrs)) {
            try { view.renderer.setAttribute(k, attrs[k]) } catch (e) { say('prefs attr ' + k + ' error: ' + e) }
        }
        try {
            if (merged.flow === 'scrolled') view.renderer.setAttribute('flow', 'scrolled')
            else if (merged.flow === 'paged') view.renderer.removeAttribute('flow')
            view.renderer.style.backgroundColor = merged.paper_color || ''
            if (focus && focus.state.rulerOn) setTimeout(() => { try { focus.refreshRuler() } catch (e) {} }, 120)
        } catch (e) { say('prefs flow error: ' + e) }
        const tv = merged.text_variant || 'none'
        if (tv !== displayTransform.variant || (p && Object.prototype.hasOwnProperty.call(p, 'text_variant') && tv === 'none' && displayTransform.trackedNodes > 0)) {
            window.__reader.variantReady = Promise.resolve(displayTransform.apply(tv)).then(r => { window.__reader.lastVariantResult = r; return r })
        }
        appliedPrefs = merged
        window.__reader.appliedPrefs = appliedPrefs
        checkFontWarning(merged).catch(() => {})
        say('prefs applied: ' + JSON.stringify(p))
    }

    window.__reader.appliedPrefs = null

    const execFocusCmd = p => {
        const mode = p.mode || p.action || ''
        if (['none', 'ruler', 'autoscroll', 'paragraph', 'rsvp'].includes(mode)) { focus.setMode(mode); return true }
        if (mode === 'pause') { focus.pause('command'); return true }
        if (mode === 'resume') { focus.resume(); return true }
        if (mode === 'immersive_on') { focus.setImmersive(true); return true }
        if (mode === 'immersive_off') { focus.setImmersive(false); return true }
        if (mode === 'immersive_toggle') { focus.setImmersive(!focus.state.immersive); return true }
        if (mode === 'toggle_auto_scroll') { focus.toggleAutoScroll(); return true }
        if (mode === 'toggle_ruler') { focus.toggleRuler(); return true }
        if (mode === 'speed' || p.speed != null) { focus.setSpeed(p.speed); return true }
        return false
    }

    const execCmd = async c => {
        const { op } = c
        let payload = c.payload
        if (typeof payload === 'string') { try { payload = JSON.parse(payload) } catch (e) { payload = {} } }
        payload = payload || {}
        try {
            if (op === 'focus') {
                if (execFocusCmd(payload)) say('cmd focus ' + (payload.mode || payload.action || '') + ' applied')
                else say('cmd focus rejected')
            } else if (op === 'display') {
                const patch = {}
                if (payload.direction) patch.direction = payload.direction
                if (payload.text_variant) patch.text_variant = payload.text_variant
                if (Object.keys(patch).length) { applyPrefs(patch); say('cmd display applied') }
            } else if (op === 'goto') {
                const index = Number(payload.index)
                if (Number.isInteger(index) && index >= 0 && index < book.sections.length) {
                    await view.goTo(index)
                    say('cmd goto index=' + index)
                } else say('cmd goto rejected index=' + payload.index)
            } else if (op === 'settings') {
                applySettings(payload)
            } else if (op === 'prefs') {
                // READER-010 T-02：版本化排版偏好命令（payload = canonical
                // 字段子集；服务器已过严格门）。应用失败进状态事件面。
                applyPrefs(payload)
            } else if (op === 'flow') {
                if (payload.mode === 'scrolled') view.renderer.setAttribute('flow', 'scrolled')
                else if (payload.mode === 'paged') view.renderer.removeAttribute('flow')
                else say('cmd flow rejected mode=' + payload.mode)
                say('cmd flow -> ' + payload.mode)
            } else if (op === 'annotate') {
                // READER-013 T-07：共享笔记高亮命令（value=canonical range CFI，
                // note_id=稳定标识）。注册表持久于会话——load 重放重绘。
                const val = String(payload.value || '')
                const nid = String(payload.note_id || '')
                if (val.startsWith('epubcfi(') && nid !== '') {
                    // READER-011 T-02：注册表条目携带 color/style，load 重放同式重绘。
                    fpHighlights.set(nid, { value: val, color: payload.color || '', style: payload.style || '' })
                    await view.addAnnotation({ value: val, note_id: nid, color: payload.color || '', style: payload.style || '' }, false)
                    say('cmd annotate nid=' + nid)
                } else say('cmd annotate rejected (value/note_id)')
            } else if (op === 'unannotate') {
                const val = String(payload.value || '')
                const nid = String(payload.note_id || '')
                fpHighlights.delete(nid)
                if (val.startsWith('epubcfi(')) await view.addAnnotation({ value: val, note_id: nid }, true)
                say('cmd unannotate nid=' + nid)
            } else say('cmd unknown op=' + op)
        } catch (e) {
            say('cmd ' + op + ' error: ' + e)
        }
    }

    const pollCommands = async () => {
        if (!commandUrl) return
        try {
            const r = await fetch(commandUrl + '?session_id=' + sessionId
                + '&after_seq=' + cmdSeq)
            if (!r.ok) return
            // 后端端点返回 str，框架把 JSON 文本包成 JSON 字符串（双编码）；
            // fetch().json() 只解一层得到字符串，需再解一次才到对象。
            const raw = await r.json()
            const body = (typeof raw === 'string') ? JSON.parse(raw) : raw
            if (window.__reader.disposed) return
            if (body.active === false) {
                window.__reader.disposed = true
                try { assist017.dispose() } catch (e) {}
                try { footnote017.dispose() } catch (e) {}
                try { void postStatsBeat('stop') } catch (e) {}
                try { clearInterval(statsTimer) } catch (e) {}
                try { focus.dispose() } catch (e) {}
                try { displayTransform.dispose() } catch (e) {}
                try { rich.dispose() } catch (e) {}
                clearInterval(cmdTimer)
                window.__reader.cmdTimer = null
                window.removeEventListener('keydown', onKey)
                try { if (view.close) view.close() } catch (e) {}
                say('session revoked: surface disposed and timers stopped')
                return
            }
            const cmds = Array.isArray(body.cmds) ? body.cmds : []
            for (const c of cmds) {
                await execCmd(c)
                if (Number(c.seq) > cmdSeq) {
                    cmdSeq = Number(c.seq)
                    window.__reader.cmdSeq = cmdSeq
                }
            }
        } catch (e) {
            say('cmd poll error: ' + e)
        }
    }
    window.__reader.pollCommands = pollCommands
    const cmdTimer = setInterval(pollCommands, 400)
    window.__reader.cmdTimer = cmdTimer

    // 有效阅读时长心跳（READER-015）：单调时钟 performance.now() + 本地日期 mod_ms，
    // 仅可见且活动窗格上报 tick；首帧与隐藏/失焦帧建立基线不计时长。会话撤销即停止。
    let statsSeq = 0
    let statsLastMono = Math.round(performance.now())
    const localDayMod = () => {
        const d = new Date()
        const p2 = n => String(n).padStart(2, '0')
        return {
            day: d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate()),
            mod: ((d.getHours() * 60 + d.getMinutes()) * 60 + d.getSeconds()) * 1000 + d.getMilliseconds(),
        }
    }
    const postStatsBeat = async forcedKind => {
        if (window.__reader.disposed && !forcedKind) return
        const mono = Math.round(performance.now())
        if (mono - statsLastMono > 20000 && !forcedKind) { statsLastMono = mono }
        const dm = localDayMod()
        const isActive = !forcedKind && document.visibilityState === 'visible' && window.__paneActive !== false && (window.__paneActive === true || document.hasFocus())
        const kind = forcedKind || (isActive ? 'tick' : 'hidden')
        statsSeq++
        window.__reader.statsSeq = statsSeq
        try {
            await fetch('/api/reader/stats/event', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    session_id: sessionId, event_seq: statsSeq, kind, book_id: bookId,
                    day: dm.day, mod_ms: dm.mod, mono_ms: mono,
                }),
            })
        } catch (e) { /* offline or closing */ }
    }
    window.__reader.postStatsBeat = postStatsBeat
    void postStatsBeat('active')
    const statsTimer = setInterval(() => { void postStatsBeat() }, 1000)
    window.__reader.statsTimer = statsTimer
    window.addEventListener('pagehide', () => { clearInterval(statsTimer); void postStatsBeat('stop') })

    const feat016 = installFormat016Features({
        host, view, book, fmt: fmt016, bookId, sourceHash, apiRoot, apiOrigin,
        apiFetch: unwrap, say, fetchTracked, reqStats,
    })
    window.__reader.format016 = fmt016
    window.__reader.resourceStats = window.__reader.resourceStats || (() => ({
        page_requests_inflight: reqStats.pageInflight,
        page_requests_peak: reqStats.pagePeak,
        tracked_requests_inflight: reqStats.inflight,
        tracked_controllers: reqStats.controllers.size,
        disposed: !!window.__reader.disposed,
        mounted_frames: (() => { try { return view.renderer.getContents().length } catch (e) { return 0 } })(),
    }))
    const baseClose016 = view.close ? view.close.bind(view) : () => {}
    let closed016 = false
    view.close = () => {
        if (!closed016) {
            closed016 = true
            try { window.__reader.disposed = true } catch (e) { }
            for (const ctl of reqStats.controllers) { try { ctl.abort() } catch (e) { } }
            reqStats.controllers.clear()
            try { feat016.cleanup() } catch (e) { }
            clearInterval(cmdTimer)
            try { rich.dispose?.() } catch (e) { }
        }
        return baseClose016()
    }
    window.addEventListener('pagehide', () => { try { view.close() } catch (e) { } }, { once: true })

    return { view, book, loadMs, cmdTimer }
}
