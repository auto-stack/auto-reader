// fp_t08_driver.mjs — READER-013 T-08 驻留 UI 驱动（verify_featurepack_host.py 的
// UI 执行臂；stdin 单行 JSON 命令 → 单行 JSON 应答，与 auto-ui-tool 的 framed
// stdio 同族，进程常驻使 Playwright/CDP 连接跨命令复用）。
//
// 两种模式（argv[2]）：
//   vue   — Playwright chromium → vite 前端（READER-013 vue 轨正式 UI）。
//   vmcdp — Playwright connectOverCDP → 原生窗口内 doc-surface WebView2
//           （native-host.html；WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS 注入
//           --remote-debugging-port 后即此通道）。引擎选区派发用。
//
// 命令（JSON: {id, cmd, ...args}）：
//   共通：ping / close
//   vue：goto_shelf、enter_book(title)、goto_chapter(title)、engine_select(snippet)、
//        click_button(label)、click_text(label)、fill_input(placeholder, value)、
//        fill_textarea_last(value)、dialog_visible(text)、input_value(placeholder)、
//        text_count(text)、visible(text)、page_url
//   vmcdp：engine_select(snippet)、frames_with(snippet)
// 应答：{id, ok, result|error}；引擎选区命令与 ui_checks_epub 的 engineSelect
// 同一 JS 形态（真实 Range/Selection + adapter mouseup 链——不绕过产品逻辑）。
import { chromium } from '@playwright/test'
import { createInterface } from 'node:readline'

const mode = process.argv[2] || 'vue'
const target = process.argv[3] || 'http://localhost:17846'
let browser = null
let page = null

async function ensureVuePage() {
  if (mode === 'vmcdp') {
    throw new Error('vue-only command in vmcdp mode')
  }
  if (!browser) {
    const exe = process.env.PW_CHROMIUM || ''
    browser = await chromium.launch(exe ? { executablePath: exe } : {})
    page = await browser.newPage()
    page.setDefaultTimeout(30000)
  }
  return page
}

async function engineSelectInFrame(frame, snippet, occ) {
  return frame.evaluate(({ s, n }) => {
    // occurrence 感知选区：跨文本节点收集全部匹配位，选第 n 处（1 基）——
    // 与 adapter 的 occurrence 计数同语义（重复句「第 N 处」判别）。
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    let node
    let count = 0
    while ((node = walker.nextNode())) {
      const text = node.textContent
      let i = text.indexOf(s)
      while (i >= 0) {
        count++
        if (count === n) {
          const range = document.createRange()
          range.setStart(node, i)
          range.setEnd(node, i + s.length)
          const sel = document.getSelection()
          sel.removeAllRanges()
          sel.addRange(range)
          document.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }))
          return true
        }
        i = text.indexOf(s, i + 1)
      }
    }
    return false
  }, { s: snippet, n: occ || 1 })
}

async function sectionFrame(snippet) {
  for (let round = 0; round < 3; round++) {
    for (const f of page.frames()) {
      const hit = await f.evaluate((s) => {
        return !!(document.body && document.body.innerText && document.body.innerText.includes(s))
      }, snippet).catch(() => false)
      if (hit) return f
    }
    await page.waitForTimeout(1200)
  }
  return null
}

const handlers = {
  ping: async () => 'pong',
  close: async () => { await browser?.close().catch(() => {}); process.exit(0) },

  // ── vue 模式 ──
  goto_shelf: async () => {
    const p = await ensureVuePage()
    await p.goto(target + '/#/', { waitUntil: 'domcontentloaded' })
    await p.waitForTimeout(2200)
    return p.url()
  },
  enter_book: async (a) => {
    const p = await ensureVuePage()
    const card = p.locator('text=' + a.title).first()
    await card.waitFor({ timeout: 30000 })
    await card.click()
    let entered = false
    for (let round = 0; round < 2 && !entered; round++) {
      await p.waitForTimeout(2500)
      for (const sel of ['text=继续阅读', 'text=开始阅读']) {
        const b = p.locator(sel).first()
        if (await b.isVisible().catch(() => false)) { await b.click(); entered = true; break }
      }
      if (!entered && p.url().includes('/chapter/')) entered = true
    }
    await p.waitForTimeout(4000)
    return entered || p.url().includes('/chapter/')
  },
  goto_chapter: async (a) => {
    const p = await ensureVuePage()
    await p.locator('text=☰ Contents').first().click()
    await p.waitForTimeout(800)
    await p.locator('text=' + a.title).first().click()
    await p.waitForTimeout(2500)
    // T-01 同款遮挡修复：选章后目录抽屉仍开会盖住批注所选——按标题文本
    // 判别后关闭（顶栏按钮是 ☰ Contents，不误触目录内标题）
    const tocTitle = p.getByText('Contents', { exact: true })
    if (await tocTitle.first().isVisible().catch(() => false)) {
      await p.locator('button:has-text("☰ Contents")').first().click()
      await p.waitForTimeout(800)
    }
    return true
  },
  engine_select: async (a) => {
    if (mode === 'vmcdp') {
      await ensureCdp()
      const ctx = browser.contexts()[0]
      for (const pg of ctx.pages()) {
        for (const f of pg.frames()) {
          const hit = await engineSelectInFrame(f, a.snippet, a.occ).catch(() => false)
          if (hit) return { frame: f.url().slice(0, 60) }
        }
      }
      return { hit: false }
    }
    const p = await ensureVuePage()
    const frame = await sectionFrame(a.snippet)
    if (!frame) return { hit: false }
    const picked = await engineSelectInFrame(frame, a.snippet, a.occ)
    return { hit: picked }
  },
  frames_with: async (a) => {
    const ctx = browser.contexts()[0]
    const out = []
    for (const pg of ctx.pages()) {
      for (const f of pg.frames()) {
        const hit = await f.evaluate((s) => {
          return !!(document.body && document.body.innerText && document.body.innerText.includes(s))
        }, a.snippet).catch(() => false)
        if (hit) out.push(f.url().slice(0, 70))
      }
    }
    return out
  },
  click_button: async (a) => {
    const p = await ensureVuePage()
    const b = p.locator('button:has-text("' + a.label + '")').nth(a.idx || 0)
    await b.waitFor({ timeout: 15000 }).catch(() => {})
    if (!(await b.isVisible().catch(() => false))) return false
    await b.click()
    return true
  },
  click_text: async (a) => {
    const p = await ensureVuePage()
    const t = p.locator('text=' + a.label).nth(a.idx || 0)
    await t.waitFor({ timeout: 15000 }).catch(() => {})
    if (!(await t.isVisible().catch(() => false))) return false
    await t.click()
    return true
  },
  button_count: async (a) => {
    const p = await ensureVuePage()
    return p.locator('button:has-text("' + a.label + '")').count()
  },
  fill_input: async (a) => {
    const p = await ensureVuePage()
    const box = p.locator('input[placeholder="' + a.placeholder + '"]').first()
    await box.waitFor({ timeout: 15000 }).catch(() => {})
    if (!(await box.isVisible().catch(() => false))) return false
    await box.fill(a.value)
    return true
  },
  fill_textarea_last: async (a) => {
    const p = await ensureVuePage()
    const boxes = p.locator('textarea')
    const n = await boxes.count()
    if (n === 0) return false
    await boxes.nth(n - 1).fill(a.value)
    return true
  },
  fill_textarea_placeholder: async (a) => {
    const p = await ensureVuePage()
    const box = p.locator('textarea[placeholder="' + a.placeholder + '"]').nth(a.idx || 0)
    await box.waitFor({ timeout: 15000 }).catch(() => {})
    if (!(await box.isVisible().catch(() => false))) return false
    await box.fill(a.value)
    return true
  },
  textarea_value: async (a) => {
    const p = await ensureVuePage()
    const box = p.locator('textarea[placeholder="' + a.placeholder + '"]').nth(a.idx || 0)
    return box.inputValue().catch(() => '')
  },
  text_content_re: async (a) => {
    const p = await ensureVuePage()
    const el = p.locator('text=/' + a.pattern + '/').first()
    return el.innerText().catch(() => '')
  },
  dialog_visible: async (a) => {
    const p = await ensureVuePage()
    return p.locator('text=' + a.text).first().isVisible().catch(() => false)
  },
  input_value: async (a) => {
    const p = await ensureVuePage()
    const box = p.locator('input[placeholder="' + a.placeholder + '"]').first()
    return box.inputValue().catch(() => '')
  },
  text_count: async (a) => {
    const p = await ensureVuePage()
    return p.locator('text=' + a.text).count()
  },
  visible: async (a) => {
    const p = await ensureVuePage()
    return p.locator('text=' + a.text).first().isVisible().catch(() => false)
  },
  visible_re: async (a) => {
    const p = await ensureVuePage()
    return p.locator('text=/' + a.pattern + '/').first().isVisible().catch(() => false)
  },
  page_url: async () => (await ensureVuePage()).url(),
  page_eval: async (a) => {
    const p = await ensureVuePage()
    return await p.evaluate(new Function('return (' + a.expr + ')')())
  },
}

const rl = createInterface({ input: process.stdin, terminal: false })
rl.on('line', async (line) => {
  if (!line.trim()) return
  let msg = null
  try { msg = JSON.parse(line) } catch { return }
  const fn = handlers[msg.cmd]
  if (!fn) {
    process.stdout.write(JSON.stringify({ id: msg.id, ok: false, error: 'unknown cmd: ' + msg.cmd }) + '\n')
    return
  }
  try {
    const r = await fn(msg)
    process.stdout.write(JSON.stringify({ id: msg.id, ok: true, result: r }) + '\n')
  } catch (e) {
    process.stdout.write(JSON.stringify({ id: msg.id, ok: false, error: String(e).slice(0, 300) }) + '\n')
  }
})
rl.on('close', async () => { await browser?.close().catch(() => {}); process.exit(0) })

// 模式启动：vue 首命令时惰性建页；vmcdp 惰性连接 CDP——WebView2 在进书后
// 才挂载，启动即连会 ECONNREFUSED 且顶层 await 拒绝会杀死进程（T-08 vm
// run2-5 实测），故启动失败不致命，engine_select 命令期经 ensureCdp 重试。
async function ensureCdp() {
  if (browser) return browser
  const deadline = Date.now() + 180000
  let last = ''
  while (Date.now() < deadline) {
    try {
      browser = await chromium.connectOverCDP(target)
      return browser
    } catch (e) {
      last = String(e).slice(0, 80)
    }
    await new Promise(r => setTimeout(r, 2000))
  }
  throw new Error('CDP not reachable in 180s: ' + last)
}
if (mode === 'vmcdp') {
  await ensureCdp().catch(() => {})
}
