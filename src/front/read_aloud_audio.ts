export function playAssistAudioUrl(url: string): string {
  try {
    const w = window as unknown as { __assistAudioPlayer?: HTMLAudioElement }
    let a = w.__assistAudioPlayer
    if (!a) {
      a = new Audio()
      w.__assistAudioPlayer = a
    }
    a.pause()
    a.src = url
    a.play().catch(() => { /* caller checks paused / error */ })
    return 'started'
  } catch (e) {
    return 'error:' + String(e)
  }
}
