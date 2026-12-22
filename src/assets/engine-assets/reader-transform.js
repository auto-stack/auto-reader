// reader-transform.js — READER-015 显示层文字变体与原文区间映射（T-02）。
// 原则：只改渲染文档中 Text.data（不改元素树/节点身份），跳过 rt/script/style/code；
// 持久原文串 + UTF-16 偏移映射表并存，批注/引文/CFI 在同步窗口内用原文偏移计算，
// 计算完 finally 恢复显示文本。边界歧义具名拒绝，绝不把显示字串写成原文。

const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'RT', 'RP', 'CODE', 'PRE', 'KBD', 'SAMP'])

// Align orig -> disp. Boundaries outside replaced chunks and chunk edges are
// exact; interior offsets inside length-changing replaced chunks are ambiguous.
export function buildOffsetMap(orig, disp) {
    const n = disp.length
    const m = disp.length
    const map = new Int32Array(n + 1)
    const ambig = new Uint8Array(n + 1)
    let i = 0, j = 0
    while (j < n) {
        if (i < m && orig[i] === disp[j]) {
            map[j] = i
            ambig[j] = 0
            i++; j++
            continue
        }
        // Find smallest di + dj alignment with next matching char within window 16.
        let bestDi = -1, bestDj = -1, bestScore = 1e9
        const lim = Math.min(m, i + 17)
        for (let di = 0; i + di < lim; di++) {
            for (let dj = 0; j + dj <= n && dj <= 16; dj++) {
                if (di === 0 && dj === 0) continue
                if (i + di < m && j + dj < n && orig[i + di] === disp[j + dj]) {
                    const score = di + dj + Math.abs(di - dj) * 2
                    if (score < bestScore) { bestScore = score; bestDi = di; bestDj = dj }
                }
            }
        }
        if (bestDi < 0) { bestDi = m - i; bestDj = n - j }
        // Interior of replaced span j .. j + bestDj is ambiguous.
        const endOrig = i + bestDi
        const endDisp = j + bestDj
        map[j] = i
        ambig[j] = 0
        for (let k = 1; k < bestDj; k++) {
            const ratio = bestDj > 1 ? k / bestDj : 0
            map[j + k] = i + Math.round(bestDi * ratio)
            ambig[j + k] = (bestDi !== bestDj) ? 1 : 0
        }
        if (endDisp > j) {
            map[endDisp] = endOrig
            ambig[endDisp] = 0
        }
        i = endOrig
        j = endDisp
        if (i > m) i = m
        if (j > n) j = n
        if (i === m && j < n) {
            for (let k = j; k < n; k++) { map[k] = m; ambig[k] = 1 }
            map[n] = m; ambig[n] = 0
            break
        }
        if (j === n && i < m) {
            map[n] = i
            break
        }
    }
    map[n] = m
    ambig[n] = 0
    return { map, ambig }
}

let openccPromise = null
async function loadOpenCC() {
    if (!openccPromise) {
        const url = new URL('./opencc-full.esm.js', import.meta.url).href
        openccPromise = import(url).then(mod => {
            const api = mod.default || mod
            return api
        })
    }
    return openccPromise
}

export function createDisplayTransform(opts) {
    const { getContents, onStatus } = opts
    const customMap = typeof opts.mapText === 'function' ? opts.mapText : null
    const say = m => { try { if (onStatus) onStatus(m) } catch (e) { /* noop */ } }
    const records = new Map()
    let variant = 'none'
    let converter = null
    let generation = 0

    function skipNode(node) {
        let el = node.parentElement
        if (!el) return true
        while (el) {
            const tag = (el.tagName || '').toUpperCase()
            if (SKIP_TAGS.has(tag) || el.hasAttribute?.('data-ar-no-transform')) return true
            el = el.parentElement
        }
        return false
    }

    async function ensureConverter(v) {
        if (customMap) { converter = customMap; return customMap }
        if (v === 'none') { converter = null; return null }
        const opencc = await loadOpenCC()
        if (v === 's2t') converter = opencc.Converter({ from: 'cn', to: 't' })
        else if (v === 't2s') converter = opencc.Converter({ from: 't', to: 'cn' })
        else converter = null
        return converter
    }

    function restoreRecords() {
        for (const [node, rec] of records) {
            try { if (node.isConnected && node.data !== rec.orig) node.data = rec.orig } catch (e) { /* detached */ }
        }
    }

    function applyToDoc(doc) {
        if (!doc || !doc.body) return 0
        const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT, {
            acceptNode: node => {
                if (!node.data || !node.data.trim() || skipNode(node)) return NodeFilter.FILTER_REJECT
                return NodeFilter.FILTER_ACCEPT
            },
        })
        const nodes = []
        let cur
        while ((cur = walker.nextNode())) nodes.push(cur)
        let count = 0
        for (const node of nodes) {
            let rec = records.get(node)
            if (rec && node.data !== rec.disp) {
                // Node changed outside our own display write; re-baseline original.
                rec = null
                records.delete(node)
            }
            if (variant === 'none') {
                if (rec) {
                    try { node.data = rec.orig } catch (e) { /* noop */ }
                    records.delete(node)
                }
                continue
            }
            if (!converter) continue
            const origText = rec ? rec.orig : node.data
            const disp = converter(origText)
            if (!rec) {
                const m = buildOffsetMap(origText, disp)
                rec = { node, orig: origText, disp, map: m.map, ambig: m.ambig }
                records.set(node, rec)
            }
            if (node.data !== disp) {
                try { node.data = disp; count++ } catch (e) { records.delete(node) }
            }
        }
        return count
    }

    async function apply(nextVariant) {
        const v = nextVariant || 'none'
        if (!['none', 's2t', 't2s'].includes(v)) return { ok: false, error: 'bad_variant', variant }
        const g = ++generation
        // Restore current text before switching variant so converter always sees original.
        restoreRecords()
        for (const node of Array.from(records.keys())) records.delete(node)
        variant = v
        if (v === 'none') {
            converter = null
            return { ok: true, variant: 'none', nodes: 0 }
        }
        await ensureConverter(v)
        if (g !== generation) return { ok: false, stale: true, variant }
        let touched = 0
        for (const c of getContents()) touched += applyToDoc(c.doc)
        say('display variant applied: ' + v + ' nodes=' + records.size)
        return { ok: true, variant: v, nodes: records.size, touched }
    }

    function refreshContents() {
        if (variant !== 'none' && converter) {
            for (const c of getContents()) applyToDoc(c.doc)
        }
    }

    function mapBoundary(container, offset) {
        if (!container) return { ambiguous: true }
        if (container.nodeType === 3) {
            const rec = records.get(container)
            if (!rec) return { node: container, offset, ambiguous: false }
            const off = Math.max(0, Math.min(container.data.length, offset))
            return { node: container, offset: rec.map[off], ambiguous: !!rec.ambig[off] }
        }
        // Element container: resolve boundary via adjacent text node if transformed.
        const kids = container.childNodes
        if (offset < kids.length && kids[offset] && kids[offset].nodeType === 3) {
            return mapBoundary(kids[offset], 0)
        }
        if (offset > 0 && kids[offset - 1] && kids[offset - 1].nodeType === 3) {
            const prev = kids[offset - 1]
            return mapBoundary(prev, prev.data.length)
        }
        return { node: container, offset, ambiguous: false, elementBoundary: true }
    }

    function withOriginalRange(range, fn) {
        if (!range) return { ok: false, reason: 'no_range', message: '未选择原文' }
        const s = mapBoundary(range.startContainer, range.startOffset)
        const e = mapBoundary(range.endContainer, range.endOffset)
        if (s.ambiguous || e.ambiguous) {
            const message = '选区落在显示变换边界，请重新选择完整词句'
            say(message)
            return { ok: false, reason: 'ambiguous_mapping', message }
        }
        // Save exact current display values, set originals on connected tracked nodes.
        const saved = []
        for (const [node, rec] of records) {
            try {
                if (node.isConnected) { saved.push([node, node.data]); node.data = rec.orig }
            } catch (err) { /* detached node */ }
        }
        try {
            const doc = range.commonAncestorContainer.ownerDocument || range.startContainer.ownerDocument
            const r = doc.createRange()
            r.setStart(s.node, Math.min(s.node.nodeType === 3 ? s.node.data.length : s.node.childNodes.length, s.offset))
            r.setEnd(e.node, Math.min(e.node.nodeType === 3 ? e.node.data.length : e.node.childNodes.length, e.offset))
            if (r.collapsed || (r.toString() || '') === '') {
                return { ok: false, reason: 'ambiguous_mapping', message: '选区仅覆盖显示插入内容，请重新选择原文词句' }
            }
            const result = fn(r, doc)
            return { ok: true, ...(result || {}) }
        } catch (err) {
            return { ok: false, reason: 'range_error', message: String(err) }
        } finally {
            for (const [node, disp] of saved) {
                try { if (node.isConnected) node.data = disp } catch (err) { /* detached */ }
            }
        }
    }

    function dispose() {
        generation++
        restoreRecords()
        records.clear()
        converter = null
        variant = 'none'
    }

    return {
        apply, refreshContents, withOriginalRange, dispose,
        get variant() { return variant },
        get trackedNodes() { return records.size },
    }
}
