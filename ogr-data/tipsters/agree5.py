# エッジの買い目（2連単・2連複）を、予想家が「同じ並び（1着・2着）」を買っていたかで分けて回収率を出す（12/17）
# 予想家の3連単 a-b-x・2連単 a-b を持っていれば 2連単 a-b に「同意」、a-b か b-a を1・2着に持っていれば 2連複 a=b に「同意」
# 使い方：python agree5.py <キャッシュのフォルダ>（score5.py のあとで）
import sys, pickle, json
from pathlib import Path
from collections import defaultdict
OG = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(OG / 'tipsters'))
import kpay
S = Path(sys.argv[1]); rows = pickle.load(open(S / 'picks5.pkl', 'rb')); ED = pickle.load(open(S / 'edge5.pkl', 'rb'))
rk = json.loads((OG / 'tipsters/ranking5.json').read_text(encoding='utf-8'))['rows']; ROI = {x['who']: x for x in rk}
TOP = {w for w, x in ROI.items() if x['y2']['pts'] >= 300}
P = defaultdict(lambda: defaultdict(set))   # (日,場,R) → 人 → 1・2着の並び
for who, d, j, r, typ, c, *_ in rows:
    if typ in ('3連単', '2連単'): P[(d, j, r)][who].add(c[:3])
    elif typ == '2連複': P[(d, j, r)][who].update({c[0] + '-' + c[2], c[2] + '-' + c[0]})
KP = {}
def res(d, j, r):
    if d not in KP:
        f = OG / 'official/K' / f'K{d[2:]}.txt'; KP[d] = kpay.load(f) if f.exists() else {}
    return KP[d].get((j, r))
A = defaultdict(lambda: [0, 0, 0])
for k, ed in ED.items():
    if k not in P: continue
    R = res(*k)
    if not R: continue
    for (typ, c), stake in ed.items():
        if typ not in ('2連単', '2連複'): continue
        win, pay = R[typ]; back = pay * stake // 100 if c == win else 0
        pairs = {c} if typ == '2連単' else {c[0] + '-' + c[2], c[2] + '-' + c[0]}
        for who, have in P[k].items():
            tag = ('上位' if who in TOP else 'その他') + ('・同意' if pairs & have else '・不同意')
            a = A[tag]; a[0] += 1; a[1] += stake; a[2] += back
            a = A['人ごと ' + who + ('・同意' if pairs & have else '・不同意')]; a[0] += 1; a[1] += stake; a[2] += back
for t, a in sorted(A.items()):
    if a[0] >= 5: print(t, a[0], '点', a[1], '円', round(a[2] / a[1] * 100, 1), '%')
