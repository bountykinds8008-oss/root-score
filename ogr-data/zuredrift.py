# ズレ（2連単 ÷ 3連単4点）が締切1分前→締切でどう動くか（12/14 Takuさんの案）
# live/YYYYMMDD.json の @1（1分前）と raw/YYYYMMDD.json（締切オッズ）がそろった日だけ使う
import json, glob, statistics as st
from pathlib import Path
from collections import defaultdict
rows = []
for lf in sorted(glob.glob('live/2*.json')):
    d = Path(lf).stem; rf = Path('raw') / f'{d}.json'
    if not rf.exists(): continue
    L = json.load(open(lf))['races']; R = {(r['j'], int(r['r'])): r for r in json.load(open(rf))['races']}
    for key, x in L.items():
        if not key.endswith('@1'): continue
        jr = key.split('@')[0]; j, rn = jr.split('-'); rr = R.get((j, int(rn)))
        if not rr or not rr.get('ex') or not rr.get('tri'): continue
        x3 = L.get(jr + '@3'); m3 = {(b['t'], b['k']): b for b in (x3['bets'] if x3 else [])}
        for b in x['bets']:
            if b['t'] != '2連単' or b['r'] < 1.5 or b['o'] > 150: continue
            a, c = b['k'].split('-'); legs = [rr['tri'].get(f'{a}-{c}-{z}') for z in '123456' if z not in (a, c)]
            eo = rr['ex'].get(b['k'])
            if None in legs or not eo: continue
            gc = eo * sum(1 / o for o in legs); b3 = m3.get((b['t'], b['k']))
            rows.append(dict(d=d, r=int(rn), head=a, o1=b['o'], g1=b['r'], oc=eo, gc=gc, g3=b3['r'] if b3 else None, pay=b['pay']))
print('日数', len({x['d'] for x in rows}), '点数', len(rows))
for x in rows:
    x['ratio'] = x['gc'] / x['g1']; x['keep'] = x['ratio'] >= 0.9; x['oratio'] = x['oc'] / x['o1']
    x['tratio'] = (x['oc'] / x['gc']) / (x['o1'] / x['g1'])
def grp(name, f):
    G = defaultdict(list)
    for x in rows: G[f(x)].append(x)
    print('--', name)
    for k in sorted(G, key=str):
        v = G[k]; n = len(v)
        print(f"  {k}: {n}点 縮まなかった{sum(x['keep'] for x in v)}点({sum(x['keep'] for x in v)/n*100:.0f}%) ズレ比{st.median(x['ratio'] for x in v):.2f} 2連単{st.median(x['oratio'] for x in v):.2f} 3連単合成{st.median(x['tratio'] for x in v):.2f} 的中{sum(x['pay']>0 for x in v)} 回収{sum(x['pay'] for x in v)/n:.0f}%")
grp('全体', lambda x: '全体')
grp('締切での動き', lambda x: '広がった' if x['ratio'] > 1.1 else '縮んだ' if x['ratio'] < 0.9 else 'ほぼ同じ')
grp('1分前のオッズ帯', lambda x: '1:〜10倍' if x['o1'] <= 10 else '2:10〜30倍' if x['o1'] <= 30 else '3:30〜50倍' if x['o1'] <= 50 else '4:50〜150倍')
grp('1分前のズレ', lambda x: '1:+50〜70%' if x['g1'] < 1.7 else '2:+70〜100%' if x['g1'] < 2 else '3:+100〜200%' if x['g1'] < 3 else '4:+200%以上')
grp('3分前→1分前', lambda x: '3分前なし' if x['g3'] is None else '縮んだ' if x['g1'] / x['g3'] < 0.9 else '広がった' if x['g1'] / x['g3'] > 1.1 else 'ほぼ同じ')
grp('頭の艇', lambda x: x['head'] + '号艇')
grp('レース番号', lambda x: '1:1〜4R' if x['r'] <= 4 else '2:5〜8R' if x['r'] <= 8 else '3:9〜12R')
