// 荒れ予報 (Upset Forecast) — boatrace.jp 上で動く画面
// アプリ（Android）が起動時にこのファイルを読み込んで、公式サイトの画面の上で動かします。
(async () => {
  if (location.hostname !== 'www.boatrace.jp') return
  if (window.__are) return
  window.__are = true

  const VERSION = '11.20'
  const SHARE_URL = 'https://github.com/bountykinds8008-oss/root-score/releases/download/are-app/SLIT.apk'
  const BASE = '/owpc/pc/race'

  const VENUES = {
    '01': '桐生', '02': '戸田', '03': '江戸川', '04': '平和島', '05': '多摩川', '06': '浜名湖',
    '07': '蒲郡', '08': '常滑', '09': '津', '10': '三国', '11': 'びわこ', '12': '住之江',
    '13': '尼崎', '14': '鳴門', '15': '丸亀', '16': '児島', '17': '宮島', '18': '徳山',
    '19': '下関', '20': '若松', '21': '芦屋', '22': '福岡', '23': '唐津', '24': '大村',
  }

  // ---------- 設定（端末に保存） ----------
  const DEF = { view: 'buy', sort: 'score', per: 'm1' }
  let S = { ...DEF }
  try { S = { ...DEF, ...JSON.parse(localStorage.getItem('are_settings') || '{}') } } catch (e) {}
  const save = () => { try { localStorage.setItem('are_settings', JSON.stringify(S)) } catch (e) {} }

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
  // ---------- 買い度（オッズの差の勝ちパターンで決める。70点以上＝買い） ----------
  //   2連単：2連単 a-b が、3連単 a-b-x 4点を合わせた倍率より何%高いか（頭B2は外す・300倍まで。12/16夜にボートエッジ v10.13 とそろえた）
  //   2連複：2連複 a=b が、2連単 a-b と b-a を合わせた倍率より何%高いか（1号艇を含む・150倍まで）
  //   点数＝ズレ+50%で70点。そこから上は+200%（3倍）で100点までゆるやかに上がる（以前は+72%で満点になり、上位がみな100点で差が出なかった）。金額はオッズの差と同じ考え方（50倍以下は1段上げ・最大300円、50倍超は100円）
  // 12/13追加：そのコースで「1着型」の選手が頭の2連単は外す（ogr-data/racers/type1.json）
  let TYPE1 = null
  let POP = {}   // 12/16夜：人気先行の選手（ボートエッジ v10.17 と同じ）
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/popbias.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); POP = (await r.json()).d || {} } catch (e) {} })()
  let FORM = null, BAN = new Set(), FUMI = new Set(), HIKAE = new Set()   // 直近30日の2連対率（頭がB1で45%以上なら+100円、12/14）
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/form.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); const j = await r.json(); FORM = j.d; BAN = new Set(j.ban || []); FUMI = new Set(j.fumi || []); HIKAE = new Set(j.hikae || []) } catch (e) {} })()
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/type1.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); TYPE1 = (await r.json()).d } catch (e) {} })()
  // 12/17：ボートエッジと同じ「計算」（頭の見立てを直す。racers/edge_age.json の係数・cut）をSLITにも入れた。odds.js の edgeRatios をそのまま写したもの
  const EDGE_STRONG = ['04', '07', '08', '09', '17', '21', '23', '24']
  let EDGE = null, BIRTH = {}
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/edge_age.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); EDGE = await r.json() } catch (e) {} })()
  ;(async () => { try { const r = await fetch('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/ogr-data/racers/form.json?t=' + Math.floor(Date.now() / 36e5), { cache: 'no-store' }); BIRTH = (await r.json()).birth || {} } catch (e) {} })()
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
  // 12/18 v11.19：枠を埋める順番（5年分・締切オッズ・100円均一の回収率。ogr-data/BASE.md）
  const FILL_ROI = {"are": {"その他ズレ2連単・ズレ1.15-1.5": 0.921, "その他ズレ2連複・ズレ1.15-1.5": 0.882, "その他ズレ2連単・ズレ1.5+": 0.883, "エッジB・2連複": 1.051, "その他ズレ2連複・ズレ1.5+": 1.099, "エッジB・2連単": 1.222, "エッジA・2連複": 1.74, "エッジS・2連単": 1.471, "エッジA・2連単": 1.164, "エッジB・2連単・頭1": 1.384, "エッジS・2連単・頭1": 1.442, "エッジA・2連単・頭1": 1.433}, "kata": {"その他ズレ2連単・ズレ1.15-1.5": 0.791, "その他ズレ2連複・ズレ1.15-1.5": 0.761, "その他ズレ2連複・ズレ1.5+": 0.734, "エッジA・2連複": 1.395, "その他ズレ2連単・ズレ1.5+": 0.724, "エッジB・2連複": 1.135, "エッジB・2連単": 1.141, "エッジA・2連単": 1.267, "エッジS・2連単・頭1": 1.244, "エッジS・2連単": 1.254, "エッジA・2連単・頭1": 1.336, "エッジB・2連単・頭1": 1.149}}
  function buyOf(x) {
    const ex = x.ex || {}, qu = x.qu || {}, tri = x.tri || {}
    if (!Object.keys(ex).length || !Object.keys(tri).length) return null
    // 12/16夜：買い目はボートエッジ（v10.13）と同じ決まりにそろえた（同じレースでアプリごとに買い目が違う、という中途半端をなくす）
    if (String(x.jcd) === '24') return { score: 0, gap: 0, list: [], total: 0 }   // 大村は買わない
    const B = {}; for (const b of (x.list && x.list.boats) || []) B[String(b.boat)] = b
    const EB = {}; for (const [k, b] of Object.entries(B)) EB[k] = { c: b.cls, gw: b.gWin || 0, lw: b.lWin || 0, m2: b.m2 || 0, t: b.toban }
    const bi0 = x.before || {}
    const ER = edgeRatios(EDGE, ex, EB, { ex: bi0.ex || {}, tilt: bi0.tilt || {}, st: bi0.stt || {}, parts: bi0.parts || {}, wind: bi0.wind }, String(x.jcd), +x.rno, (t) => (FORM && t && FORM[t] ? FORM[t][0] : null))
    const badA = (k) => k !== '1' && B[k] && /^A/.test(B[k].cls) && B[k].m2 > 0 && B[k].m2 < 30
    const hasBad = Object.keys(B).some(badA)
    // 大きな整備（クランク・シリンダ・キャリボディ・ピストン）をしたのに展示が真ん中より0.04秒以上遅い艇は、2連単の1・2着に入れない
    const bi = x.before || {}, exv = Object.values(bi.ex || {}).sort((p, q) => p - q)
    const med = exv.length === 6 ? (exv[2] + exv[3]) / 2 : exv.length >= 5 ? exv[Math.floor(exv.length / 2)] : null
    const weak = med == null ? [] : Object.keys(bi.ex).filter((k) => bi.ex[k] >= med + 0.04 && ((bi.parts || {})[k] || []).some((p) => /クランク|シリンダ|キャリボ|ピストン/.test(p)))
    const out = []
    let best = 0
    for (const [pair, eo] of Object.entries(ex)) {
      const [a, b] = pair.split('-')
      const legs = ['1', '2', '3', '4', '5', '6'].filter((y) => y !== a && y !== b).map((y) => tri[`${a}-${b}-${y}`])
      if (legs.some((o) => !o) || eo > 150) continue   // 150倍まで（v10.16）
      const g = eo * legs.reduce((t, o) => t + 1 / o, 0)
      if ((B[a] && B[a].cls === 'B2') || weak.includes(a) || weak.includes(b)) continue
      if ([a, b].some((k) => B[k] && POP[B[k].toban] === 'p')) continue   // 人気先行の選手が入る目は買わない（v10.17）   // 頭6・2着1号艇・頭1着型は外さない（v10.10・v10.12）
      // 12/14追加：頭が展示番長で今日の展示5・6位なら外す／頭が今日の展示1位なら+100円（下で）
      const exRank = (k) => exv.length === 6 ? Object.keys(bi.ex).sort((p, q) => bi.ex[p] - bi.ex[q]).indexOf(k) + 1 : 0
      if (exRank(a) >= 5 && B[a] && B[a].toban && BAN.has(B[a].toban)) continue
      const mHit = (k) => B[k] && B[k].m2 > 0 && B[k].m2 < 30 && exRank(k) >= 1 && exRank(k) <= 2
      const mBig = (k) => mHit(k) && ((bi.parts || {})[k] || []).some((x) => /クランク|シリンダ|キャリボ|ピストン|リング|ギヤ|キャブ/.test(x))
      if (mBig(a) || mBig(b)) continue
      if ('456'.includes(a) && B[a] && B[String(+a - 1)] && HIKAE.has(B[a].toban) && FUMI.has(B[String(+a - 1)].toban)) continue   // 控える型の頭で内側が踏み込む型は外す（v10.16で戻した）   // 12/14：控える型の頭で内側が踏み込む型   // 12/14：モーターが悪く大整備したのに展示だけ良い艇の目は外す
      best = Math.max(best, Math.min(g, 3))
      if (g < 1.5 || g >= 3) continue   // +200%以上（大口ズレ）は12/13で外した
      const ea = ER ? ER[a] : null
      if (EDGE && EDGE.cut > 0 && ea != null && ea < EDGE.cut) continue   // 計算で頭の見立てが大きく下がる目は外す（ボートエッジと同じ）
      const tier = (g >= 2 || (ea || 0) >= 1.05) ? 'S' : g >= 1.7 ? 'A' : 'B'   // 12/18 v11.19：Bも候補に（枠を埋めるときに使う。S・Aの定義はボートエッジと同じ）
      let stake = 100
      if (g < 3) {
        const byA = 100   // 人気先行A級の金額アップはやめた（v10.16）
        const byG = g >= 2 ? 300 : g >= 1.7 ? 200 : 100
        stake = eo <= 50 ? Math.min(300, Math.max(byA, byG) + 100) : 100
      }
      // 1号艇の上乗せ（12/13から）：頭1号艇で「1号艇が売れ方より勝つ8場」か「1号艇が展示タイム1位」なら+100円（最大300円）
      if (false && a === '1' && (['04', '07', '08', '09', '17', '21', '23', '24'].includes(String(x.jcd)) || (exv.length === 6 && Object.keys(bi.ex).reduce((m, k) => (bi.ex[k] < bi.ex[m] ? k : m)) === '1'))) stake = Math.min(eo <= 50 ? 500 : 300, stake + 100)
      // 12/13追加：風5m以上のレースと、2着がA級の2連単は+100円（最大300円）
      // 1号艇・風・展示1位の上乗せはやめた（v10.16、回収率で決め直し）
      if (false && exRank(a) === 1) stake = Math.min(eo <= 50 ? 500 : 300, stake + 100)
      if (mHit(a) || mHit(b)) stake = Math.min(eo <= 50 ? 500 : 300, stake + 100)   // 12/14：モーター30%未満なのに展示2位以内の艇入り
      out.push({ type: '2連単', k: pair, o: eo, g, stake, huge: g >= 3, tier })
      // 紐の上乗せ（試験中）：3着4艇の力（全国2連率＋モーター2連率の半分）の差が35以内なのに、1艇だけ兄弟の真ん中の2倍以上ついている3連単を100円
      const lg = ['1', '2', '3', '4', '5', '6'].filter((y) => y !== a && y !== b).map((y) => ({ y, o: tri[`${a}-${b}-${y}`], p: B[y] ? (B[y].g2 || 0) + (B[y].m2 || 0) * 0.5 : null }))
      if (lg.every((l) => l.o && l.p != null) && Math.max(...lg.map((l) => l.p)) - Math.min(...lg.map((l) => l.p)) <= 35) {
        const os = lg.map((l) => l.o).sort((p, q) => p - q), med = (os[1] + os[2]) / 2
        const top = lg.reduce((m, l) => (l.o > m.o ? l : m))
        if (top.o / med >= 2 && top.o <= 300) out.push({ type: '3連単', k: `${a}-${b}-${top.y}`, o: top.o, g, stake: 100, himo: true })
      }
    }
    for (const [k2, qo] of Object.entries(qu)) {
      const [a, b] = k2.split('=')
      const e1 = ex[`${a}-${b}`], e2 = ex[`${b}-${a}`]
      if (!e1 || !e2 || qo > 150 || (a !== '1' && b !== '1')) continue
      if ([a, b].some((k) => B[k] && POP[B[k].toban] === 'p')) continue   // 人気先行の選手が入る目は買わない（v10.17）
      const g = qo * (1 / e1 + 1 / e2)
      best = Math.max(best, Math.min(g, 3))
      if (g >= 1.5) out.push({ type: '2連複', k: k2, o: qo, g, stake: g >= 2 ? 300 : 100, tier: g >= 2 ? 'A' : 'B' })   // 12/18 v11.19：ズレ+50〜100%はB（枠を埋める候補）   // 2連複はズレ+100%以上だけ（v10.20）   // ズレ+100%以上は200円（12/13）
    }
    // 12/13追加：同じ組で2連単と2連複の両方にズレ（矛盾したズレ）は両方買わない
    const qzs = new Set(Object.entries(qu).filter(([k2, qo]) => { const [p, q] = k2.split('='); const e1 = ex[`${p}-${q}`], e2 = ex[`${q}-${p}`]; return e1 && e2 && qo * (1 / e1 + 1 / e2) >= 1.5 }).map(([k2]) => k2.split('=').sort().join('')))
    const ezs = new Set(out.filter((t) => t.type === '2連単').map((t) => t.k.split('-').sort().join('')))
    for (let i = out.length - 1; i >= 0; i--) { const t = out[i], kk = t.k.split(/[-=]/).slice(0, 2).sort().join(''); if ((t.type !== '2連複' && qzs.has(kk)) || (t.type === '2連複' && ezs.has(kk))) out.splice(i, 1) }   // 矛盾したズレは買わない（v10.16で戻した）
    // 12/17（タクゾーさん「SLITにエッジの法則を組み込んで、一番良い形に」）：荒れる・堅いの予想で買う目を分ける（ogr-data/slitedge3.py、SLIT記録とオッズが重なる約70日）
    //   堅いと予想したレース：エッジの2連単のうち頭が1号艇以外だけ（約200%。頭1号艇 約116%・2連複 約117%は買わない）
    //   荒れると予想したレース：エッジの2連単のうち頭が1号艇以外と、2連複。紐の3連単（試験中）はやめた
    //   5年分（荒れる・堅いをオッズで再現、実際のSLITとの一致89.5%）：この形 142.7%（ボートエッジのS・A全部 135.1%）
    // 12/18 v11.19：荒れる・堅いの分け（v11.16〜11.18）は、下の「枠を埋める」に置き換えた
    const ord = { '2連単': 0, '3連単': 1, '2連複': 2 }
    // 1レース最大5点（ズレの大きい順。紐の上乗せは元の2連単が残るときだけ）
    const top = out.filter((t) => !t.himo).sort((p, q) => q.g - p.g)   // 1レース最大5点は v10.12 でやめた
    const keep = new Set(top.map((t) => t.type + t.k))
    out.splice(0, out.length, ...top, ...out.filter((t) => t.himo && keep.has('2連単' + t.k.split('-').slice(0, 2).join('-'))))
    // レベル5・4（ズレ+100%以上で50倍以下の2連単あり／ズレ+70〜100%で50倍超だけ）は+100円（最大300円）
    { const gs = out.filter((t) => !t.himo); if (gs.length) { const bg = Math.max(...gs.map((t) => t.g)), low = gs.some((t) => t.type === '2連単' && t.o <= 50); const L = low ? (bg >= 2 ? 5 : 3) : (bg >= 2 ? 2 : bg >= 1.7 ? 4 : 1); if (L === 5) gs.forEach((t) => { t.stake = 1000 }) } }
    // 条件1つにつき+100円（v10.13）：1〜4R・ズレ+100%以上・2連単50倍以下・2着1号艇の2連単
    out.forEach((t) => { if (t.himo) return; t.stake += 100 * ((t.g >= 2) + (t.type === '2連単' && t.k.split('-')[1] === '1')) })   // 条件+100円はズレ+100%以上・2着1号艇だけ（v10.16）
    out.sort((p, q) => (ord[p.type] - ord[q.type]) || q.g - p.g)
    // 12/18 v11.19（タクゾーさん「荒れ20点・堅い8点の枠は埋める。3連単にこだわらない。良い目は加え、買い方は省エネに」）
    //   5年分（締切オッズ・荒れる/堅いはオッズで再現）で回収率の高い種類から順に、荒れ20点・堅い8点まで入れる。2連単・2連複で足りない分はSLITの3連単で埋める
    //   金額：エッジのS・Aはアプリの金額、それ以外（B・ズレのある目・3連単）は100円
    //   SLIT記録の期間（9/29〜12/11）：今のSLIT（3連単だけ）77.7% → この形 91.2%（荒れ 93.7%・堅い 89.3%）。5年分 荒れ 87.3%・堅い 82.9%（3連単の部分は見込み）
    if (x.sc) {
      const are = x.sc.are > x.sc.kata, N = are ? 20 : 8, R = FILL_ROI[are ? 'are' : 'kata']
      const catOf = (t) => t.tier ? `エッジ${t.tier}・${t.type}${t.type === '2連単' && t.k[0] === '1' ? '・頭1' : ''}` : `その他ズレ${t.type}・${t.g >= 1.5 ? 'ズレ1.5+' : 'ズレ1.15-1.5'}`
      const have = new Set()
      const pool = out.filter((t) => !t.himo).map((t) => { have.add(t.type + t.k); return t.tier === 'B' ? { ...t, stake: 100 } : t })
      for (const [pair, eo] of Object.entries(ex)) {
        const [a, b] = pair.split('-'); if (!eo || have.has('2連単' + pair)) continue
        const legs = ['1', '2', '3', '4', '5', '6'].filter((y) => y !== a && y !== b).map((y) => tri[`${a}-${b}-${y}`])
        if (legs.some((o) => !o)) continue
        const g = eo * legs.reduce((t, o) => t + 1 / o, 0); if (g >= 1.15) pool.push({ type: '2連単', k: pair, o: eo, g, stake: 100 })
      }
      for (const [k2, qo] of Object.entries(qu)) {
        const [a, b] = k2.split('='), e1 = ex[`${a}-${b}`], e2 = ex[`${b}-${a}`]
        if (!qo || !e1 || !e2 || have.has('2連複' + k2)) continue
        const g = qo * (1 / e1 + 1 / e2); if (g >= 1.15) pool.push({ type: '2連複', k: k2, o: qo, g, stake: 100 })
      }
      pool.forEach((t) => { t.roi = R[catOf(t)] || 0 })
      pool.sort((p, q) => (q.roi - p.roi) || (q.g - p.g))
      const pick = pool.slice(0, N)
      const tk = x.sc.tk && x.sc.tk[are ? 'are' : 'kata']
      for (const l of (tk && tk.list) || []) { if (pick.length >= N) break; pick.push({ type: '3連単', k: l.k, o: tri[l.k] || l.o || 0, g: 0, stake: 100, fill: true }) }
      out.splice(0, out.length, ...pick)
    } else { for (let i = out.length - 1; i >= 0; i--) if (out[i].tier === 'B' || out[i].himo) out.splice(i, 1) }   // 採点が無いときはS・Aだけ（今までどおり）
    const sc = best < 1.5 ? (best - 1) * 140 : 70 + ((best - 1.5) / 1.5) * 30
    return { score: Math.max(0, Math.min(100, Math.round(sc))), gap: best, list: out, total: out.reduce((t, y) => t + y.stake, 0) }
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


  // ---------- 通信 ----------
  async function get(url, tries = 3) {
    for (let i = 0; ; i++) {
      const ctrl = new AbortController()
      const tm = setTimeout(() => ctrl.abort(), 20000)
      try {
        const r = await fetch(url, { credentials: 'same-origin', cache: 'no-store', signal: ctrl.signal })
        if (!r.ok) throw new Error('HTTP ' + r.status)
        return await r.text()
      } catch (e) {
        if (i + 1 >= tries) throw e
        await new Promise((ok) => setTimeout(ok, 1500 * (i + 1)))
      } finally { clearTimeout(tm) }
    }
  }
  async function pool(items, n, fn) {
    n = window.__slitPool || n   // 自動記録（海外のサーバー）では同時に多めに取りに行く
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

  const keyOf = (r) => `${r.jcd}-${r.rno}`
  const st = { schedule: [], schedAt: 0 }

  // ---------- 共有・通知 ----------
  function toast(msg) {
    let t = document.getElementById('ogr-toast')
    if (!t) return
    t.textContent = msg; t.className = 'toast show'
    clearTimeout(toast._t); toast._t = setTimeout(() => { t.className = 'toast' }, 6000)
  }
  async function share(text) {
    try { if (window.Android && window.Android.share) { window.Android.share(text); return } } catch (e) {}
    try { if (navigator.share) { await navigator.share({ text }); return } } catch (e) { return }
    try { await navigator.clipboard.writeText(text); toast('コピーしました。LINEなどに貼り付けて送れます') } catch (e) { toast('共有できませんでした') }
  }
  async function keepAwake() { try { if (navigator.wakeLock) await navigator.wakeLock.request('screen') } catch (e) {} }
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') keepAwake() })
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
  const f1 = (n) => (n >= 100 ? n.toFixed(0) : n.toFixed(1))
  const chip = (act, val, label, on) => `<button class="chip ${on ? 'on' : ''}" data-act="${act}" data-v="${val}">${label}</button>`

  // =====================================================================
  // 荒れ予報（荒れそうなレース TOP50 / 堅そうなレース TOP30）
  // 出走表・直前情報・3連単オッズ・過去3節成績から点数をつける
  // =====================================================================
  const ARE_TOP = 50, KATA_TOP = 30
  // 「荒れ」は倍率で決める：3連単の払戻が80倍以上＝荒れ、100倍以上＝万舟、200倍以上＝大荒れ
  // （約3,500レースの実績：80倍以上20%、100倍以上17%、200倍以上8.5%、500倍以上2.5%）
  const ARE_ODDS = 80, MAN_ODDS = 100, BIG_ODDS = 200
  const ANA_ODDS = 150      // 荒れ買い目の「穴の枠」はこの倍率以上から。上限なし（青天井）
  const P_FLOOR = 0.0015    // 予想で来る確率がこれ未満（約670回に1回未満）の目は「さすがに来ない」として外す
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

  // レース結果へのリンク（rno・jcd・hd）と着順の点数をまとめて読む
  const raceLinks = (html) => [...html.matchAll(/<a[^>]*href="[^"]*raceresult\?rno=(\d+)&(?:amp;)?jcd=(\d+)&(?:amp;)?hd=(\d+)"[^>]*>([\s\S]*?)<\/a>/g)]
    .map((m) => ({ q: `rno=${m[1]}&jcd=${m[2]}&hd=${m[3]}`, p: finishPts(txt(m[4])) })).filter((x) => x.p != null)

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
      // 今節の本番ST（3行目）と、そのレースへのリンク（4行目）を同じ順番で対応させる
      const stCells = cellsOf(rows[2]).map(txt)
      const hrefs = [...rows[3].matchAll(/<a[^>]*href="([^"]*)"/g)].map((m) => m[1])
      const meetSt = []
      hrefs.forEach((h, i) => {
        const m = h.match(/rno=(\d+)&(?:amp;)?jcd=(\d+)&(?:amp;)?hd=(\d+)/)
        const v = stCells[i]
        if (m && v && /^\.\d\d$/.test(v)) meetSt.push({ q: `rno=${m[1]}&jcd=${m[2]}&hd=${m[3]}`, st: +('0' + v) })
      })
      boats.push({ boat, toban, cls, name, age, F, st, gWin: gWin || 0, g2: g2 || 0, lWin: lWin || 0, motorNo, m2: m2 || 0, meet, meetLinks: raceLinks(rows[3]), meetSt })
    }
    if (boats.length < 5) return null
    const h3 = (html.match(/title16_titleDetail__add2020[^>]*>([\s\S]*?)<\/h3>/) || [])[1]
    return { boats: boats.sort((a, b) => a.boat - b.boat), title: h3 ? txt(h3).replace(/\s+/g, ' ') : '' }
  }

  // ---------- 直前情報 ----------
  function parseBefore(html) {
    const out = { ex: {}, tilt: {}, parts: {}, stt: {}, course: [], wind: null, windDir: null, wave: null, weather: '', labels: '' }
    for (const tb of html.matchAll(/<tbody class="is-fs12[^"]*">([\s\S]*?)<\/tbody>/g)) {
      const rows = rowsOf(tb[1])
      if (!rows.length) continue
      const raw = cellsOf(rows[0]), c = raw.map(txt)
      const boat = +half(c[0])
      if (!(boat >= 1 && boat <= 6)) continue
      const ex = nf(c[4])
      if (ex && ex > 5 && ex < 9) out.ex[boat] = ex
      const tl = nf(c[5])
      if (tl != null && ex) out.tilt[boat] = tl
      const tb_ = (rows[0].match(/toban=(\d+)/) || [])[1]
      if (tb_) (out.toban || (out.toban = {}))[boat] = tb_
      const pr = [...(raw[7] || '').matchAll(/<li[^>]*>([\s\S]*?)<\/li>/g)].map((m) => txt(m[1])).filter(Boolean)
      if (pr.length) out.parts[boat] = pr
    }
    for (const m of html.matchAll(/table1_boatImage1Number[^>]*>\s*(\d)\s*<[\s\S]*?table1_boatImage1Time[^>]*>([^<]*)</g)) {
      out.course.push(+m[1]); const t = m[2].trim(); if (t) out.stt[+m[1]] = t
    }
    const lb = html.match(/title16_titleLabels__add2020[^>]*>([\s\S]*?)<\/div>/)
    if (lb) out.labels = txt(lb[1]).replace(/\n/g, ' ')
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

  // ---------- 結果（3連単の組番と払戻金） ----------
  function parseResult(html) {
    const i = html.indexOf('>3連単</td>')
    if (i < 0) return null
    const seg = html.slice(i, i + 1600)
    const nums = [...seg.matchAll(/numberSet1_number[^>]*>(\d)</g)].map((m) => m[1])
    const pay = seg.match(/is-payout1">&yen;([\d,]+)/)
    if (nums.length < 3 || !pay) return null
    const pop = (seg.match(/<td>\s*(\d+)\s*<\/td>/) || [])[1]
    return { k: nums.slice(0, 3).join('-'), pay: +pay[1].replace(/,/g, ''), pop: pop ? +pop : null }
  }

  // ---------- 過去3節 ----------
  function parseBack3(html) {
    const pts = []
    for (const td of html.matchAll(/is-linklist__add2020"?[^>]*>([\s\S]*?)<\/td>/g)) {
      for (const a of td[1].matchAll(/<a[^>]*>([\s\S]*?)<\/a>/g)) { const p = finishPts(txt(a[1])); if (p != null) pts.push(p) }
    }
    return pts
  }
  const back3Cache = (() => { try { const o = JSON.parse(localStorage.getItem('are_b3v2') || '{}'); return o.d === hd ? o : { d: hd, v: {}, l: {} } } catch (e) { return { d: hd, v: {}, l: {} } } })()
  if (!back3Cache.l) back3Cache.l = {}
  const saveB3 = () => { try { localStorage.setItem('are_b3v2', JSON.stringify(back3Cache)) } catch (e) {} }
  async function fetchBack3(t) {
    const h = await get(`/owpc/pc/data/racersearch/back3?toban=${t}`)
    back3Cache.v[t] = parseBack3(h)
    back3Cache.l[t] = raceLinks(h)
  }

  // ---------- コース別成績（選手ページ）：1着率から逃げ率・差し・まくり・まくり差しの得意を見る ----------
  // 公式の選手ページ「コース別成績」：table1_progress2Bar が 進入率×6 → 3連対率×6 の順に並ぶ。
  // 3連対率の棒は 1着・2着・3着 の幅（%）を持つ span でできている
  function parseCourse(html) {
    const bars = html.split('table1_progress2Bar').slice(1).map((x) => x.split('</div>')[0])
    if (bars.length < 12) return null
    const win = [0], top2 = [0], top3 = [0]
    for (const bar of bars.slice(6, 12)) {
      const seg = [0, 0, 0, 0]
      let i = 0
      for (const m of bar.matchAll(/<span[^>]*style="[^"]*width:\s*([\d.]+)%[^"]*"[^>]*>(?:\s*<span[^>]*class="[^"]*?(\d)["\s][^>]*>)?/g)) {
        const k = m[2] ? +m[2] : ++i
        if (k >= 1 && k <= 3) seg[k] = +m[1]
      }
      win.push(seg[1]); top2.push(seg[1] + seg[2]); top3.push(seg[1] + seg[2] + seg[3])
    }
    if (win.slice(1).every((x) => !x)) return null
    return { win, top2, top3 }
  }
  const courseCache = (() => { try { return JSON.parse(localStorage.getItem('are_course') || '{}') } catch (e) { return {} } })() // { toban: { d, v } }
  const saveCourse = () => { try { localStorage.setItem('are_course', JSON.stringify(courseCache)) } catch (e) {} }
  const courseOf = (t) => (courseCache[t] && courseCache[t].v) || null
  const courseStale = (t) => !courseCache[t] || (Date.now() - courseCache[t].d > 7 * 86400e3)

  // ---------- 展示で見せない選手（スタート展示のSTと本番のSTの差） ----------
  const exCache = (() => { try { return JSON.parse(localStorage.getItem('are_exst') || '{}') } catch (e) { return {} } })() // { q: { toban: 'F.03' } }
  const saveEx = () => { try { const k = Object.keys(exCache); if (k.length > 3000) k.slice(0, k.length - 3000).forEach((x) => delete exCache[x]); localStorage.setItem('are_exst', JSON.stringify(exCache)) } catch (e) {} }
  const stNum = (x) => (!x ? null : /^F/.test(x) ? -nf(x) : /^L/.test(x) ? null : nf(x))
  function putEx(q, bi) {
    if (!bi || !bi.toban || !Object.keys(bi.stt || {}).length) return
    const v = {}
    for (const [b, t] of Object.entries(bi.toban)) if (bi.stt[b]) v[t] = bi.stt[b]
    if (Object.keys(v).length) exCache[q] = v
  }
  function sandOf(b) {
    const d = []
    for (const m of b.meetSt || []) {
      const e = exCache[m.q] && stNum(exCache[m.q][b.toban])
      if (e != null && e >= 0) d.push(e - m.st)
    }
    if (d.length < 3) return null
    const avg = d.reduce((s, x) => s + x, 0) / d.length
    return { n: d.length, avg, sand: avg >= 0.06, full: Math.abs(avg) <= 0.025 }
  }

  // ---------- チルトの実績（過去レースの直前情報からチルト角度を拾い、着順と合わせる） ----------
  const TILT_HI = 0.5
  const tiltCache = (() => { try { return JSON.parse(localStorage.getItem('are_tilt') || '{}') } catch (e) { return {} } })() // { toban: { q: tilt } }
  const saveTilt = () => { try { localStorage.setItem('are_tilt', JSON.stringify(tiltCache)) } catch (e) {} }
  function tiltStat(t, links) {
    const c = tiltCache[t]
    if (!c || !links) return null
    const hi = [], lo = []
    const seen = new Set()
    for (const l of links) {
      if (seen.has(l.q)) continue; seen.add(l.q)
      const v = c[l.q]; if (v == null) continue
      ;(v >= TILT_HI ? hi : lo).push(l.p)
    }
    const agg = (a) => ({ n: a.length, w: a.filter((p) => p === 10).length, t3: a.filter((p) => p >= 6).length, avg: a.length ? a.reduce((s, x) => s + x, 0) / a.length : 0 })
    const H = agg(hi), O = agg(lo)
    let verdict = '実績少'
    if (H.n >= 3) {
      const hr = H.t3 / H.n, orr = O.n >= 3 ? O.t3 / O.n : null
      const good = (hr >= 0.5 && (orr == null || hr >= orr - 0.15)) || (O.n >= 3 && H.avg >= O.avg + 0.5)
      verdict = good ? '跳ね巧者' : (hr < 0.3 || (orr != null && hr < orr - 0.25)) ? '跳ねて苦戦' : '跳ねて並'
    }
    return { H, O, verdict }
  }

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
  const linksOf = (b) => [...(b.meetLinks || []), ...(back3Cache.l[b.toban] || [])]
  let todayTilt = {}   // toban → { t, race }
  function buildTodayTilt() {
    todayTilt = {}
    for (const x of Object.values(ar.races)) {
      const bi = x.before
      if (!bi || !bi.toban) continue
      for (const [b, t] of Object.entries(bi.tilt || {})) {
        const tb = bi.toban[b]; if (!tb) continue
        const cur = todayTilt[tb]
        if (!cur || t > cur.t) todayTilt[tb] = { t, race: `${x.venue}${x.rno}R` }
      }
    }
  }
  function scoreRace(r) {
    const L = r.list
    if (!L) return null
    const B = {}; L.boats.forEach((b) => { b.form = formOf(b); b.sand = sandOf(b); B[b.boat] = b })
    const isSand = (n) => !!(B[n] && B[n].sand && B[n].sand.sand)
    const sandList = L.boats.filter((b) => b.sand && b.sand.sand)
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
      if (e1 && (e1 - bestEx[1] >= 0.1 || rank1 >= 5) && !isSand(1)) add(head, 5, `1号艇の展示タイムが悪い（${e1.toFixed(2)}）`)
      else if (e1 && rank1 <= 2) add(kata, 5, '1号艇の展示タイムが上位')
      if (bestEx[0] >= 4) { add(head, 4, `${bestEx[0]}号艇が展示1番時計`); add(himo, 4, '') }
    }
    // 進入（スタート展示）
    const co = bi.course || []
    if (co.length >= 5) {
      if (co[0] !== 1) add(head, 8, `前づけ：スタート展示で1号艇がインでない（${co.join('')}）`)
      else if (co.some((b, i) => b !== i + 1)) { add(head, 4, `進入が乱れそう（${co.join('')}）`); add(himo, 3, '') }
    }

    // 展示で見せない選手がいる時は、その選手の展示を割り引く
    if (sandList.length) {
      if (sandList.length >= 2) add(head, 3, `展示で見せない選手が${sandList.length}人（展示が当てになりにくいレース）`)
    }
    // スタート展示のST（F.03＝フライング気味）
    const stt = bi.stt || {}
    const stv = (x) => (!x ? null : /^F/.test(x) ? -nf(x) : /^L/.test(x) ? 1 : nf(x))
    if (Object.keys(stt).length >= 5) {
      const s1 = stv(stt[1])
      if (s1 != null && s1 >= 0.2 && isSand(1)) add(kata, 2, `1号艇のスタート展示は遅い（${stt[1]}）が、展示で見せない選手なので割り引き`)
      else if (s1 != null && (s1 >= 0.2 || s1 < 0)) add(head, 5, `1号艇のスタート展示が${s1 < 0 ? 'フライング' : '遅い'}（${stt[1]}）`)
      else if (s1 != null && s1 <= 0.1) add(kata, 4, `1号艇のスタート展示が速い（${stt[1]}）`)
      const ok = Object.entries(stt).map(([b, x]) => [+b, stv(x)]).filter(([, v]) => v != null && v >= 0)
      if (ok.length >= 5) {
        const fs = ok.reduce((a, b) => (b[1] < a[1] ? b : a))
        if (fs[0] >= 3 && fs[1] <= 0.1 && (s1 == null || s1 < 0 || s1 - fs[1] >= 0.08)) { add(head, 4, `${fs[0]}号艇のスタート展示が速い（${stt[fs[0]]}）`); add(himo, 3, '') }
      }
    }
    // チルト（跳ねる＝伸び型。外からのまくりに注意）
    for (const [b, t] of Object.entries(bi.tilt || {})) {
      if (t < TILT_HI) continue
      const bb = B[+b]; if (!bb) continue
      const ts = tiltStat(bb.toban, linksOf(bb))
      const v = ts ? ts.verdict : '実績少'
      const big = t >= 1.0
      if (+b === 1) { add(head, 2, `1号艇がチルト${(+t).toFixed(1)}度（伸び型でインは不安定になりやすい）`); continue }
      const pts = v === '跳ね巧者' ? (big ? 10 : 6) : v === '跳ねて苦戦' ? (big ? 2 : 1) : (big ? 5 : 2)
      const why = `${b}号艇がチルト${(+t).toFixed(1)}度${v === '跳ね巧者' ? '（跳ねて勝てている選手）' : v === '跳ねて苦戦' ? '（跳ねても成績は今ひとつ）' : ''}`
      add(head, pts, why); add(himo, Math.round(pts * 0.7), '')
    }
    // 今日すでにチルトを跳ねた選手（このレースの展示前でも警戒）
    for (const bb of others) {
      if ((bi.tilt || {})[bb.boat] != null) continue
      const tt = todayTilt[bb.toban]
      if (tt && tt.t >= TILT_HI && bb.boat >= 3) { add(head, 3, `${bb.boat}号艇は今日チルト${tt.t.toFixed(1)}度で走っている`); add(himo, 2, '') }
    }
    // 部品交換（シリンダ・ピストンなどの大きな整備は一か八か）
    const p1 = (bi.parts || {})[1]
    if (p1 && p1.length) {
      const big = p1.some((x) => /シリンダ|ピストン|キャリ|クランク|ギヤ|電気|ケース/.test(x))
      add(head, big ? 5 : 2, `1号艇が部品交換（${p1.join('・')}）`)
    }
    // 安定板・周回短縮・進入固定
    const lab = `${bi.labels || ''} ${L.title || ''}`
    if (/安定板/.test(lab)) { add(head, 4, '安定板使用（水面が荒れている）'); add(himo, 2, '') }
    if (/周回|2周/.test(lab)) add(head, 3, '周回短縮')
    if (/進入固定/.test(lab)) add(kata, 4, '進入固定')
    // 当地が苦手な1号艇
    if (b1.lWin && b1.gWin - b1.lWin >= 1.0) add(head, 3, `1号艇は当地が苦手（当地勝率${b1.lWin.toFixed(2)}）`)
    else if (b1.lWin && b1.lWin - b1.gWin >= 0.8) add(kata, 4, `1号艇は当地が得意（当地勝率${b1.lWin.toFixed(2)}）`)

    // ===== 組み合わせパターン（コンボ）：2つの条件が重なると荒れやすい =====
    const combos = [], focus0 = []
    const combo = (name, p, h = 0) => { combos.push(name); add(head, p, `【コンボ】${name}`); if (h) add(himo, h, '') }
    const C = (b) => (b ? courseOf(b.toban) : null)
    const B4 = B[4], B2 = B[2], B3 = B[3], B5 = B[5]
    const wk = windKind(bi.windDir), wind = bi.wind || 0
    const stv2 = (x) => (!x ? null : /^F/.test(x) ? -nf(x) : nf(x))
    // ① 1号艇がF持ち × 4号艇がスタート巧者
    if (b1.F >= 1 && B4 && B4.st && (B4.st <= 0.13 || (stv2(stt[4]) != null && stv2(stt[4]) >= 0 && stv2(stt[4]) <= 0.08)))
      combo(`1号艇がF持ち × 4号艇がスタート巧者（平均ST${B4.st.toFixed(2)}）`, 10)
    // ② 前付け発生 × インの助走距離不足
    if (co.length === 6 && L.boats.length === 6) {
      const intruder = co.slice(0, 3).find((b) => b >= 4)
      if (intruder) combo(`前付け発生（${intruder}号艇が${co.indexOf(intruder) + 1}コース）× インの助走距離不足`, 10, 3)
    }
    // ③ 強い向かい風 × ダッシュ勢（4〜6コース）の伸び足上位
    if (wk === 'head' && wind >= 4 && exs.length >= 5) {
      const dash = co.length >= 5 ? co.slice(3) : [4, 5, 6]
      const top2ex = [...exs].sort((a, b) => a[1] - b[1]).slice(0, 2).map(([b]) => b)
      const d = top2ex.filter((b) => dash.includes(b))
      if (d.length) combo(`強い向かい風${wind}m × ダッシュ勢の伸び足上位（${d.join('・')}号艇）`, 10, 3)
    }
    // ④ 強い追い風 × 2号艇が差し巧者
    if (wk === 'tail' && wind >= 4 && C(B2) && C(B2).win[2] >= 20)
      combo(`強い追い風${wind}m × 2号艇が差し巧者（2コース1着率${Math.round(C(B2).win[2])}%）`, 9)
    // ⑤ 1号艇が低調モーター × 外艇がエースモーター
    const ace = others.filter((b) => b.boat >= 4 && b.m2 >= 45)
    if (b1.m2 && b1.m2 < 32 && ace.length)
      combo(`1号艇が低調モーター（${b1.m2.toFixed(0)}%）× ${ace[0].boat}号艇がエースモーター（${ace[0].m2.toFixed(0)}%）`, 9, 4)
    // ⑥ 3号艇がまくり型 × 5号艇がまくり差し巧者
    if (C(B3) && C(B5) && C(B3).win[3] >= 18 && B3.st && B3.st <= 0.15 && (C(B5).win[5] >= 10 || C(B5).top2[5] >= 30))
      combo(`3号艇がまくり型（3コース1着率${Math.round(C(B3).win[3])}%）× 5号艇がまくり差し巧者（5コース1着率${Math.round(C(B5).win[5])}%）`, 10, 6)
    // ⑦ 荒水面 × 内艇（1〜3号艇）の操艇技術に不安
    const rough = (bi.wave || 0) >= 8 || wind >= 6 || /安定板/.test(lab)
    const shaky = L.boats.filter((b) => b.boat <= 3 && (b.cls === 'B2' || (b.age && b.age <= 23) || (b.cls === 'B1' && b.gWin < 4.5)))
    if (rough && shaky.length) combo(`荒水面 × 内艇の操艇技術に不安（${shaky.map((b) => `${b.boat}号艇${b.cls}${b.age && b.age <= 23 ? '・' + b.age + '歳' : '・勝率' + b.gWin.toFixed(2)}`).join('・')}）`, 9, 4)
    // ⑧ 1号艇の逃げ率が低い × 外艇に当地巧者
    const local = others.filter((b) => b.boat >= 4 && b.lWin >= 6.0 && b.lWin >= b.gWin + 0.6)
    if (C(b1) && C(b1).win[1] > 0 && C(b1).win[1] < 45 && local.length)
      combo(`1号艇の逃げ率が低い（1コース1着率${Math.round(C(b1).win[1])}%）× ${local[0].boat}号艇が当地巧者（当地勝率${local[0].lWin.toFixed(2)}）`, 9)
    // ⑨ 4カドのまくり屋：調子が良ければそのまままくる／悪ければ1・2号艇に止められて5・6号艇に展開
    let kado = null
    {
      const full = co.length === 6 && L.boats.length === 6
      const kb = B[full ? co[3] : 4], cs = C(kb)
      if (kb && cs && cs.top3[4] > 0 && cs.win[4] >= 18) {
        const exR = {}
        if (exs.length >= 5) [...exs].sort((a, b) => a[1] - b[1]).forEach(([b], i) => { exR[b] = i + 1 })
        const sv = stv2(stt[kb.boat])
        let cond = 0
        const good = [], bad = []
        if (kb.form) { if (kb.form.delta >= 0.5) { cond++; good.push('近況好調') } else if (kb.form.delta <= -1) { cond--; bad.push('近況不調') } }
        if (exR[kb.boat] && !(kb.sand && kb.sand.sand)) { if (exR[kb.boat] <= 2) { cond++; good.push(`展示${exR[kb.boat]}位`) } else if (exR[kb.boat] >= 5) { cond--; bad.push(`展示${exR[kb.boat]}位`) } }
        if (sv != null && !(kb.sand && kb.sand.sand)) { if (sv >= 0 && sv <= 0.1) { cond++; good.push(`スタ展${stt[kb.boat]}`) } else if (sv >= 0.2) { cond--; bad.push(`スタ展${stt[kb.boat]}`) } }
        if (kb.m2) { if (kb.m2 >= 40) { cond++; good.push(`モーター${kb.m2.toFixed(0)}%`) } else if (kb.m2 < 30) { cond--; bad.push(`モーター${kb.m2.toFixed(0)}%`) } }
        const base = `4カドのまくり屋 ${kb.boat}号艇${kb.name}（4コース1着率${Math.round(cs.win[4])}%）`
        if (cond >= 1) { kado = { boat: kb.boat, type: 'good' }; combo(`${base} × 調子良し（${good.join('・')}）→ そのまままくり`, 11) }
        else if (cond <= -1) { kado = { boat: kb.boat, type: 'bad' }; combo(`${base} × 調子いまいち（${bad.join('・')}）→ 1・2号艇が抵抗、5・6号艇に展開`, 8, 6) }
        else { kado = { boat: kb.boat, type: 'mid' }; combo(`${base} → 仕掛けは必ずある。展開が動く`, 7, 3) }
      }
    }
    if (combos.length >= 2) add(head, 5, `コンボが${combos.length}つ重なっている`)
    // ===== 人気のズレ：オッズの売れ方 vs そのコースでの実力 =====
    const pop = []
    if (mk) {
      const PRIOR = [0, 0.55, 0.14, 0.12, 0.11, 0.06, 0.02]  // コース別1着率の目安（全国のおおよそ）
      const courseNo = (b) => (co.length === 6 && L.boats.length === 6 ? co.indexOf(b.boat) + 1 : b.boat)
      const exRank = {}
      if (exs.length >= 5) [...exs].sort((a, b) => a[1] - b[1]).forEach(([b], i) => { exRank[b] = i + 1 })
      const raw = L.boats.map((b) => {
        const c = courseNo(b)
        const cs = C(b)
        let p = cs && cs.win[c] != null && cs.top3[c] > 0 ? 0.7 * (cs.win[c] / 100) + 0.3 * PRIOR[c] : PRIOR[c] * (b.cls === 'A1' ? 1.35 : b.cls === 'A2' ? 1.1 : b.cls === 'B2' ? 0.6 : 0.85)
        if (b.form) p *= Math.exp(0.12 * clamp(b.form.delta, -3, 3))
        if (b.m2) p *= Math.exp(0.015 * clamp(b.m2 - 35, -20, 25))
        if (exRank[b.boat] === 1) p *= 1.12; else if (exRank[b.boat] >= 6) p *= 0.88
        return { b, c, p: Math.max(p, 0.003), hasC: !!(cs && cs.top3[c] > 0) }
      })
      const tot = raw.reduce((s, x) => s + x.p, 0)
      for (const x of raw) {
        const mdl = x.p / tot, mkt = mk.win[x.b.boat] || 0
        const r = mkt / mdl
        let type = ''
        if (mkt >= 0.12 && r >= 1.5) type = '人気先行'
        else if (mdl >= 0.1 && r <= 0.6) type = '人気薄の実力者'
        pop.push({ boat: x.b.boat, name: x.b.name, cls: x.b.cls, age: x.b.age, course: x.c, mkt, mdl, r, type, hasC: x.hasC, cw: x.hasC ? C(x.b).win[x.c] : null })
      }
      for (const q of pop) {
        if (q.type === '人気先行') {
          if (q.boat === 1) add(head, Math.min(12, Math.round((q.r - 1) * 10)), `1号艇が人気先行（売れ方${Math.round(q.mkt * 100)}%／実力${Math.round(q.mdl * 100)}%）`)
          else add(head, 3, `${q.boat}号艇が人気先行（${q.course}コースの実力以上に売れている）`)
        } else if (q.type === '人気薄の実力者' && q.boat !== 1) {
          add(head, 6, `${q.boat}号艇は人気薄の実力者（売れ方${Math.round(q.mkt * 100)}%／実力${Math.round(q.mdl * 100)}%）`); add(himo, 4, '')
          if (!focus0.includes(q.boat)) focus0.push(q.boat)
        } else if (q.boat === 1 && q.mdl > q.mkt * 1.2) add(kata, 6, `1号艇は実力の割に売れていない（実力${Math.round(q.mdl * 100)}%）`)
      }
    }

    // ===== 2コースの選手のタイプ：2着キープ型か、1着を狙って攻める型か =====
    let twoType = '', twoBoat = 0
    {
      const tb = co.length === 6 && L.boats.length === 6 ? co[1] : 2
      const bb = B[tb], cs = C(bb)
      if (bb && cs && cs.top3[2] > 0) {
        const w2 = cs.win[2], s2 = cs.top2[2] - cs.win[2]
        const inStrong = (C(b1) && C(b1).win[1] >= 55) || ((b1.cls === 'A1' || b1.cls === 'A2') && gap >= 0)
        if (s2 >= 25 && s2 >= w2 * 1.3) {
          twoType = '2着キープ型'; twoBoat = tb
          if (inStrong && tb !== 1) add(kata, 12, `2コースの${tb}号艇が2着キープ型（2コース 1着${Math.round(w2)}%・2着${Math.round(s2)}%）→ 1-${tb}が堅い`)
          else add(kata, 4, `2コースの${tb}号艇が2着キープ型`)
        } else if (w2 >= 20 && w2 >= s2) {
          twoType = '攻める型'; twoBoat = tb
          add(head, 5, `2コースの${tb}号艇が1着を狙って攻める型（2コース 1着${Math.round(w2)}%・2着${Math.round(s2)}%）`)
        }
      }
    }

    // ===== コース巧者・コースが苦手：その選手が「今日入るコース」での1着率を見る =====
    const aceL = []
    {
      const AVG = [0, 55, 14, 12, 11, 6, 2]
      const TYPE = { 2: '差し巧者', 3: 'まくり・まくり差し巧者', 4: 'カド巧者', 5: 'まくり差し巧者', 6: '大外（6コース）巧者' }
      const full = co.length === 6 && L.boats.length === 6
      const triAll = mk ? Object.entries(r.tri).sort((a, b) => a[1] - b[1]) : []
      for (const b of L.boats) {
        const c = full ? co.indexOf(b.boat) + 1 : b.boat
        const cs = C(b)
        if (!cs || !(cs.top3[c] > 0)) continue
        const w = cs.win[c]
        if (c >= 2 && w >= 18) {
          const share = mk ? mk.win[b.boat] : null
          const cheap = share != null && share <= 0.15
          const nb = full ? co[c] : c + 1   // 右隣（1つ外のコース）
          const from = triAll.filter(([k]) => +k[0] === b.boat).slice(0, 3).map(([k, o]) => ({ k, o }))
          const right = nb && nb <= 6 ? triAll.filter(([k]) => +k[0] === nb && +k[2] === b.boat).slice(0, 3).map(([k, o]) => ({ k, o })) : []
          aceL.push({ boat: b.boat, name: b.name, cls: b.cls, c, w, avg: AVG[c], type: TYPE[c], share, cheap, nb: nb <= 6 ? nb : 0, from, right })
          if (!(kado && kado.boat === b.boat)) {
            add(head, cheap ? 9 : 5, `${b.boat}号艇は${c}コースの${TYPE[c]}（1着率${Math.round(w)}%・全国の目安${AVG[c]}%）${cheap ? '、しかも人気薄' : ''}`)
            add(himo, cheap ? 5 : 3, '')
          }
          if (!focus0.includes(b.boat)) focus0.push(b.boat)
        } else if (c >= 2 && c <= 3 && w < AVG[c] * 0.45 && (b.cls === 'A1' || b.cls === 'A2')) {
          add(head, 2, `${b.boat}号艇はA級だが${c}コースが苦手（1着率${Math.round(w)}%）`)
          add(kata, 3, '')
        }
      }
    }

    // 堅い側：1号艇の逃げ率が高い
    if (C(b1) && C(b1).win[1] >= 65) add(kata, 8, `1号艇の逃げ率が高い（1コース1着率${Math.round(C(b1).win[1])}%）`)

    const sum = (arr) => clamp(arr.reduce((s, [p]) => s + p, 0))
    let headR = sum(head), himoR = sum(himo), kataR = clamp(sum(kata) - headR * 0.3)
    // 1号艇が弱い時は「紐荒れ」ではなく「頭荒れ」
    if (b1.cls === 'B1' || b1.cls === 'B2' || gap < -0.3) himoR *= 0.4
    // 堅さは100点満点：3連単1番人気が5〜10倍なら満点級、15倍で約80点、20倍で約65点、40倍で25点
    const favPts = (o) => {
      const x = Math.log(o), pts = [[Math.log(7), 100], [Math.log(10), 97], [Math.log(15), 82], [Math.log(20), 66], [Math.log(40), 25], [Math.log(80), 0]]
      if (x <= pts[0][0]) return 100
      for (let i = 1; i < pts.length; i++) if (x <= pts[i][0]) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i]; return y0 + ((x - x0) / (x1 - x0)) * (y1 - y0) }
      return 0
    }
    const kataRule = clamp(kataR * 1.4)
    let headS = headR, himoS = himoR, kataS = Math.min(85, kataRule)
    const mkr = []
    if (mk) {
      const mHead = lin(0.75 - mk.p1, 0, 0.55) * 0.7 + lin(Math.log(mk.fav[1]), Math.log(4), Math.log(40)) * 0.3
      const mHimo = mk.fav1 ? lin(Math.log(mk.fav1[1]), Math.log(5), Math.log(30)) : 0
      const mKata = favPts(mk.fav[1]) * 0.75 + lin(mk.p1, 0.45, 0.78) * 0.25
      headS = headR * 0.55 + mHead * 0.45
      himoS = himoR * 0.55 + mHimo * 0.45 * (mk.p1 >= 0.45 ? 1 : 0.4)
      kataS = mKata * 0.75 + kataRule * 0.25
      mkr.push(`1号艇の1着人気 ${Math.round(mk.p1 * 100)}%`, `3連単1番人気 ${mk.fav[0]} ${f1(mk.fav[1])}倍`)
    }
    const tidy = (arr) => arr.filter(([, w]) => w).sort((a, b) => b[0] - a[0]).map(([, w]) => w)
    const isHimo = himoS > headS
    const focus = [...focus0]
    if (isHimo) others.filter((b) => (b.boat >= 4 && (rising(b) || b.cls === 'A1' || b.cls === 'A2'))).forEach((b) => focus.push(b.boat))
    else {
      if (gap < 0 && !focus.includes(best.boat)) focus.push(best.boat)
      others.filter((b) => b.boat >= 4 && (rising(b) || b.cls === 'A1')).forEach((b) => { if (!focus.includes(b.boat)) focus.push(b.boat) })
      if (exs.length >= 5) { const be = exs.reduce((a, b) => (b[1] < a[1] ? b : a)); if (be[0] !== 1 && !focus.includes(be[0])) focus.push(be[0]) }
    }
    // 堅い時の本線（オッズがあれば人気順、なければ勝率順）
    let line = []
    if (mk && twoType === '2着キープ型' && twoBoat !== 1) {
      line = Object.entries(r.tri).filter(([k]) => k.startsWith(`1-${twoBoat}-`)).sort((a, b) => a[1] - b[1]).slice(0, 3).map(([k, o]) => ({ k, o }))
    } else if (mk) line = mk.top.slice(0, 3).map(([k, o]) => ({ k, o }))
    else { const o = [...others].sort((a, b) => b.gWin - a.gWin).map((b) => b.boat); line = [`1-${o[0]}-${o[1]}`, `1-${o[1]}-${o[0]}`, `1-${o[0]}-${o[2]}`].map((k) => ({ k, o: null })) }
    // 4カドまくり屋がいる時の注目
    let kadoOuter = []
    if (kado) {
      if (kado.type === 'bad') {
        const full = co.length === 6 && L.boats.length === 6
        kadoOuter = full ? co.slice(4) : [5, 6]
        focus.splice(0, focus.length, ...kadoOuter, ...focus.filter((b) => !kadoOuter.includes(b) && b !== kado.boat))
      } else {
        focus.splice(0, focus.length, kado.boat, ...focus.filter((b) => b !== kado.boat))
      }
    }
    // 狙い目（3連単オッズが出ていれば人気順に4点）
    let aim = []
    if (mk && focus.length) {
      const tri = Object.entries(r.tri).sort((a, b) => a[1] - b[1])
      aim = (kado && kado.type === 'bad'
        ? tri.filter(([k]) => kadoOuter.some((f) => k.slice(0, 3).includes(String(f))) && !k.startsWith(String(kado.boat)))
        : isHimo && !(kado && kado.type === 'good')
          ? tri.filter(([k]) => k[0] === '1' && focus.some((f) => k.slice(2).includes(String(f))))
          : tri.filter(([k]) => +k[0] === focus[0])).filter(([, o]) => o >= ARE_ODDS).slice(0, 4).map(([k, o]) => ({ k, o }))
    }
    // ===== 予想買い目：3連単120通りの確率を出して上から選ぶ =====
    let tk = null
    {
      const P1 = [0, 0.55, 0.14, 0.12, 0.11, 0.06, 0.02], P3 = [0, 0.75, 0.55, 0.5, 0.45, 0.35, 0.25]
      const full = co.length === 6 && L.boats.length === 6
      const exR = {}
      if (exs.length >= 5) [...exs].sort((a, b) => a[1] - b[1]).forEach(([b], i) => { exR[b] = i + 1 })
      const w = {}, sv = {}
      for (const b of L.boats) {
        const c = full ? co.indexOf(b.boat) + 1 : b.boat
        const cs = C(b), has = cs && cs.top3[c] > 0
        const cf = b.cls === 'A1' ? 1.35 : b.cls === 'A2' ? 1.1 : b.cls === 'B2' ? 0.6 : 0.85
        let a = has ? 0.7 * (cs.win[c] / 100) + 0.3 * P1[c] : P1[c] * cf
        let t = has ? 0.7 * (cs.top3[c] / 100) + 0.3 * P3[c] : P3[c] * Math.sqrt(cf)
        let adj = 1
        if (b.form) adj *= Math.exp(0.12 * clamp(b.form.delta, -3, 3))
        if (b.m2) adj *= Math.exp(0.015 * clamp(b.m2 - 35, -20, 25))
        if (!(b.sand && b.sand.sand)) { if (exR[b.boat] === 1) adj *= 1.12; else if (exR[b.boat] >= 6) adj *= 0.88 }
        w[b.boat] = Math.max(a * adj, 0.003); sv[b.boat] = Math.max(t * Math.sqrt(adj), 0.03)
      }
      // ここまでの読み（展開）を反映
      for (const f of focus.slice(0, 2)) if (w[f]) w[f] *= 1.3
      if (kado) {
        if (kado.type === 'good') w[kado.boat] *= 1.5
        else if (kado.type === 'bad') { w[kado.boat] *= 0.6; sv[kado.boat] *= 0.7; for (const o of kadoOuter) if (w[o]) { w[o] *= 1.2; sv[o] *= 1.4 } }
      }
      if (twoType === '2着キープ型' && sv[twoBoat]) sv[twoBoat] *= 1.5
      // 12/19 v11.20（タクゾーさん「まくり差しの場合、右隣はスペースが出来ない」）：右隣（1つ外）の上乗せ（1着×1.15・2/3着×1.15）はやめた
      //   2021/11〜2026/12の公式記録：巧者の右隣の1着率はどのコースでも下がる（2→3コース 13.4%→10.1%、3→4 11.0%→7.9%、4→5 6.0%→5.0%、5→6 1.82%→1.43%）
      //   5コースがまくり差しで1着のとき6コースの2着は7.5%（まくりで1着のときは23.5%）
      for (const a of aceL) { if (w[a.boat]) w[a.boat] *= 1.25 }
      const bs = L.boats.map((b) => b.boat)
      const W = bs.reduce((s, b) => s + w[b], 0), SV = bs.reduce((s, b) => s + sv[b], 0)
      const P = {}
      let tot = 0
      for (const i of bs) for (const j of bs) for (const k of bs) {
        if (i === j || j === k || i === k) continue
        const v = (w[i] / W) * (sv[j] / (SV - sv[i])) * (sv[k] / (SV - sv[i] - sv[j]))
        P[`${i}-${j}-${k}`] = v; tot += v
      }
      for (const k in P) P[k] /= tot
      const Pmod = { ...P }   // 予想だけの確率（オッズを混ぜる前）
      if (mk) {   // オッズ（みんなの読み）とも合わせる
        let q = 0
        for (const k in P) if (r.tri[k]) q += 1 / r.tri[k]
        for (const k in P) P[k] = 0.55 * P[k] + 0.45 * (r.tri[k] ? 1 / r.tri[k] / q : 0)
      }
      const all = Object.entries(P).sort((a, b) => b[1] - a[1]).map(([k, p]) => ({ k, p, pm: Pmod[k], o: mk ? r.tri[k] || null : null }))
      const pack = (arr) => {
        const hit = arr.reduce((s, x) => s + x.p, 0)
        const withO = arr.filter((x) => x.o)
        const syn = withO.length === arr.length && arr.length ? 1 / arr.reduce((s, x) => s + 1 / x.o, 0) : null
        return { list: arr, hit, syn }
      }
      // 各目の倍率（オッズが出ていれば実際のオッズ、なければ確率からの目安）
      for (const x of all) x.oe = x.o || (x.p > 0 ? 0.75 / x.p : 9999)
      const pAre = all.filter((x) => x.oe >= ARE_ODDS).reduce((s, x) => s + x.p, 0)
      const pMan = all.filter((x) => x.oe >= BIG_ODDS).reduce((s, x) => s + x.p, 0)
      const pAreHead1 = all.filter((x) => x.oe >= ARE_ODDS && x.k[0] === '1').reduce((s, x) => s + x.p, 0)
      // オッズだけから見た見込み。実際のレースで確かめると、オッズだけの方が当たりに近かった（12/10の144レース）
      let pMk = null, pMkMan = null
      if (mk) {
        let q = 0, a = 0, m = 0
        for (const [k, o] of Object.entries(r.tri)) { q += 1 / o; if (o >= ARE_ODDS) a += 1 / o; if (o >= BIG_ODDS) m += 1 / o }
        if (q) { pMk = a / q; pMkMan = m / q }
      }
      // 表示・点数に使う見込み：オッズがあればオッズ8割＋予想2割、なければ予想を実績に合わせて縮める（予想は高めに出るため×0.66）
      const pAreF = pMk != null ? 0.8 * pMk + 0.2 * pAre * 0.66 : pAre * 0.66
      const pManF = pMkMan != null ? 0.8 * pMkMan + 0.2 * pMan * 0.66 : pMan * 0.66
      const kataT = all.slice(0, 8)
      // 荒れ用20点：80倍以上（＝荒れの目）だけから選ぶ。上限なし（青天井）
      //  ・本線の枠12点：来る確率の高い順
      //  ・穴の枠8点：150倍以上で、予想（オッズを混ぜない）の確率×倍率が大きい順＝「みんなが思うより来そう」な大穴
      //  ・予想で約670回に1回も来ない目は「さすがに来ない」として外す
      const cand = all.filter((x) => x.oe >= ARE_ODDS && x.pm >= P_FLOOR)
      const main = cand.slice(0, 12)
      const ana = cand.filter((x) => !main.includes(x) && x.oe >= ANA_ODDS).sort((a, b) => b.pm * b.oe - a.pm * a.oe).slice(0, 8)
      for (const x of ana) x.ana = true
      const areT = [...main, ...ana, ...cand.filter((x) => !main.includes(x) && !ana.includes(x))].slice(0, 20)
      tk = { are: pack(areT), kata: pack(kataT), pAre: pAreF, pMan: pManF, pAreHead1: pAreHead1 * (pAreF / (pAre || 1)), pMk, pModel: pAre }
    }

    return {
      tk,
      aim, combos, pop, twoType, twoBoat, kado, ace: aceL, sand: sandList.map((b) => ({ boat: b.boat, name: b.name, avg: b.sand.avg, n: b.sand.n })), exReady: exs.length >= 5,
      // 荒れ度＝「3連単が80倍以上で決まる見込み」が中心（4分の3）。残り4分の1は荒れる要素の点数
      are: Math.round(tk ? lin(tk.pAre, 0.06, 0.38) * 0.75 + Math.max(headS, himoS) * 0.25 : Math.max(headS, himoS)),
      pAre: tk ? tk.pAre : null, pMan: tk ? tk.pMan : null, pMk: tk ? tk.pMk : null, pModel: tk ? tk.pModel : null,
      head: Math.round(headS), himo: Math.round(himoS), kata: Math.round(kataS),
      // 荒れの形：80倍以上の目のうち、1号艇1着の目の割合が多ければ紐荒れ、少なければ頭荒れ
      type: tk && tk.pAre > 0 ? (tk.pAreHead1 / tk.pAre >= 0.5 ? '紐荒れ' : '頭荒れ') : isHimo ? '紐荒れ' : '頭荒れ',
      whyAre: tidy(isHimo ? [...himo, ...head.filter(([p]) => p >= 5)] : head),
      whyKata: tidy(kata), mkr, focus, line, hasOdds: !!mk, hasBefore: exs.length >= 5 || bi.wind != null,
    }
  }

  // ---------- 取得 ----------
  const ar = { races: {}, busy: false, status: '', at: 0, done: 0, total: 0 }
  const DAYKEY = 'are_day'
  function saveDay() {
    try {
      const v = {}
      for (const [k, x] of Object.entries(ar.races)) if (x.sc) v[k] = { jcd: x.jcd, venue: x.venue, rno: x.rno, deadline: x.deadline, dl: x.dl, cancel: !!x.cancel, sc: x.sc, res: x.res || null }
      localStorage.setItem(DAYKEY, JSON.stringify({ d: hd, v }))
    } catch (e) {}
  }
  try { const o = JSON.parse(localStorage.getItem(DAYKEY) || '{}'); if (o.d === hd) for (const [k, x] of Object.entries(o.v)) ar.races[k] = x } catch (e) {}
  // ---------- 成績の記録（アプリと毎晩の自動記録で同じ計算を使う） ----------
  const SUMMARY_URL = 'https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/slit-data/summary.json'
  const BANDS_A = [[70, '70点以上'], [60, '60〜69点'], [50, '50〜59点'], [0, '50点未満']]
  const BANDS_K = [[90, '90点以上'], [80, '80〜89点'], [70, '70〜79点'], [0, '70点未満']]
  const bandOf = (v, B) => B.find(([t]) => v >= t)[1]
  function dayRecords() {
    return Object.entries(ar.races).filter(([, x]) => x.sc && !x.cancel).map(([k, x]) => ({
      k, v: x.venue, r: x.rno, are: x.sc.are, kata: x.sc.kata, type: x.sc.type, pa: x.sc.pAre != null ? Math.round(x.sc.pAre * 1000) / 1000 : null, pm: x.sc.pMk != null ? Math.round(x.sc.pMk * 1000) / 1000 : null, pmod: x.sc.pModel != null ? Math.round(x.sc.pModel * 1000) / 1000 : null,
      tA: x.sc.tk ? x.sc.tk.are.list.map((l) => l.k) : [], tK: x.sc.tk ? x.sc.tk.kata.list.map((l) => l.k) : [],
      tL: (x.sc.line || []).map((l) => l.k), res: x.res || null,
    }))
  }
  function aggDay(recs) {
    const z = () => ({ n: 0, hit: 0, cost: 0, back: 0 })
    const g = { A: { n: 0, man: 0, a50: 0, lose: 0, pay: 0 }, O: { n: 0, man: 0, a50: 0, lose: 0, pay: 0 }, K: { n: 0, win1: 0, line: 0 }, TA: z(), TK: z(), BA: {}, BK: {} }
    const areTop = new Set([...recs].sort((a, b) => b.are - a.are).slice(0, ARE_TOP).map((x) => x.k))
    const kataTop = new Set([...recs].sort((a, b) => b.kata - a.kata).slice(0, KATA_TOP).map((x) => x.k))
    const tk = (o, list, res) => { if (!list.length) return; o.n++; o.cost += list.length * 100; if (list.includes(res.k)) { o.hit++; o.back += res.pay } }
    for (const x of recs) {
      if (!x.res) continue
      const o = areTop.has(x.k) ? g.A : g.O
      o.n++; o.pay += x.res.pay; if (x.res.pay >= MAN_ODDS * 100) o.man++; if (x.res.pay >= ARE_ODDS * 100) o.a50++; if (x.res.k[0] !== '1') o.lose++
      if (areTop.has(x.k)) tk(g.TA, x.tA, x.res)
      if (kataTop.has(x.k)) { g.K.n++; if (x.res.k[0] === '1') g.K.win1++; if (x.tL.includes(x.res.k)) g.K.line++; tk(g.TK, x.tK, x.res) }
      const ba = bandOf(x.are, BANDS_A), bk = bandOf(x.kata, BANDS_K)
      tk(g.BA[ba] || (g.BA[ba] = z()), x.tA, x.res)
      tk(g.BK[bk] || (g.BK[bk] = z()), x.tK, x.res)
    }
    return g
  }
  function sumAgg(list) {
    const t = aggDay([])
    const addTo = (a, b) => { for (const k in b) a[k] = (a[k] || 0) + b[k] }
    for (const g of list) {
      for (const k of ['A', 'O', 'K', 'TA', 'TK']) addTo(t[k], g[k])
      for (const k of ['BA', 'BK']) for (const b in g[k] || {}) addTo(t[k][b] || (t[k][b] = { n: 0, hit: 0, cost: 0, back: 0 }), g[k][b])
    }
    return t
  }
  let summary = null, summaryAt = 0
  async function loadSummary() {
    if (summary && Date.now() - summaryAt < 10 * 60e3) return
    try { const r = await fetch(SUMMARY_URL + '?t=' + Math.floor(Date.now() / 300e3), { cache: 'no-store' }); if (r.ok) { summary = await r.json(); summaryAt = Date.now() } } catch (e) {}
  }
  // 自動記録用の入口（GitHubで毎晩この画面を動かして記録する）
  window.__slit = {
    status: () => ({ busy: ar.busy, at: ar.at, status: ar.status, n: Object.values(ar.races).filter((x) => x.sc).length }),
    full: async () => {
      await loadExHistory(1440)
      buildTodayTilt()
      for (const x of Object.values(ar.races)) if (x.list) { const sc = scoreRace(x); if (sc) x.sc = sc }
      saveDay()
    },
    missing: () => ({ sched: st.schedule.length, list: Object.values(ar.races).filter((x) => x.list).length, venues: new Set(st.schedule.map((r) => r.jcd)).size }),
    repair: async () => { st.schedAt = 0; await areLoad(false) },
    results: async () => { for (const x of Object.values(ar.races)) x.tries = 0; await loadResults(); await loadResults() },
    export: () => { const recs = dayRecords(); return { hd, recs, agg: aggDay(recs) } },
    buyOf: (x) => buyOf(x),   // 出す前の自動チェック用（12/18）
  }

  async function loadResults() {
    const now = Date.now()
    const fin = Object.values(ar.races).filter((x) => x.sc && !x.cancel && !x.res && x.dl < now - 3 * 60e3 && (x.tries || 0) < 4)
    if (!fin.length) return
    ar.status = `結果を確認中… ${fin.length}レース`; paint()
    await pool(fin, 3, async (x) => {
      x.tries = (x.tries || 0) + 1
      try { const r = parseResult(await get(`${BASE}/raceresult?rno=${x.rno}&jcd=${x.jcd}&hd=${hd}`)); if (r) x.res = r } catch (e) {}
    })
    saveDay()
  }
  // 締切が近いレースの選手について、今節の過去レースのスタート展示STを集める（本番STとの差を見るため）
  async function loadExHistory(withinMin) {
    const now = Date.now(), qs = new Set()
    for (const x of Object.values(ar.races)) {
      if (!x.list || x.dl < now || x.dl - now > withinMin * 60e3) continue
      for (const b of x.list.boats) for (const m of b.meetSt || []) if (!exCache[m.q] && !m.q.endsWith(`hd=${hd}`)) qs.add(m.q)
    }
    // 今日のレースは読み込み済みの直前情報を使う
    for (const x of Object.values(ar.races)) if (x.before) putEx(`rno=${x.rno}&jcd=${x.jcd}&hd=${hd}`, x.before)
    if (!qs.size) return
    let n = 0
    ar.status = `精度アップ中：展示の当てになり具合を確認中… 0/${qs.size}`; paint()
    await pool([...qs], 3, async (q) => {
      try { const bi = parseBefore(await get(`${BASE}/beforeinfo?${q}`)); putEx(q, bi); if (!exCache[q]) exCache[q] = {} } catch (e) {}
      n++; if (n % 10 === 0) { ar.status = `精度アップ中：展示の当てになり具合を確認中… ${n}/${qs.size}`; paint() }
    })
    saveEx()
  }
  // 締切25分前からは2分半ごとに直前情報とオッズを取り直す（展示は締切15分前ごろに出る）
  let fastBusy = false
  setInterval(async () => {
    if (ar.busy || fastBusy || !ar.at) return
    const now = Date.now()
    const soon = Object.values(ar.races).filter((x) => x.list && !x.cancel && x.dl > now && x.dl - now <= 25 * 60e3 && (!x.bAt || now - x.bAt > 150e3))
    if (!soon.length) return
    fastBusy = true
    try {
      const shown = new Set()
      const ranked = Object.values(ar.races).filter((x) => x.sc && x.list && x.dl > now)
      ;[...ranked].sort((a, b) => b.sc.are - a.sc.are).slice(0, 20).forEach((x) => shown.add(keyOf(x)))
      ;[...ranked].sort((a, b) => b.sc.kata - a.sc.kata).slice(0, 20).forEach((x) => shown.add(keyOf(x)))
      await pool(soon, 3, async (x) => {
        const q = `rno=${x.rno}&jcd=${x.jcd}&hd=${hd}`
        x.bAt = Date.now()
        try {
          const had = x.before && Object.keys(x.before.ex || {}).length >= 5
          const [hb, ht, h2] = await Promise.all([get(`${BASE}/beforeinfo?${q}`).catch(() => ''), get(`${BASE}/odds3t?${q}`).catch(() => ''), get(`${BASE}/odds2tf?${q}`).catch(() => '')])
          if (hb) { x.before = parseBefore(hb); putEx(q, x.before) }
          if (ht && !ht.includes('該当レースは中止')) { const t = parse3(ht, true); if (Object.keys(t).length) x.tri = t }
          if (h2 && !h2.includes('該当レースは中止')) { const t = parse2(h2); if (Object.keys(t.exacta).length) { x.ex = t.exacta; x.qu = t.quinella } }
          const has = x.before && Object.keys(x.before.ex || {}).length >= 5
          if (!had && has && x.sc) x.preEx = { are: x.sc.are, kata: x.sc.kata }
        } catch (e) {}
      })
      await loadExHistory(25)
      buildTodayTilt()
      const arrived = []
      for (const x of soon) {
        const sc = scoreRace(x); if (!sc) continue
        x.sc = sc
        if (x.preEx && !x.exToast && shown.has(keyOf(x))) { x.exToast = true; arrived.push(x) }
      }
      saveDay()
      if (arrived.length) {
        const x = arrived[0]
        // 12/16夜：SLITはバイブを鳴らさない（音とバイブはエッジオンザボートだけ）
        toast(`展示が出ました：${x.venue}${x.rno}R　荒れ ${x.preEx.are}→${x.sc.are}・堅さ ${x.preEx.kata}→${x.sc.kata}`)
      }
      paint()
    } finally { fastBusy = false }
  }, 30e3)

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
      await pool(need, 4, async (r) => {
        const k = keyOf(r)
        const x = ar.races[k] || (ar.races[k] = { ...r })
        const q = `rno=${r.rno}&jcd=${r.jcd}&hd=${hd}`
        try {
          if (!x.list) x.list = parseRacelist(await get(`${BASE}/racelist?${q}`))
          const [hb, ht, h2] = await Promise.all([get(`${BASE}/beforeinfo?${q}`).catch(() => ''), get(`${BASE}/odds3t?${q}`).catch(() => ''), get(`${BASE}/odds2tf?${q}`).catch(() => '')])
          if (hb) { x.before = parseBefore(hb); putEx(q, x.before) }
          if (ht && !ht.includes('該当レースは中止')) { const t = parse3(ht, true); if (Object.keys(t).length) x.tri = t }
          if (h2 && !h2.includes('該当レースは中止')) { const t = parse2(h2); if (Object.keys(t.exacta).length) { x.ex = t.exacta; x.qu = t.quinella } }
          if (ht && ht.includes('該当レースは中止')) x.cancel = true
        } catch (e) {}
        // 読み込んだレースから順にすぐ点数を出す（選手の細かいデータは後から足して出し直す）
        if (x.list && !x.cancel) { try { const sc = scoreRace(x); if (sc) x.sc = sc } catch (e) {} }
        ar.done++
        if (ar.done % 6 === 0 || ar.done === ar.total) { ar.status = `レースを読み込み中… ${ar.done}/${ar.total}（読んだ順に表示中）`; paint() }
      })
      saveDay()
      await loadExHistory(90)
      // 若手・ベテランだけ過去3節を見て「上り調子／下り坂」を判定
      const want = new Set()
      for (const x of Object.values(ar.races)) for (const b of (x.list && x.list.boats) || []) {
        if (b.toban && (b.age <= YOUNG_AGE || b.age >= VET_AGE) && !back3Cache.v[b.toban]) want.add(b.toban)
      }
      if (want.size) {
        let n = 0
        ar.status = `精度アップ中：若手・ベテランの近況を確認中… 0/${want.size}`; paint()
        await pool([...want], 3, async (t) => {
          try { back3Cache.v[t] = parseBack3(await get(`/owpc/pc/data/racersearch/back3?toban=${t}`)) } catch (e) {}
          n++; if (n % 10 === 0) { ar.status = `精度アップ中：若手・ベテランの近況を確認中… ${n}/${want.size}`; paint() }
        })
        saveB3()
      }
      // チルト注意報：跳ねている選手（今日の展示で0.5度以上）の過去レースのチルトを調べる
      buildTodayTilt()
      const tiltRacers = new Map()
      for (const x of Object.values(ar.races)) {
        if (!x.list || x.dl < Date.now()) continue
        for (const b of x.list.boats) {
          const t = ((x.before || {}).tilt || {})[b.boat]
          if ((t != null && t >= TILT_HI) || (todayTilt[b.toban] && todayTilt[b.toban].t >= TILT_HI)) tiltRacers.set(b.toban, b)
        }
      }
      if (tiltRacers.size) {
        const jobs = []
        for (const [t, b] of tiltRacers) {
          if (!back3Cache.l[t]) { try { await fetchBack3(t) } catch (e) {} }
          const c = tiltCache[t] || (tiltCache[t] = {})
          for (const l of linksOf(b).slice(0, 18)) if (!(l.q in c)) jobs.push([t, l.q])
        }
        let n = 0
        ar.status = `精度アップ中：チルトの実績を確認中… 0/${jobs.length}`; paint()
        await pool(jobs, 3, async ([t, q]) => {
          try {
            const bi = parseBefore(await get(`${BASE}/beforeinfo?${q}`))
            const boat = Object.keys(bi.toban || {}).find((k) => bi.toban[k] === t)
            tiltCache[t][q] = boat && bi.tilt[boat] != null ? bi.tilt[boat] : null
          } catch (e) {}
          n++; if (n % 10 === 0) { ar.status = `精度アップ中：チルトの実績を確認中… ${n}/${jobs.length}`; paint() }
        })
        saveB3(); saveTilt()
      }
      // コンボ・人気のズレ用：全選手のコース別成績（7日間は保存したものを使う）
      const cw = new Set()
      for (const x of Object.values(ar.races)) {
        if (!x.list || x.dl < Date.now()) continue
        for (const b of x.list.boats) if (b.toban && courseStale(b.toban)) cw.add(b.toban)
      }
      if (cw.size) {
        let n = 0
        ar.status = `精度アップ中：選手のコース別成績を確認中… 0/${cw.size}`; paint()
        await pool([...cw], 3, async (t) => {
          try { courseCache[t] = { d: Date.now(), v: parseCourse(await get(`/owpc/pc/data/racersearch/course?toban=${t}`)) } } catch (e) {}
          n++; if (n % 10 === 0) { ar.status = `精度アップ中：選手のコース別成績を確認中… ${n}/${cw.size}`; paint() }
          if (n % 40 === 0) saveCourse()
        })
        saveCourse()
      }
      buildTodayTilt()
      for (const x of Object.values(ar.races)) if (x.list && x.dl > Date.now()) { try { const sc = scoreRace(x); if (sc) x.sc = sc } catch (e) {} }
      saveDay()
      await loadResults()
      ar.at = Date.now()
      ar.status = `更新 ${clock()}`
    } catch (e) {
      ar.status = '通信エラー（もう一度「更新」を押してください）'
    }
    ar.busy = false
    paint()
  }
  setInterval(() => { if (!ar.busy && ar.at && Date.now() - ar.at > ARE_REFRESH_MIN * 60e3) areLoad(false) }, 30e3)

  // ---------- 荒れ予報の画面 ----------
  const boatC = ['', '#f4f4f4', '#222', '#e23b3b', '#2f6fe0', '#f2c200', '#1fa055']
  const boatT = ['', '#111', '#fff', '#fff', '#fff', '#111', '#fff']
  const bn = (n) => `<span class="bn" style="background:${boatC[n]};color:${boatT[n]}">${n}</span>`
  function boatTable(x) {
    const bi = x.before || {}
    return `<table class="bt"><tr><th>枠</th><th>選手</th><th>級</th><th>年齢</th><th>勝率</th><th>近況</th><th>モ2連</th><th>展示</th><th>ST展</th></tr>${x.list.boats.map((b) => `
      <tr><td>${bn(b.boat)}</td><td class="nm">${esc(b.name)}${b.F ? ' <span class="fl">F' + b.F + '</span>' : ''}${b.sand && b.sand.sand ? ' <span class="tl sb">控</span>' : ''}${bi.tilt && bi.tilt[b.boat] >= 1 ? ' <span class="tl">跳</span>' : ''}${bi.parts && bi.parts[b.boat] ? ' <span class="tl">交</span>' : ''}</td><td>${b.cls}</td><td>${b.age || ''}</td><td>${b.gWin.toFixed(2)}</td>
      <td class="${b.form ? (b.form.delta >= 1 ? 'up' : b.form.delta <= -1 ? 'dn' : '') : ''}">${b.form ? b.form.avg.toFixed(1) : '-'}</td><td>${b.m2 ? b.m2.toFixed(0) : '-'}</td><td>${bi.ex && bi.ex[b.boat] ? bi.ex[b.boat].toFixed(2) : '-'}</td><td class="${/^F/.test((bi.stt || {})[b.boat] || '') ? 'dn' : ''}">${esc((bi.stt || {})[b.boat] || '-')}</td></tr>`).join('')}</table>
      ${x.list.boats.some((b) => courseOf(b.toban)) ? `<div class="sm dim">自分の枠のコース1着率：${x.list.boats.map((b) => { const c = courseOf(b.toban); return c ? `${b.boat}号艇 ${Math.round(c.win[b.boat])}%` : '' }).filter(Boolean).join('　')}</div>` : ''}
      ${bi.course && bi.course.length >= 5 ? `<div class="sm">スタート展示の進入 ${bi.course.map(bn).join('')}${bi.labels ? `　<span class="dim">${esc(bi.labels)}</span>` : ''}</div>` : ''}`
  }
  function ticketText(x, t, mode) {
    return `【SLIT】${x.venue}${x.rno}R（締切${x.deadline}）${mode === 'are' ? '荒れ予想' : '堅い予想'} 3連単${t.list.length}点\n${t.list.map((l) => l.k).join(' / ')}`
  }
  function ticketBox(x, s, mode) {
    const t = s.tk && (mode === 'are' ? s.tk.are : s.tk.kata)
    if (!t || !t.list.length) return ''
    const pct = Math.round(t.hit * 100)
    return `<div class="tkb ${mode}">
      <div class="tkh"><b>予想買い目 3連単${t.list.length}点</b><span>当たる見込み 約${pct}%${t.syn ? `・合成オッズ ${f1(t.syn)}倍` : ''}</span></div>
      ${mode === 'are' && t.list.some((l) => l.o) ? `<div class="sm">最高 <b class="plus">${f1(Math.max(...t.list.map((l) => l.o || 0)))}倍</b>　当たれば最低 ${yen0(Math.min(...t.list.filter((l) => l.o).map((l) => l.o)) * 100)}</div>` : ''}
      <div class="tkg">${t.list.map((l) => `<span class="tkc ${l.ana ? 'ana' : ''} ${mode === 'kata' && l.o && l.o < t.list.length ? 'tg8' : ''}">${l.k}${l.o ? `<b>${f1(l.o)}</b>` : ''}</span>`).join('')}</div>
      ${mode === 'kata' && t.list.some((l) => l.o && l.o < t.list.length) ? `<div class="sm dim">グレーの目は${t.list.length}倍未満（当たっても${t.list.length}点ぶんの元が取れない）</div>` : ''}
      ${mode === 'are' ? `<div class="sm dim">${s.hasOdds ? `${ARE_ODDS}倍以上の目（＝荒れの目）だけから選んでいます。上限はありません。オレンジ枠＝穴の枠（${ANA_ODDS}倍以上で、オッズより来そうな大穴）。` : `オッズ前のため、確率から見て${ARE_ODDS}倍以上になりそうな目から選んでいます。`}</div>` : ''}
      <button class="btn ghost" data-act="copy-tk" data-r="${keyOf(x)}" data-m="${mode}">買い目を送る・コピー</button>
      <div class="sm dim">データから計算した予想です。結果を保証するものではありません。</div>
    </div>`
  }
  function areRow(x, i, mode) {
    const s = x.sc, k = keyOf(x)
    const score = mode === 'are' ? s.are : s.kata
    const why = (mode === 'are' ? s.whyAre : s.whyKata).filter((w) => !w.startsWith('【コンボ】')).slice(0, 3)
    const bi = x.before || {}
    const wx = bi.wind != null ? `風${bi.wind}m${windKind(bi.windDir) === 'head' ? '向' : windKind(bi.windDir) === 'tail' ? '追' : ''}・波${bi.wave ?? '-'}cm` : ''
    const soon = (x.dl - Date.now() <= 15 * 60e3 ? '<span class="tg sn">まもなく</span>' : '') + (s.exReady ? '<span class="tg ex">展示済</span>' : '') + (s.sand && s.sand.length ? '<span class="tg sb">展示控えめ有</span>' : '')
    const tag = (mode === 'are' ? `<span class="tg ${s.type === '紐荒れ' ? 'hm' : 'hd'}">${s.type}</span>` : `<span class="tg kt">堅い</span>${s.twoType === '2着キープ型' ? `<span class="tg ok">2コース2着キープ</span>` : ''}`) + soon
    const sub = mode === 'are'
      ? (s.focus.length ? `<div class="fc">注目 ${s.focus.slice(0, 3).map(bn).join('')}${s.type === '紐荒れ' ? '<span class="dim">　1着は1号艇、2・3着に</span>' : (s.kado && s.kado.type === 'bad' ? '<span class="dim">　4カドが止められた展開で上位に</span>' : '<span class="dim">　1着候補</span>')}</div>` : '')
        + (s.aim && s.aim.length ? `<div class="fc">狙い目 ${s.aim.map((l) => `<span class="ln am">${l.k}<b>${f1(l.o)}</b></span>`).join('')}</div>` : '')
      : `<div class="fc">本線 ${s.line.map((l) => `<span class="ln">${l.k}${l.o ? `<b>${f1(l.o)}</b>` : ''}</span>`).join('')}</div>`
    return `
    <details class="ar ${mode}" data-k="ar|${k}">
      <summary>
        <div class="rk">${i + 1}</div>
        <div class="mid">
          <div class="t1"><span class="venue">${esc(x.venue)}</span> <span class="rno">${x.rno}R</span> ${tag}</div>
          <div class="t2">締切 ${x.deadline} ・ <span class="cd" data-dl="${x.dl}">--:--</span>${wx ? ' ・ ' + wx : ''}</div>
          ${sub}
          ${mode === 'are' && s.pAre != null ? `<div class="pa">${ARE_ODDS}倍以上の見込み <b>${Math.round(s.pAre * 100)}%</b><span>${BIG_ODDS}倍以上 ${Math.round(s.pMan * 100)}%</span><span class="dim">（平均は20%・8.5%）</span></div>` : ''}
          ${s.tk ? `<div class="tkl">買い目 ${mode === 'are' ? s.tk.are.list.length : s.tk.kata.list.length}点・見込み約${Math.round((mode === 'are' ? s.tk.are.hit : s.tk.kata.hit) * 100)}%<span class="dim">（開くと表示）</span></div>` : ''}
          ${mode === 'are' && s.combos && s.combos.length ? `<div class="cbs">${s.combos.map((c) => `<div class="cb"><span class="cbt">コンボ</span>${esc(c)}</div>`).join('')}</div>` : ''}
          <div class="ws">${why.filter((w) => !w.startsWith('【コンボ】')).map((w) => `<span class="w">${esc(w)}</span>`).join('')}</div>
        </div>
        <div class="sc ${mode}">${score}<small>点</small><div class="stars">${stars(score)}</div>${x.preEx ? (() => { const d = score - (mode === 'are' ? x.preEx.are : x.preEx.kata); return `<div class="dx ${d > 0 ? 'up' : d < 0 ? 'dn' : ''}">展示後 ${d > 0 ? '▲' + d : d < 0 ? '▼' + -d : '±0'}</div>` })() : ''}</div>
      </summary>
      <div class="more-in">
        ${x.list.title ? `<div class="dim sm">${esc(x.list.title)}</div>` : ''}
        ${boatTable(x)}
        ${s.sand && s.sand.length ? `<div class="sandn"><b>展示で見せない選手</b>${s.sand.map((q) => `<div>${bn(q.boat)} ${esc(q.name)}：本番のSTはスタート展示より平均${q.avg.toFixed(2)}速い（今節${q.n}走）→ この選手の展示は割り引いて見ています</div>`).join('')}</div>` : ''}
        <div class="sm dim">近況＝今節と過去3節の着順を勝率と同じ点数（1着10点〜6着1点）にした平均。緑＝勝率より1点以上上、赤＝1点以上下。跳＝チルトを跳ねている、交＝部品交換あり、控＝展示で見せない選手。</div>
        ${ticketBox(x, s, mode)}
        <div class="why"><b>${mode === 'are' ? '荒れる理由' : '堅い理由'}</b>${(mode === 'are' ? s.whyAre : s.whyKata).map((w) => `<div>・${esc(w)}</div>`).join('') || '<div class="dim">特になし</div>'}</div>
        ${s.mkr.length ? `<div class="sm dim">${s.mkr.map(esc).join('　')}</div>` : '<div class="sm dim">オッズはまだ出ていません</div>'}
        <div class="sm dim">判定：<b>${s.are > s.kata ? '荒れる' : '堅い'}</b>（荒れ度 ${s.are}・堅さ ${s.kata} の大きい方）　点数の内訳：頭荒れ ${s.head}・紐荒れ ${s.himo}・堅さ ${s.kata}${s.hasBefore ? '' : '（直前情報はまだ）'}</div>
        <a class="btn ghost" href="${BASE}/racelist?rno=${x.rno}&amp;jcd=${x.jcd}&amp;hd=${hd}" data-act="none">公式の出走表を開く</a>
      </div>
    </details>`
  }
  // ---------- コース巧者の画面 ----------
  function aceHTML(rows) {
    if (!rows.length) return `<section class="card"><div class="muted">${ar.busy ? '<span class="spin"></span>確認中…' : 'このあとのレースで、2〜6コースの1着率が18%以上の選手はまだ見つかっていません（選手のコース別成績の読み込み中かもしれません）。'}</div></section>`
    const items = []
    for (const x of rows) for (const a of x.sc.ace) items.push({ x, a })
    const val = (it) => it.a.w / it.a.avg + (it.a.cheap ? 2 : 0)
    items.sort((p, q) => (S.sort === 'time' ? p.x.dl - q.x.dl : val(q) - val(p)))
    const lines = (arr) => arr.map((l) => `<span class="ln am">${l.k}<b>${f1(l.o)}</b></span>`).join('')
    return `<div class="bar"><div class="row"><span class="lbl">並び</span>${chip('sort', 'score', '注目度順', S.sort !== 'time')}${chip('sort', 'time', '締切順', S.sort === 'time')}</div></div>` + items.map(({ x, a }) => `
      <div class="tc">
        <div class="tch">
          <div><div class="t1"><span class="venue">${esc(x.venue)}</span> <span class="rno">${x.rno}R</span>${a.cheap ? '<span class="tg ok">人気薄＝狙い目</span>' : ''}</div>
          <div class="t2">締切 ${x.deadline} ・ <span class="cd" data-dl="${x.dl}">--:--</span> ・ 荒れ度 ${x.sc.are}</div></div>
          <div class="tdeg">${Math.round(a.w)}<small>%</small></div>
        </div>
        <div class="tcb">${bn(a.boat)} <b>${esc(a.name)}</b> <span class="dim">${a.cls}・${a.c}コースに入る</span> <span class="tg hd">${a.type}</span></div>
        <div class="tst"><span>${a.c}コース1着率 <b>${Math.round(a.w)}%</b></span><span class="dim">全国の目安 ${a.avg}%（${(a.w / a.avg).toFixed(1)}倍）</span>${a.share != null ? `<span>売れ方 <b>${Math.round(a.share * 100)}%</b></span>` : ''}</div>
        ${a.from.length ? `<div class="fc">この選手から ${lines(a.from)}</div>` : ''}
        ${a.right.length && a.c !== 2 && a.c !== 5 ? `<div class="fc">右隣（${a.nb}号艇）から ${lines(a.right)}</div>` : ''}
        ${!a.from.length && !a.right.length ? '<div class="sm dim">オッズが出ると買い目が表示されます</div>' : ''}
      </div>`).join('') + `<div class="note"><b>コース巧者</b>：その選手が今日入るコース（スタート展示の進入で判断）での1着率が18%以上の選手です。2コース＝差し、3コース＝まくり・まくり差し、4コース＝カド、5コース＝まくり差し、6コース＝大外が得意。売れ方が15%以下なら「人気薄＝狙い目」。買い目は「この選手から」と、この選手が攻めた時に展開を突きやすい「右隣（1つ外のコース）から」を、3連単の人気順に3点ずつ出しています。2コース（差し）・5コース（まくり差し）は内へ入るので右隣にスペースが出来ず、「右隣から」は出しません。</div>`
  }

  // ---------- 人気のズレの画面 ----------
  function popHTML(rows) {
    if (!rows.length) return `<section class="card"><div class="muted">${ar.busy ? '<span class="spin"></span>確認中…' : '今のところ、売れ方と実力が大きくズレている選手はいません。オッズが動くと変わるので、締切が近づいたらもう一度見てください。'}</div></section>`
    const mag = (x) => Math.max(...x.sc.pop.filter((q) => q.type).map((q) => (q.r >= 1 ? q.r : 1 / q.r)))
    const sorted = [...rows].sort((a, b) => (S.sort === 'time' ? a.dl - b.dl : mag(b) - mag(a)))
    return `<div class="bar"><div class="row"><span class="lbl">並び</span>${chip('sort', 'score', 'ズレが大きい順', S.sort !== 'time')}${chip('sort', 'time', '締切順', S.sort === 'time')}</div></div>` + sorted.map((x) => {
      const ps = [...x.sc.pop].sort((a, b) => a.boat - b.boat)
      const mx = Math.max(...ps.map((q) => Math.max(q.mkt, q.mdl)), 0.01)
      return `<div class="pc">
        <div class="tch"><div><div class="t1"><span class="venue">${esc(x.venue)}</span> <span class="rno">${x.rno}R</span></div>
        <div class="t2">締切 ${x.deadline} ・ <span class="cd" data-dl="${x.dl}">--:--</span> ・ 荒れ度 ${x.sc.are}</div></div></div>
        ${ps.map((q) => `<div class="pr ${q.type === '人気先行' ? 'over' : q.type ? 'under' : ''}">
          <div class="pn">${bn(q.boat)} <span class="nm2">${esc(q.name)}</span> <span class="dim">${q.cls}・${q.course}コース</span>${q.type ? ` <span class="tg ${q.type === '人気先行' ? 'hd' : 'ok'}">${q.type}</span>` : ''}</div>
          <div class="pbar"><i class="m" style="width:${Math.round((q.mkt / mx) * 100)}%"></i><i class="r" style="width:${Math.round((q.mdl / mx) * 100)}%"></i></div>
          <div class="pv"><span>売れ方 <b>${Math.round(q.mkt * 100)}%</b></span><span>実力 <b>${Math.round(q.mdl * 100)}%</b></span>${q.hasC ? `<span class="dim">${q.course}コース1着率 ${Math.round(q.cw)}%</span>` : '<span class="dim">コース成績なし（級で推定）</span>'}</div>
        </div>`).join('')}
      </div>`
    }).join('') + `<div class="note"><b>人気のズレ</b>：売れ方＝3連単オッズから計算した「1着になると見られている割合」。実力＝その選手の<b>そのコースでの</b>1着率に、近況・モーター・展示タイムを加えて計算した1着の見込み。売れ方が実力の1.5倍以上＝<span style="color:#ff8a8a">人気先行</span>、実力の6割以下＝<span style="color:#3ddc97">人気薄の実力者</span>。オッズは締切まで動きます。</div>`
  }

  // ---------- チルト注意報の画面 ----------
  function tiltList() {
    const now = Date.now(), out = []
    for (const x of Object.values(ar.races)) {
      if (!x.list || x.cancel || x.dl <= now) continue
      const bi = x.before || {}
      for (const b of x.list.boats) {
        const t = (bi.tilt || {})[b.boat]
        const td = todayTilt[b.toban]
        if (t != null && t >= TILT_HI) out.push({ x, b, t, now: true })
        else if (t == null && td && td.t >= TILT_HI) out.push({ x, b, t: td.t, now: false, from: td.race })
      }
    }
    for (const o of out) o.ts = tiltStat(o.b.toban, linksOf(o.b))
    const rank = (o) => (o.now ? 0 : 1)
    return out.sort((a, b) => rank(a) - rank(b) || a.x.dl - b.x.dl)
  }
  function tiltHTML(rows) {
    if (!rows.length) return `<section class="card"><div class="muted">${ar.busy ? '<span class="spin"></span>確認中…' : 'このあと走るレースで、チルトを0.5度以上に跳ねている選手はまだいません。展示が終わると分かります（直前情報は締切90分前から10分ごとに更新）。'}</div></section>`
    const vcls = { '跳ね巧者': 'hd', '跳ねて苦戦': 'kt', '跳ねて並': 'hm', '実績少': 'gy' }
    return rows.map(({ x, b, t, now, from, ts }) => {
      const v = ts ? ts.verdict : '実績少'
      const H = ts && ts.H, O = ts && ts.O
      const pct = (a, n) => (n ? Math.round((a / n) * 100) + '%' : '-')
      return `<div class="tc">
        <div class="tch">
          <div><div class="t1"><span class="venue">${esc(x.venue)}</span> <span class="rno">${x.rno}R</span></div>
          <div class="t2">締切 ${x.deadline} ・ <span class="cd" data-dl="${x.dl}">--:--</span>${x.sc ? ` ・ 荒れ度 ${x.sc.are}` : ''}</div></div>
          <div class="tdeg ${t >= 1 ? 'big' : ''}">${t > 0 ? '+' : ''}${t.toFixed(1)}<small>度</small></div>
        </div>
        <div class="tcb">${bn(b.boat)} <b>${esc(b.name)}</b> <span class="dim">${b.cls}・${b.age}歳・勝率${b.gWin.toFixed(2)}</span> <span class="tg ${vcls[v]}">${v}</span></div>
        ${now ? '' : `<div class="sm dim">このレースの展示はまだ。今日 ${esc(from)} でチルト${t.toFixed(1)}度にしていました</div>`}
        ${H && H.n ? `<div class="tst"><span>跳ねた時 <b>${H.n}走</b></span><span>1着 <b>${H.w}</b></span><span>3着内 <b>${pct(H.t3, H.n)}</b></span><span class="dim">ふだん 3着内 ${pct(O.t3, O.n)}（${O.n}走）</span></div>` : `<div class="sm dim">最近のレースでチルトを跳ねた記録はありません</div>`}
      </div>`
    }).join('') + `<div class="note"><b>チルト注意報</b>：チルトを0.5度以上にしている選手（伸び型の調整）を出しています。「跳ね巧者」＝最近のレースで跳ねた時に3着内が半分以上、またはふだんより成績が良い選手。今節と過去3節（最大18走）の直前情報からチルト角度を調べています。</div>`
  }

  const stars = (v) => { const n = v >= 70 ? 5 : v >= 55 ? 4 : v >= 40 ? 3 : v >= 25 ? 2 : 1; return '★'.repeat(n) + '<i>' + '★'.repeat(5 - n) + '</i>' }
  function venueBar() {
    const now = Date.now(), byV = {}
    for (const x of Object.values(ar.races)) {
      if (!x.before || x.before.wind == null || x.dl < now - 60 * 60e3) continue
      const v = byV[x.jcd]; if (!v || x.dl > v.dl) byV[x.jcd] = { dl: x.dl, venue: x.venue, b: x.before }
    }
    const vs = Object.values(byV).sort((a, b) => (b.b.wind + b.b.wave / 3) - (a.b.wind + a.b.wave / 3))
    if (!vs.length) return ''
    return `<div class="vb">${vs.map((v) => { const rough = v.b.wind >= 5 || v.b.wave >= 10; return `<span class="vc ${rough ? 'rough' : ''}"><b>${esc(v.venue)}</b> 風${v.b.wind}m${windKind(v.b.windDir) === 'head' ? '向' : windKind(v.b.windDir) === 'tail' ? '追' : ''} 波${v.b.wave ?? '-'}${/安定板/.test(v.b.labels || '') ? ' 安定板' : ''}</span>` }).join('')}</div>`
  }
  const yen0 = (n) => '¥' + Math.round(n).toLocaleString('ja-JP')
  const comboBn = (k) => k.split('-').map((n) => bn(+n)).join('<span class="dash">-</span>')
  function periodHTML() {
    const today = aggDay(dayRecords())
    const days = (summary && summary.days) || {}
    const per = S.per || 'm1'
    const nDays = { d: 0, m1: 30, m6: 182, y1: 365 }[per]
    let list = [], used = 0
    if (per === 'd') { list = [today]; used = 1 }
    else {
      const from = new Date(Date.now() + 9 * 3600e3 - nDays * 86400e3).toISOString().slice(0, 10).replace(/-/g, '')
      for (const [d, g] of Object.entries(days)) if (d >= from && d !== hd) { list.push(g); used++ }
      if (today.TA.n || today.TK.n) { list.push(today); used++ }
    }
    const t = sumAgg(list)
    const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0)
    const roiC = (o) => (o.cost ? (pct(o.back, o.cost) >= 100 ? 'plus' : 'minus') : '')
    const row = (label, o) => `<div class="pr2"><span class="pl">${label}</span><span>的中率 <b>${pct(o.hit, o.n)}%</b><i>${o.hit}/${o.n}</i></span><span>回収率 <b class="${roiC(o)}">${pct(o.back, o.cost)}%</b></span></div>`
    const bands = (B, src) => B.map(([, lab]) => { const o = src[lab]; return o && o.n ? `<div class="bd2"><span>${lab}</span><span>${o.n}R</span><span>的中 ${pct(o.hit, o.n)}%</span><b class="${roiC(o)}">${pct(o.back, o.cost)}%</b></div>` : '' }).join('')
    const best = (() => {
      const c = []
      for (const [, lab] of BANDS_A) { const o = t.BA[lab]; if (o && o.n >= 20 && o.back > o.cost) c.push(`荒れ${lab}のレースの荒れ買い目（回収率${pct(o.back, o.cost)}%）`) }
      for (const [, lab] of BANDS_K) { const o = t.BK[lab]; if (o && o.n >= 20 && o.back > o.cost) c.push(`堅さ${lab}のレースの堅い買い目（回収率${pct(o.back, o.cost)}%）`) }
      return c
    })()
    return `<div class="sum per">
      <div class="st">的中率・回収率（100円ずつ買った場合）</div>
      <div class="row pchips">${chip('per', 'd', '今日', per === 'd')}${chip('per', 'm1', '1ヶ月', per === 'm1')}${chip('per', 'm6', '半年', per === 'm6')}${chip('per', 'y1', '1年', per === 'y1')}</div>
      ${t.TA.n || t.TK.n ? `
      <div class="sm dim">${per === 'd' ? '今日' : `${used}日分`}・荒れ買い目 ${t.TA.n}レース／堅い買い目 ${t.TK.n}レース</div>
      ${row('荒れ 20点', t.TA)}
      ${row('堅い 8点', t.TK)}
      <div class="sm dim">投資 ${yen0(t.TA.cost + t.TK.cost)} → 払戻 ${yen0(t.TA.back + t.TK.back)}（合計回収率 <b class="${t.TA.back + t.TK.back >= t.TA.cost + t.TK.cost ? 'plus' : 'minus'}">${pct(t.TA.back + t.TK.back, t.TA.cost + t.TK.cost)}%</b>）</div>
      ${best.length ? `<div class="best"><b>100%超えのライン</b>${best.map((b) => `<div>・${esc(b)}</div>`).join('')}</div>` : ''}
      <details class="bands"><summary>点数ごとの回収率を見る</summary>
        <div class="st2">荒れ買い目（荒れ度別・全レース）</div>${bands(BANDS_A, t.BA) || '<div class="sm dim">データなし</div>'}
        <div class="st2">堅い買い目（堅さ別・全レース）</div>${bands(BANDS_K, t.BK) || '<div class="sm dim">データなし</div>'}
      </details>` : `<div class="sm dim">${per === 'd' ? '今日の結果はまだありません。' : 'この期間の記録はまだありません。毎晩自動で記録されていきます。'}</div>`}
      <div class="sm dim">赤＝100%未満、緑＝100%超え（プラス）。毎晩23:45に全レースの予想と結果を自動で記録しています。</div>
    </div>`
  }
  // 12/16夜（タクゾーさん「硬いも荒れるも来るかもしれない、なんて予想があるか」）：1レースにつき「荒れ」か「堅い」のどちらか1つに決める。荒れ度と堅さの大きい方
  function sideAre(x) { return x.sc.are > x.sc.kata }
  function resultHTML() {
    const all = Object.values(ar.races).filter((x) => x.sc && !x.cancel)
    const areTop = new Set([...all].filter(sideAre).sort((a, b) => b.sc.are - a.sc.are).slice(0, ARE_TOP).map(keyOf))
    const kataTop = new Set([...all].filter((x) => !sideAre(x)).sort((a, b) => b.sc.kata - a.sc.kata).slice(0, KATA_TOP).map(keyOf))
    const done = all.filter((x) => x.res)
    const st_ = (arr) => {
      const n = arr.length
      if (!n) return null
      const man = arr.filter((x) => x.res.pay >= MAN_ODDS * 100).length
      const a50 = arr.filter((x) => x.res.pay >= ARE_ODDS * 100).length
      return { n, man, a50, manP: Math.round((man / n) * 100), a50P: Math.round((a50 / n) * 100), avg: arr.reduce((s, x) => s + x.res.pay, 0) / n }
    }
    const A = st_(done.filter((x) => areTop.has(keyOf(x)))), O = st_(done.filter((x) => !areTop.has(keyOf(x))))
    const K = done.filter((x) => kataTop.has(keyOf(x)))
    const kHit = K.filter((x) => (x.sc.line || []).some((l) => l.k === x.res.k)).length
    const kWin = K.filter((x) => x.res.k[0] === '1').length
    // 予想買い目の成績（100円ずつ買ったとして）
    const tkStat = (arr, m) => {
      const xs = arr.filter((x) => x.sc.tk && x.sc.tk[m] && x.sc.tk[m].list.length)
      if (!xs.length) return null
      let cost = 0, back = 0, hit = 0
      for (const x of xs) { const L_ = x.sc.tk[m].list; cost += L_.length * 100; if (L_.some((l) => l.k === x.res.k)) { hit++; back += x.res.pay } }
      return { n: xs.length, hit, cost, back, roi: Math.round((back / cost) * 100) }
    }
    const TA = tkStat(done.filter((x) => areTop.has(keyOf(x))), 'are'), TK = tkStat(K, 'kata')
    const rows = done.filter((x) => areTop.has(keyOf(x)) || kataTop.has(keyOf(x))).sort((a, b) => b.dl - a.dl)
    const card = (title, body) => `<div class="sum"><div class="st">${title}</div>${body}</div>`
    const cmp = (lab, a, o, unit) => `<div class="cm"><span>${lab}</span><b>${a}${unit}</b><span class="dim">ほか ${o}${unit}</span></div>`
    return `
${periodHTML()}
${done.length ? `<div class="sums">
${card(`荒れそう TOP${ARE_TOP}（結果 ${A ? A.n : 0}レース）`, A && O ? cmp(`荒れた（${ARE_ODDS}倍以上）`, A.a50P, O.a50P, '%') + cmp('万舟（100倍以上）', A.manP, O.manP, '%') + cmp('平均配当', yen0(A.avg), yen0(O.avg), '') : '<div class="dim sm">まだ結果がありません</div>')}
${TA || TK ? card('予想買い目の成績（100円ずつ買った場合）', `${TA ? `<div class="cm"><span>荒れ買い目（約20点）</span><b>${TA.roi}%</b><span class="dim">的中 ${TA.hit}/${TA.n}</span></div><div class="sm dim">投資 ${yen0(TA.cost)} → 払戻 ${yen0(TA.back)}</div>` : ''}${TK ? `<div class="cm"><span>堅い買い目（8点）</span><b>${TK.roi}%</b><span class="dim">的中 ${TK.hit}/${TK.n}</span></div><div class="sm dim">投資 ${yen0(TK.cost)} → 払戻 ${yen0(TK.back)}</div>` : ''}<div class="sm dim">％は回収率（100%を超えるとプラス）</div>`) : ''}
${card(`堅そう TOP${KATA_TOP}（結果 ${K.length}レース）`, K.length ? `<div class="cm"><span>1号艇の1着</span><b>${Math.round((kWin / K.length) * 100)}%</b><span class="dim">${kWin}/${K.length}</span></div><div class="cm"><span>本線3点で的中</span><b>${Math.round((kHit / K.length) * 100)}%</b><span class="dim">${kHit}/${K.length}</span></div>` : '<div class="dim sm">まだ結果がありません</div>')}
</div>` : ''}
${rows.length ? rows.map((x) => {
      const inA = areTop.has(keyOf(x)), inK = kataTop.has(keyOf(x))
      const hit = inK && (x.sc.line || []).some((l) => l.k === x.res.k)
      const aimHit = (x.sc.aim || []).some((l) => l.k === x.res.k)
      const tkA = inA && x.sc.tk && x.sc.tk.are.list.some((l) => l.k === x.res.k)
      const tkK = inK && x.sc.tk && x.sc.tk.kata.list.some((l) => l.k === x.res.k)
      return `<div class="rr">
        <div><div class="t1"><span class="venue">${esc(x.venue)}</span> <span class="rno">${x.rno}R</span>${inA ? `<span class="tg ${x.sc.type === '紐荒れ' ? 'hm' : 'hd'}">${x.sc.type} ${x.sc.are}</span>` : ''}${inK ? `<span class="tg kt">堅い ${x.sc.kata}</span>` : ''}</div>
        <div class="fc">${comboBn(x.res.k)} <span class="pay ${x.res.pay >= ARE_ODDS * 100 ? 'man' : ''}">${yen0(x.res.pay)}</span>${x.res.pop ? `<span class="dim">${x.res.pop}番人気</span>` : ''}</div></div>
        <div class="bd">${x.res.pay >= MAN_ODDS * 100 ? '<span class="tg hd">万舟</span>' : x.res.pay >= ARE_ODDS * 100 ? `<span class="tg hm">荒れ（${ARE_ODDS}倍以上）</span>` : ''}${hit ? '<span class="tg kt">本線的中</span>' : ''}${aimHit ? '<span class="tg hm">狙い目的中</span>' : ''}${tkA ? '<span class="tg hd">荒れ買い目的中</span>' : ''}${tkK ? '<span class="tg kt">堅い買い目的中</span>' : ''}</div>
      </div>` }).join('') : `<section class="card"><div class="muted">${ar.busy ? '<span class="spin"></span>結果を確認しています' : 'TOPに入ったレースの結果が出ると、ここで答え合わせができます。'}</div></section>`}
<div class="note">今日、このアプリが「荒れそう」「堅そう」と出したレースが実際どうだったかを表示します。「ほか」はTOPに入らなかったレースの数字です。「荒れた」は3連単の払戻が80倍以上、「万舟」は100倍以上のことです（1号艇が負けても低い配当なら荒れとは数えません）。荒れそうTOPの数字が「ほか」より高ければ、予想が当たっていることになります。</div>`
  }
  function buyHTML(rows) {
    if (!rows.length) return `<section class="card"><div class="muted">${ar.busy ? '<span class="spin"></span>オッズを読み込んでいます' : '2連単のオッズが出ているレースがまだありません。'}</div></section>`
    const bt = (k) => k.split(/[-=]/).map((n) => bn(n)).join(k.includes("=") ? "＝" : "")
    const ready = rows.filter((x) => x.buy.ready), wait = rows.filter((x) => !x.buy.ready)
    const buys = ready.filter((x) => x.buy.score >= 70 && x.buy.list.length), skips = ready.filter((x) => !(x.buy.score >= 70 && x.buy.list.length))
    const card = (x, i) => {
      const b = x.buy
      return `<section class="card buy on">
        <div class="byh"><div><div class="t1"><span class="dim">${i + 1}.</span> <span class="venue">${esc(x.venue)}</span> <span class="rno">${x.rno}R</span> <span class="tg kt">買う</span>${x.sc ? `<span class="tg ${x.sc.are > x.sc.kata ? 'hd' : 'kt'}">${x.sc.are > x.sc.kata ? '荒れる' : '堅い'}</span>` : ''}<span class="dim">　${b.list.length}点・${b.total}円</span></div>
          <div class="t2">締切 ${x.deadline} ・ <span class="cd" data-dl="${x.dl}">--:--</span></div></div>
          <div class="bys on">${b.score}<small>点</small></div></div>
        <div class="byl">${b.list.map((t) => `<div class="byt"><span class="dim">${t.tier ? t.tier + ' ' : t.fill ? '埋め ' : t.type !== '3連単' ? 'ズレ ' : ''}${t.type}</span> <b class="bk">${bt(t.k)}</b> <span class="dim">${f1(t.o)}倍</span> <b>${t.stake}円</b></div>`).join('')}<div class="sm">合計 <b>${b.total}円</b></div></div>
      </section>`
    }
    const line = (x, txt) => `<div class="byw"><span class="venue">${esc(x.venue)}</span> <span class="rno">${x.rno}R</span> <span class="dim">締切 ${x.deadline}</span><span class="dim r">${txt}</span></div>`
    return `<div class="sm" style="margin:0 2px 8px">締切15分前になったレースだけ判定します。<b>「買う」に出た目を、書いてある金額で買うだけ</b>です</div>`
      + (buys.length ? buys.slice(0, 30).map(card).join('') : `<section class="card"><div class="muted">今、買うレースはありません（締切15分以内のレースで、ズレ+50%以上の目がない）</div></section>`)
      + (skips.length ? `<section class="card"><div class="st">見送り（ズレが足りない）</div>${skips.map((x) => line(x, `${x.buy.score}点`)).join('')}</section>` : '')
      + (wait.length ? `<section class="card"><div class="st">判定待ち（締切15分前から判定）</div>${wait.slice(0, 20).map((x) => line(x, 'まだ')).join('')}</section>` : '')
      + `<div class="note">点数＝オッズのズレの大きさ。ズレ+50%で70点、+100%で80点、+200%で100点。70点以上で「買う」。締切が近づくとオッズが動くので、締切直前にもう一度見てください。</div>`
  }
  function areHTML() {
    const now = Date.now()
    const mode = S.view
    const list = Object.values(ar.races).filter((x) => x.sc && !x.cancel && x.dl > now && x.list)
    for (const x of list) x.buy = buyOf(x)
    // 締切15分前より前は売れ方が少なくズレが大きく出すぎるので判定しない（「判定待ち」で締切順に下へ）
    const NEAR = 15 * 60e3
    for (const x of list) if (x.buy) x.buy.ready = x.dl - now <= NEAR
    const buyRows = list.filter((x) => x.buy).sort((a, b) => (b.buy.ready - a.buy.ready) || (a.buy.ready ? (b.buy.score - a.buy.score || b.buy.gap - a.buy.gap || b.buy.total - a.buy.total) : a.dl - b.dl))
    const nBuy = buyRows.filter((x) => x.buy.ready && x.buy.score >= 70).length
    let sorted = mode === 'are' ? [...list].filter(sideAre).sort((a, b) => b.sc.are - a.sc.are).slice(0, ARE_TOP) : [...list].filter((x) => !sideAre(x)).sort((a, b) => b.sc.kata - a.sc.kata).slice(0, KATA_TOP)
    if (mode === 'are' && S.combo) sorted = [...list].filter((x) => x.sc.combos && x.sc.combos.length).sort((a, b) => b.sc.are - a.sc.are).slice(0, ARE_TOP)
    if (S.sort === 'time') sorted = sorted.sort((a, b) => a.dl - b.dl)
    const prog = ar.busy && ar.total ? `<div class="pg"><i style="width:${Math.round((ar.done / ar.total) * 100)}%"></i></div>` : ''
    const nRes = Object.values(ar.races).filter((x) => x.res).length
    const tiltRows = tiltList()
    const nTilt = tiltRows.length
    const popRows = list.filter((x) => x.sc.pop && x.sc.pop.some((q) => q.type))
    const nPop = popRows.length
    const aceRows = list.filter((x) => x.sc.ace && x.sc.ace.length)
    const nAce = aceRows.length
    return `
<div class="bar">
  <div class="row">${chip('are-view', 'buy', `オススメ 30${nBuy ? `（買い${nBuy}）` : ''}`, mode === 'buy')}${chip('are-view', 'are', `荒れ ${ARE_TOP}`, mode === 'are')}${chip('are-view', 'kata', `堅い ${KATA_TOP}`, mode === 'kata')}${chip('are-view', 'ace', `コース巧者${nAce ? ' ' + nAce : ''}`, mode === 'ace')}${chip('are-view', 'pop', `人気のズレ${nPop ? ' ' + nPop : ''}`, mode === 'pop')}${chip('are-view', 'tilt', `チルト${nTilt ? ' ' + nTilt : ''}`, mode === 'tilt')}${chip('are-view', 'res', `結果${nRes ? ' ' + nRes : ''}`, mode === 'res')}</div>
  ${mode === 'are' || mode === 'kata' || mode === 'buy' ? `<div class="row"><span class="lbl">並び</span>${chip('sort', 'score', '点数順', S.sort !== 'time')}${chip('sort', 'time', '締切順', S.sort === 'time')}${mode === 'are' ? chip('combo', S.combo ? '0' : '1', 'コンボありだけ', !!S.combo) : ''}</div>` : ''}
</div>
<div class="stat"><span>${esc(ar.status || '')}</span><span>${mode !== 'res' && list.length ? `残り ${list.length}レース` : ''}</span></div>${prog}
${mode === 'are' || mode === 'kata' ? venueBar() : ''}
${mode === 'buy' ? buyHTML(S.sort === 'time' ? [...buyRows].sort((a, b) => a.dl - b.dl) : buyRows) : mode === 'ace' ? aceHTML(aceRows) : mode === 'pop' ? popHTML(popRows) : mode === 'tilt' ? tiltHTML(tiltRows) : mode === 'res' ? resultHTML() : sorted.length ? sorted.map((x, i) => areRow(x, i, mode)).join('') : `<section class="card"><div class="muted">${ar.busy ? '<span class="spin"></span>今日のレースを読み込んでいます。読み込んだレースから順にここに並びます' : 'まだデータがありません。右上の「更新」を押してください。'}</div></section>`}
${mode !== 'are' && mode !== 'kata' ? '' : `<div class="note">${mode === 'are'
      ? '荒れ＝3連単の払戻が80倍以上、大荒れ＝200倍以上。荒れ度は「80倍以上で決まる見込み」を中心に計算しています。頭荒れ＝1号艇以外の1着で荒れそう。紐荒れ＝1号艇1着でも2・3着で80倍以上になりそう（イン逃げ万舟の候補）。狙い目＝注目艇を使った80倍以上の3連単を人気順に4点。'
      : '堅い＝100点満点。3連単の1番人気が5〜10倍で、1号艇が強い条件がそろうと100点近くになります（15倍で約80点、20倍で約65点の目安）。オッズが出る前は最高85点。本線は3連単の人気上位（オッズ前は勝率順）。2コースの選手が「2着キープ型」（2コースで1着より2着が多い）の時は、本線を1-2コースの組み合わせに絞ります。'}
コンボ＝「1号艇F持ち×4号艇スタート巧者」など、2つの条件が重なった荒れパターン（9種類。4カドのまくり屋は調子で展開を2通りに分けます）。点数は出走表・直前情報（風・波・展示・スタート展示・チルト・部品交換・安定板）・選手のコース別成績・3連単オッズ・過去3節の成績から計算した目安です。直前情報とオッズは締切90分前から10分ごと、締切25分前からは2分半ごとに更新し（展示が出ると点数を出し直して「展示後▲▼」を表示）、TOP10のレースは締切10分前に振動でお知らせします。荒れる・堅いを保証するものではありません。</div>`}`
  }

  // 締切10分前のお知らせ（TOP10）
  const notified = new Set()
  setInterval(() => {
    const now = Date.now()
    const list = Object.values(ar.races).filter((x) => x.sc && !x.cancel && x.dl > now && x.list)
    const tops = [
      ...[...list].filter(sideAre).sort((a, b) => b.sc.are - a.sc.are).slice(0, 10).map((x) => [x, `荒れそう ${x.sc.are}点（${x.sc.type}）`]),
      ...[...list].filter((x) => !sideAre(x)).sort((a, b) => b.sc.kata - a.sc.kata).slice(0, 10).map((x) => [x, `堅そう ${x.sc.kata}点`]),
    ]
    for (const [x, msg] of tops) {
      const k = keyOf(x) + msg[0]
      if (x.dl - now <= 10 * 60e3 && !notified.has(k)) {
        notified.add(k)
        toast(`まもなく締切：${x.venue}${x.rno}R　${msg}`)
        break
      }
    }
  }, 20e3)

  function bodyHTML() {
    return `
<header>
  <div><h1>SLIT</h1><div class="brand">BOAT RACE FORECAST</div></div>
  <button class="btn primary" data-act="refresh"${ar.busy ? ' disabled' : ''}>${ar.busy ? '<span class="spin"></span>更新中' : '更新'}</button>
</header>
${areHTML()}
<button class="btn share" data-act="share-app">このアプリを人に教える</button>
<div class="note">v${VERSION}</div>
<div id="ogr-toast" class="toast"></div>`
  }

  const CSS = `
.card.buy.on{border-color:rgba(61,220,151,.6)}
.byh{display:flex;justify-content:space-between;align-items:center;gap:10px}
.bys{font-size:38px;font-weight:900;color:var(--dim);line-height:1}.bys small{font-size:13px}.bys.on{color:#3ddc97}
.byl{margin-top:8px}.byw{display:flex;gap:8px;align-items:center;padding:6px 0;border-top:1px solid rgba(255,255,255,.06)}.byw .r{margin-left:auto}.byt .bk{font-size:18px;color:inherit;margin-left:0}.byt{display:flex;gap:8px;align-items:center;font-size:15px;padding:3px 0}.byt b{margin-left:auto;color:#3ddc97}
:root{--bg:#0b0f14;--card:#141a22;--card2:#19212b;--line:#232c38;--ink:#e8edf2;--dim:#8a97a6;--hit:#ff7a59;--hitbg:rgba(255,122,89,.11);--warn:#ffb547;--cold:#7aa7ff;--coldbg:rgba(122,167,255,.09)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:var(--bg)!important;color:var(--ink);font:15px/1.5 -apple-system,"Hiragino Sans","Noto Sans JP",sans-serif}
body{padding:max(14px,env(safe-area-inset-top)) 14px 40px;max-width:640px;margin:0 auto}
button{font:inherit;color:inherit;border:0;background:none;cursor:pointer}
header{display:flex;justify-content:space-between;align-items:center;margin:4px 2px 6px}
h1{font-size:24px;margin:0;font-weight:800;letter-spacing:.02em}
.brand{font-size:10px;letter-spacing:.22em;color:var(--hit);font-weight:700}
.btn{border-radius:999px;padding:9px 16px;font-weight:700;font-size:14px;display:inline-flex;align-items:center;gap:6px}
.btn.primary{background:var(--hit);color:#2a0d05}.btn.primary[disabled]{background:var(--line);color:var(--dim)}
.btn.ghost{border:1px solid rgba(255,122,89,.45);color:var(--hit);padding:7px 14px;font-size:13px;margin:2px 12px 12px}
.btn.share{display:flex;width:100%;justify-content:center;margin:18px 0 0;background:var(--card);border:1px solid var(--line);padding:13px}
.stat{display:flex;justify-content:space-between;font-size:12px;color:var(--dim);margin:0 2px 10px}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);padding:6px 0 8px;margin-bottom:4px}
.row{display:flex;gap:6px;overflow-x:auto;padding:3px 0;align-items:center;scrollbar-width:none}.row::-webkit-scrollbar{display:none}
.chip.snd{margin-left:auto}
.lbl{font-size:12px;color:var(--dim);margin:0 2px 0 4px;white-space:nowrap}
.chip{white-space:nowrap;border:1px solid var(--line);background:var(--card);color:var(--dim);border-radius:999px;padding:6px 13px;font-size:13px;font-weight:700}
.chip.on{background:rgba(255,122,89,.14);border-color:rgba(255,122,89,.6);color:var(--hit)}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px;margin:0 0 12px}
.card.has{border-color:rgba(255,122,89,.55);box-shadow:0 0 0 1px rgba(255,122,89,.12),0 10px 30px rgba(255,122,89,.07)}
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
.badge{display:inline-flex;align-items:center;gap:3px;font-size:12px;font-weight:800;padding:1px 9px;border-radius:99px;background:var(--hit);color:#2a0d05;margin-top:2px}
.cold .badge{background:var(--cold);color:#0b1a3a}
.tr{font-size:9px}.tr.up{color:#2a0d05}.tr.dn{color:#7a1d1d}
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
.stars{font-size:9px;letter-spacing:1px;color:var(--warn);margin-top:5px;text-align:right}.stars i{font-style:normal;color:#2c3642}
.sc.kata .stars{color:var(--cold)}
.tg.sn{background:var(--warn);color:#2a1a00}
.ln.am{background:rgba(255,122,89,.13)}.ln.am b{color:var(--hit)}
.tl{font-size:9px;font-weight:800;color:var(--warn);border:1px solid rgba(255,181,71,.5);border-radius:4px;padding:0 3px;vertical-align:1px}
.vb{display:flex;gap:6px;overflow-x:auto;scrollbar-width:none;margin:0 0 10px;padding:1px 0}.vb::-webkit-scrollbar{display:none}
.vc{white-space:nowrap;font-size:11px;color:var(--dim);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:4px 8px}.vc b{color:var(--ink);margin-right:2px}
.vc.rough{border-color:rgba(255,122,89,.55);color:#ffb3a1}
.sums{display:grid;grid-template-columns:1fr;gap:9px;margin-bottom:12px}
.sum{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px}.sum .st{font-size:12px;font-weight:800;color:var(--dim);margin-bottom:6px}
.cm{display:grid;grid-template-columns:1fr auto 92px;align-items:baseline;gap:8px;padding:3px 0;font-size:13px}.cm b{font-size:19px;font-weight:900;text-align:right}.cm .dim{font-size:11px;text-align:right}
.rr{display:flex;justify-content:space-between;align-items:center;gap:8px;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-bottom:8px}
.rr .t1 .venue,.rr .t1 .rno{font-size:16px}.rr .tg{margin-left:6px}
.dash{color:var(--dim);margin:0 1px}.pay{font-weight:900;font-size:15px;margin-left:6px}.pay.man{color:var(--hit)}
.bd{display:flex;flex-direction:column;gap:4px;align-items:flex-end}
.cbs{display:flex;flex-direction:column;gap:4px;margin-top:6px}
.cb{font-size:12px;font-weight:700;color:#ffd2c6;background:rgba(255,122,89,.12);border:1px solid rgba(255,122,89,.35);border-radius:8px;padding:4px 8px;line-height:1.4}
.cbt{display:inline-block;font-size:10px;font-weight:900;background:var(--hit);color:#2a0d05;border-radius:4px;padding:0 5px;margin-right:6px;vertical-align:1px}
.bar>.row:first-child{flex-wrap:wrap;overflow:visible}
.dx{font-size:10px;font-weight:800;margin-top:3px;text-align:right;color:var(--dim)}.dx.up{color:#ff8a8a}.dx.dn{color:#7aa7ff}
.sc.kata .dx.up{color:#7aa7ff}.sc.kata .dx.dn{color:#ff8a8a}
.tg.ex{background:rgba(255,255,255,.08);color:#c9d2dc}.tg.sb,.tl.sb{background:rgba(180,140,255,.15);color:#c4a8ff;border-color:rgba(180,140,255,.5)}
.sandn{font-size:12px;margin:8px 0;padding:8px 10px;border-radius:10px;background:rgba(180,140,255,.08);border:1px solid rgba(180,140,255,.3)}.sandn b{display:block;color:#c4a8ff;margin-bottom:3px}.sandn div{margin-top:3px;display:flex;gap:6px;align-items:flex-start}
.tkb{margin:10px 0;padding:10px;border-radius:12px;background:rgba(255,122,89,.07);border:1px solid rgba(255,122,89,.3)}.tkb.kata{background:rgba(122,167,255,.07);border-color:rgba(122,167,255,.35)}
.tkh{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap;font-size:13px}.tkh span{font-size:12px;color:var(--dim)}
.tkg{display:grid;grid-template-columns:repeat(4,1fr);gap:5px;margin:8px 0 4px}
.tkc{font-size:13px;font-weight:800;text-align:center;background:rgba(255,255,255,.06);border-radius:7px;padding:5px 2px;letter-spacing:.02em}.tkc b{display:block;font-size:11px;font-weight:700;color:var(--hit)}
.tkb.kata .tkc b{color:var(--cold)}.tkc.ana{box-shadow:inset 0 0 0 1px var(--hit);background:rgba(255,122,89,.12)}.tkc.tg8{opacity:.45}
.tkl{font-size:12px;margin-top:5px;font-weight:700}.tkl .dim{font-weight:400;margin-left:4px;font-size:11px}
.sum.per{margin-bottom:12px}.pchips{display:flex;gap:6px;margin:4px 0 8px;flex-wrap:wrap}
.pr2{display:grid;grid-template-columns:1fr auto auto;gap:10px;align-items:baseline;padding:6px 0;border-top:1px solid var(--line);font-size:12px}
.pr2 .pl{font-weight:800;font-size:13px}.pr2 b{font-size:18px;font-weight:900;margin-left:3px}.pr2 i{font-style:normal;color:var(--dim);font-size:10px;margin-left:3px}
b.plus,.plus{color:#3ddc97}b.minus,.minus{color:#ff8a8a}
.best{margin-top:8px;padding:8px 10px;border-radius:10px;background:rgba(61,220,151,.08);border:1px solid rgba(61,220,151,.35);font-size:12px}.best b{display:block;color:#3ddc97;margin-bottom:2px}
details.bands{margin-top:8px}details.bands summary{font-size:12px;color:var(--cold);font-weight:700;padding:4px 0}
.st2{font-size:11px;color:var(--dim);font-weight:800;margin:8px 0 2px}
.bd2{display:grid;grid-template-columns:1fr 48px 70px 56px;gap:6px;font-size:12px;padding:4px 0;border-top:1px solid var(--line)}.bd2 b{text-align:right}
.pa{font-size:12px;margin-top:5px;display:flex;gap:8px;align-items:baseline;flex-wrap:wrap}.pa b{font-size:15px;color:var(--hit);font-weight:900}.pa .dim{font-size:10px}
.tg.ok{background:rgba(61,220,151,.15);color:#3ddc97}
.pc{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px;margin-bottom:9px}
.pr{margin-top:9px;padding-top:8px;border-top:1px solid var(--line)}.pr:not(.over):not(.under){opacity:.55}
.pn{display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:14px}.nm2{font-weight:800}.pn .dim{font-size:11px}
.pbar{position:relative;height:14px;margin:6px 0 4px;background:rgba(255,255,255,.04);border-radius:4px}
.pbar i{position:absolute;left:0;height:6px;border-radius:3px}.pbar .m{top:0;background:#ffb547}.pbar .r{bottom:0;background:#7aa7ff}
.pv{display:flex;gap:12px;font-size:12px;flex-wrap:wrap}.pv span:nth-child(1) b{color:#ffb547}.pv span:nth-child(2) b{color:#7aa7ff}
.tg.gy{background:rgba(255,255,255,.08);color:var(--dim)}
.tc{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px;margin-bottom:9px}
.tch{display:flex;justify-content:space-between;align-items:flex-start}
.tdeg{font-size:26px;font-weight:900;color:var(--warn);line-height:1}.tdeg.big{color:#ff6b6b}.tdeg small{font-size:11px;color:var(--dim);margin-left:1px}
.tcb{margin-top:8px;font-size:14px;display:flex;align-items:center;gap:6px;flex-wrap:wrap}.tcb .dim{font-size:12px}
.tst{display:flex;gap:12px;flex-wrap:wrap;font-size:12px;margin-top:7px;padding-top:7px;border-top:1px solid var(--line)}.tst b{font-size:14px}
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
.bt td.up{color:#3ddc97;font-weight:800}.bt td.dn{color:#ff8a8a;font-weight:800}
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
      document.documentElement.innerHTML = `<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>SLIT</title><style>${CSS}</style></head><body></body>`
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
  }
  setInterval(tick, 1000)

  // ---------- 操作 ----------
  document.addEventListener('click', (ev) => {
    const el = ev.target.closest('[data-act]')
    if (!el) return
    const act = el.dataset.act
    if (act === 'are-view') { S.view = el.dataset.v; save(); window.scrollTo(0, 0); paint(); if (S.view === 'tilt') buildTodayTilt(); if (S.view === 'res') { loadSummary().then(paint); if (!ar.busy) loadResults().then(() => { ar.status = `更新 ${clock()}`; paint() }) } }
    else if (act === 'per') { S.per = el.dataset.v; save(); paint(); loadSummary().then(paint) }
    else if (act === 'sort') { S.sort = el.dataset.v; save(); paint() }
    else if (act === 'combo') { S.combo = el.dataset.v === '1'; save(); paint() }
    else if (act === 'copy-tk') {
      const x = ar.races[el.dataset.r], m = el.dataset.m
      const t = x && x.sc && x.sc.tk && (m === 'are' ? x.sc.tk.are : x.sc.tk.kata)
      if (t) share(ticketText(x, t, m))
    }
    else if (act === 'refresh') areLoad(true)
    else if (act === 'share-app') share(`SLIT：ボートレースの「荒れそうなレース」と「堅そうなレース」を毎日ランキングで出すアプリです（Android用）。\n風・波・展示・進入・選手の調子・オッズから点数をつけます。\nダウンロード：${SHARE_URL}`)
  })

  keepAwake()
  paint()
  if (S.view === 'res') loadSummary().then(paint)
  areLoad(true)
})()
