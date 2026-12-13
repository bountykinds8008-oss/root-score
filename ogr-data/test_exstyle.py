import io, contextlib
from collections import defaultdict
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()):
    import rulekit, kfile
H = defaultdict(list)
for f in sorted(Path('official/K').glob('K*.txt')):
    d = '20' + f.stem[1:]
    try: rs = kfile.load(f)
    except Exception: continue
    for r in rs:
        ex = {b: x['ex'] for b, x in r['boats'].items() if x['ex']}
        if len(ex) < 6: continue
        rk = {b: i + 1 for i, b in enumerate(sorted(ex, key=ex.get))}
        for b, x in r['boats'].items():
            H[x['toban']].append((d, rk[b], int(x['pos']) if x['pos'].isdigit() else 6))
for t in H: H[t].sort()
def banchou(t, d):
    xs = [(e, p) for dd, e, p in H.get(t, []) if dd < d][-30:]
    return len(xs) >= 12 and sum(p - e for e, p in xs) / len(xs) >= 0.8
def rank(bi, b):
    exv = bi.get('ex') or {}
    if len(exv) < 6: return None
    return sorted(exv, key=exv.get).index(b) + 1
def A(c):
    rk = rank(c['bi'], c['a'])
    return 'out' if rk and rk >= 5 and banchou(c['T'].get(c['a']), c['day']) else None
def B(c):
    return 'up' if rank(c['bi'], c['a']) == 1 else None
rulekit.EXTRA.update({'A': A, 'B': B})
rulekit.compare('A', '案A：展示番長が展示5・6位なら頭の目を外す')
rulekit.compare('B', '案B：頭が今日の展示1位のズレ目に+100円')
