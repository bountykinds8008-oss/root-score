// オッズの差 (Odds Gap Radar) — boatrace.jp 上で動くチェック画面
// アプリ（Android）が起動時にこのファイルを読み込んで、公式サイトの画面の上で動かします。
(async () => {
  if (location.hostname !== 'www.boatrace.jp') return
  if (window.__ogr) return
  window.__ogr = true

  const VERSION = '10.28'
  const SHARE_URL = 'https://github.com/bountykinds8008-oss/root-score/releases/latest/download/odds-app.apk'
  const BASE = '/owpc/pc/race'
  const SCAN_FROM_MIN = 0.5
  const SCAN_TO_MIN = 6
  let INTERVAL_SEC = 60
  const MAX_ODDS = 150
  // 勝ちパターン（1ヶ月のシミュレーションで回収率127.6%）：2連単・+50%以上・150倍まで
  const WIN = { type: '2連単', th: 1.5, max: 150, alertMin: 3.5 }   // 12/16夜 v10.16（回収率で決め直し）：150倍までに戻した
  const VENUES = {
    '01': '桐生', '02': '戸田', '03': '江戸川', '04': '平和島', '05': '多摩川', '06': '浜名湖',
    '07': '蒲郡', '08': '常滑', '09': '津', '10': '三国', '11': 'びわこ', '12': '住之江',
    '13': '尼崎', '14': '鳴門', '15': '丸亀', '16': '児島', '17': '宮島', '18': '徳山',
    '19': '下関', '20': '若松', '21': '芦屋', '22': '福岡', '23': '唐津', '24': '大村',
  }

  // ---------- 設定（端末に保存） ----------
  const DEF = { th: 1.5, type: 'all', sound: true, cap: true, win: true, early: 3, mult: 1, budget: 0 }
  let S = { ...DEF }
  try { S = { ...DEF, ...JSON.parse(localStorage.getItem('ogr_settings') || '{}') } } catch (e) {}
  const save = () => { try { localStorage.setItem('ogr_settings', JSON.stringify(S)) } catch (e) {} }
  // 「ボートエッジ」アプリ（Android.mode()==='simple'）：レース順に「買う目と金額」か「買わない」だけを出す
  // 12/16夜：「インもアウトも」アプリ（Android.mode()==='inout'）。ボートエッジと同じ仕組みでオッズを取り、画面と買い目だけ別
  const INOUT = (() => { try { return !!(window.Android && window.Android.mode && window.Android.mode() === 'inout') || /[?&]inout/.test(location.search) } catch (e) { return false } })()
  const SIMPLE = INOUT || (() => { try { return !!(window.Android && window.Android.mode && window.Android.mode() === 'simple') || /[?&]simple/.test(location.search) } catch (e) { return false } })()
  // ボートエッジは締切1分前に決める（12/13 Taku決定）：30秒ごとに更新し、締切1分36秒前〜で「買う／買わない」を確定して知らせる
  const ALERT_MIN = SIMPLE ? 1.6 : null
  // 12/16（v10.11、Taku「20秒前なら入力しておいて確認して押すだけならできる」）：1分前は「候補」として出し、締切約32秒前にもう一度オッズを取って「確定」する（約22〜25秒前に出る）
  //   1分前に見えたズレは締切までに86%が消えていた（12/12・13・15、ogr-data/drift.py）ので、なるべく締切に近いオッズで決める
  const FINAL_SEC = 32
  if (SIMPLE) { S.win = true; S.early = 3; INTERVAL_SEC = 30 }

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
    // 逆パターン：3連単の1点だけが、2連単・3連複のオッズから見て高すぎる（＝その1点を買う方が得）
    const fair = fairTrifecta(exacta, trio, trifecta)
    if (fair) for (const [k, o] of Object.entries(trifecta)) {
      const r = fair[k]
      if (r) gaps.push({ type: '3連単', combo: k, odds: o, syn: o / r, ratio: r, legType: '2連単・3連複から見た適正', legs: [] })
    }
    return gaps
  }
  // 3連単120通りの確率を、2連単（1・2着の組）と3連複（3艇の組）のオッズの両方に合うように割り振り直す。
  // その結果と実際の3連単オッズの比が「その1点がどれだけ得か」
  function fairTrifecta(exacta, trio, trifecta) {
    const keys = Object.keys(trifecta)
    if (keys.length < 100 || Object.keys(exacta).length < 25 || Object.keys(trio).length < 18) return null
    const norm = (o) => { let t = 0; for (const k in o) t += 1 / o[k]; const r = {}; for (const k in o) r[k] = 1 / o[k] / t; return r }
    const q = norm(trifecta), e2 = norm(exacta), t3 = norm(trio)
    const p = {}
    for (const k of keys) p[k] = 1   // 3連単のオッズは使わずに、2連単と3連複だけから組み立てる
    const pairOf = (k) => k.slice(0, 3)
    const trioOf = (k) => k.split('-').map(Number).sort((a, b) => a - b).join('=')
    for (let it = 0; it < 40; it++) {
      for (const [targ, key] of [[e2, pairOf], [t3, trioOf]]) {
        const sum = {}
        for (const k of keys) { const g = key(k); sum[g] = (sum[g] || 0) + p[k] }
        for (const k of keys) { const g = key(k); if (targ[g] && sum[g]) p[k] *= targ[g] / sum[g] }
      }
    }
    let tot = 0
    for (const k of keys) tot += p[k]
    const out = {}
    for (const k of keys) out[k] = p[k] / tot / q[k]
    return out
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
  // 出走表：艇ごとの級とモーター2連率（レース中は変わらないので1回だけ取る）
  const boatsCache = {}, titleCache = {}
  function cellLines(h) {
    return h.replace(/<br\s*\/?>|<\/(?:div|p|span|li)>/g, '\n').replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ')
      .split('\n').map((x) => x.trim()).filter(Boolean)
  }
  function parseRacelist(html) {
    const i = html.indexOf('is-tableFixed__3rdadd'); if (i < 0) return null
    const end = html.indexOf('</table>', i); const block = html.slice(i, end > 0 ? end : undefined)
    const boats = {}
    for (const tb of block.match(/<tbody[^>]*>[\s\S]*?<\/tbody>/g) || []) {
      const tr = (tb.match(/<tr[^>]*>[\s\S]*?<\/tr>/) || [])[0]; if (!tr) continue
      const c = [...tr.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)].map((m) => m[1]); if (c.length < 7) continue
      const b = (cellLines(c[0])[0] || '').replace(/[１-６]/g, (x) => String.fromCharCode(x.charCodeAt(0) - 0xFEE0))
      if (!/^[1-6]$/.test(b)) continue
      const cls = ((c[2].match(/>\s*(A1|A2|B1|B2)\s*</) || [])[1]) || ''
      const m = cellLines(c[6]).map((x) => parseFloat(x)).filter((x) => !isNaN(x))
      const g = cellLines(c[4]).map((x) => parseFloat(x)).filter((x) => !isNaN(x))
      const tb4 = (c[2].match(/toban=(\d+)/) || [])[1] || ''
      const l = cellLines(c[5]).map((x) => parseFloat(x)).filter((x) => !isNaN(x))
      boats[b] = { c: cls, m2: m.length > 1 ? m[1] : 0, g2: g.length > 1 ? g[1] : 0, gw: g.length ? g[0] : 0, lw: l.length ? l[0] : 0, t: tb4 }
    }
    return Object.keys(boats).length >= 5 ? boats : null
  }
  async function boatsOf(r, q) {
    const k = keyOf(r)
    if (boatsCache[k] === undefined) {
      try { const h = await get(`${BASE}/racelist?${q}`); boatsCache[k] = parseRacelist(h); titleCache[k] = ((h.match(/title16_titleDetail__add2020">\s*([^<\n]+)/) || [])[1] || '').trim() } catch (e) { return null }
    }
    return boatsCache[k]
  }
  // ---------- 単勝・複勝・拡連複（試験中） ----------
  const tdText = (h) => h.replace(/<[^>]+>/g, '').replace(/&nbsp;/g, '').replace(/\s+/g, '')
  const rng = (t) => { const m = t.match(/^([\d.]+)(?:-([\d.]+))?$/); return m ? [+m[1], +(m[2] || m[1])] : null }
  function parseTF(html) {
    const tan = {}, fuku = {}
    const parts = html.split('title7_mainLabel').slice(1)
    for (const p of parts) {
      const head = p.replace(/^["\s>]+/, '')
      const kind = head.startsWith('単勝') ? 'tan' : head.startsWith('複勝') ? 'fuku' : null
      if (!kind) continue
      const tbl = p.slice(0, p.indexOf('</table>'))
      for (const tb of tbl.match(/<tbody[^>]*>[\s\S]*?<\/tbody>/g) || []) {
        const c = [...tb.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)].map((m) => m[1])
        if (c.length < 3) continue
        const b = tdText(c[0]), v = rng(tdText(c[c.length - 1]))
        if (/^[1-6]$/.test(b) && v) { if (kind === 'tan') tan[b] = v[0]; else fuku[b] = v }
      }
    }
    return { tan, fuku }
  }
  function parseWide(html) {
    const out = {}
    const i = html.indexOf('oddsPoint'); if (i < 0) return out
    const tbl = html.slice(html.lastIndexOf('<table', i), html.indexOf('</table>', i))
    const body = tbl.split('<tbody').slice(1).join('<tbody')
    for (const row of body.match(/<tr[^>]*>[\s\S]*?<\/tr>/g) || []) {
      const c = [...row.matchAll(/<td([^>]*)>([\s\S]*?)<\/td>/g)]
      for (let col = 0; col < 6; col++) {
        if (2 * col + 1 >= c.length) break
        const n = c[2 * col], v = c[2 * col + 1]
        if (!v[1].includes('oddsPoint')) continue
        const a = String(col + 1), b = tdText(n[2]), o = rng(tdText(v[2]))
        if (/^[1-6]$/.test(b) && o && a !== b) out[[a, b].sort().join('=')] = o
      }
    }
    return out
  }
  // 大まかな1点が、細かい券種を合わせた倍率より+50%以上高いとき（試験中・100円）
  //   単勝 a ÷ 2連単 a-x 5点（50倍まで）／複勝 a（低い倍率）÷ 2連単 a-x・x-a 10点／拡連複 a=b（低い倍率）÷ 3連複 a=b=x 4点（50倍まで）
  //   締切時オッズの計算：単勝 136%・複勝 158〜239%・拡連複 110〜116%（2ヶ月とも）。3分前で通用するかは確認中
  function extraGaps(tf, wide, exacta, trio) {
    const syn = (os) => (os.length && os.every((o) => o) ? 1 / os.reduce((t, o) => t + 1 / o, 0) : 0)
    const B = ['1', '2', '3', '4', '5', '6'], out = []
    for (const [a, o] of Object.entries(tf.tan)) {
      const s = syn(B.filter((x) => x !== a).map((x) => exacta[`${a}-${x}`]))
      if (s && o / s >= 1.5 && o <= 50) out.push({ type: '単勝', combo: a, odds: o, ratio: o / s, syn: s, stake: 100, why: 'ext', ext: '2連単5点' })
    }
    for (const [a, [lo]] of Object.entries(tf.fuku)) {
      const s = syn(B.filter((x) => x !== a).flatMap((x) => [exacta[`${a}-${x}`], exacta[`${x}-${a}`]]))
      if (s && lo / s >= 1.5) out.push({ type: '複勝', combo: a, odds: lo, ratio: lo / s, syn: s, stake: 100, why: 'ext', ext: '2連単10点' })
    }
    for (const [k, [lo]] of Object.entries(wide)) {
      const [a, b] = k.split('=')
      const s = syn(B.filter((x) => x !== a && x !== b).map((x) => trio[[a, b, x].sort().join('=')]))
      if (s && lo / s >= 1.5 && lo <= 50) out.push({ type: '拡連複', combo: k, odds: lo, ratio: lo / s, syn: s, stake: 100, why: 'ext', ext: '3連複4点' })
    }
    return out
  }
  // 直前情報：展示タイムと部品交換。「大きな整備（クランク・シリンダ・キャリボディ・ピストン）をしたのに展示が真ん中より0.04秒以上遅い艇」を出す
  //   2ヶ月とも、オッズの見立てより2着以内に来ていない（実際÷見立て 0.55・0.67）。この艇を1・2着に入れない2連単に絞ると、2ヶ月とも利益が増えた
  function weakBoats(html) {
    const ex = {}, parts = {}, tilt = {}, st = {}
    for (const tb of html.match(/<tbody class="is-fs12[^"]*">[\s\S]*?<\/tbody>/g) || []) {
      const row = (tb.match(/<tr[^>]*>([\s\S]*?)<\/tr>/) || [])[1]; if (!row) continue
      const raw = [...row.matchAll(/<td[^>]*>([\s\S]*?)<\/td>/g)].map((m) => m[1])
      const c = raw.map((h) => h.replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim())
      const b = (c[0] || '').replace(/[１-６]/g, (x) => String.fromCharCode(x.charCodeAt(0) - 0xFEE0)).slice(0, 1)
      if (!/^[1-6]$/.test(b)) continue
      const t = parseFloat(c[4]); if (t > 5 && t < 9) { ex[b] = t; const tl = parseFloat((c[5] || '').replace(/[^\d.-]/g, '')); if (!isNaN(tl)) tilt[b] = tl }
      parts[b] = [...(raw[7] || '').matchAll(/<li[^>]*>([\s\S]*?)<\/li>/g)].map((m) => m[1].replace(/<[^>]+>/g, '').trim()).filter(Boolean)
    }
    for (const m of html.matchAll(/table1_boatImage1Number[^>]*>\s*(\d)\s*<[\s\S]*?table1_boatImage1Time[^>]*>([^<]*)</g)) if (m[2].trim()) st[m[1]] = m[2].trim()
    const v = Object.values(ex).sort((p, q) => p - q)
    if (v.length < 5) return []
    const med = v.length === 6 ? (v[2] + v[3]) / 2 : v[Math.floor(v.length / 2)]
    const out = Object.keys(ex).filter((b) => ex[b] >= med + 0.04 && (parts[b] || []).some((p) => /クランク|シリンダ|キャリボ|ピストン/.test(p)))
    if (v.length === 6) out.best = Object.keys(ex).reduce((m, b) => (ex[b] < ex[m] ? b : m))
    out.parts = parts; out.ex = ex; out.tilt = tilt; out.st = st
    if (v.length === 6) { const od = Object.keys(ex).sort((p, q) => ex[p] - ex[q]); out.rank = {}; od.forEach((b, i) => { out.rank[b] = i + 1 }) }
    const wm = html.match(/is-wind">[\s\S]*?LabelData">([^<]*)</); if (wm) out.wind = parseFloat(wm[1].replace(/[^\d.]/g, '')) || 0
    return out
  }
  // 1号艇の上乗せ（12/13から）：頭1号艇の2連単で「1号艇が売れ方より勝つ8場」か「1号艇が展示タイム1位」なら+100円（最大300円）
  //   2ヶ月の試験：11〜12月 +175,250→+197,660円、10〜11月 +77,110→+75,900円（ほぼ横ばい）
  const ONE_STRONG = ['04', '07', '08', '09', '17', '21', '23', '24']   // 平和島・蒲郡・常滑・津・宮島・芦屋・唐津・大村
  const weakCache = {}
  // 12/14：上乗せの上限は、50倍以下の目は500円、50倍超は300円（7〜12月の6ヶ月すべてで利益が増え、回収率129.1→130.7%）
  const capOf = (o) => (o <= 50 ? 500 : 300)
  // 12/13追加：そのコースで「1着型」（1着率が平均の1.25倍超・2・3着率は平均未満）の選手が頭の2連単は外す
  //   2ヶ月：消した目の回収率 102%/72%（全体146%/132%）。利益 +386,310→+386,510円、+185,510→+202,910円
  let TYPE1 = null
  // 12/16夜 v10.17（タクゾーさんの最初の案：見た目や名前で人気が先に立つ選手）：選手ごとの「人気と実力のずれ」で人気先行（男女それぞれ下位2割）の選手が入る目は買わない（ogr-data/popbias5.py、racers/popbias.json）
  let POP = {}
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/popbias.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); POP = (await r.json()).d || {} } catch (e) {} })()
  // 12/14追加：頭がB1で、直近30日の2連対率が45%以上（調子がA級並み）の2連単は+100円（最大300円）
  //   7〜12月の6ヶ月で、その目の回収率が全体を上回ったのは5ヶ月。1着の実際÷見立ても6ヶ月とも1.02〜1.14
  let FORM = null, BAN = new Set(), FUMI = new Set(), HIKAE = new Set(), STP = null, BIRTH = {}
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/form.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); const j = await r.json(); FORM = j.d; STP = j.st || null; BIRTH = j.birth || {}; BAN = new Set(j.ban || []); FUMI = new Set(j.fumi || []); HIKAE = new Set(j.hikae || []) } catch (e) {} })()
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/type1.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); TYPE1 = (await r.json()).d } catch (e) {} })()

  // EDGE-BEGIN
  // 12/15追加（Takuさんの判断）：オッズの見立てを展示・級・勝率・モーター・調子・チルトなどで少しずつ直す計算（ogr-data/appmodel.py）で、
  //   頭の1着確率が見立ての0.90倍未満に下がる2連単は買わない。7〜12月（前半・後半で互いに判定）：利益 +891,420→+914,990円、回収率 126.6→133.4%（回収率5/6・利益3/6ヶ月で改善）
  const EDGE_STRONG = ['04', '07', '08', '09', '17', '21', '23', '24']
  function edgeRatios(EDGE, exacta, boats, w, jcd, rno, formOf) {
    if (!EDGE || !boats || !['1', '2', '3', '4', '5', '6'].every((b) => boats[b])) return null
    const ks = Object.keys(exacta).filter((k) => exacta[k] > 0); if (ks.length < 30) return null
    let tot = 0; const hp = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0 }
    for (const k of ks) { tot += 1 / exacta[k]; hp[k[0]] += 1 / exacta[k] }
    const ex = (w && w.ex) || {}, tl = (w && w.tilt) || {}, st = (w && w.st) || {}, parts = (w && w.parts) || {}
    const okex = ['1', '2', '3', '4', '5', '6'].every((b) => ex[b])
    const mean = okex ? ['1', '2', '3', '4', '5', '6'].reduce((t, b) => t + ex[b], 0) / 6 : 0
    const best = okex ? ['1', '2', '3', '4', '5', '6'].reduce((m, b) => (ex[b] < ex[m] ? b : m)) : null
    const pm = [], sc = []
    for (const b of ['1', '2', '3', '4', '5', '6']) {
      const x = boats[b], c = x.c, fm = formOf(x.t), sv = st[b] || '', sf = sv.startsWith('F')
      const mm = sv.match(/^F?L?(\.\d+|\d\.\d+)$/), stv = mm ? parseFloat(mm[1]) : null, p = hp[b] / tot
      const f = [Math.log(Math.max(p, 1e-4)), b === '2', b === '3', b === '4', b === '5', b === '6', c === 'A1', c === 'A2', c === 'B2',
        x.gw || 0, x.lw || 0, (x.m2 || 0) / 10, (fm != null ? fm : 0.3) * 10, fm == null,
        okex ? (mean - ex[b]) * 10 : 0, best === b, tl[b] || 0, stv != null && !sf ? (0.15 - stv) * 10 : 0, sf, !!(parts[b] && parts[b].length),
        b === '1' && EDGE_STRONG.includes(jcd), b === '1' && rno === 1, b === '1' && rno >= 11, b === '1' && (w && w.wind || 0) >= 5, b === '1' && best === '1', b !== '1' && (tl[b] || 0) >= 2].map(Number)
      // 12/16追加（v10.9）：年齢（生年月日は form.json の birth、公式の期別成績から）。ogr-data/agefeat.py の age_feats と同じ並び
      if (EDGE.age) {
        const bt = BIRTH[x.t], age = bt ? (Date.UTC(+hd.slice(0, 4), +hd.slice(4, 6) - 1, +hd.slice(6, 8)) - Date.UTC(+bt.slice(0, 4), +bt.slice(4, 6) - 1, +bt.slice(6, 8))) / 864e5 / 365.25 : null, k = age != null
        f.push(...[k ? (age - 40) / 10 : 0, !k, k && b !== '1' ? (age - 40) / 10 : 0, k && '456'.includes(b) && age < 25, k && b === '1' && age < 30, k && age >= 50 && (c === 'A1' || c === 'A2')].map(Number))
      }
      let s = 0; for (let i = 0; i < f.length; i++) s += EDGE.w[i] * (f[i] - EDGE.mu[i]) / EDGE.sd[i]
      pm.push(p); sc.push(s)
    }
    const mx = Math.max(...sc), e = sc.map((v) => Math.exp(v - mx)), z = e.reduce((t, v) => t + v, 0)
    const out = {}; ['1', '2', '3', '4', '5', '6'].forEach((b, i) => { out[b] = e[i] / z / pm[i] }); return out
  }
  // EDGE-END
  let EDGE = null
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/edge_age.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); EDGE = await r.json() } catch (e) {} })()
  async function scanRace(r) {
    const q = `rno=${r.rno}&jcd=${r.jcd}&hd=${hd}`
    const boats = await boatsOf(r, q)
    const [h2, h3t, h3f] = await Promise.all([get(`${BASE}/odds2tf?${q}`), get(`${BASE}/odds3t?${q}`), get(`${BASE}/odds3f?${q}`)])
    if (h2.includes('該当レースは中止')) return { error: 'レース中止' }
    const { exacta, quinella } = parse2(h2)
    const trifecta = parse3(h3t, true)
    const trio = parse3(h3f, false)
    if (!Object.keys(exacta).length || !Object.keys(trifecta).length) return { error: 'オッズ未発表' }
    const gaps = computeGaps(exacta, quinella, trifecta, trio)
    let weak = weakCache[keyOf(r)]
    if (!weak || (!weak.length && !weak.best)) { try { weak = weakBoats(await get(`${BASE}/beforeinfo?${q}`)); weakCache[keyOf(r)] = weak } catch (e) { weak = [] } }
    gaps.forEach((g) => {
      judge(g, boats); himo(g, boats, trifecta)
      if (g.type === '2連単' && !g.out && weak.length) { const [a, b] = g.combo.split('-'); if (weak.includes(a) || weak.includes(b)) g.out = `大整備なのに展示が悪い（${[a, b].filter((x) => weak.includes(x)).join('・')}号艇）` }
      // 12/16夜 v10.16（タクゾーさん「あくまで回収率」）：1号艇・風・展示1位の上乗せはやめた（5年分で回収率が下がっていた）
      if (false && g.type === '2連単' && !g.out && g.combo[0] === '1' && g.ratio >= 1.5 && (ONE_STRONG.includes(r.jcd) || weak.best === '1')) {
        g.one = ONE_STRONG.includes(r.jcd) ? '1号艇が売れ方より勝つ場' : '1号艇が展示1位'
        g.stake = Math.min(capOf(g.odds), (g.stake || 100) + 100)
      }
      // 12/13追加：風5m以上のレースのズレ目（184%/151%）と、2着がA級の2連単（145%/163%）は+100円（最大300円）
      // 12/15：2連複のズレ+100%以上は300円（2期間とも利益が増えた +57,890円・+66,240円、ogr-data/stake2.py）。2連複は最大300円
      if (g.type === '2連複' && isQuin(g)) g.stake = g.ratio >= 2 ? 300 : 100
      const ok = (g.type === '2連単' && !g.out && g.ratio >= 1.5) || (g.type === '2連複' && isQuin(g))
      if (false && ok && weak.wind >= 5) { g.windUp = weak.wind; g.stake = Math.min(capOf(g.odds), (g.stake || 100) + 100) }
      // 12/14追加（7〜12月で合格）：①頭が「展示番長」で今日の展示が5・6位なら外す（利益5/6・回収率5/6ヶ月で改善）②頭が今日の展示1位なら+100円（4/6・4/6）
      if (ok && g.type === '2連単' && weak.rank) {
        const a1 = g.combo[0], rk = weak.rank[a1], t1 = boats && boats[a1] && boats[a1].t
        if (rk >= 5 && t1 && BAN.has(t1)) { g.out = '展示番長で今日の展示が悪い'; g.stake = 100 }
        else if (false && rk === 1) { g.exUp = true; g.stake = Math.min(capOf(g.odds), (g.stake || 100) + 100) }
      }
      // 12/14追加（7〜12月で利益5/6・回収率5/6ヶ月改善）：ナイター場（桐生・蒲郡・住之江・丸亀・下関・若松・芦屋・大村）の7R以降の2連単は+100円
      // 12/16夜 v10.12：ナイター7R以降の上乗せはやめた
      if (false && ok && g.type === '2連単' && !g.out && ['01', '07', '12', '15', '19', '20', '21', '24'].includes(r.jcd) && r.rno >= 7) { g.nightUp = true; g.stake = Math.min(capOf(g.odds), (g.stake || 100) + 100) }
      // 12/14追加（7〜12月で利益6/6・回収率6/6ヶ月改善）：頭が4〜6号艇で本番のスタートが展示より遅れがちな「控える型」、かつ内側の艇が「踏み込む型」なら外す
      if (ok && g.type === '2連単' && !g.out && boats && '456'.includes(g.combo[0])) {   // 12/16夜 v10.16：回収率で決め直して戻した
        const a1 = g.combo[0], t1 = boats[a1] && boats[a1].t, ti = boats[String(+a1 - 1)] && boats[String(+a1 - 1)].t
        if (t1 && ti && HIKAE.has(t1) && FUMI.has(ti)) { g.out = 'スタートを控える型で、内側が踏み込む型'; g.stake = 100 }
      }
      // 12/14追加（7〜12月で合格）：モーター2連率30%未満なのに今日の展示2位以内の艇を含む2連単は+100円。ただし大きな部品交換をした艇なら外す
      if (ok && g.type === '2連単' && !g.out && weak.rank && boats) {
        const BIG = /クランク|シリンダ|キャリボ|ピストン|リング|ギヤ|キャブ/
        const hit = (b) => boats[b] && boats[b].m2 > 0 && boats[b].m2 < 30 && weak.rank[b] <= 2
        const big = (b) => hit(b) && ((weak.parts || {})[b] || []).some((x) => BIG.test(x))
        const ab = g.combo.split('-')
        if (ab.some(big)) { g.out = 'モーターが悪く大整備したのに展示だけ良い艇'; g.stake = 100 }
        else if (ab.some(hit)) { g.motorUp = true; g.stake = Math.min(capOf(g.odds), (g.stake || 100) + 100) }
      }
      // 12/14外した：2着A級の+100円、調子がA級並みのB1の+100円（6ヶ月の検証で、全部入りの中では回収率を下げる・上乗せ先の目が当たらない）
    })
    // 12/16（v10.10、Takuさんの判断）：「頭1着型を外す」はやめた。5年分では2着1号艇と合わせてやめると5期間とも利益が増えた（合計+2,224,570円）
    if (false && TYPE1 && boats) gaps.forEach((g) => { if (g.type === '2連単' && !g.out) { const a = g.combo[0], t = boats[a] && boats[a].t; if (t && (TYPE1[t] || '').includes(a)) g.out = '頭が1着型の選手（人気しすぎ）' } })
    // 12/15追加：頭が4〜6号艇で、その選手の「いつものST」（スロー/ダッシュ別、過去400日）がレースの6人の平均より0.02秒以上遅いなら外す
    //   4〜6号艇でいつもスタートが遅い選手は、見立ての0.74倍／0.72倍しか1着にならない（買われすぎ）。外すと利益 +25,300円（7/10〜12/10）／+29,960円（2025/11〜2026/7）（ogr-data/st5.py・sttest.py）
    if (false && STP && boats) {   // 12/16夜 v10.12：スタートの遅い外枠の頭を外すのはやめた
      const pr = {}; ['1', '2', '3', '4', '5', '6'].forEach((b) => { const t = boats[b] && boats[b].t, v = t && STP[t]; if (v) pr[b] = (+b <= 3 ? v[1] : v[2]) || v[0] })
      if (Object.keys(pr).length === 6) {
        const avg = Object.values(pr).reduce((t, v) => t + v, 0) / 6
        gaps.forEach((g) => { if (g.type === '2連単' && !g.out && g.ratio >= 1.5 && '456'.includes(g.combo[0]) && pr[g.combo[0]] - avg >= 0.02) { g.out = `頭がいつもスタートの遅い選手（平均より${(pr[g.combo[0]] - avg).toFixed(2)}秒遅い）`; g.stake = 100 } })
      }
    }
    const er = edgeRatios(EDGE, exacta, boats, weak, r.jcd, +r.rno, (t) => (FORM && t && FORM[t] ? FORM[t][0] : null))
    // 12/15夜に外した：計算を作っていない期間（2025/11〜2026/7）で利益が−128,400円になったため。edge.json の cut を0にして止めている（計算の値 g.edge は残す）
    // 12/16（v10.9、Takuさんの判断）：年齢を足して係数を作り直し（ogr-data/appmodel3.py → racers/edge_age.json）、cut=0.85。
    //   前半・後半で互いに判定して 利益 +189,520円／+297,500円（v10.8 は +61,290円／+224,420円）、2023/5〜12（使っていない期間）+39,610円
    // 12/16再開（v10.8、Takuさんの判断）：係数を 2024/1/30〜2026/7/9 の12.3万Rで作り直し（ogr-data/appmodel2.py）、cut=0.80。前半・後半で互いに判定して 利益 +61,290円／+224,420円（回収率+1.8／+3.7pt）
    if (er) gaps.forEach((g) => { if (g.type === '2連単' && !g.out && g.ratio >= 1.5) { const v = er[g.combo[0]]; g.edge = v; if (EDGE.cut > 0 && v < EDGE.cut) { g.out = `計算で頭の見立てが下がる（×${v.toFixed(2)}）`; g.stake = 100 } } })
    // 12/13追加：同じ組で2連単と2連複の両方に+50%以上のズレがある「矛盾したズレ」は両方買わない（2ヶ月で2連単144点・的中1本、2連複25点・的中0本）
    const qz = new Set(gaps.filter((g) => g.type === '2連複' && g.ratio >= 1.5).map((g) => g.combo.split(/[=-]/).sort().join('')))
    const ez = new Set(gaps.filter((g) => g.type === '2連単' && g.ratio >= 1.5 && g.ratio < 3).map((g) => g.combo.split('-').sort().join('')))
    if (r.jcd === '24') gaps.forEach((g) => { g.out = '大村は買わない' })   // 12/16夜 v10.12：5年分の5期間すべてで、大村を買わないほうが利益が増えた（合計+277,990円）
    gaps.forEach((g) => {   // 12/16夜 v10.16：回収率で決め直して戻した（矛盾したズレは買わない）
      const k = g.combo.split(/[=-]/).sort().join('')
      if (g.type === '2連単' && !g.out && g.ratio >= 1.5 && qz.has(k)) g.out = '2連複にも同じ組のズレ（矛盾）'
      if (g.type === '2連複' && ez.has(k)) g.out = '2連単にも同じ組のズレ（矛盾）'
    })
    // 12/15追加（TakuさんのNo.8 券種混合）：2連複 a=b が「3連単 a-b-x 4点＋2連単 b-a」（またはその逆）を合わせた倍率より+50%以上高く、50倍までなら2連複を100円
    //   3期間とも利益が増えた：+153,220円（7/10〜12/10）／+216,350円（2025/11〜2026/7）／+387,710円（2024/7〜2025/11）（ogr-data/theme30.py）
    gaps.forEach((g) => {
      if (g.type !== '2連複' || g.out || isQuin(g) || !(g.odds <= 50)) return
      const [x, y] = g.combo.split(/[=-]/); let best = 0
      for (const [p1, p2] of [[x, y], [y, x]]) {
        const L = ['1', '2', '3', '4', '5', '6'].filter((z) => z !== x && z !== y).map((z) => trifecta[`${p1}-${p2}-${z}`]).concat([exacta[`${p2}-${p1}`]])
        if (L.every((v) => v > 0)) best = Math.max(best, g.odds * L.reduce((t, v) => t + 1 / v, 0))
      }
      if (false && best >= 1.5) { g.why = 'mix'; g.mix = best; g.sortR = 1.49; g.stake = 100 }   // 12/16夜 v10.16：券種混合はやめた（回収率を下げていた）
    })
    // 単勝・複勝・拡連複（試験中）は12/13で外した：締切3分前の記録で2日続けて回収率5割台
    // 12/15追加（ズレ以外の買い目）：蒲郡の特選・特賞（9〜12R）は5号艇の複勝を100円。2022〜2026年の5年とも回収率104〜140%（合計121%、2,075レース）（ogr-data/k5.py）
    if (r.jcd === '07' && /特選|特賞/.test(titleCache[keyOf(r)] || '')) gaps.push({ type: '複勝', combo: '5', odds: 0, syn: 0, ratio: 0, legs: [], legType: '', stake: 100, why: 'fixed', fixed: '蒲郡の特選・特賞は5号艇の複勝（5年とも104〜140%）' })
    if (boats) gaps.forEach((g) => { if ((g.type === '2連単' || g.type === '2連複') && !g.out && g.combo.split(/[=-]/).some((b) => boats[b] && POP[boats[b].t] === 'p')) g.out = '人気先行の選手が入っている' })
    return { update: updateTime(h3t) || updateTime(h2), gaps, boats, at: Date.now(), odds: { exacta, trifecta, trio } }
  }

  // ---------- 状態 ----------
  const keyOf = (r) => `${r.jcd}-${r.rno}`
  const st = {
    schedule: [], schedAt: 0, targets: [], manual: [], results: {}, prev: {},
    status: '読み込み中…', busy: false, nextAt: 0, checking: new Set(), final: {}, finalBusy: new Set(), handled: {}, cand: {},
  }
  const notified = new Set()
  // ---------- 1日の記録（買った・見送った）と結果 ----------
  // LOG = { 'YYYYMMDD': [ { id, jcd, rno, venue, dl, type, combo, odds, stake, buy, part, res } ] }
  let LOG = {}
  try { LOG = JSON.parse(localStorage.getItem('ogr_log') || '{}') } catch (e) {}
  const saveLog = () => {
    try {
      const keep = Object.keys(LOG).sort().slice(-120)   // 4ヶ月ぶん残す
      for (const k of Object.keys(LOG)) if (!keep.includes(k)) delete LOG[k]
      localStorage.setItem('ogr_log', JSON.stringify(LOG))
    } catch (e) {}
  }
  // 1レース分の買い目（基本の2連単＋上乗せの3連単）を、入力する順に並べる
  function ticketsOf(a) {
    const out = []
    const ord = { '2連単': 0, '2連複': 1, '単勝': 2, '複勝': 3, '拡連複': 4 }
    // 1レース最大5点（ズレの大きい順）：2ヶ月とも利益が増えた（11〜12月 +223,730→+224,530円、10〜11月 +93,470→+96,820円）
    a.gs.filter((g) => g.why !== 'fixed').sort((p, q) => (q.sortR || q.ratio) - (p.sortR || p.ratio)).sort(   // 12/16夜 v10.12：1レース最大5点はやめた
      (p, q) => (p.type === q.type ? p.combo.localeCompare(q.combo) : (ord[p.type] ?? 9) - (ord[q.type] ?? 9))).forEach((g) => {
      if (g.why === 'ext') out.push({ id: `${g.type}|${g.combo}`, type: g.type, combo: g.combo, odds: g.odds, stake: 100, part: `${g.type}（試験中）`, g })
      else if (g.type === '2連複') out.push({ id: `Q|${g.combo}`, type: '2連複', combo: g.combo, odds: g.odds, stake: g.stake || (g.ratio >= 2 ? 300 : 100), part: g.why === 'mix' ? '券種混合の2連複' : '2連複', g })   // ズレ+100%以上は300円（12/15）・風5m以上は+100円（最大300円）
      else out.push({ id: `2|${g.combo}`, type: '2連単', combo: g.combo, odds: g.odds, stake: g.stake || 100, part: g.huge ? '大口ズレ（試験中）' : '基本', g })
    })
    a.gs.filter((g) => g.himo && g.type === '2連単' && out.some((t) => t.g === g)).sort((p, q) => p.himo.combo.localeCompare(q.himo.combo)).forEach((g) => {
      if (!out.some((t) => t.combo === g.himo.combo)) out.push({ id: `3|${g.himo.combo}`, type: '3連単', combo: g.himo.combo, odds: g.himo.odds, stake: 100, part: '上乗せ（試験中）', g })
    })
    a.gs.filter((g) => g.why === 'fixed').forEach((g) => out.push({ id: `F|${g.type}|${g.combo}`, type: g.type, combo: g.combo, odds: 0, stake: 100, part: '蒲郡特選の複勝', g }))
    // 12/13追加：レベル5・4のレースは2連単・2連複を+100円（最大300円）。2ヶ月とも回収率が上がった（143→146%、128→132%）
    if (false && levelOf(out) >= 4) out.forEach(   // 12/16夜 v10.16：レベル4・5の+100円はやめた
     (t) => { if (t.type !== '3連単' && !(t.g && (t.g.why === 'fixed' || t.g.why === 'mix'))) { t.stake = Math.min(t.type === '2連複' ? 300 : capOf(t.odds), t.stake + 100); t.lvUp = true } })
    // 12/15追加：レベル5のレースは2連単・2連複をさらに+200円（最大500円）。条件の総当たりで両期間とも約170%と分かった（7/10〜12/10 1,852点170%・2025/11〜2026/7 1,758点168%）
    //   +200円で利益 +244,900円（6/6ヶ月）／+227,880円（7/9ヶ月）（ogr-data/level5.py）
    // 12/15夜（Takuさんの案）：レベル5は2連単・2連複を全部1,000円に。1,000円で利益 +863,040円（7/10〜12/10、6/6ヶ月）／+736,440円（2025/11〜2026/7、7/9ヶ月）（ogr-data/level5b.py）
    if (levelOf(out) === 5) out.forEach((t) => { if (t.type !== '3連単' && !(t.g && (t.g.why === 'fixed' || t.g.why === 'mix'))) { t.stake = 1000; t.lv5Up = true } })
    // 12/16夜 v10.13（タクゾーさん）：土台の目が次の条件に当てはまれば、1つにつき+100円（5年分の5期間すべてで利益が増えた）
    //   1〜4R +1,875,280円／ズレ+100%以上 +724,800円／2連単50倍以下 +822,740円／2着1号艇の2連単 +146,350円（ogr-data/BASE.md 12/16夜）
    out.forEach((t) => {
      if (!t.g || t.g.why === 'fixed' || t.type === '3連単') return
      const mix = t.g.why === 'mix'
      const up = (!mix && t.g.ratio >= 2) + (t.type === '2連単' && t.combo.split('-')[1] === '1')   // 12/16夜 v10.16：1〜4R・50倍以下の+100円はやめた（回収率で決め直し）
      if (up) { t.stake += 100 * up; t.condUp = up }
    })
    // 12/16夜（タクゾーさん「点数が少ない分、100円じゃなく1,000円にすりゃいい」）：金額の倍率（×1・×3・×5・×10）。回収率は変わらず、利益が倍率分になる
    const M = +(S.mult || 1); if (M > 1) out.forEach((t) => { t.stake *= M })
    // 12/16夜（タクゾーさん「1日1万・2万使うなら、エッジのどこに張るか。長い目で回収率の高いところに集め続ける」）：1日の予算を選ぶと、ランクで金額を決める
    //   S＝2連単でズレ+100%以上か、計算が頭を1.05倍以上に上げた目（5年分 約130%・1日約11点）、A＝2連単ズレ+70%以上・2連複ズレ+100%以上（約129%・約12点）、B＝それ以外（約110%）は買わない
    //   予算1万円で S 700円・A 200円 → 5年分（締切オッズ）で回収率129.4%・1日平均 約+2,900円（負ける日は約6割）
    // 12/16夜 v10.20（タクゾーさん「SとAだけやりゃいい。回収率を下げるBをなんで薄く買わせるんだ」）：いつでもS・Aの目だけ。Bは出さない
    const BUD = +(S.budget || 0)
    const tierOf = (t) => { const g = t.g || {}; if (t.type === '2連単' && ((g.edge || 0) >= 1.05 || g.ratio >= 2)) return 'S'; if ((t.type === '2連単' && g.ratio >= 1.7) || (t.type === '2連複' && g.why !== 'mix' && g.ratio >= 2)) return 'A'; return 'B' }
    // 12/17 v10.22（タクゾーさん「入れましょう」）：SLITと同じ「荒れる・堅い」の分け方。頭1号艇の2連単は買わない、2連複は荒れるレースだけ
    //   荒れる・堅いは、SLITの採点のうちオッズ（3連単）で決まる部分で判定（ogr-data/slitproxy.py、実際のSLITとの一致89.5%）。5年分 135.1%→142.7%
    const res0 = a.r ? st.results[keyOf(a.r)] : null
    const areR = slitAre(res0 && res0.odds && res0.odds.trifecta)
    // 12/18 v10.27（タクゾーさん「基準が厳しすぎて確かめるのに何年もかかる」）：荒れる・堅いの分けをやめ、S・Aを全部出す。5年分 136%→135%（100円均一）で、点数は1日約11→22点。100%超えと言い切れるまで約198日→約79日（ogr-data/BASE.md）
    const SPLIT = false
    const keep = out.filter((t) => tierOf(t) !== 'B' && !(SPLIT && t.type === '2連単' && t.combo[0] === '1') && !(SPLIT && t.type === '2連複' && areR === false))
    keep.forEach((t) => { t.tier = tierOf(t); if (BUD > 0) t.stake = Math.max(100, Math.round(BUD * (t.tier === 'S' ? 0.07 : 0.02) / 100) * 100) })
    // 12/19 v10.28（タクゾーさん「回収率100を超える目だけにしてください」）：レベル1のレースは買わない
    //   5年分（2021/12〜2026/12/11・締切オッズ）で、S・Aの種類（券種・頭1・倍率の帯）はすべて100%超え。100%を割ったのはレベル1だけ（1,561点・100円均一 99.4%・アプリの金額 90.1%、5期間中4期間で100%未満）
    //   a.lv：1つの目だけで呼ぶとき（通知・音の判定）は、レースのレベルを外から渡す
    if ((a.lv != null ? a.lv : levelOf(out)) === 1) return []
    return keep
  }
  const lvOfGs = (gs) => levelOf(gs.filter((g) => g.why !== 'fixed').map((g) => ({ type: g.type, odds: g.odds, g })))
  // SLITの「荒れる（true）／堅い（false）」をオッズだけで（are.js の採点のオッズの部分。選手・展示などの点は一定の値：頭・紐100、堅さ30）
  function slitAre(tri) {
    const ent = Object.entries(tri || {}).filter(([, o]) => o > 0)
    if (ent.length < 60) return null
    const clamp = (v) => Math.max(0, Math.min(100, v)), lin = (x, x0, x1) => clamp(((x - x0) / (x1 - x0)) * 100)
    const favPts = (o) => { const x = Math.log(o), pts = [[Math.log(7), 100], [Math.log(10), 97], [Math.log(15), 82], [Math.log(20), 66], [Math.log(40), 25], [Math.log(80), 0]]; if (x <= pts[0][0]) return 100; for (let i = 1; i < pts.length; i++) if (x <= pts[i][0]) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; return y0 + ((x - x0) / (x1 - x0)) * (y1 - y0) } return 0 }
    let tot = 0, w1 = 0, hi = 0; for (const [k, o] of ent) { tot += 1 / o; if (k[0] === '1') w1 += 1 / o; if (o >= 80) hi += 1 / o }
    const p1 = w1 / tot, pmk = hi / tot, fav = Math.min(...ent.map(([, o]) => o)), one = ent.filter(([k]) => k[0] === '1').map(([, o]) => o), fav1 = one.length ? Math.min(...one) : null
    const mHead = lin(0.75 - p1, 0, 0.55) * 0.7 + lin(Math.log(fav), Math.log(4), Math.log(40)) * 0.3
    const mHimo = fav1 ? lin(Math.log(fav1), Math.log(5), Math.log(30)) : 0
    const mKata = favPts(fav) * 0.75 + lin(p1, 0.45, 0.78) * 0.25
    const headS = 100 * 0.55 + mHead * 0.45, himoS = 100 * 0.55 + mHimo * 0.45 * (p1 >= 0.45 ? 1 : 0.4)
    const are = lin(0.932 * pmk, 0.06, 0.38) * 0.75 + Math.max(headS, himoS) * 0.25, kata = mKata * 0.75 + 30 * 0.25
    return are > kata
  }
  function logAlert(a, bought) {
    const { r } = a
    const day = LOG[hd] || (LOG[hd] = [])
    const base = { jcd: r.jcd, rno: r.rno, venue: r.venue, dl: r.dl }
    // 通知が出た時点で「見送り」として残し、「買った」を押したら「買った」に書き換える（押し忘れても記録が残る）
    for (const t of ticketsOf(a)) {
      const id = `${r.jcd}-${r.rno}|${t.type}|${t.combo}`
      const buy = bought && !(a.off && a.off[t.id])
      const old = day.find((x) => x.id === id)
      if (old) { if (bought !== null) { old.buy = buy; old.stake = t.stake } continue }
      day.push({ id, ...base, type: t.type, combo: t.combo, odds: t.odds, stake: t.stake, buy: !!buy, part: t.part })
    }
    saveLog()
  }
  // 結果ページ：3連単・2連単の当たり目と払戻（100円あたり）
  function parseResult(html) {
    const out = {}
    for (const [t, n] of [['3連単', 3], ['2連単', 2], ['2連複', 2], ['単勝', 1], ['複勝', 1], ['拡連複', 2]]) {
      const i = html.indexOf('>' + t + '</td>'); if (i < 0) continue
      const seg = html.slice(i, html.indexOf('</tbody>', i))
      const list = []
      for (const m of seg.matchAll(/numberSet1_row">([\s\S]*?)<\/div>[\s\S]*?is-payout1">&yen;([\d,]+)/g)) {
        const nums = [...m[1].matchAll(/numberSet1_number[^>]*>(\d)</g)].map((x) => x[1])
        if (nums.length !== n) continue
        const sorted = t === '2連複' || t === '拡連複'
        list.push({ combo: sorted ? nums.slice().sort().join('=') : nums.join('-'), pay: +m[2].replace(/,/g, '') })
      }
      if (list.length) { out[t] = list[0]; out[t + '#'] = list }
    }
    return Object.keys(out).length ? out : null
  }
  async function fillResults(day, dhd) {
    const need = [...new Set(day.filter((x) => !x.res && x.dl < Date.now() - 8 * 60e3).map((x) => `${x.jcd}|${x.rno}`))]
    if (!need.length) return false
    // 12/16夜：「今日の結果」が重い（レースごとに結果ページを取るので、全部そろうまで画面が変わらなかった）→ 4本ずつ取り、3レースごとに画面を更新
    let done = 0; st.resProg = `結果を取得中 0/${need.length}`; paint()
    await pool(need, 4, async (k) => {
      const [jcd, rno] = k.split('|')
      try {
        const html = await get(`${BASE}/raceresult?rno=${rno}&jcd=${jcd}&hd=${dhd}`)
        const res = parseResult(html)
        const stop = /レース中止|返還/.test(html) && !res
        if (res || stop) day.filter((x) => `${x.jcd}|${x.rno}` === k).forEach((x) => { x.res = res || { stop: 1 } })
      } catch (e) {}
      done++; st.resProg = done < need.length ? `結果を取得中 ${done}/${need.length}` : ''
      if (done % 3 === 0) paint()
    })
    st.resProg = ''; saveLog(); return true
  }
  const payOf = (x) => {
    if (!x.res) return 0
    if (x.res.stop) return x.stake
    const list = x.res[x.type + '#'] || (x.res[x.type] ? [x.res[x.type]] : [])
    const hit = list.find((h) => h.combo === x.combo)
    return hit ? hit.pay * x.stake / 100 : 0
  }
  st.alerts = []  // 大きく出す買い目（1つずつ）
  st.view = 'main'; st.dayKey = null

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
  // 12/16夜（タクゾーさん）：音とバイブはエッジオンザボートだけ。オッズの差・KINGの買い時・インもアウトもは鳴らさない（画面だけ）
  const NOISY = SIMPLE && !INOUT
  function beep(big) {
    if (!NOISY || !S.sound || !audio) return
    try {
      if (audio.state === 'suspended') audio.resume()
      const t = audio.currentTime
      ;(big ? [0, 0.18, 0.5, 0.68, 1.0, 1.18] : [0, 0.18]).forEach((d) => {
        const o = audio.createOscillator(), g = audio.createGain()
        o.frequency.value = 1320; if (big) o.type = 'square'; o.connect(g); g.connect(audio.destination)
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
  const typeOk = (g) => S.win ? (g.type === WIN.type || g.type === '2連複' || g.why === 'ext' || g.why === 'fixed') : (S.type === 'all' || g.type === S.type)
  // 人気先行のA級：2〜6号艇で、A1・A2なのにモーター2連率30%未満（2ヶ月とも見立てより1〜2割勝っていない）
  const badA = (boats, b) => !!(boats && b !== '1' && boats[b] && /^A/.test(boats[b].c) && boats[b].m2 > 0 && boats[b].m2 < 30)
  // 2連単の勝ちパターンの中身を判定する
  //   外す：頭が6号艇／ズレ+200%以上／頭がB2（2着1号艇は v10.10 で外すのをやめた）
  //   金額：人気先行のA級がいて、その艇を1・2着に入れない目は200円、さらにズレ+100%以上なら300円
  function judge(g, boats) {
    g.stake = 100; g.out = ''; g.badA = []
    if (g.type === '2連複') { g.why = 'quin'; return }
    if (g.type !== '2連単') return
    const [a, b] = g.combo.split('-')
    if (boats && boats[a] && boats[a].c === 'B2') g.out = '頭がB2'   // 12/16夜 v10.12：頭6号艇も買う（5年分で+199,320円）
    // 12/16（v10.10、Takuさんの判断）：2着1号艇は外さない。5年分（2021/12〜2026/7、5期間）で外すのをやめると5期間とも利益が増えた（合計+912,780円、ogr-data/validate6.py）
    g.badA = boats ? Object.keys(boats).filter((x) => badA(boats, x)) : []
    // +200%以上は「大口ズレ（試験中）」：2ヶ月で17点・当たり0本だったが、数が少ないので100円で拾っておく
    g.huge = g.ratio >= 3
    if (g.huge) { g.stake = 100; g.why = 'huge'; g.out = 'ズレ+200%以上（大口ズレ・12/13で外した）'; return }
    // A級の条件と、ズレの大きさ（+70%以上で200円・+100%以上で300円）の、大きい方を使う
    //   2ヶ月とも利益が増えた形：11〜12月 +155,310→+161,860円、10〜11月 +25,220→+53,920円
    const byA = 100   // 12/16夜 v10.16：人気先行A級の金額アップはやめた
    const byGap = g.ratio >= 2 ? 300 : g.ratio >= 1.7 ? 200 : 100
    // オッズで分ける（v6.3）：50倍以下は1段上げ（最大300円）、50倍を超える目は100円に抑える
    //   2ヶ月とも利益が増えた形：11〜12月 +161,260→+174,550円、10〜11月 +53,020→+75,810円
    if (g.odds <= 50) {
      g.stake = Math.min(300, Math.max(byA, byGap) + 100)
      // 12/15追加：ズレ+100%以上・50倍以下は400円（レベル5の+100円で500円）。2期間とも利益が増えた（7/10〜12/10 +50,880円・2025/11〜2026/7 +37,820円、ogr-data/stake2.py）
      // 12/16夜 v10.12：400円はやめた（レベル5の1,000円と重なって効果0）
      g.why = byA >= byGap && byA > 100 ? 'A' : byGap > 100 ? 'gap' : 'low'
    } else {
      g.stake = 100
      g.why = 'high'
    }
  }
  // 紐の上乗せ（試験中）：2連単 a-b の3着4艇の力（全国2連率＋モーター2連率の半分）の差が35以内なのに、
  // 1艇だけ兄弟の真ん中のオッズの2倍以上ついている3連単 a-b-x を100円足す（300倍まで）
  //   2ヶ月のシミュレーション：11〜12月 323%（293点・的中6）、10〜11月 206%（226点・的中4）
  function himo(g, boats, tri) {
    g.himo = null
    if (g.type !== '2連単' || !boats) return
    const [a, b] = g.combo.split('-')
    const legs = ['1', '2', '3', '4', '5', '6'].filter((x) => x !== a && x !== b).map((x) => ({ x, o: tri[`${a}-${b}-${x}`], p: boats[x] ? boats[x].g2 + boats[x].m2 * 0.5 : null }))
    if (legs.some((l) => !l.o || l.p == null)) return
    const ps = legs.map((l) => l.p)
    if (Math.max(...ps) - Math.min(...ps) > 35) return
    const os = legs.map((l) => l.o).sort((p, q) => p - q)
    const med = (os[1] + os[2]) / 2
    const top = legs.reduce((m, l) => (l.o > m.o ? l : m))
    if (top.o / med >= 2 && top.o <= 300) g.himo = { combo: `${a}-${b}-${top.x}`, odds: top.o, r: top.o / med }
  }
  // 勝ちパターン2（v7.0）：2連複のズレ。2連複 a=b が、2連単 a-b と b-a を合わせた倍率より+50%以上高く、
  //   1号艇を含み、150倍まで → 2連複を100円。2ヶ月とも113%（11〜12月 1,886点・的中214、10〜11月 1,195点・的中153）
  const isQuin = (g) => g.type === '2連複' && !g.out && g.ratio >= 1.5 && g.odds <= 150 && g.combo.split(/[=-]/).includes('1')
  const isWin = (g) => (g.type === WIN.type && g.ratio >= WIN.th && g.odds <= WIN.max && !g.out) || isQuin(g) || g.why === 'ext' || g.why === 'fixed' || (g.why === 'mix' && !g.out)
  // 1ヶ月のシミュレーションでは150倍を超える目は回収率78%だったので、ふだんは150倍までにしぼる（切り替え可）
  const hotOf = (res) => res.gaps.filter((g) => S.win ? isWin(g) : (typeOk(g) && g.ratio >= S.th && (!S.cap || g.odds <= MAX_ODDS))).sort((a, b) => b.ratio - a.ratio)
  const coldOf = (res) => S.win ? [] : res.gaps.filter((g) => typeOk(g) && g.type !== '3連単' && g.ratio <= 1 / S.th && g.syn <= MAX_ODDS).sort((a, b) => a.ratio - b.ratio).slice(0, 5)

  function shareText(r, g) {
    if (g.type === '3連単') return `【オッズの差】${r.venue}${r.rno}R（締切${r.deadline}）\n3連単 ${g.combo}：${f1(g.odds)}倍\n2連単・3連複から見た適正は${f1(g.syn)}倍（${pct(g.ratio) >= 0 ? '+' : ''}${pct(g.ratio)}%）→ この1点が割安`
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
          <div class="tt"><span class="type">${g.type}</span><span class="combo">${esc(g.combo)}</span>${g.type === '2連単' && hot && g.stake > 100 ? `<span class="stk">${g.stake}円</span>` : ''}${g.out ? `<span class="outx">外す：${esc(g.out)}</span>` : ''}</div>
          <div class="sub">${g.type === '3連単' ? `2連単・3連複から見ると ${f1(g.syn)}倍が適正` : `${g.legType}${g.legs.length}点に分けると ${f1(g.syn)}倍相当`}</div>
        </div>
        <div class="gr">
          <div class="odds">${f1(g.odds)}<small>倍</small></div>
          <div class="badge">${trend}${p >= 0 ? '+' : ''}${p}%</div>
        </div>
      </summary>
      <div class="more-in">
        <div class="per">100円あたりの払戻　<b>1点 ${yen(g.odds * 100)}円</b>　／　${g.type === '3連単' ? '適正なら' : '分けて'} ${yen(g.syn * 100)}円</div>
        ${g.type === '3連単' ? '<div class="per" style="font-size:12px;color:var(--dim)">2連単（1・2着の組）と3連複（3艇の組）のオッズの両方に合わせて計算した、この1点の適正オッズとの差です。</div>' : ''}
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
        : `<div class="muted">+${pct(S.win ? WIN.th : S.th)}%以上のオッズの差なし${best ? `（いちばん大きいのは ${best.type} ${esc(best.combo)} ${pct(best.ratio) >= 0 ? '+' : ''}${pct(best.ratio)}%）` : ''}</div>`}
      ${cold.length ? `<details class="morebox" data-k="${keyOf(r)}|cold"><summary>逆のオッズの差（分けて買う方が得）${cold.length}件</summary>${cold.map((g) => gapRow(r, g, false)).join('')}</details>` : ''}
    </section>`
  }

  const hasTB = () => { try { return !!(window.Android && window.Android.hasTeleboat && window.Android.hasTeleboat()) } catch (e) { return false } }
  function openTB(a) {
    try {
      if (!a) { window.Android.openTeleboat(''); return }
      const ts = ticketsOf(a).filter((t) => !(a.off && a.off[t.id]))
      const lines = ts.map((t) => `${({ '3連単': '3単', '2連複': '2複', '2連単': '2単', '単勝': '単勝', '複勝': '複勝', '拡連複': 'ワイド' })[t.type] || t.type} ${t.combo.replace(/-/g, '→').replace(/=/g, '＝')}  ${t.stake}円`)
      const total = ts.reduce((s, t) => s + t.stake, 0)
      window.Android.openTeleboat(JSON.stringify({ jcd: a.r.jcd, venue: a.r.venue, rno: a.r.rno, dl: a.r.dl, type: `${ts.length}点・合計${total}円`, combo: '', lines, odds: '', amount: total, extra: '' }))
    } catch (e) { try { window.Android.openTeleboat('') } catch (e2) {} }   // 買い目が作れなくてもテレボートは開く
  }
  function alertHTML() {
    st.alerts = st.alerts.filter((x) => ticketsOf(x).length)   // 12/17 v10.23：買う目が0点の窓は出さない
    const a = st.alerts[0]; if (!a) return ''
    const { r } = a
    a.off = a.off || {}
    const ts = ticketsOf(a)
    const on = ts.filter((t) => !a.off[t.id])
    const total = on.reduce((t, x) => t + x.stake, 0)
    const big = a.gs.some((g) => g.ratio >= 2)
    const box = (c) => /^[1-6]$/.test(c) ? `<span class="bt b${esc(c)}">${esc(c)}</span>` : c.includes('=') ? c.split('=').map((n) => `<span class="bt b${esc(n)}">${esc(n)}</span>`).join('<span class="ar">＝</span>') : c.split('-').map((n) => `<span class="bt b${esc(n)}">${esc(n)}</span>`).join('<span class="ar">→</span>')
    const why0 = (g) => g.why === 'fixed' ? g.fixed : g.why === 'mix' ? `3連単4点＋2連単の裏を合わせるより+${pct(g.mix)}%高い（券種混合）` : g.why === 'ext' ? `${g.ext}を合わせるより+${pct(g.ratio)}%高い${g.type === '単勝' ? '' : '（低い倍率で計算）'}` : g.why === 'quin' ? `2連単2点を合わせるより+${pct(g.ratio)}%高い` : g.why === 'huge' ? `ズレ+${pct(g.ratio)}%（大口ズレ・試験中）` : g.why === 'low' ? `+${pct(g.ratio)}%・50倍以下なので1段上げ` : g.why === 'high' ? `+${pct(g.ratio)}%・50倍超なので100円` : g.why === 'A' ? `人気先行のA級（${g.badA.map((x) => `${x}号艇`).join('・')}）を外した目` : g.why === 'gap' ? `ズレ+${pct(g.ratio)}%` : `+${pct(g.ratio)}%`
    const why = (g) => why0(g) + (g.one ? `＋${g.one}で+100円` : '') + (g.windUp ? `＋風${g.windUp}mで+100円` : '') + (g.a2 ? `＋2着${g.a2}で+100円` : '') + (g.exUp ? '＋頭が展示1位で+100円' : '') + (g.motorUp ? '＋モーターは悪いが展示が良い艇入りで+100円' : '') + (g.nightUp ? '＋ナイター後半で+100円' : '')
    
    const rows = ts.map((t, i) => `
      <div class="tk ${a.off[t.id] ? 'off' : ''}" data-act="tk" data-id="${esc(t.id)}">
        <div class="tkn">${i + 1}</div>
        <div class="tkm"><div class="tkt">${t.type}${t.part === '基本' || t.part === '2連複' ? '' : ` <span class="tst">${t.g && t.g.why === 'fixed' ? '蒲郡特選' : t.g && t.g.why === 'ext' ? '試験中' : t.g && t.g.huge ? '大口ズレ・試験中' : '上乗せ・試験中'}</span>`}</div><div class="tkb">${box(t.combo)}</div>
          <div class="tks">${t.odds ? f1(t.odds) + '倍 ・ ' : ''}${t.type === '3連単' ? '紐の力が近いのに売れていない' : why(t.g)}</div></div>
        <div class="tkr"><div class="tky ${t.stake > 100 ? 'up' : ''}">${t.stake}円</div><div class="tkc">${a.off[t.id] ? '買わない' : '✓ 買う'}</div></div>
      </div>`).join('')
    return `<div class="ov"><div class="ovc">
      <div class="ovlv">${lvTag(levelOf(ts))}</div>      ${big ? '<div class="ovbig">大ズレあり</div>' : ''}<div class="ovt">${a.final ? '買い目（確定）' : '買い目の候補（締切20秒前ごろに確定）'} ${st.alerts.length > 1 ? `<span class="dim">（このあと${st.alerts.length - 1}レース）</span>` : ''}</div>
      <div class="ovv">${esc(r.venue)} ${r.rno}R</div>
      <div class="ovcd">締切まで <span class="cd" data-dl="${r.dl}">--:--</span></div>
      <div class="tks2">上から順に入れてください。押すと「買わない」に切り替わります</div>
      <div class="tklist">${rows}</div>
      <div class="ovtot">${on.length}点 ・ 合計 <b>${total}円</b></div>
      ${hasTB() ? `<button class="btn tbb big" data-act="al-tb">テレボートを開く（買い目の吹き出し付き）</button>` : ''}
      <button class="btn primary big" data-act="al-done">買った</button>
      <button class="btn ghost big" data-act="al-skip">見送る</button>
    </div></div>`
  }


  const chip = (act, val, label, on) => `<button class="chip ${on ? 'on' : ''}" data-act="${act}" data-v="${val}">${label}</button>`

  function sumOf(xs) {
    const done = xs.filter((x) => x.res)
    const cost = done.reduce((t, x) => t + x.stake, 0), back = done.reduce((t, x) => t + payOf(x), 0)
    return { n: xs.length, done: done.length, hit: done.filter((x) => payOf(x) > 0 && !(x.res && x.res.stop)).length, cost, back, wait: xs.length - done.length }
  }
  function sumCard(title, xs, strong) {
    const s = sumOf(xs)
    if (!s.n) return `<div class="sc"><div class="sct">${title}</div><div class="muted">まだありません</div></div>`
    const roi = s.cost ? Math.round(s.back / s.cost * 1000) / 10 : 0, pl = s.back - s.cost
    return `<div class="sc ${strong ? 'big' : ''}"><div class="sct">${title}</div>
      <div class="scg"><div><b>${s.done}</b><span>点</span></div><div><b>${s.hit}</b><span>的中</span></div><div><b class="${roi >= 100 ? 'pos' : 'neg'}">${s.cost ? roi : '-'}</b><span>%回収</span></div></div>
      <div class="scm">使った ${yen(s.cost)}円 → 払戻 ${yen(s.back)}円　<b class="${pl >= 0 ? 'pos' : 'neg'}">${pl >= 0 ? '+' : ''}${yen(pl)}円</b>${s.wait ? `<br><span class="dim">結果待ち ${s.wait}点</span>` : ''}</div></div>`
  }
  // サーバーの自動記録（締切3分前のオッズで勝ちパターンを全部買っていたら）。アプリを開いていなくても残る
  const REP = {}
  async function loadRep(d) {
    if (REP[d] && ((REP[d].ok && d !== hd) || Date.now() - REP[d].at < 10 * 60e3)) return
    REP[d] = { ...(REP[d] || {}), at: Date.now() }   // 今日の分は10分ごとに取り直す（前の数字は残したまま）
    try {
      const r = await fetch(`https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/live/rep-${d}.json?t=${Math.floor(Date.now() / 60e3)}`, { cache: 'no-store' })
      if (r.ok) { REP[d] = { at: Date.now(), ok: true, data: await r.json() }; paint() }
    } catch (e) {}
  }
  function repHTML(d) {
    const R0 = REP[d]
    if (!R0 || !R0.ok) return `<div class="sc"><div class="sct">自動の記録（1分前のオッズでアプリの目を全部買っていたら）</div><div class="muted">${R0 ? 'まだありません。その日のレースが全部終わったあと（夜11時ごろ）に出ます' : '読み込み中…'}</div></div>`
    const T = (R0.data.app && R0.data.app.one && R0.data.app.one.types) || {}   // 12/17 v10.24：アプリと同じ判定（1分前・S・Aだけ）
    const all = Object.values(T).reduce((a, x) => ({ n: a.n + x.n, hit: a.hit + x.hit, cost: a.cost + x.cost, back: a.back + x.back }), { n: 0, hit: 0, cost: 0, back: 0 })
    const line = (k, x) => { const roi = x.cost ? Math.round(x.back / x.cost * 1000) / 10 : 0, pl = x.back - x.cost; return `<div class="rpl"><span>${esc(k)}</span><span>${x.n}点・的中${x.hit}</span><b class="${roi >= 100 ? 'pos' : 'neg'}">${roi}%</b><span class="${pl >= 0 ? 'pos' : 'neg'}">${pl >= 0 ? '+' : ''}${yen(pl)}円</span></div>` }
    const order = ['2連単', '2連複', '1号艇の上乗せ分', '風5m以上の上乗せ分', '大口ズレ（試験中）', '単勝（試験中）', '複勝（試験中）']
    return `<div class="sc big"><div class="sct">自動の記録（締切1分前のオッズで、アプリのS・Aの目を全部買っていたら）</div>
      ${line('基本（2連単＋2連複）', ['2連単', '2連複'].reduce((a, k) => T[k] ? { n: a.n + T[k].n, hit: a.hit + T[k].hit, cost: a.cost + T[k].cost, back: a.back + T[k].back } : a, { n: 0, hit: 0, cost: 0, back: 0 }))}
      ${order.filter((k) => T[k]).map((k) => line(k, T[k])).join('')}
      ${line('全部', all)}
      <div class="dim sm">アプリを開いていなかった時間のレースも入っています。金額はアプリどおり</div></div>`
  }
  function dayHTML() {
    const k = st.dayKey || hd, day = LOG[k] || []
    const bought = day.filter((x) => x.buy)
    const days = [...new Set([hd, ...Object.keys(LOG)])].sort().reverse()
    const lbl = (d) => `${+d.slice(4, 6)}/${+d.slice(6, 8)}`
    const rows = day.slice().sort((a, b) => a.dl - b.dl).map((x) => {
      const p = payOf(x), st_ = !x.res ? '<span class="dim">結果待ち</span>' : x.res.stop ? '<span class="dim">返還</span>' : p > 0 ? `<b class="pos">的中 ${yen(p)}円</b>` : `<span class="neg">はずれ</span><span class="dim">（${esc((x.res[x.type] || {}).combo || '')}）</span>`
      return `<div class="lr ${x.buy ? '' : 'skip'}"><div><b>${esc(x.venue)} ${x.rno}R</b> <span class="dim">${x.part === '基本' || x.part === '2連複' ? '' : x.part.replace('（試験中）', '') + ' '}</span>${x.type} ${esc(x.combo)} <span class="dim">${f1(x.odds)}倍・${x.stake}円</span></div>
        <div class="lr2">${st_}<button class="chip ${x.buy ? 'on' : ''}" data-act="flip" data-id="${esc(x.id)}">${x.buy ? '買った' : '見送り'}</button></div></div>`
    }).join('')
    const totalAll = Object.values(LOG).flat().filter((x) => x.buy)
    return `
<header><div><h1>${k === hd ? '今日' : lbl(k)}の結果</h1><div class="brand">DAILY REPORT</div></div><div><button class="btn primary" data-act="main">◀ 戻る</button></div></header>
<div class="row">${days.slice(0, 14).map((d) => `<button class="chip ${d === k ? 'on' : ''}" data-act="day" data-d="${d}">${d === hd ? '今日' : lbl(d)}</button>`).join('') || ''}</div>
${st.resProg ? `<div class="stat"><span><span class="spin"></span>${esc(st.resProg)}</span></div>` : ''}
${repHTML(k)}
${sumCard('買った分（自分で「買った」を押した分）', bought, true)}
<div class="two">${sumCard('基本（2連単）', bought.filter((x) => x.part === '基本'))}${sumCard('2連複', bought.filter((x) => x.part === '2連複'))}${sumCard('試験中（上乗せ・大口ズレ・単勝・複勝・拡連複）', bought.filter((x) => x.part !== '基本' && x.part !== '2連複'))}</div>
${sumCard('参考：見送った分も全部買っていたら', day)}
${sumCard(`これまでの合計（${Object.keys(LOG).length}日）`, totalAll)}
<h2>買い目ごと <span class="dim">「買った／見送り」は押すと直せます</span></h2>
<div class="list">${rows || '<div class="muted pad">この日の記録はまだありません。通知で「買った」「見送る」を押すと、ここに残ります。</div>'}</div>
<div class="note">払戻は100円あたりの配当×金額で計算しています。結果はレース終了の約8分後から取りに行きます。記録はこのスマホの中にだけ残ります。<br>v${VERSION}</div>
<div id="ogr-toast" class="toast"></div>${alertHTML()}`
  }
  // 重要度レベル（12/13）：過去2ヶ月のレースを「いちばん大きいズレ」と「50倍以下の2連単があるか」で分けた成績（11〜12月／10〜11月の回収率）
  //   5 ズレ+100%以上・50倍以下あり 146%/176%（的中22〜30%） 4 ズレ+70〜100%・50倍超だけ 159%/154%
  //   3 ズレ+50〜100%・50倍以下あり 約128%/120%  2 ズレ+100%以上・50倍超だけ 142%/107%  1 ズレ+50〜70%・50倍超だけ 137%/67%
  const LV = { 5: '絶対買って', 4: 'ぜひ買って', 3: 'できれば買って', 2: '買っても買わなくても', 1: '楽しみたいなら' }
  function levelOf(ts) {
    const gs = ts.filter((t) => t.type !== '3連単' && t.g && t.g.why !== 'fixed' && t.g.why !== 'mix')
    if (!gs.length) return 0
    const bg = Math.max(...gs.map((t) => t.g.ratio)), low = gs.some((t) => t.type === '2連単' && t.odds <= 50)
    if (low) return bg >= 2 ? 5 : 3
    return bg >= 2 ? 2 : bg >= 1.7 ? 4 : 1
  }
  const lvTag = (n) => n ? `<span class="lv lv${n}">レベル${n}<small>${LV[n]}</small></span>` : ''
  function simpleHTML() {
    const now = Date.now()
    const box = (c) => c.split(/[-=]/).map((n) => `<span class="bt b${esc(n)}">${esc(n)}</span>`).join(`<span class="ar">${c.includes('=') ? '＝' : '→'}</span>`)
    const nm = { '2連単': '2連単', '2連複': '2連複', '3連単': '3連単' }
    const races = st.schedule.filter((r) => r.dl > now).sort((a, b) => a.dl - b.dl).slice(0, 24)
    const rows = races.map((r) => {
      const k = keyOf(r), res = st.results[k], mins = (r.dl - now) / 60e3
      const head = `<div class="sh"><span class="venue">${esc(r.venue)}</span> <span class="rno">${r.rno}R</span><span class="dim">締切 ${r.deadline}</span><span class="cd" data-dl="${r.dl}">--:--</span></div>`
      if (mins > SCAN_TO_MIN) return `<div class="srow wait">${head}<div class="sv dim">締切${SCAN_TO_MIN}分前から判定</div></div>`
      if (!res || !res.gaps) return `<div class="srow wait">${head}<div class="sv dim"><span class="spin"></span>判定中</div></div>`
      const ts = ticketsOf({ gs: hotOf(res), r })
      const fin = !!st.final[k]
      if (!ts.length) return `<div class="srow ${fin ? 'no' : 'wait'}">${head}<div class="sv">${fin ? '<b class="nob">買わない</b>' : '<span class="dim">今のところ 買う目なし（締切20秒前ごろに確定）</span>'}</div></div>`
      const total = ts.reduce((t, x) => t + x.stake, 0)
      return `<section class="card sbuy ${fin ? 'fin' : ''}">${head}
        <div class="sst">${fin ? '<b class="yes">買う（確定）</b>' : '<b class="pre">買う候補（20秒前ごろに確定）</b>'}${lvTag(levelOf(ts))}<span class="stot">${ts.length}点・${total}円</span></div>
        ${ts.map((t) => {
          // 12/16夜（タクゾーさん「その時の倍率を出してくれないと、安すぎたらやめる判断ができない」）：今の倍率と、候補の時からの変化
          const ck = `${k}|${t.type}|${t.combo}`
          if (!fin && t.odds && st.cand[ck] == null) st.cand[ck] = t.odds
          const c0 = st.cand[ck], ch = fin && c0 && t.odds ? Math.round((t.odds / c0 - 1) * 100) : null
          const od = t.odds ? `<span class="sod">${f1(t.odds)}倍${ch != null && ch !== 0 ? `<i class="${ch < 0 ? 'dn' : 'up'}">${ch < 0 ? '▼' : '▲'}${Math.abs(ch)}%</i>` : ''}</span>` : ''
          return `<div class="stk2"><span class="stt">${t.tier ? `<b class="tier t${t.tier}">${t.tier}</b>` : ''}${nm[t.type] || t.type}</span><span class="stb">${box(t.combo)}</span>${od}<b class="sty">${t.stake}円</b></div>`
        }).join('')}
        ${fin ? '<div class="sm dim">倍率は確定の時点のもの。払戻は締切後の倍率で、ズレ目は締切までにさらに下がりやすい（▼＝候補の時より下がった）</div>' : ''}
        <button class="btn ghost ssh" data-act="share-race" data-r="${esc(k)}">この買い目を送る</button>
      </section>`
    }).join('')
    loadRep(hd)
    const R0 = REP[hd], sumT = (T) => Object.values(T || {}).reduce((a, x) => ({ n: a.n + x.n, cost: a.cost + x.cost, back: a.back + x.back }), { n: 0, cost: 0, back: 0 })
    const tcell = (lab, x) => { if (!x || !x.cost) return `<div><span class="dim">${lab}</span><b class="dim">--</b><i>まだ</i></div>`; const roi = Math.round(x.back / x.cost * 1000) / 10, pl = x.back - x.cost; return `<div><span class="dim">${lab}</span><b class="${roi >= 100 ? 'pos' : 'neg'}">${roi}%</b><i>${pl >= 0 ? '+' : ''}${yen(pl)}円</i></div>` }
    const D0 = R0 && R0.ok ? R0.data : null, A0 = D0 && D0.app   // 12/17 v10.24：アプリと同じ判定（S・Aだけ）の成績。前は古い買い方（レベル1〜5・上乗せ全部）で数えていて、全部マイナスに見えていた
    const today = `<section class="card ttl"><div class="sct">今日のトータル（アプリの買い目を全部買っていたら）</div><div class="tg3 tg2"><a data-act="rev" data-s="one">${tcell('1分前', A0 && A0.one)}</a><a data-act="rev" data-s="twenty">${tcell('20秒前', A0 && A0.twenty)}</a></div><div class="sm dim">S・Aの目だけ・アプリの金額どおり。結果が出たレースだけ。押すと、何をいくらで買ったかの一覧が出ます</div></section>`
    return `
<header>
  <div><h1>エッジ<small class="ot">オンザ</small>ボート</h1><div class="brand">EDGE <small class="ot">on the</small> BOAT</div></div>
  <div><button class="btn tbh" data-act="rev">振り返り</button>${hasTB() ? '<button class="btn tbh" data-act="tb">テレボート</button>' : ''}<button class="btn primary" data-act="refresh"${st.busy ? ' disabled' : ''}>${st.busy ? '<span class="spin"></span>更新中' : '更新'}</button></div>
</header>
<div class="stat"><span>${esc(st.status)}</span><span id="ogr-next">${st.busy ? '' : `次の自動更新まで ${Math.max(0, Math.round((st.nextAt - now) / 1000))}秒`}</span></div>
<div class="row" style="margin:6px 2px"><span class="dim sm" style="margin-right:6px">1日の予算</span>${[0, 10000, 20000, 30000, 50000].map((m) => `<button class="chip ${(+S.budget || 0) === m ? 'on' : ''}" data-act="budget" data-v="${m}">${m ? (m / 10000) + '万円' : 'なし'}</button>`).join('')}</div>
${+S.budget ? `<div class="sm dim" style="margin:0 2px 6px">S・Aの目に予算を配分（S ${Math.round(S.budget * 0.07)}円・A ${Math.round(S.budget * 0.02)}円）</div>` : `<div class="row" style="margin:6px 2px"><span class="dim sm" style="margin-right:6px">金額</span>${[1, 3, 5, 10].map((m) => `<button class="chip ${(+S.mult || 1) === m ? 'on' : ''}" data-act="mult" data-v="${m}">×${m}</button>`).join('')}</div>`}
${today}
${rows || '<section class="card"><div class="muted">本日の残りレースはありません</div><button class="btn primary ssh" data-act="rev">今日の振り返りを見る</button></section>'}
<button class="btn ghost ssh" data-act="share-app">このアプリを友達に送る</button>
<div class="note">締切順に並びます。締切1分半前に「候補」を出し、締切20秒前ごろに「買う」か「買わない」を確定して、もう一度音で知らせます。「買う」に出た目を、書いてある金額で買うだけです。<br>v${VERSION}</div>
<div id="ogr-toast" class="toast"></div>${alertHTML()}`
  }
  // ---------- 振り返り（レースが終わった後に、その日の成績とClaudeのひとことを見る。12/14） ----------
  const NOTE = {}
  async function loadNote(d) {
    if (NOTE[d] && (NOTE[d].ok && d !== hd || Date.now() - NOTE[d].at < 10 * 60e3)) return
    NOTE[d] = { ...(NOTE[d] || {}), at: Date.now() }
    try { const r = await fetch(`https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/live/note-${d}.json?t=${Math.floor(Date.now() / 60e3)}`, { cache: 'no-store' }); if (r.ok) { NOTE[d] = { at: Date.now(), ok: true, data: await r.json() }; paint() } } catch (e) {}
  }
  function reviewHTML() {
    const k = st.dayKey || hd
    const days = []; for (let i = 0; i < 7; i++) { const t = new Date(Date.now() + 9 * 3600e3 - i * 864e5); days.push(`${t.getUTCFullYear()}${p2(t.getUTCMonth() + 1)}${p2(t.getUTCDate())}`) }
    days.forEach((d) => loadRep(d)); loadNote(k)
    const lbl = (d) => d === hd ? '今日' : `${+d.slice(4, 6)}/${+d.slice(6, 8)}`
    const sumT = (T) => Object.values(T || {}).reduce((a, x) => ({ n: a.n + x.n, hit: a.hit + x.hit, cost: a.cost + x.cost, back: a.back + x.back }), { n: 0, hit: 0, cost: 0, back: 0 })
    const roiOf = (x) => x && x.cost ? Math.round(x.back / x.cost * 1000) / 10 : null
    const cell = (lab, x) => { const r = roiOf(x); return r == null ? `<div><span class="dim">${lab}</span><b class="dim">--</b><i>記録なし</i></div>` : `<div><span class="dim">${lab}</span><b class="${r >= 100 ? 'pos' : 'neg'}">${r}%</b><i>${x.back - x.cost >= 0 ? '+' : ''}${yen(x.back - x.cost)}円</i></div>` }
    const line = (lab, x) => { const r = roiOf(x); return `<div class="rpl"><span>${esc(lab)}</span><span>${x.n}点・的中${x.hit}</span><b class="${r >= 100 ? 'pos' : 'neg'}">${r}%</b></div>` }
    const R0 = REP[k], D = R0 && R0.ok ? R0.data : null, AP = D && D.app, O1 = AP && AP.one && AP.one.races ? AP.one : null, O2 = AP && AP.twenty && AP.twenty.races ? AP.twenty : null
    const SN = st.revSnap === 'twenty' ? 'twenty' : 'one', O = SN === 'twenty' ? O2 : O1, SNL = SN === 'twenty' ? '20秒前' : '1分前'   // 12/18 v10.26：押した方（1分前／20秒前）の買い目を出す   // 12/17 v10.24：アプリと同じ判定（S・Aだけ）
    const N = NOTE[k] && NOTE[k].ok ? NOTE[k].data : null
    // 7日間の合計（1分前）
    const wk = days.map((d) => { const a = REP[d] && REP[d].ok && REP[d].data.app && REP[d].data.app.one; return a && a.races && a.types ? sumT(a.types) : null }).filter(Boolean)
    const wsum = wk.reduce((a, x) => ({ n: a.n + x.n, hit: a.hit + x.hit, cost: a.cost + x.cost, back: a.back + x.back }), { n: 0, hit: 0, cost: 0, back: 0 })
    // レースごと（1分前に選んだ目）
    const byRace = {}
    for (const x of (O && O.rows) || []) { if (x.kind !== '2連単' && x.kind !== '2連複') continue; const key = `${x.v} ${x.r}R`; (byRace[key] = byRace[key] || []).push(x) }
    const op = st.revOpen || {}
    const races = Object.entries(byRace).map(([key, L]) => {
      const cost = L.reduce((a, x) => a + x.y, 0), back = L.reduce((a, x) => a + x.p, 0), ok = `${k}|${SN}|${key}`
      const det = op[ok] ? `<div class="rdet">${L.map((x) => `<div class="rdl"><span>${x.t}</span><b>${esc(x.t === '2連複' ? x.k.replace(/-/g, '=') : x.k.replace(/-/g, '→'))}</b><span>${f1(x.o)}倍</span><span>${yen(x.y)}円</span>${x.p ? `<b class="pos">的中 ${yen(x.p)}円</b>` : `<span class="neg">はずれ${x.w ? `（${esc(x.w)}）` : ''}</span>`}</div>`).join('')}</div>` : ''
      return `<div class="lr" data-act="revopen" data-k="${esc(ok)}"><div><b>${esc(key)}</b> <span class="dim">${L.length}点・${L.map((x) => `${x.t === '2連複' ? '複' : ''}${esc(x.k.replace(/-/g, '→'))} ${f1(x.o)}倍 ${x.y}円`).join('・')}</span></div><div class="lr2">${back ? `<b class="pos">的中 ${yen(back)}円</b>` : '<span class="neg">はずれ</span>'}<span class="dim">${yen(cost)}円 ${op[ok] ? '▲' : '▼くわしく'}</span></div>${det}</div>`
    }).join('')
    return `
<header><div><h1>${lbl(k)}の振り返り</h1><div class="brand">REVIEW</div></div><div><button class="btn primary" data-act="main">◀ 戻る</button></div></header>
<div class="row">${days.map((d) => `<button class="chip ${d === k ? 'on' : ''}" data-act="rev" data-d="${d}">${lbl(d)}</button>`).join('')}</div>
<section class="card"><div class="sct">Claudeのひとこと</div>${N ? `<div class="cnote">${(N.text || []).map((t) => `<p>${esc(t)}</p>`).join('')}</div><div class="sm dim">${esc(N.at || '')}</div>` : `<div class="sm dim">${k === hd ? '毎晩23時ごろ、その日の結果を見て書きます。' : 'この日のひとことはありません。'}</div>`}</section>
<section class="card ttl"><div class="sct">この日のトータル（アプリの買い目を全部買っていたら）</div><div class="tg3 tg2"><a data-act="revsnap" data-s="one" class="${SN === 'one' ? 'son' : ''}">${cell('1分前', O1)}</a><a data-act="revsnap" data-s="twenty" class="${SN === 'twenty' ? 'son' : ''}">${cell('20秒前', O2)}</a></div>
${wk.length ? `<div class="sm">直近${wk.length}日の合計（1分前）：<b class="${roiOf(wsum) >= 100 ? 'pos' : 'neg'}">${roiOf(wsum)}%</b>　${wsum.back - wsum.cost >= 0 ? '+' : ''}${yen(wsum.back - wsum.cost)}円</div>` : ''}</section>
${O ? `<section class="card"><div class="sct">${SNL}に買った分：${O.n}点・${yen(O.cost)}円 → ${yen(O.back)}円（${O.back - O.cost >= 0 ? '+' : ''}${yen(O.back - O.cost)}円）</div>${Object.entries(O.types || {}).map(([t, x]) => line(t, x)).join('')}</section>
<h2>レースごと <span class="dim">締切${SNL}に出た目・押すとくわしく</span></h2><div class="list">${races || '<div class="muted pad">買う目はありませんでした</div>'}</div>` : `<section class="card"><div class="muted">${R0 && !R0.ok ? 'この日の記録はまだありません。13:20ごろ・18:00ごろ・最終レースの後に更新されます。' : '<span class="spin"></span>読み込み中'}</div></section>`}
<div class="note">サーバーが記録した、その時点のオッズでアプリと同じ判定（S・Aだけ・アプリの金額）をした買い目の成績です（アプリを開いていなかった時間も入っています）。12/16以前は判定に必要なデータが記録に無いので出ません。<br>v${VERSION}</div>
<div id="ogr-toast" class="toast"></div>${alertHTML()}`
  }

  // ---------- インもアウトも（12/16夜、タクゾーさんの案） ----------
  // インが来るか分からないレース（1号艇の1着見込み20〜50%）で、
  //   イン：1号艇頭の2連単（6倍以上）と1号艇入りの3連複（8倍以上）のうち、ズレ+20%以上の目を大きい順に最大5点。金額は「どれが来ても合計くらい戻る」＝インが来てもほぼチャラ
  //   アウト：1号艇が頭でない2連単のズレ+50%以上（150倍まで）と、1号艇を含まない3連複のズレ+100%以上を、大きい順に最大6点。残りの金額を均等に
  // 締切オッズの5年分（ogr-data/inout.py）：2022 108.2%・2023 101.5%・2024 92.6%・2025 107.9%・2026 81.8%（合計ほぼ100%）。インが来た時の損益の真ん中は+80〜+200円
  const IO_T = 3000
  function inoutPlan(o) {
    const ex = o.exacta || {}, tri = o.trifecta || {}, trio = o.trio || {}
    if (Object.keys(ex).length < 30 || Object.keys(tri).length < 100) return { skip: 'オッズがそろっていない' }
    let z = 0, p1 = 0
    for (const [k, v] of Object.entries(ex)) if (v) { z += 1 / v; if (k[0] === '1') p1 += 1 / v }
    p1 = z ? p1 / z : 0
    if (p1 < 0.2 || p1 > 0.5) return { p1, skip: `1号艇の1着見込み ${Math.round(p1 * 100)}%（20〜50%のレースだけ買う）` }
    const syn = (L) => 1 / L.reduce((t, v) => t + 1 / v, 0)
    const B6 = ['1', '2', '3', '4', '5', '6'], IN = [], OUT = []
    for (const [k, v] of Object.entries(ex)) {
      const [a, b] = k.split('-'); const L = B6.filter((x) => x !== a && x !== b).map((x) => tri[`${a}-${b}-${x}`])
      if (!v || L.some((x) => !x)) continue
      const g = v / syn(L)
      if (a === '1' && v >= 6 && g >= 1.2) IN.push({ type: '2連単', k, o: v, g })
      if (a !== '1' && v <= 150 && g >= 1.5) OUT.push({ type: '2連単', k, o: v, g })
    }
    for (const [k, v] of Object.entries(trio)) {
      const s = k.split('='); if (s.length !== 3 || !v) continue
      const L = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]].map((p) => tri[p.map((i) => s[i]).join('-')])
      if (L.some((x) => !x)) continue
      const g = v / syn(L)
      // 12/19 v10.28（タクゾーさん「回収率100を超える目だけ」）：5年分（2021/11〜2026/12/11・締切オッズ・100円均一）で100%を割る目はやめた
      //   インの3連複はズレ+100%以上だけ（+20〜100%は 84.5〜94.1%、+100%以上は 125.5%）。アウトの3連複（87.6%）はやめた
      //   残る目：インの2連単 102.5%・インの3連複（+100%以上）125.5%・アウトの2連単 111.5%。アプリの金額で 100.5% → 109.9%
      if (s.includes('1') && v >= 8 && g >= 2) IN.push({ type: '3連複', k, o: v, g })
    }
    IN.sort((a, b) => b.g - a.g); OUT.sort((a, b) => b.g - a.g)
    const ins = IN.slice(0, 5), outs = OUT.slice(0, 6)
    if (ins.length < 2) return { p1, skip: 'インにズレのある目が足りない' }
    if (!outs.length) return { p1, skip: 'アウトにズレのある目がない' }
    ins.forEach((t) => { t.stake = Math.max(100, Math.round(IO_T / t.o / 100) * 100); t.side = 'in' })
    const rest = IO_T - ins.reduce((t, x) => t + x.stake, 0)
    if (rest < 100 * outs.length) return { p1, skip: 'インの金額が大きくなりすぎる' }
    const each = Math.floor(rest / outs.length / 100) * 100
    outs.forEach((t) => { t.stake = each; t.side = 'out' })
    const list = [...ins, ...outs]
    return { p1, list, total: list.reduce((t, x) => t + x.stake, 0) }
  }
  function inoutHTML() {
    const now = Date.now()
    const box = (c) => c.split(/[-=]/).map((n) => `<span class="bt b${esc(n)}">${esc(n)}</span>`).join(`<span class="ar">${c.includes('=') ? '＝' : '→'}</span>`)
    const races = st.schedule.filter((r) => r.dl > now).sort((a, b) => a.dl - b.dl).slice(0, 24)
    const rows = races.map((r) => {
      const k = keyOf(r), res = st.results[k], mins = (r.dl - now) / 60e3
      const head = `<div class="sh"><span class="venue">${esc(r.venue)}</span> <span class="rno">${r.rno}R</span><span class="dim">締切 ${r.deadline}</span><span class="cd" data-dl="${r.dl}">--:--</span></div>`
      if (mins > SCAN_TO_MIN) return `<div class="srow wait">${head}<div class="sv dim">締切${SCAN_TO_MIN}分前から判定</div></div>`
      if (!res || !res.odds) return `<div class="srow wait">${head}<div class="sv dim"><span class="spin"></span>判定中</div></div>`
      const pl = inoutPlan(res.odds), fin = !!st.final[k]
      if (!pl.list) return `<div class="srow ${fin ? 'no' : 'wait'}">${head}<div class="sv">${fin ? '<b class="nob">買わない</b>' : '<span class="dim">今のところ 買わない</span>'} <span class="dim">${esc(pl.skip)}</span></div></div>`
      const line = (t) => `<div class="stk2"><span class="stt">${t.side === 'in' ? 'イン' : 'アウト'} ${t.type}</span><span class="stb">${box(t.k)}</span><span class="dim">${f1(t.o)}倍</span><b class="sty">${t.stake}円</b></div>`
      const ins = pl.list.filter((t) => t.side === 'in'), outs = pl.list.filter((t) => t.side === 'out')
      const inBack = Math.min(...ins.map((t) => t.stake * t.o))
      return `<section class="card sbuy ${fin ? 'fin' : ''}">${head}
        <div class="sst">${fin ? '<b class="yes">買う（確定）</b>' : '<b class="pre">買う候補（20秒前ごろに確定）</b>'}<span class="stot">${pl.list.length}点・${pl.total}円</span></div>
        <div class="sm dim">1号艇の1着見込み ${Math.round(pl.p1 * 100)}%　インが来ても約${yen(Math.round(inBack / 10) * 10)}円戻る</div>
        ${ins.map(line).join('')}${outs.map(line).join('')}
      </section>`
    }).join('')
    return `
<header>
  <div><h1>インもアウトも</h1><div class="brand">IN &amp; OUT</div></div>
  <div><button class="btn primary" data-act="refresh"${st.busy ? ' disabled' : ''}>${st.busy ? '<span class="spin"></span>更新中' : '更新'}</button></div>
</header>
<div class="stat"><span>${esc(st.status)}</span><span id="ogr-next">${st.busy ? '' : `次の自動更新まで ${Math.max(0, Math.round((st.nextAt - now) / 1000))}秒`}</span></div>
${rows || '<section class="card"><div class="muted">本日の残りレースはありません</div></section>'}
<div class="note">インが来るか分からないレース（1号艇の1着見込み20〜50%）だけ出します。イン（1号艇頭の2連単・1号艇入りの3連複でズレ+100%以上）は「どれが来ても合計くらい戻る」金額、アウト（2連単のズレ目）は残りを均等に。5年分で回収率100%を割る目（ズレの小さい3連複・アウトの3連複）は出しません。締切6分前に「候補」、締切20秒前ごろに「確定」して音で知らせます。<br>締切オッズの5年分では合計ほぼ100%（年ごとに82〜108%）。v${VERSION}</div>
<div id="ogr-toast" class="toast"></div>`
  }
  function bodyHTML() {
    if (INOUT) return inoutHTML()
    if (SIMPLE && st.view === 'rev') return reviewHTML()
    if (SIMPLE) return simpleHTML()
    if (st.view === 'day') return dayHTML()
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
    return `
<header>
  <div><h1>オッズの差</h1><div class="brand">ODDS GAP RADAR</div></div>
  <div><button class="btn tbh" data-act="day">結果</button>${hasTB() ? '<button class="btn tbh" data-act="tb">テレボート</button>' : ''}<button class="btn primary" data-act="refresh"${st.busy ? ' disabled' : ''}>${st.busy ? '<span class="spin"></span>更新中' : '更新'}</button></div>
</header>
<div class="stat"><span>${esc(st.status)}</span><span id="ogr-next">${st.busy ? '' : `次の自動更新まで ${left}秒`}</span></div>
<div class="bar">
  <div class="row"><button class="chip win ${S.win ? 'on' : ''}" data-act="win">${S.win ? '★ 勝ちパターンだけ' : '☆ 勝ちパターンだけ'}</button>${S.win ? `<button class="chip snd ${S.sound ? 'on' : ''}" data-act="sound">${S.sound ? '♪ 音あり' : '♪ 音なし'}</button><button class="chip" data-act="early">知らせる：${S.early === 5 ? '5分前（試験中）' : '3分前'}</button>` : ''}</div>
  ${S.win ? `<div class="winline">2連単 ＋ 2連複（1号艇入り） ・ +50%以上 ・ 150倍まで ・ 締切${S.early === 5 ? '5' : '3'}分前ごろに、1レース分をまとめて大きく知らせます<br><span style="font-weight:400;color:var(--dim)">試験中：紐の力が近いのに1艇だけ2倍以上売れていない3連単を100円上乗せ　／　外す目：頭B2・大村・大整備なのに展示が悪い艇の1・2着　／　頭1号艇で「1号艇が売れ方より勝つ8場」か「1号艇が展示1位」なら+100円　／　金額：50倍以下は100円＋（A級条件・ズレ+70%で+100円、ズレ+100%で+200円）・上乗せは50倍以下なら最大500円、50倍超は最大300円</span></div>` : `<div class="row">${chip('type', 'all', 'すべて', S.type === 'all')}${chip('type', '2連単', '2連単', S.type === '2連単')}${chip('type', '2連複', '2連複', S.type === '2連複')}${chip('type', '3連複', '3連複', S.type === '3連複')}${chip('type', '3連単', '3連単1点', S.type === '3連単')}<button class="chip ${S.cap ? 'on' : ''}" data-act="cap">${S.cap ? '150倍まで' : '上限なし'}</button><button class="chip snd ${S.sound ? 'on' : ''}" data-act="sound">${S.sound ? '♪ 音あり' : '♪ 音なし'}</button></div>
  <div class="row"><span class="lbl">基準</span>${[1.15, 1.3, 1.5, 2].map((v) => chip('th', v, `+${pct(v)}%`, Math.abs(S.th - v) < 1e-9)).join('')}</div>`}
</div>
${cards || `<section class="card"><div class="muted">今、締切${SCAN_TO_MIN}分前のレースはありません。締切${SCAN_TO_MIN}分前になると自動でチェックが始まります。下のレースを押すと、今すぐチェックできます。</div></section>`}
<h2>次のレース <span class="dim">押すと今すぐチェック</span></h2>
<div class="list">${next || '<div class="muted pad">本日の残りレースはありません</div>'}</div>
<button class="btn share" data-act="share-app">このアプリを人に教える</button>
<div class="note">緑の買い目＝1点で買う方が、同じ範囲を細かく分けて買うより倍率が高い買い目です。％はその差、▲▼は前回の更新からの変化です。オッズは締切まで動き、締切時オッズも確定オッズではありません。払戻率は75％なので、オッズの差を拾っても利益は保証されません。<br>v${VERSION}</div>
<div id="ogr-toast" class="toast"></div>${alertHTML()}`
  }

  const CSS = `
.lv{display:inline-flex;flex-direction:column;align-items:center;padding:3px 10px;border-radius:10px;font-weight:900;font-size:16px;line-height:1.15;color:#0b0f14}.lv small{font-size:11px;font-weight:700}
.lv5{background:#ff4d6d;color:#fff}.lv4{background:#ff9f43}.lv3{background:#ffd166}.lv2{background:#9ad0ff}.lv1{background:#c8ced6}.ovlv{text-align:center;margin-bottom:6px}.ovlv .lv{font-size:22px;padding:6px 16px}
.srow{display:block;padding:10px 12px;border-bottom:1px solid rgba(255,255,255,.07)}.srow.wait{opacity:.7}
.sh{display:flex;gap:8px;align-items:baseline}.sh .cd{margin-left:auto}.sv{margin-top:4px;font-size:15px}
.nob{color:#ff7a7a;font-size:18px}.sbuy{border:2px solid rgba(255,200,80,.5)}.sbuy.fin{border-color:#3ddc97}
.sst{display:flex;align-items:center;gap:8px;margin:6px 0}.yes{font-size:22px;color:#3ddc97}.pre{font-size:18px;color:#ffc850}.stot{margin-left:auto;font-weight:800}.ssh{width:100%;margin-top:8px}.cnote p{margin:6px 0;line-height:1.6}.tg3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px;text-align:center;margin:6px 0}.tg3 div{display:flex;flex-direction:column}.tg2{grid-template-columns:1fr 1fr}.tg2 a{display:block;border:1px solid var(--line);border-radius:10px;padding:4px;color:inherit;text-decoration:none}.tg2 a.son{border-color:#ffc850}.rdet{margin-top:6px;border-top:1px solid var(--line);padding-top:4px}.rdl{display:grid;grid-template-columns:.9fr .9fr .8fr .8fr 1.6fr;gap:4px;font-size:12px;padding:2px 0}.tg3 b{font-size:22px}.tg3 i{font-style:normal;font-size:12px}
.stk2{display:flex;align-items:center;gap:10px;padding:6px 0;border-top:1px solid rgba(255,255,255,.07)}.tier{display:inline-block;font-size:11px;padding:0 4px;border-radius:4px;margin-right:3px;color:#000}.tier.tS{background:#f5c542}.tier.tA{background:#9fd3ff}.sod{font-size:15px;color:#e8edf2;font-weight:700}.sod i{font-style:normal;font-size:12px;margin-left:4px}.sod i.dn{color:#ff8a8a}.sod i.up{color:#7aa7ff}.stt{width:52px;color:var(--dim);font-size:13px}.stb{font-size:20px}.sty{margin-left:auto;font-size:20px;color:#3ddc97}
:root{--bg:#0b0f14;--card:#141a22;--card2:#19212b;--line:#232c38;--ink:#e8edf2;--dim:#8a97a6;--hit:#3ddc97;--hitbg:rgba(61,220,151,.11);--warn:#ffb547;--cold:#7aa7ff;--coldbg:rgba(122,167,255,.09)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:var(--bg)!important;color:var(--ink);font:15px/1.5 -apple-system,"Hiragino Sans","Noto Sans JP",sans-serif}
body{padding:max(14px,env(safe-area-inset-top)) 14px 40px;max-width:640px;margin:0 auto}
button{font:inherit;color:inherit;border:0;background:none;cursor:pointer}
header{display:flex;justify-content:space-between;align-items:center;margin:4px 2px 6px}
h1{font-size:24px;margin:0;font-weight:800;letter-spacing:.02em;white-space:nowrap}
header>div:last-child{display:flex;gap:6px;flex-shrink:0}
.ot{font-size:.5em;font-weight:700;letter-spacing:.04em;margin:0 .15em;opacity:.85}
.brand{font-size:10px;letter-spacing:.22em;white-space:nowrap;color:var(--hit);font-weight:700}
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
.toast{position:fixed;left:50%;bottom:28px;transform:translate(-50%,20px);background:#e8edf2;color:#0b0f14;font-size:13px;font-weight:700;padding:10px 16px;border-radius:12px;opacity:0;transition:.25s;pointer-events:none;max-width:90%;text-align:center}
.toast.show{opacity:1;transform:translate(-50%,0)}
.chip.win.on{background:var(--warn);border-color:var(--warn);color:#2a1a00}
.winline{font-size:12px;color:var(--warn);padding:2px 2px 6px;font-weight:700}
.ov{position:fixed;inset:0;background:rgba(5,8,12,.92);z-index:50;display:flex;align-items:center;justify-content:center;padding:18px}
.ovc{background:var(--card);border:2px solid var(--hit);border-radius:22px;padding:22px 18px;width:100%;max-width:420px;text-align:center}
.ovbig{display:inline-block;background:#e53935;color:#fff;font-weight:900;font-size:16px;padding:4px 14px;border-radius:999px;margin-bottom:8px;letter-spacing:.1em}
.ovt{font-size:14px;color:var(--hit);font-weight:800;letter-spacing:.1em}
.ovv{font-size:34px;font-weight:900;margin-top:6px}
.ovcd{font-size:15px;color:var(--warn);font-weight:800;margin-top:2px}.ovcd .cd{font-size:22px}
.ovk{font-size:16px;color:var(--dim);margin-top:14px;font-weight:700}
.ovb{display:flex;align-items:center;justify-content:center;gap:14px;margin:6px 0}
.ovb .bt{width:78px;height:78px;border-radius:14px;font-size:52px;font-weight:900;display:flex;align-items:center;justify-content:center;border:2px solid #000}
.ovb .ar{font-size:36px;color:var(--dim)}
.b1{background:#fff;color:#000}.b2{background:#111;color:#fff;border-color:#888!important}.b3{background:#e53935;color:#fff}.b4{background:#1e66d6;color:#fff}.b5{background:#ffd400;color:#000}.b6{background:#2e9e44;color:#fff}
.ovo{font-size:26px;font-weight:900;color:var(--hit)}
.ovm{font-size:13px;color:var(--dim);margin:4px 0 14px}
.btn.tbb{background:#1e66d6;color:#fff}
.btn.tbh{border:1px solid #1e66d6;color:#7aa7ff;padding:9px 11px}
.ovstk{font-size:30px;font-weight:900;margin-top:6px}.ovstk.up{color:var(--warn)}
.ovA{font-size:12px;color:var(--warn);margin:4px 6px 0;line-height:1.5}
.stk{margin-left:6px;font-size:12px;font-weight:800;color:#2a1a00;background:var(--warn);border-radius:6px;padding:1px 6px}
.outx{margin-left:6px;font-size:11px;color:var(--dim);border:1px solid var(--line,#2a3440);border-radius:6px;padding:1px 5px}
.ovh{margin:2px 4px 12px;padding:8px;border:1px dashed var(--warn);border-radius:12px;font-size:14px}
.tst{background:#19212b;color:var(--warn);font-size:11px;font-weight:800;border:1px solid var(--warn);border-radius:6px;padding:1px 6px;margin-right:4px}
.sc{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:12px 14px;margin:10px 0}
.sc.big{border-color:rgba(61,220,151,.55)}
.sct{font-size:12px;color:var(--dim);font-weight:700}
.scg{display:flex;gap:14px;margin:4px 0}.scg div{display:flex;align-items:baseline;gap:3px}.scg b{font-size:24px}.sc.big .scg b{font-size:32px}.scg span{font-size:12px;color:var(--dim)}
.scm{font-size:13px}.pos{color:var(--hit)}.neg{color:#ff6b6b}
.rpl{display:grid;grid-template-columns:1.6fr 1.2fr .8fr 1fr;gap:4px;font-size:13px;padding:4px 0;border-bottom:1px solid var(--line);align-items:center}.rpl b{font-size:15px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:8px}.two .sc{margin:0}.two .scg{gap:8px}.two .scg b{font-size:18px}
.lr{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:9px 12px;margin:0 0 6px;font-size:13px}.lr.skip{opacity:.55}
.lr2{display:flex;justify-content:space-between;align-items:center;margin-top:4px}
.tks2{font-size:12px;color:var(--dim);margin:8px 0 6px}
.tklist{max-height:46vh;overflow:auto;text-align:left}
.tk{display:flex;align-items:center;gap:10px;background:#0f151c;border:2px solid var(--hit);border-radius:14px;padding:8px 10px;margin:0 0 8px}
.tk.off{opacity:.35;border-color:var(--line)}
.tkn{font-size:20px;font-weight:900;color:var(--dim);width:22px;text-align:center}
.tkm{flex:1}.tkt{font-size:12px;color:var(--dim);font-weight:700}
.tkb{display:flex;align-items:center;gap:6px;margin:3px 0}.tkb .bt{width:40px;height:40px;border-radius:9px;font-size:26px;font-weight:900;display:flex;align-items:center;justify-content:center;border:2px solid #000}.tkb .ar{color:var(--dim);font-size:18px}
.tks{font-size:11px;color:var(--dim)}
.tkr{text-align:right}.tky{font-size:22px;font-weight:900}.tky.up{color:var(--warn)}.tkc{font-size:11px;color:var(--hit);font-weight:700}
.tk.off .tkc{color:var(--dim)}
.ovtot{font-size:16px;margin:4px 0 6px}.ovtot b{font-size:22px;color:var(--hit)}
.btn.big{display:block;width:100%;font-size:18px;padding:14px;margin:8px 0 0}`

  // ---------- 画面を描く ----------
  let mounted = false
  function paint() {
    const open = new Set([...document.querySelectorAll('details[open]')].map((d) => d.dataset.k))
    const y = window.scrollY
    if (!mounted) {
      document.documentElement.innerHTML = `<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>${INOUT ? 'インもアウトも' : SIMPLE ? 'エッジオンザボート' : 'オッズの差'}</title><style>${CSS}</style></head><body></body>`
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
      e.textContent = `${Math.floor(s / 60)}:${p2(s % 60)}`
      e.className = 'cd' + (s <= 300 ? ' soon' : '')
    })
    if (SIMPLE) st.schedule.forEach((r) => {   // 締切約32秒前の確定（v10.11）
      const k = keyOf(r), sec = (r.dl - now) / 1000
      if (sec > FINAL_SEC || sec < 12 || st.final[k] || st.finalBusy.has(k)) return
      st.finalBusy.add(k)
      checkOne(r).then((res) => {
        st.final[k] = Date.now(); st.finalBusy.delete(k)
        if (INOUT) { const pl = res && res.odds ? inoutPlan(res.odds) : null; if (pl && pl.list) beep(true); paint(); return }
        const lv0 = res && res.gaps ? lvOfGs(hotOf(res)) : 0
        const hot = (res && res.gaps ? hotOf(res) : []).filter((g) => ticketsOf({ r, gs: [g], boats: res.boats, off: {}, lv: lv0 }).length)   // 12/17 v10.23：買う目（S・A・荒れ堅い）が残るときだけ
        const a = st.alerts.find((y) => keyOf(y.r) === k)
        if (a) {
          if (hot.length) { a.gs = hot; a.lv = lv0; a.boats = res.boats; a.final = true; logAlert(a, null); ring() }
          else { st.alerts = st.alerts.filter((y) => y !== a); beep(); toast(`${r.venue}${r.rno}R は「買わない」に変わりました`) }
        } else if (hot.length && S.win && !(st.handled[k] && hot.every((g) => st.handled[k].includes(g.type + g.combo)))) {   // 候補の時に押したあと、確定で目が増えた・変わった時だけもう一度出す
          const b = { r, boats: res.boats, gs: hot, lv: lv0, off: {}, final: true }; st.alerts.push(b); st.alerts.sort((p, q) => p.r.dl - q.r.dl); logAlert(b, null); ring()
        }
        paint()
      }).catch(() => { st.finalBusy.delete(k) })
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
    if (act === 'type') { S.type = el.dataset.v; save(); paint() }
    else if (act === 'th') { S.th = +el.dataset.v; save(); paint() }
    else if (act === 'sound') { S.sound = !S.sound; save(); paint(); if (S.sound) beep() }
    else if (act === 'cap') { S.cap = !S.cap; save(); paint() }
    else if (act === 'tb') openTB()
    else if (act === 'al-tb') { const a = st.alerts[0]; if (a) openTB(a) }
    else if (act === 'tk') { const a = st.alerts[0]; if (a) { a.off = a.off || {}; a.off[el.dataset.id] = !a.off[el.dataset.id]; paint() } }
    else if (act === 'early') { S.early = S.early === 3 ? 5 : 3; save(); paint() }
    else if (act === 'win') { S.win = !S.win; save(); paint() }
    else if (act === 'al-done' || act === 'al-skip') { const a = st.alerts.shift(); if (a) { logAlert(a, act === 'al-done'); st.handled[keyOf(a.r)] = a.gs.map((g) => g.type + g.combo) } paint(); if (st.alerts.length) ring() }
    else if (act === 'day') { st.view = 'day'; st.dayKey = el.dataset.d || hd; window.scrollTo(0, 0); paint(); loadRep(st.dayKey); const d = LOG[st.dayKey]; if (d && await fillResults(d, st.dayKey)) paint() }
    else if (act === 'rev') { st.view = 'rev'; st.dayKey = el.dataset.d || st.dayKey || hd; if (!el.dataset.d) st.dayKey = hd; if (el.dataset.s) st.revSnap = el.dataset.s; window.scrollTo(0, 0); paint() }
    else if (act === 'revsnap') { st.revSnap = el.dataset.s; paint() }
    else if (act === 'revopen') { st.revOpen = st.revOpen || {}; st.revOpen[el.dataset.k] = !st.revOpen[el.dataset.k]; paint() }
    else if (act === 'main') { st.view = 'main'; paint() }
    else if (act === 'flip') { const d = LOG[st.dayKey] || []; const x = d.find((y) => y.id === el.dataset.id); if (x) { x.buy = !x.buy; saveLog(); paint() } }
    else if (act === 'refresh') { run(true) }
    else if (act === 'mult') { S.mult = +el.dataset.v || 1; save(); paint() }
    else if (act === 'budget') { S.budget = +el.dataset.v || 0; save(); paint() }
    else if (act === 'share-app') {
      share(`ボートレースの「オッズの差」を自動で見つけるアプリです（Android用）。\n2連単・2連複・3連複が、細かく分けて買うより得な買い目を締切前に知らせてくれます。\nダウンロード：${SHARE_URL}`)
    } else if (act === 'share-app') {
      share('エッジオンザボート（競艇アプリ・Android用）\nリンクを押すとChromeでダウンロードが始まります → 終わったら開いてインストール\n途中で「この提供元を許可」と出たらオンにして戻ってください\nhttps://github.com/bountykinds8008-oss/root-score/releases/download/boat-edge/BoatEdge.apk?openExternalBrowser=1')
    } else if (act === 'share-race') {
      const r = findRace(el.dataset.r); const res = r && st.results[el.dataset.r]
      const ts = res && res.gaps ? ticketsOf({ gs: hotOf(res), r }) : []
      if (r && ts.length) {
        const tot = ts.reduce((a, x) => a + x.stake, 0)
        share(`【エッジオンザボート】${r.venue} ${r.rno}R（締切 ${r.deadline}）${levelOf(ts) ? ` レベル${levelOf(ts)}` : ''}\n` + ts.map((t) => `${t.type} ${t.combo.replace(/-/g, '→')}  ${t.stake}円`).join('\n') + `\n${ts.length}点・合計${tot}円`)
      }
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
      // 12/16夜：取り直しに失敗しても、前に取れた買い目は消さない（自動チェックで見つかった：確定の取り直しが失敗すると候補が消えて「判定中」になっていた）
      if (!(st.results[k] && st.results[k].gaps)) st.results[k] = { error: '取得に失敗（次の更新で再挑戦します）' }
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
            const mins = (r.dl - Date.now()) / 60e3
            const lv0 = lvOfGs(hotOf(res))
            for (const g of hotOf(res).filter((g) => ticketsOf({ r, gs: [g], boats: res.boats, off: {}, lv: lv0 }).length)) {   // 12/17 v10.23：S・A・荒れ堅いで外れる目では鳴らさない（0点の候補が出ていた）
              const nk = `${keyOf(r)}|${g.type}|${g.combo}`
              if (INOUT || notified.has(nk)) continue
              if (S.win && mins > (ALERT_MIN || (S.early === 5 ? 5.5 : WIN.alertMin))) continue  // 勝ちパターンは締切3分前（または5分前）ごろまで待つ
              notified.add(nk); found.push({ r, g, boats: res.boats, lv: lv0 })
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
    st.alerts = st.alerts.filter((a) => a.r.dl > Date.now())   // 締切を過ぎた通知は消す（記録は「見送り」のまま残る）
    if (found.length && S.win) {
      const had = st.alerts.length
      // 同じレースの買い目は1枚にまとめる（あとから増えた目も同じ枚に足す）
      for (const x of found) {
        const k = keyOf(x.r)
        let a = st.alerts.find((y) => keyOf(y.r) === k)
        if (!a) { a = { r: x.r, boats: x.boats, gs: [], off: {} }; st.alerts.push(a) }
        a.lv = x.lv
        if (!a.gs.some((g) => g.combo === x.g.combo)) a.gs.push(x.g)
      }
      st.alerts.sort((p, q) => p.r.dl - q.r.dl)
      st.alerts.forEach((a) => logAlert(a, null))
      paint()
      if (!had) ring()
    } else if (found.length) {
      beep()
      try { NOISY && navigator.vibrate && navigator.vibrate([300, 120, 300]) } catch (e) {}
      const top = found.sort((a, b) => b.g.ratio - a.g.ratio)[0]
      toast(`${top.r.venue}${top.r.rno}R ${top.g.type} ${top.g.combo}　+${pct(top.g.ratio)}%`)
    }
    timer = setTimeout(() => run(false), INTERVAL_SEC * 1000)
  }

  function ring() {
    if (!NOISY) return   // KINGの中（買い時のタブ）でも、タブを勝手に切り替えたり鳴らしたりしない
    try { if (window.parent && window.parent !== window) window.parent.postMessage({ king: 'alert' }, '*') } catch (e) {}   // KING競艇の中で動いているとき
    beep(true)
    try { navigator.vibrate && navigator.vibrate([600, 150, 600, 150, 600, 150, 900]) } catch (e) {}
  }

  window.__ogr = { st, paint, ring, T: { computeGaps, judge, ticketsOf, hotOf, levelOf, inoutPlan, keyOf, slitAre, setPop: (x) => { POP = x } } }   // T＝出す前の自動チェック用（ogr-data/apptest.js）
  keepAwake()
  paint()
  run(false)
})()
