import io, contextlib, json
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi, test_weather
F = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # 月→場→[レース, ズレのあるレース]
for f in sorted(Path('raw').glob('*.json')):
    if f.stem > '20261210': continue
    m = f.stem[4:6]
    for r in json.loads(f.read_text())['races']:
        ex, tri, B = r.get('ex'), r.get('tri'), r.get('b')
        if not ex or not tri or not B or not all(x in B for x in '123456'): continue
        has = False
        for pair, eo in ex.items():
            a, bb = pair.split('-'); legs = [tri.get(f'{a}-{bb}-{x}') for x in '123456' if x not in (a, bb)]
            if None in legs or eo > 150: continue
            g = eo * sum(1 / o for o in legs)
            if 1.5 <= g < 3 and a != '6' and bb != '1' and B[a]['c'] != 'B2': has = True; break
        x = F[m][r['j']]; x[0] += 1; x[1] += has
mons = sorted(F)
GROUP = {}
for i, m in enumerate(mons):
    if i < 2: continue
    prev = mons[i - 2:i]
    fr = {}
    for j in set().union(*[F[p].keys() for p in prev]):
        n = sum(F[p][j][0] for p in prev); h = sum(F[p][j][1] for p in prev)
        if n >= 30: fr[j] = h / n
    od = sorted(fr, key=fr.get, reverse=True)
    GROUP[m] = {j: ('多い' if k < 8 else '少ない' if k >= len(od) - 8 else 'ふつう') for k, j in enumerate(od)}
print('評価する月（前の2ヶ月でグループを決める）', list(GROUP))
rulekit.EXTRA['vA'] = lambda c: 'out' if GROUP.get(c['day'][4:6], {}).get(c['r']['j']) == '少ない' else None
rulekit.EXTRA['vB'] = lambda c: 'up' if GROUP.get(c['day'][4:6], {}).get(c['r']['j']) == '多い' else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2', 'nt')
rulekit.compare('vA', '案A：ズレが少ない8場のズレ目を外す')
rulekit.compare('vB', '案B：ズレが多い8場のズレ目に+100円')
