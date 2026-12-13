# 2着を守る選手：コース別の「2着だけの率（2連対率−1着率）」が平均の1.3倍以上 ／ 攻めて崩れる選手：1着率は平均以上だが2着だけの率は平均の0.7倍以下
import json, statistics as st
from pathlib import Path
from collections import defaultdict
CS = {k: v for k, v in json.load(open('racers/course.json')).items() if isinstance(v, dict)}
ok = lambda v, c: v['top3'][c] > 0 and v['entry'][c] >= 5
avgw = {c: st.mean([v['win'][c] for v in CS.values() if ok(v, c)]) for c in range(1, 7)}
avg2 = {c: st.mean([v['top2'][c] - v['win'][c] for v in CS.values() if ok(v, c)]) for c in range(1, 7)}
def typ(t, c):
    v = CS.get(t)
    if not v or not ok(v, c): return None
    w, s2 = v['win'][c], v['top2'][c] - v['win'][c]
    if s2 >= avg2[c] * 1.3: return '守る型'
    if w >= avgw[c] and s2 <= avg2[c] * 0.7: return '攻めて崩れる型'
    return None
for name, lo, hi in [('11〜12月', '20261110', '20261210'), ('10〜11月', '20261010', '20261109')]:
    S = defaultdict(lambda: [0.0, 0, 0, 0, 0])
    for f in sorted(Path('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
            ex, tri, B, T, w2 = r['ex'], r['tri'], r['b'], r['t'], r['res']['2連単']
            if not all(x in B for x in '123456'): continue
            s = sum(1 / o for o in ex.values())
            for b in '123456':
                k = typ(T.get(b), int(b))
                if not k: continue
                x = S[k]; x[0] += sum(1 / o for kk, o in ex.items() if kk[2] == b) / s; x[1] += w2[0][2] == b; x[2] += 1
                for pair, eo in ex.items():
                    if pair[2] != b: continue
                    a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                    if None in legs or eo > 150: continue
                    g = eo * sum(1 / o for o in legs)
                    if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                    x[3] += 100; x[4] += w2[1] if w2[0] == pair else 0
    print(name)
    for k, (p, w, n, c, bk) in S.items(): print(f'  {k}: {n}艇 2着の実際÷見立て {w/p:.2f} ／ 2着に置いたズレ目 {c//100}点 回収率{bk/max(c,1)*100:.0f}%')
