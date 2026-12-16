const { chromium } = require('playwright'); const fs = require('fs')
const JS = fs.readFileSync('odds-app/web/odds.js', 'utf8')
;(async () => {
  const b = await chromium.launch()
  for (const mode of ['simple', 'inout', 'full']) {
    const p = await b.newPage()
    await p.route('**/*', (r) => r.request().url().startsWith('https://www.boatrace.jp/owpc/pc/race/index') ? r.fulfill({ status: 200, contentType: 'text/html', body: '<html><body></body></html>' }) : r.fulfill({ status: 404, body: '' }))
    await p.addInitScript((m) => { window.__vib = 0; navigator.vibrate = () => { window.__vib++; return true }; if (m !== 'full') window.Android = new Proxy({ mode: () => m }, { get: (t, k) => t[k] || (() => '') }) }, mode)
    await p.goto('https://www.boatrace.jp/owpc/pc/race/index'); await p.addScriptTag({ content: JS })
    await p.waitForFunction(() => window.__ogr && window.__ogr.ring)
    const v = await p.evaluate(() => { window.__ogr.ring(); return window.__vib })
    console.log(mode, 'バイブ', v ? '鳴る' : '鳴らない'); await p.close()
  }
  await b.close()
})()
