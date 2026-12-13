import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi, content
P = lambda c, b: content.prev(c['T'].get(b), c['day'], c['r']['r'])
rulekit.EXTRA['cA'] = lambda c: 'up' if any((P(c, b) or '').startswith('前走：内容の良い負け') for b in (c['a'], c['bb'])) else None
rulekit.EXTRA['cB'] = lambda c: 'out' if (P(c, c['a']) or '').startswith('前走：内容の悪い2着') else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2')
rulekit.compare('cA', '案A：前走が内容の良い負けの艇が入る目に+100円')
rulekit.compare('cB', '案B：前走が内容の悪い2着の艇が頭の目を外す')
