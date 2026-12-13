# レースの格（A1の人数で代用：4人以上＝SG・G1級）と女子戦（6人とも女子）で、ズレの出方と回収率を比べる
import json
from pathlib import Path
from collections import defaultdict
import fan
SEX = {}
for fn in ['official/fan/fan2604.txt', 'official/fan/fan2610.txt']:
    for x in fan.load(fn): SEX[x['toban']] = x['sex']
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    S = defaultdict(lambda: [0, 0, 0, 0, 0])
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
            ex, tri, B, T, w2 = r['ex'], r['tri'], r['b'], r['t'], r['res']['2連単']
            if not all(x in B for x in '123456'): continue
            na1 = sum(B[b]['c'] == 'A1' for b in '123456')
            women = all(SEX.get(T.get(b)) == 2 for b in '123456')
            k = '女子戦（6人とも女子）' if women else 'A1が4人以上（SG・G1級）' if na1 >= 4 else 'A1が2〜3人' if na1 >= 2 else 'A1が0〜1人（一般戦）'
            x = S[k]; x[0] += 1
            n = 0
            for pair, eo in ex.items():
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                n += 1; x[2] += 100; x[3] += w2[1] if w2[0] == pair else 0; x[4] += w2[0] == pair
            x[1] += n > 0
    print(name)
    for k, (races, withgap, c, b, h) in sorted(S.items()):
        print(f'  {k}: {races}レース ズレのあるレース{withgap/races*100:.0f}% ／ ズレ目 {c//100}点 的中{h} 回収率{b/max(c,1)*100:.0f}%')
