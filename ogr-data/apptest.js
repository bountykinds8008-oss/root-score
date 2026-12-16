// 出す前の自動チェック（12/16夜、タクゾーさん「出してから壊れてたは許さない」）
// odds.js を本物のブラウザ（Chromium）で、ボートエッジ・インもアウトも・オッズの差の3つの画面として動かし、
// 過去のレース（apptest_races.json）を入れて画面を作らせる。エラーが出たり、買い目が1つも出なかったら失敗にする
// 使い方：node ogr-data/apptest.js   （成功なら「OK」、失敗なら理由を出して終了コード1）
const { chromium } = require('playwright')
const fs = require('fs'), path = require('path')
const JS = fs.readFileSync(path.join(__dirname, '../odds-app/web/odds.js'), 'utf8')
const RACES = JSON.parse(fs.readFileSync(path.join(__dirname, 'apptest_races.json'), 'utf8'))
;(async () => {
  const browser = await chromium.launch()
  let bad = 0
  for (const mode of ['simple', 'inout', 'full']) {
    const page = await browser.newPage({ viewport: { width: 400, height: 900 } })
    const errs = []
    page.on('pageerror', (e) => errs.push(String(e)))
    page.on('console', (m) => { if (m.type() === 'error' && !/Failed to load resource|ERR_/.test(m.text())) errs.push(m.text()) })
    await page.route('**/*', (r) => {
      const u = r.request().url()
      if (u.startsWith('https://www.boatrace.jp/owpc/pc/race/index')) return r.fulfill({ status: 200, contentType: 'text/html', body: '<html><body></body></html>' })
      return r.fulfill({ status: 404, body: '' })
    })
    await page.addInitScript((m) => { if (m !== 'full') window.Android = new Proxy({ mode: () => m }, { get: (t, k) => t[k] || (() => '') }) }, mode)
    await page.goto('https://www.boatrace.jp/owpc/pc/race/index')
    await page.addScriptTag({ content: JS })
    await page.waitForFunction(() => window.__ogr && window.__ogr.T, null, { timeout: 10000 })
    const r = await page.evaluate((RACES) => {
      const { st, paint, T } = window.__ogr
      const now = Date.now()
      st.schedule = RACES.map((x, i) => ({ jcd: x.jcd, rno: x.rno, venue: '試験' + x.jcd, deadline: '00:00', dl: now + (20 + i * 3) * 1000 }))
      RACES.forEach((x, i) => {
        const r = st.schedule[i], gaps = T.computeGaps(x.ex, x.qu, x.tri, x.trio)
        const boats = {}; for (const [b, v] of Object.entries(x.b || {})) boats[b] = { c: v.c, m2: v.m2 }
        gaps.forEach((g) => T.judge(g, boats))
        st.results[T.keyOf(r)] = { gaps, boats, at: now, odds: { exacta: x.ex, trifecta: x.tri, trio: x.trio } }
        if (i % 2 === 0) st.final[T.keyOf(r)] = now
      })
      st.targets = st.schedule
      paint()
      // 候補→確定で倍率の変化（▼）が出るか：最初のレースを候補で一度描き、倍率を2割下げて確定にする
      const ix = Math.max(0, st.schedule.findIndex((r) => T.ticketsOf({ gs: T.hotOf(st.results[T.keyOf(r)]), r }).length)); st.schedule[ix].dl = now + 21000   // 買い目のあるレースを画面の上に
      const k0 = T.keyOf(st.schedule[ix]); delete st.final[k0]; paint()
      st.results[k0].gaps.forEach((g) => { g.odds = Math.round(g.odds * 0.8 * 10) / 10 }); st.final[k0] = now; paint()
      // 金額の倍率×10が効くか
      const k5 = T.keyOf(st.schedule[ix]); const one = T.ticketsOf({ gs: T.hotOf(st.results[k5]), r: st.schedule[ix] }).map((t) => t.stake)
      const b10 = document.querySelector('[data-act="mult"][data-v="10"]'); if (b10) b10.click()
      const ten = T.ticketsOf({ gs: T.hotOf(st.results[k5]), r: st.schedule[ix] }).map((t) => t.stake)
      const multOk = !b10 || (one.length > 0 && one.every((v, i) => ten[i] === v * 10))
      const b1 = document.querySelector('[data-act="mult"][data-v="1"]'); if (b1) b1.click()
      // 1日の予算（1万円）：S・Aだけ、S 700円・A 200円になるか
      const bb = document.querySelector('[data-act="budget"][data-v="10000"]'); let budOk = true
      if (bb) {
        bb.click()
        const all = st.schedule.flatMap((r) => T.ticketsOf({ gs: T.hotOf(st.results[T.keyOf(r)]), r }))
        budOk = all.length > 0 && all.every((t) => (t.tier === 'S' && t.stake === 700) || (t.tier === 'A' && t.stake === 200))
        document.querySelector('[data-act="budget"][data-v="0"]').click()
      }
      const txt = document.body.innerText
      const plans = RACES.map((x) => T.inoutPlan({ exacta: x.ex, trifecta: x.tri, trio: x.trio })).filter((p) => p && p.list)
      const tickets = st.schedule.map((r) => T.ticketsOf({ gs: T.hotOf(st.results[T.keyOf(r)]), r })).filter((t) => t.length)
      return { budOk, multOk, down: (txt.match(/▼\d+%/g) || []).length, ioShown: (txt.match(/買う候補|買う（確定）/g) || []).length, buy: (txt.match(/買う/g) || []).length, len: txt.length, plans: plans.length, tickets: tickets.length, stakes: tickets.flat().map((t) => t.stake), ver: (txt.match(/v\d+\.\d+/) || [''])[0] }
    }, RACES)
    await page.screenshot({ path: path.join(process.env.APPTEST_OUT || '/tmp', `apptest-${mode}.png`) })
    const ok = !errs.length && r.len > 200 && (mode === 'full' || r.buy > 0) && (mode !== 'inout' || (r.plans > 0 && r.ioShown > 0)) && (mode !== 'simple' || (r.tickets > 0 && r.down > 0 && r.multOk && r.budOk)) && r.stakes.every((s) => s >= 100 && s % 100 === 0)
    console.log(`${ok ? 'OK ' : 'NG '} ${mode}: 画面の「買う」${r.buy}・買い目のあるレース${r.tickets}・インもアウトもの買いレース${r.plans}・▼${r.down}・倍率${r.multOk}・予算${r.budOk}・${r.ver}${errs.length ? '・エラー: ' + errs.slice(0, 3).join(' / ') : ''}`)
    if (!ok) bad++
    await page.close()
  }
  await browser.close()
  console.log(bad ? `NG（${bad}画面）` : 'OK')
  process.exit(bad ? 1 : 0)
})()
