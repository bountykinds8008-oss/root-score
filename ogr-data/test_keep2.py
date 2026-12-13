import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, keep2
rulekit.EXTRA['k2'] = lambda c: 'up' if keep2.typ(c['T'].get(c['bb']), int(c['bb'])) == '攻めて崩れる型' else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
rulekit.compare('k2', '2着が攻めて崩れる型のズレ目に+100円')
