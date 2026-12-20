// engine-adapter.js — READER-007 产品引擎 adapter（T-03 固化，消费 /api/reader/*）。
// 挂载点：正式 reading_page 的 doc-surface 引擎表面（VM 原生 WebView2 / vue 轨
// 宿主容器）。引擎：foliate-js fork@3d794195（应用自有受管资产同源装载）。
// 回传：选区 → 真实 DOM range → view.getCFI → 产品消息 v1 → 页面 fetch 通道
// → .at 消费 handler（身份由消费端对受管原文核验，不信任引擎自述）。
// 与 029 探针 adapter 同构；所有服务 URL 经 opts 注入（asset/document/locator
// 均走正式 /api/reader/*），无硬编码 probe 路径。

import { makeBook } from './foliate-view.js'
import { Overlayer } from './foliate-overlayer.js'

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

const sectionTextCache = new Map()

async function canonicalSectionText(book, index) {
    if (sectionTextCache.has(index)) return sectionTextCache.get(index)
    const s = book.sections[index]
    let text = ''
    try {
        const doc = await s.createDocument()
        text = canonicalTextOfDoc(doc)
    } catch (e) { text = '' }
    sectionTextCache.set(index, text)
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

    say('fetching document bytes…')
    const apiRoot = new URL(locatorUrl, location.href).pathname.replace(/\/api\/reader\/locator$/, '')
    const resp = await fetch(documentUrl)
    if (!resp.ok) throw new Error('document fetch failed: ' + resp.status)
    const blob = await resp.blob()
    const file = new File([blob], 'product.epub', { type: 'application/epub+zip' })

    say('makeBook (foliate-js)…')
    const book = await makeBook(file)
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
    window.__reader = { view, book, engine: ENGINE_REVISION, events: [], loadMs, fpHighlights, redrawHighlights }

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
        const k = e.key
        if (k !== 'ArrowRight' && k !== 'ArrowLeft'
            && k !== 'PageDown' && k !== 'PageUp') return
        if (keyTargetIsInput(e)) return
        if (e.isComposing) return
        e.preventDefault()
        if (k === 'ArrowRight' || k === 'PageDown') view.renderer.next()
        else view.renderer.prev()
        say('keyboard turn: ' + k)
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
    const sbEnsure = () => {
        if (selbar.el && selbar.el.isConnected) return selbar.el
        const bar = document.createElement('div')
        bar.setAttribute('data-reader-selbar', '1')
        bar.style.cssText = 'position:absolute;z-index:70;display:none;gap:4px;align-items:center;'
            + 'padding:4px;border-radius:8px;background:rgba(28,30,38,.96);box-shadow:0 4px 16px rgba(0,0,0,.28);'
            + 'font:12px/1 system-ui,sans-serif;user-select:none;'
        bar.innerHTML = [
            '<button data-sb-act="copy" title="复制">复制</button>',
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
    const showSelBar = (range, quote, cfi) => {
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
            selbar.cur = { quote: quote, cfi: cfi }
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

    const onSectionMouseUp = async (index, doc) => {
        const sel = doc.getSelection()
        if (!sel || sel.isCollapsed || sel.rangeCount === 0) return
        const range = sel.getRangeAt(0)
        // T-06 canonical quote：跨块按块边界 "\n" 拼接（与服务器章缓存正文
        // 逐字对齐——录入环服务器核对，DOM textContent 形态不一致即拒绝）。
        let quote = ''
        try {
            quote = canonicalQuoteOfRange(doc, range)
        } catch (e) {
            // 全章级选区/异常形态回退 DOM 文本（回传面活性优先——服务端
            // 录入环会具名拒绝超限/不一致，事件面照常可观测）
            try { quote = (range.toString() || '').trim() } catch (e2) { quote = '' }
        }
        if (!quote || quote.length < 2) return
        let cfi = ''
        try { cfi = view.getCFI(index, range) } catch (e) { cfi = '' }
        // occurrence = 全书 spine 序非重叠位次（v2 契约）：前序章 canonical
        // 计数 + 本章内选区前缀计数 + 1。章 canonical 文本按章缓存（重排
        // 不变），避免 12k 块章每次选区重扫。
        let occ = 1
        try {
            // 选区起始块在块行序列中的序号（按元素身份匹配——选区首块）
            const sc = range.startContainer
            const scEl = sc.nodeType === 3 ? sc.parentElement : sc
            const startBlkEl = nearestBlock(sc) || scEl
            const walkIdx = (el, acc) => {
                for (const child of el.children) {
                    if (isBlockLeaf(child)) { acc.push(child); continue }
                    walkIdx(child, acc)
                }
            }
            const leafEls = []
            if (doc.body) walkIdx(doc.body, leafEls)
            const startBlk = leafEls.indexOf(startBlkEl)
            let before = 0
            for (let i = 0; i < index; i++) {
                const t2 = await canonicalSectionText(book, i)
                before += countNonOverlapping(t2, quote)
            }
            const curText = await canonicalSectionText(book, index)
            if (startBlk >= 0 && curText) {
                let prefix = ''
                const leafTexts = curText.split('\n')
                for (let i = 0; i < startBlk && i < leafTexts.length; i++) {
                    prefix += leafTexts[i] + '\n'
                }
                occ = before + countNonOverlapping(prefix, quote) + 1
            } else {
                occ = before + countNonOverlapping(curText, quote)
            }
        } catch (e) { occ = 1 }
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
        if (posted) showSelBar(range, quote, cfi)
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
            const s = doc.getSelection()
            if (!s || s.isCollapsed || s.rangeCount === 0) { hideSelBar(); return }
            clearTimeout(doc.__selT)
            doc.__selT = setTimeout(() => { onSectionMouseUp(index, doc) }, 400)
        })
        doc.addEventListener('mouseup', () => { onSectionMouseUp(index, doc) })
        doc.addEventListener('keydown', onKey)
        // READER-010 T-04：引擎面图片点击 → image_open 事件（章节内 img 序）。
        // 页面据 (resource_index, img_index) 映射本章受管图库打开查看浮层；
        // 映射失配由页面诚实提示（不假开）。
        doc.addEventListener('click', (ev) => {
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
    }

    view.addEventListener('load', ({ detail }) => {
        const { doc, index } = detail
        window.__reader.sectionIndex = index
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
    const viewer = { open: false, imgs: [], pos: 0, pct: 0, el: null }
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
        viewer.imgs = imgs
        viewer.pos = Math.min(Math.max(0, imgIndex), imgs.length - 1)
        viewer.open = true
        ov.style.display = 'flex'
        show()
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
        else view.renderer.setAttribute('max-inline-size', '640px')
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
        css += 'html { --ar-font-size: ' + fs + 'px; --ar-font-weight: ' + fw + '; } '
        css += 'html, body { font-size: ' + fs + 'px !important; -webkit-text-size-adjust: none; text-size-adjust: none; font-weight: ' + fw + '; } '
        css += ':where(html) { font-family: ' + fam + (p.override_font ? ' !important' : '') + '; } '
        css += 'html body { ' + (p.override_font ? 'font-family: ' + fam + ' !important;' : '') + ' } '
        if (p.override_font) {
            css += 'body *:not(pre, code, kbd):not(pre *):not(code *):not(kbd *) { font-family: revert !important; } '
            const minfs = Number(p.min_font_size != null ? p.min_font_size : 0)
            if (minfs > 0) {
                css += 'p, li, div, dd { font-size: max(1rem, ' + minfs + 'px) !important; } '
            }
        }
        // 段落（×10 缩约字段还原；override_layout 才 !important——出版方排版尊重开关）
        const lh = Number(p.line_height != null ? p.line_height : 16) / 10
        const pm = Number(p.para_margin != null ? p.para_margin : 10) / 10
        const ti = Number(p.text_indent != null ? p.text_indent : 0) / 10
        const ls = Number(p.letter_spacing != null ? p.letter_spacing : 0)
        const ws = Number(p.word_spacing != null ? p.word_spacing : 0)
        const align = (p.justify === false) ? 'start' : 'justify'
        const hy = p.hyphenation ? 'auto' : 'manual'
        const imp = p.override_layout ? ' !important' : ''
        css += 'html { --default-text-align: ' + align + '; } '
        css += 'html, body { text-align: var(--default-text-align); } '
        css += 'p, blockquote, dd, li { line-height: ' + lh + imp + '; word-spacing: ' + ws + 'px' + imp
            + '; letter-spacing: ' + ls + 'px' + imp + '; text-indent: ' + ti + 'em' + imp
            + '; -webkit-hyphens: ' + hy + imp + '; hyphens: ' + hy + imp + '; } '
        css += 'p { margin-top: ' + pm + 'em' + imp + '; margin-bottom: ' + pm + 'em' + imp + '; } '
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
    const applyPrefs = p => {
        try { view.renderer.setStyles(prefsCss(p)) } catch (e) { say('prefs css error: ' + e) }
        const attrs = prefsAttrs(p)
        for (const k of Object.keys(attrs)) {
            try { view.renderer.setAttribute(k, attrs[k]) } catch (e) { say('prefs attr ' + k + ' error: ' + e) }
        }
        try {
            if (p.flow === 'scrolled') view.renderer.setAttribute('flow', 'scrolled')
            else if (p.flow === 'paged') view.renderer.removeAttribute('flow')
        } catch (e) { say('prefs flow error: ' + e) }
        appliedPrefs = { ...(appliedPrefs || {}), ...p }
        window.__reader.appliedPrefs = appliedPrefs
        say('prefs applied: ' + JSON.stringify(p))
    }
    window.__reader.appliedPrefs = null

    const execCmd = async c => {
        const { op, payload } = c
        try {
            if (op === 'goto') {
                const index = Number(payload.index)
                if (Number.isInteger(index) && index >= 0 && index < book.sections.length) {
                    await view.goTo({ index })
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
    const cmdTimer = setInterval(pollCommands, 1200)
    window.__reader.cmdTimer = cmdTimer
    return { view, book, loadMs, cmdTimer }
}
