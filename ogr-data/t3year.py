import re, datetime as dt
from pathlib import Path
from collections import defaultdict
S = defaultdict(lambda: defaultdict(lambda: [0, 0])); N = defaultdict(int)
VS = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: [0, 0])))
for f in sorted(Path('official/K').glob('K*.txt')):
    d = dt.date(2000 + int(f.stem[1:3]), int(f.stem[3:5]), int(f.stem[5:7]))
    if d.year < 2022: continue
    j = None
    for l in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1); continue
        m = re.match(r'^\s+[３3]連単\s+([1-6]-[1-6]-[1-6])\s+(\d+)', l)
        if m:
            N[d.year] += 1; S[m.group(1)][d.year][1] += int(m.group(2)); VS[j][m.group(1)][d.year][1] += int(m.group(2))
for y in N: print(y, N[y], 'レース')
YS = [2022, 2023, 2024, 2025, 2026]
rows = []
for c, v in S.items():
    r = [v[y][1] / N[y] for y in YS]; tot = sum(v[y][1] for y in YS) / sum(N[y] for y in YS)
    rows.append((tot, c, r))
rows.sort(reverse=True)
print('3連単の目ごと、毎レース100円買った回収率（上位12と下位6）')
for tot, c, r in rows[:12] + rows[-6:]: print(f'  {c}: 合計{tot:.0f}% 年ごと ' + ' '.join(f'{x:.0f}' for x in r) + f'  100%以上の年{sum(x>=100 for x in r)}')
