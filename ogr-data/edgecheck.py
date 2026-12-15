# アプリに入れた v10.8 の計算（racers/edge.json、2024/1/30〜2026/7/9 で作成）を、作るのに使っていない期間で確かめる（12/16朝）
# 使い方：python3 edgecheck.py <ogr-history を展開したフォルダ> <開始日> <終了日> [age（v10.9 の edge_age.json で確かめる）]
import json, re, math, gzip, sys, io, contextlib, datetime as dt
import numpy as np
from pathlib import Path
from collections import defaultdict
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
with contextlib.redirect_stdout(io.StringIO()):
    import kfile, style23
    from oneboost import base, STRONG as STRONG_SET
src = (HERE / 'appmodel.py').read_text(encoding='utf-8'); src = src[src.index('STRONG = ['):src.index('RACES = []')]
ns = {'np': np, 'math': math, 're': re}; exec(src, ns); feats0 = ns['feats']
AGE = len(sys.argv) > 4 and sys.argv[4] == 'age'
from agefeat import births, age_at, age_feats
BIRTH = births() if AGE else {}
def feats(pm, B, form_of, exv, tl, st, parts, wind, jcd, rn, tob=None, d=None):
    X = feats0(pm, B, form_of, exv, tl, st, parts, wind, jcd, rn)
    if not AGE: return X
    A = [[float(v) for v in age_feats(b, B[b]['c'], age_at(BIRTH.get((tob or {}).get(b) or ''), d))] for b in '123456']
    return np.hstack([X, np.array(A)])
E_ = json.loads((HERE / 'racers' / ('edge_age.json' if len(sys.argv) > 4 and sys.argv[4] == 'age' else 'edge.json')).read_text(encoding='utf-8')); w, mu, sd = (np.array(E_[k]) for k in ('w', 'mu', 'sd'))
H = Path(sys.argv[1]); D0, D1 = sys.argv[2], sys.argv[3]
KR = {}; HK = defaultdict(list)
for f in sorted((HERE / 'official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    if d > D1: break
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        KR[(d, r['j'], r['r'])] = {b: x['toban'] for b, x in r['boats'].items()}
        for b, x in r['boats'].items(): HK[x['toban']].append((d, x['pos'].isdigit() and int(x['pos']) <= 2))
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=30)).strftime('%Y%m%d')
    xs = [v for dd, v in HK.get(t, []) if d0 <= dd < d]
    return sum(xs) / len(xs) if len(xs) >= 8 else None
DAYS = []; RATIO = {}
for f in sorted((H / 'raw').glob('*/*.json.gz')):
    d = f.name[:8]
    if not D0 <= d <= D1: continue
    bf = H / 'before' / d[:4] / f.name
    BI = {(x['j'], int(x['r'])): x for x in json.load(gzip.open(bf))['races']} if bf.exists() else {}
    races = json.load(gzip.open(f))['races']; DAYS.append((d, races, BI))
    for r in races:
        ex = r.get('ex'); B = r.get('b')
        if not ex or len([v for v in ex.values() if v]) < 30 or not B or not all(b in B for b in '123456'): continue
        T = KR.get((d, r['j'], int(r['r']))) or {}
        q = {k: 1 / v for k, v in ex.items() if v}; s = sum(q.values())
        pm = np.array([sum(v for k, v in q.items() if k[0] == b) / s for b in '123456'])
        bi = BI.get((r['j'], int(r['r']))) or {}
        X = feats(pm, B, lambda b: form(T.get(b), d), bi.get('ex') or {}, bi.get('tilt') or {}, bi.get('st') or {}, bi.get('parts') or {}, bi.get('wind'), r['j'], int(r['r']), T, d)
        sc = ((X - mu) / sd) @ w; sc -= sc.max(); p = np.exp(sc); p /= p.sum()
        RATIO[(d, r['j'], int(r['r']))] = p / pm
PA = ('00000000', '99999999')
src2 = (HERE / 'appmodel2.py').read_text(encoding='utf-8'); src2 = src2[src2.index('def run(cut=0.0):'):src2.index('ALL = run(); mons')]
exec(src2)
ALL = run(); mons = sorted(ALL)
c = sum(v[0] for v in ALL.values()); b = sum(v[1] for v in ALL.values())
print(f'{D0}〜{D1}（{len(DAYS)}日）今の買い方: 買い{c:,} 利益{b-c:+,} 回収率{b/c*100:.1f}%')
for cut in (0.80, 0.85, 0.90):
    W = run(cut); wc = sum(v[0] for v in W.values()); wb = sum(v[1] for v in W.values())
    pu = sum(1 for m in mons if (W[m][1] - W[m][0]) > (ALL[m][1] - ALL[m][0]))
    print(f'頭<{cut} を外す: 利益の差{(wb-wc)-(b-c):+,} 回収率{wb/wc*100:.1f}%（{wb/wc*100-b/c*100:+.1f}） 利益が増えた月{pu}/{len(mons)}')
