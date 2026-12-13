# ダッシュのF持ち：今期（5/1〜10/31、11/1〜4/30）のF回数を競走成績（K）から数え（そのレースより前の分だけ）、頭が4・5号艇でF持ちの2連単ズレ目を外す
import io, contextlib, json
from pathlib import Path
from collections import defaultdict
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, kfile
FD = defaultdict(list)
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        for b, x in r['boats'].items():
            if x['F']: FD[x['toban']].append(d)
def term_start(d):
    y, m = int(d[:4]), int(d[4:6])
    if 5 <= m <= 10: return f'{y}0501'
    return f'{y}1101' if m >= 11 else f'{y-1}1101'
def fcount(t, d):
    s = term_start(d); return sum(1 for x in FD.get(t, []) if s <= x < d)
# 市場の評価（月ごと）
S = defaultdict(lambda: [0.0, 0, 0])
for f in sorted(Path('raw').glob('*.json')):
    if f.stem > '20261210': continue
    for r in json.loads(f.read_text())['races']:
        ex, T, rs = r.get('ex'), r.get('t') or {}, r.get('res', {})
        if not ex or not rs.get('2連単'): continue
        s = sum(1 / o for o in ex.values()); w = rs['2連単'][0]
        for b in '456':
            if fcount(T.get(b), f.stem) >= 1:
                x = S[f.stem[4:6]]; x[0] += sum(1 / o for k, o in ex.items() if k[0] == b) / s; x[1] += w[0] == b; x[2] += 1
print('ダッシュ（4〜6号艇）のF持ち 1着の実際÷見立て:', ' '.join(f'{m}月 {v[1]/v[0]:.2f}（{v[2]}艇）' for m, v in sorted(S.items())))
rulekit.EXTRA['fd'] = lambda c: 'out' if c['a'] in '45' and fcount(c['T'].get(c['a']), c['day']) >= 1 else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
rulekit.compare('fd', '頭が4・5号艇でF持ちの2連単ズレ目を外す')
