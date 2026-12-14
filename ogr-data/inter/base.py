import pickle, numpy as np
from collections import defaultdict
from scipy.optimize import minimize
R = pickle.load(open('races.pkl','rb'))
R.sort(key=lambda r: (r['d'], r['j'], r['r']))
K = 8
def lg(p): p = min(max(p, 1e-3), 1-1e-3); return np.log(p/(1-p))
CS = defaultdict(lambda: [0,0,0])   # (toban,course) -> n,w,t2
AS = defaultdict(lambda: [0,0,0])   # toban -> n,w,t2
CM = defaultdict(lambda: [0,0,0])   # course -> n,w,t2
X = np.zeros((len(R),6,4)); Y1 = np.zeros(len(R),int); Y2 = np.zeros(len(R),int)
i = 0; cur = None; pend = []
def flush():
    for r in pend:
        for x in r['boats']:
            w = x['pos']==1; t = x['pos']<=2
            for D,k in ((CS,(x['t'],x['c'])),(AS,x['t']),(CM,x['c'])):
                s=D[k]; s[0]+=1; s[1]+=w; s[2]+=t
for n, r in enumerate(R):
    if r['d'] != cur: flush(); pend=[]; cur=r['d']
    for x in r['boats']:
        c = x['c']; cm = CM[c]; mw = (cm[1]+1)/(cm[0]+6); mt = (cm[2]+2)/(cm[0]+6)
        s = CS[(x['t'],c)]; a = AS[x['t']]; am = (a[1]+K/6)/(a[0]+K)
        fw = (s[1]+K*mw)/(s[0]+K); ft = (s[2]+K*mt)/(s[0]+K)
        X[n,c-1] = [lg(fw), lg(ft), lg(am), np.log1p(s[0])]
        x['fw']=fw
        if x['pos']==1: Y1[n]=c-1
        if x['pos']==2: Y2[n]=c-1
    pend.append(r)
D = np.array([r['d'] for r in R])
has2 = np.array([any(x['pos']==2 for x in r['boats']) for r in R])
np.save('X.npy', X)
C = np.eye(6)[None,:,:].repeat(1,0)
def util(th, X):
    cd = np.concatenate([[0], th[:5]])
    U = cd[None,:] + X[:,:,0]*th[5] + X[:,:,1]*th[6] + X[:,:,2]*th[7] + X[:,:,0]*X[:,:,3]*th[8]/5
    U = U + (X[:,:,2]*th[9:15][None,:]) + X[:,:,2]**2*th[15]
    return U
W2=0
def nll(th, X, Y1, Y2, h2):
    U = util(th, X); m = U.max(1, keepdims=True); E = np.exp(U-m); S = E.sum(1)
    idx = np.arange(len(U))
    ll = (U[idx,Y1]-m[:,0]) - np.log(S)
    S2 = S - E[idx,Y1]
    ll2 = 0 if W2==0 else W2*np.where(h2, (U[idx,Y2]-m[:,0]) - np.log(np.maximum(S2,1e-300)), 0)
    return -(ll.sum()+np.sum(ll2))
tr = (D >= '20240401') & (D < '20250701')
th = minimize(nll, np.zeros(16), args=(X[tr],Y1[tr],Y2[tr],has2[tr]), method='L-BFGS-B').x
print('theta', np.round(th,3))
U = util(th, X); E = np.exp(U - U.max(1,keepdims=True)); P1 = E/E.sum(1,keepdims=True)
W2=1
th2 = minimize(nll, th, args=(X[tr],Y1[tr],Y2[tr],has2[tr]), method='L-BFGS-B').x
U2=util(th2,X); E2=np.exp(U2-U2.max(1,keepdims=True)); Q1=E2/E2.sum(1,keepdims=True)
# PL top2
P2 = np.zeros_like(P1)
for j in range(6):
    o = Q1/(1-Q1[:,j:j+1]); o[:,j]=0
    P2 += Q1[:,j:j+1]*o
PT = Q1 + P2
pickle.dump(dict(R=R, P1=P1, PT=PT, D=D, th=th), open('base.pkl','wb'))
te = (D >= '20250701')
for nm, m in (('前半',tr),('後半',te)):
    a1 = np.zeros_like(P1); a1[np.arange(len(R)),Y1]=1
    print(nm, m.sum(), 'logloss1', -np.log(P1[m][np.arange(m.sum()),Y1[m]]).mean().round(4), 'course-only', )
    # calibration
    for lo,hi in ((0,.1),(.1,.2),(.2,.4),(.4,.6),(.6,1)):
        s=(P1[m]>=lo)&(P1[m]<hi); print(f'  {lo}-{hi}: n{s.sum()} pred{P1[m][s].mean():.3f} act{a1[m][s].mean():.3f}')

for nm, m in (('前半',tr),('後半',te)):
    at = np.zeros_like(P1)
    for n in np.where(m)[0]:
        for x in R[n]['boats']:
            if x['pos']<=2: at[n,x['c']-1]=1
    for lo,hi in ((0,.2),(.2,.4),(.4,.6),(.6,.8),(.8,1)):
        s_=(PT[m]>=lo)&(PT[m]<hi); print(f' top2 {nm} {lo}-{hi}: n{s_.sum()} pred{PT[m][s_].mean():.3f} act{at[m][s_].mean():.3f}')
