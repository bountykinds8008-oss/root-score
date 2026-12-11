# オッズの差 シミュレーション：締切時オッズで「1点買いが分けて買うより○%以上得」な目を100円ずつ買ったら？
# オッズの読み取りと差の計算は odds-app/web/odds.js と同じ方法
import json, os, re, sys, time, datetime as dt, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = 'https://www.boatrace.jp/owpc/pc/race'
UA = 'Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
VEN = {'01': '桐生', '02': '戸田', '03': '江戸川', '04': '平和島', '05': '多摩川', '06': '浜名湖', '07': '蒲郡', '08': '常滑', '09': '津', '10': '三国', '11': 'びわこ', '12': '住之江', '13': '尼崎', '14': '鳴門', '15': '丸亀', '16': '児島', '17': '宮島', '18': '徳山', '19': '下関', '20': '若松', '21': '芦屋', '22': '福岡', '23': '唐津', '24': '大村'}

def get(url, tries=4):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ja'})
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception:
            if i + 1 == tries: raise
            time.sleep(2 * (i + 1))

strip = lambda s: re.sub(r'\s+', '', re.sub(r'<[^>]+>', '', s).replace('&nbsp;', ' ')).strip()
def num(s):
    m = re.search(r'\d+(?:\.\d+)?', s.replace(',', ''))
    return float(m.group(0)) if m else None

def tables(html):
    out = []
    for m in re.finditer(r'class="table1"', html):
        rest = html[m.start():]
        end = rest.find('</table>'); block = rest[:end] if end > 0 else rest
        tb = block.find('<tbody')
        if tb < 0: continue
        rows = []
        for r in re.finditer(r'<tr[^>]*>([\s\S]*?)</tr>', block[tb:]):
            cells = [strip(c) for c in re.findall(r'<td[^>]*>([\s\S]*?)</td>', r.group(1))]
            if cells: rows.append(cells)
        out.append(rows)
    return out

def parse2(html):
    t = tables(html); ex, qu = {}, {}
    if len(t) < 2: return ex, qu
    def fill(rows, isq):
        for row in rows:
            if len(row) < 12: continue
            for c in range(6):
                b2, o = num(row[2 * c]), num(row[2 * c + 1])
                if not b2 or not o: continue
                b2 = int(b2)
                if isq:
                    if c + 1 < b2: qu[f'{c + 1}={b2}'] = o
                else: ex[f'{c + 1}-{b2}'] = o
    fill(t[-2], False); fill(t[-1], True)
    return ex, qu

def parse3(html, ordered):
    t = tables(html); out = {}
    if not t: return out
    cur = [None] * 6
    for row in t[-1]:
        triple = len(row) >= 18
        if not triple and len(row) < 12: continue
        for c in range(6):
            if triple: cur[c] = num(row[3 * c]); b3s, os_ = row[3 * c + 1], row[3 * c + 2]
            else: b3s, os_ = row[2 * c], row[2 * c + 1]
            b1, b2, b3, o = c + 1, cur[c], num(b3s), num(os_)
            if not b2 or not b3 or not o: continue
            b2, b3 = int(b2), int(b3)
            if ordered: out[f'{b1}-{b2}-{b3}'] = o
            else: out['='.join(map(str, sorted([b1, b2, b3])))] = o
    return out

syn = lambda arr: 1 / sum(1 / o for o in arr)
def gaps(ex, qu, tri, trio):
    g = []
    for k, o in ex.items():
        a, b = map(int, k.split('-'))
        legs = [tri.get(f'{a}-{b}-{x}') for x in range(1, 7) if x not in (a, b)]
        if all(legs): g.append(('2連単', k, o, o / syn(legs)))
    for k, o in qu.items():
        a, b = map(int, k.split('='))
        legs = [ex.get(f'{a}-{b}'), ex.get(f'{b}-{a}')]
        if all(legs): g.append(('2連複', k, o, o / syn(legs)))
    for k, o in trio.items():
        a, b, c = map(int, k.split('='))
        legs = [tri.get('-'.join(map(str, p))) for p in [(a, b, c), (a, c, b), (b, a, c), (b, c, a), (c, a, b), (c, b, a)]]
        if all(legs): g.append(('3連複', k, o, o / syn(legs)))
    # 逆パターン：3連単の1点が、2連単・3連複から見て割安
    fair = fair_tri(ex, trio, tri)
    if fair:
        for k, o in tri.items():
            if fair.get(k): g.append(('3連単', k, o, fair[k]))
    return g

def fair_tri(ex, trio, tri):
    keys = list(tri)
    if len(keys) < 100 or len(ex) < 25 or len(trio) < 18: return None
    def norm(o):
        t = sum(1 / v for v in o.values()); return {k: 1 / v / t for k, v in o.items()}
    q, e2, t3 = norm(tri), norm(ex), norm(trio)
    p = {k: 1.0 for k in keys}
    pair = lambda k: k[:3]
    trk = lambda k: '='.join(map(str, sorted(map(int, k.split('-')))))
    for _ in range(40):
        for targ, key in ((e2, pair), (t3, trk)):
            sm = {}
            for k in keys: sm[key(k)] = sm.get(key(k), 0) + p[k]
            for k in keys:
                gk = key(k)
                if targ.get(gk) and sm.get(gk): p[k] *= targ[gk] / sm[gk]
    tot = sum(p.values())
    return {k: p[k] / tot / q[k] for k in keys}

def results(html):
    res = {}
    for t, n, sep in [('3連単', 3, '-'), ('3連複', 3, '='), ('2連単', 2, '-'), ('2連複', 2, '=')]:
        i = html.find('>' + t + '</td>')
        if i < 0: continue
        seg = html[i:i + 1500]
        nums = re.findall(r'numberSet1_number[^>]*>(\d)<', seg)[:n]
        pay = re.search(r'is-payout1">&yen;([\d,]+)', seg)
        if len(nums) == n and pay:
            if sep == '=': nums = sorted(nums)
            res[t] = (sep.join(nums), int(pay.group(1).replace(',', '')))
    return res

RAW = os.environ.get('RAW')
def lines(h):
    t = re.sub(r'<br\s*/?>|</(?:div|p|span|li)>', '\n', h)
    t = re.sub(r'<[^>]+>', '', t).replace('&nbsp;', ' ')
    return [x.strip() for x in t.split('\n') if x.strip()]
def racelist(html):
    # 出走表：艇ごとの級・全国勝率・全国2連率・当地勝率・モーター2連率
    i = html.find('is-tableFixed__3rdadd')
    if i < 0: return None
    end = html.find('</table>', i); block = html[i:end if end > 0 else None]
    boats = {}
    for tb in re.findall(r'<tbody[^>]*>([\s\S]*?)</tbody>', block):
        tr = re.findall(r'<tr[^>]*>([\s\S]*?)</tr>', tb)
        if not tr: continue
        c = re.findall(r'<td[^>]*>([\s\S]*?)</td>', tr[0])
        if len(c) < 7: continue
        try: b = int(lines(c[0])[0].translate(str.maketrans('１２３４５６', '123456')))
        except Exception: continue
        if not 1 <= b <= 6: continue
        cls = (re.search(r'>\s*(A1|A2|B1|B2)\s*<', c[2]) or [None, ''])[1]
        f = lambda k: [num(x) or 0 for x in lines(c[k])]
        g, l, m = f(4), f(5), f(6)
        boats[str(b)] = {'c': cls, 'gw': g[0] if g else 0, 'g2': g[1] if len(g) > 1 else 0, 'g3': g[2] if len(g) > 2 else 0,
                         'lw': l[0] if l else 0, 'm2': m[1] if len(m) > 1 else 0}
    return boats if len(boats) >= 5 else None

def race(jcd, rno, hd):
    q = f'rno={rno}&jcd={jcd}&hd={hd}'
    try:
        h2, h3t, h3f, hr = (get(f'{BASE}/{p}?{q}') for p in ('odds2tf', 'odds3t', 'odds3f', 'raceresult'))
    except Exception as e:
        return None
    if '該当レースは中止' in h2: return None
    ex, qu = parse2(h2); tri = parse3(h3t, True); trio = parse3(h3f, False)
    res = results(hr)
    if not ex or not tri or not res: return None
    bets = []
    for typ, k, o, r in gaps(ex, qu, tri, trio):
        if r < 1.15: continue
        hit = res.get(typ, ('', 0))
        bets.append({'t': typ, 'k': k, 'o': o, 'r': round(r, 3), 'pay': hit[1] if hit[0] == k else 0})
    out = {'v': VEN.get(jcd, jcd), 'r': rno, 'bets': bets}
    if RAW:   # あとで色々な買い方を試せるように、オッズ全部と選手の力を保存
        try: rl = racelist(get(f'{BASE}/racelist?{q}'))
        except Exception: rl = None
        out['raw'] = {'j': jcd, 'ex': ex, 'qu': qu, 'tri': tri, 'trio': trio, 'res': {k: list(v) for k, v in res.items()}, 'b': rl}
    return out

def day(hd):
    idx = get(f'{BASE}/index?hd={hd}')
    jcds = sorted(set(re.findall(r'raceindex\?jcd=(\d{2})&amp;hd=\d{8}', idx)))
    jobs = [(j, r) for j in jcds for r in range(1, 13)]
    print(hd, 'venues', len(jcds), flush=True)
    t0 = time.time(); done = [0]
    def one(a):
        x = race(a[0], a[1], hd)
        done[0] += 1
        if done[0] % 24 == 0: print(hd, f'{done[0]}/{len(jobs)}', f'{time.time() - t0:.0f}s', flush=True)
        return x
    with ThreadPoolExecutor(8) as ex:
        races = [x for x in ex.map(one, jobs) if x]
    return {'hd': hd, 'races': races}

if __name__ == '__main__':
    out = ROOT / 'days'; out.mkdir(exist_ok=True)
    for hd in [x for x in os.environ.get('DATES', '').split(',') if x]:
        t0 = time.time()
        try:
            d = day(hd)
        except Exception as e:
            print(hd, 'FAILED', e, flush=True); continue
        nb = sum(len(r['bets']) for r in d['races'])
        print(hd, 'races', len(d['races']), 'bets(+15%~)', nb, f'{time.time() - t0:.0f}s', flush=True)
        if d['races'] and RAW:
            rawd = ROOT / 'raw'; rawd.mkdir(exist_ok=True)
            (rawd / f'{hd}.json').write_text(json.dumps({'hd': hd, 'races': [dict(r['raw'], r=r['r']) for r in d['races']]}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
            for r in d['races']: r.pop('raw', None)
            if os.environ.get('SAVE_EACH'):
                os.system(f'git add ogr-data/raw/{hd}.json && git commit -q -m "オッズの差 生データ {hd}" && '
                          'for i in 1 2 3 4 5; do git pull -q --rebase origin odds-app && git push -q origin HEAD:odds-app && break; sleep $((i*5)); done')
            continue
        if d['races']:
            (out / f'{hd}.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
            if os.environ.get('SAVE_EACH'):   # 1日ごとに保存（途中で止まっても残る）
                os.system(f'git add ogr-data/days/{hd}.json && git commit -q -m "オッズの差 シミュレーション {hd}" && '
                          'for i in 1 2 3 4 5; do git pull -q --rebase origin odds-app && git push -q origin HEAD:odds-app && break; sleep $((i*5)); done')
