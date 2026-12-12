// KING競艇：オッズの差（買い時の通知・買い目・テレボート・結果）と SLIT（オススメ30・レースの性格）を1つにまとめたアプリ  __king
(function () {
  'use strict'
  if (location.hostname !== 'www.boatrace.jp') return
  if (window.__king) return
  window.__king = true
  const VERSION = '1.0'
  const RAW = 'https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app'
  const APPS = [
    { id: 'odds', label: '買い時', icon: '⚡', src: `${RAW}/odds-app/web/odds.js`, asset: 'odds.js', mark: '__ogr' },
    { id: 'slit', label: 'オススメ30', icon: '👑', src: `${RAW}/are-app/web/are.js`, asset: 'are.js', mark: '__are' },
  ]
  let tab = 'odds'
  try { tab = localStorage.getItem('king_tab') || 'odds' } catch (e) {}

  async function code(a) {
    try {
      const r = await fetch(`${a.src}?t=${Math.floor(Date.now() / 60e3)}`, { cache: 'no-store' })
      if (r.ok) { const t = await r.text(); if (t.length > 1000) return t }
    } catch (e) {}
    try { return window.Android && window.Android.asset ? window.Android.asset(a.asset) : '' } catch (e) { return '' }
  }

  const CSS = `
html,body{margin:0;height:100%;background:#0b0f14;color:#e8edf2;font:14px/1.4 -apple-system,"Hiragino Sans","Noto Sans JP",sans-serif;overflow:hidden}
#k-top{position:fixed;top:0;left:0;right:0;height:34px;display:flex;align-items:center;justify-content:space-between;padding:0 14px;background:#0b0f14;border-bottom:1px solid #2a2410;z-index:3}
#k-top b{color:#f5c542;letter-spacing:.12em;font-size:14px}#k-top span{color:#8a97a6;font-size:11px}
.k-frame{position:fixed;top:34px;left:0;right:0;bottom:64px;width:100%;height:calc(100% - 98px);border:0;background:#0b0f14;visibility:hidden}
.k-frame.on{visibility:visible;z-index:2}
#k-nav{position:fixed;left:0;right:0;bottom:0;height:64px;display:flex;background:#10151c;border-top:1px solid #2a2410;z-index:4;padding-bottom:env(safe-area-inset-bottom)}
#k-nav button{flex:1;border:0;background:none;color:#8a97a6;font:inherit;font-size:12px;font-weight:700;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}
#k-nav button i{font-style:normal;font-size:20px}
#k-nav button.on{color:#f5c542}
#k-nav button .dot{display:none;width:8px;height:8px;border-radius:50%;background:#ff5b5b;position:relative;top:-30px;left:14px;margin-bottom:-8px}
#k-nav button.alert .dot{display:block}`

  document.documentElement.innerHTML = `<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>KING競艇</title><style>${CSS}</style></head>
<body><div id="k-top"><b>👑 KING競艇</b><span>v${VERSION}</span></div>
${APPS.map((a) => `<iframe class="k-frame" id="f-${a.id}" src="/robots.txt?king=${a.id}"></iframe>`).join('')}
<nav id="k-nav">${APPS.map((a) => `<button data-t="${a.id}"><span class="dot"></span><i>${a.icon}</i>${a.label}</button>`).join('')}<button data-t="result"><i>📊</i>結果</button></nav></body>`

  function show(t) {
    if (t === 'result') {
      show('odds')
      try { const d = document.getElementById('f-odds').contentDocument; const b = d && d.querySelector('[data-act=day]'); if (b) b.click() } catch (e) {}
      return
    }
    tab = t
    try { localStorage.setItem('king_tab', t) } catch (e) {}
    for (const a of APPS) document.getElementById(`f-${a.id}`).classList.toggle('on', a.id === t)
    for (const b of document.querySelectorAll('#k-nav button')) { b.classList.toggle('on', b.dataset.t === t); if (b.dataset.t === t) b.classList.remove('alert') }
  }
  document.getElementById('k-nav').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) show(b.dataset.t) })

  // それぞれの画面に、オッズの差・SLITのプログラムを入れる
  for (const a of APPS) {
    const f = document.getElementById(`f-${a.id}`)
    f.addEventListener('load', async () => {
      const w = f.contentWindow
      if (!w || w[a.mark]) return
      const js = await code(a)
      if (!js) return
      const s = w.document.createElement('script')
      s.textContent = js
      ;(w.document.body || w.document.documentElement).appendChild(s)
    })
  }
  // オッズの差が買い時を知らせたら、その画面に切り替える
  window.addEventListener('message', (e) => {
    if (e.data && e.data.king === 'alert') { show('odds') }
  })
  show(tab === 'result' ? 'odds' : tab)
})()
