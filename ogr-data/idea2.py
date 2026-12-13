import json
from pathlib import Path
import importlib.util,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from oneboost import base
ROOT = Path(__file__).resolve().parent
V = {'今のまま': lambda a,b,eo,g: True,
     '頭4号艇を外す': lambda a,b,eo,g: a!='4',
     '頭4号艇は50倍超を外す': lambda a,b,eo,g: not(a=='4' and eo>50),
     '頭5号艇を外す': lambda a,b,eo,g: a!='5',
     '上限100倍': lambda a,b,eo,g: eo<=100,
     '上限80倍': lambda a,b,eo,g: eo<=80,
     '2着6号艇を外す': lambda a,b,eo,g: b!='6'}
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S={k:[0,0,0] for k in V}
    for f in sorted((ROOT/'raw').glob('*.json')):
        if not lo<=f.stem<=hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex'): continue
            ex,tri,B,w=r['ex'],r['tri'],r['b'],r['res'].get('2連単')
            if not all(x in B for x in '123456'): continue
            for pair,eo in ex.items():
                a,b=pair.split('-'); legs=[tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in(a,b)]
                if None in legs or eo>150: continue
                g=eo*sum(1/v for v in legs)
                if g<1.5 or a=='6' or g>=3 or B[a]['c']=='B2' or b=='1': continue
                p=w[1] if w and w[0]==pair else 0; u=base(B,a,b,g,eo)
                for k,fn in V.items():
                    if fn(a,b,eo,g): S[k][0]+=100*u; S[k][1]+=p*u; S[k][2]+=p>0
    print(name)
    for k,(c,bk,h) in S.items(): print(f'  {k}: 使った{c:,} 利益{bk-c:+,} 回収率{bk/c*100:.1f}% 的中{h}')
