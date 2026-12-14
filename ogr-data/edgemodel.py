# 小さい効き目をまとめて積み上げる計算（12/15 Takuさんの案）
# オッズの見立て（締切2連単から出した1着確率）を出発点に、展示・モーター・級・調子・チルト・場・番組などで少しずつ直す条件付きロジット
# 前の期間で係数を決め、後の期間で当たるか・プラスになるかを確かめる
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
        RACES.append(dict(d=d, X=np.array(X), pm=pm, win='123456'.index(res[0][0]), ex=ex, q=q, res=res, tri=r.get('tri') or {}))
print('レース数', len(RACES), '学習', sum(r['d'] <= TRAIN_END for r in RACES), '確認', sum(r['d'] > TRAIN_END for r in RACES))
tr = [r for r in RACES if r['d'] <= TRAIN_END]; te = [r for r in RACES if r['d'] > TRAIN_END]
Xtr = np.stack([r['X'] for r in tr]); ytr = np.array([r['win'] for r in tr])
mu = Xtr.reshape(-1, Xtr.shape[2]).mean(0); sd = Xtr.reshape(-1, Xtr.shape[2]).std(0) + 1e-9
mu[0] = 0; sd[0] = 1
for i in range(1, 6): mu[i] = 0; sd[i] = 1   # 枠のダミーはそのまま
def Z(X): return (X - mu) / sd
Ztr = Z(Xtr)
def nll(w):
    s = Ztr @ w; s = s - s.max(1, keepdims=True); lp = s - np.log(np.exp(s).sum(1, keepdims=True))
    reg = 0.5 * 2.0 * np.sum(w[1:] ** 2)
    return -lp[np.arange(len(ytr)), ytr].sum() + reg
def grad(w):
    s = Ztr @ w; s = s - s.max(1, keepdims=True); p = np.exp(s); p /= p.sum(1, keepdims=True)
    Y = np.zeros_like(p); Y[np.arange(len(ytr)), ytr] = 1
    g = np.einsum('rk,rkf->f', p - Y, Ztr); g[1:] += 2.0 * w[1:]; return g
w0 = np.zeros(Ztr.shape[2]); w0[0] = 1
w = minimize(nll, w0, jac=grad, method='L-BFGS-B').x
print('係数（標準化後。log見立て以外は＋なら見立てより来る方向）')
for n, v in sorted(zip(NAMES, w), key=lambda t: -abs(t[1])): print(f'  {n}: {v:+.3f}')
def probs(r):
    s = Z(r['X']) @ w; s -= s.max(); p = np.exp(s); return p / p.sum()
def ll(rs, f): return np.mean([math.log(f(r)[r['win']]) for r in rs])
for nm, rs in (('学習期間', tr), ('確認期間', te)):
    print(f'{nm}：1レースあたり対数尤度 見立てのまま {ll(rs, lambda r: r["pm"]):.4f} → まとめた計算 {ll(rs, probs):.4f}')
# 確認期間：まとめた計算が「見立てより来る」と言った艇は本当に来たか
B = defaultdict(lambda: [0, 0.0, 0])
for r in te:
    p = probs(r)
    for i in range(6):
        e = p[i] / r['pm'][i]; k = '1:0.8未満' if e < 0.8 else '2:0.8〜0.95' if e < 0.95 else '3:0.95〜1.05' if e < 1.05 else '4:1.05〜1.2' if e < 1.2 else '5:1.2以上'
        a = B[k]; a[0] += 1; a[1] += r['pm'][i]; a[2] += r['win'] == i
print('確認期間：計算の直し幅ごとの 実際の1着÷見立て')
for k in sorted(B): n, pm, w_ = B[k]; print(f'  直し{k}: {n}艇 見立て{pm:.0f}本→実際{w_}本（{w_/pm:.2f}倍）')
# 確認期間：2連単を「直した確率×オッズ」が高い目だけ買ったら（締切オッズ、100円均一）
for t in (1.0, 1.1, 1.2, 1.3):
    M = defaultdict(lambda: [0, 0])
    for r in te:
        p = probs(r); adj = {}
        for k, v in r['q'].items():
            i = int(k[0]) - 1; adj[k] = v * p[i] / r['pm'][i]
        s = sum(adj.values())
        for k, v in adj.items():
            o = r['ex'][k]
            if o > 150: continue
            if v / s * o * 0.75 / (1 / sum(1 / x for x in r['ex'].values()) * 0 + 1) >= t * 1.0 and v / s * o >= t:
                m = r['d'][4:6]; M[m][0] += 100; M[m][1] += r['res'][1] if r['res'][0] == k else 0
    c = sum(a[0] for a in M.values()); b = sum(a[1] for a in M.values())
    print(f'確認期間：直した確率×オッズ≥{t}の2連単（150倍まで）: {c//100}点 回収{b/max(c,1)*100:.0f}% ' + ' '.join(f'{m}月{a[1]/a[0]*100:.0f}%' for m, a in sorted(M.items())))
# 今の買い方の候補（ズレ+50%以上の2連単）を、計算で上下に分けたら
for nm, rs in (('学習期間', tr), ('確認期間', te)):
    H = defaultdict(lambda: [0, 0])
    for r in rs:
        p = probs(r)
        for k, o in r['ex'].items():
            a_, c_ = k.split('-'); legs = [r['tri'].get(f'{a_}-{c_}-{z}') for z in '123456' if z not in (a_, c_)]
            if None in legs or o > 150 or a_ == '6' or c_ == '1': continue
            g = o * sum(1 / v for v in legs)
            if not 1.5 <= g < 3: continue
            e = p[int(a_) - 1] / r['pm'][int(a_) - 1]
            key = '計算が頭を上げた(1.05以上)' if e >= 1.05 else '計算が頭を下げた(0.95未満)' if e < 0.95 else 'ほぼそのまま'
            H[key][0] += 100; H[key][1] += r['res'][1] if r['res'][0] == k else 0
    print(f'{nm}：ズレ+50%以上の2連単を計算で分けると ' + ' ／ '.join(f'{k} {a[0]//100}点 {a[1]/a[0]*100:.0f}%' for k, a in sorted(H.items())))
