# 攻める力の強い選手（2〜6号艇のA1）が2人以上いるレースで、B級の選手が見立てより上に来るか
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
            na = sum(B[b]['c'] == 'A1' for b in '23456')
            grp = 'A1が2人以上（2〜6号艇）' if na >= 2 else 'A1が0〜1人（比較用）'
            s = sum(1 / o for o in ex.values())
            for b in '123456':
                if b == '1': k = grp + '・1号艇'
                elif B[b]['c'] in ('B1', 'B2'): k = grp + '・B級（2〜6号艇）'
                else: continue
                x = S[k]
                x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
                x[1] += sum(1 / o for kk, o in ex.items() if b in kk.split('-')) / s
                x[2] += w2[0][0] == b; x[3] += b in w2[0].split('-'); x[4] += 1
                for pair, eo in ex.items():
                    if b not in pair.split('-'): continue
                    a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                    if None in legs or eo > 150: continue
                    g = eo * sum(1 / o for o in legs)
                    if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                    x[5] += 100; x[6] += w2[1] if w2[0] == pair else 0
    print(name)
    for k, (p1, p2, w1, t2, n, c, bk) in sorted(S.items()):
        print(f'  {k}: {n}艇 1着 {w1/p1:.2f} 2着以内 {t2/p2:.2f}（実際÷見立て） ／ その艇が入るズレ目 {c//100}点 {bk/max(c,1)*100:.0f}%')
