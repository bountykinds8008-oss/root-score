import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor
def ns(c):
    B = c['B']
    for b in (c['a'], c['bb']):
        if b in '34' and B[b]['c'] in ('B1', 'B2') and B[str(int(b) - 1)]['c'] == 'A1': return 'up'
    return None
rulekit.EXTRA['ns'] = ns
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
rulekit.compare('ns', 'A1のすぐ外の3・4号艇のB級が入るズレ目に+100円')
