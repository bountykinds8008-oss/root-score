# 選手のコース得意・苦手の検証（枠番＝コースとみなす）
import json, sys, statistics as st
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent
C = json.loads((ROOT / 'racers' / 'course.json').read_text())
A = ('A1', 'A2')
def load(lo, hi):
    return [r for f in sorted((ROOT / 'raw').glob('*.json')) if lo <= f.stem <= hi
            for r in json.loads(f.read_text())['races'] if r.get('b') and r.get('ex') and r.get('t')]
def heads(ex):
    p = defaultdict(float)
    for k, o in ex.items(): p[k[0]] += 1 / o
    s = sum(p.values()); return {k: v / s for k, v in p.items()}
# 同じコースのA級の平均（3連対率）
avg = {}
for c in range(1, 7):
    xs = [v['top3'][c] for t, v in C.items() if t != '_updated' and v['entry'][c] >= 5]
    avg[c] = st.mean(xs) if xs else 0
def form(r, b):  # その艇の選手の、そのコースの得意度（3連対率の平均との差）
    t = (r['t'] or {}).get(b); v = C.get(t)
    if not v or v['entry'][int(b)] < 3: return None
    return v['top3'][int(b)] - avg[int(b)]
def label(d):
    return None if d is None else ('苦手' if d <= -12 else ('得意' if d >= 12 else '普通'))
def calib(races):
    g = defaultdict(lambda: [0, 0.0, 0])
    for r in races:
        w = r['res'].get('2連単'); win = w[0][0] if w else None
        if not win: continue
        hp = heads(r['ex'])
        for b, info in r['b'].items():
            lb = label(form(r, b))
            if not lb: continue
            k = ('A級' if info['c'] in A else 'B級', '1号艇' if b == '1' else '2-6号艇', lb)
            x = g[k]; x[0] += 1; x[1] += hp.get(b, 0); x[2] += (win == b)
    for k in sorted(g):
        n, pm, a = g[k]
        if n >= 100: print(f'  {k[0]} {k[1]} コース{k[2]}: {n}艇 市場{pm/n*100:.1f}% 実際{a/n*100:.1f}% 実際÷市場 {a/pm:.2f}')
def gapx(races, th, cond):
    n = h = bk = 0
    for r in races:
        ex, tri, w = r['ex'], r['tri'], r['res'].get('2連単')
        for pair, eo in ex.items():
            a, b = pair.split('-'); legs = [tri.get(f'{a}-{b}-{x}') for x in '123456' if x not in (a, b)]
            if None in legs or eo > 150 or eo * sum(1 / v for v in legs) < th or not cond(r, a, b): continue
            p = w[1] if w and w[0] == pair else 0; n += 1; h += p > 0; bk += p
    return n, h, bk
weakA = lambda r, b: r['b'][b]['c'] in A and label(form(r, b)) == '苦手'
conds = {
  'ズレだけ': lambda r, a, b: True,
  '頭・2着に苦手コースのA級を入れない（その艇がいるレース）': lambda r, a, b: any(weakA(r, x) for x in r['b']) and not weakA(r, a) and not weakA(r, b),
  '頭が得意コースの選手': lambda r, a, b: label(form(r, a)) == '得意',
  '頭が苦手コースでない': lambda r, a, b: label(form(r, a)) not in ('苦手',),
}
for name, lo, hi in [('11/10〜12/10', '20261110', '20261210'), ('10/10〜11/09', '20261010', '20261109')]:
    races = load(lo, hi); print(f'■ {name}：{len(races)}レース')
    if not races: continue
    calib(races)
    for th in (1.3, 1.5):
        for k, c in conds.items():
            n, h, bk = gapx(races, th, c)
            print(f'  ズレ+{round((th-1)*100)}% {k}: {n}点 的中{h} 回収率{bk/max(n,1):.1f}%')
