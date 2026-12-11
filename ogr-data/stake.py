# 金額の決め方の比較（基本の買い方 v5 の目だけが対象）
import json
from pathlib import Path
A = ('A1', 'A2')
def bad(B, x): return x != '1' and B[x]['c'] in A and 0 < B[x]['m2'] < 30
def arule(B, a, b, g):
    has = any(bad(B, x) for x in B)
    return ((3 if g >= 2 else 2) if has and not bad(B, a) and not bad(B, b) else 1)
RULES = {
  '一律100円': lambda B, a, b, g, eo: 1,
  '今（A級で200・300円）': lambda B, a, b, g, eo: arule(B, a, b, g),
  'ズレで：+70%以上200円・+100%以上300円': lambda B, a, b, g, eo: 3 if g >= 2 else (2 if g >= 1.7 else 1),
  'ズレで：+100%以上200円': lambda B, a, b, g, eo: 2 if g >= 2 else 1,
  'A級×ズレ（大きい方・最大300円）': lambda B, a, b, g, eo: max(arule(B, a, b, g), 3 if g >= 2 else (2 if g >= 1.7 else 1)),
  'A級＋ズレ+100%で1段上げ（最大300円）': lambda B, a, b, g, eo: min(3, arule(B, a, b, g) + (1 if g >= 2 and arule(B, a, b, g) == 1 else 0)),
  '期待値に比例（ズレ%÷50%×100円・最大300円）': lambda B, a, b, g, eo: min(3, max(1, round((g - 1) / 0.5))),
  '低オッズほど厚く（30倍まで200円）': lambda B, a, b, g, eo: 2 if eo <= 30 else 1,
}
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    S = {k: [0, 0] for k in RULES}
    for f in sorted(Path(__file__).resolve().parent.joinpath('raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('b') or not r.get('ex'): continue
            ex, tri, B, w = r['ex'], r['tri'], r['b'], r['res'].get('2連単')
            for pair, eo in ex.items():
                a, b = pair.split('-')
                if a not in B or b not in B: continue
                legs = [tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in (a, b)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / v for v in legs)
                if g < 1.5 or a == '6' or g >= 3 or B[a]['c'] == 'B2' or b == '1': continue
                p = w[1] if w and w[0] == pair else 0
                for k, fn in RULES.items():
                    u = fn(B, a, b, g, eo); S[k][0] += 100 * u; S[k][1] += p * u
    print(name)
    for k, (c, bk) in S.items(): print(f'  {k}: 使った{c:,}円 利益{bk-c:+,}円 回収率{bk/c*100:.1f}%')
