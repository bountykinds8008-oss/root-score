# 当地巧者：当地勝率が全国勝率よりかなり高い選手は、オッズの見立てより来るか／ズレと組み合わせると
import json
from pathlib import Path
from collections import defaultdict
A = ('A1', 'A2')
def bad(B, x): return x != '1' and B[x]['c'] in A and 0 < B[x]['m2'] < 30
def stake(B, a, b, g, eo):
    if g >= 3: return 1
    has = any(bad(B, x) for x in B)
    byA = (3 if g >= 2 else 2) if has and not bad(B, a) and not bad(B, b) else 1
    byG = 3 if g >= 2 else (2 if g >= 1.7 else 1)
    return min(3, max(byA, byG) + 1) if eo <= 50 else 1
def lab(i):
    if not i['lw'] or not i['gw']: return None
    d = i['lw'] - i['gw']
    return '当地でかなり強い(+1.0以上)' if d >= 1.0 else '当地で強い(+0.5〜1.0)' if d >= 0.5 else '当地で弱い(-0.5以下)' if d <= -0.5 else '普通'
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    C = defaultdict(lambda: [0, 0.0, 0]); P = defaultdict(lambda: [0, 0])
    for f in sorted(Path(__file__).resolve().parent.joinpath('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex'): continue
            ex, tri, B, w = r['ex'], r['tri'], r['b'], r['res'].get('2連単')
            if not w: continue
            hp = defaultdict(float); s = sum(1 / o for o in ex.values())
            for k, o in ex.items(): hp[k[0]] += 1 / o / s
            for b, i in B.items():
                l = lab(i)
                if l: c = C[l]; c[0] += 1; c[1] += hp.get(b, 0); c[2] += w[0][0] == b
            for pair, eo in ex.items():
                a, b = pair.split('-')
                if a not in B or b not in B: continue
                legs = [tri.get(f'{a}-{b}-{y}') for y in '123456' if y not in (a, b)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / v for v in legs)
                if g < 1.5 or a == '6' or B[a]['c'] == 'B2' or b == '1': continue
                p = w[1] if w[0] == pair else 0; u = stake(B, a, b, g, eo)
                la = lab(B[a]) or ''
                for k, uu in [('今のまま', u),
                              ('頭が当地で強い(+0.5以上)なら1段上げ', min(3, u + 1) if '強い' in la else u),
                              ('頭が当地で弱いなら買わない', 0 if '弱い' in la else u),
                              ('頭が当地で弱いなら100円', 1 if '弱い' in la else u)]:
                    if uu: P[k][0] += 100 * uu; P[k][1] += p * uu
    print(name)
    for k, (n, pm, a) in sorted(C.items()): print(f'  {k}: {n}艇 1着 見立て{pm/n*100:.1f}%→実際{a/n*100:.1f}%（{a/pm:.2f}）')
    for k, (c, bk) in P.items(): print(f'  [2連単] {k}: 利益{bk-c:+,}円 回収率{bk/c*100:.1f}%')
