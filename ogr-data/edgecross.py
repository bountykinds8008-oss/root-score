# edgemodel.py の計算を2つに分けて作り、互いに相手の期間を判定する（前半7/10〜9/30・後半10/1〜12/13）。結果は edge_cross.json
import json, re, datetime as dt, math
import numpy as np
from pathlib import Path
from collections import defaultdict
from scipy.optimize import minimize
import kfile
TRAIN_END = '20261031'
# 調子（直近30日の2連対率）・前づけ型・レース名
HK = defaultdict(list); MAEZUKE = defaultdict(lambda: [0, 0]); RNAME = {}
for f in sorted(Path('official/K').glob('K2[56]*.txt')):
    d = '20' + f.stem[1:]; j = None
    for l in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1)
        m = re.match(r'^\s{2,4}(\d{1,2})R\s+(\S.*?)\s+H(\d+)m', l)
        if m and j: RNAME[(d, j, int(m.group(1)))] = m.group(2)
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            HK[x['toban']].append((d, x['pos'].isdigit() and int(x['pos']) <= 2))
            if d < '20260701' and b in '456': a = MAEZUKE[x['toban']]; a[0] += 1; a[1] += x['course'] < int(b)
MZ = {t for t, (n, k) in MAEZUKE.items() if n >= 20 and k / n >= 0.3}
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=30)).strftime('%Y%m%d')
    xs = [v for dd, v in HK.get(t, []) if d0 <= dd < d]
    return sum(xs) / len(xs) if len(xs) >= 8 else None
STRONG = {'04', '07', '08', '09', '17', '21', '23', '24'}
NAMES = ['log見立て', '2号艇', '3号艇', '4号艇', '5号艇', '6号艇', 'A1', 'A2', 'B2', '全国勝率', '当地勝率', 'モーター2連率', '調子(30日2連対率)', '調子なし',
         '展示タイム差(秒,速いほど+)', '展示1位', 'チルト', '展示ST(速いほど+)', '展示F', '部品交換', '前づけ型',
         '1号艇×強い8場', '1号艇×1R', '1号艇×11・12R', '1号艇×準優', '1号艇×風5m以上', '1号艇×展示1位', '2〜6号艇×チルト+2以上']
RACES = []
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261213': continue
    bf = Path('before') / f.name
    BI = {(x['j'], int(x['r'])): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); B = r.get('b'); T = r.get('t') or {}; res = (r.get('res') or {}).get('2連単'); rn = int(r['r'])
        if not ex or len(ex) < 30 or not B or not res or not all(b in B for b in '123456'): continue
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
        pm = np.array([sum(v for k, v in q.items() if k[0] == b) for b in '123456'])
        bi = BI.get((r['j'], rn)) or {}; exv = bi.get('ex') or {}; tl = bi.get('tilt') or {}; st = bi.get('st') or {}; parts = bi.get('parts') or {}
        okex = len(exv) == 6 and all(exv.values()); mean = sum(exv.values()) / 6 if okex else 0
        best = min(exv, key=exv.get) if okex else None
        wind = bi.get('wind') or 0; jun = '準優' in RNAME.get((d, r['j'], rn), '')
        X = []
        for i, b in enumerate('123456'):
            x = B[b]; c = x['c']; fm = form(T.get(b), d)
            sv = st.get(b) or ''; sf = sv.startswith('F'); stv = float(sv.replace('F', '').replace('L', '') or 0) if re.match(r'^F?L?\.?\d', sv or '') else None
            row = [math.log(max(pm[i], 1e-4)), b == '2', b == '3', b == '4', b == '5', b == '6', c == 'A1', c == 'A2', c == 'B2',
                   x.get('gw') or 0, x.get('lw') or 0, (x.get('m2') or 0) / 10, (fm if fm is not None else 0.3) * 10, fm is None,
                   (mean - exv[b]) * 10 if okex else 0, best == b, tl.get(b) or 0, (0.15 - stv) * 10 if stv is not None and not sf else 0, sf, b in parts, T.get(b) in MZ,
                   b == '1' and r['j'] in STRONG, b == '1' and rn == 1, b == '1' and rn >= 11, b == '1' and jun, b == '1' and wind >= 5, b == '1' and best == '1',
                   b != '1' and (tl.get(b) or 0) >= 2]
            X.append([float(v) for v in row])
        RACES.append(dict(j=r['j'], r=rn, d=d, X=np.array(X), pm=pm, win='123456'.index(res[0][0]), ex=ex, q=q, res=res, tri=r.get('tri') or {}))
print('レース数', len(RACES), '学習', sum(r['d'] <= TRAIN_END for r in RACES), '確認', sum(r['d'] > TRAIN_END for r in RACES))

def fit(rs):
    X = np.stack([r['X'] for r in rs]); y = np.array([r['win'] for r in rs])
    mu = X.reshape(-1, X.shape[2]).mean(0); sd = X.reshape(-1, X.shape[2]).std(0) + 1e-9
    mu[:6] = 0; sd[:6] = 1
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
    return lambda r: (lambda s: np.exp(s - s.max()) / np.exp(s - s.max()).sum())(((r['X'] - mu) / sd) @ w)
A = [r for r in RACES if r['d'] < '20261001']; Bq = [r for r in RACES if r['d'] >= '20261001']
OUT = {}
for train, test in ((A, Bq), (Bq, A)):
    f = fit(train)
    for r in test:
        p = f(r); OUT[f"{r['d']}-{r['j']}-{r['r']}"] = [round(float(p[i] / r['pm'][i]), 4) for i in range(6)]
json.dump(OUT, open('edge_cross.json', 'w'))
print('書き出し', len(OUT))
