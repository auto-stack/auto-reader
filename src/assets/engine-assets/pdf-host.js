// The AV doc-surface and Vue frame share this same-origin host. Only an
// opaque lease is read from the URL. Files and notes are resolved by Reader.
import { resolveKeyAction as resolveKeyFn, FALLBACK_BINDINGS } from './reader-focus.js'
import { installPdfAssist017 } from './assist-engine-017.js'
const $ = selector => document.querySelector(selector)
const el = (tag, text) => {
    const node = document.createElement(tag)
    if (text != null) node.textContent = text
    return node
}
const main = $('main')
const controller = new AbortController()
const { signal } = controller
const sid = new URL(location.href).searchParams.get('session')
const assets = new URL('../pdf-assets/', import.meta.url).href
const encoder = new TextEncoder()
const bytes = text => encoder.encode(text).length
const status = text => { $('footer').textContent = $('footer').title = text }
const pressed = (id, state) => $(id).setAttribute('aria-pressed', String(state))
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
const cancelled = () => new DOMException('操作已取消', 'AbortError')
let loading, pdf, pdfjs, session, labels, current, preview, selected, pending, match
let saved = new Map(), highlightEpoch = 0, importIntent
let visible = [], renders = new Set(), layers = new Set()
let epoch = 0, sideEpoch = 0, searchEpoch = 0, notesEpoch = 0
let spread = false, bookmarks = [], revision = 0, writing = Promise.resolve()
let heartbeat, resizeTimer, searchTimer, thumbnailTask, cleanupTimer
let results = [], resultIndex = 0, clipped = false, tab = 'thumbs'
let ready = false, stateDamaged = false, observedSize = ''
window.__resolvePdfKey = (e, list) => resolveKeyFn(e, list || FALLBACK_BINDINGS)

const messages = {
    stale_position: '另一窗口已更新进度，请重试',
    invalid_page_state: '原有进度损坏，已保留原文件',
    wrong_session_or_source: '会话失效或原件已改变，请重新打开本书',
    revision_conflict: '笔记已在另一窗口更新。请复制草稿后重新打开笔记',
    quote_range: '选区与原件不符，请缩小选区',
    locator_limit: '选区过长，请缩小选区',
    page_write_failed: '进度写入失败，已保留原文件',
    active_content: '不支持含脚本或活动操作的 PDF',
    book_mismatch: '文件不属于本书',
    invalid_payload: '无法读取导出文件，请核对路径与 JSON 格式',
    too_many_entries: '每次最多回导 200 条笔记',
    permission_denied: '没有操作这些笔记的权限',
    notes_unreachable: '无法连接笔记服务',
}
function report(err) {
    if (signal.aborted || ['RenderingCancelledException', 'AbortError'].includes(err.name)) return
    const message = messages[err.message] || ('无法完成操作 · ' + err.message)
    status(message)
    if (!$('aside').hidden) $('#feedback').textContent = message
}
function listen(target, event, fn) {
    const node = typeof target === 'string' ? $(target) : target
    node.addEventListener(event, async e => {
        try { await fn(e) } catch (err) { report(err) }
    }, { signal })
}
function button(parent, text, fn) {
    const b = el('button', text)
    // Detached panel rows must be collectible even during a long session.
    b.onclick = async e => { try { await fn(e) } catch (err) { report(err) } }
    parent.append(b)
    return b
}
async function request(url, body) {
    const response = await fetch('/api/' + url, {
        signal: AbortSignal.any([signal, AbortSignal.timeout(6000)]), cache: 'no-store',
        ...(body && { method: 'POST', body: JSON.stringify(body),
            headers: { 'Content-Type': 'application/json' } }),
    })
    if (!response.ok) throw Error('HTTP ' + response.status)
    let value = await response.json()
    // The generated service serializes str. Proxied Notes may wrap once more.
    for (let i = 0; i < 2 && typeof value === 'string'; i++) value = JSON.parse(value)
    if (!value || typeof value !== 'object') throw Error('服务响应无效')
    if (value.ok === false) {
        // The import service can commit valid rows and reject others.
        if (url === 'library/import-shared-file' && value.err_code === 'shared_import_incomplete'
            && Array.isArray(value.items)) return value
        throw Error(value.err_code || value.error || value.message)
    }
    return value
}
function authority(op, input = '') {
    return request('reader/pdf/range', { session_id: sid, book_id: session.book_id,
        source_hash: session.source_hash, op, input })
}
async function resume() {
    const result = await authority('resume')
    revision = result.revision
    const page = result.found ? JSON.parse(result.value) : null
    bookmarks = page?.bookmarks || []
    return page
}
function updateMark() {
    const marked = bookmarks.includes(current.number - 1)
    $('#mark').title = marked ? '移除页书签' : '添加页书签'
    $('#mark').setAttribute('aria-label', $('#mark').title)
    pressed('#mark', marked)
}
function persist(change) {
    if (!current || stateDamaged) return
    const page = { kind: 'pdf_page', version: 1, engine: session.engine,
        book_id: session.book_id, source_hash: session.source_hash,
        page_index: current.number - 1, rotation: current.rotation, spread, zoom: $('#zoom').value }
    // Serialize this view's writes. On a revision conflict refresh marks and
    // replay just this intent, not a stale array from an earlier window.
    writing = writing.then(async () => {
        for (let attempt = 0; attempt < 3; attempt++) {
            const next = new Set(bookmarks)
            if (change) {
                if (change.add) next.add(page.page_index)
                else next.delete(page.page_index)
            }
            const sorted = Array.from(next).sort((a, b) => a - b)
            try {
                const ack = await authority('position', JSON.stringify({
                    ...page, bookmarks: sorted, revision: revision + 1,
                }))
                revision = ack.revision
                bookmarks = sorted
                updateMark()
                if (change) {
                    status(change.add ? '已添加页书签' : '已移除页书签')
                    if (!$('#library').hidden && tab === 'marks') await sidebar()
                }
                return
            } catch (err) {
                if (attempt === 2 || !['stale_position', 'state_busy'].includes(err.message)) throw err
                await sleep(35 * (attempt + 1))
                await resume()
            }
        }
    }).catch(report)
    return writing
}

function modeHint() {
    if (stateDamaged) return status(messages.invalid_page_state)
    if (!current) return
    if (main.classList.contains('pan')) return status('拖动页面浏览')
    status(visible.some(p => p.text.trim()) ? '选择正文可复制或批注' : '图像页 · 无可选文本')
}

// PDF.js exposes UTF-16 spans. The native parser verifies UTF-8 offsets,
// surrounding glyphs, occurrence and geometry against the managed original.
window.__pdfLastReject = ''
function pageCharSpan(pg, range) {
    let lo = null, hi = null, acc = 0
    for (const node of pg.nodes) {
        const len = node.data.length
        if (range.intersectsNode(node)) {
            const ns = node === range.startContainer ? range.startOffset : 0
            const ne = node === range.endContainer ? range.endOffset : len
            const a = acc + ns, b = acc + ne
            if (lo === null || a < lo) lo = a
            if (hi === null || b > hi) hi = b
        }
        acc += len
    }
    return lo === null ? null : [lo, hi]
}
function occurrenceBefore(text, charIndex, quote) {
    let occ = 1
    for (let i = text.indexOf(quote); i >= 0 && i < charIndex; i = text.indexOf(quote, i + 1)) occ++
    return occ
}
function proposal() {
    window.__pdfLastReject = ''
    const sel = getSelection()
    if (!sel.rangeCount || sel.isCollapsed || !current || main.classList.contains('pan')) return
    const range = sel.getRangeAt(0)
    const startPage = visible.find(p => p.nodes.includes(range.startContainer))
    const endPage = visible.find(p => p.nodes.includes(range.endContainer))
    if (startPage && endPage && startPage.number === endPage.number) {
        const { nodes, text, number, rotation } = startPage
        const offset = (node, i) => {
            const idx = nodes.indexOf(node)
            return idx < 0 ? -1 : nodes.slice(0, idx).reduce((n, t) => n + t.length, i)
        }
        const a = offset(range.startContainer, range.startOffset)
        const b = offset(range.endContainer, range.endOffset)
        if (a < 0 || b <= a) return
        const quote = text.slice(a, b)
        if (!quote.trim() || quote !== quote.trim() || bytes(quote) > 256 ||
            sel.toString().replaceAll('\n', '') !== quote) {
            status('请选择正文，去除首尾空白，最长 256 字节')
            return
        }
        const occurrence = occurrenceBefore(text, a, quote)
        return { version: 'hayro-0.7.0/t00.1', book_id: session.book_id, source_hash: session.source_hash,
            page_index: number - 1, rotation, start: bytes(text.slice(0, a)), end: bytes(text.slice(0, b)),
            prefix: [...text.slice(0, a)].slice(-12).join(''), suffix: [...text.slice(b)].slice(0, 12).join(''),
            quote, occurrence }
    }
    // Cross-page selection: ordered consecutive page segments; any scan/gap page refuses whole.
    const loNum = startPage ? Math.min(startPage.number, endPage ? endPage.number : startPage.number) : 0
    const hiNum = endPage ? Math.max(startPage ? startPage.number : endPage.number, endPage.number) : loNum
    if (!startPage || !endPage || !loNum) {
        window.__pdfLastReject = 'unmapped_endpoint'
        status('跨页选区端点不在已展开文字页，请重新选择')
        return
    }
    const segs = []
    for (let n = loNum; n <= hiNum; n++) {
        const vp = visible.find(p => p.number === n)
        if (!vp) {
            window.__pdfLastReject = 'page_gap'
            status('跨页选区跨越未展开页，请启用双页或缩小范围')
            return
        }
        if (!vp.text.trim()) {
            window.__pdfLastReject = 'no_text'
            status('跨页选区包含图像页，未写入任何批注；草稿已保留')
            return
        }
        const sp = pageCharSpan(vp, range)
        if (!sp || sp[1] <= sp[0]) continue
        const q = vp.text.slice(sp[0], sp[1])
        if (!q.trim() || bytes(q) > 256) {
            window.__pdfLastReject = 'locator_limit'
            status('单页段选区过长，请缩小选区')
            return
        }
        segs.push({ p: vp.number - 1, r: vp.rotation, s: bytes(vp.text.slice(0, sp[0])), e: bytes(vp.text.slice(0, sp[1])),
            q, o: occurrenceBefore(vp.text, sp[0], q),
            x: [...vp.text.slice(0, sp[0])].slice(-12).join(''), y: [...vp.text.slice(sp[1])].slice(0, 12).join('') })
    }
    if (segs.length < 2) return
    const combined = segs.map(s => s.q).join('\n')
    if (bytes(combined) > 256) {
        window.__pdfLastReject = 'quote_limit'
        status('跨页选区文字过长，请缩短选区后重试；草稿未写入')
        return
    }
    return { kind: 'pdf_segments', version: 2, pages: segs }
}
function textRange(anchor) {
    if (!anchor) return
    const page = visible.find(p => p.number === anchor.page_index + 1)
    if (!page) return
    const range = new Range()
    let pos = 0
    for (const node of page.nodes) {
        let index = 0
        for (const ch of node.data) {
            if (pos === anchor.start) range.setStart(node, index)
            pos += bytes(ch)
            index += ch.length
            if (pos === anchor.end) range.setEnd(node, index)
        }
    }
    if (!page.nodes.includes(range.startContainer) || !page.nodes.includes(range.endContainer) ||
        range.toString() !== anchor.quote || page.rotation !== anchor.rotation)
        throw Error('文本层与原件不符')
    return range
}
function center(range) {
    const rect = range.getBoundingClientRect(), scroller = main.getBoundingClientRect()
    main.scrollBy(rect.left - scroller.left + rect.width / 2 - main.clientWidth / 2,
        rect.top - scroller.top - main.clientHeight / 2)
}
function anchorRanges(anchor) {
    if (!anchor) return []
    if (anchor.multi && Array.isArray(anchor.segments)) return anchor.segments.map(s => textRange(s)).filter(Boolean)
    const r = textRange(anchor)
    return r ? [r] : []
}
function restore(anchor, name) {
    CSS.highlights.delete(name)
    const ranges = anchorRanges(anchor)
    if (!ranges.length) return
    const hl = new Highlight()
    for (const r of ranges) hl.add(r)
    CSS.highlights.set(name, hl)
    center(ranges[0])
}
function drawSaved() {
    const highlights = new Highlight()
    for (const [id, anchor] of saved) {
        try {
            const ranges = anchorRanges(anchor)
            if (ranges.length) for (const r of ranges) highlights.add(r)
            else saved.delete(id)
        } catch (err) {
            saved.delete(id)
            report(err)
        }
    }
    if (highlights.size) CSS.highlights.set('reader-note', highlights)
    else CSS.highlights.delete('reader-note')
}

function cancelRender() {
    for (const render of renders) render.cancel()
    for (const layer of layers) layer.cancel()
}
function release(pages) {
    for (const item of pages) {
        item.canvas.width = item.canvas.height = 0
        item.page.cleanup()
    }
}
async function sheet(number, id, paired) {
    const page = await pdf.getPage(number)
    if (id !== epoch) throw cancelled()
    const base = page.getViewport({ scale: 1 })
    const width = Math.max(32, main.clientWidth - 36 - (paired ? 14 : 0)) / (paired ? 2 : 1) / base.width
    const height = Math.max(32, main.clientHeight - 36) / base.height
    const zoom = $('#zoom').value
    const scale = zoom === 'fit' ? Math.min(width, height) : zoom === 'width' ? width : +zoom
    const viewport = page.getViewport({ scale })
    const canvas = el('canvas'), layer = el('div'), article = el('article')
    const w = Math.ceil(viewport.width), h = Math.ceil(viewport.height)
    if (!(scale > 0) || !Number.isFinite(w * h) || w * h > 16777216 || Math.max(w, h) > 8192)
        throw Error('超出显示预算，请切换到适页')
    canvas.width = w
    canvas.height = h
    layer.className = 'textLayer'
    layer.style.setProperty('--total-scale-factor', scale * page.userUnit)
    layer.style.setProperty('--scale-round-x', '1px')
    layer.style.setProperty('--scale-round-y', '1px')
    article.append(canvas, layer)
    article.dataset.number = number
    article.setAttribute('aria-label', pageTitle(number))
    const render = page.render({ canvasContext: canvas.getContext('2d'), viewport,
        annotationMode: pdfjs.AnnotationMode.DISABLE })
    renders.add(render)
    try { await render.promise } finally { renders.delete(render) }
    if (id !== epoch) throw cancelled()
    const content = await page.getTextContent({ disableNormalization: true })
    if (id !== epoch) throw cancelled()
    const textLayer = new pdfjs.TextLayer({ textContentSource: content, container: layer, viewport })
    layers.add(textLayer)
    try { await textLayer.render() } finally { layers.delete(textLayer) }
    if (id !== epoch) throw cancelled()
    const nodes = [...layer.querySelectorAll('span')].map(s => s.firstChild).filter(n => n?.nodeType === 3)
    return { number, nodes, text: nodes.map(t => t.data).join(''), rotation: page.rotate, article, canvas, page }
}
function pageTitle(n) {
    const label = labels?.[n - 1]
    return label && label !== String(n) ? '第 ' + n + ' 页 · ' + label : '第 ' + n + ' 页'
}
async function show(number, save = true, reflow = false) {
    if (!Number.isInteger(number) || number < 1 || number > pdf.numPages) {
        $('#page').value = current?.number || 1
        throw Error('页码须在 1 至 ' + pdf.numPages + ' 之间')
    }
    const id = ++epoch
    const paired = spread && number < pdf.numPages
    cancelRender()
    thumbnailTask?.cancel()
    selected = null
    $('#save').disabled = true
    main.setAttribute('aria-busy', 'true')
    // A fit-to-window resize must not clear an action receipt or error.
    if (!reflow) status('正在排版…')
    const next = []
    try {
        next.push(await sheet(number, id, paired))
        if (paired) next.push(await sheet(number + 1, id, true))
        if (id !== epoch) throw cancelled()
    } catch (err) {
        release(next)
        if (id !== epoch || signal.aborted) return
        main.setAttribute('aria-busy', 'false')
        if (current) {
            $('#page').value = current.number
            $('#zoom').value = current.zoom
            spread = current.spread
            pressed('#spread', spread)
        }
        throw err
    }
    if (signal.aborted) return
    const changedPages = visible.length !== next.length || visible.some((p, i) => p.number !== next[i].number)
    $('#sheets').replaceChildren(...next.map(p => p.article))
    release(visible)
    visible = next
    current = visible[0]
    current.zoom = $('#zoom').value
    current.spread = spread
    $('#page').value = number
    $('#page').max = pdf.numPages
    $('#label').textContent = '/ ' + pdf.numPages
    $('#pageLabel').textContent = labels?.[number - 1] || ''
    $('#prev').disabled = number === 1
    $('#next').disabled = number + visible.length > pdf.numPages
    $('#save').hidden = visible.every(item => !item.text.trim())
    $('#find').hidden = pdf.numPages === 1 && $('#save').hidden
    $('#mark').disabled = stateDamaged
    $('progress').value = (number + visible.length - 1) / pdf.numPages
    $('#percent').textContent = Math.round($('progress').value * 100) + '%'
    main.setAttribute('aria-busy', 'false')
    main.scrollTo(0, 0)
    updateMark()
    drawSaved()
    if (changedPages) refreshHighlights()
    restore(preview, 'reader-preview')
    restore(match, 'reader-match')
    if (!reflow) modeHint()
    document.body.dataset.page = number
    if (!$('#library').hidden) sidebar().catch(report)
    if (save) await persist()
}
async function turn(delta) {
    if (!current) return
    const number = current.number + (spread ? 2 : 1) * delta
    if (number <= pdf.numPages) await show(Math.max(1, number))
}
function hideRail() {
    sideEpoch++
    thumbnailTask?.cancel()
    $('#library').hidden = true
    $('#rail').replaceChildren()
    pressed('#contents', false)
}
function jump(number) {
    if (innerWidth <= 880) hideRail()
    return show(number)
}
async function sidebar(offset = Math.floor((current.number - 1) / 8) * 8) {
    const id = ++sideEpoch
    thumbnailTask?.cancel()
    const rail = $('#rail')
    rail.replaceChildren()
    pressed('#contents', true)
    $('#library').hidden = false
    for (const name of ['thumbs', 'outline', 'marks']) pressed('#' + name, tab === name)
    if (tab === 'marks') {
        for (const n of bookmarks) button(rail, pageTitle(n + 1), () => jump(n + 1))
        if (!bookmarks.length) rail.textContent = '点击工具栏的书签图标，保存当前页。'
        return
    }
    if (tab === 'outline') {
        const outline = await pdf.getOutline()
        if (id !== sideEpoch) return
        const append = (items, depth) => {
            for (const item of items || []) {
                // Named and explicit in-document destinations only. No URL,
                // script, embedded file or external action reaches a link.
                const b = button(rail, item.title || '无标题', async () => {
                    const dest = typeof item.dest === 'string' ? await pdf.getDestination(item.dest) : item.dest
                    if (!Array.isArray(dest)) throw Error('此目录项没有可用的页位置')
                    const index = Number.isInteger(dest[0]) ? dest[0] : await pdf.getPageIndex(dest[0])
                    if (id === sideEpoch) await jump(index + 1)
                })
                b.disabled = !item.dest
                b.style.paddingInlineStart = (8 + depth * 12) + 'px'
                if (depth < 12) append(item.items, depth + 1)
            }
        }
        append(outline, 0)
        if (!rail.childElementCount) rail.textContent = '此 PDF 没有内置目录。可通过缩略图跳页。'
        return
    }
    // Eight actual, reduced canvases at most. Drop previous pages on paging.
    if (offset) button(rail, '↑ 上一组', () => sidebar(offset - 8))
    for (let n = offset + 1; n <= Math.min(offset + 8, pdf.numPages); n++) {
        const page = await pdf.getPage(n)
        if (id !== sideEpoch || signal.aborted) return
        const base = page.getViewport({ scale: 1 })
        const viewport = page.getViewport({ scale: Math.min(108 / base.width, 132 / base.height) })
        const canvas = el('canvas')
        canvas.width = Math.ceil(viewport.width)
        canvas.height = Math.ceil(viewport.height)
        const task = page.render({ canvasContext: canvas.getContext('2d'), viewport,
            annotationMode: pdfjs.AnnotationMode.DISABLE })
        thumbnailTask = task
        try { await task.promise } finally {
            if (thumbnailTask === task) thumbnailTask = null
            if (!visible.some(p => p.number === n)) page.cleanup()
        }
        if (id !== sideEpoch || signal.aborted) return
        const b = button(rail, String(n), () => jump(n))
        b.className = 'thumb'
        b.setAttribute('aria-label', pageTitle(n))
        if (n === current.number) b.setAttribute('aria-current', 'page')
        b.prepend(canvas)
    }
    if (offset + 8 < pdf.numPages) button(rail, '↓ 下一组', () => sidebar(offset + 8))
    rail.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest' })
}

function clearMatches() {
    searchEpoch++
    clearTimeout(searchTimer)
    results = []
    match = null
    clipped = false
    $('#matches').textContent = ''
    $('#up').disabled = $('#down').disabled = true
    CSS.highlights.delete('reader-match')
}
function searchBar(open) {
    if ($('#find').hidden) return
    pressed('#find', open)
    $('#search').hidden = !open
    if (open) $('#query').focus()
    else {
        clearMatches()
        $('#query').value = ''
        main.focus()
    }
}
async function gotoHit(index) {
    if (!results.length) return
    resultIndex = (index + results.length) % results.length
    match = results[resultIndex]
    $('#matches').textContent = (resultIndex + 1) + '/' + results.length + (clipped ? '+' : '')
    if (visible.some(p => p.number === match.page_index + 1)) restore(match, 'reader-match')
    else await show(match.page_index + 1)
}
async function search() {
    clearMatches()
    const term = $('#query').value.trim()
    if (!term) return
    const id = searchEpoch, begin = performance.now()
    $('#matches').textContent = '查找中…'
    let hasText = false
    const pattern = new RegExp(term.replace(/[.*+?^$()|[\]{}\\]/g, '\\$&'), 'giu')
    for (let n = 1; n <= pdf.numPages; n++) {
        const page = await pdf.getPage(n)
        if (id !== searchEpoch || signal.aborted) return
        const content = await page.getTextContent({ disableNormalization: true })
        if (!visible.some(p => p.number === n)) page.cleanup()
        if (id !== searchEpoch || signal.aborted) return
        const text = content.items.map(item => item.str || '').join('')
        if (text.trim()) hasText = true
        if (bytes(text) > 65536) throw Error('本页文本超过检索上限')
        for (const hit of text.matchAll(pattern)) {
            if (results.length >= 200) { clipped = true; break }
            const start = bytes(text.slice(0, hit.index))
            results.push({ page_index: n - 1, rotation: page.rotate,
                start, end: start + bytes(hit[0]), quote: hit[0] })
        }
        if (clipped || performance.now() - begin > 6000) { clipped = true; break }
    }
    if (clipped) status('已达检索上限，仅显示部分结果')
    if (!results.length) {
        $('#matches').textContent = clipped ? '未完成' : hasText ? '无结果' : '无文本'
        return
    }
    $('#up').disabled = $('#down').disabled = results.length < 2
    await gotoHit(0)
}

// Each intent keeps the same operation_id through transport failures. Only
// the key is stored in this WebView; draft text goes to Reader's FP slots.
const draftPrefix = () => 'fpdraft|local|reader|pdf:' + session.book_id + '|'
const editorBusy = busy => {
    for (const id of ['#close', '#submit', '#discard', '#delete']) $(id).disabled = busy
    $('textarea').readOnly = busy || pending?.sent || false
}
function dismiss() {
    notesEpoch++
    preview = null
    CSS.highlights.delete('reader-preview')
    $('aside').hidden = true
    $('section').hidden = true
    $('textarea').value = ''
    $('#feedback').textContent = ''
    pending = null
    editorBusy(false)
}
function editor(draft) {
    pending = draft
    $('#exchange').hidden = true
    $('nav').replaceChildren()
    $('aside').hidden = false
    $('section').hidden = false
    $('#feedback').textContent = ''
    $('h2').textContent = '笔记'
    let pageLabel = '第 ' + draft.chapter + ' 页'
    try {
        const lj = typeof draft.locator === 'string' ? JSON.parse(draft.locator) : draft.locator
        if (lj && lj.kind === 'pdf_segments' && Array.isArray(lj.pages) && lj.pages.length > 1) {
            const last = lj.pages[lj.pages.length - 1].p + 1
            pageLabel = '跨页 第 ' + draft.chapter + '–' + last + ' 页'
        }
    } catch (e) {}
    $('#excerptPage').textContent = pageLabel
    $('blockquote').textContent = draft.quote
    $('textarea').value = draft.text || ''
    $('#delete').hidden = !draft.note_id || draft.sent
    $('#discard').hidden = !draft.stored
    $('#submit').textContent = draft.sent ? '核对并重试' : '保存批注'
    editorBusy(false)
    $('textarea').focus()
}
async function edit() {
    if (!selected || pending) return
    const id = epoch, token = ++notesEpoch
    const result = await authority('resolve', JSON.stringify(selected))
    if (id !== epoch || token !== notesEpoch) return
    const pv = JSON.parse(result.value)
    preview = pv.range ? pv.range.selection : { multi: true, segments: pv.pages.map(segToAnchor) }
    restore(preview, 'reader-preview')
    getSelection().removeAllRanges()
    editor({ locator: result.value, chapter: result.chapter, quote: result.quote,
        operation_id: crypto.randomUUID(), book_id: session.book_id })
}
async function checkpoint(draft) {
    const draft_key = draftPrefix() + draft.operation_id
    const text = JSON.stringify(draft)
    await request('fp/draft/put', { draft_key, text,
        state: draft.sent ? 'saving' : 'dirty', op: draft.operation_id,
        base_rev: draft.revision || 0, input_ver: 1 })
    localStorage.setItem(draft_key, '1')
    draft.stored = true
}
async function forget(draft) {
    const draft_key = draftPrefix() + draft.operation_id
    await request('fp/draft/delete', { draft_key })
    localStorage.removeItem(draft_key)
}
async function closeEditor(discard) {
    if ($('#close').disabled) return
    if (!pending) { dismiss(); return }
    const draft = pending
    editorBusy(true)
    try {
        if (discard) {
            await forget(draft)
        } else if (!draft.sent && $('textarea').value !== (draft.text || '')) {
            // Keep the last confirmed snapshot if storing the edit fails.
            await checkpoint({ ...draft, text: $('textarea').value })
        }
        dismiss()
    } finally { editorBusy(false) }
}
async function verifySource(draft) {
    const result = await authority('verify', draft.locator)
    if (result.quote !== draft.quote || result.chapter !== draft.chapter ||
        draft.book_id !== session.book_id) throw Error('笔记来源不符')
    const pv = JSON.parse(result.value)
    if (pv.range) return pv.range.selection
    return { multi: true, segments: pv.pages.map(segToAnchor) }
}
function segToAnchor(s) {
    return { page_index: s.p, rotation: s.r, start: s.s, end: s.e, quote: s.q }
}
function noteSource(note, note_id) {
    const source = note.source
    const loc = source.locator || {}
    const vOk = (loc.kind === 'pdf_text' && loc.v === 1) || (loc.kind === 'pdf_segments' && loc.v === 2)
    if (note.note_id !== note_id || source.book_id !== 'book:' + session.book_id ||
        source.source_hash !== session.source_hash || !vOk) throw Error('笔记版本或来源不符')
    return { book_id: session.book_id, quote: source.quote, chapter: source.chapter,
        locator: source.locator.value }
}
async function loadNote(note_id) {
    const { note } = await request('fp/note/get', { note_id })
    return { ...noteSource(note, note_id), note_id, revision: note.revision,
        text: note.body, operation_id: crypto.randomUUID() }
}
async function notePage(cursor) {
    const { items } = await request('fp/note/list', { book_id: 'book:' + session.book_id, cursor, limit: 50 })
    if (!Array.isArray(items)) throw Error('笔记列表无效')
    return items
}
// Retain only the verified anchors on visible pages. Never move the viewport
// to a background result or let a late response resurrect a removed note.
async function refreshHighlights() {
    // Standalone use has no Notes credential. Avoid a network request on
    // every turn, without treating presence as an authorization decision.
    if (session.notes_configured === false) {
        $('#notes').title = '未连接 Notes，仍可阅读和添加页书签'
        return
    }
    const token = ++highlightEpoch
    const pages = new Set(visible.filter(p => p.text.trim()).map(p => p.number))
    if (!pages.size) return
    const next = new Map()
    let cursor = 0
    try {
        for (;;) {
            const items = await notePage(cursor)
            if (token !== highlightEpoch) return
            for (const item of items) {
                if (!pages.has(item.source?.chapter)) continue
                try {
                    const anchor = await verifySource(noteSource(item, item.note_id))
                    next.set(item.note_id, anchor)
                } catch (err) {
                    if (token === highlightEpoch) report(err)
                }
                if (token !== highlightEpoch) return
            }
            if (items.length < 50) break
            if (!(items.at(-1).seq > cursor)) throw Error('笔记列表游标无效')
            cursor = items.at(-1).seq
        }
        saved = next
        drawSaved()
        $('#notes').title = '本书笔记'
    } catch (err) {
        // Reading also works without Notes. The panel reports the full error
        // on demand, without obscuring page or selection feedback at startup.
        if (token === highlightEpoch) $('#notes').title = messages[err.message] || '暂时无法加载本书笔记'
    }
}
async function recall(draft, editing, token) {
    const anchor = await verifySource(draft)
    if (token !== notesEpoch) return
    clearMatches()
    dismiss()
    const visit = notesEpoch
    await show(draft.chapter)
    if (visit !== notesEpoch) return
    const ranges = anchorRanges(anchor)
    if (!ranges.length) return
    if (draft.stored) {
        preview = anchor
        restore(anchor, 'reader-preview')
    } else {
        saved.set(draft.note_id, anchor)
        drawSaved()
        center(ranges[0])
    }
    status(draft.text || draft.quote)
    if (editing) editor(draft)
}
async function submit(remove = false) {
    if (!pending || $('#submit').disabled) return
    if (remove && !confirm('将这条笔记移至回收站？')) return
    const draft = pending
    editorBusy(true)
    try {
        const anchor = await verifySource(draft)
        let committed = false
        const { operation_id, note_id } = draft
        let savedId = note_id
        if (draft.sent) {
            const receipt = await request('fp/note/receipt', { operation_id })
            committed = receipt.status === 'committed'
        }
        if (!committed) {
            if (note_id) {
                const existing = await loadNote(note_id)
                if (existing.locator !== draft.locator) throw Error('笔记来源已改变')
                if (existing.revision !== draft.revision) throw Error('revision_conflict')
            }
            // Verify the base revision before changing the editor snapshot.
            // A conflict must leave the typed changes dirty for closeEditor.
            // Retrying an interrupted request retains its original intent.
            if (!draft.sent) {
                const intent = { ...draft, text: $('textarea').value, remove, sent: true }
                await checkpoint(intent)
                Object.assign(draft, intent)
            }
            const ids = { attempt_id: crypto.randomUUID(), operation_id }
            const mutation = { ...ids, note_id, expected_revision: draft.revision }
            const result = note_id
                ? draft.remove ? await request('fp/note/delete', mutation)
                    : await request('fp/note/update', { ...mutation, text: draft.text })
                : await request('fp/note/capture', { ...ids, book_id: draft.book_id, quote: draft.quote,
                    chapter: draft.chapter, locator: draft.locator, text: draft.text, para_ch: 0, para_pi: 0 })
            if (!result.ok || (!draft.remove && !result.note?.note_id)) throw Error('未取得笔记回执')
            if (!draft.remove) savedId = result.note.note_id
        }
        await forget(draft)
        dismiss()
        if (draft.remove) saved.delete(note_id)
        else if (savedId) saved.set(savedId, anchor)
        drawSaved()
        refreshHighlights()
        status(draft.remove ? '已移至回收站' : '已保存')
    } catch (err) {
        if (pending) {
            $('#discard').hidden = !draft.stored
            $('#delete').hidden = draft.sent || !draft.note_id
            if (draft.sent) $('#submit').textContent = '核对并重试'
        }
        throw err
    } finally { editorBusy(false) }
}
async function list() {
    if (pending) return
    const token = ++notesEpoch
    const nav = $('nav')
    nav.replaceChildren()
    $('h2').textContent = '本书笔记'
    $('aside').hidden = false
    $('#exchange').hidden = false
    $('#feedback').textContent = ''
    for (const key of Object.keys(localStorage).filter(k => k.startsWith(draftPrefix()))) {
        button(nav, '恢复未确认的批注', async () => {
            const slot = await request('fp/draft/get', { draft_key: key })
            if (!slot.found) { localStorage.removeItem(key); throw Error('已清除的草稿') }
            const draft = JSON.parse(slot.text)
            if (draftPrefix() + draft.operation_id !== key) throw Error('草稿来源不符')
            draft.stored = true
            await recall(draft, true, token)
        })
    }
    async function more(cursor) {
        const items = await notePage(cursor)
        if (token !== notesEpoch) return
        for (const row of items) {
            const group = el('div')
            group.className = 'row'
            const open = async edit => recall(await loadNote(row.note_id), edit, token)
            button(group, row.body || row.source?.quote || row.note_id, () => open(false))
            button(group, '编辑', () => open(true))
            nav.append(group)
        }
        if (items.length === 50 && items.at(-1).seq !== cursor) {
            button(nav, '更多笔记', async e => {
                e.currentTarget.remove()
                await more(items.at(-1).seq)
            })
        }
        if (!nav.childElementCount) nav.textContent = '本书暂无笔记'
    }
    await more(0)
}

const receiptLabels = new Map([
    ['committed', '已写入'], ['duplicate', '内容相同'], ['conflict', '冲突，已跳过'],
    ['invalid', '来源或内容无效'], ['permission_denied', '没有权限'], ['trashed', '已在回收站'],
])
async function transfer(importing) {
    const summary = $('#transferStatus'), receipts = $('#receipts'), input = $('#importPath')
    const path = input.value.trim(), on_conflict = $('#conflict').value, book_id = session.book_id
    if (importing && !path) {
        summary.textContent = '请先填写导出文件路径'
        input.focus()
        return
    }
    if (importing && on_conflict === 'replace' && !confirm('以文件中的内容替换本书有冲突的共享笔记？')) return
    const controls = document.querySelectorAll('#exchange button, #exchange input, #exchange select')
    for (const node of controls) node.disabled = true
    receipts.replaceChildren()
    summary.textContent = importing ? '正在回导…' : '正在导出…'
    try {
        if (!importing) {
            const result = await request('library/export-v2', { book_id, format: 'json' })
            if (result.shared_notes_status === 'none') summary.textContent = '本书暂无共享笔记'
            else if (result.shared_notes_status === 'unauthorized') summary.textContent = '没有导出本书笔记的权限'
            else if (result.shared_notes_status !== 'ok' || !result.path) summary.textContent = '未能导出共享笔记，请检查笔记服务'
            else {
                input.value = result.path
                importIntent = null
                summary.textContent = '已导出 ' + result.shared_count + ' 条共享笔记，路径见上方'
            }
            return
        }
        // Keep the operation id for a retry after a lost reply.
        if (importIntent?.path !== path || importIntent.on_conflict !== on_conflict)
            importIntent = { book_id, path, on_conflict, operation_id: crypto.randomUUID() }
        const result = await request('library/import-shared-file',
            { ...importIntent, attempt_id: crypto.randomUUID() })
        if (!Array.isArray(result.items)) throw Error('未收到回导结果')
        importIntent = null
        summary.textContent = result.items.length
            ? '共 ' + result.items.length + ' 条，写入 ' + result.committed + ' 条'
            : '文件中没有共享笔记'
        for (const item of result.items) {
            const label = receiptLabels.get(item.status) || item.status
            const row = el('li', (item.note_id || '未知笔记') + ' · ' + label)
            if (!['duplicate', 'committed'].includes(item.status)) {
                row.className = 'problem'
                if (item.detail) row.append(' · ' + item.detail)
            }
            receipts.append(row)
        }
        refreshHighlights()
        if (!$('aside').hidden && !pending) await list().catch(report)
    } catch (err) {
        summary.textContent = messages[err.message] || ('操作未完成 · ' + err.message)
    } finally {
        for (const node of controls) node.disabled = false
    }
}

function controls() {
    listen('#prev', 'click', () => turn(-1))
    listen('#next', 'click', () => turn(1))
    listen('#page', 'change', e => show(e.target.valueAsNumber))
    listen('#zoom', 'change', () => show(current.number))
    listen('#spread', 'click', () => {
        spread = !spread
        pressed('#spread', spread)
        return show(current.number)
    })
    listen('#save', 'click', edit)
    listen('#notes', 'click', list)
    listen('#exportJson', 'click', () => transfer(false))
    listen('#importJson', 'click', () => transfer(true))
    listen('#close', 'click', () => closeEditor(false))
    listen('#discard', 'click', () => closeEditor(true))
    listen('#submit', 'click', () => submit())
    listen('#delete', 'click', () => submit(true))
    listen('#mark', 'click', async () => {
        $('#mark').disabled = true
        try { await persist({ add: !bookmarks.includes(current.number - 1) }) }
        finally { $('#mark').disabled = stateDamaged }
    })
    listen('#contents', 'click', () => $('#library').hidden ? sidebar() : hideRail())
    listen('#hide', 'click', hideRail)
    for (const name of ['thumbs', 'outline', 'marks']) {
        listen('#' + name, 'click', () => { tab = name; return sidebar() })
    }
    listen('#find', 'click', () => searchBar($('#search').hidden))
    listen('#endSearch', 'click', () => searchBar(false))
    listen('#up', 'click', () => gotoHit(resultIndex - 1))
    listen('#down', 'click', () => gotoHit(resultIndex + 1))
    listen('#query', 'input', () => {
        clearMatches()
        searchTimer = setTimeout(() => search().catch(report), 240)
    })
    listen('#query', 'keydown', e => {
        if (e.key === 'Enter' && !e.isComposing) {
            e.preventDefault()
            return results.length ? gotoHit(resultIndex + (e.shiftKey ? -1 : 1)) : search()
        }
    })
    const pdfFocusState = {
        mode: 'none', running: false, paused: false, speed: 12, rulerOn: false, immersive: false,
        activeTimers: 0, autoScrollSteps: 0, lastAction: '', navSeq: 0, lastReason: '',
    }
    const pdfTimers = new Set()
    let pdfRulerEl = null
    let pdfImmEl = null
    const pdfTimerCount = () => { pdfFocusState.activeTimers = pdfTimers.size }
    const stopPdfTimers = () => { for (const id of pdfTimers) clearInterval(id); pdfTimers.clear(); pdfTimerCount() }
    const pdfScrollEl = () => {
        const sheets = $('#sheets')
        if (sheets && sheets.parentElement && sheets.parentElement.scrollHeight > sheets.parentElement.clientHeight) return sheets.parentElement
        return document.scrollingElement || document.documentElement
    }
    const pdfTick = () => {
        if (pdfFocusState.mode !== 'autoscroll' || pdfFocusState.paused) return
        pdfFocusState.autoScrollSteps++
        try { pdfScrollEl().scrollTop += Math.max(2, Math.round(pdfFocusState.speed / 3)) } catch (e) {}
    }
    const startPdfTimer = () => {
        stopPdfTimers()
        pdfTimers.add(setInterval(pdfTick, Math.max(60, Math.round(1200 / Math.max(1, pdfFocusState.speed)))))
        pdfTimerCount()
    }
    const pdfSnapshot = () => Object.assign({}, pdfFocusState, { activeTimers: pdfTimers.size })
    function setPdfMode(next) {
        if (!['none', 'ruler', 'autoscroll', 'paragraph', 'rsvp'].includes(next)) return pdfSnapshot()
        stopPdfTimers()
        pdfFocusState.mode = next
        pdfFocusState.paused = false
        pdfFocusState.rulerOn = next === 'ruler'
        pdfFocusState.lastReason = 'enter:' + next
        if (pdfRulerEl) pdfRulerEl.style.display = next === 'ruler' ? 'block' : 'none'
        if (next === 'ruler') {
            if (!pdfRulerEl) {
                pdfRulerEl = document.createElement('div')
                pdfRulerEl.setAttribute('data-ar-ruler', '1')
                pdfRulerEl.style.cssText = 'position:fixed;left:12%;right:12%;top:45%;height:34px;pointer-events:none;background:rgba(19,104,93,.14);border-top:1px solid rgba(19,104,93,.35);border-bottom:1px solid rgba(19,104,93,.35);z-index:40;display:none'
                document.body.appendChild(pdfRulerEl)
            }
            pdfRulerEl.style.display = 'block'
        }
        if (next === 'autoscroll') { pdfFocusState.running = true; startPdfTimer() }
        else pdfFocusState.running = false
        return pdfSnapshot()
    }
    const setPdfImmersive = on => {
        pdfFocusState.immersive = !!on
        document.body.dataset.arImmersive = on ? 'true' : 'false'
        if (!pdfImmEl) {
            pdfImmEl = document.createElement('div')
            pdfImmEl.setAttribute('data-ar-immersive-bar', '1')
            pdfImmEl.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:60;background:rgba(251,249,242,.95);color:#192D2C;border-top:1px solid #D8D3C6;padding:8px 14px;font:12px system-ui;display:none'
            document.body.appendChild(pdfImmEl)
        }
        if (!on) { pdfImmEl.style.display = 'none'; return pdfSnapshot() }
        pdfImmEl.style.display = 'block'
        pdfImmEl.replaceChildren()
        const title = el('span', '第 ' + (current?.number || 1) + ' 页'); title.setAttribute('data-ar-ch-title', '1')
        const prog = el('span', Math.round((current?.number || 1) / Math.max(1, pdf?.numPages || 1) * 100) + '%'); prog.setAttribute('data-ar-progress-text', '1')
        const rem = el('span', '剩余 ' + Math.max(0, 100 - Math.round((current?.number || 1) / Math.max(1, pdf?.numPages || 1) * 100)) + '%'); rem.setAttribute('data-ar-remain-text', '1')
        const clk = el('span', ''); clk.setAttribute('data-ar-clock', '1')
        const bat = el('span', ''); bat.setAttribute('data-ar-battery', '1')
        const exitB = el('button', '退出'); exitB.setAttribute('data-ar-immersive-exit', '1')
        exitB.style.cssText = 'float:right;padding:2px 10px;cursor:pointer'
        exitB.addEventListener('click', () => setPdfImmersive(false))
        title.style.marginRight = '14px'; prog.style.marginRight = '10px'; rem.style.marginRight = '10px'
        pdfImmEl.append(title, prog, rem, clk, bat, exitB)
        return pdfSnapshot()
    }
    const handlePdfFocusAction = action => {
        pdfFocusState.lastAction = action
        pdfFocusState.navSeq++
        if (action === 'toggle_auto_scroll') {
            if (pdfFocusState.mode === 'autoscroll' && !pdfFocusState.paused) { pdfFocusState.paused = true; stopPdfTimers() }
            else setPdfMode('autoscroll')
            return true
        }
        if (action === 'toggle_focus') { setPdfImmersive(!pdfFocusState.immersive); return true }
        if (action === 'toggle_ruler') { setPdfMode(pdfFocusState.mode === 'ruler' ? 'none' : 'ruler'); return true }
        if (action === 'pause_auto') {
            if (pdfFocusState.mode !== 'autoscroll') return true
            if (pdfFocusState.paused) { pdfFocusState.paused = false; startPdfTimer() }
            else { pdfFocusState.paused = true; stopPdfTimers() }
            return true
        }
        return false
    }
    window.__pdfFocus = {
        snapshot: pdfSnapshot, setMode: setPdfMode, setImmersive: setPdfImmersive, setSpeed: n => { pdfFocusState.speed = Math.max(1, Math.min(120, Math.round(Number(n) || 12))); if (pdfFocusState.mode === 'autoscroll' && !pdfFocusState.paused) startPdfTimer(); return pdfSnapshot() },
        pause: () => { pdfFocusState.paused = true; stopPdfTimers(); return pdfSnapshot() },
        resume: () => { if (pdfFocusState.mode === 'autoscroll') { pdfFocusState.paused = false; startPdfTimer() } return pdfSnapshot() },
        handleAction: handlePdfFocusAction,
        get activeTimers() { return pdfTimers.size },
        dispose() { stopPdfTimers(); setPdfImmersive(false); if (pdfRulerEl) pdfRulerEl.remove(); pdfFocusState.disposed = true },
    }
    signal.addEventListener('abort', () => { window.__pdfFocus.dispose() })

    let keyBindingsCache = null
    fetch('/api/reader/keybindings').then(r => r.json()).then(raw => {
        let b = raw
        for (let i = 0; i < 3 && typeof b === 'string'; i++) { try { b = JSON.parse(b) } catch (e) { break } }
        if (b && Array.isArray(b.bindings)) {
            keyBindingsCache = b.bindings.map(x => ({ action: x.action, key: x.key, ctrl: !!x.ctrl, alt: !!x.alt, shift: !!x.shift }))
            window.__pdfBindings = keyBindingsCache
        }
    }).catch(() => {})
    listen(document, 'keydown', e => {
        if (e.isComposing || e.keyCode === 229) return
        if (e.key === 'Escape') {
            if (pdfFocusState.immersive) { e.preventDefault(); return setPdfImmersive(false) }
            if (!$('aside').hidden) return closeEditor(false)
            if (!$('#search').hidden) return searchBar(false)
            if (!$('#library').hidden) return hideRail()
        }
        if (e.target && (e.target.matches('textarea,input,select') || e.target.isContentEditable)) return
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f' && !$('#find').hidden) {
            e.preventDefault()
            return searchBar(true)
        }
        const list = keyBindingsCache || null
        if (list && window.__resolvePdfKey) {
            let act = window.__resolvePdfKey(e, list)
            if (document.body.dataset.dir === 'rtl' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
                if (act === 'next_page') act = 'prev_page'
                else if (act === 'prev_page') act = 'next_page'
            }
            if (act) {
                if (act === 'next_page' || act === 'page_down') { e.preventDefault(); return turn(1) }
                if (act === 'prev_page' || act === 'page_up') { e.preventDefault(); return turn(-1) }
                if (handlePdfFocusAction(act)) { e.preventDefault(); return }
            }
            return
        }
        if (!keyBindingsCache && ['ArrowLeft', 'PageUp', 'ArrowRight', 'PageDown'].includes(e.key)) {
            e.preventDefault()
            return turn(['ArrowLeft', 'PageUp'].includes(e.key) ? -1 : 1)
        }
    })

    // PDF 专注命令轮询与统计心跳（会话撤销 active:false 即销毁并停表）。
    if (sid) {
        let pdfCmdSeq = 0
        const pdfCmdTimer = setInterval(async () => {
            if (signal.aborted) return
            try {
                const r = await fetch('/api/reader/command?session_id=' + encodeURIComponent(sid) + '&after_seq=' + pdfCmdSeq, { signal })
                const raw = await r.json()
                let body = raw
                for (let i = 0; i < 3 && typeof body === 'string'; i++) { try { body = JSON.parse(body) } catch (e) { break } }
                if (!body || signal.aborted) return
                if (body.active === false) { clearInterval(pdfCmdTimer); dispose(); return }
                for (const c of (body.cmds || [])) {
                    if (Number(c.seq) > pdfCmdSeq) pdfCmdSeq = Number(c.seq)
                    let p = c.payload
                    if (typeof p === 'string') { try { p = JSON.parse(p) } catch (e) { p = {} } }
                    if (c.op === 'focus' && p) {
                        const m = p.mode || p.action || ''
                        if (m === 'pause') window.__pdfFocus.pause()
                        else if (m === 'resume') window.__pdfFocus.resume()
                        else if (m === 'speed') window.__pdfFocus.setSpeed(p.speed)
                        else if (m === 'immersive_on') setPdfImmersive(true)
                        else if (m === 'immersive_off') setPdfImmersive(false)
                        else if (m) setPdfMode(m)
                    } else if (c.op === 'goto' && p && p.index != null) {
                        show(Number(p.index) + 1)
                    }
                }
            } catch (e) { /* closing */ }
        }, 500)
        signal.addEventListener('abort', () => clearInterval(pdfCmdTimer))

        let statsSeq = 0
        const sendPdfBeat = async forcedKind => {
            if (signal.aborted && forcedKind !== 'stop') return
            const d = new Date()
            const p2 = n => String(n).padStart(2, '0')
            const day = d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate())
            const mod = ((d.getHours() * 60 + d.getMinutes()) * 60 + d.getSeconds()) * 1000 + d.getMilliseconds()
            const isActive = !forcedKind && document.visibilityState === 'visible' && window.__paneActive !== false && (window.__paneActive === true || document.hasFocus())
            statsSeq++
            try {
                await fetch('/api/reader/stats/event', {
                    method: 'POST', headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        session_id: sid, event_seq: statsSeq, kind: forcedKind || (isActive ? 'tick' : 'hidden'),
                        book_id: session.book_id, day, mod_ms: mod, mono_ms: Math.round(performance.now()),
                    }),
                })
            } catch (e) {}
        }
        void sendPdfBeat('active')
        const pdfStatsTimer = setInterval(() => { void sendPdfBeat() }, 1000)
        signal.addEventListener('abort', () => { clearInterval(pdfStatsTimer); void sendPdfBeat('stop') })
    }
    listen('#hand', 'click', () => {
        const pan = main.classList.toggle('pan')
        pressed('#hand', pan)
        getSelection().removeAllRanges()
        modeHint()
    })
    listen(main, 'pointerdown', e => {
        if (main.classList.contains('pan')) main.setPointerCapture(e.pointerId)
    })
    listen(main, 'pointermove', e => {
        if (main.hasPointerCapture(e.pointerId)) main.scrollBy(-e.movementX, -e.movementY)
    })
    listen(main, 'wheel', e => {
        if (!e.ctrlKey || !e.deltaY) return
        e.preventDefault()
        const zoom = $('#zoom')
        const options = Array.from(zoom.options).slice(2).map(o => +o.value)
        const scale = current.canvas.width / current.page.getViewport({ scale: 1 }).width
        const candidate = e.deltaY < 0 ? options.find(n => n > scale + .01)
            : options.reverse().find(n => n < scale - .01)
        if (candidate) {
            zoom.value = String(candidate)
            return show(current.number)
        }
    })
    listen(document, 'selectionchange', () => {
        selected = proposal()
        window.__pdfSelected = selected || null
        $('#save').disabled = !selected
        for (const id of ['#assist-dict', '#assist-tr', '#assist-tts']) {
            const b = $(id)
            if (b) b.disabled = !selected || !selected.quote
        }
    })
}
const resize = new ResizeObserver(() => {
    const size = main.clientWidth + 'x' + main.clientHeight
    if (observedSize === size) return
    observedSize = size
    if (!ready || !['width', 'fit'].includes($('#zoom').value)) return
    clearTimeout(resizeTimer)
    resizeTimer = setTimeout(() => {
        if (main.getAttribute('aria-busy') !== 'true') show(current.number, false, true).catch(report)
    }, 120)
})
async function lease() {
    const result = await request('reader/session?session_id=' + encodeURIComponent(sid))
    if (!result.found || result.session.engine !== 'pdfjs@6.2.108' || result.session.session_id !== sid)
        throw Error('wrong_session_or_source')
    return { ...result.session, notes_configured: result.notes_configured }
}
async function start() {
    session = await lease()
    pdfjs = await import('../pdf-assets/pdf.min.mjs')
    pdfjs.GlobalWorkerOptions.workerSrc = assets + 'pdf.worker.min.mjs'
    const url = new URL('../pdf/' + sid + '/' + session.book_id + '/file', import.meta.url)
    if (signal.aborted) return
    loading = pdfjs.getDocument({ url: url.href, rangeChunkSize: 1048576, wasmUrl: assets, cMapUrl: assets + 'cmaps/',
        standardFontDataUrl: assets + 'standard_fonts/', iccUrl: assets + 'iccs/',
        isEvalSupported: false, stopAtErrors: true, maxImageSize: 16777216, enableXfa: false })
    loading.onPassword = () => fatal(Error('不支持加密 PDF'))
    pdf = await loading.promise
    labels = await pdf.getPageLabels()
    let page
    try { page = await resume() }
    catch (err) {
        // Preserve the malformed sidecar; a later zoom must not overwrite it.
        stateDamaged = true
        report(err)
    }
    if (signal.aborted) return
    if (page) {
        $('#zoom').value = page.zoom
        spread = page.spread
        pressed('#spread', spread)
    }
    if (innerWidth >= 1100) $('#library').hidden = false
    if (innerWidth >= 1180) $('#search').hidden = false
    controls()
    const requested = Number(new URL(location.href).searchParams.get('page'))
    const direct = Number.isInteger(requested) && requested > 0 && requested <= pdf.numPages
    await show(direct ? requested : (page ? page.page_index + 1 : 1), direct)
    if ($('#find').hidden) $('#search').hidden = true
    clearTimeout(cleanupTimer)
    ready = true
    if (!window.__assistPdf017) {
        installPdfAssist017({
            host: main, sid, bookId: session.book_id, sourceHash: session.source_hash,
            getSelected: () => selected, getVisiblePages: () => visible,
            goToPage: n => jump(n), signal,
            pdfRangeFetch: (op, input) => authority(op, input),
            findPdfRange: (pageIndex, quote, occIdx) => {
                const vp = visible.find(p => p.number - 1 === pageIndex)
                if (!vp || !vp.nodes || !vp.nodes.length) return null
                let full = ''
                const segs = []
                for (const node of vp.nodes) {
                    const d = node.data || ''
                    segs.push({ node, start: full.length, end: full.length + d.length })
                    full += d
                }
                let from = 0, pos = -1
                for (let k = 0; k < (occIdx || 1); k++) {
                    pos = full.indexOf(quote, from)
                    if (pos < 0) return null
                    from = pos + quote.length
                }
                const end = pos + quote.length
                const r = document.createRange()
                let sOk = false
                for (const sg of segs) {
                    if (!sOk && pos >= sg.start && pos <= sg.end) { r.setStart(sg.node, Math.max(0, pos - sg.start)); sOk = true }
                    if (sOk && end <= sg.end && end >= sg.start) { r.setEnd(sg.node, Math.min(sg.node.data.length, end - sg.start)); return r }
                }
                return null
            },
        })
    }
    observedSize = main.clientWidth + 'x' + main.clientHeight
    resize.observe(main)
    heartbeat = setInterval(() => lease().catch(fatal), 45000)
}
function dispose() {
    if (signal.aborted) return
    document.body.dataset.disposed = '1'
    ++epoch
    ++sideEpoch
    ++searchEpoch
    ++notesEpoch
    ++highlightEpoch
    saved.clear()
    ready = false
    clearInterval(heartbeat)
    clearTimeout(searchTimer)
    clearTimeout(resizeTimer)
    clearTimeout(cleanupTimer)
    controller.abort()
    resize.disconnect()
    thumbnailTask?.cancel()
    cancelRender()
    release(visible)
    visible = []
    $('#sheets').replaceChildren()
    $('#rail').replaceChildren()
    CSS.highlights?.clear()
    loading?.destroy().catch(() => {})
    if (sid?.startsWith('pdf-')) {
        fetch('/api/reader/pdf/close', { method: 'POST', keepalive: true,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ session_id: sid }) }).catch(() => {})
    }
}
function fatal(err) {
    if (signal.aborted) return
    report(err)
    $('#problem').textContent = $('footer').textContent
    $('#problem').hidden = false
    $('#library').hidden = $('aside').hidden = $('#search').hidden = true
    for (const el of document.querySelectorAll('header button, header input, header select')) el.disabled = true
    dispose()
}
window.addEventListener('pagehide', dispose, { once: true })
cleanupTimer = setTimeout(() => fatal(Error('装载 PDF 超时，请重新打开')), 8000)
start().catch(fatal)
