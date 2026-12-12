# 隠れフライングの選手（今期F0・前期Fあり）は、オッズの見立てより来ないか／2連単のズレに足すと
import json
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent
SF = json.loads((ROOT / 'racers' / 'seasonf.json').read_text())
A = ('A1', 'A2')
def bad(B, x): return x != '1' and B[x]['c'] in A and 0 < B[x]['m2'] < 30
def stake(B, a, b, g, eo):
    if g >= 3: return 1
    has = any(bad(B, x) for x in B)
    byA = (3 if g >= 2 else 2) if has and not bad(B, a) and not bad(B, b) else 1
    byG = 3 if g >= 2 else (2 if g >= 1.7 else 1)
    return min(3, max(byA, byG) + 1) if eo <= 50 else 1
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    HF = {}
    for f in (ROOT / 'hidf').glob('*.json'):
        if lo <= f.stem <= hi:
            for x in json.loads(f.read_text())['races']: HF[(f.stem, x['j'], x['r'])] = x['f']
    C = defaultdict(lambda: [0, 0.0, 0, 0.0, 0]); P = defaultdict(lambda: [0, 0])
    for f in sorted((ROOT / 'raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            cf = HF.get((f.stem, r['j'], r['r']))
            if not cf or not r.get('t') or not r.get('ex') or not r.get('b'): continue
            ex, tri, B, w = r['ex'], r['tri'], r['b'], r['res'].get('2連単')
            if not w: continue
            def kind(b):
                t = r['t'].get(b); pf = SF.get(t)
                if cf.get(b, 0) >= 1: return '今期F持ち'
                if pf and pf >= 1: return '隠れF（今期F0・前期Fあり）'
                return 'Fなし'
            s = sum(1 / o for o in ex.values()); win = defaultdict(float); t2 = defaultdict(float)
            for k, o in ex.items(): win[k[0]] += 1 / o / s; t2[k[0]] += 1 / o / s; t2[k[2]] += 1 / o / s
            for b in B:
                c = C[kind(b)]; c[0] += 1; c[1] += win.get(b, 0); c[2] += w[0][0] == b; c[3] += t2.get(b, 0); c[4] += b in (w[0][0], w[0][2])
            for pair, eo in ex.items():
                a, b = pair.split('-')
                if a not in B or b not in B: continue
                legs = [tri.get(f'{a}-{b}-{y}') for y in '123456' if y not in (a, b)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / v for v in legs)
                if g < 1.5 or a == '6' or B[a]['c'] == 'B2' or b == '1': continue
                p = w[1] if w[0] == pair else 0; u = stake(B, a, b, g, eo)
                hid = lambda y: kind(y).startswith('隠れ')
                for k, uu in [('今のまま', u), ('頭が隠れFなら外す', 0 if hid(a) else u), ('1・2着に隠れFがいたら外す', 0 if hid(a) or hid(b) else u), ('頭が隠れFなら100円', 1 if hid(a) else u)]:
                    if uu: P[k][0] += 100 * uu; P[k][1] += p * uu
    print(name)
    for k, (n, pw, aw, p2, a2) in sorted(C.items()):
        print(f'  {k}: {n}艇 1着 {aw/max(pw,1e-9):.2f}  2着内 {a2/max(p2,1e-9):.2f}（実際÷見立て）')
    for k, (c, bk) in P.items(): print(f'  [2連単] {k}: 利益{bk-c:+,}円 回収率{bk/max(c,1)*100:.1f}%')
