# 場ごとのズレの出やすさ（ズレのあるレースの割合・ズレの大きさ）と、出やすさで場をまとめたときの回収率
import json, statistics as st
from pathlib import Path
from collections import defaultdict
N = {'01':'桐生','02':'戸田','03':'江戸川','04':'平和島','05':'多摩川','06':'浜名湖','07':'蒲郡','08':'常滑','09':'津','10':'三国','11':'びわこ','12':'住之江','13':'尼崎','14':'鳴門','15':'丸亀','16':'児島','17':'宮島','18':'徳山','19':'下関','20':'若松','21':'芦屋','22':'福岡','23':'唐津','24':'大村'}
def run(lo, hi):
    V = defaultdict(lambda: [0, 0, [], 0, 0, 0])
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex') or not r['res'].get('2連単'): continue
            ex, tri, B, w2 = r['ex'], r['tri'], r['b'], r['res']['2連単']
            if not all(x in B for x in '123456'): continue
            v = V[r['j']]; v[0] += 1; has = False
            for pair, eo in ex.items():
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                has = True; v[2].append(g); v[3] += 100; v[4] += w2[1] if w2[0] == pair else 0; v[5] += w2[0] == pair
            v[1] += has
    return V
A = run('20261110', '20261210'); Bm = run('20261010', '20261109')
rows = []
for j in N:
    a, b = A.get(j), Bm.get(j)
    if not a or not b or not a[0] or not b[0]: continue
    rows.append((N[j], a[1] / a[0], b[1] / b[0], st.median(a[2]) if a[2] else 0, st.median(b[2]) if b[2] else 0))
fa = [x[1] for x in rows]; fb = [x[2] for x in rows]
import math
ma, mb = st.mean(fa), st.mean(fb)
cor = sum((x - ma) * (y - mb) for x, y in zip(fa, fb)) / math.sqrt(sum((x - ma) ** 2 for x in fa) * sum((y - mb) ** 2 for y in fb))
print(f'ズレのあるレースの割合：11〜12月と10〜11月の場ごとの相関 {cor:.2f}（1に近いほど、場の性格として毎月同じ）')
for nm, x, y, ga, gb in sorted(rows, key=lambda z: -(z[1] + z[2])):
    print(f'  {nm}: ズレのあるレース {x*100:.0f}%／{y*100:.0f}%  ズレの大きさ（真ん中） +{(ga-1)*100:.0f}%／+{(gb-1)*100:.0f}%')
# 出やすさで3グループ（2ヶ月の平均で分ける）
avg = {nm: (x + y) / 2 for nm, x, y, _, _ in rows}
order = sorted(avg, key=avg.get, reverse=True)
G = {nm: ('ズレが多い8場' if i < 8 else 'ふつうの8場' if i < 16 else 'ズレが少ない8場') for i, nm in enumerate(order)}
for label, V in [('11〜12月', A), ('10〜11月', Bm)]:
    S = defaultdict(lambda: [0, 0, 0])
    for j, v in V.items():
        if N[j] not in G: continue
        x = S[G[N[j]]]; x[0] += v[3]; x[1] += v[4]; x[2] += v[5]
    print(label, '  '.join(f'{k} {b/c*100:.0f}%（{c//100}点・的中{h}）' for k, (c, b, h) in S.items()))
print('グループ:', {k: [nm for nm in order if G[nm] == k] for k in ['ズレが多い8場', 'ふつうの8場', 'ズレが少ない8場']})
