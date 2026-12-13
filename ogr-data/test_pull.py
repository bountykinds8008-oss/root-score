import io, contextlib, statistics as stt
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi, stvar
def prof(t, d):
    xs = [v for dd, v in stvar.H.get(t, []) if dd < d][-30:]
    return (stt.mean(xs), stt.pstdev(xs)) if len(xs) >= 12 else None
def mkA(m, s):
    def f(c):
        if c['a'] != '5': return None
        p = prof(c['T'].get('4'), c['day'])
        return 'out' if p and p[0] <= m and p[1] <= s else None
    return f
def mkB(m, s):
    def f(c):
        if c['a'] != '4': return None
        p = prof(c['T'].get('4'), c['day'])
        return 'out' if p and (p[0] >= m or p[1] >= s) else None
    return f
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2')
for m, s in [(0.13, 0.055), (0.14, 0.06), (0.12, 0.05)]:
    rulekit.EXTRA[f'pa{m}'] = mkA(m, s); rulekit.compare(f'pa{m}', f'案A：4号艇が速く安定（平均{m}以下・ばらつき{s}以下）なら頭5号艇を外す')
for m, s in [(0.17, 0.075), (0.16, 0.07), (0.18, 0.08)]:
    rulekit.EXTRA[f'pb{m}'] = mkB(m, s); rulekit.compare(f'pb{m}', f'案B：4号艇が遅いか不安定（平均{m}以上かばらつき{s}以上）なら頭4号艇を外す')
