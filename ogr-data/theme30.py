# Takuさんの30テーマ：No.8 券種混合・No.14 降級直後を今の買い方に入れたら（12/15）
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
def run(off, V=frozenset()):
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
                if 'demote' in V and DEM(T.get(a), day): u = min(3, u + 1)
                Tk.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0)))
            for fs, (g, qo, k) in Q.items():
                if qo > 150 or '1' not in fs or g < 1.5: continue
                if 'contra' not in off and fs in gx: continue
                u = 2 if (g >= 2 and 'q200' not in off) else 1
                if rough: u = min(3, u + 1)
                Tk.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0), k=k))
            if 'mix' in V:
                have = {t_['k'] for t_ in Tk if t_.get('k')}
                for k2, qo in qu.items():
                    x_, y_ = k2.split('=')
                    if qo > 50 or k2 in have: continue
                    if any(t_['q'] and t_.get('k') == k2 for t_ in Tk): continue
                    legs = [tri.get(f'{x_}-{y_}-{z}') for z in '123456' if z not in (x_, y_)] + [ex.get(f'{y_}-{x_}')]
                    legs2 = [tri.get(f'{y_}-{x_}-{z}') for z in '123456' if z not in (x_, y_)] + [ex.get(f'{x_}-{y_}')]
                    gg = 0
                    for L_ in (legs, legs2):
                        if None not in L_ and all(L_): gg = max(gg, qo * sum(1 / v for v in L_))
                    if gg >= 1.5: Tk.append(dict(q=1, g=1.49, o=qo, u=1, p=(wq[1] if wq and wq[0] == k2 else 0), k=k2, mix=1))
            if not Tk: continue
            Tk.sort(key=lambda t: -t['g'])
            if 'max5' not in off: Tk = Tk[:5]
            bg = max(t['g'] for t in Tk); low = any((not t['q']) and t['o'] <= 50 for t in Tk)
            lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
            for t in Tk:
                u = min(3, t['u'] + (1 if (lv >= 4 and 'lv45' not in off) else 0))
                M[mon][0] += 100 * u; M[mon][1] += t['p'] * u
    return M

import re as _re
CL = {}
for f_ in sorted(Path('official/fan').glob('fan*.txt')):
    yy, mm = int(f_.stem[3:5]), int(f_.stem[5:7]); st_ = f"{2000 + yy}0701" if mm == 4 else f"{2001 + yy}0101"
    for l in f_.read_text(encoding='utf-8', errors='ignore').splitlines():
        m = _re.match(r'^(\d{4})', l); g_ = _re.search(r'(A1|A2|B1|B2)[STHR]\d{6}[12]', l)
        if m and g_: CL.setdefault(m.group(1), []).append((st_, g_.group(1)))
def DEM(t, d):
    xs = [c for s_, c in sorted(CL.get(t or '', [])) if s_ <= d]
    return len(xs) >= 2 and xs[-2].startswith('A') and xs[-1].startswith('B')
ALL = run(set()); mons = sorted(ALL)
tc = sum(c for c, b in ALL.values()); tb = sum(b for c, b in ALL.values())
print(f"今の買い方: 利益{tb-tc:+,} 回収率{tb/tc*100:.1f}%")
for nm, V in (('No.8 券種混合の2連複（+50%以上・50倍まで）を100円で足す', {'mix'}), ('No.14 降級直後の選手が頭の2連単を+100円', {'demote'})):
    W = run(set(), frozenset(V)); wc = sum(c for c, b in W.values()); wb = sum(b for c, b in W.values())
    pu = sum(1 for m in mons if (W[m][1] - W[m][0]) > (ALL[m][1] - ALL[m][0]))
    print(f"{nm}: 買う額{wc-tc:+,} 利益の差{(wb-wc)-(tb-tc):+,} 回収率{wb/wc*100:.1f}%（{wb/wc*100-tb/tc*100:+.1f}） 利益が増えた月{pu}/{len(mons)}")
