# モーター評価と今節の機力：A モーター30%未満で今日の展示2位以内の艇を含むズレ目に+100円、B さらに大きな部品交換ありなら外す
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import exrules, rulekit
BIG = ('クランク', 'シリンダ', 'キャリボ', 'ピストン', 'リング', 'ギヤ', 'キャブ')
def cond(c, b, parts=False):
    m2 = c['B'][b]['m2'] or 0
    rk = exrules.rank(c['bi'], b)
    if not (m2 and m2 < 30 and rk and rk <= 2): return False
    return (not parts) or any(any(w in p for w in BIG) for p in (c['bi'].get('parts') or {}).get(b, []))
rulekit.EXTRA['mA'] = lambda c: 'up' if (cond(c, c['a']) or cond(c, c['bb'])) else None
rulekit.EXTRA['mB'] = lambda c: 'out' if (cond(c, c['a'], True) or cond(c, c['bb'], True)) else None
rulekit.BASEADD = ('exA', 'exB')
rulekit.compare('mA', '案A：モーター30%未満で展示2位以内の艇を含むズレ目に+100円')
rulekit.compare('mB', '案B：モーター30%未満・大きな部品交換・展示2位以内の艇を含むズレ目は外す')
rulekit.BASEADD = ('exA', 'exB', 'mA')
rulekit.compare('mB', '（Aを入れた上で）案Bも足す')
