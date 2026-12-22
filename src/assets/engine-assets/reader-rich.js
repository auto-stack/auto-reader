// reader-rich.js — READER-015 复杂正文内容与目录（T-02）。
// 宽表隔离浮层、代码高亮（同文本不变）、受限数学（失败显示原式）+ 原生 MathML、
// 脚注浮窗（关闭焦点回引用）、三级目录抽屉（层级 + 当前章 aria-current）。

const CODE_CSS = '.token.comment,.token.prolog,.token.cdata{color:#6a737d}.token.punctuation{color:#24292e}.token.property,.token.tag,.token.constant,.token.symbol{color:#005cc5}.token.number{color:#005cc5}.token.string,.token.char,.token.attr-value{color:#22863a}.token.keyword,.token.control-flow{color:#d73a49}.token.function,.token.class-name{color:#6f42c1}pre code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}math{font-size:1.1em}'

let prismPromise = null
function loadPrism() {
    if (!prismPromise) prismPromise = import(new URL('./prism-reader.esm.js', import.meta.url).href)
    return prismPromise
}
let katexPromise = null
function loadKatex() {
    if (!katexPromise) katexPromise = import(new URL('./katex-reader.esm.js', import.meta.url).href).then(m => m.default || m)
    return katexPromise
}

function sanitizeSpans(fragment) {
    // Only <span class="token ..."> survives; unwrap everything else, strip other attrs.
    let again = true
    while (again) {
        again = false
        for (const el of Array.from(fragment.querySelectorAll('*'))) {
            if (el.tagName !== 'SPAN') {
                while (el.firstChild) el.parentNode.insertBefore(el.firstChild, el)
                el.remove()
                again = true
                break
            }
            const cls = el.getAttribute('class') || ''
            for (const attr of Array.from(el.attributes)) {
                if (attr.name !== 'class') el.removeAttribute(attr.name)
            }
            if (!/^token(?: [a-zA-Z0-9-]+)*$/.test(cls)) {
                if (!cls.startsWith('token')) {
                    while (el.firstChild) el.parentNode.insertBefore(el.firstChild, el)
                    el.remove()
                    again = true
                    break
                }
                el.setAttribute('class', 'token')
            }
        }
    }
}

function tableTSV(tbl) {
    const lines = []
    for (const tr of tbl.querySelectorAll('tr')) {
        const cells = Array.from(tr.querySelectorAll('th,td')).map(c => (c.textContent || '').trim())
        if (cells.length) lines.push(cells.join('\t'))
    }
    return lines.join('\n')
}

export function setupRichContent(ctx) {
    const { host, view, book, getContents, onStatus } = ctx
    const say = m => { try { if (onStatus) onStatus(m) } catch (e) { /* noop */ } }
    const assetBase = new URL('./', import.meta.url).href
    const subscribed = new WeakSet()
    let currentSection = 0
    const state = {
        tableOpen: false, footnoteOpen: false, tocOpen: false,
        lastCopyText: '', tableCols: 0, footnoteText: '', codeBlocks: 0, mathRendered: 0, mathErrors: 0,
    }
    let lastTableReturn = null
    let lastFnReturn = null
    let lastTocReturn = null
    let readyPromise = Promise.resolve()

    function overlayBox(attr, label) {
        const ov = document.createElement('div')
        ov.setAttribute(attr, '1')
        ov.setAttribute('role', 'dialog')
        ov.setAttribute('aria-label', label)
        ov.style.cssText = 'position:absolute;left:6%;right:6%;top:10%;max-height:80%;z-index:75;background:#FBF9F2;color:#192D2C;border:1px solid #BFCBC4;border-radius:10px;box-shadow:0 12px 34px rgba(0,0,0,.22);padding:14px;display:none;flex-direction:column;font:14px/1.6 system-ui,"Microsoft YaHei",sans-serif;overflow:auto;'
        host.appendChild(ov)
        return ov
    }

    let tableOv = null
    let fnOv = null
    let tocOv = null
    let tocBtn = null

    function ensureButtons() {
        if (!tocBtn || !tocBtn.isConnected) {
            tocBtn = document.createElement('button')
            tocBtn.setAttribute('data-ar-toc-btn', '1')
            tocBtn.textContent = '目录层级'
            tocBtn.title = '打开分级目录（Esc 关闭）'
            tocBtn.style.cssText = 'position:absolute;left:6px;top:6px;z-index:42;padding:3px 8px;font-size:12px;line-height:1.4;border:1px solid rgba(19,104,93,.35);border-radius:6px;background:rgba(251,249,242,.88);color:#13685D;cursor:pointer;opacity:.82;'
            tocBtn.addEventListener('click', ev => { ev.stopPropagation(); openToc() })
            host.appendChild(tocBtn)
        }
    }

    function closeTable(restoreFocus = true) {
        if (tableOv) tableOv.style.display = 'none'
        state.tableOpen = false
        if (restoreFocus && lastTableReturn) {
            try { lastTableReturn.focus({ preventScroll: true }) } catch (e) { /* noop */ }
        }
    }

    function openTableFor(tbl) {
        if (!tbl) return false
        closeTable(false)
        if (!tableOv || !tableOv.isConnected) {
            tableOv = overlayBox('data-ar-table-modal', '宽表浏览')
        }
        lastTableReturn = tbl
        if (!tbl.hasAttribute('tabindex')) tbl.setAttribute('tabindex', '-1')
        tableOv.style.display = 'flex'
        tableOv.replaceChildren()
        const bar = document.createElement('div')
        bar.style.cssText = 'display:flex;gap:8px;align-items:center;margin-bottom:10px;flex-wrap:wrap'
        const mk = (attr, text) => { const b = document.createElement('button'); b.setAttribute(attr, '1'); b.textContent = text; b.style.cssText = 'padding:5px 12px;border:1px solid #C9D6CE;border-radius:6px;background:#FBF9F2;cursor:pointer'; bar.appendChild(b); return b }
        const closeB = mk('data-ar-table-close', '关闭')
        const endB = mk('data-ar-table-right', '滚到末列')
        const copyB = mk('data-ar-table-copy', '复制表格')
        const status = document.createElement('span')
        status.setAttribute('data-ar-table-status', '1')
        status.style.cssText = 'color:#5A726C;font-size:12px'
        bar.appendChild(status)
        const sc = document.createElement('div')
        sc.setAttribute('data-ar-table-scroll', '1')
        sc.style.cssText = 'overflow:auto;max-width:100%;border:1px solid #DDD7CA;border-radius:6px;max-height:calc(80vh - 120px);'
        const clone = tbl.cloneNode(true)
        clone.querySelectorAll('script,style').forEach(x => x.remove())
        clone.querySelectorAll('*').forEach(el => {
            el.removeAttribute('id')
            for (const a of Array.from(el.attributes)) if (/^on/i.test(a.name)) el.removeAttribute(a.name)
            el.style.whiteSpace = 'nowrap'
        })
        clone.style.width = 'max-content'
        clone.style.minWidth = '1100px'
        clone.style.borderCollapse = 'collapse'
        sc.appendChild(clone)
        tableOv.append(bar, sc)
        const rows = clone.querySelectorAll('tr')
        const cols = rows.length ? rows[0].querySelectorAll('th,td').length : 0
        state.tableCols = cols
        closeTableBtnBind(closeB, endB, copyB, sc, clone, status)
        state.tableOpen = true
        closeB.focus()
        say('table modal open cols=' + cols)
        return true
    }

    function closeTableBtnBind(closeB, endB, copyB, sc, clone, status) {
        closeB.addEventListener('click', () => closeTable(true))
        endB.addEventListener('click', () => { sc.scrollLeft = sc.scrollWidth; status.textContent = '已定位到末列' })
        copyB.addEventListener('click', async () => {
            const t = tableTSV(clone)
            state.lastCopyText = t
            try {
                if (navigator.clipboard && navigator.clipboard.writeText) await navigator.clipboard.writeText(t)
            } catch (e) { /* fallback content already recorded */ }
            status.textContent = '已复制 ' + t.split('\n').length + ' 行'
            say('table copied rows=' + t.split('\n').length)
        })
    }

    function closeFootnote(restoreFocus = true) {
        if (fnOv) fnOv.style.display = 'none'
        state.footnoteOpen = false
        if (restoreFocus && lastFnReturn) {
            try { lastFnReturn.focus({ preventScroll: true }) } catch (e) { /* noop */ }
        }
    }

    function openFootnoteFor(doc, link, aside) {
        closeFootnote(false)
        if (!fnOv || !fnOv.isConnected) fnOv = overlayBox('data-ar-footnote-popup', '脚注')
        lastFnReturn = link
        if (!link.hasAttribute('tabindex')) link.setAttribute('tabindex', '-1')
        fnOv.replaceChildren()
        fnOv.style.display = 'block'
        const head = document.createElement('div')
        head.style.cssText = 'display:flex;justify-content:space-between;align-items:center;margin-bottom:6px'
        const title = document.createElement('b')
        title.textContent = '脚注'
        const closeB = document.createElement('button')
        closeB.setAttribute('data-ar-fn-close', '1')
        closeB.textContent = '关闭并返回'
        closeB.style.cssText = 'padding:4px 10px;border:1px solid #C9D6CE;border-radius:6px;background:#FBF9F2;cursor:pointer'
        closeB.addEventListener('click', () => closeFootnote(true))
        head.append(title, closeB)
        const body = document.createElement('div')
        body.setAttribute('data-ar-fn-body', '1')
        body.textContent = (aside.textContent || '').trim()
        fnOv.append(head, body)
        const t = body.textContent
        state.footnoteText = t
        state.footnoteOpen = true
        closeB.focus()
        say('footnote popup len=' + t.length)
        return t
    }

    function closeToc(restoreFocus = true) {
        if (tocOv) tocOv.style.display = 'none'
        state.tocOpen = false
        if (restoreFocus && lastTocReturn) {
            try { lastTocReturn.focus({ preventScroll: true }) } catch (e) { /* noop */ }
        }
    }

    function sectionForHref(href) {
        if (!href) return -1
        const clean = String(href).split('#')[0]
        for (let i = 0; i < (book.sections || []).length; i++) {
            const s = book.sections[i]
            const id = s.id || s.href || s.url || ''
            if (clean && id && (String(id).endsWith(clean) || clean.endsWith(String(id).split('/').pop()))) return i
        }
        return -1
    }

    function collectToc(items, depth, out) {
        for (const it of items || []) {
            const href = it.href || ''
            out.push({ label: String(it.label || '').trim(), href, depth, sectionIndex: sectionForHref(href) })
            if (Array.isArray(it.subitems) && it.subitems.length) collectToc(it.subitems, depth + 1, out)
        }
        return out
    }

    function openToc() {
        ensureButtons()
        lastTocReturn = tocBtn
        if (!tocOv || !tocOv.isConnected) tocOv = overlayBox('data-ar-toc-drawer', '章节目录层级')
        const flat = []
        const buildTree = (items) => (items || []).map(it => ({
            label: String(it.label || '').trim(), href: it.href || '',
            children: buildTree(Array.isArray(it.subitems) ? it.subitems : []),
        }))
        const numberDepth = (nodes, d) => {
            for (const n of nodes) { n.depth = d; n.sectionIndex = sectionForHref(n.href); flat.push(n); numberDepth(n.children, d + 1) }
        }
        const roots = buildTree(book.toc || [])
        numberDepth(roots, 1)
        const renderUl = (nodes, level) => {
            const ul = document.createElement('ol')
            ul.setAttribute('data-toc-level', String(level))
            ul.style.cssText = 'margin:4px 0 4px ' + (level === 1 ? 0 : 18) + 'px;padding:0;list-style:none'
            for (const n of nodes) {
                const li = document.createElement('li')
                li.style.cssText = 'margin:3px 0'
                const b = document.createElement('button')
                b.setAttribute('data-toc-item', '1')
                b.setAttribute('data-toc-depth', String(n.depth))
                if (n.sectionIndex === currentSection) b.setAttribute('aria-current', 'location')
                b.textContent = n.label
                b.style.cssText = 'border:0;background:none;text-align:left;padding:4px 8px;cursor:pointer;font:' + (n.depth === 1 ? '600 14px' : '13px') + ' system-ui;color:' + (n.sectionIndex === currentSection ? '#13685D' : '#192D2C')
                b.addEventListener('click', () => {
                    closeToc(false)
                    try { view.goTo(n.href || n.sectionIndex) } catch (e) { view.goTo(n.sectionIndex) }
                })
                li.appendChild(b)
                if (n.children.length) li.appendChild(renderUl(n.children, level + 1))
                ul.appendChild(li)
            }
            return ul
        }
        tocOv.replaceChildren()
        tocOv.style.display = 'block'
        const bar = document.createElement('div')
        bar.style.cssText = 'display:flex;justify-content:space-between;align-items:center;margin-bottom:8px'
        const h = document.createElement('b'); h.textContent = '目录'
        const closeB = document.createElement('button')
        closeB.setAttribute('data-ar-toc-close', '1'); closeB.textContent = '关闭'
        closeB.style.cssText = 'padding:4px 10px;border:1px solid #C9D6CE;border-radius:6px;background:#FBF9F2;cursor:pointer'
        closeB.addEventListener('click', () => closeToc(true))
        bar.append(h, closeB)
        tocOv.append(bar, renderUl(roots, 1))
        const maxDepth = flat.reduce((m, e) => Math.max(m, e.depth), 0)
        tocOv.setAttribute('data-toc-max-depth', String(maxDepth))
        tocBtn.setAttribute('aria-expanded', 'true')
        state.tocOpen = true
        closeB.focus()
        say('toc drawer depth=' + maxDepth + ' items=' + flat.length)
        return { maxDepth, items: flat.map(f => ({ label: f.label, depth: f.depth, sectionIndex: f.sectionIndex })) }
    }

    async function highlightCode(doc) {
        const pres = Array.from(doc.querySelectorAll('pre'))
        const targets = []
        for (const pre of pres) {
            const code = pre.querySelector('code') || (pre.tagName.toLowerCase() === 'pre' ? pre : null)
            if (code && code.dataset.arPrism !== '1') targets.push(code)
        }
        if (!targets.length) return 0
        let mod
        try { mod = await loadPrism() } catch (e) { say('prism load failed: ' + e); return 0 }
        let done = 0
        for (const code of targets) {
            if (!code.isConnected || code.dataset.arPrism === '1') continue
            const before = code.textContent || ''
            const cls = code.getAttribute('class') || ''
            const m = cls.match(/language-([a-zA-Z0-9-]+)/)
            const lang = m ? m[1].toLowerCase() : 'plain'
            let html = ''
            try { html = mod.highlight(before, lang) } catch (e) { html = '' }
            if (!html) { code.dataset.arPrism = 'plain'; continue }
            const tpl = doc.createElement('template')
            tpl.innerHTML = html
            sanitizeSpans(tpl.content)
            if (tpl.content.textContent !== before) {
                code.textContent = before
                code.dataset.arPrism = 'fallback'
                continue
            }
            code.replaceChildren(tpl.content)
            code.dataset.arPrism = '1'
            done++
        }
        state.codeBlocks += done
        return done
    }

    async function renderMath(doc) {
        const els = Array.from(doc.querySelectorAll('[data-tex]')).filter(e => !e.getAttribute('data-ar-math-done'))
        if (!els.length) return { rendered: 0, errors: 0 }
        let katex
        try { katex = await loadKatex() } catch (e) { say('katex load failed: ' + e); return { rendered: 0, errors: 0 } }
        let rendered = 0, errors = 0
        for (const el of els) {
            if (!el.isConnected) continue
            const tex = el.getAttribute('data-tex') || ''
            const holder = doc.createElement('div')
            try {
                katex.render(tex, holder, { throwOnError: true, displayMode: false, output: 'htmlAndMathml', strict: false })
                el.replaceChildren(...Array.from(holder.childNodes))
                el.setAttribute('data-ar-math-rendered', '1')
                el.setAttribute('data-ar-math-done', '1')
                rendered++
            } catch (e) {
                // Show original formula verbatim on failure.
                el.textContent = tex
                el.setAttribute('data-ar-math-error', '1')
                el.setAttribute('data-ar-math-done', 'error')
                errors++
            }
        }
        state.mathRendered += rendered
        state.mathErrors += errors
        return { rendered, errors }
    }

    function ensureAssets(doc) {
        if (!doc || !doc.head || doc.querySelector('link[data-ar-katex]')) return
        const link = doc.createElement('link')
        link.setAttribute('rel', 'stylesheet')
        link.setAttribute('data-ar-katex', '1')
        link.setAttribute('href', assetBase + 'katex.min.css')
        doc.head.appendChild(link)
        const st = doc.createElement('style')
        st.setAttribute('data-ar-rich-style', '1')
        st.textContent = CODE_CSS
        doc.head.appendChild(st)
    }

    function attachSection(index, doc) {
        if (!doc || subscribed.has(doc)) return
        subscribed.add(doc)
        ensureAssets(doc)
        const jobs = Promise.all([highlightCode(doc), renderMath(doc)]).then(([cb, m]) => ({ index, code: cb, math: m })).catch(e => ({ index, error: String(e) }))
        readyPromise = Promise.all([readyPromise, jobs]).then(() => undefined)
        doc.addEventListener('click', ev => {
            const el = ev.target && ev.target.closest ? ev.target : null
            if (!el) return
            const a = el.closest ? el.closest('a') : null
            if (a) {
                const href = a.getAttribute('href') || ''
                const isNoteRef = a.getAttribute('epub:type') === 'noteref' || (href.startsWith('#') && (() => {
                    try { const t = doc.getElementById(href.slice(1)); return !!t && (t.tagName.toLowerCase() === 'aside' || t.getAttribute('epub:type') === 'footnote') } catch (e) { return false }
                })())
                if (isNoteRef) {
                    ev.preventDefault(); ev.stopPropagation()
                    const id = href.startsWith('#') ? href.slice(1) : ''
                    const aside = id ? doc.getElementById(id) : null
                    if (aside) openFootnoteFor(doc, a, aside)
                    return
                }
            }
            const tbl = el.closest ? el.closest('table') : null
            if (tbl && (!doc.getSelection || doc.getSelection().isCollapsed)) {
                // Do not hijack clicks on links/buttons inside table.
                if (!a && !el.closest('button')) {
                    ev.preventDefault()
                    openTableFor(tbl)
                }
            }
        })
        doc.addEventListener('keydown', ev => {
            if (ev.key === 'Escape') {
                if (state.footnoteOpen) { ev.preventDefault(); closeFootnote(true) }
                else if (state.tableOpen) { ev.preventDefault(); closeTable(true) }
                else if (state.tocOpen) { ev.preventDefault(); closeToc(true) }
            }
        })
    }

    window.addEventListener('keydown', ev => {
        if (ev.key !== 'Escape') return
        if (state.footnoteOpen) closeFootnote(true)
        else if (state.tableOpen) closeTable(true)
        else if (state.tocOpen) closeToc(true)
    })

    for (const c of getContents()) attachSection(c.index, c.doc)
    ensureButtons()

    return {
        attachSection,
        openTableAt: (idx, tableIdx = 0) => {
            for (const c of getContents()) if (c.index === idx) return openTableFor(c.doc.querySelectorAll('table')[tableIdx])
            return false
        },
        openFootnoteAt: (idx, id) => {
            for (const c of getContents()) if (c.index === idx) {
                const link = Array.from(c.doc.querySelectorAll('a')).find(a => (a.getAttribute('href') || '') === '#' + id)
                const aside = c.doc.getElementById(id)
                if (link && aside) return openFootnoteFor(c.doc, link, aside)
            }
            return false
        },
        openToc, closeToc, closeTable, closeFootnote,
        setCurrentSection: n => { currentSection = n },
        get ready() { return readyPromise },
        state,
        dispose() {
            closeTable(false); closeFootnote(false); closeToc(false)
            for (const ov of [tableOv, fnOv, tocOv, tocBtn]) { try { if (ov) ov.remove() } catch (e) { /* noop */ } }
        },
    }
}
