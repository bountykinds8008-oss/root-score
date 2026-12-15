# Takuさんの疑問（12/16）：3-4-1 を買うなら、2連単 3-4 を買って3着の荒れを防いだほうが得か
# 全レース・全組（2連単150倍まで）で、同じ100円を ①2連単 a-b ②3連単 a-b-x の一番人気のx ③3連単 a-b-x 4点に均等 に使ったときの回収率
# g＝2連単オッズ×Σ(1/3連単 a-b-x)。g が1より大きいほど、2連単が3連単4点より得な値段（アプリのズレと同じ物差し）
import json, gzip, sys
from pathlib import Path
from collections import defaultdict
H = Path(sys.argv[1]); G = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
for f in sorted((H / 'raw').glob('*/*.json.gz')):
    for r in json.load(gzip.open(f))['races']:
        ex, tri, res = r.get('ex') or {}, r.get('tri') or {}, r.get('res') or {}
        w2, w3 = res.get('2連単'), res.get('3連単')
        if not w2 or not w3 or len(tri) < 100: continue
        for pair, eo in ex.items():
            if not eo or eo > 150: continue
            a, b = pair.split('-'); legs = {x: tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in (a, b)}
            if None in legs.values() or 0 in legs.values(): continue
            g = eo * sum(1 / o for o in legs.values())
            k = '1:g<0.8' if g < 0.8 else '2:0.8〜1.0' if g < 1 else '3:1.0〜1.2' if g < 1.2 else '4:1.2〜1.5' if g < 1.5 else '5:1.5以上（ズレ）'
            fav = min(legs, key=legs.get)
            p1 = w2[1] if w2[0] == pair else 0
            p2 = w3[1] if w3[0] == f'{a}-{b}-{fav}' else 0
            p3 = w3[1] / 4 if w3[0].startswith(pair + '-') else 0
            a_ = G[k]; a_[0] += 1; a_[1] += p1; a_[2] += p2; a_[3] += p3
for k in sorted(G):
    n, p1, p2, p3 = G[k]
    print(f'{k}: {n:,}組 ①2連単 {p1/n:.0f}% ②3連単の一番人気の3着 {p2/n:.0f}% ③3連単4点均等 {p3/n:.0f}%')
