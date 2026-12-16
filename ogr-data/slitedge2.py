# SLITの買い目の選び方にエッジの法則を入れたら（12/17、タクゾーさん「SLITの精度を上げるためにエッジの法則を組み込んで。荒れるか堅いか予想して1レース何点か買う形で」）
# SLITの記録（荒れ度・堅さ・買い目）と同じ日の締切オッズ（ogr-data/raw）で、今のSLITの買い目と、エッジの法則で選び直した買い目を比べる
import sys, json, glob, itertools
from pathlib import Path
from collections import defaultdict
import numpy as np
OG = Path(__file__).resolve().parent; sys.path.insert(0, str(OG))
import ast
POP = json.loads((OG / 'racers/popbias.json').read_text()).get('d', {})
SL = {}
for f in glob.glob(str(OG.parent / 'slit-data/days/*.json')):
    x = json.load(open(f))
    for r in x['recs']:
        if r.get('res') and r['res'].get('k'): SL[(x['hd'], r['k'])] = r
L = lambda v: v if isinstance(v, list) else (ast.literal_eval(v) if v else [])
KEYS = ['-'.join(p) for p in itertools.permutations('123456', 3)]
def fair(ex, trio, tri):   # 2連単と3連複から見た3連単の適正（sim.fair_tri と同じ）
    if len(tri) < 100 or len(ex) < 25 or len(trio) < 18: return None
    q = np.array([1 / tri[k] if tri.get(k) else 0 for k in KEYS]); 
    if q.sum() == 0: return None
    q /= q.sum()
    e2 = {k: 1 / v for k, v in ex.items() if v}; z = sum(e2.values()); e2 = {k: v / z for k, v in e2.items()}
    t3 = {k: 1 / v for k, v in trio.items() if v}; z = sum(t3.values()); t3 = {k: v / z for k, v in t3.items()}
    pk = [k[:3] for k in KEYS]; tk = ['='.join(sorted(k.split('-'))) for k in KEYS]
    p = np.ones(len(KEYS))
    for _ in range(40):
        for targ, key in ((e2, pk), (t3, tk)):
            sm = defaultdict(float)
            for i, k in enumerate(key): sm[k] += p[i]
            for i, k in enumerate(key):
                if targ.get(k) and sm[k]: p[i] *= targ[k] / sm[k]
    p /= p.sum()
    return {k: (p[i] / q[i] if q[i] else 0) for i, k in enumerate(KEYS)}
R = defaultdict(lambda: [0, 0, 0])
def add(nm, keys, res):
    x = R[nm]; x[0] += 1; x[1] += 100 * len(keys); x[2] += res['pay'] if res['k'] in keys else 0
n = 0
for f in sorted((OG / 'raw').glob('2026*.json')):
    d = f.stem
    races = json.loads(f.read_text())['races']
    T = {}
    tf = OG / 'raw' / f.name
    for r in races:
        sl = SL.get((d, f"{r['j']}-{int(r['r'])}"))
        if not sl: continue
        ex, tri, trio = r.get('ex') or {}, r.get('tri') or {}, r.get('trio') or {}
        if len(tri) < 100: continue
        res = sl['res']; are = sl['are'] > sl['kata']; N = 20 if are else 8
        base = L(sl['tA']) if are else L(sl['tK'])
        if not base: continue
        n += 1; nm = '荒れ' if are else '堅い'
        add(nm + '：今のSLIT', base, res)
        fr = fair(ex, trio, tri)
        if not fr: continue
        tb = r.get('t') or {}; B = r.get('b') or {}
        bad = lambda k: (B.get(k[0]) or {}).get('c') == 'B2' or any(POP.get(tb.get(x) or '') == 'p' for x in k.split('-')[:2])
        # 同じ範囲（荒れ＝80倍以上、堅い＝80倍未満）の、来る見込みが高い目から、ズレ（適正より高い＝値段が割安）で選び直す
        pool = sorted([k for k in KEYS if tri.get(k) and ((tri[k] >= 80) if are else (tri[k] < 80))], key=lambda k: tri[k])[:N * 3]
        good = sorted([k for k in pool if not bad(k)], key=lambda k: -fr[k])[:N]
        add(nm + '：エッジの法則で選び直し（同じ点数）', good, res)
        # 今のSLITの目から、ズレの無い目（適正より安い）と人気先行・頭B2を外す（点数は減る）
        keep = [k for k in base if fr.get(k, 0) >= 1.0 and not bad(k)]
        if keep: add(nm + '：今のSLITの目からズレ無し・人気先行・頭B2を外す', keep, res)
        # 今のSLITの目を、ズレの大きい順に半分だけ
        half = sorted([k for k in base if not bad(k)], key=lambda k: -fr.get(k, 0))[:max(1, N // 2)]
        add(nm + '：今のSLITの目をズレの大きい順に半分', half, res)
print('レース', n)
for k in sorted(R):
    c, cost, back = R[k]; print(f'  {k}: {c}レース 買い{cost:,} 回収率{back / cost * 100:.1f}%')
