# アプリ（odds.js）で買う時点に取れる情報だけで作る「頭の見立ての直し」計算（12/15）
# 出力：edge_cross_app.json（前半・後半で互いに判定した試験用）と racers/edge.json（全期間で作った係数。アプリが読む）
import json, re, datetime as dt, math
import numpy as np
from pathlib import Path
from collections import defaultdict
from scipy.optimize import minimize
import kfile
HK = defaultdict(list)
for f in sorted(Path('official/K').glob('K2[56]*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items(): HK[x['toban']].append((d, x['pos'].isdigit() and int(x['pos']) <= 2))
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=30)).strftime('%Y%m%d')
    xs = [v for dd, v in HK.get(t, []) if d0 <= dd < d]
    return sum(xs) / len(xs) if len(xs) >= 8 else None
STRONG = ['04', '07', '08', '09', '17', '21', '23', '24']
NAMES = ['log見立て', '2号艇', '3号艇', '4号艇', '5号艇', '6号艇', 'A1', 'A2', 'B2', '全国勝率', '当地勝率', 'モーター2連率/10', '調子×10', '調子なし',
         '展示差×10', '展示1位', 'チルト', '展示ST', '展示F', '部品交換', '1号艇×強い8場', '1号艇×1R', '1号艇×11・12R', '1号艇×風5m以上', '1号艇×展示1位', '2〜6号艇×チルト+2以上']
def feats(pm, B, form_of, exv, tl, st, parts, wind, jcd, rn):
    okex = len(exv) == 6 and all(exv.values()); mean = sum(exv.values()) / 6 if okex else 0
    best = min(exv, key=exv.get) if okex else None
    X = []
    for i, b in enumerate('123456'):
        x = B[b]; c = x['c']; fm = form_of(b)
        sv = st.get(b) or ''; sf = sv.startswith('F'); m = re.match(r'^F?L?(\.\d+|\d\.\d+)$', sv); stv = float(m.group(1)) if m else None
        X.append([math.log(max(pm[i], 1e-4)), b == '2', b == '3', b == '4', b == '5', b == '6', c == 'A1', c == 'A2', c == 'B2',
                  x.get('gw') or 0, x.get('lw') or 0, (x.get('m2') or 0) / 10, (fm if fm is not None else 0.3) * 10, fm is None,
                  (mean - exv[b]) * 10 if okex else 0, best == b, tl.get(b) or 0, (0.15 - stv) * 10 if stv is not None and not sf else 0, sf, bool(parts.get(b)),
                  b == '1' and jcd in STRONG, b == '1' and rn == 1, b == '1' and rn >= 11, b == '1' and (wind or 0) >= 5, b == '1' and best == '1', b != '1' and (tl.get(b) or 0) >= 2])
    return np.array(X, dtype=float)
RACES = []
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261213': continue
    bf = Path('before') / f.name
    BI = {(x['j'], int(x['r'])): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); B = r.get('b'); T = r.get('t') or {}; res = (r.get('res') or {}).get('2連単'); rn = int(r['r'])
        if not ex or len(ex) < 30 or not B or not res or not all(b in B for b in '123456'): continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
        pm = np.array([sum(v for k, v in q.items() if k[0] == b) / s for b in '123456'])
        bi = BI.get((r['j'], rn)) or {}
        X = feats(pm, B, lambda b: form(T.get(b), d), bi.get('ex') or {}, bi.get('tilt') or {}, bi.get('st') or {}, bi.get('parts') or {}, bi.get('wind'), r['j'], rn)
        RACES.append(dict(key=f"{d}-{r['j']}-{rn}", d=d, X=X, pm=pm, win='123456'.index(res[0][0])))
print('レース数', len(RACES))
def fit(rs):
    X = np.stack([r['X'] for r in rs]); y = np.array([r['win'] for r in rs])
    F = X.reshape(-1, X.shape[2]); mu = F.mean(0); sd = F.std(0) + 1e-9; mu[:6] = 0; sd[:6] = 1
    Zx = (X - mu) / sd
    def nll(w):
        s = Zx @ w; s = s - s.max(1, keepdims=True); lp = s - np.log(np.exp(s).sum(1, keepdims=True))
        return -lp[np.arange(len(y)), y].sum() + np.sum(w[1:] ** 2)
    def grad(w):
        s = Zx @ w; s = s - s.max(1, keepdims=True); p = np.exp(s); p /= p.sum(1, keepdims=True)
        Y = np.zeros_like(p); Y[np.arange(len(y)), y] = 1
        g = np.einsum('rk,rkf->f', p - Y, Zx); g[1:] += 2 * w[1:]; return g
    w0 = np.zeros(Zx.shape[2]); w0[0] = 1
    w = minimize(nll, w0, jac=grad, method='L-BFGS-B').x
    return w, mu, sd
def ratio(r, w, mu, sd):
    s = ((r['X'] - mu) / sd) @ w; s -= s.max(); p = np.exp(s); p /= p.sum(); return p / r['pm']
A = [r for r in RACES if r['d'] < '20261001']; Bq = [r for r in RACES if r['d'] >= '20261001']
OUT = {}
for tr, te in ((A, Bq), (Bq, A)):
    w, mu, sd = fit(tr)
    for r in te: OUT[r['key']] = [round(float(v), 4) for v in ratio(r, w, mu, sd)]
json.dump(OUT, open('edge_cross_app.json', 'w'))
w, mu, sd = fit(RACES)
Path('racers/edge.json').write_text(json.dumps({'_updated': '20261215', '_note': '頭の見立ての直し（appmodel.py、7/10〜12/13の締切オッズで作成）。直し＝計算の1着確率÷オッズの見立て。0.90未満の頭の2連単は買わない',
    'names': NAMES, 'w': [round(float(v), 6) for v in w], 'mu': [round(float(v), 6) for v in mu], 'sd': [round(float(v), 6) for v in sd], 'cut': 0.90}, ensure_ascii=False, indent=0), encoding='utf-8')
for n, v in sorted(zip(NAMES, w), key=lambda t: -abs(t[1])): print(f'  {n}: {v:+.3f}')
# JSとの照合用に3レース分の入力と答えを書く
smp = []
for r in RACES[100:103]: smp.append({'key': r['key'], 'X': r['X'].tolist(), 'pm': r['pm'].tolist(), 'ratio': ratio(r, w, mu, sd).tolist()})
json.dump(smp, open('/tmp/claude-0/edge_sample.json', 'w'))
