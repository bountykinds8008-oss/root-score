# v10.9（12/16）：年齢を足した版。アプリが読む racers/edge_age.json を作る。元は appmodel2.py（アプリが読む edge.json を 2024/1/30〜2026/7/9（ogr-history、締切オッズ）で作り直す（12/16、Takuさん「今入れる」）
# 要素はアプリ（odds.js の edgeRatios）と同じ26個（appmodel.py の feats をそのまま使う）
# A（〜2025/6）・B（2025/7〜）で互いに判定し、今の買い方（最大300円）で「頭の直しが cut 未満の2連単を外す」を確かめてから、全期間で係数を作って書く
# 使い方：python3 appmodel3.py <ogr-history を展開したフォルダ> [cut=0.85]
import json, re, datetime as dt, math, gzip, sys, io, contextlib
import numpy as np
from pathlib import Path
from collections import defaultdict
from scipy.optimize import minimize
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
with contextlib.redirect_stdout(io.StringIO()):
    import kfile, style23
    from oneboost import base, STRONG as STRONG_SET
src = (HERE / 'appmodel.py').read_text(encoding='utf-8'); src = src[src.index('STRONG = ['):src.index('RACES = []')]
ns = {'np': np, 'math': math, 're': re}; exec(src, ns); feats0 = ns['feats']; NAMES = ns['NAMES']
from agefeat import AGE_NAMES, births, age_at, age_feats
BIRTH = births(); NAMES = NAMES + AGE_NAMES
def feats(pm, B, form_of, exv, tl, st, parts, wind, jcd, rn, tob=None, d=None):
    X = feats0(pm, B, form_of, exv, tl, st, parts, wind, jcd, rn)
    A = [[float(v) for v in age_feats(b, B[b]['c'], age_at(BIRTH.get((tob or {}).get(b) or ''), d))] for b in '123456']
    return np.hstack([X, np.array(A)])
H = Path(sys.argv[1]); CUT = float(sys.argv[2]) if len(sys.argv) > 2 else 0.85
PA = ('20240130', '20250630'); PB = ('20250701', '20260709')
KR = {}; HK = defaultdict(list)
for f in sorted((HERE / 'official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        KR[(d, r['j'], r['r'])] = {b: x['toban'] for b, x in r['boats'].items()}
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
    per = 'A' if d <= PA[1] else 'B'
    for r in races:
        ex = r.get('ex'); B = r.get('b'); res = (r.get('res') or {}).get('2連単'); rn = int(r['r'])
        if not ex or len([v for v in ex.values() if v]) < 30 or not B or not res or not all(b in B for b in '123456'): continue
        T = KR.get((d, r['j'], rn)) or {}
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
        pm = np.array([sum(v for k, v in q.items() if k[0] == b) / s for b in '123456'])
        bi = BI.get((r['j'], rn)) or {}
        X = feats(pm, B, lambda b: form(T.get(b), d), bi.get('ex') or {}, bi.get('tilt') or {}, bi.get('st') or {}, bi.get('parts') or {}, bi.get('wind'), r['j'], rn, T, d)
        RACES.append(dict(d=d, j=r['j'], r=rn, per=per, X=X, pm=pm, win='123456'.index(res[0][0])))
print('レース', len(RACES))
def fit(rs):
    X = np.stack([r['X'] for r in rs]); y = np.array([r['win'] for r in rs])
    F = X.reshape(-1, X.shape[2]); mu = F.mean(0); sd = F.std(0) + 1e-9; mu[:6] = 0; sd[:6] = 1
    Zx = (X - mu) / sd
    def f(w):
        s = Zx @ w; s = s - s.max(1, keepdims=True); lp = s - np.log(np.exp(s).sum(1, keepdims=True))
        p = np.exp(lp); Y = np.zeros_like(p); Y[np.arange(len(y)), y] = 1
        g = np.einsum('rk,rkf->f', p - Y, Zx); g[1:] += 2 * w[1:]
        return -lp[np.arange(len(y)), y].sum() + np.sum(w[1:] ** 2), g
    w0 = np.zeros(Zx.shape[2]); w0[0] = 1
    return minimize(f, w0, jac=True, method='L-BFGS-B').x, mu, sd
def probs(r, M):
    w, mu, sd = M; s = ((r['X'] - mu) / sd) @ w; s -= s.max(); p = np.exp(s); return p / p.sum()
RATIO = {}
for tr, te in (('A', 'B'), ('B', 'A')):
    M = fit([r for r in RACES if r['per'] == tr]); T = [r for r in RACES if r['per'] == te]
    l0 = np.mean([math.log(r['pm'][r['win']]) for r in T]); l1 = np.mean([math.log(probs(r, M)[r['win']]) for r in T])
    print(f'{tr}で作って{te}を判定 対数尤度 見立て{l0:.4f} → {l1:.4f}（{l1-l0:+.4f}）')
    for r in T: RATIO[(r['d'], r['j'], r['r'])] = probs(r, M) / r['pm']
def run(cut=0.0):
    M = defaultdict(lambda: [0, 0])
    for day, races, BI in DAYS:
        key = ('A' if day <= PA[1] else 'B') + ' ' + day[:6]
        for r in races:
            if not r.get('b') or not r.get('ex') or not r.get('res'): continue
            ex, tri, qu, B, rs = r['ex'], r['tri'], r.get('qu') or {}, r['b'], r['res']
            if not all(x in B for x in '123456'): continue
            T = KR.get((day, r['j'], int(r['r']))) or {}; E = RATIO.get((day, r['j'], int(r['r'])))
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
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                gx.add(frozenset((a, bb)))
                if Q.get(frozenset((a, bb)), (0,))[0] >= 1.5: continue
                if style23.typ(T.get(a), int(a)) == '1着型': continue
                if cut and E is not None and E[int(a) - 1] < cut: continue
                u = base(B, a, bb, g, eo)
                if a == '1' and (r['j'] in STRONG_SET or best == '1'): u = min(3, u + 1)
                if rough: u = min(3, u + 1)
                if B[bb]['c'] in ('A1', 'A2'): u = min(3, u + 1)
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
ALL = run(); mons = sorted(ALL)
def tot(M, p): return sum(v[0] for k, v in M.items() if k[0] == p), sum(v[1] for k, v in M.items() if k[0] == p)
for p in 'AB': c, b = tot(ALL, p); print(f'今の買い方 {p}: 買い{c:,} 利益{b-c:+,} 回収率{b/c*100:.1f}%')
for cut in (0.80, 0.85, 0.90):
    W = run(cut); out = []
    for p in 'AB':
        c, b = tot(ALL, p); wc, wb = tot(W, p); ms = [m for m in mons if m[0] == p]
        pu = sum(1 for m in ms if (W[m][1] - W[m][0]) > (ALL[m][1] - ALL[m][0]))
        out.append(f'{p}: 利益の差{(wb-wc)-(b-c):+,} 回収率{wb/wc*100:.1f}%（{wb/wc*100-b/c*100:+.1f}） 利益が増えた月{pu}/{len(ms)}')
    print(f'頭<{cut} を外す ｜ ' + ' ／ '.join(out))
w, mu, sd = fit(RACES)
(HERE / 'racers' / 'edge_age.json').write_text(json.dumps({'_updated': '20261216', 'age': 1, '_note': f'頭の見立ての直し・年齢入り（appmodel3.py、v10.9、2024/1/30〜2026/7/9 の締切オッズ {len(RACES):,}R で作成）。直し＝計算の1着確率÷オッズの見立て。{CUT:.2f}未満の頭の2連単は買わない（12/16 再開）',
    'names': NAMES, 'w': [round(float(v), 6) for v in w], 'mu': [round(float(v), 6) for v in mu], 'sd': [round(float(v), 6) for v in sd], 'cut': CUT}, ensure_ascii=False, indent=0), encoding='utf-8')
for n, v in sorted(zip(NAMES, w), key=lambda t: -abs(t[1])): print(f'  {n}: {v:+.3f}')
smp = []
for r in RACES[100:103]:
    p = probs(r, (w, mu, sd)); smp.append({'X': r['X'].tolist(), 'ratio': (p / r['pm']).tolist()})
json.dump(smp, open(H / 'edge_sample.json', 'w'))
