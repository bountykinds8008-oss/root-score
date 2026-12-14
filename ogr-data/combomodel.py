# 2連単の目ごとに、オッズの見立てを今日・昨日の案（全部）で少しずつ直す計算（12/15 Takuさんの案）
# 前半（7/10〜9/30）と後半（10/1〜12/13）で別々に作り、互いに相手の期間を判定して combo_cross.json に書く（リポジトリには入れない）
import json, re, datetime as dt, math
import numpy as np
from pathlib import Path
from collections import defaultdict
from scipy.optimize import minimize
import kfile
# ---- 公式成績から：調子・節・今節・後半伸び・前づけ型・レース名・大会名
HK = defaultdict(list); MAE = defaultdict(lambda: [0, 0]); RNAME = {}; TITLE = {}
RUNS = defaultdict(list); prev = {}
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]; L = f.read_text(encoding='utf-8').splitlines(); j = None; titles = {}
    for i, l in enumerate(L):
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1)
        if '競走成績' in l and '＊＊＊' in l and j: titles[j] = TITLE[f'{d}-{j}'] = L[i + 2].strip().replace('　', '')
        m = re.match(r'^\s{2,4}(\d{1,2})R\s+(\S.*?)\s+H(\d+)m', l)
        if m and j: RNAME[(d, j, int(m.group(1)))] = m.group(2)
    try: rs = kfile.load(f)
    except Exception: continue
    seen = {}
    for r in rs:
        j = r['j']
        if j not in seen:
            p = prev.get(j); t = titles.get(j, ''); dd = dt.datetime.strptime(d, '%Y%m%d')
            if p and p[1] == t and (dd - dt.datetime.strptime(p[0], '%Y%m%d')).days == 1: sid, day = p[2], p[3] + 1
            else: sid, day = f'{j}-{d}', 1
            prev[j] = (d, t, sid, day); seen[j] = (sid, day)
        sid, day = seen[j]
        for b, x in r['boats'].items():
            t2 = x['pos'].isdigit() and int(x['pos']) <= 2
            HK[x['toban']].append((d, t2)); RUNS[x['toban']].append((d, j, r['r'], sid, day, t2))
            if d < '20260701' and b in '456': a = MAE[x['toban']]; a[0] += 1; a[1] += x['course'] < int(b)
MZ = {t for t, (n, k) in MAE.items() if n >= 20 and k / n >= 0.3}
for t in RUNS: RUNS[t].sort()
IDX = {t: {(d, j, r): i for i, (d, j, r, *_x) in enumerate(xs)} for t, xs in RUNS.items()}
grow = {}
for t, xs in RUNS.items():
    S = defaultdict(lambda: [[0, 0], [0, 0]])
    for d, j, r, sid, day, t2 in xs:
        if d >= '20260701': continue
        h = S[sid][0 if day <= 2 else 1]; h[0] += 1; h[1] += t2
    e = [v for v in S.values() if v[0][0] >= 2 and v[1][0] >= 3]
    if len(e) >= 10: grow[t] = sum(v[1][1] for v in e) / sum(v[1][0] for v in e) - sum(v[0][1] for v in e) / sum(v[0][0] for v in e)
gv = sorted(grow.values()); GHI = gv[int(len(gv) * 0.8)]; GLO = gv[int(len(gv) * 0.2)]
SEX = {}
for f in sorted(Path('official/fan').glob('fan*.txt')):
    for l in f.read_text(encoding='utf-8', errors='ignore').splitlines():
        m = re.match(r'^(\d{4})', l); g = re.search(r'(A1|A2|B1|B2)[STHR]\d{6}([12])', l)
        if m and g: SEX[m.group(1)] = g.group(2)
def grade(t):
    if re.search('オーシャンカップ|ボートレースメモリアル|ボートレースダービー|チャレンジカップ|グランプリ|グランドチャンピオン|オールスター|ボートレースクラシック', t) and 'ＢＴＳ' not in t: return 'SG'
    if re.search(r'ダイヤモンドカップ|高松宮記念|ヤングダービー|レディースチャンピオン|クイーンズクライマックス|マスターズチャンピオン|地区選手権|ＢＢＣ|開設[６７][０-９]周年', t) and not re.match('ＢＴＳ|オラレ|ボートピア|ＭＮＢＲ|Ｍｏｏ|松茂|第１２回太田', t): return 'G1'
    return '一般'
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=30)).strftime('%Y%m%d')
    xs = [v for dd, v in HK.get(t, []) if d0 <= dd < d]
    return sum(xs) / len(xs) if len(xs) >= 8 else None
STRONG = {'04', '07', '08', '09', '17', '21', '23', '24'}
COMBOS = [f'{a}-{b}' for a in '123456' for b in '123456' if a != b]
HN = ['A1', 'A2', 'B2', '全国勝率', '当地勝率', 'モーター', '調子', '調子なし', '展示差', '展示1位', 'チルト', '展示ST', '展示F', '部品交換', '前づけ型',
      '今節−全国2連率', '今節あり', '後半伸び型', '後半失速型', '人気先行A級', '調子A級並みB1', '低調機で展示1・2位']
SN = ['A1', 'A2', 'B2', '全国勝率', 'モーター', '調子', '展示差', '展示1位', 'チルト', '人気先行A級']
RN = ['頭1×強い8場', '頭1×1R', '頭1×11・12R', '頭1×準優', '頭1×風5m', '頭1×SG・G1', '頭1×女子戦', '頭1×展示1位', '頭1×B1', '頭1×2〜4R',
      '前づけ型がいるときのカド−外隣(3-4,4-3,4-5,5-4)', 'チルト+2の艇がいて1とチルト艇が2着までにいない', '準優の頭2〜6', '女子戦の頭2〜6']
NAMES = ['log見立て'] + [f'頭{l}号艇' for l in '23456'] + [f'2着{l}号艇' for l in '23456'] + ['頭' + n for n in HN] + ['2着' + n for n in SN] + RN
RACES = []
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261213': continue
    bf = Path('before') / f.name
    BI = {(x['j'], int(x['r'])): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    for r in json.loads(f.read_text())['races']:
        ex = r.get('ex'); B = r.get('b'); T = r.get('t') or {}; res = (r.get('res') or {}).get('2連単'); rn = int(r['r'])
        if not ex or not all(ex.get(k) for k in COMBOS) or not B or not res or not all(b in B for b in '123456'): continue
        q = np.array([1 / ex[k] for k in COMBOS]); q /= q.sum()
        bi = BI.get((r['j'], rn)) or {}; exv = bi.get('ex') or {}; tl = bi.get('tilt') or {}; st = bi.get('st') or {}; parts = bi.get('parts') or {}
        okex = len(exv) == 6 and all(exv.values()); mean = sum(exv.values()) / 6 if okex else 0
        rank = {b: sorted(exv.values()).index(v) + 1 for b, v in exv.items()} if okex else {}
        wind = bi.get('wind') or 0; jun = '準優' in RNAME.get((d, r['j'], rn), ''); gr = grade(TITLE.get(f"{d}-{r['j']}", ''))
        fem = len(T) == 6 and all(SEX.get(t) == '2' for t in T.values())
        tup = [b for b in '23456' if (tl.get(b) or 0) >= 2]; mzin = any(T.get(b) in MZ for b in '456')
        H = {}; S = {}
        for b in '123456':
            x = B[b]; c = x['c']; t = T.get(b); fm = form(t, d); m2 = x.get('m2') or 0
            sv = st.get(b) or ''; sf = sv.startswith('F'); stv = float(sv.replace('F', '').replace('L', '')) if re.match(r'^F?L?\.\d\d$', sv) else None
            i = IDX.get(t, {}).get((d, r['j'], rn)); cur = None; nb = 0
            if i is not None:
                me = RUNS[t][i]; bef = [z for z in RUNS[t][:i] if z[3] == me[3]]; nb = len(bef); day = me[4]
                if nb >= 3: cur = sum(z[5] for z in bef) / nb
            else: day = 0
            g2 = (x.get('g2') or 0) / 100; badA = b != '1' and c in ('A1', 'A2') and 0 < m2 < 30
            H[b] = [c == 'A1', c == 'A2', c == 'B2', x.get('gw') or 0, x.get('lw') or 0, m2 / 10, (fm if fm is not None else 0.3) * 10, fm is None,
                    (mean - exv[b]) * 10 if okex else 0, rank.get(b) == 1, tl.get(b) or 0, (0.15 - stv) * 10 if stv is not None and not sf else 0, sf, b in parts, t in MZ,
                    (cur - g2) * 10 if cur is not None else 0, cur is not None, day >= 3 and grow.get(t, 0) >= GHI, day >= 3 and t in grow and grow[t] <= GLO,
                    badA, c == 'B1' and fm is not None and fm >= 0.45, 0 < m2 < 30 and rank.get(b, 9) <= 2]
            S[b] = [c == 'A1', c == 'A2', c == 'B2', x.get('gw') or 0, m2 / 10, (fm if fm is not None else 0.3) * 10, (mean - exv[b]) * 10 if okex else 0, rank.get(b) == 1, tl.get(b) or 0, badA]
        X = []
        for k in COMBOS:
            a, b = k.split('-')
            row = [0.0] + [a == l for l in '23456'] + [b == l for l in '23456'] + H[a] + S[b] + [
                a == '1' and r['j'] in STRONG, a == '1' and rn == 1, a == '1' and rn >= 11, a == '1' and jun, a == '1' and wind >= 5, a == '1' and gr in ('SG', 'G1'),
                a == '1' and fem, a == '1' and rank.get('1') == 1, a == '1' and B['1']['c'] == 'B1', a == '1' and 2 <= rn <= 4,
                mzin and {a, b} in ({'3', '4'}, {'4', '5'}), bool(tup) and a not in tup and b not in tup and a != '1' and b != '1', a != '1' and jun, a != '1' and fem]
            X.append([float(v) for v in row])
        X = np.array(X); X[:, 0] = np.log(q)
        RACES.append(dict(key=f"{d}-{r['j']}-{rn}", d=d, X=X, q=q, win=COMBOS.index(res[0])))
print('レース数', len(RACES), '要素数', len(NAMES))
def fit(rs, show=False):
    X = np.stack([r['X'] for r in rs]); y = np.array([r['win'] for r in rs])
    F = X.reshape(-1, X.shape[2]); mu = F.mean(0); sd = F.std(0) + 1e-9; mu[:11] = 0; sd[:11] = 1
    Zx = (X - mu) / sd; lam = 3.0
    def nll(w):
        s = Zx @ w; s = s - s.max(1, keepdims=True); lp = s - np.log(np.exp(s).sum(1, keepdims=True))
        return -lp[np.arange(len(y)), y].sum() + lam * np.sum(w[1:] ** 2)
    def grad(w):
        s = Zx @ w; s = s - s.max(1, keepdims=True); p = np.exp(s); p /= p.sum(1, keepdims=True)
        Y = np.zeros_like(p); Y[np.arange(len(y)), y] = 1
        g = np.einsum('rk,rkf->f', p - Y, Zx); g[1:] += 2 * lam * w[1:]; return g
    w0 = np.zeros(Zx.shape[2]); w0[0] = 1
    w = minimize(nll, w0, jac=grad, method='L-BFGS-B', options={'maxiter': 500}).x
    if show:
        for n, v in sorted(zip(NAMES, w), key=lambda t: -abs(t[1]))[:25]: print(f'  {n}: {v:+.3f}')
    def pred(r):
        s = ((r['X'] - mu) / sd) @ w; s -= s.max(); p = np.exp(s); return p / p.sum()
    return pred
A = [r for r in RACES if r['d'] < '20261001']; Bq = [r for r in RACES if r['d'] >= '20261001']
OUT = {}
for nm, train, test in (('前半で作って後半を判定', A, Bq), ('後半で作って前半を判定', Bq, A)):
    print('==', nm, '（大きい係数）'); f = fit(train, show=True)
    l0 = np.mean([math.log(r['q'][r['win']]) for r in test]); l1 = 0; C = defaultdict(lambda: [0, 0.0, 0])
    for r in test:
        p = f(r); l1 += math.log(p[r['win']]); ratio = p / r['q']; OUT[r['key']] = {k: round(float(v), 3) for k, v in zip(COMBOS, ratio)}
        for i, e in enumerate(ratio):
            kk = '1:0.8未満' if e < 0.8 else '2:0.8〜0.9' if e < 0.9 else '3:0.9〜1.1' if e < 1.1 else '4:1.1〜1.25' if e < 1.25 else '5:1.25以上'
            a = C[kk]; a[0] += 1; a[1] += r['q'][i]; a[2] += r['win'] == i
    print(f'  判定した期間の1レースあたり対数尤度 見立てのまま {l0:.4f} → 計算 {l1/len(test):.4f}')
    for kk in sorted(C): n, pq, w_ = C[kk]; print(f'  直し{kk}: {n}目 見立て{pq:.0f}本→実際{w_}本（{w_/pq:.2f}倍）')
json.dump(OUT, open('combo_cross.json', 'w'))
print('書き出し', len(OUT))
