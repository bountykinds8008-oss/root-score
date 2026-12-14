import pickle, numpy as np
from collections import defaultdict
B = pickle.load(open('base.pkl','rb')); R,P1,PT,D = B['R'],B['P1'],B['PT'],B['D']
tr = (D >= '20240401') & (D < '20250701'); te = D >= '20250701'
N=len(R)
A1=np.zeros((N,6)); AT=np.zeros((N,6))
for n,r in enumerate(R):
    for x in r['boats']:
        A1[n,x['c']-1]=x['pos']==1; AT[n,x['c']-1]=x['pos']<=2
def calib(P,A):
    bins=np.minimum((P*20).astype(int),19); Q=P.copy()
    for c in range(6):
        for b in range(20):
            s=tr[:,None]&(bins==b)
            s[:, [k for k in range(6) if k!=c]]=False
            if s.sum()>50: Q[:,c][bins[:,c]==b]=A[:,c][s[:,c]].mean()
    return Q
Q1=calib(P1,A1); QT=calib(PT,AT)
RW=A1-Q1; RT=AT-QT
pickle.dump(dict(RW=RW,RT=RT,Q1=Q1,QT=QT),open('resid.pkl','wb'))
print('残差平均 前半/後半 1着', RW[tr].mean().round(4), RW[te].mean().round(4), ' 2連対', RT[tr].mean().round(4), RT[te].mean().round(4))
def rep(name, groups):
    # groups: dict key -> list of (n,c) ; report train/test mean residual
    print(f'\n== {name}')
    for k in sorted(groups, key=str):
        L=groups[k]
        out=[]
        for nm,m in (('前半',tr),('後半',te)):
            ii=[(n,c) for n,c in L if m[n]]
            if len(ii)<300: out.append(f'{nm} n{len(ii)} -'); continue
            ns=np.array([a for a,b in ii]); cs=np.array([b for a,b in ii])
            w=RW[ns,cs]; t=RT[ns,cs]
            out.append(f'{nm} n{len(ii)} 1着{w.mean()*100:+.2f}±{w.std()/np.sqrt(len(w))*200:.2f} 2連対{t.mean()*100:+.2f}±{t.std()/np.sqrt(len(t))*200:.2f}')
        print(' ',k,' | '.join(out))
# ② 隣同士：内側の隣の強さ(fw) と 外側の隣
G=defaultdict(list); G2=defaultdict(list)
for n,r in enumerate(R):
    bs=r['boats']
    for i,x in enumerate(bs):
        if i>0:
            q=bs[i-1]['fw']; G[(f'{x["c"]}コース','内隣が強い' if q>=0.25 else '内隣が弱い' if q<0.08 else '内隣ふつう')].append((n,i))
        if i<5:
            q=bs[i+1]['fw']; G2[(f'{x["c"]}コース','外隣が強い' if q>=0.20 else '外隣が弱い' if q<0.05 else '外隣ふつう')].append((n,i))
rep('② 内側の隣の強さ（その艇の残差）', G); rep('② 外側の隣の強さ（その艇の残差）', G2)
# ③ 同じ支部が隣
G=defaultdict(list)
for n,r in enumerate(R):
    bs=r['boats']
    for i,x in enumerate(bs):
        if not x['br']: continue
        inn = i>0 and bs[i-1]['br']==x['br']; out= i<5 and bs[i+1]['br']==x['br']
        G[(f'{x["c"]}コース', '内隣が同支部' if inn else '-', '外隣が同支部' if out else '-')].append((n,i))
rep('③ 同じ支部が隣', G)
# ④ A級の人数・位置
G=defaultdict(list)
for n,r in enumerate(R):
    bs=r['boats']
    if any(x['cl'] is None for x in bs): continue
    pat=''.join('A' if x['cl'].startswith('A') else 'b' for x in bs)
    na=pat.count('A')
    for i,x in enumerate(bs):
        G[(f'{x["c"]}コース', f'A級{na}人', 'この艇A' if pat[i]=='A' else 'この艇B')].append((n,i))
rep('④ A級の人数', G)
G=defaultdict(list)
for n,r in enumerate(R):
    bs=r['boats']
    if any(x['cl'] is None for x in bs): continue
    pat=''.join('A' if x['cl'].startswith('A') else 'b' for x in bs)
    G[('1コース', pat)].append((n,0))
rep('④ 並び方ごとの1コースの残差', {k:v for k,v in G.items() if len(v)>=1500})
