const fs = require('fs');
const path = require('path');
const [root, output] = process.argv.slice(2);
const { chromium } = require(require.resolve('@playwright/test', { paths: [path.join(root, 'tests')] }));
(async () => {
  const config = JSON.parse(fs.readFileSync(path.join(output, 'live.json'), 'utf8'));
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  try {
    await page.goto(`http://localhost:${config.front}/`, { waitUntil: 'networkidle' });
    await page.getByText('xiaoshuo', { exact: true }).first().waitFor({ timeout: 30000 });
    await page.goto(`http://localhost:${config.front}/book/${config.book_id}/chapter/1`, { waitUntil: 'networkidle' });
    await page.getByText('山月不知心底事，水风空落眼前花。', { exact: true }).first().waitFor({ timeout: 30000 });
    await page.screenshot({ path: path.join(output, 'reading.png'), fullPage: false });
    if (errors.length) throw new Error(errors.join('\n'));
    fs.writeFileSync(path.join(output, 'browser.json'), JSON.stringify({ result: 'PASS', errors, url: page.url() }, null, 2));
    console.log('PASS real Vue shelf and reading page');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
