import io, contextlib, json, statistics as stt
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, stvar
def avg(t, d):
    xs = [v for dd, v in stvar.H.get(t, []) if dd < d][-30:]
    return stt.mean(xs) if len(xs) >= 12 else None
# 市場：4〜6号艇で内側より0.03以上遅いと1着の実際÷見立て（月ごと）
S = defaultdict(lambda: [0.0, 0])
for f in sorted(Path('raw').glob('*.json')):
    if f.stem > '20261210': continue
    for r in json.loads(f.read_text())['races']:
        ex, T, rs = r.get('ex'), r.get('t') or {}, r.get('res', {})
        if not ex or not rs.get('2連単'): continue
        s = sum(1 / o for o in ex.values()); w = rs['2連単'][0]
        for b in '456':
            me, inn = avg(T.get(b), f.stem), avg(T.get(str(int(b) - 1)), f.stem)
            if me is None or inn is None or inn - me > -0.03: continue
            x = S[f.stem[4:6]]; x[0] += sum(1 / o for k, o in ex.items() if k[0] == b) / s; x[1] += w[0] == b
print('4〜6号艇で内側より0.03以上遅い 1着の実際÷見立て:', ' '.join(f'{m}月{v[1]/v[0]:.2f}' for m, v in sorted(S.items())))
def mk(th):
    def f(c):
        a = c['a']
        if a not in '456': return None
        me, inn = avg(c['T'].get(a), c['day']), avg(c['T'].get(str(int(a) - 1)), c['day'])
        return 'out' if me is not None and inn is not None and inn - me <= -th else None
    return f
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
for th in (0.02, 0.03, 0.04):
    rulekit.EXTRA[f'n{th}'] = mk(th)
    rulekit.compare(f'n{th}', f'頭4〜6号艇で内側より平均STが{th}以上遅い目を外す')
