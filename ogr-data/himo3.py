# 基本の買い方（v5.0）の2連単 a-b が出たとき、3連単 a-b-x を1点足したら？
import json, statistics as st
from pathlib import Path
A = ('A1', 'A2')
def bad(B, x): return x != '1' and B[x]['c'] in A and 0 < B[x]['m2'] < 30
def pw(b): return b['g2'] + b['m2'] * 0.5
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S = {}
    for f in sorted(Path('ogr-data/raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex'): continue
            ex, tri, B, res = r['ex'], r['tri'], r['b'], r['res']
            w3 = res.get('3連単')
            for pair, eo in ex.items():
                a, b = pair.split('-')
                if a not in B or b not in B: continue
                legs = [(x, tri.get(f'{a}-{b}-{x}')) for x in '123456' if x not in (a, b)]
                if any(o is None for _, o in legs) or eo > 150: continue
                g = eo * sum(1 / o for _, o in legs)
                if g < 1.5 or a == '6' or g >= 3 or B[a]['c'] == 'B2' or b == '1': continue
                med = st.median(o for _, o in legs)
                mp = st.mean(pw(B[x]) for x, _ in legs)
                cands = {
                  '一番売れていない紐（力は平均以上）': [(x, o) for x, o in legs if pw(B[x]) >= mp],
                  '一番売れていない紐（どれでも）': legs,
                  '人気先行A級でない紐で、力は平均以上': [(x, o) for x, o in legs if pw(B[x]) >= mp and not bad(B, x)],
                }
                for k, cs in cands.items():
                    if not cs: continue
                    x, o = max(cs, key=lambda t: t[1] / med)
                    for th in (1.3, 1.5, 2.0):
                        if o / med < th or o > 300: continue
                        p = w3[1] if w3 and w3[0] == f'{a}-{b}-{x}' else 0
                        s = S.setdefault((k, th), [0, 0, 0]); s[0] += 1; s[1] += p > 0; s[2] += p
    print(name)
    for (k, th), (n, h, bk) in sorted(S.items()):
        print(f'  {k}・兄弟の{th}倍以上売れてない: {n}点 的中{h} 回収率{bk/max(n,1):.1f}%')
