# 2・3コースの差し型・まくり型（style2.py）を今の買い方に入れたら（12/16）
# 型は判定する期間より前の決まり手で決める：A（2024/1/30〜2025/6）は 2021/11〜2023/12、B（2025/7〜2026/7/9）は 2021/11〜2025/6
# 使い方：python3 styletest.py <ogr-history を展開したフォルダ>
import json, re, datetime as dt, math, gzip, sys, io, contextlib
import numpy as np
from pathlib import Path
from collections import defaultdict
from scipy.optimize import minimize
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
with contextlib.redirect_stdout(io.StringIO()):
    import kfile, style23
    from oneboost import base, STRONG as STRONG_SET
#.read_text(encoding='utf-8'); src = src[src.index('STRONG = ['):src.index('RACES = []')]

H = Path(sys.argv[1])
PA = ('20240130', '20250630'); PB = ('20250701', '20260709')
KR = {}; HK = defaultdict(list); KW = []
def kim(path):
    out = {}; j = rn = None
    for l in path.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1); continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s', l)
        if m: rn = int(m.group(1)); continue
        if '着 艇 登番' in l and j and rn: out[(j, rn)] = l.split('ﾚｰｽﾀｲﾑ')[-1].strip()
    return out
for f in sorted((HERE / 'official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    try: rs = kfile.load(f)
    except Exception: continue
    km = kim(f)
    for r in rs:
        KR[(d, r['j'], r['r'])] = {b: x['toban'] for b, x in r['boats'].items()}
        k = km.get((r['j'], r['r']), '')
        for b, x in r['boats'].items():
            if x['pos'] == '01' and x['course'] in (2, 3):
                kk = 'まくり差し' if k.startswith('まくり差') else 'まくり' if k.startswith('まくり') else '差し' if k.startswith('差し') else 'その他'
                KW.append((d, x['toban'], x['course'], kk))
        for b, x in r['boats'].items(): HK[x['toban']].append((d, x['pos'].isdigit() and int(x['pos']) <= 2))
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=30)).strftime('%Y%m%d')
    xs = [v for dd, v in HK.get(t, []) if d0 <= dd < d]
    return sum(xs) / len(xs) if len(xs) >= 8 else None
DAYS = []; RACES = []
for f in sorted((H / 'raw').glob('*/*.json.gz')):
    d = f.name[:8]
    if not (PA[0] <= d <= PB[1]): continue
    bf = H / 'before' / d[:4] / f.name
    BL = json.load(gzip.open(bf))['races'] if bf.exists() else []
    BI = {(x['j'], int(x['r'])): x for x in BL}
    races = json.load(gzip.open(f))['races']; DAYS.append((d, races, BI))
def run(V=frozenset()):
    M = defaultdict(lambda: [0, 0])
    for day, races, BI in DAYS:
        per = 'A' if day <= PA[1] else 'B'; key = per + ' ' + day[:6]; TY = TYP[per]
        for r in races:
            if not r.get('b') or not r.get('ex') or not r.get('res'): continue
            ex, tri, qu, B, rs = r['ex'], r['tri'], r.get('qu') or {}, r['b'], r['res']
            if not all(x in B for x in '123456'): continue
            T = KR.get((day, r['j'], int(r['r']))) or {}
            bi = BI.get((r['j'], int(r['r']))) or {}; exv = bi.get('ex') or {}; best = min(exv, key=exv.get) if len(exv) == 6 else None
            rough = (bi.get('wind') or 0) >= 5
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
                sty = TY.get((T.get(a), int(a))) if a in '23' else None
                ok1 = 'sashi1' in V and bb == '1' and sty == '差し型'
                if g < 1.5 or g >= 3 or a == '6' or (bb == '1' and not ok1) or B[a]['c'] == 'B2': continue
                gx.add(frozenset((a, bb)))
                if Q.get(frozenset((a, bb)), (0,))[0] >= 1.5: continue
                if style23.typ(T.get(a), int(a)) == '1着型': continue
                if 'makuri1' in V and sty == 'まくり型' and bb == '1': continue
                u = base(B, a, bb, g, eo)
                if a == '1' and (r['j'] in STRONG_SET or best == '1'): u = min(3, u + 1)
                if rough: u = min(3, u + 1)
                if B[bb]['c'] in ('A1', 'A2'): u = min(3, u + 1)
                if 'makuri+' in V and sty == 'まくり型' and bb != '1': u = min(3, u + 1)
                Tk.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0)))
            for fs, (g, qo, k) in Q.items():
                if qo > 150 or '1' not in fs or g < 1.5 or fs in gx: continue
                u = 2 if g >= 2 else 1
                if rough: u = min(3, u + 1)
                Tk.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0)))
            if not Tk: continue
            Tk.sort(key=lambda t: -t['g']); Tk = Tk[:5]
            bg = max(t['g'] for t in Tk); low = any((not t['q']) and t['o'] <= 50 for t in Tk)
            lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
            for t in Tk:
                u = min(3, t['u'] + (1 if lv >= 4 else 0)); M[key][0] += 100 * u; M[key][1] += t['p'] * u
    return M
def types(d1):
    W = defaultdict(lambda: defaultdict(int))
    for d, t, c, kk in KW:
        if d <= d1: W[(t, c)][kk] += 1
    out = {}
    for (t, c), a in W.items():
        n = sum(a.values())
        if n < 5: continue
        sa = a['差し'] + (a['まくり差し'] if c == 3 else 0); ma = a['まくり'] + (a['まくり差し'] if c == 2 else 0)
        out[(t, c)] = '差し型' if sa / n >= 0.8 else 'まくり型' if ma / n >= 0.6 else 'どちらも'
    return out
TYP = {'A': types('20231231'), 'B': types('20250630')}
ALL = run(); mons = sorted(ALL)
def tot(M, p): return sum(v[0] for k, v in M.items() if k[0] == p), sum(v[1] for k, v in M.items() if k[0] == p)
for p in 'AB': c, b = tot(ALL, p); print(f'今の買い方 {p}: 買い{c:,} 利益{b-c:+,} 回収率{b/c*100:.1f}%')
for nm, V in (('差し型の頭なら X-1 も買う（2着1号艇の除外を外す）', {'sashi1'}), ('まくり型の頭で 1号艇以外の2着を+100円', {'makuri+'}), ('両方', {'sashi1', 'makuri+'})):
    W = run(frozenset(V)); out = []
    for p in 'AB':
        c, b = tot(ALL, p); wc, wb = tot(W, p); ms = [m for m in mons if m[0] == p]
        pu = sum(1 for m in ms if (W[m][1] - W[m][0]) > (ALL[m][1] - ALL[m][0]))
        out.append(f'{p}: 利益の差{(wb-wc)-(b-c):+,} 回収率{wb/wc*100:.1f}%（{wb/wc*100-b/c*100:+.1f}） 買う額{wc-c:+,} 利益が増えた月{pu}/{len(ms)}')
    print(nm, '｜', ' ／ '.join(out))
