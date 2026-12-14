# 極端なレース・極端な倍率の目で、今の買い方（ズレ）の成績はどうか（12/15 Takuさんの案）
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
def run(off, mode='fav', cap=150):
    M = defaultdict(lambda: [0, 0])
    for day, races, BI in DAYS:
        pass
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
                if None in legs or eo > cap: continue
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
                Tk.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0)))
            for fs, (g, qo, k) in Q.items():
                if qo > cap or '1' not in fs or g < 1.5: continue
                if 'contra' not in off and fs in gx: continue
                u = 2 if (g >= 2 and 'q200' not in off) else 1
                if rough: u = min(3, u + 1)
                Tk.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0)))
            if not Tk: continue
            fav = min(ex.values())
            FB = '1:一番人気1倍台（ガチガチ）' if fav < 2 else '2:2〜3倍' if fav < 3 else '3:3〜5倍' if fav < 5 else '4:5〜10倍' if fav < 10 else '5:10倍以上（大混戦）'
            Tk.sort(key=lambda t: -t['g'])
            if 'max5' not in off: Tk = Tk[:5]
            bg = max(t['g'] for t in Tk); low = any((not t['q']) and t['o'] <= 50 for t in Tk)
            lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
            for t in Tk:
                u = min(3, t['u'] + (1 if (lv >= 4 and 'lv45' not in off) else 0))
                if mode == 'fav': key = FB
                else:
                    o = t['o']; key = ('2連複' if t['q'] else '2連単') + '｜' + ('1:〜10倍' if o <= 10 else '2:10〜30倍' if o <= 30 else '3:30〜50倍' if o <= 50 else '4:50〜150倍' if o <= 150 else '5:150〜300倍' if o <= 300 else '6:300倍超')
                M[key][0] += 100 * u; M[key][1] += t['p'] * u; M[key+'#n'][0] += 1; M[key+'#n'][1] += t['p'] > 0
    return M

import os
for mode, cap, title in (('fav', 150, 'レースの固さ（締切の一番人気の2連単）ごと、今の買い方'), ('odds', 100000, '目の倍率ごと（150倍の上限を外した場合）')):
    W = run(set(), mode, cap); print('==', title)
    for k in sorted(x for x in W if not x.endswith('#n')):
        c, b = W[k]; n, h = W[k + '#n']
        print(f"  {k}: {n}点 的中{h} 購入{c:,} 利益{b-c:+,} 回収率{b/c*100:.0f}%")
