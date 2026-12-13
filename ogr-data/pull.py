# スタートが引っ張られるか：左隣（内側）の艇がスタートの速くて安定した選手のとき、自分のSTはいつもより速くなるか
import json, statistics as stt
from pathlib import Path
from collections import defaultdict
import kfile
R = []
H = defaultdict(list)
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        cs = {x['course']: (b, x) for b, x in r['boats'].items() if x['course']}
        R.append((d, r, cs))
        for b, x in r['boats'].items():
            if x['st'] is not None and not x['F'] and x['st'] > 0: H[x['toban']].append((d, x['st']))
for t in H: H[t].sort()
def prof(t, d):
    xs = [v for dd, v in H.get(t, []) if dd < d][-30:]
    return (stt.mean(xs), stt.pstdev(xs)) if len(xs) >= 12 else None
A = defaultdict(list)
for d, r, cs in R:
    for c in range(2, 7):
        if c not in cs or c - 1 not in cs: continue
        b, x = cs[c]; bl, xl = cs[c - 1]
        if x['st'] is None or x['F'] or x['st'] <= 0: continue
        me, lf = prof(x['toban'], d), prof(xl['toban'], d)
        if not me or not lf: continue
        kind = '左隣が速くて安定' if lf[0] <= 0.13 and lf[1] <= 0.055 else '左隣が遅いか不安定' if lf[0] >= 0.17 or lf[1] >= 0.075 else None
        if not kind: continue
        grp = '4コース' if c == 4 else '5・6コース' if c >= 5 else '2・3コース'
        A[(grp, kind)].append(x['st'] - me[0])
print('自分のST − 自分のいつもの平均ST（マイナス＝いつもより速い）')
for k in sorted(A): xs = A[k]; print(f'  {k[0]} {k[1]}: {len(xs)}回 平均 {stt.mean(xs):+.3f}秒')
# 市場の評価：4号艇（4コース）が速くて安定したスタートの選手のとき、5・6号艇と4号艇の評価
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0, 0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261101': continue
    h = '11月' if f.stem < '20261201' else '12月(1〜10日)'
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
        ex, tri, B, T, w2 = r['ex'], r['tri'], r['b'], r['t'], r['res']['2連単']
        p4 = prof(T.get('4'), f.stem)
        if not p4: continue
        kind = '4号艇が速くて安定' if p4[0] <= 0.13 and p4[1] <= 0.055 else '4号艇が遅いか不安定' if p4[0] >= 0.17 or p4[1] >= 0.075 else None
        if not kind: continue
        s = sum(1 / o for o in ex.values())
        for b in '456':
            x = S[h][f'{kind}・{b}号艇']
            x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
            x[1] += sum(1 / o for kk, o in ex.items() if b in kk.split('-')) / s
            x[2] += w2[0][0] == b; x[3] += b in w2[0].split('-'); x[4] += 1
            for pair, eo in ex.items():
                if b not in pair.split('-'): continue
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                if None in legs or eo > 150 or not all(z in B for z in '123456'): continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                x[5] += 100; x[6] += w2[1] if w2[0] == pair else 0
for h, D in S.items():
    print(h)
    for k, (p1, p2, w1, t2, n, c, bk) in sorted(D.items()):
        print(f'  {k}: {n}艇 1着 {w1/p1:.2f} 2着以内 {t2/p2:.2f}（実際÷見立て） ／ その艇が入るズレ目 {c//100}点 {bk/max(c,1)*100:.0f}%')
