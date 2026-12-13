import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi, sink
rulekit.EXTRA['sA'] = lambda c: 'up' if sink.typ(c['T'].get(c['bb']), c['day']) == '沈み型' else None
rulekit.EXTRA['sB'] = lambda c: 'out' if sink.typ(c['T'].get(c['bb']), c['day']) == '粘り型' else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2')
rulekit.compare('sA', '案A：2着が沈み型のズレ目に+100円')
rulekit.compare('sB', '案B：2着が粘り型のズレ目は外す')
