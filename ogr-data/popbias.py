# 選手の人気（オッズの見立て）と実際の着順のずれを、型ごと・月ごとに見る（12/14 Takuさんの案、締切オッズ 7/10〜12/13）
import json, datetime as dt
from pathlib import Path
from collections import defaultdict
import kfile
HK=defaultdict(list)
for f in sorted(Path('official/K').glob('K2[56]*.txt')):
    d='20'+f.stem[1:]
    try: rs=kfile.load(f)
    except Exception: continue
    for r in rs:
        for b,x in r['boats'].items(): HK[x['toban']].append((d, x['pos'].isdigit() and int(x['pos'])<=2))
def form(t,d):
    d0=(dt.datetime.strptime(d,'%Y%m%d')-dt.timedelta(days=30)).strftime('%Y%m%d')
    xs=[v for dd,v in HK.get(t,[]) if d0<=dd<d]
    return sum(xs)/len(xs) if len(xs)>=8 else None
STRONG={'04','07','08','09','17','21','23','24'}
G=defaultdict(lambda:defaultdict(lambda:[0,0.0,0,0.0,0]))  # n, imp_win, win, imp_top2, top2
for f in sorted(Path('raw').glob('*.json')):
    d=f.stem
    if d>'20261213': continue
    mon=d[4:6]
    bf=Path('before')/f.name
    BI={(x['j'],x['r']):x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    for r in json.loads(f.read_text())['races']:
        ex=r.get('ex'); B=r.get('b'); T=r.get('t') or {}; res=(r.get('res') or {}).get('2連単')
        if not ex or len(ex)<30 or not B or not res or not all(x in B for x in '123456'): continue
        q={k:1/v for k,v in ex.items() if v}; s=sum(q.values()); q={k:v/s for k,v in q.items()}
        w1,w2=res[0].split('-')
        bi=BI.get((r['j'],r['r'])) or {}; exv=bi.get('ex') or {}; best=min(exv,key=exv.get) if len(exv)==6 else None
        for b in '123456':
            iw=sum(v for k,v in q.items() if k[0]==b); it=sum(v for k,v in q.items() if b in k.split('-'))
            c=B[b]['c']; m2=B[b].get('m2') or 0
            tags=[]
            if b!='1' and c in('A1','A2') and 0<m2<30: tags.append('人気先行A級（2〜6号艇・A級・モーター30%未満）')
            elif b!='1' and c in('A1','A2'): tags.append('ほかのA級（2〜6号艇）')
            if c=='B1':
                fm=form(T.get(b),d)
                if fm is not None and fm>=0.45: tags.append('調子がA級並みのB1（影の実力）')
            if b=='1':
                tags.append(f'1号艇 {c}')
                tags.append('1号艇・強い8場' if r['j'] in STRONG else '1号艇・ほかの場')
                if best=='1': tags.append('1号艇・展示1位')
                tags.append('1号艇・人気'+('薄い(1着見立て40%未満)' if iw<0.4 else '中(40〜60%)' if iw<0.6 else '厚い(60%以上)'))
            if b!='1': tags.append('2〜6号艇・人気'+('薄い(1着見立て5%未満)' if iw<0.05 else '中(5〜15%)' if iw<0.15 else '厚い(15%以上)'))
            for t in tags:
                for key in (t,):
                    a=G[key][mon]; a[0]+=1; a[1]+=iw; a[2]+=(w1==b); a[3]+=it; a[4]+=(b in (w1,w2))
for k in G:
    tot=[sum(G[k][m][i] for m in G[k]) for i in range(5)]
    n,iw,w,it,t2=tot
    mw=sum(1 for m in G[k] if G[k][m][1] and G[k][m][2]/G[k][m][1]>1)
    mt=sum(1 for m in G[k] if G[k][m][3] and G[k][m][4]/G[k][m][3]>1)
    print(f"{k}: {n}走 1着 見立て{iw/n*100:.1f}%→実際{w/n*100:.1f}%（{w/iw:.2f}倍、上回った月{mw}/{len(G[k])}） 2着内 見立て{it/n*100:.1f}%→実際{t2/n*100:.1f}%（{t2/it:.2f}倍、上回った月{mt}/{len(G[k])}）")
