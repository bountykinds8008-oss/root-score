# 番組（レース番号・レースの種類）ごとの1号艇1着率・配当と、締切オッズに織り込まれているか（12/14 Takuさんの案）
import re, json, sys
from pathlib import Path
Z2H=str.maketrans('０１２３４５６７８９','0123456789')
out=[]
for f in sorted(Path('official/K').glob('K*.txt')):
    d='20'+f.stem[1:]; jcd=None; pay={}; cur=None
    for line in f.read_text(encoding='utf-8').splitlines():
        m=re.match(r'^(\d\d)KBGN',line)
        if m: jcd=m.group(1); pay={}; continue
        m=re.match(r'^\s+(\d{1,2})R\s+(\d-\d-\d)\s+(\d+)\s',line)
        if m and jcd: pay[int(m.group(1))]=(m.group(2),int(m.group(3))); continue
        m=re.match(r'^\s{2,4}(\d{1,2})R\s+(\S.*?)\s+H(\d+)m',line)
        if m and jcd:
            r=int(m.group(1)); name=m.group(2).replace('　','').strip().translate(Z2H)
            p=pay.get(r)
            cur={'d':d,'j':jcd,'r':r,'name':name,'tri':p[0] if p else None,'pay':p[1] if p else None,'fixed':'進入固定' in line}
            out.append(cur)
print(len(out)); 
from collections import Counter


import json, statistics as st, re
from collections import defaultdict
K=out
def cat(x):
    n=x['name']
    if x['fixed'] or '進入固定' in n: return '進入固定'
    if '優勝戦' in n and '準' not in n: return '優勝戦'
    if '準優' in n: return '準優勝戦'
    if 'ドリーム' in n or '選抜' in n: return 'ドリーム・選抜'
    if '特選' in n or '特賞' in n or '特別' in n: return '特選・特賞'
    if n in ('予選',): return '予選'
    if n in ('一般','一般戦'): return '一般'
    return '名前つき企画レース'
def summ(rows):
    v=[x for x in rows if x['pay']]
    n=len(v); w1=sum(x['tri'][0]=='1' for x in v); ban=sum(x['pay']>=10000 for x in v)
    return f"{n:>6}R 1号艇1着{w1/n*100:5.1f}% 3連単中央値{st.median(x['pay'] for x in v):>6,.0f}円 万舟{ban/n*100:5.1f}%"
print('== 2024/1〜2026/12 全レース（Kファイル）')
G=defaultdict(list)
for x in K: G[x['r']].append(x)
for r in sorted(G): print(f'{r:>2}R',summ(G[r]))
G=defaultdict(list)
for x in K: G[cat(x)].append(x)
for k in G: print(k,summ(G[k]))
CATS={f"{x['d']}-{x['j']}-{x['r']}":cat(x) for x in K}

import json
from pathlib import Path
from collections import defaultdict
C=CATS
def rg(r): return '1R' if r==1 else '2〜4R' if r<=4 else '5〜8R' if r<=8 else '9〜10R' if r<=10 else '11〜12R'
A=defaultdict(lambda:defaultdict(float)); B=defaultdict(lambda:defaultdict(float))
for f in sorted(Path('raw').glob('*.json')):
    d=f.stem
    if d>'20261213': continue
    for r in json.loads(f.read_text())['races']:
        ex=r.get('ex'); res=r.get('res') or {}; w=res.get('2連単')
        if not ex or not w or len(ex)<30: continue
        q={k:1/v for k,v in ex.items() if v}; s=sum(q.values())
        p1=sum(v for k,v in q.items() if k[0]=='1')/s
        cat=C.get(f"{d}-{r['j']}-{int(r['r'])}",'不明')
        for key,T in ((rg(int(r['r'])),A),(cat,B)):
            t=T[key]; t['n']+=1; t['p1']+=p1; t['w1']+=w[0][0]=='1'
            for k,o in ex.items():
                hit=w[0]==k; pay=w[1] if hit else 0
                band='1頭' if k[0]=='1' else ('穴(50倍超)' if o>50 else '中(〜50倍)')
                t[band+'c']+=100; t[band+'b']+=pay
for name,T in (('レース番号',A),('レースの種類',B)):
    print('==',name)
    for k,t in sorted(T.items(), key=lambda kv: str(kv[0])):
        n=t['n']
        print(f"  {k}: {int(n)}R オッズから見た1号艇1着{t['p1']/n*100:.1f}% 実際{t['w1']/n*100:.1f}% (比{t['w1']/t['p1']:.2f}) ／ 均一買いの回収率 1頭{t['1頭b']/t['1頭c']*100:.0f}% 中{t['中(〜50倍)b']/t['中(〜50倍)c']*100:.0f}% 穴{t['穴(50倍超)b']/t['穴(50倍超)c']*100:.0f}%")
