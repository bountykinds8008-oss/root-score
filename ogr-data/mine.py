# ズレ目の中で、負けている条件・とても勝っている条件を総当たり（1条件と2条件の組み合わせ）。片方で見つけてもう片方で確かめる
import json, itertools
from collections import defaultdict
def load(p): return json.load(open(p))
A, B = load('/tmp/claude-0/bets_a.json'), load('/tmp/claude-0/bets_b.json')
def stats(R):
    S = defaultdict(lambda: [0, 0, 0])   # 点, 購入, 払戻
    for mon, u, p, f in R:
        items = sorted(f.items())
        keys = [(a,) for a in items] + list(itertools.combinations(items, 2))
        for k in keys:
            x = S[k]; x[0] += 1; x[1] += 100 * u; x[2] += p * u
    return S
SA, SB = stats(A), stats(B)
def name(k): return ' かつ '.join(f'{a}={b}' for a, b in k)
for title, S1, S2 in (('7/10〜12/10で見つけて 2025/11〜2026/7 で確かめる', SA, SB), ('2025/11〜2026/7で見つけて 7/10〜12/10 で確かめる', SB, SA)):
    print('==', title)
    lose = [(k, v) for k, v in S1.items() if v[0] >= 150 and v[2] / v[1] < 0.80]
    ok = []
    for k, v in lose:
        w = S2.get(k)
        if w and w[0] >= 100 and w[2] / w[1] < 1.0: ok.append((w[2] - w[1], k, v, w))
    ok.sort()
    print(f'  負け条件の候補 {len(lose)}個 → もう片方でも100%未満 {len(ok)}個（損の大きい順）')
    for d, k, v, w in ok[:15]:
        print(f'   {name(k)}: 見つけた期間 {v[0]}点 {v[2]/v[1]*100:.0f}% ／ 確かめた期間 {w[0]}点 {w[2]/w[1]*100:.0f}%（{w[2]-w[1]:+,}円）')
    win = [(k, v) for k, v in S1.items() if v[0] >= 150 and v[2] / v[1] > 1.7]
    ok2 = sorted([(w[2] - w[1], k, v, w) for k, v in win if (w := S2.get(k)) and w[0] >= 100 and w[2] / w[1] > 1.4], reverse=True)
    print(f'  勝ち条件の候補 {len(win)}個 → もう片方でも140%超 {len(ok2)}個')
    for d, k, v, w in ok2[:10]:
        print(f'   {name(k)}: 見つけた期間 {v[0]}点 {v[2]/v[1]*100:.0f}% ／ 確かめた期間 {w[0]}点 {w[2]/w[1]*100:.0f}%（{w[2]-w[1]:+,}円）')
