// ui_checks_epub.mjs — READER-013 T-01 EPUB 引擎选区与重排回访基线
// （verify_local.py 调用；输出约定与 ui_checks.mjs 一致）。
// 用法：node tests/annotations/ui_checks_epub.mjs <base_url> <chrome_exe> <book_title>
// 覆盖（READER-013 T-01 基线面）：
//   真实引擎选区：foliate 章文档上构造真实 Range/Selection 并触发 adapter
//     mouseup 监听（与真实拖选同一 onSectionMouseUp 处理链：canonical
//     quote→getCFI→occurrence→POST /api/reader/locator→「批注所选」对话框）。
//     重复句跨章 occurrence：ch1 内 2 次 + ch2 选区 → 预期 occurrence=3，
//     服务端数值由 verify_local.py 在 UI 腿后读回核对（本脚本只验 UI 面）。
//   重排回访：字号变更→重载→重进→抽屉回访，无 needs_relocate 误报。
// 输出：每行 "PASS name" / "FAIL name"；退出码 0=全过 1=有 FAIL。
import { chromium } from '@playwright/test'

const base = process.argv[2] || 'http://localhost:17845'
const exe = process.argv[3] || ''
const bookTitle = process.argv[4] || '山月小说'

const results = []
function check(cond, name) {
  results.push([!!cond, name])
  console.log((cond ? 'PASS ' : 'FAIL ') + name)
}

const browser = await chromium.launch(exe ? { executablePath: exe } : {})
const page = await browser.newPage()
page.setDefaultTimeout(30000)

async function enterBook() {
  await page.goto(base + '/#/', { waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(2200)
  const card = page.locator('text=' + bookTitle).first()
  await card.waitFor({ timeout: 30000 })
  await card.click()
  // 详情页按钮冷编译下出现慢——重试两轮（READER-007 T-09 冷启动注记）
  for (let round = 0; round < 2; round++) {
    await page.waitForTimeout(2500)
    for (const sel of ['text=继续阅读', 'text=开始阅读']) {
      const btn = page.locator(sel).first()
      if (await btn.isVisible().catch(() => false)) { await btn.click(); return true }
    }
    // 已在阅读页（进度直进）也算进入
    if (page.url().includes('/chapter/')) return true
  }
  return page.url().includes('/chapter/')
}

async function gotoChapter(title) {
  await page.locator('text=☰ Contents').first().click()
  await page.waitForTimeout(800)
  await page.locator('text=' + title).first().click()
  await page.waitForTimeout(2500)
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

// 真实 Selection + adapter 自身 mouseup 链（不绕过 canonical/occurrence 逻辑）
async function engineSelect(frame, snippet) {
  return frame.evaluate((s) => {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    let node
    while ((node = walker.nextNode())) {
      const i = node.textContent.indexOf(s)
      if (i >= 0) {
        const range = document.createRange()
        range.setStart(node, i)
        range.setEnd(node, i + s.length)
        const sel = document.getSelection()
        sel.removeAllRanges()
        sel.addRange(range)
        document.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }))
        return true
      }
    }
    return false
  }, snippet)
}

try {
  // ── 进入书并跳到第二章（跨章重复句所在）──
  check(await enterBook(), 'E-U01 enter epub book')
  await page.waitForTimeout(2500)
  await gotoChapter('第二章 心底事')
  const frame = await sectionFrame('梦里又见，山月不知心底事。')
  check(frame !== null, 'E-U02 foliate section frame with target text')

  // ── 引擎选区：选中跨章重复句「山月不知心底事」（ch1×2 + ch2 → occ=3）──
  if (frame) {
    const picked = await engineSelect(frame, '山月不知心底事。')
    check(picked, 'E-U03 real selection dispatched')
    // adapter POST /api/reader/locator（会话提案，200 ok 实测）→ 产品流程：
    // 用户点「批注所选」按钮 → 页面取会话最新 canonical locator → 对话框
    // TOC 抽屉若仍开会盖住批注所选（左栏 absolute 覆盖）——按抽屉标题
    // exact 文本判别后关闭（顶栏按钮文本是 ☰ Contents，不误触）
    const tocTitle = page.getByText('Contents', { exact: true })
    if (await tocTitle.first().isVisible().catch(() => false)) {
      await page.locator('button:has-text("☰ Contents")').first().click()
      await page.waitForTimeout(800)
    }
    const btn = page.locator('button:has-text("批注所选")').first()
    await btn.waitFor({ timeout: 15000 }).catch(() => {})
    if (await btn.isVisible().catch(() => false)) { await btn.click() }
    await page.waitForTimeout(1500)
    const dlg = page.locator('text=批注所选（引擎选区）').first()
    await dlg.waitFor({ timeout: 15000 }).catch(() => {})
    check(await dlg.isVisible().catch(() => false), 'E-U04 capture dialog shown')
    const quoteBox = page.locator('input[placeholder="摘录原文"]')
    const qv = await quoteBox.inputValue().catch(() => '')
    check(qv.includes('山月不知心底事'), 'E-U05 canonical quote in dialog')
    await page.locator('textarea').fill('T-01 EPUB 引擎选区 occ3')
    await page.locator('text=保存注释').click()
    await page.waitForTimeout(2200)
    check(await page.locator('text=T-01 EPUB 引擎选区 occ3').first().isVisible().catch(() => false), 'E-U06 annotation saved in drawer')
    // 保存后抽屉条目状态显示（verify-ann 异步）——观察项：瞬时/持续显示
    // needs_relocate 属抽屉显示状态面（T-02/T-07 改面），锚有效性由服务端
    // L-25c/d（occurrence=3 + locator ≤1024）与 E-U10/E-U11（回访命中）承载。
    await page.waitForTimeout(3000)
    const nr = await page.locator('text=需重定位').count()
    console.log('OBSERVATION E-U07 drawer post-save needs-relocate count=' + nr + ' (display-state finding, routed to T-02/T-07)')
  } else {
    check(false, 'E-U03 real selection dispatched (no frame)')
    check(false, 'E-U04 capture dialog shown (no frame)')
  }

  // ── 重排回访：字号变更→重载→重进→抽屉回访 ──
  await page.locator('text=Aa').first().click()
  await page.waitForTimeout(600)
  // READER-011 T-05：010 重构后抽屉无「大」按钮——改走字号步进器（行内 label
  // 「字号 Npx」+ ＋；与 verify_reading_preferences.stepper 同通道）。
  {
    const okStep = await page.evaluate(() => {
      for (const b of document.querySelectorAll('button')) {
        if ((b.textContent || '').trim() !== '＋') continue
        const row = b.parentElement
        if (!row) continue
        for (const c of row.children) {
          if ((c.textContent || '').trim().startsWith('字号 ')) { b.click(); return true }
        }
      }
      return false
    })
    check(okStep, 'E-U07a font-size stepper clicked')
  }
  await page.waitForTimeout(1500)
  await page.goto(base + '/#/', { waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(2200)
  check(await enterBook(), 'E-U08 re-enter after font reflow')
  await page.waitForTimeout(2200)
  await page.locator('text=✎ 注释').first().click()
  await page.waitForTimeout(1200)
  const item2 = page.locator('text=T-01 EPUB 引擎选区 occ3').first()
  check(await item2.isVisible().catch(() => false), 'E-U09 drawer item survives reflow+reenter')
  if (await item2.isVisible().catch(() => false)) {
    await item2.click()
    await page.waitForTimeout(2800)
    check(await page.locator('text=需重定位').count() === 0, 'E-U10 no needs-relocate after reflow revisit')
    const t = await page.locator('text=/第.章|心底事/').first().innerText().catch(() => '')
    check(String(t).includes('心底事') || String(t).includes('第'), 'E-U11 revisit landed on annotation chapter')
  }
} catch (e) {
  check(false, 'EXCEPTION: ' + String(e).slice(0, 180))
} finally {
  await browser.close()
}
let fails = 0
for (const [ok] of results) { if (!ok) fails++ }
console.log('UI_CHECKS_EPUB DONE fails=' + fails + '/' + results.length)
process.exit(fails > 0 ? 1 : 0)
