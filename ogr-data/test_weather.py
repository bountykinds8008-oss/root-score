import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi
NIGHT = {'01', '07', '12', '15', '19', '20', '21', '24'}
rulekit.EXTRA['nt'] = lambda c: 'up' if c['r']['j'] in NIGHT and c['r']['r'] >= 7 else None
rulekit.EXTRA['rn'] = lambda c: 'out' if c['bi'].get('sky') == '雨' else None
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2')
rulekit.compare('nt', '案A：ナイター場の7R以降のズレ目に+100円')
rulekit.compare('rn', '案B：雨のレースのズレ目は外す')
