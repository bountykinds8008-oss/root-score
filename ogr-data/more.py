# 取りこぼし探し：同じ当たり方の「大まかな1点」と「細かい券種を合わせたもの」を比べる
#   3連複 a=b=c  vs 3連単6点 / 単勝 a vs 2連単 a-x 5点 / 複勝 a vs 2連単 a-x,x-a 10点 / 拡連複 a=b vs 3連複 a=b=x 4点
import json
from pathlib import Path
from collections import defaultdict
from itertools import permutations
ROOT = Path(__file__).resolve().parent
syn = lambda os: 1 / sum(1 / o for o in os) if os and all(os) else None
def run(lo, hi):
    S = defaultdict(lambda: [0, 0, 0])
    ext = {}
    for f in (ROOT / 'ext').glob('*.json'):
        if lo <= f.stem <= hi:
            for e in json.loads(f.read_text())['races']: ext[(f.stem, e['j'], e['r'])] = e
    for f in sorted((ROOT / 'raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('ex'): continue
            ex, tri, trio, res = r['ex'], r['tri'], r.get('trio') or {}, r['res']
            add = lambda k, ok, pay: (S[k].__setitem__(0, S[k][0] + 1), S[k].__setitem__(1, S[k][1] + (pay > 0)), S[k].__setitem__(2, S[k][2] + pay)) if ok else None
            wt = res.get('3連複')
            for k3, o in trio.items():
                ns = k3.split('='); s = syn([tri.get('-'.join(p)) for p in permutations(ns)])
                if not s: continue
                g = o / s; pay = wt[1] if wt and set(wt[0].split('=')) == set(ns) else 0
                for th in (1.3, 1.5):
                    add(('3連複 vs 3連単6点', th, '全部'), g >= th and o <= 150, pay)
                    add(('3連複 vs 3連単6点', th, '1号艇入り'), g >= th and o <= 150 and '1' in ns, pay)
            e = ext.get((f.stem, r['j'], r['r']))
            if not e or not (e.get('pay') or {}).get('tan'): continue
            pt = dict(map(tuple, e['pay'].get('tan', []))); pf = dict(map(tuple, e['pay'].get('fuku', []))); pw = dict(map(tuple, e['pay'].get('wide', [])))
            for a, o in e['tan'].items():
                s = syn([ex.get(f'{a}-{x}') for x in '123456' if x != a])
                if not s: continue
                for th in (1.3, 1.5):
                    add(('単勝 vs 2連単5点', th, '全部'), o / s >= th and o <= 50, pt.get(a, 0))
                    add(('単勝 vs 2連単5点', th, '1号艇'), o / s >= th and o <= 50 and a == '1', pt.get(a, 0))
            for a, (l, h) in e['fuku'].items():
                s = syn([ex.get(f'{a}-{x}') for x in '123456' if x != a] + [ex.get(f'{x}-{a}') for x in '123456' if x != a])
                if not s: continue
                for th in (1.3, 1.5):
                    add(('複勝(低い倍率) vs 2連単10点', th, '全部'), l / s >= th, pf.get(a, 0))
            for k2, (l, h) in e['wide'].items():
                a, b = k2.split('=')
                s = syn([trio.get('='.join(sorted([a, b, x]))) for x in '123456' if x not in (a, b)])
                if not s: continue
                for th in (1.3, 1.5):
                    add(('拡連複(低い倍率) vs 3連複4点', th, '全部'), l / s >= th and l <= 50, pw.get(k2, 0))
                    add(('拡連複(低い倍率) vs 3連複4点', th, '1号艇入り'), l / s >= th and l <= 50 and '1' in (a, b), pw.get(k2, 0))
    return S
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S = run(lo, hi); print(name)
    for (k, th, sub), (n, h, bk) in sorted(S.items()):
        print(f'  {k} +{round((th-1)*100)}%・{sub}: {n}点 的中{h} 回収率{bk/max(n,1):.1f}%')
