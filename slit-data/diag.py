# SLIT の動作確認：今の時刻で公式サイトを開き、最新のSLITを読み込んで、エラーと画面を記録する
import time, urllib.request, json
from playwright.sync_api import sync_playwright
JS = urllib.request.urlopen('https://raw.githubusercontent.com/bountykinds8008-oss/root-score/odds-app/are-app/web/are.js?t=%d' % time.time()).read().decode('utf-8')
print('script', len(JS), JS[JS.find("VERSION ="):JS.find("VERSION =") + 20], flush=True)
errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ja-JP',
        user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36 wv')
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    pg.on('console', lambda m: errs.append(f'CONSOLE {m.type} {m.text}') if m.type in ('error', 'warning') else None)
    pg.goto('https://www.boatrace.jp/owpc/pc/race/index', wait_until='domcontentloaded', timeout=120000)
    pg.wait_for_timeout(3000)
    pg.evaluate(JS)
    for i in range(48):
        pg.wait_for_timeout(10000)
        st = pg.evaluate('window.__slit ? window.__slit.status() : null')
        print(i * 10, 's', 'rows', pg.evaluate("document.querySelectorAll('details.ar').length"), json.dumps(st, ensure_ascii=False), flush=True)
        if st and st['at'] and not st['busy']: break
    pg.screenshot(path='diag.png')
    print('---- TEXT ----'); print(pg.evaluate('document.body.innerText')[:2500])
    for v in ['kata', 'res']:
        try:
            pg.click(f'button[data-v={v}]'); pg.wait_for_timeout(2500); pg.screenshot(path=f'diag_{v}.png')
        except Exception as e: errs.append(f'CLICK {v} {e}')
    print('---- ERRORS ----'); print('\n'.join(errs[:60]))
    b.close()
