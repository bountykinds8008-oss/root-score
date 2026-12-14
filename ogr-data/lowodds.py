# 安いオッズ（○倍以下）の目を外したら6ヶ月でどうなるか（ablation.py の全部入りがもと、12/14 Takuさんの案）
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
def run(off, floor=0, qonly=False):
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
                Tk.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0)))
            for fs, (g, qo, k) in Q.items():
                if qo > 150 or '1' not in fs or g < 1.5: continue
                if 'contra' not in off and fs in gx: continue
                u = 2 if (g >= 2 and 'q200' not in off) else 1
                if rough: u = min(3, u + 1)
                Tk.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0)))
            Tk=[t for t in Tk if not (t['o']<=floor and (t['q'] or not qonly))]
            if not Tk: continue
            Tk.sort(key=lambda t: -t['g'])
            if 'max5' not in off: Tk = Tk[:5]
            bg = max(t['g'] for t in Tk); low = any((not t['q']) and t['o'] <= 50 for t in Tk)
            lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
            for t in Tk:
                u = min(3, t['u'] + (1 if (lv >= 4 and 'lv45' not in off) else 0))
                M[mon][0] += 100 * u; M[mon][1] += t['p'] * u
    return M

def show(nm,W):
    wc=sum(c for c,b in W.values()); wb=sum(b for c,b in W.values())
    pu=sum(1 for m in mons if (W[m][1]-W[m][0])>(ALL[m][1]-ALL[m][0])); ru=sum(1 for m in mons if W[m][1]/W[m][0]>ALL[m][1]/ALL[m][0])
    print(f"{nm}: 利益{wb-wc:+,} 回収率{wb/wc*100:.1f}% 購入{wc:,} ／ 基本との差 {(wb-wc)-(tb-tc):+,}円 利益が増えた月{pu}/6 回収率が上がった月{ru}/6  "+' '.join(f"{m}{(W[m][1]-W[m][0])-(ALL[m][1]-ALL[m][0]):+,}" for m in mons))
ALL=run(set()); mons=sorted(ALL)
tc=sum(c for c,b in ALL.values()); tb=sum(b for c,b in ALL.values())
print(f"基本（全部入り）: 利益{tb-tc:+,} 回収率{tb/tc*100:.1f}% 購入{tc:,}")
for f in (1.5,2,2.5,3,4,5):
    show(f"{f}倍以下を外す(全部)",run(set(),f))
    show(f"{f}倍以下を外す(2連複だけ)",run(set(),f,True))
