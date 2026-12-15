# 5年分の公式成績から、節の何日目・最終日・2連単/2連複の払戻を足す（12/15）。出力 /tmp/claude-0/k5b.pkl
import re, pickle, datetime as dt
from pathlib import Path
Z = str.maketrans('０１２３４５６７８９', '0123456789')
X = {}; prev = {}
for f in sorted(Path('official/K').glob('K*.txt')):
    d = dt.date(2000 + int(f.stem[1:3]), int(f.stem[3:5]), int(f.stem[5:7]))
    if d < dt.date(2021, 10, 20): continue
    j = None; cur = None; title = {}; nday = {}
    for l in f.read_text(encoding='utf-8').splitlines():
        m = re.match(r'^(\d\d)KBGN', l)
        if m: j = m.group(1); continue
        m = re.match(r'^.+?［成績］\s+\d+/\s*\d+\s+(.+?)\s+第\s*(\d+)日', l)
        if m and j: title[j] = m.group(1); nday[j] = int(m.group(2)); continue
        m = re.match(r'^.+?［成績］\s+\d+/\s*\d+\s+(.+?)\s+最終日', l)
        if m and j: title[j] = m.group(1); nday[j] = 99; continue
        m = re.match(r'^\s{2,4}(\d{1,2})R\s', l)
        if m and j and 'H' in l: cur = (d, j, int(m.group(1))); X[cur] = {'nday': nday.get(j), 'title': title.get(j, '')}; continue
        if cur is None: continue
        m = re.match(r'^\s+[２2]連単\s+([1-6]-[1-6])\s+(\d+)', l)
        if m: X[cur]['t2'] = (m.group(1), int(m.group(2))); continue
        m = re.match(r'^\s+[２2]連複\s+([1-6]-[1-6])\s+(\d+)', l)
        if m: X[cur]['q2'] = (m.group(1), int(m.group(2))); continue
# 最終日：同じ場で翌日も同じ大会名のレースがあるか
keys = {}
for (d, j, r), v in X.items(): keys[(d, j)] = v['title']
for (d, j, r), v in X.items():
    v['last'] = keys.get((d + dt.timedelta(days=1), j)) != v['title']
    v['first'] = keys.get((d - dt.timedelta(days=1), j)) != v['title']
pickle.dump(X, open('/tmp/claude-0/k5b.pkl', 'wb'))
import collections
print(len(X), collections.Counter((v['first'], v['last']) for v in X.values()).most_common(4))
