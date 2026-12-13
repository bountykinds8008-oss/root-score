import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor
def mk(th):
    def f(c):
        B = c['B']
        for b in (c['a'], c['bb']):
            gw, lw = B[b].get('gw') or 0, B[b].get('lw') or 0
            if gw and lw and lw - gw >= th: return 'out'
        return None
    return f
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
for th in (1.0, 1.5, 2.0):
    rulekit.EXTRA[f'L{th}'] = mk(th)
    rulekit.compare(f'L{th}', f'当地が全国より{th}以上高い艇が入るズレ目を外す')
