# 雨・ナイター（視界が悪いとき）に、市場の見立てがずれるか
import json
from pathlib import Path
from collections import defaultdict
NIGHT = {'01', '07', '12', '15', '19', '20', '21', '24'}   # ナイター場
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    S = defaultdict(lambda: [0.0, 0, 0, 0, 0])
    tot = [0, 0]
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        bf = Path('before') / f.name
        BI = {(x['j'], x['r']): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex') or not r['res'].get('2連単'): continue
            ex, tri, B, w2 = r['ex'], r['tri'], r['b'], r['res']['2連単']
            if not all(x in B for x in '123456'): continue
            bi = BI.get((r['j'], r['r'])) or {}
            sky = bi.get('sky')
            if not sky: continue
            night = r['j'] in NIGHT and r['r'] >= 7
            keys = ['雨' if sky == '雨' else '晴・曇り'] + (['ナイター後半（7R〜）'] if night else ['昼のレース'])
            if sky == '雨' and night: keys.append('雨×ナイター')
            s = sum(1 / o for o in ex.values())
            for k in keys:
                x = S[k]; x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == '1') / s; x[1] += w2[0][0] == '1'; x[2] += 1
            for pair, eo in ex.items():
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                p = w2[1] if w2[0] == pair else 0
                for k in keys: x = S[k]; x[3] += 100; x[4] += p
    print(name)
    for k, (p1, w1, n, c, b) in S.items(): print(f'  {k}: {n}レース 1号艇の1着 実際÷見立て {w1/p1:.2f} ／ ズレ目 {c//100}点 回収率{b/max(c,1)*100:.0f}%')
