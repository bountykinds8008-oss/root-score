# SLIT 成績の自動記録：公式サイトの上でSLITの画面（are.js）を動かし、その日の予想と結果を保存する
import json, os, sys, time, datetime as dt
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
JS = (ROOT.parent / 'are-app' / 'web' / 'are.js').read_text(encoding='utf-8')
JST = dt.timezone(dt.timedelta(hours=9))

FAKE = """(() => {
  window.__slitPool = 10;
  const start = %d;
  const real = Date.now.bind(Date);
  const t0 = real();
  let shift = 0;
  window.__shift = (ms) => { shift += ms };
  const now = () => start + (real() - t0) + shift;
  const _D = Date;
  class D extends _D { constructor(...a) { a.length ? super(...a) : super(now()) } static now() { return now() } }
  window.Date = D;
})();"""

def dates_from_args():
    today = dt.datetime.now(JST).date()
    a = os.environ.get('FROM') or ''
    b = os.environ.get('TO') or ''
    if not a and not b:
        return [today]
    f = dt.datetime.strptime(a or b, '%Y%m%d').date()
    t = dt.datetime.strptime(b or a, '%Y%m%d').date()
    out = []
    while f <= t:
        out.append(f); f += dt.timedelta(days=1)
    return out

def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)

def record_day(ctx, day):
    hd = day.strftime('%Y%m%d')
    start = int(dt.datetime(day.year, day.month, day.day, 8, 0, tzinfo=JST).timestamp() * 1000)
    page = ctx.new_page()
    page.add_init_script(FAKE % start)
    page.goto(f'https://www.boatrace.jp/owpc/pc/race/index?hd={hd}', wait_until='domcontentloaded', timeout=120000)
    page.evaluate(JS)
    t0 = time.time()
    last = ''
    while True:
        st = page.evaluate('window.__slit ? window.__slit.status() : null')
        if st and st['status'] != last:
            last = st['status']; log(hd, last)
        if st and st['at'] and not st['busy']:
            break
        if time.time() - t0 > 100 * 60:
            raise RuntimeError('timeout while loading')
        page.wait_for_timeout(5000)
    # 取りこぼし（通信の遅れ）があれば2回まで読み直す
    for i in range(2):
        m = page.evaluate('window.__slit.missing()')
        log(hd, f"venues {m['venues']}, races {m['sched']}, loaded {m['list']}")
        if m['sched'] and m['list'] >= m['sched']:
            break
        log(hd, 'repair', i + 1)
        page.evaluate('window.__slit.repair()')
    log(hd, 'full rescore')
    page.evaluate('window.__slit.full()')
    page.evaluate('window.__shift(18 * 3600e3)')   # 翌2時ごろ：全レースの結果が出ている
    log(hd, 'results')
    page.evaluate('window.__slit.results()')
    exp = page.evaluate('window.__slit.export()')
    page.close()
    return exp

def main():
    days_dir = ROOT / 'days'; days_dir.mkdir(exist_ok=True)
    sp = ROOT / 'summary.json'
    summary = json.loads(sp.read_text(encoding='utf-8')) if sp.exists() else {'days': {}}
    ok = 0
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(ROOT.parent / '.slit-profile'), headless=True,
                                                   viewport={'width': 390, 'height': 844}, locale='ja-JP')
        for day in dates_from_args():
            hd = day.strftime('%Y%m%d')
            try:
                exp = record_day(ctx, day)
            except Exception as e:
                log(hd, 'FAILED', repr(e)[:300]); continue
            recs = exp['recs']; done = sum(1 for r in recs if r.get('res'))
            log(hd, f'races {len(recs)}, results {done}, TA {exp["agg"]["TA"]}, TK {exp["agg"]["TK"]}')
            if not done:
                log(hd, 'no results, skip'); continue
            (days_dir / f'{hd}.json').write_text(json.dumps(exp, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
            summary['days'][hd] = exp['agg']
            summary['updated'] = dt.datetime.now(JST).isoformat(timespec='minutes')
            summary['days'] = dict(sorted(summary['days'].items()))
            sp.write_text(json.dumps(summary, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
            ok += 1
        ctx.close()
    log('done', ok, 'days')

if __name__ == '__main__':
    main()
