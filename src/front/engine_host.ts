// The original Vue renderer exposes the declared id directly. In the
// checked renderer we enqueue before returning from Init. Time out stale requests without delaying Init.
export async function mountProductEngine(
  sessionId: string,
  bookId: string,
  sourceHash: string,
): Promise<string> {
  if (!sessionId || !bookId || !sourceHash) return 'invalid-session'
  const request = { sessionId, bookId, sourceHash }
  const id = sessionId.startsWith('pdf-') ? 'pdf-engine-host' : 'epub-engine-host'
  const existing = document.getElementById(id)
  if (existing && !existing.hasAttribute('data-auto-doc-lifecycle')) return attach(existing, request)
  pending.set(sessionId, request)
  window.setTimeout(() => {
    if (pending.get(sessionId) !== request) return
    const legacy = document.getElementById(id)
    if (legacy && !legacy.hasAttribute('data-auto-doc-lifecycle')) {
      void attach(legacy, request)
      return
    }
    pending.delete(sessionId)
    if (sessionId.startsWith('pdf-')) closePdf(sessionId)
    console.error('Reader: document surface did not mount')
  }, 1200)
  return 'ok'
}

// Vue only. A checked route publishes its DOM after Init returns. Bind the
// adapter to the session in the surface URL, never the last opened book.
type RequestInfoForBook = { sessionId: string; bookId: string; sourceHash: string }
type ReaderSurface = { dispose: () => void }
const pending = new Map<string, RequestInfoForBook>()
const active = new Map<Element, ReaderSurface>()
const dualUrls = new Map<string, string>()

export async function mountDualSurface(anchorSessionId: string, dualUrl: string): Promise<string> {
  if (!anchorSessionId || !dualUrl) return 'invalid-dual'
  dualUrls.set(anchorSessionId, dualUrl)
  const request: RequestInfoForBook = { sessionId: anchorSessionId, bookId: '', sourceHash: '' }
  const findHost = () => document.getElementById('dual-engine-host') || document.getElementById('epub-engine-host') || document.getElementById('pdf-engine-host')
  const existing = findHost()
  if (existing && !existing.hasAttribute('data-auto-doc-lifecycle')) return attach(existing, request, dualUrl)
  pending.set(anchorSessionId, request)
  window.setTimeout(() => {
    if (pending.get(anchorSessionId) !== request) return
    const legacy = findHost()
    if (legacy && !legacy.hasAttribute('data-auto-doc-lifecycle')) {
      void attach(legacy, request, dualUrl)
      return
    }
    pending.delete(anchorSessionId)
  }, 1500)
  return 'ok'
}

function release(host: Element) {
  const surface = active.get(host)
  if (!surface) return
  active.delete(host)
  surface.dispose()
}

function closePdf(sessionId: string) {
  void fetch('/api/reader/pdf/close', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId }), keepalive: true,
  }).catch(() => { /* offline or exiting: the process-local lease also expires */ })
}

async function attach(host: Element, request: RequestInfoForBook, surfaceUrl?: string) {
  const { sessionId, bookId, sourceHash } = request
  pending.delete(sessionId)
  release(host)
  const pdf = sessionId.startsWith('pdf-')
  let disposed = false
  let view: { close?: () => void } | undefined
  let timer: number | undefined
  const dualUrl = dualUrls.get(sessionId) || (surfaceUrl && surfaceUrl.includes('dual-host.html') ? surfaceUrl : '')
  const cleanup = () => {
    if (disposed) return
    disposed = true
    if (pdf) closePdf(sessionId)
    if (dualUrl) {
      try {
        const u = new URL(dualUrl, location.href)
        for (const k of ['p1_sid', 'p2_sid']) {
          const sid = u.searchParams.get(k)
          if (sid) fetch('/api/reader/pane/close', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session_id: sid }), keepalive: true }).catch(() => {})
        }
      } catch { /* malformed url */ }
      dualUrls.delete(sessionId)
    }
    if (timer !== undefined) window.clearInterval(timer)
    view?.close?.()
    host.replaceChildren()
  }
  active.set(host, { dispose: cleanup })
  try {
    if (dualUrl) {
      const frame = document.createElement('iframe')
      frame.title = '双书对照表面'
      frame.setAttribute('data-dual-frame', '1')
      frame.style.cssText = 'width:100%;height:100%;min-height:480px;border:0;display:block'
      frame.src = dualUrl
      host.replaceChildren(frame)
      return 'ok'
    }
    if (pdf) {
      const frame = document.createElement('iframe')
      frame.title = 'PDF 阅读器'
      frame.style.cssText = 'width:100%;height:100%;min-height:360px;border:0;display:block'
      frame.src = '/api/reader/asset/pdf-host.html?session=' + encodeURIComponent(sessionId)
      const page = surfaceUrl ? new URL(surfaceUrl, location.href).searchParams.get('page') :
        location.hash.match(/\/chapter\/([1-9]\d*)$/)?.[1]
      if (page && /^[1-9]\d*$/.test(page)) frame.src += '&page=' + page
      host.replaceChildren(frame)
      return 'ok'
    }
    const adapterUrl = '/api/reader/asset/engine-adapter.js'
    const adapter = await import(/* @vite-ignore */ adapterUrl)
    if (disposed) return 'closed'
    const mounted = await adapter.mountProbe({
      host, documentUrl: '/api/reader/document/' + encodeURIComponent(bookId) + '/file',
      locatorUrl: '/api/reader/locator', commandUrl: '/api/reader/command',
      sessionId, bookId, sourceHash,
      onStatus: (message: string) => {
        if (!disposed) host.setAttribute('data-reader-engine-status', message)
      },
    })
    view = mounted.view
    timer = mounted.cmdTimer
    if (disposed) {
      if (timer !== undefined) window.clearInterval(timer)
      view?.close?.()
      return 'closed'
    }
    return 'ok'
  } catch (error) {
    if (!disposed) {
      host.setAttribute('data-reader-engine-status', 'error')
      host.textContent = '正文装载失败，请返回书架后重试。'
    }
    return 'error:' + String(error)
  }
}

document.addEventListener('auto-doc-surface-mounted', event => {
  const host = event.target
  if (!(host instanceof Element)) return
  const value = (event as CustomEvent).detail?.url
  if (!value) return
  const id = new URL(value, location.href).searchParams.get('session')
  const request = id && pending.get(id)
  if (request) void attach(host, request, value)
})
document.addEventListener('auto-doc-surface-unmounted', event => {
  if (event.target instanceof Element) release(event.target)
})
window.addEventListener('pagehide', event => {
  if (!event.persisted) for (const host of active.keys()) release(host)
})
