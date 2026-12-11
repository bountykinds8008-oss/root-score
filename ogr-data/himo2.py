import json, statistics as st
from pathlib import Path
races=[r for f in sorted(Path('ogr-data/raw').glob('*.json')) for r in json.loads(f.read_text())['races']]
def pw(b): return b['g2']+b['m2']*0.5
def run(cond_ex, oddsr, mode):
    xs=[]
    for r in races:
        ex,tri,B,res=r['ex'],r['tri'],r['b'],r['res']
        if not B: continue
        for pair,eo in ex.items():
            a,b=pair.split('-')
            legs=[(x,tri.get(f'{a}-{b}-{x}'),pw(B[x])) for x in '123456' if x not in(a,b) and x in B]
            legs=[l for l in legs if l[1]]
            if len(legs)<4: continue
            s=sum(1/l[1] for l in legs); syn=1/s; gap=eo/syn
            if not cond_ex(eo,gap): continue
            for x,o,p in legs:
                sib=[l for l in legs if l[0]!=x]
                if mode=='strong':   # 兄弟の平均以上の力なのに、兄弟の中央値の何倍も売れていない
                    if p < st.mean(l[2] for l in sib): continue
                med=st.median(l[1] for l in sib)
                if o>=med*oddsr and o<=150:
                    h=res.get('3連単'); xs.append(h[1] if h and h[0]==f'{a}-{b}-{x}' else 0)
    n=len(xs); return n, sum(1 for v in xs if v), sum(xs)/max(n,1)
for lbl,c in [('2連単ズレ+50%以上',lambda eo,g:g>=1.5 and eo<=150),('2連単ズレ+30%以上',lambda eo,g:g>=1.3 and eo<=150),('本線(2連単10倍以下)',lambda eo,g:eo<=10)]:
    for oddsr in [1.3,1.5,2.0]:
        n,h,roi=run(c,oddsr,'strong'); print(f'{lbl}・力は兄弟の平均以上・兄弟の{oddsr}倍以上売れてない: {n}点 的中{h} 回収率{roi:.1f}%')
# 2連単ズレ再現
xs=[]
for r in races:
    ex,tri,res=r['ex'],r['tri'],r['res']
    for pair,eo in ex.items():
        a,b=pair.split('-'); legs=[tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in(a,b)]
        if None in legs: continue
        g=eo*sum(1/v for v in legs)
        if g>=1.5 and eo<=150:
            h=res.get('2連単'); xs.append(h[1] if h and h[0]==pair else 0)
print('確認 2連単ズレ+50%', len(xs), sum(xs)/len(xs))
