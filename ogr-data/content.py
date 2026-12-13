# 着順と内容のズレ：前走「4〜6着だがスタートは1・2番手（内容が良い負け）」と「2着だがスターtは5・6番手（内容の悪い2着）」の、次走の評価
import json
from pathlib import Path
from collections import defaultdict
import kfile
LAST = defaultdict(list)  # toban -> [(date, rno, 区分)]
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        sts = {b: x['st'] for b, x in r['boats'].items() if x['st'] is not None and not x['F']}
        if len(sts) < 6: continue
        rk = {b: i + 1 for i, b in enumerate(sorted(sts, key=sts.get))}
        for b, x in r['boats'].items():
            pos = int(x['pos']) if x['pos'].isdigit() else 6
            if pos >= 4 and rk[b] <= 2: k = '前走：内容の良い負け（4〜6着・ST1〜2番手）'
            elif pos >= 4 and rk[b] >= 5: k = '前走：内容も悪い負け（4〜6着・ST5〜6番手）'
            elif pos == 2 and rk[b] >= 5: k = '前走：内容の悪い2着（ST5〜6番手）'
            elif pos == 2 and rk[b] <= 2: k = '前走：内容も良い2着（ST1〜2番手）'
            else: k = None
            LAST[x['toban']].append((d, r['r'], k))
for t in LAST: LAST[t].sort()
def prev(t, d, rno):
    xs = [k for dd, rr, k in LAST.get(t, []) if (dd, rr) < (d, rno)]
    return xs[-1] if xs else None
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261012': continue
    h = '前半（10/12〜11/10）' if f.stem < '20261111' else '後半（11/11〜12/10）'
    for r in json.loads(f.read_text())['races']:
        if not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
        ex, T, w2 = r['ex'], r['t'], r['res']['2連単']; s = sum(1 / o for o in ex.values())
        for b in '123456':
            k = prev(T.get(b), f.stem, r['r'])
            if not k: continue
            x = S[h][k]
            x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
            x[1] += sum(1 / o for kk, o in ex.items() if b in kk.split('-')) / s
            x[2] += w2[0][0] == b; x[3] += b in w2[0].split('-'); x[4] += 1
for h, D in S.items():
    print(h)
    for k, (p1, p2, w1, t2, n) in sorted(D.items()): print(f'  {k}: {n}艇 次走 1着 {w1/p1:.2f} 2着以内 {t2/p2:.2f}（実際÷見立て）')
