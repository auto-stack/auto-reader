export function captureNextKeyCombo(): Promise<string> {
  return new Promise(resolve => {
    let done = false
    const finish = (payload: { key: string; ctrl: boolean; alt: boolean; shift: boolean }) => {
      if (done) return
      done = true
      window.removeEventListener('keydown', onKey, true)
      resolve(JSON.stringify(payload))
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.isComposing || e.keyCode === 229) return
      if (['Shift', 'Control', 'Alt', 'Meta'].includes(e.key)) return
      e.preventDefault()
      e.stopPropagation()
      finish({ key: e.key, ctrl: e.ctrlKey, alt: e.altKey, shift: e.shiftKey })
    }
    window.addEventListener('keydown', onKey, true)
    window.setTimeout(() => finish({ key: '', ctrl: false, alt: false, shift: false }), 15000)
  })
}

export function shelfSessionGet(key: string): string {
  try { return sessionStorage.getItem(key) || '' } catch { return '' }
}

export function shelfSessionSet(key: string, value: string): string {
  try { sessionStorage.setItem(key, value) } catch { /* private mode */ }
  return 'ok'
}

export function systemThemeMode(): string {
  try {
    const w = window as unknown as { __AUTO_UI_THEME__?: string }
    if (w.__AUTO_UI_THEME__ === 'dark') return 'dark'
    if (typeof window.matchMedia === 'function' && window.matchMedia('(prefers-color-scheme: dark)').matches) return 'dark'
  } catch { /* ignore */ }
  return 'light'
}
