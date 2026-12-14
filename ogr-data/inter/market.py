import pickle, json, numpy as np
from pathlib import Path
from collections import defaultdict
B=pickle.load(open('base.pkl','rb')); R=B['R']; Z=pickle.load(open('resid.pkl','rb'))
IDX={(r['d'],r['j'],r['r']):n for n,r in enumerate(R)}
G=defaultdict(lambda:[0,0.,0.,0.,0.,0.])  # n, mkt win, act win, mkt top2, act top2, model win
def feats(r):
    bs=r['boats']; out=[]
    pat=''.join('A' if (x['cl'] or 'B').startswith('A') else 'b' for x in bs); na=pat.count('A')
    for i,x in enumerate(bs):
        k=[]
        c=x['c']
        if c==1 and na>=5 and pat[0]=='A': k.append('E1 1コースA・A級5〜6人')
        if c==1 and bs[1]['fw']>=0.20: k.append('E2 1コース・2コースが強い')
        if c==5 and bs[3]['fw']>=0.25: k.append('E3 5コース・4コースが強い')
        if c==3 and bs[1]['fw']<0.08: k.append('E4 3コース・2コースが弱い')
        if c==4 and na==6: k.append('E5 4コース・全員A級')
        if c==6 and na>=5 and pat[5]=='A': k.append('E5b 6コースA・A級5〜6人')
        if c==2 and pat[1]=='b' and na in (2,3): k.append('E6 2コースB・A級2〜3人')
        out.append(k)
    return out
for f in sorted(Path('/home/claude/root-score/ogr-data/raw').glob('*.json')):
    for r in json.loads(f.read_text())['races']:
        n=IDX.get((f.stem,r['j'],r['r']))
        if n is None or not r.get('ex'): continue
        K=R[n]; ex=r['ex']
        if len(ex)<30: continue
        s=sum(1/o for o in ex.values())
        pw=defaultdict(float); pt=defaultdict(float)
        for k,o in ex.items():
            a,b=k.split('-'); pw[a]+=1/o/s; pt[a]+=1/o/s; pt[b]+=1/o/s
        F=feats(K)
        for i,x in enumerate(K['boats']):
            b=str(x['b'])
            for key in F[i]:
                g=G[key]; g[0]+=1; g[1]+=pw[b]; g[2]+=x['pos']==1; g[3]+=pt[b]; g[4]+=x['pos']<=2; g[5]+=Z['Q1'][n,i]
print('2026/7〜12 締切時オッズ：実際÷市場（1着・2連対）、実際−基準モデル')
for k in sorted(G):
    n,mw,aw,mt,at,qw=G[k]
    print(f'{k}: {n}艇  1着 市場{mw/n*100:.1f}% 実際{aw/n*100:.1f}% ({aw/mw:.2f}) 基準{qw/n*100:.1f}%  | 2連対 市場{mt/n*100:.1f}% 実際{at/n*100:.1f}% ({at/mt:.2f})')
H=defaultdict(lambda:[0,0.,0.,0.,0.])
for f in sorted(Path('/home/claude/root-score/ogr-data/raw').glob('*.json')):
    for r in json.loads(f.read_text())['races']:
        n=IDX.get((f.stem,r['j'],r['r']))
        if n is None or not r.get('ex') or len(r['ex'])<30: continue
        ex=r['ex']; s=sum(1/o for o in ex.values()); pw=defaultdict(float); pt=defaultdict(float)
        for k,o in ex.items():
            a,b=k.split('-'); pw[a]+=1/o/s; pt[a]+=1/o/s; pt[b]+=1/o/s
        for x in R[n]['boats']:
            b=str(x['b']); g=H[x['c']]; g[0]+=1; g[1]+=pw[b]; g[2]+=x['pos']==1; g[3]+=pt[b]; g[4]+=x['pos']<=2
for c in sorted(H):
    n,mw,aw,mt,at=H[c]; print(f'{c}コース全体: 1着 {aw/mw:.2f}  2連対 {at/mt:.2f}')
