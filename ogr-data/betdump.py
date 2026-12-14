# 今の買い方で買う目を、条件つきで書き出す（条件の総当たり用、12/15）
import json, io, contextlib, datetime as dt
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    from oneboost import base, STRONG
    import style23, kfile
HK = defaultdict(list)
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items(): HK[x['toban']].append((d, x['pos'].isdigit() and int(x['pos']) <= 2))
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=30)).strftime('%Y%m%d')
    xs = [v for dd, v in HK.get(t, []) if d0 <= dd < d]
    return sum(xs) / len(xs) if len(xs) >= 8 else None
DAYS = []
for f in sorted(Path('raw').glob('*.json')):
    if f.stem > '20261210': continue
    bf = Path('before') / f.name
    BI = {(x['j'], x['r']): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    DAYS.append((f.stem, json.loads(f.read_text())['races'], BI))
def run(off):
    REC = []
    M = defaultdict(lambda: [0, 0])
    for day, races, BI in DAYS:
        mon = day[4:6] + '月'
        for r in races:
            if not r.get('b') or not r.get('ex') or not r.get('res'): continue
            ex, tri, qu, B, rs, T = r['ex'], r['tri'], r.get('qu') or {}, r['b'], r['res'], r.get('t') or {}
            if not all(x in B for x in '123456'): continue
            bi = BI.get((r['j'], r['r'])) or {}; exv = bi.get('ex') or {}; best = min(exv, key=exv.get) if len(exv) == 6 else None
            rough = (bi.get('wind') or 0) >= 5 and 'wind' not in off
            w2, wq = rs.get('2連単'), rs.get('2連複')
            Q = {}
            for k, qo in qu.items():
                x, y = k.split('='); e1, e2 = ex.get(f'{x}-{y}'), ex.get(f'{y}-{x}')
                if e1 and e2: Q[frozenset((x, y))] = (qo * (1 / e1 + 1 / e2), qo, k)
            Tk = []; gx = set()
            for pair, eo in ex.items():
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{x}') for x in '123456' if x not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                gx.add(frozenset((a, bb)))
                if 'contra' not in off and Q.get(frozenset((a, bb)), (0,))[0] >= 1.5: continue
                if 'type1' not in off and style23.typ(T.get(a), int(a)) == '1着型': continue
                u = base(B, a, bb, g, eo)
                if 'one' not in off and a == '1' and (r['j'] in STRONG or best == '1'): u = min(3, u + 1)
                if rough: u = min(3, u + 1)
                if 'a2' not in off and B[bb]['c'] in ('A1', 'A2'): u = min(3, u + 1)
                if 'form' not in off and B[a]['c'] == 'B1':
                    fm = form(T.get(a), day)
                    if fm is not None and fm >= 0.45: u = min(3, u + 1)
                Tk.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0), a=a, b=bb))
            for fs, (g, qo, k) in Q.items():
                if qo > 150 or '1' not in fs or g < 1.5: continue
                if 'contra' not in off and fs in gx: continue
                u = 2 if (g >= 2 and 'q200' not in off) else 1
                if rough: u = min(3, u + 1)
                Tk.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0), a=k.split('=')[0], b=k.split('=')[1]))
            if not Tk: continue
            Tk.sort(key=lambda t: -t['g'])
            if 'max5' not in off: Tk = Tk[:5]
            bg = max(t['g'] for t in Tk); low = any((not t['q']) and t['o'] <= 50 for t in Tk)
            lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
            for t in Tk:
                u = min(3, t['u'] + (1 if (lv >= 4 and 'lv45' not in off) else 0))
                M[mon][0] += 100 * u; M[mon][1] += t['p'] * u
                rk = {}
                if len(exv) == 6:
                    for i_, b_ in enumerate(sorted(exv, key=exv.get)): rk[b_] = i_ + 1
                fav = min(ex.values()); rn = int(r['r']); A_, B_ = t['a'], t['b']
                f = {'券種': '2連複' if t['q'] else '2連単', '頭': A_ + '号艇', '2着': B_ + '号艇', '頭の級': B[A_]['c'], '2着の級': B[B_]['c'],
                     '頭の展示': str(rk.get(A_, '-')), '2着の展示': str(rk.get(B_, '-')), '頭のモーター': '30未満' if (B[A_].get('m2') or 0) < 30 else '40以上' if (B[A_].get('m2') or 0) >= 40 else '30〜40',
                     '2着のモーター': '30未満' if (B[B_].get('m2') or 0) < 30 else '40以上' if (B[B_].get('m2') or 0) >= 40 else '30〜40',
                     '頭の勝率': '5未満' if (B[A_].get('gw') or 0) < 5 else '6.5以上' if (B[A_].get('gw') or 0) >= 6.5 else '5〜6.5',
                     '風': '0〜2m' if (bi.get('wind') or 0) <= 2 else '3〜4m' if (bi.get('wind') or 0) <= 4 else '5m以上', '波': '3cm以上' if (bi.get('wave') or 0) >= 3 else '2cm以下',
                     'レースの固さ': '1倍台' if fav < 2 else '2〜3倍' if fav < 3 else '3〜5倍' if fav < 5 else '5倍以上',
                     'レース番号': '1R' if rn == 1 else '2〜4R' if rn <= 4 else '5〜8R' if rn <= 8 else '9〜10R' if rn <= 10 else '11〜12R', '場': r['j'],
                     '倍率': '〜10' if t['o'] <= 10 else '10〜30' if t['o'] <= 30 else '30〜50' if t['o'] <= 50 else '50〜150', 'ズレ': '+50〜70' if t['g'] < 1.7 else '+70〜100' if t['g'] < 2 else '+100以上',
                     'レベル': str(lv), '点数': str(len(Tk))}
                REC.append((mon, u, t['p'], f))
    json.dump(REC, open('bets_out.json', 'w'), ensure_ascii=False)
    return M
run(set())
