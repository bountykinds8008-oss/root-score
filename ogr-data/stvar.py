# スタートのばらつき：選手ごとに、そのレースより前の最大30走のSTの標準偏差で分ける（Fは除く）
import json, statistics as stt
from pathlib import Path
from collections import defaultdict
import kfile
H = defaultdict(list)
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            if x['st'] is not None and x['st'] > 0 and not x['F']: H[x['toban']].append((d, x['st']))
ALL = sorted(stt.pstdev([v for _, v in xs[-30:]]) for xs in H.values() if len(xs) >= 12)
Q = (ALL[len(ALL) // 3], ALL[2 * len(ALL) // 3])
print('ばらつきの区切り', [round(q, 3) for q in Q])
def kind(t, d):
    xs = [v for dd, v in H.get(t, []) if dd < d][-30:]
    if len(xs) < 12: return None
    sd = stt.pstdev(xs)
    return '安定（下位3分の1）' if sd <= Q[0] else 'ばらつき大（上位3分の1）' if sd >= Q[1] else '中間'
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261101': continue
    half = '11月' if f.stem < '20261201' else '12月(1〜10日)'
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex') or not r.get('t'): continue
        ex, tri, B, rs, T = r['ex'], r['tri'], r['b'], r['res'], r['t']
        if not all(x in B for x in '123456') or not rs.get('2連単'): continue
        s = sum(1 / o for o in ex.values()); w2 = rs['2連単']
        for b in '123456':
            k0 = kind(T.get(b), f.stem)
            if not k0: continue
            for k in (k0 + ('・イン1〜3' if b in '123' else '・ダッシュ4〜6'),):
                x = S[half][k]; x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s; x[1] += w2[0][0] == b; x[2] += 1
                for pair, eo in ex.items():
                    if pair[0] != b: continue
                    a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                    if None in legs or eo > 150: continue
                    g = eo * sum(1 / o for o in legs)
                    if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                    x[3] += 100; x[4] += w2[1] if w2[0] == pair else 0
for h, D in S.items():
    print(h)
    for k, (mk, w, n, c, bk) in sorted(D.items()):
        print(f'  {k}: {n}艇 1着 実際÷見立て {w/mk:.2f}' + (f' ／ 頭のズレ目 {c//100}点 回収率{bk/c*100:.0f}%' if c else ''))
