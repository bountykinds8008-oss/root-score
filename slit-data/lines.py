# SLITの「100%を超えるライン」探し：点数の帯ごと・買い目の絞り方ごとの回収率
import json, glob
from collections import defaultdict
from pathlib import Path
RAW = {}
for f in glob.glob('ogr-data/raw/*.json'):
    d = json.load(open(f))
    for r in d['races']: RAW[(d['hd'], r['j'], r['r'])] = r
recs = []
for f in sorted(glob.glob('slit-data/days/*.json')):
    d = json.load(open(f))
    for x in d['recs']:
        if not x.get('res') or not x['res'].get('k'): continue
        j = x['k'].split('-')[0].zfill(2)
        x['raw'] = RAW.get((d['hd'], j, x['r'])); x['hd'] = d['hd']; recs.append(x)
print('レース', len(recs), 'うちオッズあり', sum(1 for x in recs if x['raw']))
def roi(lbl, rows):
    n = sum(c for c, _ in rows); b = sum(p for _, p in rows)
    if n: print(f'  {lbl}: {len(rows)}レース {n}点 回収率{b/n*100:.1f}%')
def buy(x, ts, cond=lambda t, o: True):
    tri = (x['raw'] or {}).get('tri', {})
    pick = [t for t in ts if cond(t, tri.get(t))]
    pay = x['res']['pay'] if x['res']['k'] in pick else 0
    return (len(pick) * 100, pay) if pick else None
halves = [('前半', lambda x: x['hd'] <= '20261124'), ('後半', lambda x: x['hd'] > '20261124')]
print('■ 堅い8点（点数の帯）')
for lo, hi in [(0, 60), (60, 70), (70, 80), (80, 90), (90, 101)]:
    for h, fn in halves:
        roi(f'{lo}〜{hi-1}点 {h}', [r for r in (buy(x, x['tK']) for x in recs if lo <= x['kata'] < hi and fn(x)) if r])
print('■ 荒れ20点（点数の帯）')
for lo, hi in [(0, 40), (40, 50), (50, 60), (60, 70), (70, 101)]:
    for h, fn in halves:
        roi(f'{lo}〜{hi-1}点 {h}', [r for r in (buy(x, x['tA']) for x in recs if lo <= x['are'] < hi and fn(x)) if r])
print('■ 荒れ20点のうち、オッズで絞る')
for omin, omax in [(30, 80), (80, 150), (150, 300), (300, 9999)]:
    for h, fn in halves:
        roi(f'{omin}〜{omax}倍だけ {h}', [r for r in (buy(x, x['tA'], lambda t, o: o and omin <= o < omax) for x in recs if x['raw'] and fn(x)) if r])
print('■ 堅い8点のうち、オッズで絞る')
for omin, omax in [(0, 10), (10, 20), (20, 40), (40, 9999)]:
    for h, fn in halves:
        roi(f'{omin}〜{omax}倍だけ {h}', [r for r in (buy(x, x['tK'], lambda t, o: o and omin <= o < omax) for x in recs if x['raw'] and fn(x)) if r])

print('■ オッズの差の基本の買い方（2連単ズレ+50%・150倍まで・外す4形）を、SLITの点数で分けると')
def gapbets(x):
    r = x['raw']; ex, tri, B, w = r['ex'], r['tri'], r.get('b') or {}, r['res'].get('2連単')
    out = []
    for pair, eo in ex.items():
        a, b = pair.split('-')
        legs = [tri.get(f'{a}-{b}-{y}') for y in '123456' if y not in (a, b)]
        if None in legs or eo > 150: continue
        g = eo * sum(1 / v for v in legs)
        if g < 1.5 or a == '6' or g >= 3 or (B.get(a) or {}).get('c') == 'B2' or b == '1': continue
        out.append((100, w[1] if w and w[0] == pair else 0))
    return out
for key, bands in [('kata', [(0, 70), (70, 90), (90, 101)]), ('are', [(0, 40), (40, 60), (60, 101)])]:
    for lo, hi in bands:
        for h, fn in halves:
            rows = [y for x in recs if x['raw'] and lo <= x[key] < hi and fn(x) for y in gapbets(x)]
            n = len(rows); b = sum(p for _, p in rows)
            if n: print(f'  {"堅い" if key=="kata" else "荒れ"}{lo}〜{hi-1}点 {h}: {n}点 的中{sum(1 for _,p in rows if p)} 回収率{b/n:.1f}%')
