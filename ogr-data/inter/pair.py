import pickle, numpy as np
from collections import defaultdict
B=pickle.load(open('base.pkl','rb')); R,D=B['R'],B['D']; Z=pickle.load(open('resid.pkl','rb')); RW,RT=Z['RW'],Z['RT']
tr=(D>='20240401')&(D<'20250701'); te=D>='20250701'
S={0:defaultdict(lambda:[0,0.,0.]),1:defaultdict(lambda:[0,0.,0.])}
for n,r in enumerate(R):
    h = 0 if tr[n] else 1 if te[n] else None
    if h is None: continue
    bs=r['boats']
    for i in range(6):
        for j in range(i+1,6):
            k=(bs[i]['t'],bs[j]['t'])  # 内,外
            s=S[h][k]; s[0]+=1; s[1]+=RT[n,i]; s[2]+=RT[n,j]
for kk in (6,8,10):
    for shrink in (10,):
        xs=[];ys=[];ws=[]
        for k,s in S[0].items():
            if s[0]<kk: continue
            t=S[1].get(k)
            if not t or t[0]<5: continue
            # 内側艇の2連対残差（ペア効果）
            xs.append(s[1]/(s[0]+shrink)); ys.append(t[1]/t[0]); ws.append(t[0])
            xs.append(s[2]/(s[0]+shrink)); ys.append(t[2]/t[0]); ws.append(t[0])
        xs,ys,ws=map(np.array,(xs,ys,ws))
        b=np.sum(ws*(xs-np.average(xs,weights=ws))*(ys-np.average(ys,weights=ws)))/np.sum(ws*(xs-np.average(xs,weights=ws))**2)
        # bootstrap-ish se
        res=ys-np.average(ys,weights=ws)-b*(xs-np.average(xs,weights=ws))
        se=np.sqrt(np.sum(ws**2*(xs-np.average(xs,weights=ws))**2*res**2))/np.sum(ws*(xs-np.average(xs,weights=ws))**2)
        top=xs>=np.quantile(xs,.9); bot=xs<=np.quantile(xs,.1)
        print(f'前半{kk}回以上の組 {len(xs)//2}組: 前半の推定→後半の傾き {b:+.3f}±{2*se:.3f} / 上位10%の後半残差 {np.average(ys[top],weights=ws[top])*100:+.2f}% 下位10% {np.average(ys[bot],weights=ws[bot])*100:+.2f}%  (後半の出会い {ws[top].sum()}/{ws[bot].sum()})')
