// Both the desktop doc-surface and the Web frame load this module directly.
// No note body, file path or caller-provided hash is accepted from the URL.
const $ = selector => document.querySelector(selector)
const status = text => { $('footer').textContent = text }
const signal = new AbortController()
const sid = new URL(location.href).searchParams.get('session')
const assets = new URL('../pdf-assets/', import.meta.url).href
const bytes = text => new TextEncoder().encode(text).length
let loading, pdf, pdfjs, session, labels, render, current, selected, active, pending
let epoch = 0

async function request(url, body) {
    const response = await fetch('/api/' + url, {
        signal: signal.signal,
        ...(body && { method: 'POST', body: JSON.stringify(body),
            headers: { 'Content-Type': 'application/json' } }),
    })
    if (!response.ok) throw Error('HTTP ' + response.status)
    const raw = await response.json()
    let value = typeof raw === 'string' && raw ? JSON.parse(raw) : raw
    // Reader forwards the Notes API envelope as a serialized string.
    if (url.startsWith('fp/') && typeof value === 'string') value = JSON.parse(value)
    if (value?.ok === false) throw Error(value.err_code || value.error || value.message)
    return value
}

function listen(selector, event, fn) {
    $(selector).addEventListener(event, async e => {
        try { await fn(e) } catch (err) { report(err) }
    }, { signal: signal.signal })
}

function report(err) {
    if (!signal.signal.aborted && err.name !== 'RenderingCancelledException')
        status('无法完成操作 · ' + err.message)
}

function authority(op, input) {
    return request('reader/pdf/range', { session_id: sid, book_id: session.book_id,
        source_hash: session.source_hash, op, input })
}

// Offset conversion never uses the first text match. Use the actual PDF.js
// span endpoints and the same UTF-8 glyph boundaries as the native parser.
function proposal() {
    const sel = getSelection()
    if (!sel.rangeCount || sel.isCollapsed || !current) return
    const range = sel.getRangeAt(0)
    const { nodes, text, number, rotation } = current
    const offset = (node, i) => {
        const idx = nodes.indexOf(node)
        return idx < 0 ? -1 : nodes.slice(0, idx).reduce((n, t) => n + t.length, i)
    }
    const a = offset(range.startContainer, range.startOffset)
    const b = offset(range.endContainer, range.endOffset)
    if (a < 0 || b <= a) return
    const quote = text.slice(a, b)
    if (!quote.trim() || quote !== quote.trim() || bytes(quote) > 256 ||
        sel.toString().replaceAll('\n', '') !== quote) return
    let occurrence = 1
    for (let i = text.indexOf(quote); i >= 0 && i < a; i = text.indexOf(quote, i + 1))
        occurrence++
    return { version: 'hayro-0.7.0/t00.1', book_id: session.book_id, source_hash: session.source_hash,
        page_index: number - 1, rotation, start: bytes(text.slice(0, a)), end: bytes(text.slice(0, b)),
        prefix: [...text.slice(0, a)].slice(-12).join(''), suffix: [...text.slice(b)].slice(0, 12).join(''),
        quote, occurrence }
}

function restore() {
    CSS.highlights.delete('reader-note')
    if (!active || active.page_index !== current.number - 1) return
    const { text, nodes } = current
    const range = new Range()
    let pos = 0
    for (const node of nodes) {
        let index = 0
        for (const ch of node.data) {
            if (pos === active.start) range.setStart(node, index)
            pos += bytes(ch)
            index += ch.length
            if (pos === active.end) range.setEnd(node, index)
        }
    }
    if (!nodes.includes(range.startContainer) || !nodes.includes(range.endContainer))
        throw Error('文本范围无法还原')
    const start = text.slice(0, nodes.slice(0, nodes.indexOf(range.startContainer))
        .reduce((n, t) => n + t.length, range.startOffset))
    if (range.toString() !== active.quote || bytes(start) !== active.start ||
        current.rotation !== active.rotation) throw Error('文本层与原件不符')
    CSS.highlights.set('reader-note', new Highlight(range))
    const rect = range.getBoundingClientRect()
    const main = $('main')
    main.scrollBy(rect.left - main.clientWidth / 2, rect.top - main.clientHeight / 2)
}

async function show(number) {
    if (!Number.isInteger(number) || number < 1 || number > pdf.numPages) throw Error('页码越界')
    const id = ++epoch
    render?.cancel()
    $('#save').disabled = true
    selected = null
    status('正在排版…')
    const page = await pdf.getPage(number)
    if (id !== epoch) return
    const base = page.getViewport({ scale: 1 })
    const width = ($('main').clientWidth - 30) / base.width
    const height = ($('main').clientHeight - 30) / base.height
    const zoom = $('#zoom').value
    const scale = zoom === 'fit' ? Math.min(width, height) : zoom === 'width' ? width : +zoom
    const viewport = page.getViewport({ scale })
    if (scale <= 0 || viewport.width * viewport.height > 16777216) throw Error('页面超出显示预算')
    const canvas = document.createElement('canvas')
    canvas.width = Math.ceil(viewport.width)
    canvas.height = Math.ceil(viewport.height)
    const layer = document.createElement('div')
    layer.className = 'textLayer'
    layer.style.setProperty('--total-scale-factor', scale * page.userUnit)
    layer.style.setProperty('--scale-round-x', '1px')
    layer.style.setProperty('--scale-round-y', '1px')
    render = page.render({ canvasContext: canvas.getContext('2d'), viewport,
        annotationMode: pdfjs.AnnotationMode.DISABLE })
    await render.promise
    if (id !== epoch) return
    const content = await page.getTextContent({ disableNormalization: true })
    if (id !== epoch) return
    $('article').replaceChildren(canvas, layer)
    await new pdfjs.TextLayer({ textContentSource: content, container: layer, viewport }).render()
    if (id !== epoch) return
    const nodes = [...layer.querySelectorAll('span')].map(s => s.firstChild).filter(n => n?.nodeType === 3)
    const text = nodes.map(t => t.data).join('')
    current = { number, nodes, text, rotation: page.rotate }
    $('#page').value = number
    $('#page').max = pdf.numPages
    $('#label').textContent = '/ ' + pdf.numPages + (labels ? ' · ' + labels[number - 1] : '')
    $('#prev').disabled = number === 1
    $('#next').disabled = number === pdf.numPages
    $('main').scrollTo(0, 0)
    $('#save').hidden = !text
    restore()
    status(text ? '选择正文可复制或批注' : '图像页 · 无可选文本')
    document.body.dataset.page = number
}

async function edit() {
    if (!selected || pending) return
    const id = epoch
    const result = await authority('resolve', JSON.stringify(selected))
    if (id !== epoch) return
    pending = { locator: result.value, chapter: result.chapter, quote: result.quote,
        operation_id: crypto.randomUUID(), book_id: session.book_id, para_ch: 0, para_pi: 0 }
    $('section').hidden = false
    $('nav').replaceChildren()
    $('blockquote').textContent = result.quote
    $('aside').hidden = false
    $('textarea').focus()
}

function dismiss() {
    $('aside').hidden = true
    $('section').hidden = true
    $('textarea').value = ''
    $('textarea').readOnly = false
    pending = null
}

async function submit() {
    if (!pending || $('#submit').disabled) return
    $('#close').disabled = true
    pending.text ??= $('textarea').value
    $('textarea').readOnly = true
    $('#submit').disabled = true
    try {
        const result = await request('fp/note/capture', { ...pending, attempt_id: crypto.randomUUID() })
        if (!result?.note?.note_id) throw Error('未取得笔记回执')
        active = JSON.parse(pending.locator).range.selection
        dismiss()
        restore()
        status('已保存 · ' + result.note.note_id)
    } finally {
        $('#submit').disabled = false
        $('#close').disabled = false
    }
}

async function list() {
    if (pending) return
    const result = await request('fp/note/list', { book_id: 'book:' + session.book_id, cursor: 0, limit: 50 })
    const nav = $('nav')
    nav.replaceChildren()
    for (const row of result.items) {
        const button = document.createElement('button')
        button.textContent = row.body || row.source?.quote || row.note_id
        button.onclick = async () => {
            try {
                const { note } = await request('fp/note/get', { note_id: row.note_id })
                if (note.source.locator.kind !== 'pdf_text') throw Error('定位类型不符')
                const verified = await authority('verify', note.source.locator.value)
                if (verified.quote !== note.source.quote || verified.chapter !== note.source.chapter)
                    throw Error('笔记来源不符')
                active = JSON.parse(verified.value).range.selection
                dismiss()
                await show(verified.chapter)
                status(note.body || verified.quote)
            } catch (err) { report(err) }
        }
        nav.append(button)
    }
    if (!nav.childElementCount) nav.textContent = '本书暂无笔记'
    $('aside').hidden = false
}

async function start() {
    const result = await request('reader/session?session_id=' + encodeURIComponent(sid))
    session = result.session
    if (!result.found || session.engine !== 'pdfjs@6.2.108') throw Error('会话失效')
    pdfjs = await import('../pdf-assets/pdf.min.mjs')
    pdfjs.GlobalWorkerOptions.workerSrc = assets + 'pdf.worker.min.mjs'
    const url = new URL('../pdf/' + sid + '/' + session.book_id + '/file', import.meta.url)
    if (signal.signal.aborted) return
    loading = pdfjs.getDocument({ url: url.href, wasmUrl: assets, cMapUrl: assets + 'cmaps/',
        standardFontDataUrl: assets + 'standard_fonts/', iccUrl: assets + 'iccs/',
        isEvalSupported: false, stopAtErrors: true, maxImageSize: 16777216 })
    pdf = await loading.promise
    labels = await pdf.getPageLabels()
    listen('#prev', 'click', () => show(current.number - 1))
    listen('#next', 'click', () => show(current.number + 1))
    listen('#page', 'change', e => show(e.target.valueAsNumber))
    listen('#zoom', 'change', () => show(current.number))
    listen('#save', 'click', edit)
    listen('#notes', 'click', list)
    listen('#close', 'click', dismiss)
    listen('#submit', 'click', submit)
    listen('#hand', 'click', () => {
        const pan = $('main').classList.toggle('pan')
        $('#hand').setAttribute('aria-pressed', String(pan))
        getSelection().removeAllRanges()
    })
    listen('main', 'pointerdown', e => {
        if ($('main').classList.contains('pan')) $('main').setPointerCapture(e.pointerId)
    })
    listen('main', 'pointermove', e => {
        if ($('main').hasPointerCapture(e.pointerId)) $('main').scrollBy(-e.movementX, -e.movementY)
    })
    document.addEventListener('selectionchange', () => {
        selected = proposal()
        $('#save').disabled = !selected
    }, { signal: signal.signal })
    await show(1)
}

window.addEventListener('pagehide', () => {
    epoch++
    signal.abort()
    render?.cancel()
    loading?.destroy()
    if (session?.engine === 'pdfjs@6.2.108') {
        fetch('/api/reader/pdf/close', { method: 'POST', keepalive: true,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sid }) }).catch(() => {})
    }
}, { once: true })
start().catch(report)
