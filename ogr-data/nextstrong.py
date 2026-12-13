# 強い選手（A1）のすぐ外側にいるB級の選手は、本人の実力以上に2着に来るか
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
            s = sum(1 / o for o in ex.values())
            for b in '3456':
                inn = str(int(b) - 1)
                if B[b]['c'] not in ('B1', 'B2'): continue
                if B[inn]['c'] == 'A1' and inn in '2345': k = f'A1（{inn}号艇）のすぐ外のB級'
                elif B[inn]['c'] in ('B1', 'B2'): k = 'B級のすぐ外のB級（比較用）'
                else: continue
                k = k if 'A1' not in k else 'A1のすぐ外のB級（' + ('3・4号艇' if b in '34' else '5・6号艇') + '）'
                p1 = sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
                p2 = sum(1 / o for kk, o in ex.items() if kk[2] == b) / s
                x = S[k]; x[0] += p1; x[1] += p2; x[2] += w2[0][0] == b; x[3] += w2[0][2] == b; x[4] += 1
                for pair, eo in ex.items():
                    if b not in pair.split('-'): continue
                    a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                    if None in legs or eo > 150: continue
                    g = eo * sum(1 / o for o in legs)
                    if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                    x[5] += 100; x[6] += w2[1] if w2[0] == pair else 0
    print(name)
    for k, (p1, p2, w1, w2_, n, c, bk) in sorted(S.items()):
        print(f'  {k}: {n}艇 1着 {w1/p1:.2f} 2着 {w2_/p2:.2f}（実際÷見立て） ／ その艇が入るズレ目 {c//100}点 {bk/max(c,1)*100:.0f}%')
