import io, contextlib, json
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor
# 月ごとの「aが1着のとき2着がb」の実際÷見立て
P = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem > '20261210': continue
    m = f.stem[4:6]
    for r in json.loads(f.read_text())['races']:
        ex, rs = r.get('ex'), r.get('res', {})
        if not ex or not rs.get('2連単'): continue
        w = rs['2連単'][0]; a = w[0]
        tot = sum(1 / o for k, o in ex.items() if k[0] == a)
        for b in '123456':
            if b != a and f'{a}-{b}' in ex: x = P[f'{a}-{b}'][m]; x[0] += (1 / ex[f'{a}-{b}']) / tot; x[1] += w == f'{a}-{b}'
mons = sorted({m for d in P.values() for m in d})
OVER, UNDER = set(), set()
for k, d in sorted(P.items()):
    rs = [d[m][1] / d[m][0] for m in mons if d[m][0] > 5]
    lo = sum(x < 1 for x in rs); hi = sum(x > 1 for x in rs)
    if lo >= 5: OVER.add(k)
    if hi >= 5: UNDER.add(k)
    if lo >= 5 or hi >= 5: print(k, ' '.join(f'{x:.2f}' for x in rs))
print('買われすぎ（6ヶ月中5ヶ月以上で1未満）', sorted(OVER)); print('割安（5ヶ月以上で1超）', sorted(UNDER))
rulekit.EXTRA['cO'] = lambda c: 'out' if f"{c['a']}-{c['bb']}" in OVER else None
rulekit.EXTRA['cU'] = lambda c: 'up' if f"{c['a']}-{c['bb']}" in UNDER else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
rulekit.compare('cO', '買われすぎの組のズレ目を外す')
rulekit.compare('cU', '割安の組のズレ目に+100円')
