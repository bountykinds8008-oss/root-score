# 選手の組み合わせ（相互作用）の研究で見つかった形を、今のルール全部入りに足して試す
import io, contextlib, pickle
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit, test_motor, test_fumikomi, test_weather
B = pickle.load(open('/home/claude/work/base.pkl', 'rb'))
FW = {(r['d'], r['j'], r['r']): {str(x['b']): x['fw'] for x in r['boats']} for r in B['R']}
def na(c): return sum(1 for x in '123456' if (c['B'][x]['c'] or '').startswith('A'))
def isA(c, b): return (c['B'][b]['c'] or '').startswith('A')
rulekit.EXTRA['i6'] = lambda c: 'out' if c['bb'] == '6' and isA(c, '6') and na(c) >= 5 else None
rulekit.EXTRA['i4'] = lambda c: 'out' if c['a'] == '4' and na(c) == 6 else None
rulekit.EXTRA['i2'] = lambda c: 'up' if c['bb'] == '2' and not isA(c, '2') and na(c) in (2, 3) else None
def i3(c):
    f = FW.get((c['day'], c['r']['j'], c['r']['r']))
    return 'up' if c['a'] == '3' and f and f.get('2', 1) < 0.08 else None
rulekit.EXTRA['i3'] = i3
rulekit.BASEADD = ('exA', 'exB', 'mB', 'mA', 'fk2', 'nt')
rulekit.compare('i6', '①全員近くA級の6号艇Aが2着の目を外す')
rulekit.compare('i4', '②全員A級の4号艇頭を外す')
rulekit.compare('i2', '③A級2〜3人でB級の2号艇が2着の目に+100円')
rulekit.compare('i3', '④2コースが弱いときの3号艇頭に+100円')
