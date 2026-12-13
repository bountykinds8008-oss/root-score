# 選手ごとの「くせ」：オッズの見立てより勝つ（または勝たない）選手は、次の月も同じか？
# 片方の月で選手ごとのズレを測り、もう片方の月で当てはまるかを見る（両方向）
import json
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent
def load(lo, hi):
    out = []
    for f in sorted((ROOT / 'raw').glob('*.json')):
        if not lo <= f.stem <= hi: continue
        for r in json.loads(f.read_text())['races']:
            if not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
            ex = r['ex']; s = sum(1 / o for o in ex.values())
            win = defaultdict(float); top2 = defaultdict(float)
            for k, o in ex.items(): win[k[0]] += 1 / o / s; top2[k[0]] += 1 / o / s; top2[k[2]] += 1 / o / s
            w = r['res']['2連単'][0]
            for b, t in (r['t'] or {}).items():
                out.append((t, win.get(b, 0), w[0] == b, top2.get(b, 0), b in (w[0], w[2])))
    return out
def measure(rows, K=15):
    d = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])
    for t, pw, aw, p2, a2 in rows:
        x = d[t]; x[0] += 1; x[1] += pw; x[2] += aw; x[3] += p2; x[4] += a2
    # 2着内の「実際−見立て」を、レース数に応じて縮める
    return {t: (x[4] - x[3]) / (x[0] + K) for t, x in d.items()}, d
M1, M2 = load('20261110', '20261210'), load('20261010', '20261109')
for (na, A), (nb, Bm) in [(('11〜12月で測る', M1), ('10〜11月で確かめる', M2)), (('10〜11月で測る', M2), ('11〜12月で確かめる', M1))]:
    bias, _ = measure(A)
    vals = sorted(bias.values()); q = lambda p: vals[int(len(vals) * p)]
    lo_, hi_ = q(0.1), q(0.9)
    g = defaultdict(lambda: [0, 0.0, 0])
    for t, pw, aw, p2, a2 in Bm:
        if t not in bias: continue
        k = '見立てより来る選手（上位1割）' if bias[t] >= hi_ else '見立てより来ない選手（下位1割）' if bias[t] <= lo_ else 'その他'
        x = g[k]; x[0] += 1; x[1] += p2; x[2] += a2
    print(na, '→', nb)
    for k, (n, p2, a2) in g.items(): print(f'  {k}: {n}走 2着内 見立て{p2/n*100:.1f}%→実際{a2/n*100:.1f}%（{a2/p2:.2f}）')
