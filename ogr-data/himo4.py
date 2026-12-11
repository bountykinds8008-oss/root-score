import json, statistics as st
from pathlib import Path
def pw(b): return b['g2'] + b['m2'] * 0.5
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S={}
    for f in sorted(Path('ogr-data/raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex'): continue
            ex, tri, B, w3 = r['ex'], r['tri'], r['b'], r['res'].get('3連単')
            for pair, eo in ex.items():
                a, b = pair.split('-')
                if a not in B or b not in B: continue
                legs = [(x, tri.get(f'{a}-{b}-{x}')) for x in '123456' if x not in (a, b)]
                if any(o is None for _, o in legs) or any(x not in B for x,_ in legs) or eo > 150: continue
                g = eo * sum(1 / o for _, o in legs)
                if g < 1.5 or a == '6' or g >= 3 or B[a]['c'] == 'B2' or b == '1': continue
                med = st.median(o for _, o in legs); x,o=max(legs,key=lambda t:t[1])
                if o>300: continue
                sp = max(pw(B[y]) for y,_ in legs) - min(pw(B[y]) for y,_ in legs)
                p = w3[1] if w3 and w3[0]==f'{a}-{b}-{x}' else 0
                for th in (1.5,2.0,2.5,3.0):
                    if o/med < th: continue
                    for lbl,ok in [('力の差を問わない',True),('紐4艇の力の差が小さい(25以内)',sp<=25),('紐4艇の力の差が中くらいまで(35以内)',sp<=35)]:
                        if ok: s=S.setdefault((lbl,th),[0,0,0]); s[0]+=1; s[1]+=p>0; s[2]+=p
    print(name)
    for (l,th),(n,h,bk) in sorted(S.items()): print(f'  {l}・兄弟の{th}倍以上: {n}点 的中{h} 回収率{bk/max(n,1):.1f}%')
