# 同じ日の1走目で失敗（5・6着）した選手の2走目：市場の見立てと比べて巻き返すか。選手ごとの「巻き返し型・繰り返し型」も過去から作る
import json, re
from pathlib import Path
from collections import defaultdict
import kfile
DAY = defaultdict(list)   # (date, toban) -> [(rno, jcd, pos)]
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            pos = int(x['pos']) if x['pos'].isdigit() else 6
            DAY[(d, x['toban'])].append((r['r'], r['j'], pos))
# 選手ごとの過去：1走目5・6着→2走目3着以内の割合
HIST = defaultdict(list)
for (d, t), xs in sorted(DAY.items()):
    xs.sort()
    if len(xs) >= 2 and xs[0][2] >= 5: HIST[t].append((d, xs[1][2] <= 3))
def typ(t, d):
    h = [v for dd, v in HIST.get(t, []) if dd < d]
    if len(h) < 3: return None
    rt = sum(h) / len(h)
    return '巻き返し型' if rt >= 0.6 else '繰り返し型' if rt <= 0.25 else '普通'
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261016': continue
    h = '前半（10/16〜11/15）' if f.stem < '20261116' else '後半（11/16〜12/10）'
    for r in json.loads(f.read_text())['races']:
        if not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
        ex, T, w2 = r['ex'], r['t'], r['res']['2連単']; s = sum(1 / o for o in ex.values())
        for b in '123456':
            xs = sorted(DAY.get((f.stem, T.get(b)), []))
            if len(xs) < 2 or xs[1][0] != r['r'] or xs[1][1] != r['j']: continue   # この艇の2走目のレース
            if xs[0][2] < 5: continue
            for k in ['1走目5・6着の選手の2走目（全体）', typ(T.get(b), f.stem)]:
                if not k: continue
                x = S[h][k]
                x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
                x[1] += sum(1 / o for kk, o in ex.items() if b in kk.split('-')) / s
                x[2] += w2[0][0] == b; x[3] += b in w2[0].split('-'); x[4] += 1
for h, D in S.items():
    print(h)
    for k, (p1, p2, w1, t2, n) in D.items(): print(f'  {k}: {n}艇 1着 {w1/p1:.2f} 2着内 {t2/p2:.2f}（実際÷見立て）')
