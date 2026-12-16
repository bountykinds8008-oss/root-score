# 5年分：締切のズレ（g）の大きさごとの回収率（100円均一、全部の目）
import json, gzip, sys
from pathlib import Path
from collections import defaultdict
H = Path(sys.argv[1]); syn = lambda L: 1 / sum(1 / v for v in L)
BANDS = [0, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.7, 2.0, 3.0, 99]
T = defaultdict(lambda: [0, 0])
for f in sorted(H.glob('raw/*/*.json.gz')):
    for r in json.load(gzip.open(f))['races']:
        ex, qu, tri, res = r.get('ex') or {}, r.get('qu') or {}, r.get('tri') or {}, r.get('res') or {}
        if not res.get('2連単'): continue
        w2, wq = res['2連単'], res.get('2連複') or ['', 0]
        for k, o in ex.items():
            a, c = k.split('-'); L = [tri.get(f'{a}-{c}-{x}') for x in '123456' if x not in (a, c)]
            if not o or not all(L) or o > 300: continue
            g = o / syn(L); b = max(x for x in BANDS if x <= g); ob = '~20' if o <= 20 else '20-50' if o <= 50 else '50+'
            for key in (('2連単', b, '全'), ('2連単', b, ob)):
                t = T[key]; t[0] += 1; t[1] += w2[1] if w2[0] == k else 0
        for k, o in qu.items():
            a, c = k.split('='); L = [ex.get(f'{a}-{c}'), ex.get(f'{c}-{a}')]
            if not o or not all(L) or o > 150: continue
            g = o / syn(L); b = max(x for x in BANDS if x <= g)
            t = T[('2連複', b, '全')]; t[0] += 1; t[1] += wq[1] if wq[0] == k else 0
json.dump({f'{k[0]}|{k[1]}|{k[2]}': v for k, v in T.items()}, open(sys.argv[2], 'w'))
for k in sorted(T, key=lambda k: (k[0], k[2], k[1])):
    n, b = T[k]; print(f'{k[0]} {k[2]:5} 締切ズレ{k[1]:>4}〜: {n:8}点 回収率{b / n:.1f}%')
