import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi, test_weather, fan
SEX = {}
for fn in ['official/fan/fan2604.txt', 'official/fan/fan2610.txt']:
    for x in fan.load(fn): SEX[x['toban']] = x['sex']
cnt = [0, 0]
def wm(c):
    if all(SEX.get(c['T'].get(b)) == 2 for b in '123456'):
        return 'out'
    return None
rulekit.EXTRA['wm'] = wm
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2', 'nt')
rulekit.compare('wm', '女子戦のズレ目を外す')
