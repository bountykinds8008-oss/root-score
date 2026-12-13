# 新しい案：みんなが軽く見ている「地味な1号艇」を、ズレと重ねて厚くする／拾う
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parent
A = ('A1', 'A2'); STRONG = {'04', '07', '08', '09', '17', '21', '23', '24'}
def bad(B, x): return x != '1' and B[x]['c'] in A and 0 < B[x]['m2'] < 30
def base(B, a, b, g, eo):
    has = any(bad(B, x) for x in B)
    byA = (3 if g >= 2 else 2) if has and not bad(B, a) and not bad(B, b) else 1
    byG = 3 if g >= 2 else (2 if g >= 1.7 else 1)
    return min(3, max(byA, byG) + 1) if eo <= 50 else 1
def cond(kind, r, B, bi, a):
    if a != '1': return False
    ex1 = bi and len(bi.get('ex', {})) == 6 and min(bi['ex'], key=bi['ex'].get) == '1'
    st = r['j'] in STRONG
    b1 = B['1']['c'] == 'B1'
    return {'展示1位': ex1, '強い場': st, 'B1': b1, 'どれか': ex1 or st or b1}[kind]
KINDS = ['展示1位', '強い場', 'B1', 'どれか']
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S = {'今のまま': [0, 0, 0]}
    for k in KINDS: S[f'上乗せ:{k}'] = [0, 0, 0]; S[f'拾う(+30〜50%):{k}'] = [0, 0, 0]
    for f in sorted((ROOT / 'raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        BI = {}
        bf = ROOT / 'before' / f.name
        if bf.exists():
            for x in json.loads(bf.read_text())['races']: BI[(x['j'], x['r'])] = x
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex'): continue
            ex, tri, B, w = r['ex'], r['tri'], r['b'], r['res'].get('2連単')
            if not all(x in B for x in '123456'): continue
            bi = BI.get((r['j'], r['r']))
            for pair, eo in ex.items():
                a, b = pair.split('-')
                legs = [tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in (a, b)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / v for v in legs)
                if a == '6' or g >= 3 or B[a]['c'] == 'B2' or b == '1': continue
                p = w[1] if w and w[0] == pair else 0
                if g >= 1.5:
                    u = base(B, a, b, g, eo)
                    for k in S:
                        uu = u
                        if k.startswith('上乗せ') and cond(k.split(':')[1], r, B, bi, a): uu = min(3, u + 1)
                        S[k][0] += 100 * uu; S[k][1] += p * uu; S[k][2] += 1
                elif g >= 1.3:
                    for k in KINDS:
                        if cond(k, r, B, bi, a):
                            x = S[f'拾う(+30〜50%):{k}']; x[0] += 100; x[1] += p; x[2] += 1
    print(name)
    c0, b0, _ = S['今のまま']
    for k, (c, bk, n) in S.items():
        print(f'  {k}: 使った{c:,}円 利益{bk-c:+,}円 回収率{bk/c*100:.1f}%')
