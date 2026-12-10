// オッズの差 (Odds Gap Radar) — boatrace.jp 上で動くチェック画面
// アプリ（Android）が起動時にこのファイルを読み込んで、公式サイトの画面の上で動かします。
(async () => {
  if (location.hostname !== 'www.boatrace.jp') return
  if (window.__ogr) return
  window.__ogr = true

  const VERSION = '3.0'
  const SHARE_URL = 'https://github.com/bountykinds8008-oss/root-score/releases/latest/download/odds-app.apk'
  const BASE = '/owpc/pc/race'
  const SCAN_FROM_MIN = 0.5
  const SCAN_TO_MIN = 6
  const INTERVAL_SEC = 60
  const MAX_ODDS = 150
  const VENUES = {
    '01': '桐生', '02': '戸田', '03': '江戸川', '04': '平和島', '05': '多摩川', '06': '浜名湖',
    '07': '蒲郡', '08': '常滑', '09': '津', '10': '三国', '11': 'びわこ', '12': '住之江',
    '13': '尼崎', '14': '鳴門', '15': '丸亀', '16': '児島', '17': '宮島', '18': '徳山',
    '19': '下関', '20': '若松', '21': '芦屋', '22': '福岡', '23': '唐津', '24': '大村',
  }

  // ---------- 設定（端末に保存） ----------
  const DEF = { th: 1.15, type: 'all', sound: true, tab: 'odds' }
  let S = { ...DEF }
  try { S = { ...DEF, ...JSON.parse(localStorage.getItem('ogr_settings') || '{}') } } catch (e) {}
  const save = () => { try { localStorage.setItem('ogr_settings', JSON.stringify(S)) } catch (e) {} }

  // ---------- 読み取り ----------
  const strip = (s) => s.replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').replace(/\s+/g, '').trim()
  const num = (s) => {
    const t = String(s).replace(/,/g, '')
    if (!/^\d+(\.\d+)?$/.test(t)) return null
    const n = parseFloat(t)
    return n > 0 ? n : null
  }
  function tables(html) {
    const out = []
    const re = /class="table1"/g
    let m
    while ((m = re.exec(html))) {
      const rest = html.slice(m.index)
      const end = rest.indexOf('</table>')
      const block = end > 0 ? rest.slice(0, end) : rest
      const tb = block.indexOf('<tbody')
      if (tb < 0) continue
      const rows = []
      for (const r of block.slice(tb).matchAll(/<tr[^>]*>([\s\S]*?)<\/tr>/g)) {
        const cells = [...r[1].matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)].map((c) => strip(c[1]))
        if (cells.length) rows.push(cells)
      }
      out.push(rows)
    }
    return out
  }
  function updateTime(html) {
    const a = html.match(/tab4_refreshText[^>]*>([\s\S]*?)<\/p>/)
    if (a) return strip(a[1]).replace('オッズ更新時間', '')
    const b = html.match(/tab4_time[^>]*>([\s\S]*?)<\/p>/)
    return b ? strip(b[1]) : ''
  }
  function parse2(html) {
    const t = tables(html)
    const exacta = {}, quinella = {}
    if (t.length < 2) return { exacta, quinella }
    const fill = (rows, isQ) => {
      for (const row of rows) {
        if (row.length < 12) continue
        for (let c = 0; c < 6; c++) {
          const b2 = num(row[2 * c]), o = num(row[2 * c + 1])
          if (!b2 || !o) continue
          if (isQ) { if (c + 1 < b2) quinella[`${c + 1}=${b2}`] = o }
          else exacta[`${c + 1}-${b2}`] = o
        }
      }
    }
    fill(t[t.length - 2], false)
    fill(t[t.length - 1], true)
    return { exacta, quinella }
  }
  function parse3(html, ordered) {
    const t = tables(html)
    const out = {}
    if (!t.length) return out
    const cur = [null, null, null, null, null, null]
    for (const row of t[t.length - 1]) {
      const triple = row.length >= 18
      if (!triple && row.length < 12) continue
      for (let c = 0; c < 6; c++) {
        let b3s, os
        if (triple) { cur[c] = num(row[3 * c]); b3s = row[3 * c + 1]; os = row[3 * c + 2] }
        else { b3s = row[2 * c]; os = row[2 * c + 1] }
        const b1 = c + 1, b2 = cur[c], b3 = num(b3s), o = num(os)
        if (!b2 || !b3 || !o) continue
        if (ordered) out[`${b1}-${b2}-${b3}`] = o
        else out[[b1, b2, b3].sort((a, b) => a - b).join('=')] = o
      }
    }
    return out
  }

  // ---------- オッズの差の計算 ----------
  // 合成オッズ = 1 ÷ Σ(1/各オッズ)：同じ範囲を何点かに分けて買ったときの実質の倍率
  const syn = (arr) => 1 / arr.reduce((s, o) => s + 1 / o, 0)
  function computeGaps(exacta, quinella, trifecta, trio) {
    const gaps = []
    const boats = [1, 2, 3, 4, 5, 6]
    for (const [k, o] of Object.entries(exacta)) {
      const [a, b] = k.split('-').map(Number)
      const legs = boats.filter((x) => x !== a && x !== b).map((x) => ({ combo: `${a}-${b}-${x}`, odds: trifecta[`${a}-${b}-${x}`] }))
      if (legs.some((l) => !l.odds)) continue
      const s = syn(legs.map((l) => l.odds))
      gaps.push({ type: '2連単', combo: k, odds: o, syn: s, ratio: o / s, legType: '3連単', legs })
    }
    for (const [k, o] of Object.entries(quinella)) {
      const [a, b] = k.split('=').map(Number)
      const legs = [`${a}-${b}`, `${b}-${a}`].map((c) => ({ combo: c, odds: exacta[c] }))
      if (legs.some((l) => !l.odds)) continue
      const s = syn(legs.map((l) => l.odds))
      gaps.push({ type: '2連複', combo: k, odds: o, syn: s, ratio: o / s, legType: '2連単', legs })
    }
    for (const [k, o] of Object.entries(trio)) {
      const [a, b, c] = k.split('=').map(Number)
      const perms = [[a, b, c], [a, c, b], [b, a, c], [b, c, a], [c, a, b], [c, b, a]]
      const legs = perms.map((p) => ({ combo: p.join('-'), odds: trifecta[p.join('-')] }))
      if (legs.some((l) => !l.odds)) continue
      const s = syn(legs.map((l) => l.odds))
      gaps.push({ type: '3連複', combo: k, odds: o, syn: s, ratio: o / s, legType: '3連単', legs })
    }
    return gaps
  }

  // ---------- 通信 ----------
  async function get(url) {
    const ctrl = new AbortController()
    const tm = setTimeout(() => ctrl.abort(), 15000)
    try {
      const r = await fetch(url, { credentials: 'same-origin', cache: 'no-store', signal: ctrl.signal })
      if (!r.ok) throw new Error('HTTP ' + r.status)
      return await r.text()
    } finally { clearTimeout(tm) }
  }
  async function pool(items, n, fn) {
    const q = [...items]
    await Promise.all(Array.from({ length: n }, async () => { while (q.length) await fn(q.shift()) }))
  }

  // ---------- 時刻 ----------
  const jst = () => new Date(Date.now() + 9 * 3600e3)
  const p2 = (n) => String(n).padStart(2, '0')
  const hd = (() => { const d = jst(); return `${d.getUTCFullYear()}${p2(d.getUTCMonth() + 1)}${p2(d.getUTCDate())}` })()
  const deadlineMs = (hhmm) => {
    const [h, m] = hhmm.split(':').map(Number)
    return Date.UTC(+hd.slice(0, 4), +hd.slice(4, 6) - 1, +hd.slice(6, 8), h, m) - 9 * 3600e3
  }
  const clock = () => { const d = jst(); return `${p2(d.getUTCHours())}:${p2(d.getUTCMinutes())}:${p2(d.getUTCSeconds())}` }

  async function loadSchedule() {
    const idx = await get(`${BASE}/index?hd=${hd}`)
    const jcds = [...new Set([...idx.matchAll(/raceindex\?jcd=(\d{2})&amp;hd=\d{8}/g)].map((m) => m[1]))]
    const races = []
    await pool(jcds, 3, async (jcd) => {
      try {
        const h = await get(`${BASE}/raceindex?jcd=${jcd}&hd=${hd}`)
        const re = /racelist\?rno=(\d+)&amp;jcd=\d+&amp;hd=\d+">\d+R<\/a>\s*<\/td>\s*<td[^>]*>([\d:]+)<\/td>/g
        for (const m of h.matchAll(re)) races.push({ jcd, venue: VENUES[jcd] || jcd, rno: +m[1], deadline: m[2], dl: deadlineMs(m[2]) })
      } catch (e) {}
    })
    return races.sort((a, b) => a.dl - b.dl)
  }
  async function scanRace(r) {
    const q = `rno=${r.rno}&jcd=${r.jcd}&hd=${hd}`
    const [h2, h3t, h3f] = await Promise.all([get(`${BASE}/odds2tf?${q}`), get(`${BASE}/odds3t?${q}`), get(`${BASE}/odds3f?${q}`)])
    if (h2.includes('該当レースは中止')) return { error: 'レース中止' }
    const { exacta, quinella } = parse2(h2)
    const trifecta = parse3(h3t, true)
    const trio = parse3(h3f, false)
    if (!Object.keys(exacta).length || !Object.keys(trifecta).length) return { error: 'オッズ未発表' }
    return { update: updateTime(h3t) || updateTime(h2), gaps: computeGaps(exacta, quinella, trifecta, trio), at: Date.now() }
  }

  // ---------- 状態 ----------
  const keyOf = (r) => `${r.jcd}-${r.rno}`
  const st = {
    schedule: [], schedAt: 0, targets: [], manual: [], results: {}, prev: {},
    status: '読み込み中…', busy: false, nextAt: 0, checking: new Set(),
  }
  const notified = new Set()

  // ---------- 共有・通知 ----------
  function toast(msg) {
    let t = document.getElementById('ogr-toast')
    if (!t) return
    t.textContent = msg; t.className = 'toast show'
    clearTimeout(toast._t); toast._t = setTimeout(() => { t.className = 'toast' }, 2200)
  }
  async function share(text) {
    try { if (window.Android && window.Android.share) { window.Android.share(text); return } } catch (e) {}
    try { if (navigator.share) { await navigator.share({ text }); return } } catch (e) { return }
    try { await navigator.clipboard.writeText(text); toast('コピーしました。LINEなどに貼り付けて送れます') } catch (e) { toast('共有できませんでした') }
  }
  let audio = null
  try { audio = new (window.AudioContext || window.webkitAudioContext)() } catch (e) {}
  function beep() {
    if (!S.sound || !audio) return
    try {
      if (audio.state === 'suspended') audio.resume()
      const t = audio.currentTime
      ;[0, 0.18].forEach((d) => {
        const o = audio.createOscillator(), g = audio.createGain()
        o.frequency.value = 1320; o.connect(g); g.connect(audio.destination)
        g.gain.setValueAtTime(0.0001, t + d); g.gain.exponentialRampToValueAtTime(0.3, t + d + 0.02)
        g.gain.exponentialRampToValueAtTime(0.0001, t + d + 0.14)
        o.start(t + d); o.stop(t + d + 0.16)
      })
    } catch (e) {}
  }
  async function keepAwake() { try { if (navigator.wakeLock) await navigator.wakeLock.request('screen') } catch (e) {} }
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') keepAwake() })

  // ---------- 表示 ----------
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
  const f1 = (n) => (n >= 100 ? n.toFixed(0) : n.toFixed(1))
  const yen = (n) => Math.round(n).toLocaleString('ja-JP')
  const pct = (r) => Math.round((r - 1) * 100)
  const typeOk = (g) => S.type === 'all' || g.type === S.type
  const hotOf = (res) => res.gaps.filter((g) => typeOk(g) && g.ratio >= S.th && g.odds <= MAX_ODDS).sort((a, b) => b.ratio - a.ratio)
  const coldOf = (res) => res.gaps.filter((g) => typeOk(g) && g.ratio <= 1 / S.th && g.syn <= MAX_ODDS).sort((a, b) => a.ratio - b.ratio).slice(0, 5)

  function shareText(r, g) {
    return `【オッズの差】${r.venue}${r.rno}R（締切${r.deadline}）\n${g.type} ${g.combo}：${f1(g.odds)}倍\n${g.legType}${g.legs.length}点に分けると${f1(g.syn)}倍相当（${pct(g.ratio) >= 0 ? '+' : ''}${pct(g.ratio)}%）\n100円あたりの払戻：1点${yen(g.odds * 100)}円／分けて${yen(g.syn * 100)}円`
  }

  function gapRow(r, g, hot) {
    const k = `${keyOf(r)}|${g.type}|${g.combo}`
    const pv = st.prev[k]
    const trend = pv == null ? '' : g.ratio > pv + 0.02 ? '<span class="tr up">▲</span>' : g.ratio < pv - 0.02 ? '<span class="tr dn">▼</span>' : ''
    const legs = g.legs.map((l) => `<span class="leg">${esc(l.combo)}<b>${f1(l.odds)}</b></span>`).join('')
    const p = pct(g.ratio)
    return `
    <details class="gap ${hot ? 'hot' : 'cold'}" data-k="${esc(k)}">
      <summary>
        <div class="gl">
          <div class="tt"><span class="type">${g.type}</span><span class="combo">${esc(g.combo)}</span></div>
          <div class="sub">${g.legType}${g.legs.length}点に分けると ${f1(g.syn)}倍相当</div>
        </div>
        <div class="gr">
          <div class="odds">${f1(g.odds)}<small>倍</small></div>
          <div class="badge">${trend}${p >= 0 ? '+' : ''}${p}%</div>
        </div>
      </summary>
      <div class="more-in">
        <div class="per">100円あたりの払戻　<b>1点 ${yen(g.odds * 100)}円</b>　／　分けて ${yen(g.syn * 100)}円</div>
        <div class="legs">${legs}</div>
        <button class="btn ghost" data-act="share-gap" data-r="${esc(keyOf(r))}" data-g="${esc(g.type + '|' + g.combo)}">この買い目を送る</button>
      </div>
    </details>`
  }

  function raceCard(r, res, manual) {
    const head = `
      <div class="rh">
        <div><span class="venue">${esc(r.venue)}</span> <span class="rno">${r.rno}R</span>${manual ? '<span class="tag">手動</span>' : ''}</div>
        <div class="cd" data-dl="${r.dl}">--:--</div>
      </div>
      <div class="meta">締切 ${r.deadline}${res && res.update ? ` ・ オッズ ${esc(res.update)}時点` : ''}${manual ? ` ・ <a data-act="close" data-r="${keyOf(r)}">閉じる</a>` : ''}</div>`
    if (!res || st.checking.has(keyOf(r))) return `<section class="card" data-r="${keyOf(r)}">${head}<div class="muted"><span class="spin"></span>チェック中…</div></section>`
    if (res.error) return `<section class="card" data-r="${keyOf(r)}">${head}<div class="muted">${esc(res.error)}</div></section>`
    const hot = hotOf(res), cold = coldOf(res)
    const best = res.gaps.filter(typeOk).sort((a, b) => b.ratio - a.ratio)[0]
    return `<section class="card ${hot.length ? 'has' : ''}" data-r="${keyOf(r)}">${head}
      ${hot.length
        ? `<div class="label">オッズの差あり ・ 1点で買う方が得 ${hot.length}件</div>${hot.slice(0, 12).map((g) => gapRow(r, g, true)).join('')}`
        : `<div class="muted">+${pct(S.th)}%以上のオッズの差なし${best ? `（いちばん大きいのは ${best.type} ${esc(best.combo)} ${pct(best.ratio) >= 0 ? '+' : ''}${pct(best.ratio)}%）` : ''}</div>`}
      ${cold.length ? `<details class="morebox" data-k="${keyOf(r)}|cold"><summary>逆のオッズの差（分けて買う方が得）${cold.length}件</summary>${cold.map((g) => gapRow(r, g, false)).join('')}</details>` : ''}
    </section>`
  }

  const chip = (act, val, label, on) => `<button class="chip ${on ? 'on' : ''}" data-act="${act}" data-v="${val}">${label}</button>`

  // =====================================================================
  // 荒れ予報（荒れそうなレース TOP50 / 堅そうなレース TOP30）
  // 出走表・直前情報・3連単オッズ・過去3節成績から点数をつける
  // =====================================================================
  const ARE_TOP = 50, KATA_TOP = 30
  const ARE_REFRESH_MIN = 10
  const YOUNG_AGE = 27, VET_AGE = 50
  // 1コース1着率による場の分類（公式「ボートレース戸田『4』の研究」2018/9〜2019/2 の順位表をもとに分類。
  // 古いデータなので目安。インが弱い場ほど荒れやすい）
  const IN_WEAKEST = ['02', '03', '04']            // 戸田・江戸川・平和島
  const IN_WEAK = ['01', '10', '14', '15']         // 桐生・三国・鳴門・丸亀（順位表の18位以下）
  const IN_STRONG = ['24', '18', '21', '09', '19', '17'] // 大村・徳山・芦屋・津・下関・宮島（上位6場）
  const FW = '０１２３４５６７８９'
  const half = (s) => String(s).replace(/[０-９]/g, (c) => FW.indexOf(c))
  const txt = (s) => s.replace(/<br\s*\/?>/gi, '\n').replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').replace(/[ \t　]+/g, ' ').split('\n').map((x) => x.trim()).filter(Boolean).join('\n')
  const cellsOf = (tr) => [...tr.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)].map((c) => c[1])
  const rowsOf = (tb) => [...tb.matchAll(/<tr[^>]*>([\s\S]*?)<\/tr>/g)].map((r) => r[1])
  const nf = (s) => { const m = String(s).match(/-?\d*\.?\d+/); return m ? parseFloat(m[0]) : null }
  // 着順 → 勝率の点数（1着10・2着8・3着6・4着4・5着2・6着1。F・失格などは0点扱い、欠場は数えない）
  const PTS = { 1: 10, 2: 8, 3: 6, 4: 4, 5: 2, 6: 1 }
  const finishPts = (s) => {
    const t = half(s).replace(/[\[\]\s]/g, '')
    if (!t || t === '欠') return null
    if (/^[1-6]$/.test(t)) return PTS[+t]
    return 0
  }

  // ---------- 出走表 ----------
  function parseRacelist(html) {
    const i = html.indexOf('is-tableFixed__3rdadd')
    if (i < 0) return null
    const end = html.indexOf('</table>', i)
    const block = html.slice(i, end > 0 ? end : undefined)
    const boats = []
    for (const tb of block.matchAll(/<tbody[^>]*>([\s\S]*?)<\/tbody>/g)) {
      const rows = rowsOf(tb[1])
      if (rows.length < 4) continue
      const c = cellsOf(rows[0])
      if (c.length < 8) continue
      const boat = +half(txt(c[0]))
      if (!(boat >= 1 && boat <= 6)) continue
      const prof = c[2]
      const toban = (prof.match(/toban=(\d+)/) || [])[1] || ''
      const cls = (prof.match(/>\s*(A1|A2|B1|B2)\s*</) || [])[1] || ''
      const name = txt((prof.match(/is-fs18[^>]*>([\s\S]*?)<\/div>/) || [])[1] || '').replace(/\s+/g, '')
      const age = +((txt(prof).match(/(\d+)歳/) || [])[1] || 0)
      const fl = txt(c[3])
      const F = +((fl.match(/F(\d+)/) || [])[1] || 0)
      const st = nf((fl.split('\n').pop() || '').trim())
      const sp = (k) => txt(c[k]).split('\n').map((x) => nf(x))
      const [gWin, g2] = sp(4)
      const [lWin] = sp(5)
      const [motorNo, m2] = sp(6)
      const meet = (rows[3].match(/<a[^>]*>([\s\S]*?)<\/a>/g) || []).map((a) => finishPts(txt(a))).filter((x) => x != null)
      boats.push({ boat, toban, cls, name, age, F, st, gWin: gWin || 0, g2: g2 || 0, lWin: lWin || 0, motorNo, m2: m2 || 0, meet })
    }
    if (boats.length < 5) return null
    const h3 = (html.match(/title16_titleDetail__add2020[^>]*>([\s\S]*?)<\/h3>/) || [])[1]
    return { boats: boats.sort((a, b) => a.boat - b.boat), title: h3 ? txt(h3).replace(/\s+/g, ' ') : '' }
  }

  // ---------- 直前情報 ----------
  function parseBefore(html) {
    const out = { ex: {}, course: [], wind: null, windDir: null, wave: null, weather: '' }
    for (const tb of html.matchAll(/<tbody class="is-fs12[^"]*">([\s\S]*?)<\/tbody>/g)) {
      const rows = rowsOf(tb[1])
      if (!rows.length) continue
      const c = cellsOf(rows[0]).map(txt)
      const boat = +half(c[0])
      const ex = nf(c[4])
      if (boat >= 1 && boat <= 6 && ex && ex > 5 && ex < 9) out.ex[boat] = ex
    }
    out.course = [...html.matchAll(/table1_boatImage1Number[^>]*>\s*(\d)\s*</g)].map((m) => +m[1])
    const w = html.match(/is-wind">[\s\S]*?LabelData">([^<]*)</)
    if (w) out.wind = nf(w[1])
    const wd = html.match(/is-windDirection">\s*<p class="weather1_bodyUnitImage\s*is-wind(\d+)"/)
    if (wd) out.windDir = +wd[1]
    const wv = html.match(/is-wave">[\s\S]*?LabelData">([^<]*)</)
    if (wv) out.wave = nf(wv[1])
    const we = html.match(/is-weather">[\s\S]*?LabelTitle">([^<]*)</)
    if (we) out.weather = txt(we[1])
    const tm = html.match(/weather1_title">([^<]*)</)
    out.at = tm ? txt(tm[1]).replace('水面気象情報', '').trim() : ''
    return out
  }
  // 風向の番号 → 向き（公開されている解析コードの区分を参考：11〜15＝向かい風、3〜7＝追い風。推測を含む）
  const windKind = (n) => (n >= 11 && n <= 15 ? 'head' : n >= 3 && n <= 7 ? 'tail' : n >= 1 && n <= 16 ? 'side' : '')

  // ---------- 過去3節 ----------
  function parseBack3(html) {
    const pts = []
    for (const td of html.matchAll(/is-linklist__add2020"?[^>]*>([\s\S]*?)<\/td>/g)) {
      for (const a of td[1].matchAll(/<a[^>]*>([\s\S]*?)<\/a>/g)) { const p = finishPts(txt(a[1])); if (p != null) pts.push(p) }
    }
    return pts
  }
  const back3Cache = (() => { try { const o = JSON.parse(localStorage.getItem('are_b3') || '{}'); return o.d === hd ? o : { d: hd, v: {} } } catch (e) { return { d: hd, v: {} } } })()
  const saveB3 = () => { try { localStorage.setItem('are_b3', JSON.stringify(back3Cache)) } catch (e) {} }

  // ---------- 市場（3連単オッズ）から読む ----------
  function market(tri) {
    const ent = Object.entries(tri || {})
    if (ent.length < 60) return null
    let tot = 0
    const win = [0, 0, 0, 0, 0, 0, 0]
    for (const [k, o] of ent) { const p = 1 / o; tot += p; win[+k[0]] += p }
    const sorted = ent.sort((a, b) => a[1] - b[1])
    const one = sorted.filter(([k]) => k[0] === '1')
    return {
      p1: win[1] / tot,
      win: win.map((x) => x / tot),
      fav: sorted[0],
      fav1: one[0] || null,
      top: sorted.slice(0, 5),
    }
  }

  // ---------- 採点 ----------
  const clamp = (x, a = 0, b = 100) => Math.max(a, Math.min(b, x))
  const lin = (x, x0, x1) => clamp(((x - x0) / (x1 - x0)) * 100)
  function formOf(b) {
    const b3 = back3Cache.v[b.toban]
    const list = [...(b.meet || []), ...(b3 || [])].slice(0, 20)
    if (list.length < 4) return null
    const avg = list.reduce((s, x) => s + x, 0) / list.length
    return { avg, delta: avg - b.gWin, n: list.length }
  }
  function scoreRace(r) {
    const L = r.list
    if (!L) return null
    const B = {}; L.boats.forEach((b) => { b.form = formOf(b); B[b.boat] = b })
    const b1 = B[1]
    if (!b1) return null
    const bi = r.before || {}
    const mk = market(r.tri)
    const head = [], himo = [], kata = []   // [点, 理由]
    const add = (arr, p, why) => { if (p) arr.push([p, why]) }
    const others = L.boats.filter((b) => b.boat !== 1)
    const best = others.reduce((a, b) => (b.gWin > a.gWin ? b : a), others[0])
    const rising = (b) => b.age && b.age <= YOUNG_AGE && b.form && b.form.delta >= 1.0
    const falling = (b) => b.form && b.form.delta <= -1.0

    // 場
    if (IN_WEAKEST.includes(r.jcd)) { add(head, 10, 'インが特に弱い場'); add(himo, 4, 'インが弱い場') }
    else if (IN_WEAK.includes(r.jcd)) add(head, 6, 'インが弱めの場')
    else if (IN_STRONG.includes(r.jcd)) add(kata, 10, 'インが強い場')
    else { add(head, 3, ''); add(kata, 4, '') }

    // 1号艇
    if (b1.cls === 'B2') add(head, 16, '1号艇がB2級')
    else if (b1.cls === 'B1') add(head, 10, '1号艇がB1級')
    else if (b1.cls === 'A2') { add(head, 4, ''); add(kata, 12, '1号艇がA2級') }
    else if (b1.cls === 'A1') add(kata, 25, '1号艇がA1級')
    const gap = b1.gWin - best.gWin
    if (gap < 0) add(head, Math.min(14, Math.round(-gap * 8 + 3)), `${best.boat}号艇の方が勝率が上（${best.gWin.toFixed(2)}）`)
    else if (gap >= 1.0) add(kata, 20, `1号艇の勝率が抜けている（+${gap.toFixed(2)}）`)
    else if (gap >= 0.5) add(kata, 10, '1号艇の勝率が一番上')
    if (b1.F >= 1) add(head, 5, '1号艇がフライング持ち'); else add(kata, 3, '')
    if (b1.m2 && b1.m2 < 30) add(head, 4, `1号艇のモーターが低調（2連率${b1.m2.toFixed(0)}%）`)
    else if (b1.m2 >= 40) add(kata, 6, `1号艇のモーターが好調（2連率${b1.m2.toFixed(0)}%）`)
    if (b1.st && b1.st >= 0.18) add(head, 3, `1号艇の平均STが遅め（${b1.st.toFixed(2)}）`)
    else if (b1.st && b1.st <= 0.14) add(kata, 5, '')
    if (falling(b1)) {
      add(head, 6, `1号艇が不調（近況${b1.form.avg.toFixed(1)}点／勝率${b1.gWin.toFixed(2)}）`)
      if (b1.age >= VET_AGE) add(head, 3, `1号艇は下り坂のベテラン（${b1.age}歳）`)
    } else if (b1.form && b1.form.delta >= 0.5) add(kata, 5, '1号艇が好調')

    // 外の脅威・上り調子の若手・下り坂のベテラン
    let a1Out = 0
    for (const b of others) {
      if (b.boat >= 4 && b.cls === 'A1') a1Out++
      if (rising(b)) {
        if (b.boat >= 4) { add(head, 7, `${b.boat}号艇に上り調子の若手（${b.age}歳・近況${b.form.avg.toFixed(1)}点）`); add(himo, 10, `${b.boat}号艇の若手が上り調子`) }
        else { add(head, 4, `${b.boat}号艇に上り調子の若手（${b.age}歳）`); add(himo, 5, '') }
      }
      if (b.boat <= 3 && falling(b) && b.age >= VET_AGE) { add(himo, 6, `${b.boat}号艇は下り坂のベテラン（${b.age}歳）`); add(head, 2, '') }
      if (b.boat >= 5 && (b.cls === 'A1' || b.cls === 'A2')) add(himo, 6, `${b.boat}号艇に${b.cls}`)
      if (b.boat <= 3 && b.cls === 'B2') add(himo, 5, `${b.boat}号艇がB2級（外が入りやすい）`)
    }
    if (a1Out) add(head, Math.min(10, a1Out * 5), `外枠（4〜6）にA1が${a1Out}人`)
    const top2 = [...others].sort((a, b) => b.gWin - a.gWin).slice(0, 2).map((b) => b.boat).sort()
    if (top2.join() === '2,3') add(kata, 8, '2・3号艇が次に強い（1-2-3型）')
    const g26 = others.map((b) => b.gWin), mean = g26.reduce((s, x) => s + x, 0) / g26.length
    const sd = Math.sqrt(g26.reduce((s, x) => s + (x - mean) ** 2, 0) / g26.length)
    if (sd < 0.5) add(himo, 8, '2〜6号艇の実力が接戦')
    if (!others.some(rising) && !a1Out) add(kata, 3, '')

    // 天候
    if (bi.wind != null) {
      const k = windKind(bi.windDir)
      if (bi.wind >= 5) { add(head, 8, `強風 ${bi.wind}m`); add(himo, 4, '') }
      if (k === 'head' && bi.wind >= 3) add(head, 5, `向かい風 ${bi.wind}m`)
      if (bi.wind <= 2) add(kata, 6, `風が弱い（${bi.wind}m）`)
    }
    if (bi.wave != null) {
      if (bi.wave >= 10) { add(head, 5, `波が高い（${bi.wave}cm）`); add(himo, 3, '') }
      else if (bi.wave >= 5) add(head, 2, '')
      else add(kata, 3, '')
    }
    if (/雨|雪/.test(bi.weather || '')) add(head, 3, `天気：${bi.weather}`)

    // 展示
    const exs = Object.entries(bi.ex || {}).map(([k, v]) => [+k, v])
    if (exs.length >= 5) {
      const bestEx = exs.reduce((a, b) => (b[1] < a[1] ? b : a))
      const e1 = (bi.ex || {})[1]
      const rank1 = exs.filter(([, v]) => v < e1).length + 1
      if (e1 && (e1 - bestEx[1] >= 0.1 || rank1 >= 5)) add(head, 5, `1号艇の展示タイムが悪い（${e1.toFixed(2)}）`)
      else if (e1 && rank1 <= 2) add(kata, 5, '1号艇の展示タイムが上位')
      if (bestEx[0] >= 4) { add(head, 4, `${bestEx[0]}号艇が展示1番時計`); add(himo, 4, '') }
    }
    // 進入（スタート展示）
    const co = bi.course || []
    if (co.length >= 5) {
      if (co[0] !== 1) add(head, 8, `前づけ：スタート展示で1号艇がインでない（${co.join('')}）`)
      else if (co.some((b, i) => b !== i + 1)) { add(head, 4, `進入が乱れそう（${co.join('')}）`); add(himo, 3, '') }
    }

    const sum = (arr) => clamp(arr.reduce((s, [p]) => s + p, 0))
    let headR = sum(head), himoR = sum(himo), kataR = clamp(sum(kata) - headR * 0.3)
    // 1号艇が弱い時は「紐荒れ」ではなく「頭荒れ」
    if (b1.cls === 'B1' || b1.cls === 'B2' || gap < -0.3) himoR *= 0.4
    let headS = headR, himoS = himoR, kataS = kataR
    const mkr = []
    if (mk) {
      const mHead = lin(0.75 - mk.p1, 0, 0.55) * 0.7 + lin(Math.log(mk.fav[1]), Math.log(4), Math.log(40)) * 0.3
      const mHimo = mk.fav1 ? lin(Math.log(mk.fav1[1]), Math.log(5), Math.log(30)) : 0
      const mKata = lin(mk.p1, 0.45, 0.8) * 0.6 + lin(Math.log(30) - Math.log(mk.fav[1]), 0, Math.log(30) - Math.log(3)) * 0.4
      headS = headR * 0.55 + mHead * 0.45
      himoS = himoR * 0.55 + mHimo * 0.45 * (mk.p1 >= 0.45 ? 1 : 0.4)
      kataS = kataR * 0.5 + mKata * 0.5
      mkr.push(`1号艇の1着人気 ${Math.round(mk.p1 * 100)}%`, `3連単1番人気 ${mk.fav[0]} ${f1(mk.fav[1])}倍`)
    }
    const tidy = (arr) => arr.filter(([, w]) => w).sort((a, b) => b[0] - a[0]).map(([, w]) => w)
    const isHimo = himoS > headS
    const focus = []
    if (isHimo) others.filter((b) => (b.boat >= 4 && (rising(b) || b.cls === 'A1' || b.cls === 'A2'))).forEach((b) => focus.push(b.boat))
    else {
      if (gap < 0) focus.push(best.boat)
      others.filter((b) => b.boat >= 4 && (rising(b) || b.cls === 'A1')).forEach((b) => { if (!focus.includes(b.boat)) focus.push(b.boat) })
      if (exs.length >= 5) { const be = exs.reduce((a, b) => (b[1] < a[1] ? b : a)); if (be[0] !== 1 && !focus.includes(be[0])) focus.push(be[0]) }
    }
    // 堅い時の本線（オッズがあれば人気順、なければ勝率順）
    let line = []
    if (mk) line = mk.top.slice(0, 3).map(([k, o]) => ({ k, o }))
    else { const o = [...others].sort((a, b) => b.gWin - a.gWin).map((b) => b.boat); line = [`1-${o[0]}-${o[1]}`, `1-${o[1]}-${o[0]}`, `1-${o[0]}-${o[2]}`].map((k) => ({ k, o: null })) }
    return {
      are: Math.round(Math.max(headS, himoS)), head: Math.round(headS), himo: Math.round(himoS), kata: Math.round(kataS),
      type: isHimo ? '紐荒れ' : '頭荒れ',
      whyAre: tidy(isHimo ? [...himo, ...head.filter(([p]) => p >= 5)] : head),
      whyKata: tidy(kata), mkr, focus, line, hasOdds: !!mk, hasBefore: exs.length >= 5 || bi.wind != null,
    }
  }

  // ---------- 取得 ----------
  const ar = { races: {}, busy: false, status: '', at: 0, done: 0, total: 0, view: 'are', open: null }
  async function areLoad(full) {
    if (ar.busy) return
    ar.busy = true
    try {
      if (!st.schedule.length || Date.now() - st.schedAt > 10 * 60e3) {
        ar.status = '開催情報を取得中…'; paint()
        st.schedule = await loadSchedule(); st.schedAt = Date.now()
      }
      const now = Date.now()
      const races = st.schedule.filter((r) => r.dl > now)
      const need = races.filter((r) => { const x = ar.races[keyOf(r)]; return full || !x || !x.list || (r.dl - now < 90 * 60e3) })
      ar.total = need.length; ar.done = 0
      ar.status = `${need.length}レースを読み込み中…`; paint()
      await pool(need, 3, async (r) => {
        const k = keyOf(r)
        const x = ar.races[k] || (ar.races[k] = { ...r })
        const q = `rno=${r.rno}&jcd=${r.jcd}&hd=${hd}`
        try {
          if (!x.list) x.list = parseRacelist(await get(`${BASE}/racelist?${q}`))
          const [hb, ht] = await Promise.all([get(`${BASE}/beforeinfo?${q}`).catch(() => ''), get(`${BASE}/odds3t?${q}`).catch(() => '')])
          if (hb) x.before = parseBefore(hb)
          if (ht && !ht.includes('該当レースは中止')) { const t = parse3(ht, true); if (Object.keys(t).length) x.tri = t }
          if (ht && ht.includes('該当レースは中止')) x.cancel = true
        } catch (e) {}
        ar.done++
        if (ar.done % 6 === 0) { ar.status = `読み込み中… ${ar.done}/${ar.total}`; if (S.tab === 'are') paint() }
      })
      // 若手・ベテランだけ過去3節を見て「上り調子／下り坂」を判定
      const want = new Set()
      for (const x of Object.values(ar.races)) for (const b of (x.list && x.list.boats) || []) {
        if (b.toban && (b.age <= YOUNG_AGE || b.age >= VET_AGE) && !back3Cache.v[b.toban]) want.add(b.toban)
      }
      if (want.size) {
        let n = 0
        ar.status = `若手・ベテランの近況を確認中… 0/${want.size}`; paint()
        await pool([...want], 3, async (t) => {
          try { back3Cache.v[t] = parseBack3(await get(`/owpc/pc/data/racersearch/back3?toban=${t}`)) } catch (e) {}
          n++; if (n % 10 === 0) { ar.status = `若手・ベテランの近況を確認中… ${n}/${want.size}`; if (S.tab === 'are') paint() }
        })
        saveB3()
      }
      for (const x of Object.values(ar.races)) x.sc = scoreRace(x)
      ar.at = Date.now()
      ar.status = `更新 ${clock()}`
    } catch (e) {
      ar.status = '通信エラー（もう一度「更新」を押してください）'
    }
    ar.busy = false
    paint()
  }
  setInterval(() => { if (S.tab === 'are' && !ar.busy && ar.at && Date.now() - ar.at > ARE_REFRESH_MIN * 60e3) areLoad(false) }, 30e3)

  // ---------- 荒れ予報の画面 ----------
  const boatC = ['', '#f4f4f4', '#222', '#e23b3b', '#2f6fe0', '#f2c200', '#1fa055']
  const boatT = ['', '#111', '#fff', '#fff', '#fff', '#111', '#fff']
  const bn = (n) => `<span class="bn" style="background:${boatC[n]};color:${boatT[n]}">${n}</span>`
  function boatTable(x) {
    const bi = x.before || {}
    return `<table class="bt"><tr><th>枠</th><th>選手</th><th>級</th><th>年齢</th><th>勝率</th><th>近況</th><th>モ2連</th><th>展示</th></tr>${x.list.boats.map((b) => `
      <tr><td>${bn(b.boat)}</td><td class="nm">${esc(b.name)}${b.F ? ' <span class="fl">F' + b.F + '</span>' : ''}</td><td>${b.cls}</td><td>${b.age || ''}</td><td>${b.gWin.toFixed(2)}</td>
      <td class="${b.form ? (b.form.delta >= 1 ? 'up' : b.form.delta <= -1 ? 'dn' : '') : ''}">${b.form ? b.form.avg.toFixed(1) : '-'}</td><td>${b.m2 ? b.m2.toFixed(0) : '-'}</td><td>${bi.ex && bi.ex[b.boat] ? bi.ex[b.boat].toFixed(2) : '-'}</td></tr>`).join('')}</table>`
  }
  function areRow(x, i, mode) {
    const s = x.sc, k = keyOf(x)
    const score = mode === 'are' ? s.are : s.kata
    const why = (mode === 'are' ? s.whyAre : s.whyKata).slice(0, 3)
    const bi = x.before || {}
    const wx = bi.wind != null ? `風${bi.wind}m${windKind(bi.windDir) === 'head' ? '向' : windKind(bi.windDir) === 'tail' ? '追' : ''}・波${bi.wave ?? '-'}cm` : ''
    const tag = mode === 'are' ? `<span class="tg ${s.type === '紐荒れ' ? 'hm' : 'hd'}">${s.type}</span>` : `<span class="tg kt">堅い</span>`
    const sub = mode === 'are'
      ? (s.focus.length ? `<div class="fc">注目 ${s.focus.slice(0, 3).map(bn).join('')}${s.type === '紐荒れ' ? '<span class="dim">　1着は1号艇、2・3着に</span>' : ''}</div>` : '')
      : `<div class="fc">本線 ${s.line.map((l) => `<span class="ln">${l.k}${l.o ? `<b>${f1(l.o)}</b>` : ''}</span>`).join('')}</div>`
    return `
    <details class="ar ${mode}" data-k="ar|${k}">
      <summary>
        <div class="rk">${i + 1}</div>
        <div class="mid">
          <div class="t1"><span class="venue">${esc(x.venue)}</span> <span class="rno">${x.rno}R</span> ${tag}</div>
          <div class="t2">締切 ${x.deadline} ・ <span class="cd" data-dl="${x.dl}">--:--</span>${wx ? ' ・ ' + wx : ''}</div>
          ${sub}
          <div class="ws">${why.map((w) => `<span class="w">${esc(w)}</span>`).join('')}</div>
        </div>
        <div class="sc ${mode}">${score}<small>点</small></div>
      </summary>
      <div class="more-in">
        ${x.list.title ? `<div class="dim sm">${esc(x.list.title)}</div>` : ''}
        ${boatTable(x)}
        <div class="sm dim">近況＝今節と過去3節の着順を勝率と同じ点数（1着10点〜6着1点）にした平均。緑＝勝率より1点以上上、赤＝1点以上下。</div>
        <div class="why"><b>${mode === 'are' ? '荒れる理由' : '堅い理由'}</b>${(mode === 'are' ? s.whyAre : s.whyKata).map((w) => `<div>・${esc(w)}</div>`).join('') || '<div class="dim">特になし</div>'}</div>
        ${mode === 'kata' && s.whyAre.length ? `<div class="why"><b>ただし注意</b>${s.whyAre.slice(0, 3).map((w) => `<div>・${esc(w)}</div>`).join('')}</div>` : ''}
        ${s.mkr.length ? `<div class="sm dim">${s.mkr.map(esc).join('　')}</div>` : '<div class="sm dim">オッズはまだ出ていません</div>'}
        <div class="sm dim">点数の内訳：頭荒れ ${s.head}・紐荒れ ${s.himo}・堅さ ${s.kata}${s.hasBefore ? '' : '（直前情報はまだ）'}</div>
        <button class="btn ghost" data-act="are-odds" data-r="${k}">このレースの「オッズの差」を見る</button>
      </div>
    </details>`
  }
  function areHTML() {
    const now = Date.now()
    const list = Object.values(ar.races).filter((x) => x.sc && !x.cancel && x.dl > now)
    const mode = ar.view
    const sorted = mode === 'are' ? list.sort((a, b) => b.sc.are - a.sc.are).slice(0, ARE_TOP) : list.sort((a, b) => b.sc.kata - a.sc.kata).slice(0, KATA_TOP)
    const prog = ar.busy && ar.total ? `<div class="pg"><i style="width:${Math.round((ar.done / ar.total) * 100)}%"></i></div>` : ''
    return `
<div class="bar">
  <div class="row">${chip('are-view', 'are', `荒れそう TOP${ARE_TOP}`, mode === 'are')}${chip('are-view', 'kata', `堅そう TOP${KATA_TOP}`, mode === 'kata')}</div>
</div>
<div class="stat"><span>${esc(ar.status || '')}</span><span>${list.length ? `対象 ${list.length}レース` : ''}</span></div>${prog}
${sorted.length ? sorted.map((x, i) => areRow(x, i, mode)).join('') : `<section class="card"><div class="muted">${ar.busy ? '<span class="spin"></span>今日のレースを読み込んでいます（1〜3分）' : 'まだデータがありません。右上の「更新」を押してください。'}</div></section>`}
<div class="note">${mode === 'are'
      ? '頭荒れ＝1号艇が負けそう。紐荒れ＝1号艇は残りそうだが2・3着が荒れそう（イン逃げ万舟の候補）。'
      : '堅い＝1号艇が強く、人気どおりに決まりそうなレース。本線は3連単の人気上位（オッズ前は勝率順）。'}
点数は出走表・直前情報（風・波・展示・進入）・3連単オッズ・過去3節の成績から計算した目安です。直前情報とオッズは締切90分前から10分ごとに更新します。荒れる・堅いを保証するものではありません。</div>`
  }


  function topHTML() {
    const are = S.tab === 'are'
    const busy = are ? ar.busy : st.busy
    return `
<header>
  <div><h1>${are ? '荒れ予報' : 'オッズの差'}</h1><div class="brand">${are ? 'UPSET FORECAST' : 'ODDS GAP RADAR'}</div></div>
  <button class="btn primary" data-act="${are ? 'are-refresh' : 'refresh'}"${busy ? ' disabled' : ''}>${busy ? '<span class="spin"></span>更新中' : are ? '更新' : '今すぐ更新'}</button>
</header>
<nav class="tabs"><button class="tab ${!are ? 'on' : ''}" data-act="tab" data-v="odds">オッズの差</button><button class="tab ${are ? 'on' : ''}" data-act="tab" data-v="are">荒れ予報</button></nav>`
  }
  function bodyHTML() {
    if (S.tab === 'are') return `${topHTML()}${areHTML()}<div id="ogr-toast" class="toast"></div>`
    const now = Date.now()
    const manual = st.manual.filter((r) => !st.targets.some((t) => keyOf(t) === keyOf(r)))
    const cards = [
      ...manual.map((r) => raceCard(r, st.results[keyOf(r)], true)),
      ...st.targets.map((r) => raceCard(r, st.results[keyOf(r)], false)),
    ].join('')
    const upcoming = st.schedule.filter((r) => r.dl - now > SCAN_TO_MIN * 60e3).slice(0, 10)
    const next = upcoming.map((r) => `
      <button class="nx" data-act="check" data-r="${keyOf(r)}">
        <span class="nv">${esc(r.venue)} ${r.rno}R</span><span class="dim">締切 ${r.deadline}</span>
        <span class="cd" data-dl="${r.dl}">--:--</span><span class="go">チェック</span>
      </button>`).join('')
    const left = Math.max(0, Math.round((st.nextAt - now) / 1000))
    return `${topHTML()}
<div class="stat"><span>${esc(st.status)}</span><span id="ogr-next">${st.busy ? '' : `次の自動更新まで ${left}秒`}</span></div>
<div class="bar">
  <div class="row">${chip('type', 'all', 'すべて', S.type === 'all')}${chip('type', '2連単', '2連単', S.type === '2連単')}${chip('type', '2連複', '2連複', S.type === '2連複')}${chip('type', '3連複', '3連複', S.type === '3連複')}<button class="chip snd ${S.sound ? 'on' : ''}" data-act="sound">${S.sound ? '♪ 音あり' : '♪ 音なし'}</button></div>
  <div class="row"><span class="lbl">基準</span>${[1.1, 1.15, 1.2, 1.3].map((v) => chip('th', v, `+${pct(v)}%`, Math.abs(S.th - v) < 1e-9)).join('')}</div>
</div>
${cards || `<section class="card"><div class="muted">今、締切${SCAN_TO_MIN}分前のレースはありません。締切${SCAN_TO_MIN}分前になると自動でチェックが始まります。下のレースを押すと、今すぐチェックできます。</div></section>`}
<h2>次のレース <span class="dim">押すと今すぐチェック</span></h2>
<div class="list">${next || '<div class="muted pad">本日の残りレースはありません</div>'}</div>
<button class="btn share" data-act="share-app">このアプリを人に教える</button>
<div class="note">緑の買い目＝1点で買う方が、同じ範囲を細かく分けて買うより倍率が高い買い目です。％はその差、▲▼は前回の更新からの変化です。オッズは締切まで動き、締切時オッズも確定オッズではありません。払戻率は75％なので、オッズの差を拾っても利益は保証されません。<br>v${VERSION}</div>
<div id="ogr-toast" class="toast"></div>`
  }

  const CSS = `
:root{--bg:#0b0f14;--card:#141a22;--card2:#19212b;--line:#232c38;--ink:#e8edf2;--dim:#8a97a6;--hit:#3ddc97;--hitbg:rgba(61,220,151,.11);--warn:#ffb547;--cold:#7aa7ff;--coldbg:rgba(122,167,255,.09)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:var(--bg)!important;color:var(--ink);font:15px/1.5 -apple-system,"Hiragino Sans","Noto Sans JP",sans-serif}
body{padding:max(14px,env(safe-area-inset-top)) 14px 40px;max-width:640px;margin:0 auto}
button{font:inherit;color:inherit;border:0;background:none;cursor:pointer}
header{display:flex;justify-content:space-between;align-items:center;margin:4px 2px 6px}
h1{font-size:24px;margin:0;font-weight:800;letter-spacing:.02em}
.brand{font-size:10px;letter-spacing:.22em;color:var(--hit);font-weight:700}
.btn{border-radius:999px;padding:9px 16px;font-weight:700;font-size:14px;display:inline-flex;align-items:center;gap:6px}
.btn.primary{background:var(--hit);color:#05271a}.btn.primary[disabled]{background:var(--line);color:var(--dim)}
.btn.ghost{border:1px solid rgba(61,220,151,.45);color:var(--hit);padding:7px 14px;font-size:13px;margin:2px 12px 12px}
.btn.share{display:flex;width:100%;justify-content:center;margin:18px 0 0;background:var(--card);border:1px solid var(--line);padding:13px}
.stat{display:flex;justify-content:space-between;font-size:12px;color:var(--dim);margin:0 2px 10px}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);padding:6px 0 8px;margin-bottom:4px}
.row{display:flex;gap:6px;overflow-x:auto;padding:3px 0;align-items:center;scrollbar-width:none}.row::-webkit-scrollbar{display:none}
.chip.snd{margin-left:auto}
.lbl{font-size:12px;color:var(--dim);margin:0 2px 0 4px;white-space:nowrap}
.chip{white-space:nowrap;border:1px solid var(--line);background:var(--card);color:var(--dim);border-radius:999px;padding:6px 13px;font-size:13px;font-weight:700}
.chip.on{background:rgba(61,220,151,.14);border-color:rgba(61,220,151,.6);color:var(--hit)}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px;margin:0 0 12px}
.card.has{border-color:rgba(61,220,151,.55);box-shadow:0 0 0 1px rgba(61,220,151,.12),0 10px 30px rgba(61,220,151,.07)}
.rh{display:flex;justify-content:space-between;align-items:baseline}
.venue,.rno{font-size:20px;font-weight:800}.rno{color:var(--dim)}
.tag{font-size:11px;color:var(--cold);border:1px solid rgba(122,167,255,.5);border-radius:6px;padding:1px 6px;margin-left:8px;vertical-align:3px}
.cd{font-variant-numeric:tabular-nums;font-weight:800;font-size:18px}.cd.soon{color:var(--warn)}.cd.closed{color:var(--dim);font-size:14px}
.meta{font-size:12px;color:var(--dim);margin:2px 0 10px}.meta a{color:var(--cold);text-decoration:underline}
.label{font-size:12px;color:var(--hit);font-weight:700;margin:2px 0 8px}
.muted{color:var(--dim);font-size:13px}.pad{padding:12px 4px}
details.gap{border-radius:12px;margin-bottom:8px;overflow:hidden}
details.gap.hot{background:var(--hitbg)}details.gap.cold{background:var(--coldbg)}
details summary{list-style:none;cursor:pointer}details summary::-webkit-details-marker{display:none}
.gap summary{display:flex;justify-content:space-between;align-items:center;padding:10px 12px}
.tt{display:flex;align-items:baseline;gap:8px}.type{font-size:12px;color:var(--dim);font-weight:700}
.combo{font-size:23px;font-weight:800;letter-spacing:.04em}
.sub{font-size:12px;color:var(--dim);margin-top:1px}
.gr{text-align:right}.odds{font-size:21px;font-weight:800}.odds small{font-size:12px;color:var(--dim);margin-left:2px}
.badge{display:inline-flex;align-items:center;gap:3px;font-size:12px;font-weight:800;padding:1px 9px;border-radius:99px;background:var(--hit);color:#05271a;margin-top:2px}
.cold .badge{background:var(--cold);color:#0b1a3a}
.tr{font-size:9px}.tr.up{color:#05271a}.tr.dn{color:#7a1d1d}
.per{font-size:12px;color:var(--dim);padding:0 12px 8px}.per b{color:var(--ink)}
.legs{display:flex;flex-wrap:wrap;gap:6px;padding:0 12px 10px}
.leg{font-size:12px;background:rgba(255,255,255,.06);border-radius:8px;padding:3px 8px}.leg b{margin-left:6px}
details.morebox>summary{font-size:12px;color:var(--cold);padding:6px 2px}
h2{font-size:13px;font-weight:700;margin:22px 4px 6px;letter-spacing:.04em}h2 .dim{font-weight:400;font-size:11px;margin-left:6px}
.list{background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden}
.nx{display:grid;grid-template-columns:1fr auto auto auto;gap:12px;align-items:center;width:100%;text-align:left;padding:12px 14px;border-bottom:1px solid var(--line);font-size:14px}
.nx:last-child{border-bottom:0}.nx:active{background:var(--card2)}.nx .cd{font-size:14px;min-width:44px;text-align:right}
.go{font-size:12px;color:var(--hit);font-weight:700}
.dim{color:var(--dim)}
.note{font-size:11px;color:var(--dim);margin:18px 4px 0;line-height:1.7}
.spin{display:inline-block;width:12px;height:12px;border:2px solid currentColor;border-right-color:transparent;border-radius:50%;animation:sp .8s linear infinite;vertical-align:-1px;margin-right:4px}
@keyframes sp{to{transform:rotate(360deg)}}
.tabs{display:flex;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:3px;margin:8px 0 10px}
.tab{flex:1;padding:8px 0;border-radius:9px;font-weight:800;font-size:14px;color:var(--dim)}
.tab.on{background:var(--card2);color:var(--ink);box-shadow:inset 0 0 0 1px var(--line)}
.pg{height:3px;background:var(--line);border-radius:3px;overflow:hidden;margin:-4px 2px 10px}.pg i{display:block;height:100%;background:var(--warn);transition:width .3s}
details.ar{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:0 0 9px;overflow:hidden}
details.ar[open]{border-color:#34404f}
details.ar>summary{display:grid;grid-template-columns:26px 1fr auto;gap:10px;align-items:start;padding:12px 12px 11px}
.rk{font-size:15px;font-weight:800;color:var(--dim);text-align:center;padding-top:3px}
.t1 .venue,.t1 .rno{font-size:18px}
.t2{font-size:12px;color:var(--dim);margin-top:1px}.t2 .cd{font-size:12px}
.tg{font-size:11px;font-weight:800;border-radius:6px;padding:1px 7px;margin-left:4px;vertical-align:2px}
.tg.hd{background:rgba(255,107,107,.16);color:#ff8a8a}.tg.hm{background:rgba(255,181,71,.16);color:var(--warn)}.tg.kt{background:rgba(122,167,255,.15);color:var(--cold)}
.fc{font-size:12px;margin-top:5px;display:flex;align-items:center;gap:4px;flex-wrap:wrap}
.bn{display:inline-flex;width:20px;height:20px;border-radius:5px;align-items:center;justify-content:center;font-weight:800;font-size:12px;box-shadow:inset 0 0 0 1px rgba(255,255,255,.18)}
.ln{background:rgba(122,167,255,.12);border-radius:7px;padding:2px 7px;font-weight:800;letter-spacing:.03em}.ln b{margin-left:5px;color:var(--cold);font-weight:700}
.ws{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
.w{font-size:11px;background:rgba(255,255,255,.06);border-radius:6px;padding:2px 7px;color:#c9d2dc}
.sc{font-size:26px;font-weight:900;line-height:1;padding-top:2px;text-align:right;font-variant-numeric:tabular-nums}.sc small{font-size:11px;color:var(--dim);margin-left:1px}
.sc.are{color:#ff8a8a}.sc.kata{color:var(--cold)}
details.ar .more-in{padding:0 12px 4px;border-top:1px solid var(--line)}
.bt{width:100%;border-collapse:collapse;font-size:12px;margin:10px 0 6px;font-variant-numeric:tabular-nums}
.bt th{color:var(--dim);font-weight:600;font-size:10px;text-align:left;padding:3px 2px}
.bt td{padding:4px 2px;border-top:1px solid var(--line)}.bt td.nm{white-space:nowrap;max-width:96px;overflow:hidden;text-overflow:ellipsis}
.bt td.up{color:var(--hit);font-weight:800}.bt td.dn{color:#ff8a8a;font-weight:800}
.fl{color:#ff8a8a;font-size:10px;font-weight:800}
.why{font-size:13px;margin:8px 0}.why b{display:block;font-size:12px;color:var(--dim);margin-bottom:2px}
.sm{font-size:11px;margin:4px 0}
.toast{position:fixed;left:50%;bottom:28px;transform:translate(-50%,20px);background:#e8edf2;color:#0b0f14;font-size:13px;font-weight:700;padding:10px 16px;border-radius:12px;opacity:0;transition:.25s;pointer-events:none;max-width:90%;text-align:center}
.toast.show{opacity:1;transform:translate(-50%,0)}`

  // ---------- 画面を描く ----------
  let mounted = false
  function paint() {
    const open = new Set([...document.querySelectorAll('details[open]')].map((d) => d.dataset.k))
    const y = window.scrollY
    if (!mounted) {
      document.documentElement.innerHTML = `<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>オッズの差・荒れ予報</title><style>${CSS}</style></head><body></body>`
      mounted = true
    }
    document.body.innerHTML = bodyHTML()
    document.querySelectorAll('details').forEach((d) => { if (open.has(d.dataset.k)) d.open = true })
    window.scrollTo(0, y)
    tick()
  }
  function tick() {
    const now = Date.now()
    document.querySelectorAll('.cd').forEach((e) => {
      const s = Math.round((+e.dataset.dl - now) / 1000)
      if (s <= 0) { e.textContent = '締切'; e.className = 'cd closed'; return }
      e.textContent = s >= 3600 ? `あと${Math.floor(s / 3600)}時間${p2(Math.floor((s % 3600) / 60))}分` : `${Math.floor(s / 60)}:${p2(s % 60)}`
      e.className = 'cd' + (s <= 300 ? ' soon' : '')
    })
    const n = document.getElementById('ogr-next')
    if (n && !st.busy) n.textContent = `次の自動更新まで ${Math.max(0, Math.round((st.nextAt - now) / 1000))}秒`
  }
  setInterval(tick, 1000)

  // ---------- 操作 ----------
  const findRace = (k) => st.schedule.find((r) => keyOf(r) === k)
  document.addEventListener('click', async (ev) => {
    const el = ev.target.closest('[data-act]')
    if (!el) return
    const act = el.dataset.act
    if (audio && audio.state === 'suspended') { try { audio.resume() } catch (e) {} }
    if (act === 'tab') {
      S.tab = el.dataset.v; save(); window.scrollTo(0, 0); paint()
      if (S.tab === 'are' && !ar.busy && (!ar.at || Date.now() - ar.at > ARE_REFRESH_MIN * 60e3)) areLoad(!ar.at)
      return
    }
    if (act === 'are-view') { ar.view = el.dataset.v; save(); window.scrollTo(0, 0); paint(); return }
    if (act === 'are-refresh') { areLoad(true); return }
    if (act === 'are-odds') {
      const r = findRace(el.dataset.r); if (!r) return
      S.tab = 'odds'; save()
      if (!st.manual.some((m) => keyOf(m) === keyOf(r))) st.manual.unshift(r)
      st.manual = st.manual.slice(0, 3)
      window.scrollTo(0, 0)
      await checkOne(r)
      return
    }
    if (act === 'type') { S.type = el.dataset.v; save(); paint() }
    else if (act === 'th') { S.th = +el.dataset.v; save(); paint() }
    else if (act === 'sound') { S.sound = !S.sound; save(); paint(); if (S.sound) beep() }
    else if (act === 'refresh') { run(true) }
    else if (act === 'share-app') {
      share(`ボートレースの「オッズの差」を自動で見つけるアプリです（Android用）。\n2連単・2連複・3連複が、細かく分けて買うより得な買い目を締切前に知らせてくれます。\nダウンロード：${SHARE_URL}`)
    } else if (act === 'share-gap') {
      const r = findRace(el.dataset.r); const res = r && st.results[el.dataset.r]
      const [type, combo] = el.dataset.g.split('|')
      const g = res && res.gaps && res.gaps.find((x) => x.type === type && x.combo === combo)
      if (r && g) share(shareText(r, g))
    } else if (act === 'close') {
      st.manual = st.manual.filter((r) => keyOf(r) !== el.dataset.r); paint()
    } else if (act === 'check') {
      const r = findRace(el.dataset.r); if (!r) return
      if (!st.manual.some((m) => keyOf(m) === keyOf(r))) st.manual.unshift(r)
      st.manual = st.manual.slice(0, 3)
      await checkOne(r)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    }
  })

  async function checkOne(r) {
    const k = keyOf(r)
    st.checking.add(k); paint()
    try {
      const res = await scanRace(r)
      const old = st.results[k]
      if (old && old.gaps) old.gaps.forEach((g) => { st.prev[`${k}|${g.type}|${g.combo}`] = g.ratio })
      st.results[k] = res
      return res
    } catch (e) {
      st.results[k] = { error: '取得に失敗（次の更新で再挑戦します）' }
    } finally { st.checking.delete(k); paint() }
  }

  // ---------- 自動更新 ----------
  let timer = null
  async function run(manualRefresh) {
    if (st.busy) return
    clearTimeout(timer)
    st.busy = true; paint()
    let found = []
    try {
      if (!st.schedule.length || Date.now() - st.schedAt > 10 * 60e3) {
        st.status = '開催情報を取得中…'; paint()
        st.schedule = await loadSchedule(); st.schedAt = Date.now()
      }
      const now = Date.now()
      st.targets = st.schedule.filter((r) => { const m = (r.dl - now) / 60e3; return m >= SCAN_FROM_MIN && m <= SCAN_TO_MIN })
      st.manual = st.manual.filter((r) => r.dl > now)
      const list = [...st.targets, ...st.manual.filter((m) => !st.targets.some((t) => keyOf(t) === keyOf(m)))]
      if (list.length) {
        st.status = `${list.length}レースをチェック中…`; paint()
        await pool(list, 2, async (r) => {
          const res = await checkOne(r)
          if (res && res.gaps) {
            for (const g of hotOf(res)) {
              const nk = `${keyOf(r)}|${g.type}|${g.combo}`
              if (!notified.has(nk)) { notified.add(nk); found.push({ r, g }) }
            }
          }
        })
      }
      st.status = `更新 ${clock()}`
    } catch (e) {
      st.status = '通信エラー（次の更新で再挑戦します）'
    }
    st.busy = false
    st.nextAt = Date.now() + INTERVAL_SEC * 1000
    paint()
    if (found.length) {
      beep()
      try { navigator.vibrate && navigator.vibrate([300, 120, 300]) } catch (e) {}
      const top = found.sort((a, b) => b.g.ratio - a.g.ratio)[0]
      toast(`${top.r.venue}${top.r.rno}R ${top.g.type} ${top.g.combo}　+${pct(top.g.ratio)}%`)
    }
    timer = setTimeout(() => run(false), INTERVAL_SEC * 1000)
  }

  keepAwake()
  paint()
  run(false)
  if (S.tab === 'are') areLoad(true)
})()
