// テレボート（スマホ版）の上に重ねる小さなパネル  __tbx
// ・オッズの差で選んだ買い目を表示する
// ・画面のしくみ（ボタンや入力欄の並びだけ）を記録して、Claudeに渡せるようにする
//   名前・残高・番号・入力した値は記録しない
(function () {
  'use strict'
  if (!window.Android || !Android.getBet) return
  const VER = '1.0'
  const ID = '__tbx_panel'

  // ---------- 画面のしくみの記録 ----------
  const SKIP = { SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, SVG: 1, PATH: 1, META: 1, LINK: 1, BR: 1, HR: 1 }
  const mask = (t) => t
    .replace(/\d[\d,]{3,}/g, '####')              // 4桁以上の数字（番号・残高など）は隠す
    .replace(/[\d,]+\s*円/g, '##円')
    .replace(/\s+/g, ' ').trim().slice(0, 24)
  function ownText(el) {
    let t = ''
    for (const n of el.childNodes) if (n.nodeType === 3) t += n.nodeValue
    return mask(t)
  }
  function desc(el) {
    let s = el.tagName.toLowerCase()
    if (el.id) s += '#' + el.id
    if (typeof el.className === 'string' && el.className.trim()) s += '.' + el.className.trim().split(/\s+/).slice(0, 4).join('.')
    for (const a of ['name', 'type', 'role', 'data-id', 'data-value', 'aria-label', 'for']) {
      const v = el.getAttribute(a); if (v) s += `[${a}=${mask(v)}]`
    }
    if (el.getAttribute('onclick')) s += '[onclick]'
    const h = el.getAttribute('href'); if (h) s += `[href=${mask(h.split('?')[0])}]`
    if (el.tagName === 'SELECT') s += `[options=${[...el.options].slice(0, 12).map((o) => mask(o.text)).join('/')}]`
    if (el.disabled) s += '[disabled]'
    if (el.offsetParent === null && el.tagName !== 'BODY') s += '[hidden]'
    return s
  }
  function walk(el, d, out) {
    if (out.length > 1500 || SKIP[el.tagName] || el.id === ID) return
    const t = ownText(el)
    out.push('  '.repeat(Math.min(d, 20)) + desc(el) + (t ? ` "${t}"` : ''))
    for (const c of el.children) walk(c, d + 1, out)
  }
  function snapshot() {
    const out = [`# ${location.host}${location.pathname}  ${mask(document.title)}`]
    if (document.body) walk(document.body, 0, out)
    return out.join('\n')
  }
  let lastSig = ''
  function record() {
    const s = snapshot()
    const sig = s.replace(/"[^"]*"/g, '').length + '|' + location.pathname
    if (sig === lastSig) return
    lastSig = sig
    Android.addSnap(s)
    paint()
  }

  // ---------- パネル ----------
  function betText() {
    try {
      const b = JSON.parse(Android.getBet() || '{}')
      if (!b.combo) return ''
      return `${b.venue} ${b.rno}R　${b.type} <b>${b.combo}</b>　${b.amount || 100}円`
    } catch (e) { return '' }
  }
  function paint() {
    let p = document.getElementById(ID)
    if (!p) {
      p = document.createElement('div'); p.id = ID
      p.style.cssText = 'position:fixed;left:8px;right:8px;bottom:8px;z-index:2147483647;background:#0b0f14;color:#e8edf2;border:2px solid #3ddc97;border-radius:14px;padding:8px 10px;font:14px/1.4 sans-serif;box-shadow:0 4px 18px rgba(0,0,0,.4)'
      p.addEventListener('click', (e) => {
        const a = e.target.dataset && e.target.dataset.a
        if (a === 'back') Android.showApp()
        else if (a === 'copy') Android.copy(`【テレボート画面のしくみ v${VER}】\n` + Android.allSnaps())
        else if (a === 'clear') { Android.clearSnaps(); lastSig = ''; record() }
        else if (a === 'min') { p.dataset.min = p.dataset.min ? '' : '1'; paint() }
      })
      ;(document.body || document.documentElement).appendChild(p)
    }
    const btn = (a, t, bg) => `<button data-a="${a}" style="border:0;border-radius:9px;padding:7px 10px;margin:4px 4px 0 0;font-weight:700;font-size:13px;background:${bg};color:${bg === '#3ddc97' ? '#05271a' : '#e8edf2'}">${t}</button>`
    if (p.dataset.min) { p.innerHTML = btn('min', '▲ オッズの差', '#19212b'); return }
    const b = betText()
    p.innerHTML = `${b ? `<div style="font-size:16px">買い目：${b}</div>` : '<div style="color:#8a97a6">買い目はまだありません</div>'}
      <div>${btn('back', '◀ オッズの差に戻る', '#3ddc97')}${btn('copy', `画面のしくみをコピー（${Android.snapCount()}画面）`, '#19212b')}${btn('clear', 'やり直し', '#19212b')}${btn('min', '▼ 小さく', '#19212b')}</div>`
  }

  paint()
  record()
  if (!window.__tbxTimer) window.__tbxTimer = setInterval(() => { try { if (!document.getElementById(ID)) paint(); record() } catch (e) {} }, 2000)
  else paint()
})()
