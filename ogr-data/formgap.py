# 級別と直近の実力（過去30日・90日の2連対率）のズレ：先の情報を使わず、そのレースより前の成績だけで計算
import json, sys, datetime as dt
from pathlib import Path
from collections import defaultdict
import kfile
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 30
hist = defaultdict(list)   # toban -> [(date, top2)]
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            if x['pos'].isdigit(): hist[x['toban']].append((d, int(x['pos']) <= 2))
            else: hist[x['toban']].append((d, False))
for t in hist: hist[t].sort()
def form(t, d):
    d0 = (dt.datetime.strptime(d, '%Y%m%d') - dt.timedelta(days=DAYS)).strftime('%Y%m%d')
    xs = [v for dd, v in hist.get(t, []) if d0 <= dd < d]
    return (sum(xs) / len(xs), len(xs)) if len(xs) >= 8 else (None, len(xs))
kd = sorted('20' + f.stem[1:] for f in Path('official/K').glob('K*.txt'))
start = (dt.datetime.strptime(kd[0], '%Y%m%d') + dt.timedelta(days=DAYS)).strftime('%Y%m%d')
print('K', kd[0], '〜', kd[-1], f'／{DAYS}日の成績が使えるのは {start} 以降')
months = {}
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < start: continue
    m = f.stem[:6]
    S = months.setdefault(m, defaultdict(lambda: [0.0, 0, 0, 0, 0]))
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex') or not r.get('t'): continue
        ex, tri, B, rs, T = r['ex'], r['tri'], r['b'], r['res'], r['t']
        if not all(x in B for x in '123456') or not rs.get('2連単'): continue
        s = sum(1 / o for o in ex.values())
        w2 = rs['2連単']
        for b in '123456':
            fm, n = form(T.get(b), f.stem)
            if fm is None: continue
            c = B[b]['c']
            if c in ('B1', 'B2') and fm >= 0.45: k = f'{c}なのに調子がA級並み（2連対45%以上）'
            elif c in ('A1', 'A2') and fm < 0.25: k = f'{c}なのに調子がB級並み（2連対25%未満）'
            else: continue
            mk = sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
            x = S[k]; x[0] += mk; x[1] += w2[0][0] == b; x[2] += 1
            # 頭で買う目（ズレあり）
            for pair, eo in ex.items():
                if pair[0] != b: continue
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                x[3] += 100; x[4] += w2[1] if w2[0] == pair else 0
for m, S in months.items():
    print(m)
    for k, (mk, w, n, c, bk) in sorted(S.items()):
        print(f'  {k}: {n}艇 1着 実際÷見立て {w/mk:.2f}' + (f' ／ ズレ買い目（頭） {c//100}点 回収率{bk/c*100:.0f}%' if c else ''))
