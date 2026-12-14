# チルト跳ねの艇がいるレースの3連単（倍率の上限なし）：高いオッズの目は見立てより来るか（12/15 Takuさんの案、締切オッズ 7/10〜12/13）
import json
from pathlib import Path
from collections import defaultdict
G = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0.0]))
def band(o): return '1:〜50倍' if o <= 50 else '2:50〜150倍' if o <= 150 else '3:150〜500倍' if o <= 500 else '4:500〜1000倍' if o <= 1000 else '5:1000倍超'
for f in sorted(Path('raw').glob('*.json')):
    d = f.stem
    if d > '20261213': continue
    bf = Path('before') / f.name
    if not bf.exists(): continue
    BI = {(x['j'], int(x['r'])): x for x in json.loads(bf.read_text())['races']}
    mon = d[4:6]
    for r in json.loads(f.read_text())['races']:
        tri = r.get('tri'); res = (r.get('res') or {}).get('3連単'); bi = BI.get((r['j'], int(r['r'])))
        if not tri or len(tri) < 120 or not res or not bi or not bi.get('tilt'): continue
        q = {k: 1 / v for k, v in tri.items() if v}; s = sum(q.values())
        tl = bi['tilt']; mx = max((tl.get(b) or 0) for b in '23456')
        up = [b for b in '23456' if (tl.get(b) or 0) >= 1.0]
        lv = 'チルト+2.0以上' if mx >= 2.0 else 'チルト+1.0〜1.5' if mx >= 1.0 else 'チルト跳ねなし'
        for k, o in tri.items():
            hit = res[0] == k; p = res[1] if hit else 0
            a, b, c = k.split('-')
            tags = [f'{lv}｜全部の目｜{band(o)}']
            if up and a not in up and a != '1' and b not in up and b != '1':
                tags.append(f'{lv}｜チルト艇と1号艇が2着までに入らない目｜{band(o)}')
                tags.append(f'{lv}｜チルト艇と1号艇が2着までに入らない目｜全部')
            if not up and a != '1' and b != '1':
                tags.append(f'{lv}｜1号艇が2着までに入らない目｜全部')
            for t in tags:
                x = G[t][mon]; x[0] += 1; x[1] += hit; x[2] += p; x[3] += q[k] / s
for k in sorted(G):
    n, h, p, iq = [sum(G[k][m][i] for m in G[k]) for i in range(4)]
    up = sum(1 for m in G[k] if G[k][m][2] >= G[k][m][0] * 100)
    print(f'{k}: {n}点 的中{h}（見立て{iq:.0f}本、{h/iq:.2f}倍） 100円均一 回収{p/n:.0f}% 利益{p-n*100:+,}円 100%以上の月{up}/{len(G[k])}')
