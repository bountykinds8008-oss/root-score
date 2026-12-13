import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi
def ts(c):
    B = c['B']
    if sum(B[b]['c'] == 'A1' for b in '23456') < 2: return None
    return 'out' if any(B[b]['c'] in ('B1', 'B2') for b in (c['a'], c['bb'])) else None
rulekit.EXTRA['ts'] = ts
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2')
rulekit.compare('ts', '2〜6号艇にA1が2人以上のレースで、B級が入る目を外す')
