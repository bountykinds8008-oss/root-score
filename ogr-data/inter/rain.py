import re, pickle, numpy as np, sys
from pathlib import Path
from collections import defaultdict
WX={}
for f in sorted(Path('/home/claude/root-score/ogr-data/official/K').glob('K*.txt')):
    d='20'+f.stem[1:]; j=None
    for line in f.read_text(encoding='utf-8').splitlines():
        m=re.match(r'^(\d\d)KBGN',line)
        if m: j=m.group(1); continue
        m=re.match(r'^\s{2,4}(\d{1,2})R\s.*H\d+m\s+(\S)',line)
        if m and j: WX[(d,j,int(m.group(1)))]=m.group(2)
B=pickle.load(open('base.pkl','rb')); R,D=B['R'],B['D']; Z=pickle.load(open('resid.pkl','rb')); RT=Z['RT']
from collections import Counter
print(Counter(WX.values()).most_common())
S=defaultdict(lambda: defaultdict(lambda:[0,0.,0,0.]))  # year -> toban -> rain n,sum, dry n,sum
for n,r in enumerate(R):
    w=WX.get((r['d'],r['j'],r['r']))
    if w is None or r['d']<'20240401': continue
    y=r['d'][:4] if r['d']<'20260101' else '2026'
    rain = w in ('雨','雪')
    for i,x in enumerate(r['boats']):
        s=S[y][x['t']]
        if rain: s[0]+=1; s[1]+=RT[n,i]
        else: s[2]+=1; s[3]+=RT[n,i]
def eff(s,k=10): return s[1]/(s[0]+k) - s[3]/max(s[2],1)
for ya,yb in (('2024','2025'),('2025','2026')):
    xs=[];ys=[]
    for t,s in S[ya].items():
        u=S[yb].get(t)
        if s[0]>=10 and u and u[0]>=10: xs.append(eff(s,0)); ys.append(eff(u,0))
    xs,ys=np.array(xs),np.array(ys)
    c=np.corrcoef(xs,ys)[0,1]; n=len(xs)
    print(f'{ya}→{yb}: 選手{n}人 相関 {c:+.3f} (95%幅 ±{1.96/np.sqrt(n-3):.3f})  雨の走数中央値')
pickle.dump((WX,{y:dict(v) for y,v in S.items()}),open('rain.pkl','wb'))
