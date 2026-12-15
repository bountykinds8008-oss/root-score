# 小さい癖を積み上げる計算の作り直し（12/16 Takuさん「ズレに入っていない癖はどんどん取り入れる」）
# edgemodel.py（28要素の条件付きロジット）を ogr-history の 2024/1/30〜2026/7/9 で作り直し、12/16 の新しい癖を足す
# 前半A（〜2025/6）で係数を決めて後半B（2025/7〜）を判定、Bで決めてAを判定（答えを知らない状態で試す）
# 1) 当たりの予測が良くなるか（対数尤度） 2) 今の買い方に入れて利益が増えるか（頭の直しが0.90倍未満の2連単を外す、など）を
#   「28要素だけ」と「28要素＋新しい癖」で比べる
# edge2d.py（12/16朝）：年齢に「最近の不調・休み明け・記録の少ない選手」（slump.py）を足した版。
# edge2c.py：新しい癖を「年齢」に入れ替えた版。年齢は official/fan の生年月日（レース日時点）
# 使い方：python3 edge2c.py <ogr-history を展開したフォルダ> <crows_all.pkl>
import json, re, datetime as dt, math, gzip, sys, pickle, io, contextlib
import numpy as np
from pathlib import Path
from collections import defaultdict
from scipy.optimize import minimize
sys.path.insert(0, str(Path(__file__).parent))
with contextlib.redirect_stdout(io.StringIO()):
    import kfile, style23
    from oneboost import base, STRONG
H = Path(sys.argv[1]); KD = Path(__file__).parent / 'official/K'
PA = ('20240130', '20250630'); PB = ('20250701', '20260709')
# --- 公式成績：登番・調子・前づけ・レース名・攻めの記録
KR = {}; HK = defaultdict(list); RNAME = {}; MZR = defaultdict(list); ATK = []
for f in sorted(KD.glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    j = None
    for l in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1)
        m = re.match(r'^\s{2,4}(\d{1,2})R\s+(\S.*?)\s+H(\d+)m', l)
        if m and j: RNAME[(d, j, int(m.group(1)))] = m.group(2)
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        KR[(d, r['j'], r['r'])] = {b: x['toban'] for b, x in r['boats'].items()}
        for b, x in r['boats'].items():
            HK[x['toban']].append((d, x['pos'].isdigit() and int(x['pos']) <= 2))
            if b in '456': MZR[x['toban']].append((d, x['course'] < int(b)))
        C = {x['course']: (x['toban'], x['st'], x['pos']) for x in r['boats'].values()}
        if sorted(C) == [1, 2, 3, 4, 5, 6] and all(v[1] is not None and v[1] >= 0 for v in C.values()):
            ATK.append((d, C))
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=30)).strftime('%Y%m%d')
    xs = [v for dd, v in HK.get(t, []) if d0 <= dd < d]
    return sum(xs) / len(xs) if len(xs) >= 8 else None
def maezuke(d1):
    return {t for t, xs in MZR.items() if len([1 for d, v in xs if d < d1]) >= 20 and sum(v for d, v in xs if d < d1) / len([1 for d, v in xs if d < d1]) >= 0.3}
def failers(d0, d1):
    P = defaultdict(lambda: [0, 0, 0, 0])
    for d, C in ATK:
        if not d0 <= d <= d1: continue
        for c in range(2, 6):
            t, st, pos = C[c]; a = P[t]; a[3] += 1
            if st <= C[c - 1][1] - 0.03: a[0] += 1; a[1] += pos == '01'; a[2] += pos in ('04', '05', '06')
    return {t for t, a in P.items() if a[0] >= 15 and a[0] / a[3] >= 0.25 and a[1] / a[0] < 0.10 and a[2] / a[0] >= 0.55}
# 型は判定する期間より前の成績だけで決める
TYPES = {'A': (maezuke(PA[0]), failers('20211101', '20231231')), 'B': (maezuke(PB[0]), failers('20230701', '20250630'))}
import fan, bisect
P = defaultdict(list)   # 登番 -> [(日付の通し日, 枠, 2連対)]
def dn(d): return (dt.date(int(d[:4]), int(d[4:6]), int(d[6:])) - dt.date(2020, 1, 1)).days
for f in sorted((Path(__file__).parent / 'official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > '20260709': break
    try: rs = kfile.load(f)
    except Exception: continue
    n = dn(d)
    for r in rs:
        if len(r['boats']) != 6: continue
        for b, x in r['boats'].items(): P[x['toban']].append((n, int(b), x['pos'] in ('01', '02')))
for t in P: P[t].sort()
def feat(t, n):
    xs = P.get(t) or []
    i = bisect.bisect_left(xs, (n, 0, False))   # その日より前
    past = xs[:i]
    if not past: return None
    gap = n - past[-1][0]
    # 休み明け：直近の出走の並びを後ろから見て、60日以上のあきがあったか（戻ってから何走目か）
    back = None
    for k in range(len(past) - 1, max(len(past) - 6, 0) - 1, -1):
        if k > 0 and past[k][0] - past[k - 1][0] >= 60: back = len(past) - k; break
    if gap >= 60: back = 0
    base = defaultdict(lambda: [0, 0])
    for m, b, w in past:
        if n - 395 <= m < n - 30: a = base[b]; a[0] += 1; a[1] += w
    tot = sum(a[0] for a in base.values())
    if tot < 40: return ('記録少', back)
    rate = {b: (a[1] + 2) / (a[0] + 4) for b, a in base.items()}
    allr = sum(a[1] for a in base.values()) / tot
    rec = [(b, w) for m, b, w in past if m >= n - 30]
    if len(rec) < 8: return ('最近8走未満', back)
    res = sum(w - rate.get(b, allr) for b, w in rec) / len(rec)
    return (res, back)
TERMS = []   # (期の終わり, {登番: 行})
for f in sorted((Path(__file__).parent / 'official/fan').glob('fan*.txt')):
    rs = fan.load(f)
    if rs: TERMS.append((max(r['to'] for r in rs if r['to']), {r['toban']: r for r in rs}))
TERMS.sort(key=lambda x: x[0])
def birth(r):
    b = r.get('birth') or ''
    if len(b) != 6 or not b.isdigit(): return None
    y = int(b[:2]) + (1925 if r.get('era') == 'S' else 1988 if r.get('era') == 'H' else 0)
    try: return dt.date(y, int(b[2:4]), int(b[4:6]))
    except ValueError: return None
def info(t, d):
    # レース日 d より前に締まった、いちばん新しい期と1つ前の期
    past = [T for e, T in TERMS if e < d]
    if not past: return None
    cur = past[-1].get(t); prev = past[-2].get(t) if len(past) >= 2 else None
    if not cur: return None
    bd = birth(cur); dd = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
    age = (dd - bd).days / 365.25 if bd else None
    trend = (cur['win'] - prev['win']) if prev and cur.get('win') is not None and prev.get('win') is not None and (prev.get('runs') or 0) >= 20 else None
    return age, trend, cur
JV = {'wakamatsu': '20', 'karatsu': '23', 'tokoname': '08', 'fukuoka': '22', 'gamagori': '07', 'hamanako': '06', 'heiwajima': '04', 'kojima': '16', 'marugame': '15', 'mikuni': '10', 'miyajima': '17', 'shimonoseki': '19'}
CMR = {}
for x in pickle.load(open(sys.argv[2], 'rb')):
    if x['com']: CMR[(JV[x['v']], x['d'], int(x['r']), x['lane'])] = x['tone']
OLD = ['log見立て', '2号艇', '3号艇', '4号艇', '5号艇', '6号艇', 'A1', 'A2', 'B2', '全国勝率', '当地勝率', 'モーター2連率', '調子(30日2連対率)', '調子なし',
       '展示タイム差', '展示1位', 'チルト', '展示ST', '展示F', '部品交換', '前づけ型',
       '1号艇×強い8場', '1号艇×1R', '1号艇×11・12R', '1号艇×準優', '1号艇×風5m以上', '1号艇×展示1位', '2〜6号艇×チルト+2以上']
NEW = ['年齢(10歳単位)', '年齢不明', '2〜6号艇×年齢', '24歳以下×4〜6号艇', '29歳以下×1号艇', '50歳以上×A級', '最近30日の調子(いつもとの差)', '記録が少ない(2〜6号艇)', '記録が少ない(1号艇)', '休み明け1走目']
RACES = []
for f in sorted((H / 'raw').glob('*/*.json.gz')):
    d = f.name[:8]
    if not (PA[0] <= d <= PB[1]): continue
    per = 'A' if d <= PA[1] else 'B'; MZ, FAIL = TYPES[per]; mon = int(d[4:6])
    bf = H / 'before' / d[:4] / f.name
    BI = {(x['j'], int(x['r'])): x for x in json.load(gzip.open(bf))['races']} if bf.exists() else {}
    for r in json.load(gzip.open(f))['races']:
        ex = r.get('ex'); B = r.get('b'); res = (r.get('res') or {}).get('2連単'); rn = int(r['r'])
        if not ex or len([v for v in ex.values() if v]) < 30 or not B or not res or not all(b in B for b in '123456'): continue
        T = KR.get((d, r['j'], rn)) or {}
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values()); q = {k: v / s for k, v in q.items()}
        pm = np.array([sum(v for k, v in q.items() if k[0] == b) for b in '123456'])
        bi = BI.get((r['j'], rn)) or {}; exv = bi.get('ex') or {}; tl = bi.get('tilt') or {}; st = bi.get('st') or {}; parts = bi.get('parts') or {}
        okex = len(exv) == 6 and all(exv.values()); mean = sum(exv.values()) / 6 if okex else 0
        best = min(exv, key=exv.get) if okex else None
        wind = bi.get('wind') or 0; jun = '準優' in RNAME.get((d, r['j'], rn), '')
        near = 0.8 <= pm[1] / max(pm[2], 1e-6) <= 1.25
        AG = {}
        for b_ in '123456':
            I_ = info(T.get(b_) or '', d); AG[b_] = I_[0] if I_ else None
        SL = {b_: feat(T.get(b_) or '', dn(d)) for b_ in '123456'}
        X = []
        for i, b in enumerate('123456'):
            x = B[b]; c = x['c']; fm = form(T.get(b), d)
            sv = st.get(b) or ''; sf = sv.startswith('F'); stv = float(sv.replace('F', '').replace('L', '') or 0) if re.match(r'^F?L?\.?\d', sv or '') else None
            tn = CMR.get((r['j'], d, rn, b))
            row = [math.log(max(pm[i], 1e-4)), b == '2', b == '3', b == '4', b == '5', b == '6', c == 'A1', c == 'A2', c == 'B2',
                   x.get('gw') or 0, x.get('lw') or 0, (x.get('m2') or 0) / 10, (fm if fm is not None else 0.3) * 10, fm is None,
                   (mean - exv[b]) * 10 if okex else 0, best == b, tl.get(b) or 0, (0.15 - stv) * 10 if stv is not None and not sf else 0, sf, b in parts, T.get(b) in MZ,
                   b == '1' and r['j'] in STRONG, b == '1' and rn == 1, b == '1' and rn >= 11, b == '1' and jun, b == '1' and wind >= 5, b == '1' and best == '1',
                   b != '1' and (tl.get(b) or 0) >= 2,
                   # 新しい癖
                   (AG[b] - 40) / 10 if AG[b] is not None else 0, AG[b] is None, b != '1' and AG[b] is not None and (AG[b] - 40) / 10,
                   b in '456' and AG[b] is not None and AG[b] < 25, b == '1' and AG[b] is not None and AG[b] < 30, AG[b] is not None and AG[b] >= 50 and c in ('A1', 'A2'),
                   SL[b][0] * 10 if SL[b] and isinstance(SL[b][0], float) else 0, b != '1' and bool(SL[b]) and SL[b][0] == '記録少', b == '1' and bool(SL[b]) and SL[b][0] == '記録少', bool(SL[b]) and SL[b][1] == 0]
            X.append([float(v) for v in row])
        RACES.append(dict(d=d, j=r['j'], r=rn, per=per, X=np.array(X), pm=pm, win='123456'.index(res[0][0])))
print('レース', len(RACES), 'A', sum(r['per'] == 'A' for r in RACES), 'B', sum(r['per'] == 'B' for r in RACES))
def fit(rs, nf):
    X = np.stack([r['X'][:, :nf] for r in rs]); y = np.array([r['win'] for r in rs])
    mu = X.reshape(-1, nf).mean(0); sd = X.reshape(-1, nf).std(0) + 1e-9; mu[:6] = 0; sd[:6] = 1
    Zt = (X - mu) / sd
    def f(w):
        s = Zt @ w; s = s - s.max(1, keepdims=True); lp = s - np.log(np.exp(s).sum(1, keepdims=True))
        p = np.exp(lp); Y = np.zeros_like(p); Y[np.arange(len(y)), y] = 1
        g = np.einsum('rk,rkf->f', p - Y, Zt); g[1:] += 2.0 * w[1:]
        return -lp[np.arange(len(y)), y].sum() + np.sum(w[1:] ** 2), g
    w0 = np.zeros(nf); w0[0] = 1
    w = minimize(f, w0, jac=True, method='L-BFGS-B').x
    return w, mu, sd
def probs(r, M, nf):
    w, mu, sd = M; s = ((r['X'][:, :nf] - mu) / sd) @ w; s -= s.max(); p = np.exp(s); return p / p.sum()
RATIO = {}   # 版 -> (日付, 場, R) -> 6艇の「直した確率÷見立て」
for nm, nf in (('28要素', len(OLD)), ('28要素＋年齢', len(OLD) + 6), ('28要素＋年齢＋調子', len(OLD) + len(NEW))):
    RATIO[nm] = {}
    for tr, te in (('A', 'B'), ('B', 'A')):
        M = fit([r for r in RACES if r['per'] == tr], nf); T = [r for r in RACES if r['per'] == te]
        l0 = np.mean([math.log(r['pm'][r['win']]) for r in T]); l1 = np.mean([math.log(probs(r, M, nf)[r['win']]) for r in T])
        print(f'{nm}：{tr}で作って{te}を判定 対数尤度 見立て{l0:.4f} → {l1:.4f}（{l1-l0:+.4f}）')
        if nf == len(OLD) + len(NEW):
            names = OLD + NEW
            print('   年齢・調子の係数（＋なら見立てより来る）：' + '、'.join(f'{n} {v:+.3f}' for n, v in zip(names[len(OLD):], M[0][len(OLD):])))
        for r in T: RATIO[nm][(r['d'], r['j'], r['r'])] = probs(r, M, nf) / r['pm']
# --- 今の買い方に入れる（sttest/atktest と同じ買い方、最大300円）
DAYS = []
for f in sorted((H / 'raw').glob('*/*.json.gz')):
    d = f.name[:8]
    if not (PA[0] <= d <= PB[1]): continue
    bf = H / 'before' / d[:4] / f.name
    BI = {(x['j'], str(x['r'])): x for x in json.load(gzip.open(bf))['races']} if bf.exists() else {}
    DAYS.append((d, json.load(gzip.open(f))['races'], BI))
def run(ver=None, cut=0.0, cut2=0.0):
    M = defaultdict(lambda: [0, 0])
    for day, races, BI in DAYS:
        per = 'A' if day <= PA[1] else 'B'; key = per + ' ' + day[:6]
        for r in races:
            if not r.get('b') or not r.get('ex') or not r.get('res'): continue
            ex, tri, qu, B, rs = r['ex'], r['tri'], r.get('qu') or {}, r['b'], r['res']
            if not all(x in B for x in '123456'): continue
            T = KR.get((day, r['j'], int(r['r']))) or {}
            E = RATIO[ver].get((day, r['j'], int(r['r']))) if ver else None
            bi = BI.get((r['j'], str(r['r']))) or {}; exv = bi.get('ex') or {}; best = min(exv, key=exv.get) if len(exv) == 6 else None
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
                if E is not None and cut and E[int(a) - 1] < cut: continue
                if E is not None and cut2 and E[int(bb) - 1] < cut2: continue
                u = base(B, a, bb, g, eo)
                if a == '1' and (r['j'] in STRONG or best == '1'): u = min(3, u + 1)
                if rough: u = min(3, u + 1)
                if B[bb]['c'] in ('A1', 'A2'): u = min(3, u + 1)
                Tk.append(dict(q=0, g=g, o=eo, u=u, p=(w2[1] if w2 and w2[0] == pair else 0)))
            for fs, (g, qo, k) in Q.items():
                if qo > 150 or '1' not in fs or g < 1.5: continue
                if fs in gx: continue
                u = 2 if g >= 2 else 1
                if rough: u = min(3, u + 1)
                Tk.append(dict(q=1, g=g, o=qo, u=u, p=(wq[1] if wq and wq[0] == k else 0)))
            if not Tk: continue
            Tk.sort(key=lambda t: -t['g']); Tk = Tk[:5]
            bg = max(t['g'] for t in Tk); low = any((not t['q']) and t['o'] <= 50 for t in Tk)
            lv = (5 if bg >= 2 else 3) if low else (2 if bg >= 2 else 4 if bg >= 1.7 else 1)
            for t in Tk:
                u = min(3, t['u'] + (1 if lv >= 4 else 0))
                M[key][0] += 100 * u; M[key][1] += t['p'] * u
    return M
ALL = run(); mons = sorted(ALL)
def tot(M, p): c = sum(v[0] for k, v in M.items() if k[0] == p); b = sum(v[1] for k, v in M.items() if k[0] == p); return c, b
for p in 'AB':
    c, b = tot(ALL, p); print(f'今の買い方 {p}: 買い{c:,} 利益{b-c:+,} 回収率{b/c*100:.1f}%')
for ver in ('28要素＋年齢', '28要素＋年齢＋調子'):
    for cut, cut2 in ((0.80, 0), (0.85, 0), (0.90, 0)):
        W = run(ver, cut, cut2); out = []
        for p in 'AB':
            c, b = tot(ALL, p); wc, wb = tot(W, p); ms = [m for m in mons if m[0] == p]
            pu = sum(1 for m in ms if (W[m][1] - W[m][0]) > (ALL[m][1] - ALL[m][0]))
            out.append(f'{p}: 利益の差{(wb-wc)-(b-c):+,} 回収率{wb/wc*100:.1f}%（{wb/wc*100-b/c*100:+.1f}） 利益が増えた月{pu}/{len(ms)}')
        print(f'{ver} 頭<{cut} 2着<{cut2} を外す ｜ ' + ' ／ '.join(out))
