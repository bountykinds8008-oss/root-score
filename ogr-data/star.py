# 有名選手（全国勝率7.5以上）が1人だけいるレースで、本人と残り5艇の評価のバランス
import json
from pathlib import Path
from collections import defaultdict
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    S = defaultdict(lambda: [0.0, 0.0, 0, 0, 0, 0, 0])
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex') or not r['res'].get('2連単'): continue
            ex, tri, B, w2 = r['ex'], r['tri'], r['b'], r['res']['2連単']
            if not all(x in B for x in '123456'): continue
            stars = [b for b in '123456' if (B[b]['gw'] or 0) >= 7.5]
            if len(stars) > 1: continue
            s = sum(1 / o for o in ex.values())
            for b in '123456':
                if not stars: k = 'スターなしのレース（比較用）'
                elif b == stars[0]: k = 'スター本人（' + ('1号艇' if b == '1' else '2〜6号艇') + '）'
                else: k = 'スターのいるレースの残り5艇（スターが' + ('1号艇' if stars[0] == '1' else '2〜6号艇') + '）'
                x = S[k]
                x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
                x[1] += sum(1 / o for kk, o in ex.items() if b in kk.split('-')) / s
                x[2] += w2[0][0] == b; x[3] += b in w2[0].split('-'); x[4] += 1
            if stars:
                for pair, eo in ex.items():
                    a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                    if None in legs or eo > 150: continue
                    g = eo * sum(1 / o for o in legs)
                    if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                    k2 = 'ズレ目：スターを含まない' if stars[0] not in (a, bb) else 'ズレ目：スターを含む'
                    x = S[k2]; x[5] += 100; x[6] += w2[1] if w2[0] == pair else 0; x[4] += 1
    print(name)
    for k, (p1, p2, w1, t2, n, c, bk) in sorted(S.items()):
        if c: print(f'  {k}: {c//100}点 回収率{bk/c*100:.0f}%')
        else: print(f'  {k}: {n}艇 1着 {w1/p1:.2f} 2着以内 {t2/p2:.2f}（実際÷見立て）')
