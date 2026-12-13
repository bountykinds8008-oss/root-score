# 負けても2着に残る選手（粘り型）と、負けると着外に沈む選手（沈み型）：1着以外のときの2着の割合と4〜6着の割合（そのレースより前の最大40走、K）
import json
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
            H[x['toban']].append((d, int(x['pos']) if x['pos'].isdigit() else 6))
def typ(t, d):
    xs = [p for dd, p in H.get(t, []) if dd < d][-40:]
    nw = [p for p in xs if p != 1]
    if len(nw) < 12: return None
    two, sink = nw.count(2) / len(nw), sum(p >= 4 for p in nw) / len(nw)
    return '粘り型' if two >= 0.28 and sink <= 0.45 else '沈み型' if two <= 0.12 and sink >= 0.65 else None
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0, 0, 0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem < '20261101': continue
    h = '11月' if f.stem < '20261201' else '12月(1〜10日)'
    for r in json.loads(f.read_text())['races']:
        if not r.get('b') or not r.get('ex') or not r.get('t') or not r['res'].get('2連単'): continue
        ex, tri, B, T, w2 = r['ex'], r['tri'], r['b'], r['t'], r['res']['2連単']
        if not all(x in B for x in '123456'): continue
        s = sum(1 / o for o in ex.values())
        for b in '123456':
            k = typ(T.get(b), f.stem)
            if not k: continue
            x = S[h][k]; x[0] += sum(1 / o for kk, o in ex.items() if kk[2] == b) / s; x[1] += w2[0][2] == b; x[2] += 1
            for pair, eo in ex.items():
                if pair[2] != b: continue
                a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{y}') for y in '123456' if y not in (a, bb)]
                if None in legs or eo > 150: continue
                g = eo * sum(1 / o for o in legs)
                if g < 1.5 or g >= 3 or a == '6' or bb == '1' or B[a]['c'] == 'B2': continue
                x[3] += 100; x[4] += w2[1] if w2[0] == pair else 0
for h, D in S.items():
    print(h)
    for k, (p, w, n, c, bk) in D.items(): print(f'  {k}: {n}艇 2着の実際÷見立て {w/p:.2f} ／ 2着に置いたズレ目 {c//100}点 回収率{bk/max(c,1)*100:.0f}%')
