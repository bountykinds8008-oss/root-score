import io, contextlib, json
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, rebound
def state(t, d, rno, jcd):
    xs = sorted(rebound.DAY.get((d, t), []))
    if len(xs) < 2 or xs[1][0] != rno or xs[1][1] != jcd or xs[0][2] < 5: return None
    return rebound.typ(t, d)
# 市場（月ごと）
S = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
for f in sorted(Path('raw').glob('*.json')):
    if f.stem > '20261210': continue
    for r in json.loads(f.read_text())['races']:
        ex, T, rs = r.get('ex'), r.get('t') or {}, r.get('res', {})
        if not ex or not rs.get('2連単'): continue
        s = sum(1 / o for o in ex.values()); w = rs['2連単'][0]
        for b in '123456':
            k = state(T.get(b), f.stem, r['r'], r['j'])
            if k in ('巻き返し型', '繰り返し型'):
                x = S[k][f.stem[4:6]]; x[0] += sum(1 / o for kk, o in ex.items() if kk[0] == b) / s; x[1] += w[0] == b
for k, d in S.items(): print(k, '1着の実際÷見立て', ' '.join(f'{m}月{v[1]/v[0]:.2f}' for m, v in sorted(d.items())))
rulekit.EXTRA['rA'] = lambda c: 'out' if state(c['T'].get(c['a']), c['day'], c['r']['r'], c['r']['j']) == '繰り返し型' else None
rulekit.EXTRA['rB'] = lambda c: 'up' if any(state(c['T'].get(b), c['day'], c['r']['r'], c['r']['j']) == '巻き返し型' for b in (c['a'], c['bb'])) else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
rulekit.compare('rA', '案A：1走目5・6着の繰り返し型が頭の目を外す')
rulekit.compare('rB', '案B：1走目5・6着の巻き返し型が入る目に+100円')
