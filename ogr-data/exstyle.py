# 展示タイムと実戦のズレ：選手ごとに「展示の順位」と「本番の着順」の差を、そのレースより前の成績だけで出す
import json, sys
from pathlib import Path
from collections import defaultdict
import kfile
H = defaultdict(list)   # toban -> [(date, 展示順位, 着順)]
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        ex = {b: x['ex'] for b, x in r['boats'].items() if x['ex']}
        if len(ex) < 6: continue
        rk = {b: i + 1 for i, b in enumerate(sorted(ex, key=ex.get))}
        for b, x in r['boats'].items():
            pos = int(x['pos']) if x['pos'].isdigit() else 6
            H[x['toban']].append((d, rk[b], pos, x['course']))
def style(t, d):
    xs = [(e, p) for dd, e, p, c in H.get(t, []) if dd < d][-30:]
    if len(xs) < 12: return None
    gap = sum(p - e for e, p in xs) / len(xs)   # プラス＝展示より本番が悪い
    return '展示番長' if gap >= 0.8 else '実戦型' if gap <= -0.8 else '普通'
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261101': continue
    half = '11月' if f.stem < '20261201' else '12月'
    bf = Path('before') / f.name
    BI = {(x['j'], x['r']): x for x in json.loads(bf.read_text())['races']} if bf.exists() else {}
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex') or not r.get('t'): continue
        ex, tri, B, rs, T = r['ex'], r['tri'], r['b'], r['res'], r['t']
        if not all(x in B for x in '123456') or not rs.get('2連単'): continue
        bi = BI.get((r['j'], r['r'])) or {}; exv = bi.get('ex') or {}
        rk = {b: i + 1 for i, b in enumerate(sorted(exv, key=exv.get))} if len(exv) == 6 else {}
        s = sum(1 / o for o in ex.values()); w2 = rs['2連単']
        for b in '123456':
            st = style(T.get(b), f.stem)
            if not st: continue
            keys = [st] + ([st + '×今日展示1位'] if rk.get(b) == 1 else []) + ([st + '×今日展示5・6位'] if rk.get(b, 0) >= 5 else [])
            mk = sum(1 / o for kk, o in ex.items() if kk[0] == b) / s
            for k in keys:
                x = S[half][k]; x[0] += mk; x[1] += w2[0][0] == b; x[2] += 1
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
