import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, stvar
rulekit.EXTRA['sv'] = lambda c: 'out' if c['a'] in '45' and stvar.kind(c['T'].get(c['a']), c['day']) == 'ばらつき大（上位3分の1）' else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
rulekit.compare('sv', '頭が4・5号艇でスタートのばらつきが大きい選手の2連単ズレ目を外す')
