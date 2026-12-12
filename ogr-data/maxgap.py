# ズレを最大限いかす：同じ当たり方を、一番高くつく券種で買ったらどうなるか
import json
from pathlib import Path
from collections import defaultdict
def run(lo, hi):
    S = defaultdict(lambda: [0.0, 0.0, 0])
    for f in sorted(Path('ogr-data/raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('ex'): continue
            ex, qu, tri, trio, res = r['ex'], r.get('qu') or {}, r['tri'], r.get('trio') or {}, r['res']
            w2, w3, wq, wt = res.get('2連単'), res.get('3連単'), res.get('2連複'), res.get('3連複')
            for pair, eo in ex.items():
                a, b = pair.split('-')
                legs = {x: tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in (a, b)}
                if None in legs.values(): continue
                syn = 1 / sum(1 / o for o in legs.values())
                # 逆ズレ：3連単4点に分けて買う方が、2連単より高い（syn/eo）
                for th in (1.2, 1.5):
                    if syn / eo >= th and syn <= 150:
                        k = ('逆ズレ：3連単4点に分けて買う', th)
                        S[k][0] += 1
                        if w3 and w3[0].startswith(pair + '-'):
                            x = w3[0].split('-')[2]
                            S[k][1] += w3[1] / 100 * (1 / legs[x]) / sum(1 / o for o in legs.values())
                            S[k][2] += 1
            # 2連複 a=b と 2連単 a-b・b-a
            for k2, qo in qu.items():
                a, b = k2.split('=') if '=' in k2 else k2.split('-')
                e1, e2 = ex.get(f'{a}-{b}'), ex.get(f'{b}-{a}')
                if not e1 or not e2: continue
                syn = 1 / (1 / e1 + 1 / e2)
                for th in (1.2, 1.5):
                    if qo / syn >= th and qo <= 150:
                        k = ('2連複の方が高い→2連複を買う', th); S[k][0] += 1
                        if wq and set(wq[0].replace('=', '-').split('-')) == {a, b}: S[k][1] += wq[1] / 100; S[k][2] += 1
                    if syn / qo >= th and syn <= 150:
                        k = ('2連単2点の方が高い→2連単を2点に分けて買う', th); S[k][0] += 1
                        if w2 and set(w2[0].split('-')) == {a, b}:
                            S[k][1] += w2[1] / 100 * (1 / ex[w2[0]]) / (1 / e1 + 1 / e2); S[k][2] += 1
    return S
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S = run(lo, hi); print(name)
    for (k, th), (n, back, h) in sorted(S.items()):
        print(f'  {k} ズレ+{round((th-1)*100)}%以上: {n}回 的中{h} 回収率{back/max(n,1)*100:.1f}%')
