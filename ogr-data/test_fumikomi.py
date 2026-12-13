import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, fumikomi
def mk(need_inner):
    def f(c):
        a = c['a']
        if a not in '456' or fumikomi.typ(c['T'].get(a), c['day']) != '控える': return None
        if need_inner and fumikomi.typ(c['T'].get(str(int(a) - 1)), c['day']) != '踏み込む': return None
        return 'out'
    return f
rulekit.EXTRA['fk1'] = mk(False); rulekit.EXTRA['fk2'] = mk(True)
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA')
rulekit.compare('fk1', '頭が4〜6号艇の控える型の目を外す')
rulekit.compare('fk2', '頭が4〜6号艇の控える型で、内側が踏み込む型の目を外す')
